"""SEG4 round3 (copied from round2 cam4_r2.py; new specs for re-animated shots + pair search): re-frame shots to source occupancy (cameras only; action, cuts and FX untouched).
Blender -b ../SEG4-r3.blend -P cam4_r2.py -- [--test f1,f2] [--only C00,..] [--out path]
Same solver as SEG3 round2 (framelib.py): per anchor a subject group is fitted to a source box with the
camera direction taken from round 1 (dir=None), an elevation override ('az',el), an explicit (az,el),
or a search; 'hold' anchors give a static camera, 'posfrom' pans from a fixed position."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M
sys.path.insert(0,str(Path(__file__).parent));import framelib as FL
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;ob=bpy.data.objects
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
test=[int(x) for x in argv[argv.index('--test')+1].split(',')] if '--test' in argv else None
only=argv[argv.index('--only')+1].split(',') if '--only' in argv else None
tr=ob['TITAN_RIG'];T=ob['TITAN_ROOT'];TG=ob['TITAN_SWORD_GRIP']
Tbody=[o for o in T.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and o.name!='TITAN.helmet']
Tsw=[o for o in TG.children_recursive if o.type=='MESH']
lr=ob['林德薇恩_arm'];lm=ob['林德薇恩_mesh'];lpm=ob['武器_mesh.002']
er=ob['艾尔妲_arm'];em=ob['艾尔妲_mesh'];epm=ob['武器_mesh.001']
dr=ob['德蕾琪娜_arm'];dm=ob['德蕾琪娜_mesh'];dsm=ob['武器_mesh']
WAVES=[o for o in s.objects if o.name.startswith('SEG4 violet wave')]
def tb(p):return tr.matrix_world@next(b for b in tr.pose.bones if b.name.startswith(p)).head
def pb(r,n):return r.matrix_world@r.pose.bones[n].head
def up():bpy.context.view_layer.update()
def face(r):
    a=pb(r,'左目');b=pb(r,'右目');h=pb(r,'頭');n=pb(r,'首');m=(a+b)/2;dn=(n-h).normalized()
    return np.array([list(a),list(b),list(m+dn*(a-b).length*1.05)])
def P_of(g):
    if g=='T':return FL.mesh_pts(Tbody+Tsw)
    if g=='Tb':return FL.mesh_pts(Tbody)
    if g=='Tw':return FL.mesh_pts(Tsw,3)
    if g=='Thead':return FL.mesh_pts([ob['TITAN.face']],2)
    if g=='Teyes':return np.array([list(tb('R_eye_89_')),list(tb('L_eye_92_'))])
    if g=='L':return FL.mesh_pts([lm])
    if g=='Lw':return FL.mesh_pts([lpm],2)
    if g=='LLw':return np.concatenate([FL.mesh_pts([lm]),FL.mesh_pts([lpm],2)])
    if g=='E':return FL.mesh_pts([em])
    if g=='Eface':return face(er)
    if g=='Dface':return face(dr)
    if g=='D':return FL.mesh_pts([dm])
    if g=='Ds':return FL.mesh_pts([dsm],3)
    if g=='DDs':return np.concatenate([FL.mesh_pts([dm]),FL.mesh_pts([dsm],3)])
    if g=='TD':return np.concatenate([FL.mesh_pts(Tbody+Tsw),FL.mesh_pts([dm]),FL.mesh_pts([dsm],3)])
    if g=='TL':return np.concatenate([FL.mesh_pts(Tbody+Tsw),FL.mesh_pts([lm])])
    if g=='ring':return FL.mesh_pts(WAVES,1)
    raise KeyError(g)
def cam_dir(f,ctr):
    c=s.camera.matrix_world.translation;return (c-V(ctr)).normalized()
SPEC={}
SPEC['C02']=dict(cam='SEG4_C02',f0=1929,f1=1960,anchors=[   # slow ~1px/frame pan, profile body with raised blade
 dict(f=1932,g='Tb',box=(.60,.40,.72,.90),fit='h',lens=35,dir=('az',2),hold=True),
 dict(f=1958,g='Tb',box=(.67,.40,.79,.90),fit='h',lens=35,hold=True,posfrom=1932),
])
SPEC['C04']=dict(cam='SEG4_C04',f0=2004,f1=2040,anchors=[   # behind Thanos, ring beyond him
 dict(f=2010,pf=2022,g='Tb',box=(.40,.42,.62,1.0),fit='h',lens=32,hold=True,dir=('az',4),pair=dict(g2='ring',box2=(.25,.0,.75,.70),az=50,el=(-5,26))),
 dict(f=2034,pf=2034,g='Tb',box=(.29,.42,.51,1.0),fit='h',lens=32,hold=True,posfrom=2010),   # ~1 px/frame pan (source 11.7 %/s)
])
SPEC['C08']=dict(cam='SEG4_C08',f0=2159,f1=2230,anchors=[
 dict(f=2165,g='L',box=(.48,.35,.70,.85),fit='b',lens=34,dir=None,hold=True),
 dict(f=2192,g='L',box=(.45,.0,.60,.35),fit='h',lens=34,dir=None,hold=True,posfrom=2165),
 dict(f=2210,g='L',box=(.40,.0,.80,1.05),fit='h',lens=34,dir=None,hold=True),
])
SPEC['C09']=dict(cam='SEG4_C09',f0=2231,f1=2268,anchors=[
 dict(f=2236,g='L',box=(.20,.10,.50,1.10),fit='b',lens=42,dir=None,pair=dict(g2='Tb',box2=(.50,.0,.95,1.0),az=40,el=(-5,16))),
 dict(f=2252,g='L',box=(.20,.40,.40,1.05),fit='h',lens=42,dirfrom=2236),
 dict(f=2264,g='L',box=(.30,.30,.55,1.05),fit='h',lens=42,dirfrom=2236),
])
SPEC['C10']=dict(cam='SEG4_C10',f0=2269,f1=2301,anchors=[   # face close behind the shield, steady pull to full body, slow pan
 dict(f=2270,g='Dface',box=(.40,.30,.53,.50),fit='b',lens=40,dir=(13,2)),   # explicit azimuths (13 face, 22 body; tried 37/97 and 13/45, worse), so re-runs are idempotent
 dict(f=2274,g='Dface',box=(.38,.29,.51,.49),fit='b',lens=40,dir=(13,2)),
 dict(f=2287,g='D',box=(.30,.0,.52,.92),fit='h',lens=40,dir=(22,3),hold=True),
 dict(f=2301,pf=2301,g='D',box=(.40,.0,.62,.92),fit='h',lens=40,hold=True,posfrom=2287),
])
SPEC['C11']=dict(cam='SEG4_C11',f0=2302,f1=2402,anchors=[   # ground-level side view of the shield charge into Thanos
 dict(f=2306,g='D',box=(.25,.05,.45,.85),fit='h',lens=32,dir=(-5,4)),   # behind-left of her run (charge axis (1,.85))
 dict(f=2320,g='D',box=(.25,.05,.45,.85),fit='h',lens=32,dir=(-5,4)),
 dict(f=2330,pf=2345,g='Tb',box=(.45,.10,.85,.90),fit='h',lens=24,hold=True,dir=(40,2)),   # perpendicular to the charge axis (search tmp/c11search.py)
 dict(f=2380,pf=2380,g='Tb',box=(.34,.10,.74,.90),fit='h',lens=24,hold=True,posfrom=2330),
 dict(f=2394,pf=2394,g='Tb',box=(.28,.10,.68,.90),fit='h',lens=24,hold=True,posfrom=2330),
])
SPEC['C12']=dict(cam='SEG4_C12',f0=2403,f1=2447,anchors=[   # follow the tumble right and down
 dict(f=2405,g='Tb',box=(.33,.22,.52,.48),fit='h',lens=37,dir=('az',8)),
 dict(f=2419,g='Tb',box=(.42,.33,.66,.62),fit='h',lens=37,dirfrom=2405),
 dict(f=2425,g='Tb',box=(.35,.45,.75,.80),fit='b',lens=37,dirfrom=2405),
 dict(f=2443,g='Tb',box=(.30,.55,.85,.80),fit='w',lens=37,dirfrom=2405),
])
SPEC['C13']=dict(cam='SEG4_C13',f0=2448,f1=2459,anchors=[   # static head/shoulder close-up
 dict(f=2453,g='Thead',box=(.42,.18,.80,.80),fit='h',lens=48,dir=('az',2),hold=True),
])
SPEC['C14']=dict(cam='SEG4_C14',f0=2460,f1=2491,anchors=[   # static: Lindverne left, prone Thanos right foreground
 dict(f=2465,g='L',box=(.10,.0,.50,1.0),fit='h',lens=42,dir=None,hold=True,pair=dict(g2='Tb',box2=(.50,.55,1.0,.85),az=70,el=(-3,15))),
])
def run_shot(name,sp,frames):
    cam=ob[sp['cam']];s.camera=cam
    # resolve directions from existing camera once per anchor (before clearing keys)
    for a in sp['anchors']:
        if a.get('keep'):a['_d']=None;continue
        s.frame_set(a.get('pf',a['f']));P=P_of(a['g']);ctr=(P.min(0)+P.max(0))/2
        if a.get('lens') is None:a['lens']=cam.data.lens
        a.setdefault('roll',0)
        if a.get('dirfrom'):continue
        if a.get('dir_normal'):
            g1,g2=a['dir_normal'];p1=P_of(g1);c1=p1.mean(0);n=np.linalg.svd(p1-c1,full_matrices=False)[2][2]
            p2=P_of(g2);c2=(p2.min(0)+p2.max(0))/2
            if np.dot(c2-c1,n)<0:n=-n
            a['_d']=list(V(n.tolist()).normalized());continue
        if a.get('dir_line') or a.get('dir_perp'):
            g1,g2,el,sgn=a.get('dir_line') or a.get('dir_perp');p1=P_of(g1);p2=P_of(g2)
            c1=V(((p1.min(0)+p1.max(0))/2).tolist());c2=V(((p2.min(0)+p2.max(0))/2).tolist());h=c2-c1;h.z=0;h.normalize()
            if a.get('dir_perp'):h=V((-h.y,h.x,0))*sgn
            e=math.radians(el);a['_d']=list((h*math.cos(e)+V((0,0,math.sin(e)))).normalized());continue
        if a.get('dir') is None:a['_d']=list(cam_dir(a['f'],ctr))  # existing camera at the pose frame
        elif a['dir'][0]=='azo':
            d=cam_dir(a['f'],ctr);az=math.degrees(math.atan2(d.x,-d.y))+a['dir'][1];a['_d']=list(FL.dirvec(az,a['dir'][2]))
        elif a['dir'][0]=='az':  # keep existing azimuth, set elevation
            d=cam_dir(a['f'],ctr);az=math.degrees(math.atan2(d.x,-d.y));a['_d']=list(FL.dirvec(az,a['dir'][1]))
        else:a['_d']=list(FL.dirvec(*a['dir']))
        if a.get('lens') is None:a['lens']=cam.data.lens
        a.setdefault('roll',0)
    old={}
    for f in frames:
        s.frame_set(f);old[f]=(cam.location.copy(),cam.rotation_quaternion.copy(),cam.data.lens)
    FL.clear_cam_keys(cam,sp['f0'],sp['f1'])
    A=sp['anchors'];res={}
    for x in sorted(A,key=lambda y:('posfrom' in y,'dirfrom' in y)):
        if x.get('dirfrom'):x['_d']=next(y for y in A if y['f']==x['dirfrom'])['_d']
        if x.get('search'):   # brute-force a camera direction that frames g while keeping 'avoid' groups out
            s.frame_set(x['f']);up();P=P_of(x['g']);best=None
            av=np.concatenate([P_of(g) for g in x['search']['avoid']])
            for az in range(0,360,15):
                for el in x['search'].get('els',range(-70,31,10)):
                    d=FL.dirvec(az,el);C,q,bb=FL.solve(P,x['box'],d,x['lens'],x['roll'],x.get('fit','h'))
                    if bb is None or C.z<.15:continue
                    u,v=FL.project(av,C,q,x['lens']);inside=float(np.mean((u>-.02)&(u<1.02)&(v>-.02)&(v<1.02))) if len(u) else 0
                    near=float(np.min(np.linalg.norm(av-np.array(C),axis=1)))
                    err=abs(bb[0]-x['box'][0])+abs(bb[2]-x['box'][2])+abs(bb[1]-x['box'][1])+abs(bb[3]-x['box'][3])
                    sc=inside*3+err+(2 if near<.35 else 0)+abs(el-x['search'].get('el_pref',el))/200
                    if best is None or sc<best[0]:best=(sc,az,el,inside,err,near)
            print('SEARCH',name,x['f'],best);x['_d']=list(FL.dirvec(best[1],best[2]))
        if x.get('azsearch'):
            s.frame_set(x.get('pf',x['f']));up();P=P_of(x['g']);P2=P_of(x['azsearch']['g2']);d0=V(x['_d'])
            az0_=math.degrees(math.atan2(d0.x,-d0.y));el0_=math.degrees(math.asin(d0.z));best=None
            R_=x['azsearch'].get('rng',90)
            for daz in range(-R_,R_+1,3):
                C,q,bb=FL.solve(P,x['box'],FL.dirvec(az0_+daz,el0_),x['lens'],x['roll'],x.get('fit','h'))
                b2=FL.bbox(P2,C,q,x['lens'])
                if b2 is None:continue
                e=abs((b2[0]+b2[2])/2-x['azsearch']['u2'])+abs((b2[1]+b2[3])/2-x['azsearch'].get('v2',(b2[1]+b2[3])/2))
                if best is None or e<best[0]:best=(e,daz,[round(v,3) for v in b2])
            print('AZSEARCH',name,x['f'],best);x['_d']=list(FL.dirvec(az0_+best[1],el0_))
        if x.get('fitsearch'):   # rotate the view around the subject so both width and height can match
            s.frame_set(x.get('pf',x['f']));up();P=P_of(x['g']);d0=V(x['_d']);best=None
            az0=math.degrees(math.atan2(d0.x,-d0.y));el0=math.degrees(math.asin(max(-1,min(1,d0.z))))
            fs=x['fitsearch'];bx=x['box'];AV=np.concatenate([P_of(g) for g in fs['avoid']]) if fs.get('avoid') else None;tw=bx[2]-bx[0];th=bx[3]-bx[1]
            for daz in range(-fs.get('az',60),fs.get('az',60)+1,5):
                for del_ in range(-fs.get('el',10),fs.get('el',10)+1,5):
                    d=FL.dirvec(az0+daz,el0+del_);C,q,bb=FL.solve(P,bx,d,x['lens'],x['roll'],'b')
                    if bb is None or C.z<.2:continue
                    e=max(abs((bb[2]-bb[0])-tw)/tw,abs((bb[3]-bb[1])-th)/th)+abs(daz)/2000
                    if fs.get('avoid'):
                        u,v=FL.project(AV,C,q,x['lens']);e+=2*float(np.mean((u>0)&(u<1)&(v>0)&(v<1))) if len(u) else 0
                    if best is None or e<best[0]:best=(e,daz,del_)
            print('FITSEARCH',name,x['f'],best);x['_d']=list(FL.dirvec(az0+best[1],el0+best[2]));x['fit']='b'
        if x.get('pair'):   # search camera direction so that subject g fits box AND g2 fits box2
            s.frame_set(x.get('pf',x['f']));up();P=P_of(x['g']);pr=x['pair'];P2=P_of(pr['g2']);d0=V(x['_d'])
            az0=math.degrees(math.atan2(d0.x,-d0.y));el0=math.degrees(math.asin(max(-1,min(1,d0.z))));best=None;b2t=pr['box2']
            for daz in range(-pr['az'],pr['az']+1,4):
                for el in range(pr['el'][0],pr['el'][1]+1,3):
                    C,q,bb=FL.solve(P,x['box'],FL.dirvec(az0+daz,el),x['lens'],x['roll'],x.get('fit','h'))
                    if bb is None or C.z<.2:continue
                    b2=FL.clip_bbox(FL.bbox(P2,C,q,x['lens']))
                    if b2 is None:continue
                    e=sum(abs(b2[i]-b2t[i]) for i in range(4))+sum(abs(bb[i]-x['box'][i]) for i in range(4))*.5
                    if best is None or e<best[0]:best=(e,daz,el,[round(v,3) for v in b2])
            print('PAIR',name,x['f'],best,flush=True);x['_d']=list(FL.dirvec(az0+best[1],best[2]))
        if x.get('hold'):
            s.frame_set(x.get('pf',x['f']));up();P=P_of(x['g'])
            if 'posfrom' in x:   # pan only, from the position solved at an earlier anchor
                src=next(y for y in A if y['f']==x['posfrom']);C,q,bb=FL.aim(P,src['_sol'][0],x['box'],x['lens'],x['roll'])
            else:C,q,bb=FL.solve(P,x['box'],x['_d'],x['lens'],x['roll'],x.get('fit','h'))
            x['_sol']=(C,q,x['lens'])
            print('HOLD',name,x['f'],[round(v,2) for v in C],bb and [round(v,3) for v in bb])
    for f in frames:
        s.frame_set(f);up()
        k=max([i for i,a in enumerate(A) if a['f']<=f] or [0]);a=A[k];b=A[min(k+1,len(A)-1)]
        t=0 if b is a or b['f']==a['f'] else FL.smooth((f-a['f'])/(b['f']-a['f']))
        sols=[]
        for x in (a,b):
            if x.get('keep'):sols.append(old[f]);continue
            if x.get('hold'):sols.append(x['_sol']);continue
            P=P_of(x['g']);C,q,bb=FL.solve(P,x['box'],x['_d'],x['lens'],x['roll'],x.get('fit','h'))
            sols.append((C,q,x['lens']))
        C=sols[0][0].lerp(sols[1][0],t);q=sols[0][1].slerp(sols[1][1],t);lens=sols[0][2]*(1-t)+sols[1][2]*t
        if C.z<.25:C=V((C.x,C.y,.25))
        FL.keycam(cam,f,C,q,lens);res[f]=(list(C),lens)
    return res

if __name__=='__main__':
    for n in (only or list(SPEC)):
        sp=SPEC[n];r=run_shot(n,sp,list(range(sp['f0'],sp['f1']+1)));print('SHOT',n,len(r))
    if test:
        s.render.resolution_x=480;s.render.resolution_y=270;s.eevee.taa_render_samples=4
        td=O/'tmp/test';td.mkdir(parents=True,exist_ok=True)
        for f in test:
            s.frame_set(f);s.render.filepath=str(td/f'f{f:04d}.png');bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index('--out')+1] if '--out' in argv else str(O/'SEG4-r3-cam.blend'))
    print('CAM4_DONE')
