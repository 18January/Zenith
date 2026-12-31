"""Offline replay of interval plans. Optional path to the Starstruck validation JSONL."""
import csv, importlib.util, json, random, sys
from pathlib import Path
from collections import defaultdict

HERE=Path(__file__).resolve().parent
def load(v):
    spec=importlib.util.spec_from_file_location('screen',HERE.parent/'versions'/v/'screening.py')
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
models=[load('1.'+str(i)) for i in range(2,6)]
rows=[]
def score(group,name,request,wrong,event=None):
    for model in models:
        v=model.VERSION
        params=dict(request,budget=4096)
        if v=='1.5':
            params.update(event=event,margin=10 if group=='replay' else 3 if group in ('pandas','numpy') else 1)
        probes=model.plan(**params)['probes']
        assert len(probes)==len(set(probes))
        for k in (5,64):
            assert model.plan(**dict(params,budget=k))['probes']==probes[:k]
        missed=[p for p in probes if p in wrong]
        pos=probes.index(missed[0])+1 if missed else 0
        if v=='1.5':
            ev=model.evaluate(lambda x:x not in wrong,**params)
            assert ev['exhaustive_plan'] and ev['failures']==missed
            assert bool(pos)==bool(wrong)
        rows.append((group,name,v,int(bool(wrong)),pos,len(probes)))

def fresh():
    rng=random.Random(int((HERE/'seed.txt').read_text()))
    for j in range(400):
        n=rng.randint(120,900)
        c=rng.randint(15,n-15)
        checks=[c+1,c,n-1,c-1,0,1,-1,n+1,n]
        # Four equally sized families. Two use new patterns of interior gaps.
        family=['single','periodic','endpoint','renewal'][j%4]
        if family=='single':wrong={rng.randrange(2,n-2)}
        if family=='periodic':wrong=set(range(rng.randrange(2,25),n,rng.randrange(25,60)))
        if family=='endpoint':wrong={rng.choice([-1,0,n-1,n,n+1])}
        if family=='renewal':wrong={rng.choice(['active','cancelled'])}
        score('fresh',family+str(j),dict(start=0,end=n,checks=checks,renewal=family=='renewal'),wrong,c)

def replay(path):
    for r in map(json.loads,Path(path).read_text().splitlines()):
        if r['real']:
            # The archived errors contain the outcomes of the dense library grid.
            checks=[r['coords'][i] for i in r['orders']['Zenith']]
            wrong=set(r['errors'])
            request=dict(start=0,end=100,checks=checks)
            group='pandas' if r['group']=='between' else 'numpy'
        else:
            checks=list(dict.fromkeys(r['start']+int(i[1:]) for i in r['orders']['Zenith'] if i.startswith('t')))
            wrong=set()
            for a,b in r['ranges']:
                wrong.symmetric_difference_update(range(a,b))
            if r['renew']:wrong.add('active')
            group='replay'
            request=dict(start=r['start'],end=r['end'],checks=checks,renewal=r['renew'])
        assert bool(wrong)==r['faulty']
        score(group,r['id'],request,wrong,r.get('cancel'))

if __name__=='__main__':
    fresh()
    if len(sys.argv)>1:replay(sys.argv[1])
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['group','version','faulty','controls','first','five','64','all','mean_plan_length'])
    for group in dict.fromkeys(r[0] for r in rows):
        for m in models:
            sample=[r for r in rows if r[0]==group and r[2]==m.VERSION]
            bad=[r for r in sample if r[3]]
            writer.writerow([group,m.VERSION,len(bad),len(sample)-len(bad),
                *(sum(0<r[4]<=k for r in bad) for k in (1,5,64,4096)),
                round(sum(r[5] for r in bad)/len(bad),2)])
    if len(sys.argv)>2:
        with open(sys.argv[2],'w') as f:
            w=csv.writer(f);w.writerow(['group','case','version','faulty','first_failure_or_zero','length'])
            w.writerows(rows)
