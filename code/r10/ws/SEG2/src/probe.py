import bpy,math,json
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene;O=bpy.data.objects;W=Path.cwd()
def info(o):
 return dict(name=o.name,matrix=[list(x) for x in o.matrix_world],location=list(o.location),scale=list(o.scale),parent=o.parent.name if o.parent else None,rot=list(o.rotation_quaternion),hide=o.hide_render)
out={}
for f in ([727,728,729] if 'CLASH' in bpy.data.filepath else [990,991,992,998,999]):
 s.frame_set(f);bpy.context.view_layer.update()
 ov={o.override_library.reference.name:o for o in s.objects if o.override_library}
 a=ov['TITAN_RIG'];r=ov['TITAN_ROOT'];w=ov['TITAN_SWORD_GRIP']
 def b(n):return next(x for x in a.pose.bones if x.name==n or x.name.startswith(n+'_'))
 row={'camera':info(s.camera),'lens':s.camera.data.lens,'root':info(r),'arm':info(a),'sword':info(w),'props':{k:a[k] for k in ['JawOpen','Blink','FaceBrow','Smirk','TwoHandGrip']},'bones':{p.name:{'basis':[list(x) for x in p.matrix_basis],'head':list(a.matrix_world@p.head)} for p in a.pose.bones},'objects':{o.name:info(o) for o in s.objects if o.name.startswith('SB_')}}
 out[f]=row
 print('FRAME',f,'root',r.location[:],r.scale[:],r.rotation_quaternion[:],'sword',w.matrix_world.translation[:],'camera',s.camera.name,s.camera.location[:],s.camera.data.lens,'props',row['props'],'feet',[(k,list(a.matrix_world@b('CTRL_Foot_IK.'+k).head)) for k in 'LR'])
print('MARKERS',[(x.frame,x.camera.name if x.camera else '') for x in s.timeline_markers])
print('SWORD',[(x.name,x.type,x.parent.name if x.parent else None,x.library.filepath if x.library else '') for x in w.children_recursive][:40])
print('ARM',a.matrix_world.to_scale()[:])
print('SCENE',len(s.objects))
(W/('witness/clash_end.json' if 'CLASH' in bpy.data.filepath else 'witness/shield_start.json')).write_text(json.dumps(out,indent=2))
