import bpy,json,math
from pathlib import Path
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
W=Path(__file__).resolve().parents[1];S=bpy.context.scene;O=bpy.data.objects
T=O['TITAN_ROOT'];tw=O['TITAN_SWORD_GRIP']
names={'T':[o.name for o in T.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and 'helmet' not in o.name],'D':['德蕾琪娜_mesh'],'E':['艾尔妲_mesh'],'L':['林德薇恩_mesh']}
props={'T':tw,'D':O['SB_DRACAENE_PROP'],'E':O['SB_ELDREDA_PROP'],'L':O['SB_LINDVERNE_PROP']}
roots={'T':T,'D':O['SB_DRACAENE'],'E':O['SB_ELDREDA'],'L':O['SB_LINDVERNE']}
def pts(obs):
 dg=bpy.context.evaluated_depsgraph_get()
 result=[]
 for o in obs:
  e=o.evaluated_get(dg);result.extend(e.matrix_world@v.co for v in e.data.vertices)
 return result
def box(v):
 if not v:return None
 return [[round(min(p[i] for p in v),4),round(max(p[i] for p in v),4)] for i in range(3)]
def uvbox(p):
 uv=[world_to_camera_view(S,S.camera,v) for v in p];uv=[(x.x,1-x.y,x.z) for x in uv if x.z>.025]
 return box(uv)
rows=[]
for f in [1883,1900,1922,1932,1945,1982,2022,2055,2072,2115,2142,2182,2192,2221,2252,2272,2283,2316,2332,2342,2396,2412,2442,2452,2472,2491]:
 S.frame_set(f);bpy.context.view_layer.update()
 row={'f':f,'camera':S.camera.name,'campos':list(S.camera.location),'actors':{}}
 for tag in names:
  obs=[O[n] for n in names[tag] if not O[n].hide_render]
  if not obs:continue
  p=pts(obs)
  ws=[x for x in props[tag].children_recursive if x.type=='MESH' and not x.hide_render and '武器_mesh' in x.name] if tag!='T' else [x for x in props[tag].children_recursive if x.type=='MESH' and not x.hide_render]
  w=pts(ws)
  row['actors'][tag]={'root':list(roots[tag].location),'rootq':list(roots[tag].rotation_quaternion),'bounds':box(p),'uv':uvbox(p),'weapon':box(w),'weapon_uv':uvbox(w),'prop_center':list(props[tag].matrix_world.translation)}
 row['markers']=S.camera.name
 rows.append(row);print(json.dumps(row,ensure_ascii=False),flush=True)
(W/'probe.json').write_text(json.dumps(rows,indent=2))
