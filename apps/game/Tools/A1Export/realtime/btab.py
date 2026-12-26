import re,sys
N=sys.argv[1:]; T={}; D='D:/chengtian/1-進行中/a1bench/'
for n in N:
    for l in open(D+n+'/bench.txt',encoding='utf-8'):
        m=re.match(r'CAM (\S+) fps \S+ ms (\S+) p99 \S+ gpu (\S+) cpu (\S+) tris (\S+)M draws (\S+)',l)
        if m: T.setdefault(m[1],{})[n]=(float(m[2]),float(m[5]),int(m[6]))
print('cam',*N)
for c,d in T.items(): print(c,*['%.0fms/%.0fM/%.0fk'%(d[n][0],d[n][1],d[n][2]/1000) if n in d else '-' for n in N])
print('AVG',*['%.1f'%(sum(d[n][0] for d in T.values() if n in d)/max(1,sum(n in d for d in T.values()))) for n in N],'fps',*['%.0f'%(1000/(sum(d[n][0] for d in T.values() if n in d)/max(1,sum(n in d for d in T.values())))) for n in N])
