| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-15/A-150h-john.md 第二批（竹木）（共同標準：docs/execution/2026-12-04/00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QM10（新雞罩、舊雞罩（破一洞）、狗窩） |
| 分支／PR | art/a-1215-qm-bamboo-wood ／ PR 未開 |
| 版本 | v001 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染 render_item.py＋白天場景、和三視圖並排）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2 headless），材質用 material-kit `ct_mats.py`（未改）＋ `qs_common.py`（QS01 暖灰褐花崗岩 `qs01_stone()`）＋ `qm_common.py`；三視圖 `art/references/QM10/（option1）`（Codex CLI 生成，選定的 option 和自評寫在 prompt.txt） |

# QM10 雞罩狗窩

雞罩：粗竹篾方眼編成半球（直徑 0.7 m），經緯上下交錯，口沿綁一圈竹篾，頂上彎一個提環；舊的偏灰長苔，側面破一個洞、斷篾翹出。狗窩：木板牆、人字木板頂、前面拱形門洞，裡面稻草墊、門口散出幾根，門前一塊踩光的泥。

## 檔案

每件一個資料夾：`<ID>_v001.fbx`（LOD0–2＋Collision＋Socket）、`<ID>_v001.glb`、`Textures/`（每種材質一組 Albedo／Normal／ORM／MaskURP）、`model_info.json`。
原點在底部中心、z = 0 是地面，正面朝 Blender −Y（FBX −Z）。

| ID | 名稱 | 三角面 LOD0 / 1 / 2 | 材質數 | 材質 | 碰撞三角面 | Socket |
|---|---|---|---|---|---|---|
| `QM10_HenCover_New` | 竹雞罩 新的（粗竹篾半球、頂上提把） | 9444 / 4721 / 1416 | 1 | Cover | 58 | Socket_Handle |
| `QM10_HenCover_Old` | 竹雞罩 舊的（灰、苔，側面破一個洞） | 8992 / 4496 / 1348 | 1 | Cover | 60 | Socket_Handle |
| `QM10_Kennel` | 狗窩（木板牆、木板頂、稻草墊、門口一塊沒草的泥） | 13272 / 6635 / 1699 | 3 | Wood, Straw, Mud | 12 | — |

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 竹篾 | 每根篾自己的深淺（屬性 tv） |
| 狗窩木板 | 老木，順紋方向依板子方向 |
| 稻草 | 金黃到褐、貼地的爛黑 |
| 門前泥 | 踩痕 |

## 每輪改了什麼（同角度比較，一次只改一件）

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1 | 基準 | 狗窩屋頂裝反（兩片朝上張開成 V） |
| r2 | 屋頂板旋轉方向修正 | 定稿 |

預覽：`art/previews/qingxi-yard-stone-a/QM10/`（四角度驗收、白天場景、第一輪和定稿）。

## 規格

- 面數 LOD1 = 50%、LOD2 = 15%；碰撞 `_Collision*` 為凸包或方盒，不參與渲染。
- 貼圖：Albedo（sRGB）、Normal（OpenGL）、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 原點在底部中心 z=0（地面），正面 Blender −Y（FBX −Z）。
- 尺寸、Socket、擺放說明見各件 `model_info.json`。
- 重建：`blender -b --factory-startup -P art/source/qingxi-yard-stone-a/build_qm_bamboo.py -- docs/standards/material-kit art/source/qingxi-yard-stone-a art/source/qingxi-yard-stone-a <輸出目錄> [ID ...] --force`（`qs_common.py`、`look_v2.py` 是這批用的版本，放在同一資料夾；`ct_mats.py` 沒改）
