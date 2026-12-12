import bpy
s=bpy.context.scene; r=[]
for o in s.objects:
    for p in o.particle_systems: r.append(('PSYS',o.name,p.settings.type,p.point_cache.is_baked))
    for m in o.modifiers:
        if m.type in('CLOTH','SOFT_BODY','FLUID','DYNAMIC_PAINT','OCEAN','COLLISION'): r.append((m.type,o.name))
        if m.type=='NODES' and m.node_group:
            for n in m.node_group.nodes:
                if n.bl_idname in('GeometryNodeSimulationInput','GeometryNodeSimulationOutput','GeometryNodeBake'): r.append(('GNSIM',o.name,n.bl_idname))
print('SIM',bool(s.rigidbody_world),r[:30],len(r))
