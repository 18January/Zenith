"""Local natural-language front end. Executable outputs are closed math grammars."""
import re
from exact import exact,eligible,calculate
from proofs import parse,poly

class Budget(Exception):pass

def translate(messages):
    from server import solve
    if messages[-1]['role']!='user':raise ValueError('End the conversation with a user message.')
    text=messages[-1]['content'].strip()
    def task(s):
        ans,m=exact(s,solve)
        return ans,m['tool'],s
    if eligible([messages[-1]]):return task(text)
    if len(text)>4096:return None
    # Whole-question matches only. A prior result is a numeric literal, never code.
    prompt=text.lower().rstrip('?.!').strip()
    prev=messages[-2]['content'].strip() if len(messages)>1 and messages[-2]['role']=='assistant' else ''
    if re.fullmatch(r'-?[0-9]{1,40}(?:/[1-9][0-9]{0,39}|\.[0-9]{1,40})?',prev):
        m=re.fullmatch(r'(?:now )?(multiply|divide|increase|decrease) (?:that|it|the result) by (\d+(?:\.\d+)?)(%?)',prompt)
        if m:
            op=dict(multiply='*',divide='/',increase='+',decrease='-')[m[1]]
            rhs=m[2]
            if m[3]:rhs='('+rhs+'/100)' if op in '*/' else '(('+prev+')*'+rhs+'/100)'
            return task('calc ('+prev+')'+op+rhs)
        prompt=re.sub(r'\b(?:that|the result|it)\b','('+prev+')',prompt)
    q=re.sub(r'^(?:please )?(?:what is|calculate|compute|evaluate|simplify)\s+','',prompt)
    q=re.sub(r'[.?] (?:give|return) (?:a |the )?(?:reduced |simplified )?fraction(?: or integer)?$','',q)
    m=re.fullmatch(r'(\d+(?:\.\d+)?)\s*(?:%|percent) of (\d+(?:\.\d+)?)',q)
    if m:return task(f'calc {m[1]}*{m[2]}/100')
    for word,op in [('multiplied by','*'),('times','*'),('divided by','/'),('plus','+'),('minus','-')]:
        q=q.replace(' '+word+' ',' '+op+' ')
    q=q.replace('×','*').replace('÷','/').replace('−','-')
    if re.fullmatch(r'[0-9 +*/().-]+',q) and re.search(r'[+*/-]',q):
        return task('calc '+q)
    # Cardinality of distinct unordered selections in an inclusive integer interval.
    m=re.fullmatch(r'how many (?:sets|groups|combinations) of (two|three|four|five|[2-5]) distinct integers (?:from|between) (-?\d+) (?:to|and) (-?\d+) inclusive (?:sum|add up) to (-?\d+)',prompt)
    if m:
        n=int(m[1]) if m[1].isdigit() else ['two','three','four','five'].index(m[1])+2
        names='abcde'[:n]
        return task('count '+','.join(names)+' in '+m[2]+'..'+m[3]+chr(10)+'+'.join(names)+'='+m[4]+''.join(chr(10)+a+'<'+b for a,b in zip(names,names[1:])))
    m=re.fullmatch(r'(?:what is|find|compute) the coefficient of x(?:\^(\d{1,2}))? in ([0-9x +()*^-]+)',prompt)
    if m:
        src=re.sub(r'(?<=\d)(?=x|\()|(?<=\))(?=\(|x)','*',m[2].replace('^','**'))
        coeffs=poly(parse(src));k=int(m[1] or 1)
        return str(coeffs[k] if k<len(coeffs) else 0),'polynomial coefficient',src
    head,sep,edges=text.partition(chr(10))
    m=re.fullmatch(r'(?:find|compute) the (?:minimum cost|shortest distance) from (\w+) to (\w+) using directed edges(?: \(from to cost\))?(?:, or return unreachable)?[.:]?',head,re.I)
    if m and sep:return task(f'route {m[1]} {m[2]}'+chr(10)+edges)
    return None

RULE=('For a numerical word problem, if possible reply with a single arithmetic expression using only the problem numbers, parentheses and + - * /. '
      'Example: three boxes of 12 with five removed -> 3*12-5. Do not add an equals sign. '
      'For all other tasks answer normally. Do not emit code to execute.')

def answer(messages,complete,limit=256,cap=1):
    r=translate(messages)
    if r:
        result,name,expr=r
        return result,dict(route=name,translation=expr,calls=0,tokens=0,status='computed for parsed input',stages=[])
    if cap<1:raise Budget
    prompt=messages[-1]['content']
    is_math=bool(re.search(r'\d',prompt) and re.search(r'\b(?:how many|how much|total|amount|costs?|remaining|sum|probability|hours|times|percent)\b',prompt,re.I))
    data=[dict(m) for m in messages]
    if is_math:
        if data[0]['role']=='system':data[0]['content']+=chr(10)+RULE
        else:data.insert(0,dict(role='system',content=RULE))
    text,tokens,finish=complete(data,limit)
    meta=dict(route='local model',calls=1,tokens=tokens,finish=finish,status='unverified',stages=[])
    if finish=='length':return 'Generation stopped at the token limit.',dict(meta,status='truncated')
    if is_math and re.fullmatch(r'[0-9 +*/().-]+',text) and re.search(r'[+*/-]',text):
        try:
            result,_=calculate(text)
            return result,dict(meta,translation=text,route='model + calculator',status='arithmetic checked, translation unverified')
        except (ValueError,ArithmeticError,SyntaxError,RecursionError):pass
    return text or 'No answer generated.',meta
