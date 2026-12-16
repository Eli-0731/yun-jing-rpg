# 青溪村民居共用工具：從 h18_house.py 抽出材質和建模函式（瓦屋頂、灰泥牆、石基、木格窗、屋脊、爬藤、圓形器物）
# 用法（在別棟房子的腳本開頭）：
#   exec(open('D:/chengtian/4-素材與快取/a1-scene/qx_house_lib.py', encoding='utf-8').read())
#   load_lib(globals(), seed=11)
import ast

_SRC = 'D:/chengtian/4-素材與快取/a1-scene/h18_house.py'
_KEEP_ASSIGN = {'M_PL', 'M_WD', 'M_TL', 'M_ST', 'M_WD2', 'M_GLOW', 'M_CORN', 'M_CHILI', 'M_STRAW', 'M_POT', 'M_LEAF', 'M_CLOTH', 'M_LOG', 'ALL', 'TILE_PITCH', 'TILE_R', 'TEXD', '_gb0', 'TILE_PIECES', '_tile_roof_plane_old', 'PLASTER3D', 'WALLS', '_wall_slab_old', '_CUT_KEYS', 'HEWN', '_box_plain', '_cyl_plain'}


def load_lib(g, seed=0):
    import random
    from mathutils import noise
    src = open(_SRC, encoding='utf-8').read()
    tree = ast.parse(src)
    keep = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)):
            keep.append(node)
        elif isinstance(node, ast.Assign):
            names = {t.id for t in node.targets if isinstance(t, ast.Name)}
            names |= {e.id for t in node.targets if isinstance(t, ast.Tuple) for e in t.elts if isinstance(e, ast.Name)}
            if names & _KEEP_ASSIGN:
                keep.append(node)
        elif isinstance(node, ast.If) and 'scan_ok' in (ast.get_source_segment(src, node) or ''):
            keep.append(node)
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):   # M_GLOW 的節點設定、M_LEAF 細節
            s = ast.get_source_segment(src, node)
            if s and ('M_LEAF' in s or '_b.inputs' in s or '_gb0.inputs' in s):
                keep.append(node)
    # M_GLOW 那幾行是用分號寫在同一行的 _n, _l, _b = nodes(M_GLOW)
    code = '\n'.join(ast.get_source_segment(src, n) for n in keep)
    code = code.replace("M_GLOW = bpy.data.materials.new('H18_WindowGlow')",
                        "M_GLOW = bpy.data.materials.new('QX_WindowGlow'); _n, _l, _b = nodes(M_GLOW); _b.inputs['Base Color'].default_value = (1, .6, .25, 1); _b.inputs['Emission Color'].default_value = (1, .55, .2, 1); _b.inputs['Emission Strength'].default_value = 6.0")
    g.setdefault('R', random.Random(seed))
    noise.seed_set(seed)
    exec(compile(code, 'qx_house_lib', 'exec'), g)
