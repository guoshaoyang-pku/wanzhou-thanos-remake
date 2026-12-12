import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector,Quaternion
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;V=Vector
trials={
 1014:[
 ((-1.95,-.32,.65),(-.28,.02,1.13),35),
 ((-2.25,-.75,.65),(-.25,.02,1.2),39),
 ((-2.2,-.30,.65),(-.30,.05,1.22),35)],
 1052:[
 ((-.8,-2.35,.48),(-.40,.23,.95),41),
 ((-.45,-2.35,.48),(-.38,.30,.99),43),
 ((-1.1,-2.05,.48),(-.32,.20,.92),39),
 ((-.75,-2.10,.48),(-.27,.18,.88),38)],
 1313:[
 ((.75,1.10,1.55),(-1.07,-.42,.48),52),
 ((.40,.85,1.55),(-.98,-.42,.47),55),
 ((.60,-.8,1.55),(-.93,-.33,.48),55),
 ((-1.45,1.65,1.55),(-.92,-.38,.47),57)],
 1203:[
 ((1.85,.02,.36),(.28,1.47,1.93),36),
 ((.92,-.28,.36),(.20,1.48,1.89),32),
 ((-.15,-.60,.36),(.30,1.48,1.86),33)]
}
for f,choices in trials.items():
 s.frame_set(f);c=s.camera
 for i,(loc,look,lens) in enumerate(choices):
  c.location=loc;c.rotation_mode='QUATERNION';c.rotation_quaternion=(V(look)-V(loc)).to_track_quat('-Z','Y');c.data.lens=lens
  c.keyframe_insert('location',frame=f);c.keyframe_insert('rotation_quaternion',frame=f);c.data.keyframe_insert('lens',frame=f)
  s.frame_set(f);bpy.context.view_layer.update()
  s.render.filepath=str(O/'samples'/f'trial_{f}_{i}.png');bpy.ops.render.render(write_still=True)
