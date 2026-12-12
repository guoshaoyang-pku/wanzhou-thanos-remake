import bpy
s=bpy.context.scene;s.frame_set(2205)
for o in s.objects:
 if o.type=='LIGHT' or any(word in o.name.lower() for word in ['contact','flash','ray','sweep','trail','spark','streak','splash','slash','impact','flare','wipe','glint','aura']):
  if o.hide_render:continue
  if o.type=='LIGHT':v=o.data.energy
  else:v=list(o.scale)
  if (o.type=='LIGHT' and v>0.0001) or (o.type!='LIGHT' and max(v)>.001) or (o.name.startswith('C08') or 'slash' in o.name.lower()):
   print('FO',o.name,o.type,v,list(o.matrix_world.translation),flush=True)
print('COL',[(c.name,c.hide_render) for c in bpy.data.collections if any(w in c.name.lower() for w in ['fx','effect','trail','slash','light','spark'])],flush=True)
