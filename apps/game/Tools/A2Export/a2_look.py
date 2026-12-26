# A2 光線：西南方傍晚暖陽、藍天淡雲、遠處暖霧（12/26）。可單獨開存檔試，也給 a2_scene.py 用
#   python bl.py <log> -b ../a2-plan/scene/A2_scene_s1.blend -P ../a2-plan/a2_look.py -- only=S1,T1 out=r1 [res=.6] [spp=48]
import bpy, math, sys, os
from mathutils import Vector
def look(sc, elev=25., az=24., sun=13.5, sky=1.28, haze=.00062, expo=.62, top=16.):
    w = bpy.data.worlds.get('A2_World') or bpy.data.worlds.new('A2_World'); sc.world = w; w.use_nodes = True; nt = w.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]; N, L = nt.nodes, nt.links
    def nd(t, **k):
        n = N.new(t); [setattr(n, a, b) for a, b in k.items()]; return n
    def ramp(f, pts):
        r = nd('ShaderNodeValToRGB'); e = r.color_ramp.elements
        while len(e) > 1: e.remove(e[-1])
        e[0].position, e[0].color = pts[0][0], (*pts[0][1], 1)
        for p, c in pts[1:]: q = e.new(p); q.color = (*c, 1)
        L.new(f, r.inputs[0]); return r.outputs['Color']
    def mix(f, a, b, mode='MIX'):
        m = nd('ShaderNodeMixRGB', blend_type=mode); L.new(f, m.inputs[0]) if not isinstance(f, float) else setattr(m.inputs[0], 'default_value', f)
        for i, s in ((1, a), (2, b)): L.new(s, m.inputs[i]) if hasattr(s, 'links') else setattr(m.inputs[i], 'default_value', (*s, 1))
        return m.outputs[0]
    tc = nd('ShaderNodeTexCoord'); g = tc.outputs['Generated']; sp = nd('ShaderNodeSeparateXYZ'); L.new(g, sp.inputs[0]); z = sp.outputs['Z']
    a = math.radians(az); d = Vector((-math.sin(a), math.cos(a), 0))       # 光前進的水平方向；太陽在 -d
    s_dir = Vector((-d.x * math.cos(math.radians(elev)), -d.y * math.cos(math.radians(elev)), math.sin(math.radians(elev))))
    base = ramp(z, [(0, (.80, .74, .66)), (.05, (.70, .74, .80)), (.16, (.36, .53, .86)), (.5, (.15, .32, .74)), (1, (.09, .22, .60))])
    dt = nd('ShaderNodeVectorMath', operation='DOT_PRODUCT'); L.new(g, dt.inputs[0]); dt.inputs[1].default_value = s_dir
    glow = ramp(dt.outputs['Value'], [(.0, (0, 0, 0)), (.55, (.05, .05, .05)), (.86, (.38, .38, .38)), (1, (1, 1, 1))]); c = mix(glow, base, (1.45, 1.02, .62))
    mp = nd('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.1, 1.1, 7.5); mp.inputs['Rotation'].default_value = (0, 0, .5); L.new(g, mp.inputs['Vector']); nz = nd('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.1; nz.inputs['Detail'].default_value = 7; nz.inputs['Roughness'].default_value = .56; L.new(mp.outputs[0], nz.inputs['Vector'])
    cl = ramp(nz.outputs['Fac'], [(.52, (0, 0, 0)), (.72, (.75, .75, .75))]); fade = ramp(z, [(.02, (0, 0, 0)), (.10, (1, 1, 1)), (.6, (.35, .35, .35))]); c = mix(mix(1., cl, fade, 'MULTIPLY'), c, (1.12, 1.0, .90))
    bg = nd('ShaderNodeBackground'); bg.inputs['Strength'].default_value = sky; L.new(c, bg.inputs['Color']); o = nd('ShaderNodeOutputWorld'); b2 = nd('ShaderNodeBackground'); b2.inputs['Strength'].default_value = sky * .46; hs = nd('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1.28; L.new(c, hs.inputs['Color']); L.new(hs.outputs[0], b2.inputs['Color']); lp = nd('ShaderNodeLightPath'); ms = nd('ShaderNodeMixShader'); L.new(lp.outputs['Is Camera Ray'], ms.inputs[0]); L.new(bg.outputs[0], ms.inputs[1]); L.new(b2.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], o.inputs['Surface'])      # 鏡頭看到的天空壓深、飽和，打光的天光不變
    for ob in [o for o in sc.objects if o.type == 'LIGHT']: bpy.data.objects.remove(ob, do_unlink=True)
    ld = bpy.data.lights.new('A2_Sun', 'SUN'); lo = bpy.data.objects.new('A2_Sun', ld); sc.collection.objects.link(lo); lo.rotation_euler = (math.radians(90 - elev), 0, a); ld.energy = sun; ld.angle = math.radians(1.2); ld.color = (1, .66, .33)
    v = bpy.data.materials.get('A2_Haze')
    if v:
        pv = next(n for n in v.node_tree.nodes if n.type == 'PRINCIPLED_VOLUME'); pv.inputs['Density'].default_value = haze; pv.inputs['Color'].default_value = (.95, .90, .82, 1); pv.inputs['Anisotropy'].default_value = .45
        hz = bpy.data.objects.get('A2_Haze')
        if hz: hz.scale = (3600, 3600, 60); hz.location = (-40, -290, top - 30)      # 只留貼地一層：遠處有霧，頭上是藍天
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = expo
if __name__ == '__main__' and '--' in sys.argv and os.path.basename(sys.argv[sys.argv.index('-P') + 1]) == 'a2_look.py':
    A = dict(x.split('=') for x in sys.argv[sys.argv.index('--') + 1:] if '=' in x); sc = bpy.context.scene; look(sc, **{k: float(A[k]) for k in ('elev', 'az', 'sun', 'sky', 'haze', 'expo', 'top') if k in A})
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices: d.use = d.type != 'CPU'
        sc.cycles.device = 'GPU'
    except Exception as e: print('A2L gpu', e)
    sc.cycles.samples = int(A.get('spp', 48)); sc.cycles.use_denoising = True; O = 'D:/chengtian/4-素材與快取/a2-plan/scene/' + A.get('out', 'r1') + '/'; os.makedirs(O, exist_ok=True); r = float(A.get('res', .6)); src = open('D:/chengtian/4-素材與快取/a2-plan/a2_scene.py', encoding='utf-8').read(); V = []
    def view(n, loc, tgt, lens, res=(1536, 1024), ortho=None): V.append((n, loc, tgt, lens, res))
    exec('\n'.join(l for l in src.splitlines() if l.startswith("view('")))
    g = bpy.data.objects['A2_Ground']; dg = bpy.context.evaluated_depsgraph_get()
    def gz(x, y): ok, p, *_ = g.ray_cast((x, y, 500), (0, 0, -1)); return p.z if ok else 0.
    for n, loc, tgt, lens, res in V:
        if n not in A.get('only', 'S1').split(','): continue
        cam = bpy.data.objects.new('L_' + n, bpy.data.cameras.new('L_' + n)); sc.collection.objects.link(cam); cam.location = (loc[0], loc[1], gz(*loc[:2]) + loc[2]); t = Vector((tgt[0], tgt[1], gz(*tgt[:2]) + tgt[2])); cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.clip_end = 3000
        sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = int(res[0] * r), int(res[1] * r); sc.render.filepath = O + n + '.png'; bpy.ops.render.render(write_still=True); print('A2L SHOT', n, flush=True)
