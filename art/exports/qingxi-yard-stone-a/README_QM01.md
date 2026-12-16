| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-15/A-150h-john.md 第一批（石）（共同標準：docs/execution/2026-12-04/00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QM01（方柱穿孔石樁、自然長條石） |
| 分支／PR | art/a-1215-qm-stone ／ PR 未開 |
| 版本 | v001 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染 render_item.py＋白天場景、和三視圖並排）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2 headless），材質用 material-kit `ct_mats.py`（未改）＋ `qs_common.py`（QS01 暖灰褐花崗岩 `qs01_stone()`）＋ `qm_common.py`；三視圖 `art/references/QM01/（option2）、QM01/ 的 QM01b_option1（prompt_b.txt）`（Codex CLI 生成，選定的 option 和自評寫在 prompt.txt） |

# QM01 拴牛石樁

農家院子拴牛的石樁。方柱款：粗鑿方石，頂端前後穿一個繩孔，孔口倒角被繩子磨亮，繩圈打結垂在前面。自然款：一根長條山石，腰上一道繩溝，麻繩繞一圈打結垂尾。樁腳一圈被牛踩爛的泥。

## 檔案

每件一個資料夾：`<ID>_v001.fbx`（LOD0–2＋Collision＋Socket）、`<ID>_v001.glb`、`Textures/`（每種材質一組 Albedo／Normal／ORM／MaskURP）、`model_info.json`。
原點在底部中心、z = 0 是地面，正面朝 Blender −Y（FBX −Z）。

| ID | 名稱 | 三角面 LOD0 / 1 / 2 | 材質數 | 材質 | 碰撞三角面 | Socket |
|---|---|---|---|---|---|---|
| `QM01_Post_Hole` | 拴牛石樁 方柱頂端穿孔（孔邊繩磨亮痕、樁腳踩爛的泥） | 8008 / 4004 / 1200 | 3 | Post, Rope, Mud | 60 | Socket_Rope |
| `QM01_Post_Natural` | 拴牛石樁 自然長石（腰身被繩子磨出一圈凹痕、綁著舊麻繩） | 7860 / 3930 / 1179 | 3 | Post, Rope, Mud | 58 | Socket_Rope |

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 石面顆粒、斑駁、雨痕 | QS01 `qs01_stone()` 三個尺度＋橘色地衣圓斑 |
| 孔口／繩溝磨亮 | 離繩孔軸線（或腰溝高度）的距離；上緣（繩往上拉）磨得最亮 |
| 孔裡的髒 | 繩孔半徑內壓暗 |
| 樁腳泥 | 物件高度 0–20 公分，往上用雜訊打散 |
| 地上的泥 | `mud_skirt` 圓形踩爛泥地，踩痕凹坑；最外圈沉到地面下，不會露邊 |

## 每輪改了什麼（同角度比較，一次只改一件）

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1 | 基準 | 繩子在自然石上浮空（角度比較錯）；泥地有破洞白斑 |
| r2 | 繩子角度修正；泥地凹坑限制在地面上 | 繩貼溝；泥地完整 |
| r3 | 石塊、繩、泥地重出最終版 | 定稿（方柱孔高度側面有一道淺橫線，來自孔口倒角那幾排頂點） |

預覽：`art/previews/qingxi-yard-stone-a/QM01/`（四角度驗收、白天場景、第一輪和定稿）。

## 規格

- 面數 LOD1 = 50%、LOD2 = 15%；碰撞 `_Collision*` 為凸包或方盒，不參與渲染。
- 貼圖：Albedo（sRGB）、Normal（OpenGL）、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 原點在底部中心 z=0（地面），正面 Blender −Y（FBX −Z）。
- 尺寸、Socket、擺放說明見各件 `model_info.json`。
- 重建：`blender -b --factory-startup -P art/source/qingxi-yard-stone-a/build_qm_stone.py -- docs/standards/material-kit art/source/qingxi-yard-stone-a art/source/qingxi-yard-stone-a <輸出目錄> [ID ...] --force`（`qs_common.py`、`look_v2.py` 是這批用的版本，放在同一資料夾；`ct_mats.py` 沒改）
