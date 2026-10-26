"""Generic learners a low-effort agent might try: linear ranking (pairwise
logistic regression) on per-candidate features, trained on the visible logs."""
import numpy as np
from common import P, load
vis = load('visible'); hid = load('heldout')
def feats(state, rich):
    now=state['now']; W=state['waiting']; hist=state['history']; jobs=state['jobs']
    last=jobs[hist[-1]['chosen']]['family'] if hist else None
    b=P.bypass_counts(hist,[j['id'] for j in W])
    F=[]
    for j in W:
        f=[j['due']-now, j['proc'], float(j['family']==last), float(j['cls']=='rush')]
        if rich:
            f+= [b[j['id']], b[j['id']]*(j['cls']=='rush'), float(j['cls']=='rush' and j['due']-now<70), len(W)*j['proc']]
        F.append(f)
    return np.array(F,float)
def dataset(streams,rich):
    X=[];groups=[]
    for s in streams:
        byid={j['id']:j for j in s['jobs']}
        for i,d in enumerate(s['decisions']):
            st={'now':d['time'],'waiting':[byid[j] for j in d['waiting']],'history':s['decisions'][:i],'jobs':byid}
            groups.append((feats(st,rich),[j for j in d['waiting']].index(d['chosen'])))
    return groups
def train(groups,dim,iters=400,lr=0.05):
    w=np.zeros(dim); pairs=[]
    for F,c in groups:
        for k in range(len(F)):
            if k!=c: pairs.append(F[c]-F[k])
    X=np.array(pairs); mu=np.abs(X).mean(0)+1e-9; Xs=X/mu
    for _ in range(iters):
        z=Xs@w; p=1/(1+np.exp(np.clip(z,-30,30)))
        w+=lr*(Xs*p[:,None]).mean(0)
    return w/mu
def acc(groups,w):
    return np.mean([int(np.argmax(F@w))==c for F,c in groups])
for rich in (False,True):
    tr=dataset(vis,rich); te=dataset(hid,rich)
    w=train(tr,tr[0][0].shape[1],iters=3000,lr=0.5)
    print('rich' if rich else 'raw ', 'train %.4f  held-out %.4f'%(acc(tr,w),acc(te,w)))
