"""Data-only acting controls, shared by the code-native guest and hero rigs.
No speech synthesis, reference image pixels, or invented audio are used.
"""
import math
EMOTIONS=('neutral','fear','surprise','joy','angry','determined','sad','thinking','embarrassed','talk')
ALIAS={'NEUTRAL':'IDLE','FEAR':'SCARED','SCARED':'SCARED','SURPRISE':'SURPRISED','SURPRISED':'SURPRISED',
       'JOY':'CHEER','HAPPY':'CHEER','CHEER':'CHEER','ANGRY':'ANGRY','ANGER':'ANGRY',
       'DETERMINED':'DETERMINED','SAD':'SAD','SADNESS':'SAD','THINK':'THINKING','THINKING':'THINKING',
       'EMBARRASSED':'EMBARRASSED','EMBARRASSMENT':'EMBARRASSED','TALK':'TALK','WORRIED':'SCARED'}
SUPPORTED=frozenset(ALIAS.values())
def clamp(v,a=0.,b=1.):return min(b,max(a,float(v)))
def ease(v):v=clamp(v);return v*v*(3-2*v)
def lerp(a,b,v):return a+(b-a)*v
def facial(pose,emotion=None):
    if emotion is not None:
        e=str(emotion).upper()
        if e not in ALIAS:raise ValueError('Unknown emotion: '+str(emotion))
        return ALIAS[e]
    return {'ATTACK':'DETERMINED','CHARGE':'DETERMINED','BRACE':'DETERMINED','FALL':'SCARED'}.get(pose,pose)
def gaze_local(gaze,face=1):
    """Scalar is horizontal world direction; optional [x,y] adds vertical gaze."""
    if gaze is None:return (.55,0.)
    if isinstance(gaze,(tuple,list)):
        if len(gaze)!=2:raise ValueError('gaze must be scalar or (x,y)')
        gx,gy=gaze
    else:gx,gy=gaze,0.
    return (clamp(gx,-1,1)*(1 if face>=0 else -1),clamp(gy,-1,1))
def blink(t,expr,phase=0):
    """Symmetric 140ms blink with eased lid, staggered per actor; wide-eye reactions keep eyes open."""
    if expr in ('SCARED','SURPRISED'):return 0.
    f=(t+phase+.41)%3.83
    distance=abs(f-1.61)
    return 1-ease(distance/.095) if distance<.095 else 0.
def face_profile(expr,intensity=1.):
    """Height, pupil size, inner brow slope, brow raise; neutral identity at 0 intensity."""
    table={'SCARED':(1.23,.69,.5,-.19),'SURPRISED':(1.28,.76,-.04,-.31),
       'CHEER':(.72,1.,-.13,-.02),'ANGRY':(.65,.93,-.72,.14),'DETERMINED':(.77,.95,-.47,.04),
       'SAD':(.73,.95,.56,.02),'THINKING':(.91,.95,.25,-.02),'EMBARRASSED':(.69,.93,.24,-.02),
       'TALK':(.99,1.,.03,-.04)}
    h,ps,bs,raise_=table.get(expr,(1.,1.,0.,0.));i=clamp(intensity)
    return lerp(1,h,i),lerp(1,ps,i),bs*i,raise_*i
def phase_mix(phase,keys):
    p=clamp(phase)
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if p<=b:return [lerp(i,j,ease((p-a)/max(.00001,b-a))) for i,j in zip(x,y)]
    return list(keys[-1][1])
