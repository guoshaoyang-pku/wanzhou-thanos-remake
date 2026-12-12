import bpy,json
from pathlib import Path
W=Path.cwd()
out={}
for n in ['TITAN_ROOT','TITAN_RIG']:
 ob=next(o for o in bpy.data.objects if o.override_library and o.override_library.reference.name==n)
 a=ob.animation_data.action;assert a
 cs=[]
 for f in a.fcurves:
  cs.append({'path':f.data_path,'index':f.array_index,'coords':[float(x) for p in f.keyframe_points for x in p.co],'interpolation':[p.interpolation for p in f.keyframe_points],'group':f.group.name if f.group else None})
 out[n]={'name':a.name,'curves':cs}
 print('EXPORT',n,a.name,len(cs),sum(len(x['coords'])//2 for x in cs),flush=True)
(W/'witness/baked_actions.json').write_text(json.dumps(out,separators=(',',':')))
