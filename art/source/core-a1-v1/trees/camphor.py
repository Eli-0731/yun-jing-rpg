# A1 老樟樹 ElderCamphor（cp8 加 PZ01 樹台）：由 D2 神木 v3（z1nnz 11/16 定版）改比例——樹幹矮、分枝低、主枝平伸、樹冠寬平、葉色黃綠
# 照 A1_concept_3_landmark。用法：blender -b --factory-startup -P camphor.py -- <tag> [quick] [save] [norender]
import sys, math, random
from mathutils import Vector

import os as _os0
_os0.environ.setdefault('GT_BARK', 'bark_willow_02')   # cp43：z1nnz 11/30「2 好了，1 也可以」→ 柳樹皮為主，日本樟樹皮 japanese_camphor_bark 備選
BASE = _os0.environ.get('GT_BASE', 'D:/chengtian/4-素材與快取/bark-sample/godtree_base.py')   # 12/07：楓樹改過 godtree_base → 樟樹用 GT_BASE=godtree_base_bak1207.py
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


_LIMBR = float(_os.environ.get('GT_LIMBR', 1))   # 12/07 z1nnz：樹幹上面的主枝太粗（跟樹幹一樣粗）→ 0.5


def strand_r(c, t):
    d = math.hypot(c.x, c.y)
    rt = SR * (1 - .12 * clamp((c.z - 7) / (ZS - 7)))
    if c.z > ZS - 1.5:                            # 主枝
        rl = (SR * 1.5 * _LIMBR * (1 - .85 * clamp((d - 5) / 38) ** .8) + .15) * (1 - .75 * _ss((t - .9) / .1))   # cp37：主枝粗 ×1.7、收細慢（概念圖主枝約樹幹一半粗）
        if _LIMBR < 1:   # 12/07：從樹幹的股粗慢慢收到主枝粗，不要一刀切
            w_ = _ss((c.z - (ZS - 1.5)) / 5.0)
            rl = rt * (1 - w_) + rl * w_
        return rl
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

BR_PATHS = []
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
    BR_PATHS.append((name, [Vector(q) for q in pts], r0))   # 12/07 樹冠 v2 用：記下每條枝的路徑（不動亂數）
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
if _os.environ.get('GT_CROWN') == '3':   # 12/07 樹冠 v3：小枝少亂轉、分枝多一點（只影響這支腳本讀進來的副本）
    _code = _code.replace("(.16 if level == 0 else .3 if level == 1 else .38)", "(.16 if level == 0 else .16 if level == 1 else .28)")
    _code = _code.replace("kids = {0: 10, 1: 6, 2: 5, 3: 5}[level]", "kids = {0: 10, 1: 9, 2: 7, 3: 6}[level]")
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
# 12/07 樹冠 v2（GT_CROWN=2，z1nnz：枝葉分布不自然、要像楓樹 A）：舊樹冠是幾百團葉各自從枝梢往上冒、再疊補頂，
# 加上中間 8 根直立粗枝，拿掉葉子像掃把頂著一片葉毯。v2：拿掉中間直立枝；舊的補葉團全部不長（亂數照樣消耗，根和廣場不變）；
# 改成沿每條次枝、主枝外段，照黃金角往側面、往外長小枝（跟楓樹 A 一樣），葉子只長在這些小枝的末端
_CROWN2 = _os.environ.get('GT_CROWN', '1') in ('2', '3')
_CROWN3 = _os.environ.get('GT_CROWN') == '3'
if _CROWN2:
    _grow0 = TG['grow']
    TG['grow'] = lambda *a, **k: None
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
if _CROWN2:
    TG['grow'] = _grow0
if _CROWN3:
    # 12/07 v3（z1nnz：樹枝太亂、好噁心）：主枝以外的次枝（亂轉的 branch()）全部拿掉，
    # 只沿五條主枝照黃金角分出側枝，側枝再一層層分細（楓樹 A 的做法），不再另外補
    for _o in [o for o in objs if o.name.startswith(('Br', 'Center', 'Crown', 'Gap'))]:
        objs.remove(_o); bpy.data.objects.remove(_o, do_unlink=True)
    RC = random.Random(1307)
    _ns = 0
    for i, limb in enumerate(LIMBS):
        P = [Vector(q) for q in limb]
        Ltot = sum((P[j + 1] - P[j]).length for j in range(len(P) - 1))
        kids = int(Ltot / 2.6)
        az = RC.uniform(0, 6.283)
        for k in range(kids):
            t = .12 + .85 * (k + RC.uniform(.25, .75)) / kids
            x = t * (len(P) - 1); j = min(len(P) - 2, int(x)); f = x - j
            o = P[j].lerp(P[j + 1], f); tan = (P[j + 1] - P[j]).normalized()
            az += 2.39996 + RC.uniform(-.3, .3)
            side = TG['rotated'](TG['perp'](tan), tan, az)
            rad_out = Vector((o.x, o.y, 0)).normalized()
            if side.dot(rad_out) < -.3:      # 不往樹心長
                side = side - rad_out * 2 * side.dot(rad_out); side.normalize()
            cd = (tan * .55 + side * .85 + Vector((0, 0, .22))).normalized()
            if cd.z < -.2:
                cd.z = -.2; cd.normalize()
            rr = max(.35, min(1.5, strand_r(o, 0) * .38))
            TG['grow'](o, cd, RC.uniform(14, 19) * (1.15 - .45 * t), rr, 1, 130000 + i * 97 + k)
            _ns += 1
        tan = (P[-1] - P[-2]).normalized()
        TG['grow'](P[-1], (tan + Vector((0, 0, .2))).normalized(), 15, .5, 1, 139000 + i)
        _ns += 1
    print('CROWN3 shoots', _ns, flush=True)
elif _CROWN2:
    for _o in [o for o in objs if o.name.startswith(('Center', 'Crown'))]:
        objs.remove(_o); bpy.data.objects.remove(_o, do_unlink=True)
    RC = random.Random(1207)
    _paths = [(n_, p_, r_) for n_, p_, r_ in BR_PATHS if not n_.startswith(('Center', 'Crown'))]
    for i, limb in enumerate(LIMBS):
        _paths.append((f'L{i}', [Vector(q) for q in limb[1:]], strand_r(Vector(limb[2]), 0) * .7))
    _ns = 0
    for pi_, (n_, P, r0) in enumerate(_paths):
        Ltot = sum((P[j + 1] - P[j]).length for j in range(len(P) - 1))
        kids = max(2, int(Ltot / 3.2))
        az = RC.uniform(0, 6.283)
        for k in range(kids):
            t = .3 + .7 * (k + RC.uniform(.2, .8)) / kids
            x = t * (len(P) - 1); j = min(len(P) - 2, int(x)); f = x - j
            o = P[j].lerp(P[j + 1], f); tan = (P[j + 1] - P[j]).normalized()
            az += 2.39996 + RC.uniform(-.35, .35)
            side = TG['rotated'](TG['perp'](tan), tan, az)
            cd = (tan * .6 + side * .8 + Vector((0, 0, .2))).normalized()
            if cd.z < -.25:
                cd.z = -.25; cd.normalize()
            rr = max(.12, min(.5, r0 * (1 - .8 * t) * .5))
            TG['grow'](o, cd, RC.uniform(7, 11) * (1.1 - .3 * t), rr, 1, 70000 + pi_ * 97 + k)
            _ns += 1
        # 枝梢順著往前再長一枝，讓葉團接在枝的盡頭
        tan = (P[-1] - P[-2]).normalized()
        cd = (tan + Vector((0, 0, .25))).normalized()
        TG['grow'](P[-1], cd, RC.uniform(8, 12), max(.12, min(.4, r0 * .25)), 1, 90000 + pi_)
        _ns += 1
    print('CROWN2 paths', len(_paths), 'shoots', _ns, flush=True)
if _os.environ.get('GT_DUMPBR'):   # 12/07：只輸出樹枝骨架（第 0–3 層的點與半徑）給遊戲版葉卡用，然後結束
    import json as _js
    _js.dump([[b[0], [list(map(float, p)) for p in b[1]], [float(r) for r in b[2]]] if b[0] <= 3 else
              [4, [list(map(float, b[1][0])), list(map(float, b[1][len(b[1]) // 2])), list(map(float, b[1][-1]))], [float(b[2][0])]]
              for b in TG['branches']],   # 第 4 層只存起、中、尾三點
             open(_os.environ['GT_DUMPBR'], 'w'))
    print('DUMPBR', len(TG['branches']), flush=True)
    import sys as _sx; _sx.exit(0)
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

# cp51：樹洞改成真的挖——在樹幹表面（射線找到的那一點）把橢圓範圍內的面刪掉，後面放往內凹的暗色洞穴，切口一圈包上樹皮唇
NCUT = int(_os.environ.get('GT_NCUT', 0))   # 11/30 z1nnz「不用挖了，這樣就好」→ 預設不挖，GT_NCUT=2 可開
if NCUT:
    from mathutils.bvhtree import BVHTree as _BVH
    import bmesh as _bm2
    RC = random.Random(5151)
    _cand = [o for o in objs if o.name.startswith(('Strand', 'Fib', 'Core'))]
    _trees = [(o, _BVH.FromPolygons([v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons])) for o in _cand]
    _cav2 = bpy.data.materials.new('Cavity2'); _cav2.use_nodes = True
    _cb = next(n for n in _cav2.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    _cb.inputs['Base Color'].default_value = (.035, .024, .015, 1); _cb.inputs['Roughness'].default_value = 1.0
    _spots = [(-math.pi / 2 - .35, 9.5), (-math.pi / 2 + .55, 13.5), (-math.pi / 2 + 1.4, 7.0)][:NCUT]
    for i, (az, z) in enumerate(_spots):
        az += RC.uniform(-.08, .08); z += RC.uniform(-.6, .6)
        org = Vector((60 * math.cos(az), 60 * math.sin(az), z)); dv = Vector((-math.cos(az), -math.sin(az), 0))
        best = None
        for o, t in _trees:
            h = t.ray_cast(org, dv)
            if h[0] is not None and (best is None or h[3] < best[3]):
                best = h
        if best is None:
            print('CUT miss', i); continue
        P = best[0]; n = Vector((-dv.x, -dv.y, 0))   # cp52：法線只用徑向（混命中法線會讓洞斜著開）
        tg = Vector((0, 0, 1)).cross(n).normalized(); up = n.cross(tg).normalized()
        hr = RC.uniform(.95, 1.25); ht = hr * RC.uniform(1.6, 2.0); dep = 3.0
        ncut = 0
        for o in _cand:
            # cp52：不另外套環（像輪胎）→ 切口外 1.0–1.5 倍那圈樹皮本身往洞裡捲進去（像樹皮包著傷口長）
            bm = _bm2.new(); bm.from_mesh(o.data)
            def _er(v):
                d = v - P
                return math.sqrt((d.dot(tg) / hr) ** 2 + (d.dot(up) / ht) ** 2), d.dot(n)
            kill = []
            for f in bm.faces:
                r_, dn = _er(f.calc_center_median())
                if r_ < 1 and abs(dn) < dep:
                    kill.append(f)
            for v in bm.verts:
                r_, dn = _er(v.co)
                if 1 <= r_ < 1.55 and abs(dn) < dep:
                    w = _ss((1.55 - r_) / .55)
                    d = v.co - P; inward = -(d - n * d.dot(n)).normalized()
                    v.co += -n * .9 * w * w + inward * .25 * w
            if kill:
                _bm2.ops.delete(bm, geom=kill, context='FACES'); ncut += len(kill)
                # cp53：切口邊緣鋸齒 → 邊界點對齊到橢圓上、再往洞裡多壓一點，鋸齒藏進陰影
                for v in bm.verts:
                    if v.is_boundary:
                        r_, dn = _er(v.co)
                        if r_ < 1.6 and abs(dn) < dep:
                            d = v.co - P; a_ = d.dot(tg) / hr; b_ = d.dot(up) / ht; k_ = 1.0 / max(r_, 1e-3)
                            v.co = P + tg * hr * a_ * k_ + up * ht * b_ * k_ + n * (min(dn, 0) - 1.1)
            bm.to_mesh(o.data); bm.free()
        # 洞穴：半個橢球往內凹
        bm = _bm2.new(); NA, NB = 20, 7; rows = []
        for b in range(NB + 1):
            ph = (math.pi / 2) * b / NB; row = []
            for a_ in range(NA):
                th = 2 * math.pi * a_ / NA
                q = P - n * .7 + tg * hr * 1.05 * math.cos(th) * math.cos(ph) + up * ht * 1.02 * math.sin(th) * math.cos(ph) - n * 2.0 * math.sin(ph)
                q += n * (fb(q, 1.3, 2) - .5) * .35
                row.append(bm.verts.new(q))
            rows.append(row)
        for b in range(NB):
            for a_ in range(NA):
                bm.faces.new((rows[b][a_], rows[b + 1][a_], rows[b + 1][(a_ + 1) % NA], rows[b][(a_ + 1) % NA]))
        me = bpy.data.meshes.new(f'Cut{i}'); bm.to_mesh(me); bm.free()
        for pl in me.polygons: pl.use_smooth = True
        co = bpy.data.objects.new(f'Cut{i}', me); bpy.context.scene.collection.objects.link(co); me.materials.append(_cav2)
        print('CP51 CUT', i, 'faces', ncut, 'P', tuple(round(c, 1) for c in P))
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

_PRE_PZ = set(o.name for o in bpy.data.objects)   # 12/01：廣場整套搬進村子用（GT_PLAZAONLY）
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

# 正面石階（往 -y）——11/30 z1nnz「沒有看到階梯」：改成 4 級、每級踏面 0.42 m、整段往外突出 1.7 m，兩側階梯形擋牆
_NS, _TR = 4, .42
_wall_in = -(PZ_R - .2)
for k in range(_NS):
    top = PZ_H * (k + 1) / _NS + (.03 if k == _NS - 1 else 0)
    y_front = -(PZ_R + .25 + (_NS - 1 - k) * _TR)
    x = -STEP_HW
    while x < STEP_HW - .05:
        ln = min(RS.uniform(.9, 1.5), STEP_HW - x)
        if STEP_HW - x - ln < .5:
            ln = STEP_HW - x
        _block(x + ln / 2, (y_front + _wall_in) / 2, -.25, top + RS.uniform(-.012, .012), ln - .04, _wall_in - y_front, front, flat=True)
        x += ln
for sx in (-1, 1):
    for lv in range(_NS):
        top = PZ_H * (lv + 1) / _NS + .12
        y_front = -(PZ_R + .25 + (_NS - 1 - lv) * _TR) - .05
        _block(sx * (STEP_HW + .32), (y_front + _wall_in) / 2, -.25, top, .6, _wall_in - y_front, front)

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
if _os.environ.get('GT_WALL2', '1') == '1':   # cp82：近看石牆像枕頭（圓角太大、表面太平）→ 圓角縮小、加表面起伏、用有紋理的牆石材質
    bv.width = .025; bv.segments = 2
    _wsd = wall.modifiers.new('sub', 'SUBSURF'); _wsd.levels = 1; _wsd.render_levels = 2
    _wtx = bpy.data.textures.new('WallBump', 'CLOUDS'); _wtx.noise_scale = .12; _wtx.noise_depth = 4
    _wds = wall.modifiers.new('disp', 'DISPLACE'); _wds.texture = _wtx; _wds.strength = .09; _wds.mid_level = .5
    _wm = smat.copy(); _wm.name = 'PZ_WallStone'
    _WN, _WL = _wm.node_tree.nodes, _wm.node_tree.links
    for _n in _WN:
        if _n.type == 'TEX_NOISE' and abs(_n.inputs['Scale'].default_value - 14) < 1e-3:
            _n.inputs['Scale'].default_value = 28; _n.inputs['Detail'].default_value = 14
        if _n.type == 'BUMP':
            _n.inputs['Strength'].default_value = .9
    wall_me.materials[0] = _wm
    for _pl in wall_me.polygons:
        _pl.use_smooth = True
    print('CP82 WALL')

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
        inner = math.hypot(cx, cy) < PZ_R + .45 or (abs(cx) < STEP_HW + .7 and -(PZ_R + 1.6) < cy < 0)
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
if _os.environ.get('GT_PAVE2', '1') == '1':
    # cp59：概念圖是大小不一的不規則石板（不是一排排長方塊）、暖米灰、縫寬長草，鋪到民居前 → Voronoi 切塊重做
    bmp.free(); bmp = _bm.new(); CRACKS.clear()
    RV2 = random.Random(5959); SP = .62; RAD = 36.0   # cp72：新鏡頭近景石板太大像盤子 → 縮小（概念圖約 0.4–0.7 m）
    pts = {}
    n = int(RAD / SP) + 2
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            sz = 1.0 if RV2.random() > .18 else 1.6          # 偶爾一塊大石板
            pts[(i, j)] = (i * SP + RV2.uniform(-.38, .38) * SP, j * SP + RV2.uniform(-.38, .38) * SP, sz)

    def _clip(poly, a, b, c):   # 留 a*x+b*y <= c
        out = []
        for k in range(len(poly)):
            p0, p1 = poly[k], poly[(k + 1) % len(poly)]
            d0, d1 = a * p0[0] + b * p0[1] - c, a * p1[0] + b * p1[1] - c
            if d0 <= 0:
                out.append(p0)
            if d0 * d1 < 0:
                t = d0 / (d0 - d1); out.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
        return out
    nst = 0
    for (i, j), (px, py, sz) in pts.items():
        dc = math.hypot(px, py)
        if dc > RAD or dc < PZ_R + .45 or (abs(px) < STEP_HW + .7 and -(PZ_R + 1.6) < py < 0):
            continue
        poly = [(px - 2, py - 2), (px + 2, py - 2), (px + 2, py + 2), (px - 2, py + 2)]
        for di in range(-2, 3):
            for dj in range(-2, 3):
                if (di, dj) == (0, 0) or (i + di, j + dj) not in pts:
                    continue
                qx, qy, qs = pts[(i + di, j + dj)]
                w = sz * sz / (sz * sz + qs * qs) * 2      # 加權：大石板往外推
                a, b = qx - px, qy - py; mx, my = px + a * w * .5, py + b * w * .5
                poly = _clip(poly, a, b, a * mx + b * my)
                if len(poly) < 3:
                    break
        if len(poly) < 3:
            continue
        for _it in range(1):   # cp61 兩次 .25 磨成踏腳石 → cp63 只磨一次、只切角 12%
            _np2 = []
            for k in range(len(poly)):
                a_, b_ = poly[k], poly[(k + 1) % len(poly)]
                _np2 += [(a_[0] * .88 + b_[0] * .12, a_[1] * .88 + b_[1] * .12), (a_[0] * .12 + b_[0] * .88, a_[1] * .12 + b_[1] * .88)]
            poly = _np2
        cx = sum(q[0] for q in poly) / len(poly); cy = sum(q[1] for q in poly) / len(poly)
        gap = RV2.uniform(.012, .028)   # cp61：縫窄一點
        sh = []
        for q in poly:
            dx_, dy_ = q[0] - cx, q[1] - cy; L_ = math.hypot(dx_, dy_) or 1
            f = max(0, (L_ - gap) / L_)
            sh.append((cx + dx_ * f, cy + dy_ * f))
        tz = (RV2.uniform(-.008, .008), RV2.uniform(-.008, .008)); top = .03 + RV2.uniform(-.008, .008)
        vt = [bmp.verts.new((x, y, _ghs(x, y) + top + tz[0] * (x - cx) + tz[1] * (y - cy))) for x, y in sh]
        vb = [bmp.verts.new((x, y, _ghs(x, y) - .12)) for x, y in sh]
        try:
            bmp.faces.new(vt)
            for k in range(len(sh)):
                k2 = (k + 1) % len(sh); bmp.faces.new((vt[k2], vt[k], vb[k], vb[k2]))
        except ValueError:
            continue
        for k in range(len(sh)):
            x0, y0 = sh[k]; x1, y1 = sh[(k + 1) % len(sh)]
            ln = math.hypot(x1 - x0, y1 - y0)
            CRACKS.append(((x0 + x1) / 2, (y0 + y1) / 2, ln, 'x' if abs(x1 - x0) > abs(y1 - y0) else 'y'))
        nst += 1
    CRACKS[:] = CRACKS[::2]
    # 暖米灰石材（每塊略不同：物件座標大尺度雜訊＋細斑），只給地面用，不動牆
    smat = bpy.data.materials.new('PZ_Flagstone'); smat.use_nodes = True
    _N2, _L2 = smat.node_tree.nodes, smat.node_tree.links; _b2 = next(n for n in _N2 if n.type == 'BSDF_PRINCIPLED')
    _tc2 = _N2.new('ShaderNodeTexCoord')
    _vo2 = _N2.new('ShaderNodeTexVoronoi'); _vo2.inputs['Scale'].default_value = 1.25; _L2.new(_tc2.outputs['Object'], _vo2.inputs['Vector'])
    _sp2 = _N2.new('ShaderNodeSeparateColor'); _L2.new(_vo2.outputs['Color'], _sp2.inputs[0])
    _r2 = _N2.new('ShaderNodeValToRGB'); _r2.color_ramp.elements[0].color = (.11, .095, .075, 1); _r2.color_ramp.elements[1].color = (.27, .23, .175, 1)   # cp72／cp76：再暗、暖
    _L2.new(_sp2.outputs[0], _r2.inputs[0])
    _nz2 = _N2.new('ShaderNodeTexNoise'); _nz2.inputs['Scale'].default_value = 9; _nz2.inputs['Detail'].default_value = 10
    _L2.new(_tc2.outputs['Object'], _nz2.inputs['Vector'])
    _rr2 = _N2.new('ShaderNodeValToRGB'); _rr2.color_ramp.elements[0].color = (.78, .76, .72, 1); _rr2.color_ramp.elements[1].color = (1.08, 1.05, 1.0, 1)
    _L2.new(_nz2.outputs['Fac'], _rr2.inputs[0])
    _m2 = _N2.new('ShaderNodeMixRGB'); _m2.blend_type = 'MULTIPLY'; _m2.inputs[0].default_value = 1
    _L2.new(_r2.outputs[0], _m2.inputs[1]); _L2.new(_rr2.outputs[0], _m2.inputs[2])
    _mo2 = _N2.new('ShaderNodeTexNoise'); _mo2.inputs['Scale'].default_value = 2.5; _mo2.inputs['Detail'].default_value = 8
    _L2.new(_tc2.outputs['Object'], _mo2.inputs['Vector'])
    _mr2 = _N2.new('ShaderNodeValToRGB'); _mr2.color_ramp.elements[0].position = .62; _mr2.color_ramp.elements[1].position = .75
    _L2.new(_mo2.outputs['Fac'], _mr2.inputs[0])
    _mx2 = _N2.new('ShaderNodeMixRGB'); _mx2.inputs[2].default_value = (.09, .11, .04, 1)
    _L2.new(_mr2.outputs[0], _mx2.inputs[0]); _L2.new(_m2.outputs[0], _mx2.inputs[1]); _L2.new(_mx2.outputs[0], _b2.inputs['Base Color'])
    _bn2 = _N2.new('ShaderNodeTexNoise'); _bn2.inputs['Scale'].default_value = 22; _bn2.inputs['Detail'].default_value = 12
    _L2.new(_tc2.outputs['Object'], _bn2.inputs['Vector'])
    _bb2 = _N2.new('ShaderNodeBump'); _bb2.inputs['Strength'].default_value = .5; _L2.new(_bn2.outputs['Fac'], _bb2.inputs['Height']); _L2.new(_bb2.outputs[0], _b2.inputs['Normal'])
    _b2.inputs['Roughness'].default_value = .88
    print('CP59 FLAGSTONES', nst)
pave_me = bpy.data.meshes.new('PZ_Paving')
bmp.to_mesh(pave_me)
bmp.free()
pave = bpy.data.objects.new('PZ_Paving', pave_me)
sc.collection.objects.link(pave)
pave_me.materials.append(smat)
pb = pave.modifiers.new('bevel', 'BEVEL')
pb.width = .045 if _os.environ.get('GT_PAVE2', '1') == '1' else .02   # cp76：石板邊磨圓（近景邊太利）
pb.segments = 3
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
    if RG.random() > p * (.28 if _os.environ.get('GT_PAVE2', '1') == '1' else 1):   # cp81：不規則石板縫多很多 → 草按比例減少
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
    SPOTS = [(-4.6, -(PZ_R + 2.9), 0), (-8.2, -(PZ_R + 1.9), -.36), (4.6, -(PZ_R + 2.9), 0), (8.2, -(PZ_R + 1.9), .36)]   # 11/30：石椅放大後往外移   # cp19：往前移，離牆遠一點、像概念圖
    for ang in (.5, 1.4, 2.3, -2.6):
        rr_b = PZ_R + 1.75
        SPOTS.append((rr_b * math.cos(ang), rr_b * math.sin(ang), ang + math.pi / 2))
    for bx, by, rot in SPOTS:
        for o in parts:
            c = o.copy(); c.data = o.data
            sc.collection.objects.link(c)
            lx, ly, lz = o.location
            lx, ly, lz = lx * 1.38, ly * 1.35, lz * 1.12
            c.location = (bx + lx * math.cos(rot) - ly * math.sin(rot), by + lx * math.sin(rot) + ly * math.cos(rot), _ghs(bx, by) + .035 + lz)
            c.rotation_euler = (0, 0, rot + o.rotation_euler.z)
            c.scale = (1.38, 1.35, 1.12)   # 11/30 z1nnz「椅子也太小了」：1.78 m → 2.45 m 長、座高約 0.53 m
        nb += 1
    print('BENCHES', nb)
else:
    print('NO BENCH FILE')
print('PZ01 BUILT', len(wall_me.polygons))

hmat = bpy.data.materials.new('Human')
hmat.use_nodes = True
next(n for n in hmat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.75, .72, .66, 1)
for hx, hy in ([] if _os.environ.get('GT_NOHUMAN', '1') == '1' else [(11.5, -27), (12.5, -27.4), (13.6, -27.1)]):   # cp8：人站到石階前的地上（cp81：預設拿掉比例尺）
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


# A1 cp54：周圍場景第一步——把 main 上已有的民居（Josh 的 village-houses-b）圍著廣場擺，正面朝樹（概念圖 3 背景是白牆黑瓦民居）
A1D = 'D:/chengtian/4-素材與快取/a1-scene/assets/'
if _os.environ.get('GT_A1', '1') == '1' and _os.path.isdir(A1D):
    # cp62：z1nnz「每個房子都不一樣」→ 8 款各用一次（VH01–03 + VL01–05），不再重複；匯入時只留 LOD0（之前三個 LOD 疊在一起）
    # 11/30 晚：VH01 在 Blender 裡（glb、fbx 都一樣）一樓與正面整片白、看不到門窗；換 Stone 材質無效（白色來自 Main 灰泥區，疑 UV）→ 先不用，交給 Josh 查；7 棟各不同
    _HOUSES = [('VL04_DiligentFamilyHouse_v001', -25, -9), ('VH03_NarrowCottage_v001', -27, 3), 
               ('VL02_MovedInHouse_v001', -14, 27), ('VH02_LCourtyardHouse_v001', 8, 31), ('VL05_ElderlyCoupleHouse_v001', 21, 22),
               ('VL01_LongEmptyHouse_v001', 27, 4), ('VL03_HalfCollapsedHouse_v001', 25, -12)]
    if _os.environ.get('GT_NOHOUSES'):   # 12/01：村子裡房子另外放
        _HOUSES = []
    _HFRONT = {}   # 模型正面不是 -Y 的房子：額外轉角
    _HSTONE = bpy.data.materials.new('A1_HouseStone'); _HSTONE.use_nodes = True
    _hN, _hL = _HSTONE.node_tree.nodes, _HSTONE.node_tree.links; _hb = next(n for n in _hN if n.type == 'BSDF_PRINCIPLED')
    _htc = _hN.new('ShaderNodeTexCoord'); _hmp = _hN.new('ShaderNodeMapping'); _hmp.inputs['Scale'].default_value = (3.2, 3.2, 4.2)
    _hL.new(_htc.outputs['Object'], _hmp.inputs['Vector'])
    _hv = _hN.new('ShaderNodeTexVoronoi'); _hL.new(_hmp.outputs['Vector'], _hv.inputs['Vector'])
    _hve = _hN.new('ShaderNodeTexVoronoi'); _hve.feature = 'DISTANCE_TO_EDGE'; _hL.new(_hmp.outputs['Vector'], _hve.inputs['Vector'])
    _hsp = _hN.new('ShaderNodeSeparateColor'); _hL.new(_hv.outputs['Color'], _hsp.inputs[0])
    _hr = _hN.new('ShaderNodeValToRGB'); _hr.color_ramp.elements[0].color = (.16, .15, .13, 1); _hr.color_ramp.elements[1].color = (.36, .34, .30, 1); _hL.new(_hsp.outputs[0], _hr.inputs[0])
    _hg = _hN.new('ShaderNodeMapRange'); _hg.inputs['From Max'].default_value = .06; _hL.new(_hve.outputs['Distance'], _hg.inputs['Value'])
    _hm = _hN.new('ShaderNodeMixRGB'); _hm.blend_type = 'MULTIPLY'; _hm.inputs[0].default_value = 1
    _hgc = _hN.new('ShaderNodeValToRGB'); _hgc.color_ramp.elements[0].color = (.25, .23, .2, 1); _hL.new(_hg.outputs[0], _hgc.inputs[0])
    _hL.new(_hr.outputs[0], _hm.inputs[1]); _hL.new(_hgc.outputs[0], _hm.inputs[2]); _hL.new(_hm.outputs[0], _hb.inputs['Base Color'])
    _hbp = _hN.new('ShaderNodeBump'); _hbp.inputs['Strength'].default_value = .8; _hL.new(_hg.outputs[0], _hbp.inputs['Height']); _hL.new(_hbp.outputs[0], _hb.inputs['Normal'])
    _hb.inputs['Roughness'].default_value = .9
    for _nm, _x, _y in _HOUSES:
        _before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=A1D + _nm + '.glb')
        _new = [o for o in bpy.data.objects if o not in _before]
        for _o in [o for o in _new if ('LOD1' in o.name or 'LOD2' in o.name or o.name.startswith('UCX'))]:
            _new.remove(_o); bpy.data.objects.remove(_o, do_unlink=True)
        for _o in _new:   # cp88：Stone 材質 → 程序亂石（灰褐石塊＋深色灰縫＋苔斑）
            if _o.type == 'MESH':
                for _i, _ms in enumerate(_o.material_slots):
                    if _ms.material and 'Stone' in _ms.material.name:
                        _o.material_slots[_i].material = _HSTONE
        _roots = [o for o in _new if o.parent is None]
        _e = bpy.data.objects.new('A1_' + _nm, None); bpy.context.scene.collection.objects.link(_e)
        for _o in _roots:
            _o.parent = _e
        _e.location = (_x, _y, 0)
        _e.rotation_euler = (0, 0, math.atan2(-_y, -_x) + math.pi / 2 + _HFRONT.get(_nm, 0))   # 模型正面朝 -Y（VL 四面檢查確認）；VH 例外見 _HFRONT
        bpy.context.view_layer.update()
        _ms = [o for o in _new if o.type == 'MESH']
        _zs = [(o.matrix_world @ Vector(c)).z for o in _ms for c in o.bound_box]
        _xs = [(o.matrix_world @ Vector(c)).x for o in _ms for c in o.bound_box]
        print('A1 HOUSE', _nm, 'h', round(max(_zs) - min(_zs), 1), 'w', round(max(_xs) - min(_xs), 1), 'zmin', round(min(_zs), 2))

    # cp56：布篷攤 MS01（核心組自己做，a1-scene/ms01_stall.py，三種布色）——左右兩排從鏡頭前往樹後退，加後排幾攤
    _ST = [(-6.4, -24.6, 90), (-7.2, -20.6, 88), (5.6, -24.6, -90), (6.4, -20.6, -92),   # cp69：往鏡頭延伸兩攤（概念圖攤位框住畫面兩側）
           (-8.0, -16.5, 90), (-9.2, -12.6, 88), (-10.4, -8.7, 92), (-11.6, -4.8, 86), (-12.8, -.9, 90),
           (7.2, -16.5, -90), (8.4, -12.6, -92), (9.6, -8.7, -88), (10.8, -4.8, -90), (12.0, -.9, -91),
           (-9.5, 13.5, 0), (-5.6, 15.0, 0), (6.2, 15.0, 0), (10.2, 13.2, 0)]
    for k, (_x, _y, _r) in enumerate(_ST):
        _f = A1D + f'../MS01_ClothStall_v{min(k, 16)}.blend'   # cp79：每攤一款不同的布篷攤（v0–v16）   # cp57：glb 沒帶程序材質（攤子全白）→ 直接讀 .blend
        if k == len(_ST) - 1 and _os.path.exists(A1D + 'PR06_MarketProp_v001.glb'):   # cp79：木棚攤只用一攤（不重複）   # cp78：後排 4 攤換 Codex 的木棚攤 PR06（造型有變化）
            _b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=A1D + 'PR06_MarketProp_v001.glb')
            _new = [o for o in bpy.data.objects if o not in _b0]
            for _o in [o for o in _new if 'LOD1' in o.name]:
                _new.remove(_o); bpy.data.objects.remove(_o, do_unlink=True)
            for _o in _new:
                if _o.parent is None:
                    _o.rotation_euler.z += math.pi   # PR06 正面是 +Y，MS01 是 -Y → 模型本身轉 180°，貨物座標不變
        else:
            if not _os.path.exists(_f):
                continue
            with bpy.data.libraries.load(_f, link=False) as (_src, _dst):
                _dst.objects = list(_src.objects)
            _new = [o for o in _dst.objects if o is not None]
            for _o in _new:
                bpy.context.scene.collection.objects.link(_o)
        _e = bpy.data.objects.new(f'A1_Stall{k}', None); bpy.context.scene.collection.objects.link(_e)
        for _o in _new:
            if _o.parent is None:
                _o.parent = _e
        _e.location = (_x, _y, 0); _e.rotation_euler = (0, 0, math.radians(_r))
    print('A1 STALLS', len(_ST))
    # cp58：攤上貨物（a1-scene/a1_goods.py：豆篩、麻袋、MS04 藥草竹架）＋ main 上的陶甕、竹籃
    _GB = A1D + '../a1_goods.blend'
    _GR = random.Random(5858)

    def _app(prefix):
        with bpy.data.libraries.load(_GB, link=False) as (_src, _dst):
            _dst.objects = [n for n in _src.objects if n == prefix or n.startswith(prefix + '_')]
        _ob = [o for o in _dst.objects if o is not None]
        for _o in _ob:
            bpy.context.scene.collection.objects.link(_o)
        return next(o for o in _ob if o.parent is None)

    def _glb(fn):
        _b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=A1D + fn)
        _n = [o for o in bpy.data.objects if o not in _b]
        for _o in [o for o in _n if ('LOD1' in o.name or 'LOD2' in o.name or o.name.startswith('UCX'))]:
            _n.remove(_o); bpy.data.objects.remove(_o, do_unlink=True)
        _e = bpy.data.objects.new('A1_' + fn, None); bpy.context.scene.collection.objects.link(_e)
        for _o in _n:
            if _o.parent is None:
                _o.parent = _e
        return _e

    _TR = ['Goods_Tray_red', 'Goods_Tray_soy', 'Goods_Tray_chili', 'Goods_Tray_grain']
    _SK = ['Goods_Sack_grain0', 'Goods_Sack_soy1', 'Goods_Sack_red2', 'Goods_Sack_grain3']
    _JAR = [f for f in ('B06_CeramicWaterJar.glb', 'TE04_Basket_v001.glb', 'herb-basket-v13.glb') if _os.path.exists(A1D + f)]
    _ng = 0
    # cp79：z1nnz「每個都要有不一樣的特色」→ 每攤一個主題（賣的東西不同），Codex 的 PR07–PR10 到了就自動用上
    def _put(obj, x, y, z, rz=None, sc=1.0, rx=0.0):
        nonlocal_ng[0] += 1
        obj.parent = _st; obj.location = (x, y, z); obj.rotation_euler = (rx, 0, _GR.uniform(0, 6.28) if rz is None else rz); obj.scale = (sc, sc, sc)
        return obj
    nonlocal_ng = [0]
    _GFL = []   # 前景野花叢的中心點
    _has = lambda f: _os.path.exists(A1D + f)
    _TH = ['grain', 'pottery', 'baskets', 'herbs', 'chili', 'medicine', 'veg', 'cloth', 'tea', 'sundry',
           'beans', 'sorting', 'freshherb', 'sacks', 'redbean', 'mixed', 'soy', 'wholesale']
    _TOP = lambda k: .87 if bpy.data.objects.get(f'A1_Stall{k}') and any('PR06' in c.name for c in bpy.data.objects[f'A1_Stall{k}'].children_recursive) else .80
    if _os.path.exists(_GB):
        for k in range(len(_ST)):
            _st = bpy.data.objects.get(f'A1_Stall{k}')
            if _st is None:
                continue
            _st.location.x += _GR.uniform(-.25, .25); _st.location.y += _GR.uniform(-.3, .3); _st.rotation_euler.z += math.radians(_GR.uniform(-5, 5))   # cp77：攤位不要排太整齊
            th = _TH[k % len(_TH)]; tz = _TOP(k)
            def trays(kinds, n=3, stack=.4):
                for j, lx in enumerate([-.55, 0, .55][:n]):
                    _put(_app('Goods_Tray_' + _GR.choice(kinds)), lx + _GR.uniform(-.05, .05), -.1 + _GR.uniform(-.1, .1), tz)
                    if _GR.random() < stack:
                        _put(_app('Goods_Tray_' + _GR.choice(kinds)), lx, -.1, tz + .07, sc=.85)
            def sacks(kinds, n=2):
                for lx in [-.75, .7, 0][:n]:
                    _put(_app(_GR.choice([x for x in _SK if any(kd in x for kd in kinds)] or _SK)), lx + _GR.uniform(-.1, .1), -1.05 + _GR.uniform(-.1, .1), 0)
            def glbs(fn, pos, sc=1.0, rx=0.0):
                if _has(fn):
                    for (x, y, z) in pos:
                        _put(_glb(fn), x, y, z, sc=sc, rx=rx)
            if th == 'grain':
                trays(['grain', 'soy']); sacks(['grain', 'soy'], 3)
            elif th == 'pottery':
                glbs('PR03_MarketProp_v002.glb', [(-.5, -.1, tz), (.55, -.1, tz)], .7); glbs('PR03_MarketProp_v002.glb', [(-1.0, -1.1, 0), (.9, -1.0, 0)])
                glbs('B06_CeramicWaterJar.glb', [(0, -.1, .24)], .8)
            elif th == 'baskets':
                glbs('PR04_MarketProp_v002.glb', [(-.5, -.1, tz), (.4, -.1, tz), (1.2, -1.0, 0)]); glbs('PR02_MarketProp_v002.glb', [(.5, -.62, .05)], rx=math.radians(-72))
                glbs('TE04_Basket_v001.glb', [(-.6, -.85, 1.55), (.3, -.85, 1.5)], .7)
            elif th == 'herbs':
                trays(['soy', 'grain'], 2); _put(_app('MS04_HerbRack'), 1.55, -.2, 0, rz=math.pi / 2)
            elif th == 'chili':
                trays(['chili'], 3, .6); sacks(['red'], 1); _put(_app('MS04_HerbRack'), -1.55, -.2, 0, rz=math.pi / 2)
            elif th == 'medicine':
                glbs('B05_HerbDrawerCabinet.glb', [(0, .45, 0)]); glbs('B11_BambooRecipeStand.glb', [(-.6, -.1, tz)], .8); trays(['grain'], 1)
            elif th == 'veg' and _has('PR07_MarketProp_v002.glb'):
                glbs('PR07_MarketProp_v002.glb', [(-.3, -.1, tz)], .9); glbs('PR04_MarketProp_v002.glb', [(.6, -.1, tz), (-.9, -1.0, 0)], .9); sacks(['grain'], 1)
            elif th == 'cloth' and _has('PR08_MarketProp_v001.glb'):
                glbs('PR08_MarketProp_v001.glb', [(0, -.1, tz)], 1.1); glbs('PR08_MarketProp_v001.glb', [(0, -.1, .24)], .9)
            elif th == 'tea' and _has('PR09_MarketProp_v001.glb'):
                glbs('PR09_MarketProp_v001.glb', [(0, -.1, tz)], 1.0); glbs('PR03_MarketProp_v002.glb', [(1.0, -1.0, 0)], .8)
            elif th == 'sundry' and _has('PR10_MarketProp_v002.glb'):
                glbs('PR10_MarketProp_v002.glb', [(.2, -1.1, 0)], .9); trays(['soy', 'grain'], 2); glbs('B06_CeramicWaterJar.glb', [(-.9, -1.0, 0)])
            elif th == 'beans':
                trays(['red', 'soy']); sacks(['red', 'soy'], 2)
            elif th == 'sorting':
                glbs('B04_BambooSortingTrays.glb', [(0, -.1, tz)]); glbs('B08_VentilatedDryingBasket.glb', [(1.0, -.9, 0)])
            elif th == 'freshherb':
                glbs('herb-basket-v13.glb', [(-.45, -.1, tz), (.45, -.1, tz), (0, -.9, 0)]); _put(_app('MS04_HerbRack'), 1.55, -.2, 0, rz=math.pi / 2)
            elif th == 'sacks':
                sacks(['grain', 'soy', 'red'], 3); trays(['grain'], 1)
            elif th == 'redbean':
                trays(['red'], 3, .7)
            elif th == 'soy':
                trays(['soy'], 3, .7); sacks(['soy'], 1)
            elif th == 'wholesale':
                sacks(['grain', 'soy', 'red'], 3); glbs('PR03_MarketProp_v002.glb', [(1.1, -.9, 0)])
            else:   # mixed（或 Codex 貨物還沒到的主題先放雜貨）
                trays(['red', 'soy', 'chili', 'grain'], 3); glbs('TE04_Basket_v001.glb', [(0, -.85, 1.5)], .7)
            print('A1 STALL THEME', k, th)
    _ng = nonlocal_ng[0]
    # cp84：Codex 第四批——紫花藤蔓爬上四棟房子的正面牆角、獨輪手推車兩台（廣場邊）
    if _has('PR14_SceneProp_v001.glb'):
        for _hn, _dx in (('VL04_DiligentFamilyHouse_v001', -3.0), ('VL02_MovedInHouse_v001', 3.8), ('VL05_ElderlyCoupleHouse_v001', -3.6), ('VH03_NarrowCottage_v001', 2.6)):
            _he = bpy.data.objects.get('A1_' + _hn)
            if _he is None:
                print('A1 VINE MISSING', _hn); continue
            _v = _glb('PR14_SceneProp_v001.glb')
            _ms = [c for c in _he.children_recursive if c.type == 'MESH']
            _ys = [(_he.matrix_world.inverted() @ (c.matrix_world @ Vector(b))).y for c in _ms for b in c.bound_box]
            _v.parent = _he; _v.location = (_dx, min(_ys) - .02, 0); _v.rotation_euler = (0, 0, 0); _v.scale = (1.5, 1.5, 1.5)   # 正面 -Y，藤背面（+Y）貼牆
            nonlocal_ng[0] += 1
            print('A1 VINE', _hn, round(min(_ys), 2), [c.name[:20] for c in _v.children][:3])
    if _has('PR12_SceneProp_v002.glb'):   # cp88：Codex 石井 v002，廣場右後角
        _w = _glb('PR12_SceneProp_v002.glb'); _w.location = (17.5, 14.0, 0); _w.rotation_euler.z = 2.4; nonlocal_ng[0] += 1
    if _has('PR13_SceneProp_v003.glb'):   # cp90：Codex 苔大石 v003，主鏡頭左前景（概念圖左下角）
        _rk = _glb('PR13_SceneProp_v003.glb'); _rk.location = (-5.6, -25.0, -.15); _rk.rotation_euler.z = .5; _rk.scale = (1.3, 1.3, 1.3); nonlocal_ng[0] += 1
        _GFL.append((-5.6, -25.0))
    if _has('PR11_SceneProp_v001.glb'):
        for (_x, _y, _r) in ((-13.5, -9.5, 2.2), (14.2, 5.5, -1.0)):
            _c = _glb('PR11_SceneProp_v001.glb'); _c.location = (_x, _y, 0); _c.rotation_euler.z = _r; nonlocal_ng[0] += 1
    _ng = nonlocal_ng[0]
    print('A1 GOODS', _ng)
    # cp64：竹林（a1-scene/a1_bamboo.py，4 款竹叢）——房子後面一圈，共用網格複製
    _BB = A1D + '../a1_bamboo.blend'
    if _os.path.exists(_BB):
        with bpy.data.libraries.load(_BB, link=False) as (_src, _dst):
            _dst.objects = list(_src.objects)
        _cl = [o for o in _dst.objects if o is not None and o.parent is None and o.name.startswith('Bamboo_Clump')]
        _BR = random.Random(6464); _nb = 0
        for k in range(64):   # cp65：兩圈、更密
            a = math.radians(-35 + 250 * (k % 32) / 31 + _BR.uniform(-4, 4))   # 後半圈＋兩側（鏡頭在 -Y，前面不放）
            a = math.pi / 2 + (a - math.radians(90))
            rr = _BR.uniform(35, 42) if k < 32 else _BR.uniform(44, 54)
            x, y = rr * math.cos(a), rr * math.sin(a)
            if y < -14:
                continue
            src = _BR.choice(_cl)
            e = bpy.data.objects.new(f'A1_Bamboo{k}', None); bpy.context.scene.collection.objects.link(e)
            for ch in src.children:
                c2 = ch.copy(); bpy.context.scene.collection.objects.link(c2); c2.parent = e
            e.location = (x, y, 0); e.rotation_euler.z = _BR.uniform(0, 6.28); s_ = _BR.uniform(.9, 1.25); e.scale = (s_, s_, s_)
            _nb += 1
        print('A1 BAMBOO', _nb)
    # cp74：花草——樹台牆腳一圈、攤位邊：小白花、紫花、雜草叢（概念圖台基與左下角）
    if _os.environ.get('GT_FLOWERS', '1') == '1':
        import bmesh as _bmF
        RFL = random.Random(7474)
        def _fmat(n, c):
            m = bpy.data.materials.new(n); m.use_nodes = True
            b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .6
            try:
                b.inputs['Subsurface Weight'].default_value = .2
            except KeyError:
                pass
            return m
        _MG = _fmat('A1_Weed', (.10, .17, .04)); _MW = _fmat('A1_FlowerWhite', (.85, .84, .78)); _MP = _fmat('A1_FlowerPurple', (.38, .22, .55)); _MY = _fmat('A1_FlowerYellow', (.85, .66, .15))
        bg_, bw_, bp_, by_ = _bmF.new(), _bmF.new(), _bmF.new(), _bmF.new()
        def _tuft(cx, cy, cz, h, nflow, fb_):
            for k in range(RFL.randint(10, 18)):   # 草葉
                a = RFL.uniform(0, 6.28); lean = RFL.uniform(.1, .5)
                d = Vector((math.cos(a) * lean, math.sin(a) * lean, 1)).normalized()
                sd = Vector((-math.sin(a), math.cos(a), 0)) * RFL.uniform(.006, .012)
                b0 = Vector((cx + RFL.uniform(-.06, .06), cy + RFL.uniform(-.06, .06), cz))
                hh = h * RFL.uniform(.5, 1.0)
                vs = [bg_.verts.new(b0 - sd), bg_.verts.new(b0 + sd), bg_.verts.new(b0 + d * hh + Vector((0, 0, -.2 * hh * lean)))]
                bg_.faces.new(vs)
            for k in range(nflow):   # 花：細莖＋五瓣小花
                b0 = Vector((cx + RFL.uniform(-.1, .1), cy + RFL.uniform(-.1, .1), cz)); top = b0 + Vector((RFL.uniform(-.04, .04), RFL.uniform(-.04, .04), h * RFL.uniform(.7, 1.3)))
                bg_.faces.new([bg_.verts.new(b0 + Vector((.003, 0, 0))), bg_.verts.new(b0 - Vector((.003, 0, 0))), bg_.verts.new(top)])
                r = RFL.uniform(.012, .022) * (1.8 if h > .34 else 1.0); c = bg_.verts  # noqa   cp90：前景花大一點
                ctr = fb_.verts.new(top)
                ring = [fb_.verts.new(top + Vector((math.cos(2 * math.pi * i / 10) * r * (1 if i % 2 == 0 else .55), math.sin(2 * math.pi * i / 10) * r * (1 if i % 2 == 0 else .55), .003))) for i in range(10)]
                for i in range(10):
                    fb_.faces.new((ctr, ring[i], ring[(i + 1) % 10]))
        nt = 0
        for (_fx, _fy) in _GFL:   # cp90：前景大石旁一大叢野花（概念圖左下：紫、白、黃花，高 0.4–0.7 m）
            for k in range(90):
                a = RFL.uniform(0, 6.28); r = RFL.uniform(.6, 2.6) ** 1.0
                x, y = _fx + r * math.cos(a), _fy + r * math.sin(a) - .6
                _tuft(x, y, _ghs(x, y) + .02, RFL.uniform(.35, .7), RFL.choice([2, 3, 4]), RFL.choice([bp_, bp_, bw_, by_])); nt += 1
        for k in range(420):   # 樹台牆腳一圈（避開石階）
            a = RFL.uniform(0, 6.28); r = PZ_R + RFL.uniform(.05, .9)
            x, y = r * math.cos(a), r * math.sin(a)
            if abs(x) < STEP_HW + .3 and y < 0:
                continue
            fb_ = RFL.choice([bw_, bw_, bp_, by_])
            _tuft(x, y, _ghs(x, y) + .02, RFL.uniform(.15, .35), RFL.choice([0, 1, 2, 3]), fb_); nt += 1
        for k in range(len(_ST)):   # 攤位腳邊
            st = bpy.data.objects.get(f'A1_Stall{k}')
            if st is None:
                continue
            for j in range(RFL.randint(3, 7)):
                p = st.matrix_world @ Vector((RFL.uniform(-1.3, 1.3), RFL.uniform(-1.0, .9), 0))
                _tuft(p.x, p.y, _ghs(p.x, p.y) + .02, RFL.uniform(.12, .3), RFL.choice([0, 0, 1, 2]), RFL.choice([bw_, bp_])); nt += 1
        for bm_, nm_, mt_ in ((bg_, 'A1_Weeds', _MG), (bw_, 'A1_FlowersW', _MW), (bp_, 'A1_FlowersP', _MP), (by_, 'A1_FlowersY', _MY)):
            me_ = bpy.data.meshes.new(nm_); bm_.to_mesh(me_); bm_.free()
            o_ = bpy.data.objects.new(nm_, me_); bpy.context.scene.collection.objects.link(o_); me_.materials.append(mt_)
        print('A1 FLOWERS', nt)
    # cp65：遠山（真的地形，不是畫的背景）——廣場外 90–520 m 一圈山丘，越遠越高，林綠＋岩；霧箱放大蓋到山，做出空氣遠近
    if _os.environ.get('GT_HILLS', '1') == '1':
        import bmesh as _bmH
        bh = _bmH.new(); NA, NR = 360, 60; G_ = []
        for j in range(NR + 1):
            r_ = 90 + 430 * (j / NR) ** 1.4; row = []
            for i in range(NA):
                a_ = 2 * math.pi * i / NA
                x_, y_ = r_ * math.cos(a_), r_ * math.sin(a_)
                rise = clamp((r_ - 90) / 260) ** 1.3
                h_ = rise * (60 + 110 * fb((x_ * .004, y_ * .004, 3.1), 1.0, 4)) + 25 * fb((x_ * .02, y_ * .02, 7.7), 1.0, 3) * rise
                h_ *= .55 + .45 * (math.sin(a_ - .6) * .5 + .5)   # 正後方（概念圖遠處）高、兩側低一點
                row.append(bh.verts.new((x_, y_, h_ - 1.0)))
            G_.append(row)
        for j in range(NR):
            for i in range(NA):
                bh.faces.new((G_[j][i], G_[j][(i + 1) % NA], G_[j + 1][(i + 1) % NA], G_[j + 1][i]))
        hm_ = bpy.data.meshes.new('A1_Hills'); bh.to_mesh(hm_); bh.free()
        for pl in hm_.polygons:
            pl.use_smooth = True
        ho_ = bpy.data.objects.new('A1_Hills', hm_); bpy.context.scene.collection.objects.link(ho_)
        hmat = bpy.data.materials.new('A1_HillForest'); hmat.use_nodes = True
        _HN, _HL = hmat.node_tree.nodes, hmat.node_tree.links; _hb = next(n for n in _HN if n.type == 'BSDF_PRINCIPLED')
        _htc = _HN.new('ShaderNodeTexCoord')
        _hv = _HN.new('ShaderNodeTexVoronoi'); _hv.inputs['Scale'].default_value = .35; _HL.new(_htc.outputs['Object'], _hv.inputs['Vector'])   # 一團團樹冠
        _hn = _HN.new('ShaderNodeTexNoise'); _hn.inputs['Scale'].default_value = .02; _hn.inputs['Detail'].default_value = 6; _HL.new(_htc.outputs['Object'], _hn.inputs['Vector'])
        _hr = _HN.new('ShaderNodeValToRGB'); _hr.color_ramp.elements[0].color = (.025, .045, .015, 1); _hr.color_ramp.elements[1].color = (.10, .15, .05, 1)
        _HL.new(_hv.outputs['Distance'], _hr.inputs[0])
        _hr2 = _HN.new('ShaderNodeValToRGB'); _hr2.color_ramp.elements[0].position = .62; _hr2.color_ramp.elements[1].position = .7
        _HL.new(_hn.outputs['Fac'], _hr2.inputs[0])
        _hx = _HN.new('ShaderNodeMixRGB'); _hx.inputs[2].default_value = (.22, .21, .18, 1)   # 岩壁
        _HL.new(_hr2.outputs[0], _hx.inputs[0]); _HL.new(_hr.outputs[0], _hx.inputs[1]); _HL.new(_hx.outputs[0], _hb.inputs['Base Color'])
        _hbp = _HN.new('ShaderNodeBump'); _hbp.inputs['Strength'].default_value = .8; _HL.new(_hv.outputs['Distance'], _hbp.inputs['Height']); _HL.new(_hbp.outputs[0], _hb.inputs['Normal'])
        _hb.inputs['Roughness'].default_value = .95
        hm_.materials.append(hmat)
        for _o in bpy.data.objects:
            if _o.type == 'MESH' and any(n.type == 'PRINCIPLED_VOLUME' for m in _o.data.materials if m and m.node_tree for n in m.node_tree.nodes):
                _o.scale = (_o.scale.x * 4.6, _o.scale.y * 4.6, _o.scale.z * 2.2)
                print('FOG BOX', _o.name, tuple(round(d) for d in _o.dimensions))
        print('A1 HILLS', len(hm_.polygons))

# cp60：光——概念圖是下午金黃斜陽、暖霧、天空偏暖淡藍（現在偏冷灰）。只改光與霧，不動模型
if _os.environ.get('GT_LIGHT2', '1') == '1':
    for _o in bpy.data.objects:
        if _o.type == 'LIGHT' and _o.data.type == 'SUN':
            _o.data.color = (1.0, .74, .46); _o.data.energy = 6.0
            if _os.environ.get('GT_SUNBACK', '1') == '1':   # cp73：太陽改從左後方（概念圖樹影斑駁落在前面廣場）
                _o.rotation_euler = (math.radians(66), 0, math.radians(float(_os.environ.get('GT_SUNZ', 25))))
    _w = bpy.context.scene.world
    _bg = next(n for n in _w.node_tree.nodes if n.type == 'BACKGROUND')
    _bg.inputs[0].default_value = (.66, .70, .78, 1); _bg.inputs[1].default_value = 1.35
    for _m in bpy.data.materials:
        if _m.node_tree:
            for _n in _m.node_tree.nodes:
                if _n.type == 'PRINCIPLED_VOLUME':
                    _n.inputs['Color'].default_value = (.98, .84, .60, 1); _n.inputs['Density'].default_value = .0016
    try:
        bpy.context.scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception as _e:
        print('look', _e)
    print('CP60 LIGHT')
    # cp66：鏡頭看到的天空改成淡藍漸層＋淡雲（照明仍用原本的天光，不影響場景亮度）
    if _os.environ.get('GT_SKY2', '1') == '1':
        _WN, _WL = _w.node_tree.nodes, _w.node_tree.links
        _wo = next(n for n in _WN if n.type == 'OUTPUT_WORLD')
        _lp = _WN.new('ShaderNodeLightPath')
        _tc = _WN.new('ShaderNodeTexCoord')
        _sep = _WN.new('ShaderNodeSeparateXYZ'); _WL.new(_tc.outputs['Generated'], _sep.inputs[0])
        _gr = _WN.new('ShaderNodeValToRGB')
        _gr.color_ramp.elements[0].position = 0.0; _gr.color_ramp.elements[0].color = (.92, .86, .74, 1)
        _gr.color_ramp.elements[1].position = .35; _gr.color_ramp.elements[1].color = (.30, .48, .78, 1)
        _WL.new(_sep.outputs['Z'], _gr.inputs[0])
        _cn = _WN.new('ShaderNodeTexNoise'); _cn.inputs['Scale'].default_value = 3.2; _cn.inputs['Detail'].default_value = 8; _cn.inputs['Roughness'].default_value = .6
        _mp = _WN.new('ShaderNodeMapping'); _mp.inputs['Scale'].default_value = (1, 1, 3.5); _WL.new(_tc.outputs['Generated'], _mp.inputs['Vector']); _WL.new(_mp.outputs['Vector'], _cn.inputs['Vector'])
        _cr = _WN.new('ShaderNodeValToRGB'); _cr.color_ramp.elements[0].position = .52; _cr.color_ramp.elements[1].position = .72
        _WL.new(_cn.outputs['Fac'], _cr.inputs[0])
        _cm = _WN.new('ShaderNodeMixRGB'); _cm.inputs[2].default_value = (1.0, .95, .88, 1)
        _WL.new(_cr.outputs[0], _cm.inputs[0]); _WL.new(_gr.outputs[0], _cm.inputs[1])
        _ce = _WN.new('ShaderNodeBackground'); _ce.inputs[1].default_value = 1.6; _WL.new(_cm.outputs[0], _ce.inputs[0])
        _ms = _WN.new('ShaderNodeMixShader')
        _old = next(l for l in _WL if l.to_node == _wo and l.to_socket.name == 'Surface')
        _ob = _old.from_socket; _WL.remove(_old)
        _WL.new(_lp.outputs['Is Camera Ray'], _ms.inputs[0]); _WL.new(_ob, _ms.inputs[1]); _WL.new(_ce.outputs[0], _ms.inputs[2])
        _WL.new(_ms.outputs[0], _wo.inputs['Surface'])
        print('CP66 SKY')
    # cp67：樹冠——概念圖是陽光照透的黃綠（現在偏暗墨綠）。葉材質底色前插一個色相／飽和／亮度
    if _os.environ.get('GT_LEAF2', '1') == '1' and 'CrownLeaves' in bpy.data.objects:
        for _m in bpy.data.objects['CrownLeaves'].data.materials:
            _LN, _LL = _m.node_tree.nodes, _m.node_tree.links
            for _bs in [n for n in _LN if n.type == 'BSDF_PRINCIPLED']:
                _lk = next((l for l in _LL if l.to_node == _bs and l.to_socket.name == 'Base Color'), None)
                _hs = _LN.new('ShaderNodeHueSaturation')
                _hs.inputs['Hue'].default_value = .465; _hs.inputs['Saturation'].default_value = 1.12; _hs.inputs['Value'].default_value = 1.35
                if _lk:
                    _fs = _lk.from_socket; _LL.remove(_lk); _LL.new(_fs, _hs.inputs['Color'])
                else:
                    _hs.inputs['Color'].default_value = _bs.inputs['Base Color'].default_value
                _LL.new(_hs.outputs[0], _bs.inputs['Base Color'])
        print('CP67 LEAF')


if _os.environ.get('GT_STAIRSHOT'):   # 石階、石椅近看
    shot('stair', (1.0, -19, 1.7), (0, -9, .6), 26); raise SystemExit(0)
if _os.environ.get('GT_MULTI'):   # 11/30：z1nnz「要從不同角度去看這個場景」——多角度現況，給每個方向的設計圖當底
    shot('mS', (-1.5, -31, 2.9), (0, 0, 8.0), 17)            # 南（概念圖 3 方向）
    shot('mN', (1.5, 23, 2.2), (0, 0, 6.0), 17)              # 北
    shot('mE', (22, -3, 2.2), (0, 0, 6.0), 17)               # 東
    shot('mW', (-21, 4, 2.2), (0, 0, 6.0), 17)               # 西
    shot('mOV', (-34, -34, 26), (0, 0, 2), 22)               # 45° 鳥瞰
    shot('mST', (4.5, -13, 1.6), (0, -5, 1.0), 24)           # 台基、石階、石椅近景
    shot('mTOP', (0, -.01, 95), (0, 0, 0), 24, (1024, 1024))  # 俯視平面
    raise SystemExit(0)
if _os.environ.get('GT_ONLYMK'):   # 市集近拍檢查
    if _os.environ.get('GT_VINESHOT'):
        _hv = bpy.data.objects['A1_VL02_MovedInHouse_v001']; _p = _hv.matrix_world @ Vector((0, -13, 3)); _t = _hv.matrix_world @ Vector((0, 0, 2.5)); shot('vine', tuple(_p), tuple(_t), 24); raise SystemExit(0)
    shot('mkL', (-2.5, -13.5, 1.65), (-11.5, -3.0, 1.0), 22); shot('mkR', (2.5, -13.5, 1.65), (11.0, -3.0, 1.0), 22); raise SystemExit(0)
if _os.environ.get('GT_ONLYC3B'):
    shot('c3b', (-1.5, -31, 2.9), (0, 0, 8.0), 17); raise SystemExit(0)
shot('full', (0, -52, 2.0), (0, 0, 10), 20)
if _os.environ.get('GT_BARKSHOT'):
    shot('bark', (-1.2, -11.5, 3.2), (0, 0, 3.6), 32)
    raise SystemExit(0)
shot('c3', (-1.5, -21, 3.8), (0, 0, 5.2), 17)
shot('c3b', (-1.5, -31, 2.9), (0, 0, 8.0), 17)   # cp68：試拉遠——概念圖看得到整個樹冠   # cp31：鏡位校準——概念圖 3 鏡頭較高、看得到台面與石階，地平線約在畫面中間（舊：(-1.5,-24,1.7)→(0,0,7.5) 16mm）
shot('c3old', (-1.5, -24, 1.7), (0, 0, 7.5), 16)
shot('top', (0, -.01, 70), (0, 0, 0), 24, (1024, 1024))   # cp23：俯視，查樹冠頂缺口

if 'nocrown' in ARGS:
    for _n in ('CrownWood', 'CrownLeaves'):
        if _n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[_n], do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
if _os.environ.get('GT_PLAZAONLY'):   # 12/01：只留廣場物件（樹台、石階、石椅、石板、攤位、貨物、花草），存成村子用的 blend
    for _o in list(bpy.data.objects):
        if _o.name in _PRE_PZ or _o.type in ('LIGHT', 'CAMERA') or _o.name.startswith(('Hill', 'V_Hill', 'Sky', 'Haze', 'Ground', 'Bamboo', 'BB_')):
            bpy.data.objects.remove(_o, do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath='D:/chengtian/4-素材與快取/a1-scene/plaza/PZ_Plaza_v001.blend')
    print('PLAZA SAVED', len(bpy.data.objects))
if 'save' in ARGS:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'camphor_{TAG}.blend')
    print('SAVED', OUT + f'godtree_{TAG}.blend')
