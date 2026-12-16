"""QN02 家具舊木 r3（#166 審查第 1 點：木頭偏紅、偏亮、每件一樣）。

Wood060 照片本身是橘紅色（線性平均 0.135, 0.056, 0.027），r2 以前直接乘染色，結果紅色是藍色的十倍。
r3 只拿照片的明暗（除以平均亮度），再乘灰褐底色；色值照 #166 審查建議的室內老木（WOOD_GREY 和 WOOD_DARK 各一半）。
"""

WOOD060_MEAN_LUM = 0.2126 * 0.135 + 0.7152 * 0.056 + 0.0722 * 0.027   # 線性亮度平均（2K 縮圖算的）

# 線性 RGB 底色：百子櫃最深（深褐帶黑），櫃檯框稍淺，檯面和床再淺一點。
# 第一次試的值（櫃 0.026, 0.020, 0.015）在藥鋪照片裡亮度和 r1 的紅木差不多，審查要降 30–40%，全部再乘約 0.75
# r3c（使用者 12/13 給的兩張藥鋪參考圖）：色相從灰褐改成栗褐（參考圖舊藥鋪的櫃子約 sRGB 91,68,57、櫃檯 108,65,49），
# 再一輪：藍 ×0.75、綠 ×0.95，照片裡偏紫灰改成栗褐。第一次只換色相，藥鋪照片裡櫃子仍是 (120,99,83)；照參考圖差距再乘一輪（櫃 0.55/0.45/0.45，櫃檯框與床 1.15/0.72/0.58）
CABINET = (0.016, 0.013, 0.010)
CABINET_WORN = (0.052, 0.040, 0.028)       # 手摸、拉環周圍磨出的木色：溫潤灰褐淺木
# 主櫃檯與左側短檯共用深赭色。手磨檯面略亮，框料比門板深。
COUNTER_TOP = (0.033, 0.0115, 0.0048)
COUNTER_FRAME = (0.022, 0.0068, 0.0029)
COUNTER_PANEL = (0.028, 0.009, 0.0038)
BED_FRAME = (0.022, 0.017, 0.013)
BED_PANEL = (0.026, 0.020, 0.015)
BED_TABLE = (0.028, 0.022, 0.016)


def grey_photo(N, L, color_socket, base, lo=0.35, hi=2.2, contrast=1.0):
    """照片明暗（平均 1）× base。contrast > 1 把木紋明暗拉開（明暗^contrast）。回傳顏色 socket"""
    bw = N.new('ShaderNodeRGBToBW')
    L.new(color_socket, bw.inputs[0])
    r = N.new('ShaderNodeMath')
    r.operation = 'DIVIDE'
    L.new(bw.outputs[0], r.inputs[0])
    r.inputs[1].default_value = WOOD060_MEAN_LUM
    cl = N.new('ShaderNodeClamp')
    cl.inputs['Min'].default_value = lo
    cl.inputs['Max'].default_value = hi
    L.new(r.outputs[0], cl.inputs['Value'])
    out = cl.outputs[0]
    if contrast != 1.0:
        pw = N.new('ShaderNodeMath')
        pw.operation = 'POWER'
        L.new(out, pw.inputs[0])
        pw.inputs[1].default_value = contrast
        out = pw.outputs[0]
    cb = N.new('ShaderNodeCombineXYZ')
    for q in range(3):
        L.new(out, cb.inputs[q])
    mx = N.new('ShaderNodeMixRGB')
    mx.blend_type = 'MULTIPLY'
    mx.inputs[0].default_value = 1.0
    L.new(cb.outputs[0], mx.inputs[1])
    mx.inputs[2].default_value = (*base, 1.0)
    return mx.outputs[0]


def top_edge_mask(N, L, width=0.10):
    """物件外包框（Generated 座標）四邊 → 1，往中間 → 0。檯面邊緣積髒、中間磨亮用"""
    tc = N.new('ShaderNodeTexCoord')
    sp = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Generated'], sp.inputs[0])

    def m(op, a, b):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for i, q in enumerate((a, b)):
            if isinstance(q, (int, float)):
                n.inputs[i].default_value = q
            else:
                L.new(q, n.inputs[i])
        return n.outputs[0]
    dx = m('MINIMUM', sp.outputs['X'], m('SUBTRACT', 1.0, sp.outputs['X']))
    dy = m('MINIMUM', sp.outputs['Y'], m('SUBTRACT', 1.0, sp.outputs['Y']))
    d = m('MINIMUM', dx, dy)
    mr = N.new('ShaderNodeMapRange')
    mr.interpolation_type = 'SMOOTHSTEP'
    mr.inputs['From Min'].default_value = 0.0
    mr.inputs['From Max'].default_value = width
    mr.inputs['To Min'].default_value = 1.0
    mr.inputs['To Max'].default_value = 0.0
    L.new(d, mr.inputs['Value'])
    return mr.outputs[0]
