"""Exact inference for a finite hypothesis set and precedence planning."""
import re
from fractions import Fraction
from graphlib import TopologicalSorter

def bayes(task):
    header,*rows=task.splitlines()
    _,target=header.split()
    if not 2<=len(rows)<=64:raise ValueError
    prior={};joint={}
    for row in rows:
        key,p,l=row.split()
        if not re.fullmatch('[A-Za-z0-9_]{1,32}',key) or key in prior:raise ValueError
        if not all(re.fullmatch(r'[0-9]{1,9}(?:[./][0-9]{1,9})?',s) for s in (p,l)):raise ValueError
        p,l=Fraction(p),Fraction(l)
        if not 0<=p<=1 or not 0<=l<=1:raise ValueError
        prior[key]=p
        joint[key]=p*l
    total=sum(joint.values())
    if sum(prior.values())!=1 or not total or target not in joint:raise ValueError
    return str(joint[target]/total),dict(tool='Bayes rule',evidence=str(total),posterior={k:str(v/total) for k,v in joint.items()})

def schedule(task):
    _,*rows=task.splitlines()
    if not 1<=len(rows)<=128:raise ValueError
    deps={};duration={}
    for row in rows:
        name,t,*parents=row.split()
        if name in deps or not re.fullmatch('[A-Za-z0-9_]{1,32}',name) or not re.fullmatch('[0-9]{1,8}',t):raise ValueError
        deps[name]=parents
        duration[name]=int(t)
    if any(p not in deps for ps in deps.values() for p in ps):raise ValueError
    finish={};path={}
    for node in TopologicalSorter(deps).static_order():
        parent=max(deps[node],key=finish.get,default=None)
        finish[node]=finish.get(parent,0)+duration[node]
        path[node]=path.get(parent,[])+[node]
    end=max(finish,key=finish.get)
    return str(finish[end]),dict(tool='critical path',path=path[end],finish=finish)
