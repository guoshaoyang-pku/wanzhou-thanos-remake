import json, numpy as np, OpenImageIO as oiio
from pathlib import Path
root=Path('/data/r10render/look6/light-proof');out=root/'diag'
def raw(path):
 fp=oiio.ImageInput.open(str(path));spec=fp.spec();a=fp.read_image(format=oiio.FLOAT);names=list(spec.channelnames);fp.close()
 return a,names
rgb=raw(root/'after/SEG2-f0930.png')[0][:,:,:3];coef=np.array([.2126,.7152,.0722],dtype='f');before=rgb@coef*255
exr,channels=raw(out/'passes.exr')
def group(name):
 ix=[next((i for i,s in enumerate(channels) if s==f'ViewLayer.{name}.{c}'),None) for c in 'RGB']
 return exr[:,:,ix] if all(i is not None for i in ix) else None
terms={v:group(v) for v in ['Combined','GlossDir','GlossCol','DiffDir','DiffCol','Emit','Env','VolumeDir']}
if terms['GlossDir'] is not None and terms['GlossCol'] is not None:terms['GlossProduct']=terms['GlossDir']*terms['GlossCol']
if terms['DiffDir'] is not None and terms['DiffCol'] is not None:terms['DiffuseProduct']=terms['DiffDir']*terms['DiffCol']
shades={k:(v@coef) for k,v in terms.items() if v is not None}
modes=['all-lamp-spec-zero','target-emission-zero','no-grade-glare']
others={k:raw(out/(k+'.png'))[0][:,:,:3]@coef*255 for k in modes if (out/(k+'.png')).is_file()}
after2=Path('/data/r10render/look6/light-proof-v2/after/SEG2-f0930.png')
if after2.is_file():others['second_material_version']=raw(after2)[0][:,:,:3]@coef*255
boxes={'white_strip':(468,12,545,177),'shoulder_peak':(712,60,799,146),'gauntlet_peak':(704,159,840,234)}
report={}
for name,(x,y,xx,yy) in boxes.items():
 sl=np.s_[y:yy,x:xx];ref=before[sl];mask=ref>=240 if name=='white_strip' else ref>=np.percentile(ref,95)
 def val(v):return [round(float(np.median(v)),4),round(float(np.mean(v)),4),round(float(np.percentile(v,95)),4)]
 report[name]=dict(predicate='v1 Y > 240' if name=='white_strip' else 'top 5% v1 Y',pixels=int(mask.sum()),reference_display=val(ref[mask]),ablation_display={k:val(v[sl][mask]) for k,v in others.items()},native_linear={k:val(v[sl][mask]) for k,v in shades.items()})
(out/'f930-cause.json').write_text(json.dumps(report,indent=1)+'\n')
print(channels)
print(json.dumps(report,indent=1))
