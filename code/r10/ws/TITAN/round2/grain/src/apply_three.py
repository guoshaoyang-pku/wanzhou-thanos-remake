import bpy,pathlib,hashlib,json
W=pathlib.Path(__file__).resolve().parents[1]
syscfg={}
exec(compile((W/'src/apply_quality.py').read_text().split("if __name__")[0],str(W/'src/apply_quality.py'),'exec'),syscfg)
backups=json.loads((W/'qa/backups.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def quality(sc):return {n:getattr(sc.eevee,n) for n in ('taa_render_samples','shadow_ray_count','shadow_step_count')}
def sig(sc):
 def mat(m):
  nt=m.node_tree
  if not nt:return (m.name,None)
  return (m.name,[(n.name,n.bl_idname,[(s.name,repr(s.default_value) if hasattr(s,'default_value') and not hasattr(s.default_value,'__len__') else (list(s.default_value) if hasattr(s,'default_value') else None)) for s in n.inputs],getattr(getattr(n,'image',None),'name',None)) for n in nt.nodes],[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in nt.links])
 # Use stable scalar/list values, not object pointers. Restrict to character and sword material trees.
 def safe(v):
  if isinstance(v,(bool,int,float,str)):return v
  try:return list(v)
  except:return str(v)
 def matsig(m):
  if not m.node_tree:return [m.name]
  return [m.name,[[n.name,n.bl_idname,[[p.name,safe(p.default_value)] for p in n.inputs if hasattr(p,'default_value')],getattr(getattr(n,'image',None),'name',None)] for n in m.node_tree.nodes],[[l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name] for l in m.node_tree.links]]
 rig=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT'];sw=bpy.data.objects['TITAN_SWORD_GRIP']
 objs=[root,*root.children_recursive,sw,*sw.children_recursive]
 ms={m for o in objs if o.type=='MESH' for m in o.data.materials if m}
 def flat(m):return [float(x) for r in m for x in r]
 lights={o.name:[flat(o.matrix_world),o.data.energy,list(o.data.color),o.data.use_shadow,o.data.use_shadow_jitter] for o in sc.objects if o.type=='LIGHT'}
 c=sc.camera
 return {'camera':[flat(c.matrix_world),c.data.lens,c.data.shift_x,c.data.shift_y],'lights':lights,'frame':[sc.frame_start,sc.frame_end,sc.frame_current,sc.render.fps,sc.render.resolution_x,sc.render.resolution_y],'root':flat(root.matrix_world),'sword':flat(sw.matrix_world),'bones':{p.name:flat(p.matrix_basis) for p in rig.pose.bones},'objects':sorted((o.name,o.type,o.hide_render,len(o.data.vertices) if o.type=='MESH' else 0) for o in objs),'materials':[matsig(m) for m in sorted(ms,key=lambda x:x.name)],'images':sorted((im.name,tuple(im.size),bool(im.packed_file),im.filepath) for im in bpy.data.images if im.source=='FILE')}
def jhash(o):return hashlib.sha256(json.dumps(o,sort_keys=True,default=str).encode()).hexdigest()
out={}
for k,r in backups.items():
 target=pathlib.Path(r['target']);backup=pathlib.Path(r['backup'])
 assert sha(target)==sha(backup)==r['sha256'],(k,'input changed since backup, stop')
 bpy.ops.wm.open_mainfile(filepath=str(target));bpy.context.preferences.filepaths.save_version=0
 sc=bpy.context.scene;before=quality(sc);h=jhash(sig(sc))
 # Only modify the actual scene's quality. Record the required host settings on the source rig as metadata.
 syscfg['apply_quality'](sc)
 if k=='rig':
  root=bpy.data.objects['TITAN_ROOT'];root['R10_grain_min_taa_samples']=96;root['R10_grain_shadow_rays']=4
 after=quality(sc);h1=jhash(sig(sc));assert h==h1,(k,'unexpected scene change before save')
 bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
 bpy.ops.wm.open_mainfile(filepath=str(target));sc=bpy.context.scene;h2=jhash(sig(sc))
 assert h2==h,(k,'scene fingerprint changed on reopen')
 assert quality(sc)==after
 out[k]={'before':before,'after':after,'before_sha256':r['sha256'],'after_sha256':sha(target),'unchanged_scene_fingerprint':h,'reopen_pass':True}
 print('SAVED_REOPENED',k,out[k],flush=True)
(W/'qa/applied.json').write_text(json.dumps(out,indent=2))
