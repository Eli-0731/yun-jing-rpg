"""Rebuild PR01 only from the approved v002 scene. Run with Blender 5.2 -b v002.blend -P this file."""
import bpy, math, random, os, json, ast, struct
from mathutils import Vector
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'out')
random.seed(303)
scene = bpy.context.scene

# Reuse the proven mesh builders without executing the v002 asset pipeline.
tree = ast.parse(open(os.path.join(ROOT, 'a1_props_v002.py'), encoding='utf-8').read())
wanted = {'Mesh', 'tube', 'beam', 'box', 'ribbon', 'mat'}
code = ast.Module(body=[n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in wanted], type_ignores=[])
exec(compile(code, 'v002_mesh_helpers', 'exec'))
names = {'wood':'M_old_peeling_wood', 'lightwood':'M_exposed_wood', 'bamboo':'M_aged_bamboo',
         'rim':'M_dark_bamboo', 'rope':'M_hemp_rope', 'glaze':'M_uneven_glaze',
         'amber':'M_amber_run_glaze', 'clay':'M_exposed_clay', 'lightclay':'M_unglazed_clay',
         'herbgreen':'M_dried_green_herbs', 'herbgold':'M_dried_gold_herbs',
         'herbpurple':'M_dried_purple_herbs', 'dirt':'M_old_stains'}
M = {k:bpy.data.materials[v] for k,v in names.items()}
M['wood'] = mat('M_PR01_v003_weathered_wood', (.12,.085,.05),(.31,.22,.12),.91,12,.038)
M['lightwood'] = mat('M_PR01_v003_exposed_wood',(.38,.25,.12),(.66,.46,.24),.85,18,.018)
M['rope'] = mat('M_PR01_v003_light_hemp_B89A6A',(.42,.30,.16),(.64,.47,.29),.94,31,.005)
M['herbgreen'] = mat('M_PR01_v003_dried_green',(.32,.35,.12),(.49,.51,.20),.94,18,.003)
M['herbgold'] = mat('M_PR01_v003_dried_gold',(.53,.40,.19),(.71,.56,.29),.95,18,.003)
M['herbpurple'] = mat('M_PR01_v003_lavender',(.40,.25,.47),(.58,.39,.64),.93,20,.002)
KEY = list(M)

for n in ('PR01_LOD0','PR01_LOD1','PR01_RopeBoundStall_SOURCE'):
    ob = bpy.data.objects.get(n)
    if ob: bpy.data.objects.remove(ob, do_unlink=True)

m = Mesh('PR01_RopeBoundStall_v003')

def post(x,y,h,seed):
    """One closed, bent log; exposed bark and mud replace faces, with no overlay faces."""
    sides=12; rings=16; verts=[]; faces=[]; mats=[]
    for i in range(rings+1):
        t=i/rings; z=h*t
        cx=x+.020*math.sin(t*2.5+seed)+.010*math.sin(t*7+seed*.4)-.020*math.sin(seed)
        cy=y+.012*math.sin(t*4.3+seed)
        for j in range(sides):
            a=2*math.pi*j/sides; r=.066+(.0025*math.sin(i*1.7+j*2.2+seed))
            verts.append((cx+r*math.cos(a),cy+r*math.sin(a),z))
    faces.append(tuple(reversed(range(sides))));mats.append('dirt')
    for i in range(rings):
        for j in range(sides):
            faces.append((i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j))
            patch = (i in (3,4,5,9,10,13) and (j+2*seed+i//3)%7 in (0,1,2))
            mats.append('dirt' if i<2 and (j+seed)%4!=0 else 'lightwood' if patch else 'wood')
    faces.append(tuple(rings*sides+j for j in range(sides)));mats.append('lightwood')
    off=len(m.v);m.v.extend(verts);m.f.extend(tuple(off+k for k in f) for f in faces)
    m.mi.extend(KEY.index(t) for t in mats)

def loop(cx,cy,z,r,material='rope',samples=16,thick=.005):
    pts=[(cx+r*math.cos(2*math.pi*i/samples),cy+r*math.sin(2*math.pi*i/samples),
          z+.002*math.sin(4*math.pi*i/samples)) for i in range(samples)]
    tube(m,pts,thick,material,4,True)

for ix,x in enumerate((-1.10,1.10)):
    for iy,y in enumerate((-.37,.37)):
        post(x,y,2.30 if iy==0 else 2.25,ix*3+iy+1)

# Bamboo rails cross through the logs; the binding masks each joint.
for y in (-.37,.37):
    beam(m,(-1.18,y,2.18),(1.18,y,2.18),.029,'bamboo',8,.006)
    for x in np.arange(-1.0,1.01,.33):
        loop(x,y,2.18,.030,'rim',10,.0022)
for x in (-1.10,1.10):
    beam(m,(x,-.36,2.06),(x,-.51,2.27),.026,'bamboo',7,.004)

# Four rough shelf rails, two braces, and deliberately uneven slats.
for z in (.35,.85):
    for y in (-.37,.37):
        beam(m,(-1.12,y,z-.035),(1.12,y,z-.035),.035,'wood',8,.004)
    for x in (-1.07,1.07):
        beam(m,(x,-.39,z-.035),(x,.39,z-.035),.028,'wood',7)
    y=-.37; i=0
    while y<.37:
        w=random.uniform(.020,.040);gap=random.uniform(.006,.012)
        if y+w/2>.39:break
        zz=z+random.uniform(-.007,.007)
        if (i,z) in ((5,.85),(15,.35)):
            # A missing/broken board leaves a small but legible gap.
            box(m,(-.55,y,zz),(1.07,w,.018),'bamboo')
            box(m,(.65,y,zz-.003),(.87,w,.018),'lightwood')
        elif i not in (10 if z==.85 else 8,):
            box(m,(0,y,zz),(2.16,w,.019),'lightwood' if i%7==0 else 'bamboo')
        y+=w+gap;i+=1
for x in (-1.10,1.10):
    beam(m,(x,-.37,.12),(x,.37,.75),.024,'wood',7,.008)

# Short, pale hemp turns sit 2 mm clear of the 67 mm log surface.
for x in (-1.10,1.10):
    for y in (-.37,.37):
        for z0,turns in ((2.14,5),(.83,4),(.33,4)):
            for k in range(turns): loop(x,y,z0+.013*k,.074)
        # Diagonal binding makes the crossed bamboo and post read as a tied joint.
        tube(m,[(x-.052,y-.046,2.10),(x+.052,y+.046,2.23)],.005,'rope',4)
        tube(m,[(x+.052,y-.046,2.10),(x-.052,y+.046,2.23)],.005,'rope',4)

def leaf(anchor,angle,length,width,material):
    px,py,pz=m.v[anchor]
    dx,dy=math.cos(angle),math.sin(angle)
    vx,vy=-dy,dx
    v=[(px+dx*length*.40+vx*width*.5,py+dy*length*.40+vy*width*.5,pz-length*.32),
       (px+dx*length,py+dy*length,pz-length*.93),
       (px+dx*length*.40-vx*width*.5,py+dy*length*.40-vy*width*.5,pz-length*.32)]
    off=len(m.v);m.v.extend(v)
    m.f.extend(((anchor,off,off+1),(anchor,off+1,off+2)))
    m.mi.extend((KEY.index(material),KEY.index(material)))

bunch_info=[]
for idx,(x,kind) in enumerate(((-.88,'herbgold'),(-.59,'herbgreen'),(-.30,'herbgold'),(0,'herbgreen'),
                                (.30,'herbgreen'),(.59,'herbgold'),(.88,'herbpurple'))):
    top=1.94; y=.37; count=80 if kind!='herbpurple' else 90
    # Hanging loop is connected to the crossbar and descends into the bundle tie.
    beam(m,(x,y,2.18),(x,y,top+.018),.004,'rope',4)
    tube(m,[(x+.016*math.cos(t),y+.016*math.sin(t),top-.005+.0075*t/(2*math.pi))
            for t in np.linspace(0,8*math.pi,65)],.0038,'rope',4)
    tube(m,[(x,y,top+.018),(x+.016,y,top+.018)],.0038,'rope',4)
    for j in range(count):
        a=j*2.399963+random.uniform(-.17,.17)
        edge=(j+.5)/count
        start_radius=.018*math.sqrt(edge)
        spread=(.075+.020*random.random())*math.sqrt(edge)
        length=random.uniform(.35,.55)
        if kind=='herbpurple':length=random.uniform(.37,.51)
        points=[]
        for s in range(6):
            t=s/5
            r=start_radius+(spread-start_radius)*t
            points.append((x+r*math.cos(a),
                           y+r*math.sin(a),
                           top-length*t))
        stem_start=len(m.v)
        tube(m,points,random.uniform(.0010,.0015),kind,3)
        if kind=='herbpurple':
            for q in range(3):
                anchor=stem_start+(q+2)*3+j%3
                leaf(anchor,a+q*1.5,.018,.004,'herbpurple')
                # Tiny purple florets rather than broad paper leaves.
                if q%2==0:leaf(anchor,a+1.7+q,.010,.004,'herbpurple')
        else:
            for q in range(4):
                anchor=stem_start+(q+1)*3+j%3
                la=a+random.uniform(-1.3,1.3)+q*1.8
                ll=random.uniform(.015,.030);ww=random.uniform(.003,.006)
                leaf(anchor,la,ll,ww,kind)
                # Four attached narrow leaves per stem keep the bundle readable at game scale.
    bunch_info.append({'x':x,'type':kind,'stems':count})

# Remove only exact repeated coordinates. The shallow stagger in posts/slats stays intact.
src=m.finish()
import bmesh
bm=bmesh.new();bm.from_mesh(src.data)
bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.00001)
bm.to_mesh(src.data);bm.free();src.data.update()
low=min(v.co.z for v in src.data.vertices)
for v in src.data.vertices:v.co.z-=low
src.name='PR01_RopeBoundStall_v003_SOURCE'

def tris(ob):return sum(len(p.vertices)-2 for p in ob.data.polygons)
bpy.ops.object.select_all(action='DESELECT');src.select_set(True);bpy.context.view_layer.objects.active=src
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(island_margin=.006,angle_limit=math.radians(66))
bpy.ops.object.mode_set(mode='OBJECT')

scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8
scene.render.bake.margin=16;scene.render.bake.normal_space='TANGENT'
imgs={}
for kind in ('BaseColor','Roughness','Normal'):
    img=bpy.data.images.new('T_PR01_'+kind+'_v003',2048,2048,alpha=False)
    img.generated_color={'BaseColor':(.48,.38,.24,1),'Roughness':(.9,.9,.9,1),
                         'Normal':(.5,.5,1,1)}[kind]
    img.filepath_raw=os.path.join(OUT,'T_PR01_'+kind+'_v003.png');img.file_format='PNG'
    img.colorspace_settings.name='sRGB' if kind=='BaseColor' else 'Non-Color'
    active=[]
    for ma in M.values():
        nd=ma.node_tree.nodes.new('ShaderNodeTexImage');nd.image=img;ma.node_tree.nodes.active=nd;active.append((ma,nd))
    bpy.ops.object.select_all(action='DESELECT');src.select_set(True);bpy.context.view_layer.objects.active=src
    if kind=='BaseColor':bpy.ops.object.bake(type='DIFFUSE',pass_filter={'COLOR'})
    elif kind=='Roughness':bpy.ops.object.bake(type='ROUGHNESS')
    else:bpy.ops.object.bake(type='NORMAL')
    img.save();imgs[kind]=img
    for ma,nd in active:ma.node_tree.nodes.remove(nd)

baked=bpy.data.materials.new('M_PR01_Baked_v003');baked.use_nodes=True
n=baked.node_tree.nodes;n.clear();links=baked.node_tree.links
out=n.new('ShaderNodeOutputMaterial');bs=n.new('ShaderNodeBsdfPrincipled');links.new(bs.outputs['BSDF'],out.inputs['Surface'])
col=n.new('ShaderNodeTexImage');col.image=imgs['BaseColor'];links.new(col.outputs['Color'],bs.inputs['Base Color'])
rou=n.new('ShaderNodeTexImage');rou.image=imgs['Roughness'];links.new(rou.outputs['Color'],bs.inputs['Roughness'])
nor=n.new('ShaderNodeTexImage');nor.image=imgs['Normal'];nm=n.new('ShaderNodeNormalMap')
links.new(nor.outputs['Color'],nm.inputs['Color']);links.new(nm.outputs['Normal'],bs.inputs['Normal'])
lod0=src.copy();lod0.data=src.data.copy();scene.collection.objects.link(lod0);lod0.name='PR01_LOD0'
lod0.data.materials.clear();lod0.data.materials.append(baked)
lod1=lod0.copy();lod1.data=lod0.data.copy();scene.collection.objects.link(lod1);lod1.name='PR01_LOD1'
bpy.ops.object.select_all(action='DESELECT');lod1.select_set(True);bpy.context.view_layer.objects.active=lod1
dec=lod1.modifiers.new('Reduce_to_40_percent','DECIMATE');dec.ratio=.4;bpy.ops.object.modifier_apply(modifier=dec.name)
lod1.data.validate(clean_customdata=False)
src.hide_render=True;src.hide_set(True);lod1.hide_render=True;lod1.hide_set(True)

cam=bpy.data.objects['CHECK_CAMERA'];scene.camera=cam
def aim(ob,target):ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
scene.cycles.samples=64;scene.cycles.use_denoising=True;scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG';scene.render.resolution_percentage=100
for c in ('PR02','PR03','PR04'):
    bpy.data.objects[c+'_LOD0'].hide_render=True
lod0.hide_render=False;cam.location=(3.1,4.9,1.4);aim(cam,(0,0,1.12));cam.data.ortho_scale=3.3
scene.render.resolution_x=768;scene.render.resolution_y=768
scene.render.filepath=os.path.join(OUT,'check_PR01_v003.png');bpy.ops.render.render(write_still=True)

# The comparison shows the reference's right-hand market stall beside PR01 alone.
ref=bpy.data.images.load(os.path.join(ROOT,'ref','concept3_right_jars_tray.png'),check_existing=False)
render=bpy.data.images.load(os.path.join(OUT,'check_PR01_v003.png'),check_existing=False)
refcopy=ref.copy();refcopy.scale(600,768)
a=np.empty(600*768*4,dtype=np.float32);b=np.empty(768*768*4,dtype=np.float32)
refcopy.pixels.foreach_get(a);render.pixels.foreach_get(b)
mix=np.concatenate((a.reshape(768,600,4),b.reshape(768,768,4)),axis=1).ravel()
compare=bpy.data.images.new('check_compare_v003',1368,768,alpha=True)
compare.pixels.foreach_set(mix);compare.filepath_raw=os.path.join(OUT,'check_compare_v003.png');compare.file_format='PNG';compare.save()

lod1.hide_set(False);lod1.hide_render=False
bpy.ops.object.select_all(action='DESELECT');lod0.select_set(True);lod1.select_set(True);bpy.context.view_layer.objects.active=lod0
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,'PR01_MarketProp_v003.glb'),export_format='GLB',
    use_selection=True,export_image_format='AUTO',export_materials='EXPORT',export_normals=True,export_apply=True)
lod1.hide_set(True);lod1.hide_render=True
scene.render.filepath='//out/check_PR01_v003.png'
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'A1_MarketProps_v003.blend'))
stats={'PR01':{'LOD0':tris(lod0),'LOD1':tris(lod1),'source':tris(src),
                 'dimensions':list(lod0.dimensions),'stems':bunch_info,'texture_size':2048}}
with open(os.path.join(OUT,'stats_v003.json'),'w',encoding='utf-8') as f:json.dump(stats,f,ensure_ascii=False,indent=2)
print('DONE_V003',json.dumps(stats,ensure_ascii=False),flush=True)
