import bpy,sys,subprocess,time,json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent
tag=sys.argv[-1];assert tag in ('preview','native1080')
s=bpy.context.scene;assert (s.frame_start,s.frame_end,s.render.fps)==(1,75,30)
W,H=(640,360) if tag=='preview' else (1920,1080)
# Same engine/sampling as V28 and the old native early segment.
s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8';s.render.image_settings.compression=12
s.eevee.taa_render_samples=12
pic=O/(tag+'-frame.png');dest=O/(tag+'.partial.mp4');final=O/(tag+'.mp4')
cmd=['ffmpeg','-v','error','-y','-f','image2pipe','-framerate','30','-c:v','png','-i','-','-an','-c:v','libx264','-threads','4','-preset','fast','-crf','17' if tag=='preview' else '16','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
enc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
t=time.monotonic();frames=[]
try:
 for f in range(1,76):
  s.frame_set(f);s.render.filepath=str(pic)
  assert 'FINISHED' in bpy.ops.render.render(write_still=True)
  data=pic.read_bytes();enc.stdin.write(data)
  frames.append({'source_frame':f+155,'render_width':W,'render_height':H,'png_sha256':hashlib.sha256(data).hexdigest()})
  if f%15==0:print('PROGRESS',tag,f,round(time.monotonic()-t,2),flush=True)
finally:
 enc.stdin.close();rc=enc.wait()
if rc:raise RuntimeError(rc)
pic.unlink()
q=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_type,width,height,r_frame_rate,nb_read_frames,duration','-of','json',str(dest)]))['streams']
assert len(q)==1 and (q[0]['width'],q[0]['height'],q[0]['r_frame_rate'],int(q[0]['nb_read_frames']))==(W,H,'30/1',75)
dest.replace(final)
(O/(tag+'-render-receipt.json')).write_text(json.dumps({'input':bpy.data.filepath,'size':[W,H],'frames':frames,'render_count':len(frames),'held_frames':0,'pipeline_seconds':round(time.monotonic()-t,2),'probe':q},indent=2)+'\n')
print('RENDER_PASS',tag,round(time.monotonic()-t,2),flush=True)
