"""In-memory, one-goal command conversion. No ROS publisher, sockets or serial I/O."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from math import isfinite

CADENCE_MS = 80          # existing dashboard target
INPUT_EXPIRY_MS = 150    # candidate for this PC trial, not firmware policy
SPACING_MM = 233         # checked against the project URDF by the replay
ZERO = (0.,)*6


def milli(x):
    return int((Decimal(str(x))*1000).to_integral_value(rounding=ROUND_HALF_UP))


def convert(twist):
    """ROS order is vx, vy, vz, wx, wy, wz. Preserve the sign of positive left yaw."""
    if (not isinstance(twist,(list,tuple)) or len(twist)!=6 or
            not all(type(x) in (int,float) and abs(x)<=1 and isfinite(x) for x in twist)):
        raise ValueError('bad Twist')
    v,vy,vz,wx,wy,w=twist
    if any((vy,vz,wx,wy)) or abs(v)>.10 or abs(w)>.39:
        raise ValueError('outside the simulation profile')
    return milli(v),milli(w)


def track_targets(v,w):
    """Ideal kinematic reference in mm/s, not controller feedback."""
    delta=w*SPACING_MM/2000
    return v-delta,v+delta


def mapped(v,w):
    """Independent prediction of signed PWM per mille, checked against native C."""
    if not (-100<=v<=100 and -500<=w<=500):
        raise ValueError('outside firmware range')
    def trunc(num,den):
        return (-1 if num<0 else 1)*(abs(num)//den)
    left,right=10*v-2*w,10*v+2*w
    cap=200 if not v and w else 150
    peak=max(1000,abs(left),abs(right))
    left,right=trunc(left*cap,peak),trunc(right*cap,peak)
    if w==0 and v:
        left=trunc(left*(960 if v>0 else 930)+(500 if v>0 else -500),1000)
    return left,right


def incompatible(v,w):
    """The open-loop mix can reverse a track compared with ideal kinematics."""
    return any(a*b<0 for a,b in zip(track_targets(v,w),mapped(v,w)))


@dataclass(frozen=True)
class Sample:
    generation: int
    number: int
    stamp_ms: int
    twist: tuple


@dataclass(frozen=True)
class Frame:
    at: int
    kind: str
    v: int=0
    w: int=0
    sample: Sample | None=None


class Trial:
    """Single-owner scheduling after a simulated ARM and confirmed zero handshake.

    Feed one local millisecond at a time. Source, stop and close events take
    priority over a due slot. Expiration never renews on a repeated output.
    """
    def __init__(self,generation):
        self.generation=generation
        self.pending=None
        self.last_input=None
        self.next_slot=0
        self.last_tick=-1
        self.frames=[]
        self.closed=None

    def stop(self,at,reason):
        if self.closed is None:
            self.closed=reason
            self.pending=None
            self.frames.append(Frame(at,'DISARM'))

    def tick(self,now,samples=(),stop=None):
        if self.closed is not None:
            return
        if type(now) is not int or now<0 or now<self.last_tick:
            return self.stop(max(self.last_tick,0),'clock')
        self.last_tick=now
        if stop is not None:
            return self.stop(now,stop)
        last=self.last_input
        if now-(last.stamp_ms if last else 0)>=INPUT_EXPIRY_MS:
            return self.stop(now,'expired')
        for sample in samples:
            if (type(sample.number) is not int or sample.number<1 or
                    type(sample.generation) is not int or sample.generation!=self.generation or
                    type(sample.stamp_ms) is not int or sample.stamp_ms<0 or
                    not 0<=now-sample.stamp_ms<INPUT_EXPIRY_MS or
                    (last and (sample.number<=last.number or sample.stamp_ms<last.stamp_ms))):
                return self.stop(now,'identity_or_age')
            try:
                v,w=convert(sample.twist)
            except ValueError:
                return self.stop(now,'invalid')
            if v==w==0:
                return self.stop(now,'zero')
            # Check the unrounded request as well. Rounding can hide a reversal
            # near the exact zero crossing of one track.
            original=track_targets(sample.twist[0]*1000,sample.twist[5]*1000)
            if incompatible(v,w) or any(a*b<0 for a,b in zip(original,mapped(v,w))):
                return self.stop(now,'opposite_track')
            if mapped(v,w)==(0,0):
                return self.stop(now,'below_resolution')
            self.pending=Frame(now,'CMD',v,w,sample)
            self.last_input=last=sample
        if self.pending is not None and now>=self.next_slot:
            p=self.pending
            self.frames.append(Frame(now,'CMD',p.v,p.w,p.sample))
            self.next_slot=now+CADENCE_MS
            self.pending=None
