"""SEG3 round2b (Lor QA on round2):
1) The brown 'beads/tubes' in C3 (f1584-1595, top-down) are the neutral env placeholder 'far ridge.*' (rows of
   spheres) seen from 38 m above; they and the broken columns/cross beams also block the C5 descent onto Thanos
   (f1841-1847). They are hidden for the camera in those frame ranges (keyed hide_render, restored after).
2) C5 f1836-1850: the overhead->face move is re-solved with a front-high intermediate on Thanos (f1844) so the
   camera arrives on his face without flying through set pieces; f1848+ (eye-bone framing) unchanged.
Blender -b ../round2/SEG3-r2.blend -P fix_r2b.py -- OUT.blend"""
import bpy,sys
from pathlib import Path
sys.argv=[a for a in sys.argv];out=sys.argv[sys.argv.index('--')+1]
sys.path.insert(0,str(Path(__file__).parent))
import cam_r2 as CR
s=bpy.context.scene
props=[o for o in s.objects if o.name.startswith(('far ridge','broken columns','broken cross beam'))]
def hide_range(o,a,b):
    for f,v in ((a-1,False),(a,True),(b,True),(b+1,False)):
        o.hide_render=v;o.keyframe_insert('hide_render',frame=f)
    for fc in o.animation_data.action.fcurves:
        if fc.data_path=='hide_render':
            for k in fc.keyframe_points:k.interpolation='CONSTANT'
for o in props:
    o.hide_render=False
    hide_range(o,1584,1595);hide_range(o,1837,1882)
print('HIDDEN',len(props),[o.name for o in props][:6])
sp=dict(cam='SEG3 C5',f0=1836,f1=1850,anchors=[
 dict(f=1836,keep=True),
 dict(f=1840,g='T',box=(.45,.23,.60,.60),fit='b',lens=36,dir=None),
 dict(f=1844,g='T',box=(.38,.12,.72,1.10),fit='h',lens=40,dir=('az',12)),
 dict(f=1848,keep=True),
 dict(f=1850,keep=True),
])
CR.run_shot('C5fix',sp,list(range(1836,1851)))
bpy.ops.wm.save_as_mainfile(filepath=out);print('R2B_DONE')
