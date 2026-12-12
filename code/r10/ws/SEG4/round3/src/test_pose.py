import bpy,sys,os
sys.path.insert(0,os.path.dirname(__file__))
from chore import *
at(2244)
for o in [ta,T]:pass
g=V((1.4,.6,0));yaw=-90;qq=qz(yaw);fw,lf,up=t_axes(qq)
pel=g+V((0,0,1.5))
q=T_stand(2244,g,yaw,ph=1.5,lean=10,stride=.35,half=.42,sword=dict(center=pel+fw*.9-lf*.45+up*.9,axis=(fw*.8-up*.6+lf*.3),flat=lf),off=pel+fw*.5+lf*.6+up*.2)
g2=G('T','body');import numpy as np
i=np.argsort(g2[0][:,2])[:3];print('LOWPTS0',g2[0][i])
tkey(2244)
print('T pel',tpt('pelvis'),'lowest',lowest('T'),'self',self_hits('T'),'footL',tpt('foot_l'),'footR',tpt('foot_r'))
dbg_still(os.path.abspath('tmp/t_side.png'),(1.0,-6,1.6),(1.0,.6,1.5),35)
dbg_still(os.path.abspath('tmp/t_front.png'),(-4,.6,1.6),(1.0,.6,1.5),35)
g2=G('T','body');import numpy as np
i=np.argsort(g2[0][:,2])[:5];print('LOWPTS',g2[0][i])
for o in TBODY:
  gg=geom_force([o]);print('PART',o.name,gg[0][:,2].min())
