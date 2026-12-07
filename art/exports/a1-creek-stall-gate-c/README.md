| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-11-28/C-150h-A1-pavilion-cottage-and-yard.md B 批（共同標準：00-150h-A1-共同標準.md） |
| ID | DK01（兩件：DK01_01–02）、MS04（四件：MS04_01–04）、GT01（四件：GT01_01–04） |
| 分支／PR | art/c-1128-dk-ms-gt-creek-stall-gate ／ #165 |
| 版本 | v001 |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，見下）／ Visually Verified（Blender 與 Unity 審圖、和概念圖同方向並排）／ In-game Verified：未驗（沒放進正式場景） |
| 素材來源 | 原創；三視圖參考在 `art/references/DK01/`、`art/references/MS04/`、`art/references/GT01/`；材質、瓦片貼圖與零件函式沿用 Josh 的 `art/source/village-houses-b/`，烘焙與貼圖輸出沿用 A 批的 `art/source/a1-pavilion-cottage-c/build_a1.py`（同一個專案內，都未複製、未修改）；木頭和石頭疊了 ambientCG 的照片掃描材質（CC0：Wood062、Wood060、Wood059、Rock020、Rock001），圖檔不放進 repo |
| 實際工時 | 約 1.6 小時（2026-12-01 22:15–23:55，三件三視圖、建模、烘焙與三輪修正、Unity 檢查與對圖）；12-07 木頭、竹子、石頭改疊照片掃描材質，再重建 10 件；工作包估 36 小時 |

# A1 青溪村 溪邊木平台、竹架貨台、院門（DK01、MS04、GT01）

11/28 工作包 B 批：DK01 溪邊木平台（兩件）、MS04 竹架貨台（四件）、GT01 院門（四件）。工作包要 DK01 先交樣品；照使用者的做法整批先做完，審查再慢慢看。這一批疊在 A 批（PV01、VH06，#147）的分支上，因為建置直接 import A 批的 `build_a1.py`。

**共同做法**
- 先生成三視圖（每件 4 張）、自評選一張（分數和取捨在 `art/references/<ID>/prompt.txt`），再建模。
- 木頭、石頭、瓦、竹、麻繩的顏色和舊化以 Josh 的 VL／VH 民居為準：直接用 `village-houses-b` 的材質（vh_wood、cr_mats、mk_mats、vl_mats）、VL 筒瓦板瓦（vl_roof）、竹盤竹簍（vh_court）和乾玉米（vl_lived）。
- 建置走 Josh 的流程（`build_village_houses_b.run`：合併、UV 圖集、烘焙、LOD、碰撞、FBX／GLB、十視圖、驗收），貼圖輸出用 A 批換好的 **Albedo／Normal／ORM（R AO、G 粗糙、B 金屬）／MaskURP（R 金屬、G AO、A 光滑）**。
- **照片掃描材質（12-07）**：木頭、竹子和石頭在 Josh 的程序材質上再疊一層 ambientCG 照片（CC0）。只取照片的明暗、粗糙度和高度變化，原本的顏色、苔、濕痕、磨損都保留（`photo_tex.py`）。木頭照片沿每根料的紋理方向貼（每塊板、每根梁柱各自錯開），所以木紋跟著板子走；石頭用世界座標六面投影。DK01 板面、梁和繫船柱用 Wood062，水中木樁用 Wood060，岸石用 Rock020；MS04 竹竿和竹片用 Wood059 拉長的細纖維（竹子的照片都是整面竹牆，貼不到單根竹竿上），不帶照片的色相；GT01 門框和門板用 Wood062，石牆和柱礎用 Rock001。照片不放進 repo：重建前先從 ambientCG 下載這五組 2K-JPG，解壓到 `workspaces/tooling/textures/<編號>/`（或用環境變數 `YC_PHOTO_TEX` 指到別的資料夾）。
- 貼圖：DK01、MS04 是一般件，一張 1024 圖集；GT01 比人高，一張 2048 圖集＋共用瓦片 `VL_RoofTiles_*`（1024，自帶 UV）。
- LOD0 不減細節；LOD1 約 50%、LOD2 約 15%（先拿掉小零件再塌縮）；瓦片每個 LOD 各自生成。草、苔、釘頭等小東西在 `Detail_Small`（標準畫質可關）。
- 碰撞：`<ID>_Collision`（Unity 用 MeshCollider）。
- 原點：底部中心、地面 z = 0；**DK01 例外：z = 0 是水面**，木樁往下插到 z = −0.72 m。Blender −Y 是正面（DK01 是水端、MS04 是客人站的那面、GT01 是巷子那面），FBX／Unity 是 −Z。
- 重建：`blender -b --factory-startup -P art/source/a1-creek-stall-gate-c/build_b.py -- <ID> --force`；概念圖對照：`art/source/a1-pavilion-cottage-c/render_concept.py`；Unity：`UNITY=<Unity.exe 6000.3.28f1> sh art/source/a1-creek-stall-gate-c/unity/run_unity_check.sh`。

**GT01 的門扇**：每扇門是自己的物件（`<ID>_DoorL_LOD0–2`、`<ID>_DoorR_LOD0–2`），原點在門軸上（Blender x = ±0.764、y = 0.05、z = 0；Unity 是 x = ±0.764、y = 0、z = 0.05），繞 Blender Z（Unity Y）轉就能開關：0° 是關，往院內（+Y）開，左扇角度為正、右扇為負。各件的靜止角度寫在 model_info 的 `parts.leaves`。門扇沒有碰撞（框、牆和屋簷有），遊戲裡要擋人的話在門扇物件上加 BoxCollider 跟著轉。兩側石牆斷面和 R01_DryStoneWall_Straight 一樣（0.62 m 厚、0.95 m 高），端面在 x = ±1.45 m（`Socket_Wall_L`／`_R`），R01 直段從那裡接出去。

### DK01_01_CreekPlatform 溪邊木平台（照三視圖）

溪邊木平台（照概念圖 4 左下；三視圖 DK01-cand-2）：板面 3 × 1.5 m、高出水面 0.4 m；z = 0 是水面，四根方木樁往下插到 z = -0.72 m（溪底）。水端兩根木樁高出板面 0.26 m 當繫船柱，中段兩根在板下；兩條縱向擱柵用木銷釘在樁內側、岸端擱在一塊扁平岸石上，上面三道橫梁、七片順向木板（長短不一、略翹、邊緣磨圓、板縫 1.6 cm、木銷固定）。靠水那一半顏色深、帶一點青苔色（潮濕）；木樁在水線有水痕和苔。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 溪邊（石拱橋旁） |
| 三視圖 | `art/references/DK01/`，選用 cand-2（91） |
| 尺寸（x × y × 高） | 2.22 × 3.16 × 1.40 m（含水面下的木樁 0.72 m） |
| 三角面 LOD0／1／2 | 21,952／10,976／3,290（50%／15%） |
| 物件／材質（每個 LOD） | 2 個物件（本體 1、Detail_Small 1）／1 個材質 |
| 圖集 | Albedo 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Main 180 |
| 碰撞 | 有（DK01_01_CreekPlatform_Collision） |
| 檔案 | `art/exports/a1-creek-stall-gate-c/DK01_01_CreekPlatform/DK01_01_CreekPlatform_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-creek-stall-gate-c/blend/DK01_01_CreekPlatform_v001.blend` |
| 預覽 | `art/previews/a1-creek-stall-gate-c/DK01_01_CreekPlatform/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | `art/previews/a1-creek-stall-gate-c/DK01_01_CreekPlatform/compare/DK01_01_CreekPlatform-vs-concept4.jpg` |
| Blender 驗收 | 全部通過（11 項） |

### DK01_02_CreekPlatformStep 溪邊木平台（帶低踏板、繫船繩）

溪邊木平台（舊一點的一座；三視圖 DK01-cand-2）：同 DK01_01 的平台，水端多一級低踏板（z 約 0.2 m，兩支短腳），一片換過的新板（顏色淺），左邊繫船柱繞著一段麻繩、垂到踏板；水端最外一片板短一截。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 溪邊 |
| 三視圖 | `art/references/DK01/`，選用 cand-2（91） |
| 尺寸（x × y × 高） | 2.22 × 3.60 × 1.39 m（含水面下的木樁 0.72 m） |
| 三角面 LOD0／1／2 | 27,614／13,807／4,139（50%／15%） |
| 物件／材質（每個 LOD） | 2 個物件（本體 1、Detail_Small 1）／1 個材質 |
| 圖集 | Albedo 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Main 161 |
| 碰撞 | 有（DK01_02_CreekPlatformStep_Collision） |
| 檔案 | `art/exports/a1-creek-stall-gate-c/DK01_02_CreekPlatformStep/DK01_02_CreekPlatformStep_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-creek-stall-gate-c/blend/DK01_02_CreekPlatformStep_v001.blend` |
| 預覽 | `art/previews/a1-creek-stall-gate-c/DK01_02_CreekPlatformStep/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | （同 DK01_01 的造型，見 DK01_01） |
| Blender 驗收 | 全部通過（11 項） |

### MS04_01_HerbRack 竹架貨台（照三視圖）

竹架貨台（照三視圖 MS04-cand-2）：四根立竹、前上方一根掛竿伸出立竹外，頂上側竿和後竿、背面交叉斜撐，每個接點用麻繩綁；0.8 m 一層竹板放三個竹盤（紅豆、小米、乾根切片），0.2 m 下層兩個竹簍（一個蓋布）。掛竿上一排倒掛的藥草束（綠葉、黃花、薰衣草紫）和兩串乾辣椒。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 廣場攤位 |
| 三視圖 | `art/references/MS04/`，選用 cand-2（92） |
| 尺寸（x × y × 高） | 2.60 × 1.12 × 2.00 m |
| 三角面 LOD0／1／2 | 110,452／55,226／16,566（50%／15%） |
| 物件／材質（每個 LOD） | 2 個物件（本體 1、Detail_Small 1）／1 個材質 |
| 圖集 | Albedo 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Main 79 |
| 碰撞 | 有（MS04_01_HerbRack_Collision） |
| 檔案 | `art/exports/a1-creek-stall-gate-c/MS04_01_HerbRack/MS04_01_HerbRack_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-creek-stall-gate-c/blend/MS04_01_HerbRack_v001.blend` |
| 預覽 | `art/previews/a1-creek-stall-gate-c/MS04_01_HerbRack/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | `art/previews/a1-creek-stall-gate-c/MS04_01_HerbRack/compare/MS04_01_HerbRack-vs-concept3.jpg` |
| Blender 驗收 | 全部通過（11 項） |

### MS04_02_HerbRackHerbs 竹架貨台（只賣藥草）

竹架貨台（只賣藥草）：同 MS04_01 的竹架，掛竿上全是藥草束，竹盤放乾根片、攤開的藥草和小米，下層一個竹簍。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 廣場攤位 |
| 三視圖 | `art/references/MS04/`，選用 cand-2（92） |
| 尺寸（x × y × 高） | 2.60 × 1.12 × 1.98 m |
| 三角面 LOD0／1／2 | 109,490／54,745／16,422（50%／15%） |
| 物件／材質（每個 LOD） | 2 個物件（本體 1、Detail_Small 1）／1 個材質 |
| 圖集 | Albedo 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Main 79 |
| 碰撞 | 有（MS04_02_HerbRackHerbs_Collision） |
| 檔案 | `art/exports/a1-creek-stall-gate-c/MS04_02_HerbRackHerbs/MS04_02_HerbRackHerbs_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-creek-stall-gate-c/blend/MS04_02_HerbRackHerbs_v001.blend` |
| 預覽 | `art/previews/a1-creek-stall-gate-c/MS04_02_HerbRackHerbs/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | （同 MS04_01 的造型，見 MS04_01） |
| Blender 驗收 | 全部通過（11 項） |

### MS04_03_HerbRackChilli 竹架貨台（辣椒玉米）

竹架貨台（辣椒和玉米）：掛竿上多串乾辣椒、兩束乾玉米，竹盤放紅豆、乾辣椒和小米。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 廣場攤位 |
| 三視圖 | `art/references/MS04/`，選用 cand-2（92） |
| 尺寸（x × y × 高） | 2.54 × 1.12 × 1.99 m |
| 三角面 LOD0／1／2 | 109,586／54,792／16,436（50%／15%） |
| 物件／材質（每個 LOD） | 2 個物件（本體 1、Detail_Small 1）／1 個材質 |
| 圖集 | Albedo 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Main 85 |
| 碰撞 | 有（MS04_03_HerbRackChilli_Collision） |
| 檔案 | `art/exports/a1-creek-stall-gate-c/MS04_03_HerbRackChilli/MS04_03_HerbRackChilli_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-creek-stall-gate-c/blend/MS04_03_HerbRackChilli_v001.blend` |
| 預覽 | `art/previews/a1-creek-stall-gate-c/MS04_03_HerbRackChilli/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | （同 MS04_01 的造型，見 MS04_01） |
| Blender 驗收 | 全部通過（11 項） |

### MS04_04_HerbRackClosed 竹架貨台（收攤後）

竹架貨台（收攤後）：掛竿上只剩幾束，一個竹盤立起來靠在後面，一個竹盤放根片，下層一個空竹簍。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 廣場攤位 |
| 三視圖 | `art/references/MS04/`，選用 cand-2（92） |
| 尺寸（x × y × 高） | 2.57 × 1.16 × 1.98 m |
| 三角面 LOD0／1／2 | 80,148／40,073／12,019（50%／15%） |
| 物件／材質（每個 LOD） | 2 個物件（本體 1、Detail_Small 1）／1 個材質 |
| 圖集 | Albedo 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Main 89 |
| 碰撞 | 有（MS04_04_HerbRackClosed_Collision） |
| 檔案 | `art/exports/a1-creek-stall-gate-c/MS04_04_HerbRackClosed/MS04_04_HerbRackClosed_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-creek-stall-gate-c/blend/MS04_04_HerbRackClosed_v001.blend` |
| 預覽 | `art/previews/a1-creek-stall-gate-c/MS04_04_HerbRackClosed/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | （同 MS04_01 的造型，見 MS04_01） |
| Blender 驗收 | 全部通過（11 項） |

### GT01_01_YardGate 院門（照三視圖）

院門（照三視圖 GT01-cand-2）：淨寬 1.6 m、總高約 2.6 m。兩根 0.2 m 方木柱立在石礎上，門楣下兩個雀替，柱頂挑頭托前後簷檁，短瓜柱托脊檁；上面一道小雙坡瓦簷（VL 筒瓦板瓦、望板、椽頭、博風板、瓦當、低正脊加圓脊瓦、兩端微翹）。兩扇直拼舊木門（四片板、兩道橫帶、斜撐、鐵門環），左扇關、右扇半開往院內；石門檻。兩側各一段 0.45 m 乾砌石牆（0.62 m 厚、0.95 m 高，和 R01 一樣），端面接 R01。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 民居巷 |
| 三視圖 | `art/references/GT01/`，選用 cand-2（92） |
| 尺寸（x × y × 高） | 2.90 × 1.62 × 2.60 m |
| 三角面 LOD0／1／2 | 28,758／14,379／4,269（50%／15%） |
| 物件／材質（每個 LOD） | 4 個物件（本體 1、門扇 2、Detail_Small 1）／2 個材質 |
| 圖集 | Albedo 2048；共用瓦片 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Main 253 |
| 碰撞 | 有（GT01_01_YardGate_Collision） |
| 檔案 | `art/exports/a1-creek-stall-gate-c/GT01_01_YardGate/GT01_01_YardGate_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-creek-stall-gate-c/blend/GT01_01_YardGate_v001.blend` |
| 預覽 | `art/previews/a1-creek-stall-gate-c/GT01_01_YardGate/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | （同 GT01_04 的造型，見 GT01_04） |
| Blender 驗收 | 全部通過（13 項） |

### GT01_02_YardGateShut 院門（兩扇關）

院門（兩扇都關）：同 GT01_01。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 民居巷 |
| 三視圖 | `art/references/GT01/`，選用 cand-2（92） |
| 尺寸（x × y × 高） | 2.90 × 1.62 × 2.60 m |
| 三角面 LOD0／1／2 | 28,802／14,402／4,276（50%／15%） |
| 物件／材質（每個 LOD） | 4 個物件（本體 1、門扇 2、Detail_Small 1）／2 個材質 |
| 圖集 | Albedo 2048；共用瓦片 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Main 252 |
| 碰撞 | 有（GT01_02_YardGateShut_Collision） |
| 檔案 | `art/exports/a1-creek-stall-gate-c/GT01_02_YardGateShut/GT01_02_YardGateShut_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-creek-stall-gate-c/blend/GT01_02_YardGateShut_v001.blend` |
| 預覽 | `art/previews/a1-creek-stall-gate-c/GT01_02_YardGateShut/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | （同 GT01_04 的造型，見 GT01_04） |
| Blender 驗收 | 全部通過（13 項） |

### GT01_03_YardGateOld 院門（舊）

院門（舊一點）：左扇缺一片門板，正脊上長草，瓦上苔多，兩扇都微開。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 民居巷 |
| 三視圖 | `art/references/GT01/`，選用 cand-2（92） |
| 尺寸（x × y × 高） | 2.90 × 1.62 × 2.64 m |
| 三角面 LOD0／1／2 | 28,806／14,404／4,276（50%／15%） |
| 物件／材質（每個 LOD） | 4 個物件（本體 1、門扇 2、Detail_Small 1）／2 個材質 |
| 圖集 | Albedo 2048；共用瓦片 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Main 257 |
| 碰撞 | 有（GT01_03_YardGateOld_Collision） |
| 檔案 | `art/exports/a1-creek-stall-gate-c/GT01_03_YardGateOld/GT01_03_YardGateOld_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-creek-stall-gate-c/blend/GT01_03_YardGateOld_v001.blend` |
| 預覽 | `art/previews/a1-creek-stall-gate-c/GT01_03_YardGateOld/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | （同 GT01_04 的造型，見 GT01_04） |
| Blender 驗收 | 全部通過（13 項） |

### GT01_04_YardGateHung 院門（掛辣椒玉米，照概念圖 6）

院門（照概念圖 6）：門楣臨巷那面、柱子外側釘子上掛兩串乾辣椒和一束五根的玉米，兩扇都開往院內。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 民居巷 |
| 三視圖 | `art/references/GT01/`，選用 cand-2（92） |
| 尺寸（x × y × 高） | 2.90 × 1.62 × 2.60 m |
| 三角面 LOD0／1／2 | 42,462／21,232／6,326（50%／15%） |
| 物件／材質（每個 LOD） | 4 個物件（本體 1、門扇 2、Detail_Small 1）／2 個材質 |
| 圖集 | Albedo 2048；共用瓦片 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Main 242 |
| 碰撞 | 有（GT01_04_YardGateHung_Collision） |
| 檔案 | `art/exports/a1-creek-stall-gate-c/GT01_04_YardGateHung/GT01_04_YardGateHung_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-creek-stall-gate-c/blend/GT01_04_YardGateHung_v001.blend` |
| 預覽 | `art/previews/a1-creek-stall-gate-c/GT01_04_YardGateHung/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | `art/previews/a1-creek-stall-gate-c/GT01_04_YardGateHung/compare/GT01_04_YardGateHung-vs-concept6.jpg` |
| Blender 驗收 | 全部通過（13 項） |


## 和概念圖的差別（自評）

- DK01_01 對概念圖 4（石拱橋旁的木平台）：**約 80%**。順向木板、板縫、水端兩根繫船柱、水端橫梁、四根樁、岸端擱在石上、舊木色都對得上。差別：概念圖的板面看起來離水較高（約 0.8 m），這件照工作包做 0.4 m；z = 0 是水面，擺的時候可依水位調。
- MS04_01 對概念圖 3（廣場右邊的竹架）：**約 80%**。竹架、綁繩、背面斜撐、頂竿倒掛的藥草束與辣椒、中層竹盤（紅豆、穀子）、下層竹簍都對得上。差別：概念圖的藥草束更粗、竹盤往前斜放，架邊還堆了更多籃子和麻袋（那些是別件小物）。
- GT01_04 對概念圖 6（巷子左邊的院門）：**約 78%**。兩根木柱、門楣、小瓦簷、往院內開的兩扇門、兩側乾砌石牆、柱外掛的辣椒串和玉米都對得上。差別：概念圖的柱子更粗、瓦簷連著旁邊房子的屋簷；瓦色比概念圖淺（Josh 共用瓦片，同 A 批）。
- 面數：MS04 的藥草束、綁繩和竹盤讓 LOD0 約 8–11 萬面（已從第一版約 24 萬減下來），是這批最重的；DK01 約 2.2–2.8 萬、GT01 約 2.9 萬（GT01_04 多了辣椒串和玉米，約 4.2 萬）。

## Unity 檢查

`art/source/a1-creek-stall-gate-c/unity/`（從 A 批那份改的）：把 FBX 和貼圖複製進 apps/game 暫存資料夾，依材質槽名接上 URP Lit，比對 model_info（尺寸 2 cm 內、最低點、各 LOD 三角面、物件數、材質數、圖集大小），加 LOD Group 與 MeshCollider，從背後打射線確認碰撞擋得住；GT01 另外檢查兩扇門是獨立物件、軸心在門軸上，並把門轉到關和全開確認是繞門軸轉。結果在 `art/previews/a1-creek-stall-gate-c/unity/report.txt`。跑完會刪掉暫存檔，不改 apps/game。

## 限制

- 沒有放進正式場景，也沒有在遊戲裡走過；FPS 與手機效能沒有測。
- DK01 的水、岸邊泥地由核心組做；平台的岸端擱在一塊扁石上，擺的時候石頭要半埋進岸。
- GT01 的瓦是 Josh 共用的淺藍灰 VL 瓦片（同 A 批），比概念圖淺；整體調深要核心組決定。
- MS04 的藥草束是一枝一枝的葉片（沒有葉片卡），面數較多；LOD1／LOD2 照比例減。
