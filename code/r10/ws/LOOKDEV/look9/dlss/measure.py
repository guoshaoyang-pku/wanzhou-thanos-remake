"""Native-grid luminance, fixed edge samples and temporal-change errors before encoding."""
import json
import sys
from pathlib import Path
import cv2
import numpy as np

from review_layers import ROOT, SHOT

def y(im):
    return cv2.transform(im.astype(np.float32),np.asarray([[.0722,.7152,.2126]],np.float32))

def edges(a):
    return cv2.magnitude(cv2.Sobel(a,cv2.CV_32F,1,0),cv2.Sobel(a,cv2.CV_32F,0,1))

def samples(tag):
    first,last,roi,_=SHOT[tag]
    trial=ROOT/tag
    delta={}
    data=[]
    for f in range(first,last+1):
        reference=y(cv2.imread(str(trial/'view0'/f'{f:04d}.png')))
        magnitude=edges(reference)
        mask=magnitude>=max(10.,np.percentile(magnitude,90))
        ox,oy=roi
        sl=np.s_[oy:oy+300,ox:ox+384]
        for layer in range(1,5):
            image=y(cv2.imread(str(trial/f'view{layer}'/f'{f:04d}.png')))
            difference=image-reference
            edge=edges(image)
            metrics={'frame':f,'stage':layer,'luma_mae_8bit':float(abs(difference).mean()),
                     'psnr_y_db':float(10*np.log10(255.**2/np.mean(difference**2))),
                     'edge_mae_8bit':float(abs(difference[mask]).mean()),
                     'native_edge_strength_percent':float(100*edge[mask].mean()/magnitude[mask].mean()),
                     'crop_mae_8bit':float(abs(difference[sl]).mean()),
                     'temporal_change_mae_8bit':None if layer not in delta else float(abs(difference-delta[layer]).mean())}
            data.append(metrics)
            delta[layer]=difference
    av={}
    for layer in range(1,5):
        rows=[r for r in data if r['stage']==layer and r['frame']>=first+4]
        av[layer]={k:round(float(np.mean([r[k] for r in rows])),4) for k in rows[0] if k not in ('frame','stage')}
    print(tag,av,flush=True)
    dest=ROOT/'deliver'/f'{tag}-metrics.json'
    dest.write_text(json.dumps({'tag':tag,'first':first,'last':last,'summary_start':first+4,
                             'summary':av,'rows':data},indent=1))
if __name__=='__main__':
    cv2.setNumThreads(3)
    samples(sys.argv[1])
