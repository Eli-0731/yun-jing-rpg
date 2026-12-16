"""PR12/PR13 v002 procedural rebuild. Run with Blender 5.2 background Python."""
import bpy, bmesh, math, random, os, json, struct
from math import sin, cos, pi
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'out')
R = random.Random(12013)

# Reuse only v001's primitive and material definitions. Its build/export loop is
# deliberately never executed, so every v001 deliverable stays untouched.
with open(os.path.join(ROOT, 'build_props.py'), encoding='utf8') as f:
    legacy = f.read()
exec(compile(legacy[:legacy.index('ASSETS={}')], 'build_props.py', 'exec'))
R.seed(12013)

# Warmer, weathered local palette. Original source materials remain in the blend.
M['stone'] = material('M_v002_WarmGranite', (.12,.109,.095), (.265,.245,.215), .88, .24, 34)
M['stone_light'] = material('M_v002_StoneWear', (.23,.215,.185), (.36,.335,.288), .79, .13, 38)
M['stone_dark'] = material('M_v002_MortarAndCracks', (.038,.038,.034), (.092,.087,.073), .96, .28, 42)
M['moss'] = material('M_v002_OliveVelvetMoss', (.075,.105,.019), (.205,.255,.045), .98, .43, 125)
M['moss_gold'] = material('M_v002_GoldenMoss', (.15,.185,.033), (.29,.34,.07), .96, .42, 130)
M['wood'] = material('M_v002_SplitGreyWood', (.125,.115,.103), (.32,.285,.24), .89, .28, 47)
M['wood_dark'] = material('M_v002_WetGreyWood', (.07,.066,.058), (.19,.16,.135), .82, .21, 55)
M['mud'] = material('M_v002_WetEarth', (.052,.045,.034), (.12,.105,.075), .62, .11, 24)
M['grass'] = material('M_v002_Grass', (.12,.18,.046), (.32,.39,.095), .84, .13, 68)
M['lichen'] = material('M_v002_PaleLichen', (.36,.36,.31), (.53,.52,.45), .95, .3, 100)
M['pot'] = material('M_v002_OldTerracotta', (.21,.092,.055), (.43,.22,.12), .84, .22, 44)
MATS=list(M.values()); MI={k:MATS.index(v) for k,v in M.items()}

def face(q, coords, mat):
    k=len(q.v); q.v.extend(coords); q.face(tuple(range(k,k+len(coords))),mat)

def stone_block(q, t0, t1, z0, z1, r0=.385, r1=.552, cap=False, seed=0):
    """Closed wedge with a hand-cut, subdivided exterior and broken corners."""
    rng=random.Random(seed)
    nt,nz=5,3
    rings=[]
    for j in range(nz+1):
        row=[]; z=z0+(z1-z0)*j/nz
        for i in range(nt+1):
            t=t0+(t1-t0)*i/nt
            edge=(i in (0,nt) or j in (0,nz))
            chip= -.011*rng.random() if edge and rng.random()<.45 else 0
            rr=r1+chip+(.003 if cap else .011)*rng.uniform(-1,1)
            zz=z+(.0015 if cap else .008)*rng.uniform(-1,1)
            row.append((rr*cos(t),rr*sin(t),zz))
        rings.append(row)
    k=len(q.v)
    for row in rings:q.v.extend(row)
    idx=lambda j,i:k+j*(nt+1)+i
    outer='stone_light' if cap else 'stone'
    for j in range(nz):
        for i in range(nt):q.face((idx(j,i),idx(j,i+1),idx(j+1,i+1),idx(j+1,i)),outer)
    inner=[]
    for z in (z0,z1):
        for t in (t0,t1):inner.append((r0*cos(t),r0*sin(t),z))
    h=len(q.v);q.v.extend(inner)
    q.face((h,h+2,h+3,h+1),'stone_dark')
    # end, top, and bottom faces are thin enough to read as thick blocks.
    q.face((idx(0,0),h,h+1,idx(0,nt)),'stone')
    q.face((idx(nz,nt),h+3,h+2,idx(nz,0)),outer)
    q.face((idx(0,0),idx(nz,0),h+2,h),'stone')
    q.face((idx(0,nt),h+1,h+3,idx(nz,nt)),'stone')
    # irregular short gouges on face, following rough chiselling.
    if not cap:
        for g in range(3):
            t=rng.uniform(t0+.03,t1-.03); z=rng.uniform(z0+.045,z1-.035)
            rr=r1+.016
            q.path([(rr*cos(t),rr*sin(t),z),((rr-.004)*cos(t+.012),(rr-.004)*sin(t+.012),z+.045),
                    ((rr-.003)*cos(t+.02),(rr-.003)*sin(t+.02),z+.075)],.0017,
                   'stone_dark' if g==0 else 'stone_light',4)

def moss_ribbon(q, t0,t1,z,r,width,seed):
    rng=random.Random(seed)
    segments=7; k=len(q.v)
    for i in range(segments+1):
        t=t0+(t1-t0)*i/segments
        w=width*(.60+.65*rng.random()); zz=z+rng.uniform(-.007,.007)
        for dr,dh in ((0,0),(.007,.003),(.014,.011)):
            q.v.append(((r+dr)*cos(t),(r+dr)*sin(t),zz+dh+w*rng.uniform(-.2,.2)))
    for i in range(segments):
        a=k+3*i; b=a+3
        q.face((a,b,b+1,a+1),'moss' if i%3 else 'moss_gold')
        q.face((a+1,b+1,b+2,a+2),'moss')
    for i in range(3):
        t=rng.uniform(t0,t1); zz=z+rng.uniform(-.026,.026)
        q.ellipsoid((r*cos(t),r*sin(t),zz),(.016,.016,.008),'moss',7,4,seed+i,.25)

def lathe(q,c,profile,mat,segments=18):
    k=len(q.v)
    for z,r in profile:
        for i in range(segments):
            a=2*pi*i/segments
            q.v.append((c[0]+r*cos(a),c[1]+r*sin(a),z))
    for j in range(len(profile)-1):
        for i in range(segments):
            a=k+j*segments+i;b=k+j*segments+(i+1)%segments
            q.face((a,b,b+segments,a+segments),mat)
    q.face(tuple(k+(len(profile)-1)*segments+i for i in range(segments)),mat)

def build_well():
    q=Mesh(); n=11
    # 2 staggered courses, each stone 0.31 m long, 0.26 m high and 0.17 m thick.
    for course in range(2):
        for i in range(n):
            a=2*pi*(i+.5*(course%2))/n
            t0=a+.014;t1=a+2*pi/n-.014
            stone_block(q,t0,t1,.012+.257*course,.252+.257*course,
                        seed=course*100+i)
            if i%2==0:moss_ribbon(q,t0+.015,t1-.015,.265+.257*course,.557,.012,300+course*40+i)
    # Smooth broad coping stones overhang the rough masonry by 4 cm.
    for i in range(n):
        a=2*pi*(i+.5)/n
        stone_block(q,a+.01,a+2*pi/n-.01,.524,.655,r0=.35,r1=.598,cap=True,seed=700+i)
        if i%2==0:moss_ribbon(q,a+.03,a+2*pi/n-.03,.535,.598,.014,800+i)
    # Dark inner shaft descends a metre; visible top retains open mouth.
    lathe(q,(0,0),[(-1.0,.368),(-.65,.368),(-.28,.374),(.0,.376),(.5,.375)],'stone_dark',44)
    q.tube((0,0,-1.0),(0,0,-.985),.36,.36,'stone_dark',44)
    # Wet earth forms a thin irregular ring on the ground around the well.
    for i in range(36):
        a=2*pi*i/36; b=2*pi*(i+1)/36
        r1=.66+.05*sin(i*2.67);r2=.88+.055*sin(i*1.39)
        face(q,[(r1*cos(a),r1*sin(a),.004),(r2*cos(a),r2*sin(a),.004),
                (r2*cos(b),r2*sin(b),.004),(r1*cos(b),r1*sin(b),.004)],'mud')
    # 12 cm posts have uneven knots and are locked by footstones.
    for x in (-.455,.455):
        q.path([(x,.045,.02),(x,.05,.72),(x+.008,.045,1.52)],.061,'wood',12)
        for ang in (0.2,2.0,3.6):
            xx=x+.062*cos(ang);yy=.045+.062*sin(ang)
            q.path([(xx,yy,.26),(xx+.003,yy,.59),(xx-.002,yy,1.22)],.0019,'wood_dark',4)
        for y in (-.07,.14):q.ellipsoid((x,y,.10),(.12,.115,.10),'stone',9,5,int(abs(x)*1000+y*100),.17)
    q.tube((-.52,.02,1.40),(.57,.02,1.40),.068,.067,'wood',16)
    for x in (-.43,.43):q.ring((x,.02,1.40),.071,.012,'iron',N=18,S=6)
    for i in range(20):
        a=2*pi*i/20; x=-.23+i*.024
        q.tube((x,.02+.075*cos(a),1.40+.075*sin(a)),
               (x+.03,.02+.075*cos(a+1),1.40+.075*sin(a+1)),.007,.007,'rope',5)
    q.tube((.57,.02,1.40),(.68,.02,1.40),.025,.025,'iron',9)
    q.tube((.68,.02,1.40),(.68,.02,1.18),.023,.023,'iron',9)
    q.tube((.68,.02,1.18),(.82,.02,1.18),.023,.022,'wood_light',9)
    q.path([(.01,-.07,1.39),(.0,-.10,1.14),(0,-.10,.86)],.010,'rope',7)
    # Hanging bucket with staves, wet rim and iron hoops.
    lathe(q,(0,-.10),[(.44,.128),(.50,.138),(.68,.151),(.72,.153)],'wood',14)
    for z,r in ((.49,.136),(.66,.150)):
        q.ring((0,-.10,z),r,.010,'iron',axis=(0,0,1),N=22,S=5)
    q.ring((0,-.10,.72),.153,.014,'wood_dark',axis=(0,0,1),N=22,S=5)
    for i in range(14):
        a=2*pi*i/14
        q.path([(.134*cos(a),-.10+.134*sin(a),.46),(.151*cos(a),-.10+.151*sin(a),.70)],.002,'wood_dark',4)
    q.path([(-.13,-.10,.69),(-.12,-.10,.82),(0,-.10,.88),(.12,-.10,.82),(.13,-.10,.69)],.007,'rope',6)
    # A used bucket sits by the front left of the well.
    bx,by=-.79,-.38
    lathe(q,(bx,by),[(.008,.12),(.02,.125),(.22,.155),(.25,.16)],'wood',12)
    for z,r in ((.045,.13),(.205,.151)):
        q.ring((bx,by,z),r,.009,'iron',axis=(0,0,1),N=20,S=5)
    q.ring((bx,by,.25),.16,.013,'wood_dark',axis=(0,0,1),N=20,S=5)
    q.path([(bx-.15,by,.22),(bx-.13,by,.34),(bx,by,.37),(bx+.13,by,.34),(bx+.15,by,.22)],.007,'iron',6)
    # Ceramic water jar with turned neck and lip.
    px,py=.83,-.37
    lathe(q,(px,py),[(.006,.055),(.025,.10),(.08,.135),(.15,.14),(.22,.105),(.26,.072),(.30,.065)],'pot',20)
    q.ring((px,py,.30),.071,.012,'pot',axis=(0,0,1),N=20,S=5)
    return q.obj('PR12_v002_SOURCE')

def rock_surface(c,rad,lon,lat,seed):
    x=cos(lat)*cos(lon);y=cos(lat)*sin(lon);z=sin(lat)
    # Broad asymmetry and shallow, high frequency weathering are true geometry.
    broad=1+.065*sin(3*lon+seed)+.042*cos(5*lon-2*lat+seed*.4)
    pits=.013*sin(17*lon+3*lat+seed)*sin(11*lat-5*lon)
    r=broad+pits
    # Narrow radial fissures cut into shoulders rather than floating dark strokes.
    crack=0
    for a,l0 in ((-.82,.23),(.95,.4),(2.38,.12)):
        d=abs((lon-a+.04*sin(lat*9+seed)+pi)%(2*pi)-pi)
        crack=max(crack,.035*math.exp(-(d/.023)**2)*max(0,min(1,(lat+.15)*4)))
    r-=crack
    zz=c[2]+rad[2]*z*r
    zz=max(.007,zz)
    return (c[0]+rad[0]*x*r,c[1]+rad[1]*y*r,zz)

def rock_mesh(q,c,rad,seed):
    # True subdivision level 2 followed by geometric noise displacement.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14,ring_count=9)
    ob=bpy.context.object;ob.name='TEMP_Rock_'+str(seed)
    for v in ob.data.vertices:
        xyz=v.co.copy();lon=math.atan2(xyz.y,xyz.x)
        lat=-.66+(math.asin(max(-1,min(1,xyz.z)))+pi/2)/pi*(1.53+.66)
        v.co=rock_surface(c,rad,lon,lat,seed)
    sub=ob.modifiers.new('Subsurf_2','SUBSURF');sub.levels=2;sub.render_levels=2
    tex=bpy.data.textures.new('T_RockDisplace_'+str(seed),type='CLOUDS');tex.noise_scale=.17
    disp=ob.modifiers.new('Weathered_Displacement','DISPLACE');disp.texture=tex;disp.strength=.014;disp.mid_level=.5
    bpy.context.view_layer.update()
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    k=len(q.v)
    for v in me.vertices:
        p=v.co.copy()
        if p.z<.25:p.z=.005+.245*max(0,p.z/.25)**3
        q.v.append(tuple(p))
    for p in me.polygons:q.face(tuple(k+i for i in p.vertices),'stone')
    ev.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True)

def moss_clump(q,p,normal,rad,seed,gold=False):
    rng=random.Random(seed); u=normal.cross(Vector((0,0,1)))
    if u.length<.1:u=normal.cross(Vector((0,1,0)))
    u.normalize();v=normal.cross(u).normalized()
    center=Vector(p)+normal*(.004+rad*.18)
    k=len(q.v); n=7
    for i in range(n):
        a=2*pi*i/n; rr=rad*(.72+.5*rng.random())
        pos=center+rr*(u*cos(a)+v*sin(a))
        q.v.append(tuple(pos))
    for i in range(n):
        a=2*pi*i/n;rr=rad*(.43+.17*rng.random())
        pos=center+rr*(u*cos(a)+v*sin(a))+normal*rad*(.25+.12*rng.random())
        q.v.append(tuple(pos))
    q.v.append(tuple(center+normal*rad*(.43+.2*rng.random())))
    mat='moss_gold' if gold else 'moss'
    for i in range(n):
        j=(i+1)%n
        q.face((k+i,k+j,k+n+j,k+n+i),mat)
        q.face((k+n+i,k+n+j,k+2*n),mat)

def moss_island(q,c,rad,seed,lon0,lat0,spread_lon,spread_lat,index):
    """A raised, broken-edge patch follows the stone, not a full outer shell."""
    rng=random.Random(seed*800+index)
    n=19; rings=3; k=len(q.v)
    for j in range(rings+1):
        rr=(j+.25)/(rings+.25)
        for i in range(n):
            a=2*pi*i/n
            ragged=1+.19*sin(5*a+seed)+.12*sin(9*a+index)+rng.uniform(-.10,.10)
            lon=lon0+spread_lon*rr*ragged*cos(a)
            lat=lat0+spread_lat*rr*ragged*sin(a)
            p=Vector(rock_surface(c,rad,lon,lat,seed))
            normal=Vector((cos(lat)*cos(lon)/rad[0],cos(lat)*sin(lon)/rad[1],sin(lat)/rad[2])).normalized()
            height=.018*(1-rr*.42)+rng.uniform(-.002,.004)
            q.v.append(tuple(p+normal*height))
    for j in range(rings):
        for i in range(n):
            a=k+j*n+i;b=k+j*n+(i+1)%n
            q.face((a,b,b+n,a+n),'moss_gold' if (i+j+index)%11==0 else 'moss')
    q.face(tuple(k+i for i in reversed(range(n))),'moss')

def build_rocks():
    q=Mesh()
    specs=[((-.43,0,.315),(.71,.50,.51),11),((.53,.27,.205),(.40,.35,.33),23),
           ((.43,-.40,.115),(.24,.22,.20),37)]
    for ri,(c,rad,seed) in enumerate(specs):
        start_faces=len(q.f)
        rock_mesh(q,c,rad,seed)
        rng=random.Random(seed*100)
        islands=[(-1.48,.76,.65,.31),(-.40,.58,.52,.37),(.76,.83,.70,.31),(2.28,.61,.48,.27)]
        for ix,(lo,la,sl,sa) in enumerate(islands):
            moss_island(q,c,rad,seed,lo,la,sl,sa,ix)
        count=(155,120,65)[ri]
        # Moss grows in separate lobes on upward-facing, sheltered surfaces.
        for i in range(count):
            for tries in range(30):
                lon=rng.uniform(-pi,pi);lat=rng.uniform(-.05,1.38)
                normal=Vector((cos(lat)*cos(lon)/rad[0],cos(lat)*sin(lon)/rad[1],sin(lat)/rad[2])).normalized()
                wave=sin(3*lon+seed*.3)+.6*cos(7*lon-4*lat)
                island=max(math.exp(-((lon-lo)**2/(sl*sl)+(lat-la)**2/(sa*sa)))
                           for lo,la,sl,sa in islands)
                chance=island*.96+.07*wave+.025
                if normal.z>.28 and rng.random()<chance:break
            else:continue
            p=rock_surface(c,rad,lon,lat,seed)
            size=rng.uniform(.018,.035)*(1 if ri==0 else .67 if ri==1 else .50)
            moss_clump(q,p,normal,size,seed*1000+i,gold=rng.random()<.24)
        # Small sparse transition dots beyond the dense moss edges.
        for i in range((26,16,9)[ri]):
            lon=rng.uniform(-pi,pi);lat=rng.uniform(-.13,.9)
            p=rock_surface(c,rad,lon,lat,seed)
            normal=Vector((cos(lat)*cos(lon)/rad[0],cos(lat)*sin(lon)/rad[1],sin(lat)/rad[2])).normalized()
            moss_clump(q,p,normal,rng.uniform(.006,.012),seed*2000+i,gold=i%4==0)
        # Grey-white lichen flakes and dark water trails below moss.
        for i in range((24,15,9)[ri]):
            lon=rng.uniform(-pi,pi);lat=rng.uniform(-.30,.55)
            p=Vector(rock_surface(c,rad,lon,lat,seed))
            normal=Vector((cos(lat)*cos(lon)/rad[0],cos(lat)*sin(lon)/rad[1],sin(lat)/rad[2])).normalized()
            moss_clump(q,p,normal,rng.uniform(.008,.021),'L'+str(seed)+str(i),gold=False) if False else None
            q.ellipsoid(tuple(p+normal*.003),(.014,.011,.005),'lichen',7,4,seed*300+i,.28)
        for i in range(7):
            lon=rng.uniform(-2.4,2.4);lat=.34
            pts=[]
            for j in range(5):
                la=lat-.11*j
                p=Vector(rock_surface(c,rad,lon+.018*sin(j*1.8+i),la,seed))
                normal=Vector((cos(la)*cos(lon)/rad[0],cos(la)*sin(lon)/rad[1],sin(la)/rad[2])).normalized()
                pts.append(tuple(p+normal*.003))
            q.path(pts,.0024,'stone_dark',4)
        # Thin leaf geometry and grass blades root at the rock foot.
        for i in range((25,17,12)[ri]):
            a=2*pi*i/(25 if ri==0 else 17 if ri==1 else 12)+rng.uniform(-.10,.10)
            x=c[0]+rad[0]*.86*cos(a);y=c[1]+rad[1]*.86*sin(a)
            h=rng.uniform(.075,.17)*(1 if ri==0 else .75)
            for j in range(2):
                q.blade((x,y,.008),(x+.055*cos(a+j*.45),y+.055*sin(a+j*.45),h),.013,'grass')
            if i%3==0:
                q.leaf((x+.01*cos(a),y-.025,h*.55),.064,.029,rng.uniform(-pi,pi),'grass')
        print('ROCK_TRIS',ri,sum(len(f)-2 for f in q.f[start_faces:]),flush=True)
    return q.obj('PR13_v002_SOURCE')

def uv_unwrap(ob):
    bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(island_margin=.008)
    bpy.ops.object.mode_set(mode='OBJECT')

def bake_asset(key,ob):
    ob.hide_render=False
    uv_unwrap(ob)
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=4
    sc.render.bake.use_clear=True;sc.render.bake.margin=8
    images={}
    for label,btype in [('BaseColor','DIFFUSE'),('Normal','NORMAL'),('Roughness','ROUGHNESS')]:
        im=bpy.data.images.new('T_'+key+'_v002_'+label,2048,2048,alpha=False)
        im.filepath_raw=os.path.join(OUT,im.name+'.png');im.file_format='PNG'
        if label!='BaseColor':im.colorspace_settings.name='Non-Color'
        targets=[]
        for mat in MATS:
            node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=im
            mat.node_tree.nodes.active=node;targets.append((mat,node))
        bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
        if btype=='DIFFUSE':
            sc.render.bake.use_pass_direct=False;sc.render.bake.use_pass_indirect=False;sc.render.bake.use_pass_color=True
        bpy.ops.object.bake(type=btype)
        im.save();im.pack();images[label]=im
        for mat,node in targets:mat.node_tree.nodes.remove(node)
        print('BAKED',key,label,os.path.getsize(im.filepath_raw),flush=True)
    return images

def baked_material(key,images):
    mat=bpy.data.materials.new('M_'+key+'_v002_Baked');mat.use_nodes=True
    n=mat.node_tree.nodes;l=mat.node_tree.links;p=next(x for x in n if x.type=='BSDF_PRINCIPLED')
    for label,socket in [('BaseColor','Base Color'),('Roughness','Roughness')]:
        t=n.new('ShaderNodeTexImage');t.image=images[label];l.new(t.outputs['Color'],p.inputs[socket])
    t=n.new('ShaderNodeTexImage');t.image=images['Normal']
    nm=n.new('ShaderNodeNormalMap');nm.space='TANGENT'
    l.new(t.outputs['Color'],nm.inputs['Color']);l.new(nm.outputs['Normal'],p.inputs['Normal'])
    return mat

def baked_copy(key,source,mat):
    ob=source.copy();ob.data=source.data.copy();bpy.context.collection.objects.link(ob)
    ob.name=key+'_v002_LOD0_BAKED';ob.data.materials.clear();ob.data.materials.append(mat)
    for p in ob.data.polygons:p.material_index=0
    return ob

def make_lod1(key,lod0):
    ob=lod0.copy();ob.data=lod0.data.copy();bpy.context.collection.objects.link(ob)
    ob.name=key+'_v002_LOD1_BAKED'
    bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
    mod=ob.modifiers.new('LOD1_40pct','DECIMATE');mod.ratio=.40
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return ob

def pack_lod(path):
    raw=open(path,'rb').read();magic,ver,total=struct.unpack_from('<III',raw)
    chunks=[];offset=12
    while offset<len(raw):
        ln,typ=struct.unpack_from('<II',raw,offset);offset+=8
        chunks.append((typ,raw[offset:offset+ln]));offset+=ln
    data=json.loads(chunks[0][1].decode('utf8').rstrip(' \x00'))
    nodes=data['nodes'];i0=next(i for i,n in enumerate(nodes) if n.get('name','').endswith('LOD0_BAKED'))
    i1=next(i for i,n in enumerate(nodes) if n.get('name','').endswith('LOD1_BAKED'))
    nodes[i0].setdefault('extensions',{})['MSFT_lod']={'ids':[i1]}
    data.setdefault('extensionsUsed',[]).append('MSFT_lod')
    for scene in data['scenes']:scene['nodes']=[i for i in scene['nodes'] if i!=i1]
    blob=json.dumps(data,separators=(',',':')).encode();blob+=b' '*((-len(blob))%4)
    chunks[0]=(0x4E4F534A,blob)
    payload=b''.join(struct.pack('<II',len(b),t)+b for t,b in chunks)
    open(path,'wb').write(struct.pack('<III',magic,ver,12+len(payload))+payload)
    return {'meshes':len(data.get('meshes',[])),'images':len(data.get('images',[])),'lod0_node':i0,'lod1_node':i1}

def export_asset(key,a,b):
    bpy.ops.object.select_all(action='DESELECT');a.select_set(True);b.select_set(True)
    bpy.context.view_layer.objects.active=a
    path=os.path.join(OUT,key+'_SceneProp_v002.glb')
    bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',use_selection=True,export_apply=True,export_extras=True)
    info=pack_lod(path)
    print('EXPORTED',key,os.path.getsize(path),info,flush=True)
    return info

def render_check(key,ob):
    sc=bpy.context.scene
    for o in bpy.data.objects:
        if o.type=='MESH':o.hide_render=(o!=ob)
    plane=bpy.data.meshes.new('ReviewGround');plane.from_pydata([(-8,-8,-.006),(8,-8,-.006),(8,8,-.006),(-8,8,-.006)],[],[(0,1,2,3)])
    floor=bpy.data.objects.new('ReviewGround',plane);bpy.context.collection.objects.link(floor)
    floor.data.materials.append(M['stone_light'])
    sd=bpy.data.lights.new('WarmSun','SUN');sun=bpy.data.objects.new('WarmSun',sd);bpy.context.collection.objects.link(sun)
    sd.energy=2;sd.color=(1,.8,.6);sun.rotation_euler=(math.radians(65),0,math.radians(-35))
    world=bpy.data.worlds.new('PaleBlueSky');world.use_nodes=True;sc.world=world
    bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs['Color'].default_value=(.62,.73,.91,1);bg.inputs['Strength'].default_value=.8
    cd=bpy.data.cameras.new('CheckCam');cam=bpy.data.objects.new('CheckCam',cd);bpy.context.collection.objects.link(cam)
    sc.camera=cam;cam.location=(2.7,-3.7,1.5)
    target=(0,0,.73) if key=='PR12' else (0,0,.38)
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cd.type='ORTHO';cd.ortho_scale=2.8 if key=='PR12' else 2.55
    sc.render.engine='CYCLES';sc.cycles.samples=64;sc.cycles.use_denoising=True
    sc.render.resolution_x=1000;sc.render.resolution_y=800;sc.render.resolution_percentage=100
    sc.view_settings.view_transform='AgX';sc.render.image_settings.file_format='PNG'
    sc.render.filepath=os.path.join(OUT,'check_'+key+'_v002.png')
    bpy.ops.render.render(write_still=True)
    print('RENDERED',key,os.path.getsize(sc.render.filepath),flush=True)
    for o in (floor,sun,cam):bpy.data.objects.remove(o,do_unlink=True)

def compare_image():
    a=bpy.data.images.load(os.path.join(ROOT,'ref','concept3_mossy_rock.png'),check_existing=False)
    b=bpy.data.images.load(os.path.join(OUT,'check_PR13_v002.png'),check_existing=False)
    w,h=1400,600;img=bpy.data.images.new('Compare_PR13_v002',w,h,alpha=False)
    ap=list(a.pixels[:]);bp=list(b.pixels[:]);out=[0.0]*(w*h*4)
    for y in range(h):
        for x in range(w):
            if x<700:sx=min(a.size[0]-1,int(x*a.size[0]/700));sy=min(a.size[1]-1,int(y*a.size[1]/h));src=ap;sw=a.size[0]
            else:sx=min(b.size[0]-1,int((x-700)*b.size[0]/700));sy=min(b.size[1]-1,int(y*b.size[1]/h));src=bp;sw=b.size[0]
            oi=4*(y*w+x);si=4*(sy*sw+sx);out[oi:oi+4]=src[si:si+4]
    img.pixels[:]=out;img.filepath_raw=os.path.join(OUT,'check_compare_PR13_v002.png');img.file_format='PNG';img.save()
    for im in (a,b,img):bpy.data.images.remove(im)

sc=bpy.context.scene
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1.0
assets={'PR12':build_well(),'PR13':build_rocks()}
stats={}
for key,source in assets.items():
    tris=sum(len(p.vertices)-2 for p in source.data.polygons)
    print('BUILT',key,len(source.data.vertices),tris,flush=True)
    images=bake_asset(key,source);mat=baked_material(key,images)
    lod0=baked_copy(key,source,mat);lod1=make_lod1(key,lod0)
    t1=sum(len(p.vertices)-2 for p in lod1.data.polygons)
    info=export_asset(key,lod0,lod1);render_check(key,lod0)
    stats[key]={'LOD0_tris':tris,'LOD1_tris':t1,'LOD_ratio':round(t1/tris,3),
                'verts':len(source.data.vertices),'glb':info,
                'dimensions':tuple(round(float(v),3) for v in source.dimensions)}
    source.hide_render=True;lod0.hide_render=True;lod1.hide_render=True
compare_image()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'A1_SceneProps_PR12_PR13_v002.blend'))
with open(os.path.join(OUT,'stats_v002.json'),'w',encoding='utf8') as f:json.dump(stats,f,ensure_ascii=False,indent=2)
print('DONE',json.dumps(stats),flush=True)
