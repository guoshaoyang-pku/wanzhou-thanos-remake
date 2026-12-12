"""R4 grip/weapon clearance search. No source data edits; only local override pose/action.
Integer-frame BVH on actual linked evaluated meshes. Reuse R3 timings and contact anchors."""
import bpy,math,json,sys,itertools,time
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;V=Vector;Z=V((0,0,1));Y=V((0,1,0))
r=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT'];sw=bpy.data.objects['TITAN_SWORD_GRIP']
S=bpy.data.objects['SB_DRACAENE_PROP'];shield=bpy.data.objects['武器_mesh'];hero=bpy.data.objects['德蕾琪娜_mesh']
body=[o for o in root.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render]
weapons=[o for o in sw.children_recursive if o.type=='MESH' and not o.hide_render]
blade=[o for o in weapons if 'Sable' in o.name or 'Cobertor' in o.name]
base=json.loads((O.parent/'round3/geometry.json').read_text())['frames']
old=json.loads((O/'retarget_receipt.json').read_text())['frames']
cal=json.loads((O/'grip_calibration.json').read_text());factor=2.3*1.40165/3.6
def b(n):return next(x for x in r.pose.bones if x.name.startswith(n+'_'))
def world(p):return r.matrix_world@p.head
def up():bpy.context.view_layer.update()
def clamp(x,a,b):return max(a,min(b,x))
def key(o,f,props=('location','rotation_quaternion','scale')):
 for p in props:o.keyframe_insert(p,frame=f)
def dirbone(p,ch,d):
 a=ch.head-p.head;d=r.matrix_world.to_3x3().inverted()@V(d)
 if a.length<1e-7 or d.length<1e-7:return
 q=a.normalized().rotation_difference(d.normalized());m=p.matrix.copy()
 p.matrix=Matrix.Translation(p.head)@q.to_matrix().to_4x4()@Matrix.Translation(-p.head)@m;up()
def wrist_orient(side,q):
 h=b('hand_'+side);W=Matrix.Translation(world(h))@q.to_matrix().to_4x4()@Matrix.Scale(r.matrix_world.to_scale().x,4)
 h.matrix=r.matrix_world.inverted()@W;up()
def arm_to(side,goal,pref):
 a,c,h=[b(n+'_'+side) for n in ['upperarm','lowerarm','hand']]
 p=world(a);k=world(c);w=world(h);L1=(k-p).length;L2=(w-k).length
 d=V(goal)-p;ax=d.normalized();D=clamp(d.length,abs(L1-L2)+.008,L1+L2-.008)
 v=V(pref)-p;v-=ax*v.dot(ax)
 if v.length<.001:v=ax.cross(Z)
 if v.length<.001:v=ax.cross(V((1,0,0)))
 v.normalize();x=(L1*L1-L2*L2+D*D)/(2*D);el=p+ax*x+v*math.sqrt(max(0,L1*L1-x*x))
 dirbone(a,c,el-p);dirbone(c,h,p+ax*D-world(c))
 return (world(h)-V(goal)).length
def capfit(side):
 c=b('clavicle_'+side);u=b('upperarm_'+side);p=r.pose.bones['CTRL_Armor.'+side.upper()]
 dc=(c.matrix.to_3x3()@c.bone.matrix_local.to_3x3().inverted()).to_quaternion()
 du=(u.matrix.to_3x3()@u.bone.matrix_local.to_3x3().inverted()).to_quaternion()
 a=(world(b('hand_'+side))-world(u)).normalized();q=dc.slerp(du,.40+.23*max(0,a.z))
 p.matrix=Matrix.Translation(u.head)@q.to_matrix().to_4x4()@Matrix.Translation(-p.bone.head_local)@p.bone.matrix_local;up()
def combined(objs):
 dg=bpy.context.evaluated_depsgraph_get();vs=[];tris=[]
 for o in objs:
  e=o.evaluated_get(dg);m=e.to_mesh();off=len(vs);vs.extend(e.matrix_world@v.co for v in m.vertices);m.calc_loop_triangles();tris.extend(tuple(off+i for i in x.vertices) for x in m.loop_triangles);e.to_mesh_clear()
 return BVHTree.FromPolygons(vs,tris,all_triangles=True),vs
def num(a,b):return len(a.overlap(b))
# Blade and all weapon geometry in sword-local coordinates, not modified.
s.frame_set(1052);up()
sw0=sw.matrix_world.copy();local=[]
for o in weapons:
 for v in o.data.vertices:local.append(sw0.inverted()@o.matrix_world@v.co)
scale=sw0.to_scale().x
co=sw.constraints[0];inv=co.inverse_matrix.copy()
# Grip template calibrated on actual source. Rotation is around shaft, including its wrist offset.
gp={side:V(cal[side]['wrist'])*factor for side in 'rl'}
gq={side:Quaternion(cal[side]['wrist_q']) for side in 'rl'}
ge={side:V(cal[side]['elbow_dir']) for side in 'rl'}
bones={side:[b(n+'_'+side) for n in ['clavicle','upperarm','lowerarm','hand']]+[r.pose.bones['CTRL_Armor.'+side.upper()]] for side in 'rl'}
lg=r.pose.bones['CTRL_Grip_L']
for p in [*bones['r'],*bones['l'],lg]:p.rotation_mode='QUATERNION'
# candidate parameters: shaft twist per hand in degrees, slide along shaft in meters,
# elbow pole rotation around shoulder->wrist axis relative to natural template.
def wrist_goal(side,c,q,t):
 angle,slide,el=t
 rot=Quaternion(Y,math.radians(angle))
 return c+q@(rot@gp[side]+Y*slide),q@rot@gq[side],q@rot@ge[side]
def set_sword(W):
 co.influence=0;up()
 A=r.matrix_world@b('hand_r').matrix;sw.matrix_basis=inv.inverted()@A.inverted()@W;co.influence=1;up()
def pose_arm(side,c,q,param,oldel):
 goal,ori,edir=wrist_goal(side,c,q,param)
 a,k,h=[b(n+'_'+side) for n in ['upperarm','lowerarm','hand']]
 ax=(goal-world(a)).normalized()
 # rotate natural elbow preference around reach direction; keep wrist/curl alignment.
 L2=(world(h)-world(k)).length
 ep=goal+edir*L2
 # preserve natural old elbow by blend; template straight away from sword reduces forearm/cover collision.
 ep=ep*.85+oldel*.15
 ep=world(a)+Quaternion(ax,math.radians(param[2]))@(ep-world(a))
 err=arm_to(side,goal,ep);wrist_orient(side,ori);capfit(side)
 return err
# R3 geometry flags are retained as honest comparison; final audit is independent.
sample='--samples' in sys.argv
frames=[1006,1020,1030,1052,1095,1116,1130,1135,1175,1204,1232,1249,1260,1313,1360,1372] if sample else range(990,1384)
result={};lastparam={'r':(0,0,0),'l':(0,0,0)};lastframe=-10
start=time.monotonic()
for f in frames:
 s.frame_set(f);up();fr=base[str(f)];W0=sw.matrix_world.copy();c0=W0.translation.copy();q0=W0.to_quaternion();two=bool(fr['two_hand_property']>.5)
 # no changes to already clean frames except reuse adjacent correction if it is legal
 r['TwoHandGrip']=0.;r.update_tag();up()
 orig={p.name:p.matrix_basis.copy() for p in [*bones['r'],*bones['l'],lg]}
 oldel={side:world(b('lowerarm_'+side)).copy() for side in 'rl'}
 # Restore the actual R3 left hand pose when switching off its IK.
 # The stored arm channel already represents the FK solve; leave non-grasping arm unaltered.
 def restore(side):
  for p in bones[side]:p.matrix_basis=orig[p.name]
  up()
 def reset():
  for side in 'rl':
   for p in bones[side]:p.matrix_basis=orig[p.name]
  lg.matrix_basis=orig[lg.name];up()
 # Optimize with unchanged sword first. Measured blade BVH static when wrist changes.
 # preserve original Child Of world position after changing right wrist.
 wb,sv=combined(weapons);bb,bv=combined(blade);hb,hv=combined([hero]);sb,shv=combined([shield])
 def evaluate(c,q,params,make_world=True):
  reset()
  es={}
  for side in ('rl' if two else 'r'):es[side]=pose_arm(side,c,q,params[side],oldel[side])
  if two:
   p=lg;g,o,_=wrist_goal('l',c,q,params['l'])
   p.matrix=r.matrix_world.inverted()@Matrix.Translation(g)@o.to_matrix().to_4x4()@Matrix.Scale(r.matrix_world.to_scale().x,4);up()
   # Keep IK off during candidates; enable after selection; goal is same FK position.
  W=Matrix.Translation(c)@q.to_matrix().to_4x4()@Matrix.Scale(scale,4)
  set_sword(W)
  tb,tv=combined(body);B,bvs=combined(blade)
  col=num(tb,B);ext=0
  # All external collisions, evaluated in full actual geometry.
  if col==0 or make_world:
   ww,wvs=combined(weapons)
   ext=num(tb,hb)+num(tb,sb)+num(ww,hb)+num(ww,sb)
   low=min(min(v.z for v in tv),min(v.z for v in wvs))
  else:low=min(v.z for v in tv)
  return col,ext,max(es.values()),low
 # Keep clean frames exactly unchanged. Avoid changing the approved R3 sequence needlessly.
 if fr['titan_blade']==0:
  r['TwoHandGrip']=1. if two else 0.;r.update_tag();up()
  result[f]={'before':0,'after':0,'unchanged':True};lastframe=-10;continue
 # candidate seed: retain adjacent winner when contact phase contiguous; natural elbow pole.
 params={'r':(0.,0.,0.),'l':(0.,0.,0.)}
 if f-lastframe==1:params=lastparam.copy()
 tested=0
 def obj(v,p,c,q):
  col,ext,err,z=v
  # hard external, reach and ground constraints. Prefer few blade crossings then mild motion.
  penalty=100000*ext+100000*(err>.035)+100000*(z<-.002)
  deform=sum(abs(x[0])*.02+abs(x[1])*18+abs(x[2])*.012 for x in p.values())
  return penalty+col*10+err*60+deform+4*(c-c0).length+2*q.rotation_difference(q0).angle
 def test(c,q,p):
  global tested
  v=evaluate(c,q,p);tested+=1
  return (obj(v,p,c,q),v,c.copy(),q.copy(),p.copy())
 best=test(c0,q0,params)
 def good(t):return t[1][0]==0 and t[1][1]==0 and t[1][2]<=.025 and t[1][3]>=-.002
 # coordinate descent independent wrist roll/pole; try safe shaft slides toward central grip.
 for passn in range(2):
  if good(best):break
  for side in ('rl' if two else 'r'):
   if good(best):break
   p=best[4].copy();angle,slide,el=p[side]
   if passn==0:
    options=[(a,slide,e) for a in [angle,0,30,-30,60,-60,90,-90,120,-120,180] for e in [0]]
    options += [(angle,ss,0) for ss in ([.025,.05,.075,-.025] if side=='r' else [-.025,-.05,-.075,.025])]
   else:
    options=[(angle,slide,e) for e in [25,-25,50,-50,80,-80,115,-115,160]]
    options += [(a,sl,el) for a in [angle-20,angle+20] for sl in ([.035,.07] if side=='r' else [-.035,-.07])]
   for opt in options:
    p=best[4].copy();p[side]=opt
    t=test(best[2],best[3],p)
    if t[0]<best[0]:best=t
    if good(best):break
 # Weapon axis adjustment if arm changes alone do not resolve. Preserve all held contacts.
 held=bool(old[str(f)]['held']);anchor=V(old[str(f)]['old_anchor'])
 if not good(best):
  n=(S.rotation_quaternion@V((0,-1,0))).normalized()
  bodyfront=root.rotation_quaternion@V((0,-1,0))
  qbase=best[3].copy();pb=best[4].copy()
  # axial roll changes which blade edge/cover faces body; reproject support to original shield anchor.
  for ax,deg in [(qbase@Y,a) for a in (20,-20,40,-40,65,-65,90,-90,180)]+[(n,a) for a in (12,-12,25,-25,40,-40)]:
   q=Quaternion(ax,math.radians(deg))@qbase
   if held:
    support=min(local,key=lambda p:(q@(p*scale)).dot(n));c=anchor-q@(support*scale)+n*.00010
   else:c=c0.copy()
   t=test(c,q,pb)
   if t[0]<best[0]:best=t
   if good(best):break
  if not held and not good(best):
   # Small forward free-swing separation, never translate an active contact.
   for delta in [.08,.15,.23,.32]:
    for d in [bodyfront,bodyfront*.8+Z*.25,(c0-world(b('spine_04'))).normalized()]:
     t=test(c0+d*delta,best[3],best[4])
     if t[0]<best[0]:best=t
     if good(best):break
    if good(best):break
 # Commit the actual selected FK/IK pose; no model topology/hide tricks.
 _,val,c,q,p=best
 val=evaluate(c,q,p)
 if two:r['TwoHandGrip']=1.;r.update_tag();up()
 W=Matrix.Translation(c)@q.to_matrix().to_4x4()@Matrix.Scale(scale,4);set_sword(W)
 tb,tv=combined(body);bb,bv=combined(blade);wb,wv=combined(weapons)
 after=num(tb,bb);ext=num(tb,hb)+num(tb,sb)+num(wb,hb)+num(wb,sb)
 errs={side:(world(b('hand_'+side))-wrist_goal(side,c,q,p[side])[0]).length for side in ('rl' if two else 'r')}
 lo=min(min(v.z for v in tv),min(v.z for v in wv))
 if ext or lo<-.002 or max(errs.values())>.045 or after>=fr['titan_blade']:
  # restore original scene via original channel values, no destructive edit.
  r['TwoHandGrip']=0.;r.update_tag();up();reset();r['TwoHandGrip']=1. if two else 0.;r.update_tag();up();set_sword(W0)
  result[f]={'before':fr['titan_blade'],'after':fr['titan_blade'],'rollback':True,'attempt':after,'external':ext,'z':lo,'wrist':errs,'tested':tested}
  lastframe=-10
 else:
  key(sw,f)
  for side in 'rl':
   if side=='r' or two:
    for bone in bones[side][1:]:key(bone,f)
  if two:key(lg,f)
  r.keyframe_insert('["TwoHandGrip"]',frame=f)
  result[f]={'before':fr['titan_blade'],'after':after,'external':ext,'wrist':errs,'min_z':lo,'params':p,'center':list(c),'q':list(q),'held':held,'tested':tested}
  lastparam=p;lastframe=f
 if sample or f%15==0:print('FRAME',f,result[f],flush=True)
s.frame_set(1052);bpy.context.preferences.filepaths.save_version=0;s.render.filepath=str(O/'frames/f')
name='trial' if sample else 'SHIELD-r4-pose'
bpy.ops.wm.save_as_mainfile(filepath=str(O/(name+'.blend')))
(O/(name+'_solve.json')).write_text(json.dumps({'frames':result,'seconds':time.monotonic()-start},indent=1))
print('SOLVE_DONE',len(result),sum(x['before']>0 for x in result.values()),sum(x['after']>0 for x in result.values()),flush=True)
