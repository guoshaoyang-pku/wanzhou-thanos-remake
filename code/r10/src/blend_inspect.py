import bpy,json
s=bpy.context.scene
def fcs(idb):
    ad=getattr(idb,'animation_data',None)
    if not ad or not ad.action: return []
    out=[]
    try:
        for l in ad.action.layers:
            for st in l.strips:
                cb=st.channelbag(ad.action_slot)
                if cb: out+=[(f.data_path,f.array_index,len(f.keyframe_points),[round(k.co[0]) for k in f.keyframe_points][:8]) for f in cb.fcurves]
    except Exception: out=[(f.data_path,f.array_index,len(f.keyframe_points)) for f in ad.action.fcurves]
    return out
r={'file':bpy.data.filepath,'range':[s.frame_start,s.frame_end],'res':[s.render.resolution_x,s.render.resolution_y],'engine':s.render.engine,'cam':s.camera.name,'n_obj':len(bpy.data.objects)}
anim={}
for o in bpy.data.objects:
    f=fcs(o)
    if f: anim[o.name]=[(p,i,n) for p,i,n,*_ in f][:6]+([f'...{len(f)}'] if len(f)>6 else [])
    if o.type=='MESH' and o.data.shape_keys:
        k=fcs(o.data.shape_keys)
        if k: anim[o.name+'#shapekeys']=len(k)
    if o.type=='CAMERA':
        k=fcs(o.data)
        if k: anim[o.name+'#camdata']=[(p,i,n) for p,i,n,*_ in k]
r['anim']=anim
print('INSPECT '+json.dumps(r,ensure_ascii=False))
