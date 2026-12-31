"""Deterministic tools for explicitly specified tasks."""
import ast
import heapq
import operator
import re
from fractions import Fraction

OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}

def calculate(source):
    if len(source)>512 or not re.fullmatch(r'[0-9 +*/().-]+',source):
        raise ValueError
    tree=ast.parse(source,mode='eval')
    if sum(1 for _ in ast.walk(tree))>100:
        raise ValueError
    def visit(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):
            return Fraction(ast.get_source_segment(source,n))
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):
            return -visit(n.operand)
        if isinstance(n,ast.BinOp) and type(n.op) in OPS:
            return OPS[type(n.op)](visit(n.left),visit(n.right))
        raise ValueError
    return str(visit(tree.body)),dict(tool='rational arithmetic')

def route(task):
    head,*edges=task.splitlines()
    _,start,end=head.split()
    vertices={start,end}
    if not 1<=len(edges)<=1000: raise ValueError
    adj={}
    for row in edges:
        a,b,c=row.split()
        if not re.fullmatch('[0-9]{1,9}',c): raise ValueError
        adj.setdefault(a,[]).append((b,int(c)))
        vertices.update((a,b))
    if any(not re.fullmatch('[A-Za-z0-9_]{1,32}',n) for n in vertices): raise ValueError
    dist={start:0}
    prev={}
    queue=[(0,start)]
    while queue:
        cost,u=heapq.heappop(queue)
        if cost!=dist[u]: continue
        for v,w in adj.get(u,[]):
            if cost+w<dist.get(v,float('inf')):
                dist[v]=cost+w
                prev[v]=u
                heapq.heappush(queue,(cost+w,v))
    path=[]
    if end in dist:
        path=[end]
        while path[-1]!=start: path.append(prev[path[-1]])
    return str(dist.get(end,'unreachable')),dict(tool='directed shortest path',path=path[::-1],edges=len(edges))

def exact(prompt,solve):
    s=prompt.strip()
    if s.startswith('flow '):
        from workflow import run
        return run(s,lambda q:exact(q,solve))
    from proofs import prove,compare
    from domains import schedule,bayes
    for prefix,fn in [('prove ',prove),('compare x in ',compare),('schedule\n',schedule),('bayes ',bayes)]:
        if s.startswith(prefix):return fn(s)
    if s.startswith('make24 '):
        from planner import plan
        return plan(s)
    if s.startswith('logic\n'):
        from logic import logic
        return logic(s)
    if s.startswith('calc '): return calculate(s[5:].strip())
    if s.startswith('route '): return route(s)
    count=s.startswith('count ')
    result,meta=solve('solve '+s[6:] if count else s)
    meta['tool']='bounded integer search'
    return str(meta['matches']) if count else result,meta

def eligible(messages):
    return (len(messages)==1 and messages[0]['role']=='user' and
            re.match(r'^(?:flow \[|prove [x0-9 +*()=\-]+$|compare x in -?\d+\.\.-?\d+\n|bayes \w+\n|schedule\n|make24 [0-9 ]+$|logic\n|calc [0-9 +*/().-]+$|route \S+ \S+\n|(?:solve|count) [a-z](?:,[a-z])* in -?\d+\.\.-?\d+\n)',messages[0]['content'].strip()))
