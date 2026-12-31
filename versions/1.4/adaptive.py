"""Adaptive review with a fixed ceiling. Provider answers stay unverified."""
import json

def adaptive(parallel,ask,finish,tool):
    fmt=('Give the requested answer. If a single calculation captures the whole request, '
         'you may instead return ONLY a JSON object with one task field containing a '
         'Zenith command, for example {"task":"calc 7/12 + 3/5"}. '
         'Other formats include prove (x+1)**2 = x*x+2*x+1 and compare x in -5..5 followed by two expressions on separate lines.')
    answers=parallel([('proposal','base',fmt),('alternative','alternate',fmt+' Check using a different method.')])
    evidence=[]
    for answer in answers:
        try:
            obj=json.loads(answer)
            if isinstance(obj,dict) and set(obj)=={'task'} and isinstance(obj['task'],str) and len(obj['task'])<=2048 and tool:
                result,details=tool(obj['task'])
                evidence.append(dict(task=obj['task'],result=result,tool=details['tool']))
        except (ValueError,TypeError,ArithmeticError,SyntaxError,RecursionError,KeyError):
            pass
    facts=dict(proposals=answers,computations=evidence)
    verdict=ask('agreement audit','critic','Check both answers and translations independently. Reply exactly PASS only if both are correct, complete and in the requested format. Otherwise give a concrete objection.',facts)
    def done(answer,status):
        return finish(answer,status,verified=False,checks=evidence,translation='Proposed inputs only',review_passes=int(status!='abstained'))
    if answers[0]==answers[1] and verdict=='PASS' and not answers[0].startswith('{') and not evidence:
        return done(answers[0],'agreement reviewed, unverified')
    critique=ask('counterexample','alternate','Find overlooked constraints, unit errors or counterexamples. Verify calculations against the original wording.',facts)
    answer=ask('resolution','base','Resolve differences using evidence. Answer in the requested format.',dict(facts,audit=verdict,critique=critique))
    rule='Check the final answer against the original task. Return exactly PASS or a specific objection.'
    check=ask('validation','critic',rule,dict(answer=answer,computations=evidence))
    if check=='PASS':
        return done(answer,'resolution reviewed, unverified')
    answer=ask('repair','base','Correct supported objections and answer the original request.',dict(answer=answer,objection=check))
    votes=parallel([('final accuracy','critic',rule,answer),('final scope','alternate',rule+' Check assumptions.',answer)])
    if votes==['PASS','PASS']:
        return done(answer,'repair reviewed, unverified')
    return done('Unresolved objections remain. Please clarify the request.','abstained')
