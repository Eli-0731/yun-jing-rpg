import bpy,bmesh,os,sys,random,json,time
import numpy as np
from math import *
from mathutils import Vector as V,Matrix as M
sys.dont_write_bytecode=True
root=os.path.dirname(os.path.abspath(__file__));os.chdir(root)
sys.path[:0]=[root,'C:/Users/User/.agents/skills/blender-asset-qa/scripts']
import qa_check
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
out=root+'/out/'
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
def rot(a,ax='Z'):return M.Rotation(a,3,ax)
def angles(n):return [tau*i/n for i in range(n)]
def init():
 global vs,fs,uv,charts
 vs=[];fs=[];uv=[];charts=[]
def pt(p):vs.append(V(p));return len(vs)-1
def chart(a,b,m,w=1):
 charts.append((max(.002,a*w),max(.002,b*w),m));return len(charts)-1
def face(ii,c,coords):fs.append(ii);uv.extend([(c,x,y) for x,y in coords])
def spans(rings,closed):
 a=np.array(rings)
 if closed:a=np.concatenate([a,a[:1]])
 a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=-1).mean(axis=1))]
 return a[-1],a/a[-1]
def surface(r,m,loop=False,tube=True,w=1,caps=True,uniform=False):
 r=np.array(r);l,u=spans(r,loop);b,v=spans(r.transpose(1,0,2),tube)
 if uniform:u=np.linspace(0,1,len(u));v=np.linspace(0,1,len(v))
 c=chart(l,b,m,w)
 n,k=r.shape[:2];ids=[[pt(p) for p in row] for row in r]
 for i in range(len(u)-1):
  for j in range(len(v)-1):
   face([ids[a%n][d%k] for a,d in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]],c,[(u[i],v[j]),(u[i+1],v[j]),(u[i+1],v[j+1]),(u[i],v[j+1])])
 if tube and caps and not loop:
  for a in [0,-1]:
   ar=r[a]-r[a].mean(0);_,_,axes=np.linalg.svd(ar,full_matrices=False)
   xy=ar@axes[:2].T;dim=np.maximum(np.ptp(xy,axis=0),.0001)
   cm='end' if m in ['elm','top'] else ('cut' if m in ['cane','joint','reed'] else m)
   face(ids[a],chart(*dim,cm,w),list((xy-xy.min(0))/dim))
 return c
def sweep(p,r,m,n=16,loop=False,side=None,w=1):
 p=list(map(V,p));rings=[]
 for i,a in enumerate(p):
  d=(p[(i+1)%len(p) if loop else min(i+1,len(p)-1)]-p[i-1 if loop else max(0,i-1)]).normalized()
  if side is None:side=Z if abs(d.z)<.85 else X
  side=(side-d*side.dot(d)).normalized();up=d.cross(side)
  rad=r[i] if type(r) is list else r
  rx,ry=rad if type(rad)==tuple else (rad,rad)
  rings.append([a+side*(cos(t)*rx)+up*(sin(t)*ry) for t in angles(n)])
 surface(rings,m,loop,w=w)
def tor(c,r,s,m,n=24,k=8,ax=Z):
 a=Z.rotation_difference(ax.normalized())
 sweep([V(c)+a@V((r*cos(t),r*sin(t),0)) for t in angles(n)],s,m,k,True,ax)
def ball(c,r,m,n=16,k=7,mat=None,rough=0):
 if mat is None:mat=M.Identity(3)
 surface([[V(c)+mat@V((r[0]*cos(t)*cos(a),r[1]*sin(t)*cos(a),r[2]*sin(a)))*(1+rough*cos(a)**2*(sin(3*t+4*a)+.6*sin(7*t-3*a))) for t in angles(n)] for a in np.linspace(-1.45,1.45,k)],m)
def move(start,mat,loc,ground=False):
 vs[start:]=[mat@p+V(loc) for p in vs[start:]]
 if ground:
  f=min(p.z for p in vs[start:])
  for p in vs[start:]:p.z-=f
def lathe(profile,m,n=32,loop=False,irreg=0):
 surface([[(r*cos(a)*(1+irreg*sin(a*5+z*26)),r*sin(a)*(1+irreg*cos(a*4+z*22)),z) for a in angles(n)] for z,r in profile],m,loop)
def bamboo(l,r,kn,n=24):
 start=len(vs)
 # radial profile, with open lips and recessed diaphragms
 pr=[(-.001,r*.71),(0,r*.86),(.002,r*.98)]
 for d in kn:
  pr.extend([(d+q*r,h*r) for q,h in [(-1.6,.98),(-.56,1.03),(-.27,1.105),(-.08,1.05),(.01,1.14),(.16,1.12),(.26,1.03),(.86,.98)]])
 pr.extend([(l-r*.35,.975*r),(l-r*.08,.91*r),(l,.78*r),(l-r*.06,.67*r)])
 def ring(z,rad):return [V((rad*cos(a)*(1+.017*sin(3*a+z*13)),rad*sin(a)+r*.19*sin(z/l*pi),z+r*.036*sin(a*3+z))) for a in angles(n)]
 rr=[ring(z,rad) for z,rad in pr]
 # connect all rings as one shell with a dark inner wall
 rr.extend([ring(l-r*1.85,.64*r),ring(l-r*1.94,.57*r),ring(r*1.9,.57*r),ring(r*1.82,.66*r)])
 l1,u=spans(rr,True)
 surface(rr,('pole',[float(u[3+8*i+4]) for i in range(len(kn))],float(u[len(pr)-1]),l1/r),True,w=.46)
def wrap(a,b,r,num,m):
 d=V(b)-V(a)
 for i in range(num):
  tor(V(a)+d*((i+.5)/num),r,d.length/num*.535,m,16,4,d)
def horse():
 # carved in relief, in the plane of the ground
 a=len(vs);bamboo(1.105,.016,[.122,.307,.518,.726,.931],16)
 move(a,rot(pi/2+.024,'Y'),(-.43,0,.043))
 # outline from heel of neck, around the ears, forehead, muzzle and throat
 outline=[(-.365,-.034),(-.358,.03),(-.403,.044),(-.444,.058),(-.486,.07),(-.52,.073),(-.542,.076),(-.558,.102),(-.58,.117),(-.584,.092),(-.577,.072),(-.595,.077),(-.615,.09),(-.61,.061),(-.599,.047),(-.617,.022),(-.642,-.029),(-.674,-.069),(-.678,-.086),(-.663,-.105),(-.64,-.115),(-.618,-.108),(-.584,-.077),(-.55,-.055),(-.528,-.033),(-.488,-.023),(-.433,-.023)]
 # Rounded carving, two shallow arched flanks. The cap UVs share wood coordinates.
 poly=[V((x,y,0)) for x,y in outline]
 poly=[p.lerp(q,f) for p,q in zip(poly,poly[1:]+poly[:1]) for f in (.21,.79)]
 for i in range(len(poly)):
  if i not in [15,16,17,23,24]:poly[i]=(poly[i-1]+6*poly[i]+poly[(i+1)%len(poly)])/8
 # Refine the muzzle and the two ear tips without sharpening the corners.
 for i in [40,38,36,34]:
  a,b=poly[i],poly[i+1]
  poly.insert(i+1,((a+b)*9-poly[i-1]-poly[i+2])/16)
 rows=[]
 for dz,off in [(-.029,.012),(-.0275,.006),(-.023,.002),(-.015,0),(.014,0),(.022,.0018),(.027,.0058),(.029,.012)]:
  row=[]
  for i,p in enumerate(poly):
   t=(p-poly[i-1]).normalized()+(poly[(i+1)%len(poly)]-p).normalized()
   rad=off*(.49 if 13<=i<=27 else 1)
   q=p+Z.cross(t).normalized()*rad
   row.append(q+Z*(.043+dz+.00065*sin(97*q.x+36*q.y)+.00031*sin(222*q.y+i*.5)))
  rows.append(row)
 ids=[[pt(p) for p in row] for row in rows]
 L,S=spans([[p] for p in rows[3]],True)
 edge=chart(L,.08,'flank',1.35)
 for j in range(len(rows)-1):
  for i in range(len(poly)):
   k=(i+1)%len(poly)
   face([ids[j][i],ids[j][k],ids[j+1][k],ids[j+1][i]],edge,[(S[i],j/7),(S[i+1],j/7),(S[i+1],(j+1)/7),(S[i],(j+1)/7)])
 for j in (0,-1):
  face(ids[j],chart(.33,.24,'carving',1.8),[((p.x+.68)/.33,(p.y+.12)/.24) for p in rows[j]])
 # Tufts of hemp with splayed, uneven ends
 for i in range(17):
  f=i/16;x=-.542+.128*f;y=.071-.024*f**1.5
  r=.0046+random.random()*.0012;length=.029+random.uniform(-.005,.009)
  p=V((x,y-.009,.043+.004*sin(i*2.5)))
  d=V((.27+.29*f+random.uniform(-.2,.2),1,random.uniform(-.32,.32))).normalized()
  sweep([p,p+d*.014,p+d*(length*.83)+Z*.006,p+d*length+Z*(.006+.004*sin(i))+X*.004],
        [r*.81,r,r*.94,r*.65],'hemp',6,w=1.25)
  if i%2==0:
   sweep([p+Z*.006,p+d*.019+Z*.008,p+d*(length+.004)+Z*.014-X*.003],[.0034,.0034,.0019],'hemp',5)
 for sign in [1,-1]:
  z=.043+sign*.029
  for x,y,r in [(-.58,.011,.009),(-.654,-.075,.0055)]:
   ball((x,y,z),(r,r*.89,.0026),'ink',16,4)
  tor((-.58,.011,z),.0105,.0016,'gilt',18,5)
  sweep([(-.657,-.094,z-sign*.0018),(-.646,-.091,z),(-.634,-.084,z)],.00127,'ink',8)
 # fitted cloth bridle
 for p,q in [((-.545,.065),(-.526,-.035)),((-.652,-.044),(-.603,-.090))]:
  p,q=V((*p,.043)),V((*q,.043));d=(q-p).normalized()
  ring=[p-d*.004,p-d*.003+Z*.023,p+d*.004+Z*.031,q-d*.004+Z*.031,q+d*.002+Z*.023,q+d*.004,q+d*.003-Z*.023,q-d*.005-Z*.031,p+d*.005-Z*.031,p-d*.003-Z*.023]
  sweep(ring,(.006,.0024),'red',10,True,Z.cross(d))
 sweep([(-.539,.023,.076),(-.568,-.016,.076),(-.606,-.048,.076),(-.624,-.069,.076)],(.004,.002),'red',10,side=Y)
 tor((-.538,.018,.078),.012,.0024,'gilt')
 for i in range(7):
  x=-.401+i*.006
  sweep([(x+.004*sin(t),.002+(.0375-.001*i)*copysign(abs(cos(t))**.53,cos(t)),.043+.031*copysign(abs(sin(t))**.53,sin(t))) for t in angles(16)],.0034,'twine' if i not in (1,5) else 'red',5,True,X)
 wrap((-.353,0,.041),(-.318,0,.040),.0168,7,'twine')
 p=[(-.533,.018,.079),(-.503,-.034,.072),(-.464,-.064,.029),(-.386,-.081,.006),(-.298,-.085,.004),(-.237,-.061,.004),(-.217,-.037,.006),(-.24,-.018,.028),(-.29,-.02,.044),(-.34,-.016,.05)]
 for _ in range(2):p=[V(p[0])]+[V(a).lerp(V(b),f) for a,b in zip(p,p[1:]) for f in (.25,.75)]+[V(p[-1])]
 sweep(p,.0037,'red',6)
 move(0,rot(.31),[0,0,0],True)

def spinning():
 lathe([(-.04,.005),(-.037,.009),(-.032,.011),(-.011,.032),(-.004,.036),(.001,.037),(.003,.0355),(.005,.037),(.013,.039),(.018,.0387),(.019,.037),(.021,.039),(.027,.038),(.032,.035),(.035,.031),(.036,.026),(.034,.023),(.036,.021),(.038,.012),(.04,.006)],'top',40,False,.013)
 lathe([(-.052,.0012),(-.051,.0022),(-.041,.0037),(-.04,.0055),(-.038,.0056)],'iron',24)
 for z,r,m in [(.003,.0358,'ink'),(.019,.0372,'red'),(.035,.023,'red'),(.0375,.014,'gilt')]:tor((0,0,z),r,.00125,m,36,6)
 move(0,rot(.44)@rot(1.01,'Y'),(.037,-.042,0),True)
 a=len(vs);bamboo(.218,.009,[.051,.168])
 wrap((0,0,.188),(0,0,.2178),.00945,8,'twine')
 move(a,rot(.19)@rot(pi/2,'Y'),(-.2,.024,0),True)
 a=len(vs)
 points=[(.003,.062,.015),(.046,.066,.014),(.105,.072,.005),(.16,.05,.004),(.194,.008,.005),(.188,-.047,.004),(.146,-.097,.005),(.07,-.126,.004),(-.006,-.13,.005),(-.062,-.111,.005),(-.106,-.088,.005),(-.157,-.085,.004)]
 def cat(p,i,t):
  a,b,c,d=[V(p[min(len(p)-1,max(0,i+k))]) for k in (-1,0,1,2)]
  return b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*b-a-3*c+d)))
 p=[cat(points,i,j/5) for i in range(len(points)-1) for j in range(5)]+[V(points[-1])]
 rr=[]
 for i,c in enumerate(p):
  d=(p[min(i+1,len(p)-1)]-p[max(i-1,0)]).normalized();side=Z.cross(d).normalized();th=.33*sin(.47*i)+2.9*exp(-((i-20)/4)**2)
  rr.append([c+side*(u*cos(th)-v*sin(th))+Z*(v*cos(th)+u*sin(th)+.0012*sin(i*.92+u*240)+.004*exp(-((i-20)/4)**2)) for u,v in [(-.007,0),(-.005,.0013),(.001,.0018),(.006,.001),(.007,0),(.005,-.001),(-.002,-.0011),(-.006,-.001)]])
 surface(rr,'sash')
 for i in range(8):
  q=V(points[-1])+X*.00085+Y*((i-3.5)*.0015)
  sweep([q,q+V((-.008,.002*sin(i),0)),q+V((-.013-.009*random.random(),.005*cos(i),-.002))],.00057,'red',6)
 move(a,M.Identity(3),(0,0,0),True)
def hoop():
 # low lean, ring at y=-.20 rests on iron shaft
 sweep([(.245*cos(t)*(1+.006*sin(5*t)),.245*sin(t),.006+.057*(1+sin(t))+.00055*cos(4*t)) for t in angles(112)],.0057,'rust_ring',18,True,Z,w=.49)
 p=[(-.347,-.213,.005),(-.16,-.205,.005),(.024,-.197,.005),(.233,-.188,.005),(.293,-.186,.005)]
 p+=[(.293+.025*sin(t),-.161-.025*cos(t),.005+.013*sin(t/2)) for t in np.linspace(.12,pi,18)]
 p+=[(.263,-.136,.02),(.25,-.137,.025)]
 sweep(p,.005,'rust_hook',18)
 sweep([(-.363,-.214,.009),(-.36,-.214,.009),(-.343,-.213,.009),(-.25,-.209,.009),(-.243,-.209,.009)], [.007,.009,.0085,.008,.006],'elm',20)
 for i in (0,1):
  x=-.355+.093*i
  wrap((x,-.213+.004*i,.009),(x+.012,-.2125+.004*i,.009),.0087,4,'twine')
 move(0,rot(.29),[0,0,0],True)
def cushion(pos,r,ang,m):
 start=len(vs);rows=[]
 for i in range(17):
  u=i/8-1;row=[]
  for j in range(24):
   t=tau*j/24;v=copysign(abs(cos(t))**.68,cos(t));h=sin(t);b=1-abs(u)**4
   x=r*(u*(1-.054*v*v)+.038*sin(4*v+ang)*u*u)
   y=r*(v*(.91+.12*b)+.042*sin(3*u+2*ang))
   pinch=exp(-((u+.15+.38*v)/.14)**2)*(.55+.45*v)
   y+=r*(.078*sin(4*u+ang)*v-.10*v*pinch+.06*u*v)
   x+=r*.07*sin(5*v+ang)*u**3
   z=r*(.045+.31*b**.67)*(h*(1-.19*pinch+.22*sin(3*u+ang))-.10*pinch)
   z+=r*(.048*sin(u*6+ang+3*v)+.052*sin(6*v+u*2)+.052*sin(16*u+5*v+ang)*v**4+.045*cos(14*v+3*u)*u**4)*(.69+.35*h)
   if h<0:z=max(z,-.245*r+.008*r*cos(8*u+4*v))
   row.append(V((x,y,z)))
  rows.append(row)
 for _ in range(2):
  rows=[[p*.62+(rows[i-1][j]+rows[i+1][j])*.19 if 0<i<16 else p for j,p in enumerate(row)] for i,row in enumerate(rows)]
 surface(rows,m,uniform=True)
 for j in [0,12]:sweep([row[j] for row in rows],.00044,'sewn',6)
 if m=='indigo':
  p=rows[6][12]
  for i in range(3):
   a=rows[5+i][12]
   sweep([a+Z*.0004,a-Y*.001-Z*.001,a-Y*.002-Z*(.002+random.random()*.002)],.00023,'sewn',4)
 move(start,rot(ang),pos,True)
 if m=='indigo':
  base=vs[start+6*24+12]
  placed=[]
  for i in range(44):
   rad=random.uniform(.00039,.00091)
   for trial in range(1000):
    t=random.uniform(-1,1);d=.002+.017*random.random()**2
    c=V((base.x+.36*d+t*(.005+d*.50),base.y-d,rad*.72))
    gaps=[(c-p).length-rad-r for p,r in placed]
    if not gaps or .00004<min(gaps)<.00125:break
   else:continue
   placed.append((c,rad))
   rr=[[c+V((cos(q)*rad*size,sin(q)*rad*size*.85,height*rad)) for q in angles(4)] for height,size in [(-.72,.78),(.52,.65)]]
   surface(rr,'sand')
def shuttle():
 for i,(x,y,r,a,m) in enumerate([(.042,-.052,.036,.26,'indigo'),(.103,.021,.033,-.38,'madder'),(.017,.045,.034,-.22,'sage')]):cushion((x,y,0),r,a,m)
 a=len(vs)
 for k in range(2):
  b=len(vs)
  lathe([(0,.005),(0,.016),(.0007,.017),(.0022,.0169),(.0027,.016),(.0027,.005)],'coin',32,True)
  tor((0,0,.0026),.0148,.00065,'gilt',32,6)
  move(b,rot(.014*k,'X'),(0,0,k*.00318))
 lathe([(.004,.009),(.008,.009),(.021,.005),(.026,.006)],'red',20)
 wrap((0,0,.008),(0,0,.019),.0072,5,'twine')
 # Curved split vanes, slightly cupped about the tapered shaft.
 right=V((.891,-.454,0));back=V((.454,.891,0))
 for k,(side,depth,L,bend,twist) in enumerate([(-.049,.002,.088,-.008,-.17),(-.024,.014,.118,.003,.32),(.014,.026,.128,.014,-.36),(.049,.008,.099,.012,-.16),(.035,-.021,.072,.014,-.24),(-.004,-.026,.079,-.013,.24)]):
  rr=[];stem=[]
  def axis(u):
   return Z*(.018+L*(u-.12*u*u))+right*(side*u+bend*u*u+.004*sin(4*u+k)*u)+back*(depth*u+.009*u*u*sin(k*2))
  for i in range(21):
   u=i/20;mid=axis(u);stem.append(mid)
   t=(axis(u+.001)-axis(u-.001)).normalized()
   w=back.cross(t).normalized();n=t.cross(w)
   theta=twist+.35*sin(u*3.9+k*1.81)
   wide=[.014,.015,.0165,.0158,.013,.0135][k]*(.64+.36*sin(pi*u))
   rr.append([mid+(w*cos(theta)+n*sin(theta))*wide*j+(n*cos(theta)-w*sin(theta))*(.0034*abs(j)+.0009*sin(12*u+k)*j) for j in [-1,0,1]])
  surface(rr,'plume'+str(k),False,False,.14,uniform=True)
  sweep(stem[:19:2],[.00071*(1-i/11)**1.35+.000055 for i in range(10)],'quill',5)
 move(a,rot(-.13,'Y')@rot(.06,'X'),(-.066,-.022,0),True)
def basket(big):
 # oval stave lattice with alternate inside / outside weft
 A,B,H,base,N,R=(.442,.246,.237,.122,36,12) if big else (.065,.058,.048,.003,18,6)
 S=1 if big else .21
 def pos(t,f,dr=0):
  fac=.788+.212*sin(f*1.44) if big else .69+.31*f**.72
  return V(((A*fac+dr)*cos(t),(B*fac+dr)*sin(t),base+H*f+S*(.026*cos(t)**4*f+.018*max(0,-cos(t))**4*f+.002*sin(5*t+f*4))))
 for i,t in enumerate(angles(N)):
  rows=[]
  for f in [0,.28,.58,.84,1] if big else [0,1]:
   rows.append([pos(t+q*pi/N*.69,f,z*.0025*S) for q,z in [(-1,-1),(1,-1),(1,1),(-1,1)]])
  surface(rows,'warp',w=.72)
 for j in range(R):
  rows=[]
  for i,t in enumerate(angles(N*2)):
   r=.0058*S*cos(i*pi/2+j*pi)
   rows.append([pos(t,(j+.5+.47*q)/R,r+z*.00165*S) for q,z in [(-1,-1),(1,-1),(1,1),(-1,1)]])
  surface(rows,('weft',j),True,w=.68)
 for f,r,m in [(0,.010,'cane'),(.966,.006,'warp'),(1,.012,'cane')]:
  sweep([pos(t,f) for t in angles(56 if big else 32)],r*S,m,(6 if f==.966 else 10) if big else 6,True,Z,w=.75)
 for i,t in enumerate(angles(16 if big else 8)):
  sweep([pos(t,1)+V((cos(t)*cos(q)*.013,sin(t)*cos(q)*.013,.016*sin(q)-.003))*S for q in angles(10)],(.0026*S,.004*S),'twine',4,True,V((-sin(t),cos(t),0)),w=.6)
 surface([[pos(t,0)+Z*(dz*S) for t in angles(48 if big else 28)] for dz in [-.006,.007]],'mat')
 return pos
def dragonfly():
 a=len(vs);basket(False)
 # Five supporting cobbles and a centre, seven on the rim and a flat cap
 def pebble(x,y,z,a,b,h,t,tilt,idx,rings):
  basis=rot(t)@rot(tilt,'X')@rot(.095*sin(idx*5),'Y')
  phases={3:[-1.04,0,1.04],4:[-1.18,-.42,.42,1.18],6:[-1.35,-.88,-.32,.28,.82,1.36]}[rings]
  rows=[]
  for phi in phases:
   row=[]
   for q in angles(16):
    rad=cos(phi)**.91*(1+.046*cos(3*q+idx*1.7)+.022*sin(2*q-idx)+.017*sin(5*q+idx))
    row.append(V((x,y,z))+basis@V((a*rad*cos(q),b*rad*sin(q)*(1+.09*cos(q)),h*(sin(phi)+.042*rad*sin(2*q+.8*idx)))))
   rows.append(row)
  surface(rows,('pebble',idx),w=1.12)
 for i in range(5):
  t=tau*i/5+.25
  pebble(.030*cos(t),.027*sin(t),.013,.017,.012,.0098,t+1.55,.09,i,3)
 pebble(0,0,.013,.019,.016,.0103,.1,.04,5,3)
 for i in range(7):
  t=tau*i/7+.55
  pebble((.032+.0018*sin(7.3*i))*cos(t),(.029+.002*cos(4*i))*sin(t),.0282+.0016*sin(i*2),[15,13,14,16,13,14,15][i]*.001,
         [.012,.010,.011,.013,.009,.011,.012][i],[.007,.008,.007,.008,.0068,.007,.008][i],
         t+1.39+.27*sin(i*3.6),.19+.25*cos(i*3),i+6,4)
 pebble(-.002,.001,.030,.021,.015,.0085,.64,-.14,13,6)
 move(a,M.Identity(3),(.078,.025,0),True)
 for k in range(2):
  a=len(vs);bamboo(.152,.0035,[.069],16)
  rr=[]
  for x in [-.084,-.082,-.077,-.054,-.024,-.009,0,.009,.024,.054,.077,.082,.084]:
   f=abs(x)/.084;w=.010*(.57+.52*sin(f*pi*.82))*min(1,.44+(1-f)*13)
   rr.append([V((x,w*cos(t),.148+.0016*sin(t)+.003*sin(2*x/.084)*cos(t)+.0013*f*f)) for t in angles(10)])
  surface(rr,'reed')
  wrap((0,0,.135),(0,0,.145),.0041,3,'red' if k else 'indigo')
  move(a,rot([-.52,-.33][k])@rot(-pi/2+.011,'X'),[(-.145,-.065,0),(-.027,-.16,0)][k],True)

def cradle():
 pos=basket(True)
 # wood rocker pairs and pegged supports
 for x in [-.248,.248]:
  rr=[]
  for y in [-.32,-.316]+[(i-10)*.032 for i in range(1,20)]+[.316,.32]:
   z=.021+.82*y*y;fac=.74 if abs(y)>.319 else 1
   rr.append([(x+dx*fac,y,z+dz*fac) for dx,dz in [(-.014,-.021),(.014,-.021),(.019,-.015),(.019,.015),(.013,.022),(-.013,.022),(-.019,.016),(-.019,-.015)]])
  surface(rr,'elm',w=1.45)
  for y in [-.118,.118]:
   sweep([(x,y,.048),(x,y,.054),(x,y,.115),(x,y,.128)],[.021,.025,.024,.021],'elm',16)
   tor((x,y,.097),.025,.003,'twine',20,6)
 for y in [-.116,.116]:
  sweep([(-.303,y,.106),(.303,y,.106)],(.015,.018),'elm',16,side=Z)
 # pad
 surface([[(.358*cos(t)*q,.188*sin(t)*q,z) for t in angles(48)] for q,z in [(.95,.1275),(1,.154),(1,.205),(.91,.234)]],'linen')
 arr=np.load('cloth.npy');rr=[]
 for i in range(41):
  row=[]
  for j in range(23):
   u,v=i/20-1,j/11-1;x,y,z=arr[i,j]
   xx=.393*u*sqrt(1-.47*v*v)+.24*(x-u*.402)
   yy=.205*v*sqrt(1-.56*u*u)+.24*(y-v*.217)
   zz=.267+z*.54+.018*sin(9*u+3*v)+.008*cos(15*v-3*u)+.009*sin(20*u+v*7)*cos(v*5)+.018*(u*u+v*v)/2
   zz+=.026*exp(-((u+.61+.11*sin(4*v))/.12)**2)+.012*exp(-((v-.5+u*.24)/.18)**2)
   row.append(V((xx,yy,zz)))
  rr.append(row)
 surface(rr,'quilt',False,False,w=1.55,uniform=True)
 rim=rr[0][:-1]+[row[-1] for row in rr[:-1]]+rr[-1][:0:-1]+[row[0] for row in rr[:0:-1]]
 surface([[a for a in rim],[V((a.x*.99,a.y*.99,a.z-.022)) for a in rim],[V((a.x*.88,a.y*.88,.196)) for a in rim]],'hem',False,True,w=.82,caps=False)
 # add underpanel, weld boundary
 ids=[pt(V((a.x*.88,a.y*.88,.196))) for a in rim]
 face(ids,chart(.69,.36,'linen',.52),[(a.x+.5,a.y*2+.5) for a in rim])
 # a suspended, faceless, striped cloth tiger
 t=pi+.66;c=pos(t,1)
 d=V((cos(t),sin(t),0)).normalized()
 anchor=c+d*.057-Z*.09
 sweep([c-Z*.031-d*.014,c+Z*.013-d*.012,c+Z*.015+d*.012,c+d*.038-Z*.018,anchor+Z*.043],.0036,'red',8)
 a=len(vs)
 ball((0,0,-.012),(.032,.021,.041),'tiger',18,7)
 ball((0,-.004,.028),(.041,.026,.033),'tiger',20,8)
 for f in [-1,1]:
  ball((f*.029,-.003,.052),(.013,.01,.014),'tiger',16,5)
  ball((f*.029,-.011,.052),(.007,.003,.008),'hem',16,4)
  ball((f*.021,-.004,-.048),(.013,.016,.021),'tiger',16,5,rot(-f*.32,'Y'))
  ball((f*.032,-.006,-.006),(.012,.013,.024),'tiger',16,5,rot(-f*.7,'Y'))
 sweep([(.013,.009,-.037),(.04,.011,-.045),(.058,.009,-.036),(.061,.008,-.014),(.055,.003,-.007)],.006,'tail',10)
 tor((0,0,.006),.026,.004,'red',20,6)
 move(a,rot(t+pi/2),anchor)
def make(name):
 pts=np.array(vs);mid=(pts.max(0)+pts.min(0))/2;mid[2]=pts[:,2].min()
 me=bpy.data.meshes.new(name);me.from_pydata(pts-mid,[],fs);me.update()
 u=me.uv_layers.new(name='Atlas')
 coords=np.array([(x0+x*w,y0+y*h) for c,x,y in uv for x0,y0,w,h in [boxes[c]]],dtype='f')/2048
 u.data.foreach_set('uv',coords.ravel())
 bm=bmesh.new();bm.from_mesh(me)
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 for f in bm.faces:f.smooth=len(f.verts)<=4
 for e in bm.edges:
  if e.is_manifold and e.calc_face_angle()>1.16:e.smooth=False
 bmesh.ops.triangulate(bm,faces=list(bm.faces))
 # Smooth the shallow compound bevel around stones and carved wood.
 if name.startswith(('LF12a','LF12e')):
  for f in bm.faces:f.smooth=True
  for e in bm.edges:
   if e.is_manifold and e.calc_face_angle()<1.39:e.smooth=True
 bm.to_mesh(me);bm.free();me.update()
 o=bpy.data.objects.new(name,me);sc.collection.objects.link(o)
 print(name,len(me.polygons),len(charts),np.round(np.ptp(pts,axis=0),4),flush=True)
 return o
def pack():
 # skyline, reserve a dilation band around every chart
 def fit(scale):
  heights=np.zeros(2048,dtype=int);rect={}
  for c in sorted(range(len(charts)),key=lambda i:-charts[i][1]):
   l,b,m=charts[c];w=max(9,round(l**.76*scale));h=max(8,round(b**.76*scale))
   W=w+12;H=h+12
   if W>2048 or H>2048:return
   pts=np.r_[0,np.nonzero(np.diff(heights))[0]+1];pts=pts[pts<=2048-W]
   y,x=min((heights[i:i+W].max(),i) for i in pts)
   if y+H>2048:return
   rect[c]=(x+6,y+6,w,h);heights[x:x+W]=y+H
  return rect
 lo,hi=0,25000
 for _ in range(17):
  mid=(lo+hi)/2
  if fit(mid):lo=mid
  else:hi=mid
 return fit(lo)
names=['LF12a','LF12b','LF12c','LF12d','LF12e','LF13']
funcs=[horse,spinning,hoop,shuttle,dragonfly,cradle]

if __name__=='__main__':
 for name,fn in zip(names,funcs):
  random.seed(42);init();fn();boxes=pack();o=make(name)
  bpy.context.view_layer.update()
  qa=qa_check.run(objects=[o.name],profile='game',eps=.000008,tol=.002)
  print(str(qa)[:1600],flush=True)
