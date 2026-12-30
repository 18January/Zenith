"""Paired general prompts. Dry-run by default. Only the local gateway receives requests."""
import argparse,os,json,random,urllib.request
from fractions import Fraction
from pipeline import LIMITS
from benchmark import cases

def prompts(n,seed):
    rng=random.Random(seed)
    for family,_,text,label in cases(n,seed):
        yield family,text,label
    for i in range(n):
        a,b,c,d=[rng.randint(2,45) for _ in range(4)]
        yield 'probability',f'A tray has {a} red and {b} white discs with dots, plus {c} red and {d} white plain discs. One disc is chosen uniformly. Given it has a dot, what is the probability it is red? Use a reduced fraction. Fresh draws are independent.',str(Fraction(a,a+b))
        yield 'planning',f'A and B take {a} and {b} hours. C waits for both then takes {c} hours. D needs only A then takes {d} hours. With unlimited parallel resources, how many hours until all work finishes?',str(max(a+c,b+c,a+d))
        low=-rng.randint(2,20)
        yield 'programming',f'In Python for integer x from {low} through 20 inclusive, what is the smallest x for which x//2 differs from (x+1)//2?',str(low if low%2 else low+1)
        names=rng.sample(['badger','rabbit','fox','eagle','crane','raven'],3)
        u,v,w=names
        obs,truth=rng.choice([(f'P is a {u}.','yes'),(f'P is a {w}.','unknown'),(f'P is not a {w}.','no')])
        yield 'logic',f'In a fictional taxonomy every {u} is a {v} and every {v} is a {w}. {obs} Is P a {v}? Answer yes, no or unknown using only these premises.',truth
        yield 'algebra',f'What is the coefficient of x in ({a}x+{b})({c}x-{d})?',str(b*c-a*d)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--live',nargs='+',choices=LIMITS)
    p.add_argument('--allow-calls',type=int,default=0)
    p.add_argument('--per-family',type=int,default=1)
    p.add_argument('--seed',type=int,default=100010)
    args=p.parse_args()
    if not 1<=args.per_family<=100:p.error('per-family must be 1..100')
    items=list(prompts(args.per_family,args.seed))
    modes=args.live or ['direct','adaptive']
    cap=len(items)*sum(LIMITS[m] for m in modes)
    print(json.dumps(dict(tasks=len(items),seed=args.seed,modes=modes,ceiling=cap,live=bool(args.live))))
    if not args.live:return
    if cap>args.allow_calls:p.error('Insufficient call budget. No requests sent.')
    for mode in modes:
        stats=dict(matched=0,calls=0,abstained=0,errors=0)
        for i,(domain,q,label) in enumerate(items):
            payload=dict(model='zenith-'+mode,max_calls=LIMITS[mode],messages=[dict(role='user',content=q+' Return only the answer without units or explanation.')])
            url='http://127.0.0.1:'+str(int(os.getenv('ZENITH_PORT','8787')))+'/v1/chat/completions'
            req=urllib.request.Request(url,json.dumps(payload).encode(),{'Authorization':'Bearer '+os.environ['ZENITH_KEY']})
            with urllib.request.urlopen(req,timeout=1500) as r:result=json.load(r)
            text=result['choices'][0]['message']['content'].strip()
            meta=result['zenith']
            hit=text.casefold()==label.casefold()
            stats['matched']+=hit
            stats['calls']+=meta['calls']
            stats['abstained']+=meta['status']=='abstained'
            print(json.dumps(dict(mode=mode,case=i,domain=domain,matched=hit,status=meta['status'],calls=meta['calls'])))
        print(json.dumps(dict(mode=mode,total=len(items),**stats)))
if __name__=='__main__':main()
