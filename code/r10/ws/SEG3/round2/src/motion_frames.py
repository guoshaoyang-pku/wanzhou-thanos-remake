"""Per-frame phase-correlation shift (px @256 wide) for candidate and source over [a,b)."""
import sys,numpy as np
sys.argv=[sys.argv[0],sys.argv[1],'3','/dev/null']+sys.argv[2:]
exec(open(__file__.replace('motion_frames.py','motion_r2.py')).read().split('res={}')[0])
a,b=int(sys.argv[4]),int(sys.argv[5])
G={f:load(f) for f in range(a-1,b)};S=src_gray(a-1,b)
cs=[];ss=[]
for f in range(a,b):
    c=shift(G[f],G[f-1]);s_=shift(S[f-a+1],S[f-a]);cs.append(c);ss.append(s_)
print('cand',' '.join(f'{f}:{c[0]},{c[1]}' for f,c in zip(range(a,b),cs) if c!=[0,0]))
print('src ',' '.join(f'{f}:{c[0]},{c[1]}' for f,c in zip(range(a,b),ss) if c!=[0,0]))
