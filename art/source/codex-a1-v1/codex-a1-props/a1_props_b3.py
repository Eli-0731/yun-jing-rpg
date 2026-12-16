"""A1 Qingxi market, batch 3. Blender 5.2 background: -b --factory-startup -P a1_props_b3.py"""
import bpy, math, random, os, json
from mathutils import Vector

ROOT=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(ROOT,'out')
os.makedirs(OUT,exist_ok=True)
random.seed(30710)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=1

def mat(name,a,b,rough=.85,scale=18,bump=.003,metal=0,pattern=None):
 m=bpy.data.materials.new('M_B3_'+name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
 o=n.new('ShaderNodeOutputMaterial');p=n.new('ShaderNodeBsdfPrincipled');l.new(p.outputs['BSDF'],o.inputs['Surface']);p.inputs['Metallic'].default_value=metal
 tc=n.new('ShaderNodeTexCoord');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale;noise.inputs['Detail'].default_value=4
 l.new(tc.outputs['Generated'],noise.inputs['Vector'])
 ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(*a,1);ramp.color_ramp.elements[1].position=.82;ramp.color_ramp.elements[1].color=(*b,1)
 color=noise.outputs['Fac']
 if pattern:
  wave=n.new('ShaderNodeTexChecker');wave.inputs['Scale'].default_value=pattern;l.new(tc.outputs['Generated'],wave.inputs['Vector']);color=wave.outputs['Fac']
 l.new(color,ramp.inputs['Fac']);l.new(ramp.outputs['Color'],p.inputs['Base Color'])
 mr=n.new('ShaderNodeMapRange');mr.inputs['To Min'].default_value=max(0,rough-.08);mr.inputs['To Max'].default_value=min(1,rough+.08);l.new(noise.outputs['Fac'],mr.inputs['Value']);l.new(mr.outputs['Result'],p.inputs['Roughness'])
 if bump:
  bu=n.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.45;bu.inputs['Distance'].default_value=bump;l.new(noise.outputs['Fac'],bu.inputs['Height']);l.new(bu.outputs['Normal'],p.inputs['Normal'])
 return m

M={
 'leaf':mat('leaf',(.12,.25,.055),(.40,.56,.16),.88,25,.002),
 'leaf_yellow':mat('weathered_leaf',(.38,.37,.08),(.70,.64,.20),.91,23,.003),
 'leaf_dark':mat('leaf_vein',(.19,.35,.09),(.54,.68,.25),.85,34,.001),
 'radish':mat('radish',(.56,.52,.39),(.85,.83,.65),.93,33,.002),
 'soil':mat('soil_stain',(.22,.19,.11),(.42,.35,.21),.99,36,.003),
 'pumpkin':mat('pumpkin',(.12,.20,.055),(.60,.34,.075),.79,16,.003),
 'pumpkin_rib':mat('pumpkin_rib',(.095,.16,.045),(.35,.27,.06),.88,24,.003),
 'bamboo':mat('aged_bamboo',(.34,.23,.09),(.73,.55,.23),.85,19,.003),
 'bamboo_dark':mat('bamboo_shadow',(.18,.12,.055),(.44,.29,.11),.94,30,.003),
 'indigo':mat('indigo_cloth',(.035,.07,.19),(.13,.22,.39),.95,52,.002),
 'linen':mat('linen',(.52,.45,.32),(.80,.73,.55),.96,52,.002),
 'red_cloth':mat('red_cloth',(.30,.075,.045),(.62,.22,.13),.95,52,.002),
 'brown_cloth':mat('brown_cloth',(.17,.10,.07),(.41,.25,.16),.96,52,.002),
 'green_cloth':mat('green_cloth',(.23,.32,.18),(.50,.57,.37),.96,52,.002),
 'plaid':mat('plaid',(.24,.25,.20),(.59,.39,.28),.95,42,.002,pattern=13),
 'fold_edge':mat('cloth_fold_shadow',(.11,.085,.07),(.27,.22,.16),.98,45,.002),
 'wood':mat('old_wood',(.16,.085,.038),(.48,.27,.11),.89,24,.006),
 'wood_edge':mat('worn_wood',(.34,.21,.09),(.67,.43,.19),.86,20,.005),
 'clay':mat('fired_clay',(.23,.075,.035),(.52,.21,.10),.91,18,.004),
 'clay_dark':mat('sooted_clay',(.035,.025,.020),(.15,.08,.045),.98,20,.004),
 'iron':mat('aged_copper_iron',(.10,.075,.043),(.45,.30,.13),.66,20,.003,metal=.55),
 'soot':mat('black_soot',(.018,.017,.015),(.12,.095,.07),.96,31,.004),
 'ceramic':mat('greywhite_glaze',(.33,.32,.28),(.76,.75,.65),.46,21,.002),
 'tea':mat('tea_leaves',(.045,.065,.02),(.20,.27,.055),.95,39,.002),
 'red_paper':mat('faded_red_paper',(.30,.045,.025),(.67,.14,.07),.96,24,.002),
 'straw':mat('dry_straw',(.43,.29,.075),(.77,.59,.20),.94,22,.002),
}
KEY=list(M)
class Mesh:
 def __init__(self,name):self.name=name;self.v=[];self.f=[];self.mi=[]
 def add(self,v,f,ma):
  off=len(self.v);self.v.extend([tuple(p) for p in v]);self.f.extend([tuple(off+i for i in face) for face in f]);self.mi.extend([KEY.index(ma)]*len(f))
 def finish(self):
  lo=[min(p[i] for p in self.v) for i in range(3)];hi=[max(p[i] for p in self.v) for i in range(3)]
  shift=((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2])
  self.v=[(p[0]-shift[0],p[1]-shift[1],p[2]-shift[2]) for p in self.v]
  me=bpy.data.meshes.new(self.name);me.from_pydata(self.v,[],self.f);me.update()
  ob=bpy.data.objects.new(self.name+'_SOURCE',me);sc.collection.objects.link(ob)
  used=sorted(set(self.mi));mapping={old:i for i,old in enumerate(used)}
  for i in used:me.materials.append(M[KEY[i]])
  for p,idx in zip(me.polygons,self.mi):p.material_index=mapping[idx];p.use_smooth=len(p.vertices)==4
  import bmesh
  bm=bmesh.new();bm.from_mesh(me)
  bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.000001)
  bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=.000001)
  for face in list(bm.faces):
   if face.calc_area()<1e-10:bm.faces.remove(face)
  bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
  bm.to_mesh(me);bm.free();me.validate(clean_customdata=True);me.update()
  return ob

def box(m,c,s,ma,tilt=0):
 x,y,z=c;w,d,h=[v/2 for v in s];v=[]
 for zz in (-h,h):
  for yy in (-d,d):
   for xx in (-w,w):v.append((x+xx+tilt*zz,y+yy,z+zz))
 m.add(v,[(2,3,1,0),(4,5,7,6),(0,1,5,4),(3,2,6,7),(2,0,4,6),(1,3,7,5)],ma)

def tube(m,points,r,ma,sides=5,closed=False):
 pts=[Vector(p) for p in points];N=len(pts)
 if N<2:return
 verts=[];faces=[]
 for i,p in enumerate(pts):
  t=(pts[(i+1)%N]-pts[(i-1)%N]).normalized() if closed else (pts[min(i+1,N-1)]-pts[max(i-1,0)]).normalized()
  ref=Vector((0,0,1)) if abs(t.z)<.88 else Vector((0,1,0));a=t.cross(ref).normalized();b=t.cross(a).normalized()
  for j in range(sides):verts.append(p+r*(math.cos(j*math.tau/sides)*a+math.sin(j*math.tau/sides)*b))
 for i in range(N if closed else N-1):
  ni=(i+1)%N
  for j in range(sides):faces.append((i*sides+j,i*sides+(j+1)%sides,ni*sides+(j+1)%sides,ni*sides+j))
 if not closed:faces.extend([tuple(reversed(range(sides))),tuple((N-1)*sides+j for j in range(sides))])
 m.add(verts,faces,ma)

def lathe(m,x,y,z,profile,ma,n=18,phase=0):
 v=[];f=[]
 for zz,r in profile:
  for j in range(n):
   a=math.tau*j/n+phase;v.append((x+r*math.cos(a),y+r*math.sin(a),z+zz))
 for k in range(len(profile)-1):
  for j in range(n):f.append((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j))
 f.extend([tuple(reversed(range(n))),tuple((len(profile)-1)*n+j for j in range(n))]);m.add(v,f,ma)

def ring(m,x,y,z,r,t,ma,n=24):
 tube(m,[(x+r*math.cos(math.tau*j/n),y+r*math.sin(math.tau*j/n),z) for j in range(n)],t,ma,5,True)

def leaf(m,base,length,width,angle,ma='leaf',seed=0,bend=.13,vein=True):
 # Bent, thickened lamina. Serrated/occasionally missing outer margin.
 x,y,z=base;dx=math.cos(angle);dy=math.sin(angle);sx=-dy;sy=dx
 ns=7;nt=5;v=[];f=[];rng=random.Random(seed)
 for side in (0,1):
  for i in range(ns):
   t=i/(ns-1);w=width*(math.sin(math.pi*(t*.90+.055))**.83)
   for j in range(nt):
    u=(j/(nt-1))*2-1;edge=1
    if abs(u)>.99 and i>2 and (seed+i*7+j*3)%13==0:edge=.68
    off=u*w*.5*edge;curl=bend*t*t+.018*(u*u)*math.sin(math.pi*t)
    px=x+dx*length*t+sx*off;py=y+dy*length*t+sy*off
    pz=z+curl-.012*t+.009*(1-u*u)*math.sin(math.pi*t)-(0.0025 if side else 0)
    v.append((px,py,pz))
 for side in (0,1):
  off=side*ns*nt
  for i in range(ns-1):
   for j in range(nt-1):
    a=off+i*nt+j;b=a+1;c=a+nt+1;d=a+nt
    f.append((a,b,c,d) if side==0 else (d,c,b,a))
 for i in range(ns-1):
  for j in (0,nt-1):
   a=i*nt+j;b=(i+1)*nt+j;f.append((a,b,b+ns*nt,a+ns*nt))
 m.add(v,f,ma)
 if vein:
  pts=[(x+dx*length*t,y+dy*length*t,z+bend*t*t+.006) for t in (0,.2,.4,.6,.8,.98)]
  tube(m,pts,.0035,'leaf_dark',4)
  for i in (2,3,4):
   t=i/6;w=width*math.sin(math.pi*(t*.9+.055))**.83
   for side in (-1,1):
    tube(m,[(x+dx*length*t+sx*side*w*.04,y+dy*length*t+sy*side*w*.04,z+bend*t*t+.005),
      (x+dx*length*(t+.10)+sx*side*w*.40,y+dy*length*(t+.10)+sy*side*w*.40,z+bend*(t+.1)**2+.003)],.0017,'leaf_dark',3)

def cabbage(m,x,y,scale,seed):
 # Upright, overlapping cabbage leaves wrap a dense head; outer margins have small bites.
 for k in range(3):
  count=9 if k==0 else 8
  for j in range(count):
   a=math.tau*(j+k*.39)/count;v=[];f=[];ns=8;nt=5
   for side in (0,1):
    for i in range(ns):
     t=i/(ns-1)
     radius=scale*((.075-.015*k)+(.065-.007*k)*math.sin(math.pi*t*.9)-.047*t)
     z=scale*((.012+.025*k)+(.23-.027*k)*t)
     half=scale*(.075-.013*k)*math.sin(math.pi*(.08+.86*t))
     for q in range(nt):
      u=q/(nt-1)*2-1
      bite=.72 if k==0 and abs(u)>.99 and i in (4,6) and (j+i)%4==0 else 1
      cross=u*half*bite
      v.append((x+radius*math.cos(a)-cross*math.sin(a),y+radius*math.sin(a)+cross*math.cos(a),z+.007*(1-u*u)*math.sin(math.pi*t)-(.002 if side else 0)))
   for side in (0,1):
    off=side*ns*nt
    for i in range(ns-1):
     for q in range(nt-1):
      aa=off+i*nt+q;bb=aa+1;cc=aa+nt+1;dd=aa+nt
      f.append((aa,bb,cc,dd) if side==0 else (dd,cc,bb,aa))
   for i in range(ns-1):
    for q in (0,nt-1):
     aa=i*nt+q;bb=(i+1)*nt+q;f.append((aa,bb,bb+ns*nt,aa+ns*nt))
   m.add(v,f,'leaf_yellow' if k==0 and j%4==0 else 'leaf')
   tube(m,[(x+scale*(.075+.05*math.sin(math.pi*t*.9)-.047*t)*math.cos(a),y+scale*(.075+.05*math.sin(math.pi*t*.9)-.047*t)*math.sin(a),scale*((.012+.025*k)+(.23-.027*k)*t)+.008) for t in (0,.25,.5,.75,.98)],.0028,'leaf_dark',4)
 lathe(m,x,y,0,[(0,.05*scale),(.025*scale,.105*scale),(.09*scale,.125*scale),(.17*scale,.095*scale),(.235*scale,.035*scale)],'leaf',16)
 for j in range(3):
  a=math.tau*(j+.18)/3
  leaf(m,(x+.09*scale*math.cos(a),y+.09*scale*math.sin(a),.025*scale),.15*scale,.10*scale,a,
       'leaf_yellow' if j==0 else 'leaf',seed+90+j,.16*scale)

def radish(m,x,y,angle,seed):
 # Shoulder, tapering radish and real fine rootlets.
 lathe(m,x,y,.02,[(0,.004),(.035,.010),(.10,.027),(.19,.044),(.27,.049),(.32,.035),(.35,.016)],'radish',16,angle)
 tube(m,[(x,y,.023),(x+.006,y-.004,.005),(x+.013,y-.009,0)],.0018,'radish',4)
 for j in range(5):
  a=angle+math.tau*j/5;r=.028
  tube(m,[(x+r*math.cos(a),y+r*math.sin(a),.14+j*.024),(x+(r+.023)*math.cos(a+.4),y+(r+.023)*math.sin(a+.4),.10+j*.020)],.001,'radish',3)
 for j in range(5):
  a=angle+math.tau*j/5
  leaf(m,(x+.009*math.cos(a),y+.009*math.sin(a),.34),.14,.055,a,'leaf',seed+j,.06)

def pumpkin(m,x,y,r,seed):
 n=48;prof=[(0,.05),(.018,.70),(.048,.96),(.09,1.04),(.14,1.02),(.19,.88),(.215,.47),(.222,.10)]
 v=[];f=[]
 for zz,fac in prof:
  for j in range(n):
   a=math.tau*j/n;rib=.91+.09*math.cos(9*a);v.append((x+r*fac*rib*math.cos(a),y+r*fac*rib*math.sin(a),zz*(r/.18)))
 for k in range(len(prof)-1):
  for j in range(n):f.append((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j))
 f.extend([tuple(reversed(range(n))),tuple((len(prof)-1)*n+j for j in range(n))]);old=len(m.f);m.add(v,f,'pumpkin')
 for k in range(len(prof)-1):
  for j in range(n):
   if j%6==0:m.mi[old+k*n+j]=KEY.index('pumpkin_rib')
 tube(m,[(x,y,.222*r/.18),(x+.014,y,.29*r/.18),(x+.037,y+.008,.32*r/.18)],.008,'wood',6)

def basket(m,x,y,r,h,ma='bamboo'):
 # Open shallow weave with visible gaps and a bound rim.
 for k in range(8):
  z=.02+h*k/8;rr=r*(.76+.24*k/8)
  tube(m,[(x+rr*math.cos(math.tau*j/32),y+rr*math.sin(math.tau*j/32),z+.003*((j+k)%2)) for j in range(32)],.0035,ma,4,True)
 for j in range(32):
  a=math.tau*j/32
  tube(m,[(x+r*.74*math.cos(a),y+r*.74*math.sin(a),.014),(x+r*.83*math.cos(a+.025),y+r*.83*math.sin(a+.025),h*.48),(x+r*math.cos(a),y+r*math.sin(a),h+.016)],.003,ma,4)
 ring(m,x,y,h+.016,r,.008,'bamboo_dark',32)
 for j in range(12):
  a=math.tau*j/12;tube(m,[(x,y,.018),(x+r*.75*math.cos(a),y+r*.75*math.sin(a),.018)],.003,ma,4)

def vegetables():
 m=Mesh('PR07_VegetableSet')
 for i,(x,y,s) in enumerate(((-.52,-.06,1.0),(-.28,.18,.84),(-.04,-.07,.9))):cabbage(m,x,y,s,i*20)
 for i,(x,y) in enumerate(((.28,-.25),(.42,-.16),(.54,-.25),(.64,-.11))):radish(m,x,y,i*.8,i*7)
 pumpkin(m,-.33,-.35,.15,1);pumpkin(m,-.13,-.37,.12,2)
 basket(m,.30,.32,.22,.065)
 for i in range(6):
  a=math.tau*i/6;cx=.30+.10*math.cos(a);cy=.32+.10*math.sin(a)
  for k in range(3):leaf(m,(cx,cy,.065),.115,.065,a+math.tau*k/3,'leaf',i*4+k,.065)
 return m.finish()

def cloth_roll(m,x,y,z,length,r,ma,seed):
 # Long roll on X with a rumpled sleeve and concentric visible fabric edges.
 n=24;v=[];f=[]
 for xx in (-length/2,length/2):
  for j in range(n):
   a=math.tau*j/n;rr=r*(1+.016*math.sin(5*a+seed));v.append((x+xx,y+rr*math.cos(a),z+rr*math.sin(a)))
 for j in range(n):f.append((j,(j+1)%n,n+(j+1)%n,n+j))
 m.add(v,f,ma)
 for side in (-1,1):
  xx=x+side*length/2
  for k in range(4):
   rr=r*(.27+.21*k);tube(m,[(xx+side*.001*k,y+rr*math.cos(math.tau*j/n),z+rr*math.sin(math.tau*j/n)) for j in range(n)],.0026,ma,4,True)
  tube(m,[(xx,y+r*math.cos(math.tau*j/n),z+r*math.sin(math.tau*j/n)) for j in range(n)],.004,'fold_edge',4,True)
  box(m,(xx+side*.001,y,z),(.002,.022,.022),'fold_edge')
 for q in range(3):
  a=(seed+q*2.6)%math.tau;rr=r+.0005
  tube(m,[(x+xx,y+rr*math.cos(a+.04*xx),z+rr*math.sin(a+.04*xx)) for xx in (-length*.46,0,length*.46)],.0018,'fold_edge',3)

def folded(m,x,y,z,w,d,ma,seed):
 rng=random.Random(seed)
 for k in range(6):
  ww=w+rng.uniform(-.025,.018);dd=d+rng.uniform(-.025,.02);xx=x+rng.uniform(-.015,.015);yy=y+rng.uniform(-.013,.013)
  box(m,(xx,yy,z+k*.019+.009),(ww,dd,.018),ma,tilt=rng.uniform(-.03,.03))
  tube(m,[(xx-ww*.47,yy+dd*.502,z+k*.019+.014),(xx,yy+dd*.506,z+k*.019+.019),(xx+ww*.48,yy+dd*.50,z+k*.019+.014)],.002,'fold_edge',4)

def cloths():
 m=Mesh('PR08_ClothSet')
 for i,(ma,l,r) in enumerate((('indigo',.82,.075),('linen',.75,.07),('red_cloth',.68,.085),('brown_cloth',.80,.066),('green_cloth',.64,.077),('plaid',.72,.071))):
  y=-.35+(i%3)*.18;z=r+(i//3)*.17;x=(-.08 if i%2 else .04)
  cloth_roll(m,x,y,z,l,r,ma,i+2)
 folded(m,-.37,.34,0,.39,.25,'indigo',11);folded(m,.13,.34,0,.42,.27,'red_cloth',12)
 # One meter wooden yardstick, scored with real narrow ticks.
 box(m,(.05,.57,.018),(1.0,.028,.025),'wood')
 for i in range(21):box(m,(-.44+i*.05,.553,.033),(.002,.012 if i%2 else .020,.0018),'wood_edge')
 return m.finish()

def tea():
 m=Mesh('PR09_TeaStall')
 # Fire stove with dark cavity, lip, soot and three feet.
 lathe(m,-.47,-.12,0,[(0,.12),(.025,.15),(.08,.15),(.13,.115),(.27,.105),(.32,.11)],'clay',24)
 lathe(m,-.47,-.12,.32,[(0,.11),(.005,.075),(.009,.072)],'soot',24)
 ring(m,-.47,-.12,.315,.108,.008,'clay_dark')
 for a in (0,2.1,4.2):box(m,(-.47+.105*math.cos(a),-.12+.105*math.sin(a),.02),(.045,.045,.04),'clay_dark')
 for a in (-1.2,-.4,.4,1.2):box(m,(-.47+.15*math.cos(a),-.12+.15*math.sin(a),.14),(.02,.018,.08),'clay_dark')
 # Open firebox on the front of the clay stove, dark inset and chipped lintel.
 box(m,(-.47,.033,.115),(.125,.004,.10),'soot')
 box(m,(-.47,.040,.17),(.15,.014,.014),'clay_dark')
 for xx in (-.54,-.40):box(m,(xx,.040,.115),(.014,.014,.105),'clay_dark')
 for xx in (-.50,-.46,-.42):box(m,(xx,.045,.084),(.006,.009,.023),'iron')
 # Sooted, copper toned iron kettle.
 lathe(m,-.47,-.12,.32,[(0,.065),(.02,.105),(.065,.122),(.135,.116),(.18,.085),(.195,.055),(.205,.052)],'iron',24)
 lathe(m,-.47,-.12,.32,[(0,.064),(.009,.095),(.025,.11)],'soot',24)
 ring(m,-.47,-.12,.52,.058,.007,'iron')
 tube(m,[(-.57,-.12,.47),(-.59,-.12,.59),(-.53,-.12,.67),(-.42,-.12,.67),(-.35,-.12,.58),(-.37,-.12,.47)],.009,'iron',7)
 tube(m,[(-.37,-.12,.435),(-.29,-.12,.46),(-.25,-.12,.52)],.018,'iron',7)
 # Tray with beveled-looking layered rails, clay teapot and four cups.
 box(m,(.17,-.25,.025),(.60,.34,.035),'wood')
 for yy in (-.415,-.085):box(m,(.17,yy,.052),(.60,.018,.035),'wood_edge')
 for xx in (-.12,.46):box(m,(xx,-.25,.052),(.018,.34,.035),'wood_edge')
 lathe(m,.12,-.25,.045,[(0,.065),(.025,.085),(.065,.088),(.105,.068),(.13,.041),(.14,.042)],'ceramic',20)
 lathe(m,.12,-.25,.18,[(0,.047),(.012,.06),(.021,.02)],'ceramic',18)
 ring(m,.12,-.25,.191,.014,.005,'clay')
 tube(m,[(.18,-.25,.13),(.25,-.25,.14),(.28,-.25,.105)],.014,'ceramic',6)
 tube(m,[(.05,-.25,.12),(-.02,-.25,.15),(-.01,-.25,.20),(.055,-.25,.20)],.009,'ceramic',6)
 for x,y in ((-.065,-.13),(.065,-.13),(.275,-.13),(.405,-.13)):
  lathe(m,x,y,.048,[(0,.022),(.006,.035),(.025,.041),(.047,.038),(.054,.032),(.045,.027),(.018,.025)],'ceramic',16)
 # Two capped bamboo tea canisters, paper labels without lettering.
 for i,(x,y,h) in enumerate(((.56,-.54,.30),(.34,-.54,.26))):
  lathe(m,x,y,0,[(0,.055),(.008,.069),(h-.018,.067),(h,.070)],'bamboo',20)
  ring(m,x,y,h-.018,.069,.007,'bamboo_dark')
  lathe(m,x,y,h,[(0,.075),(.014,.075),(.02,.065)],'bamboo_dark',20)
  box(m,(x,y+.069,h*.50),(.080,.003,.085),'red_paper')
 # Shallow bamboo sieve with loose dried leaves.
 basket(m,-.23,.30,.18,.055)
 rng=random.Random(92)
 for i in range(75):
  a=rng.random()*math.tau;r=.16*math.sqrt(rng.random());x=-.23+r*math.cos(a);y=.30+r*math.sin(a);z=.027+rng.random()*.006
  box(m,(x,y,z),(.012,.004,.003),'tea',tilt=rng.uniform(-.2,.2))
 return m.finish()

def goods():
 m=Mesh('PR10_Sundries')
 # Steelyard on a wooden stand, hanging pan and separate counterweight.
 box(m,(-.42,.08,.28),(.045,.05,.55),'wood');box(m,(-.42,.08,.55),(.29,.06,.04),'wood_edge')
 tube(m,[(-.55,.08,.57),(-.32,.08,.575),(.02,.08,.56),(.36,.08,.535)],.012,'wood',8)
 for i in range(23):
  x=-.43+i*.034;box(m,(x,.068,.585-.01*i/23),(.002,.003,.008 if i%5 else .015),'wood_edge')
 for x in (-.37,.22):
  tube(m,[(x,.08,.56),(x,.08,.44)],.003,'straw',4)
 lathe(m,.22,.08,.31,[(0,.013),(.018,.047),(.07,.055),(.115,.03)],'iron',16)
 for x,y in ((-.37,-.03),(-.37,.19),(-.25,.08)):
  tube(m,[(x,y,.54),(-.31,.08,.33)],.0025,'straw',4)
 lathe(m,-.31,.08,.29,[(0,.015),(.006,.105),(.025,.115),(.035,.106),(.025,.090)],'iron',24)
 # Three small open hanging baskets connected by a rope.
 for i,(x,y,r,h) in enumerate(((.26,.42,.105,.10),(.46,.33,.085,.085),(.46,.55,.065,.07))):
  basket(m,x,y,r,h)
  tube(m,[(x-r*.82,y,h*.85),(x-r*.40,y,h+.15),(x,y,h+.17),(x+r*.40,y,h+.15),(x+r*.82,y,h*.85)],.004,'bamboo_dark',5)
  tube(m,[(x,y,h+.17),(x,y,.43+i*.07),(.26,.08,.545)],.0025,'straw',4)
 # Six visibly nested coarse earthenware bowls.
 for i in range(6):
  z=.015+i*.039;x=-.04;y=-.31
  lathe(m,x,y,z,[(0,.035),(.012,.072),(.036,.093),(.048,.102),(.050,.099),(.039,.088),(.016,.060)],'clay',20)
  ring(m,x,y,z+.048,.100,.004,'clay_dark',20)
 # Half-open crate: plank walls, slatted base, angled hinged lid and loose straw.
 cx=.42;cy=-.35
 for j in range(4):box(m,(cx,cy-.14+j*.08,.012),(.35,.07,.024),'wood')
 for z in (.05,.115,.18):
  box(m,(cx-.18,cy,z),(.022,.36,.058),'wood');box(m,(cx+.18,cy,z),(.022,.36,.058),'wood')
  box(m,(cx,cy-.18,z),(.35,.022,.058),'wood');box(m,(cx,cy+.18,z),(.35,.022,.058),'wood')
 for j in range(4):
  box(m,(cx-.135+j*.09,cy+.235,.30),(.081,.28,.023),'wood_edge',tilt=-.85)
 for j in range(24):
  rng=random.Random(300+j);x=cx+rng.uniform(-.13,.13);y=cy+rng.uniform(-.13,.13)
  tube(m,[(x-.035,y-.015,.075),(x,y,.11+rng.random()*.07),(x+.04,y+.02,.09)],.002,'straw',3)
 return m.finish()

assets={'PR07':vegetables(),'PR08':cloths(),'PR09':tea(),'PR10':goods()}
limits={'PR07':30000,'PR08':15000,'PR09':15000,'PR10':18000}
def tris(ob):return sum(len(p.vertices)-2 for p in ob.data.polygons)
print('INITIAL_COUNTS', {code:tris(ob) for code,ob in assets.items()},flush=True)
def uv(ob):
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(island_margin=.004,angle_limit=math.radians(66));bpy.ops.object.mode_set(mode='OBJECT')

sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=8
sc.render.bake.margin=12;sc.render.bake.use_clear=True;sc.render.bake.normal_space='TANGENT'
exports={};stats={}
for code,src in assets.items():
 count=tris(src)
 if count>limits[code]:raise RuntimeError(f'{code} triangle budget exceeded: {count}')
 uv(src);imgs={}
 for kind in ('BaseColor','Roughness','Normal'):
  img=bpy.data.images.new('T_'+code+'_'+kind+'_v001',2048,2048,alpha=False)
  img.filepath_raw=os.path.join(OUT,'T_'+code+'_'+kind+'_v001.png');img.file_format='PNG';img.colorspace_settings.name='sRGB' if kind=='BaseColor' else 'Non-Color';imgs[kind]=img
  active=[]
  for ma in src.data.materials:
   nd=ma.node_tree.nodes.new('ShaderNodeTexImage');nd.image=img;ma.node_tree.nodes.active=nd;active.append((ma,nd))
  bpy.ops.object.select_all(action='DESELECT');src.select_set(True);bpy.context.view_layer.objects.active=src
  if kind=='BaseColor':bpy.ops.object.bake(type='DIFFUSE',pass_filter={'COLOR'})
  elif kind=='Roughness':bpy.ops.object.bake(type='ROUGHNESS')
  else:bpy.ops.object.bake(type='NORMAL')
  img.save()
  for ma,nd in active:ma.node_tree.nodes.remove(nd)
 baked=bpy.data.materials.new('M_'+code+'_Baked');baked.use_nodes=True;n=baked.node_tree.nodes;n.clear();l=baked.node_tree.links
 o=n.new('ShaderNodeOutputMaterial');p=n.new('ShaderNodeBsdfPrincipled');l.new(p.outputs['BSDF'],o.inputs['Surface'])
 c=n.new('ShaderNodeTexImage');c.image=imgs['BaseColor'];l.new(c.outputs['Color'],p.inputs['Base Color'])
 r=n.new('ShaderNodeTexImage');r.image=imgs['Roughness'];l.new(r.outputs['Color'],p.inputs['Roughness'])
 no=n.new('ShaderNodeTexImage');no.image=imgs['Normal'];nn=n.new('ShaderNodeNormalMap');l.new(no.outputs['Color'],nn.inputs['Color']);l.new(nn.outputs['Normal'],p.inputs['Normal'])
 root=bpy.data.objects.new(code+'_ROOT',None);sc.collection.objects.link(root);root.empty_display_type='PLAIN_AXES';root.empty_display_size=.12
 ob=src.copy();ob.data=src.data.copy();sc.collection.objects.link(ob);ob.name=code+'_LOD0';ob.data.materials.clear();ob.data.materials.append(baked);ob.parent=root
 lod=ob.copy();lod.data=ob.data.copy();sc.collection.objects.link(lod);lod.name=code+'_LOD1';lod.parent=root
 bpy.ops.object.select_all(action='DESELECT');lod.select_set(True);bpy.context.view_layer.objects.active=lod
 dec=lod.modifiers.new('Reduce_to_40pct','DECIMATE');dec.ratio=.4;bpy.ops.object.modifier_apply(modifier=dec.name)
 import bmesh
 bm=bmesh.new();bm.from_mesh(lod.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.000001);bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=.000001);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(lod.data);bm.free();lod.data.validate(clean_customdata=True);lod.data.update()
 src.hide_render=True;src.hide_set(True);lod.hide_render=True;lod.hide_set(True)
 exports[code]=(root,ob,lod)
 stats[code]={'lod0_tris':tris(ob),'lod1_tris':tris(lod),'lod_ratio':round(tris(lod)/tris(ob),3),'dimensions_m':[round(v,3) for v in ob.dimensions],'root':root.name,'source_objects':1}
 print('BAKED',code,stats[code],flush=True)

world=bpy.data.worlds.new('A1_PaleBlueSky');sc.world=world;world.use_nodes=True
bg=world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.59,.72,.88,1);bg.inputs['Strength'].default_value=.8
sun_data=bpy.data.lights.new('A1_WarmSun','SUN');sun=bpy.data.objects.new('A1_WarmSun',sun_data);sc.collection.objects.link(sun)
sun_data.color=(1,.8,.6);sun_data.energy=2.3;sun.rotation_euler=(math.radians(65),math.radians(-22),math.radians(-32))
ground=bpy.data.materials.new('M_review_ground');ground.diffuse_color=(.34,.29,.22,1)
bpy.ops.mesh.primitive_plane_add(size=4);plane=bpy.context.object;plane.name='REVIEW_GROUND';plane.data.materials.append(ground)
camdata=bpy.data.cameras.new('CHECK_CAMERA');cam=bpy.data.objects.new('CHECK_CAMERA',camdata);sc.collection.objects.link(cam);sc.camera=cam
camdata.type='ORTHO';sc.cycles.samples=64;sc.cycles.use_denoising=True;sc.view_settings.view_transform='AgX';sc.render.image_settings.file_format='PNG';sc.render.resolution_percentage=100
def aim(ob,target):ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
for code in assets:
 for key,(root,ob,lod) in exports.items():ob.hide_render=(key!=code)
 cam.location=(1.35,2.25,1.4);aim(cam,(0,0,.19));camdata.ortho_scale=1.75 if code!='PR08' else 1.6
 sc.render.resolution_x=1100;sc.render.resolution_y=850;sc.render.filepath=os.path.join(OUT,'check_'+code+'.png')
 bpy.ops.render.render(write_still=True)
for code,(root,ob,lod) in exports.items():
 lod.hide_set(False);lod.hide_render=False
 bpy.ops.object.select_all(action='DESELECT');root.select_set(True);ob.select_set(True);lod.select_set(True);bpy.context.view_layer.objects.active=ob
 bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,code+'_MarketProp_v001.glb'),export_format='GLB',use_selection=True,export_image_format='AUTO',export_materials='EXPORT',export_normals=True,export_apply=True)
 lod.hide_set(True);lod.hide_render=True;ob.hide_render=False
for code,(root,ob,lod) in exports.items():ob.hide_render=False
bpy.ops.object.select_all(action='DESELECT');sc.render.filepath='//out/check_PR10.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'A1_MarketProps_B3_v001.blend'))
with open(os.path.join(OUT,'stats_b3.json'),'w',encoding='utf-8') as f:json.dump(stats,f,ensure_ascii=False,indent=2)
print('DONE',json.dumps(stats),flush=True)
