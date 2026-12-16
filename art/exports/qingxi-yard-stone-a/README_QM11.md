| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-15/A-150h-john.md 第二批（竹木）（共同標準：docs/execution/2026-12-04/00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QM11（扁擔水桶組、竹掃把、竹畚箕、鐮刀） |
| 分支／PR | art/a-1215-qm-bamboo-wood ／ PR 未開 |
| 版本 | v001 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染 render_item.py＋白天場景、和三視圖並排）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2 headless），材質用 material-kit `ct_mats.py`（未改）＋ `qs_common.py`（QS01 暖灰褐花崗岩 `qs01_stone()`）＋ `qm_common.py`；三視圖 `art/references/QM11/（option2）`（Codex CLI 生成，選定的 option 和自評寫在 prompt.txt） |

# QM11 扁擔小工具

扁擔：剖竹扁擔中間被肩膀磨亮，兩端麻繩接鐵鉤，放下時橫架在兩隻木水桶的提梁上（桶板、兩道竹箍、兩根長桶耳＋橫梁）。竹掃把：竹柄、竹枝頭綁三道、散開，掃的那邊磨短，靠牆 72°。竹畚箕：竹編、後背高、前緣髒。鐮刀：木柄握亮、刀背鏽、刃口磨亮，平放地上。

## 檔案

每件一個資料夾：`<ID>_v001.fbx`（LOD0–2＋Collision＋Socket）、`<ID>_v001.glb`、`Textures/`（每種材質一組 Albedo／Normal／ORM／MaskURP）、`model_info.json`。
原點在底部中心、z = 0 是地面，正面朝 Blender −Y（FBX −Z）。

| ID | 名稱 | 三角面 LOD0 / 1 / 2 | 材質數 | 材質 | 碰撞三角面 | Socket |
|---|---|---|---|---|---|---|
| `QM11_Broom` | 竹掃把（枝條散開、尾端磨短，靠牆） | 6340 / 3170 / 690 | 3 | Handle, Twigs, Binding | 12 | Socket_WallTop |
| `QM11_Dustpan` | 竹畚箕（竹編、前緣髒） | 2896 / 1448 / 434 | 2 | Shell, Rim | 12 | — |
| `QM11_PoleBuckets` | 挑水扁擔＋兩隻木水桶（扁擔中間磨亮、兩端掛鉤、桶有竹箍） | 4472 / 2235 / 664 | 4 | Buckets, Bamboo, Ropes, Hooks | 24 | Socket_Shoulder |
| `QM11_Sickle` | 鐮刀（木柄握亮、刀背鏽、刃口磨亮） | 546 / 272 / 81 | 2 | Handle, Blade | 12 | Socket_Hang |

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 扁擔肩位 | 中間 ±0.15–0.35 m 磨亮 |
| 水桶底 | 0.05–0.16 m 以下濕 |
| 畚箕前緣 | 前 3–12 公分髒 |
| 刃口 | 刀刃頂點屬性 ed：亮、滑；其餘鏽斑 |

## 每輪改了什麼（同角度比較，一次只改一件）

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1 | 基準 | 一次到位：四件都看得出用途 |
| r2 | 和竹梯放同一場景對比尺度 | 定稿 |

預覽：`art/previews/qingxi-yard-stone-a/QM11/`（四角度驗收、白天場景、第一輪和定稿）。

## 規格

- 面數 LOD1 = 50%、LOD2 = 15%；碰撞 `_Collision*` 為凸包或方盒，不參與渲染。
- 貼圖：Albedo（sRGB）、Normal（OpenGL）、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 原點在底部中心 z=0（地面），正面 Blender −Y（FBX −Z）。
- 尺寸、Socket、擺放說明見各件 `model_info.json`。
- 重建：`blender -b --factory-startup -P art/source/qingxi-yard-stone-a/build_qm_bamboo.py -- docs/standards/material-kit art/source/qingxi-yard-stone-a art/source/qingxi-yard-stone-a <輸出目錄> [ID ...] --force`（`qs_common.py`、`look_v2.py` 是這批用的版本，放在同一資料夾；`ct_mats.py` 沒改）
