"""CLASH R5 stage 2: shot C camera (f588-701) solved to the source framing + speed streaks, contact spark, light shafts.
Blender -b clash_R5_pose.blend --disable-autoexec --python-exit-code 7 --python src/round5_cam.py -- clash_R5.blend
Camera: for every frame, position/yaw/pitch minimise the screen error of two anchors (Eldreda head, Thanos head) against
targets read off the source (reference/g1-g3.jpg grids), with soft priors (height, distance, side) and a smoothness
term to the previous frame.  Lens per beat.  Only the C camera object/data and new 'R5 FX' objects are written.
"""
import bpy,math,json,sys,random
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M
W=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OUT=Path(args[0]).resolve() if args else W/'clash_R6.blend'
s=bpy.context.scene;O=bpy.data.objects
over={o.override_library.reference.name:o for o in s.objects if o.override_library}
ta=over['TITAN_RIG'];sw=over['TITAN_SWORD_GRIP'];ha=O['艾尔妲_arm'];hw=O['武器_mesh']
cam=O['C low wide follow'];F0,F1=588,701;FR=range(F0,F1+1)
G2=json.loads((W.parent/'round2/witness/geometry.json').read_text());TIPI=G2['tip_index']
BK=json.loads((W.parent/'round4/witness/bake.json').read_text());CONTACT=V(BK['contact_local'])
def tb(n):return next(p for p in ta.pose.bones if p.name==n or p.name.startswith(n+'_'))
def U():bpy.context.view_layer.update()
def at(f):s.frame_set(f);U()
def sm(x):x=max(0.,min(1.,x));return x*x*(3-2*x)
def curve(f,ps):
 if f<=ps[0][0]:return ps[0][1]
 for (a,x),(b,y) in zip(ps,ps[1:]):
  if f<=b:return x+(y-x)*(f-a)/(b-a)
 return ps[-1][1]
def log(*a):print('R5CAM',*a,flush=True)
# (frame, her head uv, Thanos head uv, lens, prior distance to her head, prior height, prior azimuth deg from behind toward her right)
T=[(588,(.37,.47),(.63,.30),24,2.6,1.45,28,(.61,.43),.32),(596,(.40,.43),(.64,.30),24,2.6,1.45,28,(.63,.42),.32),(600,(.44,.46),(.64,.31),24,2.2,1.4,26,(.64,.46),.33),
   (604,(.50,.52),(.64,.28),24,1.5,1.3,24,(.64,.48),.35),(606,(.52,.55),(.66,.27),24,1.3,1.25,24,(.65,.52),.36),(608,(.44,.50),(.63,.24),24,1.2,1.2,28,(.65,.58),.37),
   (612,(.42,.52),(.62,.25),24,1.2,1.2,30,(.65,.62),.38),(617,(.45,.42),(.62,.21),24,1.2,1.2,30,(.63,.60),.38),(627,(.40,.50),(.55,.27),24,1.2,1.15,26,(.58,.68),.40),
   (640,(.31,.54),(.47,.38),24,1.2,1.15,22,(.52,.74),.45),(652,(.26,.53),(.43,.36),24,1.2,1.15,20,(.47,.74),.45),(665,(.24,.52),(.48,.40),24,1.3,1.15,20,(.50,.73),.45),
   (681,(.20,.42),(.48,.42),24,1.5,1.25,16,(.50,.70),.45),(686,(.24,.46),(.48,.33),24,1.6,1.3,16,(.50,.62),.43),(690,(.27,.42),(.49,.33),24,1.7,1.3,16,(.50,.60),.42),
   (698,(.28,.52),(.51,.43),24,2.6,1.5,16,(.51,.66),.45),(701,(.29,.54),(.51,.43),24,2.8,1.55,16,(.52,.67),.46)]
HIP={588: (0.31, 0.75), 596: (0.34, 0.7), 600: (0.4, 0.68), 604: (0.53, 0.62), 606: (0.55, 0.66), 608: (0.45, 0.72), 612: (0.4, 0.75), 617: (0.4, 0.78), 627: (0.33, 0.85), 640: (0.25, 0.9), 652: (0.2, 0.86), 665: (0.22, 0.86), 681: (0.18, 0.85), 686: (0.2, 0.88), 690: (0.22, 0.85), 698: (0.27, 0.75), 701: (0.28, 0.76)}
def tgt(f):
 hipt=(curve(f,[(k,v[0]) for k,v in sorted(HIP.items())]),curve(f,[(k,v[1]) for k,v in sorted(HIP.items())]))
 k=[(a,) for a in T]
 def c(i,j=None):return curve(f,[(t[0],t[i] if j is None else t[i][j]) for t in T])
 return (c(1,0),c(1,1)),(c(2,0),c(2,1)),c(3),c(4),c(5),c(6),(c(7,0),c(7,1)),c(8),hipt
def basis(yaw,pitch):
 d=V((math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch)));r=d.cross(V((0,0,1))).normalized();u=r.cross(d);return d,r,u
def proj(x,lens,p):
 pos=V(x[:3]);d,r,u=basis(x[3],x[4]);q=p-pos;zf=q.dot(d)
 if zf<.05:return None
 return (.5+q.dot(r)/zf*lens/36,.5-q.dot(u)/zf*lens/36*16/9)
HZW=0.25   # source horizon is hidden behind raised far terrain; read-off was unreliable, kept for logging only
def cost(x,anch,lens,prior,prev,hz=None):
 c=0
 if hz is not None and HZW:c+=HZW*((.5-math.tan(x[4])*lens/36*16/9)-hz)**2
 for p,t,wt in anch:
  uv=proj(x,lens,p)
  if uv is None:return 1e9
  c+=wt*((uv[0]-t[0])**2+(uv[1]-t[1])**2)
 pos=V(x[:3]);ph,D0,h0,pri=prior
 c+=.002*((pos-ph).length-D0)**2+.02*(pos.z-h0)**2+.001*(pos-pri).length**2
 if (pos-ph).length<.75:c+=1+(.75-(pos-ph).length)*10
 if prev is not None:c+=.02*sum((a-b)**2 for a,b in zip(x[:3],prev[:3]))+.02*sum((a-b)**2 for a,b in zip(x[3:],prev[3:]))
 return c
def nm(fn,x0,step,it=900):
 n=len(x0);pts=[list(x0)]+[[x0[j]+(step[j] if j==i else 0) for j in range(n)] for i in range(n)];vals=[fn(p) for p in pts]
 for _ in range(it):
  o=sorted(range(n+1),key=lambda i:vals[i]);pts=[pts[i] for i in o];vals=[vals[i] for i in o]
  c=[sum(p[j] for p in pts[:-1])/n for j in range(n)]
  xr=[c[j]+(c[j]-pts[-1][j]) for j in range(n)];fr=fn(xr)
  if fr<vals[0]:
   xe=[c[j]+2*(c[j]-pts[-1][j]) for j in range(n)];fe=fn(xe)
   pts[-1],vals[-1]=(xe,fe) if fe<fr else (xr,fr)
  elif fr<vals[-2]:pts[-1],vals[-1]=xr,fr
  else:
   xc=[c[j]+.5*(pts[-1][j]-c[j]) for j in range(n)];fc=fn(xc)
   if fc<vals[-1]:pts[-1],vals[-1]=xc,fc
   else:
    for i in range(1,n+1):pts[i]=[pts[0][j]+.5*(pts[i][j]-pts[0][j]) for j in range(n)];vals[i]=fn(pts[i])
  if max(vals)-min(vals)<1e-12:break
 i=min(range(n+1),key=lambda i:vals[i]);return pts[i],vals[i]
rows=[];prev=None;sol={}
for f in FR:
 at(f);hh=ha.matrix_world@ha.pose.bones['頭'].head+V((0,0,.08));th=ta.matrix_world@tb('head').head+V((0,0,.10))
 a,b,lens,D0,h0,az,pv,hz,hipt=tgt(f);tp=ta.matrix_world@tb('pelvis').head;hp_=ha.matrix_world@ha.pose.bones['下半身'].head
 back=V((-math.cos(math.radians(az)),-math.sin(math.radians(az)),0));pri=hh+back*D0;pri.z=h0
 anch=[(hh,a,1.),(th,b,.8),(tp,pv,1.0),(hp_,hipt,.8)]
 if prev is None:
  look=(hh.lerp(th,.5)-pri).normalized();x0=[pri.x,pri.y,pri.z,math.atan2(look.y,look.x),math.asin(look.z)]
 else:x0=list(prev)
 best=None
 for k in range(3):
  x,c=nm(lambda x:cost(x,anch,lens,(hh,D0,h0,pri),prev,hz),x0,[.3,.3,.2,.08,.06])
  if best is None or c<best[1]:best=(x,c)
  x0=x
 x=best[0];prev=x;sol[f]=(x,lens)
 uva=proj(x,lens,hh);uvb=proj(x,lens,th)
 rows.append({'her_hips_uv':proj(x,lens,hp_),'her_hips_target':hipt,'thanos_pelvis_uv':proj(x,lens,tp),'thanos_pelvis_target':pv,'horizon_v':.5-math.tan(x[4])*lens/36*16/9,'horizon_target':hz,'f':f,'cam':x[:3],'yaw':math.degrees(x[3]),'pitch':math.degrees(x[4]),'lens':lens,'her_head_uv':uva,'her_target':a,'thanos_head_uv':uvb,'thanos_target':b,'dist':(V(x[:3])-hh).length})
 if f%6==0 or f in (606,607,701):log(f,'cam',[round(v,2) for v in x[:3]],'uvH',[round(v,3) for v in uva],a,'uvT',[round(v,3) for v in uvb],b,'uvP',[round(v,3) for v in proj(x,lens,tp)],pv,'d %.2f'%rows[-1]['dist'])
for f in FR:
 x,lens=sol[f];d,r,u=basis(x[3],x[4])
 cam.location=V(x[:3]);cam.rotation_mode='QUATERNION';cam.rotation_quaternion=d.to_track_quat('-Z','Y')
 if 607<=f<=627:   # impact shake: hard jolt for ~6 frames from the hit, then a faint hand-held tail
  amp=math.radians(2.4*math.exp(-(f-607)/2.2)+.35*math.exp(-(f-607)/12.));jr=random.Random(f*7919)
  cam.rotation_quaternion=cam.rotation_quaternion@Q((0,1,0),amp*jr.uniform(-1,1))@Q((1,0,0),amp*jr.uniform(-1,1))@Q((0,0,1),.5*amp*jr.uniform(-1,1))
 cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
 cam.data.lens=lens;cam.data.keyframe_insert('lens',frame=f)
(W/'witness/camera_solve.json').write_text(json.dumps(rows,indent=1,default=list))
# ================================================================== FX (all parented to the C camera, only visible inside C)
col=bpy.data.collections.new('R5 shot C FX');s.collection.children.link(col)
def emat(name,col_,strength,alpha=1.0):
 m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*col_,1);e.inputs[1].default_value=strength
 o=nt.nodes.new('ShaderNodeOutputMaterial')
 if alpha<1:
  tr=nt.nodes.new('ShaderNodeBsdfTransparent');mx=nt.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=alpha
  nt.links.new(tr.outputs[0],mx.inputs[1]);nt.links.new(e.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],o.inputs['Surface'])
  try:m.surface_render_method='BLENDED'
  except Exception:pass
 else:nt.links.new(e.outputs[0],o.inputs['Surface'])
 return m
def obj(name,verts,faces,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();me.materials.append(mat)
 o=bpy.data.objects.new(name,me);col.objects.link(o);o.parent=cam;o.matrix_parent_inverse=M.Identity(4)
 o.visible_shadow=False;return o
def vis(o,frames_on):
 for f in [487,F0-1]+list(FR)+[F1+1,729]:
  o.hide_render=not (f in frames_on);o.hide_viewport=o.hide_render;o.keyframe_insert('hide_render',frame=f)
 for fc in o.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='CONSTANT'
def cam_local(f,uv,zc):
 lens=sol[f][1];return V(((uv[0]-.5)*zc*36/lens,(.5-uv[1])*zc*36/lens*9/16,-zc))
rng=random.Random(5607)
# 1) speed streaks f597-612 radiating from the run's vanishing point (her heading), moving outward each frame
white=emat('R5 speed streak white',(0.85,.92,1.0),4.0);bluish=emat('R5 speed streak blue',(.35,.6,1.0),6.0)
STREAK=range(598,612)
for i in range(30):
 ang=rng.uniform(0,math.tau);r0=rng.uniform(.18,.55);spd=rng.uniform(.05,.11);L=rng.uniform(.035,.11);wd=rng.uniform(.0009,.0022);ph=rng.uniform(0,1)
 o=obj('R5 C speed streak %02d'%i,[(0,-wd,0),(L,-wd*.3,0),(L,wd*.3,0),(0,wd,0)],[(0,1,2,3)],white if i%4 else bluish)
 on=set(f for f in STREAK if rng.random()<.85);vis(o,on)
 for f in STREAK:
  x,lens=sol[f];c=(.58,.44)
  rr=r0+((f-597)*spd+ph*.3)%0.75
  uv=(c[0]+math.cos(ang)*rr*.9,c[1]+math.sin(ang)*rr*.9*16/9*.55)
  zc=.6;p=cam_local(f,uv,zc);o.location=p
  o.rotation_mode='XYZ';o.rotation_euler=(0,0,math.atan2(math.sin(ang)*.55*16/9*9/16,math.cos(ang)))
  s_=zc*(1+.9*(rr))*(1.6 if 603<=f<=607 else 1.0);o.scale=(s_,s_,s_)
  o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f);o.keyframe_insert('scale',frame=f)
# 2) contact spark: thin star facing the camera, just in front of the real contact point, f607-665
spark=emat('R5 contact spark core',(.55,.78,1.0),60.0)
vs=[(0,0,0)];fs=[]
for k in range(16):
 a=k/16*math.tau+rng.uniform(-.1,.1);L=rng.uniform(.06,.22)*(1.8 if k%4==0 else 1);w=.012
 n=len(vs);vs+= [(math.cos(a-w)*.012,math.sin(a-w)*.012,0),(math.cos(a)*L,math.sin(a)*L,0),(math.cos(a+w)*.012,math.sin(a+w)*.012,0)];fs.append((0,n,n+1));fs.append((0,n+1,n+2))
so=obj('R5 C contact spark',vs,fs,spark);BIND=range(607,666);vis(so,set(BIND))
for f in BIND:
 at(f);cw=sw.matrix_world@CONTACT;q=cam.matrix_world.inverted()@cw;zc=-q.z-.15
 so.location=q*(zc/(-q.z));so.rotation_mode='XYZ';so.rotation_euler=(0,0,f*.7)
 k=1.5*(3.2 if f==607 else 2.6 if f==608 else 2.2 if f==609 else 1.4 if f<=611 else 1.0+.25*math.sin(f*2.1))*zc/2.0;so.scale=(k,k,k)
 so.keyframe_insert('location',frame=f);so.keyframe_insert('rotation_euler',frame=f);so.keyframe_insert('scale',frame=f)
# 3) translucent light shafts radiating from the contact (source f625-650), behind Eldreda, in front of Thanos
shaft=emat('R5 contact light shafts',(.78,.80,.84),.7,alpha=.05)
vs=[];fs=[]
for k in range(13):
 a=rng.uniform(0,math.tau);w=rng.uniform(.02,.07);L=rng.uniform(2.2,4.5);n=len(vs)
 vs+=[(0,0,0),(math.cos(a-w)*L,math.sin(a-w)*L,0),(math.cos(a+w)*L,math.sin(a+w)*L,0)];fs.append((n,n+1,n+2))
sh=obj('R5 C contact light shafts',vs,fs,shaft);SH=range(622,652);vis(sh,set(SH))
for f in SH:
 at(f);cw=sw.matrix_world@CONTACT;q=cam.matrix_world.inverted()@cw;zc=-q.z-.25
 sh.location=q*(zc/(-q.z));sh.rotation_mode='XYZ';sh.rotation_euler=(0,0,.15+(f-622)*.012)
 g=min(1,(f-621)/5.)*min(1,(652-f)/6.);k=zc/2.0*(.6+.4*g);sh.scale=(k,k,k)
 sh.keyframe_insert('location',frame=f);sh.keyframe_insert('rotation_euler',frame=f);sh.keyframe_insert('scale',frame=f)
s.frame_set(607);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
log('SAVED',OUT)
