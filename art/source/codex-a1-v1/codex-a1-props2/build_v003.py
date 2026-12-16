"""PR13 v003: one stone surface with procedural moss, baked for glTF."""
import bpy, bmesh, json, math, os, struct
from mathutils import Vector, noise

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'out')
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = 1.0

old = bpy.data.objects['PR13_v002_SOURCE']
stone_index = next(i for i, m in enumerate(old.data.materials) if m and m.name == 'M_v002_WarmGranite')
grass_index = next(i for i, m in enumerate(old.data.materials) if m and m.name == 'M_v002_Grass')

def extract(indices, name):
    ob = old.copy()
    ob.data = old.data.copy()
    bpy.context.collection.objects.link(ob)
    ob.name = name
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    doomed = [f for f in bm.faces if f.material_index not in indices]
    bmesh.ops.delete(bm, geom=doomed, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    return ob

rock = extract({stone_index}, 'PR13_v003_STONE_SOURCE')
grass = extract({grass_index}, 'PR13_v003_GRASS_SOURCE')
# One v002 grass blade floats clear of both the rock and the ground.
# Remove only that four-vertex island; retain the other original grass.
bm = bmesh.new()
bm.from_mesh(grass.data)
seen = set()
remove = []
for face in bm.faces:
    if face in seen:
        continue
    stack = [face]
    island = []
    seen.add(face)
    while stack:
        current = stack.pop()
        island.append(current)
        for vert in current.verts:
            for other in vert.link_faces:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
    verts = {v for f in island for v in f.verts}
    centroid = sum((v.co for v in verts), Vector())/len(verts)
    if (centroid-Vector((-.555,-.440,.064))).length < .17:
        remove.extend(island)
if remove:
    bmesh.ops.delete(bm, geom=remove, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.to_mesh(grass.data)
bm.free()
grass.data.update()
rock.data.materials.clear()
grass_mat = old.data.materials[grass_index]
grass.data.materials.clear()
grass.data.materials.append(grass_mat)
for p in grass.data.polygons:
    p.material_index = 0

def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x-a)/(b-a)))
    return t*t*(3-2*t)

def n01(v):
    return .5 + .5 * noise.noise(v)

# This point attribute drives both real vertex displacement and the shader.
mask_attr = rock.data.attributes.new('moss_mask', 'FLOAT', 'POINT')
amounts = []
specs = [((-.43,0,.315),(.71,.50,.51)),((.53,.27,.205),(.40,.35,.33)),
         ((.43,-.40,.115),(.24,.22,.20))]
for v in rock.data.vertices:
    p = v.co.copy()
    center, radii = min(specs, key=lambda s: sum(((p[i]-s[0][i])/s[1][i])**2 for i in range(3)))
    normal = Vector(((p[i]-center[i])/(radii[i]**2) for i in range(3))).normalized()
    upward = smoothstep(.30, .80, normal.z)
    broad = .55 + .45*smoothstep(.20, .72, n01(p*2.5))
    # Keep the geometric component band-limited to the available vertices.
    # The shader applies the 32x fine breakup continuously at the pixel level.
    raw = upward*broad
    moss = smoothstep(.12, .63, raw)
    mask_attr.data[v.index].value = moss
    amounts.append(moss)
    v.co += normal * (.022*moss + .003*moss*n01(p*125.0))
rock.data.update()

def srgb(hexcode):
    vals = [int(hexcode[i:i+2],16)/255 for i in (1,3,5)]
    return tuple((x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4) for x in vals)+(1,)

mat = bpy.data.materials.new('M_PR13_v003_StoneMoss_Procedural')
mat.use_nodes = True
n = mat.node_tree.nodes
l = mat.node_tree.links
p = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
p.inputs['Metallic'].default_value = 0
p.inputs['Roughness'].default_value = .89
out = next(x for x in n if x.type == 'OUTPUT_MATERIAL')
texco = n.new('ShaderNodeTexCoord')
attr = n.new('ShaderNodeAttribute')
attr.attribute_name = 'moss_mask'
geo = n.new('ShaderNodeNewGeometry')
sep = n.new('ShaderNodeSeparateXYZ')
l.new(geo.outputs['Normal'], sep.inputs['Vector'])

def noise_node(scale, detail=2.0):
    t = n.new('ShaderNodeTexNoise')
    t.inputs['Scale'].default_value = scale
    t.inputs['Detail'].default_value = detail
    l.new(texco.outputs['Object'], t.inputs['Vector'])
    return t

def mix(a, b, factor):
    m = n.new('ShaderNodeMixRGB')
    m.blend_type = 'MIX'
    l.new(factor, m.inputs[0])
    l.new(a, m.inputs[1])
    l.new(b, m.inputs[2])
    return m.outputs['Color']

def color(c):
    x = n.new('ShaderNodeRGB')
    x.outputs['Color'].default_value = srgb(c)
    return x.outputs['Color']

def mathnode(op, a, b=None):
    x = n.new('ShaderNodeMath')
    x.operation = op
    if hasattr(a, 'is_output'):
        l.new(a, x.inputs[0])
    else:
        x.inputs[0].default_value = a
    if b is not None:
        if hasattr(b, 'is_output'):
            l.new(b, x.inputs[1])
        else:
            x.inputs[1].default_value = b
    return x.outputs[0]

stone_noise = noise_node(9, 3)
stone_col = mix(color('#625D55'), color('#938C7F'), stone_noise.outputs['Fac'])
grain = noise_node(53, 2)
stone_col = mix(stone_col, color('#AAA69A'), mathnode('GREATER_THAN', grain.outputs['Fac'], .77))

# Thin vertical water trails below moss. Z is compressed so the noise flows down.
anis = n.new('ShaderNodeVectorMath')
anis.operation = 'MULTIPLY'
anis.inputs[1].default_value = (13.0, 13.0, .85)
l.new(texco.outputs['Object'], anis.inputs[0])
trail_noise = n.new('ShaderNodeTexNoise')
trail_noise.inputs['Scale'].default_value = 1.0
trail_noise.inputs['Detail'].default_value = 2.0
l.new(anis.outputs['Vector'], trail_noise.inputs['Vector'])
trail = mathnode('MULTIPLY', mathnode('LESS_THAN', trail_noise.outputs['Fac'], .37),
                 mathnode('SUBTRACT', 1.0, attr.outputs['Fac']))
stone_col = mix(stone_col, color('#474942'), mathnode('MULTIPLY', trail, .45))

lichen = n.new('ShaderNodeTexVoronoi')
lichen.inputs['Scale'].default_value = 33
l.new(texco.outputs['Object'], lichen.inputs['Vector'])
spot = mathnode('LESS_THAN', lichen.outputs['Distance'], .105)
stone_col = mix(stone_col, color('#C2C0AE'), mathnode('MULTIPLY', spot,
                mathnode('MULTIPLY', mathnode('SUBTRACT', 1.0, attr.outputs['Fac']), .58)))

moss_tone = noise_node(7.5, 3)
moss_col = mix(color('#4E5A22'), color('#8A9A3A'), moss_tone.outputs['Fac'])
up_ramp = n.new('ShaderNodeMapRange')
up_ramp.clamp = True
up_ramp.interpolation_type = 'SMOOTHSTEP'
up_ramp.inputs['From Min'].default_value = .30
up_ramp.inputs['From Max'].default_value = .80
l.new(sep.outputs['Z'], up_ramp.inputs['Value'])
large = noise_node(2.5, 2)
large_ramp = n.new('ShaderNodeMapRange')
large_ramp.clamp = True
large_ramp.interpolation_type = 'SMOOTHSTEP'
large_ramp.inputs['From Min'].default_value = .20
large_ramp.inputs['From Max'].default_value = .72
large_ramp.inputs['To Min'].default_value = .55
large_ramp.inputs['To Max'].default_value = 1.0
l.new(large.outputs['Fac'], large_ramp.inputs['Value'])
fine = noise_node(32.0, 2)
fine_ramp = n.new('ShaderNodeMapRange')
fine_ramp.clamp = True
fine_ramp.interpolation_type = 'SMOOTHSTEP'
fine_ramp.inputs['From Min'].default_value = .25
fine_ramp.inputs['From Max'].default_value = .70
l.new(fine.outputs['Fac'], fine_ramp.inputs['Value'])
mask_raw = mathnode('MULTIPLY', up_ramp.outputs['Result'], large_ramp.outputs['Result'])
mask_raw = mathnode('MULTIPLY', mask_raw, fine_ramp.outputs['Result'])
mask_ramp = n.new('ShaderNodeMapRange')
mask_ramp.clamp = True
mask_ramp.interpolation_type = 'SMOOTHSTEP'
mask_ramp.inputs['From Min'].default_value = .09
mask_ramp.inputs['From Max'].default_value = .39
l.new(mask_raw, mask_ramp.inputs['Value'])
moss_factor = mask_ramp.outputs['Result']
# A yellow brown fringe at low mask values reads as dry growth, not a sticker edge.
dry = n.new('ShaderNodeMapRange')
dry.inputs['From Min'].default_value = .13
dry.inputs['From Max'].default_value = .48
dry.inputs['To Min'].default_value = 1.0
dry.inputs['To Max'].default_value = 0.0
l.new(moss_factor, dry.inputs['Value'])
moss_col = mix(moss_col, color('#897746'), dry.outputs['Result'])
base = mix(stone_col, moss_col, moss_factor)
l.new(base, p.inputs['Base Color'])

fuzz = noise_node(145, 2)
bump = n.new('ShaderNodeBump')
bump.inputs['Strength'].default_value = .55
bump.inputs['Distance'].default_value = .006
l.new(fuzz.outputs['Fac'], bump.inputs['Height'])
stone_bump = n.new('ShaderNodeBump')
stone_bump.inputs['Strength'].default_value = .22
stone_bump.inputs['Distance'].default_value = .008
l.new(grain.outputs['Fac'], stone_bump.inputs['Height'])
l.new(stone_bump.outputs['Normal'], bump.inputs['Normal'])
l.new(bump.outputs['Normal'], p.inputs['Normal'])
rough = mix(color('#C8C8C8'), color('#F3F3F3'), moss_factor)
l.new(rough, p.inputs['Roughness'])
rock.data.materials.append(mat)
for poly in rock.data.polygons:
    poly.material_index = 0
    poly.use_smooth = True

def uv(ob):
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(island_margin=.012)
    bpy.ops.object.mode_set(mode='OBJECT')

# Join stone and original grass so all three baked maps share one 2048 atlas.
bpy.ops.object.select_all(action='DESELECT')
rock.select_set(True)
grass.select_set(True)
bpy.context.view_layer.objects.active = rock
bpy.ops.object.join()
source = rock
source.name = 'PR13_v003_SOURCE'
source.hide_render = False
uv(source)
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 8
sc.render.bake.use_clear = True
sc.render.bake.margin = 16

images = {}
for label, bake_type in (('BaseColor','DIFFUSE'),('Normal','NORMAL'),('Roughness','ROUGHNESS')):
    im = bpy.data.images.new('T_PR13_v003_'+label, 2048, 2048, alpha=False)
    im.filepath_raw = os.path.join(OUT, im.name+'.png')
    im.file_format = 'PNG'
    if label != 'BaseColor':
        im.colorspace_settings.name = 'Non-Color'
    targets = []
    for material in source.data.materials:
        node = material.node_tree.nodes.new('ShaderNodeTexImage')
        node.image = im
        material.node_tree.nodes.active = node
        targets.append((material,node))
    bpy.ops.object.select_all(action='DESELECT')
    source.select_set(True)
    bpy.context.view_layer.objects.active = source
    if bake_type == 'DIFFUSE':
        sc.render.bake.use_pass_direct = False
        sc.render.bake.use_pass_indirect = False
        sc.render.bake.use_pass_color = True
    bpy.ops.object.bake(type=bake_type)
    im.save()
    im.pack()
    images[label] = im
    for material,node in targets:
        material.node_tree.nodes.remove(node)
    print('BAKED',label,os.path.getsize(im.filepath_raw),flush=True)

baked = bpy.data.materials.new('M_PR13_v003_Baked')
baked.use_nodes = True
bn = baked.node_tree.nodes
bl = baked.node_tree.links
bp = next(x for x in bn if x.type == 'BSDF_PRINCIPLED')
for label,socket in (('BaseColor','Base Color'),('Roughness','Roughness')):
    t = bn.new('ShaderNodeTexImage')
    t.image = images[label]
    bl.new(t.outputs['Color'],bp.inputs[socket])
t = bn.new('ShaderNodeTexImage')
t.image = images['Normal']
nm = bn.new('ShaderNodeNormalMap')
nm.space = 'TANGENT'
bl.new(t.outputs['Color'],nm.inputs['Color'])
bl.new(nm.outputs['Normal'],bp.inputs['Normal'])

lod0 = source.copy()
lod0.data = source.data.copy()
bpy.context.collection.objects.link(lod0)
lod0.name = 'PR13_v003_LOD0_BAKED'
lod0.data.materials.clear()
lod0.data.materials.append(baked)
for poly in lod0.data.polygons:
    poly.material_index = 0
lod1 = lod0.copy()
lod1.data = lod0.data.copy()
bpy.context.collection.objects.link(lod1)
lod1.name = 'PR13_v003_LOD1_BAKED'
bpy.ops.object.select_all(action='DESELECT')
lod1.select_set(True)
bpy.context.view_layer.objects.active = lod1
mod = lod1.modifiers.new('LOD1_40pct','DECIMATE')
mod.ratio = .4
bpy.ops.object.modifier_apply(modifier=mod.name)

def tris(ob):
    return sum(len(p.vertices)-2 for p in ob.data.polygons)

bpy.ops.object.select_all(action='DESELECT')
lod0.select_set(True)
lod1.select_set(True)
bpy.context.view_layer.objects.active = lod0
glb = os.path.join(OUT,'PR13_SceneProp_v003.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True,
                          export_apply=True, export_extras=True)

# Store the two meshes with an MSFT_lod reference, matching the existing deliverable.
raw = open(glb,'rb').read()
magic,ver,total = struct.unpack_from('<III',raw)
chunks = []
offset = 12
while offset < len(raw):
    ln,typ = struct.unpack_from('<II',raw,offset)
    offset += 8
    chunks.append((typ,raw[offset:offset+ln]))
    offset += ln
data = json.loads(chunks[0][1].decode('utf8').rstrip(' \x00'))
nodes = data['nodes']
i0 = next(i for i,x in enumerate(nodes) if x.get('name','').endswith('LOD0_BAKED'))
i1 = next(i for i,x in enumerate(nodes) if x.get('name','').endswith('LOD1_BAKED'))
nodes[i0].setdefault('extensions',{})['MSFT_lod'] = {'ids':[i1]}
data.setdefault('extensionsUsed',[]).append('MSFT_lod')
for scene in data['scenes']:
    scene['nodes'] = [i for i in scene['nodes'] if i != i1]
blob = json.dumps(data,separators=(',',':')).encode()
blob += b' '*((-len(blob))%4)
chunks[0] = (0x4E4F534A,blob)
payload = b''.join(struct.pack('<II',len(b),t)+b for t,b in chunks)
with open(glb,'wb') as f:
    f.write(struct.pack('<III',magic,ver,12+len(payload))+payload)

# Render a full view and a close view with the requested light.
floor_mesh = bpy.data.meshes.new('ReviewGround')
floor_mesh.from_pydata([(-8,-8,-.006),(8,-8,-.006),(8,8,-.006),(-8,8,-.006)],[],[(0,1,2,3)])
floor = bpy.data.objects.new('ReviewGround',floor_mesh)
bpy.context.collection.objects.link(floor)
floor.data.materials.append(bpy.data.materials['M_v002_StoneWear'])
sun_data = bpy.data.lights.new('WarmSun','SUN')
sun = bpy.data.objects.new('WarmSun',sun_data)
bpy.context.collection.objects.link(sun)
sun_data.energy = 2
sun_data.color = (1,.8,.6)
sun.rotation_euler = (math.radians(65),0,math.radians(-35))
world = bpy.data.worlds.new('PaleBlueSky_v003')
world.use_nodes = True
sc.world = world
bg = next(x for x in world.node_tree.nodes if x.type == 'BACKGROUND')
bg.inputs['Color'].default_value = (.62,.73,.91,1)
bg.inputs['Strength'].default_value = .8
cam_data = bpy.data.cameras.new('CheckCam_v003')
cam = bpy.data.objects.new('CheckCam_v003',cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam
sc.cycles.samples = 64
sc.cycles.use_denoising = True
sc.render.resolution_x = 1000
sc.render.resolution_y = 800
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'
sc.render.image_settings.file_format = 'PNG'
for o in bpy.data.objects:
    if o.type == 'MESH':
        o.hide_render = (o not in (lod0,floor))

def render(path, location, target, ortho_scale=None):
    cam.location = location
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    if ortho_scale:
        cam_data.type = 'ORTHO'
        cam_data.ortho_scale = ortho_scale
    else:
        cam_data.type = 'PERSP'
        cam_data.lens = 46
    sc.render.filepath = os.path.join(OUT,path)
    bpy.ops.render.render(write_still=True)
    print('RENDERED',path,os.path.getsize(sc.render.filepath),flush=True)

render('check_PR13_v003.png',(2.7,-3.7,1.5),(0,0,.38),2.55)
render('check_PR13_v003_close.png',(-.07,-.64,.85),(-.42,0,.52))
for o in (floor,sun,cam):
    bpy.data.objects.remove(o,do_unlink=True)
source.hide_render = True
lod0.hide_render = True
lod1.hide_render = True

# Blender's own image API makes the requested side-by-side comparison.
a = bpy.data.images.load(os.path.join(ROOT,'ref','concept3_mossy_rock.png'),check_existing=False)
b = bpy.data.images.load(os.path.join(OUT,'check_PR13_v003.png'),check_existing=False)
w,h = 1400,600
img = bpy.data.images.new('Compare_PR13_v003',w,h,alpha=False)
ap = list(a.pixels[:])
bp = list(b.pixels[:])
outpix = [0.0]*(w*h*4)
for y in range(h):
    for x in range(w):
        src,sw,sh = (ap,a.size[0],a.size[1]) if x<700 else (bp,b.size[0],b.size[1])
        sx = min(sw-1,int((x if x<700 else x-700)*sw/700))
        sy = min(sh-1,int(y*sh/h))
        oi = 4*(y*w+x)
        si = 4*(sy*sw+sx)
        outpix[oi:oi+4] = src[si:si+4]
img.pixels[:] = outpix
img.filepath_raw = os.path.join(OUT,'check_compare_PR13_v003.png')
img.file_format = 'PNG'
img.save()
for im in (a,b,img):
    bpy.data.images.remove(im)

blend = os.path.join(OUT,'A1_SceneProps_PR13_v003.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend)
stats = {'LOD0_tris':tris(lod0),'LOD1_tris':tris(lod1),
         'stone_tris':sum(len(poly.vertices)-2 for poly in rock.data.polygons if poly.material_index==0),
         'dimensions':[round(float(v),3) for v in lod0.dimensions],
         'moss_mask_min':round(min(amounts),3),'moss_mask_max':round(max(amounts),3),
         'moss_mask_mean':round(sum(amounts)/len(amounts),3),
         'glb_meshes':len(data.get('meshes',[])),'glb_images':len(data.get('images',[])),
         'files':{os.path.basename(x):os.path.getsize(x) for x in [glb,blend]+[os.path.join(OUT,'T_PR13_v003_'+k+'.png') for k in images]}}
with open(os.path.join(OUT,'stats_v003.json'),'w',encoding='utf8') as f:
    json.dump(stats,f,ensure_ascii=False,indent=2)
print('DONE',json.dumps(stats),flush=True)
