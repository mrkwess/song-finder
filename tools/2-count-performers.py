import numpy as np, pandas as pd, time, gzip, collections
import os
t=time.time(); M=os.environ.get('MB','mbdump').rstrip('/')+'/'; WORK=os.environ.get('WORK','.').rstrip('/')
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
c=c.join(tot,on='work'); c.to_pickle(WORK+'/workperf.pkl'); print('pairs agg',len(c),time.time()-t)
