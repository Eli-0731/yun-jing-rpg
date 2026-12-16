# 材質樣板：每種材質一張圖，左邊「常見的錯」、右邊「我們的做法」，同一盞燈、同一台相機
#   blender -b --factory-startup -P swatches.py            全部
#   blender -b --factory-startup -P swatches.py -- wood stone   只跑幾種（wood stone rock wall tile bark grass leaf moss）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ct_mats import *

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'images')
os.makedirs(OUT, exist_ok=True)


def flat(name, col, rough=.6, scale=None, col2=None):      # 「常見的錯」用的材質：一個顏色，或一團糊糊的雜訊
    m = bpy.data.materials.new(name)
    N, L, B = nodes(m)
    if scale:
        L.new(ramp(N, L, nz(N, L, scale, 2), [(.35, col), (.65, col2)]), B.inputs['Base Color'])
    else:
        B.inputs['Base Color'].default_value = (*col, 1)
    B.inputs['Roughness'].default_value = rough
    return m


def cube(name, c, s, mat, rot=(0, 0, 0), bev=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = s
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if bev:
        b = o.modifiers.new('b', 'BEVEL')
        b.width = bev
        b.segments = 2
    return o


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 128
    sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        pr.compute_device_type = 'OPTIX'
        pr.get_devices()
        for d in pr.devices:
            d.use = True
        sc.cycles.device = 'GPU'
    except Exception as e:
        print('CPU', e)
    sc.render.resolution_x, sc.render.resolution_y = 1500, 750
    sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('W')
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (.62, .74, .9, 1)
    bg.inputs[1].default_value = .75
    s = bpy.data.lights.new('S', 'SUN')
    s.energy = 5.0
    s.angle = .02
    s.color = (1, .95, .86)
    so = bpy.data.objects.new('S', s)
    so.rotation_euler = (math.radians(48), math.radians(8), math.radians(-38))
    sc.collection.objects.link(so)
    gm = flat('Ground', (.17, .14, .10), .95, 3, (.25, .21, .155))
    bpy.ops.mesh.primitive_plane_add(size=60)
    bpy.context.object.data.materials.append(gm)
    return sc


def shot(sc, name, loc, tgt, lens):
    c = bpy.data.cameras.new('C')
    c.lens = lens * .70
    o = bpy.data.objects.new('C', c)
    sc.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = o
    sc.render.filepath = f'{OUT}/{name}.png'
    bpy.ops.render.render(write_still=True)
    print('SWATCH', name)


def wood(sc):
    # 左：直方塊＋木板貼圖方向錯＋橘色；右：手削木料，直橫料各用自己的木紋
    bad = old_wood('Bad', 'Y', ((.25, .12, .04), (.42, .21, .08), (.55, .30, .12)), 0)
    v, h = old_wood('V', 'Z'), old_wood('H', 'X')
    gv, gh = old_wood('GV', 'Z', WOOD_GREY), old_wood('GH', 'X', WOOD_GREY)
    for ox, good in ((-1.15, 0), (1.15, 1)):
        for k, (x, w) in enumerate(((-.75, .15), (.75, .15), (0, .11))):
            f = hewn_box if good else cube
            f(f'P{k}{good}', (ox + x, 0, .65), (w, w, 1.3), (v if k < 2 else gv) if good else bad)
        for k, (z, hh) in enumerate(((1.2, .14), (.72, .09), (.2, .12))):
            f = hewn_box if good else cube
            f(f'B{k}{good}', (ox, -.02, z), (1.75, .12, hh), (h if k != 1 else gh) if good else bad)
    shot(sc, 'wood', (0, -4.3, 1.25), (0, 0, .66), 46)


def stone_(sc):
    bad = flat('BadStone', (.36, .35, .33), .7, 2.5, (.48, .47, .45))
    gr, li, sl = stone('Gr', GRANITE, moss=.45), stone('Li', LIMESTONE, moss=.35, grain=110), stone('Sl', SLATE, speck=.08, moss=.6)
    for ox, good in ((-1.25, 0), (1.25, 1)):
        for k, (c, s) in enumerate((((-.35, .1, .14), (1.35, .65, .28)), ((-.2, .25, .41), (1.0, .42, .26)), ((.72, -.1, .42), (.34, .34, .84)))):
            c = (c[0] + ox, c[1], c[2])
            if good:
                o = cut_stone(f'S{k}', s, (gr, li, sl)[k], k + 2)
                o.location = c
                o.rotation_euler.z = (.02, -.03, .05)[k]
            else:
                cube(f'BS{k}', c, s, bad, bev=.02)
    shot(sc, 'stone', (0, -4.3, 1.55), (0, 0, .36), 48)


def rock_(sc):
    bad = flat('BadRock', (.30, .30, .28), .7, 2, (.42, .42, .40))
    riv, mtn = stone('River', LIMESTONE, moss=.5, streak=.3), stone('Mtn', GRANITE, moss=1.0)
    for k, (x, y, s, rd, sd) in enumerate(((-.55, .2, (1.1, .9, .8), .15, 4), (.45, .35, (1.15, .95, .62), .75, 7), (.05, -.5, (.6, .5, .32), .9, 9), (.85, -.4, (.36, .3, .2), 1, 12), (-.75, -.55, (.4, .34, .24), .8, 15))):
        bpy.ops.mesh.primitive_uv_sphere_add(location=(x - 1.25, y, s[2] * .36), segments=48, ring_count=24)
        o = bpy.context.object
        o.scale = [q / 2 for q in s]
        o.data.materials.append(bad)
        bpy.ops.object.shade_smooth()
        o = rock(f'R{k}', s, mtn if k == 0 else riv, sd, rd, 11 if k == 0 else 7)
        o.location = (x + 1.25, y, s[2] * .34)
        o.rotation_euler.z = k * 1.3
    shot(sc, 'rock', (0, -4.4, 1.75), (0, 0, .3), 48)


def wall(sc):
    bad = flat('BadWall', (.78, .74, .66), .8, 1.2, (.66, .60, .50))
    cube('BW', (-1.3, .1, 1), (2.2, .2, 2), bad)
    cube('BP', (-1.3, .06, .12), (2.24, .3, .24), flat('BadP', (.35, .34, .32), .8))
    o = rubble_wall('Body', 2.2, 2.0, wallstone_mat(), 4)
    o.location = (.2, .03, 0)
    o = plaster_shell('Shell', 2.2, 2.0, plaster_mat(), 6, peel=.05)
    o.location = (.2, 0, 0)
    o = rubble_wall('Plinth', 2.3, .30, stone('PlS', GRANITE, moss=.6), 8, .34, .14, .34)
    o.location = (.15, -.10, 0)
    shot(sc, 'wall', (.15, -4.9, 1.35), (0, 0, .98), 46)


def tile(sc):
    bad = flat('BadTile', (.06, .06, .065), .5)
    bm = bmesh.new()
    a = math.radians(30)
    rowv = []
    for j in (0, 1):
        for i in range(81):
            x = 2.2 * i / 80
            rowv.append(bm.verts.new((x, -2.0 * j * math.cos(a), -2.0 * j * math.sin(a) + .04 * abs(math.sin(x / .22 * math.pi)))))
    for i in range(80):
        bm.faces.new((rowv[i], rowv[i + 1], rowv[82 + i], rowv[81 + i]))
    o = mesh_obj(bm, 'BadRoof', bad)
    o.location = (-2.4, 1, 1.4)
    o = tile_roof('Roof', 2.2, 2.0, 30, tile_mat(), 5)
    o.location = (.2, 1, 1.4)
    shot(sc, 'tile', (0, -3.6, 2.05), (0, .05, .84), 44)


def bark(sc):
    bad = flat('BadBark', (.16, .09, .05), .8, 4, (.26, .16, .09))
    bpy.ops.mesh.primitive_cylinder_add(radius=.42, depth=2.6, location=(-1.2, 0, 1.2), vertices=40)
    bpy.context.object.data.materials.append(bad)
    bpy.ops.object.shade_smooth()
    for k in range(4):
        an = -2.6 + k * .75
        bpy.ops.mesh.primitive_cone_add(radius1=.13, radius2=.04, depth=.9, location=(-1.2 + math.cos(an) * .75, math.sin(an) * .6, .06), rotation=(math.radians(90), 0, an + math.pi / 2), vertices=24)
        bpy.context.object.data.materials.append(bad)
        bpy.ops.object.shade_smooth()
    m = bark_mat()
    bark_tube('Trunk', [(1.2, 0, -.1), (1.18, .02, .5), (1.27, .02, 1.2), (1.2, .05, 1.9), (1.3, .1, 2.6)], .42, .34, m, 2.0, NU=260, flare=.55, step=.010)
    for k, (an, ln) in enumerate(((-2.75, 1.15), (-2.0, .9), (-1.25, 1.05), (-.45, 1.2))):
        c, s = math.cos(an), math.sin(an)
        bark_tube(f'Root{k}', [(1.2 + c * .28, s * .28, .34), (1.2 + c * .55, s * .55, .13), (1.2 + c * (.55 + ln * .3), s * (.55 + ln * .3) + .05, .045), (1.2 + c * (.5 + ln * .65), s * (.5 + ln * .65) - .05, .0), (1.2 + c * (.5 + ln), s * (.5 + ln), -.08)],
                  .17, .035, m, 5.0 + k, amp=.035, NU=110, step=.010, moss=.9)
    shot(sc, 'bark', (0, -4.3, 1.35), (0, 0, .86), 48)


def grass_(sc):
    rr = random.Random(5)
    bad = flat('BadGrass', (.06, .26, .03), .5)
    for k in range(46):      # 左：每叢一樣高、直直的、同一個綠、沒有枯葉
        x, y = -1.25 + rr.uniform(-.95, .95), rr.uniform(-.8, .6)
        bm = bmesh.new()
        for q in range(8):
            a = q * .785
            p = Vector((x, y, 0))
            s = Vector((-math.sin(a), math.cos(a), 0)) * .011
            t = p + Vector((math.cos(a) * .07, math.sin(a) * .07, .30))
            bm.faces.new([bm.verts.new(v) for v in (p - s, p + s, t)])
        mesh_obj(bm, 'BG', bad, False)
    g, f = LeafBuf(), LeafBuf()
    for k in range(420):
        x, y = 1.25 + rr.uniform(-.98, .98), rr.uniform(-.85, .65)
        cl = .5 + noise.noise((x * 1.6, y * 1.6, 3))               # 疏密：一團一團，中間留空
        if rr.random() < cl * 1.3:
            grass(g, (x, y, 0), rr, rr.uniform(.14, .42) * (.6 + cl * .7), rr.randint(24, 44))
    for k in range(34):                                             # 混幾株闊葉小草
        x, y = 1.25 + rr.uniform(-.95, .95), rr.uniform(-.85, .3)
        for q in range(rr.randint(6, 9)):
            a = q * .9 + rr.uniform(-.2, .2)
            o = Vector((math.cos(a), math.sin(a), 0))
            d = (o + Vector((0, 0, rr.uniform(.35, .9)))).normalized()
            sd = Vector((-o.y, o.x, 0))
            t = rr.uniform(.8, 1.2)
            f.leaf(Vector((x, y, 0)), d, sd, sd.cross(d), rr.uniform(.08, .15), .024, OVAL, .35, 0, .5, (t, t, t), (t * 1.15, t * 1.05, t), 9, 4)
    g.build('Grass', leaf_mat('GrassM', (.055, .115, .016), (.14, .22, .035), (.26, .33, .09), 0, .35))
    f.build('Forb', leaf_mat('ForbM', (.04, .09, .018), (.10, .17, .035), (.28, .32, .12), 6))
    shot(sc, 'grass', (0, -3.6, 1.15), (0, -.05, .12), 48)


def leaf(sc):
    # 葉脈特寫：左＝一片平板、單色；右＝對折、下垂、中脈側脈、葉緣、透光
    rr = random.Random(2)
    bad, b, g = flat('BadLeaf', (.07, .24, .04), .5), LeafBuf(), LeafBuf()
    for ox, buf, good in ((-.34, b, 0), (.34, g, 1)):
        for k in range(8):
            a = k * 2.4
            o = Vector((math.cos(a), math.sin(a), 0))
            el = .25 + .14 * k if good else .6
            d = (o * math.cos(el) + Vector((0, 0, math.sin(el)))).normalized()
            sd = Vector((-o.y, o.x, 0))
            t = rr.uniform(.75, 1.2)
            ln = rr.uniform(.22, .31) if good else .27
            buf.leaf(Vector((ox, 0, .06)), d, sd, sd.cross(d), ln, ln * .27, OVAL, .28 if good else 0, -.2 if good else 0, rr.uniform(.2, .6) if good else 0,
                     (t, t, t), (t * 1.25, t * 1.1, t * .9), 22, 12, rr.uniform(-.3, .3) if good else 0)
    b.build('BL', bad)
    g.build('GL', leaf_mat('LeafM', (.03, .075, .014), (.085, .15, .03), (.26, .33, .12), 8, .3, .42))
    shot(sc, 'leaf', (0, -1.0, .6), (0, 0, .12), 56)


def moss(sc):
    # 左：整顆塗綠；右：苔只長在朝上、低處，有絨毛，邊界碎，石頭和木頭都看得見
    bad = flat('BadMoss', (.08, .20, .03), .6, 3, (.12, .28, .05))
    for ox, good in ((-1.2, 0), (1.2, 1)):
        o = rock(f'M{good}', (1.2, .95, .75), stone('MS', GRANITE, moss=1.25) if good else bad, 21, .35, 10)
        o.location = (ox - .25, .25, .28)
        if good:
            w = old_wood('MW', 'X', WOOD_GREY)
            mossify(w, .75, .1, .5)
            hewn_box('ML', (ox + .25, -.55, .12), (1.5, .26, .24), w, (0, 0, .15))
        else:
            cube('BML', (ox + .25, -.55, .12), (1.5, .26, .24), bad, (0, 0, .15))
    shot(sc, 'moss', (0, -4.0, 1.75), (0, -.05, .26), 50)


ALL = {'wood': wood, 'stone': stone_, 'rock': rock_, 'wall': wall, 'tile': tile, 'bark': bark, 'grass': grass_, 'leaf': leaf, 'moss': moss}
for k, f in ALL.items():
    if not ARGS or k in ARGS:
        try:
            f(setup())
        except Exception:
            import traceback
            traceback.print_exc()
print('SWATCHES DONE')
