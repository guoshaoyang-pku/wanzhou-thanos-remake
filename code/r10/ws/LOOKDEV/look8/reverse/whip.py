"""Keep S2's low pass clear of the terrain. Only change camera height."""
def apply(scene):
    if scene.get('look8_whip'):return
    assert scene.get('look8_lock')
    cam=scene.objects['S2 2536 whip sword lock']
    for frame,dz in [(2552,.027),(2553,.185),(2554,.115),(2555,.059),(2556,.019)]:
        scene.frame_set(frame)
        cam.location.z+=dz
        cam.keyframe_insert('location',index=2,frame=frame)
    for c in cam.animation_data.action.fcurves:
        if c.data_path=='location' and c.array_index==2:
            for k in c.keyframe_points:
                if 2551<=k.co.x<=2557:k.interpolation='LINEAR'
            c.update()
    scene['look8_whip']=True
    scene.frame_set(2551)
