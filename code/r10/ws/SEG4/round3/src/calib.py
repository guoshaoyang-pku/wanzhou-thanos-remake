import bpy,sys,math
sys.path.insert(0,__import__('os').path.dirname(__file__))
from r3lib import *
at(2244)
q=qz(-90);loc=V((1.7,.65,0))
fw,lf,up=t_axes(q)
for z in [0.0]:
  tpose(loc,q,feet={'L':loc+lf*.43+fw*.1+V((0,0,.2)),'R':loc-lf*.43-fw*.1+V((0,0,.2))},sword=dict(center=loc+fw*.9-lf*.7+up*2.2,axis=up),off=loc+fw*.6+lf*.6+up*1.6)
  g=G('T','body');print('CALIB lowest',g[0][:,2].min(),'ankleL',head_w(ta,ta.pose.bones['CTRL_Foot_IK.L']),'footbone',tpt('foot_l'),'pelvis',tpt('pelvis'),'head',tpt('head'),'hand',thand(),'selfhits',self_hits('T'))
# hero calib
for tag in 'LD':
  r,ar,m,p,w=H[tag];r.hide_render=False
  for o in (m,w,p):o.hide_render=False
  qq=qz(90);l=V((-1,0,0));f,lf2,up2=qq@V((0,-1,0)),qq@V((1,0,0)),qq@V((0,0,1))
  hero(tag,l,qq,feet={'左':l+lf2*.12+V((0,0,.1)),'右':l-lf2*.12+V((0,0,.1))})
  g=G(tag,'body');print('CALIB',tag,'lowest',g[0][:,2].min(),'ankle',hpt(tag,'左足ＩＫ'),'head',hpt(tag,'頭'),'shoulderR',hpt(tag,'右腕'),'wrist',hpt(tag,'右手首'))
