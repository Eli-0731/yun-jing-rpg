"""A1 market batch 2; run in Blender 5.2 background mode."""
import bpy, math, random, os, json
from mathutils import Vector
import numpy as np

ROOT=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(ROOT,'out')
os.makedirs(OUT,exist_ok=True)
random.seed(2506)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
sc=bpy.context.scene
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1

def material(name,c1,c2,rough,scale,bump=0,weave=False):
 m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
 o=n.new('ShaderNodeOutputMaterial');p=n.new('ShaderNodeBsdfPrincipled');l.new(p.outputs['BSDF'],o.inputs['Surface'])
 tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=scale;tex.inputs['Detail'].default_value=4;tex.inputs['Roughness'].default_value=.7
 ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(*c1,1)
 ramp.color_ramp.elements[1].position=.83;ramp.color_ramp.elements[1].color=(*c2,1)
 l.new(tex.outputs['Fac'],ramp.inputs['Fac']);l.new(ramp.outputs['Color'],p.inputs['Base Color'])
 rr=n.new('ShaderNodeMapRange');rr.inputs['From Min'].default_value=.1;rr.inputs['From Max'].default_value=.9
 rr.inputs['To Min'].default_value=max(0,rough-.12);rr.inputs['To Max'].default_value=min(1,rough+.1)
 l.new(tex.outputs['Fac'],rr.inputs['Value']);l.new(rr.outputs['Result'],p.inputs['Roughness'])
 if bump:
  bu=n.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.5;bu.inputs['Distance'].default_value=bump
  if weave:
   co=n.new('ShaderNodeTexCoord');v=n.new('ShaderNodeVectorMath');v.operation='SCALE';v.inputs[3].default_value=270
   l.new(co.outputs['Generated'],v.inputs[0]);br=n.new('ShaderNodeTexBrick');br.inputs['Scale'].default_value=1
   br.inputs['Mortar Size'].default_value=.16;br.inputs['Mortar Smooth'].default_value=.04
   l.new(v.outputs['Vector'],br.inputs['Vector']);l.new(br.outputs['Fac'],bu.inputs['Height'])
  else:l.new(tex.outputs['Fac'],bu.inputs['Height'])
  l.new(bu.outputs['Normal'],p.inputs['Normal'])
 return m

M={
 'sack':material('M_B2_hemp',(.46,.31,.12),(.78,.57,.27),.94,7,.0035,True),
 'sack_dirty':material('M_B2_muddy_hemp',(.19,.13,.065),(.39,.27,.12),.98,22,.004,True),
 'sack_rim':material('M_B2_folded_hemp',(.51,.34,.14),(.82,.62,.34),.91,14,.0035,True),
 'grain':material('M_B2_grain',(.48,.30,.08),(.82,.61,.19),.84,70,.001),
 'soy':material('M_B2_soybean',(.43,.30,.12),(.77,.58,.28),.69,58,.0008),
 'red':material('M_B2_redbean',(.24,.035,.018),(.54,.10,.055),.53,55,.0008),
 'wood':material('M_B2_weathered_wood',(.22,.13,.065),(.48,.31,.15),.88,16,.009),
 'wood_light':material('M_B2_worn_edges',(.40,.25,.105),(.66,.44,.21),.83,19,.006),
 'wood_dark':material('M_B2_rainstained_wood',(.13,.085,.045),(.30,.19,.085),.95,22,.008),
 'cloth':material('M_B2_ochre_valance',(.59,.39,.17),(.88,.68,.34),.93,13,.003,True),
 'mud':material('M_B2_post_mud',(.18,.14,.095),(.35,.28,.18),.99,26,.01),
}
KEY=list(M)
class Mesh:
 def __init__(self,name):self.name=name;self.v=[];self.f=[];self.mi=[]
 def add(self,v,f,ma):
  off=len(self.v);self.v.extend(v);self.f.extend([tuple(off+i for i in face) for face in f]);self.mi.extend([KEY.index(ma)]*len(f))
 def finish(self):
  me=bpy.data.meshes.new(self.name);me.from_pydata(self.v,[],self.f);me.update()
  ob=bpy.data.objects.new(self.name+'_SOURCE',me);sc.collection.objects.link(ob)
  for k in KEY:me.materials.append(M[k])
  for poly,idx in zip(me.polygons,self.mi):poly.material_index=idx;poly.use_smooth=len(poly.vertices)>3
  return ob

def box(m,c,s,ma):
 x,y,z=c;a,b,d=[q/2 for q in s]
 v=[(x+sx*a,y+sy*b,z+sz*d) for sz in (-1,1) for sy in (-1,1) for sx in (-1,1)]
 m.add(v,[(2,3,1,0),(5,7,6,4),(1,5,4,0),(6,7,3,2),(4,6,2,0),(3,7,5,1)],ma)

def tube(m,pts,r,ma,sides=6,closed=False):
 pts=[Vector(p) for p in pts];N=len(pts);v=[];f=[]
 for i,p in enumerate(pts):
  t=(pts[(i+1)%N]-pts[(i-1)%N]).normalized() if closed else (pts[min(i+1,N-1)]-pts[max(0,i-1)]).normalized()
  ref=Vector((0,0,1)) if abs(t.z)<.9 else Vector((0,1,0));a=t.cross(ref).normalized();b=t.cross(a).normalized()
  for j in range(sides):v.append(p+r*(math.cos(j*2*math.pi/sides)*a+math.sin(j*2*math.pi/sides)*b))
 for i in range(N if closed else N-1):
  ni=(i+1)%N
  for j in range(sides):f.append((i*sides+j,i*sides+(j+1)%sides,ni*sides+(j+1)%sides,ni*sides+j))
 if not closed:f.extend([tuple(reversed(range(sides))),tuple((N-1)*sides+j for j in range(sides))])
 m.add(v,f,ma)

SACK_TRIS={}
def sack(m,x,y,h,d,kind,seed):
 first=len(m.f);rng=random.Random(seed);n=48;r=d/2/1.14
 # Gathered fabric: heavy foot, full belly, narrow neck, with two overlapping wrinkle frequencies.
 profile=[(0,.94),(.025,1.18),(.05,1.23),(.085,1.25),(.18,1.21),(.33,1.25),(.50,1.26),(.67,1.16),(.80,1.04),(.89,.88),(.94,.89),(.99,.99),(1,1.04),(.975,1.07),(.94,1.05),(.90,.93)]
 v=[];f=[]
 for k,(zz,fac) in enumerate(profile):
  for j in range(n):
   a=2*math.pi*j/n;wr=.065*math.sin(7*a+seed+zz*2.4)+.032*math.sin(13*a+zz*13)+.014*math.sin(23*a+zz*35)
   rad=r*(fac+wr*(.25+.75*math.sin(math.pi*zz)))
   shift=.013*math.sin(zz*5+seed)
   v.append((x+shift+rad*math.cos(a),y+.012*math.cos(zz*7+seed)+rad*math.sin(a),h*zz+.004*math.sin(5*a+seed)*zz))
 for k in range(len(profile)-1):
  for j in range(n):f.append((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j))
 f.append(tuple(reversed(range(n))))
 old=len(m.mi);m.add(v,f,'sack')
 for k in range(len(profile)-1):
  if k<3:
   for j in range(n):
    if k<2 or (j*13+seed)%7<3:m.mi[old+k*n+j]=KEY.index('sack_dirty')
 # Rolled lip is a substantial soft torus, twice around the mouth.
 for z,rad in ((.947,r*.99),(.993,r*1.045)):
  tube(m,[(x+rad*math.cos(a),y+rad*math.sin(a),h*z+.007*math.sin(4*a+seed)) for a in np.linspace(0,2*math.pi,97)[:-1]],.017,'sack_rim',8,True)
 # Visible inner wall and a small mounded fill.
 grainbase=h*.887;gradr=r*.86
 vv=[];ff=[]
 for k in range(6):
  rr=gradr*(1-.94*k/5);z=grainbase+.075*(1-(rr/gradr)**2)
  for j in range(n):
   a=2*math.pi*j/n;vv.append((x+rr*math.cos(a),y+rr*math.sin(a),z+.005*math.sin(j*2.7+k)))
 for k in range(5):
  for j in range(n):ff.append((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j))
 ff.append(tuple(5*n+j for j in range(n)))
 m.add(vv,ff,kind)
 # Low-poly individual kernels/beans sit on the mounded surface.
 count=130 if kind=='grain' else 100
 for i in range(count):
  a=rng.random()*2*math.pi;rr=gradr*math.sqrt(rng.random())*.96
  px=x+rr*math.cos(a);py=y+rr*math.sin(a);pz=grainbase+.075*(1-(rr/gradr)**2)+.003
  sx=(.0065 if kind=='grain' else .010)*(0.7+.6*rng.random());sy=sx*(1.3 if kind=='grain' else 1.0)
  sz=sx*(.55 if kind=='grain' else .72);angle=rng.random()*6.28
  bx=math.cos(angle);by=math.sin(angle)
  verts=[(px,py,pz+sz),(px+sx*bx,py+sx*by,pz),(px-sx*bx,py-sx*by,pz),(px-sy*by,py+sy*bx,pz),(px+sy*by,py-sy*bx,pz),(px,py,pz-sz*.4)]
  faces=[(0,1,3),(0,3,2),(0,2,4),(0,4,1),(5,3,1),(5,2,3),(5,4,2),(5,1,4)]
  m.add(verts,faces,kind)
 # A few short fibres at the foot, without artificial full-height seam lines.
 for q in range(22):
  a=rng.random()*6.28;rr=r*(1.10+rng.random()*.08);z=.02+rng.random()*.10
  tube(m,[(x+rr*math.cos(a),y+rr*math.sin(a),h*z),(x+(rr+.01)*math.cos(a+.05),y+(rr+.01)*math.sin(a+.05),h*(z+.018))],.0009,'sack_rim',3)
 SACK_TRIS[kind]=sum(len(face)-2 for face in m.f[first:])

def sacks():
 m=Mesh('PR05_OpenSackSet')
 sack(m,-.35,-.045,.53,.36,'grain',4)
 sack(m,.07,.055,.43,.32,'soy',9)
 sack(m,.39,-.075,.36,.28,'red',17)
 # Recenter the group while retaining each foot at z=0.
 mid=(max(v[0] for v in m.v)+min(v[0] for v in m.v))/2
 m.v=[(x-mid,y,z) for x,y,z in m.v]
 return m.finish()

def board(m,x,width,front,rear,frontz,rearz,ma,seed):
 rng=random.Random(seed);th=.02
 fy=front+rng.uniform(-.012,.012);ry=rear+rng.uniform(-.012,.012)
 # Simple board volume, edge variation appears at the exposed ends.
 v=[(x-width/2,fy,frontz),(x+width/2,fy,frontz),(x+width/2,ry,rearz),(x-width/2,ry,rearz),
    (x-width/2,fy,frontz-th),(x+width/2,fy,frontz-th),(x+width/2,ry,rearz-th),(x-width/2,ry,rearz-th)]
 m.add(v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(7,6,2,3),(4,7,3,0),(2,6,5,1)],ma)
 # Raised cracks and rain streaks run along the pitch.
 for q in range(rng.randint(1,3)):
  dx=rng.uniform(-width*.35,width*.35);t=rng.uniform(.08,.6)
  tube(m,[(x+dx,fy+(ry-fy)*t,frontz+(rearz-frontz)*t+.002),
          (x+dx+rng.uniform(-.009,.009),fy+(ry-fy)*(t+.23),frontz+(rearz-frontz)*(t+.23)+.002)],.0018,'wood_dark',3)

def stall():
 m=Mesh('PR06_TimberRoofStall')
 # The front is +Y; front posts 2.2 m, rear posts 2.5 m.
 for x in (-1.23,1.23):
  for y in (-.73,.73):
   top=2.5 if y<0 else 2.2
   box(m,(x,y,top/2),(.11,.11,top),'wood')
   box(m,(x,y,.13),(.115,.115,.26),'mud')
   for k in range(3):
    zz=.32+k*.45+(1 if x>0 else 0)*.07
    box(m,(x+.057,y,zz),(.004,.018,.18),'wood_light')
 # Transverse supports, counter apron and bracing.
 for y,z in ((-.73,2.43),(.73,2.13)):
  box(m,(0,y,z),(2.58,.09,.11),'wood_dark')
 for x in (-1.23,1.23):
  box(m,(x,0,.76),(.065,1.48,.08),'wood')
  # narrow inset diagonal braces visually support the canopy
  tube(m,[(x,-.73,1.91),(x,-.40,2.42)],.028,'wood',5)
  tube(m,[(x,.73,1.72),(x,.39,2.15)],.028,'wood',5)
 # Roof: old separate boards 15-25 cm wide, visible gaps and uneven projection.
 widths=[.185,.207,.192,.214,.196,.207,.182,.211,.195,.207,.186,.207]
 pitch=2.6/12
 for i,w in enumerate(widths):
  x=-1.3+(i+.5)*pitch
  board(m,x,w,.77,-.77,2.20,2.50,'wood_light' if i in (2,8) else 'wood',90+i)
 # Counter with a clear, empty top and a broad front skirt.
 for i in range(10):
  box(m,(-1.17+i*.26,.19,.84),(.245,1.05,.035),'wood_light' if i in (3,7) else 'wood')
 box(m,(0,.715,.69),(2.4,.04,.28),'wood_dark')
 for x in (-1.14,0,1.14):box(m,(x,.68,.46),(.075,.08,.71),'wood')
 for x in (-1.13,1.13):box(m,(x,.20,.43),(.08,1.01,.07),'wood_dark')
 # Two shelves against rear columns, with slatted surfaces.
 for z in (1.17,1.57):
  for y in (-.67,-.29):box(m,(0,y,z-.045),(2.36,.055,.075),'wood_dark')
  for i in range(10):box(m,(-1.10+i*.245,-.48,z),(.224,.48,.025),'wood')
  for x in (-1.10,1.10):box(m,(x,-.48,z-.15),(.06,.06,.32),'wood')
 # Short cloth valance hangs from the front edge with irregular lower hem.
 n=48;v=[];f=[]
 for row in range(4):
  t=row/3
  for j in range(n+1):
   x=-1.26+2.52*j/n
   bottom=.20+.035*math.sin(j*.67)+.018*math.sin(j*1.91)+(.035 if j%11==0 else 0)
   z=2.17-bottom*t+.012*math.sin(j*.39)*t
   y=.80+.008*math.sin(j*.72)*t+.006*math.sin(t*math.pi)
   v.append((x,y,z))
 for row in range(3):
  for j in range(n):
   a=row*(n+1)+j;f.append((a,a+1,a+n+2,a+n+1))
 m.add(v,f,'cloth')
 # Hem stitching and softly dangling corners.
 for side in (-1,1):
  tube(m,[(side*1.24,.80,2.17),(side*1.235,.81,1.91)],.003,'cloth',4)
 return m.finish()

assets={'PR05':sacks(),'PR06':stall()}

def tris(ob):return sum(len(p.vertices)-2 for p in ob.data.polygons)
def uv(ob):
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
 bpy.ops.uv.smart_project(island_margin=.003,angle_limit=math.radians(66))
 bpy.ops.object.mode_set(mode='OBJECT')

sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=8
sc.render.bake.margin=12;sc.render.bake.use_clear=True;sc.render.bake.normal_space='TANGENT'
exports={};stats={}
for code,src in assets.items():
 uv(src);imgs={}
 for kind in ('BaseColor','Roughness','Normal'):
  img=bpy.data.images.new('T_'+code+'_'+kind+'_v001',2048,2048,alpha=False)
  img.filepath_raw=os.path.join(OUT,'T_'+code+'_'+kind+'_v001.png');img.file_format='PNG'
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
 o=n.new('ShaderNodeOutputMaterial');p=n.new('ShaderNodeBsdfPrincipled');l.new(p.outputs['BSDF'],o.inputs['Surface'])
 c=n.new('ShaderNodeTexImage');c.image=imgs['BaseColor'];l.new(c.outputs['Color'],p.inputs['Base Color'])
 r=n.new('ShaderNodeTexImage');r.image=imgs['Roughness'];l.new(r.outputs['Color'],p.inputs['Roughness'])
 no=n.new('ShaderNodeTexImage');no.image=imgs['Normal'];nn=n.new('ShaderNodeNormalMap');l.new(no.outputs['Color'],nn.inputs['Color']);l.new(nn.outputs['Normal'],p.inputs['Normal'])
 ob=src.copy();ob.data=src.data.copy();sc.collection.objects.link(ob);ob.name=code+'_LOD0';ob.data.materials.clear();ob.data.materials.append(baked)
 lod=ob.copy();lod.data=ob.data.copy();sc.collection.objects.link(lod);lod.name=code+'_LOD1'
 bpy.ops.object.select_all(action='DESELECT');lod.select_set(True);bpy.context.view_layer.objects.active=lod
 dec=lod.modifiers.new('Reduce_to_40pct','DECIMATE');dec.ratio=.4;bpy.ops.object.modifier_apply(modifier=dec.name)
 import bmesh
 bm=bmesh.new();bm.from_mesh(lod.data)
 bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.000001)
 bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=.000001)
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
 bm.to_mesh(lod.data);bm.free();lod.data.update()
 src.hide_render=True;src.hide_set(True);lod.hide_render=True;lod.hide_set(True)
 exports[code]=(ob,lod)
 stats[code]={'lod0_tris':tris(ob),'lod1_tris':tris(lod),'lod_ratio':round(tris(lod)/tris(ob),3),
              'dimensions_m':[round(v,3) for v in ob.dimensions], 'source_objects':1}
 if code=='PR05':stats[code]['sack_lod0_tris']=SACK_TRIS
 print('VALID',code,'LOD0',ob.data.validate(verbose=True),'LOD1',lod.data.validate(verbose=True),flush=True)
 print('BAKED',code,stats[code],flush=True)

# Review setup: warm low sun, pale blue sky and 64 sample Cycles / AgX.
world=bpy.data.worlds.new('A1_PaleBlueSky');sc.world=world;world.use_nodes=True
bg=world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.59,.72,.88,1);bg.inputs['Strength'].default_value=.8
sun_data=bpy.data.lights.new('A1_WarmSun','SUN');sun=bpy.data.objects.new('A1_WarmSun',sun_data);sc.collection.objects.link(sun)
sun_data.color=(1,.8,.6);sun_data.energy=2.3;sun.rotation_euler=(math.radians(65),math.radians(-22),math.radians(-32))
ground=bpy.data.materials.new('M_review_ground');ground.diffuse_color=(.33,.29,.23,1)
bpy.ops.mesh.primitive_plane_add(size=200);plane=bpy.context.object;plane.name='REVIEW_GROUND';plane.data.materials.append(ground)
camdata=bpy.data.cameras.new('CHECK_CAMERA');cam=bpy.data.objects.new('CHECK_CAMERA',camdata);sc.collection.objects.link(cam);sc.camera=cam
camdata.type='ORTHO';sc.cycles.samples=64;sc.cycles.use_denoising=True
sc.view_settings.view_transform='AgX';sc.render.image_settings.file_format='PNG';sc.render.resolution_percentage=100
def aim(ob,target):ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
def shot(name,visible,loc,target,scale,w=1000,h=800):
 for code,(ob,lod) in exports.items():ob.hide_render=code not in visible
 cam.location=loc;aim(cam,target);camdata.ortho_scale=scale
 sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.filepath=os.path.join(OUT,name)
 bpy.ops.render.render(write_still=True)

shot('check_PR05.png',['PR05'],(1.6,2.2,1.4),(0,0,.30),1.5,1000,800)
shot('check_PR06.png',['PR06'],(4.1,5.8,3.3),(0,0,1.25),3.7,1200,900)
for code,(ob,lod) in exports.items():
 lod.hide_set(False);lod.hide_render=False
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);lod.select_set(True);bpy.context.view_layer.objects.active=ob
 bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,code+'_MarketProp_v001.glb'),export_format='GLB',use_selection=True,
  export_image_format='AUTO',export_materials='EXPORT',export_normals=True,export_apply=True)
 lod.hide_set(True);lod.hide_render=True;ob.hide_render=False

# Comparison: concept detail left, rendered asset on right. Blender reads and saves the pixels.
def compare(outpath):
 w=900;h=700
 def fit(path):
  im=bpy.data.images.load(path,check_existing=False)
  src=np.array(im.pixels[:],dtype=np.float32).reshape(im.size[1],im.size[0],4)
  ratio=min(w/im.size[0],h/im.size[1]);nw=int(im.size[0]*ratio);nh=int(im.size[1]*ratio)
  xi=np.minimum((np.arange(nw)*im.size[0]/nw).astype(int),im.size[0]-1)
  yi=np.minimum((np.arange(nh)*im.size[1]/nh).astype(int),im.size[1]-1)
  tile=np.ones((h,w,4),dtype=np.float32)*.1;tile[:,:,3]=1
  tile[(h-nh)//2:(h-nh)//2+nh,(w-nw)//2:(w-nw)//2+nw,:]=src[yi[:,None],xi[None,:],:]
  return tile
 row1=np.concatenate((fit(os.path.join(ROOT,'ref','concept3_left_stall.png')),fit(os.path.join(OUT,'check_PR05.png'))),axis=1)
 row2=np.concatenate((fit(os.path.join(ROOT,'ref','concept3_back_stalls.png')),fit(os.path.join(OUT,'check_PR06.png'))),axis=1)
 arr=np.concatenate((row2,row1),axis=0)
 out=bpy.data.images.new('check_compare_b2',w*2,h*2,alpha=True)
 out.pixels.foreach_set(arr.astype(np.float32).ravel());out.filepath_raw=outpath;out.file_format='PNG';out.save()
compare(os.path.join(OUT,'check_compare_b2.png'))
for code,(ob,lod) in exports.items():
 ob.hide_render=False;lod.hide_render=True;lod.hide_set(True)
bpy.ops.object.select_all(action='DESELECT')
sc.render.filepath='//out/check_PR06.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'A1_MarketProps_B2_v001.blend'))
with open(os.path.join(OUT,'stats_b2.json'),'w',encoding='utf-8') as f:json.dump(stats,f,ensure_ascii=False,indent=2)
print('DONE',json.dumps(stats),flush=True)
