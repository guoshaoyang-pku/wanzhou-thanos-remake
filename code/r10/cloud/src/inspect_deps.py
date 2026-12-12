import bpy,os,sys
s=bpy.context.scene
print("SCENE",s.name,s.frame_start,s.frame_end,s.render.engine,s.render.fps)
for l in bpy.data.libraries: print("LIB",l.filepath,bpy.path.abspath(l.filepath),os.path.exists(bpy.path.abspath(l.filepath)))
for i in bpy.data.images:
    if i.source in('FILE','SEQUENCE','MOVIE'):
        p=bpy.path.abspath(i.filepath,library=i.library) if i.filepath else ''
        print("IMG",i.name,i.source,bool(i.packed_file),i.library.filepath if i.library else '-',i.filepath,os.path.exists(p) if p else None)
for t in ('sounds','fonts','volumes','cache_files','movieclips'):
    for d in getattr(bpy.data,t):
        fp=getattr(d,'filepath','')
        print("OTHER",t,d.name,fp,getattr(d,'packed_file',None) is not None)
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type in('MESH_SEQUENCE_CACHE','OCEAN','FLUID','DYNAMIC_PAINT'): print("MOD",o.name,m.type)
    if o.type=='VOLUME': print("VOL",o.name)
print("TEXTS",[t.name for t in bpy.data.texts])
