"""SEG3 round2: remove Lindverne-weapon crossings with Thanos (body and blade) found by the round-1 audit
(Lw_T 27 frames, Tw_Lw 6 frames). Lindverne's root and her weapon driver (which carries the prop and, through
the wrist Copy Transforms, her hands) are translated together, horizontally away from Thanos, by the smallest
offset that clears every BVH overlap; offsets are eased in/out over 5 frames so the move reads as recoil,
not a pop. Everything else untouched.
Blender -b ../SEG3-blocking.blend -P fix_cross.py -- OUT.blend"""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parents[1];SEG=O.parent;s=bpy.context.scene;ob=bpy.data.objects
out=sys.argv[sys.argv.index('--')+1]
R=json.loads((SEG/'build_receipt.json').read_text())
L,lr,lm,LP,lpm=[ob[n] for n in R['roles']['L']];DRV=ob['SEG3 L weapon driver']
T=ob['TITAN_ROOT'];TG=ob['TITAN_SWORD_GRIP']
Tbody=[o for o in T.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render]
Tw=[o for o in TG.children_recursive if o.type=='MESH' and not o.hide_render]
def up():bpy.context.view_layer.update()
def tree(objs):
    vs=[];ts=[];dg=bpy.context.evaluated_depsgraph_get()
    for o in objs:
        e=o.evaluated_get(dg);m=e.data;m.calc_loop_triangles();off=len(vs);mw=e.matrix_world
        vs.extend(mw@p.co for p in m.vertices);ts.extend(tuple(off+i for i in t.vertices) for t in m.loop_triangles)
    return BVHTree.FromPolygons(vs,ts,all_triangles=True)
def hits():
    a=tree([lpm]);return len(a.overlap(tree(Tbody))),len(a.overlap(tree(Tw)))
def lw_geom():
    dg=bpy.context.evaluated_depsgraph_get();e=lpm.evaluated_get(dg);m=e.data;m.calc_loop_triangles();mw=e.matrix_world
    return [mw@p.co for p in m.vertices],[tuple(t.vertices) for t in m.loop_triangles]
def fcs(o):return [fc for fc in o.animation_data.action.fcurves if fc.data_path=='location']
def shift(o,f,d):
    for fc in fcs(o):
        for k in fc.keyframe_points:
            if abs(k.co.x-f)<.5:
                k.co.y+=d[fc.array_index];k.handle_left.y+=d[fc.array_index];k.handle_right.y+=d[fc.array_index]
frames=range(1384,1584);allneed={};allapplied={}
def one_pass(frames):
    need={}
    for f in frames:
        s.frame_set(f);up();hb,hw=hits()
        if hb==0 and hw==0:continue
        u0=L.matrix_world.translation-T.matrix_world.translation;u0.z=0
        u0=u0.normalized() if u0.length>1e-3 else V((-1,0,0))
        dirs=[]
        for k in range(12):
            a=math.radians(30*k)
            for el in (0,25,-20):
                h=V((math.cos(a),math.sin(a),0));e=math.radians(el);dirs.append(h*math.cos(e)+V((0,0,math.sin(e))))
        dirs.sort(key=lambda d:-d.dot(u0))
        steps=[.01*i for i in range(1,11)]+[.1+.04*i for i in range(1,40)]
        vs,ts=lw_geom();TB=tree(Tbody);TW=tree(Tw)
        def ok(d):
            a=BVHTree.FromPolygons([v+d for v in vs],ts,all_triangles=True);return not a.overlap(TB) and not a.overlap(TW)
        done=None;u=u0
        for dd in dirs:   # rigid translation of the weapon == translation of root+driver (wrists follow the prop)
            lim=done if done else steps[-1]
            for dmag in steps:
                if dmag>=lim:break
                if dmag>0.3 and dd.dot(u0)<0.5:break
                if ok(dd*dmag):done=dmag;u=dd;break
        need[f]=(done or steps[-1],list(u));print('CROSS',f,(hb,hw),'clear at',done,flush=True)
    off={}
    pins=set(R['contacts'])
    for f in range(1384,1584):
        if f in pins and f in need:off[f]=V(need[f][1])*need[f][0]*1.05;continue
        tot=V((0,0,0))
        for g,(m,u) in need.items():
            dist=abs(f-g)
            if dist>5:continue
            w=1.0 if dist==0 else ease(dist/5);val=m*w*(1.1 if dist==0 else 1)
            c=V(u)*val
            if c.length>tot.length:tot=c
        if tot.length>0:off[f]=tot
    for f,d in off.items():shift(L,f,d);shift(DRV,f,d)
    return need,off
ease=lambda x:1-(x*x*(3-2*x))
todo=list(frames)
for it in range(7):
    need,off=one_pass(todo)
    allneed.update({str(f):v[0] for f,v in need.items()})
    for f,d in off.items():allapplied[str(f)]=round(allapplied.get(str(f),0)+d.length,4)
    if not need:break
    todo=sorted(set(g for f in need for g in range(f-6,f+7) if 1384<=g<1584))
s.frame_set(1384);up()
res={'crossing_frames_clear_dist_m':allneed,'applied_offsets_m':allapplied}
after=[]
for f in frames:
    s.frame_set(f);up();h=hits()
    if h!=(0,0):after.append((f,h))
res['remaining']=after;(O/'fix_cross.json').write_text(json.dumps(res,indent=1))
print('FIX_CROSS frames',len(allneed),'remaining',after,flush=True)
bpy.ops.wm.save_as_mainfile(filepath=out)
