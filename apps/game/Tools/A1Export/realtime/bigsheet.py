import glob,os,sys
from PIL import Image, ImageDraw, ImageFont
# python bigsheet.py <前綴> <鏡頭,..> <上一版資料夾>
def lat(c): return max(glob.glob(f'vz_*_D_{c}.png'),key=os.path.getmtime)
N='D:/chengtian/1-進行中/unity63-main/apps/game/Captures/A1'; f=ImageFont.truetype('C:/Windows/Fonts/msjh.ttc',44)
for c in sys.argv[2].split(','):
    ims=[(lat(c),'Blender'),(f'{sys.argv[3]}/A1_unity_{c}.png','上一版'),(f'{N}/A1_unity_{c}.png','新版')]
    o=Image.new('RGB',(1600,2720),'white')
    for i,(p,t) in enumerate(ims):
        im=Image.open(p).convert('RGB').resize((1600,900)); d=ImageDraw.Draw(im); d.rectangle((0,0,210,64),fill=(0,0,0)); d.text((12,6),t,fill=(255,255,255),font=f); o.paste(im,(0,i*910))
    o.save(f'{sys.argv[1]}_{c}.jpg',quality=92)
