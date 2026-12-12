import bpy
s=bpy.context.scene
ov={o.override_library.reference.name:o for o in s.objects if o.override_library}
sw=ov['TITAN_SWORD_GRIP']
print('LIBS',[l.filepath for l in bpy.data.libraries])
for o in sw.children_recursive:
  print('SW',o.name,o.type,o.hide_render,[(sl.link,sl.material.name if sl.material else None, sl.material.library is not None if sl.material else None) for sl in o.material_slots] if o.type=='MESH' else '')
for m in bpy.data.materials:
  if any(m.name.startswith(k) for k in ('Sable','Cobertor','Empunadura','Mango','TITAN brushed')):
    print('MAT',m.name,m.library, [n.type+':'+n.name for n in m.node_tree.nodes] if m.use_nodes else '')
print('CAMS',[(o.name,o.data.lens) for o in s.objects if o.type=='CAMERA'])
print('MARK',[(m.name,m.frame,m.camera.name if m.camera else None) for m in s.timeline_markers])
print('EEVEE',s.eevee.taa_render_samples,s.render.engine,s.eevee.shadow_ray_count)
for n in ['SB_DRACAENE','SB_LINDVERNE','SB_DRACAENE_PROP']:
  o=bpy.data.objects[n];print(n,o.location[:],o.rotation_mode,o.rotation_quaternion[:],o.scale[:])
print('ROOT',ov['TITAN_ROOT'].scale[:],ov['TITAN_ROOT'].location[:])
import collections
print('OBJ', len(s.objects), [o.name for o in s.objects if not o.hide_render and o.type in('MESH','LIGHT')][:80])
