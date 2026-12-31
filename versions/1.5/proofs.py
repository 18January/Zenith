"""Polynomial normalization and bounded integer expression equivalence."""
import ast,operator,re
from itertools import zip_longest

def parse(s):
    if len(s)>320 or not re.fullmatch(r'[x0-9 +*/%()\-]+',s):raise ValueError
    tree=ast.parse(s.strip(),mode='eval')
    if sum(1 for _ in ast.walk(tree))>80:raise ValueError
    return tree.body

def check(p):
    while len(p)>1 and p[-1]==0:p.pop()
    if len(p)>65 or any(abs(c).bit_length()>512 for c in p):raise ValueError
    return p

def times(a,b):
    out=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):out[i+j]+=x*y
    return check(out)

def poly(t):
    if isinstance(t,ast.Name) and t.id=='x':return [0,1]
    if isinstance(t,ast.Constant) and type(t.value)==int:return check([t.value])
    if isinstance(t,ast.UnaryOp) and isinstance(t.op,ast.USub):return [-x for x in poly(t.operand)]
    if not isinstance(t,ast.BinOp):raise ValueError
    a=poly(t.left)
    if isinstance(t.op,ast.Pow):
        if not isinstance(t.right,ast.Constant) or type(t.right.value)!=int or not 0<=t.right.value<=16:raise ValueError
        result=[1]
        for _ in range(t.right.value):result=times(result,a)
        return result
    b=poly(t.right)
    if isinstance(t.op,ast.Mult):return times(a,b)
    if isinstance(t.op,(ast.Add,ast.Sub)):
        sign=1 if isinstance(t.op,ast.Add) else -1
        return check([x+sign*y for x,y in zip_longest(a,b,fillvalue=0)])
    raise ValueError

def value(p,x):
    v=0
    for c in reversed(p):v=v*x+c
    return v

def prove(s):
    a,b=map(lambda part:poly(parse(part)),s[6:].split('='))
    meta=dict(tool='polynomial identity',left=a,right=b,order='constant first')
    if a==b:return 'proved',meta
    for x in range(max(len(a),len(b))):
        if value(a,x)!=value(b,x):
            return 'disproved',dict(meta,counterexample=dict(x=x,left=value(a,x),right=value(b,x)))
    raise ArithmeticError

OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,
     ast.FloorDiv:operator.floordiv,ast.Mod:operator.mod}

def compile_int(t):
    if isinstance(t,ast.Name) and t.id=='x':return lambda x:x
    if isinstance(t,ast.Constant) and type(t.value)==int and t.value<=10**9:return lambda x:t.value
    if isinstance(t,ast.UnaryOp) and isinstance(t.op,ast.USub):
        fn=compile_int(t.operand)
        return lambda x:-fn(x)
    if isinstance(t,ast.BinOp) and type(t.op) in OPS:
        a,b=compile_int(t.left),compile_int(t.right)
        return lambda x:OPS[type(t.op)](a(x),b(x))
    raise ValueError

def compare(s):
    header,left,right=s.splitlines()
    m=re.fullmatch(r'compare x in (-?[0-9]{1,7})\.\.(-?[0-9]{1,7})',header)
    if not m:raise ValueError
    lo,hi=map(int,m.groups())
    if not 0<=hi-lo<10000:raise ValueError
    f,g=compile_int(parse(left)),compile_int(parse(right))
    for x in range(lo,hi+1):
        def run(fn):
            try:return fn(x)
            except ZeroDivisionError:return 'undefined'
        a,b=run(f),run(g)
        if a!=b or a=='undefined':
            return ('different' if a!=b else 'undefined'),dict(tool='bounded code comparison',checked=x-lo+1,counterexample=dict(x=x,left=a,right=b))
    return 'equivalent in range',dict(tool='bounded code comparison',checked=hi-lo+1)
