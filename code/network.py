"""Exact bounded bridges given a nonempty set of active labels on each day.
HiGHS proposes a flow and node prices. All equalities and optimality tests
are then carried out separately in integer arithmetic.
"""
import numpy as np
import highspy as hp
from source import check,U
from engine import flows

def solve(x,cap=U):
    n,m=x.shape
    actual=x>0
    q=x.sum(1)
    # Each operation has an input and output node per active label.
    # One common pool per transition sells new positions at unit cost.
    day,col=np.nonzero(actual)
    a=len(day)
    ids=np.full((n,m),-1,dtype=np.int64)
    ids[day,col]=np.arange(a)
    first=day==0; last=day==n-1
    edge=first|last
    pool=2*a+np.arange(n-1)
    supply=np.zeros(2*a+n-1,dtype=np.int64)
    supply[ids[0,actual[0]]]=x[0,actual[0]]
    supply[ids[-1,actual[-1]]+a]=-x[-1,actual[-1]]
    supply[pool]=np.diff(q)
    both=actual[1:] & actual[:-1]
    ii=np.arange(a)
    tail=np.r_[ii,ii[~last]+a,pool[day[~first]-1],ids[:-1][both]+a]
    head=np.r_[ii+a,pool[day[~last]],ii[~first],ids[1:][both]]
    lo=np.zeros_like(tail);hi=np.full_like(tail,int(np.max(cap)))
    lo[:a]=np.where(edge,x[day,col],1)
    hi[:a]=np.where(edge,x[day,col],np.broadcast_to(cap,x.shape)[day,col])
    cost=np.zeros_like(tail)
    cost[a+(~last).sum():a+(~last).sum()+(~first).sum()]=1
    model=hp.Highs()
    for key,val in [('output_flag',False),('threads',1),('solver','simplex'),('parallel','off')]:
        check(model.setOptionValue(key,val)==hp.HighsStatus.kOk,key)
    model.addRows(len(supply),supply,supply,0,[],[],[])
    status=model.addCols(len(tail),cost,lo,hi,2*len(tail),np.arange(0,2*len(tail),2,dtype=np.int32),
                         np.stack([tail,head],axis=1).ravel(),np.tile([1.,-1.],len(tail)))
    check(status==hp.HighsStatus.kOk,'network')
    model.run()
    check(model.getModelStatus()==hp.HighsModelStatus.kOptimal,'solve')
    sol=model.getSolution()
    f=np.rint(sol.col_value).astype(np.int64)
    pi=np.rint(sol.row_dual).astype(np.int64)
    # Any feasible integral flow with a tight potential gives a certificate,
    # independently of the optimizer's stopping criterion or basis.
    check((lo<=f).all() and (f<=hi).all(),'bounds')
    used=np.zeros_like(supply)
    np.add.at(used,tail,f)
    np.subtract.at(used,head,f)
    check(np.array_equal(used,supply),'balance')
    red=cost-pi[tail]+pi[head]
    bound=int(pi@supply+np.minimum(red*lo,red*hi).sum())
    check(bound==cost@f,'dual equality')
    y=np.zeros_like(x)
    y[day,col]=f[:a]
    check(np.array_equal(y.sum(1),q) and np.array_equal(y>0,actual),'lists and totals')
    check(np.array_equal(y[[0,-1]],x[[0,-1]]),'snapshots')
    p,e,h=flows(y)
    check(bound==p.sum(),'cost accounting')
    return y,(len(supply),len(f),bound,int(e.sum()),int(h.sum()))

def reconstruct(x,ts,cap=U):
    panel=np.zeros_like(x)
    checks=[]
    for u,v in zip(ts,ts[1:]):
        y,rec=solve(x[u:v+1],cap)
        panel[u:v+1]=y
        checks.append((u,v,*rec))
    return panel,checks
