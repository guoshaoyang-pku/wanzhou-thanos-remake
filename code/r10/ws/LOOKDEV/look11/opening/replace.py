"""Replace the original A2 procedural stand-in with the production actor and props from A1."""
import bpy
from pathlib import Path
from mathutils import Vector, Matrix
import json,hashlib
CFG=Path('/data/r10render/look3/look6-4k60/config')
COLLECTION='TITAN | new bare-hand rig'
def swap(s):
    info=json.loads((CFG/'recipe.json').read_text())['scenes']['A1']
    source=Path(info['remote'])
    assert hashlib.file_digest(source.open('rb'),'sha256').hexdigest()==info['sha256']
    old=s.objects['titan']
    legacy=set([old,*old.children_recursive])
    assert len(legacy)==186
    active=bpy.data.collections['Titan | procedural']
    assert all(o in legacy for o in active.all_objects)
    active.hide_render=True
    for obj in legacy:
        obj.hide_render=True
        obj.hide_viewport=True
    assert not any(k in s.objects for k in ('TITAN_ROOT','TITAN_RIG','TITAN_SWORD_GRIP'))
    with bpy.data.libraries.load(str(source),link=False) as (src,dst):
        assert COLLECTION in src.collections
        dst.collections=[COLLECTION]
    rig=dst.collections[0]
    s.collection.children.link(rig)
    assert len(rig.all_objects)==56
    root=bpy.data.objects.new('A2 placement from A1',None)
    s.collection.objects.link(root)
    root.location=(2.24,15.34,-.36)
    root.scale=(.74,)*3
    root.rotation_euler.z=-.12
    assert any(c.type=='CHILD_OF' and c.target==rig.objects['TITAN_RIG'] for c in rig.objects['TITAN_SWORD_GRIP'].constraints)
    for name in ('TITAN_ROOT',):
        o=rig.objects[name];assert o.parent is None
        o.parent=root
        o.matrix_parent_inverse=Matrix.Identity(4)
    # New lights are linked just to the appended foreground of the reverse shot.
    def accent(name,position,colour,power,size):
        data=bpy.data.lights.new(name,'AREA')
        key=bpy.data.objects.new(name,data);s.collection.objects.link(key)
        key.location=position
        key.rotation_euler=(Vector((2.1,14.3,1.54))-key.location).to_track_quat('-Z','Y').to_euler()
        data.shape='DISK';data.size=size;data.energy=power;data.color=colour
        data.specular_factor=.32
        key.light_linking.receiver_collection=rig
    accent('A2 filtered dusk rim',(-.48,15.96,3.86),(1.,.7,.41),370,2.45)
    accent('A2 cool reflected sky',(3.64,11.48,4.34),(.57,.71,1.),118,3.55)
    s.frame_set(18)
    bpy.context.view_layer.update()
    assert len([o for o in s.objects if o.type=='ARMATURE' and o.name=='TITAN_RIG' and not o.hide_render])==1
    print('SWAPPED',len(legacy),len(rig.all_objects),[o.name for o in rig.all_objects if o.type=='MESH' and not o.hide_render],flush=True)
    return legacy,rig
def apply(s):
    if s.get('A2Hero'):return
    swap(s)
    s['A2Hero']=1
