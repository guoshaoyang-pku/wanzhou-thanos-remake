import bpy, math, json, random, hashlib
from pathlib import Path
from mathutils import Vector as V, Quaternion as Q, Matrix
from bpy_extras.object_utils import world_to_camera_view
from mathutils.bvhtree import BVHTree
import numpy as np
W=Path.cwd();P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer'
s=bpy.context.scene;O=bpy.data.objects;root=O['SB_ELDREDA'];arm=O['艾尔妲_arm'];mesh=O['艾尔妲_mesh'];prop=O['SB_ELDREDA_PROP'];pm=O['武器_mesh'];driver=O['CLASH/primary_right_grip_driver'];grips={k:O['CLASH/hand_socket_'+k] for k in 'LR'}
meta=json.loads((P/'eldreda/axes.json').read_text());b={k:arm.pose.bones[v['bone']] for k,v in meta['axes'].items()}
source=json.loads((W.parent/'witness/geometry.json').read_text());foot_ids=source['foot_ids']
T=json.loads((W/'reference/targets6.json').read_text());tipidx=source['tip_index']
def U():bpy.context.view_layer.update()
def smooth(x):x=max(0,min(1,x));return x*x*(3-2*x)
def curve(f,ps):
 if f<=ps[0][0]:return ps[0][1]
 for (a,x),(c,y) in zip(ps,ps[1:]):
  if f<=c:return x+(y-x)*smooth((f-a)/(c-a))
 return ps[-1][1]
def key(o,f,props):
 for p in props:o.keyframe_insert(data_path=p,frame=f)
def arot(p,xyz,base=None):
 q=p.bone.matrix_local.to_quaternion();x,y,z=xyz;d=Q((0,0,1),z)@Q((0,1,0),y)@Q((1,0,0),x)
 p.rotation_mode='QUATERNION';p.rotation_quaternion=(base if base is not None else Q())@q.inverted()@d@q
def wp(p):return arm.matrix_world@p.head
def aim(ar,p,vec):
 des=(ar.matrix_world.to_3x3().inverted()@vec).normalized();old=p.matrix.copy();m=((p.tail-p.head).normalized().rotation_difference(des).to_matrix()@old.to_3x3()).to_4x4();m.translation=old.translation;p.matrix=m;U()
def set_target(ar,p,pt):
 m=p.matrix.copy();m.translation+=ar.matrix_world.inverted().to_3x3()@(pt-ar.matrix_world@p.head);p.matrix=m;U()
def joint(a,c,l1,l2,pole):
 v=c-a;L=v.length;u=v.normalized();l=max(abs(l1-l2)+.0001,min(L,l1+l2-.0001));h=(l1*l1-l2*l2+l*l)/(2*l);rr=math.sqrt(max(0,l1*l1-h*h))
 p=V(pole)-u*V(pole).dot(u)
 if p.length<.001:p=u.cross(V((0,0,1)))
 return a+u*h+p.normalized()*rr
def sole(ar_mesh,ids):
 em=ar_mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());p=[em.matrix_world@em.data.vertices[i].co for i in ids]
 return min(x.z for x in p),sum(p,V())/len(p)
def solve_foot(ar,mm,p,ids,pt,desired,anchor=None):
 pt=pt.copy();best=None
 for i in range(12):
  set_target(ar,p,pt);g,c=sole(mm,ids);e=desired-g
  dx=anchor.x-c.x if anchor is not None else 0;dy=anchor.y-c.y if anchor is not None else 0
  score=math.sqrt(e*e+dx*dx+dy*dy)
  if best is None or score<best[0]:best=(score,pt.copy(),g,c.copy())
  if abs(e)<.0012 and math.hypot(dx,dy)<.0015:break
  pt+=V((max(-.030,min(.030,dx)),max(-.030,min(.030,dy)),max(-.035,min(.035,e))))
  pt.z=max(-.10,min(.75,pt.z))
 set_target(ar,p,best[1]);return sole(mm,ids)
def shaftq(d,old=None):
 z=-V(d).normalized();r=V((0,0,1))
 if abs(r.dot(z))>.91:r=V((0,1,0))
 x=(r-z*r.dot(z)).normalized();y=z.cross(x).normalized();q=Matrix((x,y,z)).transposed().to_quaternion()
 if old and q.dot(old)<0:q.negate()
 return q
def arm_solve(side,goal,pole):
 u=b['upper_arm.'+side];e=b['forearm.'+side];a=wp(u);el=joint(a,goal,u.bone.length,e.bone.length,pole)
 aim(arm,u,el-a);aim(arm,e,goal-wp(e))
# cache inherited channels before modifications. C f588+ remains exactly as-is.
base={};clothnames=['Ctr_B_Hair_D_01_1','Ctr_B_Hair_D_01_6','Ctr_L_Hair_A_01','Ctr_R_Hair_A_01','Ctr_L_Cape_A_01','Ctr_R_Cape_A_01','Ctr_B_Cape_01_1','Skn_L_Cape_B_01','Skn_R_Cape_B_01','Skn_L_Cape_C_01_1','Skn_R_Cape_C_01_1','Skn_L_Cape_D_01_1','Skn_R_Cape_D_01_1']
cloth=[arm.pose.bones[n] for n in clothnames if n in arm.pose.bones]
for f in range(487,589):
 s.frame_set(f);U()
 base[f]={'root':root.location.copy(),'driverloc':driver.location.copy(),'driverq':driver.rotation_quaternion.copy(),'rot':{k:b[k].rotation_quaternion.copy() for k in ['spine','chest','neck','head']},'cloth':{p.name:p.rotation_quaternion.copy() for p in cloth},'sole':{k:sole(mesh,foot_ids[k]) for k in 'LR'},'ik':{k:wp(b['foot_ik.'+k]).copy() for k in 'LR'}}
# walking plan before f535. Feet fixed in world during stance. Finish on exact prior pose foot targets by f562.
plans={'L':(-5.02,[(492,505,-4.58,.115),(518,533,-4.13,.105)]),'R':(-5.39,[(505,518,-4.86,.13),(533,546,-4.51,.09)])}
def footpath(f,plan):
 x,seq=plan
 for a,c,z,h in seq:
  if f<a:return x,0,True
  if f<c:
   u=(f-a)/(c-a);return x+(z-x)*smooth(u),h*math.sin(math.pi*u)**1.25,False
  x=z
 return x,0,True
# Native left wrist constraint is intentionally released in A and B; the prop
# is still rigid Child-Of the right driver, and both real socket empties remain.
lh=b['hand.L'];lc=next(c for c in lh.constraints if c.name=='R10 two handed grip L')
anchors={};newstance={};gripmeta={};lastq=None
for f in range(487,588):
 s.frame_set(f);U();t=base[f]
 if f<563:
  x=curve(f,[(487,-5.20),(496,-5.09),(509,-4.82),(521,-4.57),(534,-4.30),(562,-4.30)])
  fs={k:footpath(f,plans[k]) for k in 'LR'}
  crouch=-.065-.012*(1-math.cos((f-487)*math.pi/13));crouch-=max(0,max(abs(q[0]-x) for q in fs.values())-.29)*.50
  root.location=(x,0,crouch);root.rotation_quaternion=Q((0,0,1),math.pi/2)
  if f>=547:root.location.z=t['root'].z
  key(root,f,('location','rotation_quaternion'));U()
  pch=.065+.025*math.sin((f-487)*.19)
  for k,xyz in [('spine',(pch*.5,0,.025*math.sin((f-487)*.18))),('chest',(pch*.45,.03*math.sin((f-487)*.14),.04*math.sin((f-487)*.17))),('neck',(-pch*.3,0,.04)),('head',(-pch*.3,0,.06))]:
   arot(b[k],xyz);key(b[k],f,('rotation_quaternion',))
  U()
  for k in 'LR':
   xx,lift,stance=fs[k];pb=b['foot_ik.'+k];pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Q();pb.location=(0,0,0);U()
   # Final plants use the actual unchanged f562 sole center.
   if not stance:anchors.pop(k,None)
   target=anchors.get(k)
   last=plans[k][1][-1][1]
   if stance and f>=last:target=base[562]['sole'][k][1].copy()
   q=V((xx,.145 if k=='L' else -.145,.15+lift))
   gap,c=solve_foot(arm,mesh,pb,foot_ids[k],q,.004+lift,target)
   if stance and k not in anchors:anchors[k]=c.copy()
   key(pb,f,('location','rotation_quaternion'));newstance[(f,k)]=stance
 else:
  for k in 'LR':newstance[(f,k)]=source['rows'][f-487]['feet'][k]['stance']
 # Native torso and head in B: coiled lower stance, raised shoulders, then revert at f587.
 if 563<=f<588:
  w=math.sin(math.pi*(f-563)/24)**1.5
  for k,xyz in [('spine',(-.045*w,0,-.07*w)),('chest',(-.08*w,.025*w,-.08*w)),('head',(.025*w,0,.07*w))]:
   arot(b[k],xyz,t['rot'][k]);key(b[k],f,('rotation_quaternion',))
 U()
 # Wind across frame-left in close A; whole cloth root families together, bounded amplitudes.
 wa=curve(f,[(487,.7),(499,1),(525,1),(540,.5),(562,.28),(563,.34),(575,1),(587,0)])
 for p in cloth:
  mult=1 if 'Hair' in p.name else .52
  amp=(.24+.045*math.sin((f-487)*.21-(.6 if 'Cape' in p.name else 0)))*wa*mult
  # original rotation retained as base, native rest-frame Y axis bends falling cloth laterally
  arot(p,(.02*wa,amp,0),t['cloth'][p.name]);key(p,f,('rotation_quaternion',))
 U()
 # A vertical carry, B lower to overhead/back then forward regrip. Actual blade local -Z.
 if f<563:
  elevation=curve(f,[(487,1.40),(501,1.52),(527,1.45),(539,1.46),(562,1.41)])
  direction=V((math.cos(elevation),.045,math.sin(elevation))).normalized()
  shoulder=wp(b['upper_arm.R']);gl=shoulder+V((.15,-.075,-.23))
  q=shaftq(direction,lastq)
 elif f<=578:
  elevation=curve(f,[(563,-1.20),(569,-.58),(575,.68),(578,1.94)])
  direction=V((math.cos(elevation),-.18*math.sin((f-563)*.15),math.sin(elevation))).normalized()
  shoulder=wp(b['upper_arm.R']);gl=shoulder+V((curve(f,[(563,.11),(569,.21),(575,.10),(578,-.035)]),-.10,curve(f,[(563,-.30),(569,-.23),(575,.055),(578,.16)])))
  q=shaftq(direction,lastq)
 else:
  elevation=curve(f,[(578,1.94),(583,1.25),(587,.12)])
  direction=V((math.cos(elevation),-.10,math.sin(elevation))).normalized()
  shoulder=wp(b['upper_arm.R']);g=shoulder+V((curve(f,[(578,-.035),(583,.12),(587,.20)]),-.08,curve(f,[(578,.16),(583,.08),(587,-.10)])))
  z=smooth((f-578)/9);gl=g.lerp(t['driverloc'],z);q=shaftq(direction,lastq).slerp(t['driverq'],z)
 if f==587:gl=t['driverloc'].copy();q=t['driverq'].copy()
 if lastq is not None and q.dot(lastq)<0:q.negate()
 lastq=q.copy();driver.location=gl;driver.rotation_quaternion=q;key(driver,f,('location','rotation_quaternion'))
 # single-hand gesture, release L until late B, then grip before f588.
 w=smooth((f-579)/8) if f>=579 else 0
 lc.influence=w;lc.keyframe_insert(data_path='influence',frame=f);U()
 arm_solve('R',grips['R'].matrix_world.translation.copy(),(.0,-1,-.52))
 lshould=wp(b['upper_arm.L'])
 free=lshould+V((.05+.045*math.sin((f-487)*.14),.12,-.38))
 if f>=563:free=lshould+V((.08+.10*math.sin((f-563)*.14),.13,-.30))
 lgoal=free.lerp(grips['L'].matrix_world.translation.copy(),w)
 arm_solve('L',lgoal,(0,1,-.50))
 if f<587:
  aim(arm,lh,V((.18,.12,-1)).normalized())
  key(lh,f,('rotation_quaternion','location'))
 for k in 'LR':
  for n in ('upper_arm','forearm'):key(b[n+'.'+k],f,('location','rotation_quaternion'))
 U()
 # authored approximation of phrase, not claimed phoneme alignment.
 if f<563:
  syl=0;vo='あ'
  for c,n,amp in [(494,'あ',.45),(500,'い',.35),(505,'え',.4),(510,'お',.50),(516,'う',.35),(521,'あ',.45),(527,'お',.35)]:
   p=amp*max(0,1-abs(f-c)/3)
   if p>syl:syl=p;vo=n
  for n in ('あ','い','う','え','お'):
   k=mesh.data.shape_keys.key_blocks.get(n)
   if k:k.value=syl if n==vo else 0;k.keyframe_insert('value',frame=f)
 gripmeta[f]={'left_constraint':w,'blade_direction':list((prop.matrix_world.to_3x3()@V((0,0,-1))).normalized())}
 if f%12==7:print('ACT A/B',f,flush=True)
s.frame_set(588);lc.influence=1;lc.keyframe_insert('influence',frame=588)
# Freeze old C rotations for the additional cloth channels and left free-hand channels; 
# source has no authored key on some accessory bones. Explicit identity at f588.
for p in cloth:
 if p.name not in ['Ctr_B_Hair_D_01_1','Ctr_L_Cape_A_01','Ctr_R_Cape_A_01','Ctr_B_Cape_01_1']:
  p.rotation_quaternion=base[588]['cloth'][p.name];key(p,588,('rotation_quaternion',))
# Left wrist COPY_TRANSFORMS fully overrides the free-hand pose in C.
for f in range(588,730):
 for k in 'LR':newstance[(f,k)]=source['rows'][f-487]['feet'][k]['stance']
# Small ally only in A. Native rig, low relaxed arms and stationary planted feet.
m=json.loads((P/'dracaene/axes.json').read_text())
with bpy.data.libraries.load(str(P/'dracaene/rig.blend'),link=False) as (a,c):c.collections=['SUNBRINGER_DRACAENE']
s.collection.children.link(c.collections[0]);col=c.collections[0];ally=O[m['root']];ar=O[m['rig']];am=next(x for x in ar.children if x.type=='MESH');ab={k:ar.pose.bones[v['bone']] for k,v in m['axes'].items()}
ally.rotation_mode='QUATERNION';ally.location=(-4.48,.88,-.045);ally.rotation_quaternion=Q((0,0,1),math.pi/2);ally.scale=(.98,)*3;U()
for k,sg in [('L',1),('R',-1)]:
 u=ab['upper_arm.'+k];e=ab['forearm.'+k];aim(ar,u,V((.02,sg*.14,-1)));aim(ar,e,V((.12,sg*.10,-1)))
g={i:v.name for i,v in enumerate(am.vertex_groups)}
for k,sg in [('L',1),('R',-1)]:
 pref='左' if k=='L' else '右';vs=[v for v in am.data.vertices if v.co.x*sg>.02 and v.co.z<.10 and sum(w.weight for w in v.groups if g[w.group].startswith(pref) and ('足' in g[w.group] or 'つま先' in g[w.group]))>.4]
 if vs:
  mn=min(v.co.z for v in vs);ids=[v.index for v in vs if v.co.z<mn+.04]
  solve_foot(ar,am,ab['foot_ik.'+k],ids,V((-4.48+(.10 if k=='L' else -.10),.88+.10*sg,.10)),.005)
for f in [487,530,531,562,563,729]:
 for o in col.objects:
  o.hide_render=not (531<=f<=562);o.keyframe_insert('hide_render',frame=f)
# A2-style LOOK environment adapted to omnidirectional moving cameras. Source video never linked.
rng=random.Random(361)
def newmat(name,color,rough=.85,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;p=nt.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
def ramp(nt,src,stops):
 n=nt.nodes.new('ShaderNodeValToRGB');cr=n.color_ramp;cr.elements[0].position=stops[0][0];cr.elements[0].color=stops[0][1];cr.elements[1].position=stops[-1][0];cr.elements[1].color=stops[-1][1]
 for pos,c in stops[1:-1]:cr.elements.new(pos).color=c
 nt.links.new(src,n.inputs[0]);return n.outputs[0]
def mm(nt,op,a,b=0):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for i,v in enumerate((a,b)):
  if isinstance(v,(int,float)):n.inputs[i].default_value=v
  else:nt.links.new(v,n.inputs[i])
 return n.outputs[0]
def mix(nt,fac,a,b,op='MIX'):
 n=nt.nodes.new('ShaderNodeMixRGB');n.blend_type=op
 for i,v in enumerate((fac,a,b)):
  if isinstance(v,(tuple,list,float,int)):n.inputs[i].default_value=v
  else:nt.links.new(v,n.inputs[i])
 return n.outputs[0]
# Toon/NPR skin using original texture, as in LOOK; not modify source assets.
skin=[]
for m in bpy.data.materials:
 if not m.use_nodes or m.name.split('.')[0] not in ('颜','脖','肌上','肌下','手','脖肌+','体肌+','手肌+'):continue
 nt=m.node_tree;tex=nt.nodes.get('mmd_base_tex');out=next((n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'),None)
 if not tex or not out or not out.inputs['Surface'].is_linked:continue
 orig=out.inputs['Surface'].links[0].from_socket
 diff=nt.nodes.new('ShaderNodeBsdfDiffuse');diff.inputs[0].default_value=(.8,.8,.8,1)
 sr=nt.nodes.new('ShaderNodeShaderToRGB');nt.links.new(diff.outputs[0],sr.inputs[0])
 tone=ramp(nt,sr.outputs['Color'],[(.02,(.50,.34,.28,1)),(.25,(.68,.51,.40,1)),(.48,(1,.86,.72,1)),(.78,(1,.98,.92,1))])
 c=mix(nt,1.,tex.outputs['Color'],tone,'MULTIPLY');e=nt.nodes.new('ShaderNodeEmission');nt.links.new(c,e.inputs[0]);e.inputs[1].default_value=1.18
 tr=nt.nodes.new('ShaderNodeBsdfTransparent');ms=nt.nodes.new('ShaderNodeMixShader');nt.links.new(tex.outputs['Alpha'],ms.inputs[0]);nt.links.new(tr.outputs[0],ms.inputs[1]);nt.links.new(e.outputs[0],ms.inputs[2])
 blend=nt.nodes.new('ShaderNodeMixShader');blend.inputs[0].default_value=.92 if m.name.split('.')[0]=='颜' else .70;nt.links.new(orig,blend.inputs[1]);nt.links.new(ms.outputs[0],blend.inputs[2]);nt.links.new(blend.outputs[0],out.inputs['Surface']);skin.append(m.name)
print('SKIN',skin,flush=True)
# procedural direction-based sky dome; warm opening behind B, no source pixels
bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=75,location=(0,0,0))
sky=bpy.context.object;sky.name='R2 world cloud dome'
m=bpy.data.materials.new('R2 warm cloud sky');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
geo=nt.nodes.new('ShaderNodeNewGeometry');norm=nt.nodes.new('ShaderNodeVectorMath');norm.operation='NORMALIZE';nt.links.new(geo.outputs['Position'],norm.inputs[0])
v=nt.nodes.new('ShaderNodeVectorMath');v.operation='MULTIPLY';v.inputs[1].default_value=(4.5,4.5,7.5);nt.links.new(norm.outputs[0],v.inputs[0])
noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.55;noise.inputs['Detail'].default_value=4.5;noise.inputs['Roughness'].default_value=.68;nt.links.new(v.outputs[0],noise.inputs[0])
basec=ramp(nt,noise.outputs['Fac'],[(.18,(.075,.085,.11,1)),(.40,(.19,.20,.23,1)),(.58,(.48,.43,.36,1)),(.80,(.85,.74,.56,1))])
warm=ramp(nt,noise.outputs['Fac'],[(.18,(.38,.23,.12,1)),(.40,(.95,.57,.29,1)),(.62,(2.2,1.31,.57,1)),(.80,(4.5,2.75,1.1,1))])
dot=nt.nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=V((-.38,-.88,.27)).normalized();nt.links.new(norm.outputs[0],dot.inputs[0])
zone=mm(nt,'POWER',mm(nt,'MAXIMUM',dot.outputs['Value'],0),3)
color=mix(nt,zone,basec,warm);glow=mm(nt,'POWER',mm(nt,'MAXIMUM',dot.outputs['Value'],0),125)
color=mix(nt,glow,color,(8.0,4.2,1.55,1))
e=nt.nodes.new('ShaderNodeEmission');nt.links.new(color,e.inputs[0]);out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(e.outputs[0],out.inputs['Surface']);sky.data.materials.append(m)
sky.visible_shadow=False
# ground still exactly flat. Add texture and sparse emissive cracks distant from actor corridor.
ground=O['stage plane flat z=0'];gm=ground.active_material;nt=gm.node_tree;p=nt.nodes.get('Principled BSDF');g=nt.nodes.new('ShaderNodeNewGeometry');n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=15.;n.inputs['Detail'].default_value=4.;nt.links.new(g.outputs['Position'],n.inputs[0])
c=ramp(nt,n.outputs['Fac'],[(.22,(.025,.024,.022,1)),(.52,(.09,.075,.060,1)),(.80,(.20,.16,.11,1))]);nt.links.new(c,p.inputs['Base Color'])
bu=nt.nodes.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.40;bu.inputs['Distance'].default_value=.055;nt.links.new(n.outputs['Fac'],bu.inputs['Height']);nt.links.new(bu.outputs[0],p.inputs['Normal'])
vor=nt.nodes.new('ShaderNodeTexVoronoi');vor.feature='DISTANCE_TO_EDGE';vor.inputs['Scale'].default_value=1.6;nt.links.new(g.outputs['Position'],vor.inputs['Vector'])
sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(g.outputs['Position'],sep.inputs[0]);away=mm(nt,'GREATER_THAN',mm(nt,'ABSOLUTE',sep.outputs['Y']),3.6)
gate=mm(nt,'GREATER_THAN',n.outputs['Fac'],.66)
em=mm(nt,'MULTIPLY',mm(nt,'LESS_THAN',vor.outputs['Distance'],.022),mm(nt,'MULTIPLY',away,gate))
p.inputs['Emission Color'].default_value=(1,.10,.009,1);nt.links.new(mm(nt,'MULTIPLY',em,1.8),p.inputs['Emission Strength'])
# ring ranges, nonrepeating profiles; lighter distant silhouettes.
for o in O:
 if o.name.startswith('blocking ruin'):o.hide_render=True
for j,(rad,baseh,col) in enumerate([(15,1.35,(.041,.038,.036)),(24,2.5,(.085,.075,.066)),(36,3.8,(.14,.126,.112))]):
 verts=[];faces=[];N=160
 for i in range(N):
  a=math.tau*i/N;hh=baseh+max(0,math.sin(3*a+1.7*j))*(1.4+1.2*j)+.45*math.sin(11*a+j)+.35*math.sin(19*a)
  for k in range(4):
   u=k/3;rr=rad-4*(1-u)+.6*math.sin(a*7+j);verts.append((rr*math.cos(a),rr*math.sin(a),-.5+(hh+.5)*u**1.5))
 for i in range(N):
  h=(i+1)%N
  for k in range(3):faces.append((i*4+k,h*4+k,h*4+k+1,i*4+k+1))
 me=bpy.data.meshes.new(f'R2 terrain ring {j}');me.from_pydata(verts,[],faces);me.update();ob=O.new(me.name,me);s.collection.objects.link(ob)
 m=newmat(me.name,col);nt=m.node_tree;pp=nt.nodes.get('Principled BSDF');pp.inputs['Emission Color'].default_value=(*col,1);pp.inputs['Emission Strength'].default_value=.25;me.materials.append(m)
 for q in me.polygons:q.use_smooth=True
stone=newmat('R2 broken basalt',(.075,.065,.057))
def block(name,loc,dim,rot):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim;o.rotation_euler=rot;o.data.materials.append(stone);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);be=o.modifiers.new('broken edge','BEVEL');be.width=.055;be.segments=1;return o
for i,(x,y,h) in enumerate([(-9,-6,3.4),(-2,-8,2.9),(6,-6,3.1),(-8,6,2.7),(0,8,4.1),(8,7,2.6),(12,2,3.2)]):
 for j in range(4):
  hh=h*rng.uniform(.3,1);block('R2 fractured wall',(x+(j-1.5)*.62,y+rng.uniform(-.4,.4),hh/2),(.68,.48,hh),(rng.uniform(-.18,.18),rng.uniform(-.14,.14),rng.uniform(-.28,.28)))
 block('R2 fallen lintel',(x-.3,y-.25,h*.4),(2.1,.35,.28),(.06,.35,.18))
for i in range(65):
 x=rng.uniform(-12,12);y=rng.choice([-1,1])*rng.uniform(2.8,11);sc=rng.uniform(.10,.43)
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=(x,y,.2*sc));o=bpy.context.object;o.name='R2 fractured rubble'
 for ve in o.data.vertices:ve.co*=rng.uniform(.7,1.24)
 o.scale=(sc*rng.uniform(.8,1.8),sc*rng.uniform(.6,1.2),sc*.55);o.rotation_euler=(rng.random(),rng.random(),rng.random()*math.tau);o.data.materials.append(stone)
# thin animated worldspace dust outside contact corridor, not screen overlays.
def fog(name,loc,dim,density):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim
 m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 geo=nt.nodes.new('ShaderNodeNewGeometry');n=nt.nodes.new('ShaderNodeTexNoise');n.noise_dimensions='4D';n.inputs['Scale'].default_value=.27;n.inputs['Detail'].default_value=2.5;nt.links.new(geo.outputs['Position'],n.inputs[0]);d=n.inputs['W'].driver_add('default_value');d.driver.expression='frame*0.009'
 r=nt.nodes.new('ShaderNodeMapRange');r.inputs['From Min'].default_value=.30;r.inputs['From Max'].default_value=.75;r.inputs['To Min'].default_value=density*.16;r.inputs['To Max'].default_value=density;nt.links.new(n.outputs['Fac'],r.inputs[0])
 pv=nt.nodes.new('ShaderNodeVolumePrincipled');nt.links.new(r.outputs[0],pv.inputs['Density']);pv.inputs['Color'].default_value=(.64,.61,.56,1);pv.inputs['Anisotropy'].default_value=.35
 out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(pv.outputs['Volume'],out.inputs['Volume']);o.data.materials.append(m)
fog('R2 low moving dust north',(0,8,1.2),(32,10,2.5),.009)
fog('R2 low moving dust south',(0,-8,1.2),(32,10,2.5),.009)
# Directional sunset and face fill; old light positions remain for C collision.
def area(name,loc,t,col,power,size):
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.color=col;d.shape='DISK';d.size=size;o=O.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler();return o
area('R2 warm rear sunset',(-8,-10,5),(-3,0,1),(1,.66,.35),2400,5.5)
area('R2 face soft fill',(3,5,5),(-3,0,1),(1,.91,.78),300,7)
# Real 3-D narrow streaks, only during rush and burst; all geometry outside actor route.
m=bpy.data.materials.new('R2 short speed streak emission');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(.62,.79,1,1);e.inputs[1].default_value=1.7;out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(e.outputs[0],out.inputs['Surface'])
for i in range(14):
 y=rng.choice([-1,1])*rng.uniform(.9,2.8);z=rng.uniform(.18,2.3);length=rng.uniform(.35,1.05);off=rng.uniform(-1.8,1.5)
 cv=bpy.data.curves.new('R2 speed streak','CURVE');cv.dimensions='3D';cv.resolution_u=1;cv.bevel_depth=.004+rng.random()*.004;cv.bevel_resolution=0;sp=cv.splines.new('POLY');sp.points.add(1);sp.points[0].co=(-length*.5,0,0,1);sp.points[1].co=(length*.5,0,0,1);cv.materials.append(m);ob=O.new(f'R2 streak {i:02}',cv);s.collection.objects.link(ob)
 for f in range(588,678):
  s.frame_set(f);visible=(592<=f<=606) or (672<=f<=676);ob.hide_render=not visible;ob.keyframe_insert('hide_render',frame=f)
  ob.location=(root.location.x+off-(f-588)*.105,y,z);key(ob,f,('location',))
 for f in [487,587,678,729]:ob.hide_render=True;ob.keyframe_insert('hide_render',frame=f)
# Camera fit. Sample evaluated positions (no source frames in scene).
s.render.resolution_x=960;s.render.resolution_y=540;s.eevee.taa_render_samples=12
cams=[O['A low heroic'],O['B close start'],O['C low wide follow']]
for cam,lens in zip(cams,[45,38,26]):cam.data.lens=lens;cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36;cam.data.clip_end=120
boss_objs=[o for o in O if o.name.startswith('PLACEHOLDER ') and o.type=='MESH' and 'sword' not in o.name and 'handle' not in o.name]
def pts(o,step=22):
 em=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=em.data;arr=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',arr);arr=arr.reshape(-1,3)[::step].astype(float)
 m=np.array(em.matrix_world,dtype=float);return arr@m[:3,:3].T+m[:3,3]
def basis_cam(yaw,pitch,roll):
 fw=np.array([math.cos(yaw)*math.cos(pitch),math.sin(yaw)*math.cos(pitch),math.sin(pitch)])
 right=np.array([math.sin(yaw),-math.cos(yaw),0.]);up=np.cross(right,fw)
 rr=math.cos(roll)*right+math.sin(roll)*up;uu=-math.sin(roll)*right+math.cos(roll)*up
 return fw,rr,uu
def pos(p,center,h):
 az,dist,dyaw,dpitch=p
 loc=center+np.array([math.cos(az)*dist,math.sin(az)*dist,0.]);loc[2]=h
 delta=center-loc;yaw=math.atan2(delta[1],delta[0])+dyaw;pitch=math.atan2(delta[2],math.hypot(delta[0],delta[1]))+dpitch
 return loc,yaw,pitch
def project(ps,loc,yaw,pitch,roll,lens):
 fw,r,u=basis_cam(yaw,pitch,roll);v=ps-loc;z=np.maximum(v@fw,.04);return np.stack([.5+(v@r)/z*lens/36,.5-(v@u)/z*lens/36*16/9],axis=1),v@fw
def bb(ps,loc,yaw,pitch,roll,lens):
 uv,z=project(ps,loc,yaw,pitch,roll,lens);uv=uv[z>.05]
 if not len(uv):return (0,0,0,0,0,0)
 # 0.5% robust limits exclude one stray cloth pixel, and record raw vs visible bbox.
 lo=np.quantile(uv,.005,axis=0);hi=np.quantile(uv,.995,axis=0)
 a=np.clip(lo,0,1);b=np.clip(hi,0,1);return (max(0,b[1]-a[1]),(a[0]+b[0])/2,(a[1]+b[1])/2,hi[1]-lo[1],lo[1],hi[1])
def target(f,shot):
 rs=[r for r in T if r['shot']==shot];xs=[r['f'] for r in rs]
 def inter(k):return float(np.interp(f,xs,[r[k] for r in rs]))
 h,u,v=[inter(k) for k in ['target_h','target_u','target_v']]
 # avoid stop/go on every 6f noisy mask; 3 frame temporal smoothing inside shot.
 if shot in ['A','B']:
  h,u,v=[sum(float(np.interp(f+d,xs,[r[k] for r in rs])) for d in [-2,-1,0,1,2])/5 for k in ['target_h','target_u','target_v']]
 boss=None
 if shot=='C':
  boss=tuple(float(np.interp(f,xs,[r['target_boss'][i] for r in rs])) for i in range(3))
 return h,u,v,boss
records=[];prior=None;prior_shot=None
for f in range(487,730):
 s.frame_set(f);U();shot='A' if f<563 else 'B' if f<588 else 'C';cam=cams['ABC'.index(shot)];lens=cam.data.lens
 htar,utar,vtar,btar=target(f,shot);ps=pts(mesh,23);bps=np.concatenate([pts(o,12) for o in boss_objs]) if shot=='C' else None
 # center z for camera aiming; independent from root height (visible head/top remains stable).
 center=np.array([root.location.x,root.location.y,root.location.z+1.05],float)
 if shot=='A':
  near=1-smooth((f-529)/22);az0=curve(f,[(487,.45),(529,.34),(539,1.15),(548,2.45),(562,2.78)])
  rawh=max(htar,1.70*near+htar*(1-near));height=curve(f,[(487,.88),(529,.95),(540,.80),(562,.72)])
  roll=curve(f,[(487,-.025),(529,-.04),(562,0)])
 elif shot=='B':
  az0=curve(f,[(563,1.26),(575,1.47),(587,1.72)]);height=.46;rawh=max(htar,1.64);roll=curve(f,[(563,-.075),(577,-.11),(587,-.07)])
 else:
  az0=curve(f,[(588,-2.58),(600,-2.38),(607,-1.94),(625,-1.85),(665,-1.88),(685,-2.08),(729,-2.05)])
  height=curve(f,[(588,.42),(607,.55),(665,.59),(685,.43),(729,.62)]);rawh=htar+(0.16 if f>=601 else .02);roll=curve(f,[(588,-.045),(607,-.13),(665,-.09),(681,.08),(729,-.04)])
  if f>=607:roll+=.026*math.exp(-(f-607)/7)*math.sin((f-607)*2.3)
  if f>=666:roll+=.05*math.exp(-(f-666)/12)*math.sin((f-666)*1.8)
 # Fit using deterministic coordinate descent. Camera azimuth and height priors ensure shot semantics,
 # not arbitrary lens shifts. Orientation limited to 0.45 rad around prior (0.60 for C).
 d0=max(.85,min(9.0,1.65*lens/36*(16/9)/max(.18,rawh)))
 lim=.50 if shot=='C' else .39
 p0=np.array([az0,d0,0,0.],float)
 if prior is not None and prior_shot==shot:
  p0=.70*prior+.30*p0;p0[0]=np.clip(p0[0],az0-lim,az0+lim)
 def bounds_p(p):
  p=p.copy();p[0]=np.clip(p[0],az0-lim,az0+lim);p[1]=np.clip(p[1],.75,10);p[2:]=np.clip(p[2:],-.65,.65);return p
 def loss(p,ret=False):
  loc,yaw,pitch=pos(p,center,height);hb=bb(ps,loc,yaw,pitch,roll,lens)
  cost=3.2*(hb[0]-htar)**2+4.2*(hb[1]-utar)**2+2.6*(hb[2]-vtar)**2+1.35*(hb[3]-rawh)**2
  # in A/B close crop must keep head high and waist out of frame.
  if shot=='A' and f<533:cost+=.65*(hb[4]-.01)**2
  if shot=='B':cost+=.55*(hb[4]-(.10 if f<569 else .015))**2
  bbb=None;tipuv=None
  if shot=='C':
   bbb=bb(bps,loc,yaw,pitch,roll,lens);cost+=1.5*(bbb[0]-btar[0])**2+3.5*(bbb[1]-btar[1])**2+1.3*(bbb[2]-btar[2])**2
   if 604<=f<=665:
    ev=pm.evaluated_get(bpy.context.evaluated_depsgraph_get());pv=ev.matrix_world@ev.data.vertices[tipidx].co
    tu,tz=project(np.array([list(pv)]),loc,yaw,pitch,roll,lens);tipuv=tu[0].tolist()
    # source cyan blob is not true tip; use a loose right-of-center composition prior.
    cost+=.60*(tipuv[0]-.63)**2+.24*(tipuv[1]-.45)**2
  cost+=.035*(p[0]-az0)**2+.025*(p[2]**2+p[3]**2)
  if prior is not None and prior_shot==shot:
   cost+=.10*(p[0]-prior[0])**2+.025*(p[1]-prior[1])**2+.10*((p[2]-prior[2])**2+(p[3]-prior[3])**2)
  return (cost,hb,bbb,tipuv,loc,yaw,pitch) if ret else cost
 p0=bounds_p(p0);best=loss(p0)
 for step in [1,.55,.26,.12]:
  for _ in range(2):
   for k,d in enumerate([.16,.32,.10,.085]):
    for sign in (-1,1):
     q=p0.copy();q[k]+=sign*d*step;q=bounds_p(q);e=loss(q)
     if e<best:p0=q;best=e
 prior=p0.copy();prior_shot=shot
 _,hb,bbb,tipuv,loc,yaw,pitch=loss(p0,True)
 fw,r,u=basis_cam(yaw,pitch,roll);cam.location=V(loc);cam.rotation_mode='QUATERNION';cam.rotation_quaternion=Matrix((V(r),V(u),-V(fw))).transposed().to_quaternion();key(cam,f,('location','rotation_quaternion'))
 records.append({'f':f,'shot':shot,'target_huv':[htar,utar,vtar],'projected_huv':list(hb[:3]),'projected_raw_h':hb[3],'projected_top_bottom':list(hb[4:]),'boss_target':btar,'boss_projected':list(bbb[:3]) if bbb else None,'tip_uv':tipuv,'cam_location':list(loc),'yaw_deg':math.degrees(yaw),'pitch_deg':math.degrees(pitch),'roll_deg':math.degrees(roll),'lens_mm':lens,'azimuth_deg':math.degrees(p0[0]),'distance':p0[1]})
 if f%18==1 or f in [487,563,588,607,729]:print('CAM',f,'target',records[-1]['target_huv'],'actual',records[-1]['projected_huv'],'boss',records[-1]['boss_projected'],flush=True)
# Keep baked interpolation predictable (new actions only except inherited already linear). 
for ac in bpy.data.actions:
 for fc in ac.fcurves:
  for k in fc.keyframe_points:k.interpolation='CONSTANT' if 'hide_render' in fc.data_path else 'LINEAR'
# Independent integer-frame contact/feet/grip readback after baking.
rows=[]
for f in range(487,730):
 s.frame_set(f);U();v=pm.evaluated_get(bpy.context.evaluated_depsgraph_get());tip=v.matrix_world@v.data.vertices[tipidx].co
 axisW=(prop.matrix_world.to_3x3()@V((0,0,-1))).normalized();hand={};chain={};feet={}
 for k in 'LR':
  h=b['hand.'+k];palm=arm.matrix_world@(h.head+(h.tail-h.head)*.35);hand[k]=(palm-prop.matrix_world@V(source['weapon_socket_local'][k])).length;chain[k]=(wp(h)-arm.matrix_world@b['forearm.'+k].tail).length
  gap,c=sole(mesh,foot_ids[k]);feet[k]={'stance':newstance[(f,k)],'gap_m':gap,'xy':list(c.xy)}
 rows.append({'f':f,'camera':s.camera.name,'hero_root':list(root.location),'tip':list(tip),'blade_forward_dot':axisW.x,'hand_socket_m':hand,'wrist_chain_gap_m':chain,'left_grip_influence':lc.influence,'feet':feet})
(W/'witness/geometry.json').write_text(json.dumps({**{k:source[k] for k in ['tip_index','tip_local','blade_group','weapon_socket_local','foot_ids']},'rows':rows},indent=2))
(W/'witness/camera_projection.json').write_text(json.dumps(records,indent=2))
s.frame_set(607);s.render.filepath=str(W/'render/f_');bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_round2.blend'))
for f in [505,541,559,577,595,607]:
 s.frame_set(f);s.render.filepath=str(W/'canary'/f'f_{f:04}.png');bpy.ops.render.render(write_still=True)
print('CANARIES_DONE',flush=True)

