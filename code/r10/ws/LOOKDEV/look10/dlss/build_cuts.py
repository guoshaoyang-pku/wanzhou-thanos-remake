from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'rollout/cloud/out'
def read(f):return json.loads(f.read_text())
maps=read(OUT/'look6-native-preflight/cuts.json')
recipe=read(OUT/'look6-4k60/config/recipe.json')
exposures=read(OUT/'look6-4k60/native-exposures.json')
master=read(ROOT/'look9/production/assemblies/a2439a3dff6526cd/delivery.json')
timeline=[]
for j in sorted(recipe['jobs'],key=lambda a:a['timeline_first']):
    tag=j['tag']
    assert len(timeline)==j['timeline_first']
    src=exposures[f"{tag}_{j['first']}_{j['last']}"]
    cams=src.get('cameras',['white'])
    if tag!='TAIL':
        assert [maps[tag]['start'],maps[tag]['end']]==recipe['scenes'][tag]['native_range']
    markers=maps.get(tag,{}).get('markers',[])
    for tick in range(j['first'],j['last']+1):
        cam=next((cam for f,cam in reversed(markers) if 2*f<=tick),cams[0])
        assert cam in cams,(tag,tick,cam,cams)
        timeline.append((tag,cam))
assert len(timeline)==6884
for v,name in [(7,'4183353cf28c637f'),(8,'b564a869d04039f6'),(9,'a2439a3dff6526cd')]:
    jobs=read(ROOT/f'look{v}/production/assemblies/{name}/config/assembly.json')['jobs']
    for j in jobs.values():
        for k,frame in j['replacements'].items():
            tick=int(k)+j['timeline_first']-j['first']
            assert timeline[tick][0]==j['tag']
            timeline[tick]=(j['tag'],frame['camera'])
cuts=[i for i,x in enumerate(timeline) if not i or x!=timeline[i-1]]
shots=[dict(start=a,end=b,tag=timeline[a][0],camera=timeline[a][1]) for a,b in zip(cuts,cuts[1:]+[6884])]
(HERE/'cuts.json').write_text(json.dumps(dict(cuts=cuts,shots=shots,frames=6884,fps=60,sha256=master['sha256']),indent=1,ensure_ascii=False)+'\n')
print(len(cuts),cuts)
