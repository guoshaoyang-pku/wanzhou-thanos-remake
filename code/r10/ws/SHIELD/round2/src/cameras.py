"""Key frame subject framing from source observations. All projection calculations use actual evaluated geometry."""
import bpy,sys,math,json
import numpy as np
from pathlib import Path
from mathutils import Vector,Quaternion,Euler
O=Path(__file__).resolve().parents[1]
s=bpy.context.scene;V=Vector
hero=bpy.data.objects['德蕾琪娜_mesh'];shield=bpy.data.objects['武器_mesh']
proxy=[o for o in s.objects if o.name.startswith('TITAN_REPLACE_') and o.type=='MESH' and o.parent is None and o.name!='TITAN_REPLACE_blade']
cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
# Key, metric subject, observed visible source bbox (normalized top-left), height, lens, view XY direction from subject, roll.
# Bboxes are manually estimated from local source plates; not automatic segmentation of source footage.
spec=[
 (994,'T',[.30,0,.73,.99],.38,28,(0,-1),-1),
 (1006,'T',[.30,0,.69,1],.28,32,(0,-1),-2),
 (1014,'H',[.09,.01,.47,1],.65,35,(-1,-.30),-1),
 (1052,'HS',[.07,.02,.68,1],.48,38,(-.87,-.64),-3),
 (1095,'S',[.30,.06,1,1],2.4,45,(-.82,.65),-12),
 (1108,'S',[.30,.04,.95,1],.65,42,(-.60,.88),-13),
 (1135,'T',[.31,.03,.91,1],.70,32,(-.55,-1),-5),
 (1160,'HT',[.32,.17,.75,.86],2.5,33,(.33,-1),0),
 (1175,'HS',[.07,.09,.80,1],1.6,45,(1,.12),-6),
 (1203,'T',[.36,.06,.99,1],.36,31,(.80,-.65),-8),
 (1222,'HS',[.18,.04,1,1],2.2,40,(.85,.54),-11),
 (1249,'T',[.55,0,.99,1],.30,32,(.93,-.36),-6),
 (1276,'HST',[.25,.19,.78,.90],6.1,34,(.63,-.9),0),
 (1313,'HS',[.11,.02,1,1],1.55,55,(-.83,.56),-8),
 (1360,'T',[.33,0,.73,1],.30,32,(.28,-1),0)]
def vertices(o):
 dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);m=e.to_mesh();a=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',a);a=a.reshape(-1,3);M=np.asarray(e.matrix_world);v=a@M[:3,:3].T+M[:3,3];e.to_mesh_clear();return v
def points(group):
 arr=[]
 if 'H' in group:arr.append(vertices(hero))
 if 'S' in group:arr.append(vertices(shield))
 if 'T' in group:arr += [vertices(o) for o in proxy]
 return np.concatenate(arr)
def project(p,loc,q,lens):
 c=(p-np.asarray(loc))@np.asarray(q.to_matrix())
 depth=-c[:,2];safe=depth>.045
 if safe.sum()<len(p)*.9:return None
 c=c[safe];d=depth[safe];u=.5+c[:,0]/d*lens/36;v=.5-c[:,1]/d*lens/36*16/9
 return np.array([u.min(),v.min(),u.max(),v.max()])
def clipped(b):return np.clip(b,0,1)
def center(b):return (b[:2]+b[2:])/2
def wh(b):return np.maximum(b[2:]-b[:2],1e-5)
def fit(p,src,z,lens,az,bank):
 src=np.array(src,float);tgt=center(src);tw=wh(src);mid=V((p.min(axis=0)+p.max(axis=0))/2)
 av=V((*az,0)).normalized()
 best=None
 for dist in np.geomspace(.52,10,60):
  loc=mid+av*float(dist);loc.z=z
  look=mid.copy()
  for j in range(5):
   q=(look-loc).to_track_quat('-Z','Y')@Quaternion((0,0,1),math.radians(bank))
   bb=project(p,loc,q,lens)
   if bb is None:break
   b=clipped(bb);c=center(b);d=c-tgt
   depth=max(.3,(look-loc).length)
   look+=q@V((d[0]*depth*36/lens,-d[1]*depth*36/lens*9/16,0))
  else:
   bb=project(p,loc,q,lens);b=clipped(bb);w=wh(b)
   # match visible bounds; mild penalty for huge out-of-frame projection.
   rel=np.abs(w-tw)/tw
   score=float((rel[0]**2+rel[1]**2)+np.linalg.norm(center(b)-tgt)**2*5+.015*max(0,np.max(wh(bb))-1.35)**2)
   if best is None or score<best[0]:best=(score,loc.copy(),q.copy(),bb,b,look.copy(),rel)
 if best is None:raise RuntimeError('cannot fit camera')
 return best
# Preserve source-aligned relative camera motion from the prior scene as a starting point.
old={}
for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
 cam=bpy.data.objects[f'B{i:02d}']
 for f in range(a,b):
  s.frame_set(f);bpy.context.view_layer.update()
  old[f]=(cam.location.copy(),cam.rotation_quaternion.copy(),cam.data.lens)
results={}
for i,(kf,g,src,z,lens,az,bank) in enumerate(spec):
 a,b=cuts[i],cuts[i+1];cam=bpy.data.objects[f'B{i:02d}']
 s.frame_set(kf);bpy.context.view_layer.update();p=points(g)
 score,loc,q,bb,bclip,look,rel=fit(p,src,z,lens,az,bank)
 base=old[kf];base_inv=base[1].inverted()
 # For B0 the source subject exits up-frame; use its recorded old camera motion, but fit pose at key.
 # B12 camera remains completely fixed. In B5 pan across shield; relative camera angle inherited.
 for f in range(a,b):
  s.frame_set(f);bpy.context.view_layer.update()
  l0,q0,ln=old[f]
  delta=l0-base[0]
  # Rotate old dolly offsets into new view. Keep vertical camera height.
  cam.location=loc+q@(base_inv@delta)
  cam.rotation_mode='QUATERNION'
  cam.rotation_quaternion=q@(base_inv@q0)
  cam.data.lens=lens*ln/base[2]
  # preserve exact first/last frame and same cut marker. B2 is a real 2-frame insert.
  for prop in ['location','rotation_quaternion']:cam.keyframe_insert(prop,frame=f)
  cam.data.keyframe_insert('lens',frame=f)
 s.frame_set(kf);bpy.context.view_layer.update()
 bb2=project(p,cam.location,cam.rotation_quaternion,cam.data.lens);bc=clipped(bb2);re=np.abs(wh(bc)-wh(np.array(src)))/wh(np.array(src))
 results[f'B{i:02d}']={'key':kf,'subject':g,'source_bbox_est':src,'projected_clipped_bbox':bc.tolist(),'projected_unclipped_bbox':bb2.tolist(),'relative_extent_error':re.tolist(),'projected_extent_pass20':bool(max(re)<=.20),'camera_height_m':float(cam.location.z),'lens_mm':float(cam.data.lens),'camera_xyz':list(cam.location),'fit_score':score}
 print('CAM',i,kf,g,'bbox',np.round(bc,3),'err',np.round(re,3),'height',round(cam.location.z,3),'lens',round(cam.data.lens,2),flush=True)
s.frame_set(1052);s.render.filepath=str(O/'frames/f');bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-r2.blend'))
(O/'camera_receipt.json').write_text(json.dumps(results,indent=1))
for f in [1014,1052,1095,1175,1203,1313]:
 s.frame_set(f);s.render.filepath=str(O/'samples'/f'cam_{f}.png');bpy.ops.render.render(write_still=True)
