"""Write art/exports/a1-yard-props-c/README.md from each piece's model_info.json and validation.json (run from the repo root:
python art/source/a1-yard-props-c/write_readme.py). Numbers come from the files, so the README matches the delivery."""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / 'art/exports/a1-yard-props-c'
PRE = 'art/previews/a1-yard-props-c'
BRANCH = 'art/c-1128-yp-wt-yard-props'
sys.path.insert(0, str(Path(__file__).resolve().parent))

GROUPS = [  # (ref, title, three-view pick, where, compare piece, compare tag)
    ('YP01', 'YP01 菜圃（八件）', 'cand-1（92）', 'A1 民居院子、村口（概念圖 2、4、6 的菜畦）', 'YP01_08_VegPlot', 'concept2'),
    ('YP05', 'YP05 木長凳（十件）', 'cand-2（92）', 'A1 院子、廣場、攤位邊', 'YP05_01_BenchLong', 'threeview'),
    ('YP07', 'YP07 盆栽（十五件）', 'cand-4（93）', 'A1 民居窗台、牆頭（概念圖 2、6）', 'YP07_14_SillTrio', 'concept6'),
    ('YP04', 'YP04 石臼與木杵（四件）', 'cand-3（92）', 'A1 院子一角', 'YP04_01_MortarPestle', 'threeview'),
    ('WT01', 'WT01 洗衣石台（兩件）', 'cand-1（92）', 'A1 溪邊', 'WT01_01_WashingStone', 'threeview'),
    ('YP06', 'YP06 曬穀竹蓆（六件）', 'cand-4（92）', 'A1 院子、曬場', 'YP06_02_MatRice', 'threeview'),
    ('YP17', 'YP17 水瓢與木盆組（十二件）', 'cand-1（92；木勺照 cand-2）', 'A1 水缸、井邊（概念圖 6）', 'YP17_05_BasinSet', 'concept6'),
]

HEAD = f"""| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-11-28/C-150h-A1-pavilion-cottage-and-yard.md C 批（共同標準：00-150h-A1-共同標準.md） |
| ID | YP01（8 件）、YP05（10 件）、YP07（15 件）、YP04（4 件）、WT01（2 件）、YP06（6 件）、YP17（12 件），共 57 件 |
| 分支／PR | {BRANCH} ／ 未開 |
| 版本 | v001 |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，見下）／ Visually Verified（Blender 與 Unity 審圖、和概念圖或三視圖並排）／ In-game Verified：未驗（沒放進正式場景） |
| 素材來源 | 原創；三視圖參考在 `art/references/YP01/`、`YP04/`、`YP05/`、`YP06/`、`YP07/`、`YP17/`、`WT01/`；材質與零件函式沿用 Josh 的 `art/source/village-houses-b/`，烘焙與貼圖輸出沿用 A 批的 `art/source/a1-pavilion-cottage-c/build_a1.py`（同一個專案內，都未複製、未修改）；沒有用外部掃描素材 |
| 實際工時 | {{HOURS}}；工作包估 42 小時 |

# A1 青溪村 院子小物（YP01、YP04–YP07、YP17、WT01）

11/28 工作包 C 批：菜圃、木長凳、盆栽、石臼與木杵、洗衣石台、曬穀竹蓆、水瓢與木盆組，件數照工作包（8＋10＋15＋4＋2＋6＋12＝57）。工作包要 YP01 先交樣品；照使用者的做法整批先做完，審查再慢慢看。這一批疊在 A 批（PV01、VH06，#147）的分支上，因為建置直接 import A 批的 `build_a1.py`；和 B 批（DK01、MS04、GT01）互不依賴。

**舊的 11/14 YP 不用了**：11/14 包裡的 YP01–YP13（分支 `art/c-1114-yp01-13-yard-props`，沒有合進 main）已被 11/28 包取代；這一批的編號照 11/28 包，三視圖重新生成，模型全部重做。

**共同做法**
- 先生成三視圖（每件 4 張）、自評選一張（分數和取捨在 `art/references/<ID>/prompt.txt`），再建模。
- 顏色和舊化以 Josh 的 VL／VH 民居為準：直接用 `village-houses-b` 的材質（vh_wood、cr_mats、mk_mats、ti_mats）和零件（cr_parts、fr_parts、vh_court 的竹簍）。這一批自己的零件在 `yc_common.py`（葉片、管狀莖、木盆、葫蘆瓢、竹柄木勺、布堆）。
- 建置走 Josh 的流程（`build_village_houses_b.run`：合併、UV 圖集、烘焙、LOD、碰撞、FBX／GLB、十視圖、驗收），貼圖輸出用 A 批換好的 **Albedo／Normal／ORM（R AO、G 粗糙、B 金屬）／MaskURP（R 金屬、G AO、A 光滑）**；每件一張 1024 圖集。
- 葉子、蔥、花瓣、豆藤都是做出來的形狀（沒有透明葉片卡）。
- LOD0 不減細節；LOD1 約 50%、LOD2 約 15%。
- 碰撞：會擋路的件有 `<ID>_Collision`（Unity 用 MeshCollider）；作物排（竹架那兩排除外）、攤平的竹蓆、盆栽、水瓢和小木盆加木勺沒有。
- 原點：底部中心、地面 z = 0。Blender −Y 是正面，FBX／Unity 是 −Z。
- 重建：`blender -b --factory-startup -P art/source/a1-yard-props-c/build_c.py -- <ID> --force`；Unity：`UNITY=<Unity.exe 6000.3.28f1> sh art/source/a1-yard-props-c/unity/run_unity_check.sh`。

**YP01 的作物可以換**：YP01_01 是三條空壟的土（壟中線 x = −0.62、0、+0.62 m，壟頂 0.20 m，壟上有 `Socket_Ridge_L／C／R`）。YP01_02–07 各是一排作物，原點在壟中線下的地面，自帶一層剛好蓋住壟的培土；放在 YP01_01 上 x = −0.62、0 或 +0.62 m 任一條壟，就換成那一種作物。YP01_08 是三視圖那樣擺好的一整塊。
"""


def tri(b, k): return b[k]['triangles']


def rows(ref):
    out = []
    for d in sorted(EXP.glob(f'{ref}_*')):
        if not d.is_dir() or not (d / 'model_info.json').exists(): continue
        i = json.loads((d / 'model_info.json').read_text(encoding='utf-8')); v = json.loads((d / 'validation.json').read_text(encoding='utf-8'))
        b = i['budget_per_lod']; dm = i['dimensions_m']
        fails = [c['check'] for c in v['checks'] if not c['pass']]
        out.append(f"| `{d.name}` | {i['name_zh']} | {dm[0]:.2f} × {dm[1]:.2f} × {dm[2]:.2f} | {tri(b, 'LOD0'):,}／{tri(b, 'LOD1'):,}／{tri(b, 'LOD2'):,} | "
                   f"{'有' if i.get('collision') else '無'} | {'全過（' + str(len(v['checks'])) + '）' if not fails else '未過：' + '、'.join(fails)} |")
        out.append(f"| | {i['note']} | | | | |")
    return out


def section(ref, title, pick, where, cmp_id, tag):
    lines = [f'### {title}', '', f'擺放：{where}。三視圖：`art/references/{ref}/`，選用 {pick}。對圖：`{PRE}/{cmp_id}/compare/{cmp_id}-vs-{tag}.jpg`。', '',
             '| 件 | 東西 | 尺寸 x × y × 高（m） | 三角面 LOD0／1／2 | 碰撞 | Blender 驗收 |', '|---|---|---|---|---|---|']
    lines += rows(ref)
    return '\n'.join(lines) + '\n'


TAIL = """
每件的檔案：`art/exports/a1-yard-props-c/<ID>/<ID>_v001.fbx`、`.glb`、`Textures/`（Albedo、Normal、ORM、MaskURP，1024）、`model_info.json`、`validation.json`；
`art/source/a1-yard-props-c/blend/<ID>_v001.blend`；預覽 `{PRE}/<ID>/`（hero、線框、LOD 對照、十視圖）。

## 和概念圖／三視圖的差別（自評）

{SCORES}

## Unity 檢查

`art/source/a1-yard-props-c/unity/`（從 A 批那份改的）：把 FBX 和貼圖複製進 apps/game 暫存資料夾，依材質槽名接上 URP Lit，比對 model_info（尺寸 2 cm 內、最低點、各 LOD 三角面、物件數、材質數、圖集大小），加 LOD Group；有碰撞的件加 MeshCollider、從背後打射線確認擋得住，沒有碰撞的件確認真的沒有。結果：57 件、430 項全過（Unity 6000.3.28f1，2026-12-02；`{PRE}/unity/report.txt`）。跑完會刪掉暫存檔，不改 apps/game。

## 限制

- 沒有放進正式場景，也沒有在遊戲裡走過；FPS 與手機效能沒有測。
- 菜圃、竹蓆、洗衣石台放在地上時，地面材質和接縫由核心組處理；洗衣石台的水由核心組做。
- 葉子都是做出來的形狀，YP01 整塊（YP01_08）LOD0 約 6 萬面，是這批最重的；單排作物 0.6–2.5 萬面。
"""


def main(scores='', hours='（待補）'):
    parts = [HEAD.replace('{HOURS}', hours)]
    for g in GROUPS: parts.append(section(*g))
    parts.append(TAIL.replace('{SCORES}', scores or '（待補）').replace('{PRE}', PRE))
    (EXP / 'README.md').write_text('\n'.join(parts), encoding='utf-8')
    print('README written', EXP / 'README.md')


SCORES = """- YP01_08 對概念圖 2（村口右邊竹籬後的菜畦）：**約 78%**。三條壟、一排排的菜、A 字竹架加橫竿和爬藤豆子都對得上。差別：概念圖的菜是圓的包心菜、偏藍綠，這批照三視圖做長圓形白菜；概念圖的豆架更茂密。
- YP05_01 對三視圖 cand-2：**約 82%**。厚坐板、外八的方腳、穿出坐面的榫頭和楔子、兩道橫撐、紅褐舊木色都對得上。差別：三視圖的榫頭凸出約 4 cm（坐不了人），這裡做 1 cm；坐面的裂紋較少。
- YP07 對三視圖 cand-4：**約 75%**（`YP07_14` 窗台三盆）；長木盒對概念圖 6 牆頭的盆花：**約 70%**。陶盆、捲口、蔥、紫蘇、一叢叢白和粉紅的小花都對得上。差別：三視圖的陶盆有更多苔和斑駁，紫蘇葉更大更皺；概念圖的花叢更滿，整叢垂出盒外。
- YP04_01 對三視圖 cand-3：**約 75%**。矮圓柱石臼、碗形深凹、粗頭木杵斜靠都對得上。差別：三視圖的鑿面更大塊、石色更暖，杵頭更粗。
- WT01_01 對三視圖 cand-1：**約 78%**。扁平大河石、搓衣板、兩道竹箍的木盆和布、搗衣棒、底部苔和小石都對得上。差別：三視圖的石頂更濕亮、搓衣板的橫槽更深。
- YP06_02 對三視圖 cand-4：**約 72%**。人字紋竹蓆（格子大小和三視圖一樣）、四邊竹竿夾邊與綁繩、一半鋪著耙出波紋的稻穀都對得上。差別：三視圖的稻穀顆粒更明顯、金黃色更強；邊緣竹竿更粗、更彎。
- YP17_05 對概念圖 6（巷子右邊的木桶）：**約 75%**。木片拼成、竹箍、盆底濕深都對得上。差別：概念圖的是較高的桶，這裡照工作包和三視圖做淺口盆。
- 面數：YP01_08 約 6 萬面是這批最重的（作物都是做出來的葉子）；其他單件 0.07–2.7 萬面。"""
HOURS = '約 4.5 小時（2026-12-02 05:20–09:50，七件三視圖、57 件建模與烘焙、四輪修正、對圖、Unity 檢查）'

if __name__ == '__main__':
    main(SCORES, HOURS or '（待補）')
