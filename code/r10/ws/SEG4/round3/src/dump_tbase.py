"""Dump TITAN rest-of-shot pose basis used by SEG4 build.py (SHIELD-r4 frame 1154). Read-only on SHIELD."""
import bpy,json,sys
S=bpy.context.scene;O=bpy.data.objects
S.frame_set(1154);bpy.context.view_layer.update()
ta=O['TITAN_RIG']
d={p.name:{'mode':p.rotation_mode,'basis':[list(r) for r in p.matrix_basis]} for p in ta.pose.bones}
json.dump(d,open(sys.argv[-1],'w'))
print('DUMPED',len(d))
