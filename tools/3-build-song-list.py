import numpy as np, pandas as pd, gzip, time, collections, re
t=time.time(); M='/home/claude/dump/x/mbdump/'
SKIP={'Prose','Audio drama','Play','Poem'}; MIN=3
def rd(n,cols,names,**k): return pd.read_csv(M+n,sep='\t',header=None,usecols=cols,names=names,quoting=3,na_values=['\\N'],keep_default_na=False,engine='c',**k)
W=[]
for l in open('/home/claude/dump/works.tsv'):
    f=l.rstrip('\n').split('\t')
    if int(f[1])>=MIN and f[5] not in SKIP: W.append(f)
W.sort(key=lambda f:-int(f[1]))
wk=rd('work',[0,1],['id','gid'],dtype={'id':np.int32}); g2w=dict(zip(wk.gid,wk.id)); del wk
n0=len(W); W=[f for f in W if f[0] in g2w]; print('dropped (changed since dump)',n0-len(W))
ar=rd('artist',[0,1,2],['id','gid','name'],dtype={'id':np.int32}); g2a=dict(zip(ar.gid,ar.id)); aname=dict(zip(ar.id,ar.name)); agid=dict(zip(ar.id,ar.gid)); del ar
c=pd.read_pickle('/home/claude/dump/workperf.pkl'); keep=set(g2w[f[0]] for f in W)
c=c[c.work.isin(keep)&(c.n>=2)].sort_values(['work','n'],ascending=[True,False]).groupby('work').head(8)
perf=collections.defaultdict(list)
bad={i for i,n in aname.items() if n in ('[unknown]','[traditional]','Various Artists','[no artist]')}
for w,a,n in zip(c.work.values,c.artist.values,c.n.values):
    if a not in bad: perf[w].append((int(a),int(n)))
print('loaded',time.time()-t)
rows=[];wgid=[];use=collections.Counter()
for f in W:
    wid=g2w[f[0]]; wr=[g2a[x] for x in f[3].split(',') if x and x in g2a]; pf=perf.get(wid,[])
    for a in wr: use[a]+=1
    for a,_ in pf: use[a]+=1
    al='|'.join(x for x in f[4].split('|')[:3] if x and x.lower()!=f[2].lower()) if f[4] else ''
    rows.append((f[2],int(f[1]),wr,pf,al)); wgid.append(f[0])
order=[a for a,_ in use.most_common()]; ref={a:np.base_repr(i,36).lower() for i,a in enumerate(order)}
clean=lambda s:re.sub(r'[\t\n\r]',' ',s)
out=[f'SONGFINDER\t1\t2026-12-10\t{len(rows)}\t{len(order)}']
out+= [clean(aname[a]) for a in order]
for ti,p,wr,pf,al in rows:
    out.append('\t'.join([clean(ti),str(p),','.join(ref[a] for a in wr),','.join(f'{ref[a]}:{n}' for a,n in pf),clean(al)]).rstrip('\t'))
txt=('\n'.join(out)+'\n').encode()
gz=gzip.compress(txt,9); open('/home/claude/dump/songs.tsv.gz','wb').write(gz)
print(f'works {len(rows)} artists {len(order)} raw {len(txt)/1e6:.1f} MB gz {len(gz)/1e6:.1f} MB',time.time()-t)

import os; D='/home/claude/dump/site/ids-2026-12-10'; os.makedirs(D,exist_ok=True); S=8192
for k,ids in (('w',wgid),('a',[agid[a] for a in order])):
    for j in range(0,len(ids),S): open(f'{D}/{k}-{j//S:03d}.txt','w').write('\n'.join(ids[j:j+S])+'\n')
print('shards',len(os.listdir(D)))
