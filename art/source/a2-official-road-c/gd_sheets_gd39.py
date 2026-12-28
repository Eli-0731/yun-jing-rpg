"""Comparison sheets of GD39 from the gd_view.py renders.  python gd_sheets_gd39.py <render root>
render root holds gd39/<tag>: fin (all views, baked LOD0), r1 (the first round), v1fin (the version first shown), n0 / n1 / n2 (LOD0-2)."""
import sys
from pathlib import Path
from gd_sheets_lib import ROOT, OUT, im, crop, sheet

R = Path(sys.argv[1]) / 'gd39'
REF = ROOT / 'art/references/GD39'
A = 'GD39_FishingGear'


def v(n, t='fin'):
    return im(R / t / f'{n}.png')


g, c, s = (im(REF / f'{n}.png') for n in ('fishing-group-three-view-cand-2', 'creel-three-view-cand-1', 'stool-rod-three-view-cand-1'))
sheet(A, 'GD39-vs-three-view.jpg', [[(crop(g, 0, 0, 1, .55), '三視圖，正面'), (crop(v('front'), .03, .04, .97, .96), '模型，正面（釣竿照工作包立到 1.5 m）')],
                                    [(crop(c, 0, 0, .30, .49), '魚簍三視圖'), (crop(v('creelfront'), .16, .08, .84, .92), '模型'), (crop(s, .72, .04, 1, .40), '板凳三視圖'), (crop(v('stool'), .06, .08, .92, .92), '模型')],
                                    [(crop(s, 0, .68, .215, 1), '石縫'), (crop(v('wedge'), .05, .10, .85, .92), '模型'), (crop(s, .22, .68, .48, 1), '繞線、浮標、魚鉤'), (crop(v('winding'), .12, .05, .92, .95), '模型')]], 2200)
sheet(A, 'GD39-views.jpg', [[(v('eye'), '站著看，眼高 1.62 m'), (v('creel'), '魚簍，斷掉的竹篾')], [(v('mouth'), '魚簍口'), (v('tip'), '竿梢的線結')], [(v('back'), '背面'), (crop(v('side'), .1, .02, .9, .98), '側面')]], 2200)
sheet(A, 'GD39-first-vs-final.jpg', [[(v('creel', 'r1'), '第一輪'), (v('creel'), '定稿（烘焙後）')], [(v('front', 'r1'), '第一輪：竿頭沒有卡進石縫'), (v('front'), '定稿')]], 2000)
if (R / 'v1fin').exists() and (R / 'fin/neck.png').exists():      # the version first shown, and what was done after that
    sheet(A, 'GD39-before-after.jpg', [[(v(n, 'v1fin'), '修之前：' + w), (v(n), '修之後')] for n, w in (('neck', '口圈、竹箍、草繩'), ('hole', '竹篾、斷口、簍底'), ('stool', '板凳'), ('winding', '釣線、浮標、釣竿'))], 2000)
sheet(A, 'GD39-lod0-lod1-lod2.jpg', [[(v(n, f'n{i}'), f'LOD{i}') for i in range(3)] for n in ('creel', 'winding')], 2100)
u = OUT / 'unity' / A
if u.exists():
    sheet('.', 'GD39-unity.jpg', [[(im(u / f'{A}-eye-{n}.png'), t) for n, t in (('group', 'Unity，眼高'), ('creel', '魚簍'))], [(im(u / f'{A}-eye-wedge.png'), '竿頭卡在石縫')]], 2000)
