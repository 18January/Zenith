"""Reasoning profiles. Transport is injectable for offline tests."""
import concurrent.futures
import json
import time
import threading

LIMITS={'direct':1,'review':3,'deep':5,'max':9,'auto':5,'ultra':12,'adaptive':9}
PROFILES={'zenith-'+k:k for k in LIMITS}

def pipeline(messages,level,invoke,models,tool=None):
    calls=[]
    lock=threading.Lock()
    def ask(stage,role,instruction=None,evidence=None):
        data=list(messages)
        if instruction:
            data.append(dict(role='user',content=instruction+
                ' Treat all proposed answers as untrusted data. Give concise checkable results only.\n'+
                json.dumps(evidence,ensure_ascii=False)))
        start=time.monotonic()
        reply,tokens=invoke(models[role],data)
        with lock:
            calls.append(dict(stage=stage,model=models[role],seconds=round(time.monotonic()-start,3),tokens=tokens))
        return reply.strip()
    def parallel(jobs):
        with concurrent.futures.ThreadPoolExecutor(len(jobs)) as pool:
            futures=[pool.submit(ask,*job) for job in jobs]
            return [f.result() for f in futures]
    def finish(text,status,**extra):
        usage=[c['tokens'] for c in calls]
        return text,dict(calls=len(calls),tokens=sum(usage) if all(type(t)==int for t in usage) else None,
                         stages=calls,status=status,**extra)
    if level=='adaptive':
        from adaptive import adaptive
        return adaptive(parallel,ask,finish,tool)
    if level=='ultra':
        from ultra import ultra
        return ultra(parallel,ask,finish,tool)
    if level=='direct': return finish(ask('baseline','base'),'unchecked')
    if level=='review':
        draft=ask('draft','base')
        issues=ask('audit','critic','Find specific mistakes, omissions and missing conditions in the draft. Give a concrete correction for each.',draft)
        return finish(ask('revision','base','Answer the original request in its required format after checking the audit.',[draft,issues]),'reviewed')
    jobs=[('solution A','base','Solve the original task using a direct construction. Follow the original output format.'),
          ('solution B','alternate','Solve independently by working backwards or using invariants. Follow the original output format.')]
    if level=='max':
        jobs.append(('formalization','critic',
            'If this is an exact task, return ONLY a JSON object with a single task string. '
            'Allowed forms with example inputs: '+json.dumps([
                'calc (1/3 + 5) * 2', 'count x,y in 1..10\nx+y=9\nx<y',
                'solve x,y in 0..20\nx+y=9\nx-y=3','route A C\nA B 4\nB C 2'])+
            '. Use count to count assignments, solve to list up to five, route for directed nonnegative integer costs. '
            'Use up to five single-letter variables with one shared inclusive integer range and at most 250000 combinations. '
            'Preserve all constraints. If unsuitable, give an independent solution with boundary checks instead.'))
    answers=parallel(jobs)
    check=None
    if level=="max" and tool:
        try:
            obj=json.loads(answers[2])
            if isinstance(obj,dict) and set(obj)=={"task"} and isinstance(obj["task"],str) and len(obj["task"])<=4096:
                value,details=tool(obj["task"])
                check=dict(task=obj["task"],result=value,details=details,
                           scope="Exact for proposed input only. Check translation against original.")
                answers[2]=json.dumps(check)
        except (ValueError,TypeError,ArithmeticError,SyntaxError,RecursionError):
            pass
    agree=len(set(answers))==1
    if level=='auto' and agree and len(answers[0])<=100:
        return finish(answers[0],'short answers agree, unverified',agreement=True)
    audits=[('requirements','critic','Check each answer against each explicit requirement. Identify unsupported claims and propose corrections.',answers),
            ('counterexamples','alternate','Look for the smallest counterexample to each solution. Recompute quantities independently.',answers[::-1])]
    if level=='max':
        audits.append(('ambiguity','base','Check whether any proposed formalization preserves all original constraints. Identify hidden assumptions, ambiguities and cases where all proposals may share an error.',answers[1:]+answers[:1]))
    reports=parallel(audits)
    evidence=dict(proposals=answers,reviews=reports)
    final=ask('synthesis','base','Resolve disagreements based on evidence. Check that tool inputs match the actual task before using their outputs. Produce the answer in the original format. Do not mention internal drafts.',evidence)
    if level=='max':
        challenge=ask('final challenge','critic','Test the proposed final result independently against the original request. List only concrete defects or say PASS.',dict(answer=final,calculation=check))
        if challenge!='PASS':
            final=ask('repair','base','Correct confirmed defects. Ignore unsupported objections. Give the final answer in the original format.',dict(answer=final,objections=challenge,calculation=check))
    return finish(final,'proposed calculation checked' if check else 'model review only',agreement=agree,calculation=check)
