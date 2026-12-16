"""A1 market props. Blender 5.2 background script."""
import bpy, math, random, os, json
from mathutils import Vector
import numpy as np
ROOT=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(ROOT,'out')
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
 'wood':mat('M_old_peeling_wood',(.17,.10,.055),(.45,.29,.15),.8,8,.03),
 'lightwood':mat('M_exposed_wood',(.38,.23,.11),(.7,.51,.28),.83,12,.018),
 'bamboo':mat('M_aged_bamboo',(.29,.19,.075),(.67,.46,.20),.76,14,.009),
 'rim':mat('M_dark_bamboo',(.23,.15,.065),(.52,.35,.14),.8,19,.011),
 'rope':mat('M_hemp_rope',(.42,.29,.14),(.68,.52,.29),.89,33,.007),
 'glaze':mat('M_uneven_glaze',(.045,.022,.012),(.21,.10,.04),.25,8,.006,.32),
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
   beam(m,(x,y,0),(x,y,2.3 if y<0 else 2.18),.058,'wood',10,.018)
   for z in (.29,1.14,1.72):beam(m,(x+.052,y,z),(x+.048,y,z+.11),.011,'lightwood',5)
 for y in (-.38,.38):beam(m,(-1.19,y,2.23),(1.19,y,2.23),.035,'bamboo',10)
 for x in (-1.11,1.11):beam(m,(x,-.36,2.1),(x,-.46,2.28),.028,'bamboo')
 for z in (.35,.85):
  for y in (-.38,.38):beam(m,(-1.17,y,z-.04),(1.17,y,z-.04),.03,'wood')
  for x in (-1.09,1.09):beam(m,(x,-.42,z-.04),(x,.42,z-.04),.027,'bamboo')
  for i in range(14):box(m,(0,-.39+i*.06,z),(2.21,.045,.022),'lightwood' if i%5==0 else 'bamboo')
 for x in (-1.11,1.11):
  for y in (-.38,.38):
   for k in range(5):
    z=2.145+k*.019
    tube(m,[(x+.072*math.cos(t),y+.072*math.sin(t),z+.008*math.sin(t*2)) for t in np.linspace(0,2*math.pi,33)],.007,'rope',5)
   for sign in (-1,1):
    tube(m,[(x+sign*.048*math.cos(t),y+.068*math.sin(t),2.11+t/(2*math.pi)*.15) for t in np.linspace(0,2*math.pi,33)],.006,'rope',5)
   for z in (.35,.85):
    for k in range(3):
     tube(m,[(x+.067*math.cos(t),y+.067*math.sin(t),z-.06+k*.018) for t in np.linspace(0,2*math.pi,25)],.005,'rope',5)
 # tied bunches suspended from the front bamboo crossbar
 for idx,(x,ma) in enumerate(((-.75,'herbgold'),(-.27,'herbgreen'),(.23,'herbgreen'),(.71,'herbpurple'))):
  beam(m,(x,.38,2.25),(x,.38,1.99),.004,'rope',5)
  for j in range(20):
   off=(j-9.5)*.009
   length=.34+.08*random.random()
   pts=[]
   for k in range(8):
    t=k/7; pts.append((x+off*(.3+t)+.015*math.sin(j*2+t*5)*t,.38+.035*math.sin(j*3)*t,1.98-length*t))
   tube(m,pts,.0027,ma,4)
   for k in (2,4,6):
    px,py,pz=pts[k];side=1 if (j+k)%2 else -1
    m.add([(px,py,pz+.018),(px+side*.023,py,pz),(px,py,pz-.027),(px-side*.004,py,pz)],[(0,1,2,3)],ma)
  for k in range(3):
   tube(m,[(x+.02*math.cos(t),.38+.02*math.sin(t),1.98+k*.011) for t in np.linspace(0,2*math.pi,17)],.0035,'rope',4)
 bottom=min(z for x,y,z in m.v);m.v=[(x,y,z-bottom) for x,y,z in m.v]
 return m.finish()

def tray():
 m=Mesh('PR02_WovenTray');R=.42;step=.014
 for axis in ('x','y'):
  for n in range(-29,30):
   fixed=n*step;lim=math.sqrt(max(0,R*R-fixed*fixed));count=int(lim/step)
   if count<2:continue
   pts=[]
   for j in range(-count,count+1):
    q=j*step;x,y=(q,fixed) if axis=='x' else (fixed,q);rad=math.hypot(x,y)/R
    z=.018+.046*rad*rad+(.003 if (j+n)%2==(0 if axis=='x' else 1) else -.003)
    pts.append((x,y,z))
   ribbon(m,pts,.0108,'lightwood' if n%10==0 else 'bamboo',axis)
 for rad,z,r,ma in ((.415,.067,.013,'rim'),(.399,.058,.008,'bamboo')):
  tube(m,[(rad*math.cos(t),rad*math.sin(t),z) for t in np.linspace(0,2*math.pi,145)[:-1]],r,ma,8,True)
 for k in range(32):
  t=2*math.pi*k/32
  tube(m,[((.387+.038*s)*math.cos(t+.018*s),(.387+.038*s)*math.sin(t+.018*s),.055+.019*math.sin(math.pi*s)) for s in np.linspace(0,1,17)],.0034,'rope',5)
 for k in range(8):
  t=(k+.3)*2*math.pi/8
  tube(m,[(.408*math.cos(t+s*.04),.408*math.sin(t+s*.04),.079) for s in np.linspace(0,1,12)],.002,'dirt',4)
 bottom=min(z for x,y,z in m.v);m.v=[(x,y,z-bottom) for x,y,z in m.v]
 return m.finish()

def addjar(m,h,r,x,y,glazed,lid=False):
 p=[(.47*r,0),(.54*r,.018*h),(.62*r,.065*h),(.83*r,.18*h),(.98*r,.43*h),(.96*r,.61*h),(.79*r,.82*h),(.60*r,.95*h),(.55*r,.98*h),(.67*r,.98*h),(.67*r,h),(.53*r,h),(.53*r,.955*h)]
 q=Mesh('jar');lathe(q,p[:4],'clay' if glazed else 'lightclay')
 lathe(q,p[3:],'glaze' if glazed else 'lightclay')
 for a in (0,math.pi):
  tube(q,[(r*(.76+.22*math.sin(t))*math.cos(a),r*(.76+.22*math.sin(t))*math.sin(a),h*(.78-.22*t/math.pi)) for t in np.linspace(0,math.pi,25)],.018 if h>.6 else .013,'glaze' if glazed else 'lightclay',7)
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
 m=Mesh('PR04_OpenWovenBasket');count=32;levels=14
 for row in range(levels):
  z=.026+row*.026
  pts=[sq(2*math.pi*j/count,(.19+.027*z/.4)*(1+.011*(1 if (j+row)%2 else -1)),(.155+.025*z/.4)*(1+.011*(1 if (j+row)%2 else -1)),z) for j in range(count+1)]
  tube(m,pts,.0042,'rim' if row%5==0 else 'bamboo',4)
 for j in range(count):
  t=2*math.pi*j/count;pts=[]
  for k in range(levels+1):
   z=.015+k*.025;f=1+.014*(1 if (k+j)%2 else -1)
   pts.append(sq(t,(.19+.027*z/.4)*f,(.155+.025*z/.4)*f,z))
  tube(m,pts,.0049,'lightwood' if j%7==0 else 'bamboo',4)
 for z,r in ((.025,.009),(.39,.011),(.4,.011)):
  tube(m,[sq(2*math.pi*j/64,.19+.027*z/.4,.155+.025*z/.4,z) for j in range(64)],r,'rim',6,True)
 for axis in ('x','y'):
  for i in range(-11,12):
   pts=[]
   for j in range(-11,12):
    a=j*.016;fixed=i*.015;x,y=(a,fixed) if axis=='x' else (fixed,a)
    if abs(x)<=.18 and abs(y)<=.15:pts.append((x,y,.016+(.003 if (i+j)%2 else -.002)))
   if len(pts)>2:ribbon(m,pts,.011,'bamboo',axis)
 tube(m,[(.217*math.cos(t),0,.40+.25*math.sin(t)) for t in np.linspace(0,math.pi,61)],.011,'rim',9)
 for x in (-.21,.21):
  for k in range(4):tube(m,[(x+.012*math.cos(t),.012*math.sin(t),.36+k*.014) for t in np.linspace(0,2*math.pi,25)],.0035,'rope',5)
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
  img=bpy.data.images.new('T_'+code+'_'+kind,2048,2048,alpha=False)
  img.filepath_raw=os.path.join(OUT,'T_'+code+'_'+kind+'.png');img.file_format='PNG'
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
 if code=='PR03':bs.inputs['Coat Weight'].default_value=.3;bs.inputs['Coat Roughness'].default_value=.19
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
 shot(os.path.join(OUT,'check_'+code+'.png'),[code],loc,target,scale,768,768)
placement=[('PR01',(0,0,0),0),('PR02',(-.60,.70,.36),math.radians(71)),('PR03',(1.54,.64,0),0),('PR04',(-1.47,.62,0),0)]
shot(os.path.join(OUT,'check_group.png'),placement,(3.7,5.7,2.7),(0,.05,1),4.55,1100,800,True)
ri=bpy.data.images.load(os.path.join(ROOT,'ref','concept3_right_jars_tray.png'),check_existing=False)
gi=bpy.data.images.load(os.path.join(OUT,'check_group.png'),check_existing=False)
rr=ri.copy();rr.scale(600,800)
a=np.empty(600*800*4,dtype=np.float32);b=np.empty(1100*800*4,dtype=np.float32)
rr.pixels.foreach_get(a);gi.pixels.foreach_get(b)
mix=np.concatenate((a.reshape(800,600,4),b.reshape(800,1100,4)),axis=1).ravel()
ci=bpy.data.images.new('check_compare',1700,800,alpha=True);ci.pixels.foreach_set(mix)
ci.filepath_raw=os.path.join(OUT,'check_compare.png');ci.file_format='PNG';ci.save()
for code,(ob,lod) in exp.items():
 lod.hide_set(False);lod.hide_render=False
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);lod.select_set(True);bpy.context.view_layer.objects.active=ob
 bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,code+'_MarketProp_v001.glb'),export_format='GLB',use_selection=True,export_image_format='AUTO',export_materials='EXPORT',export_normals=True,export_tangents=False,export_apply=True)
 lod.hide_set(True);lod.hide_render=True;ob.hide_render=False
bpy.ops.object.select_all(action='DESELECT');scene.render.filepath='//out/check_group.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'A1_MarketProps_v001.blend'))
with open(os.path.join(OUT,'stats.json'),'w',encoding='utf-8') as f:json.dump(stats,f,indent=2)
print('DONE',json.dumps(stats),flush=True)
