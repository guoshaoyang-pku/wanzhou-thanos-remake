"""Compare the recorded depth and four native EEVEE velocity channels with animated 3D points."""
import bpy
import json
import numpy as np
import OpenImageIO as oiio
import sys
from pathlib import Path

scene=bpy.context.scene
folder=Path(sys.argv[sys.argv.index('--')+1]); f=int(folder.name)
info=json.loads((folder/'info.json').read_text())
w,h=info['dimensions']
scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.resolution_percentage=100
jitter=np.array(info['sample_offset_top_left'])
targets=[o for o in scene.objects if o.type=='MESH' and any(q in o.name for q in ('艾尔妲_mesh','德蕾琪娜_mesh','林德薇恩_mesh'))]
def state(frame):
    scene.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get()
    cam=scene.camera.evaluated_get(dg)
    V=np.array(cam.matrix_world.inverted());P=np.array(cam.calc_matrix_camera(dg,x=w,y=h,scale_x=1,scale_y=1))
    points={}
    for obj in targets:
        obj=obj.evaluated_get(dg)
        mesh=obj.to_mesh()
        xyz=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',xyz)
        xyz=xyz.reshape(-1,3)
        world=xyz @ np.array(obj.matrix_world)[:3,:3].T+np.array(obj.matrix_world)[:3,3]
        points[obj.name]=world
        obj.to_mesh_clear()
    return (P,V,points)

def project(p,v,x):
    view=x@v[:3,:3].T+v[:3,3]
    ndc=view@p[:3,:3].T+p[:3,3]
    xy=ndc[:,:2]/(-view[:,2:3])
    return (xy*np.array([.5,-.5])+.5)*[w,h],-view[:,2],np.linalg.norm(view,axis=1)

old=state(f-1);now=state(f);nxt=state(f+1)
fp=oiio.ImageInput.open(str(folder/'passes.exr'));names=list(fp.spec().channelnames);a=fp.read_image(format=oiio.FLOAT);fp.close()
vectors=a[:,:,[next(i for i,n in enumerate(names) if n.endswith('.Vector.'+c)) for c in 'XYZW']]
depth=a[:,:,next(i for i,n in enumerate(names) if n.endswith('.Depth.Z'))]
allmv=[]; allprev=[]; allnext=[]; depth_view=[];depth_ray=[]; deformations=[]
for o in targets:
    name=o.name
    xy,z,ray=project(now[0],now[1],now[2][name])
    prev,_,_=project(old[0],old[1],old[2][name]);successor,_,_=project(nxt[0],nxt[1],nxt[2][name])
    prev_camera_only,_,_=project(old[0],old[1],now[2][name])
    samples=np.floor(xy-jitter).astype('i')
    m=(samples[:,0]>1)&(samples[:,0]<w-2)&(samples[:,1]>1)&(samples[:,1]<h-2)&(z>0)
    idx=np.where(m)[0];pix=samples[idx]
    texz=depth[pix[:,1],pix[:,0]]
    eligible=(np.abs(texz-z[idx])/z[idx]<.02)|(np.abs(texz-ray[idx])/ray[idx]<.02)
    idx=idx[eligible]; pix=samples[idx];texz=depth[pix[:,1],pix[:,0]]
    depth_view.extend(np.abs(texz-z[idx])/z[idx]);depth_ray.extend(np.abs(texz-ray[idx])/ray[idx])
    idx=idx[np.abs(texz-z[idx])/z[idx]<.012];pix=samples[idx]
    allmv.extend(vectors[pix[:,1],pix[:,0]]);allprev.extend(prev[idx]-xy[idx]);allnext.extend(successor[idx]-xy[idx])
    deformations.extend(prev_camera_only[idx]-xy[idx])
    print('VISIBLE',f,name,len(idx))
def score(raw,expected):
    scores=[]
    for name,ch in [('XY',(0,1)),('ZW',(2,3))]:
        for sx,sy in [(1,1),(1,-1),(-1,1),(-1,-1)]:
            err=np.linalg.norm(raw[:,ch]*[sx,sy]-expected,axis=1)
            scores.append(dict(ch=name,scale=[sx,sy],med=float(np.median(err)),p90=float(np.percentile(err,90))))
    return sorted(scores,key=lambda s:s['med'])
raw=np.array(allmv);expected=np.array(allprev);cam=np.array(deformations)
valid=np.linalg.norm(expected,axis=1)>.25;raw=raw[valid];cam=cam[valid];expected=expected[valid];nex=np.array(allnext)[valid]
result=dict(frame=f,visible_count=int(len(raw)),median_expected_shift=float(np.median(np.linalg.norm(expected,axis=1))),
            median_view_z_relative_error=float(np.median(depth_view)),median_ray_distance_relative_error=float(np.median(depth_ray)),
            prev_trials=score(raw,expected),next_trials=score(raw,nex))
d=np.linalg.norm(expected-cam,axis=1)>.5
if d.any():
    best=result['prev_trials'][0]
    uv=raw[:,(0,1) if best['ch']=='XY' else (2,3)]*best['scale']
    result['deforming']={'n':int(d.sum()),'median_full_error':float(np.median(np.linalg.norm(uv[d]-expected[d],axis=1))),'median_camera_only_error':float(np.median(np.linalg.norm(uv[d]-cam[d],axis=1)))}
print('VECTOR_CHECK',json.dumps(result),flush=True)
(folder/'motion-check.json').write_text(json.dumps(result,indent=1)+'\n')
