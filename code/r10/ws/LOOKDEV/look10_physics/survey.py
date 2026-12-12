import bpy,sys,json,hashlib
from pathlib import Path
tag=sys.argv[-1];s=bpy.context.scene
d=json.load(open('/data/r10render/look3/look6-4k60/config/recipe.json'))['scenes'][tag]
assert hashlib.file_digest(open(bpy.data.filepath,'rb'),'sha256').hexdigest()==d['sha256']
print('INS',tag,s.frame_start,s.frame_end,[(m.frame,m.camera.name) for m in s.timeline_markers if m.camera])
for o in s.objects:
    a=o.animation_data
    if not a or not a.action or o.type not in {'MESH','ARMATURE','EMPTY','CURVE'}:continue
    if o.type!='ARMATURE' and not any(k in o.name.upper() for k in ('RIG','ROOT','SB_','TITAN','BLADE','SWORD','SHIELD','BODY','WPN','DRAC','WEAPON','PROP')):continue
    print('INS',o.name,o.type,o.parent and o.parent.name,o.rotation_mode,a.action.name,len(a.action.fcurves),[i.data_path for i in a.action.fcurves if i.array_index==0][:6])
    if o.type=='ARMATURE':print('BONES',[b.name for b in o.pose.bones if any(t in b.name.lower() for t in ('spine','head','neck','pelvis','upperarm','forearm','hand_','foot_','頭','首','上半身','腕','足首','センター'))][:45])
print('INS OK')
