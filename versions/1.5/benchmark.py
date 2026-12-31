"""Paired evaluations. Default execution uses no network or API keys."""
import argparse, json, os, random, time, urllib.request
from fractions import Fraction
from itertools import permutations
from exact import exact
from server import solve
from pipeline import LIMITS

def cases(n,seed):
    rng=random.Random(seed)
    for i in range(n):
        a,b,c,d=[rng.randint(1,99) for _ in range(4)]
        yield 'arithmetic',f'calc ({a}/10 + {b}/10) / ({c}/{d})',f'Calculate ({a}/10 + {b}/10) / ({c}/{d}). Give a reduced fraction or integer.',str(Fraction((a+b)*d,10*c))
        h=rng.randint(5,20)
        k=rng.randint(1,h*3)
        # Independent reference: derive z from each ordered x,y pair.
        target=sum(x<y<k-x-y<=h for x in range(1,h+1) for y in range(1,h+1))
        yield 'constraints',f'count x,y,z in 1..{h}\nx+y+z={k}\nx<y\ny<z',f'How many sets of three distinct integers between 1 and {h} inclusive sum to {k}?',str(target)
        edges={(u,v):rng.randint(0,20) for u in 'ABCDE' for v in 'ABCDE' if u!=v and rng.random()<.4}
        edges['A','B']=a
        rows='\n'.join(f'{u} {v} {w}' for (u,v),w in edges.items())
        costs=[]
        for length in range(4):
            for mid in permutations('BCD',length):
                path=('A',*mid,'E')
                try: costs.append(sum(edges[e] for e in zip(path,path[1:])))
                except KeyError: pass
        yield 'routes','route A E\n'+rows,'Find the minimum cost from A to E using directed edges (from to cost), or return unreachable.\n'+rows,str(min(costs,default='unreachable'))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--live',nargs='+',choices=list(LIMITS))
    p.add_argument('--per-family',type=int)
    p.add_argument('--seed',type=int,default=505)
    p.add_argument('--allow-calls',type=int,default=0)
    args=p.parse_args()
    n=args.per_family if args.per_family is not None else (1 if args.live else 50)
    if not 1<=n<=1000: p.error('Choose 1..1000 cases per family')
    budget=3*n*sum(LIMITS[m] for m in args.live or [])
    if budget>args.allow_calls: p.error(f'Up to {budget} provider calls. Authorize with --allow-calls {budget}')
    data=list(cases(n,args.seed))
    for mode in args.live or ['exact']:
        hits=dict(arithmetic=0,constraints=0,routes=0)
        calls=0
        start=time.monotonic()
        for category,formal,natural,target in data:
            if args.live:
                payload=dict(model='zenith-'+mode,messages=[dict(role='user',content=natural+' Return only the answer without explanation or units.')])
                url='http://127.0.0.1:'+os.getenv('ZENITH_PORT','8787')+'/v1/chat/completions'
                req=urllib.request.Request(url,json.dumps(payload).encode(),{'Authorization':'Bearer '+os.environ['ZENITH_KEY'],'Content-Type':'application/json'})
                with urllib.request.urlopen(req,timeout=900) as r: result=json.load(r)
                actual=result['choices'][0]['message']['content'].strip()
                calls+=result['zenith']['calls']
            else:
                actual,_=exact(formal,solve)
            if actual==target: hits[category]+=1
            else: print('miss',mode,formal,repr(actual),target)
        print(json.dumps(dict(mode=mode,seed=args.seed,per_family=n,correct=hits,total_correct=sum(hits.values()),total=len(data),calls=calls,seconds=round(time.monotonic()-start,3))))
if __name__=='__main__': main()
