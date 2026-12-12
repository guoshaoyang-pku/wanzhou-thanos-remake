import bpy,json,collections
s=bpy.context.scene
print('SCENE',s.name,s.render.engine,s.frame_start,s.frame_end,s.render.resolution_x,s.render.resolution_y,s.camera and s.camera.name, 'compositor', s.use_nodes, s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure)
try: print('EEVEE samples',s.eevee.taa_render_samples, 'shadows', s.eevee.use_shadows, 'volumes', s.eevee.volumetric_tile_size, s.eevee.use_raytracing)
except Exception as e: print(e)
if s.use_nodes and s.node_tree:
    print('COMP nodes',[ (n.type,n.name) for n in s.node_tree.nodes])
print('scenes',[x.name for x in bpy.data.scenes])
# characters: armatures and meshes parented
for o in bpy.data.objects:
    if o.type=='ARMATURE': print('ARM',o.name, [c.name for c in o.children][:10])
cnt=collections.Counter()
for o in bpy.data.objects:
    if o.type!='MESH': continue
    mats=[m.name for m in o.data.materials if m]
    if any(k in ''.join(mats) for k in '颜脸面肌发体眼服'):
        print('MESH',o.name,len(o.data.vertices),'mods',[m.type for m in o.modifiers],'hide_render',o.hide_render, 'parent',o.parent and o.parent.name)
        for m in o.data.materials:
            if m and m.use_nodes: print('   MAT',m.name,[n.type for n in m.node_tree.nodes][:14], m.blend_method if hasattr(m,'blend_method') else '')
print('LIGHTS',[(o.name,o.data.type,round(o.data.energy,1)) for o in bpy.data.objects if o.type=='LIGHT'][:40])
print('WORLD', s.world and s.world.name)
