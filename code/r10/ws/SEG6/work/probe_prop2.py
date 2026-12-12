import bpy,numpy as np
o=[o for o in bpy.data.objects if o.type=='MESH'][0]
P=np.array([o.matrix_world@v.co for v in o.data.vertices])
print('N',len(P))
for ax in (0,2):
    lo,hi=P[:,ax].min(),P[:,ax].max()
    for b in np.linspace(lo,hi,15):
        m=(P[:,ax]>=b)&(P[:,ax]<b+(hi-lo)/14)
        if m.sum(): q=P[m]; print('AX',ax,round(b,2),m.sum(),'x',q[:,0].min().round(2),q[:,0].max().round(2),'y',q[:,1].min().round(2),q[:,1].max().round(2),'z',q[:,2].min().round(2),q[:,2].max().round(2))
