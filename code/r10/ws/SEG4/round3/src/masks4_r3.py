"""Visible-silhouette occupancy of each anchor subject (Workbench flat white on black, other meshes hidden).
Blender -b SEG4-r3.blend -P masks4_r3.py -> round3/occupancy.json + round3/masks/*.png (copied from round2)"""
import bpy,json,math,numpy as np
from pathlib import Path
from mathutils import Vector as V
O=Path(__file__).resolve().parents[1];SEG=O.parent;s=bpy.context.scene;ob=bpy.data.objects
spec=json.loads((O/'occupancy_spec.json').read_text())
tr=ob['TITAN_RIG'];T=ob['TITAN_ROOT'];TG=ob['TITAN_SWORD_GRIP']
Tbody=[o for o in T.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and o.name!='TITAN.helmet']
Tsw=[o for o in TG.children_recursive if o.type=='MESH']
er=ob['艾尔妲_arm']
G={'T':Tbody+Tsw,'Tb':Tbody,'Tw':Tsw,'L':[ob['林德薇恩_mesh']],'E':[ob['艾尔妲_mesh']],'D':[ob['德蕾琪娜_mesh']],
   'ring':[o for o in s.objects if o.name.startswith('SEG4 violet wave')]}
W,H=480,270
s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100
sh=s.display.shading;sh.light='FLAT';sh.color_type='SINGLE';sh.single_color=(1,1,1);sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False
s.render.film_transparent=False;s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
if s.world:s.world.color=(0,0,0)
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='BW'
allr=[o for o in s.objects if o.type in ('MESH','CURVE','SURFACE','META','FONT','GPENCIL','VOLUME','POINTCLOUD','CURVES')]
orig={o.name:o.hide_render for o in allr}
muted=[]
def mute_others(keep):
  for fc in muted:fc.mute=False
  muted.clear()
  for o in allr:   # FX visibility is keyed; mute those curves on hidden objects so hiding sticks
    if o.name in keep:continue
    ad=o.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path=='hide_render':fc.mute=True;muted.append(fc)
md=O/'masks';md.mkdir(exist_ok=True);out={}
def tb(p):return tr.matrix_world@next(b for b in tr.pose.bones if b.name.startswith(p)).head
for k,d in spec.items():
    if k.startswith('_'):continue
    s.frame_set(d['f']);bpy.context.view_layer.update();cam=s.camera
    if d['g']=='Eeyes':
        from bpy_extras.object_utils import world_to_camera_view as w2c
        a=w2c(s,cam,er.matrix_world@er.pose.bones['左目'].head);b=w2c(s,cam,er.matrix_world@er.pose.bones['右目'].head)
        sep=abs(a.x-b.x);c=[(a.x+b.x)/2,1-(a.y+b.y)/2]
        err=abs(sep-d['src_sep'])/d['src_sep']
        print('OCC',k,d['f'],'sep',round(sep,3),'src',d['src_sep'],round(err,2),flush=True)
        out[k]=dict(f=d['f'],camera=cam.name,g='eyes',src_sep=d['src_sep'],cand_sep=sep,src_c=d['src_c'],cand_c=c,err_w=err,pass20=bool(err<=.2));continue
    keep=set(o.name for o in G[d['g']])
    for o in allr:o.hide_render=orig[o.name]
    mute_others(keep);s.frame_set(d['f'])
    for o in allr:
        if o.name not in keep:o.hide_render=True
    for o in G[d['g']]:   # characters' visibility is keyed per shot in SEG4: force subject visible
        o.hide_render=False
        ad=o.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                if fc.data_path=='hide_render':fc.mute=True;muted.append(fc)
    p=md/f'{k}_f{d["f"]}.png';s.render.filepath=str(p);bpy.ops.render.render(write_still=True)
    img=bpy.data.images.load(str(p));px=np.array(img.pixels[:]).reshape(H,W,img.channels)[::-1,:,0];bpy.data.images.remove(img)
    Y,X=np.where(px>.5)
    bb=[X.min()/W,Y.min()/H,(X.max()+1)/W,(Y.max()+1)/H] if len(X) else None
    src=d['src']
    if bb:
        ew=abs((bb[2]-bb[0])-(src[2]-src[0]))/(src[2]-src[0]);eh=abs((bb[3]-bb[1])-(src[3]-src[1]))/(src[3]-src[1])
        dc=[((bb[0]+bb[2])-(src[0]+src[2]))/2,((bb[1]+bb[3])-(src[1]+src[3]))/2]
    else:ew=eh=9;dc=[9,9]
    if d.get('w_only'):eh=None
    out[k]=dict(f=d['f'],camera=cam.name,g=d['g'],src=src,cand=bb,err_w=ew,err_h=eh,centre_shift=dc,pass20=bool((ew if eh is None else max(ew,eh))<=.2))
    print('OCC',k,d['f'],[round(x,3) for x in bb] if bb else None,round(ew,2),eh and round(eh,2),flush=True)
for o in allr:o.hide_render=orig[o.name]
cuts={1883:'SEG4_C00',1923:'SEG4_C01',1929:'SEG4_C02',1961:'SEG4_C03',2004:'SEG4_C04',2041:'SEG4_BLACK',2042:'SEG4_C05',2105:'SEG4_C06',2126:'SEG4_C07',2159:'SEG4_C08',2231:'SEG4_C09',2269:'SEG4_C10',2302:'SEG4_C11',2403:'SEG4_C12',2448:'SEG4_C13',2460:'SEG4_C14'}
mk=sorted((m.frame,m.camera.name) for m in s.timeline_markers if m.camera)
def active(f):return [c for fr,c in mk if fr<=f][-1]
exp=lambda f:[c for fr,c in sorted(cuts.items()) if fr<=f][-1]
bad=[f for f in range(1883,2492) if active(f)!=exp(f)]
(O/'occupancy.json').write_text(json.dumps({'anchors':out,'cut_mismatch_frames':bad,'markers':[m for m in mk if m[0]>=1883]},indent=1))
print('MASKS_DONE',sum(v['pass20'] for v in out.values()),'/',len(out),'cut mismatches',len(bad))
