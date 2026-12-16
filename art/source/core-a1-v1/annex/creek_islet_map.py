# 12/17 溪中小島提案圖（不動地形，只畫圖）
import math
from PIL import Image, ImageDraw, ImageFont
src=open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py',encoding='utf-8').read(); g={'math':math}; a=src.index('CREEK = ['); b=src.index('# (代號, 組, 位置'); exec(src[a:b],g)
S=5; X0,X1,Y0,Y1=-150,110,-215,165; W,H=(X1-X0)*S,(Y1-Y0)*S; SS=2
im=Image.new('RGB',(W*SS,H*SS),(206,219,178)); d=ImageDraw.Draw(im); P=lambda p:((p[0]-X0)*S*SS,(Y1-p[1])*S*SS)
F=lambda n:ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc',n*SS)
def cr(pts,n=14):
    o=[]; p=[pts[0]]+list(pts)+[pts[-1]]
    for i in range(1,len(p)-2):
        for k in range(n):
            t=k/n; o.append(tuple(.5*(2*p[i][j]+(p[i+1][j]-p[i-1][j])*t+(2*p[i-1][j]-5*p[i][j]+4*p[i+1][j]-p[i+2][j])*t*t+(3*p[i][j]-p[i-1][j]-3*p[i+1][j]+p[i+2][j])*t**3) for j in (0,1)))
    return o+[pts[-1]]
def line(pts,w,c):
    for q in cr(pts): x,y=P(q); r=w*S*SS/2; d.ellipse((x-r,y-r,x+r,y+r),fill=c)
    z=[P(q) for q in cr(pts)]; d.line(z,fill=c,width=int(w*S*SS),joint='curve')
def tx(p,s,n=19,c=(40,40,40),an='mm'): d.text(P(p),s,font=F(n),fill=c,anchor=an,stroke_width=3*SS,stroke_fill=(250,248,238))
WT=(86,150,178)
WEST=[(-36,-91),(-50,-97),(-66,-110),(-79,-130),(-87,-152),(-95,-175)]      # 新的西股
for r,w in (('ROAD_MAIN',3.6),('LANE_HOME',2.6),('PATH_WEST',2.2),('PATH_EAST',2),('PATH_NORTH',2),('PATH_HERB',1.8)): line(g[r],w,(214,196,160))
line(g['CREEK'],10.5,(176,168,140)); line(WEST,8.5,(176,168,140)); line(g['CREEK'],8,WT); line(WEST,6,(70,132,190)); line(g['CHANNEL'],1.4,WT)
for i in range(4):
    for j in range(4): x,y=22+15*i,-105-16*j; d.rectangle((*P((x-6.6,y+7)),*P((x+6.6,y-7))),fill=(222,190,98),outline=(150,130,80),width=3)
for h in g['HOUSES']:
    x,y,w,dp=h[:4]; t=math.atan2(h[5][1]-y,h[5][0]-x)-math.pi/2; c,s=math.cos(t),math.sin(t); d.polygon([P((x+u*c-v*s,y+u*s+v*c)) for u,v in ((-w/2,-dp/2),(w/2,-dp/2),(w/2,dp/2),(-w/2,dp/2))],fill=(120,96,84))
x,y=P((0,0)); r=13*S*SS; d.ellipse((x-r,y-r,x+r,y+r),fill=(112,146,72)); tx((0,0),'老樟樹')
for q in ((-53,-109),(-65,-123),(-72,-137),(-57,-118),(-79,-150)): x,y=P(q); r=3.2*S*SS; d.ellipse((x-r,y-r,x+r,y+r),fill=(96,140,70))
for k in range(6): x,y=P((-46.2+k*2.2-5.4,-115.5-k*.9+3)); r=.8*S*SS; d.ellipse((x-r,y-r,x+r,y+r),fill=(236,230,214),outline=(90,90,80),width=3)
bx,by=g['BRIDGE']; a_=[(bx-7,by-2.4),(bx+7,by+2.4)]; d.line([P(q) for q in a_],fill=(150,120,90),width=4*S*SS)
for q in ((-40,-88),(-42.5,-92.5),(-45,-91)): x,y=P(q); r=1.9*S*SS; d.ellipse((x-r,y-r,x+r,y+r),fill=(140,138,130))
tx((-22,-18),'石拱橋（只留這一座）',17,an='lm') if 0 else tx((-72,-12),'石拱橋（唯一一座）',17)
tx((-67,-126),'小島',24,(30,80,40)); tx((-14,-116),'踏腳石',17,an='mm'); d.line([P((-21,-116)),P((-40,-115))],fill=(60,60,60),width=4)
tx((-84,-92),'大石把水分成兩股',17); d.line([P((-63,-92)),P((-46,-91.5))],fill=(60,60,60),width=4)
tx((-118,-128),'新開的西股',17,(30,80,140)); d.line([P((-104,-128)),P((-83,-133))],fill=(30,80,140),width=4)
tx((-28,-54),'石堰',15); tx((44,-96),'稻田 16 塊',18) ; tx((-84,72),'水磨坊',17); tx((-82,132),'源頭：西北山上的泉、溪谷',19,(30,80,140),'lm'); tx((-110,-200),'流向河灣渡口',19,(30,80,140),'lm'); tx((14,-185),'往官道',17); tx((2,-70),'村子',22)
im=im.resize((W,H),Image.LANCZOS); im.save('annex/溪中小島_提案_1217.png'); print(im.size)
