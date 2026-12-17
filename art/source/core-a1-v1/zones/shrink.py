# python shrink.py list.json：把貼圖縮成 max_px 的快取檔（只給算圖用）；list = [[src, dst, max_px], …]
import sys, json, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
def go(t):
    s, d, m = t
    if os.path.exists(d): return 'have'
    try:
        a = Image.open(s)
        if max(a.size) <= m: return 'small'
        if a.mode == 'P': a = a.convert('RGBA' if 'transparency' in a.info else 'RGB')
        r = m / max(a.size); a = a.resize((max(1, round(a.size[0] * r)), max(1, round(a.size[1] * r))), Image.LANCZOS if a.mode in ('RGB', 'RGBA', 'L', 'LA') else Image.NEAREST)
        x = d + '.tmp' + os.path.splitext(d)[1]; a.save(x, **({'quality': 95} if d.endswith('.jpg') else {'compress_level': 1})); os.replace(x, d); return 'made'
    except Exception as e: return 'fail ' + os.path.basename(s) + ' ' + str(e)[:60]
L = list({t[1]: t for t in json.load(open(sys.argv[1], encoding='utf-8'))}.values()); R = list(ThreadPoolExecutor(6).map(go, L)); from collections import Counter; print('SHRINK', Counter(r if r[:4] != 'fail' else 'fail' for r in R)); [print(r) for r in R if r[:4] == 'fail'][:10]
