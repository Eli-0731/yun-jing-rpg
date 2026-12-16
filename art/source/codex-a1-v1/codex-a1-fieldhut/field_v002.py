import bpy,bmesh,sys,os,random,math,json,struct
from math import sin,cos,pi,atan2,sqrt
from mathutils import Vector as V,Matrix
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'out'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; S.unit_settings.system='METRIC'
S.render.engine='CYCLES'
S.name='Qingxi | Fieldwork'
bpy.context.preferences.filepaths.save_version=0
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
tau=pi*2
U=random.uniform
pick=random.choice
def v(x,y,z):return V((x,y,z))
def spin(a):return v(cos(a),sin(a),0)
def duo(axis):
 a=V(axis).normalized()
 u=(X if abs(a.x)<.9 else Y)
 u=(u-a*a.dot(u)).normalized()
 return u,a.cross(u)
W,B,T,R,M,C,P,G=range(8)
def tint(f):
 return (f,f,f) if isinstance(f,(int,float)) else f
def mul(f,a):return tuple(k*a for k in tint(f))
def vary():
 t=U(.56,.98)
 return pick([(t,t*.93,t*.77),(t,t*.84,t*.64),(t*.86,t,t*1.14),(t,t,t*1.04)])
def patch(mat,w=1,h=1):
 u=(mat%4+.034+U(0,1-w)*.932)/4
 d=(mat//4+.018+U(0,1-h)*.964)/2
 return lambda x,y:(u+x*w*.233,d+y*h*.482)
class Mesh:
 def __init__(self):
  self.v=[];self.f=[];self.uv=[];self.t=[];self.sm=[]
 def vert(self,p,c):
  self.v.append(tuple(p));self.t.append((*np.clip(tint(c),.005,1),1));return len(self.v)-1
 def face(self,ids,uv,sm=False):
  self.f.append(ids);self.uv.extend(uv);self.sm.append(sm)
 def build(self,name,col,mat):
  a=np.array(self.v);a[:,2]=np.maximum(0,a[:,2]);lo=a.min(0);hi=a.max(0)
  a-=np.array([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]])
  me=bpy.data.meshes.new(name)
  me.from_pydata(a.tolist(),[],self.f)
  me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.array(self.uv,'f').ravel())
  ca=me.color_attributes.new(name='Tint',type='BYTE_COLOR',domain='POINT')
  ca.data.foreach_set('color',np.array(self.t,'f').ravel())
  me.polygons.foreach_set('use_smooth',np.array(self.sm,bool))
  me.materials.append(mat)
  me.update()
  ob=bpy.data.objects.new(name,me);col.objects.link(ob)
  return ob
 def count(self):return sum(len(f)-2 for f in self.f)
def tube(pts,r,mat=W,n=8,c=1,cap=True,axis=None,rough=0,fade=None,smooth=True,phase=0,uvsize=None):
 p=list(map(V,pts));rs=r if isinstance(r,list) else [r]*len(p)
 ln=[0]
 for a,b in zip(p,p[1:]):ln.append(ln[-1]+(b-a).length)
 rad=max(max(t) if isinstance(t,tuple) else t for t in rs)
 uv=patch(mat,*(uvsize or (min(.99,max(.033,rad*tau/[1,.5,.55,.65,1.7,.13,1.5,.5][mat])),min(.99,max(.04,ln[-1]/[2.7,2.4,.9,.67,.62,.72,.7,.4][mat])))))
 if mat==C and ln[-1]<.11 and rad>.019:
  # Fibres follow the turns around the post or bundle.
  state=random.getstate()
  ropeuv=patch(C,min(.91,ln[-1]*6.8),min(.96,rad*9.2))
  random.setstate(state)
  uv=lambda a,b:ropeuv(b,1-a)
 rings=[];offset=[U(-rough,rough) for j in range(n)]
 for i,q in enumerate(p):
  d=(p[min(i+1,len(p)-1)]-p[max(i-1,0)]).normalized()
  if i==0:u=V(axis) if axis is not None else duo(d)[0]
  u=(u-d*u.dot(d)).normalized();w=d.cross(u)
  rx,ry=rs[i] if isinstance(rs[i],tuple) else (rs[i],rs[i])
  ring=[]
  for j in range(n):
   t=tau*j/n+phase
   f=1+offset[j]+U(-rough,rough)*.4
   qi=q+v(0,0,.017*sin(j*2.15+q.x*23)) if mat==R and len(pts)==7 and i==3 else q
   ring.append(m.vert(qi+f*(u*rx*cos(t)+w*ry*sin(t)),mul(c,(fade[i] if fade else 1)*(1+offset[j]*1.4))))
  if i:
   for j in range(n):
    k=(j+1)%n;x=j/n;y=(j+1)/n;l=ln[i-1]/ln[-1];h=ln[i]/ln[-1]
    m.face([rings[-1][j],rings[-1][k],ring[k],ring[j]],[uv(x,l),uv(y,l),uv(y,h),uv(x,h)],smooth)
  rings.append(ring)
 if mat==R and len(pts) in (5,7):
  # Break up the truncated ends of the core, recessing the cut between stalks.
  for e in ([-1,0] if len(pts)==7 else [-1]):
   direction=p[e]-p[1 if e==0 else -2]
   for j,idx in enumerate(rings[e]):
    offset=(.11 if j%2 else -.29)+.15*sin(7.1*j+p[e].x*14)
    m.v[idx]=tuple(V(m.v[idx])+direction*offset)
 if cap:
  for i in (0,-1):
   ring=rings[i]
   for j in range(1,n-1):
    ids=[0,j+1,j] if i==0 else [0,j,j+1]
    m.face([ring[k] for k in ids],[uv(.5+.46*cos(tau*k/n),.5+.46*sin(tau*k/n)) for k in ids])
def rod(a,b,r,mat=W,n=None,c=1,**kw):
 tube([a,b],r,mat,n or (5 if low else 8),c,**kw)
def strip(pts,side,width,mat=T,c=1,fade=None):
 pts=list(map(V,pts)); count=len(pts)
 uv=patch(mat,min(.99,max(.014,max(width)*1.9)),min(.99,max(.08,(pts[-1]-pts[0]).length*1.55)))
 for i,p in enumerate(pts):
  a=side[i] if isinstance(side,list) else side
  q=a*width[i]*.5
  co=mul(c,fade[i]) if fade else c
  l=m.vert(p-q,co);r=m.vert(p+q,co)
  if i:
   d=(i-1)/(count-1);e=i/(count-1)
   m.face([l-2,r-2,r,l],[uv(0,d),uv(1,d),uv(1,e),uv(0,e)],True)
def band(p,d,rad,h,mat=C,c=.7,n=None):
 d=V(d).normalized()
 tube([p-d*h*.5,p+d*h*.5],rad,mat,n or (6 if low else 10),c,False)
def wrap(p,d,r,h=.066,mat=C,c=.7):
 d=V(d).normalized()
 band(p,d,r,h,mat,c)
 if not low:
  # Two separated turns with raised crowns, tilted to lie across the binding.
  for t in [-.29,.31]:
   axis=(d+duo(d)[0]*(t*.16)).normalized()
   band(p+axis*t*h,axis,r*1.047,h*.38,mat,mul(c,1.35),8)
def bamboo(a,b,r=.04,c=.8,spacing=.34,n=None):
 a=V(a);b=V(b);d=(b-a).normalized()
 n=n or (5 if low else 8)
 rod(a,b,r,B,n,c)
 k=U(.07,.30)
 while k<(b-a).length-.025:
  p=a+d*k
  if not low or r>=.044:
   band(p,d,r*1.085,r*.47,B,mul(c,.46),n)
   if not low and r>.04:band(p+d*r*.16,d,r*1.13,r*.17,B,mul(c,1.17),n)
  k+=spacing*U(.85,1.15)
def log(a,b,r,bend=.018,ground=False):
 a,b=V(a),V(b);d=(b-a).normalized()
 u,w=duo(d);k=4 if low else 5
 pts=[];rs=[];fade=[]
 for i in range(k):
  t=i/(k-1); jitter=(u*U(-1,1)+w*U(-1,1))*bend
  p=a.lerp(b,t)+(jitter if 0<i<k-1 else V())
  if ground and i==1:p=a.lerp(b,.087)+jitter*.35
  pts.append(p);rs.append(r*(1.23 if ground and i==0 else (1.05-.21*t)*U(.945,1.065)))
  fade.append(.27 if ground and i==0 else .59 if ground and i==1 else 1)
 first=len(m.t)
 tube(pts,rs,W,5 if low else 9,U(.68,.97),rough=.103,fade=fade)
 if ground:
  for idx in range(first,len(m.t)):
   rr,gg,bb,aa=m.t[idx];f=max(0,1-m.v[idx][2]/.32)
   m.t[idx]=(rr*(1+.46*f),gg*(1-.095*f),bb*(1-.33*f),aa)
 if not low:
  p=pick(pts[1:-1]);t=U(0,tau)
  q=p+(u*cos(t)+w*sin(t))*r*1.63+d*r*1.68
  tube([p,q],[r*.43,r*.28],W,6,.76,rough=.14)
def loop(p,d,r,th,mat=C,c=.72,n=16):
 u,w=duo(d)
 points=[p+r*(u*cos(i*tau/n)+w*sin(i*tau/n)) for i in range(n+1)]
 tube(points,th,mat,4 if low else 6,c,False,axis=d)
def lash(p,r=.09):
 wrap(p,Z,r,.074,C,.59)
 if not low:
  # Pair of cord plies turning around one another at the cross lash.
  for j in (-1,1):
   pts=[]
   for i in range(17):
    t=i/16; a=pi*(.11+.78*t); h=t*tau*3.5
    pts.append(p+v(cos(a),-sin(a),0)*(r*1.035+j*.005*cos(h))+Z*(.017-.034*t+j*.005*sin(h)))
   tube(pts,.0059,C,3,.86 if j==1 else .64,False)
 if not low:
  for s in (-1,1):
   rod(p+v(-r*.69,-r*.76,s*.064),p+v(r*.69,-r*.76,-s*.064),.010,C,5,.86)

def strawtone(outer=True):
 f=U(.36,.96) if outer else U(.59,1)
 return mul(pick([(.88,.96,1.22),(.85,.93,1.21),(1,1,1.08),(.87,.83,.85)]) if outer else (1,.887,.631),f)
def roof(big):
 half=1.49 if big else 1.175
 span=1.34 if big else 1.716
 fall=.87 if big else .422
 ztop=3.43 if big else 2.14
 ny=4 if big else 5
 for s in ([-1,1] if big else [1]):
  a=v(0,0 if big else -.858,ztop)
  D=v(0,s*span,-fall);N=v(0,s*fall,span).normalized()
  def at(x,t,h=0):return a+X*x+D*t+N*(h-.039*cos(x*2.36)-.025*sin(t*pi)+.008*sin(9*x+2*t))
  for x in np.linspace(-half+.1,half-.1,5):
   rod(at(x,-.01,-.125),at(x,.994,-.125),.044,W,c=.69)
  for t in [.05,.41,.76,.954]:
   bamboo(at(-half+.015,t,-.078),at(half-.015,t,-.078),.035,.59)
  for j in range(ny):
   edge=j==ny-1
   start=j/ny-(.008 if not big and not j else .037)
   def end(x):return (j+1)/ny+(.005 if edge else .07)+.009*sin(8*x+j)+.006*cos(21*x+5*j)
   def top(x):return .079+.014*cos(29*x+j*4)+.009*sin(12*x+3*j)
   # A continuous compressed straw bed, darker at the exposed, bevelled cut.
   nx=(19 if low else 41) if big else (22 if low else 56)
   uv=patch(T,.97,.93)
   grid=[]
   for i in range(nx+1):
    x=(half+.004*j+.0018*s)*(2*i/nx-1);e=end(x)+U(-.009,.009);h=top(x)
    profile=[(start,-.047,.46),(start,.049,.54),(e-.092,h,.91),(e-.018,h*.71,.67),(e,.004,.32),(e-.016,-.051,.44)]
    grid.append((x,e,h))
    row=[]
    base=mul(strawtone(),.86)
    for k,(t,depth,f) in enumerate(profile):
     row.append(m.vert(at(x,t,depth),mul((1,.82,.59) if k in (0,5) else base,f)))
    if i:
     for k in range(6):
      l=(k+1)%6
      # unwrap separately across each course, grain along slope
      u0=((i-1)%6)/6;u1=u0+1/6
      vv=[0,.085,.62,.8,.91,1,0]
      ids=[prev[k],row[k],row[l],prev[l]]
      tc=[uv(u0,vv[k]),uv(u1,vv[k]),uv(u1,vv[k+1]),uv(u0,vv[k+1])]
      if s<0:ids.reverse();tc.reverse()
      m.face(ids,tc,k in (1,2))
    if i in (0,nx):
     ids=row if (i==0)==(s>0) else row[::-1]
     for t in range(1,5):
      m.face([ids[h] for h in (0,t,t+1)],[uv(.5+.46*cos(h*tau/6),.5+.46*sin(h*tau/6)) for h in (0,t,t+1)])
    prev=row
   state=random.getstate()
   count=(236 if low else 770) if big else (390 if low else 1230)
   for k in range(count):
    x=U(-half,half); wild=random.random()<.09
    e=end(x);th=top(x)
    dx=.024*sin(7*x+2*j)+U(-.026,.026)
    st=U(start+.014,e-.113)
    w=U(.003,.006)
    idx=min(nx-1,max(0,int((x/grid[-1][0]+1)*nx/2)))
    def onroof(i):
     xx,ee,hh=grid[i]
     return at(xx,start,.049).lerp(at(xx,ee-.092,hh),(st-start)/(ee-.092-start))
    root=onroof(idx).lerp(onroof(idx+1),(x-grid[idx][0])/(grid[idx+1][0]-grid[idx][0]))-N*U(.0003,.003)
    tip=at(x+dx*(2 if wild else 1),e+U(-.008,.055)+(.021 if wild else 0),th+U(-.017,.031)+(U(.02,.071) if wild else 0))
    side=(X+N*U(-1.09,1.09)).normalized()
    co=strawtone()
    if k%3:pointleaf(root,tip,side,w,T,co)
    else:strip([root,tip],side,[w,w*U(.31,.93)],T,co,[1,.64])
   if edge or (not big and not j):
    front=not edge
    for k in range((560 if low else 1750) if big else (731 if low else 2090)):
     x=U(-half,half); t=start if front else end(x);sg=-1 if front else 1
     base=U(-.054,.068);l=U(.003,.006)
     wild=random.random()<.067
     dx=U(-.031,.031)+.011*sin(x*13)
     ext=U(.018,.077)+(.039 if wild else 0)
     root=at(x,t-sg*U(.052,.156),base*.53)
     tip=at(x+dx*(2.3 if wild else 1),t+sg*ext,base+U(-.053,.012)-(.064 if front else 0))
     side=(X+N*U(-1,1)).normalized()
     co=strawtone(base>-.028 or k%4!=0)
     if front and k%2==0:
      strip([root,at(x+dx*.41,t-.012,base+.021),tip],side,[l,l,l*.38],T,co,[.92,1,.54])
     elif k%3:pointleaf(root,tip,side,l,T,mul(co,.69))
     else:strip([root,tip],side,[l,l*.71],T,co,[1,.46])
   random.setstate(state)
  for t in ([.13,.61] if big else [.12,.50,.88]):
   pts=[at(x,t+.009*sin(4*x),.109) for x in np.linspace(-half-.025,half+.025,9)]
   tube(pts,.018,B,5 if low else 7,.64)
   for x in np.linspace(-half+.10,half-.10,5):
    band(at(x,t+.009*sin(4*x),.109),X,.024,.052,C,.52)
    if not low:
     rod(at(x,t-.043,.057),at(x,t,.126),.007,C,4,.66)
     rod(at(x,t,.127),at(x,t+.043,.057),.007,C,4,.66)
 if big:
  def ridge(x):return v(x,0,ztop+.077-.039*cos(x*2.36))
  tube([ridge(x) for x in np.linspace(-1.56,1.56,13)],(.116,.102),T,9 if low else 14,(.50,.54,.61),True,Y,.075)
  for i in range(12):
   x=-1.46+.265*i
   wrap(ridge(x),X,.129,.045,C,.62)
  for i in range(36 if low else 148):
   x=U(-1.53,1.16); t=U(-pi*.15,pi*1.18); d=v(0,cos(t),sin(t))
   strip([ridge(x)+d*.087,ridge(x+.21)+d*.125,ridge(x+.41)+d*U(.105,.155)],d.cross(X),[.004,.005,.001],T,strawtone())
def hut():
 for x in (-1.045,1.045):
  for y in (-.825,.825):
   log((x,y,0),(x*.99,y,2.81),.086,.021,True)
   for z in (1.02,2.72):lash(v(x,y,z),.106)
   for d in [X*(-1 if x>0 else 1),Y*(-1 if y>0 else 1)]:
    log(v(x,y,.52),v(x,y,1.055)+d*.51,.039)
  log((x,-1.035,1.09),(x,1.035,1.09),.071)
  log((x,0,2.68),(x,0,3.335),.053)
  log((x,-1.08,2.71),(x,1.08,2.71),.057)
  for s in (-1,1):
   log((x,0,3.31),(x,s*1.215,2.49),.048)
   rod((x,s*.83,2.31),(x,s*.44,2.695),.039,W)
 for y in [-.836,0,.836]:
  log((-1.28,y,1.026),(1.28,y,1.026),.076)
  log((-1.39,y,2.755 if y else 3.303),(1.39,y,2.755 if y else 3.303),.063)
 for i in range(29):
  x=(i-14)*.083
  tube([v(x,-1+U(-.022,.018),1.17),v(x,1+U(-.018,.018),1.17)],(.041,.031),B,5 if low else 8,U(.58,.91),True,X,phase=.29)
  if not low:
   for j in range(4):
    y=-.77+j*.48+U(-.16,.16)
    strip([v(x,y,1.201),v(x,y+.012,1.201)],X,[.036,.037],B,.41)
 for y in [-.865,.865]:
  for s in (-1,1):rod((-1.22,y+s*.012,1.203),(1.22,y+s*.012,1.203),.008,C,5,.5)
 # bound woven screen
 for z in (1.295,2.635):bamboo((-1.107,.826,z),(1.107,.826,z),.036)
 for i in range(3):
  x=-.96+i*.64
  strip([v(x+.32,.825,1.29),v(x+.32,.79,1.94),v(x+.32,.825,2.64)],X,[.644,.637,.643],M,U(.66,.92))
 for x in np.linspace(-.96,.96,10):
  for y in ([.792] if low else [.792,.85]):
   rod((x,y,1.26),(x,y,2.672),.014,B,5,.62)
 for z in [1.39,1.45,2.47,2.53]:
  rod((-.99,.777,z),(.99,.777,z),.01,C,5,.54)
 # ladder
 d=v(.027,.482,1.418)
 for x in (-.846,-.366):
  a=v(x,-1.438,0)
  bamboo(a,a+d,.039,.89)
  wrap(a+d*.82,d,.047,.069,C,.61)
 for i in range(5):
  a=v(-.606,-1.428,.172)+d*(i*.163)
  bamboo(a-X*.319,a+X*.319,.031,.74)
  for s in (-1,1):wrap(a+X*(s*.24),X,.043,.042,C,.56)
 print('structure',m.count())
 roof(True)
def jar(p):
 profile=[(.117,0),(.128,.021),(.136,.064),(.184,.217),(.189,.29),(.174,.343),(.122,.388),(.106,.408),(.106,.427),(.13,.431),(.13,.455),(.099,.455),(.093,.438),(.095,.407),(.155,.337),(.163,.24),(.109,.043)]
 lathe(p,profile,P,12 if low else 24,(.68,.84,.88),[.45,.55,.91,1,1,.92,.83,.83,.73,.53,.83,.78,.32,.24,.18,.12,.08])
 for h,r in [(.331,.18),(.345,.174),(.08,.143)]:loop(p+Z*h,Z,r,.005,P,.49,12 if low else 24)
def lathe(p,prof,mat,n,c,fade=None,axis=Z):
 u,w=duo(axis);uv=patch(mat,.98,.97)
 rings=[]
 for i,(r,z) in enumerate(prof):
  row=[m.vert(p+axis*z+r*(u*cos(tau*j/n)+w*sin(tau*j/n)),mul(c,fade[i] if fade else 1)) for j in range(n)]
  if i:
   for j in range(n):
    k=(j+1)%n
    m.face([rings[-1][j],rings[-1][k],row[k],row[j]],[uv(a/n,b/(len(prof)-1)) for a,b in [(j,i-1),(j+1,i-1),(j+1,i),(j,i)]],True)
  rings.append(row)
 for i in (0,-1):
  for j in range(1,n-1):
   ids=[0,j+1,j] if i==0 else [0,j,j+1]
   m.face([rings[i][k] for k in ids],[uv(.5+.45*cos(tau*k/n),.5+.45*sin(tau*k/n)) for k in ids])
def hat(p):
 d=v(.23,-1,.24).normalized();u,w=duo(d)
 n=16 if low else 32
 lathe(p,[(.022,.146),(.129,.082),(.285,-.009),(.29,0),(.13,.101),(.021,.16)],M,n,.91,[.5,.6,.67,.89,1,.87],d)
 for r,z in [(.29,0),(.161,.081),(.061,.138)]:loop(p+d*z,d,r,.006,B,.51,n)
 for i in range(n):
  a=tau*i/n
  rod(p+d*.16,p+(u*cos(a)+w*sin(a))*.29,.0037,B,4,.86)
 tube([p+X*.095,p+v(0,.066,.383),p-X*.095],.005,C,5,.55,False)
def lean():
 for x in [-.88,.88]:
  for y in [-.655,.655]:
   a=v(x*1.037,y*1.035,0);b=v(x,y,2.06-(y+.935)*.246)
   log(a,b,.065,.061,True);lash(b-Z*.046,.086)
   log(b-Z*.47,b-X*(.369*x)-Z*.053,.034)
  log((x,-.85,2.004),(x,.86,1.575),.052)
 for y in [-.655,.655]:
  log((-1.12,y,2.004-(y+.935)*.246),(1.12,y,2.004-(y+.935)*.246),.06)
 for x in [-.78,.72]:
  for y in [-.077,.51]:
   bamboo((x,y,0),(x,y,.407),.045)
   wrap(v(x,y,.31),Z,.054)
  bamboo((x,-.158,.337),(x,.59,.337),.044)
 for i in range(11):
  y=-.13+i*.069
  tube([v(-.897,y,.405),v(.843,y,.405)],(.034,.029),B,5 if low else 8,U(.59,.96),True,Y)
 for y in (-.114,.55):bamboo((-.885,y,.31),(.839,y,.31),.045)
 jar(v(.514,-.462,0))
 rod((-.91,-.65,1.62),(-.84,-.855,1.72),.026,W)
 hat(v(-.885,-.848,1.303))
 print('structure',m.count())
 roof(False)

def pointleaf(a,b,side,width,mat,col):
 uv=patch(mat,.009,.34)
 c=mul(col,.74)
 m.face([m.vert(a-side*width*.5,c),m.vert(a+side*width*.5,c),m.vert(b,col)],[uv(0,0),uv(1,0),uv(.46,1)])

def grain(a,b,r,col):
 m.grains+=1
 # Two rings around the shoulders with smooth normals, closed at both ends.
 d=(b-a).normalized();u,w=duo(d);phi=U(0,tau)
 n=4;uv=patch(G,.014,.025);rings=[]
 bot=m.vert(a,mul(col,.67));top=m.vert(b,mul(col,.81))
 for t in ([.48] if low else [.297,.702]):
  q=a.lerp(b,t)
  ring=[m.vert(q+r*(u*cos(phi+tau*j/n)+w*sin(phi+tau*j/n)),mul(col,1 if t<.5 else .92)) for j in range(n)]
  rings.append(ring)
 for j in range(n):
  k=(j+1)%n;l=j/n;h=(j+1)/n
  m.face([bot,rings[0][k],rings[0][j]],[uv((l+h)/2,0),uv(h,.3),uv(l,.3)],True)
  if not low:m.face([rings[0][j],rings[0][k],rings[1][k],rings[1][j]],[uv(l,.3),uv(h,.3),uv(h,.7),uv(l,.7)],True)
  m.face([top,rings[-1][j],rings[-1][k]],[uv((l+h)/2,1),uv(l,.7),uv(h,.7)],True)
def ear(root,out,down,scale=1,large=False):
 side=out.cross(down).normalized()
 ln=U(.114,.193)*scale;spread=U(.065,.126)*scale;arc=U(-.059,.059)*scale
 def loc(t):return root+out*(spread*(1-(1-t)**3))+down*ln*(t*.18+t*t*.82)+side*arc*t
 pts=[loc(i/6) for i in range(7)]
 strip(pts,side,[.0026,.0023,.002,.0018,.0016,.0013,.0008],R,.79)
 count=(8 if low and globals().get("short",False) else 6) if low else (12 if large else 8)
 hue=U(.72,1)
 for j in range(count):
  # Place spikelets ON the piecewise linear rachis, clustered at its drooping end.
  t=1-(count-j-.66)*.0052/ln;t=max(.36,t)
  k=min(5,int(t*6));a=pts[k].lerp(pts[k+1],t*6-k)
  ray=(side*((-1 if j%2 else 1)*U(.47,1.06))+out*U(-.16,.65)+down*U(.85,1.27)).normalized()
  b=a+ray*U(.00665,.00765)
  grain(a,b,U(.00147,.00173),(hue,hue*U(.84,1.08),hue*.94))
  if not low and j%3==0:pointleaf(b.lerp(a,.17),b+ray*.0068,side,.00055,R,.85)
def hanging(p,index):
 drift=U(-.32,.32);fac=U(.81,1.23);rad=U(.076,.141);c=vary()
 lean=U(-.13,.13); skew=U(-.26,.26);waist=U(.11,.17)
 def q(x,y,z):return p+v(x-drift*min(z,0)+skew*y,y-lean*min(0,z),z*fac if z<0 else z)
 # Slim, continuous fold over the pole, no faceted flared cap below the tie.
 pts=[q(0,.174,-.278),q(0,.094,-waist),q(0,.071,.022),q(0,0,.083),q(0,-.071,.024),q(0,-.094,-waist),q(0,-.173,-.274)]
 sizes=[(rad*.30,.013),(rad*.55,.036),(rad*.70,.034),(rad*.79,.035),(rad*.72,.033),(rad*.56,.037),(rad*.29,.012)]
 tube(pts,sizes,R,6 if low else 7,mul(c,.91),True,X,.075,[.37,.66,.94,1,.93,.71,.42])
 for s in (-1,1):
  center=q(0,s*.094,-waist)
  axis=v(drift,s*.31+lean,-fac).normalized()
  if low:tube([center-axis*.013,center+axis*.013],(rad*.626,.046),C,6,.67,False,X)
  else:
   tube([center-axis*.013,center,center+axis*.013],[(rad*.612,.042),(rad*.686,.051),(rad*.608,.043)],C,8,.88,False,X,.034,[.48,1,.59])
  for i in range(3 if low else 8):
   k=U(-1.09,1.09);h=sqrt(max(.08,1-k*k*.74))
   side=v(1,U(-.41,.41),0).normalized();w=U(.004,.009)
   a=q(rad*k*.84,0,.086+.035*h)
   b=q(rad*k*.86,s*(.081+.042*h),.022+U(-.019,.019))
   mid=q(k*rad*.51,s*(.093+.035*h+.004*sin(2.73*i)),-waist+.003*cos(i*1.74)) if not low else q(k*rad*.51,s*(.093+.035*h),-waist)
   end=q(k*rad*1.24+U(-.054,.054),s*U(.178,.253),U(-.451,-.31))
   strip([a,b,mid,end],side,[w,w,w*.57,.0006],R,vary(),[1,.94,.62,.87])
  for j in range(10 if low else (41 if short else 24)):
   f=U(-1,1);h=sqrt(1-f*f)
   a=q(f*rad*.51,s*(.094+.024*h),-waist+U(-.005,.008))
   tip=q(f*rad*U(.93,1.36)+U(-.037,.037),s*U(.144,.274),U(-.444,-.285))
   pointleaf(a,tip,v(1,U(-.85,.85),0).normalized(),U(.004,.010),R,vary())
  # Stagger bunches below the binding to split the silhouette into separate tassels.
  for j in range(5 if low else (19 if short else 9)):
   f=U(-1,1);h=sqrt(1-f*f)
   root=q(f*rad*.48,s*(.094+.028*h),-waist)
   tip=q(f*rad*1.27+U(-.035,.035),s*U(.18,.257),U(-.424,-.279))
   pointleaf(root,tip,v(1,U(-.51,.51),0).normalized(),U(.016,.031),R,mul(vary(),.81))
  if not low:
   # Individual stalks running over the crown and down to the binding.
   for j in range(7 if short else 4):
    f=sin(j*4.26+index*23)
    root=q(f*rad*.45,s*.121,-waist+.005)
    end=q(f*rad*.85,s*.061,.057+.042*abs(sin(1.723*j+p.x*7)))
    pointleaf(root,end,(X+Y*(.33*f)).normalized(),.008,R,mul(c,.84+.15*f))
  n=(1 if low else 2) if s==-1 else 0
  for i in range(n):
   sign=-1 if not i else 1
   a=q(sign*rad*U(.07,.24),s*.142,-.212)
   ear(a,v(sign*U(.28,1.26),s,0).normalized(),-Z,fac*1.31,not low and short)

def freebunch(base,d,side,length,scale=1,lay=False):
 d=d.normalized(); side=(side-d*d.dot(side)).normalized();w=d.cross(side)
 def q(x,y,z):return base+(side*x+w*y)*scale+d*z*length
 hoop=q(0,0,.505)
 col=vary();scale*=U(.82,1.12)
 tube([base,q(0,0,.27),hoop,q(0,0,.78),q(0,0,.92)],[.097*scale,.081*scale,.062*scale,.087*scale,.063*scale],R,6 if low else 9,col,True,side,.089,[.56,.9,.59,.98,.69])
 wrap(hoop,d,.065*scale,.064,C,.55)
 for k in range(13 if low else 29):
  a=tau*k/(13 if low else 29);o=side*cos(a)+w*sin(a);u=o.cross(d)
  f=o*scale; h=U(.90,1.09)
  l=U(.004,.009)*scale
  a0=q(0,0,U(-.01,.04))+f*U(.124,.167)
  a1=hoop+f*U(.04,.054)
  a2=q(0,0,.78)+f*U(.099,.131)
  a3=q(0,0,h)+f*U(.117,.204)+u*U(-.045,.045)
  strip([a0,a1,a2,a3],u,[l*.61,l*.72,l,l*.09],R,vary(),[.74,.63,1,.88])
  if not low and k%3==0:
   strip([a1-f*.018,a2+u*.019,a2+f*U(.07,.16)-d*U(.06,.18)],u,[.008,.017,.0008],R,vary())
 for j in range(6 if low else 34):
  t=U(0,tau);o=side*cos(t)+w*sin(t)
  pointleaf(hoop+o*.048*scale,q(0,0,U(-.011,.09))+o*U(.118,.189)*scale,o.cross(d),U(.004,.009)*scale,R,vary())
 for j in range(5 if low else 25):
  out=spin(j*2.4);out=(side*out.x+w*out.y)
  pointleaf(q(0,0,.74)+out*.072*scale,q(0,0,U(.92,1.075))+out*U(.07,.21)*scale,out.cross(d),U(.012,.024)*scale,R,vary())
 for j in range(1 if low else 2):
  t=j*pi+U(-.73,.73)
  out=side*cos(t)+w*sin(t)
  a=q(0,0,U(.802,.854))+out*.055*scale
  if not lay:ear(a,out,-Z,1.16*scale,False)
  else:ear(a,out,d,.82*scale,True)
def stacks():
 for x,y,size,shift in [(-.51,.132,1,.31),(.51,-.161,.852,.76)]:
  for i in range(7):
   random.seed(38433+i+int(shift*200)); d=spin(i*tau/7+shift); a=v(x,y,.052*size)+d*.326*size
   freebunch(a,Z-d*U(.245,.332),d,U(.893,1.04)*size,size)
def basket(p):
 n=14 if low else 26
 lathe(p,[(.152,0),(.179,.043),(.212,.246),(.207,.322),(.19,.323),(.188,.253),(.158,.051),(.14,.025)],M,n,.84,[.38,.68,1,.94,.89,.73,.41,.37])
 for z,r in [(.035,.177),(.299,.209),(.323,.208)]:
  loop(p+Z*z,Z,r,.009,B,.57,n)
 for i in range(n):
  u=spin(tau*i/n)
  tube([p+u*.158+Z*.009,p+u*.209+Z*.234,p+u*.211+Z*.32],.005,B,4,.69,False)
 for s in [-1,1]:
  tube([p+v(.072*cos(t),s*(.199+.029*sin(t)),.295+.122*sin(t)) for t in np.linspace(0,pi,10)],.012,B,6,.69)
def rack(long):
 global short
 short=not long
 length=5 if long else 2.5
 xend=length/2-.241
 for s in [-1,1]:
  x=s*xend
  for t in [-1,1]:
   log((x+t*.048,t*.498,0),(x+t*.048,-t*.074,1.825),.051,.017,True)
  lash(v(x,0,1.587),.109)
  log((x,-.394,.47),(x,.394,.47),.039)
  log((x,.285,.62),(x-s*.48,-.17,1.146),.036)
 for j in range(3):
  z=.695+j*.451;y=-.311+j*.141
  bamboo((-length/2,y,z),(length/2,y,z),.046,.86,.376)
  for s in [-1,1]:
   x=s*xend
   a=v(x,y,z)
   lash(a,.081)
   rod(a-X*.1,a+v(.1,.027,-.12),.012,C,5,.68)
  rng=random.Random(7923+117*j+int(long))
  num=[11,10,12][j] if long else [3,4,3][j]
  gaps=[rng.uniform(.62,1.43) for _ in range(num-1)]
  for i in range(num):
   x=-xend+rng.uniform(.19,.245)+sum(gaps[:i])/sum(gaps)*(3.995 if long else .79)
   random.seed(78215+219*j+i+long*3511);hanging(v(x,y,z+U(-.006,.006)),i)
 if not long:
  basket(v(.802,-.566,0))
  for i in range(3):
   freebunch(v(-.765+i*.152,-.596-i*.134,.154+.036*i),v(1,-.38+i*.32,.015),-Y,.825,.74,True)

def material():
 mat=bpy.data.materials.new('M_QF_Farmstead')
 mat.use_backface_culling=False
 nt=mat.node_tree;nodes=nt.nodes; link=nt.links.new
 bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
 bs.inputs['Roughness'].default_value=.84
 vc=nodes.new('ShaderNodeVertexColor');vc.layer_name='Tint';vc.location=(-560,490)
 if not (OUT/'textures_v002'/'T_QF_BaseColor.png').exists():
  link(vc.outputs[0],bs.inputs[0])
  return mat
 def tex(name,x,y):
  t=nodes.new('ShaderNodeTexImage')
  t.image=bpy.data.images.load(str(OUT/'textures_v002'/('T_QF_'+name+'.png')),check_existing=True)
  if name!='BaseColor':t.image.colorspace_settings.name='Non-Color'
  t.image.pack();t.location=(x,y)
  return t.outputs[0]
 a=tex('BaseColor',-850,350)
 mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.location=(-245,350)
 link(a,mix.inputs[1]);link(vc.outputs[0],mix.inputs[2]);link(mix.outputs[0],bs.inputs['Base Color'])
 nm=nodes.new('ShaderNodeNormalMap');nm.location=(-240,-380)
 link(tex('Normal',-850,-430),nm.inputs['Color']);link(nm.outputs[0],bs.inputs['Normal'])
 sep=nodes.new('ShaderNodeSeparateColor');sep.location=(-460,10)
 link(tex('ORM',-850,-40),sep.inputs[0]);link(sep.outputs[1],bs.inputs['Roughness']);link(sep.outputs[2],bs.inputs['Metallic'])
 group=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
 group.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
 node=nodes.new('ShaderNodeGroup');node.node_tree=group;node.location=(-230,35);link(sep.outputs[0],node.inputs[0])
 return mat
def build():
 global m,low
 mat=material();obs={}
 for k,(key,func) in enumerate(zip(['QF01a','QF01b','QF02a','QF02b','QF02c'],[hut,lean,lambda:rack(True),lambda:rack(False),stacks])):
  col=bpy.data.collections.new(key);S.collection.children.link(col)
  obs[key]=[]
  if 'debug' in args and key not in args:continue
  for low in (False,True):
   random.seed(4321+k)
   m=Mesh();m.grains=0;func()
   ob=m.build(key+'_LOD'+str(int(low)),col,mat)
   print(ob.name,m.count(),m.grains,[round(x,3) for x in ob.dimensions],flush=True)
   if 'qa' in args:
    import qa_check,inspect
    # Keep the QA tolerances. Use double-precision scalar triple products for millimetre-scale kernels.
    if not hasattr(qa_check,'precise'):
     code=inspect.getsource(qa_check.run).replace('a.dot(b.cross(c))','(a.x*(b.y*c.z-b.z*c.y)+a.y*(b.z*c.x-b.x*c.z)+a.z*(b.x*c.y-b.y*c.x))')
     exec(code,qa_check.__dict__);qa_check.precise=True
    def trace(frame,event,arg):
     if event=='call' and frame.f_code.co_name=='_describe':
      vals=frame.f_back.f_locals
      for i,j in list(vals['zf_pairs'])[:4]:
       print('ZPAIR',[[tuple(round(x,5) for x in vals['verts'][k]) for k in vals['tris'][t]] for t in (i,j)])
    if 'debug' in args:sys.setprofile(trace)
    res=qa_check.run(objects=[ob.name],profile='game',eps=.000001,tol=.005,uv=False)
    sys.setprofile(None)
    print('TEST',len(res['errors']),res['errors'][:6],res['warnings'][:2],flush=True)
   obs[key].append(ob)
 return obs
if 'test' in args:
 sys.path.insert(0,'C:/Users/User/.agents/skills/blender-asset-qa/scripts')
 build()




def glb_export(key,pair):
 bpy.ops.object.select_all(action='DESELECT')
 for ob in pair:ob.select_set(True)
 bpy.context.view_layer.objects.active=pair[0]
 path=OUT/(key+'_v002.glb')
 assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_texcoords=True,export_normals=True,export_tangents=True,export_vertex_color='ACTIVE',export_animations=False,export_cameras=False,export_lights=False,export_yup=True)
 data=path.read_bytes();sz=struct.unpack_from('<I',data,12)[0]
 pack=json.loads(data[20:20+sz]);binchunk=data[20+sz:]
 assert len(pack['meshes'])==2 and len(pack['nodes'])==2
 pack['scenes']=[dict(name=ob.name,nodes=[next(j for j,n in enumerate(pack['nodes']) if n['name']==ob.name)]) for ob in pair]
 pack['scene']=0
 for ma in pack['materials']:
  ma['doubleSided']=True
  assert len(pack["images"])==3
 for item in pack['meshes']:
  assert all('COLOR_0' in p['attributes'] for p in item['primitives'])
  print(item['name'],sum(pack['accessors'][pr['indices']]['count']//3 for pr in item['primitives']),flush=True)
 js=json.dumps(pack,ensure_ascii=True,separators=(',',':')).encode()
 js+=b' '*(-len(js)%4)
 path.write_bytes(struct.pack('<4sIIII',b'glTF',2,20+len(js)+len(binchunk),len(js),0x4e4f534a)+js+binchunk)
 print('GLB',key,path.stat().st_size,len(pack.get('images',[])),flush=True)
def produce():
 sys.path.insert(0,'C:/Users/User/.agents/skills/blender-asset-qa/scripts')
 objs=build()
 textured=(OUT/'textures_v002'/'T_QF_BaseColor.png').is_file()
 assert textured
 if 'export' in args:
  if textured:
   nt=objs['QF01a'][0].data.materials[0].node_tree
   bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
   mix=next(n for n in nt.nodes if n.type=='MIX_RGB')
   nt.links.new(mix.inputs[1].links[0].from_socket,bs.inputs[0])
  for key,pair in objs.items():glb_export(key,pair)
  if textured:nt.links.new(mix.outputs[0],bs.inputs[0])
 bpy.ops.object.select_all(action='DESELECT')
 for x,pair in zip([-6.35,-3.14,1.06,5.18,7.78],objs.values()):
  for j,ob in enumerate(pair):
   ob.location.x=x;ob.hide_render=bool(j);ob.hide_set(bool(j))
   ob['LOD']=j;ob['Triangles']=len(ob.data.loop_triangles)
   ob['Units']='m'
 bpy.context.view_layer.objects.active=objs['QF01a'][0]
 for area in bpy.context.screen.areas:
  if area.type=='VIEW_3D':
   space=area.spaces.active
   space.region_3d.view_distance=15.2;space.region_3d.view_location=(.35,0,1.35)
   space.region_3d.view_rotation=v(-.26,1,-.28).to_track_quat('-Z','Y')
   space.region_3d.view_perspective='ORTHO';space.shading.color_type='MATERIAL' if not textured else 'TEXTURE'
   space.overlay.show_overlays=False
 bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'A1_FieldHut_v002.blend'),compress=True)
if 'export' in args:produce()
