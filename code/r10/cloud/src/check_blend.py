# Blender -b X.blend --disable-autoexec --python check_blend.py   -> prints CHECK_OK or CHECK_FAIL ...
import bpy,os
bad=[]
for l in bpy.data.libraries:
    p=bpy.path.abspath(l.filepath)
    if not os.access(p,os.R_OK): bad.append('lib-unreadable '+p)
for coll in (bpy.data.objects,bpy.data.meshes,bpy.data.materials,bpy.data.collections,bpy.data.armatures,bpy.data.node_groups,bpy.data.images):
    for d in coll:
        if getattr(d,'is_missing',False): bad.append('missing-id '+d.name)
for i in bpy.data.images:
    if i.source not in('FILE','SEQUENCE','MOVIE') or i.packed_file: continue
    if not os.path.exists(bpy.path.abspath(i.filepath,library=i.library)): bad.append('missing-img '+i.name)
for o in bpy.data.objects:
    for ps in getattr(o,'particle_systems',[]):
        if ps.point_cache.use_disk_cache: bad.append('disk-cache '+o.name)
    for m in o.modifiers:
        if m.type in('MESH_SEQUENCE_CACHE',): bad.append('cache-mod '+o.name)
s=bpy.context.scene
print('CHECK_LIBS',[l.filepath for l in bpy.data.libraries],'frames',s.frame_start,s.frame_end,'objs',len(bpy.data.objects))
print('CHECK_FAIL' if bad else 'CHECK_OK',bad[:20])
