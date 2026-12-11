import numpy as np, pandas as pd, time, gzip, collections
t=time.time(); M='/home/claude/dump/x/mbdump/'
def rd(n,cols,names,**k): return pd.read_csv(M+n,sep='\t',header=None,usecols=cols,names=names,quoting=3,na_values=['\\N'],keep_default_na=False,dtype=k.get('dtype'),engine='c')
link=rd('link',[0,1],['id','lt']); perf=set(link['id'][link['lt']==278]);print(len(perf)); del link
lrw=rd('l_recording_work',[1,2,3],['link','rec','work'],dtype={'link':np.int32,'rec':np.int32,'work':np.int32}); lrw=lrw[lrw.link.isin(perf)]; print('perf links',len(lrw),time.time()-t)
rec=rd('recording',[0,3],['id','ac'],dtype={'id':np.int32,'ac':np.int32}); A=np.zeros(rec.id.max()+1,np.int32); A[rec.id.values]=rec.ac.values; del rec; print('rec',time.time()-t)
lrw['ac']=A[lrw.rec.values]; del A
acn=rd('artist_credit_name',[0,2],['ac','artist'],dtype={'ac':np.int32,'artist':np.int32})
p=lrw[['work','ac']].merge(acn,on='ac'); print('pairs',len(p),time.time()-t)
c=p.groupby(['work','artist']).size().rename('n').reset_index()
tot=lrw.groupby('work').size().rename('tot')
wk=rd('work',[0,1,2],['id','gid','name']).set_index('id'); ar=rd('artist',[0,1,2],['id','gid','name'],dtype={'id':np.int32}).set_index('id')
c=c.join(tot,on='work'); c.to_pickle('/home/claude/dump/workperf.pkl'); print('pairs agg',len(c),time.time()-t)
for title in ['Hard to Handle','Respect','Wild Horses','Spinning Wheel']:
    ids=wk.index[wk.name==title]
    x=c[c.work.isin(ids)].sort_values('n',ascending=False).head(5); print(title,[(ar.name.get(a),n,tt) for a,n,tt in zip(x.artist,x.n,x.tot)])
for m in (3,5,10):
    s=c[c.tot>=m]; nw=s.work.nunique()
    for k,minn in ((8,1),(8,2),(5,2)):
        q=s[s.n>=minn].sort_values(['work','n'],ascending=[True,False]).groupby('work').head(k)
        na=q.artist.nunique(); names=ar.name.reindex(q.artist.unique()).fillna('')
        raw=len(q)*4+sum(len(x)+1 for x in names)  # pairs as short refs + name table
        print(f'works>={m}: {nw} works, top{k} n>={minn}: {len(q)} pairs, {na} artists, approx {raw/1e6:.1f} MB raw')
