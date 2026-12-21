"""Build a rigged runtime model from the uploaded turnarounds.

Coordinates throughout the authoring files use the 1000-pixel reference
panels, with the collar around (500,825). ArtMesh UVs remain in source space.
"""
import json
from dataclasses import dataclass
from pathlib import Path
from math import cos, sin, radians, ceil, pi
import re
import numpy as np

from PySide6.QtCore import Qt, QRectF, QPointF, QRect
from PySide6.QtGui import (QImage, QPainter, QPainterPath, QPen, QColor,
                            QLinearGradient, QRadialGradient)
from dragon_companion.surface import Surface, FORMAT
from moc3.builder import RigBuilder, ArtMeshSpec, Mesh

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'src'/'dragon_companion'/'assets'/'models'
DIM=2048
W,H=1280,1360
PPU=640
# Extra stations at the silhouette crossings. The last station reuses the
# first, including all combinations of pose, expression and secondary motion.
HALF=sorted(set(range(0,181,6)) | set(range(45,124,6)) | {15,21,33,135,147,153,159,165})
TURN=HALF+[360-a for a in reversed(HALF[:-1])]
NORMAL=(-1,0,1)
TWO=(-1,1)
ZERO=(0,1)


def view(degrees):
    """Distance from front, viewing side, projected depth and lateral axes."""
    theta=radians(degrees)
    return min(degrees,360-degrees), 1 if degrees<=180 else -1, sin(theta), cos(theta)


def ramp(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3-2*t)


def track(deg,*points):
    """Cardinal interpolation between drawn angles, endpoints inclusive."""
    q=min(len(points)-1.,max(0.,deg*(len(points)-1)/180))
    i=min(int(q),len(points)-2)
    t=q-i
    a,b=points[i],points[i+1]
    u,v=(b-points[max(i-1,0)])*.5,(points[min(len(points)-1,i+2)]-a)*.5
    return a+(b-a)*t*t*(3.-2.*t)+t*(t-1.)*((t-1.)*u+t*v)


def rot(x,y,ax,ay,ang):
    a=radians(ang)
    return (ax+(x-ax)*cos(a)-(y-ay)*sin(a),
            ay+(x-ax)*sin(a)+(y-ay)*cos(a))


def chart(x,marks,a,arrays):
    keys=track(a,*(np.asarray(row) for row in arrays))
    return np.interp(x,marks,keys)


def pen(color,width=3):
    return QPen(QColor(color),float(width),Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin)


def path(d):
    if isinstance(d,QPainterPath):
        return d
    t=iter(re.findall(r"[MLQCZ]|-?\d+(?:\.\d+)?",d))
    p=QPainterPath()
    for c in t:
        if c=="Z":
            p.closeSubpath()
        else:
            f,n={"M":(p.moveTo,2),"Q":(p.quadTo,4),"C":(p.cubicTo,6),"L":(p.lineTo,2)}[c]
            f(*(float(next(t)) for _ in range(n)))
    return p


def layer_path(p,d,fill=None,line=None,width=3):
    p.setPen(pen(line,width) if line else Qt.NoPen)
    p.setBrush(QColor(fill) if isinstance(fill,str) else fill if fill else Qt.NoBrush)
    p.drawPath(path(d))


def gradient(x,y,x1,y1,*colors):
    g=QLinearGradient(x,y,x1,y1)
    for i,c in enumerate(colors):
        g.setColorAt(i/(len(colors)-1),QColor(c))
    return g


def norm(x,y):
    return np.stack(((x+140)/W,(y-64)/H),axis=-1)


def world(x,y):
    return np.stack(((x-500)/PPU,(744-y)/PPU),axis=-1)


def grid(x0,x1,y0,y1,step,xs=(),ys=()):
    def ticks(start,end,inc,guide):
        s=[start]+[v for v in sorted(set(guide)) if start<v<end]+[end]
        return np.r_[np.concatenate([np.linspace(a,b,max(1,ceil((b-a)/inc)),endpoint=False)
                    for a,b in zip(s,s[1:])]),end]
    x=ticks(x0,x1,step,xs); y=ticks(y0,y1,step,ys)
    width=len(x)
    index=np.arange(len(y)*width).reshape(-1,width)[:-1,:-1].flatten()
    tris=np.stack([index,index+width,index+1,index+1,index+width,index+width+1],axis=1).flatten()
    nodes=np.stack(np.meshgrid(x,y),axis=-1).reshape(-1,2)
    return nodes,tris


def empty(w,h):
    im=QImage(w,h,FORMAT)
    im.fill(Qt.transparent)
    return im


def export_page(page,target):
    # GL mipmaps of straight-alpha textures must inherit the nearest pigment
    # in the gutter. Otherwise the transparent texels darken adjoining strands.
    img=page.convertToFormat(QImage.Format.Format_RGBA8888)
    data=np.frombuffer(img.bits(),np.uint8).reshape(img.height(),img.width(),4)
    valid=data[:,:,3]!=0
    for _ in range(5):
        fringe=~valid & (np.roll(valid,1,0)|np.roll(valid,-1,0)|
                         np.roll(valid,1,1)|np.roll(valid,-1,1))
        ys,xs=np.nonzero(fringe)
        for dy,dx in ((-1,0),(1,0),(0,-1),(0,1)):
            pick=valid[ys+dy,xs+dx]
            yy,xx=ys[pick],xs[pick]
            data[yy,xx,:3]=data[yy+dy,xx+dx,:3]
        valid|=fringe
    if not img.save(str(target)):
        raise RuntimeError("Unable to save texture atlas")


@dataclass
class Layer:
    name:str
    group:str
    order:int
    img:QImage
    left:int
    top:int
    coords:object
    axes:tuple
    parent:int
    step:int
    xs:tuple
    ys:tuple
    texture:int=0
    u:int=0
    v:int=0


class Studio:
    def __init__(self):
        from sheets import panels
        self.name="Longlong"
        self.views=panels()
        self.layers=[]
        self.rig=RigBuilder(W,H,PPU)
        self.params={}
        self.parts={}
        self.pins={}
        self.labels={}
        self.axes('Turn',TURN,0,'转身 · 一周')
        self.axes('Breath',ZERO,.5,'呼吸')
        self.axes('BodyAngleZ',(-10,0,10),0,'身体倾斜')
        self.axes('AngleZ',(-20,0,20),0,'歪头')
        self.axes('AngleX',(-30,0,30),0,'回眸')
        self.axes('AngleY',(-30,0,30),0,'抬头')
        self.axes('Depleted',ZERO,0,'额度用完')
        def torso(x,y,breath,lean):
            h=ramp(1270,805,y)
            w=(breath-.5)
            x=x+(x-500)*w*.034*h*(1-ramp(850,450,y))
            y=y-15*w*h
            x,y=rot(x,y,490,1120,lean)
            return x,y
        def neck(x,y,head,z):
            return rot(x,y,483,815,head)
        self.root=self.warp("Body",("Breath","BodyAngleZ"),torso,-1)
        self.head=self.warp("Neck",("AngleZ",),lambda x,y,a: neck(x,y,a,0),self.root)
        def turn_head(x,y,yaw,pitch):
            mask=ramp(976,745,y)
            x=x+mask*yaw*.36
            y=y-mask*pitch*.39
            return x,y
        self.head=self.warp("Head",("AngleX","AngleY"),turn_head,self.head)
        def cheek(x,y,yaw,pitch):
            m=ramp(290,648,y)*ramp(960,786,y)
            return x+m*yaw*.78,y-m*pitch*.39
        self.cheek=self.warp("Face",("AngleX","AngleY"),cheek,self.head)

    def axes(self,key,keys=NORMAL,default=0,label=None):
        if key not in self.params:
            self.labels[key]=label or key
            self.params[key]=self.rig.add_param("Param"+key,keys[0],keys[-1],default,list(keys))
        return self.params[key]

    def warp(self,name,keys,fn,parent):
        rows,cols=10,6
        ids=[self.params[k] for k in keys]
        gx,gy=np.meshgrid(np.linspace(-140,1140,cols+1),np.linspace(64,1424,rows+1))
        def form(cell):
            x,y=fn(gx.flatten(),gy.flatten(),*(self.rig.params[j].keys[v] for j,v in zip(ids,cell)))
            return (world if parent<0 else norm)(x,y)
        return self.rig.add_warp("Warp"+name,-1,parent,ids,rows,cols,form)

    def canvas(self,rect):
        l,t,w,h=rect
        img=empty(w,h)
        p=QPainter(img)
        p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        p.translate(-l,-t)
        return img,p

    def paint(self,p,view,outline,align=None):
        """Sample directly from a turnaround view; an authored contour is its matte."""
        p.save()
        p.setClipPath(path(outline),Qt.IntersectClip)
        sx,sy,dx,dy=align or (1,1,0,0)
        p.translate(-dx/sx,-dy/sy)
        p.scale(1/sx,1/sy)
        p.drawImage(0,90 if view>=5 else 128,self.views[view])
        p.restore()

    def part(self,name,group,order,rect,paint,coords,axes=("Turn",),parent=None,
             step=44,xs=(),ys=()):
        if group not in self.parts:
            self.parts[group]=self.rig.add_part("Part"+group)
        if any(a.name==name for a in self.layers):
            raise ValueError(name)
        img,p=self.canvas(rect)
        try:
            if callable(paint):
                paint(p)
            else:
                self.paint(p,*paint)
        finally:
            p.end()
        self.layers.append(Layer(name,group,order,img,*rect[:2],coords,axes,
                                 self.root if parent is None else parent,step,xs,ys))

    def atlas(self):
        pages=[]
        # Shelf pack the trimmed, individually matted parts. The 8px gutters
        # isolate ink and hair highlights at small desktop scales.
        bands=[]
        shared={}
        for l in sorted(self.layers,key=lambda layer:-layer.img.height()):
            key=l.img.cacheKey()
            if key in shared:
                l.u,l.v,l.texture=shared[key]
                continue
            w,h=l.img.width()+16,l.img.height()+16
            for band in bands:
                if band[0]+w<=DIM and band[2]>=h:
                    break
            else:
                nxt=bands[-1][1]+bands[-1][2] if bands else DIM
                if nxt+h>DIM:
                    pages.append(empty(DIM,DIM))
                    nxt=0
                band=[0,nxt,h,len(pages)-1]
                bands.append(band)
            l.u,l.v,l.texture=band[0]+8,band[1]+8,band[3]
            shared[key]=(l.u,l.v,l.texture)
            p=QPainter(pages[l.texture])
            p.drawImage(l.u,l.v,l.img)
            p.end()
            band[0]+=w
        return pages

    def bake(self,layer):
        l=layer
        points,idx=grid(l.left,l.left+l.img.width(),l.top,l.top+l.img.height(),l.step,l.xs,l.ys)
        # Cull triangles wholly inside transparent texture. Keep a filter
        # border for the two runtime mip levels and bilinear sampling.
        img=l.img
        alpha=np.frombuffer(img.constBits(),dtype=np.uint8).reshape(img.height(),-1)[:,3::4]
        sat=np.pad((alpha>0).astype(np.int32),((1,0),(1,0))).cumsum(0).cumsum(1)
        tris=idx.reshape(-1,3)
        tri=points[tris]-[l.left,l.top]
        x0,y0=np.maximum(tri.min(axis=1).astype(int)-4,0).T
        x1,y1=np.minimum(np.ceil(tri.max(axis=1)).astype(int)+4,[img.width(),img.height()]).T
        keep=(sat[y1,x1]-sat[y1,x0]-sat[y0,x1]+sat[y0,x0])>0
        used,idx=np.unique(tris[keep].flatten(),return_inverse=True)
        points=points[used]
        if not used.size:
            raise ValueError("Empty ArtMesh "+l.name)
        if l.name in ("MouthDrops","MouthProfile","Ahoge"):
            anchors={"MouthDrops":{"left":(472,731),"right":(543,731)},
                     "MouthProfile":{"side":(295,732)},
                     "Ahoge":{"crown":(9,26)}}[l.name]
            for k,xy in anchors.items():
                self.pins[k]=["Art"+l.name,int(((points-xy)**2).sum(axis=1).argmin())]
        for k,xx in (('L',602),('R',398)):
            if l.name in ('Arm'+k,'Socket'+k):
                self.pins[l.name]=["Art"+l.name,int(((points-(xx,909))**2).sum(axis=1).argmin())]
        # These are material points, not bounding boxes. A stationary curl or
        # a train changing its physical side used to pass silhouette checks.
        registration={
            "Fringe":{"fringe":(491,638)},
            "HairCape":{"partL":(456,875),"partR":(531,875),"rearL":(424,1028),"rearR":(565,1028)},
            "Dress":{"collar":(499,850),"placket":(499,923)},
            "WaistL":{"roseL":(574,989)},"WaistR":{"roseR":(419,989)},
            "TrainL":{"trainL":(719,1243),"hipL":(592,999)},
            "TrainR":{"trainR":(281,1243),"hipR":(409,999)},
        }
        for k,xy in registration.get(l.name,{}).items():
            self.pins[k]=["Art"+l.name,int(((points-xy)**2).sum(axis=1).argmin())]
        x,y=points.T
        uv=np.stack(((x-l.left+l.u)/DIM,1.-(y-l.top+l.v)/DIM),axis=1)
        mesh=Mesh(norm(x,y),uv,idx)
        ids=[self.params[k] for k in l.axes]
        def sample(cell):
            vals=[self.rig.params[i].keys[j] for i,j in zip(ids,cell)]
            if l.axes[0]=="Turn" and vals[0]==360:
                vals[0]=0
            d=l.coords(x,y,*vals)
            opacity=d[2] if len(d)>=3 else 1.
            order=d[3] if len(d)>=4 else l.order
            return norm(*d[:2]),np.clip(opacity,0.,1.),order
        from stations import compact
        keys=()
        if l.axes[0]=="Turn" and l.name not in ("MouthDrops","MouthProfile","SocketL","SocketR","ArmL","ArmR","SleeveL","SleeveR"):
            keys,sample=compact(TURN,[self.rig.params[i].n_keys for i in ids[1:]],sample,(W,H))
        self.rig.add_mesh(ArtMeshSpec("Art"+l.name,mesh,self.parts[l.group],l.texture,
                          l.order,1.,l.parent,ids,sample,keys))

    def build(self,output=None):
        name=self.name
        dest=Path(output or BASE/name)
        folder=dest/(name+".2048")
        folder.mkdir(exist_ok=True,parents=True)
        pages=self.atlas()
        texts=[]
        for i,page in enumerate(pages):
            target=folder/f"texture_{i:02d}.png"
            export_page(page,target)
            texts.append(target.relative_to(dest).as_posix())
        for layer in self.layers:
            self.bake(layer)
        moc=self.rig.build()
        raw=moc.to_bytes()
        (dest/(name+".moc3")).write_bytes(raw)
        refs={"Moc":name+".moc3","Textures":texts,"DisplayInfo":name+".cdi3.json"}
        groups=[]
        for group,params in (('EyeBlink',['EyeLOpen','EyeROpen']),('LipSync',['MouthOpenY'])):
            if all(k in self.params for k in params):
                groups.append(dict(Target="Parameter",Name=group,Ids=["Param"+k for k in params]))
        spec={"Version":3,"FileReferences":refs,"Groups":groups,
              "HitAreas":[{"Id":"Art"+l.name,"Name":l.name} for l in self.layers if
                          l.name in ('Face','Dress','Tail','WingNear','Ahoge','Flower')]}
        info={"Version":3,"Parameters":[{"Id":"Param"+k,"GroupId":"","Name":self.labels[k]} for k in self.params],
              "ParameterGroups":[],"Parts":[{"Id":"Part"+k,"Name":k} for k in self.parts]}
        def write(filename,obj):
            target=dest/filename
            target.parent.mkdir(parents=True,exist_ok=True)
            compact=filename.endswith(".motion3.json")
            target.write_text(json.dumps(obj,ensure_ascii=False,indent=None if compact else 2,
                                         separators=(",",":") if compact else None),encoding="utf8")
        write(name+".cdi3.json",info)
        write(name+".pins.json",self.pins)
        if self.clips:
            self.clips(self,spec,write)
        write(name+".model3.json",spec)
        print(name,'meshes',len(self.layers),'parameters',len(self.params),'cages',len(self.rig.warps),
              'keyforms',len(moc.sections['art_mesh_key_src.opacity']),'pages',len(pages),
              'size',len(raw),flush=True)

    clips=None
