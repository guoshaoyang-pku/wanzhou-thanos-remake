# Blender -b IN.blend --disable-autoexec --python pack_blend.py -- OUT.blend DEPS.txt
# Packs every image in the main file, makes all library paths relative to OUT, saves OUT,
# and writes the absolute paths of all (recursively) linked library files to DEPS.txt.
import bpy,os,sys
out,deps=sys.argv[sys.argv.index('--')+1:][:2]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all()
miss=[i.name for i in bpy.data.images if i.source in('FILE','SEQUENCE') and not i.packed_file and not i.library]
assert not miss, f"unpackable images: {miss}"
libs=[os.path.normpath(bpy.path.abspath(l.filepath)) for l in bpy.data.libraries]
for p in libs: assert os.path.exists(p), p
bpy.ops.wm.save_as_mainfile(filepath=out,relative_remap=True,compress=True,copy=True)
# re-open to make library paths relative to the new location
bpy.ops.wm.open_mainfile(filepath=out,load_ui=False)
for l in bpy.data.libraries:
    a=os.path.normpath(bpy.path.abspath(l.filepath)); l.filepath=bpy.path.relpath(a)
    print("PACK_LIB",l.filepath)
bpy.ops.wm.save_mainfile(compress=True)
# libraries of libraries (they were verified self-contained, but collect anyway)
allp=set(libs)
for l in bpy.data.libraries:
    if l.parent: allp.add(os.path.normpath(bpy.path.abspath(l.filepath)))
open(deps,'w').write('\n'.join(sorted(allp))+'\n')
print("PACK_OK",out,len(allp),"libs")
s=bpy.context.scene; open(out[:-6]+'.range','w').write(f"{s.frame_start} {s.frame_end}\n")
