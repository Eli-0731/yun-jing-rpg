| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-11-28/C-150h-A1-pavilion-cottage-and-yard.md A 批（共同標準：00-150h-A1-共同標準.md） |
| ID | PV01（兩件：PV01_01、PV01_02）、VH06（三件：VH06_01–VH06_03） |
| 分支／PR | art/c-1128-pv-vh-pavilion-and-cottage ／ [本批 PR](https://github.com/z1nnz/chengtian/pulls?q=is%3Apr%20author%3AEli-0731%20head%3Aart%2Fc-1128-pv-vh-pavilion-and-cottage) |
| 版本 | v001（檔名帶 `_v001`；之後改版另存 v002，不覆寫） |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，見下）／ Visually Verified（Blender 與 Unity 審圖、和概念圖同方向並排）／ In-game Verified：未驗（沒放進正式場景） |
| 素材來源 | 原創；三視圖參考在 `art/references/PV01/`、`art/references/VH06/`；材質、瓦片貼圖與零件函式沿用 Josh 的 `art/source/village-houses-b/`（同一個專案內，未複製、未修改）；沒有用外部掃描素材 |
| 實際工時 | 約 2 小時（2026-11-29 01:20–03:20，含三視圖、灰模、精修、烘焙等待與 Unity 檢查；工作包估 66 小時） |

# A1 青溪村 涼亭與小屋（PV01、VH06）

11/28 工作包 A 批的兩件大的：PV01 六角瓦頂涼亭（兩件）、VH06 披簷柴屋小屋（三件）。照工作包先做灰模（`art/previews/a1-pavilion-cottage-c/<ID>/clay/`，PV01_01–02、VH06_01–03 的灰模另有自己的 ID 名），比例對過三視圖後再精修上貼圖。

**共同做法**
- 先生成三視圖（每件 4 張）、自評選一張（分數和取捨在 `art/references/<ID>/prompt.txt`），再做灰模，最後精修。
- 牆、瓦、木頭、石頭的顏色和舊化以 Josh 的 VL 民居為準：直接用 `village-houses-b` 的材質（vl_mats、vh_wood、cr_mats）、VL 筒瓦板瓦（vl_roof、vh_roof）和零件函式（vh_court 的牆、窗）。小屋就是 VH 系列的同一套做法；涼亭的六角攢尖屋頂是把 VL 瓦片逐列鋪在六個斜面上，戧脊用 VL 的脊瓦。
- 建置走 Josh 的流程（`build_village_houses_b.run`：合併、UV 圖集、烘焙、LOD、碰撞、FBX／GLB、十視圖、驗收），只換掉兩處以符合 11/28 共同標準的貼圖格式：烘焙多一道 AO，輸出 **Albedo／Normal／ORM（R AO、G 粗糙、B 金屬）／MaskURP（R 金屬、G AO、A 光滑）**。屋瓦用 Josh 共用的 `VL_RoofTiles_*`（1024，自帶 UV），檔名維持原樣。
- 貼圖：比人大的件用 2048。小屋三張圖集（Main 灰泥與小物、Stone 石基牆腳、Wood 木構）＋共用瓦片；涼亭兩張圖集（Stone 含少量 Main 小物、Wood）＋共用瓦片。
- LOD0 不減細節；LOD1 約 50%、LOD2 約 15%（先拿掉小零件再塌縮）；瓦片每個 LOD 各自生成、不減面。草、釘頭等小東西在 `Detail_Small`（標準畫質可關）。
- 碰撞：`<ID>_Collision`（Unity 用 MeshCollider），門先不開。
- 原點：小屋是腳印（含披簷）中心、地面 z = 0；涼亭是亭子中軸、地面 z = 0。Blender −Y 是正面（門／入口），FBX／Unity 是 −Z。
- 重建：`blender -b --factory-startup -P art/source/a1-pavilion-cottage-c/build_a1.py -- <ID> --force`；灰模：`build_pv.py`、`build_vh.py`；概念圖對照：`render_concept.py`；Unity：`UNITY=<Unity.exe 6000.3.28f1> sh art/source/a1-pavilion-cottage-c/unity/run_unity_check.sh`。

### PV01_01_CreeksidePavilion 六角瓦頂涼亭（溪邊）

六角瓦頂涼亭（三視圖 PV01-cand-1，溪邊 (−28, 14)）：台基對角 4.0 m、高 0.42 m，亂石芯、四周鑿面條石與角石、頂上鋪石板，入口兩級石階朝 −Y。六根 0.27 m 圓木柱立在鼓形石礎上（柱圈對角 3.24 m），柱頭一圈額枋和穿枋，枋下一排掛落；五面矮欄杆內側有兩片木板座，入口那面敞開。屋頂六角攢尖，凹曲面，簷口 2.77 m，屋角往上往外翹，頂 3.98 m，寶頂到 4.50 m；VL 的筒瓦板瓦逐列鋪在六個面（共用 VL 瓦片貼圖），下有望板、椽子、封簷板，六條戧脊加圓脊瓦、角上捲起，寶頂是台座加圓珠。亭中一張石桌、三個石鼓凳。材質用 Josh 的 VL／VH 民居（舊木、長苔的石頭、VL 瓦），柱子是帶紅褐的舊木。碰撞：台基、台階、六柱、五面欄杆、石桌。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 溪邊 (−28, 14) |
| 三視圖 | `art/references/PV01/`，選用 cand-1（91） |
| 尺寸（x × y × 高） | 5.05 × 4.64 × 4.50 m |
| 三角面 LOD0／1／2 | 45,240／22,620／6,452（50%／14%） |
| 物件／材質（每個 LOD） | 2 個物件（本體 1、Detail_Small 1）／3 個材質 |
| 圖集 | Albedo 2048、Stone_Albedo 2048、Wood_Albedo 2048；共用瓦片 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Stone 248、Wood 195 |
| 碰撞 | 有（PV01_01_CreeksidePavilion_Collision） |
| 檔案 | `art/exports/a1-pavilion-cottage-c/PV01_01_CreeksidePavilion/PV01_01_CreeksidePavilion_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-pavilion-cottage-c/blend/PV01_01_CreeksidePavilion_v001.blend` |
| 預覽 | `art/previews/a1-pavilion-cottage-c/PV01_01_CreeksidePavilion/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | `art/previews/a1-pavilion-cottage-c/PV01_01_CreeksidePavilion/compare/PV01_01_CreeksidePavilion-vs-concept1.jpg`；`art/previews/a1-pavilion-cottage-c/PV01_01_CreeksidePavilion/compare/PV01_01_CreeksidePavilion-vs-concept5.jpg` |
| Blender 驗收 | 全部通過（9 項） |

### PV01_02_TeaPavilion 六角瓦頂涼亭（出口路茶亭）

六角瓦頂涼亭第二種（出口路的茶亭）：亭身同 PV01_01，入口三級石階；亭中改成一張長木茶几、兩張矮凳、一個陶爐上坐鐵壺、三個茶杯。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 出口路 |
| 三視圖 | `art/references/PV01/`，選用 cand-1（91） |
| 尺寸（x × y × 高） | 5.05 × 5.06 × 4.50 m |
| 三角面 LOD0／1／2 | 47,530／23,764／6,796（50%／14%） |
| 物件／材質（每個 LOD） | 2 個物件（本體 1、Detail_Small 1）／3 個材質 |
| 圖集 | Stone_Albedo 2048、Wood_Albedo 2048；共用瓦片 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Stone 253、Wood 187 |
| 碰撞 | 有（PV01_02_TeaPavilion_Collision） |
| 檔案 | `art/exports/a1-pavilion-cottage-c/PV01_02_TeaPavilion/PV01_02_TeaPavilion_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-pavilion-cottage-c/blend/PV01_02_TeaPavilion_v001.blend` |
| 預覽 | `art/previews/a1-pavilion-cottage-c/PV01_02_TeaPavilion/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | `art/previews/a1-pavilion-cottage-c/PV01_02_TeaPavilion/compare/PV01_02_TeaPavilion-vs-concept5.jpg` |
| Blender 驗收 | 全部通過（9 項） |

### VH06_01_WoodshedCottage 披簷柴屋小屋（照三視圖）

披簷柴屋小屋（三視圖 VH06-cand-2）：單間白灰牆小屋，牆 4.2 × 4.3 m，坐在 0.3 m 亂石基上，屋脊順著長向，VL 的筒瓦與板瓦、屋脊兩端低調起翹。正面一扇木板門（石門檻、門前踏石）和一扇格窗。東側山牆外一道 1.35 m 深的單坡木板披簷，兩根木柱，簷下靠山牆堆劈柴，一邊劈柴墩插著斧頭、一邊竹簍。牆、瓦、木、石的顏色和舊化用 Josh 的 VL／VH 民居材質（老人家：舊木、補過的灰泥、石腳長苔）。碰撞：屋子連石基（門關著）、門前踏石、柴堆、披簷兩根柱。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 民居巷 |
| 三視圖 | `art/references/VH06/`，選用 cand-2（91） |
| 尺寸（x × y × 高） | 6.38 × 5.25 × 4.92 m |
| 三角面 LOD0／1／2 | 59,650／29,825／8,548（50%／14%） |
| 物件／材質（每個 LOD） | 2 個物件（本體 1、Detail_Small 1）／4 個材質 |
| 圖集 | Albedo 2048、Stone_Albedo 2048、Wood_Albedo 2048；共用瓦片 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Main 244、Stone 304、Wood 139 |
| 碰撞 | 有（VH06_01_WoodshedCottage_Collision） |
| 檔案 | `art/exports/a1-pavilion-cottage-c/VH06_01_WoodshedCottage/VH06_01_WoodshedCottage_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-pavilion-cottage-c/blend/VH06_01_WoodshedCottage_v001.blend` |
| 預覽 | `art/previews/a1-pavilion-cottage-c/VH06_01_WoodshedCottage/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | `art/previews/a1-pavilion-cottage-c/VH06_01_WoodshedCottage/compare/VH06_01_WoodshedCottage-vs-concept6.jpg` |
| Blender 驗收 | 全部通過（11 項） |

### VH06_02_WoodshedCottageMirror 披簷柴屋小屋（左右對調、晾竿）

披簷柴屋小屋第二種：VH06_01 左右對調，披簷在西側山牆，門在窗的右邊，披簷口下多一根晾衣竹竿。其餘同 VH06_01。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 民居巷 |
| 三視圖 | `art/references/VH06/`，選用 cand-2（91） |
| 尺寸（x × y × 高） | 6.38 × 5.25 × 4.92 m |
| 三角面 LOD0／1／2 | 60,464／30,232／8,670（50%／14%） |
| 物件／材質（每個 LOD） | 2 個物件（本體 1、Detail_Small 1）／4 個材質 |
| 圖集 | Albedo 2048、Stone_Albedo 2048、Wood_Albedo 2048；共用瓦片 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Main 241、Stone 315、Wood 141 |
| 碰撞 | 有（VH06_02_WoodshedCottageMirror_Collision） |
| 檔案 | `art/exports/a1-pavilion-cottage-c/VH06_02_WoodshedCottageMirror/VH06_02_WoodshedCottageMirror_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-pavilion-cottage-c/blend/VH06_02_WoodshedCottageMirror_v001.blend` |
| 預覽 | `art/previews/a1-pavilion-cottage-c/VH06_02_WoodshedCottageMirror/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | （同 VH06_01 的造型，見 VH06_01） |
| Blender 驗收 | 全部通過（11 項） |

### VH06_03_WoodshedCottageKept 披簷柴屋小屋（打理過的一間）

披簷柴屋小屋第三種：有人勤快打理的一間（VL 的「diligent」材質：灰泥補過較新、青苔少、有幾片新瓦），門在正中，沒有披簷的那面山牆開一扇小窗。其餘同 VH06_01。

| 項目 | 數字 |
|---|---|
| 擺放 | A1 民居巷 |
| 三視圖 | `art/references/VH06/`，選用 cand-2（91） |
| 尺寸（x × y × 高） | 6.38 × 5.25 × 4.92 m |
| 三角面 LOD0／1／2 | 60,802／30,401／8,719（50%／14%） |
| 物件／材質（每個 LOD） | 2 個物件（本體 1、Detail_Small 1）／4 個材質 |
| 圖集 | Albedo 2048、Stone_Albedo 2048、Wood_Albedo 2048；共用瓦片 1024 |
| 貼圖密度（看得到的面，中位數 px/m） | Main 245、Stone 304、Wood 134 |
| 碰撞 | 有（VH06_03_WoodshedCottageKept_Collision） |
| 檔案 | `art/exports/a1-pavilion-cottage-c/VH06_03_WoodshedCottageKept/VH06_03_WoodshedCottageKept_v001.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-pavilion-cottage-c/blend/VH06_03_WoodshedCottageKept_v001.blend` |
| 預覽 | `art/previews/a1-pavilion-cottage-c/VH06_03_WoodshedCottageKept/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | （同 VH06_01 的造型，見 VH06_01） |
| Blender 驗收 | 全部通過（11 項） |


## 和概念圖的差別（自評）

- PV01 對概念圖 5（出口路遠處的茶亭）：六角攢尖、翹角、寶頂、柱子和欄杆的比例都對得上，自評約 85%。
- PV01 對概念圖 1（溪邊的亭子）：概念圖 1 畫的是長方形的歇山頂亭子，工作包寫六角攢尖，這裡照工作包做，所以輪廓不同，自評約 65%。若溪邊那座要照概念圖 1 改成長方形，請在 PR 說。
- VH06 對概念圖 6（巷底那間）：白灰牆、木構、黛瓦、屋脊兩端起翹一致；概念圖那間較長、屋面較緩、牆上爬藤多（爬藤由核心組做），自評約 75%。
- 屋瓦和脊瓦的顏色就是 Josh 民居用的那一套（偏淺的藍灰），在 Blender 中性光下看起來比概念圖淺；概念圖的瓦較深，進場景後看光線再決定是否整體調深（要調的話是 VL 共用瓦片貼圖，影響所有民居，需核心組決定）。

## Unity 檢查

`art/source/a1-pavilion-cottage-c/unity/`：把 FBX 和貼圖複製進 apps/game 暫存資料夾，依材質槽名接上 URP Lit，比對 model_info（尺寸 2 cm 內、底在 y = 0、各 LOD 三角面、物件數、材質數、2048 圖集），加 LOD Group 與 MeshCollider，從背後打一條 0.8 m 高的射線確認碰撞擋得住，並輸出審圖。結果在 `art/previews/a1-pavilion-cottage-c/unity/report.txt`。跑完會刪掉暫存檔，不改 apps/game。

## 限制

- 沒有放進正式場景，也沒有在遊戲裡走過；FPS 與手機效能沒有測。
- 小屋寬 6.38 m（工作包寫 6 × 5 × 5 m）：多出來的是屋簷出挑和披簷板。
- 門不能開（共同標準允許先不開）。
- PV01 的掛落是簡化的步步錦格子（木條），不是雕花。
