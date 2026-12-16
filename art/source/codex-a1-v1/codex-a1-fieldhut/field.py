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
   ring.append(m.vert(q+f*(u*rx*cos(t)+w*ry*sin(t)),mul(c,(fade[i] if fade else 1)*(1+offset[j]*1.4))))
  if i:
   for j in range(n):
    k=(j+1)%n;x=j/n;y=(j+1)/n;l=ln[i-1]/ln[-1];h=ln[i]/ln[-1]
    m.face([rings[-1][j],rings[-1][k],ring[k],ring[j]],[uv(x,l),uv(y,l),uv(y,h),uv(x,h)],smooth)
  rings.append(ring)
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
  for t in [-.32,.31]:
   band(p+d*t*h,d,r*1.059,h*.29,mat,mul(c,1.27))
def bamboo(a,b,r=.04,c=.8,spacing=.34,n=None):
 a=V(a);b=V(b);d=(b-a).normalized()
 n=n or (5 if low else 8)
 rod(a,b,r,B,n,c)
 k=U(.07,.30)
 while k<(b-a).length-.025:
  p=a+d*k
  if not low or r>=.04:
   band(p,d,r*1.085,r*.47,B,mul(c,.46),n)
   if not low:band(p+d*r*.16,d,r*1.13,r*.17,B,mul(c,1.17),n)
  k+=spacing*U(.85,1.15)
def log(a,b,r,bend=.018,ground=False):
 a,b=V(a),V(b);d=(b-a).normalized()
 u,w=duo(d);k=4 if low else 7
 pts=[];rs=[];fade=[]
 for i in range(k):
  t=i/(k-1); jitter=(u*U(-1,1)+w*U(-1,1))*bend
  p=a.lerp(b,t)+(jitter if 0<i<k-1 else V())
  if ground and i==1:p=a.lerp(b,.08)+jitter*.35
  pts.append(p);rs.append(r*(1.23 if ground and i==0 else (1.05-.21*t)*U(.945,1.065)))
  fade.append(.36 if ground and i==0 else .72 if ground and i==1 else 1)
 tube(pts,rs,W,6 if low else 10,U(.68,.97),rough=.103,fade=fade)
 if not low:
  p=pick(pts[1:-1]);t=U(0,tau)
  q=p+(u*cos(t)+w*sin(t))*r*1.63+d*r*1.68
  tube([p,q],[r*.43,r*.28],W,6,.76,rough=.14)
def loop(p,d,r,th,mat=C,c=.72,n=16):
 u,w=duo(d)
 points=[p+r*(u*cos(i*tau/n)+w*sin(i*tau/n)) for i in range(n+1)]
 tube(points,th,mat,4 if low else 6,c,False,axis=d)
def lash(p,r=.09):
 wrap(p,Z,r,.091,C,.51)
 if not low:
  for s in (-1,1):
   rod(p+v(-r*.69,-r*.76,s*.064),p+v(r*.69,-r*.76,-s*.064),.010,C,5,.86)

def roof(big):
 half=1.49 if big else 1.175
 span=1.34 if big else 1.716
 fall=.87 if big else .422
 ztop=3.43 if big else 2.14
 ny=4 if big else 5; nx=16 if big else 14
 for s in ([-1,1] if big else [1]):
  a=v(0,0 if big else -.858,ztop)
  D=v(0,s*span,-fall);N=v(0,s*fall,span).normalized()
  def at(x,t,h=0):return a+X*x+D*t+N*(h-.039*cos(x*2.36)-.025*sin(t*pi))
  for x in np.linspace(-half+.1,half-.1,5):
   rod(at(x,-.01,-.125),at(x,.994,-.125),.044,W,c=.69)
  for t in [.05,.41,.76,.954]:
   bamboo(at(-half+.015,t,-.078),at(half-.015,t,-.078),.035,.59)
  for j in range(ny):
   for i in range(nx):
    x=(i+.5-nx/2)*(2*half/nx)
    w=half/nx
    start=j/ny-.04
    end=(j+1)/ny+(.095 if j<ny-1 else .01)+U(-.026,.023)
    core=U(.72,.98); dx=U(-.038,.038)
    th=U(.068,.092)
    q0=at(x,start+(.034 if not big and j==0 else 0),.008)
    q1=at(x+dx*.28,(start+end)*.5,.028)
    q2=at(x+dx*.64,end-.058,.019+.005*sin(i*2.44+j))
    tube([q0,q1,q2],[(w*1.08,th*(.53 if not big and j==0 else .85)),(w*1.35,th),(w*1.14,th*.69)],T,5 if low else 7,core,True,X,.06,[.32 if not big and j==0 else .51,.89,.53])
    strands=(4 if low else 13) if big else (11 if low else 34)
    if j==ny-1:strands+=8 if low else 20
    for k in range(strands):
     edge=j==ny-1 and k>=strands*.48
     offset=U(-1.14,1.14)
     xx=x+w*offset
     h=th*sqrt(max(.08,1-offset**2*.69))
     he=U(-.078,.074) if edge else h+U(-.02,.025)
     over=U(-.036,.043)
     wild=U(0,1)<.135
     if wild:over+=U(.015,.074)
     l=U(.006,.017) if not wild else U(.003,.007)
     b0=at(x+(xx-x)*.66,start+U(.004,.12),h*.46+.004+.008*sin(k*2.26))
     b1=at(xx+dx*.4+U(-.018,.018),start*.39+end*.61,he+.035)
     b2=at(xx+dx*.79+U(-.038,.038)*(2 if wild else 1),end+over,he+.004+U(-.065,.064)*(1.6 if wild else .38))
     side=(X+N*U(-.87,.87)).normalized()
     strip([b0,b1,b2],side,[l*.87,l,l*U(.05,.68)],T,vary(),[.56,1,.9])
    if j==ny-1 or (not big and j==0):
     state=random.getstate()
     for k in range(8 if low else (43 if big else 68)):
      t=U(-1,1);yy=U(-.058,.073)
      pp=at(x+dx*.4+w*t*.79,(start+end)*.5,.025+yy*.65)
      tip=at(x+dx+w*t*1.26+U(-.027,.027),end+U(-.018,.097),yy+U(-.055,.021))
      pointleaf(pp,tip,(X+N*U(-.97,.97)).normalized(),U(.007,.024),T,vary())
      if not big and j==0:
       pointleaf(pp,at(x+w*t*1.26+U(-.03,.03),start-U(.002,.07),yy+U(-.039,.03)),(X+N*U(-1,1)).normalized(),U(.008,.024),T,vary())
     if not big and j==0:
      for k in range(10 if low else 64):
       xx=x+w*U(-1.08,1.08)
       a0=at((x*.43+xx*.57) if low else xx,start+.102,U(.005,.023 if low else .062))
       a1=at(xx+U(-.018,.018),start-.008,U(.012,.089))
       a2=at(xx+U(-.047,.047),start-U(.022,.071),U(-.134,-.041))
       strip([a0,a1,a2],(X+Y*U(-.71,.71)).normalized(),[.012,U(.011,.027),.0012],T,vary(),[.64,.98,.83])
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
  tube([ridge(x) for x in np.linspace(-1.56,1.56,13)],(.116,.102),T,9 if low else 14,.83,True,Y,.075)
  for i in range(12):
   x=-1.46+.265*i
   wrap(ridge(x),X,.129,.05,C,.5)
  for i in range(36 if low else 148):
   x=U(-1.53,1.16); t=U(-pi*.15,pi*1.18); d=v(0,cos(t),sin(t))
   strip([ridge(x)+d*.087,ridge(x+.21)+d*.125,ridge(x+.41)+d*U(.105,.155)],d.cross(X),[.008,.013,.002],T,vary())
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
 uv=patch(mat,.026,.34)
 c=mul(col,.74)
 m.face([m.vert(a-side*width*.5,c),m.vert(a+side*width*.5,c),m.vert(b,col)],[uv(0,0),uv(1,0),uv(.46,1)])
def grain(a,b,r,col):
 d=(b-a).normalized();u,w=duo(d);q=a.lerp(b,.47)
 # tapered spindle
 phi=U(0,tau)
 ring=[m.vert(q+r*(u*cos(phi+tau*j/3)+w*sin(phi+tau*j/3)),mul(col,[.92,1.12,.85][j])) for j in range(3)]
 bot=m.vert(a,mul(col,.52));top=m.vert(b,mul(col,.86))
 uv=patch(G,.032,.072)
 for j in range(3):
  k=(j+1)%3
  m.face([bot,ring[k],ring[j]],[uv(.5,0),uv((j+1)/3,.48),uv(j/3,.48)],True)
  m.face([top,ring[j],ring[k]],[uv(.5,1),uv(j/3,.48),uv((j+1)/3,.48)],True)
def ear(root,out,down,scale=1,large=False):
 # stem curves down under the weight of paired spikelets
 side=out.cross(down).normalized()
 ln=U(.141,.201)*scale
 spread=U(.086,.148)*scale
 arc=U(-.055,.055)*scale
 def loc(t):return root+out*(spread*(1-(1-t)**3))+down*ln*(t*.45+t*t*.55)+side*arc*t
 points=[loc(i/5) for i in range(6)]
 strip(points,side,[.004,.0035,.0033,.0029,.0026,.0017],R,.75)
 count=(6 if low else (12 if large else 11))
 hue=U(.74,1)
 for j in range(count):
  t=.21+.78*(j+U(-.16,.16))/count
  a=loc(t);sign=(-1 if j%2 else 1)
  ray=(side*(sign*U(.38,.91)*(1.26-.6*t))+out*U(-.27,.48)+down*U(.72,1.08)).normalized()
  b=a+ray*U(.020,.032)*scale
  grain(a,b,U(.0059,.0083)*scale,(hue,hue*U(.81,1.04),hue*.86))
  if not low and j%4==0:
   strip([b.lerp(a,.18),b+ray*.016],side,[.0016,.00021],R,.87)
def hanging(p,index):
 drift=U(-.054,.054);fac=U(.91,1.06);rad=U(.114,.135);c=vary()
 def q(x,y,z):return p+v(x-drift*z,y,z*fac)
 # one continuous folded sheaf astride the rail
 pts=[q(0,.134,-.263),q(0,.084,-.12),q(0,.075,.027),q(0,0,.078),q(0,-.076,.023),q(0,-.094,-.119),q(0,-.139,-.261)]
 sizes=[(rad*.83,.044),(.063,.046),(.085,.046),(.089,.042),(.087,.044),(.062,.047),(rad*.84,.041)]
 tube(pts,sizes,R,5 if low else 7,mul(c,.72),True,X,.105,[.45,.69,.89,1,.91,.67,.48])
 
 for s in (-1,1):
  center=q(0,s*.091,-.119)
  band(center,v(drift,s*.37,-1),(.063 if low else .084),.047,C,.49,6 if low else 8)
  if not low:
   band(center-Z*.009,v(drift,s*.37,-1),.087,.014,C,.88,8)
  for i in range(4 if low else 11):
   k=U(-1.18,1.18);wild=U(0,1)<.27
   d=sqrt(max(.04,1-k*k*.71))
   end=q(k*rad*1.22+U(-.039,.039),s*(.165+.075*d+U(-.027,.038)),U(-.436,-.319))
   if wild:end+=v(U(-.049,.049),s*U(.015,.095),U(-.057,.03))
   mid=q(k*.048,s*(.092+.026*d),-.119)
   a=q(.068*k,s*.001,.109+.015*d+.012*cos(i*3.33))
   b=q(k*.091,s*(.076+.052*d),.018+.014*sin(i*2.77))
   w=U(.004,.012) if wild else U(.009,.022)
   side=v(1,U(-.72,.72),0).normalized()
   strip([a,b,mid,end],side,[w*.85,w,w*.68,w*.18],R,vary(),[1,1,.63,.92])
  for j in range(8 if low else 30):
   f=U(-1,1);h=sqrt(1-f*f);b=U(.02,.105)
   a=q(f*.051,s*(.093+.028*h),-.125+U(-.013,.014))
   tip=q(f*rad*U(.88,1.35)+U(-.029,.029),s*(.165+b*h+U(-.037,.034)),U(-.44,-.274))
   pointleaf(a,tip,v(1,U(-.85,.85),0).normalized(),U(.009,.028),R,vary())
  for i in range((1 if low else 2) if s==-1 else (0 if low else 1)):
   x=(i-.5)*rad*1.11 if s==-1 and not low else 0
   a=q(x*.89,s*.151,U(-.251,-.224))
   ear(a,v(U(-.33,.33),s,0).normalized(),-Z,1.125)
def freebunch(base,d,side,length,scale=1,lay=False):
 d=d.normalized(); side=(side-d*d.dot(side)).normalized();w=d.cross(side)
 def q(x,y,z):return base+(side*x+w*y)*scale+d*z*length
 hoop=q(0,0,.505)
 col=vary()
 tube([base,q(0,0,.27),hoop,q(0,0,.78),q(0,0,.92)],[.097*scale,.081*scale,.062*scale,.087*scale,.089*scale],R,6 if low else 9,col,True,side,.089,[.56,.9,.59,.98,.69])
 wrap(hoop,d,.065*scale,.064,C,.55)
 for k in range(17 if low else 35):
  a=tau*k/(17 if low else 35);o=side*cos(a)+w*sin(a);u=o.cross(d)
  f=o*scale; h=U(.90,1.09)
  l=U(.006,.022)*scale
  a0=q(0,0,U(-.01,.04))+f*U(.124,.167)
  a1=hoop+f*U(.04,.054)
  a2=q(0,0,.78)+f*U(.099,.131)
  a3=q(0,0,h)+f*U(.117,.204)+u*U(-.045,.045)
  strip([a0,a1,a2,a3],u,[l*.61,l*.72,l,l*.09],R,vary(),[.74,.63,1,.88])
  if not low and k%3==0:
   strip([a1-f*.018,a2+u*.019,a2+f*U(.07,.16)-d*U(.06,.18)],u,[.008,.017,.0008],R,vary())
 for j in range(6 if low else 34):
  t=U(0,tau);o=side*cos(t)+w*sin(t)
  pointleaf(hoop+o*.048*scale,q(0,0,U(-.011,.09))+o*U(.118,.189)*scale,o.cross(d),U(.009,.024)*scale,R,vary())
 for j in range(1 if low else 3):
  t=j*tau/3+U(-.21,.21)
  out=side*cos(t)+w*sin(t)
  a=q(0,0,U(.859,.909))+out*.069*scale
  if not lay:ear(a,out,-Z,.93*scale,True)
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
  for i in range(12 if long else 3):
   x=-xend+.247+i*(.366 if long else .322)
   random.seed(7765+219*j+i); hanging(v(x+U(-.016,.016),y,z+U(-.009,.009)),i)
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
 if not (OUT/'textures'/'T_QF_BaseColor.png').exists():
  link(vc.outputs[0],bs.inputs[0])
  return mat
 def tex(name,x,y):
  t=nodes.new('ShaderNodeTexImage')
  t.image=bpy.data.images.load(str(OUT/'textures'/('T_QF_'+name+'.png')),check_existing=True)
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
  if 'debug' in args and k not in [1,2]:continue
  for low in (False,True):
   random.seed(4321+k)
   m=Mesh();func()
   ob=m.build(key+'_LOD'+str(int(low)),col,mat)
   print(ob.name,m.count(),[round(x,3) for x in ob.dimensions],flush=True)
   if 'qa' in args:
    import qa_check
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




PALETTE=[(.165,.115,.076),(.341,.278,.152),(.441,.292,.126),(.602,.384,.124),(.432,.291,.123),(.39,.243,.117),(.172,.081,.044),(.816,.521,.162)]
def woodland(obs):
 sys.path.insert(0,str(ROOT/'ref'))
 import ct_mats as ct
 mats=[]
 for i,label in enumerate(['Bark','Bamboo','Reed','Rice','Split cane','Hemp','Clay','Paddy']):
  col=PALETTE[i]
  if i<2:
   ma=ct.old_wood('M_QF_'+label,'Y',ct.BAMBOO_OLD if i else ((.054,.039,.025),(.164,.113,.073),(.352,.29,.22)),.52 if i else 1)
  else:ma=bpy.data.materials.new('M_QF_'+label)
  N,L,b=ct.nodes(ma)
  tc=N.new('ShaderNodeTexCoord')
  coord=tc.outputs['UV']
  if i<2:
   for node in list(N):
    if node.type=='TEX_COORD' and node!=tc:
     mult=N.new('ShaderNodeVectorMath');mult.operation='MULTIPLY';mult.inputs[1].default_value=(3.5 if i==0 else 2,5,1)
     L.new(coord,mult.inputs[0])
     for link in list(node.outputs['Object'].links):L.new(mult.outputs[0],link.to_socket)
   shade=b.inputs['Base Color'].links[0].from_socket
  else:
   h=ct.nz(N,L,1,5,.62,[(740,11,1),(1150,10,1),(190,100,1),(120,90,1),(155,225,1),(550,34,1)][i-2],coord)
   z=ct.nz(N,L,1,4,.71,(47,36,1),coord)
   if i==4 or i==5:
    sp=N.new('ShaderNodeSeparateXYZ');L.new(coord,sp.inputs[0])
    def wave(s,f):return ct.mth(N,L,'SINE',ct.mth(N,L,'MULTIPLY',s,f))
    xx=wave(sp.outputs[0],333);yy=wave(sp.outputs[1],493)
    val=ct.mth(N,L,'MULTIPLY',xx,yy) if i==4 else wave(ct.mth(N,L,'ADD',sp.outputs[1],ct.mth(N,L,'MULTIPLY',sp.outputs[0],.83)),789)
    h=ct.mth(N,L,'ADD',ct.mth(N,L,'MULTIPLY',val,.36),h)
   val=ct.mth(N,L,'ADD',ct.mth(N,L,'MULTIPLY',h,.8),ct.mth(N,L,'MULTIPLY',z,.2))
   shade=ct.ramp(N,L,val,[(.32,mul(col,.19 if i in [2,3] else .41)),(.51,col),(.68,mul(col,1.48))])
   L.new(ct.bump(N,L,h,.55,.004),b.inputs['Normal'])
   b.inputs['Roughness'].default_value=.82 if i!=6 else .56
  vc=N.new('ShaderNodeVertexColor');vc.layer_name='Tint'
  L.new(ct.mix(N,L,1,shade,vc.outputs['Color'],'MULTIPLY'),b.inputs['Base Color'])
  ma.diffuse_color=(*col,1);mats.append(ma)
 for pair in obs.values():
  for ob in pair:
   me=ob.data;me.materials.clear()
   for ma in mats:me.materials.append(ma)
   uv=me.uv_layers.active.data
   for f in me.polygons:
    a,b=uv[f.loop_start].uv
    f.material_index=int(a*4)+int(b*2)*4
def glb_export(key,pair):
 bpy.ops.object.select_all(action='DESELECT')
 for ob in pair:ob.select_set(True)
 bpy.context.view_layer.objects.active=pair[0]
 path=OUT/(key+'.glb')
 assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_texcoords=True,export_normals=True,export_tangents=True,export_vertex_color='ACTIVE',export_animations=False,export_cameras=False,export_lights=False,export_yup=True)
 data=path.read_bytes();sz=struct.unpack_from('<I',data,12)[0]
 pack=json.loads(data[20:20+sz]);binchunk=data[20+sz:]
 assert len(pack['meshes'])==2 and len(pack['nodes'])==2
 pack['scenes']=[dict(name=ob.name,nodes=[next(j for j,n in enumerate(pack['nodes']) if n['name']==ob.name)]) for ob in pair]
 pack['scene']=0
 for ma in pack['materials']:
  ma['doubleSided']=True
  if not pack.get('images'):
   i=['Bark','Bamboo','Reed','Rice','Split cane','Hemp','Clay','Paddy'].index(ma['name'].split('_')[-1])
   ma['pbrMetallicRoughness']={'baseColorFactor':[*PALETTE[i],1],'metallicFactor':0,'roughnessFactor':.56 if i==6 else .84}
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
 textured=(OUT/'textures'/'T_QF_BaseColor.png').is_file()
 if not textured:woodland(objs)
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
 bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'A1_FieldHut_v001.blend'),compress=True)
if 'export' in args:produce()






