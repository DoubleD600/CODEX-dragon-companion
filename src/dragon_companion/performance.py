"""Art direction and inertial follow-through for the Cubism model.
All angular targets are in degrees. Integration uses elapsed seconds, so a
different desktop frame rate does not alter the choreography.
"""
from math import sin, cos, exp, pi, sqrt, ceil, atan2, degrees, hypot
from dataclasses import replace
from .choreography import smooth
from .motion import clamp
from .quota import EMPTY_POSES
from .surface import channels
from .playtime import EXTRA, bite
from .thirst import dab
from .sleeves import target as palm_position, UNIT


def reach(pose,side,t,age):
    # Inverse kinematics in common stage units. Match a grip in the prop
    # drawing, then take the residual length up at the elbow under the sleeve.
    x,y=palm_position(pose,side,t,age)
    if pose=="bowl":
        x,y=side*30,179+1.5*sin(t*3.7)
    if pose in ("test","run","read","write","draw","compact","multi","swamped","sleep","tea"):
        x-=side*min(3.75,abs(x)*.22)
    dx,dy=side*x-102*UNIT,y-(17+(909-168)*UNIT)
    angle=(52.82-degrees(atan2(dy,dx)))/96
    return clamp(angle,-1,1),clamp((32-hypot(dx,dy))/10.6,0,1)


def turn_path(age):
    # Angle and angular velocity at each story beat. Move through the two
    # profiles instead of coming to a full stop at every quarter turn.
    keys=((.12,0,0),(1.17,90,35),(2.32,180,0),(2.54,180,0),
          (3.65,270,36),(4.80,360,0))
    if age<=keys[0][0]:
        return 0.
    for (start,a,v),(end,b,w) in zip(keys,keys[1:]):
        if age<end:
            t=(age-start)/(end-start)
            return a+(b-a)*smooth(t)+(end-start)*t*(1-t)*((1-t)*v-t*w)
    return 360.


def nearest(position,goal):
    """Choose the equivalent heading nearest to an unwrapped physical angle."""
    gap=(goal-position)%360
    return position+(gap-360 if gap>180 else gap)


def angle_target(pose,age,gaze):
    if pose=="twirl":
        return (161*smooth(age/1.35) - 190*smooth((age-1.53)/1.49)
                + 29*smooth((age-3.02)/.5))
    if pose in ("turn","drool_turn","reverse","drool_reverse"):
        return (-1 if pose.endswith("reverse") else 1)*turn_path(age)
    if pose in ("sulk","back","drool_back"):
        return 180*smooth((age-.07)/1.66)
    if pose in ("look","look_right"):
        return (-87 if pose=="look_right" else 87)*smooth(age/1.0)*(1-smooth((age-3.9)/1.0))
    if pose=="cloud":
        return 54*smooth(age/1.15)*(1-smooth((age-3.1)/.88))
    if pose=="rain":
        return 36*smooth(age/.83)
    if pose in ("ledge_left","ledge_right"):
        return (-17 if pose=="ledge_left" else 17)*smooth(age/.55)
    if pose=="huff":
        return -22*smooth(age/.5)*(1-smooth((age-2.2)/1.15))
    if pose in ("idle","peek","think","search"):
        return 16*(smooth((-gaze-.2)/.8)-smooth((gaze-.2)/.8))
    return 0.


def advance_angle(position,speed,goal,dt):
    # Bounded velocity/acceleration, including if the user abruptly interrupts
    # a half-turn. Use a critically damped drive instead of snapping to a pose.
    steps=max(1,ceil(dt*100))
    h=dt/steps
    for _ in range(steps):
        acc=clamp(24*24*(goal-position)-48*speed,-1280,1280)
        speed=clamp(speed+acc*h,-193,193)
        position+=speed*h
    if abs(goal-position)<.035 and abs(speed)<.4:
        return goal,0.
    return position,speed


class Performer:
    def __init__(self):
        self.turn=0.
        self.velocity=0.
        self.time=None
        self.dynamics={}
        self.head=self.lean=self.lift=0.

    def spring(self,name,target,w,z,dt):
        # Closed form underdamped oscillator. w is radians/sec and z damping.
        target=clamp(target,-1.,1.)
        if name not in self.dynamics:
            self.dynamics[name]=(target,0.)
            return target
        x,v=self.dynamics[name]
        if not dt:
            return clamp(x,-1,1)
        y=x-target
        k=w*z
        a=w*sqrt(1-z*z)
        f=exp(-k*dt)
        c,b=cos(a*dt),sin(a*dt)/a
        result=target+f*(y*(c+k*b)+v*b)
        self.dynamics[name]=(result,f*(v*(c-k*b)-w*w*y*b))
        return clamp(result,-1,1)

    def drive(self,q,pose,t,age,blink,voice,pressed,swing=0,reduced=False,snap=False,manual=None,cue=None):
        dry=pose in EMPTY_POSES
        dt=t-self.time if self.time is not None else 0.
        self.time=t
        if dt<0 or dt>.5 or snap or reduced:
            dt=0.
            self.dynamics.clear()
        active = cue and cue.pose == pose and manual is None and not reduced and not dry
        controls = cue.controls if active else {}
        weight = cue.weight(age) if active else 0.
        def adjust(key, original):
            return original + weight*(controls.get(key, original)-original)
        if controls:
            q = replace(q, gaze_x=adjust("gaze_x",q.gaze_x), gaze_y=adjust("gaze_y",q.gaze_y),
                        tail=adjust("tail",q.tail/28)*28)
        target=angle_target(pose,age,q.gaze_x)
        if active and pose=="flight":
            target = -90*cue.direction * smooth(age/.82) * smooth((cue.seconds-age-.06)/.86)
        elif "heading" in controls and pose not in ("turn","reverse","twirl"):
            duration = .4 + abs(controls["heading"])/154
            target = controls["heading"] * smooth(age/duration) * smooth((cue.seconds-age)/duration)
        if manual is not None:
            target=manual
        elif dt:
            target=nearest(self.turn,target)
        if reduced and manual is None:
            target=0.
        if dt:
            self.turn,self.velocity=advance_angle(self.turn,self.velocity,target,dt)
        elif snap or reduced or not self.dynamics:
            self.turn,self.velocity=target,0.
        # Head anticipation and follow-through are driven by actual angular
        # velocity, not by which motion was selected.
        turn=self.turn
        yaw_speed=self.velocity/156.
        speed=abs(yaw_speed)
        phase=turn%360.
        visibility=1-smooth((min(phase,360-phase)-28)/65)
        body=clamp(.58*q.body-1.44*yaw_speed,-7.5,7.5)
        head=clamp(adjust("tilt",.72*q.head)+1.25*yaw_speed,-13,13)
        if dt:
            jerk=clamp((head-self.head)/dt/125.,-1.,1.)
            tilt=clamp((body-self.lean)/dt/82.,-1.,1.)
            bounce=clamp((q.lift-self.lift)/dt/93.,-1.,1.)
        else:
            jerk=tilt=bounce=0.
        self.head,self.lean,self.lift=head,body,q.lift
        hand=clamp(swing/850.,-1,1)
        air=clamp(.92*hand+.45*yaw_speed+.45*jerk+.26*tilt,-1.2,1.2)
        steady=0. if reduced else 1.
        def osc(name,v,w,z):
            return self.spring(name,v*steady,w,z,dt)
        root=osc("hair",q.hair*.028-.63*air,13,.59)
        tip=osc("tips",.58*root-.59*air-.068*head,8.8,.52)
        left=osc("left",root*.5-air*.56+q.hair*.014,12,.50)
        right=osc("right",root*.51-air*.63+q.hair*.012,10.7,.55)
        fringe=osc("bang",.32*root-.36*air,18,.52)
        pin=osc("pin",-air*.8+head*.026+.1*sin(3.8*t),13.4,.42)
        pulse=sin(12*age)*exp(-1.48*age) if pose=="flick" else 0.
        ahoge=osc("tuft",.29*sin(2.7*t)-1.12*air+.32*bounce+1.8*pulse,18,.38)
        tail=osc("tail",q.tail*.034+.41*air+.15*sin(2.25*t),10,.62)
        end=osc("end",.7*tail+.21*sin(2.25*t-.7)+.31*air,7.8,.46)
        hem=osc("lace",-.56*air+.34*tilt-.12*bounce+.06*sin(t*2.42),12.5,.50)
        hem2=osc("lace2",-.42*air+.32*tilt+.16*bounce+.57*hem,10.5,.54)
        beat=q.wing*(.047 if pose=="wing" else .032)+bounce*.33
        if "wings" in controls:
            beat = (1-weight)*beat + weight*controls["wings"]*sin(13.6*age)
        wing=osc("wing",beat-.20*yaw_speed,20.5,.54)
        other=osc("other",beat+.20*yaw_speed+.06*sin(t*3.),19,.55)
        expression=channels(q,pose,t,age,blink,voice,pressed)
        smile=expression["happy"]
        if pose in ("pat","wing","wake","tea","flick","stretch","full","cloud","flight","flutter","bounce","bow"):
            smile=.74+.12*sin(3*t)
        if pose=="bow":
            eyes = smooth((age-.3)/.36)*smooth((1.55-age)/.38)
            for key in ("lidL","lidR"):
                expression[key] = max(expression[key], eyes)
        sparkle=0.
        if pose in ("proud","snack","wake","wing","gift"):
            sparkle=(.86+.14*sin(10*t))*smooth(age/.21)*(1-smooth((age-1.4)/.36))
        if pose == "angling" and bite(age) or pose in ("catch","pop"):
            sparkle = .8
        mouth=expression["voice"]
        if pose=="soap":
            mouth=max(mouth,.36+.14*cos(age*5))
        if pose=="sneeze":
            mouth=max(mouth,.92*smooth((age-.98)/.22)*(1-smooth((age-1.55)/.46)))
        if pose in ("snack","full"):
            mouth+=.28*abs(sin(6.2*age))
        if pose=="yawn":
            mouth=max(mouth,smooth(age/.77)*(1-smooth((age-2.1)/.74)))
        fluster=pose in ("oops","dizzy","boop","horn","combo","tail")
        if fluster:
            mouth+=.45*exp(-max(0,age-.45)*2.8)
        left_arm=right_arm=.029*sin(t*2.15)
        if pose in ("wave","wink","delegate","wake"):
            left_arm=.82+.18*sin(t*9.4)
        elif pose in ("done","proud","stretch","wing","bounce","flutter","flight"):
            left_arm=.77+.19*sin(t*6)
            right_arm=.79+.19*sin(t*6+.56)
        elif pose=="empty_pat":
            left_arm=right_arm=-.84+.08*cos(t*5)
        elif pose in ("think","ask","peek","search","boop"):
            left_arm=.44+.13*cos(4*t)
        elif pose=="hum":
            left_arm=.38+.53*sin(4*t)
            right_arm=.37-.54*sin(4*t)
        elif pose in ("lift","oops","tail","horn","combo","dizzy"):
            left_arm=right_arm=.58+.20*cos(8.3*t)
        elif pose in ("cloud","rain","share"):
            right_arm=.48+.1*sin(5*t)
        elif dry:
            left_arm=right_arm=-.16
        fold_l=fold_r=0
        if pose in EXTRA or pose in ("read","write","compact","test","run","multi","draw","swamped","sleep",
                    "pat","pet","hug","forgive","full","yawn","tea","snack","bowl","share","gift"):
            left_arm,fold_l=reach(pose,1,t,age)
            right_arm,fold_r=reach(pose,-1,t,age)
        left_arm=self.spring("arm_l",adjust("left_arm",left_arm)*visibility,21,.75,dt)
        right_arm=self.spring("arm_r",adjust("right_arm",right_arm)*visibility,21,.75,dt)
        step=osc("foot",min(speed,1.)*.85*sin(turn*pi/90)+q.kick*.018,20,.72)
        return dict(ParamTurn=360. if phase==0. and turn>0 else phase,ParamBreath=.5+steady*.35*sin(t*2.32),
                    ParamAngleX=clamp(q.gaze_x*12*visibility-6*yaw_speed,-23,23),
                    ParamAngleY=clamp(-q.nod*2.0-q.gaze_y*4,-20,20),
                    ParamAngleZ=head,ParamBodyAngleZ=body,
                    ParamEyeBallX=q.gaze_x,ParamEyeBallY=-q.gaze_y,
                    ParamEyeLOpen=1-expression["lidR"],ParamEyeROpen=1-expression["lidL"],
                    ParamEyeLSmile=smile,ParamEyeRSmile=smile,
                    ParamMouthOpenY=min(1,mouth),ParamMouthForm=smile-.88*expression["pout"],
                    ParamCheek=adjust("blush",max(expression["blush"],.75*dry,.48*sparkle)),ParamBrow=.97 if pose in ("hot","huff") else .75*fluster-.51*smile,
                    ParamShine=sparkle,
                    ParamDepleted=float(dry),ParamDrip=steady*sin(4.2*t),
                    ParamDab=dab(age) if pose=="wipe" else 0.,
                    ParamArmL=left_arm,ParamArmR=right_arm,ParamStep=step,
                    ParamElbowL=self.spring("elbow_l",fold_l*visibility,20,.76,dt),
                    ParamElbowR=self.spring("elbow_r",fold_r*visibility,20,.76,dt),
                    ParamHairL=left,ParamHairR=right,ParamHairFront=fringe,
                    ParamHairBack=root,ParamHairTip=tip,ParamAhoge=ahoge,ParamTassel=pin,
                    ParamWingL=wing,ParamWingR=other,ParamTailRoot=tail,ParamTailTip=end,
                    ParamSkirtL=hem,ParamSkirtR=hem2)
