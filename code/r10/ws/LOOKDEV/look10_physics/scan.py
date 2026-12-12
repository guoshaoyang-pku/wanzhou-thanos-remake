"""Check shot-internal discontinuities of the baked source. Uses no external services."""
import bpy,sys,math,json,hashlib
from pathlib import Path
from mathutils import Vector as V
here=Path(__file__).parent;sys.path.insert(0,str(here))
import motion as m
s=bpy.context.scene;O=s.objects;tag=sys.argv[-1]
spec=json.load(open('/data/r10render/look3/look6-4k60/config/recipe.json'))
assert hashlib.file_digest(open(bpy.data.filepath,'rb'),'sha256').hexdigest()==spec['scenes'][tag]['sha256']
cuts=json.load(open(here/'cuts.json'))['cuts']
frame0=min(j['first'] for j in spec['jobs'] if j['tag']==tag)
offset=min(j['timeline_first'] for j in spec['jobs'] if j['tag']==tag)-frame0
frameN=max(j['last'] for j in spec['jobs'] if j['tag']==tag)
rig=O.get('TITAN_RIG')
bones={}
if rig:
 for n in ('pelvis','spine_03','head','hand_l','hand_r','calf_l','calf_r','foot_l','foot_r'):
    try:bones[n]=m.bone(rig,n)
    except StopIteration:pass
actors={o.name:o for o in s.objects if o.type=='ARMATURE' and '頭' in o.pose.bones and o.parent}
keys=[n for n in (m.G,m.D+m.P,m.L+m.P,m.E+m.P,'SEG3 L weapon driver','SEG3 E weapon driver') if O.get(n)]
rows=[]
for k in range(frame0,frameN+1):
 s.frame_set(k//2,subframe=k%2*.5)
 row={'tick':k+offset,'p':{},'q':{}}
 if bones:
    for n,b in bones.items():row['p'][n]=list(rig.matrix_world@b.head)
 for n,a in actors.items():
    if not a.hide_render and not a.parent.hide_render:
        row['p'][n]=list(a.matrix_world@a.pose.bones['頭'].head)
 for n in keys:
    o=O[n]
    if o.hide_render:continue
    row['q'][n]=list(o.matrix_world.to_quaternion())
 if tag=='CLASH' and 1214<=k<=1330:
    o=O['武器_mesh'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    pt=o.matrix_world@o.data.vertices[348].co
    row['gap']=(pt-O[m.G].matrix_world@V((-.01727104187,-.6200000048,0))).length
 rows.append(row)
(here/'survey'/f'{tag}.json').write_text(json.dumps(rows))
print('OK',tag,len(rows))
