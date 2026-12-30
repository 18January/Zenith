"""Truth tables over explicit premises. Restrict syntax before evaluation."""
import ast,itertools,re
def logic(prompt):
    lines=prompt.splitlines()
    if not 2<=len(lines)<=14 or lines[0]!='logic' or not lines[-1].startswith('? '): raise ValueError
    names=set()
    def compile_rule(s):
        if len(s)>320 or not re.fullmatch('[a-z ()]+',s):raise ValueError
        def build(n):
            if isinstance(n,ast.Name) and len(n.id)==1:
                names.add(n.id)
                return lambda d:d[n.id]
            if isinstance(n,ast.BoolOp):
                f=all if isinstance(n.op,ast.And) else any
                items=list(map(build,n.values))
                return lambda d:f(t(d) for t in items)
            if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.Not):
                inner=build(n.operand)
                return lambda d:not inner(d)
            raise ValueError
        return build(ast.parse(s.strip(),mode='eval').body)
    rules=list(map(compile_rule,lines[1:-1]))
    query=compile_rule(lines[-1][2:])
    if len(names)>12:raise ValueError
    witnesses={}
    matches=0
    for values in itertools.product([False,True],repeat=len(names)):
        d=dict(zip(sorted(names),values))
        if all(rule(d) for rule in rules):
            matches+=1
            witnesses.setdefault('true' if query(d) else 'false',d)
    status='inconsistent' if not matches else 'undetermined' if len(witnesses)==2 else 'entailed' if 'true' in witnesses else 'refuted'
    return status,dict(tool='propositional logic',witnesses=witnesses,matches=matches,assignments=2**len(names))
