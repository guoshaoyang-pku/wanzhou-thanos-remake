"""CLASH R6 (from the R5 script chain): momentum-true impact.  CLASH R5: rebuild shot C (4K f588-f701) on top of CLASH R4.
Blender -b ../round4/clash_R4_final.blend --disable-autoexec --python-exit-code 7 --python src/round5.py -- OUT.blend
Only keys at f588..f701 change. Every channel we touch is first baked at all 243 frames (f487..f729) with its
R4-evaluated value, so A/B/D/E are bit-identical (checked by src/verify_r5.py).
Shot C beats (all from the source, see REPORT.md):
  f588-597 Eldreda low crouched run, spear swings from raised to level at right hip; Thanos far, running at her,
           sword raised at his right side.  Camera low behind her right side, tracking.
  f598-606 Eldreda explodes into a bounding sprint (flight phases), camera pushes in, speed streaks.
  f607     contact: spear tip on the flat of Thanos' upper blade near his hands (gap 2 mm), blue spark.
  f607-665 bind: Eldreda in a deep lunge driving up, Thanos two-handed diagonal guard (blade up to his left),
           camera side-rear medium, radial light shafts from the contact.
  f666-701 pushed apart (R4 root paths kept): Eldreda left foreground, Thanos right-mid with raised guard.
"""
import bpy,math,json,sys,random
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M
W=Path(__file__).resolve().parents[1];R4=W.parent/'round4'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OUT=Path(args[0]).resolve() if args else W/'clash_R6.blend'
s=bpy.context.scene;O=bpy.data.objects
assert (s.frame_start,s.frame_end)==(487,729)
F0,F1=588,701;FR=range(F0,F1+1);ALL=range(487,730)
over={o.override_library.reference.name:o for o in s.objects if o.override_library}
ta=over['TITAN_RIG'];tr=over['TITAN_ROOT'];sw=over['TITAN_SWORD_GRIP']
hero=O['SB_ELDREDA'];ha=O['艾尔妲_arm'];hm=O['艾尔妲_mesh'];hp=O['SB_ELDREDA_PROP'];hw=O['武器_mesh'];hd=O['CLASH/primary_right_grip_driver']
cam=O['C low wide follow'];blue=O['R10 collision local blue']
G2=json.loads((W.parent/'round2/witness/geometry.json').read_text());BK=json.loads((R4/'witness/bake.json').read_text())
TIP=V(G2['tip_local']);SOCK={k:V(v) for k,v in G2['weapon_socket_local'].items()};CONTACT=V(BK['contact_local'])
HFOOT=G2['foot_ids']
LOG=[]
def log(*a):
 print('R5',*a,flush=True);LOG.append(' '.join(str(x) for x in a))
def U():bpy.context.view_layer.update()
def at(f):s.frame_set(f);U()
def sm(x):x=max(0.,min(1.,x));return x*x*(3-2*x)
def lerp(a,b,t):return a+(b-a)*t
def curve(f,ps,ease=True):
 if f<=ps[0][0]:return ps[0][1]
 for (a,x),(b,y) in zip(ps,ps[1:]):
  if f<=b:
   t=(f-a)/(b-a);t=sm(t) if ease else t;return x+(y-x)*t
 return ps[-1][1]
def vcurve(f,ps,ease=True):return V([curve(f,[(a,p[i]) for a,p in ps],ease) for i in range(3)])
def tb(n):return next(p for p in ta.pose.bones if p.name==n or p.name.startswith(n+'_'))
HB=ha.pose.bones
# ------------------------------------------------------------------ baking (protect A/B/D/E)
def fcurves(obj):
 ad=obj.animation_data
 if ad is None or ad.action is None:
  obj.animation_data_create();ad=obj.animation_data;ad.action=bpy.data.actions.new('R5 '+obj.name+' action')
 return ad.action
def bake(obj,paths):
 act=fcurves(obj)
 for dp,n in paths:
  cur=obj.path_resolve(dp)
  for i in range(n):
   fc=act.fcurves.find(dp,index=i)
   if fc is None:
    val=cur[i] if n>1 else cur
    fc=act.fcurves.new(dp,index=i);vals=[float(val)]*len(ALL)
   else:
    vals=[fc.evaluate(f) for f in ALL]
   for f,v in zip(ALL,vals):fc.keyframe_points.insert(f,v,options={'FAST'})
   for k in fc.keyframe_points:k.interpolation='LINEAR'
   fc.update()
def pbpaths(names):
 out=[]
 for n in names:out+= [('pose.bones["%s"].location'%n,3),('pose.bones["%s"].rotation_quaternion'%n,4),('pose.bones["%s"].scale'%n,3)]
 return out
def keyb(pb,f):
 pb.keyframe_insert('location',frame=f);pb.keyframe_insert('rotation_quaternion',frame=f);pb.keyframe_insert('scale',frame=f)
# ------------------------------------------------------------------ geometry helpers
def ev(o):return o.evaluated_get(bpy.context.evaluated_depsgraph_get())
def verts(o,idx=None):
 e=ev(o);mw=e.matrix_world;vs=e.data.vertices
 return [mw@vs[i].co for i in idx] if idx is not None else [mw@v.co for v in vs]
def rot_about(arm,pb,axis_world,deg,pivot=None):
 ax=(arm.matrix_world.to_3x3().inverted()@V(axis_world)).normalized()
 p=pb.head if pivot is None else pivot
 pb.matrix=M.Translation(p)@Q(ax,math.radians(deg)).to_matrix().to_4x4()@M.Translation(-p)@pb.matrix
def setdir(p,ch_head,d):
 o=ch_head-p.head;d=V(d)
 if o.length<1e-9 or d.length<1e-9:return
 q=o.normalized().rotation_difference(d.normalized());p.matrix=M.Translation(p.head)@q.to_matrix().to_4x4()@M.Translation(-p.head)@p.matrix
def elbow(a,c,L1,L2,pole):
 v=c-a;dd=v.length;n=v.normalized();d=max(abs(L1-L2)+1e-4,min(dd,L1+L2-1e-4))
 p=V(pole)-n*V(pole).dot(n)
 if p.length<1e-6:p=n.cross(V((0,0,1)))
 l=(L1*L1-L2*L2+d*d)/(2*d);h=math.sqrt(max(0,L1*L1-l*l));return a+n*l+p.normalized()*h
# ---------------- Thanos (armature space is 0.0203 scaled & rotated: convert explicitly)
TA=lambda:ta.matrix_world
def t_arm(side,goal_w,pole_w):
 A=TA();Ai=A.inverted();u=tb('upperarm_'+side);l=tb('lowerarm_'+side);h=tb('hand_'+side)
 a=A@u.head;L1=(A@l.head-a).length;L2=(A@h.head-A@l.head).length
 e=elbow(a,V(goal_w),L1,L2,V(pole_w)-a)
 setdir(u,l.head,Ai@e-u.head);U()
 setdir(l,h.head,Ai@V(goal_w)-l.head);U()
 return (A@h.head-V(goal_w)).length,(a-V(goal_w)).length/(L1+L2)
def fit_cap(side):
 pb=tb('CTRL_Armor.'+side.upper());cl=tb('clavicle_'+side);u=tb('upperarm_'+side)
 dc=(cl.matrix.to_3x3()@cl.bone.matrix_local.to_3x3().inverted()).to_quaternion();du=(u.matrix.to_3x3()@u.bone.matrix_local.to_3x3().inverted()).to_quaternion()
 q=dc.slerp(du,.42);pb.matrix=M.Translation(u.head)@q.to_matrix().to_4x4()@M.Translation(-pb.bone.head_local)@pb.bone.matrix_local
# ---------------- Eldreda arm: native MMD chain 腕 -> ひじ -> 手首 (wrist copies the spear socket)
def h_aim(p,d):
 x=(ha.matrix_world.to_3x3().inverted()@V(d)).normalized();o=(p.tail-p.head).normalized()
 m=(o.rotation_difference(x).to_matrix()@p.matrix.to_3x3()).to_4x4();m.translation=p.matrix.translation;p.matrix=m;U()
def h_arm(side,goal,pole):
 u=HB[side+'腕'];l=HB[side+'ひじ'];w=HB[side+'手首'];A=ha.matrix_world;p=A@u.head
 e=elbow(p,goal,u.bone.length,l.bone.length,V(pole))
 h_aim(u,e-p);h_aim(l,goal-A@l.head)
 return (A@l.tail-V(goal)).length,(p-V(goal)).length/(u.bone.length+l.bone.length)
# ------------------------------------------------------------------ cache R4 state
at(607)
KS=(TA()@tb('hand_r').matrix).inverted()@sw.matrix_world          # hand -> sword (Child-Of, constant; checked 1e-5)
CP=hd.matrix_world.inverted()@hp.matrix_world                     # driver -> spear prop (Child-Of)
PROP_R607=hp.matrix_world.to_3x3().normalized();PSCALE=hp.matrix_world.to_scale()[0];SSCALE=sw.matrix_world.to_scale()[0]
R4S={}
for f in range(586,704):
 at(f);R4S[f]={'troot':tr.matrix_world.translation.copy(),'hroot':hero.matrix_world.translation.copy(),'hq':hero.rotation_quaternion.copy(),
  'ik':{k:(hero.matrix_world@ha.matrix_basis if False else ha.matrix_world)@HB[k+'足ＩＫ'].matrix for k in '左右'},'sw':sw.matrix_world.copy(),'cam':cam.matrix_world.copy(),
  'thead':TA()@tb('head').head,'tw':float(ta['TwoHandGrip'])}
log('R4 f607 troot',R4S[607]['troot'],'hroot',R4S[607]['hroot'],'prop scale',PSCALE,'sword scale',SSCALE)
# ------------------------------------------------------------------ bake every channel we will key
HAIR=[b.name for b in ha.pose.bones if (('Hair_D' in b.name and b.name.endswith('_1')) or ('Cape' in b.name and (b.name.endswith('_1') or b.name.endswith('_01') or b.name in ('Skn_B_Cape_03',))))]
HAIR=[n for n in HAIR if not (HB[n].parent and HB[n].parent.name in HAIR)]
HBODY=['下半身','上半身','上半身2','首','頭','右腕','右ひじ','左腕','左ひじ','左足ＩＫ','右足ＩＫ']
TBONES=[tb(n).name for n in ['spine_01','spine_02','spine_03','spine_04','spine_05','neck_01','head','upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l','CTRL_Armor.R','CTRL_Armor.L','clavicle_r','clavicle_l']]
bake(hero,[('location',3),('rotation_quaternion',4)])
bake(ha,pbpaths(HBODY+HAIR)+[('pose.bones["左手首"].constraints["R10 two handed grip L"].influence',1)])
bake(hd,[('location',3),('rotation_quaternion',4)])
bake(ta,pbpaths(TBONES)+[('["TwoHandGrip"]',1)])
bake(cam,[('location',3),('rotation_quaternion',4)])
bake(cam.data,[('lens',1)])
bake(blue,[('location',3)]);bake(blue.data,[('energy',1)])
log('baked hair/cape roots',len(HAIR),HAIR)
# ================================================================== DESIGN
def unit(x,y,z):return V((x,y,z)).normalized()
SPAN=(SOCK['R'].z-TIP.z)*PSCALE            # tip -> right-hand socket, world metres
# --- Thanos guard: grip centre relative to his root; the contacted (-Y) blade rises to his left (-y), a bit at her
T_GUARD_OFF=V((-.70,.24,1.47))
U_GUARD=unit(-.38,-.86,.30)
def sword_frame(G,u,xhint=V((1,0,0))):
 Y=-u;X=(xhint-Y*xhint.dot(Y)).normalized();Z=X.cross(Y)
 m=M((X,Y,Z)).transposed().to_4x4()@M.Scale(SSCALE,4);m.translation=G;return m
TLEAN=[(588,14),(600,16),(604,16),(607,18),(609,18),(611,-6),(614,0),(620,15),(628,17),(636,24),(645,20),(655,9),(665,14),(672,8),(684,12),(701,10)]
# ================================================================== R6 IMPACT DESIGN
# dX: Thanos shoved back (+x) by the hit.  f607-609 hit-stop (frozen), f609-614 both slide together (inelastic),
# f628-636 he drives her back, f645-655 she drives him back, f666+ the burst separates them and he returns to R4's
# root path by f701 (D/E untouched) while each foot re-plants during its own R4 swing (no stance slip).
DX=[(588,0),(609,0),(614,.45),(628,.45),(636,.33),(645,.33),(655,.48),(665,.48)]
def dX(f):
 if f<=665:return curve(f,DX)
 return .48*(1-sm((f-665)/36.))
def dXfoot(k,f):
 if f<607:return 0.
 if f<=614:return dX(f)                     # impact skid: both soles drag with the body
 if f<666:return dX(614)
 a,b={'l':(670,684),'r':(676,690)}[k];return dX(614)*(1-sm((f-a)/float(b-a)))
# ================================================================== PASS 0: Thanos charge f588-606 (new root path + run feet)
# Source f588 shows him far in the background (~0.24 frame height): start ~11.6 m from her and charge in.
tbody=over['TITAN.body'];TFOOT=BK['foot_ids']
TFB=[tb(n).name for n in ['CTRL_Foot_IK.L','CTRL_Foot_IK.R','foot_l','foot_r']]
bake(tr,[('location',3)]);bake(ta,pbpaths(TFB))
def tsole(k):
 p=verts(tbody,TFOOT[k]);return min(q.z for q in p)
def tfoot_flat(k):
 p=tb('foot_'+k);m=p.bone.matrix_local.to_3x3().to_4x4();m.translation=p.head;p.matrix=m
at(607);IK607={k:TA()@tb('CTRL_Foot_IK.'+k.upper()).matrix for k in 'lr'};TX607=tr.location.x
TOFF=IK607['l'].translation.z-tsole('l')
TROOTX=[(588,10.30),(607,TX607)]   # constant closing speed right up to contact
TSTEPS={'l':[(11.00,-.46,575,589),(6.60,-.46,595,596),(None,None,606,999)],'r':[(9.10,.46,590,591),(3.55,.46,601,602),(None,None,607,999)]}
def tpos(k,f):
 st=TSTEPS[k]
 for i,(x,y,on,off) in enumerate(st):
  P=IK607[k].translation if x is None else V((x,y,0))
  if on<=f<=off:return P.copy(),True
  if i+1<len(st) and off<f<st[i+1][2]:
   x2,y2,on2,_=st[i+1];P2=IK607[k].translation-V((0,0,TOFF)) if x2 is None else V((x2,y2,0))
   t=(f-off)/(on2-off);e=sm(t);q=P.lerp(P2,e);q.z+=.45*math.sin(math.pi*t)**.8 if x2 is not None else .30*math.sin(math.pi*t)**.7;return q,False
 return V((st[0][0],st[0][1],0)),True
trows=[]
for f in range(F0,607):
 at(f);tr.location.x=curve(f,TROOTX,False);U();tr.keyframe_insert('location',frame=f)
 for k in 'lr':
  P,stance=tpos(k,f);z0=P.z
  for it in range(3):
   m=IK607[k].copy();m.translation=V((P.x,P.y,z0+TOFF));pb=tb('CTRL_Foot_IK.'+k.upper());pb.matrix=TA().inverted()@m;U()
   tfoot_flat(k);U();g=tsole(k)
   if not stance:break
   if abs(g-.004)<.001:break
   z0+=.004-g
  keyb(pb,f);keyb(tb('foot_'+k),f);trows.append({'f':f,'side':k,'stance':stance,'gap':g})
 if f%3==0:log('TRUN',f,'root %.2f'%tr.location.x,[(r['side'],r['stance'],round(r['gap'],3)) for r in trows[-2:]])
STEEL=[over['Line001_Sable_0'],over['Line003_Sable_0']];TBODY=[over[n] for n in json.loads((R4/'witness/link_names.json').read_text())['body_meshes'] if n!='Icosphere']
from mathutils.bvhtree import BVHTree
def geom_bvh(objs):
 v=[];t=[]
 for o in objs:
  e=ev(o);m=e.data;m.calc_loop_triangles();off=len(v);v.extend(e.matrix_world@x.co for x in m.vertices);t.extend(tuple(off+i for i in q.vertices) for q in m.loop_triangles)
 return v,BVHTree.FromPolygons(v,t,all_triangles=True)
PREV_OFF=(0,0,0,0)
# ================================================================== PASS 1: Thanos
rows_t=[]
for f in FR:
 at(f)
 drop=curve(f,[(603,0),(607,.22),(665,.22),(684,.12),(701,.10)]) if f>=603 else 0
 if f>=603:
  ikw={k:TA()@tb('CTRL_Foot_IK.'+k.upper()).matrix for k in 'lr'}
  tr.location.z-=drop
  if f>=607:tr.location.x+=dX(f)
  U()
  for k in 'lr':
   m=ikw[k].copy();m.translation.x+=dXfoot(k,f);tb('CTRL_Foot_IK.'+k.upper()).matrix=TA().inverted()@m
  U()
  for k in 'lr':     # the crouch re-bends the knees: flatten the foot again and re-seat planted soles (gap 4 mm)
   tfoot_flat(k);U();g=tsole(k)
   if g<.03:
    pb=tb('CTRL_Foot_IK.'+k.upper());m=TA()@pb.matrix;m.translation.z+=.004-g;pb.matrix=TA().inverted()@m;U();tfoot_flat(k);U()
   keyb(tb('foot_'+k),f)
  tr.keyframe_insert('location',frame=f)
  for k in 'lr':keyb(tb('CTRL_Foot_IK.'+k.upper()),f)
 root=tr.matrix_world.translation.copy()
 lean=curve(f,TLEAN)+(1.0*math.sin(f*1.7) if 612<=f<=665 else 0)
 for n,w in [('spine_01',.22),('spine_02',.22),('spine_03',.2),('spine_04',.18),('spine_05',.18)]:
  rot_about(ta,tb(n),(0,1,0),-lean*w);U()
 rot_about(ta,tb('neck_01'),(0,1,0),lean*.35);U();rot_about(ta,tb('head'),(0,1,0),lean*.35);U()
 A=TA();sh_r=A@tb('upperarm_r').head;sh_l=A@tb('upperarm_l').head
 Gg=root+T_GUARD_OFF;ug=U_GUARD.copy()
 if 607<=f<=665:   # impact recoil (pushed toward him), then trembling bind
  tw=0 if f<=609 else 1
  Gg+=V((.006*math.sin(f*2.3)*tw,.008*math.sin(f*1.3)*tw,.008*math.sin(f*1.9)*tw));ug=unit(*(ug+V((0,0,.02*math.sin(f*.9)*tw))))
  ug=Q((0,1,0),math.radians(curve(f,[(607,0),(609,0),(612,9),(618,3),(665,3)])))@ug   # blade knocked open by the hit
 if f>=666:        # breaks the bind, keeps the guard and raises it
  k=curve(f,[(666,0),(684,1),(701,1)]);Gg+=V((.14*k,-.04*k,.06*k));ug=unit(*(ug+V((.10,.20,.30))*k))
 Sg=sword_frame(Gg,ug)
 Gv=sh_r+V((-.40,.32,-.05));Sv=sword_frame(Gv,unit(curve(f,[(588,.55),(596,.18),(603,.12)]),.10,1))
 if f<=603:S=Sv
 elif f<607:
  t=sm((f-603)/4.);S=Sv.to_quaternion().slerp(Sg.to_quaternion(),t).to_matrix().to_4x4()@M.Scale(SSCALE,4);S.translation=Sv.translation.lerp(Sg.translation,t)+V((0,0,.45*math.sin(math.pi*t)))   # lift through the swing so the lower blade clears the ground
 else:S=Sg
 two=curve(f,[(588,0),(602,0),(606,1),(701,1)])
 ta['TwoHandGrip']=two;ta.update_tag();U()
 def place(S):
  hand=S@KS.inverted()
  LL=(A@tb('lowerarm_r').head-sh_r).length+(A@tb('hand_r').head-A@tb('lowerarm_r').head).length
  vec=hand.translation-sh_r
  if vec.length>.92*LL:   # keep the guard inside his reach (he leans back while shoved in f666-701)
   S=S.copy();S.translation-=vec.normalized()*(vec.length-.92*LL);hand=S@KS.inverted()
  err,reach=t_arm('r',hand.translation,sh_r+V((.35,.9,-.6)));h=tb('hand_r')
  m=(TA().inverted()@hand).to_quaternion().to_matrix().to_4x4();m.translation=h.head;h.matrix=m;U()
  if two<.999:
   ph=math.sin((f-588)/7.5*math.pi);free=sh_l+V((-.25-.35*ph,-.25,-1.05+.15*ph));grip=TA()@tb('CTRL_Grip_L').head
   t_arm('l',free.lerp(grip,sm((f-600)/6.)),sh_l+V((.6,-.8,-.4)))
  fit_cap('r');fit_cap('l');U()
  return err,reach
 def own_hits():   # own steel-body overlaps, plus a heavy penalty if a blade goes below 3 cm above the ground
  sv,st=geom_bvh(STEEL);_,bt=geom_bvh(TBODY);return len(st.overlap(bt))+int(2000*max(0,.03-min(v.z for v in sv)))
 def moved(S,o):
  dx,dy,dz,tilt=o;R=Q((1,0,0),math.radians(tilt)).to_matrix().to_4x4();G=S.translation.copy()
  m=M.Translation(G+V((dx,dy,dz)))@R@M.Translation(-G)@S;return m
 if 607<=f<=665:err,reach=place(S);hits=own_hits();choice=(0,0,0,0)
 else:
  cands=[PREV_OFF]+[(dx,dy,dz,t) for t in (0,14,-14,26) for dz in (0,.15,.30) for dy in (0,.22,.42) for dx in (0,-.25)]
  best=None
  for o in cands:
   err,reach=place(moved(S,o));hits=own_hits()
   if best is None or hits<best[0]:best=(hits,o)
   if hits==0:break
  choice=best[1]
  if choice!=o:err,reach=place(moved(S,choice));hits=own_hits()
  PREV_OFF=choice
 fit_cap('r');fit_cap('l');U()
 for n in TBONES:keyb(ta.pose.bones[n],f)
 ta.keyframe_insert('["TwoHandGrip"]',frame=f)
 lres=(TA()@tb('hand_l').head-TA()@tb('CTRL_Grip_L').head).length
 rows_t.append({'f':f,'own_steel_body_pairs':hits,'avoid_offset':choice,'hand_err':err,'reach':reach,'two':two,'left_ik_residual':lres})
 if f%6==0 or f in (603,605,607,666,701):log('T',f,'err %.4f reach %.2f two %.2f lres %.3f hits %d'%(err,reach,two,lres,hits),choice)
# contact on the real blade for every frame (sword now final)
CONT={}
for f in FR:
 at(f);CONT[f]=(sw.matrix_world@CONTACT,sw.matrix_world.to_3x3().col[0].normalized())
log('contact f607',CONT[607][0],'normal',CONT[607][1])
# ================================================================== PASS 2: Eldreda
def foot_sole(k):
 p=verts(hm,HFOOT[{'左':'L','右':'R'}[k]]);return min(q.z for q in p),sum(p,V())/len(p)
IKREST={k:HB[k+'足ＩＫ'].bone.matrix_local.to_3x3() for k in '左右'}
def set_ik(k,world_pos,pitch):
 A=ha.matrix_world;pb=HB[k+'足ＩＫ'];left=(A.to_3x3().inverted()@V((0,1,0))).normalized()
 m=(Q(left,math.radians(pitch)).to_matrix()@IKREST[k]).to_4x4();m.translation=A.inverted()@world_pos;pb.matrix=m
at(620);OFF={}
for k in '左右':
 g,c=foot_sole(k);OFF[k]=(ha.matrix_world@HB[k+'足ＩＫ'].head).z-g
log('ankle-over-sole',OFF)
def spear_matrix(tip,d):
 old=-(PROP_R607.col[2]).normalized();R=old.rotation_difference(V(d).normalized()).to_matrix()@PROP_R607
 m=R.to_4x4()@M.Scale(PSCALE,4);m.translation=V(tip)-(R@(TIP*PSCALE));return m
LEAN=[(588,42),(595,44),(598,50),(603,50),(606,50),(607,56),(609,56),(612,38),(616,28),(628,28),(636,20),(645,30),(655,34),(665,28),(667,8),(672,14),(684,22),(701,24)]
SPIN=[(588,-14),(598,-18),(606,-24),(607,-26),(665,-26),(680,-16),(701,-20)]
HAIRW=[(588,.55),(597,.7),(600,1.),(606,1.),(608,.75),(614,.5),(665,.45),(672,.4),(701,.45)]
ROOTZ=[(588,-.36),(592,-.38),(595,-.40),(597,-.37),(598,-.30),(600,-.25),(601,-.30),(602,-.29),(603,-.26),(604,-.21),(605,-.24),(606,-.27),(607,-.33),(609,-.33),(612,-.24),(616,-.20),(665,-.20),(667,-.30),(670,-.30),(680,-.28),(690,-.27),(701,-.27)]
def pose_body(f,x,z):
 hero.location=V((x,0,z));lean=curve(f,LEAN);spin=curve(f,SPIN)
 hero.rotation_quaternion=Q((0,0,1),math.pi/2);U()
 for n in ['下半身','上半身','上半身2','首','頭']:HB[n].matrix_basis=M.Identity(4)
 U()
 rot_about(ha,HB['下半身'],(0,1,0),lean*.30);rot_about(ha,HB['下半身'],(0,0,1),-spin*.4);U()
 rot_about(ha,HB['上半身'],(0,1,0),lean*.55);U();rot_about(ha,HB['上半身'],(0,0,1),spin);U()
 rot_about(ha,HB['上半身2'],(0,1,0),lean*.25);U()
 rot_about(ha,HB['首'],(0,1,0),-lean*.45);U();rot_about(ha,HB['頭'],(0,1,0),-lean*.35);U()
 rot_about(ha,HB['頭'],(0,0,1),-spin*.7);U()
 A=ha.matrix_world;shR=A@HB['右腕'].head;shL=A@HB['左腕'].head
 lat=(shL-shR).normalized();up=((A@HB['首'].head)-(A@HB['下半身'].head)).normalized();up=(up-lat*up.dot(lat)).normalized();fw=lat.cross(up)
 base=shR+fw*.18+lat*.10-up*.22
 global FRAME;FRAME=(fw,lat,up)
 return base,shR,shL
# solve the bind root x so the right-hand socket sits at the comfortable grip point
def lock_err(x,f=625):
 at(f);base,_,_=pose_body(f,x,curve(f,ROOTZ));return (CONT[f][0]-base).length-SPAN
xa,xb=-1.6,-1.2;ea,eb=lock_err(xa),lock_err(xb)
for it in range(6):
 xc=xb-eb*(xb-xa)/(eb-ea);xa,ea=xb,eb;xb,eb=xc,lock_err(xc)
 if abs(eb)<.002:break
XL=xb;log('bind root x',XL,'err',eb)
XC=XL+.10-dX(625)                       # root at the impact frame: arms compressed ~10 cm
COMP=[(607,.10),(609,.10),(614,.02),(618,0)]
def hx(f):
 if f<=597:return curve(f,[(588,-4.05),(592,-3.92),(594,-3.80),(596,-3.60),(597,-3.45)])
 if f<=607:return -3.45+(XC+3.45)*(f-597)/10.          # constant sprint speed right into contact
 if f<=665:return XL+(dX(f)-dX(625))+curve(f,COMP)      # rides the shove/pushes with the blade contact
 x0=hx(665);return x0+(-2.87-x0)*(1-math.exp(-(f-665)/7.))/(1-math.exp(-36/7.))   # burst slide-back
def skid(f,a,b):return hx(min(max(f,a),b))-hx(a)
L606=hx(606)+.30;R612=XL+(dX(612)-dX(625))-.55
STEPS={'L':[(lambda f:-4.42,.12,560,593),(lambda f:hx(597)+.12,.12,597,599),
            (lambda f:L606+dX(min(f,614))+(skid(f,666,680) if f>=666 else 0),.13,606,681),(lambda f:hx(687)+.22,.13,687,999)],
       'R':[(lambda f:-3.72,-.13,560,596),(lambda f:hx(601)+.15,-.13,601,603),
            (lambda f:R612+(skid(f,666,680) if f>=666 else 0),-.15,612,689),(lambda f:hx(695)-.15,-.15,695,999)]}
log('ROOTX',[(f,round(hx(f),3)) for f in range(588,702,3)])
def hfoot(side,f):
 st=STEPS[side]
 for i,(xf,y,on,off) in enumerate(st):
  if on<=f<=off:return V((xf(f),y,0)),0.,True
  if i+1<len(st) and off<f<st[i+1][2]:
   xf2,y2,on2,_=st[i+1];x=xf(off);x2=xf2(on2);t=(f-off)/(on2-off);e=sm(t);dist=abs(x2-x)
   lift=(min(.32,.10+.22*dist) if on2<612 else .09)*math.sin(math.pi*t)**.8
   pitch=(30*math.sin(math.pi*min(1,t*1.3)) if on2<612 else 10*math.sin(math.pi*t))
   return V((lerp(x,x2,e),lerp(y,y2,e),lift)),pitch,False
 xf,y,on,off=st[0];return V((xf(f),y,0)),0.,True
depth={}
for n in HAIR:
 d_=0;p=HB[n].parent
 while p is not None:d_+=1;p=p.parent
 depth.setdefault(d_,[]).append(n)
rows_h=[];PREV_H=(.20,-.16,-.18)
_h=hm.data;_h.calc_loop_triangles();HTRI=[tuple(q.vertices) for q in _h.loop_triangles]
_m=hw.data;_m.calc_loop_triangles();WTRI=[tuple(q.vertices) for q in _m.loop_triangles]
for f in FR:
 at(f)
 x=hx(f);z=curve(f,ROOTZ)
 base,shR,shL=pose_body(f,x,z)
 frow={}
 for k in '左右':
  p,pitch,stance=hfoot({'左':'L','右':'R'}[k],f)
  for it in range(3):
   set_ik(k,V((p.x,p.y,p.z+OFF[k])),pitch);U();g,c=foot_sole(k)
   if not stance:break
   e=.002-g
   if abs(e)<.0008:break
   OFF[k]+=e
  frow[k]={'stance':stance,'gap':g,'xy':[c.x,c.y]}
 w=curve(f,HAIRW);back=V((-1,0,-.10)).normalized();capeback=V((-1,0,-.75)).normalized()
 for d_ in sorted(depth):
  for n in depth[d_]:
   pb=HB[n];A=ha.matrix_world;dv=(A.to_3x3()@(pb.tail-pb.head)).normalized();tgt=back if 'Hair' in n else capeback
   ang=min(math.degrees(dv.angle(tgt)),w*(62 if 'Hair' in n else (28 if f<608 else 20)));ax=dv.cross(tgt)
   if ax.length>1e-6:rot_about(ha,pb,ax,ang)
  U()
 fw,lat,up=FRAME
 inf=0.0   # one-handed: right hand drives the spear; left arm pumps in the sprint and counter-extends back in the lunge (fencer balance)
 def trial(o):
  base=shR+fw*o[0]+lat*o[1]+up*o[2]
  if f<=603:
   pitch=curve(f,[(588,36),(594,8),(600,3),(603,5)]);yaw=curve(f,[(588,4),(596,8),(603,8)])
   d=(Q((0,0,1),math.radians(yaw))@Q((0,1,0),-math.radians(pitch))@V((1,0,0))).normalized();tip=base+d*SPAN
  elif f<607:
   d=(Q((0,0,1),math.radians(8))@Q((0,1,0),-math.radians(5))@V((1,0,0))).normalized()
   t=((f-603)/4.)**1.5;tip=(base+d*SPAN).lerp(CONT[607][0]-CONT[607][1]*.002,t)
  elif f<=665:tip=CONT[f][0]-CONT[f][1]*.002
  else:
   chest=TA()@tb('spine_04').head;aim=(chest-base).normalized();free=base+aim*SPAN
   global D665
   if f==666 or 'D665' not in globals():D665=(CONT[665][0]-CONT[665][1]*.002-base).normalized()
   dd=D665.slerp(aim,sm((f-665)/10.)) if hasattr(D665,'slerp') else aim
   tip=base+(D665.lerp(aim,sm((f-665)/10.))).normalized()*SPAN   # burst: spear rides back with her body, tip swings from the blade line to his chest
  d=(tip-base).normalized();hd.matrix_world=spear_matrix(tip,d)@CP.inverted();U()
  HB['左手首'].constraints['R10 two handed grip L'].influence=inf
  eR=h_arm('右',hp.matrix_world@SOCK['R'],V((0,-.5,-1)))
  if inf>0:eL=h_arm('左',hp.matrix_world@SOCK['L'],V((.2,.6,-1)))
  else:
   ph=math.sin((f-588)/6.0*math.pi);run=shL+fw*(.12+.16*ph)+lat*.06-up*(.36-.06*ph);bal=shL-fw*.26+lat*.16-up*.22
   eL=h_arm('左',run.lerp(bal,sm((f-603)/5.)),V((-.5,.6,-.6)))
  U();wv,wt=geom_bvh([hw]);hv,ht=geom_bvh([hm]);sk=[hp.matrix_world@SOCK[k] for k in 'RL'];n=0
  for i,j in wt.overlap(ht):
   c=sum((hv[k] for k in HTRI[j]),V())/3
   if (c-sk[0]).length>.12:n+=1
  return n,eR,eL,tip

 cands=[PREV_H]+sorted([(fo,lo,uo) for lo in (-.08,-.16,-.24,-.32) for fo in (.10,.20,.30) for uo in (-.30,-.18,-.06) if (fo,lo,uo)!=PREV_H],key=lambda o:sum(abs(x-y) for x,y in zip(o,PREV_H)))
 best=None
 for o in cands:
  n,eR,eL,tip=trial(o);pen=500*max(0,eR[1]-.97)+(500*max(0,eL[1]-.97) if inf>0 else 0)
  sc=n+pen+15*sum(abs(x-y) for x,y in zip(o,PREV_H))
  if best is None or sc<best[0]:best=(sc,o,n)
  if n==0 and pen==0:break
 if best[1]!=o:n,eR,eL,tip=trial(best[1])
 PREV_H=best[1];shaft=best[2]
 for n in HBODY+HAIR:keyb(HB[n],f)
 hero.keyframe_insert('location',frame=f);hero.keyframe_insert('rotation_quaternion',frame=f)
 hd.keyframe_insert('location',frame=f);hd.keyframe_insert('rotation_quaternion',frame=f)
 HB['左手首'].constraints['R10 two handed grip L'].keyframe_insert('influence',frame=f)
 rows_h.append({'f':f,'spear_offset':PREV_H,'shaft_body_pairs':shaft,'root':list(hero.location),'arm_err':{'R':eR[0],'L':eL[0]},'reach':{'R':eR[1],'L':eL[1]},'feet':frow,'tip':list(tip)})
 if f%6==0 or f in (603,605,606,607,608,665,666,701):log('H',f,PREV_H,'shaft',shaft,'x %.2f z %.2f armerr R %.4f L %.4f reach %.2f %.2f'%(x,z,eR[0],eL[0],eR[1],eL[1]),{k:('S' if v['stance'] else '-','%.3f'%v['gap']) for k,v in frow.items()})
for f in FR:
 if 607<=f<=665:blue.location=CONT[f][0]-CONT[f][1]*.25;blue.keyframe_insert('location',frame=f)
(W/'witness').mkdir(exist_ok=True)
(W/'witness/build_rows.json').write_text(json.dumps({'thanos_run_feet':trows,'thanos':rows_t,'hero':rows_h,'XL':XL},indent=1,default=list))
s.frame_set(607);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_R6_pose.blend'))
log('SAVED pose stage')
