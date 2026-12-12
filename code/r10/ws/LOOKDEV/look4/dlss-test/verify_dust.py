"""Measure the f747 contact-volume footprint against a native puffs-only ablation."""
import argparse
import json
from pathlib import Path
import numpy as np


def y_proxy(path):
    a = np.memmap(path,'<f4','r',shape=(2160,3840,4))
    y = a[:,:,:3] @ np.array([.2126,.7152,.0722],dtype=np.float32)
    return y/(1+np.maximum(y,0))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('with_puffs',type=Path);parser.add_argument('without_puffs',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    delta=np.abs(y_proxy(args.with_puffs)-y_proxy(args.without_puffs))
    background=delta[300:1380:3,400:3300:3]
    # The bounds encompass all five volume boxes as projected by the evaluated camera.
    x0,y0,x1,y1=1600,1680,2440,2030
    interior=delta[y0:y1,x0:x1]
    floor=max(float(np.percentile(background,99.5)),.0004)
    weight=np.maximum(interior-floor,0)
    ix=np.cumsum(weight.sum(axis=0));iy=np.cumsum(weight.sum(axis=1))
    x05,x50,x95=np.searchsorted(ix,ix[-1]*np.array([.05,.50,.95]))+x0
    y05,y50,y95=np.searchsorted(iy,iy[-1]*np.array([.05,.50,.95]))+y0
    cx,cy=int(x50),int(y50)
    x,y=cx-300,cy-180
    report=dict(frame=747,render='4K 64-spp native puffs-only ablation; eight solid grit meshes retained',
                metric='Absolute delta in bounded scene-linear luminance Y/(1+Y)',
                control_p995=float(np.percentile(background,99.5)),noise_floor=floor,
                roi_mean=float(interior.mean()),roi_p99=float(np.percentile(interior,99)),
                positive_pixels=int(np.sum(weight>0)),bound_quantiles_05_95=list(map(int,[x05,y05,x95,y95])),
                crop_xywh=[x,y,600,360],contrast_mass_within_crop=float(weight[max(0,y-y0):min(y+360-y0,y1-y0),max(0,x-x0):min(x+600-x0,x1-x0)].sum()/weight.sum()))
    print(json.dumps(report,indent=1))
    args.out.write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':
    main()
