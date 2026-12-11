import sys,os,orjson
WORK=os.environ.get('WORK','.').rstrip('/')
W={"composer","lyricist","writer"}
o=open(WORK+'/works.tsv','w');art={}
f=lambda s:s.replace('\t',' ').replace('\n',' ')
n=0
for l in sys.stdin.buffer:
    w=orjson.loads(l);n+=1;perf=0;wr=[]
    for r in w['relations']:
        t=r['target-type']
        if t=='recording': perf+=r['type']=='performance'
        elif t=='artist' and r['type'] in W:
            a=r['artist'];
            if a['id'] not in wr: wr.append(a['id']);art[a['id']]=a['name']
    al=[a['name'] for a in w['aliases'] if a['name']!=w['title']][:4]
    o.write('\t'.join([w['id'],str(perf),f(w['title']),','.join(wr),f('|'.join(al)),w.get('type') or '',w.get('language') or ''])+'\n')
o.close();open(WORK+'/writers.tsv','w').writelines(f"{k}\t{f(v)}\n" for k,v in art.items())
print(n,len(art))
