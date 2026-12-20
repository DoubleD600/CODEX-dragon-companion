"""The hem, shoulders, obi, boots and arms are separate from the wings and hair."""
from studio import *
from sheets import F,A,S,D,B
from dragon_companion.sleeves import outlines
from flight import flight

INK="#372e41"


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
        d=("M378 949 L611 953 Q653 1032 710 1263 C624 1285 545 1267 496 1271 "
           "Q407 1281 281 1268 C296 1183 336 1035 378 949Z")
        layer_path(p,d,gradient(291,1084,704,1151,"#dbd2ec","#f2ecfa","#c3b7dd","#ddd4ec","#d6cce9"),INK,4)
        for x in (325,395,596,627):
            k=46 if x<500 else -54
            layer_path(p,f"M{x} 1260 L{x+k} 1042 L{x+18} 1266Z","#bdb0d7")
    def hang(x,y,a,sl,sr):
        k=sin(radians(a))
        h=ramp(969,1291,y)
        return (490+(x-500)*(1-.3*k)-k*16+h*(sl*ramp(403,555,x)+sr*ramp(555,403,x))*24,y-h*3*k)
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
            h=ramp(990,1273,y)
            if i:
                waist=track(a,584,538,503,416,377,314,273)
                hem=track(a,582,484,415,352,300,237,199)
                width=track(a,1,1.02,1.08,1.1,.87,.73,.67)
                u=x-582
            else:
                waist=track(a,418,375,358,350,463,577,633)
                hem=track(a,418,418,429,473,586,709,762)
                width=track(a,1,.87,.73,.61,.44,.57,.74)
                u=x-418
            # Both trains meet the rear skirt out of sight, behind the legs.
            xx=waist+(hem-waist)*h+width*u
            if i:
                xx+=ramp(84,177,a)*h*102
            xx+=h*(.44+.56*h)*v*41
            yy=y+h*(v*(8 if i else -8)-2.5*sin(radians(a)))
            if i:
                # Fold the outer train up under the bustle as the near heel
                # comes into sight. Fabric never dissolves across the feet.
                tuck=ramp(98,133,a)
                xx+=(377+(x-610)*.38-xx)*tuck
                yy-=h*119*tuck
                return xx,yy,ramp(145,132,a)
            return xx,yy
        s.part("Train"+("L" if i else "R"),"Dress",239 if i else 162,
               ((547 if i else 183),952,292,353),paint,fall,("Turn","SkirtL" if i else "SkirtR"),step=34)
    # Back of the dress is visible between the moving ends of the hair.
    def bustle(p):
        d=("M352 1068 L573 1062 Q626 1050 668 1104 L749 1176 Q754 1184 720 1206 "
           "L747 1254 Q703 1283 645 1272 L635 1236 L618 1202 L608 1191 "
           "Q582 1209 548 1199 L548 1179 L531 1182 L526 1191 Q490 1198 446 1177 "
           "Q421 1186 396 1179 Q366 1194 338 1178 L339 1144Z")
        layer_path(p,d,gradient(490,995,442,1208,"#d0c4ed","#eee6f8","#fffaff"),INK,3.4)
        p.save()
        p.setClipPath(path(d))
        s.paint(p,B,"M489 1140 L624 1112 L701 1082 L748 1179 L727 1229 L746 1260 "
                   "Q701 1275 654 1276 L640 1237 L608 1194 Q543 1207 474 1162Z")
        layer_path(p,"M384 1095 Q380 1154 366 1188 L375 1189 Q393 1152 384 1095Z","#ded4f0")
        layer_path(p,"M429 1129 Q440 1156 446 1177 Q446 1155 429 1129Z","#ddd4f1")
        p.restore()
        layer_path(p,"M338 1178 Q366 1194 396 1179 Q421 1186 446 1177 Q490 1198 526 1191 "
                   "L531 1182 L548 1179 L548 1199",None,INK,3.1)
    def back(x,y,a,v):
        u=track(a,72,103,138,134,62,26,0)
        shrink=track(a,.60,.57,.55,.58,.78,.9,1)
        h=ramp(1023,1264,y)
        unfold=ramp(97,133,a)
        xx=378+(x-378)*shrink+u+h*v*36
        hem=ramp(1055,1176,y)
        spread=track(a,0,0,0,25,140,82,0)*ramp(580,338,x)
        return (430+(xx-430)*(.55+.45*unfold)-spread,
                y+5*h*v-(80*h-9*hem)*(1-unfold),ramp(84,100,a))
    s.part('BackSkirt','Dress',231,(200,943,575,357),bustle,back,("Turn","SkirtR"),step=39)
    def silk(p):
        d=("M237 1056 L377 1057 L394 1139 L391 1189 L366 1199 L349 1223 L321 1269 "
           "Q291 1277 267 1271 L267 1285 Q219 1283 182 1252 L201 1210 L179 1180Z")
        layer_path(p,d,"#f8f4fc",INK,3.1)
        s.paint(p,D,d)
    def swish(x,y,a,v):
        h=ramp(1066,1286,y)
        dx=track(a,200,200,163,127,51,35,42)
        unfold=ramp(91,127,a)
        xx=388+(x+dx-388)*(.21+.79*unfold)
        return xx+h*h*v*29,y-h*5*v-h*64*(1-unfold),ramp(74,88,a)
    s.part('TrainRear','Dress',188,(154,1040,265,262),silk,swish,("Turn","SkirtL"),step=32)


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
            pivot=track(a,568,534,488,424,385,399,428) if n else track(a,441,405,380,427,469,526,548)
            cx=568 if n else 441
            h=ramp(1066,1294,y)
            reach=(1 if n else -1)*k
            shift=sin(radians(a))*(12 if n else 16)
            u=pivot+(x-cx)*(1-.018*sin(radians(a)))+h*(reach*33-shift)
            v=y-h*(19*max(0,reach)+1.5*shift/14)
            return rot(u,v,pivot,1148,-reach*6)
        s.part("Boot"+("L" if near else "R"),"Body",209 if near else 206,
               (482 if near else 344,1025,174,238),boot,step,("Turn","Step"),step=28)
        # One boot per leg, throughout the turn. The toe lengthens in
        # profile while the flower slides to the outside edge of the cuff.
        def shoe(p):
            d=("M497 1233 Q505 1227 520 1234 Q540 1222 552 1234 L574 1232 "
               "Q600 1223 602 1235 Q608 1253 600 1279 L590 1279 L585 1295 "
               "Q576 1306 518 1302 Q502 1302 505 1248 Q494 1242 497 1233Z")
            layer_path(p,d,"#f0eefd",INK,3.6)
            s.paint(p,B,d)
            layer_path(p,"M512 1294 Q550 1297 582 1292",None,"#9888bb",1.9)
        def shoe_move(x,y,a,k,n=near,fn=step):
            side=sin(radians(a))**2
            u=x-548
            # Roll the toes to the left, with the short raised heel behind.
            toe=ramp(1246,1283,y)
            u=u+side*(ramp(1218,1252,y)*9-35*toe*ramp(567,505,x))
            v=y-9*side*ramp(1280,1300,y)*ramp(552,565,x)*ramp(578,567,x)
            return fn((568 if n else 441)+u,v,a,k)
        s.part("Shoe"+("L" if near else "R"),"Body",210 if near else 207,
               (485,1211,135,103),shoe,shoe_move,("Turn","Step"),step=14,
               xs=(554,564,569,576),ys=(1247,1277,1295))
        def tie(p):
            d=("M416 1252 Q412 1238 428 1234 Q437 1215 457 1228 "
               "Q472 1226 474 1245 Q482 1259 466 1266 Q460 1283 445 1276 "
               "Q427 1279 425 1266 Q411 1264 416 1252Z")
            layer_path(p,d,"#fdfbff",INK,3.4)
            s.paint(p,F,d)
        def tie_move(x,y,a,k,n=near,fn=step):
            side=sin(radians(a))
            taper=ramp(80,121,a)
            u=(x-445)*(1-.19*side)*(1-taper*.8)-side*(32+11*taper)
            xx,yy=fn((568 if n else 441)+u,y+side*2,a,k)
            return xx,yy,ramp(122,109,a)
        s.part("BootFlower"+("L" if near else "R"),"Body",211 if near else 208,
               (402,1205,90,91),tie,tie_move,("Turn","Step"),step=15)


def body(s):
    def upper(p):
        d=("M461 812 Q505 791 542 809 L551 837 Q614 846 636 899 L597 968 "
           "L399 963 L367 892 Q386 842 447 840 L461 831Z")
        layer_path(p,d,gradient(480,798,510,943,"#e69188","#fff1e9","#fff6ef"),INK,4)
        s.paint(p,F,"M380 894 Q395 842 443 843 L557 843 Q596 840 624 897 L582 921 L404 907Z")
    def bone(x,y,a):
        center=track(a,500,459,420,415,409,438,480)
        return center+(x-496)*(1-.38*sin(radians(a))),y
    s.part("Shoulders","Body",218,(344,772,313,203),upper,bone,step=29)
    def bodice(p):
        d=("M461 818 L542 821 L547 835 L559 845 Q563 892 581 916 L589 958 "
           "L626 1028 L621 1108 L639 1167 Q607 1195 578 1180 Q546 1191 496 1162 "
           "L491 1151 L467 1144 L464 1123 L445 1115 L439 1055 L399 1017 L415 909 "
           "Q446 840 461 838Z")
        layer_path(p,d,gradient(546,853,462,1163,"#cec1f1","#fbf8ff","#fcf7ff","#f8f6fc"),INK,3)
        s.paint(p,F,d)
    def wrap(x,y,a,v):
        low=ramp(911,1166,y)
        c=track(a,498,446,390,348,326,382,448)
        w=track(a,1,.98,.97,.93,.74,.54,.54)
        u=c+(x-498)*w-33*low*sin(radians(a))+v*19*low
        return u,y+low*(v*4+4*sin(radians(a))),ramp(141,110,a)
    s.part("Dress","Dress",251,(387,802,264,401),bodice,wrap,("Turn","SkirtL"),step=27)
    def band(p):
        d=("M391 989 Q396 954 423 955 Q458 966 448 993 L523 1017 L536 986 "
           "Q551 938 596 962 Q620 989 610 1016 L628 1038 L626 1073 L594 1067 "
           "L597 1125 L570 1124 L576 1045 L568 1074 L548 1074 L523 1072 L518 1056 "
           "L518 1028 L443 1005 L430 1022 L405 1017 L374 1091 L345 1094 L358 1056Z")
        s.paint(p,F,d)
    def belt(x,y,a):
        c=track(a,497,441,383,353,332,331,365)
        w=track(a,1,.90,.8,.66,.48,.38,.36)
        return c+(x-497)*w,y+5*sin(radians(a)),ramp(126,107,a)
    s.part("FlowerBelt","Dress",263,(330,927,311,217),band,belt,step=25)


def arms(s):
    patterns=outlines()
    for index in (0,1):
        def sleeve(p,i=index):
            layer_path(p,patterns[i],"#f1eafe",INK,3.9)
            s.paint(p,F,patterns[i])
        def lift(x,y,a,arm,flex,i=index):
            # Roll the short sleeve down to the profile, then move it
            # behind the back mantle. The hand pivots at the shoulder.
            x0=602 if i else 398
            cx=track(a,603,570,505,463,326,262,310) if i else track(a,398,360,341,389,525,635,674)
            cy=track(a,909,905,908,920,924,923,919)
            drop=track(a,0,9,21,31,39,47,47) if i else track(a,0,-5,-15,-36,-41,-42,-38)
            k=(1 if i else -1)*arm
            angle=drop-k*96*ramp(126,51,a)
            fold=flex*ramp(911,1016,y)*ramp(109,61,a)
            u=cx+(x-x0)-fold*(34 if i else -34)
            v=cy+(y-909)-fold*42
            u,v=rot(u,v,cx,cy,angle)
            if i:
                return u,v,ramp(176,146,a)
            return u,v,ramp(91,67,a)
        ident="L" if index else "R"
        s.part("Arm"+ident,"Sleeves",318 if index else 258,
               (553 if index else 249,866,207,218),sleeve,lift,("Turn","Arm"+ident,"Elbow"+ident),step=25)
