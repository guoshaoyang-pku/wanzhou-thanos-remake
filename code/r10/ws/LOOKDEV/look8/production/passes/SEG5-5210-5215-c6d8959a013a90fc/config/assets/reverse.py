"""Ease the start of the reverse shot onto the arc above the terrain."""
def apply(scene):
    if scene.get('look8_reverse'):return
    cam=scene.objects['S3 2605 reverse lock']
    assert scene.get('look8_lock')
    for f,dz in [(2605,.408),(2606,.16),(2607,.033)]:
        scene.frame_set(f)
        cam.location.z+=dz
        cam.keyframe_insert('location',index=2,frame=f)
    for c in cam.animation_data.action.fcurves:
        if c.data_path=='location' and c.array_index==2:
            for k in c.keyframe_points:
                if 2605<=k.co.x<=2608:k.interpolation='LINEAR'
            c.update()
    scene['look8_reverse']=True
    scene.frame_set(2605)
