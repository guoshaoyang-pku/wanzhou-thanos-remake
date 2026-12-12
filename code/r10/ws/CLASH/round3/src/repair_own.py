import bpy,json,math
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M
W=Path.cwd()
p=(W/'src/elbow_trials.py').read_text();exec(p[:p.index('all={}')])
def curve(f,ps):
 if f<=ps[0][0]:return ps[0][1]
 for (a,x),(b,y) in zip(ps,ps[1:]):
  if f<=b:
   t=(f-a)/(b-a);t=t*t*(3-2*t);return x+(y-x)*t
 return ps[-1][1]
def at(f):
 i=math.floor(f);s.frame_set(i,subframe=f-i);U()
fs=sorted(set(range(487,730))|{603+i/4 for i in range(45)})
pbs=[u,l,h,cap,ctrl]
snap={}
for f in fs:
 at(f);snap[f]={'bases':{x.name:x.matrix_basis.copy() for x in pbs},'h':h.matrix.copy(),'S':w.matrix_world.copy()}
def pose(f,angle,shift):
 at(f);sn=snap[f]
 for x in pbs:x.matrix_basis=sn['bases'][x.name]
 U();target=sn['h'];sw=sn['S'];p=u.head.copy();axis=(target.translation-p).normalized()
 elbow=p+Q(axis,math.radians(angle))@(l.head-p)
 bend(target.translation,elbow);m=target.to_quaternion().to_matrix().to_4x4();m.translation=h.head;h.matrix=m;U();fit_cap()
 mat=ctrl.matrix.copy();mat.translation+=a.matrix_world.to_3x3().inverted()@(sw.to_3x3()@V((0,shift,0)));ctrl.matrix=mat;U()
 return (w.matrix_world.translation-sw.translation).length
rows=[]
for f in fs:
 nominal=curve(f,[(487,55),(559,55),(588,70),(603,65),(607,55),(609,55),(625,50),(665,52),(685,67),(707,86),(729,104)])
 # same arm pole across a shot; use conservative local trials only when the
 # nominal pose still intersects the steel. Keep hands below shoulder level.
 opts=[nominal,nominal-10,nominal+10,nominal+20,nominal-20]
 best=None
 for deg in opts:
  err=pose(f,deg,.05);n=measure()
  score=sum(n)+abs(deg-nominal)*.18
  if best is None or score<best[0]:best=(score,deg,n,err)
  if sum(n)==0:break
 err=pose(f,best[1],.05);n=measure()
 # Both wrist and armor are part of the linked rig; only local pose keys change.
 for pb in pbs:
  for k in ('location','rotation_quaternion','scale'):pb.keyframe_insert(data_path=k,frame=f)
 rows.append({'f':f,'deg':best[1],'steel_body_cuff_left_pairs':n,'sword_matrix_translation_error_m':err,'left_shift_native_m':.05})
 if f%18==1 or f in [487,559,588,607,609,625,685,729]:print('REPAIR',rows[-1],flush=True)
ac=a.animation_data.action
for fc in ac.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
(W/'witness/elbow_repair.json').write_text(json.dumps(rows,indent=2))
s.frame_set(607);bpy.context.preferences.filepaths.save_version=0
s.render.filepath=str(W/'render/f_');bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_R3_refined.blend'))
for f in [559,595,607,625,685,729]:
 s.frame_set(f);s.render.filepath=str(W/'canary'/f'refined_f{f:04}.png');bpy.ops.render.render(write_still=True)

