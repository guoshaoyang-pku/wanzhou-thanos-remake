"""Final camera-only pass. Absolute 4K frame IDs; no reference imagery in scene."""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector,Euler
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
V=Vector
def apply(f,loc,aim,lens,ang):
 s.frame_set(f);c=s.camera;c.location=loc
 q=(V(aim)-c.location).to_track_quat('-Z','Y')
 c.rotation_quaternion=q@Euler(tuple(math.radians(a) for a in ang),'XYZ').to_quaternion();c.data.lens=lens
 for prop in ('location','rotation_quaternion'):c.keyframe_insert(prop,frame=f)
 c.data.keyframe_insert('lens',frame=f)
# B0: react to upward leap, pan late; do not add B0's missing earlier frames.
for f in range(990,999):
 j=f-990
 pitch=-4+min(j,6)*3.1
 yaw=1.5-min(j,6)*1.0
 apply(f,(0,-3,.38),(0,.3,1.0),28,(pitch,yaw,-1.2))
# B9/B11: attacker-only upper-body low angle; preserve swing arcs and cuts.
for a,b,l0,l1,p0,p1,look,ang in [
 (1185,1222,38,40,(1.65,-.35,.36),(1.19,-.31,.40),(.40,1.46,1.72),(-27,23,-7)),
 (1236,1262,39,39,(1.58,-.33,.30),(1.24,-.30,.35),(.40,1.46,1.72),(-24,22,-5))]:
 for f in range(a,b):
  t=(f-a)/(b-a-1);loc=V(p0).lerp(V(p1),t);yaw,pitch,bank=ang
  apply(f,loc,look,l0+(l1-l0)*t,(pitch*(t-.5),yaw*(t-.5),bank+3*math.sin(math.pi*t)))
# B13: longer focal length and slow upward tilt, without altering the grounded performance.
for f in range(1290,1336):
 t=(f-1290)/45
 apply(f,(-1.85+.01*t,1.20+.02*t,1.65),(-.68,-.41,.40),56,(7.2*(t-.5),2.3*(t-.5),-7))
# B14: crop out the fallen actor while keeping the isolated overhead silhouette.
for f in range(1336,1384):
 t=(f-1336)/47
 apply(f,(.24+.08*t,-2.85,.3),(.46,1.40,1.55),40,(-1*(t-.5),6*(t-.5),0))
for f in [994,1203,1249,1313,1360]:
 s.frame_set(f);s.render.filepath=str(O/'samples'/f'polish_{f}.png');bpy.ops.render.render(write_still=True)
s.render.filepath=str(O/'frames/f');bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-blocking.blend'))
(O/'camera_polish.json').write_text(json.dumps({'affected':['B00','B09','B11','B13','B14'],'frame_ranges':[[990,998],[1185,1221],[1236,1261],[1290,1335],[1336,1383]],'rationale':'B0 follow leap / B13 slow upward tilt / titan-only low angle framing'},indent=2))
