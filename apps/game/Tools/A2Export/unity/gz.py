# 近處地面放大比對：左 Blender 右 Unity
from PIL import Image
import numpy as np, sys
C='D:/chengtian/1-進行中/unity63-main/apps/game/Captures/A2/'; B='D:/chengtian/4-素材與快取/a2-plan/scene/v21/'; L=(('XP',0,.52,.55),('S1',.55,.5,1),('F1',.2,.55,.75),('T1',0,.55,.55)); o=Image.new('RGB',(1800,len(L)*500))
for i,(n,x0,y0,x1) in enumerate(L):
    a=Image.open(B+n+'.png').convert('RGB'); b=Image.open(C+n+'.png').convert('RGB').resize(a.size); w,h=a.size; c=(int(x0*w),int(y0*h),int(x1*w),h); A,Q=a.crop(c),b.crop(c); print(n,np.asarray(A,float).mean((0,1)).round(),np.asarray(Q,float).mean((0,1)).round()); o.paste(A.resize((896,496)),(0,i*500)); o.paste(Q.resize((896,496)),(902,i*500))
o.save('D:/chengtian/4-素材與快取/a2-plan/unity/gz.jpg',quality=93)
