"""Contour key art, individual eyes and expression pieces. No horizontal head scaling."""
from studio import *
from sheets import F,S,A,D,WF,WS

# Each arc has identical topology. Stations are independent drawings of the
# temple, cheek, nose, jaw and chin. Winding goes from far temple to near temple.
PROFILE=np.array([
    # front
    [(276,427),(265,535),(269,601),(295,679),
     (299,697),(306,722),(314,741),
     (319,758),(322,775),(328,784),
     (342,810),(418,825),(485,825),
     (567,825),(641,811),(655,786),
     (688,727),(730,599),(715,431)],
    # first three quarters
    [(227,437),(232,572),(243,631),(261,686),
     (269,709),(275,724),(277,744),
     (278,753),(276,760),(281,770),
     (291,802),(360,817),(425,817),
     (498,817),(542,801),(557,773),
     (593,712),(609,621),(606,437)],
    # profile, use the little nose bulge of the side drawing
    [(235,435),(233,535),(253,617),(260,680),
     (263,701),(263,712),(252,716),
     (239,721),(240,749),(249,769),
     (264,800),(318,817),(366,817),
     (410,817),(451,804),(466,779),
     (503,726),(490,533),(464,427)],
    # a sliver of cheek between temple and hair
    [(181,449),(164,515),(171,608),(184,674),
     (190,690),(190,701),(184,716),
     (177,726),(181,748),(188,758),
     (196,773),(218,787),(243,788),
     (265,788),(285,779),(306,745),
     (346,670),(355,522),(355,447)],
    [(229,479),(205,537),(212,635),(220,686),
     (224,696),(224,707),(220,720),
     (218,731),(219,742),(222,753),
     (230,767),(244,773),(264,775),
     (289,777),(307,763),(321,739),
     (345,692),(355,543),(351,444)]
],dtype=float)
# texture-space arc positions for three separate Beziers around the nose.
ARC=[0,270,334,389,571,754,1140]


def contour(t,a):
    anchors=track(a,*PROFILE)
    seg=np.clip(np.searchsorted(ARC,t,side="right")-1,0,5)
    q=np.interp(t,ARC,range(7))
    k=(q-seg)[:,None]
    p,b,c,d=(anchors[seg*3+i] for i in range(4))
    return ((1-k)**3*p + 3*(1-k)**2*k*b + 3*(1-k)*k**2*c + k**3*d).T


def face(x,y,a):
    b,d,_,_=view(a)
    if d>0:
        return jaw(x,y,b)
    # Reverse the contour parameter, not the triangle winding. Ease the
    # second cheek back to its exact, asymmetric front drawing at the seam.
    u,v,alpha=jaw(1140-x,y,b)
    front=jaw(x,y,0)
    other=jaw(1140-x,y,0)
    keep=ramp(42,0,b)
    return 980-u+(front[0]+other[0]-980)*keep,v+(front[1]-other[1])*keep,alpha


def jaw(x,y,a):
    u,v=contour(x,a)
    before=contour(x-.1,a)
    after=contour(x+.1,a)
    tx,ty=after-before
    norm=np.maximum(.00001,np.hypot(tx,ty))
    # Constant ink thickness at the rim, even on the side-view nose.
    dist=np.maximum(y-247,0)-8
    u+=dist*(-ty)/norm
    v+=dist*tx/norm
    s=np.minimum(y/247,1)
    cx=track(a,496,419,351,243,266)
    u=cx+(u-cx)*s
    v=419+(v-419)*s
    u+=ramp(94,124,a)*ramp(423,187,u)*(123*ramp(680,450,v)+48*ramp(106,119,a))
    u+=ramp(405,221,u)*ramp(642,407,v)*63*ramp(0,39,a)
    return u,v,ramp(123,116,a)


def paint_face(p):
    p.fillRect(QRectF(0,0,1140,257),gradient(0,0,0,256,
               "#f7c0b4","#ffebdf","#fff4ee","#fff5ef","#ffefe7"))
    p.fillRect(QRectF(0,253,1140,4),gradient(0,0,1140,0,"#342633","#552935","#442335"))


def eye_site(a,near):
    b,d,_,_=view(a)
    if d>0:
        return eye_arc(b,near)
    x,y,w,h=eye_arc(b,not near)
    _,y0,w0,h0=eye_arc(0,near)
    _,ym,wm,hm=eye_arc(0,not near)
    front=ramp(43,0,b)
    return 980-x,y+(y0-ym)*front,w+(w0-wm)*front,h+(h0-hm)*front


def eye_arc(a,near):
    # (lash center x, iris center y, lash width, aperture height)
    if near:
        return (track(a,620,532,438,353,265,218,218),
                track(a,696,694,691,679,672,671,673),
                track(a,152,149,139,121,86,73,64),
                track(a,112,112,113,113,105,100,100))
    fold=ramp(39,64,a)
    return (track(a,360,343,321,298,267,255,247,229,209,206,211,215,216),
            track(a,702,696,692,686,674,671,673),
            track(a,145,112,70,55,44,38,38)*(1-.97*fold),
            track(a,110,108,103,100,97,94,92)*(1-.59*fold))


def eyes(s,near):
    ident='L' if near else 'R'
    eyecode='Eye'+ident+'Open'
    s.axes(eyecode,(0,.10,.64,1),1,'睁眼 '+ident)
    def visibility(a):
        b,d,_,_=view(a)
        return ramp(116,109,b) if near==(d>0) else ramp(64,60,b)

    x0,y0,w0,h0=eye_site(0,near)
    cx=602 if near else 391
    cy=696 if near else 702
    def place(x,y,a):
        px,py,w,h=eye_site(a,near)
        u=px+(x-x0)*w/w0
        v=py+(y-y0)*h/h0
        b,d,_,_=view(a)
        if near!=(d>0):
            u+=d*ramp(33,49,b)*ramp(634,754,y)*5
        return u,v

    def iris(x,y,a,op,gx,gy,dew):
        wx=ramp(76,35,abs(x-cx))*ramp(61,24,abs(y-cy))
        # Narrow pupils a little at the temple, with a fixed-height aperture.
        b,d,_,_=view(a)
        thin=.34*ramp(44,91,b) if near==(d>0) else .14*ramp(0,52,b)
        x=x+wx*(gx*9.3-(x-cx)*thin)
        y=y-gy*5.0*wx
        y=cy+(y-cy)*op+10*(1-op)
        u,v=place(x,y,a)
        return u,v,visibility(a)*ramp(0,.1,op)*(1-dew)
    if near:
        outline=("M548 663 Q555 645 577 639 Q596 624 622 630 L639 644 L661 642 "
                 "Q658 650 698 662 L681 680 Q653 753 606 746 Q555 749 548 696 "
                 "Q548 676 562 664 L548 675 L559 657Z")
        bx=530
    else:
        outline=("M291 674 Q307 669 313 656 Q328 652 344 647 L350 653 Q366 627 412 638 "
                 "L431 658 L421 658 L435 677 L425 672 Q440 737 409 750 Q351 770 317 715Z")
        bx=279
    def paint(p):
        s.paint(p,F,outline)
    s.part('Eye'+ident,'Eyes',414,(bx,619,182,149),paint,iris,
           ("Turn",eyecode,"EyeBallX","EyeBallY","Depleted"),s.cheek,
           step=16,xs=[cx-39,cx,cx+39],ys=[643,662,cy,740])
    def glint(p):
        layer_path(p,"M19 2 Q20 15 34 18 Q21 20 19 36 Q16 20 3 18 Q16 14 19 2Z",
                   gradient(17,4,21,34,"#ffffff","#fff7cf","#ffcc79"),"#fffaff",2.1)
    def shine(x,y,a,op,amount,dew):
        px,py=place(cx+(x-18)*(.73+amount*.27),cy+(y-18)*op+6,a)
        return px,py,visibility(a)*ramp(0.28,.98,op)*amount*(1-dew)
    s.part('EyeLight'+ident,'Eyes',415,(0,0,37,39),glint,shine,
           ("Turn",eyecode,"Shine","Depleted"),s.cheek,step=24)
    def lash(p):
        layer_path(p,"M5 18 Q56 2 111 18 Q122 20 133 12 Q126 28 116 28 Q64 14 6 26Z",
                   "#432134","#532335",1.4)
        layer_path(p,"M106 22 Q122 17 123 8 Q126 20 119 24Z","#4b2230")
    def closed(x,y,a,op,smile,dew):
        u=(x-68)*(1 if near else -1)
        px,py,w,h=eye_site(a,near)
        return (px+u*w*.0067,py+12+(y-19)+(.95-smile*2.2)*(15-15*(u/62)**2),
                (1-dew)*visibility(a)*ramp(.1,0,op))
    s.part('Eyelid'+ident,'Eyes',418,(0,0,139,36),lash,closed,
           ("Turn",eyecode,"EyeLSmile" if near else "EyeRSmile","Depleted"),s.cheek,step=13)
    def brow(p):
        layer_path(p,"M5 20 Q56 1 111 20",None,"#a998d2",3)
    def eyebrow(x,y,a,b):
        px,py,w,h=eye_site(a,near)
        t=(x-58)*(1 if near else -1)
        v=(py-124)+(y-14)+b*t*.29
        return px+t*w/146,v,visibility(a)
    s.part("Eyebrow"+ident,"Eyes",409,(0,0,117,36),brow,eyebrow,("Turn","Brow"),s.cheek,step=21)
    # White ovals are a separate expression, sampled from the second reference.
    if near:
        d="M542 593 Q592 565 654 584 L697 606 Q668 622 655 648 Q566 672 546 627Z"
        rect=(536,566,170,103); mx,my=618,619
    else:
        d="M302 616 L325 597 Q357 578 422 583 Q462 599 438 642 Q401 670 350 657 Q321 647 302 616Z"
        rect=(294,572,162,100);mx,my=379,621
    def empty_eye(x,y,a,dew):
        px,py,w,h=eye_site(a,near)
        k=w/w0
        return px+(x-mx)*k,py+(y-my)*h/h0-6,visibility(a)*dew
    s.part("EyeEmpty"+ident,"Eyes",417,rect,(WF,d),empty_eye,
           ("Turn","Depleted"),s.cheek,step=17)
    def pink(p):
        g=QRadialGradient(QPointF(61,35),55)
        g.setColorAt(0,QColor(254,128,112,141))
        g.setColorAt(.69,QColor(252,162,141,74))
        g.setColorAt(1,QColor(255,155,130,0))
        p.translate(61,35);p.scale(1,.62);p.translate(-61,-35)
        p.fillRect(QRectF(1,-21,120,112),g)
        for i in range(3):
            u=49+i*9
            layer_path(p,f"M{u} 42 L{u+6} 26",None,"#fbac9c",2)
    def cheek(x,y,a,b):
        px,py,w,h=eye_site(a,near)
        angle,d,_,_=view(a)
        inside=ramp(119,86,angle) if near==(d>0) else ramp(48,29,angle)
        return px+(x-60)*w/w0,py+62+y-35,(.43+.56*b)*visibility(a)*inside
    s.part("Blush"+ident,"Face",402,(0,0,122,70),pink,cheek,("Turn","Cheek"),s.cheek,step=21)


def mouth_xy(a):
    b,d,_,_=view(a)
    return (493+d*(track(b,493,418,335,278,223,221,221)-493),
            track(b,783,777,776,775,766,762,762))


def lips(s):
    def lip(p):
        layer_path(p,"M8 15 Q32 7 56 15 C54 34 48 42 33 42 Q10 42 8 15Z",
                   gradient(32,12,32,42,"#903957","#de687b","#ffa3a3"),"#a04a5c",2.3)
        layer_path(p,"M15 15 Q19 17 24 15 L19 24Z","#fff9ec")
    def open_lip(x,y,a,op,smile,dew):
        cx,cy=mouth_xy(a)
        a=view(a)[0]
        nx=x-32
        sy=cy+op*(y-21)-smile*8*(nx/24)**2
        sx=cx+nx*(.37+op*.63+.43*abs(smile))*track(a,1,.90,.58,.45,.45)
        return sx,sy,op*ramp(110,90,a)*(1-dew)
    def resting(x,y,a,op,smile,dew):
        cx,cy=mouth_xy(a)
        a=view(a)[0]
        nx=x-32
        sy=cy+(y-19)-smile*15*(nx/27)**2+smile*3
        sx=cx+nx*(.25+.53*abs(smile))*track(a,1,.95,.68,.62,.62)
        return sx,sy,(1-op)*ramp(114,91,a)*(1-dew)
    axes=("Turn","MouthOpenY","MouthForm","Depleted")
    s.part('MouthOpen','Face',424,(0,0,64,48),lip,open_lip,axes,s.cheek,step=9)
    s.part('Mouth','Face',425,(0,0,64,34),lambda p:layer_path(p,
           "M7 21 Q32 15 57 21",None,"#e66a60",3.7),resting,axes,s.cheek,step=7)
    s.axes('Dab',ZERO,0,'擦嘴')
    def wet(x,y,a,dew,drip,dab):
        h=ramp(697,733,y)
        cx,cy=mouth_xy(a)
        a,d,_,_=view(a)
        outer=505+d*(x-505)
        k=track(a,1,.89,.555,.427,.35,.33,.32)
        cx+=9*d*ramp(31,69,a)
        # The farther drop tucks under the lower lip before the profile.
        hide=ramp(52,75,a)*ramp(512,486,outer)
        pull=1-(1-dab)*(1-hide)
        v=cy-12+(y-691)*(.99+.17*h*drip)-np.maximum(0,y-703)*pull*.94
        v+=6*ramp(480,555,outer)*ramp(45,67,a)*ramp(701,673,y)
        xx=cx+(x-505)*k+h*drip*3
        xx-=d*ramp(47,73,a)*ramp(503,539,outer)*ramp(689,706,y)*6
        return xx,v,dew*ramp(81,71,a)
    d=("M445 692 Q446 673 466 678 Q495 678 541 672 Q568 670 562 698 L557 706 "
       "L553 738 L535 739 L526 708 L487 707 L481 737 L464 737 L458 709 L446 703Z")
    s.part('MouthDrops','Face',425,(438,661,138,85),(WF,d),wet,
           ("Turn","Depleted","Drip","Dab"),s.cheek,step=10,ys=(702,706))
    def profile(x,y,a,dew,drip,dab):
        cx,cy=mouth_xy(a)
        h=ramp(695,733,y)
        a,d,_,_=view(a)
        u=cx+d*(9+(x-283)*track(a,1.8,1.66,1.29,1,.96,.93,.9))+h*drip*3
        v=cy-13+(y-688)*(.99+.17*h*drip)-np.maximum(0,y-700)*dab*.94
        return u,v,dew*ramp(59,71,a)*ramp(109,101,a)
    outline=("M260 684 Q261 677 267 678 Q278 681 287 676 Q299 674 307 692 "
             "L304 704 L304 730 Q295 743 285 731 L282 705 L269 701 Q258 692 260 684Z")
    s.part('MouthProfile','Face',426,(251,668,68,78),(WS,outline),profile,
           ("Turn","Depleted","Drip","Dab"),s.cheek,step=9,ys=(699,703))


def portrait(s):
    s.axes('Cheek',ZERO,0,'害羞')
    s.axes('Shine',ZERO,0,'星星眼')
    s.axes('MouthOpenY',ZERO,0,'说话')
    s.axes('MouthForm',NORMAL,0,'嘴角')
    s.axes('Brow',NORMAL,0,'眉梢')
    s.axes("Drip",NORMAL,0,"水珠")
    s.axes('EyeBallX',TWO,0,'视线 · 横向')
    s.axes('EyeBallY',TWO,0,'视线 · 纵向')
    s.axes('EyeLSmile',ZERO,0,'笑眼 · 左')
    s.axes('EyeRSmile',ZERO,0,'笑眼 · 右')
    s.part('Face','Face',390,(0,0,1140,262),paint_face,face,parent=s.cheek,
           step=26,xs=ARC+[1140-t for t in ARC],ys=(247,253,257))
    for near in (False,True):
        eyes(s,near)
    lips(s)
