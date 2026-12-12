import bpy,json,math
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree as BVH

def tree(obs):
    vs=[];faces=[]
    dep=bpy.context.evaluated_depsgraph_get()
    for o in obs:
        ob=o.evaluated_get(dep);me=ob.data;off=len(vs)
        vs.extend(ob.matrix_world@v.co for v in me.vertices)
        faces.extend(tuple(i+off for i in p.vertices) for p in me.polygons)
    return vs,faces,BVH.FromPolygons(vs,faces)

def hits(a,b,wrist=None,limit=.117):
    v,faces,bvh=a
    pairs=bvh.overlap(b[2])
    if wrist is None:return len(pairs)
    return sum(1 for i,j in pairs if (sum((v[k] for k in faces[i]),V())/len(faces[i])-wrist).length>limit)

def test(s,folder,slug):
    o=s.objects
    l=o['林德薇恩_arm'];t=o['TITAN_RIG'];grip=o['TITAN_SWORD_GRIP'];p=o['SB_LINDVERNE_PROP'];fx=o['SEG5 spinning ring / sword-local']
    shell=[o[n] for n in ('TITAN.shell.Chest','TITAN.shell.Abdomen','TITAN.shell.L','TITAN.shell.R')]
    body=[c for c in o['TITAN_ROOT'].children_recursive if c.type=='MESH' and c.name!='TITAN.helmet' and not c.hide_render]
    blades=[c for c in grip.children_recursive if c.type=='MESH' and c.name.startswith('Line')]
    th=next(b for b in t.pose.bones if b.name.startswith('hand_r_'))
    for mat in bpy.data.materials:
        if not mat.node_tree or not mat.node_tree.animation_data:continue
        for fc in mat.node_tree.animation_data.drivers:
            if len(fc.driver.expression)>240:
                print('DATA LONG',mat.name,fc.data_path,fc.driver.expression[100:175],flush=True)
    rows=[];previous=None
    for tick in range(5072,5370,1 if slug.startswith('auditfinal') else 4):
        if tick in (5209,5369):
            import sys
            sys.path.insert(0,'/data/r10render/look3/look6-4k60/overrides/shot-repair-v1/config')
            import cut_guard
            s.frame_set(tick//2)
            cut_guard.apply(s,tick//2)
        s.frame_set(tick//2,subframe=.5*(tick%2))
        g=tree([o['武器_mesh']]);b=tree(blades);a=tree(body);h=tree([o['林德薇恩_mesh']])
        if tick in (5072,5092,5152,5240,5300,5368):
            pairs=g[2].overlap(h[2])
            def info(i,j):
                pt=sum((g[0][k] for k in g[1][i]),V())/len(g[1][i])
                bone=','.join(sorted(set(o['林德薇恩_mesh'].vertex_groups[w.group].name for k in h[1][j] for w in o['林德薇恩_mesh'].data.vertices[k].groups if w.weight>.18)))
                return (round((p.matrix_world.inverted()@pt).x,2),bone)
            far=[(i,j) for i,j in pairs if (sum((g[0][k] for k in g[1][i]),V())/len(g[1][i])-l.matrix_world@l.pose.bones['右手首'].head).length>.117]
            print('DATA FAR',tick,sorted(set(info(i,j) for i,j in far))[:5],flush=True)
        # Identify hand contact by weighted bone, not a sphere which can
        # exclude a curled fingertip or include the free end of the ponytail.
        ob=o['林德薇恩_mesh']
        def on_hand(j):
            return all(any(ob.vertex_groups[w.group].name.startswith(('右中指','右人指','右薬指','右小指','右親指','右手首','右手捩')) and w.weight>.15 for w in ob.data.vertices[k].groups) for k in h[1][j])
        outside=sum(1 for i,j in g[2].overlap(h[2]) if not on_hand(j))
        w=l.matrix_world@l.pose.bones['右手首'].head
        wrist=t.matrix_world@th.head
        centre=fx.matrix_world.translation
        v=[fx.matrix_world@V((0,.56*math.cos(i*math.tau/128),.56*math.sin(i*math.tau/128))) for i in range(128)]
        dist=min(b[2].find_nearest(u)[3] for u in v)-.033
        # The FX petals are inside both light rings and extend along local X.
        rim=tree([c for c in fx.children if c.type=='MESH'])
        xray=[]
        for u in v:
            hit=b[2].ray_cast(V((-2,u.y,u.z)),V((1,0,0)))[0]
            if hit:xray.append(hit.x-u.x-.033)
        xgap=min(xray or [0])
        target=min(b[2].find_nearest(u)[3] for u in g[0] if u.x>centre.x-.095)
        # Test in evaluated world space, independent of camera and bone parenting.
        disc_normal=(fx.matrix_world.to_3x3()@V((1,0,0))).normalized()
        shaft=(p.matrix_world.to_3x3()@V((1,0,0))).normalized()
        blade_normal=(p.matrix_world.to_3x3()@V((0,1,0))).normalized()
        angle=math.degrees(math.asin(min(1.,abs(shaft.dot(disc_normal)))))
        plane_error=math.degrees(math.atan2(blade_normal.cross(disc_normal).length,abs(blade_normal.dot(disc_normal))))
        hub_error=(centre-p.matrix_world.translation).cross(shaft).length
        row=[tick,outside,hits(g,a),hits(b,a),hits(b,h),hits(g,b),hits(a,h),round(xgap,4),round(dist,4),round(target,4),round((w-p.matrix_world.translation).length,4),round((centre-previous).length if previous else 0,5),hits(rim,a),hits(rim,b),hits(rim,h),round(angle,6),round(plane_error,6),round(hub_error,8)]
        previous=centre.copy()
        rows.append(row)
        if tick%12==2:print('DATA',row,flush=True)
    (folder/(slug+'-check.json')).write_text(json.dumps(rows))
    print('DATA ranges',[(min(v),max(v)) for v in zip(*rows)],flush=True)
