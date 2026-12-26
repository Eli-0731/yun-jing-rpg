# A2 村外官道 落點提案圖 v1（12/21）。座標同 A1：x 東、y 北，老樟樹 (0,0)。A1 村子南緣約 y=-200。
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
plt.rcParams['font.family']=['Microsoft JhengHei']; plt.rcParams['axes.unicode_minus']=False
ROAD=[(-7,-200),(-13,-232),(-5,-266),(11,-300),(9,-336),(-5,-370),(-9,-405)]
CREEK=[(-62,-140),(-95,-175),(-135,-208),(-150,-250),(-146,-300),(-128,-350),(-110,-405)]   # A1 主溪往西南的下游
CHAN=[(30,-205),(42,-250),(48,-300),(40,-350),(34,-405)]   # 東側灌溉小渠（走進來時在右手邊）
fig,ax=plt.subplots(figsize=(13,12.5))
ax.add_patch(Rectangle((-160,-200),220,70,fc='#e8e0cc',ec='#999',ls='--'))
ax.text(-150,-160,'A1 青溪村（已完成）\n村口石燈 y=-125',fontsize=10,color='#555')
xs,ys=zip(*CREEK);ax.plot(xs,ys,color='#4a90c0',lw=9,alpha=.6,solid_capstyle='round');ax.text(-158,-300,'青溪下游\n（往 A5 渡口）',color='#2a6090')
xs,ys=zip(*CHAN);ax.plot(xs,ys,color='#4a90c0',lw=3,alpha=.6);ax.text(52,-380,'灌溉小渠\n（右手邊）',color='#2a6090',fontsize=9)
xs,ys=zip(*ROAD);ax.plot(xs,ys,color='#b09060',lw=10,solid_capstyle='round');ax.plot(xs,ys,color='#d8c08a',lw=6)
ax.text(-172,-392,'官道（石板＋土，S 形上坡）\n南低北高，坡頂看見村子',fontsize=9)
# 田
for x,y,w,h in [(20,-252,16,28),(22,-292,14,26),(22,-372,14,26)]:
    ax.add_patch(Rectangle((x,y),w,h,fc='#d9c46a',ec='#a08a30',alpha=.55))
ax.text(22,-222,'稻田＋草垛',fontsize=9,color='#6a5a10')
Z=[('① 起點：遠方來路',-12,-392,'路牌、里程石、停著的貨板車','#c0504d'),
   ('② 土地祠（機緣點）',22,-318,'老樹下小石龕、\n香爐、供品','#8064a2'),
   ('③ 路邊茶亭＋小攤',-32,-286,'四柱亭、茶爐、茶幌；往西看溪和石峰','#4f81bd'),
   ('④ 坡頂觀景',-24,-226,'石凳、第一次看見青溪村的鏡頭點','#9bbb59')]
for t,x,y,d,c in Z:
    ax.add_patch(Circle((x,y),7,fc=c,alpha=.8));ax.text(x+9,y+2,t,fontsize=11,weight='bold',color=c);ax.text(x+9,y-6,d,fontsize=8.5,color='#333')
for y in (-250,-310,-355):
    ax.plot([-12,-9],[y,y+3],'k|',ms=6)
ax.text(-58,-222,'沿路：竹木圍籬、\n路燈柱、零星大樹',fontsize=8.5,color='#444')
FARMPATH=[(11,-300),(46,-300),(72,-296)]; CREEKPATH=[(-32,-286),(-70,-292),(-110,-290),(-138,-288)]
for P,c in ((FARMPATH,'#c8a878'),(CREEKPATH,'#c8a878')):
    xs,ys=zip(*P); ax.plot(xs,ys,color=c,lw=3,ls='--')
Z2=[('⑤ 梯田農家',72,-246,'田寮農舍、曬穀、雞籠、柴堆','#d08030'),('⑤ 梯田農家',80,-345,'第二戶，較小','#d08030'),
    ('⑥ 龍骨水車＋小石板橋',44,-266,'踩踏水車把渠水送上梯田','#d08030'),
    ('⑦ 溪邊小徑＋洗衣石',-138,-284,'石階、洗衣石、釣魚大石','#2a6090'),
    ('⑧ 雷擊老樹＋斷碑（機緣）',-62,-330,'半焦半綠老樹、半埋斷碑','#8064a2'),
    ('⑨ 路邊小客棧',-36,-364,'兩層小客棧、馬棚、水槽','#c0504d')]
for t,x,y,d,c in Z2:
    ax.add_patch(Circle((x,y),6,fc=c,alpha=.75,ec='k',lw=.5)); ax.text(x+8,y+2,t,fontsize=9.5,weight='bold',color=c); ax.text(x+8,y-6,d,fontsize=8,color='#333')
from matplotlib.patches import Ellipse
ax.add_patch(Polygon([(106,-200),(150,-200),(152,-300),(148,-400),(104,-400),(110,-300)],fc='#4f8f3a',alpha=.35,ec='#2f6a20'))
for x in range(110,150,6): ax.plot([x,x+1,x-1],[-205,-300,-395],color='#2f6a20',lw=.8,alpha=.6)
ax.add_patch(Rectangle((-88,-265),26,30,fc='#f3dfe2',ec='#b07080')); ax.add_patch(Ellipse((-66,-374),25,17,fc='#5aa0a8',ec='#2a6070',alpha=.8)); ax.add_patch(Rectangle((72,-378),12,23,fc='#7fb24a',ec='#4a7a20',alpha=.8))
N='#c2185b'
for t,x,y,d in [('10 荷花塘',-66,-374,'荷花、鴨子、小棧板；客棧後面走過去'),('11 山坡茶園',122,-262,'一排排茶樹順著山坡'),('12 蕎麥花田',-75,-250,'一整片白粉色小花'),('13 菜園＋柿子樹',78,-366,'青菜、蔥、絲瓜棚')]:
    ax.text(x-(20 if x<0 and '荷' in t else 13 if x<0 else 0),y-(17 if '荷' in t else 23 if '蕎' in t else 21),t,fontsize=11.5,weight='bold',color=N,ha='center' if x>0 else 'left'); ax.text(x-(20 if x<0 and '荷' in t else 13 if x<0 else 0),y-(23 if '荷' in t else 29 if '蕎' in t else 27),d,fontsize=9,color='#333',ha='center' if x>0 else 'left')
for x,y in ((62,-292),(70,-280),(58,-262)): ax.plot(x,y,marker='v',color=N,ms=7)
ax.text(66,-287,'▲ 白鷺、稻草人',fontsize=9,color=N)
ax.text(-172,-411,'紅字＝這次新加的，都不在 John、Josh、Eli 的工作包裡',fontsize=11,color=N,weight='bold')
ax.annotate('',xy=(-6,-160),xytext=(-22,-226),arrowprops=dict(arrowstyle='->',color='#9bbb59',lw=2))
ax.set_xlim(-175,160);ax.set_ylim(-415,-130);ax.set_aspect('equal');ax.grid(alpha=.25)
ax.set_title('A2 村外官道 落點圖 v3（加 10–13）',fontsize=13)
ax.set_xlabel('x 東（m）');ax.set_ylabel('y 北（m）')
fig.savefig('A2_落點提案_v3.png',dpi=100,bbox_inches='tight')
