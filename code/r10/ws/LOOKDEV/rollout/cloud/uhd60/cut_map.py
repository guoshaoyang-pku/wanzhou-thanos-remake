import bpy,json
s=bpy.context.scene
m=sorted((x.frame,x.camera.name) for x in s.timeline_markers if x.camera)
print('CUT_MAP',json.dumps({'start':s.frame_start,'end':s.frame_end,'markers':m},ensure_ascii=False))
