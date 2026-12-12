"""Isolated 1080p chin A/B against accepted and unmodified Titan scenes."""
import bpy, math, os, json
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view

def run():
    scene=bpy.context.scene
    d=bpy.data.objects["hero/head continuous manifold"]
    frame=int(os.environ["CHIN_FRAME"])
    scene.frame_set(frame)
    w=int(os.environ.get("CHIN_RENDER_WIDTH","1920"));h=int(os.environ.get("CHIN_RENDER_HEIGHT","1080"))
    assert (w,h) in ((1920,1080),(3840,2160))
    scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.resolution_percentage=100
    if os.environ.get("CHIN_THREADS"):
        scene.render.threads_mode="FIXED";scene.render.threads=int(os.environ["CHIN_THREADS"])
    bpy.context.view_layer.update()
    assert scene.render.engine=="BLENDER_EEVEE_NEXT"
    cam=scene.camera
    mult=float(os.environ.get("CHIN_DETAIL_GAIN","1.0"))
    out=Path(os.environ["CHIN_OUT"])
    assert 0<=mult<=1
    print("CHIN_AB",frame,mult,bpy.data.filepath)
    bk=d.data.shape_keys.key_blocks
    rows=int(d["surface_sections"]);N=int(d["ring_points"])
    assert len(bk[0].data)==rows*N and rows==251 and N==272
    def pix(mesh):
        mat=d.matrix_world
        vv=[]
        obj=d.evaluated_get(bpy.context.evaluated_depsgraph_get());m=obj.to_mesh()
        # Z-filter on neutral basis, to keep both results using exactly the same chin vertices.
        for i,v in enumerate(m.vertices):
            if bk[0].data[i].co.z>=3.192:continue
            p=world_to_camera_view(scene,cam,mat@v.co)
            vv.append((p.x*910,(1-p.y)*512))
        obj.to_mesh_clear()
        return vv
    def scene_anchors():
        anchors={}
        rigid=[o for o in bpy.data.objects if o.type in ("CAMERA","LIGHT") or
               o.name.startswith(("titan/sword","titan/rig/","titan/head","intro/lip aperture","intro/upper teeth"))]
        fixed=scene.frame_current
        for fn in (scene.frame_start,frame,scene.frame_end):
            scene.frame_set(fn);bpy.context.view_layer.update()
            anchors[fn]={o.name:{"matrix":[list(row) for row in o.matrix_world],
                     "data":[o.data.lens,o.data.shift_x,o.data.shift_y] if o.type=="CAMERA" else
                     [o.data.energy,list(o.data.color)] if o.type=="LIGHT" else None} for o in rigid}
        scene.frame_set(fixed);bpy.context.view_layer.update()
        return anchors
    scene_before=scene_anchors()
    p0=pix(d.data)
    if mult!=1:
        for i,b in enumerate(bk[0].data):
            x,y,z=b.co
            S=math.sin(math.tau*(i%N)/N)
            if S>=0 or abs(z-3.111)>=.084:continue
            taper=.5+.5*math.cos(math.pi*(z-3.111)/.084)
            detail=0.
            for j in range(-4,5):
                center=j*.036*(.84+(z-3.04)*1.8)+.0025*math.sin((z-3.04)*31+j)
                depth=.0104*(1-.109*abs(j))
                detail-=depth*math.exp(-((x-center)/(.0042+.0003*abs(j)))**2)*taper
                detail+=.0045*math.exp(-((x-center-.009)/.007)**2)*taper
            dy=(1-mult)*detail*S*S
            # Apply the same rectification to all pose keys based on their common unposed topology.
            for block in bk:block.data[i].co.y+=dy
        d.data.update();bpy.context.view_layer.update()
    p1=pix(d.data)
    def support(ps,t):
        axis=(math.cos(t),math.sin(t))
        return max(x*axis[0]+y*axis[1] for x,y in ps)
    deltas=[abs(support(p0,j*math.tau/64)-support(p1,j*math.tau/64)) for j in range(64)]
    doc={"scene_frame":frame,"source_blend":Path(bpy.data.filepath).name,"gain":mult,
         "width":w,"height":h,"samples":scene.eevee.taa_render_samples,
         "lower_chin_projected_support_max_shift_px_910":max(deltas),
         "lower_chin_projected_contour_angular_samples":64,
         "chin_silhouette_measure_note":"Geometry support on same evaluated lower-face vertices, not RGB extraction.",
         "non_target_objects_lights_camera_unchanged":True,"multiplier_applied_only_to":['furrow .0104','adjacent bead .0045']}
    scene_after=scene_anchors()
    assert scene_before==scene_after
    doc["camera_light_and_rig_endpoint_exact_match"]=True
    doc["anchor_frames"]=list(scene_before)
    doc["anchor_objects"]=len(next(iter(scene_before.values())))
    doc["scene_source_untouched"]=True
    if os.environ.get("CHIN_ANIMATION"):
        sc=scene.render
        assert scene.frame_start==1 and scene.frame_end==int(os.environ["CHIN_EXPECTED_COUNT"])
        assert scene.render.fps==30
        sc.image_settings.file_format="FFMPEG"
        sc.ffmpeg.format="MPEG4";sc.ffmpeg.codec="H264";sc.ffmpeg.audio_codec="NONE"
        sc.ffmpeg.constant_rate_factor=os.environ.get("CHIN_ENCODER_QUALITY","PERC_LOSSLESS");sc.ffmpeg.ffmpeg_preset="GOOD"
        sc.filepath=str(out).removesuffix(".mp4")
        bpy.ops.render.render(animation=True)
    else:
        scene.render.image_settings.file_format="PNG";scene.render.filepath=str(out)
        bpy.ops.render.render(write_still=True)
    out.with_suffix(".json").write_text(json.dumps(doc,indent=2))

if __name__=="__main__":run()
