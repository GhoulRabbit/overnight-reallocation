"""Run from any directory. Outputs are aggregates only. See README.md."""
import argparse, csv, json, hashlib, tempfile, sys
from pathlib import Path
import numpy as np
from source import BASE, U, SPECIAL, day_rows, identify, get_files, check
from engine import flows, hidden, bridge, value, weights, cyclic, oracle
from network import reconstruct
from checks import audit
from windows import save_tables, one_count
from counts import check_counts
from test_windows import audit_windows
from schedule import verify as verify_schedules

def write(out,name,cols,rows):
    with (out/name).open('w',encoding='utf8',newline='') as h:
        w=csv.writer(h,lineterminator='\n')
        w.writerow(cols.split())
        w.writerows(rows)

def anon(x):
    y=np.sort(x,axis=1)
    lo=hidden(y)
    y[1::2]=y[1::2,::-1].copy()
    hi=hidden(y)
    check(np.all(lo<=hidden(x)) and np.all(hidden(x)<=hi),'assignment')
    return lo,hi

def snapshots(dates):
    return [0]+[j for j in range(len(dates)-1) if dates[j][:7]!=dates[j+1][:7]]+[len(dates)-1]

def details(x):
    p,e,h=flows(x)
    return [x.shape[1],int((x>0).sum()),int(p.sum()),int(e.sum()),int(h.sum()),
            int(h.min()),int(np.median(h)),int(h.max()),int((h>0).sum()),
            *[int(t.sum()) for t in anon(x)]]

def run(raw,out):
    tests=audit()
    print('Finite checks passed.',tests,flush=True)
    dates,names,x,y,api=day_rows(get_files(raw))
    ix,z=identify(dates,x,y)
    check(x.shape==(748,178) and int((x>0).sum())==66397,'sample')
    print('Reconciled 66,397 settled rows and 748 operations.',flush=True)
    ts=snapshots(dates)
    s=dates.index(SPECIAL)
    T=len(dates)-1;k=len(ts)-2
    q=x.sum(1);n=(x>0).sum(1)
    parts=[x[:,ix==j] for j in range(3)]
    units=['all','mmf','gse','bank_pd']
    arrays=[x]+parts
    p,e,h=flows(x)
    cross=hidden(z)
    hh=[hidden(v) for v in parts]
    check(np.array_equal(h,cross+sum(hh)),'breakdown')
    lower,upper=anon(x)
    bysort=cross+sum(anon(v)[0] for v in parts)
    write(out,'flows.csv','scope labels positions gross_increase aggregate_increase offset min median max positive anonymous_min anonymous_max',
          ([label,*details(v)] for label,v in zip(units+['three_totals'],arrays+[z])))
    write(out,'changes.csv','from to settled_from settled_to count_from count_to gross_increase positive_net offset across mmf gse bank_pd sorted_min reverse_max sorted_within_plus_across',
          ([dates[t],dates[t+1],q[t],q[t+1],n[t],n[t+1],p[t],e[t],h[t],cross[t],hh[0][t],hh[1][t],hh[2][t],lower[t],upper[t],bysort[t]] for t in range(T)))
    w=[weights(v) for v in arrays]
    intervals=[]
    for group,v,W in zip(units,arrays,w):
        totals=v.sum(1)
        for u,r in zip(ts,ts[1:]):
            R=int(np.maximum(v[r]-v[u],0).sum())
            C=int(np.maximum(np.diff(totals[u:r+1]),0).sum())
            panel=bridge(v[u],v[r],totals[u:r+1],np.full(v.shape[1],U))
            L=int(W[u,r])
            check(L==max(R-C,0)==int(hidden(panel).sum()),'bridge')
            intervals.append([group,dates[u],dates[r],r-u,R,C,L,hidden(v[u:r+1]).sum()])
    write(out,'intervals.csv','scope left right transitions endpoint_increase positive_net sharp_min observed',intervals)
    # A support list enforces a lower bound of 1 on each observed active label.
    certs=[];mins={}
    for model in ('common','peak'):
        mins[model]=[]
        for group,v in zip(units,arrays):
            cap=U if model=='common' else v.max(0)
            fit,rows=reconstruct(v,ts,cap)
            mins[model].append(int(hidden(fit).sum()))
            check(np.array_equal(fit[ts],v[ts]) and (fit<=cap).all() and np.array_equal(fit>0,v>0),'support reconstruction')
            for u,r,*row in rows:certs.append([model,group,dates[u],dates[r],*row])
        print('Certified',model,mins[model],flush=True)
    write(out,'network.csv','caps scope left right nodes arcs primal_equals_dual positive_net sharp_min',certs)
    budgets=[];paths=[];cycles=[]
    for kind,W,base in [('aggregate',w[0],0),('groups',sum(w[1:]),int(cross.sum()))]:
        path=oracle(W,k)
        even=[round(j*T/(k+1)) for j in range(k+2)]
        cv=[value(W,c) for c in cyclic(T,k)]
        for j,v in enumerate(cv):cycles.append([kind,j+1,dates[j+1],v,base+v])
        budgets.append([kind,k,base,value(W,ts),value(W,even),min(cv),sum(cv),len(cv),max(cv),value(W,path)])
        for title,times in [('monthly',ts),('even',even),('hindsight',path)]:
            for a,b in zip(times,times[1:]):paths.append([kind,title,dates[a],dates[b],W[a,b]])
    write(out,'calendars.csv','scope k fixed_base month_increment even_increment cyclic_min_increment cyclic_sum_increments cyclic_starts cyclic_max_increment hindsight_increment',budgets)
    write(out,'designs.csv','scope calendar left right increment',paths)
    write(out,'cyclic.csv','scope start_index start_date increment total',cycles)
    # Two choices for Jan 5. Separately, collapse spelling variants as a sensitivity.
    keys=[''.join(c for c in name.lower() if c.isalnum()) for name in names]
    merged=np.column_stack([x[:,np.array(keys)==key].sum(1) for key in sorted(set(keys))])
    check((merged<=U).all() and np.array_equal((merged>0).sum(1),n),'aliases')
    def alt(v,ds):
        return dict(labels=v.shape[1],H=int(hidden(v).sum()),monthly=int(value(weights(v),snapshots(ds))),
                    anonymous=int(anon(v)[0].sum()))
    mergedres=alt(merged,dates)
    mergedres['daily_lists']=int(hidden(reconstruct(merged,ts)[0]).sum())
    pair=int(abs(np.diff(q)).argmin())
    bridge_alt=alt(np.delete(x,s,axis=0),dates[:s]+dates[s+1:])
    rpt=dict(sources=24,start=dates[0],end=dates[-1],T=T,monthly_blocks=k+1,exceptions=1,
             settled=int(q[s]),accepted=api[SPECIAL]['totalAmtAccepted']//1000000,
             gross=int(p.sum()),aggregate=int(e.sum()),offset=int(h.sum()),median=int(np.median(h)),
             across=int(cross.sum()),anonymous=int(lower.sum()),anonymous_by_group=int(bysort.sum()),
             anonymous_max=int(upper.sum()),list_bounds=mins,labels_by_group=np.bincount(ix).tolist(),
             pooled_lists=mins['common'][0],group_lists=int(cross.sum())+sum(mins['common'][1:]),
             group_lists_peaks=int(cross.sum())+sum(mins['peak'][1:]),
             group_lists_freeze_other=int(cross.sum()+hh[2].sum())+sum(mins['common'][1:3]),
             omit_adjacent=int(h.sum()-h[s-1]-h[s]),drop_and_bridge=bridge_alt,
             collapsed=mergedres,smallest_change=[dates[pair],dates[pair+1],int(h[pair])],
             peak=int(x.max()),min_participants=int(n.min()),max_participants=int(n.max()),tests=tests)
    (out/'summary.json').write_text(json.dumps(rpt,indent=2,sort_keys=True)+'\n',encoding='utf8',newline='\n')
    print('Small-window tests:',audit_windows(),flush=True)
    check_counts(out,dates,arrays,ts,units)
    save_tables(out,x,merged,np.delete(x,s,axis=0))
    one_count(x,dates,out)
    verify_schedules(out,x,dates)
    print('Original panel and calendar checks reproduced.',flush=True)

def dig(folder):
    return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in folder.iterdir() if f.is_file()}

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--raw',type=Path,default=BASE/'cache')
    arg.add_argument('--out',type=Path)
    args=arg.parse_args()
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        run(args.raw,args.out)
    else:
        with tempfile.TemporaryDirectory() as folder:
            run(args.raw,Path(folder))
            actual=dig(Path(folder))
            expected=dig(BASE/'results')
            check(actual and actual==expected,sorted(k for k in actual.keys()|expected.keys() if actual.get(k)!=expected.get(k)))
            print(len(actual),'results files reproduced byte for byte.')
