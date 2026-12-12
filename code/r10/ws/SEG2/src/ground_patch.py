import bpy,math,json
from pathlib import Path
from mathutils import Vector as V,Matrix as M,Quaternion as Q
from mathutils.bvhtree import BVHTree
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects
code=(W/'src/build.py').read_text();exec(code[code.index('def U():'):code.index('# SHIELD base')])
ov={o.override_library.reference.name:o for o in s.objects if o.override_library};a=ov['TITAN_RIG'];r=ov['TITAN_ROOT'];tm=ov['TITAN.body'];sw=ov['TITAN_SWORD_GRIP']
body=[o for o in r.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render];steel=[o for o in sw.children_recursive if o.type=='MESH' and not o.hide_render]
hm=O['林德薇恩_mesh'];hw=O['武器_mesh.001'];D=json.loads((W/'witness/bake.json').read_text())
def tb(n):return next(p for p in a.pose.bones if p.name==n or p.name.startswith(n+'_'))
pbs=[tb('CTRL_Foot_IK.'+k.upper()) for k in 'lr']
def zmin():return min(min(v.z for v in verts(o)) for o in body)
report=[];changed=[]
for f in (777,985):
 at(f);B=[p.matrix_basis.copy() for p in pbs];G=[a.matrix_world@p.head for p in pbs];old=zmin();best=None
 # solve only the two IK goals with minimal vertical displacement, no root/sword key edits.
 for dl in (0,.015,.03,.06,.10,.16,.22):
  for dr in (0,.015,.03,.06,.10,.16,.22):
   for p,b in zip(pbs,B):p.matrix_basis=b
   U()
   for p,g,d in zip(pbs,G,(dl,dr)):set_target(a,p,g+V((0,0,d)))
   z=zmin();zsole=[sole(tm,D['titan_sole_ids'][k])[0] for k in 'lr']
   if z<.001 or any(g<.001 for g in zsole):continue
   # keep any original planted foot within 2 cm if feasible
   score=dl+dr+sum(max(0,g-.02)*5 for k,g in zip('lr',zsole) if D['rows'][f-730]['titan_feet'][k]['stance'])
   if best is None or score<best[0]:best=(score,dl,dr,z,zsole,[p.matrix_basis.copy() for p in pbs])
 if best:
  _,dl,dr,z,gs,bs=best
  for p,b in zip(pbs,bs):p.matrix_basis=b
  U();own=len(geom(steel)[1].overlap(geom(body)[1]));cross=0
  if not hm.hide_render:
   cross=len(geom(body)[1].overlap(geom(hm)[1]))+len(geom(body)[1].overlap(geom(hw)[1]))
  at(f)
  if cross==0:
   for p,b in zip(pbs,bs):p.matrix_basis=b;key(p,f,('location','rotation_quaternion','scale'))
   U();changed.append(f)
   for k in 'lr':
    z,c=sole(tm,D['titan_sole_ids'][k]);D['rows'][f-730]['titan_feet'][k].update(gap=z,xy=list(c.xy))
   report.append(dict(f=f,old_min_z=old,new_min_z=zmin(),offsets=[dl,dr],own_pairs=own,cross=cross,accepted=True))
  else:report.append(dict(f=f,old_min_z=old,accepted=False,cross=cross))
 else:
  for p,b in zip(pbs,B):p.matrix_basis=b
  U();report.append(dict(f=f,old_min_z=old,accepted=False))
print('PATCH',report,flush=True)
(W/'witness/ground_patch.json').write_text(json.dumps(report,indent=2));(W/'witness/bake.json').write_text(json.dumps(D,indent=2))
if changed:
 at(730);s.render.filepath=str(W/'render/f_');bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(W/'SEG2-final.blend'))
 for f in changed:
  at(f);s.render.filepath=str(W/'render'/f'f_{f:04}.png');bpy.ops.render.render(write_still=True)
