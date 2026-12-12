from pathlib import Path
W=Path(__file__).resolve().parents[1]
s=(W/'src/grip_refine.py').read_text().split("before={'r':stat")[0].replace("plate_candidate_D.blend","f1000_candidate.blend")
exec(compile(s,str(W/'src/grip_refine.py'),'exec'))
r={'r':stat(body,'r'),'l':stat(left,'l')}
assert all(x['min_mm']<10 and x['negative_gt3mm']==0 for side in r.values() for x in side.values())
assert len(a.data.bones)==133 and float(a['TwoHandGrip'])==1
assert not any('gauntlet' in o.name.lower() or 'gems' in o.name.lower() for o in bpy.data.objects)
assert bpy.data.objects['TITAN.helmet'].hide_render
keys={}
for prop,objs,keyname in [('OverheadPlateFit',['TITAN.shell.L','TITAN.shell.R','TITAN.shell.Chest','TITAN.shell.Abdomen'],'Overhead plate seam'),('OverheadCorrective',['TITAN.body','TITAN.left_bare_forearm'],'Overhead seam corrective')]:
 vals=[]
 for v in (1.,0.,1.):
  a[prop]=v;a.update_tag();update()
  q=[float(bpy.data.objects[n].data.shape_keys.key_blocks[keyname].value) for n in objs]
  assert all(abs(x-v)<1e-6 for x in q),(prop,v,q)
  vals.append(q)
 keys[prop]=vals
# actual final armor/body intersections after reopening; counts include deliberate underlayer intersection and are not a penetration-depth metric
names=['TITAN.shell.L','TITAN.shell.R','TITAN.shell.Chest','TITAN.shell.Abdomen','TITAN.body','TITAN.cuff.R','TITAN.cuff.L']
ts={n:tree(bpy.data.objects[n]) for n in names}
ov={n:{j:len(ts[n].overlap(ts[j])) for j in names if j!=n} for n in names[:4]}
out={'grip':r,'corrective_toggles':keys,'overlap':ov,'bones':len(a.data.bones)}
(W/'qa/reopen_final.json').write_text(json.dumps(out,indent=2))
print('REOPEN_PASS',json.dumps({'max_pen_proxy_mm':max(x['negative_max_mm'] for z in r.values() for x in z.values()),'max_min_mm':max(x['min_mm'] for z in r.values() for x in z.values()),'overlap_with_body':sum(x['TITAN.body'] for x in ov.values()),'toggles':keys}),flush=True)
