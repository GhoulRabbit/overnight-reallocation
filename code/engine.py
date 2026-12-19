"""Sharp lower bounds, synthetic count-preserving panels and calendar scores."""
import numpy as np
from source import check, U

def flows(x):
    delta=np.diff(x,axis=0)
    p=np.maximum(delta,0).sum(1)
    e=np.maximum(delta.sum(1),0)
    return p,e,p-e

def hidden(x):return flows(x)[2]

def weights(x):
    """L(u,v) for u<v. Lower triangle unused."""
    n=len(x)
    cp=np.r_[0,flows(x)[1].cumsum()]
    w=np.zeros((n,n),dtype=np.int64)
    for u in range(n-1):
        r=np.maximum(x[u+1:]-x[u],0).sum(1)
        w[u,u+1:]=np.maximum(r-cp[u+1:]+cp[u],0)
    check(np.array_equal(w.diagonal(1),hidden(x)),'adjacent edges')
    return w

def value(w,ts):
    return int(w[ts[:-1],ts[1:]].sum())

def fill(x,amount,order,limit,sign):
    for i in order:
        v=min(amount,max(0,int((limit[i]-x[i])*sign)))
        x[i]+=sign*v
        amount-=v
        if not amount:break
    check(amount==0,'allocation')

def bridge(a,b,tot,cap,profile=None):
    """Construct the minimizing path. A profile may be supplied for testing."""
    x=a.copy()
    check(x.sum()==tot[0] and b.sum()==tot[-1],'end totals')
    path=[x.copy()]
    change=np.diff(tot)
    lost=max(0,int(np.maximum(b-a,0).sum()-np.maximum(change,0).sum()))
    if profile is None:profile=[lost]+[0]*(len(change)-1)
    check(sum(profile)==lost and min(profile)>=0,'profile')
    for step,h in zip(change,profile):
        for s in (1,-1):
            size=int(max(step*s,0)+h)
            if not size:continue
            order=sorted(range(len(a)),key=lambda j:(-s*x[j],-s*b[j],j))
            toward=min(size,int(np.maximum((b-x)*s,0).sum()))
            fill(x,toward,order,b,s)
            if toward<size:
                fill(x,size-toward,order,cap if s>0 else np.zeros_like(x),s)
        path.append(x.copy())
    y=np.array(path)
    check(np.array_equal(y.sum(1),tot) and (y>=0).all() and (y<=cap).all(),'path')
    check(np.array_equal(y[-1],b) and np.array_equal(hidden(y),profile),'attainment')
    return y

def oracle(w,k):
    """Exact max over k interior snapshots by dynamic programming."""
    n=len(w); bad=-10**12
    valid=np.triu(np.ones_like(w,dtype=bool),1)
    scores=np.full(n,bad,dtype=np.int64);scores[0]=0
    back=[]
    for _ in range(k+1):
        plus=np.where(valid,scores[:,None]+w,bad)
        back.append(plus.argmax(0))
        scores=plus.max(0)
    path=[n-1]
    for prev in back[::-1]:path.append(int(prev[path[-1]]))
    path.reverse()
    check(path[0]==0 and np.all(np.diff(path)>0) and value(w,path)==scores[-1],'oracle')
    return path

def cyclic(T,k):
    for i in range(T-1):
        yield [0]+sorted((i+j)%(T-1)+1 for j in range(k))+[T]

