import bpy,pathlib,json,math,numpy as np
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
W=pathlib.Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(W/'plate_candidate_D.blend'));bpy.context.preferences.filepaths.save_version=0
a=bpy.data.objects['TITAN_RIG'];sword=bpy.data.objects['TITAN_SWORD_GRIP'];sc=bpy.context.scene
body=bpy.data.objects['TITAN.body'];left=bpy.data.objects['TITAN.left_bare_forearm']
def update():bpy.context.view_layer.update()
def arr(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();x=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',x);ev.to_mesh_clear();M=np.array(ev.matrix_world);return x.reshape(-1,3)@M[:3,:3].T+M[:3,3]
def tree(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();p=[ev.matrix_world@x.co for x in m.vertices];f=[tuple(x.vertices) for x in m.polygons];ev.to_mesh_clear();return BVHTree.FromPolygons(p,f)
gt=tree(next(o for o in sword.children_recursive if o.name.startswith('Cylinder001')))
def ids(o,side,kind,cut=.60):
 names={g.index:g.name for g in o.vertex_groups}
 def ok(n):
  if '_'+side+'_' not in n:return False
  if kind=='palm':return n.startswith('hand_') or 'metacarpal_' in n
  return n.startswith(kind+'_') and 'metacarpal' not in n
 return np.array([v.index for v in o.data.vertices if sum(g.weight for g in v.groups if ok(names[g.group]))>cut],int)
def ds(x,I):
 hits=[(Vector(x[i]),gt.find_nearest(Vector(x[i]))) for i in I]
 return np.array([h[3] for p,h in hits]),np.array([(p-h[0]).dot(h[1]) for p,h in hits])
def stat(o,side):
 x=arr(o);out={}
 for k in ('palm','index','middle','ring','pinky','thumb'):
  I=ids(o,side,k);d,s=ds(x,I);out[k]={'n':len(I),'min_mm':float(d.min()*1000),'negative_max_mm':float(max(0,-s.min())*1000),'negative_gt3mm':int((s<-.003).sum()),'within10mm':int((d<.01).sum())}
 return out
def score(o,I,S,ps,initial):
 x=arr(o);d,sg=ds(x,I);pen=np.maximum(0,-sg-.001);dd,ss=ds(x,S);ext=np.sort(dd[ss>=-.001])[:10];contact=np.mean(ext**2) if len(ext) else .0025
 reg=sum(p.rotation_quaternion.rotation_difference(q).angle**2 for p,q in zip(ps,initial))
 return float(12*np.mean(pen**2)+10*pen.max()**2+2*contact+.000008*reg)
before={'r':stat(body,'r'),'l':stat(left,'l')}
actions=[]
for side,o in [('r',body),('l',left)]:
 for k in ('index','middle','ring','pinky','thumb'):
  if before[side][k]['negative_max_mm']<3:continue
  ps=[next(p for p in a.pose.bones if p.name.startswith(f'{k}_{i:02d}_{side}_')) for i in (1,2,3)]
  initial=[p.rotation_quaternion.copy() for p in ps];I=ids(o,side,k,.25);S=ids(o,side,k,.60)
  best=score(o,I,S,ps,initial)
  for _ in range(2):
   for step in (16,10,6,3,1.5,.75):
    for p,q0 in zip(ps,initial):
     q=p.rotation_quaternion.copy();bq=q.copy();bc=best
     for ax in ((1,0,0),(0,1,0),(0,0,1)):
      for sign in (-1,1):
       new=q@Quaternion(ax,math.radians(sign*step))
       if new.rotation_difference(q0).angle>math.radians(28):continue
       p.rotation_quaternion=new;update();v=score(o,I,S,ps,initial)
       if v<bc:bq=new.copy();bc=v
     p.rotation_quaternion=bq;update();best=bc
  old=before[side][k];now=stat(o,side)[k]
  if now['negative_max_mm']>old['negative_max_mm'] or now['min_mm']>10:
   for p,q in zip(ps,initial):p.rotation_quaternion=q
   update();print('REJECT_DIGIT',side,k,now,flush=True);continue
  actions.append({'side':side,'digit':k,'before':old,'after':now,'rotation_changes_deg':[math.degrees(p.rotation_quaternion.rotation_difference(q).angle) for p,q in zip(ps,initial)]})
  print('DIGIT',side,k,old['negative_max_mm'],'->',now['negative_max_mm'],'min',now['min_mm'],flush=True)
final={'r':stat(body,'r'),'l':stat(left,'l')}
print('FINAL',json.dumps(final),flush=True)
assert all(g['min_mm']<10 for x in final.values() for g in x.values())
assert not any('gauntlet' in o.name.lower() or 'gems' in o.name.lower() for o in bpy.data.objects)
old=sc.camera;target=sword.matrix_world.translation
for name,off in [('front',Vector((0,-1.55,.45))),('reverse',Vector((.3,1.6,.35)))]:
 cam=bpy.data.objects.new('QA_grip_'+name,bpy.data.cameras.new('QA_grip_'+name));sc.collection.objects.link(cam)
 cam.location=target+off;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=62;sc.camera=cam
 sc.render.filepath=str(W/'renders'/f'final_grip_{name}.png');bpy.ops.render.render(write_still=True)
 sc.camera=old;bpy.data.objects.remove(cam,do_unlink=True)
sc.render.filepath=str(W/'renders/final_full.png');bpy.ops.render.render(write_still=True)
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(W/'f1000_candidate.blend'),compress=True)
(W/'qa/grip_refine.json').write_text(json.dumps({'before':before,'after':final,'actions':actions},indent=2))
print('GRIP_DONE',flush=True)
