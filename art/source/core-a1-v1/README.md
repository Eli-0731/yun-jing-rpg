# core-a1-v1：青溪村（A1）核心組模型母稿與組裝腳本

| 欄位 | 內容 |
|---|---|
| 誰做的 | 核心組（z1nnz） |
| 工作包 | 12/01 A1 核心組清單、12/14 新區域、12/15 核心組接手的難件 |
| ID | ST01–ST13 故事地點；ZN01–ZN19（含 QR01–QR05、QR09、QR11、QR12、QS04、QP01–QP03、QB02、SM01） |
| 分支／PR | `art/core-1217-a1-models` |
| 版本 | 每件最新版（檔名上的 vNNN） |
| 狀態 | 母稿 + 腳本已進 Git；FBX／GLB 烘焙匯出在下一個 PR（`art/exports/core-a1-v1/`） |
| 素材來源 | 程序材質 `docs/standards/material-kit/ct_mats.py`；掃描貼圖 Poly Haven、ambientCG（CC0，不放進 repo） |

## 內容

- `blend/`：每件模型的最新 .blend 母稿（30 件）。
- `story/<ID>/*.py`：故事地點的建模腳本。
- `zones/zn*.py`：區域物件的建模腳本；`zones/village_zones.py` 把它們擺進村子並出對照圖。
- `a1_village.py`、`village_*.py`、`qx_house_*.py`、`a1_plan.py`：村子本體（地形、路、房屋、田、水）的組裝腳本。
- `annex/`：附屬小屋、院牆、新稻田的配置；`placement/`：房屋最終位置、區域位置、品質分級資料。

## 整個村子的 .blend 為什麼不在這裡

`A1_village_l16.blend` 單檔 2.79 GB（已壓縮），超過 GitHub LFS 單檔 2 GB 上限。
要重建：依序跑 `a1_village.py` → `village_story.py` → `zones/village_zones.py`（見各腳本開頭的用法）。
腳本裡的路徑目前寫死在 `D:/chengtian/4-素材與快取/a1-scene/`，掃描貼圖在 `D:/chengtian/tooling/textures/`。

## 第二批（12/17，分支 `art/core-1217-a1-models-2`）

- `blend/houses/`：H01–H26 村子現在用的版本（窗、門、灰牆、石腳升級版）、附屬小屋 A1–A3、院牆 YW、煉丹房 HA、窗件 QX_WindowKit。其中協作者工作包裡的房屋，原始設計與模型在 `art/exports/village-houses-b/`（Josh），這裡是核心組照同一設計提升材質後的版本。
- `blend/landmarks/`：BR01 石拱橋、LT01 石燈籠、PV01 六角亭、TS01 遮棚、PZ 廣場、PZ01 樹台、PZ02 石凳、MS01 布攤、攤位貨品。
- `blend/trees/`：GT02 老樟樹（遊戲用 v013）、WL01 柳樹、竹叢、柿子樹（pk4）、楓樹 A／B。
- `trees/*.py`：樹的建模腳本。
- 沒放：老樟樹高模 `camphor_hi.blend`（699 MB，村子渲染圖用；可用 `trees/camphor_cp50_approved.py` 重建）。

## 第三批（12/17，分支 `art/core-1217-a1-creek-chimney`）

| ID | 內容 | 母稿 | 腳本 |
|---|---|---|---|
| PL01 | 村口木牌樓（匾額留白） | `blend/landmarks/PL01_Archway_v003.blend` | `pl01_archway.py` |
| CH01 | 煙囪三款：a 石砌抹灰、b 青磚、c 陶管；`MOUTH_*` 是冒煙點。瓦直接接到磚邊，不做水泥圈 | `blend/landmarks/CH01_Chimney_v003.blend` | `ch01_chimney.py` |
| SM01 | 炊煙 v005：一團一團往上冒、越高越散。Blender 用體積，進 Unity 改粒子 | `blend/ZN18_Smoke_v005.blend` | `zones/zn18_smoke.py` |
| TR 桑樹 | 自然樹形兩棵，每棵約 36 萬面，進遊戲前要做 LOD | `blend/trees/TR_Mulberry_A_mn3.blend`、`TR_Mulberry_B_mn3b.blend` | `trees/broadleaf.py`（`BL_KIND=J JV=S`）、`trees/tree_gen.py` |

村子配置（`zones/village_zones.py` 新增的開關）：`paddy16` 稻田收成 4×4、`lamps3` 三根燈柱拆開、`mulberry` 田邊桑樹、`archway` 牌樓、`chimney` 煙囪和炊煙、`islet` 溪中小島。
目前村子版本 `A1_village_l19.blend`（2.4 GB，超過 LFS 單檔上限，不放進 repo）。小島提案圖在 `annex/`，前後對照在 `preview/`。

## 第四批（12/18，分支 `art/core-1218-a1-market-creek`）

| ID | 內容 | 母稿 | 腳本 |
|---|---|---|---|
| MS05 | 市集攤子七種：乾貨、布莊、陶器、菜、竹器、花草、蒸籠熱食。每攤 68–160 萬面，是高模，進遊戲前要做 LOD 和烘焙 | `blend/market/MS05_MarketStall_<種類>_v001.blend` | `ms02_stall.py`、`ms02_goods.py` |
| MS06 | 市集道具：油紙傘地攤兩款、傘下茶桌、茶桌、招子旗三色、燈籠彩旗繩（燈籠繩是廣場的世界座標） | `blend/market/MS06_MarketProps_v001.blend` | `ms03_props.py` |
| TR 柚子、木芙蓉、樹林闊葉樹 | 柚子 `yz3`／`yz3b`、木芙蓉 `fr5`／`fr5b`、樹林用 `wa1`／`wb1`／`wc1`（掃描葉） | `blend/trees/broadleaf_J_*.blend` | `trees/broadleaf.py` |

母稿裡的物件名和腳本檔名還是製作時的 `MS02_`／`ms02_`、`MS03_`／`ms03_`；`MS02` 這個 ID 屬於 Josh 的 `MS02_TimberStall_A`，所以這批正式 ID 用 MS05、MS06，烘焙匯出時一起改名。

村子配置（`zones/village_zones.py` 新增的開關）：`east` 東側茶田與小路、`lane` 民居巷、`verge`／`lawns`／`plaza2`／`banks` 路邊草、空草坪、樹台、地面，`market` 市集小街（拿掉舊的 MS01 攤子），`creek` 溪岸石牆與水邊石塊，`entrance` 村口菜園。
目前村子版本 `A1_village_l39.blend`（3 GB，超過 LFS 單檔上限，不放進 repo）。

算整個村子要 50–60 GB 記憶體。用 `bl.py` 開 Blender：一次只准一個，快用光時自動停掉，不會拖垮電腦。大遠景加 `tex1k`（貼圖最大 1024）。前後對照在 `preview/*_1218.jpg`。

## 第五批（12/18，分支 `art/core-1218-a1-mill-yard`）

這批是村子配置和腳本，沒有新的母稿。`zones/village_zones.py` 新增的開關，要照順序跑：

| 開關 | 腳本 | 內容 |
|---|---|---|
| `detail2` | `zones/detail2.py` | 橋頭不規則石板與燈柱、藥草園石邊、演武場木樁的石頭和草 |
| `mill` | `zones/mill.py` | 水磨坊換成 Josh 的 QB01a v005＋QB01b（`art/exports/qingxi-mill-vines-b`），加石砌基座、落水、小水閘、岸石、草花 |
| `road3` | `zones/road3.py` | 北邊入村路石板、柴堆、路緣石和花叢；村外大路兩側；炊煙改成連續的一條 |
| `yard3` | `zones/yard3.py` | 演武場圍欄和木樁換成粗圓木加麻繩；大路右邊補兩塊稻田 |

`zones/shrink.py` 先把貼圖縮成快取，再算圖就不會吃光記憶體。
目前村子版本 `A1_village_l50.blend`（3.3 GB，超過 LFS 單檔上限，不放進 repo）。前後對照在 `preview/*_1218.jpg`。
