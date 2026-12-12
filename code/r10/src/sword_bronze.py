"""Tint Thanos sword: hilt/guard toward dark bronze-gold, blade (Sable) stays light steel per source f60/f798/f1210 (texture-preserving multiply). Idempotent.
Blender -b X.blend --python sword_bronze.py -- OUT.blend"""
import bpy,sys
out=sys.argv[sys.argv.index('--')+1]
TINT={'Sable':(0.92,0.92,0.94,1),'Cobertor':(0.50,0.36,0.17,1),'Empunadura':(0.42,0.30,0.14,1)}
n=0
for m in bpy.data.materials:
    key=next((k for k in TINT if m.name.startswith(k)),None)
    if key is None and m.name.startswith('Mango'): key='Cobertor'
    if key is None or not m.use_nodes: continue
    nt=m.node_tree
    if 'LOR_bronze' in nt.nodes:
        nt.nodes['LOR_bronze'].inputs[7].default_value=TINT[key]; n+=1; continue
    bsdf=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED')
    link=next((l for l in nt.links if l.to_node==bsdf and l.to_socket.name=='Base Color'),None)
    mix=nt.nodes.new('ShaderNodeMix'); mix.name='LOR_bronze'; mix.data_type='RGBA'; mix.blend_type='MULTIPLY'
    mix.inputs['Factor'].default_value=1.0; mix.inputs[7].default_value=TINT[key]
    if link:
        nt.links.new(link.from_socket,mix.inputs[6]); nt.links.remove(link)
    else: mix.inputs[6].default_value=bsdf.inputs['Base Color'].default_value
    nt.links.new(mix.outputs[2],bsdf.inputs['Base Color'])
    n+=1
m=bpy.data.materials.get('TITAN brushed bronze')
if m:
    for x in m.node_tree.nodes:
        if x.type=='BUMP': x.inputs['Strength'].default_value=min(x.inputs['Strength'].default_value,0.015)
        if x.type=='BSDF_PRINCIPLED':
            for k in ('Anisotropic','Coat Weight'):
                if k in x.inputs and not x.inputs[k].is_linked: x.inputs[k].default_value=0.0
            print('BRONZE_BSDF', {i.name:(i.is_linked, getattr(i,'default_value',None) if not hasattr(getattr(i,'default_value',None),'__len__') else '') for i in x.inputs if i.name in ('Roughness','Metallic','Anisotropic','Specular IOR Level','Normal','Base Color')})
# Glowing eyes: the ripped face material drives emission from an emissive map; source eyes are not lit.
for o in bpy.data.objects:
    if o.name.startswith('TITAN.face') and o.type=='MESH':
        for sl in o.material_slots:
            if sl.material and sl.material.use_nodes:
                for x in sl.material.node_tree.nodes:
                    if x.type=='BSDF_PRINCIPLED': x.inputs['Emission Strength'].default_value=0.0
print('SWORD_BRONZE materials',n)
bpy.ops.wm.save_as_mainfile(filepath=out)
