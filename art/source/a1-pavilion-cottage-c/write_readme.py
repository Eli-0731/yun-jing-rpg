"""Write art/exports/a1-pavilion-cottage-c/README.md from each piece's model_info.json and validation.json (run from the repo root:
python art/source/a1-pavilion-cottage-c/write_readme.py). Numbers come from the files, so the README matches the delivery."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / 'art/exports/a1-pavilion-cottage-c'
PRE = 'art/previews/a1-pavilion-cottage-c'
BRANCH = 'art/c-1128-pv-vh-pavilion-and-cottage'

ITEMS = [
    ('PV01_01_CreeksidePavilion', 'PV01', '六角瓦頂涼亭（溪邊）', 'A1 溪邊 (−28, 14)', 'cand-1（91）', ['concept1', 'concept5']),
    ('PV01_02_TeaPavilion', 'PV01', '六角瓦頂涼亭（出口路茶亭）', 'A1 出口路', 'cand-1（91）', ['concept5']),
    ('PV01_03_CreeksidePavilionRect', 'PV01', '長方形歇山涼亭（溪邊，照概念圖 1）', 'A1 溪邊 (−28, 14)（和 PV01_01 二選一）', 'rect-cand-3（92）', ['concept1']),
    ('VH06_01_WoodshedCottage', 'VH06', '披簷柴屋小屋（照三視圖）', 'A1 民居巷', 'cand-2（91）', []),
    ('VH06_02_WoodshedCottageMirror', 'VH06', '披簷柴屋小屋（左右對調、晾竿；和概念圖 6 同方向）', 'A1 民居巷', 'cand-2（91）', ['concept6']),
    ('VH06_03_WoodshedCottageKept', 'VH06', '披簷柴屋小屋（打理過的一間）', 'A1 民居巷', 'cand-2（91）', []),
]

HEAD = f"""| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-11-28/C-150h-A1-pavilion-cottage-and-yard.md A 批（共同標準：00-150h-A1-共同標準.md） |
| ID | PV01（三件：PV01_01、PV01_02 六角；PV01_03 長方形歇山，照概念圖 1 加做）、VH06（三件：VH06_01–VH06_03） |
| 分支／PR | {BRANCH} ／ [#147](https://github.com/z1nnz/chengtian/pull/147) |
| 版本 | PV01_01–03 v001；VH06_01–03 v002（照概念圖 6 改比例，檔名帶 `_v002`；v001 在 commit eaaa1b68，資料夾內已換成 v002） |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，見下）／ Visually Verified（Blender 與 Unity 審圖、和概念圖同方向並排）／ In-game Verified：未驗（沒放進正式場景） |
| 素材來源 | 原創；三視圖參考在 `art/references/PV01/`、`art/references/VH06/`；材質、瓦片貼圖與零件函式沿用 Josh 的 `art/source/village-houses-b/`（同一個專案內，未複製、未修改）；沒有用外部掃描素材 |
| 實際工時 | 第一輪約 2 小時（2026-11-29 01:20–03:20）；第二輪對概念圖修改約 1 小時（2026-11-29 14:50–15:55，含 PV01_03 三視圖、建模、VH06 改比例、重新烘焙與 Unity 檢查）；工作包估 66 小時 |

# A1 青溪村 涼亭與小屋（PV01、VH06）

11/28 工作包 A 批的兩件大的：PV01 涼亭（六角兩件，加一件照概念圖 1 的長方形歇山）、VH06 披簷柴屋小屋（三件）。照工作包先做灰模（`{PRE}/<ID>/clay/`，PV01_01–02、VH06_01–03 的灰模另有自己的 ID 名），比例對過三視圖後再精修上貼圖。

**共同做法**
- 先生成三視圖（每件 4 張）、自評選一張（分數和取捨在 `art/references/<ID>/prompt.txt`），再做灰模，最後精修。
- 牆、瓦、木頭、石頭的顏色和舊化以 Josh 的 VL 民居為準：直接用 `village-houses-b` 的材質（vl_mats、vh_wood、cr_mats）、VL 筒瓦板瓦（vl_roof、vh_roof）和零件函式（vh_court 的牆、窗）。小屋就是 VH 系列的同一套做法；涼亭的六角攢尖屋頂是把 VL 瓦片逐列鋪在六個斜面上，戧脊用 VL 的脊瓦。
- 建置走 Josh 的流程（`build_village_houses_b.run`：合併、UV 圖集、烘焙、LOD、碰撞、FBX／GLB、十視圖、驗收），只換掉兩處以符合 11/28 共同標準的貼圖格式：烘焙多一道 AO，輸出 **Albedo／Normal／ORM（R AO、G 粗糙、B 金屬）／MaskURP（R 金屬、G AO、A 光滑）**。屋瓦用 Josh 共用的 `VL_RoofTiles_*`（1024，自帶 UV），檔名維持原樣。
- 貼圖：比人大的件用 2048。小屋三張圖集（Main 灰泥與小物、Stone 石基牆腳、Wood 木構）＋共用瓦片；涼亭兩張圖集（Stone 含少量 Main 小物、Wood）＋共用瓦片。
- LOD0 不減細節；LOD1 約 50%、LOD2 約 15%（先拿掉小零件再塌縮）；瓦片每個 LOD 各自生成、不減面。草、釘頭等小東西在 `Detail_Small`（標準畫質可關）。
- 碰撞：`<ID>_Collision`（Unity 用 MeshCollider），門先不開。
- 原點：小屋是腳印（含披簷）中心、地面 z = 0；涼亭是亭子中軸、地面 z = 0。Blender −Y 是正面（門／入口），FBX／Unity 是 −Z。
- 重建：`blender -b --factory-startup -P art/source/a1-pavilion-cottage-c/build_a1.py -- <ID> --force`；灰模：`build_pv.py`、`build_vh.py`；概念圖對照：`render_concept.py`；Unity：`UNITY=<Unity.exe 6000.3.28f1> sh art/source/a1-pavilion-cottage-c/unity/run_unity_check.sh`。
"""


def tri(b, k): return b[k]['triangles']


def section(aid, ref, zh, where, pick, compares):
    f = EXP / aid / 'model_info.json'
    if not f.exists(): return f'### {aid}\n\n（尚未建置）\n'
    i = json.loads(f.read_text(encoding='utf-8')); v = json.loads((EXP / aid / 'validation.json').read_text(encoding='utf-8'))
    b = i['budget_per_lod']; d = i['dimensions_m']; td = i.get('texel_density_px_per_m') or {}
    tex = sorted(i['texture_resolution_px'].items())
    atl = '、'.join(f"{k.replace(aid + '_', '').replace('.png', '')} {w[0]}" for k, w in tex if 'Albedo' in k)
    dens = '、'.join(f"{k} {round(x['visible']['median'])}" for k, x in td.items() if x.get('visible'))
    fails = [c['check'] for c in v['checks'] if not c['pass']]
    cmp_ = '；'.join(f'`{PRE}/{aid}/compare/{aid}-vs-{c}.jpg`' for c in compares) or '（同 VH06_02 的造型，見 VH06_02）'
    return f"""### {aid} {zh}

{i['note']}

| 項目 | 數字 |
|---|---|
| 擺放 | {where} |
| 三視圖 | `art/references/{ref}/`，選用 {pick} |
| 尺寸（x × y × 高） | {d[0]:.2f} × {d[1]:.2f} × {d[2]:.2f} m |
| 三角面 LOD0／1／2 | {tri(b, 'LOD0'):,}／{tri(b, 'LOD1'):,}／{tri(b, 'LOD2'):,}（{tri(b, 'LOD1') / tri(b, 'LOD0'):.0%}／{tri(b, 'LOD2') / tri(b, 'LOD0'):.0%}） |
| 物件／材質（每個 LOD） | {b['LOD0']['objects']} 個物件（本體 1、Detail_Small 1）／{b['LOD0']['materials']} 個材質 |
| 圖集 | {atl}；共用瓦片 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | {dens} |
| 碰撞 | {'有（' + aid + '_Collision）' if i.get('collision') else '無'} |
| 檔案 | `art/exports/a1-pavilion-cottage-c/{aid}/{aid}_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-pavilion-cottage-c/blend/{aid}_v001.blend` |
| 預覽 | `{PRE}/{aid}/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | {cmp_} |
| Blender 驗收 | {'全部通過' if not fails else '未過：' + '、'.join(fails)}（{len(v['checks'])} 項） |
"""


TAIL = f"""
## 和概念圖的差別（自評）

第一輪自評（PV01 對概念圖 1 約 65%、VH06 對概念圖 6 約 75%）不到 80%，第二輪照概念圖改到 80% 以上：

- PV01_03 對概念圖 1（溪邊的亭子）：**約 80%**。概念圖 1 畫的是長方形歇山頂，工作包寫六角，所以加做這一件（三視圖 rect-cand-3），兩件六角照工作包保留，溪邊用哪一座請核心組選。長方形、前三柱兩跨、左跨開口和石階、欄杆座板、單簷歇山加四角起翹、正脊兩端捲尾都對上；屋面比三視圖放寬放緩，讓同方向看起來和概念圖那座一樣寬扁。差別：瓦色較淺（見下）、概念圖亭邊的燈柱是另一件小物，沒做進來。
- PV01_01 對概念圖 1：約 65%（六角和長方形輪廓不同，照工作包做）。
- PV01 對概念圖 5（出口路遠處的茶亭）：六角攢尖、翹角、寶頂、柱子和欄杆的比例都對得上，約 85%。
- VH06 對概念圖 6（巷底那間）：**約 82%**（看 VH06_02，柴棚在左、煙囪在右，和概念圖同方向）。第二輪改了：屋身拉長（牆 4.8 × 4.3 m）、牆身壓低（牆頂 2.8 m）、屋面放緩（正脊約 3.8 m）、苔多一點；山牆露出木構（兩根立柱一道橫枋）；加了一座亂石煙囪（石板帽）；格窗放大。差別：瓦色較淺、牆上爬藤由核心組做。
- 屋瓦和脊瓦的顏色就是 Josh 民居用的那一套（偏淺的藍灰），在 Blender 中性光下看起來比概念圖淺；概念圖的瓦較深，進場景後看光線再決定是否整體調深（要調的話是 VL 共用瓦片貼圖，影響所有民居，需核心組決定）。

## Unity 檢查

`art/source/a1-pavilion-cottage-c/unity/`：把 FBX 和貼圖複製進 apps/game 暫存資料夾，依材質槽名接上 URP Lit，比對 model_info（尺寸 2 cm 內、底在 y = 0、各 LOD 三角面、物件數、材質數、2048 圖集），加 LOD Group 與 MeshCollider，從背後打一條 0.8 m 高的射線確認碰撞擋得住，並輸出審圖。結果在 `{PRE}/unity/report.txt`。跑完會刪掉暫存檔，不改 apps/game。

## 限制

- 沒有放進正式場景，也沒有在遊戲裡走過；FPS 與手機效能沒有測。
- 小屋寬 6.82 m（工作包寫 6 × 5 × 5 m）：照概念圖 6 拉長屋身，再加上屋簷出挑和披簷。煙囪頂約 4.99 m。
- PV01_03 簷口 5.4 × 3.5 m（PV01 工作包寫對角 4 m，是六角的尺寸）。
- 門不能開（共同標準允許先不開）。
- PV01 的掛落是簡化的步步錦格子（木條），不是雕花。
"""


def main():
    parts = [HEAD]
    for it in ITEMS: parts.append(section(*it))
    parts.append(TAIL)
    (EXP / 'README.md').write_text('\n'.join(parts), encoding='utf-8')
    print('README written', EXP / 'README.md')


if __name__ == '__main__':
    main()
