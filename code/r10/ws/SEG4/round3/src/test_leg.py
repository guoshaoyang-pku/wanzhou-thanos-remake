import bpy,sys,os
sys.path.insert(0,os.path.dirname(__file__))
from chore import *
at(2244)
for yaw in [0,-90]:
  g=V((1.4,.6,0));qq=qz(yaw)
  T_stand(2244,g,yaw,ph=1.5,stride=.35,half=.42)
  for n in ['thigh_r','calf_r','foot_r','ball_r','thigh_l','calf_l','foot_l','ball_l']:
    b=tbone(n);print('LEG',yaw,n,[round(x,2) for x in head_w(ta,b)],[round(x,2) for x in tail_w(ta,b)])
  for c in tbone('calf_r').constraints:print('CON',c.type,getattr(c,'subtarget',''),getattr(c,'chain_count',''),getattr(c,'pole_subtarget',''),getattr(c,'use_tail',''))
  for c in tbone('foot_r').constraints:print('CONF',c.type,getattr(c,'subtarget',''))
  print('LOW',lowest('T'))
