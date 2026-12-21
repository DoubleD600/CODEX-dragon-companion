"""Portable Cubism physics, motions and expressions. No external motion files."""
from math import sin,pi
from dragon_companion.motion import goal
from dragon_companion.performance import Performer

# Ribbon length, then (output, angular gain, blend percentage).
PENDULUMS=(
    ("LongHair",11,[("HairBack",2.7,100),("HairTip",3.8,100)]),
    ("NearLock",9,[("HairL",3.9,100)]),
    ("FarLock",11,[("HairR",3.6,100)]),
    ("Bangs",6,[("HairFront",3.1,100)]),
    ("Cowlick",6,[("Ahoge",-4.4,96)]),
    ("Flower",10,[("Tassel",3.2,100)]),
    ("Wings",9,[("WingL",2.2,39),("WingR",-2.2,39)]),
    ("Tail",13,[("TailRoot",2.5,82),("TailTip",3.7,88)]),
    ("Train",11,[("SkirtL",2.6,98),("SkirtR",2.8,98)]))
MOTIONS=(("Idle","idle",5.4,True),("Turn","turn",5.3,False),("Reverse","reverse",5.3,False),("Wave","wave",3.,False),
         ("Pat","pat",3.,False),("Quota","drool_turn",5.8,False),("Flight","wing",2.6,False))
EXPRESSIONS={
    "Calm":dict(Depleted=0,MouthForm=0,MouthOpenY=0,Shine=0,Cheek=0,Brow=0,EyeLOpen=1,EyeROpen=1),
    "Delight":dict(Depleted=0,EyeLOpen=1,EyeROpen=1,Shine=1,MouthForm=1,Cheek=.83),
    "Smile":dict(Depleted=0,EyeLOpen=0,EyeROpen=0,EyeLSmile=1,EyeRSmile=1,MouthForm=.8,Cheek=.84),
    "Wink":dict(Depleted=0,EyeLOpen=0,EyeROpen=1,EyeLSmile=1,MouthForm=1,Cheek=1),
    "Surprise":dict(Depleted=0,EyeLOpen=1,EyeROpen=1,Brow=.9,Cheek=.4,MouthOpenY=.65),
    "Sleep":dict(Depleted=0,EyeLOpen=0,EyeROpen=0,EyeLSmile=0,EyeRSmile=0,MouthForm=0),
    "Empty":dict(Depleted=1,Cheek=.92,Drip=.72)}


def entry(k):
    return dict(Target="Parameter",Id="Param"+k)


def physics():
    groups=[]
    for i,(name,radius,outputs) in enumerate(PENDULUMS):
        source="BodyAngleZ" if name in ("Wings","Tail","Train") else "AngleZ"
        inputs=[dict(Source=entry(key),Weight=wt,Type=t,Reflect=ref)
                for key,wt,t,ref in ((source,72,"Angle",False),("AngleX",28,"X",True))]
        dest=[dict(Destination=entry(key),VertexIndex=j+1,Scale=scale,Weight=weight,Type="Angle",Reflect=False)
              for j,(key,scale,weight) in enumerate(outputs)]
        points=[dict(Position={"X":0,"Y":j*radius},Mobility=.83 if j else 1,
                     Delay=.74 if j else 1,Acceleration=1.12 if j else 1,Radius=radius if j else 0)
                for j in range(len(outputs)+1)]
        groups.append(dict(Id=f"PhysicsSetting{i+1}",Input=inputs,Output=dest,Vertices=points,
                           Normalization={k:dict(Minimum=-v,Default=0,Maximum=v)
                                          for k,v in (("Position",7),("Angle",13))}))
    meta=dict(PhysicsSettingCount=len(groups),TotalInputCount=sum(len(g["Input"]) for g in groups),
              TotalOutputCount=sum(len(g["Output"]) for g in groups),VertexCount=sum(len(g["Vertices"]) for g in groups),
              Fps=60,EffectiveForces={"Gravity":{"X":0,"Y":-1},"Wind":{"X":0,"Y":0}},
              PhysicsDictionary=[dict(Id=g["Id"],Name=PENDULUMS[i][0]) for i,g in enumerate(groups)])
    return dict(Version=3,Meta=meta,PhysicsSettings=groups)


def motion(pose,seconds,loop):
    samples=[]
    count=round(seconds*30)
    performer=Performer()
    for frame in range(count+1):
        t=frame*seconds/count
        q=goal(pose,t,t,(0.,0.))
        blink=max(0,1-abs(t-1.3)*9.6) if pose in ("idle","turn","reverse") else 0.
        data=performer.drive(q,pose,t,t,blink,0.,False)
        if pose=="reverse":
            data["ParamTurn"]=max(0.,360.+performer.turn)
        if loop and frame>count-10:
            wt=(frame-count+10)/10
            data={k:value+(samples[0][1][k]-value)*wt for k,value in data.items()}
        samples.append((round(t,6),data))
    curves=[]
    integrated={f"Param{name}" for _,_,links in PENDULUMS for name,_,strength in links if strength>=95}
    total=points=0
    for name in samples[0][1]:
        if name in integrated:
            continue
        # Cubism's motion JSON reader does not accept literals such as 3e-05.
        array=[(t,round(values[name],4)) for t,values in samples]
        if all(v==array[0][1] for _,v in array):
            if array[0][1]==0 and name not in ("ParamEyeLOpen","ParamEyeROpen","ParamDepleted"):
                continue
            array=[array[0],array[-1]]
        seg=list(array[0])
        for x,y in array[1:]:
            seg.extend((0,x,y))
        total+=len(array)-1
        points+=len(array)
        curves.append(dict(Target="Parameter",Id=name,Segments=seg))
    meta=dict(Duration=seconds,Fps=30.,Loop=loop,AreBeziersRestricted=True,CurveCount=len(curves),
              TotalSegmentCount=total,TotalPointCount=points,UserDataCount=0,TotalUserDataSize=0)
    return dict(Version=3,Meta=meta,Curves=curves)


def add_clips(s,spec,write):
    refs=spec["FileReferences"]
    refs["Physics"]=s.name+".physics3.json"
    write(refs["Physics"],physics())
    refs["Motions"]={}
    for name,pose,duration,loop in MOTIONS:
        file="motions/"+name+".motion3.json"
        write(file,motion(pose,duration,loop))
        # A scalar fade between the equivalent 360 and 0 headings would
        # play an unwanted second spin. The choreography settles on its own.
        orbit=name in ("Turn","Reverse","Quota")
        refs["Motions"][name]=[dict(File=file,FadeInTime=0. if orbit else .18,FadeOutTime=0. if orbit else .21)]
    refs["Expressions"]=[]
    for key,values in EXPRESSIONS.items():
        file="expressions/"+key+".exp3.json"
        refs["Expressions"].append(dict(Name=key,File=file))
        write(file,dict(Type="Live2D Expression",FadeInTime=.15,FadeOutTime=.14,
                        Parameters=[dict(Id="Param"+k,Value=v,Blend="Overwrite") for k,v in values.items()]))
