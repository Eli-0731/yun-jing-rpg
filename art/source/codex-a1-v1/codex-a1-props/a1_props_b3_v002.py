"""B3 revision: PR07 vegetables and PR10 sundries only. Blender 5.2 background."""
import bpy, math, random, os, json, bmesh
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'out')
os.makedirs(OUT, exist_ok=True)
# Reuse the original procedural materials and elementary modeling functions,
# without running its asset creation, bake, export or render loop.
with open(os.path.join(ROOT, 'a1_props_b3.py'), encoding='utf-8') as handle:
    original = handle.read().split("assets={'PR07':")[0]
exec(compile(original, 'a1_props_b3.py', 'exec'), globals())

M.update({
 'cabbage_white': mat('cabbage_white_v002',(.58,.65,.43),(.89,.91,.70),.89,22,.0015),
 'cabbage_pale': mat('cabbage_pale_v002',(.27,.46,.13),(.59,.75,.30),.86,28,.002),
 'cabbage_cream': mat('cabbage_cream_v002',(.76,.76,.52),(.94,.92,.72),.91,19,.001),
 'radish_stripe': mat('radish_stripe_v002',(.43,.40,.30),(.71,.69,.55),.96,38,.001),
 'copper': mat('dull_copper_v002',(.25,.14,.055),(.62,.39,.14),.6,26,.001,metal=.55),
})
KEY[:] = list(M)

def leaf_panel(m,x,y,ang,height,width,outer,seed):
    """Broad upright napa leaf, white petiole below and wrinkled green blade above."""
    ca,sa=math.cos(ang),math.sin(ang)
    ns,nt=8,4
    for segment in (0,1):
        v=[]; f=[]
        for side in (0,1):
            for i in range(ns):
                t=(i/(ns-1))*.50 + segment*.50
                # The maximum radius is near mid-height; only the lip turns out.
                rr=.027 + (.062 if outer else .048)*math.sin(math.pi*t)**.8 + .010*t**8
                z=.012+height*t + (.009 if outer else 0)*t**8
                hw=width*(.35+.65*math.sin(math.pi*(.06+.85*t)))
                for j in range(nt):
                    u=2*j/(nt-1)-1
                    wave=(.0025 if t>.47 else .0003)*math.sin(19*t+seed+u*9)*(abs(u)**1.2)
                    r=rr + wave + .004*u*u*math.sin(math.pi*t)
                    xx=x+r*ca-hw*u*sa
                    yy=y+r*sa+hw*u*ca
                    zz=z+.0025*math.sin(13*t+u*8+seed)*abs(u)*(t>.47) + (.0015 if side else 0)
                    v.append((xx,yy,zz))
        for side in (0,1):
            off=side*ns*nt
            for i in range(ns-1):
                for j in range(nt-1):
                    a=off+i*nt+j;b=a+1;c=a+nt+1;d=a+nt
                    f.append((a,b,c,d) if side==0 else (d,c,b,a))
        for i in range(ns-1):
            for j in (0,nt-1):
                a=i*nt+j;b=a+nt;f.append((a,b,b+ns*nt,a+ns*nt))
        ma='cabbage_white' if segment==0 else ('leaf_yellow' if outer and seed%4==0 else 'cabbage_pale')
        m.add(v,f,ma)
    # Wide white midrib survives the join between white petiole and green blade.
    tube(m,[(x+(.029+.054*math.sin(math.pi*t)**.8)*ca,
             y+(.029+.054*math.sin(math.pi*t)**.8)*sa,
             .013+height*t) for t in [i/12 for i in range(10)]],
         .008 if outer else .006,'cabbage_white',6)
    # A yellow narrow outer margin and a few actual nicks/holes.
    if outer and seed%3==0:
        for u in (-1,1):
            tube(m,[(x+(.027+.062*math.sin(math.pi*t)**.8)*ca-width*u*sa,
                     y+(.027+.062*math.sin(math.pi*t)**.8)*sa+width*u*ca,
                     .012+height*t) for t in (.60,.70,.80,.90,.99)],
                 .0015,'leaf_yellow',3)

def cut_cabbage(m,x,y):
    """A forward-facing cut plane with nested white/green laminae."""
    # Solid rear half gives the cut head its real 0.2 m depth.
    Nbody=14;Hbody=13;v=[];f=[]
    for i in range(Hbody):
        t=i/(Hbody-1);r=.102*max(.02,math.sin(math.pi*t))**.72
        for j in range(Nbody):
            a=math.pi+math.pi*j/(Nbody-1)
            v.append((x+r*math.cos(a),y+r*math.sin(a),.008+.368*t))
    for i in range(Hbody-1):
        for j in range(Nbody-1):
            a=i*Nbody+j;f.append((a,a+1,a+1+Nbody,a+Nbody))
    m.add(v,f,'cabbage_pale')
    # Third head: omit forward outer leaves so the section remains visible.
    for j in range(8):
        a=math.tau*j/8
        if math.sin(a)>.25: continue
        leaf_panel(m,x,y,a,.365,.048,True,30+j)
    # Oval half-section, built as concentric bands, facing +Y.
    radii=[(.105,.187,'cabbage_pale'),(.084,.169,'cabbage_white'),
           (.064,.145,'cabbage_pale'),(.047,.120,'cabbage_white'),
           (.028,.087,'cabbage_cream'),(.006,.035,'cabbage_white')]
    N=28
    for k,((rx,h,ma),(rx2,h2,_)) in enumerate(zip(radii[:-1],radii[1:])):
        v=[];f=[]
        for r,hh,yy in ((rx,h,y+.021+k*.0008),(rx2,h2,y+.022+k*.0008)):
            for j in range(N):
                a=math.tau*j/N
                v.append((x+r*math.cos(a),yy,.192+hh*math.sin(a)))
        for j in range(N):f.append((j,(j+1)%N,N+(j+1)%N,N+j))
        m.add(v,f,ma)
    box(m,(x,y+.025,.192),(.013,.003,.058),'cabbage_cream')

def cabbage_v2(m,x,y,cut=False,seed=0):
    if cut:
        cut_cabbage(m,x,y);return
    # Core closes gaps between ten overlapping broad outer leaves.
    lathe(m,x,y,0,[(0,.032),(.04,.068),(.14,.079),(.26,.070),(.35,.038),(.375,.011)],'cabbage_pale',20)
    for j in range(9):
        leaf_panel(m,x,y,math.tau*(j+.15)/9,.365+((j%3)-1)*.008,.055,True,seed+j)
    for j in range(6):
        leaf_panel(m,x,y,math.tau*(j+.35)/6,.37,.044,False,seed+20+j)

def radish_v2(m,x,y,seed):
    # 8.4 cm maximum diameter, retained across much of the middle.
    profile=[(0,.002),(.025,.010),(.07,.025),(.12,.039),(.18,.042),
             (.24,.041),(.30,.037),(.345,.026),(.365,.010)]
    lathe(m,x,y,0,profile,'radish',20)
    # Soil follows the lower third, interrupted rather than a perfect stripe.
    for j in range(12):
        a=math.tau*j/12
        z=.075+.014*(j%3)
        tube(m,[(x+.027*math.cos(a+q*.14),y+.027*math.sin(a+q*.14),z+.008*q)
                for q in range(3)],.0025,'soil',4)
    for z,r in ((.095,.034),(.13,.040),(.17,.042),(.22,.041),(.265,.039)):
        tube(m,[(x+r*math.cos(math.tau*j/32),y+r*math.sin(math.tau*j/32),z+.001*math.sin(j*.8+seed))
                for j in range(32)],.00075,'radish_stripe',3,True)
    for j in range(6):
        a=math.tau*j/6+seed*.4
        z=.08+j*.032;r=.026 if z<.14 else .039
        tube(m,[(x+r*math.cos(a),y+r*math.sin(a),z),
                (x+(r+.019)*math.cos(a+.3),y+(r+.019)*math.sin(a+.3),z-.023)],.001,'radish',3)
    tube(m,[(x,y,.01),(x+.010,y-.005,-.015)],.002,'radish',4)
    for j in range(5):
        a=math.tau*j/5
        leaf(m,(x+.011*math.cos(a),y+.011*math.sin(a),.36),.13,.055,a,'leaf',seed+j,.055)

def pakchoi(m,x,y,ang,seed):
    dx,dy=math.cos(ang),math.sin(ang)
    # Six plants lie radially in the basket: bulbous white stalk then rounded spoon blade.
    tube(m,[(x,y,.061),(x+.025*dx,y+.025*dy,.071),
            (x+.053*dx,y+.053*dy,.078)],.010,'cabbage_white',7)
    n=9;v=[];f=[]
    for side in (0,1):
        for i in range(n):
            t=i/(n-1);cx=x+(.052+.075*t)*dx;cy=y+(.052+.075*t)*dy
            hw=.030*(math.sin(math.pi*(.05+.91*t))**.5)
            for j in range(5):
                u=j/2-1
                v.append((cx-u*dy*hw,cy+u*dx*hw,.08+.014*math.sin(math.pi*t)+.006*u*u-(.0015 if side else 0)))
    for side in (0,1):
        off=side*n*5
        for i in range(n-1):
            for j in range(4):
                a=off+i*5+j;f.append((a,a+1,a+6,a+5) if side==0 else (a+5,a+6,a+1,a))
    m.add(v,f,'cabbage_pale')
    tube(m,[(x+(.052+.075*t)*dx,y+(.052+.075*t)*dy,.081+.014*math.sin(math.pi*t))
            for t in (0,.25,.5,.75,1)],.002,'cabbage_white',4)

def vegetables_v2():
    m=Mesh('PR07_VegetableSet_v002')
    cabbage_v2(m,-.51,-.08,seed=1)
    cabbage_v2(m,-.25,.15,seed=16)
    cabbage_v2(m,-.02,-.07,cut=True,seed=27)
    for i,(x,y) in enumerate(((.28,-.25),(.42,-.16),(.54,-.25),(.64,-.11))):
        radish_v2(m,x,y,i)
    pumpkin(m,-.34,-.36,.15,1);pumpkin(m,-.13,-.38,.12,2)
    basket(m,.30,.32,.22,.065)
    for i in range(6):
        a=math.tau*i/6
        pakchoi(m,.30+.052*math.cos(a),.32+.052*math.sin(a),a,i)
    return m.finish()

def pivot_finish(m,pivot,name):
    lo=[min(v[i] for v in m.v) for i in range(3)]
    hi=[max(v[i] for v in m.v) for i in range(3)]
    shifted=((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2])
    ob=m.finish();ob.name=name
    delta=Vector(pivot)-Vector(shifted)
    for vert in ob.data.vertices: vert.co-=delta
    ob.data.update()
    return ob

def steelyard_v2():
    m=Mesh('PR10_Steelyard_v002')
    # Hook top / pivot (0,0,0); all useful parts are below it.
    tube(m,[(0,0,0),(.025,0,-.008),(.033,0,-.028),(.014,0,-.041)],.006,'iron',7)
    tube(m,[(0,0,-.037),(0,0,-.11)],.003,'straw',5)
    tube(m,[(0,0,-.11),(-.025,0,-.16),(-.02,0,-.22)],.004,'straw',5)
    # 0.74 m lightly tapered wood beam.
    tube(m,[(x,0,-.205-.014*x) for x in (-.30,-.15,0,.17,.32,.44)],.009,'wood',8)
    for i in range(25):
        x=-.27+i*.028
        ring(m,x,0,-.205-.014*x,.0093,.0017,'copper',8) if i%5==0 else None
        # Small copper dots, visible in a row from the front.
        tube(m,[(x,.010,-.197-.014*x),(x,.011,-.195-.014*x)],.0022,'copper',5)
    # Three suspension strings converge above the shallow pan.
    panx=-.26;panz=-.57
    for j in range(3):
        a=math.tau*j/3
        tube(m,[(panx,0,-.215),(panx+.105*math.cos(a),.105*math.sin(a),panz+.026)],.0026,'straw',4)
    lathe(m,panx,0,panz,[(0,.018),(.006,.096),(.024,.118),(.034,.116),(.023,.105)],'copper',28)
    ring(m,panx,0,panz+.031,.116,.004,'copper',28)
    # Iron weight hangs from a sliding hook on the long arm.
    tube(m,[(.27,0,-.208),(.27,0,-.29),(.28,0,-.32)],.003,'iron',5)
    lathe(m,.28,0,-.43,[(0,.015),(.015,.040),(.055,.051),(.095,.045),(.113,.014)],'iron',18)
    return pivot_finish(m,(0,0,0),'PR10_Steelyard_SOURCE')

def hanging_basket(i,r,h,location):
    m=Mesh('PR10_HangingBasket_%02d_v002'%i)
    basket(m,0,0,r,h)
    # Short single top rope above the curved handle.
    tube(m,[(-r*.8,0,h*.84),(-r*.38,0,h+.14),(0,0,h+.17),
            (r*.38,0,h+.14),(r*.8,0,h*.84)],.004,'bamboo_dark',5)
    tube(m,[(0,0,h+.17),(0,0,h+.27)],.003,'straw',5)
    tube(m,[(0,0,h+.27),(.018,0,h+.285),(.024,0,h+.27)],.003,'straw',5)
    ob=pivot_finish(m,(0,0,h+.285),'PR10_HangingBasket_%02d_SOURCE'%i)
    ob.location=location
    return ob

def sundries_v2():
    m=Mesh('PR10_Sundries_v002')
    # Retain the v001 crate and six nested bowls, with their dimensions and materials.
    for i in range(6):
        z=.015+i*.039;x=-.04;y=-.31
        lathe(m,x,y,z,[(0,.035),(.012,.072),(.036,.093),(.048,.102),(.050,.099),(.039,.088),(.016,.060)],'clay',20)
        ring(m,x,y,z+.048,.100,.004,'clay_dark',20)
    cx=.42;cy=-.35
    for j in range(4):box(m,(cx,cy-.14+j*.08,.012),(.35,.07,.024),'wood')
    for z in (.05,.115,.18):
        box(m,(cx-.18,cy,z),(.022,.36,.058),'wood');box(m,(cx+.18,cy,z),(.022,.36,.058),'wood')
        box(m,(cx,cy-.18,z),(.35,.022,.058),'wood');box(m,(cx,cy+.18,z),(.35,.022,.058),'wood')
    for j in range(4):box(m,(cx-.135+j*.09,cy+.235,.30),(.081,.28,.023),'wood_edge',tilt=-.85)
    for j in range(24):
        rng=random.Random(300+j);x=cx+rng.uniform(-.13,.13);y=cy+rng.uniform(-.13,.13)
        tube(m,[(x-.035,y-.015,.075),(x,y,.11+rng.random()*.07),(x+.04,y+.02,.09)],.002,'straw',3)
    ob=m.finish();ob.name='PR10_Sundries_SOURCE'
    return ob

assets={'PR07':[vegetables_v2()],
        'PR10':[sundries_v2(),steelyard_v2(),
                hanging_basket(1,.105,.10,(.22,.34,.87)),
                hanging_basket(2,.085,.085,(.47,.29,.82)),
                hanging_basket(3,.065,.07,(.46,.56,.80))]}
assets['PR10'][1].location=(-.22,.13,.91)
bpy.context.view_layer.update()

def tris(ob):return sum(len(p.vertices)-2 for p in ob.data.polygons)
def make_combined(code,objects):
    vertices=[];faces=[];indices=[];ranges=[];materials=[];mat_lookup={}
    for ob in objects:
        start=len(faces)
        offset=len(vertices)
        vertices.extend([tuple(ob.matrix_world @ v.co) for v in ob.data.vertices])
        for poly in ob.data.polygons:
            faces.append(tuple(offset+i for i in poly.vertices))
            material=ob.data.materials[poly.material_index]
            if material.name not in mat_lookup:
                mat_lookup[material.name]=len(materials);materials.append(material)
            indices.append(mat_lookup[material.name])
        ranges.append((ob,start,len(faces)))
    me=bpy.data.meshes.new(code+'_BAKE_MESH');me.from_pydata(vertices,[],faces);me.update()
    for material in materials:me.materials.append(material)
    for poly,idx in zip(me.polygons,indices):poly.material_index=idx
    combined=bpy.data.objects.new(code+'_BAKE_ONLY',me);sc.collection.objects.link(combined)
    bpy.ops.object.select_all(action='DESELECT');combined.select_set(True);bpy.context.view_layer.objects.active=combined
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(island_margin=.004,angle_limit=math.radians(66));bpy.ops.object.mode_set(mode='OBJECT')
    srcuv=me.uv_layers.active.data
    for ob,start,end in ranges:
        uv=ob.data.uv_layers.new(name='UVMap')
        for pidx in range(start,end):
            srcpoly=me.polygons[pidx];dstpoly=ob.data.polygons[pidx-start]
            for sl,dl in zip(srcpoly.loop_indices,dstpoly.loop_indices):
                uv.data[dl].uv=srcuv[sl].uv
    return combined

sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=8
sc.render.bake.margin=12;sc.render.bake.use_clear=True;sc.render.bake.normal_space='TANGENT'
exports={};stats={}
for code,objects in assets.items():
    combined=make_combined(code,objects)
    imgs={}
    for kind in ('BaseColor','Roughness','Normal'):
        img=bpy.data.images.new('T_'+code+'_'+kind+'_v002',2048,2048,alpha=False)
        img.filepath_raw=os.path.join(OUT,img.name+'.png');img.file_format='PNG'
        img.colorspace_settings.name='sRGB' if kind=='BaseColor' else 'Non-Color'
        active=[]
        for ma in combined.data.materials:
            nd=ma.node_tree.nodes.new('ShaderNodeTexImage');nd.image=img;ma.node_tree.nodes.active=nd;active.append((ma,nd))
        bpy.ops.object.select_all(action='DESELECT');combined.select_set(True);bpy.context.view_layer.objects.active=combined
        bpy.ops.object.bake(type={'BaseColor':'DIFFUSE','Roughness':'ROUGHNESS','Normal':'NORMAL'}[kind],
                            **({'pass_filter':{'COLOR'}} if kind=='BaseColor' else {}))
        img.save()
        for ma,nd in active:ma.node_tree.nodes.remove(nd)
        imgs[kind]=img
        print('BAKED',code,kind,flush=True)
    baked=bpy.data.materials.new('M_'+code+'_Baked_v002');baked.use_nodes=True
    n=baked.node_tree.nodes;n.clear();l=baked.node_tree.links
    out=n.new('ShaderNodeOutputMaterial');p=n.new('ShaderNodeBsdfPrincipled');l.new(p.outputs['BSDF'],out.inputs['Surface'])
    c=n.new('ShaderNodeTexImage');c.image=imgs['BaseColor'];l.new(c.outputs['Color'],p.inputs['Base Color'])
    r=n.new('ShaderNodeTexImage');r.image=imgs['Roughness'];l.new(r.outputs['Color'],p.inputs['Roughness'])
    no=n.new('ShaderNodeTexImage');no.image=imgs['Normal'];nn=n.new('ShaderNodeNormalMap');l.new(no.outputs['Color'],nn.inputs['Color']);l.new(nn.outputs['Normal'],p.inputs['Normal'])
    root=bpy.data.objects.new(code+'_ROOT_v002',None);sc.collection.objects.link(root)
    delivered=[]
    for source in objects:
        ob=source.copy();ob.data=source.data.copy();sc.collection.objects.link(ob)
        ob.name='PR10_Steelyard' if source.name=='PR10_Steelyard_SOURCE' else source.name.replace('_SOURCE','_LOD0')
        ob.data.materials.clear();ob.data.materials.append(baked)
        ob.parent=root;ob.matrix_parent_inverse=root.matrix_world.inverted()
        if code=='PR07' and tris(ob)>30000:
            bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
            cap=ob.modifiers.new('PR07_triangle_budget','DECIMATE');cap.ratio=.995
            bpy.ops.object.modifier_apply(modifier=cap.name)
        lod=ob.copy();lod.data=ob.data.copy();sc.collection.objects.link(lod)
        lod.name=source.name.replace('_SOURCE','_LOD1');lod.parent=root
        bpy.ops.object.select_all(action='DESELECT');lod.select_set(True);bpy.context.view_layer.objects.active=lod
        dec=lod.modifiers.new('Reduce_to_40pct','DECIMATE');dec.ratio=.4
        bpy.ops.object.modifier_apply(modifier=dec.name)
        bm=bmesh.new();bm.from_mesh(lod.data)
        bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.000001)
        bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=.000001)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        bm.to_mesh(lod.data);bm.free();lod.data.validate(clean_customdata=True);lod.data.update()
        source.hide_render=True;source.hide_set(True);lod.hide_render=True;lod.hide_set(True)
        delivered.append((ob,lod))
    combined.hide_render=True;combined.hide_set(True)
    exports[code]=(root,delivered)
    stats[code]={'lod0_tris':sum(tris(a) for a,b in delivered),
                 'lod1_tris':sum(tris(b) for a,b in delivered),
                 'parts':{a.name:tris(a) for a,b in delivered}}
    print('ASSET',code,stats[code],flush=True)

world=bpy.data.worlds.new('A1_PaleBlueSky');sc.world=world;world.use_nodes=True
bg=world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.59,.72,.88,1);bg.inputs['Strength'].default_value=.8
sun_data=bpy.data.lights.new('A1_WarmSun','SUN');sun=bpy.data.objects.new('A1_WarmSun',sun_data);sc.collection.objects.link(sun)
sun_data.color=(1,.8,.6);sun_data.energy=2.3;sun.rotation_euler=(math.radians(65),math.radians(-22),math.radians(-32))
ground=bpy.data.materials.new('M_review_ground');ground.diffuse_color=(.34,.29,.22,1)
bpy.ops.mesh.primitive_plane_add(size=4);plane=bpy.context.object;plane.name='REVIEW_GROUND';plane.data.materials.append(ground)
camdata=bpy.data.cameras.new('CHECK_CAMERA');cam=bpy.data.objects.new('CHECK_CAMERA',camdata);sc.collection.objects.link(cam);sc.camera=cam
camdata.type='ORTHO';sc.cycles.samples=64;sc.cycles.use_denoising=True;sc.view_settings.view_transform='AgX'
sc.render.image_settings.file_format='PNG';sc.render.resolution_x=1100;sc.render.resolution_y=850;sc.render.resolution_percentage=100
for code,(root,parts) in exports.items():
    for other,(_,otherparts) in exports.items():
        for ob,lod in otherparts:ob.hide_render=(other!=code)
    cam.location=(1.35,2.25,1.4);cam.rotation_euler=(Vector((.02,.04,.31))-cam.location).to_track_quat('-Z','Y').to_euler()
    camdata.ortho_scale=1.70 if code=='PR07' else 1.75
    sc.render.filepath=os.path.join(OUT,'check_'+code+'_v002.png')
    bpy.ops.render.render(write_still=True)
    bpy.ops.object.select_all(action='DESELECT')
    root.select_set(True)
    for ob,lod in parts:
        ob.select_set(True);lod.hide_set(False);lod.select_set(True);lod.hide_render=False
    bpy.context.view_layer.objects.active=parts[0][0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,code+'_MarketProp_v002.glb'),export_format='GLB',use_selection=True,
                              export_image_format='AUTO',export_materials='EXPORT',export_normals=True,export_apply=True)
    for ob,lod in parts:lod.hide_set(True);lod.hide_render=True
for root,parts in exports.values():
    for ob,lod in parts:ob.hide_render=False
sc.render.filepath='//out/check_PR10_v002.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'A1_MarketProps_B3_v002.blend'))
with open(os.path.join(OUT,'stats_b3_v002.json'),'w',encoding='utf-8') as f:json.dump(stats,f,ensure_ascii=False,indent=2)
print('DONE',json.dumps(stats),flush=True)
