"""Evaluate a bounded sequence of named exact tasks without persisting it."""
import json,re
from fractions import Fraction

def run(s,dispatch):
    steps=json.loads(s[5:])
    if type(steps)!=list or not 1<=len(steps)<=8:raise ValueError
    values={};records=[]
    for step in steps:
        if type(step)!=dict or set(step)!={'name','task'}:raise ValueError
        name,task=step['name'],step['task']
        if type(name)!=str or not re.fullmatch('[a-z][a-z0-9_]{0,20}',name) or name in values:raise ValueError
        if type(task)!=str or len(task)>2048 or not task.startswith(('calc ','count ','route ','bayes ','schedule\n','prove ','compare x in ','logic\n')):raise ValueError
        def replace(m):
            result=values.get(m[1])
            if result is None or not re.fullmatch(r'-?[0-9]+(?:/[1-9][0-9]*)?',result) or len(result)>120:
                raise ValueError
            if task.startswith('calc '):return '('+result+')'
            if not result.isdecimal():raise ValueError
            return result
        expanded=re.sub(r'\$([a-z][a-z0-9_]*)',replace,task)
        if '$' in expanded or len(expanded)>2048:raise ValueError
        value,meta=dispatch(expanded)
        values[name]=value
        records.append(dict(name=name,output=value,tool=meta['tool']))
    return value,dict(tool='exact workflow',steps=records)
