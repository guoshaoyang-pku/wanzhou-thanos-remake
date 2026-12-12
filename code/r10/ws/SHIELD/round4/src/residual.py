"""Fix the five remaining actual blade collisions; free (non-contact) frames only."""
import bpy,math,json,sys
from pathlib import Path
O=Path(__file__).resolve().parents[1]
exec((O/'src/solve.py').read_text().split("sample='--samples'")[0])
rec=json.loads((O/'SHIELD-r4-pose_solve.json').read_text())
bad=[int(f) for f,d in rec['frames'].items() if d['after']]
# record adjacent final world matrices and grip params before editing.
near={}
for f in sorted({v for x in bad for v in range(x-2,x+3) if 990<=v<=1383}):
 s.frame_set(f);up()
 near[f]=(sw.matrix_world.translation.copy(),sw.matrix_world.to_quaternion(),rec['frames'][str(f)].get('params',{'r':[0,0,0],'l':[0,0,0]}))
fix={}
for f in bad:
 s.frame_set(f);up()
 if old[str(f)]['held']:continue
 two=bool(r['TwoHandGrip']>.5);W0=sw.matrix_world.copy();c0=W0.translation.copy();q0=W0.to_quaternion()
 r['TwoHandGrip']=0;r.update_tag();up()
 orig={p.name:p.matrix_basis.copy() for p in [*bones['r'],*bones['l'],lg]}
 oldel={k:world(b('lowerarm_'+k)).copy() for k in 'rl'}
 oldwr={k:world(b('hand_'+k)).copy() for k in 'rl'}
 oldq={k:(r.matrix_world@b('hand_'+k).matrix).to_quaternion() for k in 'rl'}
 hb,_=combined([hero]);sb,_=combined([shield])
 F=root.rotation_quaternion@V((0,-1,0));R=root.rotation_quaternion@V((1,0,0))
 p0=rec['frames'][str(f)].get('params',{'r':[0,0,0],'l':[0,0,0]})
 def reset():
  for p in [*bones['r'],*bones['l'],lg]:p.matrix_basis=orig[p.name]
  up()
 def ev(c,q,params,free=None):
  r['TwoHandGrip']=0;r.update_tag();up();reset()
  es={}
  for side in ('rl' if two else 'r'):es[side]=pose_arm(side,c,q,params[side],oldel[side])
  if not two and free is not None:
   d,amt=free;goal=oldwr['l']+V(d)*amt
   arm_to('l',goal,oldel['l']+R*.28-F*.18);wrist_orient('l',oldq['l']);capfit('l')
  if two:
   g,o,_=wrist_goal('l',c,q,params['l']);lg.matrix=r.matrix_world.inverted()@Matrix.Translation(g)@o.to_matrix().to_4x4()@Matrix.Scale(r.matrix_world.to_scale().x,4);up()
   r['TwoHandGrip']=1;r.update_tag();up()
  W=Matrix.Translation(c)@q.to_matrix().to_4x4()@Matrix.Scale(scale,4);set_sword(W)
  tb,tv=combined(body);bb,bv=combined(blade);wb,wv=combined(weapons)
  col=num(tb,bb);ext=num(tb,hb)+num(tb,sb)+num(wb,hb)+num(wb,sb);z=min(min(v.z for v in tv),min(v.z for v in wv))
  errs={side:(world(b('hand_'+side))-wrist_goal(side,c,q,params[side])[0]).length for side in ('rl' if two else 'r')}
  return col,ext,max(errs.values()),z
 def score(v,c,q,params,free):
  col,ext,err,z=v;return (100000*(ext>0 or err>.045 or z<-.002)+col*100+err*300+5*(c-c0).length+2*q.rotation_difference(q0).angle+sum(abs(p[0])*.002+abs(p[1]) for p in params.values())+(free[1]*2 if free else 0))
 ntested=0
 def test(c,q,p,free=None):
  global ntested
  v=ev(c,q,p,free);ntested+=1
  return score(v,c,q,p,free),v,c.copy(),q.copy(),p.copy(),free
 def good(z):return z[1][0]==0 and z[1][1]==0 and z[1][2]<=.035 and z[1][3]>=-.002
 best=test(c0,q0,p0)
 if not two:
  for amt in [.06,.10,.16,.22,.30,.40]:
   for d in [R,F,R+Z*.4,R-F*.5,-F,Z,-Z]:
    t=test(c0,q0,p0,(d.normalized(),amt))
    if t[0]<best[0]:best=t
    if good(best):break
   if good(best):break
 # Try neighboring collision-free motions with actual intermediate wrist positions, not arbitrary sword teleport.
 if not good(best):
  prev,nextf=near[f-1],near[f+1]
  choices=[(prev[0].lerp(nextf[0],.5),prev[1].slerp(nextf[1],.5),prev[2]),(prev[0].lerp(nextf[0],.5),prev[1].slerp(nextf[1],.5),nextf[2]),prev,nextf,near[f-2],near[f+2]]
  for c,q,p in choices:
   for a in [.35,.65,1.]:
    t=test(c0.lerp(c,a),q0.slerp(q,a),p,best[5])
    if t[0]<best[0]:best=t
    if good(best):break
   if good(best):break
 if not good(best):
  # Use joint wrist roll of both hands and sword axis yaw; try both blade face choices.
  c,q,p=best[2:5]
  for a in [20,-20,40,-40,65,-65,90,-90,180]:
   for ax in [q@Y,Z,q@V((1,0,0))]:
    nq=Quaternion(ax,math.radians(a))@q
    for roll in [0,-45,45,90,-90]:
     pp={k:(p[k][0]+roll,p[k][1],p[k][2]) for k in 'rl'}
     t=test(c,nq,pp,best[5])
     if t[0]<best[0]:best=t
     if good(best):break
    if good(best):break
   if good(best):break
 if not good(best):
  c,q,p=best[2:5]
  for amt in [.07,.12,.18,.25,.35,.45]:
   for d in [F,F+R*.3,F-R*.3,R,-R,Z,-Z,(c-world(b('spine_04'))).normalized()]:
    t=test(c+d.normalized()*amt,q,p,best[5])
    if t[0]<best[0]:best=t
    if good(best):break
   if good(best):break
 v,c,q,p,free=best[1:]
 val=ev(c,q,p,free)
 if val[1] or val[2]>.045 or val[3]<-.002 or val[0]>=rec['frames'][str(f)]['after']:
  r['TwoHandGrip']=0;r.update_tag();up();reset();r['TwoHandGrip']=1 if two else 0;r.update_tag();up();set_sword(W0)
  fix[f]={'rollback':True,'best':list(val),'tested':ntested}
 else:
  key(sw,f)
  for side in 'rl':
   if side=='r' or two or free is not None:
    for bone in bones[side][1:]:key(bone,f)
  if two:key(lg,f)
  r.keyframe_insert('["TwoHandGrip"]',frame=f)
  fix[f]={'before':rec['frames'][str(f)]['after'],'after':val[0],'external':val[1],'wrist':val[2],'min_z':val[3],'center':list(c),'q':list(q),'params':p,'free':list(free[0])+[free[1]] if free else None,'tested':ntested}
  rec['frames'][str(f)].update({'after':val[0],'params':p,'center':list(c),'q':list(q),'residual_fix':True})
 print('RESIDUAL',f,fix[f],flush=True)
s.frame_set(1052);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-r4-pose-fixed.blend'))
(O/'residual_receipt.json').write_text(json.dumps(fix,indent=2))
(O/'SHIELD-r4-pose_solve_final.json').write_text(json.dumps(rec,indent=1))
print('RESIDUAL_DONE',sum(x['after']>0 for x in rec['frames'].values()),flush=True)
