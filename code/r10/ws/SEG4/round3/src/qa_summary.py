"""Summarise geometry_qa.json: per-shot weapon-related crossing frames and contact distances."""
import json,collections
from pathlib import Path
O=Path(__file__).resolve().parents[1];d=json.loads((O/'geometry_qa.json').read_text())
rows=d['rows'];by=collections.OrderedDict();tot=0;bb=0
for r in rows:
    s=by.setdefault(r['shot'],{'n':0,'pairs':collections.Counter(),'any':0})
    s['n']+=1;hit=False
    for k,v in r['triangle_pairs'].items():
        if v:s['pairs'][k]+=1;hit=True
    if hit:s['any']+=1;tot+=1
    if any(r['body_pairs'].values()):bb+=1
out=[f'weapon-related nonzero frames {tot} / {len(rows)}; body-body nonzero frames {bb}']
for k,s in by.items():out.append(f"{k} {s['n']} frames, nonzero {s['any']} {dict(s['pairs'])}")
out.append('contacts '+json.dumps({r['f']:r['contact_upper_bound_m'] for r in rows if 'contact_upper_bound_m' in r}))
(O/'qa_summary.txt').write_text('\n'.join(out)+'\n');print('\n'.join(out))
