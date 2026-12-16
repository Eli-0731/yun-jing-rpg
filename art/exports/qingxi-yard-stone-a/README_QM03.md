| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-15/A-150h-john.md 第一批（石）（共同標準：docs/execution/2026-12-04/00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QM03（圓石桌、石凳 ×3＋崩角石凳） |
| 分支／PR | art/a-1215-qm-stone ／ PR 未開 |
| 版本 | v001 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染 render_item.py＋白天場景、和三視圖並排）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2 headless），材質用 material-kit `ct_mats.py`（未改）＋ `qs_common.py`（QS01 暖灰褐花崗岩 `qs01_stone()`）＋ `qm_common.py`；三視圖 `art/references/QM03/（option1）`（Codex CLI 生成，選定的 option 和自評寫在 prompt.txt） |

# QM03 石桌凳

厚圓桌面、粗壯外擴墩座；鼓形石凳，身上直向鑿痕，上下緣各一道凹線；其中一顆崩掉一角。

## 檔案

每件一個資料夾：`<ID>_v001.fbx`（LOD0–2＋Collision＋Socket）、`<ID>_v001.glb`、`Textures/`（每種材質一組 Albedo／Normal／ORM／MaskURP）、`model_info.json`。
原點在底部中心、z = 0 是地面，正面朝 Blender −Y（FBX −Z）。

| ID | 名稱 | 三角面 LOD0 / 1 / 2 | 材質數 | 材質 | 碰撞三角面 | Socket |
|---|---|---|---|---|---|---|
| `QM03_Stool_A` | 鼓凳 A（瘦高） | 4698 / 2348 / 704 | 2 | Drum, Soil | 50 | — |
| `QM03_Stool_B` | 鼓凳 B（矮胖） | 4700 / 2349 / 704 | 2 | Drum, Soil | 50 | — |
| `QM03_Stool_C` | 鼓凳 C（肚大、微微往後沉） | 4700 / 2350 / 704 | 2 | Drum, Soil | 50 | — |
| `QM03_Stool_Chipped` | 鼓凳 缺一角（凳面邊上崩掉一塊、斷面淺色） | 4698 / 2348 / 703 | 2 | Drum, Soil | 50 | — |
| `QM03_Table` | 石桌 圓桌（桌面手肘磨亮、茶碗圈印、腳埋進土） | 10960 / 5480 / 1643 | 2 | Stone, Soil | 24 | — |

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 杯印水漬 | 桌面幾個圓環（茶碗留下） |
| 手肘磨亮 | 桌緣一圈，靠人坐的方向 |
| 苔 | 墩座朝下、背陰處，強度 .12 |
| 鑿痕 | 凳身直向細槽（幾何＋法線） |

## 每輪改了什麼（同角度比較，一次只改一件）

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1–r3 | 依三視圖調整墩座外擴、凳身直向鑿痕、上下緣凹線、崩角凳斷面 | 定稿；杯印沒有從正上方單獨驗 |

預覽：`art/previews/qingxi-yard-stone-a/QM03/`（四角度驗收、白天場景、第一輪和定稿）。

## 規格

- 面數 LOD1 = 50%、LOD2 = 15%；碰撞 `_Collision*` 為凸包或方盒，不參與渲染。
- 貼圖：Albedo（sRGB）、Normal（OpenGL）、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 原點在底部中心 z=0（地面），正面 Blender −Y（FBX −Z）。
- 尺寸、Socket、擺放說明見各件 `model_info.json`。
- 重建：`blender -b --factory-startup -P art/source/qingxi-yard-stone-a/build_qm_stone.py -- docs/standards/material-kit art/source/qingxi-yard-stone-a art/source/qingxi-yard-stone-a <輸出目錄> [ID ...] --force`（`qs_common.py`、`look_v2.py` 是這批用的版本，放在同一資料夾；`ct_mats.py` 沒改）
