"""Tiny enumerations using paths and permutations rather than flow optimization."""
from collections import defaultdict
from itertools import product, combinations, permutations
import numpy as np
from engine import flows, bridge, weights, oracle, value, cyclic
from network import solve
from source import check

def inc(a,b):return sum(max(y-x,0) for x,y in zip(a,b))

def audit():
    num=traces=policies=0
    for cap in [(1,2),(1,1,1)]:
        S=list(product(*(range(c+1) for c in cap)))
        profiles=defaultdict(set)
        for w in product(S,repeat=4):
            q=tuple(map(sum,w))
            h=tuple(inc(a,b)-max(sum(b)-sum(a),0) for a,b in zip(w,w[1:]))
            profiles[(w[0],w[-1],q)].add(h)
            traces+=1
        for (a,b,q),hs in profiles.items():
            l=max(inc(a,b)-sum(max(v-u,0) for u,v in zip(q,q[1:])),0)
            check(min(map(sum,hs))==l,'bridge minimum')
            for i in range(l+1):
                for j in range(l-i+1):
                    r=(i,j,l-i-j)
                    check(r in hs,'profile missing')
                    bridge(np.array(a),np.array(b),np.array(q),np.array(cap),r)
                    policies+=1
            num+=1
    S=list(product(range(3),repeat=2))
    patterns=defaultdict(list)
    for a in S:patterns[sum(a),tuple(x>0 for x in a)].append(a)
    tests=0
    for a,b,v in product(S,S,patterns.values()):
        if not (sum(a) or sum(b) or sum(v[0])):continue
        expected=min(inc(a,m)+inc(m,b) for m in v)
        _,r=solve(np.array([a,v[0],b]),2)
        check(r[2]==expected,'network versus enumeration')
        tests+=1
    S=list(t for t in product(range(3),repeat=3) if list(t)==sorted(t))
    for a,b in product(S,repeat=2):
        scores=[inc(a,p) for p in permutations(b)]
        check(min(scores)==inc(a,b) and max(scores)==inc(a,b[::-1]),'anonymous extremes')
    switches=choices=0
    for T in range(3,10):
        for k in range(1,T):
            cycles=list(cyclic(T,k))
            for e in range(1,T-1):
                x=np.array([(int(t<=e),t%2,int(t>e)) for t in range(T+1)])
                w=weights(x)
                check(flows(x)[2].sum()==1,'switch')
                switches+=1
                best=0
                for c in combinations(range(1,T),k):
                    score=value(w,[0,*c,T])
                    check(score==int(e in c and e+1 in c),'edge detection')
                    best=max(score,best);choices+=1
                check(value(w,oracle(w,k))==best,'hindsight')
                check(sum(value(w,ts) for ts in cycles)>=k-1,'cyclic coverage')
    return dict(traces=traces,bridges=num,profiles=policies,network_cases=tests,
                anonymous_pairs=len(S)**2,switches=switches,calendar_pairs=choices)
