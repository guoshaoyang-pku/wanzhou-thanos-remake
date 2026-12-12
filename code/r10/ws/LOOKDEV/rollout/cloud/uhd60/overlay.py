"""Resolve the separately signed shot-level return to original lighting and corrected cut exposures."""
import hashlib,json,time
from common_look6 import BASE,WORK,p

OVER=WORK/'shot-overrides'
RBASE=BASE+'/overrides/shot-repair-v1'
SWORD=tuple(range(1910,1980))
def name(row):
    return p.chunk_name(row['tag'],row['first'],row['last'])
def basepart(row):
    return WORK/'chunks'/(name(row)+'.mp4')
def finalpart(row):
    patch=OVER/'chunks'/(name(row)+'.mp4')
    return patch if patch.exists() else basepart(row)
def wait_for_final_plan():
    finish=OVER/'verified.json'
    while not finish.exists():
        print('WAIT_SHOT_REPAIRS',flush=True)
        time.sleep(45)
def verify_replacements(rows,audit):
    data=json.loads((OVER/'verified.json').read_text())
    recipe=json.loads((OVER/'config/overrides.json').read_text())
    assert p.digest(OVER/'config/overrides.json')==data['recipe']
    assert recipe['base']==(WORK/'config/recipe.sha256').read_text().strip()
    assert set(data['chunks'])=={n for n,source in recipe['chunks'].items() if source['ticks']}
    for r in rows:
        n=name(r)
        if n not in data['chunks']:
            assert finalpart(r)==basepart(r)
            continue
        q=data['chunks'][n]
        assert q['sha256']==p.digest(finalpart(r)) and q['base_sha256']==p.digest(basepart(r))
        assert set(q['changed_ticks'])==set(recipe['chunks'][n]['ticks'])
        audit[n]['final_override']=q
    return data
