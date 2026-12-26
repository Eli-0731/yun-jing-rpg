# cmpu.py 輸出.jpg 鏡頭,鏡頭 [版本資料夾]：左 Blender v21、右 Unity
import sys
from PIL import Image,ImageDraw
B='D:/chengtian/4-素材與快取/a2-plan/scene/'; C='D:/chengtian/1-進行中/unity63-main/apps/game/Captures/A2/'; L=sys.argv[2].split(','); W=int(sys.argv[3]) if len(sys.argv)>3 else 940; H=W*2//3; import os
o=Image.new('RGB',(W*2+6,(H+6)*len(L)),(20,20,20))
for i,c in enumerate(L):
    p=next((B+v+'/'+c+'.png' for v in ('v21','v20','v17','v16') if os.path.exists(B+v+'/'+c+'.png')),None)
    for j,q in enumerate((p,C+c+'.png')):
        if q and os.path.exists(q): m=Image.open(q).convert('RGB').resize((W,H),3); ImageDraw.Draw(m).text((6,4),c+(' Blender' if j==0 else ' Unity'),fill=(255,60,60)); o.paste(m,(j*(W+6),i*(H+6)))
o.save(sys.argv[1],quality=90)
