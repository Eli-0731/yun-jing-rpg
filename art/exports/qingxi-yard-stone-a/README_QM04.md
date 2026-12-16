| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-15/A-150h-john.md 第一批（石）（共同標準：docs/execution/2026-12-04/00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QM04（方形門墩左右、圓鼓門墩左右） |
| 分支／PR | art/a-1215-qm-stone ／ PR 未開 |
| 版本 | v001 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染 render_item.py＋白天場景、和三視圖並排）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2 headless），材質用 material-kit `ct_mats.py`（未改）＋ `qs_common.py`（QS01 暖灰褐花崗岩 `qs01_stone()`）＋ `qm_common.py`；三視圖 `art/references/QM04/（option3）、QM04/ 的 QM04b_option1（prompt_b.txt）`（Codex CLI 生成，選定的 option 和自評寫在 prompt.txt） |

# QM04 門墩石

方形款：方塊坐在寬一階的底座上，頂邊圓潤被摸亮，頂下一道刻線，門那一側頂上一個長方形門軸槽。圓鼓款：圓鼓立在帶腰線的方座上，鼓面朝前、鼓面一圈凸環、鼓身兩道邊箍，座上弧形承槽，門軸孔在鼓後。各做左右一對（門在 +X／−X）。

## 檔案

每件一個資料夾：`<ID>_v001.fbx`（LOD0–2＋Collision＋Socket）、`<ID>_v001.glb`、`Textures/`（每種材質一組 Albedo／Normal／ORM／MaskURP）、`model_info.json`。
原點在底部中心、z = 0 是地面，正面朝 Blender −Y（FBX −Z）。

| ID | 名稱 | 三角面 LOD0 / 1 / 2 | 材質數 | 材質 | 碰撞三角面 | Socket |
|---|---|---|---|---|---|---|
| `QM04_Drum_L` | 門墩石 圓鼓形 左（門在 +X） | 8532 / 4266 / 1278 | 2 | Base, Drum | 24 | Socket_DoorPivot |
| `QM04_Drum_R` | 門墩石 圓鼓形 右（門在 −X） | 8532 / 4266 / 1278 | 2 | Base, Drum | 24 | Socket_DoorPivot |
| `QM04_Square_L` | 門墩石 方墩 左（門在 +X） | 5000 / 2500 / 750 | 1 | Pier | 12 | Socket_DoorPivot |
| `QM04_Square_R` | 門墩石 方墩 右（門在 −X） | 5000 / 2500 / 750 | 1 | Pier | 12 | Socket_DoorPivot |

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 坐亮 | 小孩坐的高度（方墩 55–85%）前半部，磨亮變淺 |
| 門軸槽油黑 | 槽口周圍壓暗、粗糙度 .45 |
| 腳邊濺泥 | 0–7 公分 |
| 腰線陰影 | 座腰線下方一條壓暗 |

## 每輪改了什麼（同角度比較，一次只改一件）

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1 | 方墩用 cut_stone | 表面坑坑巴巴 |
| r2 | 改 dressed_block（倒角＋細雜訊＋邊緣崩角） | 方墩定稿 |
| r3 | 圓鼓照 QM04b 重做：鼓面朝前、承槽 | 承槽是方盒，看得到平面切口 |
| r4 | 承槽改成貼著鼓的圓柱切、凸環加高 | 鼓身邊緣折角、偏綠 |
| r5–r6 | 鼓單獨一組烘焙、不再 remesh；鼓不套「坐亮」光滑層 | 定稿（鼓緣仍略有折角，遊戲距離看不出） |

預覽：`art/previews/qingxi-yard-stone-a/QM04/`（四角度驗收、白天場景、第一輪和定稿）。

## 規格

- 面數 LOD1 = 50%、LOD2 = 15%；碰撞 `_Collision*` 為凸包或方盒，不參與渲染。
- 貼圖：Albedo（sRGB）、Normal（OpenGL）、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 原點在底部中心 z=0（地面），正面 Blender −Y（FBX −Z）。
- 尺寸、Socket、擺放說明見各件 `model_info.json`。
- 重建：`blender -b --factory-startup -P art/source/qingxi-yard-stone-a/build_qm_stone.py -- docs/standards/material-kit art/source/qingxi-yard-stone-a art/source/qingxi-yard-stone-a <輸出目錄> [ID ...] --force`（`qs_common.py`、`look_v2.py` 是這批用的版本，放在同一資料夾；`ct_mats.py` 沒改）
