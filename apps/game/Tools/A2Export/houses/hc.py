# hc.py inn "x0,y0,x1,y1"：設計圖裁切＋三個角度
import sys
from PIL import Image
H='D:/chengtian/4-素材與快取/a2-plan/houses/'; n=sys.argv[1]; R=Image.open('D:/chengtian/4-素材與快取/a2-plan/house_ref.jpg').crop(tuple(int(v) for v in sys.argv[2].split(','))); f=lambda k:Image.open(H+n+'_'+k+'.png').convert('RGB'); W,Hh=930,592; o=Image.new('RGB',(W*2,Hh*2))
def fit(m): z=min(W/m.width,Hh/m.height); return m.resize((int(m.width*z),int(m.height*z)),3)
for i,m in enumerate((R,f('front'),f('near'),f('side'))): o.paste(fit(m),(i%2*W,i//2*Hh))
o.save(H+n+'_cmp.jpg',quality=92)
