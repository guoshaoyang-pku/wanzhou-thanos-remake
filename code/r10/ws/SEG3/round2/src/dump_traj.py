import bpy,json
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
D=json.loads((O.parent/'build_receipt.json').read_text())
ob=bpy.data.objects
L,lr,lm,LP,lpm=[ob[n] for n in D['roles']['L']];E,er,em,EP,epm=[ob[n] for n in D['roles']['E']]
tr=ob['TITAN_RIG'];print('TB',[b.name for b in tr.pose.bones if any(k in b.name.lower() for k in ('head','eye','neck','spine_0','pelvis','foot'))][:40])
print('LB',[b.name for b in lr.pose.bones][:60])
dr=ob['德蕾琪娜_arm']
def tb(p):return tr.matrix_world@next(b for b in tr.pose.bones if b.name.startswith(p)).head
out={}
mag=ob.get('SEG3 giant star spear')
for f in range(1384,1883,2):
  s.frame_set(f)
  r={'cam':s.camera.name,'camloc':list(s.camera.matrix_world.translation),'lens':s.camera.data.lens,
     'Lroot':list(L.matrix_world.translation),'Lhead':list(lr.matrix_world@lr.pose.bones['頭'].head),
     'Eroot':list(E.matrix_world.translation),'Ehead':list(er.matrix_world@er.pose.bones['頭'].head),
     'Troot':list(ob['TITAN_ROOT'].matrix_world.translation),'Tsw':list(ob['TITAN_SWORD_GRIP'].matrix_world.translation),
     'Dhead':list(dr.matrix_world@dr.pose.bones['頭'].head),'DS':list(ob['SB_DRACAENE_PROP'].matrix_world.translation),
     'Lw':list(lpm.matrix_world.translation),'Ew':list(epm.matrix_world.translation)}
  try:r['Thead']=list(tb('head'))
  except StopIteration:pass
  if mag:r['mag']=list(mag.matrix_world.translation);r['magvis']=not mag.hide_render;r['magscale']=list(mag.matrix_world.to_scale())
  out[f]=r
(O/'tmp/traj.json').write_text(json.dumps(out))
print('DONE')
