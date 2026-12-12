import bpy, pathlib,json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
W=pathlib.Path(__file__).resolve().parents[1]
def arr(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();x=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',x);ev.to_mesh_clear();M=np.array(ev.matrix_world);return x.reshape(-1,3)@M[:3,:3].T+M[:3,3]
def tree(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();v=[ev.matrix_world@x.co for x in m.vertices];f=[tuple(p.vertices) for p in m.polygons];ev.to_mesh_clear();return BVHTree.FromPolygons(v,f)
def stats(a):
 g=tree(next(o for o in bpy.data.objects['TITAN_SWORD_GRIP'].children_recursive if o.name.startswith('Cylinder001')));out={}
 for side,name in [('r','TITAN.body'),('l','TITAN.left_bare_forearm')]:
  o=bpy.data.objects[name];x=arr(o);gn={v.index:v.name for v in o.vertex_groups}
  per={}
  for group in ('palm','index','middle','ring','pinky','thumb'):
   ids=[]
   for v in o.data.vertices:
    w=sum(h.weight for h in v.groups if ('_'+side+'_') in gn[h.group] and ((gn[h.group].startswith('hand_') or 'metacarpal_' in gn[h.group]) if group=='palm' else (gn[h.group].startswith(group+'_') and 'metacarpal' not in gn[h.group])))
    if w>.60:ids.append(v.index)
   hits=[(Vector(x[i]),g.find_nearest(Vector(x[i]))) for i in ids]
   ds=np.array([h[3] for p,h in hits]);s=np.array([(p-h[0]).dot(h[1]) for p,h in hits])
   per[group]={'n':len(ids),'min_mm':float(ds.min()*1000),'negative_max_mm':float(max(0,-s.min())*1000),'negative_gt3mm':int((s<-.003).sum())}
  out[side]=per
 return out
res={}
for name in ('baseline','f1000_candidate'):
 bpy.ops.wm.open_mainfile(filepath=str(W/(name+'.blend')))
 a=bpy.data.objects['TITAN_RIG'];assert not any('gauntlet' in o.name.lower() or 'gems' in o.name.lower() for o in bpy.data.objects)
 assert bpy.data.objects['TITAN.helmet'].hide_render
 assert bpy.data.objects['TITAN_SWORD_GRIP'].constraints[0].target==a and a['TwoHandGrip']==1
 res[name]={'grip':stats(a),'bones':len(a.data.bones)}
 if name!='baseline':
  def setv(v):
   a['OverheadCorrective']=float(v);a.update_tag();bpy.context.view_layer.update()
  def values():
   return {n:float(bpy.data.objects[n].data.shape_keys.key_blocks['Overhead seam corrective'].value) for n in ('TITAN.body','TITAN.left_bare_forearm')}
  one=values();setv(0);zero=values();setv(1);again=values()
  assert all(abs(v-1)<1e-6 for v in one.values()) and all(abs(v)<1e-6 for v in zero.values()) and all(abs(v-1)<1e-6 for v in again.values())
  res[name]['corrective_driver_toggle']=[one,zero,again]
(W/'qa/reopen.json').write_text(json.dumps(res,indent=2))
print('REOPEN_OK', {k:{'Lthumb':v['grip']['l']['thumb'],'Rpalm':v['grip']['r']['palm'],'Lpalm':v['grip']['l']['palm']} for k,v in res.items()},flush=True)
