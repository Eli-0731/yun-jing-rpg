"""Comparison sheets of GD30 from the gd_view.py renders.  python gd_sheets30.py <render root> <concept crop of T1>
render root holds <tag>/<view>.png: fin (baked LOD0), old (the same before the banner was made anew), m1 (the first round with materials), n0 / n1 / n2 (LOD0-2 without Detail_*)."""
import sys
from pathlib import Path
import gd_sheets_lib as S
from gd_sheets_lib import im, crop

R, T1 = Path(sys.argv[1]), Path(sys.argv[2])
a = 'GD30_TeaStall'
REF = S.ROOT / 'art/references/GD30'
v = lambda n, t='fin': im(R / t / f'{n}.png')
u = lambda n: im(S.ROOT / f'art/previews/a2-official-road-c/unity/{a}/{a}-{n}.png')        # the light through the cloth only shows in the engine
S.sheet(a, 'GD30-vs-T1.jpg', [[(im(T1), '設計圖 T1（茶碗、陶甕、竹簍是別件）'), (v('T1'), '模型，低斜的暖光')], [(v('three'), '模型，眼高、白天光'), (v('right'), '右前方')]], 2200)
S.sheet(a, 'GD30-vs-three-view.jpg', [[(im(REF / 'tea-stall-three-view-cand-2.png'), '三視圖')], [(v('front'), '模型正面'), (v('side'), '側面'), (v('back'), '背面')]], 2200)
S.sheet(a, 'GD30-vs-details.jpg', [[(im(REF / 'tea-stall-details-cand-2.png'), '細部圖')], [(v('valance'), '扇形布邊'), (u('eye-under'), '從下面看布棚（Unity）'), (v('corner'), '台面角')], [(v('foot'), '櫃腳'), (v('rack'), '後面的層架'), (v('lash'), '柱頭綁繩')]], 2200)
S.sheet(a, 'GD30-flag-vs-three-view.jpg', [[(im(REF / 'tea-banner-F-cand-2.png'), '茶旗三視圖')], [(v('flagfront'), '模型正面'), (u('eye-flagnear'), '走近看（Unity）'), (u('eye-flagback'), '從後面看（Unity）')]], 2200)
S.sheet(a, 'GD30-flag-old-vs-new.jpg', [[(v(n, 'old'), '舊旗'), (v(n), '新旗')] for n in ('T1', 'flag')], 2200)
S.sheet(a, 'GD30-views.jpg', [[(v('top'), '布棚'), (v('topboard'), '台面，留空放 GD31 茶爐組')], [(v('rack'), '後面的層架'), (u('eye-back'), '背面（Unity）')]], 2200)
S.sheet(a, 'GD30-first-vs-final.jpg', [[(v(n, 'm1'), '第一輪'), (v(n), '定稿（烘焙後）')] for n in ('three', 'valance', 'flag')], 2000)
S.sheet(a, 'GD30-lod0-lod1-lod2-nodetail.jpg', [[(v('three', f'n{i}'), f'LOD{i}，關掉 Detail') for i in range(3)]], 2400)
