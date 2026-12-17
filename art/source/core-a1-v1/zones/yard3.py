# 12/18 T2 練武場：平滑的柱子、橫桿換成粗圓木＋麻繩（跟涼棚同一套做法）；X2 大路右邊補兩塊稻田。village_zones.py 的 yard3 旗標，從 l47 接著做
import random as _r5, numpy as np
from mathutils import noise
R = _r5.Random(1231); M_LOG, M_END, M_ROPE = [bpy.data.materials[k] for k in ('TS_Log', 'TS_EndGrain', 'TS_Rope')]
_t = open(A1 + 'ts01/ts01_shed.py', encoding='utf-8').read(); exec(compile(_t[_t.index('def frame('):_t.index('def cross_lash(')], 'ts01_defs', 'exec'))
def wb(o): b = [o.matrix_world @ Vector(c) for c in o.bound_box]; return [f(v[i] for v in b) for i in range(3) for f in (min, max)]
def hide(o): o.hide_render = True; o.hide_viewport = True
def inst(src, M, nm): o = bpy.data.objects.new(nm, src.data); sc.collection.objects.link(o); o.matrix_world = M; return o
old = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]
PO = [(o, wb(o)) for o in old if o.name.startswith('V_YardPost') and not o.name.startswith('V_YardPostTip')]; RA = [o for o in old if o.name.startswith('V_YardRail')]; TP = [(o, wb(o)) for o in old if o.name.startswith('V_TrainPost') and not o.name.startswith('V_TrainPostTop')]
CY = sum((Vector(((b[0] + b[1]) / 2, (b[2] + b[3]) / 2)) for _, b in PO), Vector((0, 0))) / len(PO)
# 圍欄柱：8 種樣子輪流用，高低粗細不一
PR = []
for k in range(8): r = R.uniform(.088, .118); PR.append((log('ZONE_Y3_P%d' % k, (0, 0, 0), (R.uniform(-.015, .015), R.uniform(-.015, .015), 1), r * 1.06, r * .95, bend=.008, seg=24, knots=2.2), r))
zr_ = {}      # 每根柱子旁邊的橫桿高度
RL = []
for o in RA:
    vs = [o.matrix_world @ v.co for v in o.data.vertices]; p_, q_ = max(((u, w) for u in vs for w in vs), key=lambda t: (t[0] - t[1]).length); d_ = (q_ - p_).normalized(); e0 = [v for v in vs if (v - p_).dot(d_) < .2]; e1 = [v for v in vs if (q_ - v).dot(d_) < .2]; RL.append((sum(e0, Vector()) / len(e0), sum(e1, Vector()) / len(e1)))
print('Y3 rail len', sorted(round((b - a).length, 2) for a, b in RL)[::12], flush=True)
for n, (o, b) in enumerate(PO):
    x, y, z0, z1 = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, b[4] - .05, b[5] + R.uniform(-.10, .10); p, r = PR[R.randrange(8)]; k = R.uniform(.95, 1.12) * (1.18 if n % 4 == 0 else 1)
    inst(p, Matrix.Translation((x, y, z0)) @ Matrix.Rotation(R.gauss(0, .025), 4, 'X') @ Matrix.Rotation(R.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((k, k, z1 - z0, 1)), 'ZONE_Y3_Post'); zr_[n] = (x, y, r * k)
for p, _ in PR: hide(p)
RP = [log('ZONE_Y3_R%d' % k, (0, 0, 0), (0, 0, 1.28), .047, .037, bend=R.uniform(.004, .014), seg=16, knots=1.5) for k in range(10)]; WR = [wrap((0, 0, 0), (0, 0, 1), .112, t, .010) for t in (3, 4, 5)]; nw = 0
for a, b in RL:
    if R.random() < .5: a, b = b, a
    a = a + Vector((0, 0, R.uniform(-.025, .025))); d = (b - a).normalized(); a = a - d * .05; b = b + d * .05; L_ = (b - a).length
    inst(R.choice(RP), Matrix.Translation(a) @ frame(a, b) @ Matrix.Rotation(R.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((1, 1, L_ / 1.28, 1)), 'ZONE_Y3_Rail')
    q = min(zr_.values(), key=lambda t: math.hypot(t[0] - a.x, t[1] - a.y))
    if math.hypot(q[0] - a.x, q[1] - a.y) < .4 and R.random() < .8: s = (q[2] + .012) / .112; inst(R.choice(WR), Matrix.Translation((q[0], q[1], a.z)) @ Matrix.Rotation(R.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(R.gauss(0, .10), 4, 'X') @ Matrix.Diagonal((s, s, 1, 1)), 'ZONE_Y3_Wrap'); nw += 1
for p in RP + WR: hide(p)
# 場中木樁：粗的舊圓木，兩道麻繩；靠外側那根做最大
CAMP = Vector((67.5, 11.5)); big = sorted(range(len(TP)), key=lambda i: ((Vector((TP[i][1][0], TP[i][1][2])) - CAMP).length))[0]
for i, (o, b) in enumerate(TP):
    x, y, z0 = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, b[4] - .05; r, h = (.27, 2.15) if i == big else (R.uniform(.15, .185), R.uniform(1.55, 1.95)); log('ZONE_Y3_Train', (x, y, z0), (x + R.uniform(-.03, .03), y + R.uniform(-.03, .03), z0 + h), r * 1.07, r * .95, bend=.005, seg=44, knots=2.5)
    for t, n in ((.90, 3), (.56, 5 if i == big else 4)): wrap((x, y, z0 + h * t), (0, 0, 1), r * 1.04, n, .016 if i == big else .013)
n = 0
for o in old:
    if o.name.startswith(('V_YardPost', 'V_YardRail', 'V_YardRope', 'V_TrainPost', 'V_TrainRope')): hide(o); n += 1
print('Y3 posts', len(PO), 'rails', len(RL), 'wraps', nw, 'train', len(TP), 'hidden', n, flush=True)
# ---- X2 大路右邊的稻田：複製最西南那塊（泥、稻、四邊田埂）
SRC = Vector((22, -153)); so = [o for o in old if o.name.startswith(('V_Paddy', 'V_RiceRidge')) and abs((wb(o)[0] + wb(o)[1]) / 2 - 22) < 7.2 and abs((wb(o)[2] + wb(o)[3]) / 2 + 153) < 7.6]; zs0 = ground_z(22, -153); print('Y3 paddy src', [o.name for o in so], round(zs0, 2), flush=True)
for cx, cy in ((7.1, -153), (7.1, -167.6)):
    zz = sorted(ground_z(cx + u, cy + v) for u in (-6.5, -3, 0, 3, 6.5) for v in (-7, -3.5, 0, 3.5, 7)); print('Y3 paddy', cx, cy, 'z', [round(zz[i], 2) for i in (0, 12, 24)], flush=True); hid = {}
    for o in old:
        if o.name.startswith(('Ground', 'Terrain', 'V_')) or o in so or o.hide_render: continue
        b = wb(o)
        if cx - 6.9 < (b[0] + b[1]) / 2 < cx + 6.9 and cy - 7.3 < (b[2] + b[3]) / 2 < cy + 7.3 and b[4] < 4 and max(b[1] - b[0], b[3] - b[2]) < 12: hide(o); k = re.sub(r'[\d._]+$', '', o.name)[:26]; hid[k] = hid.get(k, 0) + 1
    print('Y3 paddy hid', hid, flush=True); clear_rect(cx, cy, 7.0, 7.4, keep=('Ground', 'Terrain', 'V_', 'ZN', 'STORY_', 'H', 'ZONE_', 'FOREST', 'PV', 'GREEN', 'QP', 'WS', 'LT', 'SH', 'UG'))
    if zz[24] - zz[0] > .4:      # 坡地：高的削、低的填，路那邊不動
        zt_ = zz[12]; rd = {}
        for gn_ in ('Ground', 'V_Ground2', 'V_GroundCover', 'V_Ground2_E', 'V_GroundCover_E'):
            go_ = bpy.data.objects.get(gn_)
            if not go_: continue
            M_ = go_.matrix_world; Mi_ = M_.inverted(); nn = 0
            for v_ in go_.data.vertices:
                w_ = M_ @ v_.co; ex_, ey_ = abs(w_.x - cx), abs(w_.y - cy)
                if ex_ > 9.6 or ey_ > 10.2 or w_.y > cy + 7.6: continue
                t_ = min(1, max(0, max(ex_ - 7.2, ey_ - 7.7)) / 2.3)
                if w_.x < cx: t_ = max(t_, min(1, max(0, (cx - 6.9 - w_.x) / 1.2)))
                w_.z = (zt_ - .08) * (1 - t_) + w_.z * t_; v_.co = Mi_ @ w_; nn += 1
            go_.data.update(); print('Y3 flatten', gn_, nn, flush=True)
        _GBVH.clear()
        for o in old:
            if o.name.startswith('ZONE_MULB_08'): hide(o)
    for o in so: c = o.copy(); sc.collection.objects.link(c); c.name = 'ZONE_Y3_' + o.name; c.matrix_world = Matrix.Translation((cx - 22, cy + 153, zz[12] - zs0)) @ o.matrix_world
for nm in ('V_Ground2', 'V_GroundCover', 'V_Ground2_E', 'V_GroundCover_E'):      # 圍欄外 2.5 公尺內的高草拿掉一半
    g = bpy.data.objects.get(nm)
    if not g: continue
    bm = bmesh.new(); bm.from_mesh(g.data); M_ = g.matrix_world; kl = []
    for v in bm.verts:
        if v.link_faces: continue
        w = M_ @ v.co; e_ = ((w.x - CY.x) / 12.7) ** 2 + ((w.y - CY.y) / 13.0) ** 2
        if 0.95 < e_ < 1.75 and R.random() < (.85 if e_ < 1.3 else .55): kl.append(v)
    bmesh.ops.delete(bm, geom=kl, context='VERTS'); bm.to_mesh(g.data); bm.free(); print('Y3 thin', nm, len(kl), flush=True)
# 旗桿上的麻繩：整圈移回旗桿（原本跟旗桿分開放，飄在旁邊）
rw, fp = bpy.data.objects['TS_RopeWrap'], bpy.data.objects['TF_Pole']; bm = bmesh.new(); bm.from_mesh(rw.data); bm.verts.ensure_lookup_table(); seen = set(); Mr = rw.matrix_world; Mi = Mr.inverted(); pv = [fp.matrix_world @ v.co for v in fp.data.vertices]; sh = [wb(o) for o in old if o.name.startswith('TS_') and 'Rope' not in o.name]; X0, X1, Y0, Y1 = min(b[0] for b in sh) - .4, max(b[1] for b in sh) + .4, min(b[2] for b in sh) - .4, max(b[3] for b in sh) + .4; mv_ = 0
am = bpy.data.objects['TF_Arm']; av = [am.matrix_world @ v.co for v in am.data.vertices]; far = max(av, key=lambda v: math.hypot(v.x - 43.53, v.y - 6.0)); AR = math.atan2(far.y - 6.0, far.x - 43.53); print('Y3 arm', round(math.degrees(AR), 1), flush=True)
for v0 in bm.verts:
    if v0.index in seen: continue
    st, isl = [v0], []; seen.add(v0.index)
    while st:
        v = st.pop(); isl.append(v)
        for e in v.link_edges:
            w = e.other_vert(v)
            if w.index not in seen: seen.add(w.index); st.append(w)
    W = [Mr @ v.co for v in isl]; c = sum(W, Vector()) / len(W)
    if X0 < c.x < X1 and Y0 < c.y < Y1: continue
    for v, w in zip(isl, W): v.co = Mi @ (Matrix.Translation((43.53, 6.0, 0)) @ Matrix.Rotation(AR, 4, 'Z') @ Matrix.Translation((-58.5, -9.5, 0)) @ w)
    mv_ += 1
bm.to_mesh(rw.data); bm.free(); print('Y3 rope moved', mv_, flush=True)
SHOTS['D_T2'] = ((66.6, 10.4, 3.2), (46, 1.2, 1.7), 23); print('Y3 DONE', flush=True)
