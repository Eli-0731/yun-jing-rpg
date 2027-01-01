# A2 村外官道 方塊模型＋多角度鏡頭（12/21，照 A1 a1_plan.py 做法）。座標同 A1：x 東、y 北，老樟樹 (0,0)。
#   blender -b --factory-startup -P a2_plan.py -- [only=S1,V1] [quick]
import bpy, bmesh, sys, math, random, os
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
QUICK = 'quick' in argv
ONLY = next((a[5:].split(',') for a in argv if a.startswith('only=')), None)
OUT = 'D:/chengtian/4-素材與快取/a2-plan/out/'; os.makedirs(OUT, exist_ok=True)
R = random.Random(21); sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)

ROAD=[(-7,-130),(-7,-200),(-13,-232),(-5,-266),(11,-300),(9,-336),(-5,-370),(-9,-405),(-12,-440)]
CREEK=[(-62,-140),(-95,-175),(-135,-208),(-150,-250),(-146,-300),(-128,-350),(-110,-405),(-100,-450)]
CHAN=[(16,-106),(26,-160),(30,-205),(42,-250),(48,-300),(40,-350),(34,-405),(30,-450)]
FIELDS=[(20,-252,16,28),(22,-292,14,26),(22,-372,14,26),(-75,-250,26,30),(60,-270,26,40),(58,-330,24,36)]
START=(-12,-392); SHRINE=(22,-318); TEA=(-32,-286); VIEW=(-24,-226)

def seg_d(px,py,a,b):
    ax,ay=a; bx,by=b; dx,dy=bx-ax,by-ay; t=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/(dx*dx+dy*dy+1e-9)))
    return math.hypot(px-ax-t*dx,py-ay-t*dy)
def poly_d(px,py,P): return min(seg_d(px,py,P[i],P[i+1]) for i in range(len(P)-1))
def sstep(a,b,x): t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
def gh(x,y):
    base = 0 if y>-200 else -9*sstep(-200,-410,y)               # 南低北高：村口平台往南緩降 9 m
    base += 3.5*math.sin(x*.045)*math.cos(y*.03)*sstep(30,120,abs(x+5))   # 兩側起伏
    base += 10*sstep(-60,-170,x)*sstep(-250,-150,y)*0                     # 保留
    base += 14*sstep(70,130,x) + 18*sstep(-175,-230,x)                    # 東西兩側小山
    dc=poly_d(x,y,CREEK); base -= 3.2*(1-sstep(5,16,dc))
    dh=poly_d(x,y,CHAN); base -= .9*(1-sstep(1,3,dh))
    dr=poly_d(x,y,ROAD); base = base*sstep(3,10,dr) + gh_road(x,y)*(1-sstep(3,10,dr))
    return base
def gh_road(x,y): return 0 if y>-200 else -9*sstep(-200,-410,y)

def mat(n,c,r=.85):
    m=bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes=True
    b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; return m
M=dict(grass=mat('grass',(.20,.30,.09)),road=mat('road',(.45,.38,.27)),slab=mat('slab',(.42,.41,.38)),water=mat('water',(.10,.22,.24),.05),
       field=mat('field',(.62,.52,.18)),wood=mat('wood',(.30,.19,.10)),tile=mat('tile',(.14,.15,.17)),wall=mat('wall',(.80,.77,.70)),
       stone=mat('stone',(.42,.41,.38)),leaf=mat('leaf',(.16,.26,.08)),hay=mat('hay',(.68,.56,.25)),cloth=mat('cloth',(.55,.12,.08)),bamboo=mat('bamboo',(.30,.38,.12)))

# 地面
N=280; X0,X1,Y0,Y1=-240,160,-470,-110
bm=bmesh.new(); vs=[[None]*(N+1) for _ in range(N+1)]
for i in range(N+1):
    for j in range(N+1):
        x=X0+(X1-X0)*i/N; y=Y0+(Y1-Y0)*j/N; vs[i][j]=bm.verts.new((x,y,gh(x,y)))
for i in range(N):
    for j in range(N):
        f=bm.faces.new((vs[i][j],vs[i+1][j],vs[i+1][j+1],vs[i][j+1])); c=f.calc_center_median()
        dr=poly_d(c.x,c.y,ROAD); f.material_index = 1 if dr<3 else (3 if any(fx-fw/2<c.x<fx+fw/2 and fy-fh/2<c.y<fy+fh/2 for fx,fy,fw,fh in FIELDS) else 0)
me=bpy.data.meshes.new('ground'); bm.to_mesh(me); bm.free()
for k in ('grass','road','slab','field'): me.materials.append(M[k])
g=bpy.data.objects.new('ground',me); sc.collection.objects.link(g)
for p in me.polygons: p.use_smooth=True
# 水面（溪、渠）
def ribbon(name,P,w,z_off,m):
    bm=bmesh.new(); pts=[]
    for i in range(len(P)-1):
        a,b=Vector(P[i]),Vector(P[i+1])
        for t in range(12): pts.append(a.lerp(b,t/12))
    pts.append(Vector(P[-1])); prev=None
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); n=Vector((-d.y,d.x))
        l=bm.verts.new((*(p+n*w),gh(p.x,p.y)+z_off)); r=bm.verts.new((*(p-n*w),gh(p.x,p.y)+z_off))
        if prev: bm.faces.new((prev[0],prev[1],r,l))
        prev=(l,r)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o=bpy.data.objects.new(name,me); sc.collection.objects.link(o)
ribbon('creek',CREEK,7,.4,M['water']); ribbon('chan',CHAN,1.1,.55,M['water'])

def box(n,x,y,z,sx,sy,sz,m,rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z+sz/2)); o=bpy.context.object; o.name=n; o.scale=(sx,sy,sz); o.rotation_euler.z=rot; o.data.materials.append(m); return o
def cyl(n,x,y,z,r,h,m,v=12,r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r if r2 is None else r2,depth=h,location=(x,y,z+h/2)); o=bpy.context.object; o.name=n; o.data.materials.append(m); return o
def roof(n,x,y,z,sx,sy,h,rot=0):
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=1,radius2=.35,depth=h,location=(x,y,z+h/2)); o=bpy.context.object; o.name=n
    o.scale=(sx*.75,sy*.75,1); o.rotation_euler.z=rot+math.pi/4; o.data.materials.append(M['tile']); return o
def tree(x,y,s=1.0,kind='broad'):
    z=gh(x,y)
    if kind=='pine':
        cyl('trunk',x,y,z,.25*s,6*s,M['wood'],8); cyl('crown',x,y,z+3*s,2.6*s,8*s,M['leaf'],10,0)
    else:
        cyl('trunk',x,y,z,.35*s,4*s,M['wood'],8)
        for k in range(4):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=(2.6+R.random())*s,location=(x+R.uniform(-1.8,1.8)*s,y+R.uniform(-1.8,1.8)*s,z+(4.6+R.uniform(0,2))*s))
            o=bpy.context.object; o.scale.z=.75; o.data.materials.append(M['leaf'])
def bamboo(x,y):
    for k in range(14):
        a=R.uniform(0,6.28); r=R.uniform(0,2); h=R.uniform(7,10)
        o=cyl('bam',x+r*math.cos(a),y+r*math.sin(a),gh(x,y),.06,h,M['bamboo'],6); o.rotation_euler=(R.uniform(-.12,.12),R.uniform(-.12,.12),0)
def hay(x,y): z=gh(x,y); cyl('hay',x,y,z,1.2,1.6,M['hay'],12); cyl('haytop',x,y,z+1.6,1.2,.9,M['hay'],12,0)

# 村子南緣（剪影用的方塊房子＋石燈＋大樟樹）
for x,y,w,d in [(-6,-93,8,6),(9,-88,9,6),(-24,-110,8,6),(22,-112,8,6),(-30,-150,7,5),(26,-165,8,6),(40,-140,7,5)]:
    box('vh',x,y,0,w,d,3.2,M['wall']); roof('vr',x,y,3.2,w+1.6,d+1.6,2.2)
for x,y in [(-2.6,-125),(3,-125),(-3,-82),(2.6,-82)]: box('lamp',x,y,0,.7,.7,2.4,M['stone'])
cyl('camT',0,0,0,1.6,9,M['wood'],10)
for k in range(6):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=9,location=(R.uniform(-8,8),R.uniform(-8,8),14+R.uniform(0,4))); bpy.context.object.data.materials.append(M['leaf'])
# ① 起點：路牌、里程石、貨板車
x,y=START; z=gh(x,y)
box('signpost',x+4,y+2,z,.25,.25,2.6,M['wood']); box('signboard',x+4.6,y+2,z+1.9,1.2,.08,.35,M['wood'],.3)
for k,(dx,dy) in enumerate([(-4,6),(-5,-14),(4,30)]): box('milestone',x+dx,y+dy,gh(x+dx,y+dy),.5,.3,1.1,M['stone'])
box('cart',x-5,y-3,z+.6,3.2,1.6,.8,M['wood'],.2); cyl('wheel',x-5,y-3.9,z,.6,.15,M['wood'],12).rotation_euler.x=math.pi/2
box('cargo',x-5.3,y-3,z+1.4,2,1.2,.7,M['cloth'],.2)
# ② 土地祠：老樹下
x,y=SHRINE; z=gh(x,y)
box('shrine_base',x,y,z,2.4,2,.6,M['stone']); box('shrine',x,y,z+.6,1.6,1.3,1.4,M['stone']); roof('shrine_roof',x,y,z+2,2.2,1.9,.8)
cyl('incense',x,y-1.6,z,.3,.8,M['stone'],10); tree(x+4,y+4,1.6)
for k in range(6): box('step',x,y-2-k*.5,gh(x,y-2-k*.5),1.6,.5,.2,M['stone'])
# ③ 茶亭＋小攤
x,y=TEA; z=gh(x,y)
box('tea_floor',x,y,z,6,5,.3,M['stone'])
for dx in (-2.5,2.5):
    for dy in (-2,2): cyl('post',x+dx,y+dy,z+.3,.15,3,M['wood'],8)
roof('tea_roof',x,y,z+3.3,7.4,6.4,1.6)
for dx in (-1.3,1.3): box('table',x+dx,y,z+.3,1,1,.75,M['wood'])
box('stall',x+5,y+3,z,3,2,1.0,M['wood']); box('stall_roof',x+5,y+3,z+2.3,3.4,2.4,.15,M['cloth'],.1)
box('tea_flag',x+6.6,y+4,z,.12,.12,3.4,M['wood']); box('flagcloth',x+6.6,y+4.5,z+2.2,.05,.9,1.2,M['cloth'])
tree(x-7,y+6,1.3); tree(x-8,y-7,1.1)
# ④ 坡頂觀景
x,y=VIEW; z=gh(x,y)
box('bench',x,y,z,2,.6,.5,M['stone']); tree(x-6,y-3,1.4,'pine'); tree(x+2,y-9,1.0)
# 沿路：路燈、圍籬、田、草垛、零星大樹、竹叢
for i,(px,py) in enumerate(ROAD[1:-1]):
    if i%1==0: box('lamppost',px+4,py,gh(px+4,py),.2,.2,3,M['wood']); box('lantern',px+4,py,gh(px+4,py)+2.4,.4,.4,.5,M['cloth'])
for fx,fy,fw,fh in FIELDS:
    for k in range(int(fw//4)): box('fence',fx-fw/2+2+4*k,fy+fh/2,gh(fx-fw/2+2+4*k,fy+fh/2),3,.1,1.1,M['bamboo'])
    hay(fx+fw/2-3,fy-fh/2+3)
for x,y in [(-40,-250),(30,-215),(-30,-340),(32,-395),(-45,-390),(60,-235),(-70,-290),(-90,-220),(70,-380),(-20,-310)]: tree(x,y,R.uniform(.9,1.4),R.choice(['broad','broad','pine']))
for x,y in [(-55,-240),(-50,-360),(45,-320),(-38,-210),(50,-400)]: bamboo(x,y)
for k in range(40):
    x=R.uniform(-200,140); y=R.uniform(-460,-200)
    if poly_d(x,y,ROAD)>15 and poly_d(x,y,CREEK)>14 and abs(x)>45 and min(math.hypot(x-a,y-b) for a,b in [(72,-246),(80,-345),(44,-266),(-138,-288),(-62,-330),(-36,-364)])>14: tree(x,y,R.uniform(.8,1.3),R.choice(['broad','pine']))


# v002（12/21）：v001 設計圖太空、像平原 → 加密：路邊灌木石頭、樹群、大竹林、梯田田埂、石砌擋土牆
def shrub(x,y,s=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.8*s,location=(x,y,gh(x,y)+.4*s)); o=bpy.context.object; o.scale.z=.6; o.data.materials.append(M['leaf'])
def rock(x,y,s=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.6*s,location=(x,y,gh(x,y)+.15*s)); o=bpy.context.object; o.scale=(1.3,1,.6); o.rotation_euler.z=R.uniform(0,6); o.data.materials.append(M['stone'])
for i in range(len(ROAD)-1):
    a,b=Vector(ROAD[i]),Vector(ROAD[i+1])
    if a.y>-200: continue
    for t in range(10):
        p=a.lerp(b,t/10+R.uniform(0,.08)); d=(b-a).normalized(); n=Vector((-d.y,d.x))
        for side in (-1,1):
            q=p+n*side*R.uniform(4.5,8)
            if R.random()<.7: shrub(q.x,q.y,R.uniform(.7,1.4))
            if R.random()<.35: rock(q.x,q.y+1,R.uniform(.6,1.5))
for cx,cy,n in [(-60,-260,7),(-75,-320,6),(70,-300,6),(80,-360,5),(-100,-240,6),(-90,-380,5),(10,-215,3),(-45,-300,4)]:
    for k in range(n): tree(cx+R.uniform(-12,12),cy+R.uniform(-12,12),R.uniform(.9,1.5),R.choice(['broad','broad','pine']))
for cx,cy in [(-44,-278),(-40,-296),(30,-330),(34,-310),(-62,-232),(-20,-410),(50,-215)]:
    for k in range(3): bamboo(cx+R.uniform(-4,4),cy+R.uniform(-4,4))
# 東側梯田：一層層田埂
for k in range(7):
    y=-215-k*26
    for j in range(3):
        x0=55+j*22; box('ridge',x0,y,gh(x0,y)-.2,20,1.0,.5,M['grass']); box('terrace',x0,y-12,gh(x0,y-12)-.1,19,22,.12,M['field'])
# 路邊坡的石砌擋土牆
for i,(px,py) in enumerate(ROAD[2:-1]):
    box('wall',px-6,py,gh(px-6,py)-.5,1.0,14,1.6,M['stone'],.15)


# v003（12/21）：z1nnz 選了四樣加內容 → ⑤ 梯田農家×2 ⑥ 龍骨水車＋小石板橋 ⑦ 溪邊小徑＋洗衣石 ⑧ 雷擊老樹＋斷碑 ⑨ 路邊小客棧
FARMPATH=[(11,-300),(46,-300),(72,-296)]; CREEKPATH=[(-32,-286),(-70,-292),(-110,-290),(-138,-288)]
def path(P,w=1.2):
    for i in range(len(P)-1):
        a,b=Vector(P[i]),Vector(P[i+1]); L=(b-a).length; d=(b-a)/L
        for t in range(int(L/2)):
            q=a+d*(t*2+1); box('path',q.x,q.y,gh(q.x,q.y)-.05,2.1,w*2,.12,M['road'],math.atan2(d.y,d.x))
path(FARMPATH); path(CREEKPATH)
def farmhouse(x,y,w,d,rot=0):
    z=gh(x,y); box('fh_base',x,y,z-.5,w+.6,d+.6,.8,M['stone'],rot); box('fh',x,y,z+.3,w,d,2.8,M['wall'],rot); roof('fh_roof',x,y,z+3.1,w+1.4,d+1.4,1.8,rot)
    box('rack',x+w/2+2,y,z,.15,3,1.8,M['wood']); box('mat',x,y-d/2-3,z,4,3,.08,M['hay'])   # 曬穀竹蓆
    box('coop',x-w/2-1.5,y-1,z,1.2,1,.9,M['bamboo']); box('wood_pile',x-w/2-.8,y+2,z,.8,2.2,1.0,M['wood'])
farmhouse(72,-246,8,5); farmhouse(80,-345,6,4.5,.2)
# ⑥ 龍骨水車（斜槽＋踩踏架）＋小石板橋
x,y=44,-266; z=gh(x,y); o=box('chain_pump',x+3,y,z+.4,7,.6,.4,M['wood']); o.rotation_euler.y=-.35
box('treadle',x-.5,y,z,1.4,1.6,1.6,M['wood']); box('treadle_bar',x-.5,y,z+1.6,.1,1.8,.1,M['wood']); cyl('wheel_top',x+6,y,z+1.6,.6,.5,M['wood'],10).rotation_euler.x=math.pi/2
box('slab_bridge',46,-300,gh(46,-300)+.3,2.2,3.2,.25,M['stone'],.1)
# ⑦ 溪邊：石階、洗衣石、釣魚大石
x,y=-138,-288
for k in range(5): box('step',x+3+k*1.0,y,gh(x+3+k*1.0,y)-.35,.9,2.2,.25,M['stone'])
for dx,dy in [(-4,1.5),(-4.5,-1.5),(-3.5,-3.5)]: box('wash_stone',x+dx,y+dy,gh(x+dx,y+dy)+.5,1.4,.9,.35,M['stone'],R.uniform(0,1))
rock(-142,-306,3.0); rock(-136,-310,1.8)
# ⑧ 雷擊老樹（半焦）＋斷碑
x,y=-62,-330; z=gh(x,y)
char=mat('char',(.05,.04,.035))
o=cyl('split_trunk_a',x-.6,y,z,.9,7,M['wood'],8,.5); o.rotation_euler.y=-.18
o=cyl('split_trunk_b',x+.7,y,z,.8,5,char,8,.3); o.rotation_euler.y=.35
for k in range(3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=2.6,location=(x-2+R.uniform(-1.5,1.5),y+R.uniform(-1.5,1.5),z+7+R.uniform(0,1.5))); o=bpy.context.object; o.scale.z=.7; o.data.materials.append(M['leaf'])
o=box('stele',x+3,y-2,z-.4,.9,.35,1.4,M['stone'],.3); o.rotation_euler.x=.25
box('stele_top',x+4.2,y-3,z,.8,.35,.4,M['stone'],1.2)
# ⑨ 路邊小客棧：兩層＋馬棚＋水槽
x,y=-36,-364; z=gh(x,y)
box('inn_base',x,y,z-.6,11,8,.9,M['stone']); box('inn1',x,y,z+.3,10,7,3.2,M['wall']); box('inn2',x,y,z+3.5,8.5,6,2.8,M['wall']); roof('inn_roof1',x,y,z+3.3,11.5,8.5,.8); roof('inn_roof2',x,y,z+6.3,10,7.5,2.2)
box('inn_flag',x+6,y+3,z,.15,.15,5,M['wood']); box('inn_flagcloth',x+6,y+3.6,z+3.2,.05,1,1.6,M['cloth'])
box('stable',x-9,y-1,z,5,4,2.6,M['wood']); box('stable_roof',x-9,y-1,z+2.6,5.6,4.6,.2,M['tile'],.0); box('trough',x-6,y-4.5,z,2.2,.6,.6,M['wood'])
box('porch_bench',x+2,y-4.2,z+.3,2.4,.5,.45,M['wood'])

# 光、霧、天
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs['Color'].default_value=(.55,.70,.90,1); bg.inputs['Strength'].default_value=1.0
bpy.ops.object.light_add(type='SUN',rotation=(math.radians(50),0,math.radians(-35))); bpy.context.object.data.energy=4; bpy.context.object.data.angle=math.radians(2)
vol=bpy.data.materials.new('fog'); vol.use_nodes=True; nt=vol.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]
pv=nt.nodes.new('ShaderNodeVolumePrincipled'); pv.inputs['Density'].default_value=.0012; out=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(pv.outputs[0],out.inputs['Volume'])
bpy.ops.mesh.primitive_cube_add(size=1,location=(-40,-290,20)); fb=bpy.context.object; fb.name='fogbox'; fb.scale=(700,700,80); fb.data.materials.append(vol)
sc.render.engine='CYCLES'
try:
    pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type!='CPU'
    sc.cycles.device='GPU'
except Exception as e: print('A2 gpu',e)
sc.cycles.samples=16 if QUICK else 48; sc.cycles.use_denoising=True
sc.view_settings.view_transform='AgX'

def shot(n,loc,tgt,lens,res=(1536,1024),ortho=None):
    if ONLY and n not in ONLY: return
    cd=bpy.data.cameras.new(n); cam=bpy.data.objects.new(n,cd); sc.collection.objects.link(cam)
    lx,ly,lz=loc; cam.location=(lx,ly,gh(lx,ly)+lz) if ortho is None else loc
    tx,ty,tz=tgt; t=Vector((tx,ty,gh(tx,ty)+tz)); cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    cd.lens=lens; cd.clip_end=2000
    if ortho: cd.type='ORTHO'; cd.ortho_scale=ortho; cam.rotation_euler=(0,0,0)
    sc.camera=cam; sc.render.resolution_x,sc.render.resolution_y=res; sc.render.filepath=OUT+f'A2_plan_{n}.png'
    bpy.ops.render.render(write_still=True); print('A2 SHOT',n)
# 走進來的順序：S 起點 → G 土地祠 → T 茶亭 → V 坡頂 → 高空
shot('S1',(-10,-430,1.7),(-6,-370,1.5),28)      # 起點往北看：路牌、板車，S 形路往上
shot('S2',(-22,-398,1.7),(-6,-388,1.2),35)      # 起點近看：路牌＋板車＋里程石
shot('G1',(10,-336,1.7),(22,-318,1.5),30)       # 從路上看土地祠＋老樹
shot('G2',(28,-300,1.7),(12,-336,1.0),30)       # 從祠後往南回看官道
shot('T1',(-8,-300,1.7),(-32,-286,1.8),30)      # 從路上看茶亭
shot('T2',(-30,-285,1.4),(-140,-300,2),30)      # 坐在茶亭往西看溪
shot('R1',(4,-265,1.7),(-12,-230,2),30)         # 路中段往北上坡看
shot('V1',(-20,-228,2.2),(-2,-120,5),26)        # 坡頂第一次看見村子（最重要）
shot('V2',(-6,-205,1.7),(-2,-330,-4),28)        # 村口往南回看整條官道
shot('F1',(26,-268,1.7),(72,-250,2),30)       # ⑤⑥ 從路往東看：龍骨水車、梯田、農家
shot('W1',(-130,-304,4.5),(-150,-284,-3),26)     # ⑦ 小徑盡頭看溪邊洗衣石
shot('L1',(-38,-314,1.7),(-62,-332,4),30)       # ⑧ 雷擊老樹＋斷碑
shot('I1',(-6,-352,1.7),(-36,-364,3),30)        # ⑨ 從官道看小客棧
shot('OV1',(-120,-470,90),(-10,-280,0),30)      # 高空：西南往東北
shot('OV2',(110,-420,80),(-20,-260,0),30)       # 高空：東南往西北
shot('TOP',(-40,-290,400),(-40,-290,0),40,(1024,1280),ortho=340)
print('A2 PLAN DONE')
