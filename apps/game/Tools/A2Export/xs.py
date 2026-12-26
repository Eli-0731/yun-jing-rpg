# xs.py 場景 鏡頭,… 輸出：把幾個鏡頭排成兩欄
import sys
from PIL import Image,ImageDraw
S='D:/chengtian/4-素材與快取/a2-plan/scene/%s/'%sys.argv[1]; L=sys.argv[2].split(','); o=Image.new('RGB',(1900,(len(L)+1)//2*634))
for i,n in enumerate(L): m=Image.open(S+n+'.png').convert('RGB').resize((946,630),3); ImageDraw.Draw(m).text((6,4),n,fill=(255,50,50)); o.paste(m,(i%2*950,i//2*634))
o.save(S+sys.argv[3],quality=92)
