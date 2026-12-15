| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-15/A-150h-john.md 第二批（竹木）（共同標準：docs/execution/2026-12-04/00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QM06（直段、轉角、出水口） |
| 分支／PR | art/a-1215-qm-bamboo-wood ／ PR 未開 |
| 版本 | v001 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染 render_item.py＋白天場景、和三視圖並排）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2 headless），材質用 material-kit `ct_mats.py`（未改）＋ `qs_common.py`（QS01 暖灰褐花崗岩 `qs01_stone()`）＋ `qm_common.py`；三視圖 `art/references/QM06/ 的 QM06b_option1（prompt_b.txt；QM06 的四張畫成整棟房子，不用）`（Codex CLI 生成，選定的 option 和自評寫在 prompt.txt） |

# QM06 滴水溝

屋簷滴水線下的排水溝：兩側粗花崗岩順向側立一排，中間溝寬 18 公分，溝底鋪小圓卵石，一層薄水，石縫和溝底長青苔。兩側一條泥土邊坡往外降到地面。出水口尾端水流出、一攤卵石和濕泥。三件首尾相接（Socket_In → Socket_Out）。

## 檔案

每件一個資料夾：`<ID>_v001.fbx`（LOD0–2＋Collision＋Socket）、`<ID>_v001.glb`、`Textures/`（每種材質一組 Albedo／Normal／ORM／MaskURP）、`model_info.json`。
原點在底部中心、z = 0 是地面，正面朝 Blender −Y（FBX −Z）。

| ID | 名稱 | 三角面 LOD0 / 1 / 2 | 材質數 | 材質 | 碰撞三角面 | Socket |
|---|---|---|---|---|---|---|
| `QM06_Drain_Corner` | 滴水溝 轉角（L 形圓轉角） | 6960 / 3479 / 1044 | 3 | Stone, Soil, Water | 40 | Socket_In, Socket_Out |
| `QM06_Drain_Outlet` | 滴水溝 出水口（尾端出水、卵石和濕泥） | 8416 / 4207 / 1259 | 3 | Stone, Soil, Water | 40 | Socket_In, Socket_Out |
| `QM06_Drain_Straight` | 滴水溝 直段（2 m，兩側立石、溝底卵石、青苔、水） | 8600 / 4299 / 1290 | 3 | Stone, Soil, Water | 40 | Socket_In, Socket_Out |

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 石的下半濕 | 高度 3–7.5 公分以下：壓暗、粗糙度 .3 |
| 溝底滑苔 | 溝底高度往上 3 公分內，碎開的深綠 |
| 泥邊 | brown_mud 掃描＋濕度 .75 |
| 出水口濕泥 | 濕度 1.0 |

## 每輪改了什麼（同角度比較，一次只改一件）

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1 | 照「溝底在地面下」做 | 驗收場景地面蓋住整條溝；遊戲裡也得挖地形 |
| r2 | 整條抬到地面上：溝底 +1.5 cm、石頂 11–13 cm | 泥邊太高把石頭埋成土包 |
| r3 | 泥邊降到 3–4 公分 | 石頭像一顆顆圓包、整顆亮晶晶（濕痕遮罩範圍反了） |
| r4 | 石頭加長 0.3–0.42 m、扁一點、靠緊；濕痕只到下半 | 定稿 |

預覽：`art/previews/qingxi-yard-stone-a/QM06/`（四角度驗收、白天場景、第一輪和定稿）。

## 規格

- 面數 LOD1 = 50%、LOD2 = 15%；碰撞 `_Collision*` 為凸包或方盒，不參與渲染。
- 貼圖：Albedo（sRGB）、Normal（OpenGL）、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 原點在底部中心 z=0（地面），正面 Blender −Y（FBX −Z）。
- 尺寸、Socket、擺放說明見各件 `model_info.json`。
- 重建：`blender -b --factory-startup -P art/source/qingxi-yard-stone-a/build_qm_bamboo.py -- docs/standards/material-kit art/source/qingxi-yard-stone-a art/source/qingxi-yard-stone-a <輸出目錄> [ID ...] --force`（`qs_common.py`、`look_v2.py` 是這批用的版本，放在同一資料夾；`ct_mats.py` 沒改）
