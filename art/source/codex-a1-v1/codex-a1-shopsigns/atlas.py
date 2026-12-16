"""Source channels for the Blender trim bakes. Coordinates in texels from upper left."""
import numpy as np, sys,math
from scipy.ndimage import map_coordinates,gaussian_filter,zoom
from scipy.interpolate import PchipInterpolator
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
D=Path('work')
S=2048
pi=np.pi;sin=np.sin;cos=np.cos;exp=np.exp;clip=lambda t:np.clip(t,0,1)
def field(h,w,a,b=None):
    b=b or a
    u,v=max(2,round(h/a)),max(2,round(w/b))
    return zoom(rng.standard_normal((u,v),dtype='f'),(h/u,w/v),order=1 if a<3 else 3)
def blend(a,b,t):return a+(np.array(b,'f')-a)*np.asarray(t)[...,None]
def put(key,kind,base=None):
    l,t,r,b=rect[key];w=r-l;h=b-t
    y,x=np.mgrid[:h,:w].astype('f');u=x/(w-1);v=y/(h-1)
    def n(a,b=None):return field(h,w,a,b)
    p=n(1);m=n(5);f=n(16);g=n(60);q=n(175)
    fb=.48*g+.29*f+.19*m+.14*p
    H=.05*p;R=.78+.03*m;M=0*x
    if kind=='fabric':
        flag=K=='LF06a';back=key=='back'
        X=870*u;Y=2024*v
        wx=X+.56*f+.4*g;wy=Y+.52*g+.48*f
        weft=sin(wy*1.83+n(1,300)*.34);warp=sin(wx*1.72+n(300,1)*.25)
        weave=warp*.6+weft*.56+sin(wx*.86)*sin(wy*.915)*.82
        fib=n(72,1.3)+n(1.3,69)
        dist=np.minimum(np.minimum(X,870-X),np.minimum(Y,2024-Y))
        hem=clip((29-dist+.82*m)*.9)
        seam=exp(-((dist-31)/2.5)**2)
        stitch=exp(-((dist-19+.38*m)/1.15)**2)*clip(1+sin((X+Y)*.50)*2)
        stain=clip((fb+.4*q+v**5*1.3+exp(-dist/54)*.75-.42)*.78)
        dye=([148,67,42] if flag else [198,174,131])
        C=np.array(dye,'f')+(.92*q*11+fb*15+weave*7+fib*4.3+5*p)[...,None]
        C=blend(C,[207,151,106] if flag else [232,209,168],clip(.14-.23*q+.12*f+.08*m)*.57)
        C*= (1-.32*stain-.24*hem-.21*seam+.16*stitch-.18*exp(-dist/5)+.08*exp(-((dist-37)/4)**2))[...,None]
        H+=.19*weave+.09*fib+.28*fb-.52*seam+.42*hem+.45*stitch
        R=.87+.026*f+.016*p
        crease=sin(wx*.032+Y*.009+q*.65)*.75+.49*sin(wy*.075+g*1.45+u*25)
        H+=crease*1.35+.41*weave*.23
        C+=(crease*3.2)[...,None]
        ink=brush('酒' if flag else '茶')
        xx=(u-.5)*1.13+.5; yy=(v-(.432 if flag else .438))*(2.39 if flag else 2.65)+.5
        a=map_coordinates(ink,[yy*1023,xx*1023],order=1,mode='constant')
        a=gaussian_filter(a,1.9 if back else .57)
        pigment=clip(.875-.082*f+.064*g-.047*weave-.085*p-.16*clip(m+q-.6))
        if back:pigment*=.40
        C=blend(C,C*.115+np.array([9,8,6])+p[...,None]*3,a*pigment)
    elif kind in ('board','seat','wood'):
        src=np.asarray(Image.open(D/'plank.png').convert('RGB'),dtype='f')
        A=344 if kind=='seat' else (660 if key=='back' else 957)
        if kind=='wood':a=370+u*221;b=v*2044
        else:a=A+v*251;b=u*1955+33
        C=np.stack([map_coordinates(z,[b,a],order=1) for z in src.transpose(2,0,1)],2)
        nv=n(1.1,73)+.42*n(3,170) if kind!='wood' else n(65,1.1)
        grain=sin((v*h if kind!='wood' else u*w)*.48+g*1.6+n(8,108)*2)
        C=(C-[99,83,68])*1.32+np.array([131,96,63] if kind=='board' else [111,83,58])
        C+=(nv*7+grain*3+p*4+6*fb+4*q)[...,None]
        H+=.10*nv+.27*fb+np.mean(C,axis=2)*.009
        if kind!='wood':
            Y=y+2.1*g+3.4*n(22,170)+.3*m
            for xx,yy,sz in [(211,418,1.),(1367,229,.68),(1064,512,.42)]:
                rad=np.hypot((x-xx)/2.34,y-yy)/sz
                Y+=18*sz*np.tanh((y-yy)/11)*exp(-(rad/54)**2)
                knot=exp(-(rad/12)**2)+.3*exp(-(rad/29)**2)*cos(rad*.76+fb)
                C-=knot[...,None]*48;H-=.44*knot
            grain=map_coordinates(n(2,190)+n(7,230)*.67,[Y,x],order=1,mode='reflect')
            valley=clip(-grain*.8-.56+.3*m)
            C+=(grain*8-valley*28+2*f)[...,None];H+=.16*grain-.28*valley
            C=blend(C,[95,83,65],.36*clip(fb+.36*q+.19*p-.14))
        if kind!='wood':
            edge=np.minimum(np.minimum(x,w-x),np.minimum(y,h-y))
            wear=clip((30+14*fb-edge)/23)
            C+=wear[...,None]*30
            C*= (1-.2*clip(fb+exp(-edge/60)-.2))[...,None]
            for j in range(23):
                length=rng.uniform(.044,.37);along=u if j%2 else 1-u
                line=rng.uniform(.025,.976)+rng.uniform(-.07,.07)*along+.0021*g+.0011*f+.0006*m
                crack=clip(1.5-np.abs(v-line)*h/(rng.uniform(.69,3.7)*clip(1-along/length)+.01))*clip((length-along)*45)
                C*=1-.75*crack[...,None];H-=crack*1.8
            if kind=='board' and key=='main':
                ink=brush('雜貨')
                a=map_coordinates(ink,[(v-.501)*1250+512,(u-.5)*2770+1024],order=1,mode='constant')
                C=blend(C,C*.1+[15,10,8],a*clip(.94-.09*nv-.10*m-.06*p))
            if kind=='seat':
                polish=exp(-((u-.5)/.293)**4-((v-.49)/.49)**4)
                R-=.37*polish;C+=polish[...,None]*np.array([18,13,6])
                H*=1-.59*polish
    elif kind=='gourd':
        grain=n(55,1.7)+.32*n(100,4)
        scars=.68*n(24)+.34*n(8)+.21*n(3)+.13*p+.24*grain+.21*g
        threshold=1.20-.43*exp(-((v-.92)/.08)**2)-.22*sin(v*18)
        chip=clip((scars-threshold)*5.5)
        lip=clip((scars-threshold+.24)*5)-chip
        C=np.array([107,30,20])+(q*10+fb*13+p*3+grain*3)[...,None]
        C=blend(C,[69,26,13],lip*.58)
        C=blend(C,[184,127,70]+(grain*11+fb*18)[...,None],chip)
        H+=.065*grain+.10*fb-.93*chip-.22*lip+.11*sin(v*500+f*.25)
        R=.49+.077*g+.047*f+.26*chip
    elif kind=='bamboo':
        vein=n(130,1.2)+n(34,1)*.59
        scuff=clip(n(65,2)+.55*q+.66*m-1.25)
        C=np.array([145,111,59])+(q*13+fb*16+11*vein+4*p-58*scuff)[...,None]
        C=blend(C,[88,67,34],clip(.57*g+.32*m+.2*p+.4*f-.5)*.65)
        H+=.15*vein-.46*scuff+.18*fb;R=.63+.08*fb
    elif kind=='rope':
        phase=(u*3-v*57)*2*pi+.08*m
        c=(.5+.5*cos(phase))**.45
        fiber=sin(phase*6+u*2*pi*9+.4*m)+.56*sin(phase*11+v*2*pi*47)
        C=np.array([137,105,69])+(64*(c-.54)+9*fiber+8*p+fb*12+q*6)[...,None]
        H+=c*2.9+.12*fiber+.09*p
    elif kind=='rust':
        z=clip(fb*1.42+.3)
        C=blend(np.array([54,48,42]),[143,72,33],z)+(p*7+f*9)[...,None]
        R=.45+.4*z;M=.9*(1-z);H+=.35*fb
    else:
        C=np.array(base)+(p*6+q*9+fb*15+n(60,1)*5+sin(x*1.9)*5+sin(y*2.1)*4)[...,None]
        H+=.12*sin(x*1.9)+.12*sin(y*2.1)+.18*fb
    dy,dx=np.gradient(H)
    N=np.stack((-dx,dy,np.ones_like(dx)),2);N/=np.linalg.norm(N,axis=2,keepdims=True)
    O=np.stack((clip(1+.38*(H-gaussian_filter(H,4))),clip(R),M),2)
    for atlas,data in zip(maps,[C,255*O,127.5*(N+1)]):
        atlas[t-7:rect[key][3]+7,l-7:r+7]=np.pad(np.clip(data+.5,0,255).astype('uint8'),((7,7),(7,7),(0,0)),mode='edge')
def brush(ch):
    W=2048 if ch=='雜貨' else 1024
    canvas=Image.new('L',(W,1024));draw=ImageDraw.Draw(canvas)
    if W==2048:
        font=ImageFont.truetype('C:/Windows/Fonts/kaiu.ttf',1000)
        for i,c in enumerate(ch):
            box=font.getbbox(c);draw.text((i*1024+512-(box[0]+box[2])/2,510-(box[1]+box[3])/2),c,font=font,fill=255,stroke_width=6)
    else:
        def stroke(*points):
            P=np.asarray(points);tt=np.linspace(0,len(P)-1,240)
            X,Y,D=PchipInterpolator(np.arange(len(P)),P)(tt).T
            for i in range(240):
                xx,yy=X[i]*10,Y[i]*10;r=D[i]*5;draw.ellipse((xx-r,yy-r*.88,xx+r,yy+r*.88),fill=255)
            for j in range(30):
                u=rng.uniform(-.61,.61);z=rng.uniform(-.5,.5)
                draw.line(list(zip(X*10+u*D*10,Y*10+z*D*10)),fill=int(rng.integers(110,256)),width=int(rng.integers(1,4)))
        if ch=='酒':
            stroke((11,10,1),(19,13,7),(23,19,8),(23,23,.8))
            stroke((5,34,1),(13,36,8),(16,41,7),(16,44,1))
            stroke((6,73,.5),(14,71,6),(22,55,4),(32,34,.4))
            stroke((9,72,2),(15,79,10),(17,90,7),(19,93,.7))
            stroke((29,18,.6),(37,19,6),(69,15,6),(87,12,9),(96,15,.6))
            stroke((48,19,3),(53,22,7),(51,47,6),(47,56,4),(38,64,.5))
            stroke((64,18,3),(68,22,7),(66,48,7),(70,53,6),(81,51,6))
            stroke((30,33,.5),(35,38,8),(36,68,7),(37,89,8),(38,94,.5))
            stroke((35,37,4),(63,34,5),(83,31,8),(88,35,9),(86,66,8),(84,89,10),(81,95,1))
            stroke((38,69,1),(49,68,5),(72,65,7),(81,67,.6))
            stroke((37,86,3),(60,83,6),(82,83,7))
        else:
            stroke((8,23,.5),(16,25,7),(57,19,6),(82,16,9),(93,19,.7))
            stroke((24,7,.7),(32,10,10),(35,27,7),(37,35,.7))
            stroke((63,4,.7),(69,9,10),(64,21,6),(55,34,.5))
            stroke((45,27,1),(50,32,9),(35,47,8),(20,56,5),(3,62,.5))
            stroke((50,32,2),(64,43,7),(83,51,11),(98,53,.5))
            stroke((22,65,.5),(29,65,6),(64,60,7),(77,62,.5))
            stroke((44,50,.5),(51,54,9),(51,75,8),(50,91,10),(47,96,1),(36,86,.4))
            stroke((32,70,.6),(34,74,8),(26,82,8),(11,90,.3))
            stroke((62,70,.5),(76,75,8),(84,83,10),(85,88,1))
    a=np.asarray(canvas,dtype='f')/255
    h,w=a.shape;y,x=np.mgrid[:h,:w].astype('f')
    def n(s,t=None):return field(h,w,s,t)
    j=n(1);f=n(6);z=n(34);q=n(110)
    yy=y+10*q+3*z+1.8*f+1.3*j+(x-w*.5)*.037
    xx=x+12*n(150)+4*n(39)+1.6*n(5)+1.2*n(1)+(y-512)*.042
    a=map_coordinates(a,[yy,xx],order=1)
    mask=clip((n(65,2)*.95+.54*n(2,61)+.38*j+.34*z+.64*q-1.68)*1.65)
    return clip(a*(1-.89*mask)+.19*gaussian_filter(a,3))
rect={'main':(12,12,882,2036),'back':(906,12,1590,2036),'pole':(1610,12,1830,2036),'rope':(1850,12,1960,2036),'red':(1978,12,2036,484),'blue':(1978,504,2036,976),'tan':(1978,996,2036,1468),'rust':(1978,1488,2036,2036)}
if __name__=='__main__':
    for K in sys.argv[1:]:
        rng=np.random.default_rng(710+ord(K[-1]))
        maps=[np.zeros((S,S,3),'uint8') for _ in range(3)]
        maps[2][:]=[128,128,255];maps[1][:]=[255,200,0]
        if K in ['LF06a','LF06b']:put('main','fabric');put('back','fabric')
        if K=='LF06c':rect['main']=(12,12,1590,1332);put('main','gourd')
        if K in ['LF06d','LF07']:
            rect.update(main=(12,12,1590,678),back=(12,700,1590,1366))
            for key in ('main','back'):put(key,'seat' if K=='LF07' else 'board')
        put('pole','bamboo' if K in ('LF06a','LF06d') else 'wood')
        put('rope','rope');put('rust','rust')
        put('red','plain',[140,48,32]);put('blue','plain',[58,77,82]);put('tan','plain',[183,143,88])
        for A,s in zip(maps,'CON'):Image.fromarray(A).save(D/(K+s+'.png'),compress_level=2)
        Image.fromarray(maps[0]).resize((768,768)).save(D/(K+'preview.png'))
        print(K,flush=True)



