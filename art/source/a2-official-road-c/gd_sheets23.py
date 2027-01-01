"""Comparison sheets of GD23 from the gd_view.py renders.  python gd_sheets23.py <render root> <concept crop of F1>
render root holds <tag>/<view>.png: fin (baked LOD0, with the QN water vat as a stand-in), m1 (the first round), n0 / n1 / n2 (LOD0-2 without
Detail_*)."""
import sys
from pathlib import Path
import gd_sheets_lib as S
from gd_sheets_lib import im, crop

R, F1 = Path(sys.argv[1]), Path(sys.argv[2])
a = 'GD23_TerraceFarmhouse'
REF = S.ROOT / 'art/references/GD23'
v = lambda n, t='fin': im(R / t / f'{n}.png')
det = im(REF / 'farmhouse-details-cand-2.png')
S.sheet(a, 'GD23-vs-F1.jpg', [[(im(F1), '設計圖 F1（畫的是瓦頂和石灰牆；工作包文字寫夯土牆、茅草頂，材質照文字）')], [(v('F1'), '模型，低斜的暖光'), (v('three'), '模型，眼高、白天光')]], 2000)
S.sheet(a, 'GD23-vs-three-view.jpg', [[(crop(im(REF / 'farmhouse-three-view-cand-3.png'), 0, .26, 1, .74), '三視圖')], [(v('front'), '模型正面'), (v('side'), '側面'), (v('back'), '背面')]], 2200)
S.sheet(a, 'GD23-vs-details.jpg', [[(det, '細部圖')], [(v('eave'), '屋簷'), (v('ridge'), '屋脊草捲'), (v('under'), '簷下（調亮）')], [(v('wall'), '夯土牆'), (v('corner'), '牆腳、水缸墊石'), (v('rack'), '竹曬架')]], 2200)
S.sheet(a, 'GD23-views.jpg', [[(v('porch'), '前簷下'), (v('door'), '門')], [(v('roof'), '稻草頂'), (v('sidewall'), '右側牆')], [(v('far'), '路上看，眼高'), (v('back'), '背面')]], 2200)
S.sheet(a, 'GD23-first-vs-final.jpg', [[(v(n, 'm1'), '第一輪'), (v(n), '定稿（烘焙後）')] for n in ('three', 'wall', 'eave')], 2000)
S.sheet(a, 'GD23-lod0-lod1-lod2-nodetail.jpg', [[(v('far', f'n{i}'), f'LOD{i}，關掉 Detail') for i in range(3)]], 2400)
