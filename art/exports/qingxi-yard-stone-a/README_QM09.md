| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-15/A-150h-john.md 第二批（竹木）（共同標準：docs/execution/2026-12-04/00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QM09（剖半竹管 ×2、Y 字竹架 ×2、接水石盆） |
| 分支／PR | art/a-1215-qm-bamboo-wood ／ PR 未開 |
| 版本 | v001 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染 render_item.py＋白天場景、和三視圖並排）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2 headless），材質用 material-kit `ct_mats.py`（未改）＋ `qs_common.py`（QS01 暖灰褐花崗岩 `qs01_stone()`）＋ `qm_common.py`；三視圖 `art/references/QM09/（option1）`（Codex CLI 生成，選定的 option 和自評寫在 prompt.txt） |

# QM09 竹筒引水

大竹剖半、打掉竹節，開口朝上架在竹叉上，往 +X 微降 3 公分，下游端滴水；舊管中間微垂、一邊裂開、苔多。竹架兩種：竹柱頂上綁兩根短竹成 Y、兩根竹子交叉綁。尾端一個粗鑿花崗岩石盆，內壁青苔、水面低於盆緣 9 公分，四周濕地。管座高 0.9 m。

## 檔案

每件一個資料夾：`<ID>_v001.fbx`（LOD0–2＋Collision＋Socket）、`<ID>_v001.glb`、`Textures/`（每種材質一組 Albedo／Normal／ORM／MaskURP）、`model_info.json`。
原點在底部中心、z = 0 是地面，正面朝 Blender −Y（FBX −Z）。

| ID | 名稱 | 三角面 LOD0 / 1 / 2 | 材質數 | 材質 | 碰撞三角面 | Socket |
|---|---|---|---|---|---|---|
| `QM09_Basin` | 竹筒引水 接水的石盆（內壁青苔、水、四周濕地） | 7962 / 3980 / 1193 | 3 | Trough, Water, Ground | 12 | Socket_Inflow |
| `QM09_Pipe_A` | 竹筒引水 剖半竹管 A（2 m，直、新一點） | 4206 / 2102 / 630 | 2 | Pipe, Water | 12 | Socket_In, Socket_Out |
| `QM09_Pipe_B` | 竹筒引水 剖半竹管 B（2 m，中間微垂、邊上裂、苔多） | 4206 / 2102 / 630 | 2 | Pipe, Water | 12 | Socket_In, Socket_Out |
| `QM09_Support_X` | 竹筒引水 Y 字竹架 B（兩根竹子交叉綁、下面地濕） | 5904 / 2952 / 884 | 3 | Culms, Lashing, Ground | 12 | Socket_Seat |
| `QM09_Support_Y` | 竹筒引水 Y 字竹架 A（竹柱頂上綁兩根短竹成 Y、下面地濕） | 5300 / 2649 / 794 | 3 | Culms, Lashing, Ground | 12 | Socket_Seat |

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 管內 | 永遠濕、藻綠斑 |
| 竹架腳 | 0.08–0.3 m 以下苔與濕 |
| 石盆內壁 | 碎開的滑苔 |
| 石盆腳 | 溢水浸濕 0.05–0.2 m |

## 每輪改了什麼（同角度比較，一次只改一件）

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1 | 基準 | 竹架下濕地太黑太大 |
| r2 | 濕地縮小、濕度 1.0 → 0.55 | 定稿 |

預覽：`art/previews/qingxi-yard-stone-a/QM09/`（四角度驗收、白天場景、第一輪和定稿）。

## 規格

- 面數 LOD1 = 50%、LOD2 = 15%；碰撞 `_Collision*` 為凸包或方盒，不參與渲染。
- 貼圖：Albedo（sRGB）、Normal（OpenGL）、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 原點在底部中心 z=0（地面），正面 Blender −Y（FBX −Z）。
- 尺寸、Socket、擺放說明見各件 `model_info.json`。
- 重建（12/17 起掃描貼圖請設 `YJ_POLYHAVEN` 指到放 brown_mud_02、mossy_rock 的資料夾）：`blender -b --factory-startup -P art/source/qingxi-yard-stone-a/build_qm_bamboo.py -- docs/standards/material-kit art/source/qingxi-yard-stone-a art/source/qingxi-yard-stone-a <輸出目錄> [ID ...] --force`（`qs_common.py`、`look_v2.py` 是這批用的版本，放在同一資料夾；`ct_mats.py` 沒改）

## 12/17 核心組修改

- 竹管外徑 11 → 12 cm，管內青苔從整片綠改成一塊塊薄薄的褐綠水垢，竹子是舊的灰黃褐。
- Y 字竹架和交叉竹架的竹子加粗（主柱 6.4 → 9 cm），綁繩跟著加粗。
- 對照圖：`art/previews/qingxi-yard-stone-a/QM09/QM09_core_fix_1217.jpg`（左改前、右改後）。
