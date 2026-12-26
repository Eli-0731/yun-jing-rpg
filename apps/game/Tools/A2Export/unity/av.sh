python - <<'PY'
from PIL import Image, ImageDraw
import os
C='D:/chengtian/1-進行中/unity63-main/apps/game/Captures/A12/'; o=Image.new('RGB',(1900,4*536))
for i,n in enumerate(('N1','N2','N3','S1','S2','E1','W1','H1')):
    if os.path.exists(C+n+'.png'): m=Image.open(C+n+'.png').convert('RGB').resize((947,533)); ImageDraw.Draw(m).text((6,6),n,fill=(255,40,40)); o.paste(m,(i%2*950,i//2*536))
o.save('D:/chengtian/4-素材與快取/a2-plan/unity/join.jpg',quality=90)
PY
