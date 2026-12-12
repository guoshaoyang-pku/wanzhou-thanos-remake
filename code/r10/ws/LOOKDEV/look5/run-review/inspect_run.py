import bpy, json
s=bpy.context.scene
rig=next(o for o in s.objects if o.override_library and o.override_library.reference.name=='TITAN_RIG')
def bone(base):
    return next(b for b in rig.pose.bones if b.name==base or b.name.startswith(base+'_'))
for f in (348,352,356,360,364,368,372,376):
    s.frame_set(f);bpy.context.view_layer.update()
    def pose(side):
        names=['clavicle','upperarm','lowerarm','hand','middle_01','foot','thigh']
        bones={n:bone(n+'_'+side) for n in names}
        pos={n:[round(x,1) for x in b.head-bones['upperarm'].head] for n,b in bones.items()}
        pos['angles']=[round(x,1) for x in (57.296*(bones['upperarm'].head-bones['lowerarm'].head).angle(bones['hand'].head-bones['lowerarm'].head),
             57.296*(bones['hand'].head-bones['lowerarm'].head).angle(bones['middle_01'].head-bones['hand'].head))]
        return pos
    print('RUN',f,json.dumps({k:pose(k) for k in 'lr'}))
print('SCALES',rig.matrix_world.to_scale()[:],[(p.name,p.rotation_mode,p.parent.name if p.parent else None) for p in rig.pose.bones if p.name.startswith(('lowerarm','hand_','middle_01','CTRL_Armor'))])
