import bpy, math, random, os, json
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
random.seed(15)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0

def mat(name, color, rough=0.85, noise=0.16, scale=55):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    n=m.node_tree.nodes; l=m.node_tree.links; p=next(x for x in n if x.type=='BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value=rough
    tex=n.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=scale; tex.inputs['Detail'].default_value=3
    ramp=n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=0.2; ramp.color_ramp.elements[1].position=0.8
    ramp.color_ramp.elements[0].color=tuple(max(0,c*(1-noise)) for c in color)+(1,)
    ramp.color_ramp.elements[1].color=tuple(min(1,c*(1+noise)) for c in color)+(1,)
    l.new(tex.outputs['Fac'],ramp.inputs[0]); l.new(ramp.outputs['Color'],p.inputs['Base Color'])
    bump=n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.15; bump.inputs['Distance'].default_value=.028
    l.new(tex.outputs['Fac'],bump.inputs['Height']); l.new(bump.outputs['Normal'],p.inputs['Normal'])
    return m

M=[
 mat('M_plaster_lime',(0.64,.58,.47),.96,.16,45),
 mat('M_plaster_smoke',(.48,.43,.35),.98,.24,60),
 mat('M_earth_brick',(.37,.28,.20),.98,.25,32),
 mat('M_stone',(.29,.28,.25),.91,.22,50),
 mat('M_moss',(.17,.23,.12),1,.4,38),
 mat('M_old_wood',(.23,.16,.105),.9,.28,75),
 mat('M_wood_dark',(.13,.105,.076),.96,.25,66),
 mat('M_roof_tile',(.155,.15,.135),.92,.23,90),
 mat('M_roof_worn',(.23,.22,.19),.98,.28,90),
 mat('M_cloth',(.50,.37,.23),.94,.16,38),
 mat('M_cloth_patch',(.31,.28,.23),.99,.2,40),
 mat('M_corn',(.68,.42,.07),.86,.12,55),
 mat('M_chilli',(.42,.045,.025),.68,.18,45),
 mat('M_pottery',(.27,.18,.12),.64,.17,60),
 mat('M_bamboo',(.38,.30,.16),.88,.14,65),
 mat('M_dark_opening',(.055,.038,.025),1,.1,70),
]
objects=[]

def add_mesh(name, verts, faces, mi, uv_seed=None):
    mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update()
    ob=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(ob); ob.data.materials.append(M[mi]); objects.append(ob)
    uv=mesh.uv_layers.new(name='UVMap')
    col=mi%4; row=mi//4; inset=.005; step=.25
    for poly in mesh.polygons:
        for loop_i in poly.loop_indices:
            v=mesh.vertices[mesh.loops[loop_i].vertex_index].co
            a=(v.x*.19+v.y*.07+v.z*.035)%1; b=(v.z*.17+v.y*.11+v.x*.04)%1
            uv.data[loop_i].uv=(col*step+inset+a*(step-2*inset),row*step+inset+b*(step-2*inset))
    return ob

def cube(name, pos, dim, mi):
    x,y,z=pos; a,b,c=[v/2 for v in dim]
    v=[(x+sx*a,y+sy*b,z+sz*c) for sz in (-1,1) for sy in (-1,1) for sx in (-1,1)]
    return add_mesh(name,v,[(2,3,1,0),(5,7,6,4),(1,5,4,0),(6,7,3,2),(4,6,2,0),(3,7,5,1)],mi)

def beam(name,a,b,width,mi):
    av,bv=Vector(a),Vector(b); d=bv-av; center=(av+bv)/2
    q=d.to_track_quat('Z','Y'); hw=width/2; hz=d.length/2
    v=[tuple(center+q@Vector((sx*hw,sy*hw,sz*hz))) for sz in (-1,1) for sy in (-1,1) for sx in (-1,1)]
    return add_mesh(name,v,[(2,3,1,0),(5,7,6,4),(1,5,4,0),(6,7,3,2),(4,6,2,0),(3,7,5,1)],mi)

def plane(name, pts, mi): return add_mesh(name,pts,[tuple(range(len(pts)))],mi)

def cylinder(name, pos, r, depth, mi, n=10, axis='Z'):
    vs=[]
    for h in (-depth/2,depth/2):
        for k in range(n):
            a=2*math.pi*k/n
            x,y,z=pos
            if axis=='Z': vs.append((x+r*math.cos(a),y+r*math.sin(a),z+h))
            elif axis=='Y': vs.append((x+r*math.cos(a),y+h,z+r*math.sin(a)))
            else: vs.append((x+h,y+r*math.cos(a),z+r*math.sin(a)))
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    fs += [(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]
    return add_mesh(name,vs,fs,mi)

# Stone footings, plaster walls and openings; -Y is the facade.
cube('foundation_core',(0,0,.32),(8.8,5.8,.64),3)
for side in (-1,1):
    y=side*2.91
    for i in range(22):
        x=-4.23+i*.395; z=.10+(i%2)*.28
        cube('dry_stone_front_back',(x,y,z+.17),(.39,.13,.34),3 if i%6 else 4)
    x=side*4.42
    for i in range(15):
        y=-2.75+i*.39
        cube('dry_stone_side',(x,y,.2+(i%2)*.25),(.15,.39,.38),3)

# Wall segments leave actual openings on the front.
for x0,x1 in [(-4.35,-3.5),(-2.42,-1.58),(-.36,.45),(3.62,4.35)]:
    cube('front_lime_wall',((x0+x1)/2,-2.8,1.91),(x1-x0,.25,2.58),0)
cube('above_living_window',(-2.96,-2.8,2.94),(1.08,.25,.52),0)
cube('below_living_window',(-2.96,-2.8,.94),(1.08,.25,.64),0)
cube('above_living_door',(.045,-2.8,2.92),(.81,.25,.55),0)
cube('shop_lintel',(2.035,-2.8,2.99),(3.18,.25,.4),0)
cube('front_dark_shop',(2.035,-2.68,1.8),(3.1,.035,2.12),15)
cube('window_dark',(-2.96,-2.67,1.94),(1.04,.025,1.43),15)
cube('living_door',(.045,-2.92,1.7),(.72,.07,2.17),5)
cube('back_wall',(0,2.82,1.9),(8.65,.23,2.6),0)
for x in (-4.28,4.28): cube('side_wall',(x,0,1.91),(.22,5.56,2.58),0)

# Gable ends and roof base; ridge follows Y.
for sy in (-1,1):
    y=sy*2.82
    plane('gable_lime',[(-4.34,y,3.17),(4.34,y,3.17),(0,y,5.38)],0)
for side in (-1,1):
    vs=[(0,-3.19,5.41),(side*4.75,-3.19,3.10),(side*4.75,3.19,3.10),(0,3.19,5.41)]
    plane('roof_underlay',vs,6)

# Timber posts, facade lintel, frieze, cracks and lattice.
for x in (-4.21,-3.51,-2.4,-1.59,-.42,.47,3.62,4.22):
    cube('weathered_front_post',(x,-2.99,1.92),(.105,.16,2.62),5)
cube('eave_beam',(0,-3.08,3.22),(8.8,.22,.19),5)
for y in (-2.9,2.9):
    for x in (-4.3,4.3): cube('corner_post',(x,y,1.98),(.15,.15,2.5),5)
for x in [-3.52,-3.15,-2.78,-2.41]:
    cube('window_vertical',(x,-2.99,1.94),(.045,.07,1.38),5)
for z in [1.39,1.72,2.05,2.38,2.65]:
    cube('window_horizontal',(-2.96,-3.0,z),(1.12,.07,.045),5)
for x in [-.20,.14,.32]: cube('door_plank',(x,-2.99,1.7),(.02,.025,2.04),6)
cylinder('door_pull',(.32,-3.04,1.65),.055,.04,14,8,'Y')

# Cracked plaster / exposed earth and local staining on all walls.
for side in (-1,1):
    yy=side*2.96
    for i in range(19):
        x=random.uniform(-4.0,4.0)
        if side==-1 and ((-3.5<x<-2.4) or (-.4<x<.48) or (.5<x<3.6)): continue
        z=random.uniform(.66,2.55); w=random.uniform(.18,.56); h=random.uniform(.1,.5)
        plane('broken_plaster_patch',[(x-w,yy,z-h*.2),(x-w*.4,yy,z+h*.35),(x+w*.3,yy,z+h*.5),(x+w,yy,z),(x+w*.4,yy,z-h*.5)],2 if i%3 else 1)
    for i in range(8):
        x=random.uniform(-4,4); z=random.uniform(.9,2.8)
        cube('rain_stain',(x,yy+(0.009 if side>0 else -.009),z),(.045,.006,random.uniform(.2,.8)),1)
for x in (-4.4,4.4):
    for i in range(9):
        y=random.uniform(-2.5,2.5); z=random.uniform(.7,2.7)
        w=random.uniform(.12,.36); h=random.uniform(.10,.30)
        plane('side_plaster_peel',[(x,y-w,z-h*.3),(x,y-w*.4,z+h),(x,y+w*.3,z+h*.8),(x,y+w,z-h*.1),(x,y+w*.1,z-h)],2 if i%2 else 1)

# Real separate pan and cap tiles, with curled ridge ends and broken tiles.
def tile(name, x,y,z, side, curved, mi):
    L=.44; W=.39; vs=[]
    slope=2.31/4.75
    for t in (0,1):
        xx=x+side*t*L*.9; zz=z-t*L*.9*slope
        for j in range(5):
            u=(j-2)/2
            lift=(1-u*u)*(.055 if curved else -.022)
            vs.append((xx,y+u*W*.5,zz+lift))
    fs=[(j,j+1,j+6,j+5) for j in range(4)]
    add_mesh(name,vs,fs,mi)
for side in (-1,1):
    for row in range(12):
        x=side*(.22+row*.39); z=5.41-(.22+row*.39)*2.31/4.75+.025
        for col in range(17):
            y=-3.16+col*.39+(row%2)*.04
            if (row*17+col)%87==0: continue
            mi=8 if (row*31+col*7)%17<3 else 7
            tile('individual_cap_tile',x,y,z,side,True,mi)
            tile('individual_pan_tile',x+side*.16,y+.19,z-.08,side,False,7)
for y in [-3.12+i*.36 for i in range(18)]:
    cylinder('roof_ridge_cap',(0,y,5.47),.16,.36,7,8,'Y')
for sy in (-1,1):
    for s in (-1,1):
        beam('upturned_ridge_finial',(0,sy*3.0,5.47),(s*.19,sy*3.17,5.67),.12,7)
for i in range(70):
    x=random.uniform(-4.35,4.35); y=random.uniform(-2.9,2.9)
    z=5.42-abs(x)*2.31/4.75+.09
    if random.random()<.35: cube('roof_moss',(x,y,z),(.12,.16,.017),4)

# Shop's removable shutters, counter, shelves and a visibly patched awning.
for x in (.66,1.18,3.18,3.67):
    cube('shop_frame_post',(x,-3.04,2.02),(.11,.15,2.18),5)
for z in (.87,1.46): cube('market_shelf',(2.18,-3.24,z),(3.04,.43,.10),5)
for x in [3.84,4.06,4.29]:
    ob=cube('removed_shutter_plank',(x,-3.18,.98),(.18,.085,1.86),5)
    ob.rotation_euler[1]=random.uniform(-.14,.12)
for x in [.53,1.12,1.72,2.32,2.92,3.52]:
    cube('shop_shutter_plank',(x,-2.76,2.17),(.55,.055,1.36),5)
for x in [.75,3.52]:
    beam('awning_pole',(x,-2.88,2.88),(x,-4.13,2.43),.075,5)
for i in range(12):
    x0=.54+i*.26; x1=x0+.27
    y0=-3.05; y1=-4.14
    z0=2.84; z1=2.37+(.025 if i%3==0 else -.022)
    plane('patched_shop_awning',[(x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1)],10 if i in (2,8,9) else 9)
for x in [.6,3.69]: cube('shop_front_pole',(x,-4.13,1.32),(.085,.085,2.5),5)

# Shop stock: jars, vegetable baskets, grain sacks and hanging produce.
for i in range(11):
    x=.76+(i%6)*.48; y=-3.35-(i//6)*.2; z=1.55 if i<6 else .98
    cylinder('storage_jar',(x,y,z),.13,.32,13,10)
    cylinder('jar_lid',(x,y,z+.18),.15,.04,5,10)
for i in range(6):
    x=1.1+i*.46
    cylinder('woven_basket',(x,-4.05,.24),.21,.38,14,12)
    for k in range(5):
        cylinder('basket_rim',(x,-4.05,.1+k*.07),.218,.014,14,12)
for i in range(7):
    x=2.9+i*.075
    beam('corn_husk', (x,-3.16,2.9),(x+random.uniform(-.04,.04),-3.2,2.35),.055,11)
for i in range(12):
    x=3.57+i*.03
    beam('chilli_strand',(x,-3.13,2.89),(x+random.uniform(-.04,.04),-3.2,2.48-random.random()*.22),.025,12)

# Wicker sieve, ceramic crock, woodpile on side.
cylinder('wall_bamboo_sieve',(-3.91,-3.07,1.58),.35,.045,14,16,'Y')
for a in range(0,360,30):
    ang=math.radians(a)
    beam('sieve_spoke',(-3.91,-3.11,1.58),(-3.91+.31*math.cos(ang),-3.11,1.58+.31*math.sin(ang)),.012,14)
for x,y in [(-.55,-3.43),(4.13,-3.58)]:
    cylinder('earthenware_crock',(x,y,.26),.2,.47,13,12)
    cylinder('crock_lip',(x,y,.51),.23,.05,13,12)
for i in range(14):
    y=1.3+(i%4)*.23; z=.22+(i//4)*.15
    cylinder('stacked_firewood',(4.5,y,z),.09,.55,5,8,'X')

# Side lattice windows; rear service door and small lean-to.
for x in (-4.41,4.41):
    for y in (-.85,.95):
        cube('side_dark_window',(x,y,2.0),(.025,.63,.73),15)
        for yy in (y-.31,y,y+.31): cube('side_window_bar',(x+(.018 if x>0 else -.018),yy,2.0),(.05,.035,.78),5)
        for zz in (1.64,2.0,2.36): cube('side_window_bar',(x+(.018 if x>0 else -.018),y,zz),(.05,.66,.035),5)
cube('rear_dark_door',(1.45,2.96,1.66),(1.08,.05,2.03),6)
for x in (.9,2.0): cube('rear_door_frame',(x,2.99,1.68),(.08,.12,2.18),5)
cube('rear_door_lintel',(1.45,3.0,2.76),(1.18,.13,.12),5)
for x in (-3.3,-2.9,-2.5):
    cube('rear_store_shed_post',(x,3.75,1.36),(.09,.09,2.32),5)
plane('rear_small_lean_roof',[(-3.8,2.9,2.64),(-2.1,2.9,2.64),(-2.1,4.2,2.22),(-3.8,4.2,2.22)],7)
for i in range(8):
    y=2.95+i*.17
    cube('lean_roof_batten',(-2.95,y,2.61-(y-2.95)*.32),(1.7,.065,.045),8)

# Bake a 4x4 material atlas from procedural shaders using Cycles.
swatches=[]
for i,material in enumerate(M):
    col=i%4; row=i//4
    x=col*.5; y=row*.5
    ob=add_mesh('BAKE_SWATCH_'+str(i),[(x,y,0),(x+.49,y,0),(x+.49,y+.49,0),(x,y+.49,0)],[(0,1,2,3)],i)
    uv=ob.data.uv_layers.active
    for loop_i,coord in enumerate([(0,0),(1,0),(1,1),(0,1)]):
        uv.data[loop_i].uv=((col+coord[0])*.25,(row+coord[1])*.25)
    swatches.append(ob)
    objects.remove(ob)

scene.render.engine='CYCLES'; scene.cycles.device='CPU'; scene.cycles.samples=8
scene.render.bake.margin=4
for kind in ('BaseColor','Roughness','Normal'):
    img=bpy.data.images.new('T_H15_'+kind,2048,2048,alpha=False)
    img.filepath=os.path.join(ROOT,'T_H15_'+kind+'.png'); img.file_format='PNG'
    if kind!='BaseColor': img.colorspace_settings.name='Non-Color'
    nodes=[]
    for m in M:
        n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=img; m.node_tree.nodes.active=n; nodes.append((m,n))
    bpy.ops.object.select_all(action='DESELECT')
    for ob in swatches: ob.select_set(True)
    bpy.context.view_layer.objects.active=swatches[0]
    if kind=='BaseColor':
        scene.render.bake.use_pass_direct=False; scene.render.bake.use_pass_indirect=False; scene.render.bake.use_pass_color=True
        bpy.ops.object.bake(type='DIFFUSE')
    elif kind=='Roughness':
        bpy.ops.object.bake(type='ROUGHNESS')
    else:
        bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT')
    img.save()
    for m,n in nodes: m.node_tree.nodes.remove(n)

# Archive procedural swatches in the .blend but keep them out of GLB and renders.
swatch_col=bpy.data.collections.new('Procedural_Bake_Swatches'); scene.collection.children.link(swatch_col)
for ob in swatches:
    for c in list(ob.users_collection): c.objects.unlink(ob)
    swatch_col.objects.link(ob); ob.hide_render=True
swatch_col.hide_viewport=True

# Original procedural model is retained; baked export uses linked geometry copies.
proc_col=bpy.data.collections.new('Procedural_Source_LOD0'); scene.collection.children.link(proc_col)
for ob in objects:
    for c in list(ob.users_collection): c.objects.unlink(ob)
    proc_col.objects.link(ob); ob.hide_render=True
proc_col.hide_viewport=True

baked=bpy.data.materials.new('M_H15_Baked_Atlas'); baked.use_nodes=True
nt=baked.node_tree; p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
for key,socket in [('BaseColor','Base Color'),('Roughness','Roughness')]:
    n=nt.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images['T_H15_'+key]; nt.links.new(n.outputs['Color' if key=='BaseColor' else 'Color'],p.inputs[socket])
n=nt.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images['T_H15_Normal']; nn=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs['Color'],nn.inputs['Color']); nt.links.new(nn.outputs['Normal'],p.inputs['Normal'])

lod0col=bpy.data.collections.new('H15_LOD0'); scene.collection.children.link(lod0col)
copies=[]
for ob in objects:
    cp=ob.copy(); cp.data=ob.data.copy(); cp.name='LOD0_'+ob.name
    cp.data.materials.clear(); cp.data.materials.append(baked)
    lod0col.objects.link(cp); copies.append(cp)
bpy.ops.object.select_all(action='DESELECT')
for ob in copies: ob.select_set(True)
bpy.context.view_layer.objects.active=copies[0]
bpy.ops.object.join()
lod0=bpy.context.object; lod0.name='H15_EntranceShop_LOD0'
lod0.hide_render=False
lod0['lod_level']=0
lod0['front_axis']='-Y'

# LOD1 decimation preserves the overall silhouette while reducing fine repeat geometry.
lod1=lod0.copy(); lod1.data=lod0.data.copy(); lod1.name='H15_EntranceShop_LOD1'; lod0col.objects.unlink(lod1) if lod1.name in lod0col.objects else None
lod1col=bpy.data.collections.new('H15_LOD1'); scene.collection.children.link(lod1col); lod1col.objects.link(lod1)
mod=lod1.modifiers.new('LOD1_40_percent','DECIMATE'); mod.ratio=.4
bpy.ops.object.select_all(action='DESELECT'); lod1.select_set(True); bpy.context.view_layer.objects.active=lod1
bpy.ops.object.modifier_apply(modifier=mod.name)
lod1['lod_level']=1; lod1.hide_render=True; lod1.hide_set(True)

sun_data=bpy.data.lights.new('Warm_25deg_Sun','SUN'); sun=bpy.data.objects.new('Warm_25deg_Sun',sun_data); scene.collection.objects.link(sun)
sun_data.color=(1,.8,.6); sun_data.energy=2.2; sun_data.angle=math.radians(3)
sun.rotation_euler=Vector((-4.0,7.0,-3.76)).to_track_quat('-Z','Y').to_euler()
scene.world.use_nodes=True
bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs['Color'].default_value=(.42,.48,.57,1)
bg.inputs['Strength'].default_value=.75
scene.view_settings.view_transform='AgX'
scene.cycles.samples=64
scene.cycles.use_denoising=True
scene.render.image_settings.file_format='PNG'
scene.render.resolution_percentage=100
ground=cube('RENDER_GROUND',(0,0,-.25),(18,16,.4),3)
objects.remove(ground)

def camera_at(name,loc,target,ortho=12):
    data=bpy.data.cameras.new(name); ob=bpy.data.objects.new(name,data); scene.collection.objects.link(ob)
    ob.location=loc; ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    data.type='ORTHO'; data.ortho_scale=ortho
    return ob

cams=[camera_at('Front',(0,-13,5.8),(0,0,2.5)),camera_at('Back',(0,13,5.8),(0,0,2.5)),camera_at('Left',(-13,0,5.8),(0,0,2.5)),camera_at('Right',(13,0,5.8),(0,0,2.5))]
scene.render.resolution_x=720; scene.render.resolution_y=480
for cam,tag in zip(cams,['front','back','left','right']):
    scene.camera=cam; scene.render.filepath=os.path.join(ROOT,'_view_'+tag+'.png'); bpy.ops.render.render(write_still=True)

cam=camera_at('Compare_Camera',(7.0,-8.6,3.4),(0,-.2,3.3),11.8)
scene.camera=cam; scene.render.resolution_x=840; scene.render.resolution_y=720
scene.render.filepath=os.path.join(ROOT,'_view_compare.png'); bpy.ops.render.render(write_still=True)

scene.camera=cams[0]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT,'H15_EntranceShop_v001.blend'))
lod1.hide_set(False); lod1.hide_render=False
bpy.ops.object.select_all(action='DESELECT'); lod0.select_set(True); lod1.select_set(True); bpy.context.view_layer.objects.active=lod0
bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT,'H15_EntranceShop_v001.glb'),export_format='GLB',use_selection=True,export_yup=True,export_normals=True,export_materials='EXPORT')

stats={'lod0_tris':sum(len(p.vertices)-2 for p in lod0.data.polygons),'lod1_tris':sum(len(p.vertices)-2 for p in lod1.data.polygons),'objects':len(objects),'materials':len(M),'dimensions':tuple(round(x,3) for x in lod0.dimensions)}
open(os.path.join(ROOT,'stats.json'),'w',encoding='utf8').write(json.dumps(stats,indent=2))
print('H15_STATS',json.dumps(stats))
