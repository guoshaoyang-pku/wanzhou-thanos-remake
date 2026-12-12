"""PMX -> packed rig.blend (+ preview) using the project's pinned mmd_tools; isolated prefs. Args: -- pmx out.blend NAME"""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
P=Path('/Users/guoshaoyang/Desktop/workdir/video-replica-BV1cQCMzXET6')
sys.path.insert(0,str(P/'src/pmx/blender-scripts/addons'));sys.path.insert(0,str(P/'src/pmx/blender-scripts/wheels'))
import addon_utils
a=sys.argv[sys.argv.index('--')+1:]; pmx,out,name=a[0],a[1],a[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('mmd_tools',default_set=False)
assert bpy.ops.mmd_tools.import_model(filepath=pmx,scale=.08,clean_model=True,remove_doubles=False,rename_bones=False,log_level='WARNING')=={'FINISHED'}
objs=list(bpy.context.scene.objects)
root=next(o for o in objs if o.mmd_type=='ROOT'); root.name='SB_'+name
col=bpy.data.collections.new('CHAR_'+name); bpy.context.scene.collection.children.link(col)
for o in objs:
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=out,compress=True)
rig=[o for o in objs if o.type=='ARMATURE']
meshes=[o for o in objs if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)]
top=max((o.matrix_world@Vector(c)).z for o in meshes for c in o.bound_box) if meshes else 0
json.dump({'pmx':pmx,'root':root.name,'collection':col.name,'bones':len(rig[0].data.bones) if rig else 0,'top_z':top,
 'meshes':[(o.name,len(o.data.vertices)) for o in meshes],'blender':bpy.app.version_string},open(out[:-6]+'.json','w'),ensure_ascii=False,indent=1)
# preview card (not saved)
s=bpy.context.scene; s.render.engine='BLENDER_EEVEE_NEXT'; s.render.resolution_x=400; s.render.resolution_y=560
s.world=bpy.data.worlds.new('w'); s.world.use_nodes=True; s.world.node_tree.nodes['Background'].inputs[1].default_value=1.0
s.view_settings.view_transform='Standard'
cd=bpy.data.cameras.new('c'); c=bpy.data.objects.new('c',cd); s.collection.objects.link(c)
c.location=(0,-6,max(top,.5)/2); c.rotation_euler=(1.5708,0,0); cd.type='ORTHO'; cd.ortho_scale=max(top,.5)*1.15; s.camera=c
s.render.filepath=out[:-6]+'_preview.png'; bpy.ops.render.render(write_still=True)
print('PMX_OK',out,top)
