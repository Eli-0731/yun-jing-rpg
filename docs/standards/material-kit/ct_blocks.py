# 承天疊石工具 v1（2027-01-02，核心組）——我們做斷橋、舊驛站、古祠、山門小路用的做法，搬進 Blender
#   想法只有一個：石造的東西不是「一面牆貼一張石頭圖」，是一塊一塊石頭疊起來的。
#   每塊石頭自己有：長寬高、磨圓的邊、崩掉的角、歪一點點、凸出來一點點、自己的深淺。
#   用法（跟 ct_mats.py 放在同一個資料夾）：
#     from ct_mats import *; from ct_blocks import *
#     S = Stones(seed=3, res=.03)              # res＝石頭表面一格幾公尺；LOD0 用 .03，LOD1 用 .09，LOD2 用 .25（同一個 seed 會得到同樣的石頭）
#     wall(S, 4.0, 1.4); o = S.done('MyWall', masonry_mat('Granite'))
#   單位公尺、Z 朝上、正面朝 −Y。想學哪一種就看那個函式，不長。
import bpy, math
import numpy as np
from ct_mats import *
from ct_mats import _sep_z

GREY_GRANITE = ((.15, .145, .135), (.40, .39, .36))      # 山城的灰白花崗石


# ---------- 雜訊（numpy，比一點一點算快很多）----------
def _hash(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 1274126177) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65535.


def vnoise(P, s=0):
    """3D 雜訊 0..1；P 是 (N,3)"""
    Q = np.floor(P).astype(np.int64)
    f = P - Q
    f = f * f * (3 - 2 * f)
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
                r = r + w * _hash(Q[:, 0] + a, Q[:, 1] + b, Q[:, 2] + c, s)
    return r


def _ticks(l, res, b):
    """一條邊上的格點：兩端多放兩格，邊才磨得圓"""
    n = int(np.clip(round(l / res), 1, 90))
    b = min(b, l * .3)
    mid = np.linspace(b, l - b, n + 1)
    return np.r_[0, b * .4, mid, l - b * .4, l] - l / 2 if res < .2 else np.r_[0, l] - l / 2


class Stones:
    """把一塊一塊石頭收集起來，最後 done() 變成一個物件"""

    def __init__(s, seed=1, res=.03, bev=.016, chip=.35, rough=1.0):
        s.seed, s.res, s.bev, s.chip, s.rough = seed, res, bev, chip, rough
        s.rg = np.random.default_rng(seed)            # 排石頭用的亂數（跟 res 無關，LOD 才會一樣）
        s.V, s.F, s.T, s.J, s.H, s.n, s.k = [], [], [], [], [], 0, 0

    def block(s, L, place, tone=None, chip=None, bev=None):
        """L＝長寬高；place(P)：把「以石頭中心為原點」的點 (N,3) 放到世界裡，可以轉、可以彎、可以磨凹"""
        s.k += 1
        rg = np.random.default_rng((s.seed, s.k))
        L = np.maximum(np.array(L, float), .03)
        b0 = (s.bev if bev is None else bev) * rg.uniform(.75, 1.35)
        chip = s.chip if chip is None else chip
        t = [_ticks(l, s.res, b0 * 2.2) for l in L]
        # 1. 六個面的格點，接縫的點合在一起
        P, F, o = [], [], 0
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            A, B = np.meshgrid(t[u], t[v], indexing='ij')
            nu, nv = A.shape
            for sd in (-1, 1):
                q = np.zeros((nu * nv, 3))
                q[:, u], q[:, v], q[:, ax] = A.ravel(), B.ravel(), sd * L[ax] / 2
                i = np.arange((nu - 1) * nv).reshape(nu - 1, nv)[:, :-1].ravel()
                f = np.stack([i, i + nv, i + nv + 1, i + 1], 1)
                P.append(q)
                F.append((f if sd > 0 else f[:, ::-1]) + o)
                o += len(q)
        P, F = np.concatenate(P), np.concatenate(F)
        key = np.round(P * 1e5).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        P, F = P[first], inv.reshape(-1)[F]
        h = L / 2
        sh = rg.uniform(0, 99, 3)
        edge = np.sort(h - np.abs(P), 1)[:, 1]                                        # 離最近的稜線多遠
        if s.res < .2:
            # 2. 磨圓的邊：圓的程度忽大忽小（均勻倒角一眼就假）
            r = b0 * (.45 + 2.6 * np.clip(vnoise((P + sh) * 7, 1) - .35, 0, 1) ** 1.3 * 1.8)
            r = np.minimum(r, .42 * L.min())[:, None]
            c = np.clip(P, -(h - r), h - r)
            d = P - c
            n = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
            P = c + n * r
            # 3. 崩掉的角：用一個平面切掉，斷面是平的
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        if rg.random() > chip * .55:
                            continue
                        sg = np.array((sx, sy, sz))
                        m = sg * rg.uniform(.35, 1.2, 3)
                        m /= np.linalg.norm(m)
                        dep = rg.uniform(.02, .07) * min(1, L.min() / .18)
                        e = (P - sg * h) @ m + dep + .008 * (vnoise((P + sh) * 30, 5) - .5)
                        P = P - m * np.maximum(e, 0)[:, None]
            # 4. 稜線上的小缺口
            for _ in range(rg.poisson(L.sum() * 2.2 * chip)):
                ax = rg.integers(3)
                e = np.where(rg.random(3) < .5, -1., 1.) * h
                e[ax] = rg.uniform(-.8, .8) * h[ax]
                R = rg.uniform(.025, .075)
                w = np.clip(1 - np.linalg.norm((P - e) * (1, 1, 1.15), axis=1) / R, 0, 1)
                P = P - np.sign(e) * np.where(np.arange(3) == ax, 0, 1) * (w ** .8 * R * .30)[:, None]
            # 5. 鑿面：大一點的起伏＋細的鑿痕
            amp = s.rough * min(1, L.min() / .12)
            P = P + n * (.0075 * amp * (vnoise((P + sh) * 6.5, 2) - .5) + .0042 * amp * (vnoise((P + sh) * 21, 3) - .5) + .0016 * (vnoise((P + sh) * 64, 4) - .5))[:, None]
        W = np.asarray(place(P))
        if np.einsum('ij,ij->i', np.cross(W[F[:, 1]] - W[F[:, 0]], W[F[:, 3]] - W[F[:, 0]]), W[F[:, 0]] - W.mean(0)).sum() < 0:
            F = F[:, ::-1]                                                            # place 裡有鏡射就把面翻回來
        s.V.append(W)
        s.F.append(F + s.n)
        s.n += len(W)
        s.T.append(np.full(len(W), rg.uniform(.66, 1.30) if tone is None else tone))
        s.H.append(np.full(len(W), rg.normal(0, 1)))
        s.J.append(np.exp(-np.maximum(edge, 0) / .022))

    def done(s, name, mat):
        V, F = np.concatenate(s.V), np.concatenate(s.F)
        me = bpy.data.meshes.new(name)
        me.from_pydata(V.tolist(), [], F.tolist())
        me.polygons.foreach_set('use_smooth', [True] * len(F))
        for n, a in (('tv', s.T), ('hue', s.H), ('jt', s.J)):                         # tv＝這塊的深淺、hue＝偏暖偏冷、jt＝離縫多近
            at = me.attributes.new(n, 'FLOAT', 'POINT')
            at.data.foreach_set('value', np.concatenate(a).astype(np.float32))
        me.validate()
        me.update()
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        print(f'{name}：{s.k} 塊石頭，{len(F) * 2} 三角面')
        return o


def at(c, rot=(0, 0, 0)):
    """最簡單的 place：放在 c，轉 rot（度）"""
    M = np.array(Euler([math.radians(a) for a in rot]).to_matrix())
    c = np.array(c, float)
    return lambda P: P @ M.T + c


def _cuts(rg, a, b, lo, hi, avoid=(), minl=.2):
    """把 a..b 切成一塊一塊；接縫避開上一層的接縫（差 10 公分以上），最後一塊不會太短"""
    c = [a]
    while b - c[-1] > hi:
        for _ in range(14):
            x = c[-1] + rg.uniform(lo, hi)
            if all(abs(x - q) > .10 for q in avoid):
                break
        if b - x < minl:
            break
        c.append(x)
    if b - c[-1] > hi * 1.15 and b - c[-1] > 2 * minl:
        c.append((c[-1] + b) / 2 + rg.uniform(-.06, .06))
    return c + [b]


def wall(S, L, H, D=.34, course=(.20, .40), stone_len=(.32, .95), batter=.05, gap=.010, cap=.16, tall=.14, org=(0, 0, 0), place=None, hole=None, round_arc=None):
    """砌石牆：長 L、高 H，正面在 y=0，往上微微內傾 batter。
    course＝每一層高度的範圍；stone_len＝石頭長度的範圍；tall＝一塊跨兩層的比例；cap＝壓頂石高度（0＝沒有）；
    hole(x,z)→True 的地方不放石頭（方的門洞、窗洞）；round_arc=(cx, cz, R)：牆裡有一圈石拱，石頭沿著它切齊（cx、cz 從這面牆的左下角算）；
    place 可以把整面牆彎掉或轉走"""
    rg = S.rg
    org = np.array(org, float)
    out = place or (lambda P: P)
    hs, z = [], 0
    top = H - cap
    while top - z > .02:
        h = rg.uniform(*course)
        if top - z - h < course[0] * .75:
            h = top - z
            if h > course[1] * 1.25:
                h /= 2
        hs.append((z, h))
        z += h
    joints, taken = [], []
    for i, (z, h) in enumerate(hs):
        free, x = [], 0.
        for a, b in sorted(taken) + [(L, L)]:
            if a - x > .03:
                free.append((x, a))
            x = max(x, b)
        nj, nt = [], []
        for a, b in free:
            cs = _cuts(rg, a, b, *stone_len, avoid=joints)
            nj += cs
            for x0, x1 in zip(cs[:-1], cs[1:]):
                hh = h
                if i + 1 < len(hs) and rg.random() < tall and .25 < x1 - x0 < .8:
                    hh = h + hs[i + 1][1]
                    nt.append((x0, x1))
                if hole and hole((x0 + x1) / 2, z + hh / 2):
                    continue
                if round_arc:                                                         # 大半都在拱圈裡面的石頭不要
                    ax, az, aR = round_arc
                    gx, gz = np.meshgrid(np.linspace(x0, x1, 9), np.linspace(z, z + hh, 7))
                    if (np.hypot(gx - ax, gz - az) < aR).mean() > .86:
                        continue
                d = D * rg.uniform(.85, 1.1)
                size = (x1 - x0 - gap * rg.uniform(.7, 1.9), d, hh - gap * rg.uniform(.7, 1.9))
                push = rg.normal(0, .010)                                             # 有的凸一點、有的縮一點
                c = np.array(((x0 + x1) / 2, d / 2 + push + batter * (z + hh / 2), z + hh / 2))
                tilt = at(c, (math.degrees(-math.atan(batter)) + rg.normal(0, .7), rg.normal(0, .45), rg.normal(0, .7)))


                def f(P, t=tilt):
                    Q = t(P)
                    if round_arc:                                                     # 伸進拱圈的部分推到圈外：石頭就像沿著拱鑿過
                        q = Q[:, (0, 2)] - (ax, az)
                        r = np.maximum(np.linalg.norm(q, axis=1), 1e-6)
                        k = np.maximum(r, aR + gap) / r
                        Q[:, (0, 2)] = q * k[:, None] + (ax, az)
                    return out(Q + org)
                S.block(size, f)
        joints, taken = nj, nt
    if cap:
        x = -.03
        while x < L - .05:
            l = min(rg.uniform(.6, 1.3), L + .03 - x)
            if L + .03 - x - l < .3:
                l = L + .03 - x
            t = at((x + l / 2, D / 2 + batter * H - .03 + rg.normal(0, .006), H - cap / 2 + rg.normal(0, .004)), (rg.normal(0, .5), rg.normal(0, .4), rg.normal(0, .5)))
            S.block((l - gap, D + .09, cap), lambda P, t=t: out(t(P) + org), chip=.5 * S.chip / .35, bev=.022 * S.bev / .016)
            x += l


def steps(S, W, n, rise=.16, tread=.34, wear=.016, org=(0, 0, 0), place=None, slabs=(.55, 1.35)):
    """石階：每一級 2–4 塊石板，前緣伸出 2.5 公分，中間被踩凹 wear。第一級前緣在 y=0，往 +Y 走上去"""
    rg = S.rg
    org = np.array(org, float)
    out = place or (lambda P: P)
    prev = []
    for i in range(n):
        cs = _cuts(rg, 0, W, *slabs, avoid=prev, minl=.35)
        prev = cs
        for x0, x1 in zip(cs[:-1], cs[1:]):
            d = tread + .11
            t = at(((x0 + x1) / 2, i * tread - .025 + d / 2 + rg.normal(0, .006), (i + .5) * rise + rg.normal(0, .003)), (rg.normal(0, .5), rg.normal(0, .35), rg.normal(0, .35)))

            def f(P, t=t, i=i):
                Q = t(P)
                up = np.clip((Q[:, 2] - i * rise) / rise, 0, 1) ** 2
                front = np.clip(1.25 - (Q[:, 1] - i * tread) / tread, 0, 1)
                Q[:, 2] -= wear * np.exp(-((Q[:, 0] - W * .5) / (W * .24)) ** 2) * up * front      # 人都走中間：中間磨凹
                return out(Q + org)
            S.block((x1 - x0 - .008, d, rise - .003), f, chip=.55 * S.chip / .35, bev=.014 * S.bev / .016)


def paving(S, W, Ln, rows=(.34, .72), slabs=(.4, 1.1), th=.12, org=(0, 0, 0), place=None, lost=0.):
    """石板路：寬 W、長 Ln（往 +Y），頂面在 z=0。每排寬窄不同，高低差幾公釐；lost＝缺掉幾成"""
    rg = S.rg
    org = np.array(org, float)
    out = place or (lambda P: P)
    y, prev = 0, []
    while y < Ln - .02:
        r = rg.uniform(*rows)
        if Ln - y - r < .22:
            r = Ln - y
        cs = _cuts(rg, 0, W, *slabs, avoid=prev, minl=.28)
        prev = cs
        for x0, x1 in zip(cs[:-1], cs[1:]):
            if rg.random() < lost:
                continue
            t = at(((x0 + x1) / 2, y + r / 2, -th / 2 + rg.normal(0, .005)), (rg.normal(0, .55), rg.normal(0, .45), rg.normal(0, .8)))
            S.block((x1 - x0 - rg.uniform(.010, .022), r - rg.uniform(.010, .022), th), lambda P, t=t: out(t(P) + org), chip=.5 * S.chip / .35, bev=.016 * S.bev / .016)
        y += r


def arch(S, span, D, th=.45, spring=0., rise=None, n=None, org=(0, 0, 0), place=None):
    """石拱：內寬 span、深 D、拱石厚 th，起拱高度 spring。拱石一塊一塊圍成一圈，兩圈之間錯縫"""
    rg = S.rg
    org = np.array(org, float)
    out = place or (lambda P: P)
    R = span / 2
    rise = rise or R
    n = n or max(7, int(round(math.pi * (R + th / 2) / .42)) | 1)                     # 單數，才有拱心石
    rows = max(2, int(round(D / .6)))
    for j in range(rows):
        y0, y1 = D * j / rows, D * (j + 1) / rows
        sh = (.14 if j % 2 else -.14) * (0 if j in (0, rows - 1) else 1)
        for i in range(n):
            a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
            key = 1.10 if i == n // 2 and j in (0, rows - 1) else 1.
            e = rg.normal(0, .008)

            def f(P, a0=a0, a1=a1, y0=y0, y1=y1, key=key, e=e):
                l = (a1 - a0) * (R + th / 2)
                an = (a0 + a1) / 2 - P[:, 0] / l * (a1 - a0)
                r = R + th / 2 + P[:, 2] * key + (th * (key - 1)) / 2 + e
                return out(np.stack([R - np.cos(an) * r, (y0 + y1) / 2 + P[:, 1] + (-.03 if key > 1 and y0 == 0 else 0) + e, spring + np.sin(an) * r * (rise / R)], 1) + org)
            S.block(((a1 - a0) * (R + th / 2) - .010, y1 - y0 - .010 + sh * 0, th), f, chip=.3 * S.chip / .35)


def soil(name, c, size, mat=None):
    """石頭後面和縫裡的土：一個暗色的方塊，縫才不會看穿"""
    if mat is None:
        mat = bpy.data.materials.get('CT_Soil') or bpy.data.materials.new('CT_Soil')
        N, L, B = nodes(mat)
        if not B.inputs['Base Color'].links:
            L.new(ramp(N, L, nz(N, L, 30, 8, .7), [(.3, (.014, .011, .007)), (.7, (.060, .047, .030))]), B.inputs['Base Color'])
            B.inputs['Roughness'].default_value = 1
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    o = bpy.context.object
    o.name, o.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    return o


# ---------- 石材：ct_mats 的 stone() 再加上「每塊不一樣」和「髒長在該長的地方」----------
def _attr(N, n):
    a = N.new('ShaderNodeAttribute')
    a.attribute_name = n
    return a.outputs['Fac']


def masonry_mat(name, cols=GREY_GRANITE, tone=1., dirt=1., moss=1., damp=None, speck=.09, grain=110, streak=.5):
    """tone 每塊深淺差多少；dirt 縫邊的黑泥；moss 苔（縫裡、朝上又背光的地方）；damp＝牆腳往上幾公尺是潮的（None＝沒有）"""
    m = stone(name, cols, speck, 0, streak, grain)
    N, L, B = nodes(m)
    src = B.inputs['Base Color'].links[0].from_socket
    nrm = B.inputs['Normal'].links[0].from_socket
    pos = N.new('ShaderNodeNewGeometry').outputs['Position']
    jt = _attr(N, 'jt')
    # 每塊石頭自己的深淺和冷暖
    t = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', _attr(N, 'tv'), 1), tone), 1)
    hu = mth(N, L, 'MULTIPLY', _attr(N, 'hue'), .028 * tone)
    cb = N.new('ShaderNodeCombineXYZ')
    L.new(mth(N, L, 'MULTIPLY', t, mth(N, L, 'ADD', hu, 1)), cb.inputs[0])
    L.new(t, cb.inputs[1])
    L.new(mth(N, L, 'MULTIPLY', t, mth(N, L, 'SUBTRACT', 1, hu)), cb.inputs[2])
    c = mix(N, L, 1, src, cb.outputs[0], 'MULTIPLY')
    # 縫邊的黑泥：離縫越近越黑，邊界用雜訊咬碎
    d = mth(N, L, 'MULTIPLY', mth(N, L, 'MULTIPLY', jt, mth(N, L, 'ADD', nz(N, L, 9, 7, .7, None, pos), .35)), .95 * dirt, True)
    c = mix(N, L, d, c, (.030, .026, .019))
    if damp:
        z = _sep_z(N, L, pos)
        w = mask(N, L, mth(N, L, 'ADD', z, mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', nz(N, L, 3.2, 8, .7, None, pos), .5), damp * 1.6)), damp, damp * .25)
        c = mix(N, L, mth(N, L, 'MULTIPLY', w, .75), c, (.40, .38, .33), 'MULTIPLY')
    if moss:
        up = mask(N, L, normal_z(N, L), .1, .9)
        near = mask(N, L, jt, .02, .6)
        pat = nz(N, L, 1.25, 10, .70, None, pos)                                       # 一大片一大片，不是每條縫都有
        v = mth(N, L, 'ADD', pat, mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', near, .085 * moss), mth(N, L, 'MULTIPLY', up, .055 * moss)))
        mk = mask(N, L, v, .625, .70)
        fz = nz(N, L, 85, 6, .65, None, pos)
        c = mix(N, L, mk, c, ramp(N, L, fz, [(.3, (.022, .029, .009)), (.72, (.105, .115, .032))]))
        nrm = bump(N, L, mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', mk, .6), mth(N, L, 'MULTIPLY', mth(N, L, 'MULTIPLY', fz, mk), 1.3)), .8, .011, nrm)
    L.new(c, B.inputs['Base Color'])
    L.new(nrm, B.inputs['Normal'])
    return m


# ---------- 進遊戲：細的石頭烘到粗的石頭上（同一個 seed，形狀對得上）----------
def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.object
    o.name = name
    return o


def bake_high_to_low(high, low, out, size=2048, cage=.009):
    """high＝res .016 的細模（可以好幾個物件）、low＝同一個 seed、res .07 的粗模。
    cage＝從粗模表面往外幾公尺開始找細模：比石縫還寬就會打到隔壁的石頭，縫邊會出現黑鋸齒。
    一張貼圖大約包 4–5 平方公尺；近看會糊就拆成兩張。輸出 <out>_Albedo／_Normal／_ORM／_MaskURP.png，並把 low 換成烘好的材質（遊戲看到的就是這個）"""
    sc = bpy.context.scene
    bpy.context.view_layer.objects.active = low
    bpy.ops.object.select_all(action='DESELECT')
    low.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.003)
    bpy.ops.object.mode_set(mode='OBJECT')
    m = bpy.data.materials.new(low.name + '_Mat')
    N, L, B = nodes(m)
    low.data.materials.clear()
    low.data.materials.append(m)
    sc.render.engine = 'CYCLES'
    bk = sc.render.bake
    bk.use_selected_to_active, bk.cage_extrusion, bk.margin = True, cage, 8
    for o in high:
        o.select_set(True)
    px = {}
    for suf, typ, smp in (('Albedo', 'DIFFUSE', 16), ('Normal', 'NORMAL', 16), ('Rough', 'ROUGHNESS', 8), ('AO', 'AO', 64)):
        im = bpy.data.images.new(f'{low.name}_{suf}', size, size)
        im.colorspace_settings.name = 'sRGB' if suf == 'Albedo' else 'Non-Color'
        t = N.new('ShaderNodeTexImage')
        t.image = im
        N.active = t
        sc.cycles.samples = smp
        bpy.ops.object.bake(type=typ, **({'pass_filter': {'COLOR'}} if typ == 'DIFFUSE' else {}))
        a = np.empty(size * size * 4, np.float32)
        im.pixels.foreach_get(a)
        px[suf] = a.reshape(-1, 4)
        if suf in ('Albedo', 'Normal'):
            im.filepath_raw, im.file_format = f'{out}_{suf}.png', 'PNG'
            im.save()
        if suf == 'Albedo':
            L.new(t.outputs[0], B.inputs['Base Color'])
        elif suf == 'Normal':
            nm = N.new('ShaderNodeNormalMap')
            L.new(t.outputs[0], nm.inputs['Color'])
            L.new(nm.outputs[0], B.inputs['Normal'])
        elif suf == 'Rough':
            L.new(t.outputs[0], B.inputs['Roughness'])
    o1, z = np.ones(size * size, np.float32), np.zeros(size * size, np.float32)
    ao, r = px['AO'][:, 0], px['Rough'][:, 0]
    for suf, ch in (('ORM', (ao, r, z, o1)), ('MaskURP', (z, ao, z, 1 - r))):            # ORM：R＝AO G＝粗糙 B＝金屬；MaskURP：R＝金屬 G＝AO A＝光滑
        im = bpy.data.images.new(f'{low.name}_{suf}', size, size, alpha=True)
        im.colorspace_settings.name = 'Non-Color'
        im.alpha_mode = 'CHANNEL_PACKED'
        im.pixels.foreach_set(np.stack(ch, 1).ravel())
        im.filepath_raw, im.file_format = f'{out}_{suf}.png', 'PNG'
        im.save()
    bk.use_selected_to_active = False
    return m


def lods(o, ratios=(.5, .15)):
    """烘好之後才減面，貼圖共用"""
    r = [o]
    for k, q in enumerate(ratios, 1):
        d = o.copy()
        d.data = o.data.copy()
        d.name = o.name.replace('LOD0', f'LOD{k}')
        bpy.context.scene.collection.objects.link(d)
        x = d.modifiers.new('dec', 'DECIMATE')
        x.ratio = q
        r.append(d)
    return r
