import bpy, bmesh, math, random, os, json, struct, time
from mathutils import Vector
from math import sin, cos, pi

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'out')
os.makedirs(OUT, exist_ok=True)
R = random.Random(31114)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.context.scene.unit_settings.system = 'METRIC'
bpy.context.scene.unit_settings.scale_length = 1.0

def material(name, a, b, rough=.8, bump=.1, scale=35, metal=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; m.diffuse_color=(*a,1)
    n=m.node_tree.nodes; l=m.node_tree.links; p=next(x for x in n if x.type=='BSDF_PRINCIPLED')
    p.inputs['Metallic'].default_value=metal
    p.inputs['Roughness'].default_value=rough
    t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=3
    ramp=n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=.18; ramp.color_ramp.elements[0].color=(*a,1)
    ramp.color_ramp.elements[1].position=.82; ramp.color_ramp.elements[1].color=(*b,1)
    l.new(t.outputs['Fac'],ramp.inputs['Fac']); l.new(ramp.outputs['Color'],p.inputs['Base Color'])
    if bump:
        bn=n.new('ShaderNodeBump'); bn.inputs['Strength'].default_value=bump; bn.inputs['Distance'].default_value=.025
        l.new(t.outputs['Fac'],bn.inputs['Height']); l.new(bn.outputs['Normal'],p.inputs['Normal'])
    return m

M={}
M['wood']=material('M_OldWood',(.19,.15,.115),(.39,.32,.235),.87,.32,55)
M['wood_light']=material('M_WornGrip',(.39,.29,.18),(.56,.43,.28),.68,.18,50)
M['wood_dark']=material('M_WetWood',(.095,.075,.055),(.24,.18,.12),.68,.22,58)
M['iron']=material('M_RustedIron',(.095,.08,.07),(.24,.18,.125),.72,.28,70,.65)
M['rope']=material('M_Rope',(.29,.21,.13),(.56,.43,.27),.92,.22,95)
M['sack']=material('M_Burlap',(.31,.27,.19),(.58,.51,.37),.94,.36,135)
M['mud']=material('M_Mud',(.105,.082,.055),(.24,.19,.12),.93,.25,42)
M['stone']=material('M_Granite',(.075,.085,.075),(.27,.29,.25),.91,.30,85)
M['stone_light']=material('M_StoneEdge',(.21,.22,.18),(.42,.40,.32),.92,.28,100)
M['stone_dark']=material('M_DeepStone',(.055,.065,.061),(.17,.18,.16),.94,.32,82)
M['moss']=material('M_ThickMoss',(.025,.095,.018),(.16,.27,.055),.98,.48,110)
M['moss_gold']=material('M_SunMoss',(.085,.15,.025),(.32,.38,.08),.98,.44,120)
M['grass']=material('M_Grass',(.12,.24,.07),(.37,.43,.10),.92,.14,70)
M['vine']=material('M_VineWood',(.13,.09,.065),(.32,.23,.14),.86,.3,72)
M['leaf']=material('M_Leaf',(.10,.20,.055),(.34,.44,.13),.82,.16,85)
M['leaf_light']=material('M_LeafLight',(.21,.30,.09),(.47,.53,.20),.83,.14,85)
M['flower']=material('M_LilacPetal',(.29,.075,.36),(.73,.37,.73),.78,.05,65)
M['flower_light']=material('M_PaleFlower',(.55,.25,.60),(.93,.65,.83),.76,.04,65)
M['flower_center']=material('M_FlowerCenter',(.49,.31,.065),(.87,.62,.18),.79,.06,90)
MATS=list(M.values()); MI={k:MATS.index(v) for k,v in M.items()}

class Mesh:
    def __init__(self): self.v=[]; self.f=[]; self.m=[]
    def face(self, ids, mat): self.f.append(tuple(ids)); self.m.append(MI[mat])
    def box(self,c,size,mat,tilt=0):
        x,y,z=c; sx,sy,sz=[u/2 for u in size]; co=cos(tilt); si=sin(tilt); base=len(self.v)
        for dz in (-sz,sz):
            for dy in (-sy,sy):
                for dx in (-sx,sx): self.v.append((x+dx*co-dy*si,y+dx*si+dy*co,z+dz))
        for ids in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): self.face([base+i for i in ids],mat)
    def tube(self,a,b,ra,rb,mat,n=7,cap=True,phase=0):
        a=Vector(a); b=Vector(b); d=(b-a).normalized(); u=d.cross(Vector((0,1,0)))
        if u.length<.1: u=d.cross(Vector((1,0,0)))
        u.normalize(); v=d.cross(u).normalized(); base=len(self.v)
        for p,r in ((a,ra),(b,rb)):
            for i in range(n):
                q=p+r*(u*cos(2*pi*i/n+phase)+v*sin(2*pi*i/n+phase)); self.v.append(tuple(q))
        for i in range(n): self.face((base+i,base+(i+1)%n,base+n+(i+1)%n,base+n+i),mat)
        if cap:
            self.face(tuple(base+i for i in reversed(range(n))),mat)
            self.face(tuple(base+n+i for i in range(n)),mat)
    def path(self,pts,r,mat,n=7):
        for i in range(len(pts)-1): self.tube(pts[i],pts[i+1],r*(1-i/(len(pts))*0.32),r*(1-(i+1)/(len(pts))*0.32),mat,n)
    def ellipsoid(self,c,rad,mat,steps=12,rings=7,seed=0,noise=.1):
        rng=random.Random(seed); base=len(self.v)
        self.v.append((c[0],c[1],c[2]-rad[2]))
        for j in range(1,rings):
            lat=-pi/2+pi*j/rings
            for i in range(steps):
                lon=2*pi*i/steps
                v=1+noise*(.45*sin(3*lon+seed)*cos(2*lat)+.35*sin(5*lon+2*lat)+rng.uniform(-.5,.5))
                self.v.append((c[0]+rad[0]*cos(lat)*cos(lon)*v,c[1]+rad[1]*cos(lat)*sin(lon)*v,c[2]+rad[2]*sin(lat)*v))
        top=len(self.v); self.v.append((c[0],c[1],c[2]+rad[2]))
        for i in range(steps): self.face((base,base+1+(i+1)%steps,base+1+i),mat)
        for j in range(rings-2):
            for i in range(steps): self.face((base+1+j*steps+i,base+1+j*steps+(i+1)%steps,base+1+(j+1)*steps+(i+1)%steps,base+1+(j+1)*steps+i),mat)
        for i in range(steps):self.face((top,top-steps+i,top-steps+(i+1)%steps),mat)
    def ring(self,c,major,minor,mat,axis=(1,0,0),N=28,S=6,rough=0):
        a=Vector(axis).normalized(); u=a.cross(Vector((0,0,1)))
        if u.length<.1:u=a.cross(Vector((0,1,0)))
        u.normalize(); v=a.cross(u).normalized(); base=len(self.v)
        for i in range(N):
            t=2*pi*i/N; p=Vector(c)+(major+rough*sin(7*t))* (u*cos(t)+v*sin(t))
            for j in range(S):
                q=2*pi*j/S; r=p+minor*(cos(q)*(u*cos(t)+v*sin(t))+sin(q)*a); self.v.append(tuple(r))
        for i in range(N):
            for j in range(S): self.face((base+i*S+j,base+((i+1)%N)*S+j,base+((i+1)%N)*S+(j+1)%S,base+i*S+(j+1)%S),mat)
    def blade(self,a,b,w,mat):
        a=Vector(a); b=Vector(b); mid=(a+b)*.5; side=Vector((b.z-a.z,0,-(b.x-a.x))).normalized()*w
        k=len(self.v); self.v += [tuple(a),tuple(mid+side),tuple(b),tuple(mid-side)]
        self.face((k,k+1,k+2,k+3),mat)
    def leaf(self,c,length,width,angle,mat,normal_y=-1):
        x,y,z=c; dx=cos(angle); dz=sin(angle); px=-dz; pz=dx; k=len(self.v)
        self.v += [(x-dx*length*.45,y,z-dz*length*.45),(x+px*width*.5,y-.014*normal_y,z+pz*width*.5),
                   (x+dx*length*.56,y-.026*normal_y,z+dz*length*.56),(x-px*width*.5,y-.014*normal_y,z-pz*width*.5)]
        self.face((k,k+2,k+1),mat); self.face((k,k+3,k+2),mat)
    def obj(self,name):
        me=bpy.data.meshes.new(name); me.from_pydata(self.v,[],self.f); me.update()
        ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
        for mat in MATS: me.materials.append(mat)
        for p,i in zip(me.polygons,self.m): p.material_index=i
        bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
        smooth={'PR11':{'sack'},'PR13':{'stone','moss','moss_gold'},'PR14':{'flower','flower_light'}}
        ss={MI[k] for k in smooth.get(name[:4],set())}
        for p in me.polygons:
            if p.material_index in ss:p.use_smooth=True
        return ob

def cart():
    q=Mesh()
    # Wheels: old, planked solid hub, strengthening spokes and worn iron tire.
    for x in (-.045,.045): q.tube((x,.53,.31),(x+.025,.53,.31),.247,.247,'wood',32)
    q.ring((0,.53,.31),.257,.019,'iron',N=36,S=7,rough=.004)
    q.tube((-.095,.53,.31),(.095,.53,.31),.073,.073,'wood_dark',16)
    q.tube((-.115,.53,.31),(.115,.53,.31),.026,.026,'iron',12)
    for i in range(8):
        a=2*pi*i/8; y=.53+sin(a)*.09; z=.31+cos(a)*.09
        q.tube((-.058,y,z),(-.058,.53+sin(a)*.224,.31+cos(a)*.224),.025,.021,'wood_light',6)
    for x in (-.26,.26):
        q.path([(x,-.88,.47),(x,-.42,.43),(x,.18,.39),(x,.67,.35)],.033,'wood',8)
        q.tube((x,-.91,.47),(x,-.69,.46),.038,.035,'wood_light',9)
        q.tube((x,-.70,.46),(x,-.69,.46),.04,.04,'iron',9)
    for y in (-.34,.04,.34): q.box((0,y,.42),(.54,.05,.06),'wood_dark')
    for i in range(5):
        x=-.225+i*.112+R.uniform(-.005,.005)
        q.box((x,-.02,.465),(.105,.73,.035),'wood' if i!=2 else 'wood_light',R.uniform(-.015,.015))
        q.box((x,-.02,.446),(.09,.62,.008),'mud') if i in (0,4) else None
    for x in (-.275,.275):
        for y in (-.34,-.07,.22): q.box((x,y,.56),(.032,.26,.19),'wood',R.uniform(-.03,.03))
    for y in (-.385,.385):
        for x in (-.18,.02,.21): q.box((x,y,.55),(.18,.027,.18),'wood_dark' if x==.02 else 'wood')
    # Split in one sideboard, with dark inside of crack and exposed pale edges.
    q.path([(.276,-.24,.62),(.276,-.15,.58),(.277,-.10,.535)],.0035,'wood_dark',5)
    for x in (-.28,.28):
        for y in (-.28,.22):
            q.tube((x,y,.64),(x+(-.008 if x>0 else .008),y,.643),.008,.008,'iron',8)
    for x,y,ang in ((-.14,-.08,.19),(.13,.04,-.21)):
        # Stuffed irregular burlap sacks, lying diagonally in the cart.
        q.ellipsoid((x,y,.635),(.145,.235,.125),'sack',16,9,50+int(x*100),.11)
        q.tube((x+.01,y+.12,.73),(x+.015,y+.20,.74),.06,.035,'sack',9)
        q.ring((x+.01,y+.16,.735),.05,.008,'rope',axis=(0,1,0),N=14,S=4)
        for j in range(3):q.path([(x-.04+j*.035,y-.16,.60),(x-.034+j*.035,y-.025,.68),(x-.03+j*.035,y+.1,.64)],.0017,'rope',4)
    for x in (-.20,.17): q.box((x,.32,.48),(.095,.1,.009),'mud',R.uniform(-.2,.2))
    return q.obj('PR11_LOD0')

def well():
    q=Mesh(); n=9; ro=.55; ri=.38
    # Uneven coarse-cut block ring, two courses. Bottom extends one metre into well.
    for course in range(5):
        za=-1.0+course*.33; zb=min(.65,za+.33)
        for i in range(n):
            t0=2*pi*(i+(course%2)*.5)/n+.018; t1=2*pi*(i+1+(course%2)*.5)/n-.018
            rr=ro+R.uniform(-.025,.025); inner=ri+R.uniform(-.016,.013)
            verts=[]
            for z in (za,zb+R.uniform(-.016,.014)):
                for r,t in ((inner,t0),(rr,t0),(rr,t1),(inner,t1)):
                    verts.append((r*cos(t)+R.uniform(-.012,.012),r*sin(t)+R.uniform(-.012,.012),z+R.uniform(-.012,.012)))
            k=len(q.v); q.v.extend(verts)
            for ids in ((0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):
                q.face([k+j for j in ids],'stone_light' if (i+course)%7==0 else 'stone')
            if course>=3 and i%2==0:
                a=(t0+t1)/2
                q.ellipsoid((rr*cos(a),rr*sin(a),.60),(.07,.05,.023),'moss',10,5,i+80,.2)
                for k2 in range(2):
                    a2=a+R.uniform(-.15,.15)
                    q.ellipsoid((.5*cos(a2),.5*sin(a2),.65),(.048,.04,.018),'moss_gold',9,4,i*10+k2,.3)
    q.tube((0,0,-.98),(0,0,-.92),.365,.365,'stone_dark',24)
    # Rough timbers, overhead roller, hand crank and wrapped hanging rope.
    for x in (-.43,.43):
        q.path([(x,.04,.55),(x,.02,1.40),(x,.01,1.55)],.044,'wood',9)
        q.box((x,.02,1.38),(.13,.13,.12),'wood_dark')
    q.tube((-.52,0,1.40),(.57,0,1.40),.062,.062,'wood',14)
    for x in (-.40,.40): q.ring((x,0,1.4),.063,.014,'iron',N=16,S=6)
    for i in range(18):
        t=2*pi*i/18; x=-.22+i*.025
        q.tube((x,.073*cos(t),1.4+.073*sin(t)),(x+.035,.073*cos(t+1),1.4+.073*sin(t+1)),.008,.008,'rope',5)
    q.tube((.57,0,1.4),(.67,0,1.4),.025,.025,'iron',9)
    q.tube((.67,0,1.4),(.67,0,1.18),.024,.022,'iron',8)
    q.tube((.67,0,1.18),(.81,0,1.18),.023,.022,'wood_light',8)
    q.path([(.02,-.073,1.39),(.015,-.10,1.24),(.01,-.105,1.04),(0,-.10,.83)],.011,'rope',7)
    # Suspended bucket: tapered stave body, two iron hoops and dark wet rim.
    for i in range(12):
        a=2*pi*i/12; b=2*pi*(i+1)/12
        for ra,rb,z in ((.13,.14,.48),(.14,.155,.71)):
            pass
        k=len(q.v)
        for r,z in ((.135,.48),(.158,.72)):
            for t in (a+.013,b-.013):q.v.append((r*cos(t),-.10+r*sin(t),z+R.uniform(-.004,.004)))
        q.face((k,k+1,k+3,k+2),'wood_dark' if i%5==0 else 'wood')
    q.tube((0,-.10,.48),(0,-.10,.50),.134,.134,'wood_dark',16)
    for z,r in ((.53,.139),(.68,.154)):
        q.ring((0,-.10,z),r,.010,'iron',axis=(0,0,1),N=24,S=5)
    q.ring((0,-.10,.72),.157,.012,'wood_dark',axis=(0,0,1),N=24,S=5)
    q.path([(-.135,-.10,.69),(-.12,-.10,.82),(0,-.10,.89),(.12,-.10,.82),(.135,-.10,.69)],.009,'rope',6)
    return q.obj('PR12_LOD0')

def rocks():
    q=Mesh()
    specs=[((-.40,0,.42),(.70,.50,.42),110),((.55,.28,.27),(.40,.35,.27),220),((.48,-.40,.15),(.24,.22,.15),330)]
    for c,rad,seed in specs:
        begin=len(q.f); q.ellipsoid(c,rad,'stone',24,15,seed,.13)
        # Duplicate chosen stone facets outward into a continuous, irregular moss mat.
        chosen=[]
        for f in q.f[begin:]:
            center=Vector((0,0,0))
            for vi in f:center+=Vector(q.v[vi])/len(f)
            zrel=(center.z-c[2])/rad[2]
            wav=sin(center.x*9+seed*.07)+.75*cos(center.y*13+seed*.04)
            if zrel>.17 and (wav>-.32 or zrel>.70):chosen.append(f)
        remap={}
        for f in chosen:
            for vi in f:
                if vi not in remap:
                    p=Vector(q.v[vi]); normal=Vector(((p.x-c[0])/rad[0],(p.y-c[1])/rad[1],(p.z-c[2])/rad[2])).normalized()
                    p+=normal*(.012+.006*sin(vi*1.23)); remap[vi]=len(q.v); q.v.append(tuple(p))
            q.face(tuple(remap[vi] for vi in f),'moss_gold' if (sum(f)+seed)%13==0 else 'moss')
        # Dark weather cracks across front shoulder, narrow enough to read at distance.
        for i in range(3):
            x=c[0]+R.uniform(-.45,.45)*rad[0]; y=c[1]-.87*rad[1]
            z=c[2]+R.uniform(.25,.6)*rad[2]
            q.path([(x,y,z),(x+.04,y-.015,z-.04),(x+.026,y-.018,z-.075)],.0035,'stone_dark',5)
    for c,rad,seed in specs:
        for i in range(11):
            a=2*pi*i/11+seed*.01; rr=.55+R.uniform(-.03,.03)
            x=c[0]+rad[0]*rr*cos(a); y=c[1]+rad[1]*rr*sin(a); z=c[2]-rad[2]*.78
            q.blade((x,y,z),(x+.075*cos(a),y+.075*sin(a),z+R.uniform(.07,.13)),.014,'grass')
    return q.obj('PR13_LOD0')

def vine():
    q=Mesh(); leaders=[]
    for s in range(6):
        x0=R.uniform(-.13,.13); y0=-.035-R.random()*.015
        target=(-1.13+s*.46)+R.uniform(-.09,.09)
        pts=[]
        for j in range(13):
            t=j/12; x=x0+(target-x0)*(t**1.6)+.045*sin(t*12+s*2)
            z=2.0*t; y=y0-.055*sin(t*pi)-.024*sin(t*9+s)
            pts.append((x,y,z))
        leaders.append(pts); q.path(pts,.020+R.random()*.013,'vine',8)
        for j in range(2,12,2):
            p=pts[j]; side=-1 if (j+s)%2 else 1
            tip=(p[0]+side*R.uniform(.20,.43),p[1]-.035,p[2]+R.uniform(.03,.26))
            mid=((p[0]+tip[0])/2,p[1]-.06,(p[2]+tip[2])/2+.03)
            q.path([p,mid,tip],.007,'vine',6)
            for a in (mid,tip):
                for k in range(3):
                    px=a[0]+R.uniform(-.09,.09); pz=a[2]+R.uniform(-.08,.08)
                    if abs(px)>1.28 or pz>2.07:continue
                    q.leaf((px,a[1]-.025-R.random()*.06,pz),R.uniform(.075,.125),R.uniform(.037,.065),R.uniform(-pi,pi),'leaf_light' if R.random()<.2 else 'leaf')
                    if R.random()<.20:
                        q.tube(a,(px,a[1]-.10,pz),.0025,.0015,'vine',5)
        for j in range(2,13):
            p=pts[j]
            for k in range(3):
                px=p[0]+R.uniform(-.09,.09); pz=p[2]+R.uniform(-.06,.07)
                q.leaf((px,p[1]-.04,pz),R.uniform(.07,.11),R.uniform(.035,.055),R.uniform(-pi,pi),'leaf' if R.random()<.78 else 'leaf_light')
    # Dense lilac blossoms in clustered sprays, weighted toward upper eaves.
    for s,pts in enumerate(leaders):
        for j in (5,7,9,10,11,12):
            if j<8 and R.random()<.45:continue
            p=pts[j]; cx=p[0]+R.uniform(-.12,.12); cz=p[2]+R.uniform(-.07,.07); cy=p[1]-.12
            q.path([p,(cx,cy,cz)],.0035,'vine',5)
            for f in range(R.randint(5,8)):
                fx=cx+R.uniform(-.075,.075); fz=cz+R.uniform(-.075,.075); fy=cy-R.uniform(0,.025)
                for pet in range(5):
                    a=2*pi*pet/5+R.uniform(-.13,.13)
                    end=(fx+.027*cos(a),fy-.006,fz+.027*sin(a))
                    q.leaf(end,.047,.033,a,'flower_light' if (s+f)%4==0 else 'flower')
                q.ellipsoid((fx,fy-.014,fz),(.006,.004,.006),'flower_center',6,3,s*100+j*10+f,.0)
    return q.obj('PR14_LOD0')

ASSETS={}
for key,fn in [('PR11',cart),('PR12',well),('PR13',rocks),('PR14',vine)]:
    ob=fn(); ASSETS[key]=ob
    if key in ('PR11','PR13','PR14'):
        minz=min(v.co.z for v in ob.data.vertices)
        for v in ob.data.vertices:
            if key=='PR11': v.co.y*=1.6/1.7177; v.co.z=(v.co.z-minz)*(.7/.7535)
            elif key=='PR14': v.co.x*=2.5/2.6229; v.co.z=(v.co.z-minz)*(2.0/2.1804)
            else: v.co.z-=minz
        ob.data.update()
    print('BUILT',key,len(ob.data.vertices),sum(len(p.vertices)-2 for p in ob.data.polygons),flush=True)

def uv_unwrap(ob):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active=ob
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(island_margin=.008)
    bpy.ops.object.mode_set(mode='OBJECT')

def bake_asset(key,ob):
    ob.hide_render=False
    uv_unwrap(ob)
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=4
    sc.render.bake.use_clear=True; sc.render.bake.margin=8
    imgs={}
    for label,btype in [('BaseColor','DIFFUSE'),('Normal','NORMAL'),('Roughness','ROUGHNESS')]:
        img=bpy.data.images.new('T_'+key+'_'+label,2048,2048,alpha=False)
        img.filepath_raw=os.path.join(OUT,'T_'+key+'_'+label+'.png'); img.file_format='PNG'
        if label!='BaseColor': img.colorspace_settings.name='Non-Color'
        targets=[]
        for m in MATS:
            node=m.node_tree.nodes.new('ShaderNodeTexImage'); node.image=img; node.label='BAKE_TARGET'
            m.node_tree.nodes.active=node; targets.append((m,node))
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active=ob
        if btype=='DIFFUSE':
            sc.render.bake.use_pass_direct=False; sc.render.bake.use_pass_indirect=False; sc.render.bake.use_pass_color=True
        bpy.ops.object.bake(type=btype)
        img.save(); img.pack(); imgs[label]=img
        for m,node in targets: m.node_tree.nodes.remove(node)
        print('BAKED',key,label,os.path.getsize(img.filepath_raw),flush=True)
    return imgs

def baked_material(key,imgs):
    m=bpy.data.materials.new('M_'+key+'_Baked'); m.use_nodes=True
    n=m.node_tree.nodes; l=m.node_tree.links; p=next(x for x in n if x.type=='BSDF_PRINCIPLED')
    for label,input_name in [('BaseColor','Base Color'),('Roughness','Roughness')]:
        tex=n.new('ShaderNodeTexImage'); tex.image=imgs[label]; tex.label=label; l.new(tex.outputs['Color'],p.inputs[input_name])
    tex=n.new('ShaderNodeTexImage'); tex.image=imgs['Normal']; tex.label='Normal'
    norm=n.new('ShaderNodeNormalMap'); norm.space='TANGENT'; l.new(tex.outputs['Color'],norm.inputs['Color']); l.new(norm.outputs['Normal'],p.inputs['Normal'])
    return m

def clone_baked(key,source,mat):
    ob=source.copy(); ob.data=source.data.copy(); bpy.context.collection.objects.link(ob); ob.name=key+'_LOD0_BAKED'
    ob.data.materials.clear(); ob.data.materials.append(mat)
    for p in ob.data.polygons:p.material_index=0
    return ob

def make_lod1(key,lod0,source):
    ob=lod0.copy(); ob.data=lod0.data.copy(); bpy.context.collection.objects.link(ob); ob.name=key+'_LOD1_BAKED'
    if key=='PR14':
        leaf_ids={MI['leaf'],MI['leaf_light']}; flower_ids={MI['flower'],MI['flower_light']}
        drop=[]; lc=fc=0
        for p in source.data.polygons:
            if p.material_index in leaf_ids:
                if (lc//2)%2==0:drop.append(p.index)
                lc+=1
            elif p.material_index in flower_ids:
                if (fc//10)%2==0:drop.append(p.index)
                fc+=1
        bm=bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.faces[i] for i in drop],context='FACES')
        bm.to_mesh(ob.data); bm.free()
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active=ob
    mod=ob.modifiers.new('LOD1_40pct','DECIMATE'); mod.ratio=.40
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return ob

def pack_lod_extension(path):
    raw=open(path,'rb').read(); magic,ver,total=struct.unpack_from('<III',raw,0)
    if magic!=0x46546C67: raise RuntimeError('Not a GLB')
    off=12; chunks=[]
    while off<len(raw):
        length,typ=struct.unpack_from('<II',raw,off); off+=8
        chunks.append((typ,raw[off:off+length])); off+=length
    data=json.loads(chunks[0][1].decode('utf8').rstrip(' \x00'))
    nodes=data['nodes']; i0=next(i for i,n in enumerate(nodes) if n.get('name','').endswith('LOD0_BAKED'))
    i1=next(i for i,n in enumerate(nodes) if n.get('name','').endswith('LOD1_BAKED'))
    nodes[i0].setdefault('extensions',{})['MSFT_lod']={'ids':[i1]}
    data.setdefault('extensionsUsed',[]).append('MSFT_lod')
    for scene in data['scenes']: scene['nodes']=[i for i in scene['nodes'] if i!=i1]
    blob=json.dumps(data,separators=(',',':')).encode('utf8'); blob+=b' '*((-len(blob))%4)
    chunks[0]=(0x4E4F534A,blob)
    payload=b''.join(struct.pack('<II',len(b),t)+b for t,b in chunks)
    open(path,'wb').write(struct.pack('<III',magic,ver,12+len(payload))+payload)
    return {'meshes':len(data.get('meshes',[])),'images':len(data.get('images',[])),'lod0_node':i0,'lod1_node':i1}

def export_asset(key,lod0,lod1):
    for ob in bpy.context.scene.objects: ob.select_set(False)
    lod0.select_set(True); lod1.select_set(True); bpy.context.view_layer.objects.active=lod0
    path=os.path.join(OUT,key+'_SceneProp_v001.glb')
    bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',use_selection=True,export_apply=True,export_extras=True)
    info=pack_lod_extension(path); print('EXPORTED',key,os.path.getsize(path),info,flush=True)
    return info

def camera_look(cam,target):
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()

def render_check(key,lod0):
    sc=bpy.context.scene
    for ob in ASSETS.values():ob.hide_render=True
    for o in bpy.data.objects:
        if o.type=='MESH' and o.name.endswith('_BAKED'):o.hide_render=(o!=lod0)
    ground=bpy.data.meshes.new('ground'); ground.from_pydata([(-10,-10,-.015),(10,-10,-.015),(10,10,-.015),(-10,10,-.015)],[],[(0,1,2,3)])
    floor=bpy.data.objects.new('ReviewGround',ground); bpy.context.collection.objects.link(floor)
    floor.data.materials.append(M['stone_light'])
    if key=='PR14':
        # Backing wall is a review prop only; it is never exported.
        wall=Mesh(); wall.box((0,.085,1.12),(2.8,.12,2.3),'stone_light')
        wob=wall.obj('ReviewWall')
    else:wob=None
    sun_data=bpy.data.lights.new('WarmSun','SUN'); sun=bpy.data.objects.new('WarmSun',sun_data); bpy.context.collection.objects.link(sun)
    sun_data.energy=2; sun_data.color=(1,.8,.6); sun.rotation_euler=(math.radians(65),0,math.radians(-35))
    world=bpy.data.worlds.new('PaleBlueSky'); sc.world=world; world.use_nodes=True
    bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs['Color'].default_value=(.62,.73,.91,1); bg.inputs['Strength'].default_value=.8
    camdat=bpy.data.cameras.new('CheckCam'); cam=bpy.data.objects.new('CheckCam',camdat); bpy.context.collection.objects.link(cam); sc.camera=cam
    if key=='PR14': cam.location=(3.0,-5.2,1.5); target=(0,-.08,1.02); camdat.ortho_scale=3.25
    elif key=='PR12': cam.location=(2.5,-3.8,1.5); target=(0,0,.65); camdat.ortho_scale=2.3
    elif key=='PR13': cam.location=(2.6,-3.5,1.5); target=(0,0,.35); camdat.ortho_scale=2.65
    else: cam.location=(2.4,-3.8,1.5); target=(0,0,.4); camdat.ortho_scale=2.15
    camdat.type='ORTHO'; camera_look(cam,target)
    sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.use_denoising=True
    sc.render.resolution_x=1000; sc.render.resolution_y=800; sc.render.resolution_percentage=100
    sc.view_settings.view_transform='AgX'; sc.render.image_settings.file_format='PNG'
    sc.render.filepath=os.path.join(OUT,'check_'+key+'.png')
    bpy.ops.render.render(write_still=True)
    print('RENDERED',key,os.path.getsize(sc.render.filepath),flush=True)
    bpy.data.objects.remove(floor,do_unlink=True); bpy.data.objects.remove(sun,do_unlink=True); bpy.data.objects.remove(cam,do_unlink=True)
    if wob:bpy.data.objects.remove(wob,do_unlink=True)

def compare_image(key,refname):
    a=bpy.data.images.load(os.path.join(ROOT,'ref',refname),check_existing=False)
    b=bpy.data.images.load(os.path.join(OUT,'check_'+key+'.png'),check_existing=False)
    w=1400; h=600; img=bpy.data.images.new('Compare_'+key,w,h,alpha=False)
    ap=list(a.pixels[:]); bp=list(b.pixels[:]); out=[0.0]*(w*h*4)
    for y in range(h):
        for x in range(w):
            if x<700:
                sx=min(a.size[0]-1,int(x*a.size[0]/700)); sy=min(a.size[1]-1,int(y*a.size[1]/h)); src=ap; sw=a.size[0]
            else:
                sx=min(b.size[0]-1,int((x-700)*b.size[0]/700)); sy=min(b.size[1]-1,int(y*b.size[1]/h)); src=bp; sw=b.size[0]
            oi=4*(y*w+x); si=4*(sy*sw+sx); out[oi:oi+4]=src[si:si+4]
    img.pixels[:]=out; img.filepath_raw=os.path.join(OUT,'check_compare_'+key+'.png'); img.file_format='PNG'; img.save()
    bpy.data.images.remove(a); bpy.data.images.remove(b); bpy.data.images.remove(img)

stats={}
for key,source in ASSETS.items():
    imgs=bake_asset(key,source); mat=baked_material(key,imgs)
    lod0=clone_baked(key,source,mat); lod1=make_lod1(key,lod0,source)
    t0=sum(len(p.vertices)-2 for p in lod0.data.polygons); t1=sum(len(p.vertices)-2 for p in lod1.data.polygons)
    info=export_asset(key,lod0,lod1)
    render_check(key,lod0)
    stats[key]={'LOD0_tris':t0,'LOD1_tris':t1,'LOD_ratio':round(t1/t0,3),'verts':len(lod0.data.vertices),'glb':info}
    source.hide_render=True; lod0.hide_render=True; lod1.hide_render=True

compare_image('PR13','concept3_mossy_rock.png')
compare_image('PR14','concept2_vine_house_laundry.png')
for ob in ASSETS.values(): ob.hide_render=False
for key in ASSETS:
    bpy.data.objects[key+'_LOD0_BAKED'].hide_render=True
    bpy.data.objects[key+'_LOD1_BAKED'].hide_render=True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'A1_SceneProps_B4_v001.blend'))
open(os.path.join(OUT,'stats.json'),'w',encoding='utf8').write(json.dumps(stats,ensure_ascii=False,indent=2))
print('DONE',json.dumps(stats),flush=True)
