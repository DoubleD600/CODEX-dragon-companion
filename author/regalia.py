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
        k=ramp(81,140,a)
        h=sin(pi*k)
        x0=track(a,491,460,433,426,445,469,473)
        forward=np.array([[0,0],[-26,-39],[-21,-88],[9,-123],
                          [55,-135],[85,-130],[98,-114]],float)
        b=forward.copy()
        b[:,0]*=-1
        upright=np.array([[0,0],[5,-33],[23,-71],[25,-100],[14,-120],[1,-135],[-13,-140]],float)
        keys=(forward*(1-k)+b*k)*(1-h)+upright*h
        keys[:,0]+=x0
        keys[:,1]+=track(a,310,313,305,305,301,298,294)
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
    def back_horn(x,y,a):
        xx=track(a,216,299,385,509,626,691,756)
        w=track(a,1,.98,.90,0,-.9,-.96,-1)
        return xx+(x-216)*w,y+track(a,0,2,14,64,18,6,-3)
    # This horn is continuously occluded by the dome at the profile.
    far=("M105 398 L164 223 L287 229 L284 375 L269 406 L249 425 "
         "Q216 462 203 518 L130 531Z")
    s.part("HornFar","Crown",58,(104,215,205,322),(F,far),back_horn,parent=s.head,step=27)
    def front_horn(p):
        edge=("M507 409 Q515 412 519 403 Q521 392 534 395 Q547 395 556 371 "
              "Q575 376 578 352 L587 346 L590 314 L602 307 L614 280 "
              "L627 273 Q643 257 654 255 Q676 242 696 245 Q725 245 707 260 "
              "Q690 271 676 296 Q665 309 672 321 Q664 351 677 370 "
              "Q666 389 676 422 Q665 435 655 461 L652 479 "
              "Q625 488 617 516 Q555 476 535 511 Q527 454 507 409Z")
        layer_path(p,edge,gradient(660,243,600,510,"#fbf9fe","#f9f7ff","#d8ccf1","#b9a6e1"),"#322e39",4.5)
        s.paint(p,S,edge)
    def project(x,y,a):
        # Drawn horn centrelines. Station y=375 is much wider than the tip.
        line=np.interp(y,[224,245,273,310,355,411,465,510,539],[696,686,656,628,624,588,589,582,573])
        h=ramp(245,503,y)
        tx=track(a,782,754,716,687,393,250,215)
        bx=track(a,738,682,612,582,351,239,203)
        bend=track(a,35,29,19,0,8,20,17)
        w=track(a,.76,.86,.99,1,.94,.82,.74)
        shift=tx+(bx-tx)*h+np.sin(pi*h)*bend
        u=x+shift-line
        side=ramp(48,90,a)*ramp(135,90,a)
        u=shift+(x-line)*w+(x-u)*side
        return u,y+track(a,10,9,0,0,12,13,11)
    s.part("HornNear","Crown",519,(494,221,239,308),front_horn,project,
           parent=s.head,step=19,ys=(245,273,310,355,411,465,510))
    def mount(a):
        return (track(a,758,676,591,551,340,205,186),
                track(a,560,557,558,560,559,557,562),
                track(a,1,1.02,1.03,1,.9,.63,.37))
    def flower(p):
        d=("M692 559 Q692 526 718 519 Q721 483 764 496 L775 506 "
           "Q808 499 816 539 Q837 551 819 588 L809 596 "
           "Q801 632 758 624 Q725 632 714 591 Q691 583 692 559Z")
        layer_path(p,d,"#faf9ff","#302338",4.2)
        s.paint(p,F,d)
    def pin(x,y,a):
        px,py,w=mount(a)
        return px+(x-758)*w,py+y-560
    s.part("Flower","Crown",581,(678,478,161,162),flower,pin,parent=s.head,step=22)
    def tassel(p):
        d=("M733 620 L782 618 Q796 639 790 654 L770 659 L775 682 L780 695 "
           "L780 711 L793 783 L787 783 L787 791 L750 791 L753 706 "
           "L756 689 L761 680 L760 654 L753 646 L733 654Z")
        layer_path(p,d,"#fcf9ff","#483657",3.4)
        s.paint(p,F,d)
    def swing(x,y,a,f):
        px,py,w=mount(a)
        h=ramp(614,792,y)
        xx=px+(x-758)*max(.67,w)-ramp(78,172,a)*h*14
        return rot(xx,py+y-560,px,py+54,-f*17)
    s.part("Ribbon","Crown",579,(722,607,87,201),tassel,swing,
           ("Turn","Tassel"),s.head,step=15)
    def ear(p):
        d="M759 665 Q792 657 836 678 Q839 690 765 736 Q775 697 759 665Z"
        layer_path(p,d,"#fff2ec","#44334b",4.1)
        s.paint(p,F,d)
    for near in (True,False):
        def ear_pos(x,y,a,n=near):
            if n:
                px=mount(a)[0]-2
                w=track(a,1,1.07,1.12,1.15,.94,.49,-.54)
                alpha=1
            else:
                px=track(a,210,203,216,354,550,727,748)
                w=track(a,-.85,-.34,.02,.14,.24,.62,.95)
                alpha=ramp(49,30,a)+ramp(121,159,a)
            return px+(x-760)*w,y+sin(radians(a))*15,alpha
        s.part("Ear"+("Near" if near else "Far"),"Ears",502 if near else 119,
               (748,647,99,108),ear,ear_pos,parent=s.head,step=18)
    tuft(s)
