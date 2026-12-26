# 第二輪檢查路線：之前鏡頭被樹葉擋住的院子、廣場北邊石板、水邊
src=open('D:/chengtian/4-素材與快取/a2-plan/unity/route.py',encoding='utf-8').read()
a=src.split('STOPS=[')[0]
exec(a)
def go(stops,f):
    out=[];cur=None
    for nm,x,z in stops:
        if nm.startswith('w_') or nm.startswith('!'):
            out.append(f'{nm.lstrip("!")} {x} {z} 0 0'); 
            if nm.startswith('!'): cur=snap(x,z)
            continue
        c=snap(x,z)
        if c is None: print('no snap',nm); continue
        X=pos(c)
        if cur is None: out.append(f'{nm} {X[0]:.2f} {X[1]:.2f} 0 {Y[c]+2.2:.2f}'); cur=c; continue
        P=path(cur,c)
        if P is None: print('no path',nm); continue
        pts=simp(P)[1:]
        for k,p in enumerate(pts): X=pos(p); out.append(f"{nm if k==len(pts)-1 else nm+'.'+str(k)} {X[0]:.2f} {X[1]:.2f} 0 0")
        cur=c
    open(f,'w').write('\n'.join(out)); print(f,len(out))
B='D:/chengtian/4-素材與快取/a2-plan/unity/'
go([('start',24,-76),('yard14',20,-66),('yard7',20,-56),('yard17',12,-54),('yard28',11,-70),('mid_e',0,-62),('yard2',48,-51),('n5',20,12),('n24',12,26),('n35',8,36),('n16',-12,30),('n6',-30,20),('plaza',-8,-12)],B+'chk_leaf.txt')
# 水邊：從東岸往溪裡走（應該走不下去）、從溪中間走上岸、水田、水窪
go([('start',-36,-15),('bankA',-36,-22),('w_creekA',-50,-26),('bankB',-34,-24),('bridge',-46,-17.7),('west',-58,-19),('w_creekB',-46,-30),('west2',-58,-24)],B+'chk_water.txt')
