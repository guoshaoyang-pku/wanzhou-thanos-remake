"""Compare native Blender subframe evaluation with the doubled render clock."""
import bpy,json,math,sys
s=bpy.context.scene
markers=sorted((m.frame,m.camera) for m in s.timeline_markers if m.camera)
if not markers:markers=[(s.frame_start,s.camera)]
def flatten(value):
    if isinstance(value,(float,int,bool)):return [float(value)]
    try:return [float(x) for x in value]
    except (ValueError,TypeError):return []
def captures(camera):
    sig={}
    for o in s.objects:
        if o.type in ('ARMATURE','CAMERA','LIGHT','EMPTY','MESH'):
            sig['obj '+o.name]=[float(x) for row in o.matrix_world for x in row]
        if o.type=='ARMATURE':
            for b in o.pose.bones:
                if b.name.startswith(('hand','upperarm','foot','pelvis','spine','CTRL')) or b.name in ('頭','首','上半身','センター','右ひじ','左ひじ'):
                    sig['pose '+o.name+'/'+b.name]=[float(x) for row in b.matrix for x in row]
        if o.type=='CAMERA':sig['lens '+o.name]=[o.data.lens]
        if o.type=='LIGHT':sig['light '+o.name]=[o.data.energy,*o.data.color]
    ids=[*bpy.data.objects,*bpy.data.materials,*bpy.data.worlds,*bpy.data.node_groups,*bpy.data.lights,*bpy.data.cameras,*bpy.data.shape_keys,s]
    ids += [i.node_tree for i in ids if getattr(i,'node_tree',None)]
    for i in ids:
        if i.animation_data:
            for d in i.animation_data.drivers:
                try:value=i.path_resolve(d.data_path,d.array_index)
                except (ValueError,TypeError):
                    try:value=i.path_resolve(d.data_path)
                    except (ValueError,TypeError,KeyError):continue
                sig['driver '+i.name+'/'+d.data_path]=flatten(value)
    return sig
def original(t):
    s.frame_set(int(t),subframe=t-int(t));bpy.context.view_layer.update()
    return captures(s.camera)
probe=sorted(set([s.frame_start+.5,(s.frame_start+s.frame_end)//2+.5,s.frame_end-.5,
        *[t-.5 for t,_ in markers[1:3]],*[t+.5 for t,_ in markers[1:3]]]))
probe=[t for t in probe if s.frame_start<=t<=s.frame_end+.5]
before={t:original(t) for t in probe}
for m in s.timeline_markers:
    if m.camera:m.camera=None
s.render.frame_map_old=1;s.render.frame_map_new=2
out=[]
for t in probe:
    cam=next((c for fr,c in reversed(markers) if fr<=t),markers[0][1])
    s.camera=cam;s.frame_set(round(2*t));bpy.context.view_layer.update()
    curr=captures(cam);old=before[t]
    diff=sorted([(max([0]+[abs(a-b) for a,b in zip(old[k],curr[k])]),k) for k in old.keys()&curr.keys()],reverse=True)
    out.append(dict(t=t,native=s.frame_current_final,camera=cam.name,changed=sum(v>.001 for v,k in diff),max=diff[:3]))
print('TIME_AUDIT',json.dumps(out),flush=True)
