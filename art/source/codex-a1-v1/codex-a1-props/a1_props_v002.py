"""A1 market props. Blender 5.2 background script."""
import bpy, math, random, os, json
from mathutils import Vector
import numpy as np
SCRIPT_DIR=os.path.dirname(os.path.abspath(__file__))
ROOT=os.path.dirname(SCRIPT_DIR) if os.path.basename(SCRIPT_DIR).lower()=='out' else SCRIPT_DIR
OUT=os.path.join(ROOT,'out')
os.makedirs(OUT,exist_ok=True); random.seed(41)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene; scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=1

def mat(name,a,b,rough,scale,bump=0,coat=0):
 m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); l=m.node_tree.links
 out=n.new('ShaderNodeOutputMaterial'); bs=n.new('ShaderNodeBsdfPrincipled'); l.new(bs.outputs['BSDF'],out.inputs['Surface'])
 tex=n.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=scale; tex.inputs['Detail'].default_value=3
 ramp=n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=.2; ramp.color_ramp.elements[0].color=(*a,1)
 ramp.color_ramp.elements[1].position=.82; ramp.color_ramp.elements[1].color=(*b,1)
 l.new(tex.outputs['Fac'],ramp.inputs['Fac']); l.new(ramp.outputs['Color'],bs.inputs['Base Color'])
 rr=n.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value=.1; rr.inputs['From Max'].default_value=.9
 rr.inputs['To Min'].default_value=max(.05,rough-.13); rr.inputs['To Max'].default_value=min(1,rough+.13)
 l.new(tex.outputs['Fac'],rr.inputs['Value']); l.new(rr.outputs['Result'],bs.inputs['Roughness'])
 if bump:
  bn=n.new('ShaderNodeBump'); bn.inputs['Strength'].default_value=.28; bn.inputs['Distance'].default_value=bump
  l.new(tex.outputs['Fac'],bn.inputs['Height']); l.new(bn.outputs['Normal'],bs.inputs['Normal'])
 if coat: bs.inputs['Coat Weight'].default_value=coat; bs.inputs['Coat Roughness'].default_value=.2
 return m
M={
 'wood':mat('M_old_peeling_wood',(.105,.086,.060),(.39,.29,.18),.88,8,.055),
 'lightwood':mat('M_exposed_wood',(.38,.23,.11),(.7,.51,.28),.83,12,.018),
 'bamboo':mat('M_aged_bamboo',(.34,.20,.055),(.75,.49,.16),.77,14,.009),
 'rim':mat('M_dark_bamboo',(.27,.15,.045),(.56,.36,.105),.8,19,.011),
 'rope':mat('M_hemp_rope',(.48,.33,.15),(.76,.57,.30),.9,33,.007),
 'glaze':mat('M_uneven_glaze',(.022,.010,.005),(.085,.038,.018),.19,8,.003,.38),
 'amber':mat('M_amber_run_glaze',(.07,.026,.007),(.20,.083,.019),.20,12,.003,.35),
 'clay':mat('M_exposed_clay',(.33,.18,.09),(.57,.35,.19),.88,29,.012),
 'lightclay':mat('M_unglazed_clay',(.43,.28,.15),(.72,.51,.29),.81,21,.011),
 'herbgreen':mat('M_dried_green_herbs',(.19,.23,.075),(.43,.47,.16),.92,27,.005),
 'herbgold':mat('M_dried_gold_herbs',(.43,.32,.09),(.77,.6,.24),.94,27,.005),
 'herbpurple':mat('M_dried_purple_herbs',(.26,.15,.20),(.51,.31,.41),.91,27,.005),
 'dirt':mat('M_old_stains',(.17,.11,.055),(.36,.25,.12),.96,31,.01)}
KEY=list(M)

class Mesh:
 def __init__(self,name): self.name=name; self.v=[]; self.f=[]; self.mi=[]
 def add(self,v,f,ma):
  off=len(self.v); self.v.extend(v); self.f.extend([tuple(off+i for i in p) for p in f]); self.mi.extend([KEY.index(ma)]*len(f))
 def finish(self):
  me=bpy.data.meshes.new(self.name); me.from_pydata(self.v,[],self.f); me.update()
  ob=bpy.data.objects.new(self.name+'_SOURCE',me); scene.collection.objects.link(ob)
  for k in KEY: me.materials.append(M[k])
  for p,i in zip(me.polygons,self.mi):p.material_index=i; p.use_smooth=len(p.vertices)>3
  return ob

def tube(m,pts,r,ma,sides=6,closed=False):
 pts=[Vector(p) for p in pts]; count=len(pts)
 if count<2:return
 v=[]; f=[]
 for i,p in enumerate(pts):
  t=(pts[(i+1)%count]-pts[(i-1)%count]).normalized() if closed else (pts[min(i+1,count-1)]-pts[max(i-1,0)]).normalized()
  ref=Vector((0,0,1)) if abs(t.z)<.9 else Vector((0,1,0))
  a=t.cross(ref).normalized(); b=t.cross(a).normalized()
  for j in range(sides):v.append(p+r*(math.cos(2*math.pi*j/sides)*a+math.sin(2*math.pi*j/sides)*b))
 for i in range(count if closed else count-1):
  ni=(i+1)%count
  for j in range(sides):f.append((i*sides+j,i*sides+(j+1)%sides,ni*sides+(j+1)%sides,ni*sides+j))
 if not closed:
  f.extend([tuple(reversed(range(sides))),tuple((count-1)*sides+j for j in range(sides))])
 m.add(v,f,ma)

def beam(m,a,b,r,ma,sides=8,warp=0):
 a=Vector(a); b=Vector(b); pts=[]
 for i in range(7 if warp else 2):
  t=i/(6 if warp else 1); p=a.lerp(b,t)
  if warp:p.x+=warp*math.sin(t*5.4);p.y+=warp*.5*math.sin(t*7)
  pts.append(p)
 tube(m,pts,r,ma,sides)

def box(m,c,s,ma):
 x,y,z=c; a,b,d=(q/2 for q in s)
 v=[(x+sx*a,y+sy*b,z+sz*d) for sz in (-1,1) for sy in (-1,1) for sx in (-1,1)]
 m.add(v,[(2,3,1,0),(5,7,6,4),(1,5,4,0),(6,7,3,2),(4,6,2,0),(3,7,5,1)],ma)

def ribbon(m,pts,w,ma,axis):
 v=[]; f=[]
 for x,y,z in pts:
  if axis=='x':v.extend([(x,y-w/2,z),(x,y+w/2,z)])
  else:v.extend([(x-w/2,y,z),(x+w/2,y,z)])
 for i in range(len(pts)-1):f.append((2*i,2*i+1,2*i+3,2*i+2))
 m.add(v,f,ma)

def lathe(m,prof,ma,seg=40):
 v=[]; f=[]; rings=[]
 for r,z in prof:
  if r==0:
   rings.append([len(v)]);v.append((0,0,z))
  else:
   ring=[]
   for j in range(seg):
    t=2*math.pi*j/seg;ring.append(len(v));v.append((r*math.cos(t),r*math.sin(t),z))
   rings.append(ring)
 for a,b in zip(rings[:-1],rings[1:]):
  for j in range(seg):
   jn=(j+1)%seg
   if len(a)==1:f.append((a[0],b[jn],b[j]))
   elif len(b)==1:f.append((a[j],a[jn],b[0]))
   else:f.append((a[j],a[jn],b[jn],b[j]))
 m.add(v,f,ma)

def merge(m,other,offset):
 n=len(m.v);m.v.extend([(x+offset[0],y+offset[1],z+offset[2]) for x,y,z in other.v])
 m.f.extend([tuple(n+i for i in p) for p in other.f]);m.mi.extend(other.mi)

def stall():
 m=Mesh('PR01_RopeBoundStall')
 for x in (-1.11,1.11):
  for y in (-.38,.38):
   top=2.3 if y<0 else 2.23
   beam(m,(x,y,0),(x,y,top),.055,'wood',10,.018)
   for z in (.29,1.14,1.72):beam(m,(x+.052,y,z),(x+.048,y,z+.11),.011,'lightwood',5)
   # Raised scars and knots interrupt the otherwise straight silhouette.
   for z in (.18,.69,1.42,1.89):
    beam(m,(x+.047,y-.02,z),(x+.049,y+.012,z+.095),.007,'dirt' if z<1 else 'lightwood',5)
   for j in range(3):
    beam(m,(x-.027+j*.025,y+.008,top-.08),(x-.027+j*.025,y+.008,top+.02+random.random()*.035),.007,'lightwood',4)
 for y in (-.38,.38):
  beam(m,(-1.19,y,2.21),(1.19,y,2.21),.03,'bamboo',10)
  for x in np.arange(-1.1,1.11,.31):
   tube(m,[(x+.009*math.cos(t),y+.03*math.sin(t),2.21+.03*math.cos(t)) for t in np.linspace(0,2*math.pi,13)],.0023,'rim',4)
 for x in (-1.11,1.11):beam(m,(x,-.36,2.1),(x,-.46,2.28),.028,'bamboo')
 for z in (.35,.85):
  for y in (-.38,.38):beam(m,(-1.17,y,z-.04),(1.17,y,z-.04),.039,'wood')
  for x in (-1.09,1.09):beam(m,(x,-.42,z-.04),(x,.42,z-.04),.038,'wood')
  for i in range(14):box(m,(0,-.39+i*.06,z),(2.21,.045,.022),'lightwood' if i%5==0 else 'bamboo')
 for x in (-1.11,1.11):
  beam(m,(x,-.38,.13),(x,.38,.78),.028,'wood',7,.008)
  for y,z in ((-.38,.13),(.38,.78)):
   for k in range(4):
    tube(m,[(x+.065*math.cos(t),y+.065*math.sin(t),z+k*.014) for t in np.linspace(0,2*math.pi,17)],.0065,'rope',5)
 for x in (-1.11,1.11):
  for y in (-.38,.38):
   for k in range(8):
    z=2.13+k*.018
    tube(m,[(x+.075*math.cos(t),y+.075*math.sin(t),z+.008*math.sin(t*2)) for t in np.linspace(0,2*math.pi,25)],.0065,'rope',5)
   for sign in (-1,1):
    tube(m,[(x+sign*.048*math.cos(t),y+.069*math.sin(t),2.11+t/(2*math.pi)*.15) for t in np.linspace(0,2*math.pi,25)],.0065,'rope',5)
   for z in (.35,.85):
    for k in range(6):
     tube(m,[(x+.071*math.cos(t),y+.071*math.sin(t),z-.065+k*.017) for t in np.linspace(0,2*math.pi,17)],.0065,'rope',5)
    for sign in (-1,1):
     tube(m,[(x+sign*.063,y-.068,z-.06),(x-sign*.063,y+.068,z+.05)],.0065,'rope',5)
 # tied bunches suspended from the front bamboo crossbar
 for idx,(x,ma) in enumerate(((-.88,'herbgold'),(-.59,'herbgreen'),(-.30,'herbgold'),(0,'herbgreen'),(.30,'herbgreen'),(.59,'herbgold'),(.88,'herbpurple'))):
  beam(m,(x,.38,2.22),(x,.38,1.97),.005,'rope',5)
  for j in range(64):
   angle=j*2.39996;rad=.098*math.sqrt((j+.5)/64)
   length=.46+.13*random.random();spread=.25+.75*random.random()
   pts=[]
   for k in range(4):
    t=k/3;pts.append((x+rad*math.cos(angle)*t*spread,.38+rad*math.sin(angle)*t*spread,1.97-length*t))
   tube(m,pts,.0017,ma,3)
   for k in range(5):
    tt=.28+.17*k;pa=Vector(pts[min(2,int(tt*3))]);pb=Vector(pts[min(3,int(tt*3)+1)])
    px,py,pz=pa.lerp(pb,tt*3-int(tt*3));side=1 if (j+k)%2 else -1
    leaf=.034+.019*random.random()
    m.add([(px,py,pz+.015),(px+side*leaf,py+.009,pz-.009),(px,py,pz-.046),(px-side*.004,py-.006,pz-.01)],[(0,1,2,3)],ma)
  for k in range(4):
   tube(m,[(x+.023*math.cos(t),.38+.023*math.sin(t),1.97+k*.012) for t in np.linspace(0,2*math.pi,17)],.004,'rope',4)
 bottom=min(z for x,y,z in m.v);m.v=[(x,y,z-bottom) for x,y,z in m.v]
 return m.finish()

def tray():
 m=Mesh('PR02_WovenTray');R=.42;step=.024
 for axis in ('x','y'):
  for n in range(-17,18):
   fixed=n*step;lim=math.sqrt(max(0,R*R-fixed*fixed));count=int(lim/step)
   if count<2:continue
   pts=[]
   for j in range(-count,count+1):
    q=j*step;x,y=(q,fixed) if axis=='x' else (fixed,q);rad=math.hypot(x,y)/R
    z=.018+.046*rad*rad+(.004 if (j+n)%2==(0 if axis=='x' else 1) else -.004)
    pts.append((x,y,z))
   ribbon(m,pts,.022,'lightwood' if n%9==0 else 'bamboo',axis)
 for rad,z,r,ma in ((.415,.067,.015,'rim'),(.399,.058,.011,'bamboo')):
  tube(m,[(rad*math.cos(t),rad*math.sin(t),z) for t in np.linspace(0,2*math.pi,145)[:-1]],r,ma,8,True)
 for k in range(42):
  t=2*math.pi*k/42
  tube(m,[((.383+.046*s)*math.cos(t+.022*s),(.383+.046*s)*math.sin(t+.022*s),.055+.022*math.sin(math.pi*s)) for s in np.linspace(0,1,13)],.004,'bamboo',5)
 for k in range(8):
  t=(k+.3)*2*math.pi/8
  tube(m,[(.408*math.cos(t+s*.04),.408*math.sin(t+s*.04),.079) for s in np.linspace(0,1,12)],.002,'dirt',4)
 bottom=min(z for x,y,z in m.v);m.v=[(x,y,z-bottom) for x,y,z in m.v]
 return m.finish()

def addjar(m,h,r,x,y,glazed,lid=False):
 p=[(.47*r,0),(.54*r,.018*h),(.62*r,.065*h),(.83*r,.18*h),(.98*r,.43*h),(.96*r,.61*h),(.79*r,.82*h),(.60*r,.95*h),(.55*r,.98*h),(.67*r,.98*h),(.67*r,h),(.53*r,h),(.53*r,.955*h)]
 q=Mesh('jar')
 if glazed:
  seg=96
  def radius(z):
   for (ra,za),(rb,zb) in zip(p[:-1],p[1:]):
    if za<=z<=zb and zb>za:return ra+(rb-ra)*(z-za)/(zb-za)
   return p[-1][0]
  def seam(t):
   s=.20+.025*math.sin(3*t)+.018*math.sin(7*t+1)
   for center in (.35,1.65,2.7,4.15,5.4):
    d=abs((t-center+math.pi)%(2*math.pi)-math.pi)
    s-=.085*math.exp(-(d/.15)**2)
   return max(.095,s)*h
  rings=[]
  for z in (0,.018*h,.065*h):rings.append([(radius(z),z)]*seg)
  rings.append([(radius(seam(2*math.pi*j/seg)),seam(2*math.pi*j/seg)) for j in range(seg)])
  for z in (.30,.39,.48,.57,.66,.75,.82,.90):
   zz=z*h;rings.append([(radius(zz),zz)]*seg)
  for rr,zz in p[7:]:rings.append([(rr,zz)]*seg)
  # The clay and glaze meet at an uneven, locally dripping boundary.
  verts=[];faces=[];materials=[]
  for ring in rings:
   for j,(rr,zz) in enumerate(ring):
    t=2*math.pi*j/seg;verts.append((rr*math.cos(t),rr*math.sin(t),zz))
  for k in range(len(rings)-1):
   for j in range(seg):
    jn=(j+1)%seg;faces.append((k*seg+j,k*seg+jn,(k+1)*seg+jn,(k+1)*seg+j))
    t=2*math.pi*(j+.5)/seg
    amber=any(abs((t-c-.035*math.sin(k*1.7+c)+math.pi)%(2*math.pi)-math.pi)<(.065+.018*math.sin(k*2+c)) for c in (.35,1.65,2.7,4.15,5.4))
    materials.append('clay' if k<3 else ('amber' if amber and 3<=k<10 else 'glaze'))
  off=len(q.v);q.v.extend(verts);q.f.extend([tuple(off+i for i in f) for f in faces]);q.mi.extend(KEY.index(ma) for ma in materials)
 else:lathe(q,p,'lightclay',48)
 for a in (0,math.pi):
  tube(q,[(r*(.78+.38*math.sin(t))*math.cos(a),r*(.78+.38*math.sin(t))*math.sin(a),h*(.79-.20*t/math.pi)) for t in np.linspace(0,math.pi,25)],.019 if h>.6 else .013,'glaze' if glazed else 'lightclay',7)
 if lid:
  lathe(q,[(0,h*.99),(.52*r,h*.99),(.64*r,h*1.015),(.57*r,h*1.055),(.26*r,h*1.12),(0,h*1.13)],'lightclay')
 merge(m,q,(x,y,0))

def jars():
 m=Mesh('PR03_GlazedJarSet');addjar(m,.75,.265,-.34,0,True);addjar(m,.50,.195,.27,-.12,True);addjar(m,.32,.13,.33,.27,False,True)
 return m.finish()

def sq(t,rx,ry,z):
 c,s=math.cos(t),math.sin(t);n=3.3
 return (rx*math.copysign(abs(c)**(2/n),c),ry*math.copysign(abs(s)**(2/n),s),z)

def basket():
 m=Mesh('PR04_OpenWovenBasket');count=80;levels=22;h=.32
 def xy(t,z,offset=0):
  x,y,_=sq(t,.215+.035*z/h+offset,.18+.03*z/h+offset,z)
  return (x,y,z)
 # Broad horizontal strips, woven alternately over and under the uprights.
 for row in range(levels):
  z=.011+row*.0138;v=[];f=[]
  for j in range(count+1):
   t=2*math.pi*j/count;d=.0025*(1 if (j+row)%2 else -1)
   v.extend((xy(t,z-.0058,d),xy(t,z+.0058,d)))
  for j in range(count):f.append((2*j,2*j+1,2*j+3,2*j+2))
  m.add(v,f,'rim' if row%8==0 else 'bamboo')
 # The 96 uprights leave about 5 mm of daylight between 11 mm strips.
 for j in range(count):
  t=2*math.pi*(j+.5)/count;v=[];f=[]
  for k in range(levels+2):
   z=min(h,.004+k*.0138);d=.0025*(1 if (j+k)%2 else -1)
   v.extend((xy(t-.011/(.45+z*.1),z,d),xy(t+.011/(.45+z*.1),z,d)))
  for k in range(levels+1):f.append((2*k,2*k+1,2*k+3,2*k+2))
  m.add(v,f,'lightwood' if j%13==0 else 'bamboo')
 for z,r in ((.013,.010),(.312,.013),(.323,.014)):
  tube(m,[xy(2*math.pi*j/80,z) for j in range(80)],r,'rim',6,True)
 for axis in ('x','y'):
  for i in range(-13,14):
   pts=[]
   for j in range(-14,15):
    a=j*.015;fixed=i*.015;x,y=(a,fixed) if axis=='x' else (fixed,a)
    if abs(x)<=.205 and abs(y)<=.17:pts.append((x,y,.012+(.003 if (i+j)%2 else -.002)))
   if len(pts)>2:ribbon(m,pts,.012,'bamboo',axis)
 tube(m,[(.249*math.cos(t),0,.32+.20*math.sin(t)) for t in np.linspace(0,math.pi,49)],.011,'rim',8)
 for x in (-.245,.245):
  for k in range(4):tube(m,[(x+.012*math.cos(t),.012*math.sin(t),.29+k*.012) for t in np.linspace(0,2*math.pi,21)],.0035,'rope',5)
 bottom=min(z for x,y,z in m.v);m.v=[(x,y,z-bottom) for x,y,z in m.v]
 return m.finish()

assets={'PR01':stall(),'PR02':tray(),'PR03':jars(),'PR04':basket()}
def tris(ob):return sum(len(p.vertices)-2 for p in ob.data.polygons)
def uv(ob):
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
 bpy.ops.uv.smart_project(island_margin=.008,angle_limit=math.radians(66));bpy.ops.object.mode_set(mode='OBJECT')

scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8
scene.render.bake.margin=8;scene.render.bake.use_clear=True;scene.render.bake.normal_space='TANGENT'
exp={};stats={}
for code,src in assets.items():
 uv(src);imgs={}
 for kind in ('BaseColor','Roughness','Normal'):
  img=bpy.data.images.new('T_'+code+'_'+kind+'_v002',2048,2048,alpha=False)
  img.filepath_raw=os.path.join(OUT,'T_'+code+'_'+kind+'_v002.png');img.file_format='PNG'
  img.colorspace_settings.name='sRGB' if kind=='BaseColor' else 'Non-Color';imgs[kind]=img
  active=[]
  for ma in M.values():
   nd=ma.node_tree.nodes.new('ShaderNodeTexImage');nd.image=img;ma.node_tree.nodes.active=nd;active.append((ma,nd))
  bpy.ops.object.select_all(action='DESELECT');src.select_set(True);bpy.context.view_layer.objects.active=src
  if kind=='BaseColor':bpy.ops.object.bake(type='DIFFUSE',pass_filter={'COLOR'})
  elif kind=='Roughness':bpy.ops.object.bake(type='ROUGHNESS')
  else:bpy.ops.object.bake(type='NORMAL')
  img.save()
  for ma,nd in active:ma.node_tree.nodes.remove(nd)
 baked=bpy.data.materials.new('M_'+code+'_Baked');baked.use_nodes=True
 n=baked.node_tree.nodes;n.clear();l=baked.node_tree.links
 out=n.new('ShaderNodeOutputMaterial');bs=n.new('ShaderNodeBsdfPrincipled');l.new(bs.outputs['BSDF'],out.inputs['Surface'])
 col=n.new('ShaderNodeTexImage');col.image=imgs['BaseColor'];l.new(col.outputs['Color'],bs.inputs['Base Color'])
 rou=n.new('ShaderNodeTexImage');rou.image=imgs['Roughness'];l.new(rou.outputs['Color'],bs.inputs['Roughness'])
 norm=n.new('ShaderNodeTexImage');norm.image=imgs['Normal'];nm=n.new('ShaderNodeNormalMap')
 l.new(norm.outputs['Color'],nm.inputs['Color']);l.new(nm.outputs['Normal'],bs.inputs['Normal'])
 if code=='PR03':bs.inputs['Coat Weight'].default_value=.5;bs.inputs['Coat Roughness'].default_value=.12
 ob=src.copy();ob.data=src.data.copy();scene.collection.objects.link(ob);ob.name=code+'_LOD0'
 ob.data.materials.clear();ob.data.materials.append(baked)
 lod=ob.copy();lod.data=ob.data.copy();scene.collection.objects.link(lod);lod.name=code+'_LOD1'
 bpy.ops.object.select_all(action='DESELECT');lod.select_set(True);bpy.context.view_layer.objects.active=lod
 dec=lod.modifiers.new('Reduce_to_40_percent','DECIMATE');dec.ratio=.4;bpy.ops.object.modifier_apply(modifier=dec.name)
 lod.hide_render=True;lod.hide_set(True);src.hide_render=True;src.hide_set(True)
 exp[code]=(ob,lod);stats[code]={'LOD0':tris(ob),'LOD1':tris(lod),'source':tris(src),'texture_size':2048}
 print('ASSET',code,stats[code],flush=True)

def aim(ob,target):ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=200);ground=bpy.context.object;ground.name='CHECK_GROUND'
ground.data.materials.append(mat('M_check_ground',(.34,.31,.25),(.46,.42,.34),.96,16,.01))
world=bpy.data.worlds.new('A1_pale_blue_sky');scene.world=world;world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs['Color'].default_value=(.52,.67,.84,1);bg.inputs['Strength'].default_value=.8
sd=bpy.data.lights.new('A1_warm_25_degree_sun','SUN');sd.energy=2;sd.color=(1,.8,.6)
sun=bpy.data.objects.new('CHECK_SUN',sd);scene.collection.objects.link(sun);sun.rotation_euler=(math.radians(65),0,math.radians(-35))
cd=bpy.data.cameras.new('CHECK_CAMERA');cam=bpy.data.objects.new('CHECK_CAMERA',cd);scene.collection.objects.link(cam)
scene.camera=cam;cd.type='ORTHO';scene.cycles.samples=64;scene.cycles.use_denoising=True
scene.view_settings.view_transform='AgX';scene.render.image_settings.file_format='PNG';scene.render.resolution_percentage=100

def shot(path,codes,loc,target,scale,w,h,placed=False):
 for code in exp:exp[code][0].hide_render=True
 copies=[]
 if placed:
  for code,pos,tilt in codes:
   cp=exp[code][0].copy();cp.data=exp[code][0].data;scene.collection.objects.link(cp)
   cp.location=pos;cp.rotation_euler[1]=tilt;cp.hide_render=False;copies.append(cp)
 else:
  for code in codes:exp[code][0].hide_render=False
 cam.location=loc;aim(cam,target);cd.ortho_scale=scale
 scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.filepath=path
 bpy.ops.render.render(write_still=True)
 for cp in copies:bpy.data.objects.remove(cp,do_unlink=True)
 if not placed:
  for code in codes:exp[code][0].hide_render=True

for code in assets:
 if code=='PR01':loc=(3.1,4.9,1.4);target=(0,0,1.12);scale=3.3
 elif code=='PR02':loc=(1.6,2.7,1.4);target=(0,0,.02);scale=1.25
 elif code=='PR03':loc=(2,3,1.4);target=(0,0,.38);scale=1.4
 else:loc=(1.6,2.6,1.4);target=(0,0,.33);scale=1.2
 shot(os.path.join(OUT,'check_'+code+'_v002.png'),[code],loc,target,scale,768,768)
placement=[('PR01',(0,0,0),0),('PR02',(-.60,.70,.36),math.radians(71)),('PR03',(1.54,.64,0),0),('PR04',(-1.47,.62,0),0)]
shot(os.path.join(OUT,'check_group_v002.png'),placement,(3.7,5.7,2.7),(0,.05,1),4.55,1100,800,True)
ri=bpy.data.images.load(os.path.join(ROOT,'ref','concept3_right_jars_tray.png'),check_existing=False)
gi=bpy.data.images.load(os.path.join(OUT,'check_group_v002.png'),check_existing=False)
rr=ri.copy();rr.scale(600,800)
a=np.empty(600*800*4,dtype=np.float32);b=np.empty(1100*800*4,dtype=np.float32)
rr.pixels.foreach_get(a);gi.pixels.foreach_get(b)
mix=np.concatenate((a.reshape(800,600,4),b.reshape(800,1100,4)),axis=1).ravel()
ci=bpy.data.images.new('check_compare_v002',1700,800,alpha=True);ci.pixels.foreach_set(mix)
ci.filepath_raw=os.path.join(OUT,'check_compare_v002.png');ci.file_format='PNG';ci.save()
for code,(ob,lod) in exp.items():
 lod.hide_set(False);lod.hide_render=False
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);lod.select_set(True);bpy.context.view_layer.objects.active=ob
 bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,code+'_MarketProp_v002.glb'),export_format='GLB',use_selection=True,export_image_format='AUTO',export_materials='EXPORT',export_normals=True,export_tangents=False,export_apply=True)
 lod.hide_set(True);lod.hide_render=True;ob.hide_render=False
bpy.ops.object.select_all(action='DESELECT');scene.render.filepath='//out/check_group_v002.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'A1_MarketProps_v002.blend'))
with open(os.path.join(OUT,'stats_v002.json'),'w',encoding='utf-8') as f:json.dump(stats,f,indent=2)
print('DONE',json.dumps(stats),flush=True)
