"""Learned first-move ordering, followed by exact rational search."""
from fractions import Fraction as F
from itertools import combinations
from functools import lru_cache
from pathlib import Path
from math import log1p,tanh
import json,re

def moves(state):
    seen=set()
    for i,j in combinations(range(len(state)),2):
        a,b=state[i],state[j]
        rest=[x for k,x in enumerate(state) if k not in (i,j)]
        for x,y,op in [(a,b,'+'),(a,b,'*'),(a,b,'-'),(b,a,'-'),(a,b,'/'),(b,a,'/')]:
            if op=='/' and not y[0]:continue
            v=x[0]+y[0] if op=='+' else x[0]*y[0] if op=='*' else x[0]-y[0] if op=='-' else x[0]/y[0]
            child=sorted(rest+[(v,'('+x[1]+op+y[1]+')')])
            key=tuple(t[0] for t in child)
            if key in seen:continue
            seen.add(key)
            yield key,child

def start(nums):
    return list(moves([(F(n),str(n)) for n in sorted(nums)]))

def features(triple):
    nums=sorted(map(abs,triple))
    out=[sum(x<0 for x in triple),len(set(nums)),sum(x.denominator>1 for x in nums)]
    for v in nums:
        out.extend([log1p(v),int(bool(v) and (24/v).denominator==1),int(v.denominator==1),int(v<=1)])
    for a,b in combinations(nums,2):
        out.extend([int(a==b),int(bool(a) and (b/a).denominator==1),
                    log1p(abs(24-a*b)),log1p(abs(24-a-b))])
    # No remaining search or solvability labels are used at prediction time.
    a,b,c=nums
    out.extend([log1p(abs(24-a*b*c)),log1p(abs(24-a-b-c))])
    # Continuous residuals for common forms. These ignore signs, grouping
    # constraints and division chains and cannot certify a branch.
    forms=[[],[],[],[],[]]
    for x,y,z in [(a,b,c),(b,c,a),(c,a,b)]:
        for group,candidates in zip(forms,[(x*y+z,abs(x*y-z)),(x*(y+z),x*abs(y-z)),
                (abs(x+y-z),),(abs(x+y)/z if z else 0,abs(x-y)/z if z else 0),
                (x*y/z if z else 0,)]):
            group.extend(abs(24-v) for v in candidates)
    out.extend(1/(1+float(min(g)))**2 for g in forms)
    out.extend(1/(1+float(abs(24-v)))**2 for v in (a+b+c,a*b*c))
    return out

@lru_cache(maxsize=1)
def weights():
    return json.loads(Path(__file__).with_name('weights.json').read_text())

@lru_cache(maxsize=16384)
def score(key):
    w=weights()
    x=[(v-m)/d for v,m,d in zip(features(key),w['mean'],w['std'])]
    return sum(o*tanh(b+sum(i*j for i,j in zip(x,row))) for row,b,o in zip(w['hidden'],w['bias'],w['output']))+w['intercept']

def finish(state):
    if len(state)==1:return state[0][1] if state[0][0]==24 else None
    for _,child in moves(state):
        result=finish(child)
        if result:return result

def verify(nums,expr):
    from exact import calculate
    if sorted(map(int,re.findall('[0-9]+',expr)))!=sorted(nums) or calculate(expr)[0]!='24':
        raise ValueError('Invalid arithmetic witness')

def plan(prompt):
    if not re.fullmatch(r'make24(?: [1-9][0-9]?){4}',prompt):raise ValueError
    nums=list(map(int,prompt.split()[1:]))
    children=start(nums)
    children.sort(key=lambda item:score(item[0]),reverse=True)
    for i,(_,state) in enumerate(children,1):
        expr=finish(state)
        if expr:
            verify(nums,expr)
            break
    return expr or 'No solution.',dict(tool='Zenith 24 • neural search',branches=i,
           available=len(children),witness_checked=bool(expr),exhausted=not expr)
