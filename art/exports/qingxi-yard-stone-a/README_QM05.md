| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-15/A-150h-john.md 第一批（石）（共同標準：docs/execution/2026-12-04/00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QM05（石碾盤、碾輪＋木架） |
| 分支／PR | art/a-1215-qm-stone ／ PR 未開 |
| 版本 | v001 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染 render_item.py＋白天場景、和三視圖並排）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2 headless），材質用 material-kit `ct_mats.py`（未改）＋ `qs_common.py`（QS01 暖灰褐花崗岩 `qs01_stone()`）＋ `qm_common.py`；三視圖 `art/references/QM05/（option2）`（Codex CLI 生成，選定的 option 和自評寫在 prompt.txt） |

# QM05 石碾

大圓石盤（直徑 2.2 m）坐在一圈亂石墩上，石縫塞小石；碾輪中心穿方軸，木框架套在中柱上，推桿伸出。保留可運作的木架結構（三視圖只畫出輪和盤）。

## 檔案

每件一個資料夾：`<ID>_v001.fbx`（LOD0–2＋Collision＋Socket）、`<ID>_v001.glb`、`Textures/`（每種材質一組 Albedo／Normal／ORM／MaskURP）、`model_info.json`。
原點在底部中心、z = 0 是地面，正面朝 Blender −Y（FBX −Z）。

| ID | 名稱 | 三角面 LOD0 / 1 / 2 | 材質數 | 材質 | 碰撞三角面 | Socket |
|---|---|---|---|---|---|---|
| `QM05_Mill` | 石碾 碾盤（環形磨痕、邊緣崩角、中間木軸柱） | 16280 / 8139 / 2442 | 4 | Stone, Core, Post, Soil | 120 | Socket_Pivot |
| `QM05_Roller` | 石碾 碾輪＋木架（輪面鑿紋、木架舊而裂） | 7755 / 3877 / 1162 | 3 | Wheel, Wood, Pins | 80 | Socket_Push |

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 碾道磨痕 | 離中心半徑 0.47–0.77 m 的環帶：苔和地衣被磨掉、變淺變滑，環帶外的盤面風化偏暗；再疊同心擦痕 |
| 穀殼灰 | 盤面小坑裡卡著黃褐色碎屑 |
| 底座濺泥 | 0–12 公分 |
| 鐵件 | 軸銷、框架釘：鏽 |

## 每輪改了什麼（同角度比較，一次只改一件）

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1 | 基準 | 碾輪烘焙當掉（布林後多一個空材質槽） |
| r2 | 布林後重新指定材質 | 可以出圖；碾道不明顯 |
| r3 | 碾道改成「道上淺、道外深」 | 定稿 |

預覽：`art/previews/qingxi-yard-stone-a/QM05/`（四角度驗收、白天場景、第一輪和定稿）。

## 規格

- 面數 LOD1 = 50%、LOD2 = 15%；碰撞 `_Collision*` 為凸包或方盒，不參與渲染。
- 貼圖：Albedo（sRGB）、Normal（OpenGL）、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 原點在底部中心 z=0（地面），正面 Blender −Y（FBX −Z）。
- 尺寸、Socket、擺放說明見各件 `model_info.json`。
- 重建：`blender -b --factory-startup -P art/source/qingxi-yard-stone-a/build_qm_stone.py -- docs/standards/material-kit art/source/qingxi-yard-stone-a art/source/qingxi-yard-stone-a <輸出目錄> [ID ...] --force`（`qs_common.py`、`look_v2.py` 是這批用的版本，放在同一資料夾；`ct_mats.py` 沒改）

## 12/17 核心組修改

- 碾盤上碾輪走過的那一圈做成真的凹槽（半徑 0.62 m、寬約 36 cm、深 3 cm）；原本只有材質上的磨痕。
- 重建時請設 `YJ_POLYHAVEN` 指到放 brown_mud_02、mossy_rock 掃描貼圖的資料夾。
- 對照圖：`art/previews/qingxi-yard-stone-a/QM05/QM05_core_fix_1217.jpg`（左改前、右改後）。
