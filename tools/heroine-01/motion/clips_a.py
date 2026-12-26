# 走、跑、待機（數據參照：綾華 走 1.17s 跑 0.67s；長離 待機重心放一腳）
def arm_lady(t,ph,C):      # 古裝女子走路：左手貼腹、右手覆在左手上，前臂微微往下
    n=len(t); o=np.ones(n); w=np.cos(2*np.pi*(ph-.05)); b=np.cos(4*np.pi*(ph-.12))
    C['lw']=np.stack([.050*o+.0015*w,.086*o,-.124*o+.0012*b],1); C['rw']=np.stack([-.048*o+.0015*w,.101*o,-.120*o+.0012*b],1); C['le'][:]=16; C['re'][:]=16; C['lo'][:]=0; C['ro'][:]=0
CLASP=dict(lf_=[(0,'flat')],rf=[(0,'flat')],orL=[(0,(180,4),(-82,-15),1)],orR=[(0,(180,4),(82,-13),1)],drag=.0)
def swing(ax,af,ab,h,out=0,lead=.02,bend=.05,bk=.012):   # 自然擺臂：前擺 af、後擺 ab（單位），h 手的高度
    def f(t,ph,C):
        for s,k,o in (('L','lw',.5),('R','rw',0.0)):
            sg=1 if s=='L' else -1; w=np.cos(2*np.pi*(ph+o-lead)); fw=np.where(w>0,w*af,w*ab); z=h+bend*np.maximum(w,0)**1.3+bk*np.maximum(-w,0); C[k]=np.stack([sg*(ax+out*np.maximum(-w,0)-.03*np.maximum(w,0)),fw+.02,z],1)
        C['lo']=np.stack([10+8*np.cos(2*np.pi*(ph+.5-.12)),np.full(len(t),-12.),np.zeros(len(t))],1); C['ro']=np.stack([10+8*np.cos(2*np.pi*(ph-.12)),np.full(len(t),-12.),np.zeros(len(t))],1)
    return f
def trail(back,h,ax,amp):  # 跑：雙手往後拖，長袖才會飄（綾華式）
    def f(t,ph,C):
        for s,k,o in (('L','lw',.5),('R','rw',0.0)):
            sg=1 if s=='L' else -1; w=np.cos(2*np.pi*(ph+o-.03)); C[k]=np.stack([sg*(ax+.008*w),-back+amp*w,h+.014*w],1)
        n=len(t); C['lo']=np.stack([22+6*np.cos(2*np.pi*(ph+.4)),np.full(n,8.),np.zeros(n)],1); C['ro']=np.stack([22+6*np.cos(2*np.pi*(ph-.1)),np.full(n,8.),np.zeros(n)],1); C['le'][:]=18; C['re'][:]=18
    return f
def hang(ax,af,ab,h,bend=.012):   # 走路：手自然垂在裙邊，肩膀帶動、手腕放鬆
    def f(t,ph,C):
        n=len(t)
        for s,k,o in (('L','lw',.5),('R','rw',0.0)):
            sg=1 if s=='L' else -1; w=np.cos(2*np.pi*(ph+o-.03)); fw=np.where(w>0,w*af,w*ab); C[k]=np.stack([sg*(ax-.008*np.maximum(w,0)),fw+.006,h+bend*np.maximum(w,0)**1.5+.004*np.maximum(-w,0)],1)
        C['lo']=np.stack([7+3*np.cos(2*np.pi*(ph+.5-.14)),np.full(n,-14.),np.zeros(n)],1); C['ro']=np.stack([7+3*np.cos(2*np.pi*(ph-.14)),np.full(n,-14.),np.zeros(n)],1); C['le'][:]=8; C['re'][:]=8
    return f
def lady(sw=0.0):   # 左手扶劍鞘；右手肘彎、輕放腹前（sw>0：右手自然小擺，手肘還是彎的）
    def f(t,ph,C):
        n=len(t); b=np.cos(4*np.pi*(ph-.12)); w=np.cos(2*np.pi*(ph-.06)); o=np.ones(n)
        C['lw']=np.stack([.110*o,.046+.003*np.cos(2*np.pi*(ph+.42)),-.137+.002*b],1); C['lo'][:]=(6,-8,-6); C['le'][:]=14
        if sw: C['rw']=np.stack([-.092+.022*np.maximum(w,0),.036+sw*w,-.158+.030*np.maximum(w,0)**1.4+.006*np.maximum(-w,0)],1); C['re'][:]=14; C['ro']=np.stack([10+4*np.cos(2*np.pi*(ph-.20)),-14*o,0*o],1)
        else: C['rw']=np.stack([-.044+.004*w,.090+.004*w,-.112+.0025*b],1); C['re'][:]=22; C['ro']=np.stack([4+2*np.cos(2*np.pi*(ph-.16)),-8*o,0*o],1)
    return f
def low_run(side='LR',x=.132,f=-.082,h=-.160,am=.020):   # 綾華式跑：兩手低垂身側、微微往後，只隨步子小擺
    def fn(t,ph,C):
        n=len(t); o=np.ones(n)
        for s,k,lo,le,of in (('L','lw','lo','le',.5),('R','rw','ro','re',0.0)):
            if s not in side: continue
            sg=1 if s=='L' else -1; w=np.cos(2*np.pi*(ph+of-.06)); C[k]=np.stack([sg*(x-.004*w),f+am*w,h+.004*w],1); C[lo][:]=0; C[le][:]=float(os.environ.get("RLE","-14"))
    return fn
LOWR=dict(orL=[(0,(-90,-8),(158,-56),.85)],orR=[(0,(90,-8),(-158,-56),.85)],poleL=(.45,.85,-.1),poleR=(-.45,.85,-.1))
def hero_run(side='LR',ff=.100,fb=.125,z0=-.150,up=.040,x=.138,mid=-.022):   # 女劍士跑：手肘彎、手在腰高前後擺，往前收到腹前、往後過臀
    def fn(t,ph,C):
        n=len(t); o=np.ones(n)
        for s,k,lo,le,of in (('L','lw','lo','le',.5),('R','rw','ro','re',0.0)):
            if s not in side: continue
            sg=1 if s=='L' else -1; w=np.cos(2*np.pi*(ph+of-.05)); a=np.maximum(w,0)**1.15; b=np.maximum(-w,0)**1.15
            C[k]=np.stack([sg*(x-.040*a+.010*b),mid+ff*a-fb*b,z0+up*a+.016*b],1); C[lo]=np.stack([7+5*np.cos(2*np.pi*(ph+of-.17)),-10*o,0*o],1); C[le][:]=10
    return fn
HRUN=dict(poleL=(.42,.85,-.30),poleR=(-.42,.85,-.30),drag=.45)
def hiyuki_run(side='LR',F=(.016,.108,-.112),B=(.140,-.060,-.182)):   # 照緋雪：前手橫收到腹部正中，後手自然垂在身側略後；兩端各停一下
    F=N(F); B=N(B)
    def fn(t,ph,C):
        n=len(t); o=np.ones(n)
        for s,k,lo,le,of in (('L','lw','lo','le',.5),('R','rw','ro','re',0.0)):
            if s not in side: continue
            sg=1 if s=='L' else -1; w=.5+.5*np.cos(2*np.pi*(ph+of-.05)); e=w*w*(3-2*w); q=B[None]*(1-e[:,None])+F[None]*e[:,None]; q[:,2]-=.010*np.sin(np.pi*e); q[:,0]+=.012*np.sin(np.pi*e); q[:,0]*=sg
            C[k]=q; C[lo]=np.stack([3+4*np.cos(2*np.pi*(ph+of-.16)),-14*o,0*o],1); C[le][:]=8
    return fn
HYU=dict(poleL=(.52,.55,-.55),poleR=(-.52,.55,-.55),drag=.35)
# 照綾華跑步逐格量的表（Lh1OE5Lrl0o 側面 37.0–37.67s、正面 44.0–44.5s；身高 = 1）
#   相位（0 = 這隻腳著地）、腳在髖前後、離地、腳掌角度
REFLEG=[(0,.210,0,-9),(.05,.150,0,0),(.16,-.020,0,0),(.26,-.180,0,24),(.32,-.270,.004,58),(.388,-.395,.088,78),(.483,-.470,.186,99),(.565,-.402,.216,102),(.66,-.242,.192,90),(.755,-.088,.138,64),(.864,.125,.048,16),(.946,.222,.014,-6)]
def ref_run(lean=23,amp=1.,lift=1.,arms='LR',yaw=10.,F=(.074,.092,-.048),B=(.138,-.143,-.170)):
    F=N(F); B=N(B)
    def ex(t,ph,C):
        n=len(t); o=np.ones(n)
        for k,of,sg in (('lf',0.,1),('rf',.5,-1)):
            q=curve([(a,(f*amp,z*lift,pt)) for a,f,z,pt in REFLEG]+[(1.,(REFLEG[0][1]*amp,0,REFLEG[0][3]))],np.mod(ph+of,1),1.,'p'); C[k]=np.stack([sg*.016*o,q[:,0],np.maximum(q[:,1],0),sg*3*o,q[:,2]],1)
        a=2*np.pi*(ph-.16); C['hp']=np.stack([.007*np.cos(a),.004*np.cos(4*np.pi*(ph+.05)),-.046+.024*np.cos(4*np.pi*(ph-.03))],1)
        ln=lean+6*np.cos(4*np.pi*(ph+.11)); C['hr']=np.stack([-10*np.cos(2*np.pi*(ph+.02)),.72*ln,3.5*np.cos(a)],1); C['ch']=np.stack([yaw*np.cos(2*np.pi*(ph-.02)),1.18*ln,-2.2*np.cos(a-.25)],1); C['hd']=np.stack([.15*yaw*np.cos(2*np.pi*(ph-.05)),.30*ln+.8*np.cos(4*np.pi*(ph-.05)),-.8*np.cos(a-.3)],1)
        for s,k,lo,le,of in (('L','lw','lo','le',.5),('R','rw','ro','re',0.)):
            if s not in arms: continue
            sg=1 if s=='L' else -1; w=.5+.5*np.cos(2*np.pi*(ph+of+.09)); e=w*w*(3-2*w); q=B[None]*(1-e[:,None])+F[None]*e[:,None]; q[:,2]-=.062*np.sin(np.pi*e); q[:,0]+=.006*np.sin(np.pi*e); q[:,0]*=sg
            C[k]=q; C[lo]=np.stack([4+5*np.cos(2*np.pi*(ph+of-.05)),-12*o,0*o],1); C[le][:]=8
    return ex
_noarm=lambda t,ph,C: None
REFK=dict(poleL=(.36,.80,-.45),poleR=(-.36,.80,-.45),drag=.35)
def scab(t,ph,C):  # 左手扶劍鞘
    n=len(t); C['lw']=np.stack([np.full(n,.118),.045+.006*np.cos(2*np.pi*ph),np.full(n,-.235)],1)
gait('WalkSlow',1.30,.50,.62,.030,.018,.0085,.013,5,3.4,1.0,3.0,arm_lady,toeoff=40,heel=-13,yawf=4,headp=0,le=None) if False else None
gait('WalkSlow',1.44,.66,.63,.018,.026,.0028,.008,3,1.6,0.8,1.2,arm_lady,hz=-.024,toeoff=31,heel=-7,yawf=4,**CLASP)
gait('Walk',1.17,.76,.61,.021,.026,.0032,.008,4,1.8,1.6,1.6,arm_lady,hz=-.031,toeoff=36,heel=-8,yawf=4,**CLASP)
gait('WalkFast',.97,.94,.59,.025,.025,.0040,.008,5,2.2,3.6,2.2,arm_lady,hz=-.053,toeoff=38,heel=-12,yawf=4,**CLASP)
gait('Run',.667,1.50,.32,.1,.016,0,0,0,0,0,0,_noarm,flight=1,ex=ref_run(),rf=[(0,'half')],lf_=[(0,'half')],**REFK)
gait('Sprint',.58,1.63,.32,.1,.016,0,0,0,0,0,0,_noarm,flight=1,ex=ref_run(lean=32,amp=1.05,lift=1.08,yaw=12,F=(.072,.108,-.040),B=(.142,-.165,-.150)),rf=[(0,'half')],lf_=[(0,'half')],**REFK)
# 待機：重心在右腳、胯往右、左手扶劍鞘、右手自然垂
T=5.2; br=lambda t,a,o=0:a*math.sin(2*math.pi*(t/2.6)+o)
K=[]
for i in range(9):
    t=T*i/8; s=math.sin(2*math.pi*t/T); b=math.sin(4*math.pi*t/T)
    K.append((t,dict(hp=(-.020-.004*s,-.004,-.0065+.0012*b),hr=(-7+1.2*s,1.5,-4.2-.6*s),ch=(-2+1.6*s,-1.5-.9*b,2.6+.7*s),hd=(4+3.0*s,1.5+.8*b,-3.2+1.0*s),lf=(.050,.040,0,24,0),rf=(-.032,-.012,0,-10,0),lw=(.112,.046+.002*s,-.138+.003*b),rw=(-.112-.002*s,.022+.003*s,-.190+.003*b),lo=(6,-8,-6),ro=(1+1.5*b,-8,0),le=(14,),re=(6,))))
build('Idle',T,K,cyc=True,armed=False,lf_=[(0,'hold')],rf=[(0,'relax')])
