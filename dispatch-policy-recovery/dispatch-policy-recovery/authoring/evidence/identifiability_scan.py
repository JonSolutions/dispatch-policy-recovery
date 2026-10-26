"""For each constant of the rule: the values consistent with 100% of the visible
logs, and held-out accuracy at the ends of that range."""
import json, numpy as np
from common import P, load
vis = load('visible'); hid = load('heldout')
def acc(streams, kw):
    n=sum(len(s['decisions']) for s in streams); h=0
    for s in streams: h+=P.replay(s,P.choose,params=kw)*len(s['decisions'])
    return h/n
scans={'OVERLOAD':[4,5,6,7,8,9],'STREAK':[2,3,4,5],
       'RUSH_WINDOW':list(np.arange(50,95.01,1.0)),'P_WEIGHT':list(np.arange(3.2,4.81,0.05)),
       'AFFINITY':list(np.arange(70,111,1.0)),'CREDIT_std':list(np.arange(6,14.01,0.25)),'CREDIT_rush':list(np.arange(60,101,1.0))}
out={}
for name,vals in scans.items():
    consistent=[]
    for v in vals:
        if name.startswith('CREDIT'):
            c=dict(P.CREDIT); c[name.split('_')[1]]=float(v); kw={'CREDIT':c}
        else: kw={name:(int(v) if name in ('OVERLOAD','STREAK') else float(v))}
        if acc(vis,kw)==1.0: consistent.append(float(v))
    lo,hi=min(consistent),max(consistent)
    res={}
    for v in (lo,hi):
        if name.startswith('CREDIT'):
            c=dict(P.CREDIT); c[name.split('_')[1]]=v; kw={'CREDIT':c}
        else: kw={name:(int(v) if name in ('OVERLOAD','STREAK') else v)}
        res[v]=round(acc(hid,kw),4)
    out[name]={'consistent_range':[lo,hi],'heldout_at_ends':res}
    print(name, out[name], flush=True)
json.dump(out, open('constant_identifiability.json', 'w'), indent=1)
