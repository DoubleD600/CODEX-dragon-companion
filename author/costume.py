"""The hem, shoulders, obi, boots and arms are separate from the wings and hair."""
from studio import *
from sheets import F,A,S,D,B
from dataclasses import replace
from dragon_companion.sleeves import outlines, HINGE
from flight import flight

INK="#372e41"


def shoulder(a,side):
    # One articulated shoulder per arm. The socket and the sleeve use the
    # same material point even at the two profile crossings.
    _,_,depth,lateral=view(a)
    return 500-60*depth+side*102*lateral,909+side*depth*9


def costume(s):
    for key,label in (('SkirtL','裙摆 · 左'),('SkirtR','裙摆 · 右'),
                      ('Step','重心'),('WingL','左翅'),('WingR','右翅'),('TailRoot','尾巴 · 根部'),
                      ('TailTip','尾巴 · 尖端')):
        s.axes(key,NORMAL,0,label)
    for key,label in (("L","左"),("R","右")):
        s.axes("Arm"+key,(-1,-.66,-.33,0,.33,.66,1),0,label+"手")
        s.axes("Elbow"+key,ZERO,0,label+"肘")
    skirt(s)
    boots(s)
    body(s)
    arms(s)
    flight(s)


def skirt(s):
    # Interior fabric forms a continuous backing behind the two moving trains.
    def lining(p):
        d=("M403 908 Q484 889 601 921 Q655 1054 718 1248 "
           "Q682 1284 598 1263 Q541 1269 496 1264 Q391 1283 277 1244 "
           "Q310 1099 403 908Z")
        layer_path(p,d,gradient(291,1084,704,1151,"#dbd2ec","#f2ecfa","#c3b7dd","#ddd4ec","#d6cce9"),INK,4)
        for x in (325,395,596,627):
            k=46 if x<500 else -54
            layer_path(p,f"M{x} 1249 L{x+k} 1042 L{x+18} 1251Z","#c8bcdf")
    def hang(x,y,a,sl,sr):
        _,_,k,c=view(a)
        h=ramp(969,1291,y)
        # The lining is behind the waist, following the hem in depth.
        phys=sl*ramp(-88,88,(x-500)*c)+sr*ramp(88,-88,(x-500)*c)
        return (500+(x-500)*(1-.56*abs(k))+k*(-56+119*h)+h*phys*23,
                y-h*34*abs(k)-h*19*ramp(.10,-1,c))
    s.part("Lining","Dress",158,(253,921,484,369),lining,hang,("Turn","SkirtL","SkirtR"),step=51)
    paths=[
       ("M399 962 L450 999 Q425 1040 442 1069 Q414 1078 396 1085 "
        "Q389 1094 400 1101 Q373 1116 375 1170 L357 1184 L357 1203 L341 1212 "
        "L328 1285 L234 1286 L204 1270 L214 1248 L264 1179 L241 1147 "
        "Q297 1075 343 1031Z"),
       ("M567 966 L631 1003 Q692 1069 774 1140 L759 1166 L801 1204 "
        "Q788 1226 768 1229 L797 1259 Q778 1286 673 1286 L667 1243 L657 1239 "
        "L654 1206 L644 1199 L632 1150 L592 1119 L604 1047Z")]
    for near in (False,True):
        i=int(near)
        def paint(p,i=i):
            d=paths[i]
            layer_path(p,d,gradient(444,982,498,1277,"#ebe3fb","#fffafd","#f7f4ff","#d7cbed"),INK,3.5)
            s.paint(p,F,d)
            # The sleeve covers this little wedge in the supplied view.
            if i:
                layer_path(p,"M610 1001 Q621 1007 696 1066 L662 1068 L637 1053Z","#f6f1fc")
            else:
                layer_path(p,"M341 1036 L390 978 L386 1003 Q365 1022 348 1056Z","#e9e2f9")
        def fall(x,y,a,v,i=i):
            _,_,k,c=view(a)
            side=1 if i else -1
            # Keep one mesh and one physical input on each hip. The train
            # arcs behind its own shoulder instead of swapping at the back.
            h=ramp(988,1268,y)
            trail=ramp(1006,1280,y)
            pivot=np.interp(y,(954,991,1056,1118,1180,1244,1290),
                           (578,599,640,677,710,723,733) if i else (405,409,380,333,307,284,265))
            spine=500+side*(91+114*trail)*c+k*(-56+124*trail)
            spine+=(pivot-500-side*(91+114*trail))*ramp(.28,1,c)
            # The far train passes behind the legs. At profile both folds
            # project to the same place; their depth remains unambiguous.
            near=k*side
            width=1-.73*max(0,-near)**2-.08*abs(k)
            width*=1+.10*ramp(0,-1,c)
            u=spine+(x-pivot)*width+v*36*h*h
            yy=y+h*(v*7*side-5*abs(k)-15*max(0,-c)-33*max(0,-near))
            return u,yy,1.,237 if near>=-.025 else 174
        s.part("Train"+("L" if i else "R"),"Dress",237,
               ((547 if i else 183),952,292,353),paint,fall,("Turn","SkirtL" if i else "SkirtR"),
               step=26,ys=(988,1044,1170,1268))
    # A short rear panel under the hair is separate from both long trains.
    def bustle(p):
        d=("M392 979 Q475 970 581 980 L633 1168 Q628 1192 583 1185 "
           "Q573 1201 547 1194 L540 1178 L523 1182 Q513 1192 502 1192 "
           "Q465 1192 447 1178 Q420 1192 378 1180 L347 1170Z")
        layer_path(p,d,gradient(490,1000,442,1208,"#d0c4ed","#eee6f8","#fffaff"),INK,3.2)
        p.save()
        p.setClipPath(path(d))
        s.paint(p,B,"M461 1119 L622 1114 L620 1180 Q539 1205 477 1187Z")
        for cx,w in ((382,15),(431,22),(531,14),(598,23)):
            layer_path(p,f"M{cx} 1089 Q{cx} 1145 {cx-w} 1192 L{cx-5} 1195Z","#e1d5f7")
        p.restore()
    def back(x,y,a,sl,sr):
        b,d,k,c=view(a)
        h=ramp(998,1199,y)
        u=500-56*k+(x-500)*(.43+.57*max(0,-c))+k*(66+18*h)
        return u+h*(sl+sr)*7,y,ramp(73,97,b)
    s.part('BackSkirt','Dress',231,(337,954,311,262),bustle,back,
           ("Turn","SkirtL","SkirtR"),step=32)


def boots(s):
    for near in (False,True):
        def boot(p,n=near):
            if n:
                d="M508 1082 L622 1091 L619 1208 L610 1241 L523 1241 L514 1210Z"
                region="M517 1180 Q581 1185 619 1174 L618 1208 L612 1223 L520 1224Z"
            else:
                d="M371 1049 L470 1046 L493 1152 L485 1223 L480 1243 L398 1244 L391 1212Z"
                region="M378 1116 L421 1075 L443 1098 L483 1149 L489 1219 L394 1220Z"
            layer_path(p,d,gradient(470,1085,484,1220,"#e9aea7","#ffede6","#fff6ef"),INK,4)
            s.paint(p,F,region)
        def step(x,y,a,k,n=near):
            _,_,depth,lateral=view(a)
            cx=568 if n else 441
            pivot=504.5-59*depth+(cx-504.5)*lateral
            h=ramp(1066,1294,y)
            reach=(1 if n else -1)*k
            shift=sin(radians(a))*(12 if n else 16)
            u=pivot+(x-cx)*(1-.018*abs(depth))+h*(reach*33-shift)
            v=y-h*(19*max(0,reach)+1.5*shift/14)
            return rot(u,v,pivot,1148,-reach*6)
        def depth_order(a,n=near):
            # Exchange depth while the boots are still apart. The complete
            # leg (shoe, cuff, flower) always travels on the same plane.
            return 209 if (a<=180)==n else 206

        def leg(x,y,a,k,fn=step,z=depth_order):
            return (*fn(x,y,a,k),1.,z(a))
        s.part("Boot"+("L" if near else "R"),"Body",209 if near else 206,
               (482 if near else 344,1025,174,238),boot,leg,("Turn","Step"),step=28)
        # One boot per leg, throughout the turn. The toe lengthens in
        # profile while the flower slides to the outside edge of the cuff.
        def shoe(p):
            d=("M497 1233 Q505 1227 520 1234 Q540 1222 552 1234 L574 1232 "
               "Q600 1223 602 1235 Q608 1253 600 1279 L590 1279 L585 1295 "
               "Q576 1306 518 1302 Q502 1302 505 1248 Q494 1242 497 1233Z")
            layer_path(p,d,"#f0eefd",INK,3.6)
            s.paint(p,B,d)
            layer_path(p,"M512 1294 Q550 1297 582 1292",None,"#9888bb",1.9)
        def shoe_move(x,y,a,k,n=near,fn=step,z=depth_order):
            _,d,depth,_=view(a)
            side=depth**2
            u=x-548
            # Roll the toes to the left, with the short raised heel behind.
            toe=ramp(1246,1283,y)
            tx=548+d*u
            u+=d*side*(ramp(1218,1252,y)*9-35*toe*ramp(567,505,tx))
            v=y-9*side*ramp(1280,1300,y)*ramp(552,565,tx)*ramp(578,567,tx)
            return (*fn((568 if n else 441)+u,v,a,k),1.,z(a)+1)
        s.part("Shoe"+("L" if near else "R"),"Body",210 if near else 207,
               (485,1211,135,103),shoe,shoe_move,("Turn","Step"),step=14,
               xs=(554,564,569,576),ys=(1247,1277,1295))
        def tie(p):
            d=("M416 1252 Q412 1238 428 1234 Q437 1215 457 1228 "
               "Q472 1226 474 1245 Q482 1259 466 1266 Q460 1283 445 1276 "
               "Q427 1279 425 1266 Q411 1264 416 1252Z")
            layer_path(p,d,"#fdfbff",INK,3.4)
            s.paint(p,F,d)
        def tie_move(x,y,a,k,n=near,fn=step,z=depth_order):
            b,_,side,_=view(a)
            taper=ramp(80,121,b)
            u=(x-445)*(1-.19*abs(side))*(1-taper*.8)-side*(32+11*taper)
            xx,yy=fn((568 if n else 441)+u,y+side*2,a,k)
            return xx,yy,ramp(122,109,b),z(a)+2
        s.part("BootFlower"+("L" if near else "R"),"Body",211 if near else 208,
               (402,1205,90,91),tie,tie_move,("Turn","Step"),step=15)


def body(s):
    def upper(p):
        d=("M461 812 Q505 791 542 809 L551 837 Q614 846 636 899 L597 968 "
           "L399 963 L367 892 Q386 842 447 840 L461 831Z")
        layer_path(p,d,gradient(480,798,510,943,"#e69188","#fff1e9","#fff6ef"),INK,4)
        layer_path(p,"M390 887 Q416 844 452 854 Q408 854 394 893Z","#ffdfd9")
    def bone(x,y,a):
        k=sin(radians(a))
        roll=ramp(95,119,view(a)[0])
        return 500-81*k+(x-500)*(1-.49*abs(k)),y+56*roll*ramp(902,800,y)
    s.part("Shoulders","Body",218,(344,772,313,203),upper,bone,step=29)
    # Front motifs follow an elliptic section through the dress. Each row
    # has its own radius and depth. Material beyond the visible tangent rolls
    # out of view, so the placket and collar cannot stay facing the viewer.
    def fabric(x,y,a):
        _,d,k,c=view(a)
        stops=(800,848,883,917,961,1007,1092,1186,1210)
        radius=np.interp(y,stops,[49,65,76,91,101,118,153,178,182])
        depth=np.interp(y,stops,[50,66,89,111,125,137,158,174,180])
        tangent=np.hypot(radius*c,depth*k)
        phase=np.arctan2(depth*abs(k),radius*c)
        azimuth=np.arcsin(np.clip(d*(x-499)/radius,-.99995,.99995))
        value=np.sin(np.clip(azimuth-phase,-pi*.5,pi*.5))
        # Subpixel gutter for triangles on the tangent.
        return 499-56*k+d*tangent*value+(x-499)*.012*abs(k)

    def side_panel(p):
        # Profile silhouette follows the side view on the supplied sheet.
        d=("M398 827 Q417 818 464 842 L504 918 Q522 1032 563 1148 "
           "Q484 1195 415 1177 Q381 1195 348 1182 Q320 1190 321 1179 "
           "Q290 1176 297 1164 Q266 1160 269 1143 L311 987 "
           "Q320 949 329 938 Q319 898 367 865Z")
        layer_path(p,d,gradient(326,892,494,1152,"#d6c9ec","#fefbff","#f5effc","#cbc0ed"),INK,3.4)
        p.save()
        p.setClipPath(path(d))
        s.paint(p,S,"M323 928 L345 876 L392 926 L412 939 L394 982 L353 962 L307 975Z")
        layer_path(p,"M408 911 C362 1000 382 1091 408 1167 Q356 1072 408 911Z","#e5daf8")
        layer_path(p,"M349 982 Q310 1076 289 1163 Q291 1107 349 982Z","#e7def9")
        layer_path(p,"M321 952 L323 933 Q333 952 403 939 Q354 962 321 952Z","#e2d9f8")
        p.restore()
    def side_fit(x,y,a):
        b,d,k,c=view(a)
        frac=abs(k)
        f=ramp(5,57,b)*ramp(157,95,b)
        u=443+(x-443)*(.38+.62*f)+.10*(y-980)*(1-f)
        # The near panel starts below the exposed shoulder and only fans
        # out at the lower hem, inside the corresponding train.
        shift=78*ramp(54,14,b)+77*min(0,c)
        return 499-56*k+d*(u-443+shift),y+7*(1-frac),ramp(23,48,b)*ramp(151,126,b)
    s.part('DressSide','Dress',233,(251,802,329,408),side_panel,side_fit,step=27)
    def embroidery(x,y,a):
        u,v,alpha=side_fit(x,y,a)
        return u,v,alpha*ramp(71,89,view(a)[0])
    s.part('SideRose','Dress',234,(310,1119,85,70),
           (S,"M316 1137 Q343 1111 378 1138 L381 1179 Q344 1186 315 1175Z"),
           embroidery,step=15)

    def underlay(p):
        d=("M436 875 L555 877 Q600 941 589 976 L630 1166 "
           "Q557 1183 493 1174 Q413 1190 374 1167 L416 958Z")
        layer_path(p,d,gradient(475,901,487,1190,"#cdc0ec","#fefbff","#ece6f8"),INK,3.)
    def seam(x,y,a):
        b,d,k,c=view(a)
        return 500-56*k+(x-500)*(.73+.18*abs(c)),y,ramp(7,40,b)
    s.part('DressLining','Dress',225,(360,857,282,339),underlay,seam,step=45)

    def bodice(p):
        d=("M461 818 L542 821 L547 835 L559 845 Q563 892 581 916 L589 958 "
           "L626 1028 L621 1108 L639 1167 Q607 1195 578 1180 Q546 1191 496 1162 "
           "L491 1151 L467 1144 L464 1123 L445 1115 L439 1055 L399 1017 L415 909 "
           "Q446 840 461 838Z")
        layer_path(p,d,gradient(546,853,462,1163,"#cec1f1","#fbf8ff","#fcf7ff","#f8f6fc"),INK,3)
        # The painted sheet already contains a belt. Keep only the cloth
        # under the jewellery, otherwise the pendants appear twice in a turn.
        cloth=path(d).subtracted(path("M381 948 L456 946 Q492 966 520 949 L615 939 "
            "L656 1119 L569 1132 L551 1081 L511 1080 L508 1032 L398 1015Z"))
        s.paint(p,F,cloth)
        p.save()
        p.setClipPath(path(d))
        layer_path(p,"M409 944 Q487 1019 598 932 Q507 1027 409 944Z","#eae1f9")
        layer_path(p,"M435 1002 Q492 1097 547 1147 Q483 1094 435 1002Z","#e4d9f3")
        p.restore()
    def wrap(x,y,a,v):
        low=ramp(962,1166,y)
        b,d,k,_=view(a)
        inside=ramp(42,75,b)*low
        u=fabric(x,y,a)+v*14*low+d*7*inside
        return u,y+low*(v*4+3*abs(k))-inside*25,ramp(83,61,b)
    s.part("Dress","Dress",251,(387,802,264,401),bodice,wrap,("Turn","SkirtL"),step=18,
           xs=(413,458,499,542,585),ys=(825,864,908,956,997,1100))
    def cord(p):
        layer_path(p,"M415 983 Q492 1024 572 1026",None,"#403354",7.4)
        layer_path(p,"M415 983 Q492 1024 572 1026",None,"#efe7fc",3.6)
    def drape(x,y,a):
        b,d,k,c=view(a)
        u=499-56*k+(x-499)*c-(83+38*ramp(81,0,abs(x-499)))*k
        return u,y+abs(k)*5,ramp(106,84,b)
    s.part("FlowerBelt","Dress",262,(396,963,212,82),cord,drape,step=18)
    for sign in (-1,1):
        def rose(p,sign=sign):
            d=(("M391 989 Q396 954 423 955 Q458 966 448 993 L430 1022 L405 1017 "
                "L374 1091 L345 1094 L358 1056Z") if sign<0 else
               ("M524 1017 L536 986 Q551 938 596 962 Q620 989 610 1016 L628 1038 "
                "L626 1073 L594 1067 L597 1125 L570 1124 L576 1045 L568 1074 "
                "L548 1074 L523 1072 L518 1056 L518 1028Z"))
            s.paint(p,F,d)
        def rotate(x,y,a,sign=sign):
            b,d,k,c=view(a)
            cx=574 if sign>0 else 419
            where=499-56*k+(cx-499)*c-83*k
            depth=c*.74+sign*k*.68
            u=where+(x-cx)*(.42+.58*ramp(-.16,.67,depth))
            u+=k*ramp(998,1110,y)*14
            return u,y+abs(k)*7+sign*k*4,ramp(-.24,.23,depth)
        s.part("Waist"+("L" if sign>0 else "R"),"Dress",263,
               ((510 if sign>0 else 331),931,138,208),rose,rotate,step=20)


def arms(s):
    patterns=outlines()
    for index in (0,1):
        def sleeve(p,i=index):
            layer_path(p,patterns[i],"#f1eafe",INK,3.9)
            s.paint(p,F,patterns[i])
        ident="L" if index else "R"
        x0,y0=HINGE[index]
        side=1 if index else -1

        def socket(p,x0=x0):
            p.save()
            p.translate(x0,0)
            layer_path(p,"M-31 909 Q-32 861 -14 856 Q22 843 29 889 L26 923 "
                       "Q-2 937 -29 925Z",gradient(0,856,0,930,"#ffdccd","#fff3ec","#ffebdf"))
            p.restore()

        def connect(x,y,a,x0=x0,side=side):
            cx,cy=shoulder(a,side)
            # Bind the top to the clavicle, the lower rim to the sleeve pin.
            blend=ramp(853,909,y)
            top=500-60*sin(radians(a))+.82*(cx-500+60*sin(radians(a)))
            return top+(cx-top)*blend+x-x0,y+(cy-909)*blend,ramp(-.55,-.25,side*sin(radians(a)))

        s.part("Socket"+ident,"Sleeves",256,(x0-38,839,76,107),socket,connect,
               xs=(x0,),ys=(909,),step=19)

        def lift(x,y,a,arm,flex,side=side,x0=x0):
            b,_,depth,lateral=view(a)
            cx,cy=shoulder(a,side)
            angle=side*((1-lateral)*34-arm*96*ramp(111,47,b))
            fold=flex*ramp(911,1016,y)*ramp(106,57,b)
            u=cx+(x-x0)-fold*34*side+side*20*abs(depth)*ramp(914,1029,y)*lateral
            v=cy+(y-909)-fold*42
            u,v=rot(u,v,cx,cy,angle)
            # Let the hands tuck under the rear hair on the way to the back.
            return u+side*62*ramp(129,176,b)*ramp(913,1051,y),v

        # A single opaque sleeve behind the bodice, plus its identical front
        # surface. Only the small overlap at the seam changes occlusion.
        s.part("Arm"+ident,"Sleeves",154,
               (553 if index else 249,866,207,218),sleeve,lift,
               ("Turn","Arm"+ident,"Elbow"+ident),step=25,xs=(x0,),ys=(909,))
        def surface(x,y,a,arm,flex,fn=lift,side=side):
            b,_,k,_=view(a)
            u,v=fn(x,y,a,arm,flex)
            return u,v,ramp(-.31,-.17,k*side)*ramp(154,139,b)
        s.layers.append(replace(s.layers[-1],name="Sleeve"+ident,order=318,coords=surface))
