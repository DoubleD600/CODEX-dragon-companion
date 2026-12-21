"""Horns, ears, flower, articulated tassel and a curved, volumetric cowlick."""
from studio import *
from sheets import F,S


def tuft(s):
    def hairbrush(p):
        p.fillRect(QRectF(0,3,256,46),gradient(0,3,0,49,"#d5c5f6","#f8f5ff","#fffefd","#f9f6ff","#cfbfec"))
        layer_path(p,"M10 37 Q83 16 151 19 Q94 19 10 37Z","#fdfbff")
        layer_path(p,"M147 7 Q197 7 239 27 Q185 9 147 7Z","#eae2f8")
        for y in (3,44):
            p.fillRect(QRectF(0,y,256,5),QColor("#312d38"))
    def shape(t,a):
        # Two Catmull-Rom arcs, followed along the length of the hair. The tip
        # passes through a tall curved strand instead of folding upon itself.
        _,_,depth,lateral=view(a)
        k=ramp(.72,-.72,lateral+.92*depth)
        h=sin(pi*k)
        x0=482+9*lateral-58*depth
        forward=np.array([[0,0],[-26,-39],[-21,-88],[9,-123],
                          [55,-135],[85,-130],[98,-114]],float)
        b=forward.copy()
        b[:,0]*=-1
        upright=np.array([[0,0],[15,-34],[28,-72],[25,-107],[8,-133],[-19,-148],[-44,-146]],float)
        keys=(forward*(1-k)+b*k)*(1-h)+upright*h
        keys[:,0]+=x0
        keys[:,1]+=303+7*lateral+2*depth
        q=np.clip(t,0,256)*6/256
        j=np.minimum(5,q.astype(int))
        ft=(q-j)[:,None]
        x,y=keys[j],keys[j+1]
        u=.5*(y-keys[np.maximum(j-1,0)])
        v=.5*(keys[np.minimum(j+2,6)]-x)
        return (x+(y-x)*ft*ft*(3-2*ft)+ft*(ft-1)*((ft-1)*u+ft*v)).T
    def curve(t,y,a,f):
        u,v=shape(t,a)
        nx,ny=shape(t+.5,a)-shape(t-.5,a)
        ln=np.maximum(np.hypot(nx,ny),1.e-6)
        r=np.interp(t,[0,20,48,87,148,197,232,256],[1.4,11,18,19,14,10,7,.9])
        offset=2*r*(y-26)/46
        blend=ramp(0,250,t)
        return u-offset*ny/ln+f*46*blend, v+offset*nx/ln+f*blend*11
    s.part("Ahoge","Crown",532,(0,0,256,52),hairbrush,curve,
           ("Turn","Ahoge"),s.head,step=9,ys=(3,8,26,44,49))


def regalia(s):
    from dataclasses import replace
    def front_horn(p):
        edge=("M507 409 Q515 412 519 403 Q521 392 534 395 Q547 395 556 371 "
              "Q575 376 578 352 L587 346 L590 314 L602 307 L614 280 "
              "L627 273 Q643 257 654 255 Q676 242 696 245 Q725 245 707 260 "
              "Q690 271 676 296 Q665 309 672 321 Q664 351 677 370 "
              "Q666 389 676 422 Q665 435 655 461 L652 479 "
              "Q625 488 617 516 Q555 476 535 511 Q527 454 507 409Z")
        layer_path(p,edge,gradient(660,243,600,510,"#fbf9fe","#f9f7ff","#d8ccf1","#b9a6e1"),"#322e39",4.5)
        s.paint(p,S,edge)
    for side in (1,-1):
        def project(x,y,a,side=side):
            b,d,k,c=view(a)
            line=np.interp(y,[224,245,273,310,355,411,465,510,539],[696,686,656,628,624,588,589,582,573])
            h=ramp(245,503,y)
            if d*side>0:
                top=track(b,782,763,727,687,469,272,198)
                root=track(b,738,694,615,582,386,257,242)
                bend=track(b,35,29,19,0,-10,-26,-35)
                width=track(b,.76,.86,.99,1,.96,.86,.76)
                axis=d*(top+(root-top)*h+np.sin(pi*h)*bend-490)
                lift=track(b,10,9,0,0,5,11,10)
            else:
                axis=side*(292-44*h+35*np.sin(pi*h))*c+93*k
                width=.76-.1*abs(k)
                lift=10+78*abs(k)
            return 490+axis+(x-line)*width*side,y+lift
        def raised(x,y,a,side=side,fn=project):
            u,v=fn(x,y,a)
            return u,v,ramp(.02,.61,side*sin(radians(a)))
        name="HornNear" if side>0 else "HornFar"
        s.part(name,"Crown",58,(494,221,239,308),front_horn,project,
               parent=s.head,step=19,ys=(245,273,310,355,411,465,510))
        s.layers.append(replace(s.layers[-1],name=name+"Ridge",order=519,coords=raised))

    def mount(a):
        # The flower lives on her left, never on the opposite temple.
        b,d,k,c=view(a)
        if d>0:
            return (track(b,758,720,647,551,384,248,194),
                    track(b,560,557,558,560,559,557,562),
                    track(b,1,1.02,1.03,1,.91,.65,.39),1.)
        return (476+282*c+46*k,561-c,.39+.61*ramp(47,0,b),
                ramp(32,7,b)+ramp(154,177,b))
    def flower(p):
        d=("M692 559 Q692 526 718 519 Q721 483 764 496 L775 506 "
           "Q808 499 816 539 Q837 551 819 588 L809 596 "
           "Q801 632 758 624 Q725 632 714 591 Q691 583 692 559Z")
        layer_path(p,d,"#faf9ff","#302338",4.2)
        s.paint(p,F,d)
    def pin(x,y,a):
        px,py,w,alpha=mount(a)
        return px+(x-758)*w,py+y-560,alpha
    s.part("Flower","Crown",581,(678,478,161,162),flower,pin,parent=s.head,step=22)
    def tassel(p):
        d=("M733 620 L782 618 Q796 639 790 654 L770 659 L775 682 L780 695 "
           "L780 711 L793 783 L787 783 L787 791 L750 791 L753 706 "
           "L756 689 L761 680 L760 654 L753 646 L733 654Z")
        layer_path(p,d,"#fcf9ff","#483657",3.4)
        s.paint(p,F,d)
    def swing(x,y,a,f):
        px,py,w,alpha=mount(a)
        h=ramp(614,792,y)
        xx=px+(x-758)*max(.67,w)-ramp(78,172,view(a)[0])*h*14
        return (*rot(xx,py+y-560,px,py+54,-f*17),alpha)
    s.part("Ribbon","Crown",579,(722,607,87,201),tassel,swing,
           ("Turn","Tassel"),s.head,step=15)
    def ear(p):
        d="M759 665 Q792 657 836 678 Q839 690 765 736 Q775 697 759 665Z"
        layer_path(p,d,"#fff2ec","#44334b",4.1)
        layer_path(p,"M770 675 Q786 667 818 686 Q804 683 784 708 Q789 686 770 675Z","#f8c1b6")
    for near in (True,False):
        def ear_pos(x,y,a,n=near):
            b,d,k,c=view(a)
            side=1 if n else -1
            if d*side>0:
                px=track(b,758,724,646,551,386,248,200)
                w=track(b,1,1.07,1.12,1.15,.98,.58,-.80)
                alpha=1
            else:
                px=track(b,222,206,236,354,550,722,780)
                w=track(b,-1,-.65,-.21,.25,.37,.65,.80)
                alpha=ramp(48,26,b)+ramp(123,157,b)
            return 490+d*(px-490+(x-760)*w),y+abs(k)*13,alpha
        def forward(x,y,a,n=near,fn=ear_pos):
            u,v,alpha=fn(x,y,a)
            return u,v,alpha*ramp(-.16,.36,sin(radians(a))*(1 if n else -1))
        name="Ear"+("Near" if near else "Far")
        s.part(name,"Ears",119,(748,647,99,108),ear,ear_pos,parent=s.head,step=18)
        s.layers.append(replace(s.layers[-1],name=name+"Front",order=502,coords=forward))
    tuft(s)
