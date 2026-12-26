# cmp.py 輸出.jpg 鏡頭,鏡頭 資料夾[,資料夾…]：每列＝設計圖＋各版本
import sys,os
from PIL import Image,ImageDraw
B='D:/chengtian/4-素材與快取/a2-plan/scene/'; O='D:/chengtian/1-進行中/codex-a2-views/out/view_%s_v00%d.png'; L=sys.argv[2].split(','); D=sys.argv[3].split(','); W=int(sys.argv[4]) if len(sys.argv)>4 else 620; H=W*2//3; o=Image.new('RGB',(W*(len(D)+1),H*len(L)),(30,30,30))
for i,c in enumerate(L):
    ps=[next((O%(c,v) for v in (3,2,1) if os.path.exists(O%(c,v))),'')]+[B+(d+'/'+c+'.png' if d!='s1' else 'A2_scene_'+c+'.png') for d in D]
    for j,p in enumerate(ps):
        if os.path.exists(p): m=Image.open(p).convert('RGB').resize((W,H),3); ImageDraw.Draw(m).text((6,4),c+' '+('design' if j==0 else D[j-1]),fill=(255,50,50)); o.paste(m,(j*W,i*H))
o.save(sys.argv[1],quality=90); print(o.size)
