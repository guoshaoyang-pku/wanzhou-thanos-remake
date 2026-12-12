"""Unwrap equivalent quaternion keys before the camera is sampled at 60 Hz."""
def apply(scene):
    if scene.get('look8_overhead'):return
    assert scene.get('look8_ground_shield')
    cam=scene.objects['SEG3 C5']
    assert cam.rotation_mode=='QUATERNION'
    rows=[]
    for f in range(1809,1812):
        scene.frame_set(f)
        q=cam.rotation_quaternion.copy()
        if rows and rows[-1][1].dot(q)<0:
            q.negate()
            print('DATA SIGN',f,flush=True)
        rows.append((f,q))
    for f,q in rows:
        cam.rotation_quaternion=q
        cam.keyframe_insert('rotation_quaternion',frame=f)
    for c in cam.animation_data.action.fcurves:
        if c.data_path=='rotation_quaternion':
            for k in c.keyframe_points:
                if 1809<=k.co.x<=1810:k.interpolation='LINEAR'
            c.update()
    scene['look8_overhead']=True
    scene.frame_set(1809)
