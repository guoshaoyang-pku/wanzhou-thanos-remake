import bpy,json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as uv

def test(scene,folder,slug):
    o=scene.objects['武器_mesh']
    obj=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    points=[obj.matrix_world@p.co for p in obj.data.vertices]
    lo=[min(p[i] for p in points) for i in range(3)]
    hi=[max(p[i] for p in points) for i in range(3)]
    print('DATA limits',lo,hi)
    bounds=[]
    from itertools import product
    for tick in range(3510,3766):
        scene.frame_set(tick//2,subframe=(tick%2)*.5)
        cam=scene.camera
        pts=[uv(scene,cam,Vector(p)) for p in product(*zip(lo,hi))]
        rect=[min(p[0] for p in pts), min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts)]
        if rect[0]<1 and rect[1]<1 and rect[2]>0 and rect[3]>0 and min(p[2] for p in pts)>0:
            bounds.append([tick,[round(x,4) for x in rect]])
            if tick%4==0:print('DATA on',bounds[-1],flush=True)
    (folder/(slug+'-shield.json')).write_text(json.dumps(bounds))
