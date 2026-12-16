from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

root=Path(__file__).resolve().parent
ref=root.parent/'ref'/'design_E2.png'
font=ImageFont.load_default()

sheet=Image.new('RGB',(1440,1000),(30,29,27))
for idx,(key,label) in enumerate([('front','FRONT (-Y)'),('back','BACK (+Y)'),('left','LEFT (-X)'),('right','RIGHT (+X)')]):
    im=Image.open(root/f'_view_{key}_v003.png').convert('RGB')
    x=(idx%2)*720; y=(idx//2)*500
    sheet.paste(im,(x,y+20))
    ImageDraw.Draw(sheet).text((x+12,y+4),label,font=font,fill=(245,239,226))
sheet.save(root/'check_H15_4sides_v003.png')

original=Image.open(ref).convert('RGB')
reference=original.crop((720,0,1672,816)).resize((840,720),Image.Resampling.LANCZOS)
render=Image.open(root/'_view_compare_v003.png').convert('RGB')
render=render.crop((320,145,840,590)).resize((840,720),Image.Resampling.LANCZOS)
compare=Image.new('RGB',(1680,744),(32,30,28))
compare.paste(reference,(0,24)); compare.paste(render,(840,24))
draw=ImageDraw.Draw(compare)
draw.text((12,6),'DESIGN E2 / RIGHT FOREGROUND HOUSE',font=font,fill=(245,239,226))
draw.text((852,6),'H15 / BLENDER 5.2 RENDER',font=font,fill=(245,239,226))
compare.save(root/'check_compare_H15_v003.png')
