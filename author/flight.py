"""Projected wing blades, with a separately controlled tail base and tip."""
from studio import *
from sheets import B,S


def flight(s):
    def wing(p):
        d=("M468 913 Q541 925 568 851 Q557 812 592 821 C665 833 772 902 788 977 "
           "C740 934 676 931 669 994 Q618 944 583 992 Q560 954 522 959 Q491 966 455 946Z")
        layer_path(p,d,gradient(562,828,642,988,"#faf8ff","#cdbfe7","#ddd1ef","#c9b9eb"),"#382f46",4)
        s.paint(p,S,"M505 916 Q557 907 573 848 Q558 825 584 821 "
                "C656 835 765 888 788 980 Q704 909 669 993 Q628 945 581 991 "
                "Q562 961 528 968Z")
        layer_path(p,"M483 922 Q548 925 576 854 Q568 912 489 931Z","#f0e7ff")
        layer_path(p,"M526 945 Q574 918 580 865 Q587 937 582 978 Q573 943 526 945Z","#b8a7df")
    for near in (True,False):
        def flap(x,y,a,f,n=near):
            b,d,depth,lateral=view(a)
            side=1 if n else -1
            h=ramp(460,782,x)
            # Anchor each blade at the shoulder blade, with its topmost
            # joint just visible past the mantle. Fold on the hidden side.
            if side*d>0:
                joint=track(b,735,746,686,576,378,262,245)
                span=track(b,.96,1,1.04,1.04,1.03,1.,.93,.37,-.24,-.74,-.91,-.97,-.96)
                op=1.
            else:
                joint=track(b,245,322,483,525,625,712,735)
                span=track(b,-.96,-.76,-.30,.09,.7,.91,.96)
                op=ramp(66,53,b)+ramp(92,106,b)
            root=joint-123*span
            xx=root+(x-461)*span-span*h*abs(f)*23
            yy=918+(y-918)*(1-.18*(1-abs(span)))+f*h*56
            yy+=f*(1-h)*ramp(912,840,y)*13
            return 490+d*(xx-490),yy,op*ramp(.025,.22,abs(span))
        from dataclasses import replace
        def top(x,y,a,f,n=near,fn=flap):
            b,d,k,c=view(a)
            u,v,alpha=fn(x,y,a,f)
            return u,v,alpha*ramp(.45,.92,k*(1 if n else -1))
        name="Wing"+("Near" if near else "Far")
        s.part(name,"Wings",151 if near else 152,
               (445,804,364,208),wing,flap,("Turn","WingL" if near else "WingR"),step=24)
        s.layers.append(replace(s.layers[-1],name=name+"Front",order=282,coords=top))
    tail(s)


def tail(s):
    # Trace the visible scales once. The root under the hair is completed so
    # the skirt can move independently, even when the tail is fully extended.
    def scales(p):
        d=("M360 1038 L485 1061 C493 1121 419 1217 363 1245 "
           "C313 1274 248 1299 189 1260 C126 1219 141 1120 199 1102 "
           "Q207 1100 205 1109 C175 1157 202 1217 245 1196 "
           "Q298 1165 333 1095Z")
        layer_path(p,d,gradient(290,1110,326,1272,"#eee5ff","#e3d8f5","#cbbce9","#ae9ed6"),"#382f40",4)
        s.paint(p,B,"M355 1108 Q427 1143 472 1118 C451 1177 402 1237 355 1257 "
                "C311 1279 234 1295 188 1260 C126 1219 142 1121 197 1102 "
                "Q208 1099 205 1110 C169 1162 206 1213 246 1199 Q300 1169 334 1096Z")
        for x,y in ((367,1092),(406,1099),(440,1102),(461,1079),(387,1064)):
            layer_path(p,f"M{x-15} {y-14} Q{x-11} {y+21} {x+11} {y+11} L{x+18} {y-12}",
                       gradient(x-10,y-8,x+15,y+10,"#e5dbf7","#e3d9f6","#cabde8"),"#b5a4da",1.6)
    def plan(a):
        b,d,k,c=view(a)
        if d>0:
            reach=track(b,1,.67,.05,-.48,-.84,-1.01,-1.04,-1,-.93,-.72,-.12,.58,1.04)
        else:
            reach=track(b,1,1.05,1.055,1.06,1.06,1.04,1.04)
        position=track(b,344,419,444,451,469,469,445)+100*k
        return reach,position
    def curl(x,y,a,r,t):
        h=ramp(444,178,x)
        reach,position=plan(a)
        # Where the projected span is short the arc faces the viewer.
        b,_,k,c=view(a)
        roundness=ramp(.76,.10,abs(reach))
        u=position+(x-440)*reach+roundness*(y-1080)*(.28-.24*ramp(102,128,b))
        # Delay the tip, not the point where the tail leaves the pelvis.
        u+=r*36*(.13+h)+t*h*h*59*abs(reach)
        v=y-9+9*ramp(70,180,b)+(t*47+r*19)*h
        v+=roundness*(x-422)*.22
        return u,v,1.,62
    s.part("Tail","Tail",62,(124,1015,393,294),scales,curl,
           ("Turn","TailRoot","TailTip"),step=25)
    # In back views the tail is in front of the skirt but still behind
    # the hair. Its attachment is hidden by the lower edge of the mantle.
    from dataclasses import replace
    def over(x,y,a,r,t):
        b,_,_,_=view(a)
        u,v,_,_=curl(x,y,a,r,t)
        return u,v,ramp(108,122,b)
    s.layers.append(replace(s.layers[-1],name="TailBack",order=308,coords=over))

    # When the tail points directly at the viewer, show its rounded bend.
    def bend(p):
        d=("M354 1060 Q425 1020 500 1060 L499 1122 C493 1181 486 1245 432 1250 "
           "C377 1254 358 1181 354 1131Z")
        p.save()
        p.setClipPath(path(d))
        layer_path(p,d,gradient(354,1083,495,1127,"#c0addf","#e6def8","#e5dbf9","#b3a3d3"))
        for j in range(7):
            for i in range(5):
                x=347+i*41+20*(j%2)
                y=1048+32*j-max(0,j-2)**2*.9-abs(x-428)*.18
                light="#f7f4ff" if abs(x-428)<55 else "#dbd3ef"
                layer_path(p,f"M{x-21} {y} Q{x-20} {y+26} {x} {y+37} Q{x+20} {y+24} {x+22} {y} L{x+22} {y-13} L{x-18} {y-10}Z",
                           gradient(x-15,y-11,x+8,y+40,light,"#dfd7f5","#baa9db"))
                layer_path(p,f"M{x-21} {y} Q{x-20} {y+26} {x} {y+37} Q{x+20} {y+24} {x+22} {y}",None,"#bdacdc",1.45)
        p.restore()
        layer_path(p,d,None,"#392f46",4)
    def toward(x,y,a,r,t):
        reach,position=plan(a)
        open_=ramp(.82,.29,abs(reach))*ramp(118,143,a)
        h=ramp(1050,1248,y)
        u=position+(x-429)*(.55+.45*open_)-reach*(12+h*123)+r*(20+24*h)
        v=y+(r*14+t*24)*h-110*(1-open_)*h
        # Hide the extra rim within the unturned portion of the tail.
        return u,v,ramp(.23,.72,open_),316
    s.part("TailBend","Tail",290,(335,1010,186,259),bend,toward,
           ("Turn","TailRoot","TailTip"),step=31)
