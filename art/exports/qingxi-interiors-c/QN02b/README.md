| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-12-07/C-150h-shop-interiors.md（第一批 QN01–QN02；這件是樣品） |
| ID | QN02b（整面百子櫃 `QN02b_Full`；半面加開放層板 `QN02b_Half` 的說明和數字見上一層 `README.md`） |
| 分支／PR | art/c-1207-qn-pharmacy ／ z1nnz/chengtian#166（和第一批同一張） |
| 版本 | v001 |
| 狀態 | Exported ／ Visually Verified（Blender Cycles 3 輪對照 + 烘焙前後特寫 + LOD0/1 並排 + GLB/FBX 清潔重匯驗證）／ In-game Verified：未驗 |
| 素材來源 | 原創模型與程序舊化；三視圖與情境圖在 `art/references/QN02b/`（`three-view-04.png`、`pharmacy-02.png`）；木紋基底是 ambientCG Wood060（CC0）照片，照片不進 repo（放 `workspaces/tooling/textures/Wood060` 或環境變數 `YC_PHOTO_TEX`），經多尺度舊化磨邊烘焙成獨立 PBR 圖集 |

# QN02b 青溪藥鋪 百子櫃

本批樣品確立 `QN02` 藥鋪的深暖褐舊木、舊銅拉環（磨亮邊緣 vs 凹溝暗包漿）、無字泛黃素紙籤三項核心材質標準。

## QN02b_Full 整面百子櫃（v001）

- **外型與參考對照**：依 `art/references/QN02b/three-view-04.png` 與 `pharmacy-02.png` 製作：四根落地立柱、頂底橫枋與側枋外露穿榫（出頭榫）、纖薄內凹側板、背面 10 塊寬度微差直拼木板、八欄七排（56 格）小抽屜。每格附圓形菊花銅泡墊片、U 形銅鼻、自然垂角舊銅拉環與無字泛黃素紙籤；3 格半開抽屜（`DrawerOpen_01..03`）為獨立物件，附完整抽屜木盒與內隔板。
- **高畫質細節（`Detail_*`）**：
  - `QN02b_Full_Detail_DrawerHerbs_LOD0`：三格半開抽屜內的乾藥材（切片根莖、紅棗乾、立體彎折乾草葉）。
  - `QN02b_Full_Detail_JoineryPins_LOD0`：四角榫卯 16 枚方形木銷釘。
- **尺寸與原點**：
  - 櫃體主體尺寸：`2.400 × 0.450 × 2.200 m`（含 3 格拉出一半抽屜總包絡：`2.400 × 0.609 × 2.200 m`）。
  - 原點位於底部中心 `(0, 0, 0)`，`min_z = 0.000 m`，正面朝 Blender `-Y`（FBX 匯出為 Y-up, -Z forward）。
- **三角面與 LOD**：
  - `LOD0`：70,804 tris（關閉 `Detail_*`：65,820 tris）
  - `LOD1`：34,652 tris（48.9%，輪廓與拉環／紙籤完整）
  - `LOD2`：10,375 tris（14.7%）
  - `Collision`：`QN02b_Full_Collision`（12 tris 完整櫃體外包盒）
- **材質與貼圖（`QN02b_Full/Textures/`）**：
  - `M_QN02b_Full_Wood`（2048×2048）：`Albedo` (sRGB)、`Normal` (OpenGL +Y)、`ORM` (R=AO, G=Roughness, B=Metallic)、`MaskURP` (R=Metallic, G=AO, A=Smoothness)
  - `M_QN02b_Full_Hardware`（1024×1024）：`Albedo`、`Normal`、`ORM`、`MaskURP`（舊銅拉環、素紙籤、乾藥材）
- **檔案清單（`art/exports/qingxi-interiors-c/QN02b/QN02b_Full/`）**：
  - `QN02b_Full_v001.blend`、`QN02b_Full_v001.glb`、`QN02b_Full_v001.fbx`、`model_info.json`、`Textures/`
- **預覽與對照圖（`art/previews/qingxi-interiors-c/QN02b/`）**：
  - 三輪對照表：`QN02b_Full_compare_v1.jpg`、`v2.jpg`、`v3.jpg`
  - 烘焙前後特寫並排：`QN02b_Full_pre_vs_post_bake.jpg`
  - LOD0 vs LOD1（關閉 `Detail_*`）並排：`QN02b_Full_LOD0_vs_LOD1.jpg`
  - GLB 烘焙後正式驗收渲染：`post_bake/QN02b_Full_{front,left,back,closeup}.png`
- **重建指令**：
  - 程序母檔：`blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02b.py`
  - 完整烘焙、LOD、碰撞與匯出：`blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02b_pipeline.py -- full`
