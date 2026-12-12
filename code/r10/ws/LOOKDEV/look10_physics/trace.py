import sys, bpy
from mathutils import Vector as V,Quaternion as Q
from math import degrees
s=bpy.context.scene;tag=sys.argv[-1]
def show(v):return ' '.join(f'{x:.3f}' for x in v)
for name,lo,hi,step in {'SEG4':[('SB_LINDVERNE',2175,2228,2),('TITAN_ROOT',2326,2403,2),('SB_DRACAENE',2326,2403,2),('TITAN_ROOT',2403,2491,3)],'SHIELD':[('TITAN_SWORD_GRIP',1120,1137,1),('TITAN_ROOT',1259,1272,1),('SB_DRACAENE',1259,1272,1)],'SEG3':[('TITAN_ROOT',1385,1410,2),('SEG3_L_SB_LINDVERNE',1385,1410,2)],'CLASH':[('TITAN_ROOT',600,678,5),('SB_ELDREDA',600,678,5)]}[tag]:
 o=s.objects[name];fc=o.animation_data.action.fcurves;prev=None
 def ev(p):return [c.evaluate(f) for c in sorted((c for c in fc if c.data_path==p), key=lambda c:c.array_index)]
 print('TR',name,'keys',len(fc[0].keyframe_points))
 for f in range(lo,hi+1,step):
    xyz=ev('location');q=Q(ev('rotation_quaternion')).normalized()
    print('TR',f,show(xyz),round(degrees(q.rotation_difference(prev).angle),2) if prev else '_',show(q) if tag=='SHIELD' else '')
    prev=q
if tag=='SEG4':
 print('FX', [o.name for o in s.objects if o.animation_data and o.animation_data.action and not o.parent and ('trail' in o.name.lower() or 'fx4' in o.name.lower())][:52])
print('INS OK')
