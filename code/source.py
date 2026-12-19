"""Reconcile the NY Fed delayed public files and operation results."""
from pathlib import Path
import hashlib, json, time, urllib.request as net
from datetime import datetime
import numpy as np
import xlrd

BASE=Path(__file__).resolve().parents[1]
SPECIAL='2023-01-05'
U=160000
EXERCISES={'2022-11-17':94,'2023-10-17':103,'2024-05-08':116}

def check(ok,msg):
    if not ok:raise ValueError(msg)

def get_files(target):
    manifest=json.loads((BASE/'data/sources.json').read_text('utf8'))
    target.mkdir(parents=True,exist_ok=True)
    for name,item in manifest.items():
        f=target/name
        if not f.exists():
            for j in range(4):
                try:
                    req=net.Request(item['url'],headers={'User-Agent':'Mozilla/5.0 (public economics research)'})
                    data=net.urlopen(req,timeout=55).read()
                    check(hashlib.sha256(data).hexdigest()==item['sha256'],'Upstream bytes changed: '+name)
                    f.write_bytes(data)
                    time.sleep(.35)
                    break
                except OSError:
                    if j==3:raise
                    time.sleep(3+3*j)
        check(hashlib.sha256(f.read_bytes()).hexdigest()==item['sha256'],name)
    return [target/name for name in manifest]

def read_day(val,workbook):
    if isinstance(val,str):d=datetime.strptime(' '.join(val.split()),'%b %d %Y')
    else:d=xlrd.xldate_as_datetime(val,workbook.datemode)
    return d.date().isoformat()

def day_rows(files):
    rows=[];a={};small={};sv={}
    for f in files:
        if f.suffix=='.json':
            for o in json.loads(f.read_bytes())['repo']['operations']:
                if o['operationType']!='Reverse Repo':continue
                day=o['operationDate']
                if 'small value' in o['note'].lower():
                    check(day not in sv and o['closeTime']=='10:30',(day,o))
                    sv[day]=o['totalAmtAccepted']//1000000
                    continue
                check(o['term']=='Overnight' and o['operationMethod']=='Fixed Rate' and o['settlementDate']==day and day not in a,day)
                check(o['totalAmtAccepted']==o['totalAmtSubmitted'] and o['totalAmtAccepted']%1000000==0,day)
                a[day]=o
            continue
        w=xlrd.open_workbook(f,on_demand=True)
        s=w.sheet_by_index(0)
        check(s.ncols==14 and s.cell_value(3,8).strip()=='Counterparty',f.name)
        for row in range(4,s.nrows):
            r=s.row_values(row)
            if not r[0] or r[4].strip().lower()!='reverse repo':continue
            day,start,end=(read_day(v,w)for v in r[:3])
            name=' '.join(r[8].split())
            check(day==start and 1<=int(r[5])<=5 and 0<r[6]<=U and int(r[6])==r[6] and int(r[3])==r[3] and name,(f.name,row))
            if day in EXERCISES and r[3]==EXERCISES[day]:
                check(r[6]==1,day);small[day]=small.get(day,0)+1
            else:rows.append((day,end,name,int(r[6]),int(r[3]),r[7]))
        w.release_resources()
    check(small==sv==EXERCISES,'small value filters')
    dates=sorted(a);names=sorted(set(x[2]for x in rows))
    check(len(dates)==748 and dates[0]=='2021-10-01' and dates[-1]=='2024-09-30','panel')
    ti={s:i for i,s in enumerate(dates)};ni={s:i for i,s in enumerate(names)}
    x=np.zeros((len(dates),len(names)),dtype=np.int64)
    tot={};y=[]
    for d,end,n,v,q,r in rows:
        rec=a[d];i,j=ti[d],ni[n]
        check(rec['maturityDate']==end and r==rec['details'][0]['percentAwardRate'] and x[i,j]==0,(n,d))
        x[i,j]=v
        check(tot.setdefault(d,q)==q,d)
    for i,d in enumerate(dates):
        o=a[d]
        if i+1<len(dates):check(o['maturityDate']==dates[i+1],d)
        check(o['acceptedCpty']==int((x[i]>0).sum()) and x[i].sum()==tot[d],d)
        gap=3600 if d==SPECIAL else 0
        check(o['totalAmtAccepted']==(tot[d]+gap)*1000000,d)
        if gap:check('unsettled' in o['note'],o['note'])
        z={t['counterpartyType']:t['amtAccepted']for t in o['propositions']}
        check(sum(z.values())==o['totalAmtAccepted'] and set(z)=={'mmf','gse','bank','pd'} and all(k%1000000==0 for k in z.values()),d)
        y.append([z['mmf']//1000000,z['gse']//1000000,(z['bank']+z['pd'])//1000000])
    return dates,names,x,np.array(y,dtype=np.int64),a

def full_rank(x):
    # A nonzero minor after reduction modulo 1009 is nonzero over the rationals.
    p=1009; a=x.copy()%p
    for j in range(a.shape[1]):
        cand=np.flatnonzero(a[j:,j])
        check(len(cand)>0,('rank check',j))
        i=j+int(cand[0]);a[[j,i]]=a[[i,j]]
        a[j,j:]=(a[j,j:]*pow(int(a[j,j]),-1,p))%p
        a[j+1:,j:]=(a[j+1:,j:]-a[j+1:,j,None]*a[j,j:])%p
    return a.shape[1]

def identify(dates,x,y):
    # Floating point proposes a partition. Acceptance is by integer equalities.
    j=dates.index(SPECIAL)
    take=np.arange(len(dates))!=j
    xx=x[take]
    check(full_rank(xx)==178,'panel rank')
    b=np.linalg.lstsq(xx,y[take,:2],rcond=None)[0].round().astype(np.int64)
    b=np.column_stack((b,1-b.sum(1)))
    check(np.all((b==0)|(b==1)),'binary indicators')
    z=x@b
    gap=np.zeros_like(y);gap[j,0]=3600
    check(np.array_equal(z+gap,y),'aggregate reconciliation')
    return b.argmax(1),z
