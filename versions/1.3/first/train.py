"""Train the small value network. Only this script requires NumPy."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from itertools import combinations_with_replacement
from pathlib import Path
import json,numpy as np
from planner import start,features,finish
SEED=60630
def data():
    groups=[{}, {}, {}]
    for nums in combinations_with_replacement(range(1,14),4):
        group=groups[0 if max(nums)<=9 else 1 if max(nums)==10 else 2]
        for key,state in start(nums):group[key]=state
    # Remove all validation and holdout states from fitting.
    for i in [0,1]:
        for g in groups[i+1:]:
            for key in g:groups[i].pop(key,None)
    return groups

if __name__=='__main__':
    train,val,test=data()
    print('unique triples',len(train),len(val),len(test),flush=True)
    def pairs(group):
        return np.array([features(k) for k in group],float),np.array([int(bool(finish(v))) for v in group.values()])
    x,y=pairs(train);vx,vy=pairs(val)
    mean=x.mean(0);std=np.maximum(x.std(0),.05)
    x=(x-mean)/std;vx=(vx-mean)/std
    rng=np.random.default_rng(SEED)
    w=rng.normal(0,.15,(x.shape[1],32));b=np.zeros(32);v=rng.normal(0,.15,32);c=np.zeros(1)
    params=[w,b,v,c];m=[np.zeros_like(p) for p in params];s=[p.copy() for p in m]
    best=1e10;t=0
    for epoch in range(150):
        order=rng.permutation(len(x))
        for j in range(0,len(order),64):
            ids=order[j:j+64];a=x[ids];h=np.tanh(a@w+b)
            dz=(1/(1+np.exp(-(h@v+c)))-y[ids])/len(ids)
            dh=dz[:,None]*v*(1-h*h)
            t+=1
            for i,g in enumerate([a.T@dh,dh.sum(0),h.T@dz,dz.sum()]):
                m[i]=.9*m[i]+.1*g;s[i]=.999*s[i]+.001*g*g
                params[i]-=.005*(m[i]/(1-.9**t))/(np.sqrt(s[i]/(1-.999**t))+1e-8)
        logits=np.tanh(vx@w+b)@v+c
        loss=float(np.mean(np.logaddexp(0,logits)-vy*logits))
        if loss<best:
            best=loss
            record=dict(seed=SEED,epoch=epoch+1,train=len(x),validation=len(vx),unseen=len(test),validation_loss=loss,mean=mean.tolist(),std=std.tolist(),hidden=w.T.tolist(),bias=b.tolist(),output=v.tolist(),intercept=float(c[0]))
    Path(__file__).with_name('weights.json').write_text(json.dumps(record))
    print('epoch',record['epoch'],'validation loss',best)
