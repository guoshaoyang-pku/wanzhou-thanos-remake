"""Bake the left arm's secondary swing and retime the existing sword flash to the waist contact."""
import bpy,json,math,re,sys
from pathlib import Path
from collections import defaultdict
from mathutils import Quaternion as Q,Vector as V
p=Path(__file__).parent
sys.path.insert(0,str(p))
import recoil
out=p/'recoil_keys.json'
out.write_bytes((p/'body_keys.json').read_bytes())
s=bpy.context.scene
recoil.apply(s);a=s.objects['TITAN_RIG']; arm=a.pose.bones
def bone(prefix):return next(b for b in arm if b.name==prefix or b.name.startswith(prefix+'_'))
def ease(t,keys):
    if t<=keys[0][0]:return keys[0][1]
    for (i,u),(j,v) in zip(keys,keys[1:]):
        if t<=j:
            x=(t-i)/(j-i);return u+(v-u)*x*x*(3-2*x)
    return keys[-1][1]
bones=[bone(n+'_l') for n in ('upperarm','lowerarm','hand')]
fingers=[b for b in arm if re.match(r'^(index|middle|ring|pinky|thumb)_0[1-3]_l(?:$|_)',b.name)]
tracks=defaultdict(list);samples={};extras=[]
for t in range(4356,4461):
    s.frame_set(t//2,subframe=t%2*.5)
    samples[t]=[(a.matrix_world@b.matrix).copy() for b in bones],[b.rotation_quaternion.copy() for b in bones+fingers]
for t in samples:
    s.frame_set(t//2,subframe=t%2*.5)
    mats,locals0=samples[t]
    for b,qt in zip(bones+fingers,locals0):b.rotation_quaternion=qt
    bpy.context.view_layer.update()
    shoulder,elbow,hand=[m.translation for m in mats];rw=[m.to_quaternion() for m in mats]
    amount=ease(t,[(4406,0),(4410,.08),(4415,.47),(4423,1),(4432,.91),(4441,.63),(4453,.34),(4460,.30)])
    palm=ease(t,[(4407,0),(4413,.06),(4418,.51),(4426,1),(4432,.99),(4447,.48),(4460,.31)])
    target=hand+V((.53*amount,-.46*amount,.12*amount))
    direction=target-shoulder;dist=direction.length;direction.normalize();l1=(elbow-shoulder).length;l2=(hand-elbow).length
    reach=min(dist,(l1+l2)*.90);target=shoulder+direction*reach
    pole=elbow-shoulder+V((.13,-.20,.055))*amount;pole-=direction*pole.dot(direction)
    k=(l1*l1-l2*l2+reach*reach)/(2*reach)
    joint=shoulder+direction*k+pole.normalized()*math.sqrt(max(0,l1*l1-k*k))
    del_elbow=(hand-elbow).rotation_difference(target-joint)
    rotations=[(elbow-shoulder).rotation_difference(joint-shoulder)@rw[0],del_elbow@rw[1],Q((target-joint).normalized(),math.radians(-17*palm))@del_elbow@rw[2]]
    for b,desired in zip(bones,rotations):
        now=(a.matrix_world@b.matrix).to_quaternion()
        b.rotation_quaternion=(b.rotation_quaternion@now.inverted()@desired).normalized()
        bpy.context.view_layer.update()
    for b,old in zip(fingers,locals0[3:]):
        b.rotation_quaternion=old.slerp(Q(),(.42 if b.name.startswith('thumb') else .79)*palm)
    for b in bones+fingers:
        key=(a.name,b.name,'rotation_quaternion');v=b.rotation_quaternion.copy()
        if tracks[key] and Q(tracks[key][-1][1]).dot(v)<0:v.negate()
        tracks[key].append([t,list(v)])
    if t in (4409,4415,4423,4432,4460):extras.append((t,round(math.degrees((shoulder-joint).angle(target-joint)),1),list(target)))
for (obj,b,pr),track in tracks.items():
    if b:track.append([4461,track[-1][1]])
rows=json.loads(out.read_text());rows.extend([[*k,v] for k,v in tracks.items()]);out.write_text(json.dumps(rows,separators=(',',':')))
print('ARM_SOLVE',len(fingers),extras,flush=True)
