"""Find the culm centres and node rows in the ambientCG bamboo panel scans (Pillow only), for qp_scan.py.

  python qp_culm_scan.py <textures dir> <out json> Bamboo001B

Bamboo001A, 001B and 001C are colour versions of the same panel (same culms, same nodes); the nodes are found on 001B,
where they read best, and used for all three. The panel is 22 culms side by side, about 85 px each, three nodes a tile.
Per culm: u = centre (0-1 across the image), hw = half-width of the band sampled round the girth, nodes_v = the node
rows as image v (0 at the bottom, 1 at the top).
"""
import sys
import json
from PIL import Image

T, OUT = sys.argv[1], sys.argv[2]
out = {}


def flat(im):
    return list(im.get_flattened_data() if hasattr(im, 'get_flattened_data') else im.getdata())


for a in sys.argv[3:]:
    im = Image.open(f'{T}/{a}/{a}_2K-JPG_Color.jpg').convert('L')
    W, H = im.size
    col = flat(im.resize((W, 1), Image.BOX))
    k = 9   # the dark gaps between culms are minima of the column brightness
    sm = [sum(col[max(0, i - k):i + k + 1]) / len(col[max(0, i - k):i + k + 1]) for i in range(W)]
    mins = [i for i in range(20, W - 20) if sm[i] == min(sm[i - 20:i + 21])]
    gaps = []
    for i in mins:
        if not gaps or i - gaps[-1] > 30:
            gaps.append(i)
    canes = []
    for l, r in zip(gaps, gaps[1:]):
        w = r - l
        if not 50 < w < 200:
            continue
        c = (l + r) // 2
        hw = max(6, int(w * 0.18))
        prof = flat(im.crop((c - hw, 0, c + hw, H)).resize((1, H), Image.BOX))
        K = 25   # a node is a sharp dark row against the local mean of the band
        base = [sum(prof[max(0, j - K):j + K]) / len(prof[max(0, j - K):j + K]) for j in range(H)]
        dip = [base[j] - prof[j] for j in range(H)]
        nodes = []
        for j in range(12, H - 12):
            if dip[j] > 14 and dip[j] == max(dip[j - 12:j + 13]) and (not nodes or j - nodes[-1] > 60):
                nodes.append(j)
        canes.append({'u': round(c / W, 5), 'hw': round(hw / W, 5), 'w_px': w,
                      'nodes_v': sorted(round(1 - j / H, 4) for j in nodes)})
    out[a] = canes
    print(a, 'culms', len(canes), 'nodes per culm', [len(c['nodes_v']) for c in canes])
with open(OUT, 'w') as f:
    json.dump(out, f, indent=1)
