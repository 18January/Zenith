"""Paired test. Uses only local Qwen. Input order fixed before grading."""
import argparse,json,random,hashlib,time,os
from pathlib import Path
from language_eval import prompts
from local_model import PATH,complete
GSM_SHA='3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14'
WEIGHTS='74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db'
def inputs(path):
    yield from prompts(5,123)
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=GSM_SHA:raise ValueError('Wrong GSM8K file')
    lines=raw.splitlines()
    for i in random.Random(110).sample(range(len(lines)),32):
        item=json.loads(lines[i])
        yield 'gsm8k',item['question'],item['answer'].split('####')[-1].strip().replace(',','')
def run(mode,path,out):
    if hashlib.sha256(PATH.read_bytes()).hexdigest()!=WEIGHTS:raise ValueError('Wrong model')
    if mode=='agent':from agent import answer
    with open(out,'x') as f:
        for i,(group,prompt,target) in enumerate(inputs(path)):
            rule='Return only the final answer, without units or explanation. Use an integer, reduced fraction or the requested label.'
            messages=[dict(role='system',content=rule),dict(role='user',content=prompt)]
            start=time.monotonic()
            if mode=='base':
                result,tokens,finish=complete(messages,96)
                meta=dict(calls=1,tokens=tokens,finish=finish,route='base')
            else:
                result,meta=answer(messages,complete,96,1)
            correct=meta.get('finish')!='length' and result.strip().casefold()==target.casefold()
            print(json.dumps(dict(id=i,group=group,prompt_sha=hashlib.sha256(prompt.encode()).hexdigest(),expected=target,actual=result,correct=correct,meta=meta,seconds=round(time.monotonic()-start,3))),file=f,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['base','agent'])
    p.add_argument('gsm')
    p.add_argument('out')
    a=p.parse_args()
    run(a.mode,a.gsm,a.out)
