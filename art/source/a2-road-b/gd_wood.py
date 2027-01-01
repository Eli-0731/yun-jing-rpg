# A2 村外官道木件（工作包 2026-12-21 B，joshsu54）：GD07b 木拴馬樁、GD40a 客棧招牌。
#   v002：照放大重畫的參考圖（art/references/GD07/hi、GD40/hi）雕刻，木刺、裂縫、回紋、漆皮長在圖上同樣的位置，顏色用同一批圖投影；形體在 wood_photo.py、投影在 photo_proj.py、雕刻工具在 kit/clay_sdf.py。
#   原點：外框底部中心、z = 0；正面 −Y。
#   blender -b -P art/source/a2-road-b/gd_wood.py -- item=40a look=<資料夾> tag=r1 [clay] [samples=32] [shots=a,b]
#   blender -b -P art/source/a2-road-b/gd_wood.py -- item=40a build
import bpy, os, sys, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'kit')]
import qy_common as Q
import clay_sdf as C
import photo_proj as PP
import wood_photo as W
from qy_common import K, arg, AV
from mathutils import Matrix, Vector
IT = {'07b': ('GD07b_HitchWood', '木拴馬樁', 2048), '40a': ('GD40a_InnSign', '客棧招牌', 2048)}
i = arg('item', '40a'); SID, ZH, TEX = IT[i]; VER = arg('ver', 'v002'); Q.clear(); hh = float(arg('h', 0))
hi, o = getattr(W, {'07b': 'make_post', '40a': 'make_sign'}[i])(*([hh] if hh else []))


def verts(x): a = np.empty(len(x.data.vertices) * 3, np.float32); x.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)


co = np.concatenate([verts(x) for x in hi]); lo_, hi_ = co.min(0), co.max(0); off = np.array([(lo_[0] + hi_[0]) / 2, (lo_[1] + hi_[1]) / 2, lo_[2]], np.float32); S = hi_ - lo_; T = Matrix.Translation(Vector([-float(q) for q in off])); done = set()
for x in hi:
    x.data.transform(T); x.data.update(); m = x.data.materials[0]
    if m.name in done: continue
    done.add(m.name)
    for n in list(m.node_tree.nodes):                                                    # 整件挪到原點以後，貼圖投影的座標要補回去
        if n.type == 'VECT_MATH' and n.operation == 'DOT_PRODUCT' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type == 'NEW_GEOMETRY': PP.shift(m.node_tree, n, off)
print('GD SIZE', SID, [round(float(q), 3) for q in S], 'OFF', off.round(4), flush=True)


def lows():
    """低模：木頭從乾淨版的雕刻減面，鐵件是照路徑掃出來的。"""
    q = o['low'](); q.data.transform(T); g = C.low(q, o['tris'], 'lo_body', o.get('smooth', 1)); bpy.data.objects.remove(q); ir = o['iron'](); [x.data.transform(T) for x in ir]; return [g, *ir]


look = arg('look')
if look:
    os.makedirs(look, exist_ok=True); tag = arg('tag', 'r1'); bpy.context.view_layer.update()
    if 'low' in AV:                                                                      # 看低模本身（檢查輪廓）
        g, *ir = lows(); [bpy.data.objects.remove(x) for x in hi]; print('LOW', Q.tris(g), [Q.tris(x) for x in ir], flush=True)
    if 'clay' in AV or 'low' in AV: Q.clay()
    Q.stage(wall=False, samples=int(arg('samples', 32)), sun=tuple(map(float, arg('sun', '46,10,-32').split(',')))); m = float(S[2]) / 2; B = float(max(S)); D = B * 9; only = arg('shots'); w = 36 * D / (B * 1.06); e = B
    SH = [('tvfront', (0, -D, m), (0, 0, m), w, (1100, 1100)), ('tvside', (D, 0, m), (0, 0, m), w, (1100, 1100)), ('tvback', (0, D, m), (0, 0, m), w, (1100, 1100)), ('tvleft', (-D, 0, m), (0, 0, m), w, (1100, 1100)), ('ref34', (-e * 1.0, -e * 1.75, e * .95), (0, 0, m * .95), 46, (1100, 900)), ('back34', (e * 1.0, e * 1.75, e * .95), (0, 0, m * .95), 46, (1100, 900))]
    SH += {'40a': [('near', (-.95, -.95, 1.05), (-.45, 0, .55), 60, (1200, 900)), ('fret', (-.60, -.50, .95), (-.60, -.02, .55), 60, (1200, 900)), ('under', (.8, -1.2, -.35), (.25, 0, .25), 50, (1200, 900)), ('topv', (.2, -.55, 1.75), (.35, 0, .70), 60, (1200, 900))],
           '07b': [('near', (-.55, -.95, 1.55), (0, 0, 1.08), 62, (1000, 1100)), ('top', (.25, -.55, 1.95), (0, 0, 1.15), 60, (1100, 1000)), ('topb', (-.35, .60, 1.85), (0, 0, 1.15), 60, (1100, 1000)), ('foot', (-.6, -.9, .55), (0, 0, .25), 55, (1000, 1000)), ('tipf', (0, -2.4, 1.19), (0, 0, 1.19), 270, (1000, 900)), ('tipb', (0, 2.4, 1.19), (0, 0, 1.19), 270, (1000, 900)), ('tipl', (-2.4, 0, 1.19), (0, 0, 1.19), 270, (1000, 900)), ('tipr', (2.4, 0, 1.19), (0, 0, 1.19), 270, (1000, 900))]}[i]
    for n, a, b, l, rs in SH:
        if (n in only.split(',')) if only else n in ('tvfront', 'tvside', 'tvback', 'ref34', 'near'): Q.shoot(os.path.join(look, f'{SID}_{n}_{tag}.png'), a, b, l, rs)

# ---------- 高模 → 低模、烘焙、輸出 ----------
NOTE = {'40a': '客棧掛的橫匾：三塊舊木板拼成，紅漆剝了一半、下緣發黑霉，外框一圈淺雕回紋，兩邊各一條鐵扣帶、吊環和一截鐵鍊。匾面沒有字，要不要題字由核心組決定。',
        '07b': '一根爛了頭的舊木拴馬樁：頂端裂成一根根木刺、中間爛空，腰上一圈鐵箍、扣環和粗鐵環；鐵環底下一片橘色鏽水，正面被繩子磨凹，腳邊泥濕發黑。'}
PLACE = {'40a': '⑨ 客棧門口', '07b': '⑨ 客棧門口'}; GN = {'40a': 'Sign', '07b': 'Post'}[i]
if 'build' in AV:
    import prop_parts as D
    bpy.context.view_layer.update(); parts = lows(); g, *ir = parts; g.name = SID[:5] + '_Wood'
    for x in ir: x.name = SID[:5] + '_Iron'
    names = D.tag_parts(parts); lo = Q.join(parts, 'lo_all'); TX = int(arg('tex', TEX)); print('LOW', Q.tris(lo), names, flush=True)
    for x in hi: x.hide_render = False
    Q.bake_atlas = lambda objs, base, size, **k: C.bake_hi(hi, objs[0], base, size, ext=o.get('ext', .006), sets=[([x for x in hi if ('iron' in x.name) == (n[-4:] == 'Iron')], {j}, .006 if n[-4:] == 'Iron' else o.get('ext', .006)) for j, n in enumerate(names)]); Q.tri_ngons = lambda objs: None; Q.apply_mods = lambda objs: None; Q.flatten = lambda objs, n: objs[0]
    f_ = lambda a: tuple(map(float, a)); cols = [(f_(np.array(a) - off), f_(np.array(b) - off)) for a, b in o['col']]; cols = [((a[0], a[1], max(0., a[2])), (b[0], b[1], min(b[2], float(S[2])))) for a, b in cols]
    info = dict(name_zh='村外官道 ' + ZH + ' ' + SID.split('_')[0], work_pack='docs/execution/2026-12-21/B-102h-josh.md', placement=PLACE[i] + '（擺放由核心組做）', note=NOTE[i], reference='art/references/' + SID[:4] + '/（Codex image_gen 出的三視圖和放大圖 hi/；選用與理由見 prompt.txt）',
                method='體素雕刻高模（art/source/a2-road-b/gd_wood.py＋wood_photo.py＋kit/clay_sdf.py），輪廓、裂縫、花紋照放大參考圖；顏色用同一批自己出的圖投影（photo_proj.py），烘到低模', double_sided='不需要雙面', origin_note='原點＝外框底部中心、z = 0 在最低點；正面朝 Blender −Y（Unity −Z）')
    RD = o['lod']; d, L, cl = Q.run_build(SID, VER, [(GN, [lo])], TX, info, cols, [(n, tuple(float(q) for q in np.array(p) - off)) for n, p in o.get('sock', [])], ratios=((1, .98), (2, .98)), lod_pre=lambda x, k: D.lod_by_part(x, k, names, RD))
    for x in hi: bpy.data.objects.remove(x)
    Q.validate(d, SID, VER, {'size': tuple(float(q) for q in S), 'materials': 1, 'ctol': .06, 'tol': .03})
