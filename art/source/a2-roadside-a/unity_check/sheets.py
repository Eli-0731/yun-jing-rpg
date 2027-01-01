# sheets.py: per item, design crop | Blender | Unity (eye row, high row), like the A1 Blender-vs-Unity captures
from PIL import Image, ImageDraw, ImageFont
import os, sys
R = 'D:/AI-Workspace/a2/refs'; S = 'D:/AI-Workspace/a2/stage/shots'; U = sys.argv[1]; O = 'D:/AI-Workspace/a2/stage/sheets'; os.makedirs(O, exist_ok=True)
F = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 26)
DES = {'GD01': ('S1', (130, 470, 630, 800)), 'GD05': ('S1', (0, 560, 760, 1024)), 'GD09': ('F1', (940, 540, 1320, 790)), 'GD04': ('F1', (820, 420, 1420, 820)),
       'GD31': ('T2', (250, 380, 1000, 760)), 'GD32': ('T2', (150, 360, 1050, 1024)), 'GD36': ('G1', (520, 380, 1020, 720)), 'GD38': ('T1', (450, 250, 1150, 650)),
       'GD24': ('OV1', None)}
TW, TH = 640, 360
def tile(im, label):
    im = im.convert('RGB'); r = max(TW / im.width, TH / im.height); im = im.resize((int(im.width * r + .5), int(im.height * r + .5)))
    l, t = (im.width - TW) // 2, (im.height - TH) // 2; im = im.crop((l, t, l + TW, t + TH)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 12 + d.textlength(label, font=F), 38), fill=(0, 0, 0)); d.text((6, 4), label, font=F, fill=(255, 255, 255)); return im
for g, (v, box) in DES.items():
    des = Image.open(f'{R}/A2_{v}.jpg'); des = des.crop(box) if box else des
    rows = [[tile(des, f'設計圖 {v}'), tile(Image.open(f'{S}/blender_{g}_eye.png'), 'Blender'), tile(Image.open(f'{U}/unity_{g}_eye.png'), 'Unity')]]
    low = tile(Image.open(f'{U}/unity_GD04_spin40.png'), 'Unity：大輪、踏板軸轉 40°') if g == 'GD04' else tile(Image.open(f'{R}/A2_{v}.jpg'), f'設計圖 {v}（全圖）')
    rows.append([low, tile(Image.open(f'{S}/blender_{g}_high.png'), 'Blender'), tile(Image.open(f'{U}/unity_{g}_high.png'), 'Unity')])
    c = Image.new('RGB', (TW * 3 + 8, TH * 2 + 4), (255, 255, 255))
    for j, row in enumerate(rows):
        for i, im in enumerate(row): c.paste(im, (i * (TW + 4), j * (TH + 4)))
    c.save(f'{O}/{g}_design_blender_unity_v001.jpg', quality=88); print('sheet', g)
