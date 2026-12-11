# Paths and date come from the environment, so the same script runs here and on GitHub:
#   WORK = folder with works.tsv and workperf.pkl · MB = the extracted mbdump folder · OUT = the site folder · DATE = YYYY-MM-DD
import os
WORK=os.environ.get('WORK','.').rstrip('/'); MBD=os.environ.get('MB','mbdump').rstrip('/')+'/'; OUT=os.environ.get('OUT','site').rstrip('/'); DATE=os.environ['DATE']
import numpy as np, pandas as pd, gzip, time, collections, re
t=time.time(); M=MBD
SKIP={'Prose','Audio drama','Play','Poem'}; MIN=3
def rd(n,cols,names,**k): return pd.read_csv(M+n,sep='\t',header=None,usecols=cols,names=names,quoting=3,na_values=['\\N'],keep_default_na=False,engine='c',**k)
W=[]
for l in open(WORK+'/works.tsv'):
    f=l.rstrip('\n').split('\t')
    if int(f[1])>=MIN and f[5] not in SKIP: W.append(f)
W.sort(key=lambda f:-int(f[1]))
wk=rd('work',[0,1],['id','gid'],dtype={'id':np.int32}); g2w=dict(zip(wk.gid,wk.id)); del wk
n0=len(W); W=[f for f in W if f[0] in g2w]; print('dropped (changed since dump)',n0-len(W))
ar=rd('artist',[0,1,2],['id','gid','name'],dtype={'id':np.int32}); g2a=dict(zip(ar.gid,ar.id)); aname=dict(zip(ar.id,ar.name)); agid=dict(zip(ar.id,ar.gid)); del ar
c=pd.read_pickle(WORK+'/workperf.pkl'); keep=set(g2w[f[0]] for f in W)
c=c[c.work.isin(keep)&(c.n>=2)].sort_values(['work','n'],ascending=[True,False])
perf=collections.defaultdict(list)
bad={i for i,n in aname.items() if n in ('[unknown]','[traditional]','Various Artists','[no artist]')}
for w,a,n in zip(c.work.values,c.artist.values,c.n.values):
    if a not in bad: perf[w].append((int(a),int(n)))
print('loaded',time.time()-t)
# ===== Earliest recording of each song: the first release date of each recording, from track → disc → release → release date =====
# A date missing its month or day sorts after full dates in the same year. Gives "Original: <artist>, <year>" on the song card.
rw=rd('l_recording_work',[2,3],['rec','work'],dtype={'rec':np.int32,'work':np.int32}); rw=rw[rw.work.isin(keep)]; recs=set(rw.rec.values)
rdate={}
for df,cols in ((rd('release_country',[0,2,3,4],['rel','y','m','d']),None),(rd('release_unknown_country',[0,1,2,3],['rel','y','m','d']),None)):
    df=df.dropna(subset=['y']); v=(df.y*10000+df.m.fillna(13)*100+df.d.fillna(32)).astype(np.int64)
    for r,x in zip(df.rel.values,v.values):
        if x<rdate.get(r,10**9): rdate[r]=x
med=rd('medium',[0,1],['med','rel'],dtype={'med':np.int32,'rel':np.int32}); mrel=pd.Series(med.rel.values,index=med.med.values); del med
first=pd.Series(dtype=np.int64)
slim=open(M+'track').readline().count('\t')==1   # GitHub keeps only the recording and disc columns of this 8 GB table
for ch in pd.read_csv(M+'track',sep='\t',header=None,usecols=[0,1] if slim else [2,3],names=['rec','med'],quoting=3,dtype={'rec':np.int32,'med':np.int32},engine='c',chunksize=4_000_000):
    ch=ch[ch.rec.isin(recs)]
    if not len(ch): continue
    d=mrel.reindex(ch.med.values).map(rdate).values; ch=ch.assign(d=d).dropna(subset=['d'])
    first=pd.concat([first,ch.groupby('rec').d.min()]).groupby(level=0).min()
print('recordings with a release date',len(first),time.time()-t)
rc=rd('recording',[0,3],['rec','ac'],dtype={'rec':np.int32,'ac':np.int32}); rc=rc[rc.rec.isin(first.index)]
acn=rd('artist_credit_name',[0,1,2],['ac','pos','artist']); acn=acn[(acn.pos==0)&acn.ac.isin(set(rc.ac.values))].set_index('ac').artist
rw=rw[rw.rec.isin(first.index)].assign(d=lambda x:first.reindex(x.rec.values).values,artist=lambda x:acn.reindex(rc.set_index('rec').ac.reindex(x.rec.values).values).values).dropna(subset=['artist'])
rw=rw[~rw.artist.isin(bad)]
pn={(w,a):n for w,l in perf.items() for a,n in l}
rw=rw.assign(n=[-pn.get((w,int(a)),0) for w,a in zip(rw.work.values,rw.artist.values)]).sort_values(['work','d','n'])
# Plain earliest. A guard against misdated releases was tried and removed: originals are often an artist's only recording
# of a song, so it threw out real originals (As Time Goes By by Rudy Vallée) to fix a few bad dates (Yesterday by Chet Atkins, 1957).
orig={int(w):(int(d)//10000,int(a)) for w,d,a in zip(*rw.drop_duplicates('work')[['work','d','artist']].values.T)}
print('songs with an earliest recording',len(orig),time.time()-t); del rw,rc,acn,first,mrel
rows=[];wgid=[];use=collections.Counter()
for f in W:
    wid=g2w[f[0]]; wr=[g2a[x] for x in f[3].split(',') if x and x in g2a]; pf=perf.get(wid,[])
    for a in wr: use[a]+=1
    for a,_ in pf: use[a]+=1
    og=orig.get(wid)
    if og: use[og[1]]+=1
    al='|'.join(x for x in f[4].split('|')[:3] if x and x.lower()!=f[2].lower()) if f[4] else ''
    rows.append((f[2],int(f[1]),wr,pf,al,og)); wgid.append(f[0])
order=[a for a,_ in use.most_common()]; ref={a:np.base_repr(i,36).lower() for i,a in enumerate(order)}
clean=lambda s:re.sub(r'[\t\n\r]',' ',s)
out=[f'SONGFINDER\t1\t{DATE}\t{len(rows)}\t{len(order)}']
out+= [clean(aname[a]) for a in order]
for ti,p,wr,pf,al,og in rows:
    out.append('\t'.join([clean(ti),str(p),','.join(ref[a] for a in wr),','.join(f'{ref[a]}:{n}' for a,n in pf),clean(al),f'{og[0]}:{ref[og[1]]}' if og else '']).rstrip('\t'))
txt=('\n'.join(out)+'\n').encode()

gz=gzip.compress(txt,9); os.makedirs(OUT,exist_ok=True); open(f'{OUT}/songs.tsv.gz','wb').write(gz)
print(f'songs: {len(rows)} songs, {len(order)} artists, {len(gz)/1e6:.1f} MB',time.time()-t)
D=f'{OUT}/ids-{DATE}'; os.makedirs(D,exist_ok=True); S=8192
for k,ids in (('w',wgid),('a',[agid[a] for a in order])):
    for j in range(0,len(ids),S): open(f'{D}/{k}-{j//S:03d}.txt','w').write('\n'.join(ids[j:j+S])+'\n')
print('ID files',len(os.listdir(D)))
# ===== Artist details, aligned with the uploaded song list's artist order =====
import math
ref_of={a:i for i,a in enumerate(order)}; NA=len(order)
art=rd('artist',[0,1,2,4,7,10,11,16,17],['id','gid','name','by','ey','type','area','ended','barea'],dtype={'id':np.int32}).set_index('id')
area=rd('area',[0,2],['id','name']).set_index('id')['name'].to_dict()
link=rd('link',[0,1,2,5,10],['id','lt','by','ey','ended']); mem_links=link[link['lt']==103].set_index('id'); del link
la=rd('l_artist_artist',[1,2,3],['link','a','b']); la=la[la['link'].isin(mem_links.index)].join(mem_links,on='link')
print('member links',len(la),time.time()-t)
# songs each artist performs / writes, by song position (rows are sorted by plays, so lower = better known)
perf_n=collections.defaultdict(list); perf_of=collections.defaultdict(list); wrote_of=collections.defaultdict(set)
for si,(ti,p,wr,pf,al,og) in enumerate(rows):
    for a,n in pf: perf_of[a].append(si); perf_n[a].append((n,si))
    for a in wr: wrote_of[a].add(si)
weight={a:sum(rows[si][1] for si in perf_of[a])+sum(rows[si][1] for si in wrote_of[a]) for a in set(perf_of)|set(wrote_of)}
# merge each person's stints in each band
stints=collections.defaultdict(lambda:[None,None,False])  # (member,band)->[begin,end,open]
for a,b,by,ey,en in zip(la.a.values,la.b.values,la['by'].values,la['ey'].values,la['ended'].values):
    s=stints[(a,b)]
    if by==by: s[0]=by if s[0] is None else min(s[0],by)
    if ey==ey: s[1]=ey if s[1] is None else max(s[1],ey)
    if not(ey==ey) and en!='t': s[2]=True
members=collections.defaultdict(list); bands_of=collections.defaultdict(list)
for (a,b),s in stints.items(): members[b].append((a,*s)); bands_of[a].append((b,*s))
NOW=2026
extra=[]; ref=dict(ref_of)
def R(a):
    if a not in ref: ref[a]=NA+len(extra); extra.append(a)
    return ref[a]
def yr(x): return '' if x is None or x!=x else str(int(x))
def score_members(b):
    bb=art['by'].get(b); be=art['ey'].get(b); bend=be if be==be else NOW
    band_songs=set(perf_of.get(b,[])); out=[]
    for a,by,ey,op in members[b]:
        end=NOW if op else (ey if ey is not None else (bend if by is not None else None))
        ten=(end-by) if (by is not None and end is not None) else 0
        orig=1 if (by is not None and bb==bb and by==bb) else 0
        wr=len(wrote_of.get(a,set())&band_songs)
        out.append([a,by,None if op else ey,op,ten,orig,wr])
    mx=max([m[4] for m in out]+[1])
    for m in out: m.append((1 if m[6] else 0)+0.5*m[5]+1.5*m[4]/mx)
    out.sort(key=lambda m:(-m[7],-(m[6]),m[1] if m[1] is not None else 9999))
    main=[m for m in out[:5] if m[7]>=1.0] or out[:min(3,len(out))]
    return out,{m[0] for m in main}
lines=[]
info={}
groups=set(members)
for b in groups:
    if b not in ref_of: continue   # only bands that are on the phone's song list
    out,main=score_members(b)
    # related bands: share at least one main member; pseudonym-like groups (all members are in this band, no songs of their own) are left out
    rel=collections.Counter(); via=collections.defaultdict(list); mine={m[0] for m in out}
    for m in out:
        for ob,_,_,_ in bands_of[m[0]]:
            if ob==b: continue
            rel[ob]+=2 if m[0] in main else 0.5; via[ob].append(m[0])
    keep=[]
    for ob,w in rel.most_common():
        if not any(v in main for v in via[ob]): continue
        if len(members[ob])>25: continue   # charity collectives and big ensembles
        if {x[0] for x in members[ob]}<=mine and len(perf_of.get(ob,[]))<3: continue   # pseudonyms and side names of this same band
        keep.append((ob,via[ob]))
        if len(keep)>=8: break
    info.setdefault(b,{})['m']=','.join(f"{R(m[0]):x}:{yr(m[1])}-{'' if m[3] else yr(m[2])}{'+' if m[3] else ''}:{'1' if m[0] in main else '0'}" for m in out)
    info[b]['r']=','.join(f"{R(ob):x}" + ''.join(f"/{R(v):x}" for v in vs[:3]) for ob,vs in keep)
for a in list(ref_of):
    bl=[x for x in bands_of.get(a,[]) if x[0] in ref_of]   # only bands on the song list
    if bl:
        bl.sort(key=lambda x:(x[1] if x[1] is not None else 9999))
        info.setdefault(a,{})['b']=','.join(f"{R(bb):x}:{yr(by)}-{'' if op else yr(ey)}{'+' if op else ''}" for bb,by,ey,op in bl[:12])
TYPE={1:'Person',2:'Band',3:'Other',4:'Character',5:'Orchestra',6:'Choir'}
out=[f'SFARTISTS\t1\t{DATE}\t{NA}\t{len(extra)}']
out+=[f"{clean(aname[a])}\t{agid[a]}" for a in extra]
for idx in range(NA+len(extra)):
    a=order[idx] if idx<NA else extra[idx-NA]
    ty=art['type'].get(a); ar_=art['barea'].get(a); ar_=ar_ if ar_==ar_ else art['area'].get(a)
    place=area.get(int(ar_),'') if ar_==ar_ else ''
    by=art['by'].get(a); ey=art['ey'].get(a); en=art['ended'].get(a)
    known=','.join(f"{si:x}" for n,si in sorted(perf_n.get(a,[]),key=lambda x:(-x[0],x[1]))[:3]) if idx<NA else ''
    w=int(math.log2(weight.get(a,0)+1)) if idx<NA else 0
    I=info.get(a,{})
    f=[TYPE.get(int(ty),'') if ty==ty else '',clean(place),yr(by),yr(ey) if ey==ey else ('?' if en=='t' else ''),str(w),known,I.get('m',''),I.get('b',''),I.get('r','')]
    out.append('\t'.join(f).rstrip('\t'))
txt2=('\n'.join(out)+'\n').encode(); gz2=gzip.compress(txt2,9)
open(f'{OUT}/artists-{DATE}.tsv.gz','wb').write(gz2)
print(f'artists file: {NA}+{len(extra)} artists, raw {len(txt2)/1e6:.1f} MB, gz {len(gz2)/1e6:.2f} MB',time.time()-t)
# version.json: what the app checks to see whether a newer song list exists
import json
sz=lambda p: os.path.getsize(p)
json.dump({"date":DATE,"source":os.environ.get('SOURCE',''),"songs":len(rows),"artists":NA,
           "bytes":sz(f'{OUT}/songs.tsv.gz')+sz(f'{OUT}/artists-{DATE}.tsv.gz')},open(f'{OUT}/version.json','w'))
print('done',time.time()-t)
