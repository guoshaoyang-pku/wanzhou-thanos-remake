import bpy,sys,math
sys.path.insert(0,__import__('os').path.dirname(__file__))
from r3lib import *
at(2244)
q=qz(0);loc=V((0,0,0))
T.location=loc;T.rotation_quaternion=q;U();t_reset()
def loc_(v):return q.inverted()@(V(v)-loc)
for n in ['CTRL_Foot_IK.L','CTRL_Foot_IK.R','CTRL_Knee_Pole.L']:
  p=ta.pose.bones[n];print('REST',n,[round(x,3) for x in loc_(head_w(ta,p))])
for n in ['foot_l','foot_r','ball_l','pelvis','spine_03','head','upperarm_r','hand_r','upperarm_l','thigh_l','calf_l']:print('REST',n,[round(x,3) for x in loc_(tpt(n))])
g=G('T','body');print('REST lowest',g[0][:,2].min(),'bbox',g[2].round(2),g[3].round(2))
# straight-leg standing: feet at rest
for crouch in [0,.15,.3]:
  fl=head_w(ta,ta.pose.bones['CTRL_Foot_IK.L']).copy();fr=head_w(ta,ta.pose.bones['CTRL_Foot_IK.R']).copy()
  tpose(V((0,0,-crouch)),q,feet={'L':fl,'R':fr})
  g=G('T','body');print('CROUCH',crouch,'lowest',round(float(g[0][:,2].min()),3),'footl',[round(x,3) for x in tpt('foot_l')],'ik',[round(x,3) for x in head_w(ta,ta.pose.bones['CTRL_Foot_IK.L'])])
  T.location=V((0,0,0));U();t_reset()
print('Tparent chain',[ (o.name,[round(x,3) for x in o.matrix_world.to_euler()]) for o in [ta,ta.parent,T]])
