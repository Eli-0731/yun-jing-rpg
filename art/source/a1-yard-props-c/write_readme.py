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
| 分支／PR | {BRANCH} ／ #157 |
| 版本 | v001 |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，見下）／ Visually Verified（Blender 與 Unity 審圖、和概念圖或三視圖並排）／ In-game Verified：未驗（沒放進正式場景） |
| 素材來源 | 原創；三視圖參考在 `art/references/YP01/`、`YP04/`、`YP05/`、`YP06/`、`YP07/`、`YP17/`、`WT01/`；材質與零件函式沿用 Josh 的 `art/source/village-houses-b/`，烘焙與貼圖輸出沿用 A 批的 `art/source/a1-pavilion-cottage-c/build_a1.py`（同一個專案內，都未複製、未修改）；沒有用外部掃描素材 |
| 實際工時 | {{HOURS}}；工作包估 42 小時 |

# A1 青溪村 院子小物（YP01、YP04–YP07、YP17、WT01）

11/28 工作包 C 批：菜圃、木長凳、盆栽、石臼與木杵、洗衣石台、曬穀竹蓆、水瓢與木盆組，件數照工作包（8＋10＋15＋4＋2＋6＋12＝57）。工作包要 YP01 先交樣品；照使用者的做法整批先做完，審查再慢慢看。這一批疊在 A 批（PV01、VH06，#147）的分支上，因為建置直接 import A 批的 `build_a1.py`；和 B 批（DK01、MS04、GT01）互不依賴。

**舊的 11/14 YP 不用了**：11/14 包裡的 YP01–YP13（`art/exports/yard-props-c/`，#137，已隨疊起來的 PR 合進 main）已被 11/28 包取代；這一批的編號照 11/28 包，三視圖重新生成，模型全部重做。`art/references/YP01/`、`YP04/`–`YP07/` 換成這一批的三視圖，舊的在 commit fdb71554 還看得到。

**共同做法**
- 先生成三視圖（每件 4 張）、自評選一張（分數和取捨在 `art/references/<ID>/prompt.txt`），再建模。
- 顏色和舊化以 Josh 的 VL／VH 民居為準：直接用 `village-houses-b` 的材質（vh_wood、cr_mats、mk_mats、ti_mats）和零件（cr_parts、fr_parts、vh_court 的竹簍）。這一批自己的零件在 `yc_common.py`（葉片、管狀莖、木盆、葫蘆瓢、竹柄木勺、布堆）。
- 建置走 Josh 的流程（`build_village_houses_b.run`：合併、UV 圖集、烘焙、LOD、碰撞、FBX／GLB、十視圖、驗收），貼圖輸出用 A 批換好的 **Albedo／Normal／ORM（R AO、G 粗糙、B 金屬）／MaskURP（R 金屬、G AO、A 光滑）**；每件一張 1024 圖集。
- 葉子、蔥、花瓣、豆藤都是做出來的形狀（沒有透明葉片卡）。
- 植物材質（`yc_common.py` 的 `veg_leaf`、`stalk`）：每片葉子、每根蔥葉各有自己的深淺與冷暖；少數老葉從葉尖和葉緣泛黃、最老的葉尖焦褐，嫩葉偏淺；葉面有細網脈和微凹的脈溝，粗糙度隨處起伏；白菜外葉和蔥有一層藍灰蠟粉，白菜主脈、側脈較淺較明顯；部分蔥葉尖乾枯。紫蘇的葉脈調淡。
- 白菜（YP01_02、05、06、08）照大白菜照片重做：葉下半部是寬的白色主脈、往上收窄，白色側脈斜向分岔到葉緣，脈間葉肉一格格鼓起，葉肉亮黃綠、往上緣更黃更淺；外層攤開的葉子較深綠。為了讓脈烘得出來，白菜看得到的那一面一片葉展成一塊 UV（逐排照葉面實際寬度攤開、主脈直直對齊圖集，原本被切成約 1900 塊、中位數 17 像素的碎塊），葉背和厚度邊只分很少的圖集（`yc_common.py` 的 `Acc.build(back_w=...)`、`rows_uv`；共用的 `ti_pipeline` 沒有改，只在本批包一層）。
- 同樣的整葉 UV 再套到小白菜（YP17_07）、豆葉（YP01_04、07、08）、紫蘇（YP07_02、09、10、14）、薄荷（YP07_05、09）：每片葉看得到的那面一塊（原本小白菜的窄梗和寬葉用同一個比例，寬葉橫向像素不夠，逐排攤開後密度一致；試過自由攤平，島會轉斜、白菜的細脈反而糊掉，沒有採用），葉背配重紫蘇 0.25（翻起的葉片會露出紫紅葉背）、豆葉 0.3（竹架兩面都看得到）、薄荷 0.15、小白菜 0.1。紫蘇葉背的紫紅材質改在建模時指定（`Acc.build(back_mat=...)`），結果和之前相同。
- 圖集排緊、葉子加權（植物 21 件：YP01_02–08、YP07_01–11、14、15、YP17_07）：原本莖、藤、蔥葉、花瓣和葉背被切成幾千個小碎塊，每塊至少放大到 3 像素、四周再留 2.5 像素間距，圖集只有 22–56% 真的有貼圖。現在葉片和花瓣正反兩面、莖、藤、蔥葉都各展成一整塊（管子沿一條線剖開攤成長條），葉子的厚度邊、細莖的封口、蔥葉頭尾的扇形面不另佔位置、貼在旁邊那塊的邊上；葉子看得到的那面在圖集裡加權（盆栽和木盆 3 倍、花瓣 2 倍、菜排 1.5 倍），陶盆、土、木頭相對少分。實測葉面每公分像素：窗台三盆 2.3 → 5.5、薄荷盆 8.3 → 14.2、紫蘇盆 5.1 → 7.4、小白菜 4.3 → 6.5、豆架排 1.4 → 2.0、YP01_08 0.7 → 1.1、白菜排 2.1 → 2.3；圖集用到的比例：窗台三盆 21% → 45%、YP01_08 22% → 39%、豆架排 26% → 38%。竹竿、綁繩、雜草是共用套件的零件，沒有改。
- 石頭照審查重做（YP04 四件、WT01 兩件）：石臼外壁原本是大塊軟起伏，看起來像融化的蠟；改成一片片小而平的鑿面（`yc_common.py` 的 `flakes`、`facet_shell`：每片鑿面是一個平面，相鄰三片的平面交點當角，網格的邊就是鑿面之間的稜），口沿外緣 6 處較深的鑿面當缺角，大輪廓仍是微鼓的圓柱，臼口和臼內磨平；每片鑿面各有自己的深淺。洗衣石台原本像圓角方磚；照三視圖和使用者給的兩張石板照片改成扁平的天然石板（`wt01.py` 的 `stone`）：輪廓不規則、上寬下縮，頂面平、中間略凹，頂邊是有缺口的斷口；側面用同一套做法做成一塊塊寬扁（寬約 14 cm、高約 8.5 cm）的破裂面成層，再加 7 個斜切的大面；每塊破裂面各有深淺；中間洗衣的地方磨得較亮、有幾片較暗較光滑的水跡（粗糙度約 0.06），溪那側有幾道水痕；搓衣板立著那件依新石面算出靠的位置。
- 石頭紋理加細（同 6 件）：石材上加一層近看的紋理（`yc_common.py` 的 `stone_grain`）：幾毫米的深淺礦物晶粒（花崗岩的黑白點）、細坑、細顆粒凹凸，石臼外壁另加點鑿的小凹痕；石面在圖集裡加權（看得到的石面 2.5–3.5 倍，埋在土裡的底面 0.05），石面每公分像素：石臼 5.0 → 6.1、洗衣石台 3.0 → 4.1（洗完那件 3.7 → 4.4）。
- 石材改用照片掃描材質（同 6 件）：原本純程式紋理整片同色、鑿面平滑，看起來像保麗龍；改成在原本的石材上疊照片掃描的石頭（`yc_common.py` 的 `photo_stone`），照片的明暗和少量色差乘進底色、照片的高度圖加成凹凸、照片的粗糙度改變光澤，青苔、水跡和磨亮處都保留；石臼用 ambientCG Rock001（灰色粗岩面）加 Granite002B 的花崗岩黑白晶點，洗衣石台用 ambientCG Rock020（扁平灰色河石）；原本鑿面邊緣的淺色亮線調暗，接地幾公分加一點泥垢。照片都是 CC0（可商用、不用署名），2K JPG 放在 repo 外的 `workspaces/tooling/textures/<編號>/`（可用環境變數 `YC_PHOTO_TEX` 指到別處），沒有放進 repo；重建這 6 件前要先下載（https://ambientcg.com/view?id=Rock001 、Granite002B、Rock020），烘焙出來的圖集已在 exports。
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

`art/source/a1-yard-props-c/unity/`（從 A 批那份改的）：把 FBX 和貼圖複製進 apps/game 暫存資料夾，依材質槽名接上 URP Lit，比對 model_info（尺寸 2 cm 內、最低點、各 LOD 三角面、物件數、材質數、圖集大小），加 LOD Group；有碰撞的件加 MeshCollider、從背後打射線確認擋得住，沒有碰撞的件確認真的沒有。結果：57 件、430 項全過（Unity 6000.3.28f1，2026-12-05；`{PRE}/unity/report.txt`）。跑完會刪掉暫存檔，不改 apps/game。

## 限制

- 沒有放進正式場景，也沒有在遊戲裡走過；FPS 與手機效能沒有測。
- 菜圃、竹蓆、洗衣石台放在地上時，地面材質和接縫由核心組處理；洗衣石台的水由核心組做。
- 葉子都是做出來的形狀，YP01 整塊（YP01_08）LOD0 約 9.1 萬面，是這批最重的；單排作物 0.6–5.4 萬面（豆架排最重）。
- 葉脈清不清楚，仍然卡在圖集密度（共同標準每件一張 1024）。排緊和加權後葉面每公分像素：白菜排約 2.3、豆架排約 2.0、YP01_08 整塊約 1.1，只看得出主脈、細脈看不出來；盆栽和木盆 5–14（紫蘇約 7.4、窗台三盆約 5.5、小白菜約 6.5、薄荷約 14）。近看菜圃建議用單排（YP01_02–07）擺在 YP01_01 上，少用 YP01_08 整塊。竹竿、綁繩、雜草是共用套件的零件，仍是小碎塊，圖集用到 38–63%。
"""


def main(scores='', hours='（待補）'):
    parts = [HEAD.replace('{HOURS}', hours)]
    for g in GROUPS: parts.append(section(*g))
    parts.append(TAIL.replace('{SCORES}', scores or '（待補）').replace('{PRE}', PRE))
    (EXP / 'README.md').write_text('\n'.join(parts), encoding='utf-8')
    print('README written', EXP / 'README.md')


SCORES = """對圖的打光：三視圖對圖用 Standard 色調、曝光 −0.6（之前用 0，太亮，把材質顏色洗白；實測石臼貼圖是暖的中灰，渲染卻近白）；概念圖對圖維持 AgX、曝光 0.8。下面的分數有一部分來自這個調整，不全是模型變好。分數都是看圖自評，沒有另外找人評。

- YP01_08 對概念圖 2（村口右邊竹籬後的菜畦）：**約 76%**。三條壟、一排排的菜、A 字竹架加橫竿、爬滿葉子的豆藤都對得上；白菜改成飽和的黃綠。差別：概念圖的菜是圓的包心菜，這批照三視圖做長圓形白菜；渲染的白菜仍比概念圖亮一些（概念圖的菜多在陰影裡）。
- YP05_01 對三視圖 cand-2：**約 81%**。厚坐板、外八的方腳、穿出坐面的榫頭和楔子、兩道橫撐、深紅褐舊木色都對得上。差別：三視圖的榫頭凸出約 4 cm（坐不了人），這裡做 1 cm；坐面的裂紋較少。
- YP07_14 窗台三盆對三視圖 cand-4：**約 78%**。花槽是一整層密葉，上面朝前開滿五瓣花，左白右粉；紫蘇葉小而多，有幾片深紫。差別：三視圖的陶盆苔和斑駁更多。
- YP07_03 長木盒對概念圖 6 牆頭的盆花：**約 75%**。花枝之間補了一層往右升高的葉叢，整叢讀成一團灌木，粉紅、珊瑚和少數白花散在上半部。差別：概念圖的花叢更高更鬆、花散到下緣；這裡正面下緣仍以葉為主。
- YP04_01 對三視圖 cand-3：**約 82%**。矮圓柱石臼、外壁一片片小平鑿面和稜、口沿缺角、暖灰石色、碗形深凹、加粗的木杵斜靠都對得上。差別：三視圖的鑿面明暗對比更強、石色更暖。
- WT01_01 對三視圖 cand-1：**約 80%**。扁平的不規則石板、頂面平而中間較亮較濕、頂邊有缺口的斷口、側面粗糙的破裂面、深木色搓衣板、兩道竹箍的木盆和布、搗衣棒、底部苔和小石都對得上。差別：三視圖的石頂水光更亮（這裡是較暗較光滑的水跡，反光要看引擎裡的環境光）、石色更暖。
- YP06_02 對三視圖 cand-4：**約 80%**。人字紋竹蓆（編縫加深）、四邊竹竿夾邊與綁繩、半邊稻穀耙出 10 道斜向深波紋都對得上。差別：三視圖的稻穀顆粒更明顯、邊緣竹竿更彎。
- YP17_05 對概念圖 6（巷子右邊的木桶）：**約 77%**。28 片木板、刻出 V 形接縫、圓斷面竹箍、暖木色、盆底濕深都對得上；大盆加高到 0.31 m。差別：概念圖的是更高的桶，這裡照工作包和三視圖做盆。
- 都還沒到 85%。
- 面數：YP01_08 約 9.1 萬面是這批最重的（作物、豆藤都是做出來的葉子）；豆架排 YP01_04、長木盒 YP07_03、窗台三盆 YP07_14 約 5.2–5.4 萬；洗衣石台 WT01 約 2.5–3.3 萬；石臼 YP04 改成平鑿面後降到 0.9–1.2 萬；其他單件 0.1–2.7 萬面。"""
HOURS = '約 4.5 小時（2026-12-02 05:20–09:50，七件三視圖、57 件建模與烘焙、四輪修正、對圖、Unity 檢查；12-02 至 12-03 另做多輪對圖修正與重建；12-03 植物材質改版，重建 21 件；白菜照照片重做並改 UV，重建 4 件；12-04 小白菜、豆葉、紫蘇、薄荷也改成整葉 UV、白菜改逐排攤開，重建 12 件；再把莖、藤、花瓣、葉背也展成整塊並給葉子加權，重建植物 21 件；石臼外壁改成小平鑿面和口沿缺角、洗衣石台改成扁的天然河石和斜切大面、中間較亮較濕，重建石頭 6 件；石頭加細紋理、圖集加權，洗衣石台照石板照片改成粗糙的破裂側面，再重建 6 件；12-05 石材改疊照片掃描材質，再重建 6 件）'

if __name__ == '__main__':
    main(SCORES, HOURS or '（待補）')
