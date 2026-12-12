from mathutils import Vector as V,Quaternion as Q
import bpy,json,math
from bpy_extras.object_utils import world_to_camera_view as uv
from mathutils.bvhtree import BVHTree as BVH

def shape(obj):
 dep=bpy.context.evaluated_depsgraph_get()
 o=obj.evaluated_get(dep)
 return [o.matrix_world@v.co for v in o.data.vertices]

def run(s,folder,slug,timing):
 if "test" in slug:return check(s,folder,slug,int(timing[0]))
 B=s.objects;T=B['TITAN_RIG'];body=[o for o in B['TITAN_ROOT'].children_recursive if o.type=='MESH' and o.name!='TITAN.helmet' and not o.hide_render]
 def bone(st):return next(b for b in T.pose.bones if b.name.startswith(st+'_'))
 def point(st):return T.matrix_world@bone(st).head
 def r(u):return tuple(round(v,3) for v in u)
 def say(*a):print('DATA',*a,flush=True)
 gr=B['TITAN_SWORD_GRIP'];blades=[o for o in gr.children_recursive if o.type=='MESH' and o.name.startswith('Line')]
 for t in map(float,timing):
  s.frame_set(int(t),subframe=t%1)
  a={o.name:shape(o) for o in body}
  verts=[v for vs in a.values() for v in vs]
  vs=[v for o in blades for v in shape(o)]
  close=min(verts,key=lambda v:v.z)
  L=B['林德薇恩_mesh']
  say('f',t,'minZ',*[round(min(v.z for v in nl),3) for nl in [*a.values(),vs,shape(L)]],'lowest',r(close),'grip',r(gr.matrix_world.translation),'axis',r(gr.matrix_world.to_quaternion()@V((0,1,0))))
  if 'detail' in slug or t in (2685,2733,2754,2798,2799):
   say('B',*[r(point(n)) for n in ('pelvis','head','foot_l','foot_r','calf_l','calf_r','hand_r','hand_l')])
   say('plate',[o.name[6:] for o in body],'head',r(uv(s,s.camera,point('head'))),'L',r(B['SB_LINDVERNE'].location),'prop',r(B['SEG5 spinning ring / sword-local'].matrix_world.translation))

def tree(obs):
    vs=[];fs=[]
    dep=bpy.context.evaluated_depsgraph_get()
    for o in obs:
        ob=o.evaluated_get(dep);base=len(vs)
        vs.extend(ob.matrix_world@v.co for v in ob.data.vertices)
        fs.extend(tuple(base+i for i in p.vertices) for p in ob.data.polygons)
    return vs,fs,BVH.FromPolygons(vs,fs)

def check(s,folder,slug,step):
    o=s.objects
    T=o['TITAN_RIG'];root=o['TITAN_ROOT'];gr=o['TITAN_SWORD_GRIP'];p=o['SB_LINDVERNE_PROP'];fx=o['SEG5 spinning ring / sword-local']
    body=[c for c in root.children_recursive if c.type=='MESH' and c.name!='TITAN.helmet' and not c.hide_render]
    blades=[c for c in gr.children_recursive if c.type=='MESH' and c.name.startswith('Line')]
    def hits(a,b):return len(a[2].overlap(b[2]))
    def pt(st):return T.matrix_world@next(b for b in T.pose.bones if b.name.startswith(st+'_')).head
    isfar=slug.startswith('auditfar')
    lo,hi=(5598,5776) if isfar else (5370,5598)
    rows=[]
    for tick in sorted(set(range(lo,hi,step))|{hi-1}):
        if tick==hi-1:
            import sys
            sys.path.insert(0,'/data/r10render/look3/look6-4k60/overrides/shot-repair-v1/config')
            import cut_guard
            s.frame_set(tick//2)
            cut_guard.apply(s,tick//2)
        s.frame_set(tick//2,subframe=.5*(tick%2))
        b=tree(blades)
        a=tree(body)
        h=tree([o['林德薇恩_mesh']])
        g=tree([o['武器_mesh']])
        rim=tree([c for c in fx.children if c.type=='MESH'])
        disc=(fx.matrix_world.to_quaternion()@V((1,0,0)))
        shaft=(p.matrix_world.to_quaternion()@V((1,0,0)))
        angle=math.degrees(math.asin(min(1.,abs(shaft.dot(disc)))))
        head=pt('head')
        row=[tick,*[hits(*pair) for pair in [(b,a),(b,h),(a,h),(a,g),(b,g),(rim,a),(rim,b),(rim,h)]],
            *[round(min(v.z for v in item[0]),4) for item in [a,b,h,g,rim]],
            round(angle,6),round(head.z,3),round(pt('pelvis').z,3),*[round(v,3) for v in fx.matrix_world.translation]]
        if tick%24==0 or tick in (lo,hi-1):print('DATA',row,flush=True)
        rows.append(row)
    (folder/(slug+'-check.json')).write_text(json.dumps(rows))
    print('DATA ranges',[(min(v),max(v)) for v in zip(*rows)],flush=True)
