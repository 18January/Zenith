from pathlib import Path
import json
def get(mode):
    return [json.loads(line) for line in Path('evidence/'+mode+'.jsonl').read_text().splitlines()]
import sys
a,b=([json.loads(l) for l in Path(p).read_text().splitlines()] for p in sys.argv[1:]) if len(sys.argv)==3 else (get('base'),get('agent'))
assert len(a)==len(b)==72
for i,(x,y) in enumerate(zip(a,b)):
    assert x['id']==y['id']==i and all(x[k]==y[k] for k in ['group','prompt_sha','expected'])
    for z in (x,y):
        assert z['correct']==(z['meta'].get('finish')!='length' and z['expected'].casefold()==z['actual'].strip().casefold())
print('| Set | Qwen | Zenith | Base truncations | Agent truncations | Zenith model calls |')
print('|---|---:|---:|---:|---:|---:|')
for name,rows in [('Original questions',range(40)),('Solver templates',[i for i in range(40) if b[i]['meta']['calls']==0]),('Other original questions',[i for i in range(40) if b[i]['meta']['calls']]),('GSM8K sample',range(40,72))]:
    scores=[str(sum(r[i]['correct'] for i in rows))+'/'+str(len(rows)) for r in [a,b]]
    cut=[str(sum(r[i]['meta'].get('finish')=='length' for i in rows)) for r in [a,b]]
    print('| '+' | '.join([name]+scores+cut+[str(sum(b[i]['meta']['calls'] for i in rows))])+' |')
