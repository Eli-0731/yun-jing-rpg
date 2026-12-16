import bpy,bmesh,math,sys,json,os,random,struct
from math import pi,sin,cos,exp,sqrt
from mathutils import Vector as V,Matrix
from pathlib import Path
sys.dont_write_bytecode=True
root=Path.cwd();out=root/'out';work=root/'work'
sys.path.insert(0,r'C:\Users\User\.agents\skills\blender-asset-qa\scripts')
import qa_check
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.unit_settings.system='METRIC'
T=2*pi
rect={'main':(12,12,882,2036),'back':(906,12,1590,2036),'pole':(1610,12,1830,2036),'rope':(1850,12,1960,2036),'red':(1978,12,2036,484),'blue':(1978,504,2036,976),'tan':(1978,996,2036,1468),'rust':(1978,1488,2036,2036)}
def uv(key,u,v):
    l,t,r,b=rect[key];return ((l+1+(r-l-2)*u)/2048,1-(t+1+(b-t-2)*v)/2048)
def vert(c):
    vs.append(tuple(c));return len(vs)-1
def face(indices,key,uvs=None,sm=True):
    if uvs==None:uvs=[(.5+.38*cos(i*T/len(indices)),.5+.38*sin(i*T/len(indices))) for i in range(len(indices))]
    fs.append(indices);us.extend([uv(key,*p) for p in uvs]);smooth.append(sm)
def join(a,b,key,t0=0,t1=1,sm=True):
    n=len(a)
    for j in range(n):
        f=(j+1)%n
        face([a[j],a[f],b[f],b[j]],key,[(j/n,t0),((j+1)/n,t0),((j+1)/n,t1),(j/n,t1)],sm)
def path(fn,n):return [V(fn(i/n)) for i in range(n+1)]
def tube(pts,r,key='rope',n=8,loop=False,lobe=False,flat=1):
    P=list(map(V,pts))
    if loop and (P[0]-P[-1]).length<.000001:P.pop()
    rings=[];d=[0];total=sum((x-y).length for x,y in zip(P,P[1:]))+((P[0]-P[-1]).length if loop else 0)
    rep=max(1,round(total/(r*2.55))) if key=='rope' else 0
    for i,c in enumerate(P):
        w=(P[(i+1)%len(P) if loop else min(i+1,len(P)-1)]-P[i-1 if i or loop else i]).normalized()
        if i==0:e=w.orthogonal().normalized()
        else:e=(e-w*e.dot(w)).normalized();d.append(d[-1]+(c-P[i-1]).length)
        h=w.cross(e);a=i/max(1,len(P)-1)
        rr=r(a) if callable(r) else r
        ring=[]
        for j in range(n):
            an=T*j/n
            rad=rr*(1+(.105*cos(3*an-T*rep*d[-1]/total) if lobe else 0))
            ring.append(vert(c+rad*(cos(an)*e+flat*sin(an)*h)))
        rings.append(ring)
    if loop:rings.append(rings[0]);d.append(total)
    for i in range(len(rings)-1):
        a,b=d[i]/total,d[i+1]/total
        if key=='rope':
            stretch=rep/57
            if stretch>1:
                stretch=stretch/math.ceil(stretch)*round((len(rings)-1)/math.ceil(stretch))/(max(1,round((len(rings)-1)/math.ceil(stretch))))
                period=round((len(rings)-1)/math.ceil(rep/57))
                a=i%period/period*stretch;b=(i%period+1)/period*stretch
            else:a*=stretch;b*=stretch
        join(rings[i],rings[i+1],key,a,b)
    if not loop:
        for ring in (rings[0],rings[-1]):face(ring,key,sm=False)
def hoop(c,r,s,key='rope',axis=2,n=16,m=6,aspect=1):
    c=V(c);p=V((0,0,0));q=p.copy();p[(axis+1)%3]=r;q[(axis+2)%3]=r*aspect
    tube(path(lambda a:c+p*cos(T*a)+q*sin(T*a),n),s,key,m,True)
def coil(c,r,s,count,axis=2,n=12,m=6,key='rope'):
    def point(t):
        a=t*count*T;x=list(c);x[axis]+=(t-.5)*count*s*1.85;x[(axis+1)%3]+=r*cos(a);x[(axis+2)%3]+=r*sin(a);return x
    tube(path(point,n*count),s,key,m)
def stalk(a,b,r,k):
    a=V(a);b=V(b);w=(b-a).normalized();e=w.orthogonal().normalized();h=w.cross(e);L=(b-a).length
    N=12 if L>1.1 else 10
    profile=[(0,.67),(.001,.94),(.005,1)]
    if k=='pole' and K=='LF06a':
        for i in range(1,round(L/.325)):
            v=L*i/round(L/.325)+R.uniform(-.038,.038)
            profile.extend([(v-.022,.969),(v-.009,1.08),(v,1.12),(v+.006,1.04),(v+.014,.98)])
    profile.extend([(L-.005,1),(L-.0005,.96),(L,.68),(L-.051,.655)])
    def circ(t,rad):
        c=a+w*t
        if L>2:c.x+=.021*sin(4.5*t/L);c.y+=.012*sin(7*t/L)
        return [vert(c+(cos(T*j/N)*e+sin(T*j/N)*h)*r*rad*(1-(.24 if L>2 else .037)*t/L)*(1+.025*sin(j*3+t*6))) for j in range(N)]
    rings=[circ(*p) for p in profile]
    for i in range(len(rings)-1):
        z=profile[i][0];kk=k
        if i==0 or i==len(rings)-2:kk='tan' if K=='LF06a' else k
        if i==len(rings)-2:kk='rope' if K=='LF06a' else k
        if profile[i][1]==1.12:kk='rope'
        join(rings[i],rings[i+1],kk,z/L,profile[i+1][0]/L)
    if K=='LF06a':
        inner=circ(.053,.645)
        join(rings[0],inner,'rope',.46,.58)
        face(inner,'rust',sm=False)
    else:face(rings[0],k,sm=False)
    face(rings[-1],'rust' if K=='LF06a' else k,sm=False)
def ribbon(P,width,key,twist=.6,thick=.0024,angle=0,tab=False):
    rings=[]
    for i,p in enumerate(P):
        t=i/(len(P)-1);a=angle+twist*t+.21*sin(t*6)
        v=V((cos(a),sin(a),0))*width*.5*(1-.13*t)
        d=V((-sin(a),cos(a),0))*thick*.5
        if tab:
            v=V((width*.5,0,0))
            d=v.cross(V(P[min(i+1,len(P)-1)])-V(P[max(i-1,0)])).normalized()*thick*.5
        rings.append([vert(V(p)+v*j+d*k+V((0,0,0 if tab else j*width*(.14 if i==len(P)-1 else .035*sin(t*8))))) for j,k in [(-1,-1),(1,-1),(1,1),(-1,1)]])
        if i:
            for j in range(4):
                b=(j+1)%4;face([rings[-2][j],rings[-2][b],rings[-1][b],rings[-1][j]],key,[(0,(i-1)/(len(P)-1)),(1,(i-1)/(len(P)-1)),(1,t),(0,t)],j%2==0)
    face(rings[0],key);face(rings[-1],key)
def flutter(c,w,L,key,dx,dy=0,twist=.7,steps=10):
    a=R.uniform(0,6)
    ribbon(path(lambda t:V(c)+V((t*dx+.16*w*sin(6*t),t*dy+.36*w*(sin(8*t+a)-sin(a)),-L*t)),steps),w,key,twist)
teeth=[]
def cloth(flag):
    n,m,pts=json.loads((work/(K+'.json')).read_text())
    X=.517 if flag else 0;Z=3.812 if flag else -.368;Y=-.079 if flag else 0
    W=.60 if flag else .4
    p=[];sheets=[[],[]]
    for i,(x,y,z) in enumerate(pts):
        u=i%(n+1)/n;v=(i//(n+1))/m
        a=(.47 if flag else -.57)*v**1.33+.128*sin(v*6)
        yy=y*(1 if flag else .79)+.017*sin(10*v+5*u)*v+.006*sin(15*pi*u+v*9)*sin(pi*v)
        yy+=W*min(1,v*9)*(.030*sin(u*pi*5.1+2.6*v+.76*sin(8*v+u*4))+.014*sin(u*pi*8.6-4.5*v+.52*sin(15*v)))
        yy+=.025*sin(v*7+u*2)*v
        xx=x*cos(a)-yy*sin(a)+(.136 if flag else -.057)*v**2
        if flag:xx+=.024*sin(v*6)*v
        yy=x*sin(a)+yy*cos(a)
        if i//(n+1)==m:z+=R.uniform(-.011,.021) if flag else R.uniform(-.003,.003)
        z+=v**3*((.067 if flag else -.019)*(u-.45)+.012*sin(u*9))
        p.append(V((X+xx,Y+yy,Z+z)))
        for j in [0,1]:sheets[j].append(vert(p[-1]+V((-sin(a),cos(a),0))*(j-.5)*.0036))
    for j,grid in enumerate(sheets):
        for l in range(m):
            for i in range(n):
                idx=l*(n+1)+i
                face([grid[idx+d] for d in (0,1,n+2,n+1)],['main','back'][j],[(i/n,l/m),((i+1)/n,l/m),((i+1)/n,(l+1)/m),(i/n,(l+1)/m)])
    edges=[list(range(n+1)),list(range(m*(n+1),(m+1)*(n+1))),list(range(0,len(p),n+1)),list(range(n,len(p),n+1))]
    for ei,edge in enumerate(edges):
        for j,(a,b) in enumerate(zip(edge,edge[1:])):
            face([sheets[0][a],sheets[0][b],sheets[1][b],sheets[1][a]],'red' if flag else 'tan',sm=False)
        if flag:
            num=[8,8,20,20][ei]
            for j in range(num):
                a,b=[edge[round((len(edge)-1)*f/num)] for f in [j,j+1]]
                A,B=p[a].lerp(p[b],.045),p[b].lerp(p[a],.045)
                d=(p[a]-p[a+[n+1,-n-1,1,-1][ei]]).normalized()
                if ei<2:d=V((.18,0,1 if ei==0 else -1))
                C=(A+B)/2+d*(R.uniform(.045,.075) if ei else .025)+V((.006,R.uniform(-.016,.016),-.012))
                J=V((0,.00125,0))
                v=[vert(q+sg*J) for sg in [-1,1] for q in (A-.0019*d,B-.0019*d,C)]
                teeth.extend(v)
                col='tan'
                for F in ((0,1,2),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)):face([v[q] for q in F],col,sm=False)
    for i in [0,6,12,18,24]:
        c=p[i];top=Z+.06
        ll=[V((c.x,Y+dy,top+dz)) for dy,dz in [(-.002,-.071),(-.027,-.019),(-.029,.004),(-.02,.022),(0,.029),(.02,.022),(.029,.004),(.026,-.018),(.003,-.071)]]
        ribbon(ll,.044 if flag else .037,'red' if flag else 'tan',0,.003,tab=True)
    for j in range(36 if flag else 15):
        i=R.randrange(n);a=p[edges[1][i]].lerp(p[edges[1][i+1]],R.random())
        flutter(a+V((0,0,.000095*j)),R.uniform(.0014,.0048),R.uniform(.012,.06) if flag else R.uniform(.006,.024),R.choice(['red','tan']) if flag else 'tan',R.uniform(-.012,.014),.004,.6,3)
    if flag:
        stalk((0,0,0),(0,0,4.035),.052,'pole')
        stalk((-.198,Y,Z+.06),(.99,Y,Z+.06),.025,'pole')
        coil((-.019,0,3.876),.044,.007,6)
        for a in [-1,1]:
            for j in [-1,0,1]:
                tube(path(lambda t:(-.018+(.066+.003*a)*cos(t*T),-.043+.073*sin(t*T),3.872+.056*a*cos(t*T)+j*.0125+.0027*a),16),.006,'rope',6,True)
        tube([(-.04,-.08,3.9),(-.07,-.096,3.83),(-.089,-.09,3.72),(-.081,-.066,3.65)],.006)
        for x in (.195,.84):coil((x,Y,Z+.06),.026,.0046,3,0)
    else:
        stalk((-.299,0,Z+.06),(.294,0,Z+.06),.023,'pole')
        for a in (-1,1):
            x=a*.241
            coil((x,0,Z+.06),.025,.0048,4,0)
            tube([(x,-.016,Z+.076),(x*.97,-.006,-.26),(x*.9,.001,-.145),(x*.8,0,-.020)],.0059)
            coil((x*.975,-.006,-.265),.007,.003,3)
            hoop((x*.8,0,-.016),.014,.0048,'rope',1,14,6)
            coil((x*.818,0,-.041),.006,.0025,3)
            pt=p[edges[1][3 if a==-1 else 21]]
            flutter(pt+V((0,0,.009)),.047,.214 if a==-1 else .19,'blue',.02*a,-.016,a*.93,16)
            for j in range(5):flutter(pt+V((.006*(j-2),0,.006)),.005,.116+R.random()*.053,'tan',.018*a,.013,.8,6)

exec((root/'props.py').read_text(encoding='utf-8-sig'))
exec((root/'finish.py').read_text(encoding='utf-8-sig'))



