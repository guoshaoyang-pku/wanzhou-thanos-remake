"""Identify the external Blender files in the signed scenes with background, read-only data inspection."""
import concurrent.futures,hashlib,json,shlex,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
def inspect(record):
    tag,scene,host=record
    script="""import bpy,json,os,hashlib
from pathlib import Path
rows={};packed=[]
def add(kind,dat,p):
 if not p:return
 p=Path(bpy.path.abspath(p,library=(dat.parent if kind=='library' else dat.library)))
 k=str(p)
 if k not in rows:
  rows[k]={'exists':p.is_file(),'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest() if p.is_file() else None,'ids':[]}
 rows[k]['ids'].append([kind,dat.name])
for d in bpy.data.libraries:add('library',d,d.filepath)
for kind,group in [('image',bpy.data.images),('font',bpy.data.fonts),('movie',bpy.data.movieclips),('audio',bpy.data.sounds),('cache',bpy.data.cache_files),('volume',bpy.data.volumes)]:
 for d in group:
  if not d.users:continue
  if getattr(d,'packed_file',None) or len(getattr(d,'packed_files',[])):
   packed.append([kind,d.name]);continue
  if kind=='image' and d.source in ('GENERATED','VIEWER'):continue
  if kind=='font' and d.filepath=='<builtin>':continue
  add(kind,d,getattr(d,'filepath',''))
print('LOOK11_EXT_FILES',json.dumps({'files':rows,'packed':len(packed)},separators=(',',':'),ensure_ascii=False))"""
    cmd=['nice','-n','19','/data/r10render/blender-4.5.17-linux-x64/blender','-b',scene['remote'],'--disable-autoexec','-t','1','--python-exit-code','2','--python-expr',script]
    r=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8',host,shlex.join(cmd)],capture_output=True,text=True,check=True,timeout=150)
    report=json.loads(next(l.split(' ',1)[1] for l in r.stdout.splitlines() if l.startswith('LOOK11_EXT_FILES ')))
    return tag,dict(scene_sha256=scene['sha256'],checked_on=host,**report)
def main():
    m=json.loads((HERE/'map.json').read_text());records=[(tag,s,'5090dv'+str(22+i%6)) for i,(tag,s) in enumerate(m['scenes'].items())]
    with concurrent.futures.ThreadPoolExecutor(2) as e:scenes=dict(e.map(inspect,records))
    (HERE/'external-files.json').write_text(json.dumps(scenes,ensure_ascii=False,indent=1)+'\n')
    print([(tag,len(d['files']),d['packed']) for tag,d in scenes.items()])
if __name__=='__main__':main()
