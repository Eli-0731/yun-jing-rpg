| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-15/A-150h-john.md 第二批（竹木）（共同標準：docs/execution/2026-12-04/00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QM07（新竹梯、舊竹梯（少一根橫檔）） |
| 分支／PR | art/a-1215-qm-bamboo-wood ／ PR 未開 |
| 版本 | v001 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染 render_item.py＋白天場景、和三視圖並排）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2 headless），材質用 material-kit `ct_mats.py`（未改）＋ `qs_common.py`（QS01 暖灰褐花崗岩 `qs01_stone()`）＋ `qm_common.py`；三視圖 `art/references/QM07/（option1）`（Codex CLI 生成，選定的 option 和自評寫在 prompt.txt） |

# QM07 竹梯

兩根粗老竹當邊竹（腳粗頂細），細竹橫檔穿過竹節旁的孔、另一頭露出短頭，每個接點麻繩 X 綁。舊梯少一根橫檔（只剩兩圈斷繩）、邊竹頂端裂開、苔多。靠牆 73–75°，`Socket_WallTop` 是靠牆點。

## 檔案

每件一個資料夾：`<ID>_v001.fbx`（LOD0–2＋Collision＋Socket）、`<ID>_v001.glb`、`Textures/`（每種材質一組 Albedo／Normal／ORM／MaskURP）、`model_info.json`。
原點在底部中心、z = 0 是地面，正面朝 Blender −Y（FBX −Z）。

| ID | 名稱 | 三角面 LOD0 / 1 / 2 | 材質數 | 材質 | 碰撞三角面 | Socket |
|---|---|---|---|---|---|---|
| `QM07_Ladder_New` | 竹梯 新的（3 m，八根橫檔） | 15000 / 7500 / 2218 | 2 | Bamboo, Lashing | 12 | Socket_WallTop |
| `QM07_Ladder_Old` | 竹梯 舊的、少一根橫檔（邊竹頂端裂、苔多、灰） | 15000 / 7500 / 2222 | 2 | Bamboo, Lashing | 12 | Socket_WallTop |

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 竹節 | 竹節環（頂點屬性 nd）加深＋凸起 |
| 雨灰 | 大尺度雜訊灰白 |
| 腳下苔與濕 | 高度 0.1–0.4 m 以下 |
| 麻繩 | 捻股紋、兩色 |

## 每輪改了什麼（同角度比較，一次只改一件）

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1 | 基準 | 少一根橫檔看得出；竹色太淺 |
| r2 | 竹色 ×0.7、竹節加強 | 舊梯偏冷灰 |
| r3 | 舊梯灰度 1.0 → 0.7 | 定稿 |

預覽：`art/previews/qingxi-yard-stone-a/QM07/`（四角度驗收、白天場景、第一輪和定稿）。

## 規格

- 面數 LOD1 = 50%、LOD2 = 15%；碰撞 `_Collision*` 為凸包或方盒，不參與渲染。
- 貼圖：Albedo（sRGB）、Normal（OpenGL）、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 原點在底部中心 z=0（地面），正面 Blender −Y（FBX −Z）。
- 尺寸、Socket、擺放說明見各件 `model_info.json`。
- 重建：`blender -b --factory-startup -P art/source/qingxi-yard-stone-a/build_qm_bamboo.py -- docs/standards/material-kit art/source/qingxi-yard-stone-a art/source/qingxi-yard-stone-a <輸出目錄> [ID ...] --force`（`qs_common.py`、`look_v2.py` 是這批用的版本，放在同一資料夾；`ct_mats.py` 沒改）
