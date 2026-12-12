import bpy,sys
s=bpy.context.scene;out=sys.argv[sys.argv.index('--')+1];s.frame_set(1586)
def r(t):s.render.filepath=out+'/'+t+'.png';bpy.ops.render.render(write_still=True)
for o in s.objects:
  if o.name.startswith('ENVC smoke'):o.hide_render=True
r('nosmoke')
for o in s.objects:
  if o.name.startswith('ENVC') and 'ridge' not in o.name and o.type=='MESH' and ('hills' in o.name or 'mountains' in o.name or 'range' in o.name):o.hide_render=True
r('nosmoke_nomount')
