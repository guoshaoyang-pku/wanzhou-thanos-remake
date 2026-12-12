import bpy,json
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene;O=bpy.data.objects
r=O['TITAN_ROOT'];p=O['TITAN_SWORD_GRIP'];a=O['TITAN_RIG']
sel=[r]+list(r.children_recursive)+[p]+list(p.children_recursive)
print('ROOTTREE',[(o.name,o.type,o.parent.name if o.parent else None,o.hide_render,tuple(o.dimensions)) for o in sel])
print('MATSWORD',[(o.name,len(o.data.vertices),len(o.data.polygons),[(m.name if m else '') for m in o.data.materials],[[min(v.co[k] for v in o.data.vertices),max(v.co[k] for v in o.data.vertices)] for k in range(3)]) for o in p.children_recursive if o.type=='MESH'])
print('ROOT MAT',list(map(list,r.matrix_world)),'ARM MAT',list(map(list,a.matrix_world)),'SWORD MAT',list(map(list,p.matrix_world)))
c=p.constraints[0];print('CHILD',list(map(list,c.inverse_matrix)),list(map(list,p.matrix_basis)))
print('ANIM',[(o.name,o.animation_data.action.name if o.animation_data and o.animation_data.action else None) for o in sel])
out={'names':list(dict.fromkeys(o.name for o in sel)),'sword_meshes':[o.name for o in p.children_recursive if o.type=='MESH'],'body_meshes':[o.name for o in r.children_recursive if o.type=='MESH' and not o.hide_render]}
assert all(o.type not in ('CAMERA','LIGHT') for o in sel)
Path('witness/link_names.json').write_text(json.dumps(out,indent=2))
