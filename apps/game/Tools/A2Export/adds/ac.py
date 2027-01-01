# ac.py 名稱 設計鏡頭 x0,y0,x1,y1（比例） 照片1,照片2,照片3
import sys,os
from PIL import Image
A='D:/chengtian/4-素材與快取/a2-plan/adds/'; n,v,b,ph=sys.argv[1:5]; b=[float(x) for x in b.split(',')]; V='D:/chengtian/1-進行中/codex-a2-views/out/view_'
d=Image.open(next(V+v+'_v00%d.png'%k for k in (3,2,1) if os.path.exists(V+v+'_v00%d.png'%k))).convert('RGB'); w,h=d.size
o=Image.new('RGB',(1880,1260)); o.paste(d.crop((int(b[0]*w),int(b[1]*h),int(b[2]*w),int(b[3]*h))).resize((935,625),3),(0,0))
for i,k in enumerate(ph.split(',')): o.paste(Image.open(A+f'{n}_{k}.png').convert('RGB').resize((935,625),3),((i+1)%2*940,(i+1)//2*630))
o.save(A+n+'_cmp.jpg',quality=92)
