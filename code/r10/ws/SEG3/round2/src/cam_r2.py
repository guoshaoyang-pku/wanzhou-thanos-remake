"""SEG3 round2: re-frame every shot to source occupancy (camera only + D/shield staging at the C0 cut).
Blender -b ../SEG3-blocking.blend -P cam_r2.py -- [--test f1,f2,..] [--out path]
Input blend is read-only; output written to round2/."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M
sys.path.insert(0,str(Path(__file__).parent));import framelib as FL
from importlib import reload;reload(FL)
O=Path(__file__).resolve().parents[1];SEG=O.parent;s=bpy.context.scene;ob=bpy.data.objects
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
test=[int(x) for x in argv[argv.index('--test')+1].split(',')] if '--test' in argv else None
only=argv[argv.index('--only')+1].split(',') if '--only' in argv else None
R=json.loads((SEG/'build_receipt.json').read_text())
L,lr,lm,LP,lpm=[ob[n] for n in R['roles']['L']];E,er,em,EP,epm=[ob[n] for n in R['roles']['E']]
tr=ob['TITAN_RIG'];T=ob['TITAN_ROOT'];TG=ob['TITAN_SWORD_GRIP']
Tbody=[o for o in T.children_recursive if o.type=='MESH' and not o.hide_render]
Tsw=[o for o in TG.children_recursive if o.type=='MESH']
D=ob['SB_DRACAENE'];DS=ob['SB_DRACAENE_PROP'];dm=ob['德蕾琪娜_mesh'];dsm=ob['武器_mesh']
MAG=[ob['SEG3 giant star spear'],ob['SEG3 star spear energy fins']]
def tb(p):return tr.matrix_world@next(b for b in tr.pose.bones if b.name.startswith(p)).head
def eb(n):return er.matrix_world@er.pose.bones[n].head
def up():bpy.context.view_layer.update()
def P_of(g):
    if g=='T':return FL.mesh_pts(Tbody+Tsw)
    if g=='Tb':return FL.mesh_pts(Tbody)
    if g=='Tw':return FL.mesh_pts(Tsw,3)
    if g=='L':return FL.mesh_pts([lm])
    if g=='Lw':return FL.mesh_pts([lpm],2)
    if g=='E':return FL.mesh_pts([em])
    if g=='Ew':return FL.mesh_pts([epm],2)
    if g=='Ehand':
        w=er.matrix_world@er.pose.bones['右手首'].head;Pw=FL.mesh_pts([epm],1)
        return np.concatenate([Pw[np.linalg.norm(Pw-np.array(w),axis=1)<0.5],[list(w)]])
    if g=='Efar':
        w=er.matrix_world@er.pose.bones['右手首'].head;Pb=FL.mesh_pts([em],5)
        return Pb[np.linalg.norm(Pb-np.array(w),axis=1)>0.35]
    if g=='Eeyes':return np.array([list(eb('左目')),list(eb('右目'))])
    if g=='Eface':  # eyes + mouth estimate (below eyes along head axis)
        a=eb('左目');b=eb('右目');h=eb('頭');n=eb('首');m=(a+b)/2;dn=(n-h).normalized()
        return np.array([list(a),list(b),list(m+dn*(a-b).length*1.05)])
    if g=='Teyes':return np.array([list(tb('R_eye_89_')),list(tb('L_eye_92_'))])
    if g=='Thead':
        dg=bpy.context.evaluated_depsgraph_get();return FL.mesh_pts([ob['TITAN.face']],2)
    if g=='W2':return np.concatenate([FL.mesh_pts([lpm],2),FL.mesh_pts(Tsw,3)])
    if g=='EE':return np.concatenate([FL.mesh_pts([em]),FL.mesh_pts([epm],2)])
    if g=='TL':return np.concatenate([FL.mesh_pts(Tbody+Tsw),FL.mesh_pts([lm])])
    if g=='TD':return np.concatenate([FL.mesh_pts(Tbody+Tsw),FL.mesh_pts([dsm],3)])
    if g=='Ds':return FL.mesh_pts([dsm],3)
    if g=='M':return FL.mesh_pts(MAG,3)
    raise KeyError(g)
def cam_dir(f,ctr):
    c=s.camera.matrix_world.translation;return (c-V(ctr)).normalized()

# ---------------- C0 staging: upright clover shield covering the downed small Sunbringer ----------
def stage_c0(cam):
    """After the C0 camera is solved: stand the shield on its rim, facing camera, leaning 12 deg back,
    its bottom where the source shows it (u .49, v .80 at f1384); slide the downed girl right behind it.
    Constant from f1384 (hard cut; f1383 R4 close-up does not show them)."""
    s.frame_set(1384);up()
    sw=FL.mesh_pts([dsm],1);sc=V(sw.mean(0).tolist());u_,sv,vt=np.linalg.svd(sw-np.array(sc),full_matrices=False)
    n=V(vt[2].tolist());a0=V(vt[0].tolist())
    C,g=C0_CG              # planned camera (f1384 solve) and rim contact point on the ground
    tocam=(C-g);tocam.z=0;tocam.normalize()
    n2=(tocam*math.cos(math.radians(12))+FL.Z*math.sin(math.radians(12))).normalized()
    if n.dot(n2)<0:n=-n
    r1=n.rotation_difference(n2)
    up2=(FL.Z-n2*FL.Z.dot(n2)).normalized();a1=r1@a0
    r2=(a1-n2*a1.dot(n2)).normalized().rotation_difference(up2)
    R=r2@r1
    rot=np.array(R.to_matrix());zr=(sw-np.array(sc))@rot.T
    newc=V((g.x,g.y,-float(zr[:,2].min())+0.005))   # rim resting on the ground
    def set_shield():
        mw=DS.matrix_world.copy()
        T1=M.Translation(newc)@R.to_matrix().to_4x4()@M.Translation(-sc)
        DS.matrix_world=T1@mw
    FL.hold_constant(DS,1383,1384,set_shield);up()
    s.frame_set(1384);up()
    dp=FL.mesh_pts([dm],2);dc=V(((dp.min(0)+dp.max(0))/2).tolist())
    behind=newc-tocam*0.6;delta=V((behind.x-dc.x,behind.y-dc.y,0))
    ax=np.linalg.svd(dp[:,:2]-dp[:,:2].mean(0))[2][0];side=V((-tocam.y,tocam.x,0))
    ang=math.atan2(side.y,side.x)-math.atan2(ax[1],ax[0])
    ang=(ang+math.pi/2)%math.pi-math.pi/2
    Rz=M.Rotation(ang,4,'Z')
    def set_d():
        mw=D.matrix_world.copy();D.matrix_world=M.Translation(V((behind.x,behind.y,0)))@Rz@M.Translation(-V((dc.x,dc.y,0)))@mw
    FL.hold_constant(D,1383,1384,set_d);up()
    s.frame_set(1384);up()
    print('STAGE shield',tuple(round(x,2) for x in newc),'girl delta',tuple(round(x,2) for x in delta),'g',tuple(g),'C',tuple(C))
    for f in ():
        s.frame_set(f);up();c=cam.matrix_world
        for nm,P in (('shield',FL.mesh_pts([dsm],3)),('girl',FL.mesh_pts([dm],5)),('T',P_of('T'))):
            print('PROJ',f,nm,[round(x,3) for x in FL.bbox(P,c.translation,c.to_quaternion(),cam.data.lens)],'z',round(float(P[:,2].min()),2))
def plan_c0(sp):
    """Choose C0 camera azimuth/elevation and the shield ground point together: Thanos box as in the source,
    shield bottom-centre at (u .49, v .80) and ~.25 frame tall, and the shield+girl footprint kept >=1 m clear
    of every point Lindverne / Thanos (bodies and weapons) sweep through f1384-1882 below 1.6 m."""
    sw=[]
    for f in range(1384,1433,1):   # C0 only; the props are re-placed off the later fight paths at f1433
        s.frame_set(f);P=np.concatenate([FL.mesh_pts([lm],40),FL.mesh_pts([lpm],10),FL.mesh_pts(Tbody,25),FL.mesh_pts(Tsw,20)])
        sw.append(P[P[:,2]<1.6][:,:2])
    sw=np.concatenate(sw)
    from mathutils.kdtree import KDTree
    kd=KDTree(len(sw))
    for i,p in enumerate(sw):kd.insert((p[0],p[1],0),i)
    kd.balance()
    def clear(x,y):return kd.find((x,y,0))[2]
    cam=ob[sp['cam']];s.frame_set(1420);up();OC=(cam.matrix_world.translation.copy(),cam.matrix_world.to_quaternion(),cam.data.lens)
    s.frame_set(1384);up();a=sp['anchors'][0];P=P_of('T');ctr=(P.min(0)+P.max(0))/2
    d=cam_dir(1384,ctr);az0=math.degrees(math.atan2(d.x,-d.y));best=None;cand=[]
    for daz in range(-20,21,5):
        for el in (5,8,11,14):
            C,q,bb=FL.solve(P,a['box'],FL.dirvec(az0+daz,el),a['lens'],0,'h')
            for su in (.44,.47,.50,.53):
                for sv in (.70,.74,.78,.82,.86,.90):
                    ray=q@V(((su-.5)*FL.SW/a['lens'],(.5-sv)*FL.SH/a['lens'],-1)).normalized()
                    if ray.z>-1e-3:continue
                    g=C+ray*(-C.z/ray.z);back=(g-C);back.z=0;back.normalize()
                    c=min(clear(g.x,g.y),clear(*(g+back*0.6).xy)+0.15)
                    top=FL.bbox(np.array([list(g),list(g+FL.Z*1.28)]),C,q,a['lens']);h=top[3]-top[1]
                    ob_=FL.bbox(np.array([list(g),list(g+FL.Z*1.28)]),*OC)   # where the kept round-1 camera sees it at f1420
                    oc=9 if ob_ is None else abs((ob_[0]+ob_[2])/2-.32)+abs((ob_[1]+ob_[3])/2-.50)+abs((ob_[3]-ob_[1])-.10)/.1*.2
                    sc=abs(h-.25)/.25+abs(su-.49)/.1+abs(sv-.80)/.15+(0 if c>=0.75 else 5+(0.75-c)*5)+abs(daz)/600
                    cand.append((sc,daz,el,c,h,su,sv,tuple(round(v,2) for v in g),tuple(C),tuple(g),round(oc,3)))
                    if best is None or sc<best[0]:best=cand[-1]
    print('PLAN_C0',best)
    for x in sorted([c for c in cand if c[3]>=.75],key=lambda c:abs(c[4]-.25)+abs(c[6]-.8))[:8]:print('PLANC',x[:8],x[-1])
    global C0_AZ;C0_AZ=az0+best[1]
    for a in sp['anchors']:
        if not a.get('keep') and a['f']<=1416:a['dir']=(C0_AZ,best[2])
    global C0_SHIELD_UV,C0_CG;C0_SHIELD_UV=(best[5],best[6]);C0_CG=(V(best[8]),V(best[9]))
    return best
SPEC={}
# C0 1384-1432 -----------------------------------------------------------------------------------
SPEC['C0']=dict(cam='SEG3 C0',f0=1384,f1=1432,anchors=[
 dict(f=1384,g='T',box=(.47,.28,.70,.74),fit='h',lens=32,dir=('az',9)),
 dict(f=1400,g='T',box=(.47,.33,.66,.72),fit='h',lens=32,dir=('az',9)),
 dict(f=1416,g='T',box=(.52,.45,.60,.72),fit='h',lens=32,dir=('az',9)),
 dict(f=1424,g='L',box=(-.04,.12,.45,1.8),fit='h',lens=20,dir=('az',3),hold=True,azsearch=dict(g2='T',u2=.74,v2=.50)),
 dict(f=1431,g='L',box=(.0,.0,.62,1.7),fit='h',lens=20,dir=('az',3),hold=True,dirfrom=1424),
])

SPEC['C1']=dict(cam='SEG3 C1',f0=1433,f1=1456,anchors=[
 # sky camera under the raised blade (direction from a brute-force search keeping bodies out of frame);
 # slow drift ~25 %w/s like the source, the blade swings through on its own
 dict(f=1433,pf=1436,g='Lw',box=(.47,.75,.67,1.75),fit='b',lens=40,hold=True,dirfrom=1436),
 dict(f=1436,pf=1436,g='Lw',box=(.36,-.30,.50,.97),fit='h',lens=40,dir=(120,-70),hold=True),
 dict(f=1450,pf=1436,g='Lw',box=(.25,-.30,.39,.97),fit='h',lens=40,hold=True,posfrom=1436),
 # Thanos' blade sweeps past (separate low camera under his sword, entered/left on sky frames)
 dict(f=1451,pf=1451,g='Tw',box=(.22,.0,.62,1.0),fit='h',lens=40,hold=True,posfrom=1452),
 dict(f=1452,pf=1452,g='Tw',box=(0.0,0.1,.42,1.05),fit='b',lens=40,hold=True,dir=(195,-70),search=dict(avoid=['L','Tb','Lw'],els=range(-85,1,5))),
 dict(f=1453,pf=1453,g='Tw',box=(-0.1,0.2,.3,1.15),fit='h',lens=40,hold=True,posfrom=1452),
 dict(f=1454,pf=1436,g='Lw',box=(.235,-.30,.375,.97),fit='h',lens=40,hold=True,posfrom=1436),
 dict(f=1456,pf=1436,g='Lw',box=(.22,-.30,.36,.97),fit='h',lens=40,hold=True,posfrom=1436),
])
SPEC['C2']=dict(cam='SEG3 C2',f0=1457,f1=1583,anchors=[
 # static close camera on the clash; both enter from the frame edges, 1464 clash fills the frame
 dict(f=1457,pf=1464,g='TL',box=(.05,.42,.92,1.30),fit='b',lens=28,dir=('az',2),hold=True,fitsearch=dict(az=90,el=5,avoid_cam=True)),
 dict(f=1465,pf=1464,g='TL',box=(.05,.42,.92,1.30),fit='b',lens=28,hold=True,dirfrom=1457),
 # whip out to the static wide two-shot
 dict(f=1467,pf=1475,g='TL',box=(.37,.58,.62,.77),fit='h',lens=30,dir=None,hold=True),
 # slow crane/tilt toward the sky that receives Eldreda; she dives in from far upper-left
 dict(f=1484,pf=1475,g='TL',box=(.37,.58,.62,.77),fit='h',lens=30,hold=True,posfrom=1467),
 dict(f=1500,pf=1518,g='E',box=(.215,.15,.255,.30),fit='h',lens=30,hold=True,posfrom=1467),
 dict(f=1518,pf=1518,g='E',box=(.215,.15,.255,.30),fit='h',lens=30,hold=True,posfrom=1467),
 dict(f=1521,pf=1521,g='E',box=(.22,.05,.42,.50),fit='h',lens=32,hold=True,dirfrom=1524),
 dict(f=1524,pf=1524,g='E',box=(.22,.08,.58,1.15),fit='b',lens=34,dir=None,hold=True),
 # face close-up tracked on the real eye bones, then push to the extreme close-up
 dict(f=1529,g='Eface',box=(.38,.44,.53,.61),fit='b',lens=65,dir=None),
 dict(f=1536,g='Eface',box=(.38,.36,.62,.63),fit='b',lens=65,dir=None),
 dict(f=1543,g='Eface',box=(.35,.28,.67,.70),fit='b',lens=65,dir=None),
 dict(f=1547,g='Eface',box=(.20,.14,.78,.80),fit='h',lens=65,dir=None),
 # whip down the arm to the gauntlet on the spear; blade crossing the frame
 dict(f=1555,pf=1561,g='Ehand',box=(.06,-.02,1.08,.64),fit='w',lens=40,roll=-55,dir=('azo',-90,-35),hold=True),
 dict(f=1568,pf=1561,g='Ehand',box=(.06,-.02,1.08,.64),fit='w',lens=40,roll=-55,hold=True,dirfrom=1555),
 # pull out to the full body, then pan after her as she launches away (camera position fixed)
 dict(f=1573,pf=1574,g='E',box=(.28,.17,.52,.72),fit='h',lens=34,dir=None,hold=True),
 dict(f=1576,pf=1579,g='E',box=(.15,.10,.25,.20),fit='b',lens=34,hold=True,posfrom=1573),
 dict(f=1583,pf=1579,g='E',box=(.15,.10,.25,.20),fit='h',lens=34,hold=True,posfrom=1573),
])
SPEC['C3']=dict(cam='SEG3 C3',f0=1584,f1=1595,anchors=[
 dict(f=1584,pf=1586,g='E',box=(.22,.15,.30,.26),fit='h',lens=35,dir=None,hold=True),
 dict(f=1595,pf=1586,g='E',box=(.30,.15,.38,.26),fit='h',lens=35,dir=None,hold=True,posfrom=1584),
])
SPEC['C4']=dict(cam='SEG3 C4',f0=1596,f1=1616,anchors=[
 dict(f=1596,pf=1605,g='E',box=(.135,.15,.165,.20),fit='h',lens=28,dir=None,hold=True),
 dict(f=1616,pf=1612,g='E',box=(.14,.13,.17,.18),fit='h',lens=28,dir=None,hold=True,posfrom=1596),
])
SPEC['C5']=dict(cam='SEG3 C5',f0=1617,f1=1882,anchors=[
 # far sky: Eldreda a blue point in the upper-left corner, then the giant spear comes at camera
 dict(f=1617,pf=1620,g='E',box=(.03,.06,.07,.12),fit='h',lens=32,dir=None,hold=True),
 dict(f=1644,pf=1640,g='E',box=(.03,.05,.07,.11),fit='h',lens=32,dir=None,hold=True,posfrom=1617),
 # 1649-1836: round-1 spear tracking + descent kept (measured within tolerance at f1698)
 dict(f=1649,keep=True),
 dict(f=1836,keep=True),
 # top-down find of Thanos, then face -> eyes, solved on the real eye bones
 dict(f=1840,g='T',box=(.45,.23,.60,.60),fit='b',lens=36,dir=None),
 dict(f=1848,g='Teyes',box=(.484,.283,.542,.285),fit='w',lens=46,dir=('az',4)),
 dict(f=1855,g='Teyes',box=(.44,.30,.55,.302),fit='w',lens=46,dir=('az',3)),
 dict(f=1862,g='Teyes',box=(.41,.31,.58,.312),fit='w',lens=48,dir=('az',3)),
 dict(f=1866,g='Teyes',box=(.37,.30,.58,.302),fit='w',lens=50,dir=('az',3)),
 dict(f=1870,g='Teyes',box=(.34,.37,.64,.372),fit='w',lens=52,dir=('az',3)),
 dict(f=1874,g='Teyes',box=(.27,.42,.68,.422),fit='w',lens=54,dir=('az',3)),
 dict(f=1878,g='Teyes',box=(.12,.48,.85,.482),fit='w',lens=56,dir=('az',3)),
 dict(f=1882,g='Teyes',box=(.07,.50,.91,.502),fit='w',lens=56,dir=('az',3)),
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
            for daz in range(-90,91,3):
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
        FL.keycam(cam,f,C,q,lens);res[f]=(list(C),lens)
    return res

if __name__=='__main__':
    names=only or list(SPEC)
    for n in names:
        sp=SPEC[n];fr=list(range(sp['f0'],sp['f1']+1))
        if n=='C0':plan_c0(sp);stage_c0(ob[sp['cam']])
        r=run_shot(n,sp,fr);print('SHOT',n,len(r))
    if test:
        s.render.resolution_x=480;s.render.resolution_y=270;s.eevee.taa_render_samples=4
        td=O/'tmp/test';td.mkdir(parents=True,exist_ok=True)
        for f in test:
            s.frame_set(f);s.render.filepath=str(td/f'f{f:04d}.png');bpy.ops.render.render(write_still=True)
    else:
        out=argv[argv.index('--out')+1] if '--out' in argv else str(O/'SEG3-r2-cam.blend')
        bpy.ops.wm.save_as_mainfile(filepath=out)
    print('CAM_R2_DONE')
