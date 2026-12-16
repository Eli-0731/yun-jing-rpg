# ---- 12/04 核心組：村子外圍樹林、竹林、遠山樹冠；鏡頭前雜物清掉；成品換上（Josh 竹簍、掛件、瓦頂木攤）----
ER = random.Random(1204)


def _bb(o):
    c = [o.matrix_world @ Vector(v) for v in o.bound_box]
    return Vector((min(p.x for p in c), min(p.y for p in c), min(p.z for p in c))), Vector((max(p.x for p in c), max(p.y for p in c), max(p.z for p in c)))


bpy.context.view_layer.update()
# 診斷：設計圖相機 3 m 內有什麼東西、廣場正面石階前那棵多出來的草是誰
for v in VIEWS:
    if v[0].startswith('OV'):
        continue
    cp = Vector(v[2]); near = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or o.name in ('Ground', 'Water', 'V_Hills'):
            continue
        a_, b_ = _bb(o)
        if (b_ - a_).length > 25:
            continue
        q = Vector((min(max(cp.x, a_.x), b_.x), min(max(cp.y, a_.y), b_.y), min(max(cp.z, a_.z), b_.z)))
        if (q - cp).length < 2.2:
            near.append((round((q - cp).length, 1), o.name, o.parent.name if o.parent else ''))
    if near:
        print('NEARCAM', v[0], sorted(near)[:6])
for o in bpy.data.objects:
    if o.type == 'MESH' and not o.name.startswith('PZ_') and not o.hide_render:
        a_, b_ = _bb(o); c = (a_ + b_) / 2
        if abs(c.x + .5) < 4 and -27 < c.y < -12 and (b_ - a_).length < 6:
            print('PLAZAOBJ', o.name, o.parent.name if o.parent else '', [round(k, 1) for k in c], round((b_ - a_).length, 1))

# 1. 大樹（Josh TR03 闊葉樹三款）：村子外圍一圈樹林、村裡房子後面零星幾棵
TREES3 = [f'trees-v2/TR03_{k}_Camphor/TR03_{k}_Camphor_v002.glb' for k in 'ABC']
_VC = [(Vector(v[2][:2]), Vector(v[3][:2])) for v in VIEWS if not v[0].startswith('OV')]


def _treeok(x, y, r):
    p = Vector((x, y))
    if poly_d(x, y, CREEK) < 8.5 + r * .4 or _on_road(x, y, r * .55) or _inside_house(x, y, 1.5 + r * .35):
        return False
    if math.hypot(x - YARD_C[0], y - YARD_C[1]) < YARD_R + r or abs(x - HERB[0]) < HERB[2] / 2 + r and abs(y - HERB[1]) < HERB[3] / 2 + r:
        return False
    if math.hypot(x - PLAZA_C[0], y - PLAZA_C[1]) < 46 or math.hypot(x - ALCH[0], y - ALCH[1]) < 9 or math.hypot(x - PAVILION[0], y - PAVILION[1]) < 8 or math.hypot(x - MILL[0], y - MILL[1]) < 14:
        return False
    if 8 < x < 62 and -165 < y < -96:   # 稻田
        return False
    for cp, ct in _VC:   # 鏡頭到主體之間的視線
        dv = (ct - cp); L_ = dv.length; dv.normalize(); t = (p - cp).dot(dv)
        if -3 < t < min(L_, 60) and (p - (cp + dv * t)).length < r + 1.5 + max(0, t) * .28:
            return False
    return True


placed = []
def _far(x, y, r):
    return all((x - a) ** 2 + (y - b) ** 2 > (r + c) ** 2 * .55 for a, b, c in placed)


nt = 0
for k in range(9000):
    a_ = ER.uniform(0, 2 * math.pi); r_ = 40 + 200 * math.sqrt(ER.random())
    x, y = r_ * math.cos(a_), r_ * math.sin(a_) - 40
    dens = .10 if r_ < 85 else (.6 if r_ < 110 else 1)
    if ER.random() > dens:
        continue
    r = ER.uniform(3.6, 5.2)
    if not _treeok(x, y, r) or not _far(x, y, r):
        continue
    s_ = ER.uniform(.85, 1.25)
    place_asset(ER.choice(TREES3), (x, y, gh(x, y) - .15), ER.uniform(0, 6.28), s_, tag='V_FOREST'); placed.append((x, y, r)); nt += 1
    if nt >= 420:
        break
print('FOREST', nt)
# 樹葉：遊戲版葉片在白天偏黑 → 微亮微透
for m in bpy.data.materials:
    if 'TR03' in m.name or 'Camphor' in m.name:
        B_ = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        print('TREEMAT', m.name, B_.inputs['Base Color'].is_linked if B_ else None, m.surface_render_method if hasattr(m, 'surface_render_method') else '')

# 2. 竹林：溪西岸、村子東邊各一大片（設計圖 K2、K4、K5、H3 背後都是竹林牆）
if os.path.exists(BB):
    nb = 0
    for k in range(5000):
        a_ = ER.uniform(0, 2 * math.pi); r_ = ER.uniform(45, 130)
        x, y = r_ * math.cos(a_), r_ * math.sin(a_) - 40
        if noise.noise(Vector((x * .02, y * .02, 5.5))) < .06 or not _treeok(x, y, 2.6) or not _far(x, y, 1.6):
            continue
        src_ = ER.choice(clumps); e = bpy.data.objects.new(f'V_Grove{nb}', None); sc.collection.objects.link(e)
        for ch in src_.children:
            c2 = ch.copy(); sc.collection.objects.link(c2); c2.parent = e
        e.location = (x, y, gh(x, y) - .1); e.rotation_euler.z = ER.uniform(0, 6.28); s_ = ER.uniform(1.05, 1.5); e.scale = (s_, s_, s_)
        placed.append((x, y, 1.6)); nb += 1
        if nb >= 260:
            break
    print('GROVE', nb)

# 3. 遠山：用真的樹（TR03 三款的 LOD2）鋪滿山面，一棵棵樹冠，不是泡泡
hb.inputs['Roughness'].default_value = 1; hb.inputs['Specular IOR Level'].default_value = 0
for k_, K3 in enumerate('ABC'):
    b4 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=TA + f'trees-v2/TR03_{K3}_Camphor/TR03_{K3}_Camphor_v002.glb'); new_ = [o for o in bpy.data.objects if o not in b4]
    src_ = next(o for o in new_ if 'LOD2' in o.name); src_.parent = None; src_.matrix_world = Matrix.Translation((0, 0, -300)); src_.hide_render = True; src_.name = f'V_HillTree{K3}'
    for o in new_:
        if o is not src_: bpy.data.objects.remove(o, do_unlink=True)
    gn_scatter(ho, src_, .0042, f'V_HillTrees{K3}', scale=(.5, .9), seed=3 + k_)
# 樹葉整體往黃綠提亮（白天受光），遠近一致
for m in bpy.data.materials:
    if m.use_nodes and 'TR03_Leaves' in m.name and not m.get('lit'):
        m['lit'] = 1; N_, L_ = m.node_tree.nodes, m.node_tree.links; B_ = next(n for n in N_ if n.type == 'BSDF_PRINCIPLED'); ip = B_.inputs['Base Color']
        if ip.is_linked:
            f_ = ip.links[0].from_socket; oi_ = N_.new('ShaderNodeObjectInfo'); rc_ = ramp(N_, [(0, (1.6, 1.4, .95)), (.5, (2.0, 1.55, .95)), (1, (2.7, 1.8, .9))]); L_.new(oi_.outputs['Random'], rc_.inputs[0])
            mx_ = N_.new('ShaderNodeMixRGB'); mx_.blend_type = 'MULTIPLY'; mx_.inputs[0].default_value = 1; L_.new(f_, mx_.inputs[1]); L_.new(rc_.outputs['Color'], mx_.inputs[2]); L_.new(mx_.outputs[0], ip)
            tl_ = N_.new('ShaderNodeBsdfTranslucent'); mt_ = N_.new('ShaderNodeMixRGB'); mt_.blend_type = 'MULTIPLY'; mt_.inputs[0].default_value = 1; mt_.inputs[2].default_value = (2.6, 2.5, 1.6, 1); L_.new(mx_.outputs[0], mt_.inputs[1]); L_.new(mt_.outputs[0], tl_.inputs[0]); ms_ = N_.new('ShaderNodeMixShader'); ms_.inputs[0].default_value = .42; ot_ = next(n for n in N_ if n.type == 'OUTPUT_MATERIAL'); f2_ = ot_.inputs['Surface'].links[0].from_socket      # 葉子透光，逆光才不會全黑
            L_.new(f2_, ms_.inputs[1]); L_.new(tl_.outputs[0], ms_.inputs[2]); L_.new(ms_.outputs[0], ot_.inputs['Surface'])
print('ENV DONE')
