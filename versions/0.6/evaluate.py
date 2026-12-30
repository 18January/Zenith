"""Independent subset reference and matched first-branch budgets."""
from functools import lru_cache
from itertools import combinations_with_replacement
from fractions import Fraction
from pathlib import Path
import json
from planner import start,score,finish,verify,plan,weights,features

@lru_cache(maxsize=30000)
def reachable(numbers):
    if len(numbers)==1:return {Fraction(numbers[0])}
    result=set()
    for mask in range(1,2**len(numbers)-1,2):
        left=tuple(v for i,v in enumerate(numbers) if mask>>i&1)
        right=tuple(v for i,v in enumerate(numbers) if not (mask>>i&1))
        for a in reachable(left):
            for b in reachable(right):
                result.update((a+b,a-b,b-a,a*b))
                if a:result.add(b/a)
                if b:result.add(a/b)
    return result

def benchmark():
    rows=[]
    for ns in combinations_with_replacement(range(1,17),4):
        if max(ns)<14:continue
        children=start(ns)
        good={k for k,_ in children if 24 in reachable(k)}
        ranked=sorted(children,key=lambda row:score(row[0]),reverse=True)
        answer,meta=plan('make24 '+' '.join(map(str,ns)))
        assert (answer!='No solution.')==bool(good)
        if good:verify(ns,answer)
        def rank(order):
            return next((i for i,(k,_) in enumerate(order,1) if k in good),None)
        greedy=sorted(children,key=lambda row:min(abs(x-24) for x in row[0]))
        residual=sorted(children,key=lambda row:max(features(row[0])[-7:]),reverse=True)
        assert (rank(ranked) or len(children))==meta['branches']
        rows.append(dict(cards=ns,expression=answer,available=len(children),natural=rank(children),nearest=rank(greedy),residual=rank(residual),neural=rank(ranked)))
    stats=dict(total=len(rows),solvable=sum(bool(r['neural']) for r in rows))
    for key in ['natural','nearest','residual','neural']:
        stats[key]=dict(hits=[sum(bool(r[key]) and r[key]<=n for r in rows) for n in [1,3,5]],
                        branches=sum(r[key] or r['available'] for r in rows))
    print(stats)
    Path(__file__).with_name('evaluation.json').write_text(json.dumps(dict(summary=stats,cases=rows)))
if __name__=='__main__':benchmark()
