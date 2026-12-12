# Load geometry helpers from the exact prior build, without rebuilding the scene or material.
from pathlib import Path
W=Path(__file__).resolve().parents[1]
src=(W/'src/revise.py').read_text().split('before=[]')[0]
src=src.replace("shot=sys.argv[-1]","shot='A4'").replace("W.parent/f'{shot}_titan.blend'","W/'qa/A4_before_smooth.blend'").replace("mat=material()","mat={}")
exec(compile(src,str(W/'src/revise.py'),'exec'))
import numpy as np
q=json.loads((W/'qa/reopen_before_smooth.json').read_text())['A4']['frames']
coords=np.array([x['grip_uv'] for x in q])
# Smooth 4K f287..304 plus 4-frame taper; derive cubic from unchanged endpoints.
first,last=286,307
p0=coords[first-229];p1=coords[last-229]
m0=(coords[first-229]-coords[first-230])*(last-first)
m1=(coords[last-228]-coords[last-229])*(last-first)
def target(k):
 t=(k-first)/(last-first)
 return (2*t**3-3*t*t+1)*p0+(t**3-2*t*t+t)*m0+(-2*t**3+3*t*t)*p1+(t**3-t*t)*m1
sc.frame_set(35);update();base_x=sword.matrix_world.to_3x3().col[0].normalized()
def world_at(uv,depth):
 fw=depth*cam.data.sensor_width/cam.data.lens
 return cam.matrix_world@Vector(((uv[0]-.5)*fw,(.5-uv[1])*fw*540/960,-depth))
bs=[bone(n) for n in ('upperarm_r','lowerarm_r','hand_r')]+[a.pose.bones['CTRL_Armor.R']]
records=[];prevdepth=None
for k in range(first+1,last):
 i=k-229;f=i+1;sc.frame_set(f);update()
 desired=target(k);orig=[b.matrix_basis.copy() for b in bs];d0=-(cam.matrix_world.inverted()@sword.matrix_world.translation).z
 t=curve(i,[(34,0),(49,.78),(68,1),(102,1)])
 best=None
 offsets=[0,.04,-.04,.08,-.08,.12,-.12,.18,-.18,.24,-.24,.32,-.32,.42,-.42,.55,-.55]
 ds=[d0+v for v in offsets]
 if prevdepth is not None:ds+=[prevdepth+v for v in (0,.03,-.03,.07,-.07,.12,-.12)]
 for depth in ds:
  for b,m in zip(bs,orig):b.matrix_basis=m
  update();goal=world_at(desired,depth)
  for _ in range(3):
   wrist_to_q(desired_q(i,sword.matrix_world.translation,base_x))
   wr=a.matrix_world@bone('hand_r').head;arm_to(a.matrix_world.inverted()@(wr+goal-sword.matrix_world.translation));capfit(t)
  wrist_to_q(desired_q(i,sword.matrix_world.translation,base_x))
  ov,fv,gap=blade_collision();pos=np.array(uv(sword.matrix_world.translation));err=np.linalg.norm((pos-desired)*[960,540])
  cost=1e4*fv+100*ov+2*err+8*abs(gap-.025)+.6*abs(depth-d0)+(4*abs(depth-prevdepth) if prevdepth is not None else 0)
  if best is None or cost<best[0]:best=(cost,[b.matrix_basis.copy() for b in bs],ov,fv,gap,err,depth,pos.tolist())
  if ov==0 and fv==0 and err<1 and gap<.04 and (prevdepth is None or abs(depth-prevdepth)<.07):break
 cost,matrices,ov,fv,gap,err,depth,pos=best
 if ov or fv or err>4:
  print('REJECT_FRAME',k,best[2:],flush=True)
  raise RuntimeError('No collision-free smooth candidate')
 for b,m in zip(bs,matrices):
  b.matrix_basis=m
  for ch in ('location','rotation_quaternion','scale'):b.keyframe_insert(ch,frame=f,group=b.name)
 update();prevdepth=depth
 records.append({'4k_frame':k,'depth':depth,'gap':gap,'screen_error_px':err,'grip_uv':pos})
 print('SMOOTH',k,'screen err',round(err,2),'gap',round(gap*1000,1),'depth',round(depth,3),flush=True)
sc.frame_set(1);bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(W/'A4_smooth_candidate.blend'),compress=True)
(W/'qa/smooth.json').write_text(json.dumps(records,indent=2))
print('SMOOTH_OK',flush=True)
