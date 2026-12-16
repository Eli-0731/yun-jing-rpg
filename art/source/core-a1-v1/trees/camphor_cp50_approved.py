# A1 老樟樹 ElderCamphor（cp8 加 PZ01 樹台）：由 D2 神木 v3（z1nnz 11/16 定版）改比例——樹幹矮、分枝低、主枝平伸、樹冠寬平、葉色黃綠
# 照 A1_concept_3_landmark。用法：blender -b --factory-startup -P camphor.py -- <tag> [quick] [save] [norender]
import sys, math, random
from mathutils import Vector

import os as _os0
_os0.environ.setdefault('GT_BARK', 'bark_willow_02')   # cp43：z1nnz 11/30「2 好了，1 也可以」→ 柳樹皮為主，日本樟樹皮 japanese_camphor_bark 備選
BASE = 'D:/chengtian/4-素材與快取/bark-sample/godtree_base.py'
src = open(BASE, encoding='utf-8').read()
lib = src.split('# ---------------- 樹幹')[0]
# cp47：管子截面方向改成「沿用上一圈」（平行傳遞）。原本股方向的 z 分量跨過 0.9 時參考軸從 Z 換成 X，
# 那一圈突然轉約 90°，接近垂直的細股上就扭出橫向裂縫、貼圖也錯開（cp42–46 的橫縫）。只改這支腳本讀進來的副本，D2 神木不受影響
_old_frame = """        ref = Vector((0, 0, 1)) if abs(a.z) < .9 else Vector((1, 0, 0))
        side = a.cross(ref).normalized()"""
_new_frame = """        if k == 0 or _ps is None:
            ref = Vector((0, 0, 1)) if abs(a.z) < .9 else Vector((1, 0, 0))
            side = a.cross(ref).normalized()
        else:
            side = (_ps - a * _ps.dot(a)).normalized()
        _ps = side"""
assert _old_frame in lib
lib = lib.replace(_old_frame, _new_frame).replace("    for k, (c, s) in enumerate(rings):\n        t = k / NV", "    _ps = None\n    for k, (c, s) in enumerate(rings):\n        t = k / NV")
assert '_ps = None' in lib
exec(compile(lib, BASE, 'exec'))
import os as _os
NSEED = int(_os.environ.get('GT_NSEED', '1'))  # z1nnz 11/16 定版：種子 1（他選的「右邊那張」）
noise.seed_set(NSEED)
# cp23：樹皮紋路放大加深——bark_brown_02 的縱裂只有幾公分，遠看糊成平滑；概念圖是大塊樹皮板＋深裂溝
# cp23 試過 TILE 4.4、AMP .34：變暗變糊、吃掉繩股 → cp24 退回 base 值（2.6／.16）          # tube(), fb(), MAT, R, objs, TAG/QUICK...
# 樟樹 cp7：樹皮調淺成灰褐、苔綠一點（概念圖 3 的老樟樹皮比 D2 神木淺）
for _n in MAT.node_tree.nodes:
    if _n.type == 'HUE_SAT':
        _n.inputs['Value'].default_value = 3.0   # cp15：樹皮再調亮（概念圖樹幹是淺灰褐、被陽光照亮）
    if _n.type == 'MIX_RGB' and _n.blend_type == 'MULTIPLY' and abs(_n.inputs[2].default_value[1] - .94) < 1e-3 and abs(_n.inputs[2].default_value[2] - .86) < 1e-3:
        _n.inputs[2].default_value = (1.14, .93, .74, 1)   # cp18：樹皮調暖褐（概念圖是陽光下的暖褐樹皮）
    if _n.type == 'VALTORGB' and abs(_n.color_ramp.elements[0].color[0] - .35) < 1e-3:
        pass   # cp23 的裂溝壓暗退回
    if _n.type == 'VALTORGB' and abs(_n.color_ramp.elements[0].color[0] - .014) < 1e-4:
        _n.color_ramp.elements[0].color = (.045, .065, .020, 1)
        _n.color_ramp.elements[1].color = (.13, .17, .05, 1)
        print('CP7 MOSS SET')

tail = src[src.index('# ---------------- 地面'):]

# cp28：材質修正（z1nnz：材質有問題）。只動材質與貼圖尺度，形體不動
TILE = 7.0          # 掃描貼圖一格 2.6 → 7.0：近景看得到一塊塊樹皮板與裂紋網（cp23 失敗是因為同時把凹凸加深）
for _n in MAT.node_tree.nodes:
    if _n.type == 'HUE_SAT':
        _n.inputs['Saturation'].default_value = .70      # cp37：.85 → .70，偏米灰褐（概念圖）
        _n.inputs['Value'].default_value = 3.1           # cp37：2.6 → 3.1 調亮（有亮度上限，不會再衝白）
    if _n.type == 'MIX_RGB' and _n.blend_type == 'MIX' and tuple(round(c, 2) for c in _n.inputs[2].default_value[:3]) == (.36, .39, .36):
        _n.mute = True                                   # 地衣灰白斑 → 關（白點、白條紋的來源）
        print('CP28 LICHEN OFF')
    if _n.type == 'VALTORGB':
        e = _n.color_ramp.elements
        if abs(e[0].position - .15) < 1e-3 and abs(e[1].position - .55) < 1e-3:
            e[0].color = (.20, .18, .16, 1)              # 裂紋加深一點（.35 → .20）
            print('CP28 CREV')
        if abs(e[0].color[0] - .045) < 1e-3:             # 苔色（cp7 設的）→ 暗橄欖綠
            e[0].color = (.025, .035, .012, 1); e[1].color = (.06, .075, .025, 1)
            print('CP28 MOSS COLOR')
        if abs(e[0].position - .40) < 1e-3 and abs(e[1].position - .62) < 1e-3:
            e[0].position, e[1].position = .44, .64      # cp37：苔多一點（cp28 是 .52/.70，概念圖主枝與股的頂面長滿苔）
            print('CP28 MOSS MASK')
    if _n.type == 'MIX_RGB' and _n.blend_type == 'MULTIPLY' and abs(_n.inputs[2].default_value[0] - 1.14) < 1e-3:
        _n.inputs[2].default_value = (1.18, .95, .70, 1)  # 更暖
        # cp36：亮度上限——TILE 7 把掃描圖的節疤放大成淺色斑塊，壓掉最亮的部分
        _cap = MAT.node_tree.nodes.new('ShaderNodeMixRGB'); _cap.blend_type = 'DARKEN'; _cap.inputs[0].default_value = 1.0
        _cap.inputs[2].default_value = (.60, .52, .40, 1)   # cp37：上限放寬，整體亮一點
        for _l in [l for l in MAT.node_tree.links if l.from_node == _n]:
            _to = _l.to_socket; MAT.node_tree.links.remove(_l); MAT.node_tree.links.new(_cap.outputs[0], _to)
        MAT.node_tree.links.new(_n.outputs[0], _cap.inputs[1])
        print('CP36 BARK CAP')


# cp24：樹皮紋路用材質做——掃描圖的高度當遮罩：裂紋壓暗、樹皮板提亮成淺暖米褐（概念圖是亮的樹皮板＋清楚的深色裂紋網）
_N, _L = MAT.node_tree.nodes, MAT.node_tree.links
if _os.environ.get('GT_CRACKMASK'):   # cp25：cp24 變成黑底亮斑，預設關掉
  _bsdf = next(n for n in _N if n.type == 'BSDF_PRINCIPLED')
  _lk = next(l for l in _L if l.to_node == _bsdf and l.to_socket.name == 'Base Color')
  _src = _lk.from_socket
  _dt = _N.new('ShaderNodeTexImage'); _dt.image = disp
  _uvn = _N.new('ShaderNodeUVMap'); _uvn.uv_map = 'UV'
  _L.new(_uvn.outputs[0], _dt.inputs['Vector'])
  _cr = _N.new('ShaderNodeValToRGB')
  _cr.color_ramp.elements[0].position = .30; _cr.color_ramp.elements[0].color = (.22, .19, .16, 1)
  _cr.color_ramp.elements[1].position = .52; _cr.color_ramp.elements[1].color = (1.35, 1.22, 1.02, 1)
  _L.new(_dt.outputs['Color'], _cr.inputs[0])
  _mm = _N.new('ShaderNodeMixRGB'); _mm.blend_type = 'MULTIPLY'; _mm.inputs[0].default_value = 1.0
  _L.new(_src, _mm.inputs[1]); _L.new(_cr.outputs[0], _mm.inputs[2])
  _L.remove(_lk); _L.new(_mm.outputs[0], _bsdf.inputs['Base Color'])
  print('CP24 BARK CONTRAST SET')


# 11/30 樹皮試色（z1nnz：材質不真實很假）：GT_BARKMODE=B／C → 不沿股拉長（物件座標盒投影）、真的凹凸（位移）、大片深淺變化
_BM = _os.environ.get('GT_BARKMODE', 'B')   # cp42：預設 B（盒投影＋位移＋大片深淺），樹皮用日本樟樹皮
if _BM in ('B', 'C'):
    _N, _L = MAT.node_tree.nodes, MAT.node_tree.links
    _tc = _N.new('ShaderNodeTexCoord')
    _mp = _N.new('ShaderNodeMapping'); _mp.inputs['Scale'].default_value = (1 / .9, 1 / .9, 1 / .9)   # 一格約 0.9 m
    _L.new(_tc.outputs['Object'], _mp.inputs['Vector'])
    for _n in [n for n in _N if n.type == 'TEX_IMAGE']:
        _n.projection = 'BOX'; _n.projection_blend = .3
        for _l in [l for l in _L if l.to_node == _n and l.to_socket.name == 'Vector']:
            _L.remove(_l)
        _L.new(_mp.outputs['Vector'], _n.inputs['Vector'])
    _out = next(n for n in _N if n.type == 'OUTPUT_MATERIAL')
    _dt = _N.new('ShaderNodeTexImage'); _dt.image = disp; _dt.projection = 'BOX'; _dt.projection_blend = .3
    _L.new(_mp.outputs['Vector'], _dt.inputs['Vector'])
    if _os.environ.get('GT_BARKPROJ', 'uv') == 'uv':
        # cp46：盒投影在 45° 交界把貼圖和法線錯開，鼓起的股上下緣出現橫向暗縫 → 改回管子自己的 UV（紋路順著股走，像真的樹皮）
        _uvn2 = _N.new('ShaderNodeUVMap'); _uvn2.uv_map = 'UV'
        for _n in [n for n in _N if n.type == 'TEX_IMAGE']:
            _n.projection = 'FLAT'
            for _l in [l for l in _L if l.to_node == _n and l.to_socket.name == 'Vector']:
                _L.remove(_l)
            _L.new(_uvn2.outputs[0], _n.inputs['Vector'])
        print('CP46 UV BARK')
    _dsp = _N.new('ShaderNodeDisplacement'); _dsp.inputs['Midlevel'].default_value = .5; _dsp.inputs['Scale'].default_value = float(_os.environ.get('GT_DISP', .05))
    _L.new(_dt.outputs['Color'], _dsp.inputs['Height']); _L.new(_dsp.outputs[0], _out.inputs['Displacement'])
    try:
        MAT.displacement_method = 'BOTH'
    except Exception as _e:
        print('dispmethod', _e)
    _bsdf = next(n for n in _N if n.type == 'BSDF_PRINCIPLED')
    _lk = next(l for l in _L if l.to_node == _bsdf and l.to_socket.name == 'Base Color')
    _src = _lk.from_socket
    _mz = _N.new('ShaderNodeTexNoise'); _mz.inputs['Scale'].default_value = .35; _mz.inputs['Detail'].default_value = 4
    _L.new(_tc.outputs['Object'], _mz.inputs['Vector'])
    _mr = _N.new('ShaderNodeValToRGB')
    _mr.color_ramp.elements[0].position = .35; _mr.color_ramp.elements[0].color = (.72, .70, .68, 1)
    _mr.color_ramp.elements[1].position = .65; _mr.color_ramp.elements[1].color = (1.15, 1.10, 1.02, 1)
    _L.new(_mz.outputs['Fac'], _mr.inputs[0])
    _mm = _N.new('ShaderNodeMixRGB'); _mm.blend_type = 'MULTIPLY'; _mm.inputs[0].default_value = 1.0
    _L.new(_src, _mm.inputs[1]); _L.new(_mr.outputs[0], _mm.inputs[2])
    _L.remove(_lk); _L.new(_mm.outputs[0], _bsdf.inputs['Base Color'])
    print('BARKMODE', _BM, SET)
    # cp43：苔改成毛茸茸、偏黃綠、邊緣柔（cp42 是平的綠塊）
    for _n in _N:
        if _n.type == 'TEX_NOISE' and abs(_n.inputs['Scale'].default_value - 25) < 1e-3:
            _n.inputs['Scale'].default_value = 70; _n.inputs['Detail'].default_value = 15
        if _n.type == 'VALTORGB':
            _e = _n.color_ramp.elements
            if abs(_e[0].color[0] - .025) < 1e-3:
                _e[0].color = (.05, .065, .018, 1); _e[1].color = (.17, .19, .05, 1)
            if abs(_e[0].position - .44) < 1e-3 and abs(_e[1].position - .64) < 1e-3:
                _e[0].position, _e[1].position = .38, .76
        if _n.type == 'BUMP' and abs(_n.inputs['Strength'].default_value - .7) < 1e-3:
            _n.inputs['Strength'].default_value = 1.3
    print('CP43 MOSS')
    if _os.environ.get('GT_MOSS2', '1') == '1':
        # cp48：苔不要一塊一塊——原本苔遮罩是頂點色（跟著網格格子走）→ 用細雜訊打散邊緣、偏向長在樹皮裂溝裡，再加一點絨毛光澤
        _sep = next(n for n in _N if n.type == 'SEPARATE_COLOR')
        _lr = next(l for l in _L if l.from_node == _sep and l.from_socket == _sep.outputs[0] and l.to_node.type == 'VALTORGB')
        _mrN, _mrS = _lr.to_node, _lr.to_socket
        def _m(op, a, b):
            x = _N.new('ShaderNodeMath'); x.operation = op
            for i, v in enumerate((a, b)):
                if isinstance(v, (int, float)): x.inputs[i].default_value = v
                else: _L.new(v, x.inputs[i])
            return x.outputs[0]
        _n1 = _N.new('ShaderNodeTexNoise'); _n1.inputs['Scale'].default_value = 45; _n1.inputs['Detail'].default_value = 12; _n1.inputs['Roughness'].default_value = .65
        _n2 = _N.new('ShaderNodeTexNoise'); _n2.inputs['Scale'].default_value = 170; _n2.inputs['Detail'].default_value = 6
        _L.new(_tc.outputs['Object'], _n1.inputs['Vector']); _L.new(_tc.outputs['Object'], _n2.inputs['Vector'])
        _W = [float(x) for x in _os.environ.get('GT_MOSSW', '.75,1.0,.45,1.6,.06').split(',')]   # cp49：頂點遮罩權重降、雜訊與裂溝權重升、整體多一點
        _v = _m('ADD', _m('MULTIPLY', _sep.outputs[0], _W[0]), _m('MULTIPLY', _m('SUBTRACT', _n1.outputs['Fac'], .5), _W[1]))
        _v = _m('ADD', _v, _m('MULTIPLY', _m('SUBTRACT', _n2.outputs['Fac'], .5), _W[2]))
        _v = _m('ADD', _v, _m('MULTIPLY', _m('SUBTRACT', .5, _dt.outputs['Color']), _W[3]))   # 裂溝（位移低）先長苔
        _v = _m('ADD', _v, _W[4])
        _L.remove(_lr); _L.new(_v, _mrS)
        _bs = next(n for n in _N if n.type == 'BSDF_PRINCIPLED')
        try:
            _L.new(_m('MULTIPLY', _mrN.outputs[0], .7), _bs.inputs['Sheen Weight'])
            _bs.inputs['Sheen Tint'].default_value = (.55, .65, .25, 1); _bs.inputs['Sheen Roughness'].default_value = .45
        except Exception as _e:
            print('sheen', _e)
        print('CP48 MOSS2')
    if _os.environ.get('GT_BARKRAW', '1'):
        # 新掃描本身顏色就對：拿掉為 bark_brown_02 調的提亮／上限
        for _n in _N:
            if _n.type == 'HUE_SAT':
                _n.inputs['Saturation'].default_value = 1.0; _n.inputs['Value'].default_value = 1.0   # cp42：淺色小點壓淡
            if _n.type == 'MIX_RGB' and _n.blend_type == 'DARKEN':
                _n.mute = True
            if _n.type == 'MIX_RGB' and _n.blend_type == 'MULTIPLY' and abs(_n.inputs[2].default_value[0] - 1.18) < 1e-3:
                _n.inputs[2].default_value = (1.04, 1.0, .95, 1)
        _mp.inputs['Scale'].default_value = (1 / 3.0, 1 / 3.0, 1 / 3.0)   # cp42：1.2 → 3.0 m 一格，鱗片放大
        print('BARKRAW')
if _BM == 'P':
    # 程式鱗片樹皮：Voronoi 邊界＝裂紋、格子＝樹皮板（直向拉長），板凸起、裂紋深，加大片深淺與苔
    _N, _L = MAT.node_tree.nodes, MAT.node_tree.links
    _bsdf = next(n for n in _N if n.type == 'BSDF_PRINCIPLED')
    _out = next(n for n in _N if n.type == 'OUTPUT_MATERIAL')
    _tc = _N.new('ShaderNodeTexCoord')
    _mp = _N.new('ShaderNodeMapping'); _mp.inputs['Scale'].default_value = (16, 16, 6.5)   # 板約 6 cm 寬、15 cm 高
    _L.new(_tc.outputs['Object'], _mp.inputs['Vector'])
    _wn = _N.new('ShaderNodeTexNoise'); _wn.inputs['Scale'].default_value = 3; _wn.inputs['Detail'].default_value = 3
    _L.new(_tc.outputs['Object'], _wn.inputs['Vector'])
    _wv = _N.new('ShaderNodeVectorMath'); _wv.operation = 'MULTIPLY_ADD'; _wv.inputs[1].default_value = (.35, .35, .35)
    _L.new(_wn.outputs['Color'], _wv.inputs[0]); _L.new(_mp.outputs['Vector'], _wv.inputs[2])
    _vo = _N.new('ShaderNodeTexVoronoi'); _vo.feature = 'DISTANCE_TO_EDGE'; _vo.inputs['Randomness'].default_value = .9
    _L.new(_wv.outputs['Vector'], _vo.inputs['Vector'])
    _ck = _N.new('ShaderNodeMapRange'); _ck.inputs['From Min'].default_value = .0; _ck.inputs['From Max'].default_value = .09
    _L.new(_vo.outputs['Distance'], _ck.inputs['Value'])          # 0＝裂紋、1＝板面
    _vc = _N.new('ShaderNodeTexVoronoi'); _vc.feature = 'F1'
    _L.new(_wv.outputs['Vector'], _vc.inputs['Vector'])
    _pc = _N.new('ShaderNodeValToRGB')                              # 每塊板顏色略不同
    _pc.color_ramp.elements[0].color = (.30, .25, .19, 1); _pc.color_ramp.elements[1].color = (.52, .46, .37, 1)
    _L.new(_vc.outputs['Color'], _pc.inputs[0])
    _cr = _N.new('ShaderNodeMixRGB'); _cr.inputs[2].default_value = (.045, .037, .028, 1)
    _inv = _N.new('ShaderNodeMath'); _inv.operation = 'SUBTRACT'; _inv.inputs[0].default_value = 1.0
    _L.new(_ck.outputs[0], _inv.inputs[1]); _L.new(_inv.outputs[0], _cr.inputs[0])
    _L.new(_pc.outputs['Color'], _cr.inputs[1])
    _mz = _N.new('ShaderNodeTexNoise'); _mz.inputs['Scale'].default_value = .4; _mz.inputs['Detail'].default_value = 4
    _L.new(_tc.outputs['Object'], _mz.inputs['Vector'])
    _mr = _N.new('ShaderNodeValToRGB')
    _mr.color_ramp.elements[0].position = .35; _mr.color_ramp.elements[0].color = (.70, .68, .66, 1)
    _mr.color_ramp.elements[1].position = .65; _mr.color_ramp.elements[1].color = (1.12, 1.08, 1.0, 1)
    _L.new(_mz.outputs['Fac'], _mr.inputs[0])
    _mm = _N.new('ShaderNodeMixRGB'); _mm.blend_type = 'MULTIPLY'; _mm.inputs[0].default_value = 1.0
    _L.new(_cr.outputs['Color'], _mm.inputs[1]); _L.new(_mr.outputs[0], _mm.inputs[2])
    # 苔：朝上的面＋雜訊，偏裂紋與板邊
    _geo = _N.new('ShaderNodeNewGeometry'); _sp = _N.new('ShaderNodeSeparateXYZ'); _L.new(_geo.outputs['Normal'], _sp.inputs[0])
    _up = _N.new('ShaderNodeMapRange'); _up.inputs['From Min'].default_value = .25; _up.inputs['From Max'].default_value = .8
    _L.new(_sp.outputs['Z'], _up.inputs['Value'])
    _mn = _N.new('ShaderNodeTexNoise'); _mn.inputs['Scale'].default_value = 2.5; _mn.inputs['Detail'].default_value = 8
    _L.new(_tc.outputs['Object'], _mn.inputs['Vector'])
    _mx = _N.new('ShaderNodeMath'); _mx.operation = 'MULTIPLY'
    _L.new(_up.outputs[0], _mx.inputs[0]); _L.new(_mn.outputs['Fac'], _mx.inputs[1])
    _mt = _N.new('ShaderNodeMapRange'); _mt.inputs['From Min'].default_value = .32; _mt.inputs['From Max'].default_value = .48
    _L.new(_mx.outputs[0], _mt.inputs['Value'])
    _ms = _N.new('ShaderNodeMixRGB'); _ms.inputs[2].default_value = (.10, .13, .035, 1)
    _L.new(_mt.outputs[0], _ms.inputs[0]); _L.new(_mm.outputs['Color'], _ms.inputs[1])
    for _l in [l for l in _L if l.to_node == _bsdf and l.to_socket.name in ('Base Color', 'Roughness')]:
        _L.remove(_l)
    _L.new(_ms.outputs['Color'], _bsdf.inputs['Base Color'])
    _bsdf.inputs['Roughness'].default_value = .9
    # 凹凸：板面凸、裂紋深（位移 1.5 cm）＋板面細雜訊
    _hn = _N.new('ShaderNodeTexNoise'); _hn.inputs['Scale'].default_value = 40; _L.new(_tc.outputs['Object'], _hn.inputs['Vector'])
    _ha = _N.new('ShaderNodeMath'); _ha.operation = 'MULTIPLY_ADD'; _ha.inputs[1].default_value = .15
    _L.new(_hn.outputs['Fac'], _ha.inputs[0]); _L.new(_ck.outputs[0], _ha.inputs[2])
    _dsp = _N.new('ShaderNodeDisplacement'); _dsp.inputs['Midlevel'].default_value = .5; _dsp.inputs['Scale'].default_value = .025
    _L.new(_ha.outputs[0], _dsp.inputs['Height']); _L.new(_dsp.outputs[0], _out.inputs['Displacement'])
    try:
        MAT.displacement_method = 'BOTH'
    except Exception as _e:
        print('dispmethod', _e)
    print('BARKMODE P')

def gh(x, y):
    rr = math.hypot(x, y)
    return fb((x, y, 0), .04, 3) * .9 + fb((x, y, 1), .5, 3) * .08 + .5 * max(0, 1 - rr / 14) ** 1.6


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


# ---------------- 六股主幹 ----------------
NS = int(_os.environ.get('GT_NS', 5))
SCALE = float(_os.environ.get('GT_SCALE', .4))
TW = .09           # 每公尺扭轉的弧度（樟樹 cp3：扭多一點；神木 .055）
ZS = 20.0          # 分枝高度（神木 30）
SR = 3.0           # cp17：2.5 → 3.0 樹幹加粗（概念圖樹幹粗壯厚實）； 每股粗（半徑）（樟樹 cp3：股細一點，股間才有深溝；神木 3.3）
strand_ang = [i * 2 * math.pi / NS + R.uniform(-.25, .25) for i in range(NS)]


def _ss(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


_ROOTFIB = _os.environ.get('GT_ROOTFIB', '1') == '1'
_BUTK = .62 if _ROOTFIB else 1.0
_BUTF = .35 if _ROOTFIB else 1.0


def strand_r(c, t):
    d = math.hypot(c.x, c.y)
    if c.z > ZS - 1.5:                            # 主枝
        return (SR * 1.5 * (1 - .85 * clamp((d - 5) / 38) ** .8) + .15) * (1 - .75 * _ss((t - .9) / .1))   # cp37：主枝粗 ×1.7、收細慢（概念圖主枝約樹幹一半粗）
    rt = SR * (1 - .12 * clamp((c.z - 7) / (ZS - 7)))
    rr = .4 + (SR * .95 * _BUTK - .4) * clamp((26 - d) / 17) ** 1.3   # cp50：大板根收細，外面改由細股根散開
    w = _ss((d - 6.8) / 6.0)
    return rt * (1 - w) + rr * w


def strand_f(c, t):
    d = math.hypot(c.x, c.y)
    if c.z > ZS - 1.5:
        return 1.0
    w = _ss((d - 6.8) / 6.0)
    return 1 + _BUTF * w * clamp((20 - d) / 8)


LIMBS = []
TIPS = []
for i, a in enumerate(strand_ang):
    pts = []
    # 根端（地下）→ 拱起的板根 → 緩緩轉上來接樹幹（轉彎半徑要大於股粗，否則會摺疊）
    L = R.uniform(20, 25)
    w = R.uniform(-1, 1)
    arch = R.uniform(1.5, 3.0)
    for d, zf in [(L, -1.0), (L * .82, .5), (L * .64, 1.0 + arch * .5), (10.5, 2.2 + arch * .6), (8.2, 5.0), (6.8, 8.2)]:
        aa = a + w * .10 * (d / L)
        x, y = d * math.cos(aa), d * math.sin(aa)
        pts.append((x, y, gh(x, y) + zf))
    for z in [11.5, 14.5, 17.0, 19.2]:
        rr = 6.4 - 1.4 * (z - 11.5) / 7.7
        aa = a + TW * (z - 11)
        pts.append((rr * math.cos(aa), rr * math.sin(aa), z))
    # 主枝：往外往上伸，彎曲多節
    a_end = a + TW * (ZS - 11) + R.uniform(-.3, .3)
    reach = R.uniform(36, 48)
    limb = []
    for k, f in enumerate([.2, .38, .55, .72, .87, 1.0]):
        d = 5 + (reach - 5) * f
        aa = a_end + math.sin(k * 1.7 + i) * .12 + R.uniform(-.06, .06)
        dz = 5 * math.sin(f * 2.4) + R.uniform(-1.5, 1.5) - 2.5 * f * f + 9 * math.sin(min(f, .5) * math.pi)   # cp38：主枝先陡升約 45° 再展開（概念圖），樹冠底跟著抬高、主枝露出來
        limb.append((d * math.cos(aa), d * math.sin(aa), ZS + dz))
    pts += limb
    LIMBS.append(limb)
    objs.append(tube(f'Strand{i}', pts, radius=None, flat=None, rpos=strand_r, fpos=strand_f,
                     seed=200 + i * 7.3, rib=.24, twist=.05))

# cp16：繩股——概念圖 3 的樹幹是很多細股扭在一起。在 5 條粗股外面再纏 7 條細股，扭得比粗股多，
# 從板根之間的土裡冒出、沿樹幹螺旋往上、到分枝處收細鑽進主枝底下。用獨立亂數，樹冠和根形狀不變。
RR = random.Random(2626)
# cp26：z1nnz 圈出差距——概念圖樹幹是粗圓、大幅斜扭、互相壓疊的股（像擰起來的肌肉），我們是平行的薄長條。
# 換成 12 條粗圓股：半徑 1.5–2.5（約 0.6–1 m）、大半凸出表面；兩組扭率（.20／.28）會互相交叉；表面不做稜
NROPE = int(_os.environ.get('GT_NROPE', 0))   # cp42：粗圓管拿掉（z1nnz：像大便），改用下面的細股
for i in range(NROPE):
    a0 = i * 2 * math.pi / NROPE + RR.uniform(-.15, .15)
    tw = (.10 if i % 2 == 0 else .15) + RR.uniform(-.02, .02)   # cp27：cp26 扭太平像盤管，減半
    rr0 = RR.uniform(1.2, 2.8)   # cp27：粗細差更大
    zend = RR.choice([19.0, 19.0, 19.0, 12.5, 14.5, 16.5])   # cp27：有些股中途沒入樹幹，不規則
    pts = []
    for d, zf in [(12.5, -1.6), (10.6, .2), (9.4, 2.4)]:
        x, y = d * math.cos(a0), d * math.sin(a0)
        pts.append((x, y, gh(x, y) + zf))
    zl = [z for z in [4.6, 6.6, 8.6, 10.6, 12.6, 14.6, 16.4, 18.0, 19.0, 20.2, 21.2] if z <= (zend if zend < 19 else 21.2)]   # cp29：長的股延伸到分枝處接進主枝底
    for z in zl + ([zend] if zend < 19 else []):
        base = 6.4 - 1.4 * clamp((z - 11.5) / 7.7) + 2.2 * (1 - clamp((z - 3) / 8))
        if z > 19.5:
            base = 5.0 - .8 * (z - 19.5)
        sink = clamp((z - (zend - 3.5)) / 3.5) if zend < 19 else 0
        rad = base + rr0 * .75 * (1 - sink) + RR.uniform(-.3, .3) * (1 - sink)   # 亂數照舊每點抽一次（其他股不變）
        aa = a0 + tw * (z - 3)
        if zend >= 19 and z > 16.4:
            continue                                   # cp41：長股在 16.4 以上改走主枝
        pts.append((rad * math.cos(aa), rad * math.sin(aa), z))
    if zend >= 19:
        # cp41：接到方位最近的主枝，繞著主枝繼續扭到主枝約四成處（概念圖：扭股一路長進主枝，沒有腰）
        aa = a0 + tw * (16.4 - 3)
        jl = min(range(len(LIMBS)), key=lambda j: abs((math.atan2(LIMBS[j][0][1], LIMBS[j][0][0]) - aa + math.pi) % (2 * math.pi) - math.pi))
        lb = [Vector(q) for q in LIMBS[jl]]
        a_s = math.atan2(lb[0].y, lb[0].x)
        lb = [Vector((5.2 * math.cos(a_s), 5.2 * math.sin(a_s), 19.0))] + lb[:3]
        for k in range(1, len(lb)):
            dv = (lb[k] - lb[k - 1]).normalized()
            p1 = dv.cross(Vector((0, 0, 1))).normalized()
            p2 = dv.cross(p1).normalized()
            ph = a0 * 3 + k * 1.3
            off = strand_r(lb[k], 0) * .8
            pts.append(tuple(lb[k] + (p1 * math.cos(ph) + p2 * math.sin(ph)) * off))
    _t0 = .55 if zend < 19 else .72   # cp41：長股走到主枝上才收細
    objs.append(tube(f'Rope{i}', pts, radius=lambda t, r=rr0, t0=_t0: r * (1 - .9 * _ss((t - t0) / (1 - t0))) * (.75 + .25 * _ss(t / .2)),
                     flat=lambda t: 1.0, seed=900 + i * 5.1, rib=.05, twist=.04))

# cp37：10 條細繩股，扭速和粗股不同（有的反向），交叉壓在粗股上，讓樹幹更糾結
RT = random.Random(3737)
for i in range(int(_os.environ.get('GT_NTHIN', 0))):   # cp42：關掉
    a0 = RT.uniform(0, 2 * math.pi)
    tw = RT.choice([.05, .07, .18, .22, -.06])
    rr0 = RT.uniform(.55, .95)
    z0, z1 = RT.uniform(2.5, 6), RT.uniform(13, 20.5)
    pts = []
    x, y = 11.0 * math.cos(a0), 11.0 * math.sin(a0)
    pts.append((x, y, gh(x, y) - 1.0))
    z = z0
    while z <= z1:
        base = 6.4 - 1.4 * clamp((z - 11.5) / 7.7) + 2.2 * (1 - clamp((z - 3) / 8))
        rad = base + 2.1 + RT.uniform(-.25, .25)
        aa = a0 + tw * (z - 3)
        pts.append((rad * math.cos(aa), rad * math.sin(aa), z))
        z += 1.8
    objs.append(tube(f'Thin{i}', pts, radius=lambda t, r=rr0: r * (1 - .85 * _ss((t - .7) / .3)), flat=lambda t: 1.0,
                     seed=1300 + i * 2.9, rib=.08, twist=.05))

# cp42：照參考圖（camphor-trunk-ref/trunk_reference_sheet.png）重建——26 條細股，壓在樹幹上一半埋進去、互相重疊融合，
# 緩扭約 20°，有的從根散出（較長、拖成地面根），約六成往上接進主枝，其餘在 13–18 中途沉入；另外 4 個樹洞
RF2 = random.Random(4242)
NFIB = int(_os.environ.get('GT_NFIB', 26))
def _tbase(z):
    return 6.4 - 1.4 * clamp((z - 11.5) / 7.7) + 2.2 * (1 - clamp((z - 3) / 8))
for i in range(NFIB):
    a0 = i * 2 * math.pi / NFIB + RF2.uniform(-.1, .1)
    tw = RF2.uniform(.035, .06) * (1 if RF2.random() < .85 else -.6)
    r0 = RF2.uniform(.8, 1.6)
    root = RF2.random() < .35
    toLimb = RF2.random() < .6
    zend = 21.0 if toLimb else RF2.uniform(13, 18)
    pts = []
    for d, zf in ([(RF2.uniform(19, 25), -.6), (15.5, -.2)] if root else []) + [(12.6, -1.0), (11.4, .6), (10.4, 2.4)]:   # cp45：底部轉彎放緩（急轉會把股表面折出橫縫）
        aa = a0 + RF2.uniform(-.05, .05)
        x, y = d * math.cos(aa), d * math.sin(aa)
        pts.append((x, y, gh(x, y) + zf))
    z = 4.6
    while z < min(zend, 16.6):
        rad = _tbase(z) + .55 * r0 + .5 + RF2.uniform(-.25, .25)
        aa = a0 + tw * (z - 3) + .08 * math.sin(z * .7 + i)
        pts.append((rad * math.cos(aa), rad * math.sin(aa), z))
        z += 1.5
    if toLimb:
        aa = a0 + tw * (16.4 - 3)
        jl = min(range(len(LIMBS)), key=lambda j: abs((math.atan2(LIMBS[j][0][1], LIMBS[j][0][0]) - aa + math.pi) % (2 * math.pi) - math.pi))
        lb = [Vector(q) for q in LIMBS[jl]]
        a_s = math.atan2(lb[0].y, lb[0].x)
        lb = [Vector((5.4 * math.cos(a_s), 5.4 * math.sin(a_s), 19.0))] + lb[:3]
        for k in range(1, len(lb)):
            dv = (lb[k] - lb[k - 1]).normalized()
            p1 = dv.cross(Vector((0, 0, 1))).normalized()
            p2 = dv.cross(p1).normalized()
            ph = a0 * 2 + k * .5
            pts.append(tuple(lb[k] + (p1 * math.cos(ph) + p2 * math.sin(ph)) * strand_r(lb[k], 0) * .85))
        t0 = .7
    else:
        rad = _tbase(zend) + .2
        aa = a0 + tw * (zend - 3)
        pts.append((rad * math.cos(aa), rad * math.sin(aa), zend))
        t0 = .6
    objs.append(tube(f'Fib{i}', pts, radius=lambda t, r=r0, t0=t0: r * (1 - .85 * _ss((t - t0) / (1 - t0))) * (.8 + .2 * _ss(t / .15)),
                     flat=lambda t: 1.0, seed=1500 + i * 3.3, rib=.05, twist=.04))   # cp43：rib .10 → .05（股上橫折痕）
print('CP42 FIBERS', NFIB)
# 樹洞：隆起的木頭邊（短環形股）＋往內凹的深色洞
import bmesh as _bmh
_cav = bpy.data.materials.new('Cavity'); _cav.use_nodes = True
next(n for n in _cav.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.012, .009, .006, 1)
for i in range(int(_os.environ.get('GT_NHOLE', 0))):   # cp45：疊加做的樹洞像輪胎／盾牌 → 先關，之後用挖洞做
    az = -math.pi / 2 + RF2.uniform(-.9, .9); z = RF2.uniform(5.5, 14.5)   # cp43：樹洞放到正面（鏡頭看得到）
    rad = _tbase(z) + 1.5   # cp44：cp43 的 +2.1 讓洞像貼在外面的輪胎 → 收回、半埋
    c = Vector((rad * math.cos(az), rad * math.sin(az), z))
    nrm = Vector((math.cos(az), math.sin(az), 0))
    tng = Vector((-math.sin(az), math.cos(az), 0))
    hr = RF2.uniform(.55, .9); ht = hr * RF2.uniform(1.7, 2.4)            # 洞橢圓、直向長（cp44：更窄更長）
    ring = [tuple(c + tng * hr * math.cos(th) + Vector((0, 0, ht * math.sin(th))) - nrm * .1) for th in [k * 2 * math.pi / 14 for k in range(15)]]
    objs.append(tube(f'HoleRim{i}', ring, radius=lambda t: .22 + .38 * abs(math.cos(math.pi * 2 * t)), flat=lambda t: 1.0, seed=1700 + i, rib=.05, twist=.1))   # cp44：唇兩側厚、上下薄，像木頭從兩邊包過來
    bm = _bmh.new()
    cen = bm.verts.new(c - nrm * 1.6)
    rv = [bm.verts.new(c + tng * hr * .95 * math.cos(th) + Vector((0, 0, ht * .95 * math.sin(th))) + nrm * .3) for th in [k * 2 * math.pi / 16 for k in range(16)]]
    for k in range(16):
        bm.faces.new([cen, rv[k], rv[(k + 1) % 16]])
    me = bpy.data.meshes.new(f'Hole{i}'); bm.to_mesh(me); bm.free()
    ho = bpy.data.objects.new(f'Hole{i}', me); bpy.context.scene.collection.objects.link(ho); me.materials.append(_cav)

# cp22：樹瘤——樹幹表面 8 顆凸起（概念圖樹幹上有瘤和節疤）
RB = random.Random(2222)
for i in range(8):
    az = RB.uniform(0, 2 * math.pi); z = RB.uniform(3.5, 15.5)
    rad = (8.4 - 2.4 * clamp((z - 3) / 15)) + .4
    c = Vector((rad * math.cos(az), rad * math.sin(az), z))
    tv = Vector((-math.sin(az), math.cos(az), RB.uniform(-.4, .4))).normalized()
    L = RB.uniform(3.8, 5.8); rb = RB.uniform(2.0, 3.2)   # cp23：樹瘤放大一倍
    objs.append(tube(f'Burl{i}', [tuple(c - tv * L / 2), tuple(c), tuple(c + tv * L / 2)],
                     radius=lambda t, r=rb: r * max(0, math.sin(math.pi * t)) ** .7 + .05, flat=lambda t: 1.0,
                     seed=950 + i * 3.7, rib=.2, twist=.15))

# 次枝與三級枝：從主枝上長出，往外往上散開（樹冠之後掛在這些枝梢上）
def branch(name, p0, dirv, L, r0, seed, depth, jit=1.0):
    pts = [p0]
    p = Vector(p0)
    dv = Vector(dirv).normalized()
    n = 5
    for k in range(1, n + 1):
        dv = (dv + Vector((R.uniform(-.25, .25) * jit, R.uniform(-.25, .25) * jit, R.uniform(-.08, .18) * jit))).normalized()   # cp20：jit 控制亂轉
        p = p + dv * (L / n)
        pts.append(tuple(p))
    objs.append(tube(name, pts, radius=lambda t, r0=r0: r0 * (1 - .7 * t ** .8) + .05, flat=lambda t: 1.0,   # cp20：前段保持粗、後段才收
                     seed=seed, rib=.12, twist=.08))
    TIPS.append((Vector(pts[-1]), dv.copy(), r0 * .15 + .05))
    TIPS.append((Vector(pts[len(pts) // 2]), (dv + Vector((0, 0, .3))).normalized(), r0 * .5))
    if depth > 0:
        for j in range(R.choice([2, 3])):
            tt = R.uniform(.35, .85)
            idx = int(tt * n)
            q = Vector(pts[idx])
            sd = (dv + Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(0, .6)))).normalized()
            branch(name + f'_{j}', tuple(q), tuple(sd), L * R.uniform(.45, .6), r0 * (1 - .85 * tt) * .65, seed + j * 3.3, depth - 1, jit)


for i, limb in enumerate(LIMBS):
    for j, k in enumerate([1, 2, 2, 3, 3, 4, 4, 5]):
        if R.random() < .15:
            continue
        p0 = Vector(limb[k])
        prev = Vector(limb[k - 1])
        out = (p0 - prev).normalized()
        side = out.cross(Vector((0, 0, 1))).normalized() * R.choice([-1, 1])
        dv = (out * .7 + side * R.uniform(.4, .9) + Vector((0, 0, R.uniform(.1, .45)))).normalized()
        rr = strand_r(p0, 0) * .72   # cp20：次枝加粗（.55 像水管）
        branch(f'Br{i}_{j}', tuple(p0), tuple(dv), R.uniform(10, 16), rr, 500 + i * 11 + j, 1, .6)

# 中央往上的枝：補滿樹冠中間（樹幹正上方）
_c0 = len(TIPS)
for j in range(5):
    az = j * 2 * math.pi / 5 + R.uniform(-.3, .3)
    tilt = R.uniform(.25, .6)
    dv = Vector((math.cos(az) * tilt, math.sin(az) * tilt, 1)).normalized()
    p0 = Vector((math.cos(az) * 1.5, math.sin(az) * 1.5, ZS - 3))
    branch(f'Center{j}', tuple(p0), tuple(dv), R.uniform(11, 15), R.uniform(1.3, 1.8) * 1.4, 700 + j * 5, 2, .35)   # cp20：中央枝粗一點、不再扭成 S

# 頂端中間：兩條幾乎直立的長枝，撐起樹冠正中央的頂
for j in range(3):
    az = R.uniform(0, 2 * math.pi)
    dv = Vector((math.cos(az) * .12, math.sin(az) * .12, 1)).normalized()
    branch(f'Crown{j}', (math.cos(az) * 1.0, math.sin(az) * 1.0, ZS - 2), tuple(dv), R.uniform(13, 17), 1.6, 760 + j * 3, 1, .35)
CENTER_TIPS = TIPS[_c0:]

# 中心芯：補滿六股之間的洞（大多被遮住）
objs.append(tube('Core', [(0, 0, -1.5), (0, 0, 10), (.2, 0, 20), (.3, .1, ZS - 4)],
                 radius=None, flat=None, seed=7.0, rib=.10, twist=.06,
                 rpos=lambda c, t: 7.6 - .08 * max(0, c.z) + 1.2 * _ss((7 - c.z) / 7) ** 1.4,   # 樟樹 cp2：芯縮小，讓股與板根露出來（神木 8.2／3.4）
                 fpos=lambda c, t: 1.0))


# ---------------- 次級板根與地表細根 ----------------
def snake(name, a, L, thick, start, seed, wig=1.2, z0=None, arch=0.0, rib=.22, twist=.07):
    dirv = Vector((math.cos(a), math.sin(a), 0))
    perp = Vector((-dirv.y, dirv.x, 0))
    rad = lambda t: thick * (1.0 - .9 * t ** .6) + .06
    pts = []
    N = 10
    for k in range(N + 1):
        t = k / N
        ww = (math.sin(t * 5.0 + seed) * (.2 + t) + fb((seed, t * 3, 0), 1, 2)) * wig * min(1, t * 4)
        p = dirv * (start + L * t) + perp * ww
        zs = gh(p.x, p.y) + rad(t) * .3 + arch * math.sin(math.pi * clamp((t - .15) / .5)) * (t < .65)
        if z0 is not None and t < .2:
            zs = z0 * (1 - t / .2) + zs * (t / .2)
        if z0 is None and t < .15:
            zs -= rad(t) * 2.0 * (1 - t / .15) ** 1.2
        if t > .8:
            zs -= rad(t) * 2.4 * ((t - .8) / .2) ** 1.3
        pts.append((p.x, p.y, zs))
    return tube(name, pts, radius=rad, flat=lambda t: 1.0 + .6 * max(0, 1 - t / .25) ** 2, seed=seed, rib=rib, twist=twist)


for n in range(20):
    a = strand_ang[n % NS] + math.pi / NS + R.uniform(-.25, .25) if n < NS else R.uniform(0, 2 * math.pi)
    L = R.uniform(9, 16)
    th = R.uniform(.9, 1.7)
    objs.append(snake(f'Root{n}', a, L, th, start=7.5, seed=300 + n, z0=2.4, arch=R.choice([0, .6, 1.2])))
    for f in range(2):
        st = 7.5 + L * R.uniform(.3, .6)
        fa = a + R.choice([-1, 1]) * R.uniform(.35, .8)
        objs.append(snake(f'Root{n}f{f}', fa, R.uniform(5, 9), th * R.uniform(.3, .45), start=st, seed=330 + n * 3 + f))
for n in range(40):
    a = R.uniform(0, 2 * math.pi)
    objs.append(snake(f'Small{n}', a, R.uniform(4, 8), R.uniform(.18, .4), start=R.uniform(9, 17), seed=400 + n))
# cp36：正面石階前 ±35°、樹台內的短叉根與細根像斷頭 → 拿掉
_keep = []
for _o in objs:
    if _o.name.startswith('Small') or (_o.name.startswith('Root') and 'f' in _o.name[4:]):
        _vs = _o.data.vertices
        _mx = sum(v.co.x for v in _vs) / len(_vs); _my = sum(v.co.y for v in _vs) / len(_vs)
        _ang = math.atan2(_my, _mx); _df = (_ang + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi
        if abs(_df) < math.radians(35) and math.hypot(_mx, _my) < 9.5 / SCALE:
            bpy.data.objects.remove(_o, do_unlink=True)
            continue
    _keep.append(_o)
print('CP36 STUBS REMOVED', len(objs) - len(_keep))
objs[:] = _keep
# cp30：概念圖樹台上爬滿一條條粗根、互相交纏往外爬；我們只有幾條大板根。補 16 條粗蛇根（獨立亂數）
RX = random.Random(3030)
for n in range(16):
    a = n * 2 * math.pi / 16 + RX.uniform(-.18, .18)
    _df = (a + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi   # cp34：根不壓過正面石階（概念圖根避開石階）
    if abs(_df) < .42:
        a += .45 if _df >= 0 else -.45
    objs.append(snake(f'RootX{n}', a, RX.uniform(20, 28), RX.uniform(2.0, 3.2), start=RX.uniform(6.0, 7.5), seed=600 + n * 1.7,   # cp33：長 10–17 → 20–28，爬過台緣垂到石板地
                      wig=RX.uniform(1.6, 2.6), z0=RX.uniform(1.2, 2.6), arch=RX.choice([.4, .8, 1.3])))

# cp50：大板根改成細股散開——每條主股的根端分成 4 條細股根，沿主股方向扇形散開、拱起再鑽進地裡（跟樹幹的細股同一種做法）
if _ROOTFIB:
    RQ = random.Random(5050)
    _nq = 0
    for i, a in enumerate(strand_ang):
        for j in range(4):
            fa = a + (j - 1.5) * .17 + RQ.uniform(-.06, .06)
            objs.append(snake(f'RootQ{i}_{j}', fa, RQ.uniform(13, 19), RQ.uniform(.95, 1.45), start=RQ.uniform(7.0, 8.2),
                              seed=700 + i * 5.1 + j * 1.3, wig=RQ.uniform(.5, 1.0), z0=RQ.uniform(3.0, 4.6),
                              arch=RQ.uniform(.5, 1.3), rib=.06, twist=.04))
            _nq += 1
    print('CP50 ROOTFIB', _nq)


# ---------------- 樹冠：照天空島世界樹做法（一片片立體小葉沿枝梢排）----------------
import sys as _sys
_TG = 'C:/Users/User/AppData/Local/Temp/claude/5b1d5a1d6e0ced79/95010672-bf02-4e75-99c7-37774fc10d08/scratchpad/lifetree/tree_gen.py'
_code = open(_TG, encoding='utf-8').read()
_lm = _code[_code.index('def leaf_material'):_code.index('def scene_and_render')]
_GOLD_PATCH = '''            _g = noise.noise(centre * .06)
            if _g > .22:
                _k = min(1., (_g - .22) * 3.5) * .8
                col = [col[c] * (1 - _k) + GOLD[c] * _k for c in range(3)]
            occ = .5 + .5'''
_code = _code.replace("            occ = .5 + .5", _GOLD_PATCH)
_code = _code[:_code.index('def bark_material')].replace("(.02 if level == 4 else .045)", "(LEAF_SP4 if level == 4 else LEAF_SP3)") + _lm
_argv = _sys.argv
_sys.argv = ['x', '--', '.', '11']
TG = {}
exec(compile(_code, _TG, 'exec'), TG)
TG['noise'].seed_set(NSEED)
_sys.argv = _argv
TG['LEAF_LEN'] = (.28 / SCALE ** .5, .40 / SCALE ** .5)
TG['GOLD'] = (.46, .48, .10)   # 樟樹：亮黃綠的新葉，不是舊金
TG['LEAF_SP3'] = .14
TG['LEAF_SP4'] = .07
_LX = float(_os.environ.get('GT_LEAFX', 1))   # 遠景用：葉距放大、葉片放大，葉數約 1/_LX^2
TG['LEAF_SP3'] *= _LX; TG['LEAF_SP4'] *= _LX
TG['LEAF_LEN'] = (TG['LEAF_LEN'][0] * _LX ** .55, TG['LEAF_LEN'][1] * _LX ** .55)
TG['RINGS'] = {0: 10, 1: 8, 2: 6, 3: 4, 4: 3}
# 深綠為主、夾舊金色（設定圖的樹冠）
TG['PALETTE'] = ((.06, .09, .02), (.13, .19, .035), (.25, .33, .06), (.42, .48, .09), (.60, .60, .14))   # cp35：葉色提亮偏黃綠（概念圖樹冠是被陽光照亮的黃綠；原 (.03,.05,.015)…(.46,.48,.11)）
for limb in LIMBS:
    for k in range(2, len(limb)):
        a0, b0 = Vector(limb[k - 1]), Vector(limb[k])
        TIPS.append((b0, ((b0 - a0).normalized() + Vector((0, 0, .5))).normalized(), .35))
# cp24：俯視圖查到樹冠在東南（鏡頭這側偏右）和西北缺一塊三角——五條主枝剛好空出這兩個方位。
# 各補一條帶葉的大枝（暫時換掉 R，不影響其他亂數）
_R0 = R
R = random.Random(2424)
for _j, _az in enumerate((math.radians(-60), math.radians(135))):
    _p0 = Vector((math.cos(_az) * 3.0, math.sin(_az) * 3.0, ZS - 2.5))
    _dv = Vector((math.cos(_az), math.sin(_az), .45)).normalized()
    branch(f'Gap{_j}', tuple(_p0), tuple(_dv), 26, 2.4, 880 + _j * 9, 2, .4)
R = _R0
nt = 0
for k, (p0, dv, rr) in enumerate(TIPS):
    d = Vector((dv.x, dv.y, max(dv.z, .15))).normalized()
    TG['grow'](p0, d, R.uniform(10, 14), max(.12, min(rr, .35)), 1, 1000 + k)   # 樟樹 cp4：葉團短一點、拿掉往下垂那一層，樹冠透空、看得到枝
# 頂端補圓：中央枝的枝梢再往上長一層
_ztop = sorted(t[0].z for t in CENTER_TIPS)
_zcut = _ztop[int(len(_ztop) * .7)]
for k, (p0, dv, rr) in enumerate([t for t in CENTER_TIPS if t[0].z >= _zcut]):
    for m in range(3):
        d = Vector((dv.x * .4 + R.uniform(-.4, .4), dv.y * .4 + R.uniform(-.4, .4), 1.0)).normalized()
        TG['grow'](p0, d, R.uniform(8, 12), .2, 1, 8000 + k * 7 + m)
# cp20：樹冠補實——cp4 拿掉內層後從樹下看是空心的碗。主枝每節加 2 團往外下垂的葉、中央枝全部再長一層，
# 用獨立亂數，不改前面的枝形
RF = random.Random(2020)
for i, limb in enumerate(LIMBS):
    for k in range(1, len(limb)):
        p0 = Vector(limb[k])
        out = Vector((p0.x, p0.y, 0)).normalized()
        if k < 3:   # cp38：主枝內段不再包下垂葉團（把主枝藏在陰影裡），只留外段
            continue
        for m in range(2):
            d = (out * RF.uniform(.3, .8) + Vector((RF.uniform(-.6, .6), RF.uniform(-.6, .6), RF.uniform(-.35, .25)))).normalized()
            TG['grow'](p0, d, RF.uniform(9, 13), .25, 1, 9000 + i * 50 + k * 5 + m)
for k, (p0, dv, rr) in enumerate(CENTER_TIPS):
    d = Vector((dv.x + RF.uniform(-.7, .7), dv.y + RF.uniform(-.7, .7), RF.uniform(-.1, .5))).normalized()
    TG['grow'](p0, d, RF.uniform(8, 12), .2, 1, 9800 + k)
# cp21：樹冠頂連成一個圓頂——cp20 頂上是左中右三坨、中間有溝，近景從樹下往上看會透天。
# 從主枝中段往上長葉團，填平坨與坨之間的溝
RU = random.Random(2121)
for i, limb in enumerate(LIMBS):
    for k in (1, 2, 3):
        p0 = Vector(limb[k])
        side = Vector((-p0.y, p0.x, 0)).normalized()
        for m in range(3):
            d = (Vector((0, 0, 1)) + side * RU.uniform(-.6, .6) - Vector((p0.x, p0.y, 0)).normalized() * RU.uniform(0, .35)).normalized()
            TG['grow'](p0 + Vector((0, 0, 2.0)), d, RU.uniform(11, 15), .3, 1, 9500 + i * 40 + k * 7 + m)
# cp22：樹冠頂再補——cp21 從主枝中段往上長，效果小（遠景右側凹溝還在）。改成繞一圈每 15 度找最近的枝梢往上長
RV = random.Random(2223)
for j in range(24):
    az = j * math.pi / 12
    cand = [t for t in TIPS if 8 < math.hypot(t[0].x, t[0].y) < 26]
    best = min(cand, key=lambda t: abs((math.atan2(t[0].y, t[0].x) - az + math.pi) % (2 * math.pi) - math.pi))
    p0 = best[0]
    d = Vector((math.cos(az) * .25, math.sin(az) * .25, 1)).normalized()
    TG['grow'](p0, d, RV.uniform(12, 16), .3, 1, 9900 + j)
if 'gamecrown' in ARGS:
    _full = list(TG['branches'])
    _rings = dict(TG['RINGS'])
    TG['RINGS'].update({0: 6, 1: 5, 2: 3, 3: 3, 4: 3})
    for _lv, _mx in ((0, 2), (1, 1)):
        TG['branches'][:] = [b for b in _full if b[0] <= _mx]
        _gm = TG['tube_mesh']()
        _go = bpy.data.objects.new(f'CrownWoodG{_lv}', _gm)
        bpy.context.scene.collection.objects.link(_go)
        print('GAMECROWN', _lv, len(_gm.polygons))
    TG['branches'][:] = _full
    TG['RINGS'].clear()
    TG['RINGS'].update(_rings)
wood = TG['tube_mesh']()
wo = bpy.data.objects.new('CrownWood', wood)
bpy.context.scene.collection.objects.link(wo)
wo.data.materials.append(MAT)
lm, nleaf = TG['leaf_mesh']()
lo = bpy.data.objects.new('CrownLeaves', lm)
bpy.context.scene.collection.objects.link(lo)
lo.data.materials.append(TG['leaf_material']())
print('LEAVES', nleaf, 'TWIGTRIS', len(wood.polygons) * 2)

for o in objs:
    o.data.materials.append(MAT)
print('TRIS', sum(len(o.data.polygons) * 2 for o in objs))
if SCALE != 1:
    from mathutils import Matrix as _M
    for _o in bpy.data.objects:
        if _o.type == 'MESH':
            _o.data.transform(_M.Scale(SCALE, 4))

# 樟樹 cp8：PZ01 石砌樹台——整棵樹抬高 H；台緣外的根往下垂過牆頭、落回地面（概念圖 3 的根爬出樹台）
import numpy as _np
PZ_R, PZ_H, PZ_D = 9.5, .8, 1.0      # 樹台半徑、台高、根垂下的過渡寬（公尺，已縮放）
for _o in [o for o in bpy.data.objects if o.type == 'MESH']:
    _me = _o.data
    _co = _np.empty(len(_me.vertices) * 3)
    _me.vertices.foreach_get('co', _co)
    _co = _co.reshape(-1, 3)
    _M = _np.array(_o.matrix_world)
    _w = _co @ _M[:3, :3].T + _M[:3, 3]
    _r = _np.hypot(_w[:, 0], _w[:, 1])
    _t = _np.clip((_r - PZ_R) / PZ_D, 0, 1)
    _drape = PZ_H * (1 - _t * _t * (3 - 2 * _t))
    _u = _np.clip((_w[:, 2] - 2.5) / 1.5, 0, 1)
    _u = _u * _u * (3 - 2 * _u)
    _w[:, 2] += PZ_H * _u + _drape * (1 - _u)
    _l = (_w - _M[:3, 3]) @ _np.linalg.inv(_M[:3, :3]).T
    _me.vertices.foreach_set('co', _l.ravel())
    _me.update()

# 地面、霧、光、相機：沿用 base 的設定，改相機與人
tail = tail.replace("primitive_grid_add(x_subdivisions=300, y_subdivisions=300, size=90)", "primitive_grid_add(x_subdivisions=500, y_subdivisions=500, size=200)")
tail = tail.replace("primitive_grid_add(x_subdivisions=400, y_subdivisions=400, size=130)", "primitive_grid_add(x_subdivisions=500, y_subdivisions=500, size=200)")
tail = tail.replace("fog.scale = (160, 160, 50)", "fog.scale = (240, 240, 90)").replace("vol.inputs['Density'].default_value = .0055", "vol.inputs['Density'].default_value = .0013")
tail = tail.replace('v.co.z = gh(p.x, p.y)', 'v.co.z = gh(p.x / SCALE, p.y / SCALE) * SCALE')
# 樟樹 cp5：A1 燈光——暖色斜陽、藍天、薄霧（D2 是陰天冷灰濃霧）
for _a, _b in [("bg.inputs[0].default_value = (.58, .64, .70, 1)", "bg.inputs[0].default_value = (.50, .64, .86, 1)"),
               ("bg.inputs[1].default_value = 1.6", "bg.inputs[1].default_value = 1.7"),   # cp33：天光 1.1 → 1.7，樹冠底不再全黑
               ("vol.inputs['Density'].default_value = .0013", "vol.inputs['Density'].default_value = .0006"),
               ("vol.inputs['Color'].default_value = (.78, .82, .86, 1)", "vol.inputs['Color'].default_value = (.90, .86, .76, 1)"),
               ("rotation=(math.radians(40), math.radians(10), math.radians(-30))", "rotation=(math.radians(78), math.radians(0), math.radians(-55))"),   # cp25：太陽壓低、從左前方照進樹冠下（cp24 前樹幹全在樹冠陰影裡）
               ("s.data.energy = 2.0", "s.data.energy = 5.0; s.data.color = (1.0, .86, .64)"),
               ("s.data.angle = math.radians(40)", "s.data.angle = math.radians(2)")]:
    assert _a in tail, _a
    tail = tail.replace(_a, _b)
cam_part = tail[tail.index('# 1.75 m 人形尺'):]
tail = tail[:tail.index('# 1.75 m 人形尺')]
exec(compile(tail, BASE, 'exec'))

# ---- PZ01 樹台本體：台面土、乾砌石牆（四層＋壓頂）、正面三級石階與兩側石墩 ----
import bmesh as _bm
def _ghs(x, y):
    return gh(x / SCALE, y / SCALE) * SCALE

RS = random.Random(808)
STEP_HW = 2.1                                   # 石階半寬（cp32：1.6 → 2.1，概念圖石階較寬）
smat = bpy.data.materials.new('PZ_Stone')
smat.use_nodes = True
SN, SL = smat.node_tree.nodes, smat.node_tree.links
sb = next(n for n in SN if n.type == 'BSDF_PRINCIPLED')
stc = SN.new('ShaderNodeTexCoord')
sn1 = SN.new('ShaderNodeTexNoise'); sn1.inputs['Scale'].default_value = 1.6; sn1.inputs['Detail'].default_value = 6
sr1 = SN.new('ShaderNodeValToRGB')
sr1.color_ramp.elements[0].color = (.09, .085, .075, 1)   # cp10：石頭調暗成灰褐
sr1.color_ramp.elements[1].color = (.30, .28, .24, 1)
SL.new(stc.outputs['Object'], sn1.inputs['Vector'])
SL.new(sn1.outputs['Fac'], sr1.inputs[0])
sn2 = SN.new('ShaderNodeTexNoise'); sn2.inputs['Scale'].default_value = 3.0; sn2.inputs['Detail'].default_value = 8
sr2 = SN.new('ShaderNodeValToRGB')                  # 苔：石縫、低處長青苔
sr2.color_ramp.elements[0].position = .55
sr2.color_ramp.elements[1].position = .70
SL.new(stc.outputs['Object'], sn2.inputs['Vector'])
SL.new(sn2.outputs['Fac'], sr2.inputs[0])
smix = SN.new('ShaderNodeMixRGB'); smix.inputs[2].default_value = (.07, .10, .03, 1)
SL.new(sr2.outputs['Color'], smix.inputs[0])
SL.new(sr1.outputs['Color'], smix.inputs[1])
SL.new(smix.outputs['Color'], sb.inputs['Base Color'])
sbn = SN.new('ShaderNodeTexNoise'); sbn.inputs['Scale'].default_value = 14; sbn.inputs['Detail'].default_value = 10
sbm = SN.new('ShaderNodeBump'); sbm.inputs['Strength'].default_value = .45
SL.new(stc.outputs['Object'], sbn.inputs['Vector'])
SL.new(sbn.outputs['Fac'], sbm.inputs['Height'])
SL.new(sbm.outputs['Normal'], sb.inputs['Normal'])
sb.inputs['Roughness'].default_value = .9

bmw = _bm.new()


def _block(cx, cy, z0, z1, ln, dp, ang, flat=False):
    # 一塊石頭：以 ang 為切線方向的長方塊，上下面稍微歪一點
    ca, sa = math.cos(ang), math.sin(ang)
    tx, ty = -sa, ca                                # 切線
    nx, ny = ca, sa                                 # 徑向
    vs = []
    for k, z in enumerate((z0, z1)):
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            zz = z + (RS.uniform(-.06, .05) if k else 0) * (.15 if flat else 1)   # cp10：每個角各自歪，石頭不再像磚（cp32：石階頂面幾乎平）
            sl = ln / 2 * RS.uniform(.80, 1.0) * ((RS.uniform(.75, .95) if not flat else RS.uniform(.96, 1.0)) if k else 1)
            sd = dp / 2 * RS.uniform(.85, 1.05)
            vs.append(bmw.verts.new((cx + tx * sl * i + nx * sd * j, cy + ty * sl * i + ny * sd * j, zz)))
    f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    for q in f:
        bmw.faces.new([vs[i] for i in q])


front = -math.pi / 2
ROWS = 4
for row in range(ROWS + 1):
    cap = row == ROWS
    rr0 = PZ_R + .22 - .025 * row                   # 往上略收（乾砌牆的收分）
    a = RS.uniform(0, .3)
    while a < 2 * math.pi:
        ln = RS.uniform(.75, 1.15) if cap else RS.uniform(.42, .85)
        da = ln / rr0
        am = a + da / 2
        x, y = rr0 * math.cos(am), rr0 * math.sin(am)
        if abs(x) > STEP_HW + .15 or y > 0:         # 正面留石階口
            zb = min(_ghs(x, y), 0) - .25
            if cap:
                z0, z1, dp = PZ_H - .04, PZ_H + .10, .62
            else:
                hh = (PZ_H - .04 - zb) / ROWS
                z0 = zb + hh * row
                z1 = z0 + hh * RS.uniform(.92, 1.04)
                dp = RS.uniform(.40, .50)
            _block(x + RS.uniform(-.02, .02), y + RS.uniform(-.02, .02), z0, z1, ln - .03, dp, am + RS.uniform(-.04, .04))
        a += da

# 正面三級石階（往 -y），兩側石墩
for k in range(3):
    top = PZ_H * (k + 1) / 3 + (.04 if k == 2 else 0)
    y_out = -(PZ_R + 1.25 - .42 * k)
    x = -STEP_HW
    while x < STEP_HW - .05:
        ln = min(RS.uniform(.7, 1.3), STEP_HW - x)
        _block(x + ln / 2, (y_out - PZ_R + .2) / 2, -.25, top + RS.uniform(-.015, .015), ln - .03, -(PZ_R - .2) - y_out, front, flat=True)
        x += ln
for sx in (-1, 1):
    for lv in range(4):
        _block(sx * (STEP_HW + .3), -(PZ_R + .6), -.25 + lv * .27, -.25 + (lv + 1) * .27 - .01, .62, 1.5, front)

wall_me = bpy.data.meshes.new('PZ01_Wall')
bmw.to_mesh(wall_me)
bmw.free()
wall = bpy.data.objects.new('PZ01_Wall', wall_me)
sc.collection.objects.link(wall)
wall_me.materials.append(smat)
bv = wall.modifiers.new('bevel', 'BEVEL')
bv.width = .10
bv.segments = 4
bv.limit_method = 'NONE'

# 台面土：極座標網格，高度 = 原地面 + 台高（根和土的關係跟抬高前一樣）
NR, NA = 40, 160
vs = [(0, 0, _ghs(0, 0) + PZ_H)]
for i in range(1, NR + 1):
    rr = (PZ_R + .05) * i / NR
    for j in range(NA):
        an = 2 * math.pi * j / NA
        x, y = rr * math.cos(an), rr * math.sin(an)
        vs.append((x, y, _ghs(x, y) * (1 - (i / NR) ** 6) + PZ_H))
fs = [(0, 1 + j, 1 + (j + 1) % NA) for j in range(NA)]
for i in range(1, NR):
    b0, b1 = 1 + (i - 1) * NA, 1 + i * NA
    fs += [(b0 + j, b1 + j, b1 + (j + 1) % NA, b0 + (j + 1) % NA) for j in range(NA)]
top_me = bpy.data.meshes.new('PZ01_Top')
top_me.from_pydata(vs, [], fs)
top_me.update()
for pol in top_me.polygons:
    pol.use_smooth = True
top = bpy.data.objects.new('PZ01_Top', top_me)
sc.collection.objects.link(top)
# cp32：台面不是光禿的泥——概念圖台上長滿苔、草，根爬在上面
tm = bpy.data.materials.new('PZ_TopMoss'); tm.use_nodes = True
_tn, _tl = tm.node_tree.nodes, tm.node_tree.links
_tb = next(n for n in _tn if n.type == 'BSDF_PRINCIPLED')
_tc = _tn.new('ShaderNodeTexCoord')
_tz = _tn.new('ShaderNodeTexNoise'); _tz.inputs['Scale'].default_value = 1.2; _tz.inputs['Detail'].default_value = 10
_tl.new(_tc.outputs['Object'], _tz.inputs['Vector'])
_tr = _tn.new('ShaderNodeValToRGB')
_tr.color_ramp.elements[0].position = .38; _tr.color_ramp.elements[0].color = (.045, .035, .022, 1)
_tr.color_ramp.elements[1].position = .55; _tr.color_ramp.elements[1].color = (.06, .09, .022, 1)
_e = _tr.color_ramp.elements.new(.75); _e.color = (.13, .16, .04, 1)
_tl.new(_tz.outputs['Fac'], _tr.inputs[0]); _tl.new(_tr.outputs[0], _tb.inputs['Base Color'])
_tb.inputs['Roughness'].default_value = .95
_tbm = _tn.new('ShaderNodeBump'); _tbm.inputs['Strength'].default_value = .6
_tz2 = _tn.new('ShaderNodeTexNoise'); _tz2.inputs['Scale'].default_value = 40; _tl.new(_tc.outputs['Object'], _tz2.inputs['Vector'])
_tl.new(_tz2.outputs['Fac'], _tbm.inputs['Height']); _tl.new(_tbm.outputs['Normal'], _tb.inputs['Normal'])
top_me.materials.append(tm)
# cp11：石板廣場——大小不一的長方石板一排排鋪，順著地面起伏；樹台和石階處留空
bmp = _bm.new()
CRACKS = []
RP = random.Random(911)
y = -32.0
while y < 22:
    dy = RP.uniform(.55, .95)
    x = -26 + RP.uniform(0, .6)
    while x < 26:
        dx = RP.uniform(.6, 1.3)
        cx, cy = x + dx / 2, y + dy / 2
        inner = math.hypot(cx, cy) < PZ_R + .45 or (abs(cx) < STEP_HW + .7 and -(PZ_R + 1.45) < cy < 0)
        if not inner:
            hx_, hy_ = dx / 2 - .012, dy / 2 - .012   # cp12：縫窄一點
            ra = RP.uniform(-.06, .06); cr, sr_ = math.cos(ra), math.sin(ra)   # cp12：每塊略轉、略傾，不像磁磚
            tz = (RP.uniform(-.006, .006), RP.uniform(-.006, .006))   # cp13：cp12 傾斜太多會翹，收小
            vv = []
            for k in (0, 1):
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    ox, oy = hx_ * i * RP.uniform(.90, 1.0), hy_ * j * RP.uniform(.90, 1.0)
                    px, py = cx + ox * cr - oy * sr_, cy + ox * sr_ + oy * cr
                    g0 = _ghs(px, py)
                    vv.append(bmp.verts.new((px, py, g0 + (.035 + tz[0] * i + tz[1] * j + RP.uniform(-.006, .006) if k else -.12))))
            for q in [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
                bmp.faces.new([vv[i] for i in q])
            CRACKS.append((cx - dx / 2, cy, dy, 'y'))
            CRACKS.append((cx, cy - dy / 2, dx, 'x'))
        x += dx
    y += dy
pave_me = bpy.data.meshes.new('PZ_Paving')
bmp.to_mesh(pave_me)
bmp.free()
pave = bpy.data.objects.new('PZ_Paving', pave_me)
sc.collection.objects.link(pave)
pave_me.materials.append(smat)
pb = pave.modifiers.new('bevel', 'BEVEL')
pb.width = .02
pb.segments = 2
pb.limit_method = 'NONE'
print('PAVING', len(pave_me.polygons) // 6)

# cp17：石板縫長草——沿縫散佈小草叢（越靠近樹台、越靠邊越多；人走的中間少）
gmat = bpy.data.materials.new('CrackGrass'); gmat.use_nodes = True
_gn = gmat.node_tree.nodes; _gb = next(n for n in _gn if n.type == 'BSDF_PRINCIPLED')
_ga = _gn.new('ShaderNodeAttribute'); _ga.attribute_name = 'gcol'
gmat.node_tree.links.new(_ga.outputs['Color'], _gb.inputs['Base Color'])
_gb.inputs['Roughness'].default_value = .7
try:
    _gb.inputs['Subsurface Weight'].default_value = .15
except Exception:
    pass
bmg = _bm.new()
gcl = bmg.loops.layers.color.new('gcol')
RG = random.Random(1717)
NT = 0
for (cx0, cy0, ln, ax) in CRACKS:
    dc = math.hypot(cx0, cy0)
    walk = abs(cx0) < 2.5 and cy0 < -PZ_R          # 正面走道
    p = .45 * clamp(1.2 - (dc - PZ_R) / 6) ** 1.5 + .06   # cp19：cp18 太密像草坪，改成靠樹台多、外圍零星
    if walk:
        p *= .1
    if RG.random() > p:
        continue
    for _k in range(RG.choice([1, 1, 2, 3])):
        tt = RG.uniform(-.5, .5) * ln
        px = cx0 + (tt if ax == 'x' else 0) + RG.uniform(-.02, .02)
        py = cy0 + (tt if ax == 'y' else 0) + RG.uniform(-.02, .02)
        pz = _ghs(px, py) + .02
        hh = RG.uniform(.12, .30) * (1.4 if dc < PZ_R + 2 else 1)   # cp18：cp17 太小只剩黑點
        col = (RG.uniform(.10, .18), RG.uniform(.22, .32), RG.uniform(.03, .06), 1)   # cp18：亮綠
        for _b in range(RG.randint(7, 12)):
            an = RG.uniform(0, 2 * math.pi); lean = RG.uniform(.1, .5)
            w = .012
            b0 = Vector((px + math.cos(an + 1.57) * w, py + math.sin(an + 1.57) * w, pz))
            b1 = Vector((px - math.cos(an + 1.57) * w, py - math.sin(an + 1.57) * w, pz))
            tip = Vector((px + math.cos(an) * lean * hh, py + math.sin(an) * lean * hh, pz + hh * RG.uniform(.7, 1.0)))
            f = bmg.faces.new([bmg.verts.new(b0), bmg.verts.new(b1), bmg.verts.new(tip)])
            for lp in f.loops:
                lp[gcl] = col
            NT += 1
grass_me = bpy.data.meshes.new('PZ_CrackGrass'); bmg.to_mesh(grass_me); bmg.free()
grass = bpy.data.objects.new('PZ_CrackGrass', grass_me); sc.collection.objects.link(grass)
grass_me.materials.append(gmat)
print('CRACK GRASS', NT)

# cp17：PZ02 石條凳（pz02_v8.blend）——樹台邊放 8 張，面向外，正面石階兩側各一張
BENCH = 'D:/chengtian/4-素材與快取/pz02-bench/pz02_v8.blend'
if _os.path.exists(BENCH):
    with bpy.data.libraries.load(BENCH, link=False) as (_src, _dst):
        _dst.objects = [n for n in _src.objects if n.startswith('PZ02')]
    parts = [o for o in _dst.objects if o]
    for o in parts:
        o.parent = None
    nb = 0
    # cp18：照概念圖——正面石階兩側各 2 張（面向前方），其餘 4 張沿台邊
    SPOTS = [(-3.6, -(PZ_R + 3.2), 0), (-7.0, -(PZ_R + 2.2), -.32), (3.6, -(PZ_R + 3.2), 0), (7.0, -(PZ_R + 2.2), .32)]   # cp19：往前移，離牆遠一點、像概念圖
    for ang in (.5, 1.4, 2.3, -2.6):
        rr_b = PZ_R + 1.45
        SPOTS.append((rr_b * math.cos(ang), rr_b * math.sin(ang), ang + math.pi / 2))
    for bx, by, rot in SPOTS:
        for o in parts:
            c = o.copy(); c.data = o.data
            sc.collection.objects.link(c)
            lx, ly, lz = o.location
            c.location = (bx + lx * math.cos(rot) - ly * math.sin(rot), by + lx * math.sin(rot) + ly * math.cos(rot), _ghs(bx, by) + .035 + lz)
            c.rotation_euler = (0, 0, rot + o.rotation_euler.z)
        nb += 1
    print('BENCHES', nb)
else:
    print('NO BENCH FILE')
print('PZ01 BUILT', len(wall_me.polygons))

hmat = bpy.data.materials.new('Human')
hmat.use_nodes = True
next(n for n in hmat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.75, .72, .66, 1)
for hx, hy in [(11.5, -27), (12.5, -27.4), (13.6, -27.1)]:   # cp8：人站到石階前的地上
    hx, hy = hx * SCALE, hy * SCALE
    bpy.ops.mesh.primitive_cylinder_add(radius=.22, depth=1.75, location=(hx, hy, gh(hx / SCALE, hy / SCALE) * SCALE + .875))
    bpy.context.object.data.materials.append(hmat)


sc.view_settings.exposure = .4   # cp17：+0.8 發白，降回 +0.4


def shot(n, loc, tgt, lens, res=(1536, 1024)):
    if 'norender' in ARGS:
        return
    bpy.ops.object.camera_add(location=loc)
    c = bpy.context.object
    c.data.lens = lens
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = OUT + f'camphor_{TAG}_{n}.png'
    bpy.ops.render.render(write_still=True)


shot('full', (0, -52, 2.0), (0, 0, 10), 20)
if _os.environ.get('GT_BARKSHOT'):
    shot('bark', (-1.2, -11.5, 3.2), (0, 0, 3.6), 32)
    raise SystemExit(0)
shot('c3', (-1.5, -21, 3.8), (0, 0, 5.2), 17)   # cp31：鏡位校準——概念圖 3 鏡頭較高、看得到台面與石階，地平線約在畫面中間（舊：(-1.5,-24,1.7)→(0,0,7.5) 16mm）
shot('c3old', (-1.5, -24, 1.7), (0, 0, 7.5), 16)
shot('top', (0, -.01, 70), (0, 0, 0), 24, (1024, 1024))   # cp23：俯視，查樹冠頂缺口

if 'nocrown' in ARGS:
    for _n in ('CrownWood', 'CrownLeaves'):
        if _n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[_n], do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
if 'save' in ARGS:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'camphor_{TAG}.blend')
    print('SAVED', OUT + f'godtree_{TAG}.blend')
