# A2 村外官道石件（工作包 2026-12-21 B，joshsu54）：GD03 斷碑（a 下截、b 上截）、GD07a 石拴馬樁。
#   v002：照放大重畫的參考圖（art/references/GD03/hi、GD07/hi）描輪廓雕刻，青苔、地衣長在圖上同樣的位置，顏色用同一批圖投影；形體在 stone_photo.py、投影在 photo_proj.py、雕刻工具在 kit/clay_sdf.py。
#   原點：外框底部中心、z = 0；正面 −Y。
#   blender -b -P art/source/a2-road-b/gd_stone.py -- item=03a look=<資料夾> tag=r1 [clay] [samples=32] [shots=a,b]
#   blender -b -P art/source/a2-road-b/gd_stone.py -- item=03a build
import bpy, os, sys, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'kit')]
import qy_common as Q
import clay_sdf as C
import stone_photo as S2
import photo_proj as PP
from qy_common import K, arg, AV
IT = {'03a': ('GD03a_SteleLower', '斷碑下截', 2048, 10000), '03b': ('GD03b_SteleUpper', '斷碑上截', 1024, 6000), '07a': ('GD07a_HitchStone', '石拴馬樁', 2048, 9000)}
i = arg('item', '03a'); SID, ZH, TEX, TRIS = IT[i]; VER = arg('ver', 'v002'); Q.clear(); hh = float(arg('h', 0))
hi, o = getattr(S2, {'03a': 'make_low', '03b': 'make_up', '07a': 'make_post'}[i])(*([hh] if hh else []))
co = np.empty(len(hi.data.vertices) * 3, np.float32); hi.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); lo_, hi_ = co.min(0), co.max(0); off = np.array([(lo_[0] + hi_[0]) / 2, (lo_[1] + hi_[1]) / 2, lo_[2]], np.float32); S = hi_ - lo_; co -= off; hi.data.vertices.foreach_set('co', co.ravel()); hi.data.update(); nt = hi.data.materials[0].node_tree
for n in list(nt.nodes):                                                                 # 整件挪到原點以後，貼圖投影的座標要補回去
    if n.type == 'VECT_MATH' and n.operation == 'DOT_PRODUCT' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type == 'NEW_GEOMETRY': PP.shift(nt, n, off)
print('GD SIZE', SID, [round(float(q), 3) for q in S], 'OFF', off.round(3), flush=True)
look = arg('look')
if look:
    os.makedirs(look, exist_ok=True); tag = arg('tag', 'r1'); bpy.context.view_layer.update()
    if 'clay' in AV: Q.clay()
    Q.stage(wall=False, samples=int(arg('samples', 32)), sun=tuple(map(float, arg('sun', '46,10,-32').split(',')))); m = float(S[2]) / 2; B = float(max(S)); D = B * 9; only = arg('shots'); w = 36 * D / (B * 1.06); e = B
    SH = [('tvfront', (0, -D, m), (0, 0, m), w, (1100, 1100)), ('tvside', (D, 0, m), (0, 0, m), w, (1100, 1100)), ('tvback', (0, D, m), (0, 0, m), w, (1100, 1100)), ('tvleft', (-D, 0, m), (0, 0, m), w, (1100, 1100)), ('tvtop', (0, -.02, D), (0, 0, 0), w, (1100, 1100)),
          ('ref34', (-e * 1.0, -e * 1.75, e * .95), (0, 0, m * .95), 46, (1100, 900)), ('back34', (e * 1.0, e * 1.75, e * .95), (0, 0, m * .95), 46, (1100, 900)), ('near', (e * .45, -e * .95, m + e * .42), (e * .06, 0, m * 1.25), 46, (1100, 900)), ('band', (.30, -.80, 1.22), (.0, 0, 1.08), 66, (1100, 900)), ('foot', (-.55, -.95, .55), (-.12, -.1, .27), 50, (1100, 900))]
    for n, a, b, l, rs in SH:
        if (n in only.split(',')) if only else n in ('tvfront', 'tvside', 'tvback', 'ref34'): Q.shoot(os.path.join(look, f'{SID}_{n}_{tag}.png'), a, b, l, rs)

# ---------- 高模 → 低模、烘焙、輸出 ----------
NOTE = {'03a': '斷成兩截的花崗石碑，這是還立著的下截：連著方形碑座，斜斷口露出新鮮的淺色晶體；碑面幾行刻痕磨到認不出來（沒有字），斷口往下流的雨水黑痕，青苔從斷口、碑座往下長，幾簇灰綠地衣。',
        '03b': '斷碑的上截：半圓碑額淺刻一圈雲紋，臉朝上倒在地上，斷口那頭陷進土裡一點；沿著圓弧長一圈厚青苔。跟下截（GD03a）擺在一起。',
        '07a': '圓頂石拴馬樁：頂上一圈淺雕蓮花捲草，中間穿繩的孔被繩子磨成喇叭口，下半是削掉四角的方柱，斜斜的鑿痕、崩角，腳邊有紅土和一點青苔。'}
if 'build' in AV:
    bpy.context.view_layer.update(); hi.name = 'hi_src'
    lo = C.low(hi, o.get('tris', TRIS), SID + '_low'); TX = int(arg('tex', TEX)); GN = 'Stone'
    Q.bake_atlas = lambda objs, base, size, **k: C.bake_hi(hi, objs[0], base, size, ext=o.get('ext', .010)); Q.tri_ngons = lambda objs: None; Q.apply_mods = lambda objs: None; Q.flatten = lambda objs, n: objs[0]
    f_ = lambda a: tuple(map(float, a)); cols = [(f_(np.array(a) - off), f_(np.array(b) - off)) for a, b in o['col']]; cols = [((a[0], a[1], max(0., a[2])), (b[0], b[1], min(b[2], float(S[2])))) for a, b in cols]
    info = dict(name_zh='村外官道 ' + ZH + ' ' + SID.split('_')[0], work_pack='docs/execution/2026-12-21/B-102h-josh.md', placement=('⑧ 雷擊老樹下' if i[1] == '3' else '⑨ 客棧門口') + '（擺放由核心組做）', note=NOTE[i], reference='art/references/' + SID[:4] + '/（Codex image_gen 出的三視圖和放大圖 hi/；選用與理由見 prompt.txt）',
                method='體素雕刻高模（art/source/a2-road-b/gd_stone.py＋stone_photo.py＋kit/clay_sdf.py），輪廓、青苔、地衣、斷口照放大參考圖描；顏色用同一批自己出的圖投影（photo_proj.py），烘到低模', double_sided='不需要雙面', origin_note='原點＝外框底部中心、z = 0 在最低點；正面朝 Blender −Y（Unity −Z）')
    d, L, cl = Q.run_build(SID, VER, [(GN, [lo])], TX, info, cols, [(n, tuple(float(q) for q in np.array(p) - off)) for n, p in o.get('sock', [])], ratios=((1, .36 if i == '03b' else .5), (2, .2)))                                          # 03b 小、接縫比例高，鎖住接縫後減不夠，多給一點
    bpy.data.objects.remove(hi); Q.validate(d, SID, VER, {'size': tuple(float(q) for q in S), 'materials': 1, 'ctol': .06, 'tol': .03})
