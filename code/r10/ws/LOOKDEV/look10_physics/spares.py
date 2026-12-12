"""Exact isolated shutter samples. Registered Look10 overlays are restored first."""
from pathlib import Path
import sys,json,math,hashlib,importlib.util
import bpy
from mathutils import Quaternion as Q,Vector as V
import motion as m
base=Path('/data/r10render/look3')
SAMPLES={
 'clash_tail':[1423,1429,1435,1455],
 'pre':[1587,1589,1679,1681],
 'read':[1743,1747,1749,1793,1807,1811,1819],
 'defend':[2005,2021,2023,2213,2215,2221,2273,2275,2287,2299,2301],
 'recover':[2423,2441,2485,2509,2515,2689,2739,2741,2749,2755],
 'pivot':[2775,2779,2785,2793,2803,2805,2811],
 'plant':[2817,2819,2821,2823,2831,2839],
 'return':[2883,2885,2891,2901,2905,2909,2923,2931,2943,2945,2953,2957],
 'second':[2963,2975,2977],
 'field':[3681,3685],
 'air':[3815,4323,4341,4379,4393,4487,4497,4505,4519,4905],
}
patches={
 'read':(7,'SEG2-1704-1909-51c50d8d44005b3e'),
 'plant':(7,'SEG3-2815-2865-1dfe1c2486c9a105'),
 'field':(8,'SEG3-3556-3685-b37472f402162885')}
def install(s,ver,ident):
    p=base/f'look{ver}-4k60/passes'/ident/'config';plan=json.load(open(p/'pass.json'))
    assets=p/'assets'
    for name,h in plan['assets'].items():
        with open(assets/name,'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
    sys.path.insert(0,str(assets))
    spec=importlib.util.spec_from_file_location('patch_'+ident,assets/plan['patch'])
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
    mod.apply(s)
def fix(s,slug):
    if slug in patches:install(s,*patches[slug])
    if slug=='air':m.leap()
    if slug=='pivot':m.cross()
    ticks=SAMPLES[slug]
    for o in s.objects:
        if o.type not in ('EMPTY','ARMATURE') or o.library or not o.animation_data or not o.animation_data.action:continue
        if o.name.startswith(('FX','EPIC','PLACEHOLDER')):continue
        for c in list(o.animation_data.action.fcurves):
            if c.array_index!=0 or not c.data_path.endswith('rotation_quaternion'):continue
            cs=m.channels(o,c.data_path)
            if len(cs)!=4:continue
            changes={}
            for k in ticks:
                f=k*.5
                q=Q(m.read(cs,f-.5)).normalized().slerp(Q(m.read(cs,f+.5)).normalized(),.5)
                old=Q(m.read(cs,f)).normalized()
                if abs(q.dot(old))<.99995:changes[f]=q
            if changes:m.write(cs,changes)
    s.frame_set(ticks[0]//2,subframe=.5)
    return ticks

