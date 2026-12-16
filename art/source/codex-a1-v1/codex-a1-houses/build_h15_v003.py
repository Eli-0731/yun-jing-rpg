"""Procedural H15 v003 build, Cycles atlas bake, and review renders (Blender 5.2)."""
import bpy, bmesh, math, random, os, json
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
random.seed(1502)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.render.image_settings.file_format = 'PNG'
objects=[]

def material(name, color, rough=.9, noise=.12, scale=22, bump=.015):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    n=m.node_tree.nodes; l=m.node_tree.links
    p=next(x for x in n if x.type=='BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value=rough
    tc=n.new('ShaderNodeTexCoord')
    no=n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=scale; no.inputs['Detail'].default_value=3
    l.new(tc.outputs['Object'],no.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=.22; ramp.color_ramp.elements[1].position=.78
    ramp.color_ramp.elements[0].color=tuple(max(.001,c*(1-noise)) for c in color)+(1,)
    ramp.color_ramp.elements[1].color=tuple(min(1,c*(1+noise)) for c in color)+(1,)
    l.new(no.outputs['Fac'],ramp.inputs[0]); l.new(ramp.outputs['Color'],p.inputs['Base Color'])
    bm=n.new('ShaderNodeBump'); bm.inputs['Strength'].default_value=.26; bm.inputs['Distance'].default_value=bump
    l.new(no.outputs['Fac'],bm.inputs['Height']); l.new(bm.outputs['Normal'],p.inputs['Normal'])
    return m

def plaster():
    m=bpy.data.materials.new('Warm lime, sparse low eroded patches'); m.use_nodes=True
    n=m.node_tree.nodes; l=m.node_tree.links; p=next(x for x in n if x.type=='BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value=.94
    tc=n.new('ShaderNodeTexCoord'); xyz=n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'],xyz.inputs[0])
    # Large coherent gaps only low on the wall. At z=2 m the mask is fully zero.
    large=n.new('ShaderNodeTexNoise'); large.inputs['Scale'].default_value=1.25; large.inputs['Detail'].default_value=3
    large.inputs['Roughness'].default_value=.72; l.new(tc.outputs['Object'],large.inputs['Vector'])
    edge=n.new('ShaderNodeValToRGB'); edge.color_ramp.elements[0].position=.46; edge.color_ramp.elements[1].position=.52
    edge.color_ramp.elements[0].color=(1,1,1,1); edge.color_ramp.elements[1].color=(0,0,0,1)
    l.new(large.outputs['Fac'],edge.inputs[0])
    height=n.new('ShaderNodeMapRange'); height.inputs['From Min'].default_value=.05; height.inputs['From Max'].default_value=2.0
    height.inputs['To Min'].default_value=1; height.inputs['To Max'].default_value=0
    l.new(xyz.outputs['Z'],height.inputs['Value'])
    erosion=n.new('ShaderNodeMath'); erosion.operation='MULTIPLY'; l.new(edge.outputs['Color'],erosion.inputs[0]); l.new(height.outputs[0],erosion.inputs[1])
    fine=n.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value=38; fine.inputs['Detail'].default_value=3
    l.new(tc.outputs['Object'],fine.inputs['Vector'])
    lime=n.new('ShaderNodeValToRGB'); lime.color_ramp.elements[0].color=(.82,.76,.64,1); lime.color_ramp.elements[1].color=(.88,.82,.69,1)
    l.new(fine.outputs['Fac'],lime.inputs[0])
    earth=n.new('ShaderNodeTexVoronoi'); earth.inputs['Scale'].default_value=4.2; l.new(tc.outputs['Object'],earth.inputs['Vector'])
    er=n.new('ShaderNodeValToRGB'); er.color_ramp.elements[0].color=(.22,.20,.16,1); er.color_ramp.elements[1].color=(.46,.36,.26,1)
    l.new(earth.outputs['Color'],er.inputs[0])
    mix=n.new('ShaderNodeMixRGB'); l.new(erosion.outputs[0],mix.inputs[0]); l.new(lime.outputs['Color'],mix.inputs[1]); l.new(er.outputs['Color'],mix.inputs[2])
    # Subtle narrow rain staining on otherwise intact upper plaster.
    mapping=n.new('ShaderNodeVectorMath'); mapping.operation='MULTIPLY'; mapping.inputs[1].default_value=(7.0,1.7,.20)
    l.new(tc.outputs['Object'],mapping.inputs[0])
    streak=n.new('ShaderNodeTexNoise'); streak.inputs['Scale'].default_value=3; l.new(mapping.outputs[0],streak.inputs['Vector'])
    sr=n.new('ShaderNodeValToRGB'); sr.color_ramp.elements[0].color=(.82,.79,.73,1); sr.color_ramp.elements[1].color=(1,1,1,1)
    l.new(streak.outputs['Fac'],sr.inputs[0])
    mult=n.new('ShaderNodeMixRGB'); mult.blend_type='MULTIPLY'; mult.inputs[0].default_value=.13
    l.new(mix.outputs[0],mult.inputs[1]); l.new(sr.outputs['Color'],mult.inputs[2]); l.new(mult.outputs[0],p.inputs['Base Color'])
    bheight=n.new('ShaderNodeMath'); bheight.operation='MULTIPLY_ADD'; l.new(erosion.outputs[0],bheight.inputs[0]); bheight.inputs[1].default_value=.75; l.new(fine.outputs['Fac'],bheight.inputs[2])
    bm=n.new('ShaderNodeBump'); bm.inputs['Strength'].default_value=.55; bm.inputs['Distance'].default_value=.034
    l.new(bheight.outputs[0],bm.inputs['Height']); l.new(bm.outputs['Normal'],p.inputs['Normal'])
    return m

def roof_tile(name, color):
    m=material(name,color,.93,.11,75,.006)
    n=m.node_tree.nodes; l=m.node_tree.links
    p=next(x for x in n if x.type=='BSDF_PRINCIPLED')
    old=next(link.from_socket for link in p.inputs['Base Color'].links)
    tc=next(x for x in n if x.type=='TEX_COORD')
    spot=n.new('ShaderNodeTexNoise'); spot.inputs['Scale'].default_value=11; spot.inputs['Detail'].default_value=2
    l.new(tc.outputs['Object'],spot.inputs['Vector'])
    mask=n.new('ShaderNodeValToRGB'); mask.color_ramp.elements[0].position=.34; mask.color_ramp.elements[1].position=.39
    mask.color_ramp.elements[0].color=(1,1,1,1); mask.color_ramp.elements[1].color=(0,0,0,1)
    l.new(spot.outputs['Fac'],mask.inputs[0])
    mix=n.new('ShaderNodeMixRGB'); l.new(mask.outputs['Color'],mix.inputs[0]); l.new(old,mix.inputs[1])
    mix.inputs[2].default_value=(.075,.085,.04,1); l.new(mix.outputs['Color'],p.inputs['Base Color'])
    return m

M=[plaster(),
   material('Earth brick',(.39,.30,.22),.98,.2,23,.025),
   material('Dry stacked stone',(.33,.32,.27),.96,.25,32,.03),
   material('Old dark wood',(.20,.13,.082),.91,.26,51,.012),
   roof_tile('Black gray tile A',(.055,.055,.051)),
   roof_tile('Black gray tile B',(.061,.060,.055)),
   material('Tile moss',(.075,.085,.040),.99,.1,48,.012),
   material('Faded awning',(.50,.35,.20),.96,.23,32,.009),
   material('Cloth patch',(.31,.28,.20),.98,.15,37,.009),
   material('Corn gold',(.73,.48,.095),.87,.18,52,.008),
   material('Chili red',(.46,.055,.023),.64,.15,56,.006),
   material('Earthenware',(.30,.17,.10),.67,.18,52,.005),
   material('Bamboo wicker',(.43,.31,.16),.92,.19,59,.007),
   material('Shadowed interior',(.045,.033,.025),1,.04,20,.001)]

def mesh(name,verts,faces,mi,face_mats=None):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
    if face_mats is None: me.materials.append(M[mi])
    else:
        for mat in M: me.materials.append(mat)
        for p,ind in zip(me.polygons,face_mats): p.material_index=ind
    objects.append(ob); return ob

def box(name,p,d,mi):
    x,y,z=p; a,b,c=[v/2 for v in d]
    v=[(x+sx*a,y+sy*b,z+sz*c) for sz in (-1,1) for sy in (-1,1) for sx in (-1,1)]
    return mesh(name,v,[(2,3,1,0),(5,7,6,4),(1,5,4,0),(6,7,3,2),(4,6,2,0),(3,7,5,1)],mi)

def beam(name,a,b,w,mi):
    av,bv=Vector(a),Vector(b); q=(bv-av).to_track_quat('Z','Y'); c=(av+bv)/2; h=(bv-av).length/2
    v=[tuple(c+q@Vector((sx*w/2,sy*w/2,sz*h))) for sz in (-1,1) for sy in (-1,1) for sx in (-1,1)]
    return mesh(name,v,[(2,3,1,0),(5,7,6,4),(1,5,4,0),(6,7,3,2),(4,6,2,0),(3,7,5,1)],mi)

def cyl(name,p,r,h,mi,n=10,axis='Z',taper=1):
    vs=[]; x,y,z=p
    for k,ht in enumerate((-h/2,h/2)):
        rr=r*(1 if k==0 else taper)
        for i in range(n):
            a=2*math.pi*i/n; u=rr*math.cos(a); v=rr*math.sin(a)
            vs.append((x+u,y+v,z+ht) if axis=='Z' else ((x+u,y+ht,z+v) if axis=='Y' else (x+ht,y+u,z+v)))
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name,vs,fs,mi)

def quad(name,pts,mi): return mesh(name,pts,[tuple(range(len(pts)))],mi)

# 9 x 6 m house. Long facade and eaves face the road at -Y.
box('building stone core',(0,0,.30),(8.95,5.95,.60),2)
for side in (-1,1):
    y=side*3.00
    for row in range(2):
        for i in range(23):
            x=-4.38+i*.39+(row%2)*.18
            box('individually staggered foundation stone',(x,y,.15+row*.30),(.38,.15,.30),2)
    x=side*4.50
    for row in range(2):
        for i in range(15):
            y=-2.8+i*.4+(row%2)*.17
            box('side foundation stone',(x,y,.15+row*.30),(.15,.39,.30),2)

# Openings cut by wall segments, not dark cards covering solid walls.
for x0,x1 in [(-4.5,-3.72),(-2.50,-1.93),(-.62,.35),(3.95,4.5)]:
    box('front lime pier',((x0+x1)/2,-2.88,2.05),(x1-x0,.22,2.90),0)
box('window head',(-3.11,-2.88,3.06),(1.22,.22,.88),0)
box('window sill wall',(-3.11,-2.88,.95),(1.22,.22,.70),0)
box('living doorway lintel',(-1.27,-2.88,3.14),(1.31,.22,.72),0)
box('shop opening head',(2.15,-2.88,3.17),(3.60,.22,.67),0)
box('dark room behind window',(-3.11,-2.73,1.94),(1.16,.05,1.36),13)
box('dark living doorway',(-1.27,-2.73,1.66),(1.25,.05,2.12),13)
box('dark shop interior',(2.15,-2.73,1.83),(3.54,.05,2.24),13)
box('back wall',(0,2.88,2.05),(9,.23,2.90),0)
for x in (-4.49,4.49): box('gable end side wall',(x,0,2.05),(.23,5.98,2.90),0)
for x in (-4.61,4.61):
    mesh('plastered gable triangle',[(x,-3,3.5),(x,3,3.5),(x,0,5.0)],[(0,1,2)],0)

# Very dark interior is recessed. Wood frames, lattice, removable shutters.
for x in (-3.76,-2.47,-1.94,-.60,.33,3.96): box('facade old wood post',(x,-3.04,1.91),(.105,.18,2.63),3)
box('continuous facade lintel',(0,-3.07,3.24),(9.13,.21,.19),3)
for x,z,w,h in [(-3.11,1.26,1.29,.08),(-3.11,2.65,1.29,.09),(-3.72,1.95,.09,1.43),(-2.50,1.95,.09,1.43)]:
    box('window frame',(x,-3.06,z),(w,.10,h),3)
for x in [-3.53,-3.32,-3.11,-2.90,-2.69]: box('living lattice vertical',(x,-3.12,1.95),(.036,.05,1.31),3)
for z in [1.47,1.72,1.97,2.22,2.47]: box('living lattice horizontal',(-3.11,-3.13,z),(1.14,.045,.035),3)
for x in [-1.73,-1.47,-1.21,-.95,-.69]: box('living door plank',(x,-2.99,1.66),(.24,.10,2.10),3)
cyl('door iron pull',(-.91,-3.08,1.67),.055,.045,3,8,'Y')
for x in [.38,.93,1.48,2.03,2.58,3.13,3.68]:
    box('dark removable shop door plank',(x,-2.94,2.02),(.49,.09,1.91),3)
    for z in (1.17,2.70): box('old shop plank cleat',(x,-3.01,z),(.42,.035,.06),3)
for x in (3.92,4.15,4.36):
    ob=box('removed door panel leaning at shop',(x,-3.30,1.20),(.18,.085,2.12),3); ob.rotation_euler[0]=-.12

# Inset wooden counter and stock as solids.
for x in (.56,2.25,3.73): box('counter leg',(x,-3.50,.78),(.11,.11,1.03),3)
box('heavy worn shop counter',(2.16,-3.48,1.34),(3.49,.67,.12),3)
box('counter lower shelf',(2.16,-3.43,.59),(3.36,.55,.09),3)
for x in (.82,1.33,2.16,2.8,3.39):
    cyl('counter pottery jar',(x,-3.55,1.53),random.uniform(.12,.19),.27,11,12,taper=.82)
    cyl('pottery neck',(x,-3.55,1.69),.09,.065,11,12)
for x in (1.72,3.00):
    cyl('stock bamboo basket',(x,-3.53,1.56),.22,.27,12,12,taper=1.12)
    cyl('basket rim',(x,-3.53,1.71),.24,.035,12,12)
for i in range(7):
    x=1.12+(i%4)*.54; y=-3.56-(i//4)*.28
    cyl('ground woven basket',(x,y,.25),.22,.35,12,12,taper=1.10)
    for j in range(3): cyl('basket horizontal weave',(x,y,.13+j*.10),.224,.013,12,12)

# Pitched sagging cloth shade, intentionally irregular with sewn rectangular patches.
for x in (.48,3.88):
    beam('awning angled rafter',(x,-3.0,2.79),(x,-4.14,2.30),.075,3)
    box('awning front timber post',(x,-4.13,1.13),(.08,.08,2.25),3)
clothv=[]; clothf=[]
for j in range(5):
    y=-3.03-j*.28
    row=[]
    for i in range(15):
        x=.45+i*.245
        z=2.79-(j/4)*.49-.09*math.sin(i/14*math.pi)*math.sin(j/4*math.pi)+.012*math.sin(i*2.1+j)
        row.append((x,y,z))
    clothv.extend(row)
for j in range(4):
    for i in range(14): clothf.append((j*15+i,j*15+i+1,(j+1)*15+i+1,(j+1)*15+i))
mesh('draped old market awning',clothv,clothf,7)
for ix,j in [(3,2),(10,1),(12,3)]:
    a=clothv[j*15+ix]; b=clothv[j*15+ix+2]; c=clothv[(j+1)*15+ix+2]; d=clothv[(j+1)*15+ix]
    quad('stitched faded cloth patch',[(v[0],v[1]-.008,v[2]+.009) for v in (a,b,c,d)],8)
for i in range(14):
    x=.45+i*.245
    beam('awning fringe',(x,-4.145,2.30),(x,-4.16,2.21-.035*(i%3)),.018,7)
    if i<13:
        d=.12+.035*(i%3)
        quad('loose drooping awning hem',[(x,-4.16,2.30),(x+.245,-4.16,2.30),(x+.245,-4.17,2.30-d),(x,-4.17,2.30-d+.025)],7)

# Structural wood under the long road-facing eave: protruding beam heads, braces, purlins.
for x in [-4.25+i*.77 for i in range(12)]:
    beam('projecting square rafter head',(x,-2.72,3.47),(x,-3.80,2.95),.14,3)
for x in (-3.90,-2.05,.05,2.15,4.0):
    beam('diagonal eave brace',(x,-3.00,2.40),(x,-3.60,3.02),.13,3)
box('front purlin',(0,-3.62,3.00),(9.5,.10,.11),3)
for x in (-4.34,4.34):
    for y in (-2.83,2.83): box('corner timber column',(x,y,2.11),(.12,.12,2.82),3)

# Long ridge along X; roof planes slope toward front/back. Actual convex tube courses.
PITCH=.30; NY=12; NX=27
roofv=[]; rooff=[]
for side in (-1,1):
    y=side*3.80
    quad('dark roof underlay', [(-4.84,0,5.01),(4.84,0,5.01),(4.84,y,3.10),(-4.84,y,3.10)],4)
    for row in range(NY):
        t0=row/NY; t1=(row+1)/NY
        ya=side*(.03+3.77*t0); yb=side*(.03+3.77*t1)
        za=5.02-1.92*t0; zb=5.02-1.92*t1
        for col in range(NX):
            x=-4.80+col*.36
            if (row*31+col*13+side)%181==0: continue
            # Sunken flat pan between raised courses.
            mesh('individual recessed pan tile',[(x+.09,ya,za-.034),(x+.28,ya,za-.034),(x+.28,yb,zb-.036),(x+.09,yb,zb-.036)],[(0,1,2,3)],4 if random.random()<.67 else 5)
            # Four half-cylinder bands, two longitudinal sections. Their joints have a raised lip.
            vs=[]; fs=[]; rr=.09
            for k,t in enumerate((0,.45,.88,1.0)):
                yy=ya+(yb-ya)*t; zz=za+(zb-za)*t
                r=rr*(1.17 if k==3 else 1)
                for q in range(7):
                    a=math.pi*q/6
                    vs.append((x+r*math.cos(a),yy,zz+r*math.sin(a)-.004))
            for k in range(3):
                for q in range(6): fs.append((k*7+q,k*7+q+1,(k+1)*7+q+1,(k+1)*7+q))
            fs.append(tuple(reversed(range(21,28)))) # visible eave-facing end / course lip
            mesh('convex half-round roof tile',vs,fs,4 if random.random()<.70 else 5)
    # Tiles' exposed eave closure discs: readable from low road camera.
    for col in range(NX):
        x=-4.80+col*.36
        cyl('eave round tile end',(x,side*3.80,3.10),.082,.03,5,10,'Y')
for x in [-4.75+i*.31 for i in range(32)]: cyl('overlapping ridge cap',(x,0,5.07),.145,.32,4,10,'X')
for s in (-1,1): beam('ridge tip curls',(s*4.70,0,5.06),(s*5.00,0,5.32),.13,4)

# Small dark olive moss clusters are in the roof tile shaders, not square cards.

# Hanging corn, red chili, wicker sieve, pottery and side firewood.
for cx in (4.12,):
    for i in range(9):
        a=2*math.pi*i/9; x=cx+.17*math.cos(a); y=-3.49+.15*math.sin(a); z=2.91-(i%3)*.045
        cyl('hanging corn cob',(x,y,z-.12),.027,.22,9,9,taper=.72)
        beam('corn husk tie',(x,y,z-.02),(cx,-3.43,3.06),.014,12)
for group in (.04,.23):
    for i in range(12):
        a=2*math.pi*i/12; x=group+.075*math.cos(a); y=-3.37+.07*math.sin(a); z=2.88-(i%5)*.065
        beam('hanging red chili',(x,y,z),(x+.025*math.cos(a),y-.015,z-.16),.027,10)
        beam('chili stem',(x,y,z),(group,-3.35,3.07),.008,3)
cyl('large wall bamboo sieve',(-4.14,-3.12,1.75),.36,.047,12,20,'Y')
for i in range(12):
    a=2*math.pi*i/12
    beam('sieve radial wicker',(-4.14,-3.155,1.75),(-4.14+.32*math.cos(a),-3.155,1.75+.32*math.sin(a)),.012,12)
for x,y in [(-.48,-3.42),(4.32,-3.45)]:
    cyl('large earthenware crock',(x,y,.27),.20,.45,11,14,taper=.85)
    cyl('crock mouth',(x,y,.51),.22,.045,11,14)
for i in range(20):
    y=.65+(i%5)*.23; z=.18+(i//5)*.19
    cyl('side stacked firewood',(4.68,y,z),.095,.60,3,9,'X')

# Side windows, rear entry and its separate small lean-to roof.
for x in (-4.62,4.62):
    for y in (-1.35,1.17):
        box('recessed side window',(x,y,2.05),(.035,.72,.78),13)
        for yy in (y-.34,y,y+.34): box('side lattice upright',(x,yy,2.05),(.06,.038,.80),3)
        for z in (1.67,2.05,2.43): box('side lattice horizontal',(x,y,z),(.06,.76,.04),3)
box('rear dark door',(1.54,3.005,1.67),(1.07,.055,2.05),13)
for x in (1.0,2.08): box('rear door post',(x,3.04,1.67),(.09,.12,2.15),3)
box('rear door header',(1.54,3.04,2.77),(1.2,.13,.11),3)
for x in (-3.43,-2.8,-2.17): box('rear lean-to post',(x,3.85,1.35),(.09,.09,2.27),3)
quad('rear lean-to roof',[(-3.8,2.95,2.65),(-1.9,2.95,2.65),(-1.9,4.16,2.25),(-3.8,4.16,2.25)],4)
for i in range(8):
    y=3.00+i*.15
    box('rear lean roof batten',(-2.85,y,2.64-(y-2.95)*.33),(1.9,.055,.035),5)

# Keep the editable procedural source, and join independent copies for a single UV atlas.
proc=bpy.data.collections.new('Procedural_Source_LOD0'); scene.collection.children.link(proc)
for ob in objects:
    for c in list(ob.users_collection): c.objects.unlink(ob)
    proc.objects.link(ob); ob.hide_render=True
copies=[]; col=bpy.data.collections.new('H15_LOD0'); scene.collection.children.link(col)
for ob in objects:
    cp=ob.copy(); cp.data=ob.data.copy(); cp.name='BAKE_'+ob.name
    cp.hide_render=False
    col.objects.link(cp); copies.append(cp)
bpy.ops.object.select_all(action='DESELECT')
for ob in copies: ob.select_set(True)
bpy.context.view_layer.objects.active=copies[0]; bpy.ops.object.join()
lod0=bpy.context.object; lod0.name='H15_EntranceShop_LOD0'
bm=bmesh.new(); bm.from_mesh(lod0.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(lod0.data); bm.free()
for p in lod0.data.polygons: p.use_smooth=False

# The complete geometry (including erosion and wood grain) is baked on its own UVs.
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(island_margin=.008)
bpy.ops.object.mode_set(mode='OBJECT')
scene.cycles.samples=16; scene.render.bake.margin=5
imgs={}
for kind in ('BaseColor','Normal','Roughness'):
    img=bpy.data.images.new('T_H15_v003_'+kind,2048,2048,alpha=False)
    img.filepath=os.path.join(ROOT,'T_H15_v003_'+kind+'.png'); img.file_format='PNG'
    if kind!='BaseColor': img.colorspace_settings.name='Non-Color'
    targets=[]
    for mat in lod0.data.materials:
        node=mat.node_tree.nodes.new('ShaderNodeTexImage'); node.image=img; mat.node_tree.nodes.active=node
        targets.append((mat,node))
    if kind=='BaseColor':
        scene.render.bake.use_pass_direct=False; scene.render.bake.use_pass_indirect=False; scene.render.bake.use_pass_color=True
        bpy.ops.object.bake(type='DIFFUSE')
    elif kind=='Normal': bpy.ops.object.bake(type='NORMAL',normal_space='TANGENT')
    else: bpy.ops.object.bake(type='ROUGHNESS')
    img.save(); imgs[kind]=img
    for mat,node in targets: mat.node_tree.nodes.remove(node)

baked=bpy.data.materials.new('H15_v003_2048_Baked'); baked.use_nodes=True
n=baked.node_tree.nodes; l=baked.node_tree.links; p=next(x for x in n if x.type=='BSDF_PRINCIPLED')
for kind,socket in [('BaseColor','Base Color'),('Roughness','Roughness')]:
    t=n.new('ShaderNodeTexImage'); t.image=imgs[kind]; l.new(t.outputs['Color'],p.inputs[socket])
t=n.new('ShaderNodeTexImage'); t.image=imgs['Normal']; normal=n.new('ShaderNodeNormalMap')
l.new(t.outputs['Color'],normal.inputs['Color']); l.new(normal.outputs['Normal'],p.inputs['Normal'])
lod0.data.materials.clear(); lod0.data.materials.append(baked)
for p in lod0.data.polygons: p.material_index=0
lod0['lod_level']=0; lod0['front_axis']='-Y'

lod1=lod0.copy(); lod1.data=lod0.data.copy(); lod1.name='H15_EntranceShop_LOD1'
col1=bpy.data.collections.new('H15_LOD1'); scene.collection.children.link(col1); col1.objects.link(lod1)
mod=lod1.modifiers.new('Reduce LOD1','DECIMATE'); mod.ratio=.40
bpy.ops.object.select_all(action='DESELECT'); lod1.select_set(True); bpy.context.view_layer.objects.active=lod1
bpy.ops.object.modifier_apply(modifier=mod.name)
lod1.data.validate()
bm=bmesh.new(); bm.from_mesh(lod1.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(lod1.data); bm.free()
lod1['lod_level']=1; lod1.hide_render=True
lod0.hide_set(True); lod1.hide_set(True)

# Review and saved Blender scene show the full procedural shading. The exported
# LOD meshes still use the three explicitly baked and embedded 2048 maps.
for ob in objects: ob.hide_render=False
lod0.hide_render=True

sun_data=bpy.data.lights.new('Warm sun 25 degrees','SUN'); sun=bpy.data.objects.new('Warm sun 25 degrees',sun_data); scene.collection.objects.link(sun)
sun_data.color=(1,.8,.6); sun_data.energy=2.2; sun_data.angle=math.radians(3)
sun.rotation_euler=Vector((-4,7,-3.76)).to_track_quat('-Z','Y').to_euler()
scene.world.use_nodes=True; bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs['Color'].default_value=(.45,.49,.54,1); bg.inputs['Strength'].default_value=.8
scene.view_settings.view_transform='AgX'; scene.cycles.samples=64; scene.cycles.use_denoising=True
ground=box('RENDER ONLY ground',(0,0,-.28),(19,17,.46),2); objects.remove(ground)

def camera(name,loc,target,scale):
    data=bpy.data.cameras.new(name); ob=bpy.data.objects.new(name,data); scene.collection.objects.link(ob)
    ob.location=loc; ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    data.type='ORTHO'; data.ortho_scale=scale; return ob

cams=[camera('Front',(0,-13,5.4),(0,0,2.5),11.9),camera('Back',(0,13,5.4),(0,0,2.5),11.9),
      camera('Left',(-13,0,5.4),(0,0,2.5),10.4),camera('Right',(13,0,5.4),(0,0,2.5),10.4)]
scene.render.resolution_percentage=100; scene.render.resolution_x=640; scene.render.resolution_y=480
for cam,tag in zip(cams,('front','back','left','right')):
    scene.camera=cam; scene.render.filepath=os.path.join(ROOT,'_view_'+tag+'_v003.png'); bpy.ops.render.render(write_still=True)
cmpcam=camera('Reference angle right foreground',(8.0,-7.6,2.35),(1.65,-1.30,3.25),10.8)
cmpcam.data.type='PERSP'; cmpcam.data.lens=37
scene.camera=cmpcam; scene.render.resolution_x=840; scene.render.resolution_y=720
scene.render.filepath=os.path.join(ROOT,'_view_compare_v003.png'); bpy.ops.render.render(write_still=True)
scene.camera=cams[0]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT,'H15_EntranceShop_v003.blend'))
for ob in objects: ob.hide_render=True
lod0.hide_render=False
lod0.hide_set(False); lod1.hide_set(False)
bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT'); lod0.select_set(True); lod1.select_set(True); bpy.context.view_layer.objects.active=lod0
bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT,'H15_EntranceShop_v003.glb'),export_format='GLB',use_selection=True,export_yup=True,export_normals=True,export_materials='EXPORT')
stats={'lod0_tris':sum(len(p.vertices)-2 for p in lod0.data.polygons),'lod1_tris':sum(len(p.vertices)-2 for p in lod1.data.polygons),
       'source_objects':len(objects),'dimensions':tuple(round(x,3) for x in lod0.dimensions),'materials':len(M)}
open(os.path.join(ROOT,'stats_v003.json'),'w',encoding='utf-8').write(json.dumps(stats,indent=2))
print('H15_V003_STATS',json.dumps(stats))
