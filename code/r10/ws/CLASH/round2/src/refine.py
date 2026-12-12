import bpy,math,json,random
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix
from mathutils.bvhtree import BVHTree
W=Path.cwd()
# Load shared definitions, not the first-pass actions.
p=(W/'src/round2.py').read_text();exec(p[:p.index('# cache inherited channels')])
lh=b['hand.L'];lc=next(c for c in lh.constraints if c.name=='R10 two handed grip L')
def shaft_body_pairs():
 ev=pm.evaluated_get(bpy.context.evaluated_depsgraph_get());ev.data.calc_loop_triangles()
 wv=[ev.matrix_world@v.co for v in ev.data.vertices];wt=[tuple(t.vertices) for t in ev.data.loop_triangles if ev.data.polygons[t.polygon_index].material_index==0]
 em=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());em.data.calc_loop_triangles();hv=[em.matrix_world@v.co for v in em.data.vertices];ht=[tuple(t.vertices) for t in em.data.loop_triangles]
 a=BVHTree.FromPolygons(wv,wt,all_triangles=True);h=BVHTree.FromPolygons(hv,ht,all_triangles=True)
 g=prop.matrix_world@V(source['weapon_socket_local']['R'])
 return sum(1 for i,j in a.overlap(h) if (sum((wv[k] for k in wt[i]),V())/3-g).length>.10)
# Small local tests: shift the prop outward; choose a reachable arm pose with elbow
# on the front/down side, rather than the shaft intersecting right sleeve.
def pose_right(f,dy,dx,pole,loc):
 driver.location=loc+V((dx,dy,0));U()
 arm_solve('R',grips['R'].matrix_world.translation.copy(),pole)
 return (wp(b['hand.R'])-arm.matrix_world@b['forearm.R'].tail).length
cache={}
for f in range(487,588):
 s.frame_set(f);U();cache[f]={'loc':driver.location.copy(),'q':driver.rotation_quaternion.copy(),'r':{k:b[k].matrix.copy() for k in ['upper_arm.R','forearm.R','upper_arm.L','forearm.L']}}
for f in [505,541,563,569,575,577,580,584]:
 s.frame_set(f);U();base=cache[f]['loc'];cand=[]
 # no collision search at end of B, where the locked C input is the hard boundary.
 w=1-smooth((f-579)/8) if f>=579 else 1
 for dy in (-.10,-.17,-.22,-.26):
  for pole in [( .9,-.20,-.6),(.5,.25,-.9),(.8,-.7,.15)]:
   s.frame_set(f-1);s.frame_set(f);U()
   e=pose_right(f,dy*w,.035*w,pole,base);c=shaft_body_pairs();cand.append((c,round(e*1000,3),dy,pole))
 print('SEARCH',f,sorted(cand)[:5],flush=True)
# Apply deterministic outward path. Preserve R10 driver and right/left arm curves at f587–588.
for f in range(487,587):
 s.frame_set(f);U();loc=cache[f]['loc'];w=1-smooth((f-579)/8) if f>=579 else 1
 # stable hand pose during shot A; wide sweep moves farther outward in B.
 dy=curve(f,[(487,-.185),(562,-.185),(563,-.215),(575,-.22),(578,-.215),(587,-.185)])*w
 dx=.035*w
 driver.location=loc+V((dx,dy,0));key(driver,f,('location',));U()
 arm_solve('R',grips['R'].matrix_world.translation.copy(),(.9,-.2,-.6))
 for k in ('upper_arm.R','forearm.R'):key(b[k],f,('location','rotation_quaternion'))
 # No partial influence. FK wrist moves continuously to the socket, then full rigid constraint
 # is switched on after the wrist is coincident. Partial COPY_TRANSFORMS caused the previous gap.
 lc.influence=0;lc.keyframe_insert('influence',frame=f);U()
 sw=smooth((f-579)/7)
 ls=wp(b['upper_arm.L']);free=ls+V((.07+.035*math.sin((f-487)*.14),.13,-.37 if f<563 else -.30))
 goal=free.lerp(grips['L'].matrix_world.translation.copy(),sw)
 lmax=b['upper_arm.L'].bone.length+b['forearm.L'].bone.length-.001
 if (goal-ls).length>lmax:goal=ls+(goal-ls).normalized()*lmax
 arm_solve('L',goal,(0,1,-.6))
 # rotation only, translation from connected FK chain.
 if f>=583:
  tgt=arm.matrix_world.inverted()@grips['L'].matrix_world
  q0=lh.matrix.to_quaternion();q1=tgt.to_quaternion();q=q0.slerp(q1,smooth((f-582)/4));m=q.to_matrix().to_4x4();m.translation=lh.matrix.translation;lh.matrix=m;U()
 else:aim(arm,lh,V((.20,.10,-1)).normalized())
 key(lh,f,('location','rotation_quaternion'))
 for k in ('upper_arm.L','forearm.L'):key(b[k],f,('location','rotation_quaternion'))
 # stronger wind on A; preserve C exact.
 if f<563:
  w=curve(f,[(487,.6),(499,1),(525,1),(540,.46),(562,.1)])
  for name in ['Ctr_B_Hair_D_01_1','Ctr_B_Hair_D_01_6']:
   pb=arm.pose.bones.get(name)
   if pb:
    arot(pb,(0,.12*w,0),pb.rotation_quaternion.copy());key(pb,f,('rotation_quaternion',))
 if f%12==7:print('ARM FIX',f,flush=True)
s.frame_set(587);lc.influence=1;lc.keyframe_insert('influence',frame=587)
s.frame_set(588);lc.influence=1;lc.keyframe_insert('influence',frame=588)
# Direct packed textures for small ally; original material UVs are retained.
am=O['德蕾琪娜_mesh']
for i,mat in enumerate(list(am.data.materials)):
 if not mat or not mat.use_nodes:continue
 tex=mat.node_tree.nodes.get('mmd_base_tex')
 if not tex or not tex.image:continue
 img=tex.image;copy=mat.copy();copy.name='R2 Dracaene direct '+mat.name;nt=copy.node_tree;nt.nodes.clear()
 n=nt.nodes.new('ShaderNodeTexImage');n.image=img;n.interpolation='Linear'
 p=nt.nodes.new('ShaderNodeBsdfPrincipled');p.inputs['Roughness'].default_value=.8;p.inputs['Specular IOR Level'].default_value=.18
 nt.links.new(n.outputs['Color'],p.inputs['Base Color']);nt.links.new(n.outputs['Color'],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=.22
 nt.links.new(n.outputs['Alpha'],p.inputs['Alpha'])
 out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(p.outputs[0],out.inputs['Surface'])
 am.data.materials[i]=copy
# Additional warm sky lobe for the side-on camera with the sun on its far side.
m=bpy.data.materials['R2 warm cloud sky'];nt=m.node_tree
norm=next(n for n in nt.nodes if n.type=='VECT_MATH' and n.operation=='NORMALIZE')
em=next(n for n in nt.nodes if n.type=='EMISSION')
orig=em.inputs[0].links[0].from_socket
dot=nt.nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=V((.10,.96,.25)).normalized();nt.links.new(norm.outputs[0],dot.inputs[0])
def mm(op,a,b):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for i,x in enumerate((a,b)):
  if isinstance(x,(int,float)):n.inputs[i].default_value=x
  else:nt.links.new(x,n.inputs[i])
 return n.outputs[0]
def mix(f,a,b):
 n=nt.nodes.new('ShaderNodeMixRGB');n.blend_type='MIX'
 for i,x in enumerate((f,a,b)):
  if isinstance(x,(tuple,list,float,int)):n.inputs[i].default_value=x
  else:nt.links.new(x,n.inputs[i])
 return n.outputs[0]
zone=mm('POWER',mm('MAXIMUM',dot.outputs['Value'],0),8)
gl=mm('POWER',mm('MAXIMUM',dot.outputs['Value'],0),110)
c=mix(zone,orig,(1.8,1.12,.55,1));c=mix(gl,c,(10,5.8,2.15,1));nt.links.new(c,em.inputs[0])
d=bpy.data.lights.new('R2 north sun edge','AREA');d.energy=1550;d.color=(1,.72,.40);d.shape='DISK';d.size=4.0;o=O.new('R2 north sun edge',d);s.collection.objects.link(o);o.location=(-4,9,6);o.rotation_euler=(V((-4,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
# Refit A and B only, keeping C camera fit and all combat geometry.
p=(W/'src/round2.py').read_text();camcode=p[p.index('# Camera fit.'):p.index('# Independent integer-frame')]
camcode=camcode.replace("records=[];prior=None;prior_shot=None","previous=json.loads((W/'witness/camera_projection.json').read_text());records=[];prior=None;prior_shot=None")
camcode=camcode.replace("for f in range(487,730):","for f in range(487,588):")
camcode=camcode.replace("[(487,.45),(529,.34),(539,1.15),(548,2.45),(562,2.78)]","[(487,.45),(527,.34),(534,1.35),(541,2.58),(550,2.78),(562,2.78)]")
camcode=camcode.replace("[(563,1.26),(575,1.47),(587,1.72)]","[(563,-1.28),(575,-1.47),(587,-1.72)]")
# For B choose orientation/crop that retains the visibly held shaft (not necessarily its distant tip).
camcode=camcode.replace("if shot=='B':cost+=.55*(hb[4]-(.10 if f<569 else .015))**2", """if shot=='B':
   cost+=.55*(hb[4]-(.10 if f<569 else .015))**2
   gu,gz=project(np.array([list(grips['R'].matrix_world.translation)]),loc,yaw,pitch,roll,lens);gu=gu[0]
   cost+=.35*(max(0,.10-gu[0],gu[0]-.9)**2+max(0,.10-gu[1],gu[1]-.90)**2)""")
exec(camcode)
records+=previous[101:];assert len(records)==243
(W/'witness/camera_projection.json').write_text(json.dumps(records,indent=2))
# readback all actual native body and prop; old feet support schedule unchanged from R2.
old=json.loads((W/'witness/geometry.json').read_text())
for x in old['rows']:
 f=x['f'];s.frame_set(f);U()
 ev=pm.evaluated_get(bpy.context.evaluated_depsgraph_get());x['tip']=list(ev.matrix_world@ev.data.vertices[tipidx].co)
 x['left_grip_influence']=lc.influence;x['blade_forward_dot']=(prop.matrix_world.to_3x3()@V((0,0,-1))).normalized().x
 for k in 'LR':
  h=b['hand.'+k];palm=arm.matrix_world@(h.head+(h.tail-h.head)*.35);x['hand_socket_m'][k]=(palm-prop.matrix_world@V(source['weapon_socket_local'][k])).length
  x['wrist_chain_gap_m'][k]=(wp(h)-arm.matrix_world@b['forearm.'+k].tail).length
(W/'witness/geometry.json').write_text(json.dumps(old,indent=2))
s.frame_set(607);bpy.context.preferences.filepaths.save_version=0;s.render.filepath=str(W/'render/f_');bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_round2_release.blend'))
for f in [505,541,559,563,577,585]:
 s.frame_set(f);s.render.filepath=str(W/'canary'/f'release_f{f:04}.png');bpy.ops.render.render(write_still=True)

