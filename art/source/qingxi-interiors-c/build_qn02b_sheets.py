"""產生 QN02b 各輪對照圖、烘焙前後特寫並排圖、LOD0 vs LOD1（關 Detail_*）並排圖。
使用 Python PIL (Pillow) 拼圖，並加清楚標題條。
"""
from pathlib import Path
import sys
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
PREV = ROOT / 'art/previews/qingxi-interiors-c/QN02b'
REFS = ROOT / 'art/references/QN02b'
WOOD_REF = ROOT / 'docs/standards/material-kit/images/wood.jpg'


def _fit(im, w, h, bg=(22, 22, 22)):
    im = im.convert('RGB')
    scale = min(w / im.width, h / im.height)
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new('RGB', (w, h), bg)
    canvas.paste(r, ((w - nw) // 2, (h - nh) // 2))
    return canvas


def _tile(im, label, w, h):
    bar = 34
    out = Image.new('RGB', (w, h + bar), (28, 28, 28))
    draw = ImageDraw.Draw(out)
    draw.text((12, 9), label, fill=(235, 228, 210))
    out.paste(_fit(im, w, h), (0, bar))
    return out


def make_round_sheet(variant_id, round_dir, tag, ref_3view, ref_scene):
    """拼出 3x2 審查對照表：上排 [三視圖 | 情境圖 | wood.jpg]，中下排 [front | left | back | closeup]。"""
    d = Path(round_dir)
    W = 1920
    tw3 = W // 3
    th_top = 420
    tw2 = W // 2
    th_bot = 620
    bar = 34
    total_h = (th_top + bar) + 2 * (th_bot + bar) + 24
    sheet = Image.new('RGB', (W, total_h), (16, 16, 16))

    top_items = [
        (ref_3view, f'REF 3-View ({Path(ref_3view).name})'),
        (ref_scene, f'REF Scene ({Path(ref_scene).name})'),
        (WOOD_REF, 'Material-Kit Wood Reference (wood.jpg)'),
    ]
    for i, (p, lbl) in enumerate(top_items):
        if Path(p).exists():
            t = _tile(Image.open(p), lbl, tw3 - 4, th_top)
            sheet.paste(t, (i * tw3 + 2, 4))

    bot_items = [
        (d / f'{variant_id}_front.png', f'{variant_id} {tag} - Front (+1.75m scale)'),
        (d / f'{variant_id}_left.png', f'{variant_id} {tag} - 3/4 Left'),
        (d / f'{variant_id}_back.png', f'{variant_id} {tag} - Back'),
        (d / f'{variant_id}_closeup.png', f'{variant_id} {tag} - Material Closeup'),
    ]
    y0 = th_top + bar + 12
    for idx, (p, lbl) in enumerate(bot_items):
        if p.exists():
            t = _tile(Image.open(p), lbl, tw2 - 4, th_bot)
            sheet.paste(t, ((idx % 2) * tw2 + 2, y0 + (idx // 2) * (th_bot + bar + 4)))

    out_path = PREV / f'{variant_id}_compare_{tag}.jpg'
    sheet.save(out_path, quality=92)
    print('SAVED SHEET:', out_path)
    return out_path


def make_side_by_side(left_path, left_lbl, right_path, right_lbl, out_path):
    W = 1920
    tw = W // 2
    th = 640
    bar = 38
    sheet = Image.new('RGB', (W, th + bar + 8), (18, 18, 18))
    sheet.paste(_tile(Image.open(left_path), left_lbl, tw - 4, th), (2, 4))
    sheet.paste(_tile(Image.open(right_path), right_lbl, tw - 4, th), (tw + 2, 4))
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=94)
    print('SAVED COMPARE:', out)
    return out


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'round':
        make_round_sheet(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6])
    elif cmd == 'pair':
        make_side_by_side(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6])
