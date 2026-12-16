| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-15/A-150h-john.md 第一批（石）（共同標準：docs/execution/2026-12-04/00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QM02（石凳磨刀台、井邊磨刀石） |
| 分支／PR | art/a-1215-qm-stone ／ PR 未開 |
| 版本 | v001 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染 render_item.py＋白天場景、和三視圖並排）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2 headless），材質用 material-kit `ct_mats.py`（未改）＋ `qs_common.py`（QS01 暖灰褐花崗岩 `qs01_stone()`）＋ `qm_common.py`；三視圖 `art/references/QM02/（option3）、QM02/ 的 QM02b_option2（prompt_b.txt）`（Codex CLI 生成，選定的 option 和自評寫在 prompt.txt） |

# QM02 磨刀石

厚面石凳款：凳面左邊兩根木條托著長磨刀石，旁邊一個箍桶小水盆，凳面有水滴濕痕。井邊款：一塊低矮粗石，頂面被磨出一道長凹，旁邊一道磨鐮刀的細槽，四周濕地。

## 檔案

每件一個資料夾：`<ID>_v001.fbx`（LOD0–2＋Collision＋Socket）、`<ID>_v001.glb`、`Textures/`（每種材質一組 Albedo／Normal／ORM／MaskURP）、`model_info.json`。
原點在底部中心、z = 0 是地面，正面朝 Blender −Y（FBX −Z）。

| ID | 名稱 | 三角面 LOD0 / 1 / 2 | 材質數 | 材質 | 碰撞三角面 | Socket |
|---|---|---|---|---|---|---|
| `QM02_Bench` | 磨刀石台 擱在矮木凳上，旁邊一盆水（磨刀石中間磨凹、凳面濕水痕） | 5804 / 2902 / 870 | 4 | Wood, Whet, Water, Ground | 24 | — |
| `QM02_Well` | 磨刀石 單獨一塊在井邊（大凹槽＋一道磨鐮刀的細槽、四周濕地） | 5460 / 2730 / 818 | 2 | Whet, Ground | 40 | — |

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 磨面 | 磨刀石頂面（法線朝上、凹面內）磨亮、偏淺、粗糙度低 |
| 濕痕 | 凳面與磨刀石下方、地面一圈：顏色壓暗、粗糙度 .22 |
| 鐵鏽水 | 磨刀石兩端流下的淡褐水痕 |
| 木條／水盆 | 老木（順紋、裂、灰白日曬面、腳底髒） |

## 每輪改了什麼（同角度比較，一次只改一件）

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1 | 基準 | 井邊石頂面翻出薄片（凹面作用到側面） |
| r2 | 井邊石改成壓扁 K.rock，凹面只作用在朝上的頂點 | 形狀正常 |
| r3 | 濕痕加深、範圍加大 | 定稿 |

預覽：`art/previews/qingxi-yard-stone-a/QM02/`（四角度驗收、白天場景、第一輪和定稿）。

## 規格

- 面數 LOD1 = 50%、LOD2 = 15%；碰撞 `_Collision*` 為凸包或方盒，不參與渲染。
- 貼圖：Albedo（sRGB）、Normal（OpenGL）、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 原點在底部中心 z=0（地面），正面 Blender −Y（FBX −Z）。
- 尺寸、Socket、擺放說明見各件 `model_info.json`。
- 重建：`blender -b --factory-startup -P art/source/qingxi-yard-stone-a/build_qm_stone.py -- docs/standards/material-kit art/source/qingxi-yard-stone-a art/source/qingxi-yard-stone-a <輸出目錄> [ID ...] --force`（`qs_common.py`、`look_v2.py` 是這批用的版本，放在同一資料夾；`ct_mats.py` 沒改）

## 12/17 核心組修改

- 木凳上的磨刀石放大成 40 × 13 × 8 cm，中間磨凹加深到 2.4 cm（原本 30 × 10 × 6 cm，在凳子上看不出來）；托木跟著拉開。
- 井邊那塊磨刀石放大成 62 × 36 cm、露出地面多一點，主凹槽加深到 4 cm，遠處也看得出是一塊磨刀石。
- 重建時請設 `YJ_POLYHAVEN` 指到放 brown_mud_02、mossy_rock 掃描貼圖的資料夾。
- 對照圖：`art/previews/qingxi-yard-stone-a/QM02/QM02_core_fix_1217.jpg`（左改前、右改後）。
