"""Version 1 scenario suite. No API keys or provider calls."""
from random import Random
import json
from fractions import Fraction
from pathlib import Path
from exact import eligible,exact
from server import solve
from benchmark import cases

def run(seed=1061230):
    rng=Random(seed)
    rows=[]
    def check(group,q,target):
        if not eligible([dict(role='user',content=q)]):raise AssertionError(q)
        answer,meta=exact(q,solve)
        rows.append(dict(group=group,task=q,expected=target,answer=answer))
        if answer!=target:raise AssertionError(rows[-1])
        return meta
    for family,q,_,ans in cases(100,seed):
        check(family,q,ans)
    for i in range(100):
        a,b,c,d,e,f=[rng.randint(1,48) for _ in range(6)]
        delta=0 if i%2 else 1
        cert=check('proof',f'prove ({a}*x+{b})*({c}*x-{d}) = {a*c}*x*x+({b*c-a*d})*x-{b*d+delta}','disproved' if delta else 'proved')
        if delta:
            x=cert['counterexample']['x']
            assert (a*x+b)*(c*x-d)!=a*c*x*x+(b*c-a*d)*x-b*d-delta
        n=2+a%9
        q=f'compare x in -50..50\n(x+{b})//{n}\n(x+{b+delta}-(x+{b+delta})%{n})//{n}'
        r=check('integer code',q,'different' if delta else 'equivalent in range')
        if delta:
            x=r['counterexample']['x']
            assert (x+b)//n!=(x+b+1)//n
        # Generate likelihoods from counts. The reference conditions on the observed subset.
        q=f'bayes red\nred {a+b}/{a+b+c+d} {a}/{a+b}\nblue {c+d}/{a+b+c+d} {c}/{c+d}'
        check('probability',q,str(Fraction(a,a+c)))
        # All paths in a fork/join graph. Randomize row order.
        tasks=[f'A {a}',f'B {b}',f'C {c} A B',f'D {d} A',f'E {e} C D',f'F {f} B']
        rng.shuffle(tasks)
        r=check('scheduling','schedule\n'+'\n'.join(tasks),str(max(a+c+e,b+c+e,a+d+e,b+f)))
        assert sum(dict(zip('ABCDEF',(a,b,c,d,e,f)))[x] for x in r['path'])==max(r['finish'].values())
        p,q,r=rng.sample('abcdefgh',3)
        extra=['',p,'not '+r,p+' and not '+r][i%4]
        task='logic\nnot '+p+' or '+q+'\nnot '+q+' or '+r+'\n'+(extra+'\n' if extra else '')+'? '+q
        check('logic',task,['undetermined','entailed','refuted','inconsistent'][i%4])
    summary={k:sum(r['group']==k for r in rows) for k in sorted({r['group'] for r in rows})}
    print(summary,len(rows))
    Path(__file__).with_name('suite-results.json').write_text(json.dumps(dict(seed=seed,summary=summary,rows=rows)))
if __name__=='__main__':run()
