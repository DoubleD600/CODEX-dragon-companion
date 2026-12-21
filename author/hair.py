"""Rounded crown, separate locks, bangs and rear mantle with delayed tips."""
from studio import *
from sheets import F,A,S,D,B

INK="#35313e"
LILAC="#ac99d3"


def hair(s):
    for key,label in (("HairBack","后发 · 发根"),("HairTip","后发 · 发尾"),("HairFront","刘海"),
                      ("HairL","侧发 · 左"),("HairR","侧发 · 右"),("Ahoge","呆毛"),("Tassel","流苏")):
        s.axes(key,NORMAL,0,label)
    back_hair(s)
    fringe(s)
    sidelocks(s)


def back_hair(s):
    def outer_locks(p):
        def shade(edge):
            layer_path(p,edge,gradient(197,639,255,1114,"#f7f5fc","#faf7ff","#f4f2fb","#d4caf0","#bdaee5"),INK,4.3)
        shade("M193 507 C174 569 132 657 83 645 Q107 670 161 641 Q121 737 180 773 "
              "C140 800 38 856 100 911 Q101 922 120 928 Q54 859 153 816 "
              "C116 865 99 923 118 949 Q96 997 135 1026 Q137 1063 102 1047 Q117 1076 149 1060 "
              "Q151 1071 137 1079 Q173 1092 196 1068 Q206 1092 233 1100 "
              "Q222 1115 202 1105 Q225 1129 257 1103 C320 1100 343 1028 336 963 L271 497Z")
        layer_path(p,"M174 635 C140 688 166 757 202 785 Q98 713 174 635Z","#d0c2ec")
        layer_path(p,"M196 806 Q120 899 145 946 C125 992 184 1029 156 1070 Q189 1058 196 1017 "
                   "Q197 1087 254 1088 C223 1046 291 996 280 923Z",
                   gradient(160,809,266,1077,"#f9f8ff","#fffaff","#e7ddf6","#bdaee5"))
        layer_path(p,"M195 1019 C195 1067 228 1101 266 1098 Q250 1081 252 1056 "
                   "C245 1083 193 1066 195 1019Z","#b2a3da")
        layer_path(p,"M219 692 C202 791 204 787 172 815 Q148 837 129 878 Q145 791 219 692Z","#ded5f5")
        d=("M130 963 Q130 1040 160 1040 Q234 1111 271 1004 L278 1028 "
           "Q244 1070 263 1094 Q208 1103 191 1063 Q159 1107 110 1056 L99 1011Z")
        s.paint(p,F,d)
    for far in (True,False):
        def wisp(p,far=far):
            if not far:
                p.translate(1000,0)
                p.scale(-1,1)
            outer_locks(p)
        def map_wisp(x,y,a,r,t,far=far):
            h=ramp(527,1093,y)
            b,d,k,_=view(a)
            side=-1 if far else 1
            if side*d<0:
                shift=track(b,0,126,247,261,171,57,27)+abs(k)*h*67
                alpha=1-ramp(48,63,b)+ramp(104,124,b)
            else:
                shift=track(b,0,-18,-38,-51,-44,-39,-27)-abs(k)*ramp(853,528,y)*14
                alpha=1
            u=x+d*shift+h*(r*18+t*h*45)
            return u,y-t*h*7*side,alpha
        s.part("HairCurl"+("R" if far else "L"),"Hair",88+int(far),
               (65 if far else 640,476,295,656),wisp,map_wisp,
               ("Turn","HairBack","HairTip"),s.head,step=34)
    crown=("M181 639 C173 440 304 267 487 284 C679 268 795 447 786 643 "
           "C770 776 779 776 798 869 Q812 999 724 1014 "
           "Q739 1062 652 1073 Q685 1119 642 1107 Q606 1110 585 1086 "
           "Q541 1127 471 1094 Q317 1134 286 1061 Q195 1038 217 965 "
           "C241 863 195 829 187 765 Q179 683 181 639Z")
    def dome(p):
        layer_path(p,crown,gradient(476,285,420,1073,"#f7f5fc","#f6f4fb","#f6f3fb","#d9cff2","#bdb0df"),INK,4.6)
        g=QRadialGradient(QPointF(473,530),254)
        g.setColorAt(0,QColor("#f8f6fb"))
        g.setColorAt(1,QColor("#f6f3fa"))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(QRectF(228,366,511,346))
        layer_path(p,"M375 338 Q425 284 471 307 Q416 306 375 338Z","#ece6f9")
        layer_path(p,"M693 415 C775 520 717 650 763 771 C741 668 783 496 693 415Z","#d9ceef")
        layer_path(p,"M206 644 Q204 738 232 768 Q201 678 214 558Z","#c6b9e5")
        layer_path(p,"M748 671 Q748 728 799 794 Q761 728 776 587 Q750 681 760 704Z","#e3dcf5")
    def mane_map(x,y,a,r,t):
        h=ramp(565,1101,y)
        b,d,k,_=view(a)
        side=abs(k)
        left=ramp(434,187,485+d*(x-485))
        # A cutaway gives the chin its own profile. Widen the cutaway
        # smoothly to keep its mesh from folding over the jaw.
        retreat=ramp(554,811,y)*left*track(b,0,58,140,151,28,0,0)
        u=(x-485)*(1+.02*side-.10*side*h)+485+k*(10+39*h)+d*retreat
        u+=h*(r*21+t*34*h)
        v=y+t*8*h*(x-480)/291+r*3*h
        return u,v
    s.part("HairMantle","Hair",132,(158,255,693,887),dome,mane_map,
           ("Turn","HairBack","HairTip"),s.head,step=37)
    def cape(p):
        d=("M320 485 C325 573 306 741 281 839 C267 890 225 929 249 993 "
           "Q257 1029 286 1046 Q301 1069 272 1063 Q298 1078 315 1059 "
           "Q339 1093 294 1100 Q344 1115 378 1082 Q390 1104 366 1111 "
           "Q400 1130 431 1101 Q447 1134 420 1129 Q476 1136 501 1108 "
           "Q540 1131 593 1118 Q577 1110 581 1091 Q614 1109 650 1095 "
           "Q630 1081 639 1051 Q659 1066 693 1049 C642 1053 680 993 707 942 "
           "C726 891 664 857 697 726 L682 513Z")
        layer_path(p,d,gradient(459,599,387,1114,"#f6f4fa","#f7f4fb","#f9f7ff","#e1d9f6"))
        # Leave a clean gutter inside the bottom curls. The outline on
        # the sheet belongs to the full-length lock only, never the crown.
        p.save()
        p.setClipPath(path(d))
        s.paint(p,B,"M330 521 L665 532 Q655 808 683 905 L637 982 L598 1009 "
                    "L562 1071 L535 1086 Q480 1108 428 1083 L392 1052 L343 1044 "
                    "Q309 1003 282 945 L302 813Z")
        p.restore()
        layer_path(p,"M273 879 Q239 977 302 1027 Q262 976 273 879Z","#ded5f3")
        layer_path(p,"M340 947 C330 1011 391 1059 364 1080 Q392 1058 369 1015Z","#e4dbf5")
        layer_path(p,"M492 978 Q455 1047 499 1106 Q473 1052 492 978Z","#e0d6f2")
        layer_path(p,"M613 881 C627 942 566 1047 626 1085 C578 1026 657 945 613 881Z","#dfd3ef")
        layer_path(p,"M282 1041 Q302 1069 272 1063 Q298 1078 315 1059 "
                   "Q339 1093 294 1100 Q344 1115 378 1082 Q390 1104 366 1111 "
                   "Q400 1130 431 1101 Q447 1134 420 1129 Q476 1136 501 1108 "
                   "Q540 1131 593 1118 Q577 1110 581 1091 Q614 1109 650 1095 "
                   "Q630 1081 639 1051 Q659 1066 693 1049 Q669 1052 670 1032",
                   None,"#645979",2.8)
    def sweep(x,y,a,r,t):
        h=ramp(563,1100,y)
        b,d,k,_=view(a)
        # Project the central pair along the curved back of the skull.
        # The outside of the mantle occludes the far edge while the parting
        # keeps travelling through both rear three-quarter views.
        reveal=ramp(84,145,b)
        lead=track(b,626,626,626,580,344,224,225)
        rim=track(b,772,772,772,778,807,782,755)
        depth=ramp(85,181,b)
        q=d*(x-490)
        # Preserve the local shape of the two curls around the seam.
        bridge=(.44+.56*depth)*76
        guide=np.array([-265,-76,0,76,265])
        def line(offset):
            return np.interp(q,guide,[lead,offset-bridge,offset,offset+bridge,rim])
        f=line(490+198*abs(k))
        lower=line(490+221*abs(k))
        px=f+(lower-f)*h
        u=490+d*(px-490)+(r*22+t*33*h)*h
        v=492+(y-492)*(.91+.09*reveal)+h*(t*(x-490)*.032+r*4)
        return u,v,ramp(83,104,b)
    s.part("HairCape","Hair",362,(219,456,525,705),cape,sweep,
           ("Turn","HairBack","HairTip"),s.head,step=32)
    curls(s)


# Order of fringe tips is never inverted. The low spikes follow their own
# controls below the rounded crown, with the far brow masked by the side lock.
STATIONS=[
  [189,243,290,333,351,386,436,466,491,527,534,576,632,649,688,713,748],
  [169,201,237,282,300,328,376,406,428,461,469,510,564,582,630,656,690],
  [177,192,206,228,241,254,294,318,340,364,373,412,469,486,514,539,562],
  [189,192,196,204,211,223,240,248,258,275,280,326,367,377,425,450,471],
  [174,176,180,184,187,193,204,208,212,218,224,237,256,260,283,308,329],
  [184,189,193,200,205,211,219,223,227,231,235,246,260,271,285,296,302],
  [186,191,198,204,209,215,222,227,231,235,241,254,268,277,291,307,319]]


def bang_coords(x,y,a):
    low=chart(x,STATIONS[0],a,STATIONS)
    high=(x-490)*track(a,1,.89,.76,.56,.40,.39,.38)+track(a,490,463,425,388,327,299,273)
    z=ramp(338,585,y)
    u=high*(1-z)+low*z
    left=np.interp(y,[302,350,385,424,475,557,629,712],[405,298,262,234,209,193,190,188])
    # The roots continue rotating even after the forehead goes into
    # profile. Compress the tips against the receding facial contour.
    side=ramp(80,135,a)
    edge=left+9*ramp(90,111,a)
    u-=side*(40-12*ramp(425,647,y))
    u=edge+np.maximum(u-edge,(.12-.09*side)*(u-edge))
    h=ramp(0,90,a)
    v=y-h*ramp(399,674,y)*(10+15*ramp(510,351,x))
    return u,v


def fringe(s):
    def bangs(p):
        d=("M203 544 Q237 406 370 337 Q458 306 519 314 Q645 319 699 464 "
           "L687 609 L687 654 Q662 624 649 601 Q649 633 632 649 "
           "Q644 645 581 542 L576 524 Q575 610 534 658 Q546 635 545 605 "
           "Q534 639 511 659 Q515 677 527 687 Q502 685 491 676 "
           "Q477 686 467 688 L476 672 Q454 659 438 631 Q442 655 453 674 "
           "Q395 636 386 540 Q366 583 351 654 Q337 627 334 599 "
           "Q325 637 291 672 Q206 655 203 544Z")
        layer_path(p,d,gradient(434,325,427,684,"#f7f5fc","#f8f6fd","#f7f3fc"))
        p.setClipRect(QRectF(185,289,489,415))
        s.paint(p,F,d)
    def drift(x,y,a,t):
        b,d,_,_=view(a)
        if d>0:
            u,v=bang_coords(x,y,b)
        else:
            # Reflect the projected guides, keeping the original UVs and
            # asymmetry of the fringe throughout the front crossing.
            u,v=bang_coords(982-x,y,b)
            start,_=bang_coords(x,y,0)
            opposite,_=bang_coords(982-x,y,0)
            u=982-u+(start+opposite-982)*ramp(44,0,b)
        z=ramp(406,677,y)
        return u+11*t*z,v+t*2*z,ramp(118,101,b)
    s.part("Fringe","Hair",460,(190,292,528,414),bangs,drift,
           ("Turn","HairFront"),s.cheek,step=25,xs=STATIONS[0],ys=(440,510,590,645,678))


def sidelocks(s):
    def near(p):
        d=("M602 381 C653 427 702 554 689 659 Q688 728 629 762 "
           "Q648 764 669 751 C664 793 617 814 630 861 Q639 904 699 901 "
           "Q650 887 691 830 C726 792 762 760 764 678 L750 513 Q698 405 602 381Z")
        layer_path(p,d,gradient(672,408,690,864,"#f7f5fc","#f6f3fa","#f8f6fc","#ece5f9"))
        # Reuse only strands visible on the base sheet; where the pendant
        # hides the strand a hand-drawn fill extends it up to the temple.
        p.save()
        p.setClipPath(path(d))
        s.paint(p,F,"M592 361 L750 434 L712 512 L683 548 L689 631 L684 659 "
                    "L700 694 L747 674 L751 746 L744 909 L596 927Z")
        p.restore()
        layer_path(p,"M602 381 C653 427 702 554 689 659 Q688 728 629 762 Q647 765 669 751",
                   None,LILAC,2.6)
        layer_path(p,"M669 751 C664 793 617 814 630 861 Q639 904 699 901 "
                   "Q650 887 691 830 Q751 777 759 720",None,INK,3.2)
        layer_path(p,"M659 794 Q701 771 718 724 Q710 768 659 794Z","#d8cef1")
        layer_path(p,"M677 832 Q638 891 685 899 Q622 894 677 832Z","#d8c9ea")
    # Root to tip in one mesh. No separate curl can detach and cross an
    # eye when the lock recedes behind the cheek. Handedness stays fixed.
    for side in (1,-1):
        def flow(x,y,a,f,side=side):
            b,d,_,_=view(a)
            h=ramp(598,878,y)
            k=ramp(382,652,y)
            if d*side>0:
                anchor,top=lock_path(b)
                width=track(b,1,1.05,1.17,1.35,1.17,1,.91)
                u=anchor*k+top*(1-k)+(x-689)*width
                u+=ramp(629,756,y)*ramp(688,625,x)*ramp(32,90,b)*24
                u-=ramp(736,891,y)*track(b,0,12,36,33,12,2,0)
                u+=h*track(b,0,2,0,1,18,39,42)
                v=y+47*ramp(94,138,b)*ramp(516,376,y)
                alpha=ramp(150,134,b)
                sway=1
            else:
                roll=ramp(27,77,b)
                anchor=track(b,689,731,737,761,764,760,760)
                top=track(b,689,694,683,682,682,682,682)
                width=track(b,1,.81,.54,.40,.40,.40,.40)
                u=anchor*k+top*(1-k)+(x-689)*width
                v=y-np.maximum(0,y-500)*(.69*roll)
                alpha=ramp(74,62,b)
                sway=1-.9*roll
            return 490+side*(u-490)+h*f*34*sway,v+h*f*6*sway,alpha
        s.part('LockNear' if side>0 else 'LockFar','Hair',491,(580,360,206,564),near,flow,
               ("Turn","HairL" if side>0 else "HairR"),s.cheek,step=19,ys=(556,658,749,819,880))
    temple(s)


def lock_path(b):
    return (track(b,689,630,515,425,284,190,148),
            track(b,689,649,569,481,382,294,260))


def curls(s):
    # Use the continuous turns of the locks on the profile drawing. They
    # remain in front of the base of the tail and behind the wings.
    def loop(p):
        d=("M666 538 Q771 527 785 673 Q774 754 807 797 "
           "C886 872 828 885 825 911 Q810 914 815 896 "
           "Q850 872 778 810 C847 909 885 940 861 996 "
           "Q850 1025 820 1024 Q782 1080 841 1064 "
           "Q799 1105 750 1073 Q747 1093 767 1110 "
           "Q722 1127 681 1075 Q688 1117 654 1101 "
           "C643 1074 608 1103 583 1064 Q560 1040 546 934 L559 637Z")
        layer_path(p,d,gradient(717,549,647,1050,"#f6f4fb","#f6f4fb","#f4f0fb","#ded5f7"))
        # The narrow return loop has a real hole between the two ribbons.
        layer_path(p,"M786 650 Q782 740 808 791 C862 850 857 884 825 907 Q809 905 814 896 "
                   "C840 869 814 846 778 810 C831 883 911 990 819 1026 Q797 1075 838 1066 "
                   "Q804 1103 750 1073 Q739 1099 766 1110 Q736 1126 697 1097",
                   None,INK,4)
        layer_path(p,"M784 756 Q787 825 836 880 Q795 845 770 799 Q750 754 762 683Z",
                   gradient(746,690,817,867,"#f7f5fc","#eeeafb","#e2d8f4"))
        layer_path(p,"M616 886 Q700 918 750 954 C754 988 706 1060 664 1050 Q690 1041 681 1008 "
                   "Q669 1043 605 1050 Q645 1027 612 978Z",gradient(742,960,591,1039,"#fbf9ff","#ded6f6","#b7a7d9"))
        s.paint(p,S,"M734 788 Q791 820 802 881 C824 909 900 965 847 1011 Q812 1032 819 1042 "
                "Q820 1071 838 1064 Q819 1094 752 1073 Q744 1101 767 1110 "
                "C719 1123 705 1096 679 1075 Q676 1094 649 1090 L604 1057 L592 1002 "
                "Q619 952 669 1000 Q673 934 730 946 L783 980 Q747 884 709 865Z")
        layer_path(p,"M688 1001 Q674 1049 635 1067 Q676 1056 688 1001Z","#c6b5e7")
    def map_loop(x,y,a,r,t):
        h=ramp(591,1091,y)
        b,d,_,_=view(a)
        u=x+track(b,36,21,3,-2,-7,-17,-11)
        return 490+d*(u-490)+h*(r*19+t*39*h),y+t*h*6*d,ramp(17,57,b)*ramp(150,115,b)
    s.part("HairSpiral","Hair",146,(526,514,355,627),loop,map_loop,("Turn","HairBack","HairTip"),s.head,step=29)


def temple(s):
    def profile(p):
        d=("M289 373 C207 425 154 595 216 665 Q206 635 211 588 Q215 651 261 676 "
           "Q245 649 247 623 Q256 678 286 681 Q259 668 283 598 Q302 534 326 493 L328 399Z")
        layer_path(p,d,gradient(233,416,244,661,"#f6f4fc","#faf7fe","#f1ecfa"))
        s.paint(p,S,d)
        layer_path(p,"M277 386 C207 435 154 595 216 665 Q206 635 211 588 Q215 651 261 676",
                   None,INK,3.3)
        layer_path(p,"M247 623 Q256 678 286 681 Q263 662 283 598",None,LILAC,2.3)
    def profile_flow(x,y,a,f):
        h=ramp(482,675,y)
        b,d,_,_=view(a)
        dx=track(b,59,39,23,0,-3,-16,-23)
        return 490+d*(x+dx-490)+f*7*h,y+h*5*ramp(65,108,b),ramp(57,72,b)*ramp(112,96,b)
    s.part("FringeSide","Hair",483,(156,348,197,361),profile,profile_flow,
           ("Turn","HairFront"),s.cheek,step=21)
    def inner(p):
        d=("M449 379 Q512 385 553 531 Q571 698 515 803 Q490 844 438 850 "
           "Q415 879 430 895 C379 873 418 819 427 761 L426 671Z")
        layer_path(p,d,gradient(522,440,457,897,"#f6f4fb","#f7f4fb","#f6f3fa","#ebdffa"))
        layer_path(p,"M460 849 Q536 796 544 686 C544 818 501 830 460 849Z","#d5c8f0")
        layer_path(p,"M432 898 Q393 880 426 836 Q387 880 432 898Z","#bcaae1")
        layer_path(p,"M421 875 Q420 857 442 842 Q504 828 522 766",None,"#6d5d88",2.3)
    def curtain(x,y,a,f):
        b,d,_,_=view(a)
        anchor,top=lock_path(b)
        k=ramp(415,653,y)
        h=ramp(612,873,y)
        xx=x-425+anchor*k+(top-37)*(1-k)-h*23*ramp(51,86,b)+h*32*ramp(112,143,b)
        return 490+d*(xx-490)+h*f*30,y+h*f*5,ramp(26,51,b)*ramp(151,131,b)
    side_detail(s,"HairTemple",485,(380,354,205,560),inner,curtain,s.cheek,24)
    def guard(p):
        d=("M329 376 C373 358 465 432 515 498 L516 730 Q448 833 438 905 "
           "C397 889 450 758 411 739 Q436 864 304 885 Q353 838 341 774 "
           "Q328 818 246 857 Q240 808 202 773 Q160 754 198 698 C210 582 223 469 329 376Z")
        layer_path(p,d,gradient(342,462,442,886,"#f6f4fb","#f6f4fa","#f8f5fc"))
        layer_path(p,"M296 499 C293 634 273 743 201 795 C279 757 313 677 296 499Z","#ded3f5")
    def veil(x,y,a,f):
        b,d,_,_=view(a)
        z=ramp(96,129,b)
        h=ramp(648,906,y)
        dx=track(b,294,294,294,244,31,-46,-77)
        u=x+dx+29*ramp(589,734,y)*ramp(97,115,b)+35*ramp(112,139,b)
        return 490+d*(u-490)+h*f*20,y-h*(76+15*z),ramp(78,90,b)*ramp(166,142,b)
    side_detail(s,"HairVeil",480,(168,352,369,565),guard,veil,s.head,35)


def side_detail(s,name,order,bounds,paint,motion,parent,step):
    # Two side-specific deformations share a painted surface. The visible
    # guide and its parent lock always have the same physical input.
    from dataclasses import replace
    def left(x,y,a,f):
        return motion(x,y,a,f) if a<=180 else (x,y,0.)
    def right(x,y,a,f):
        return motion(x,y,a,f) if a>180 else (x,y,0.)
    s.part(name,"Hair",order,bounds,paint,left,("Turn","HairL"),parent,step=step)
    s.layers.append(replace(s.layers[-1],name=name+'R',axes=("Turn","HairR"),coords=right))
