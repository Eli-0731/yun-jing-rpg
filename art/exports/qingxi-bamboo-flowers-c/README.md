| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-12-04/C-150h-bamboo-wood-flowers.md（第一批 QP04a–QP04c、QP07；第二批樣品 QP05） |
| ID | QP04a 低竹籬、QP04b 交叉竹籬、QP04c 密直竹籬、QP07 田邊竹樁、QP05 柴棚（木板頂一款） |
| 分支／PR | art/c-1204-qp-bamboo ／ 尚未開；QP05 在 art/c-1204-qp-wood ／ 樣品送審（草稿 PR） |
| 版本 | v001（第一版，檔名不帶版號；之後改版另存 v002，不覆寫） |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，170 項全部通過；QP05 另跑一次，8 項全部通過）／ Visually Verified（Blender 審圖）／ In-game Verified：未驗（沒放進正式場景） |
| 素材來源 | 原創；三視圖在 `art/references/QP04a/`、`QP04b/`、`QP04c/`、`QP07/`、`QP05/`，選圖和取捨寫在各自的 `prompt.txt` |

# 青溪的竹籬笆和田邊竹樁：QP04a 低竹籬、QP04b 交叉竹籬、QP04c 密直竹籬、QP07 田邊竹樁

12/04 C 包第一批。三種竹籬笆每段 2 m，可以一段接一段排；田邊竹樁五根、樁間麻繩兩條。

**共同做法**
- 每件先出三視圖（各 4 張）、自評挑一張，分數和「哪裡不要照做」寫在 `art/references/<ID>/prompt.txt`，再建模。
- 單位公尺，Blender −Y 是正面（FBX／Unity 是 −Z）。原點在底部中心 z = 0；例外寫在各件說明（轉角、端頭、繩子）。
- **每根竹子都是自己的幾何**：粗細沿長度變、整根微彎，竹節是凸起的一圈（節下有一道細腰），頂端斜切或平切時是**中空的**：竹壁厚度、切口和裡面一直到下面（最多 5 cm）的節都做出來；有的頂端折斷成鋸齒，有的竹身有一道真的凹下去的直裂縫。
- **竹的材質是掃描**：ambientCG 的竹子掃描是一整排竹竿並排的照片。每根模型竹子只取照片裡**一根**竹竿：繞竹身一圈取那根竹竿中間的一條（左右鏡像，接縫看不出），長度方向沿著照片往下。`qp_culm_scan.py` 先找出照片裡每根竹竿的中心和竹節所在的列，存在 `qp_culm_nodes.json`，建模時竹節凸起的位置就照那根竹竿的竹節放，所以**照片上的節線剛好落在凸起的節上**。上面再疊：節下的白粉（青竹多、老竹少）、褐色斑點和縱向暗紋、灰白的曬舊斑、細直纖維、裂縫壓暗、切口的淡色竹肉、靠地面的泥。
- 新舊分四種：青竹（Bamboo001A）、黃竹（Bamboo001B）、褐黃老竹（Bamboo001C）、曬到灰白的老竹（Bamboo001C 降飽和）。每根竹子再有自己一點深淺、冷暖的差別。
- **麻繩**：Rope001 掃描沿繩子貼。竹樁和橫竹的接頭是 X 形綁法（一個方向三圈、另一個方向兩圈疊在上面）加一個結和兩小段繩尾；細直條和菱格交叉點是小一號的 X 綁。繩子貼在竹面外約 1.2 mm（加上竹節凸起的高度），不咬進竹子：咬進去的繩子在穿出竹面的地方會有一段和竹面幾乎重合的面，引擎裡會閃。
- **接頭**：三種竹籬每段兩端都是**半根接頭樁**（同一根樁做好以後放在 x = ±1、從中間剖開），兩段相接剛好拼成一整根；橫竹在接頭剛好切在樁的中線，切口被綁繩蓋住。接頭的半根樁和綁繩在每一段都一樣，所以相鄰兩段的兩半完全對得上。綁繩在剖面上不補面（繩子兩個方向在那裡交疊，補面會互相重疊），竹子的剖面補平。
- **端頭**：每種一款，右端收尾、左端是接頭。一排的左端用同一件 x 縮放 −1（Unity 支援負縮放）。
- 一件一張圖集：竹籬每段 2 m 比人大，用 2048；竹樁和繩子比人小，用 1024。Albedo（sRGB）、Normal（OpenGL +Y）、ORM（R AO、G 粗糙、B 金屬）、MaskURP（R 金屬、G AO、A 光滑）。
- LOD0 不刪細節，LOD1 約 50%、LOD2 約 15%。
- 竹籬、竹樁有 `<ID>_Collision`（外框盒，Unity 用 MeshCollider、不顯示）；樁間麻繩不擋路，沒有碰撞，`model_info.json` 寫 `collision: false`。
- **豆藤**（QP04b 的兩款）：藤莖沿菱格竹條往上纏、爬到上橫竹再垂下一段，B 款先纏著中柱往上。葉子是三出複葉，每片小葉是一張照小葉輪廓切的彎網格（沿中脈對折、葉尖下垂），UV 對著 Leaf001 掃描的那片葉子，所以掃描的葉脈順著小葉走；老葉深、嫩葉淺，幾片黃葉、少數有蟲洞。另有白紫色的小豆花和下垂的綠豆莢。沒有透明貼圖、沒有葉片卡。材質雙面（`model_info` 的 `double_sided`），頂點色 COLOR_0 寫灰階明暗、第二組 UV「Wind」寫風的權重和相位，和 `undergrowth-c` 一樣（竹子和繩子的權重是 0、頂點色白）。葉子生完會檢查：平貼在藤莖、豆莢或另一片葉子上的小葉（1.3 mm 內）整片拿掉，免得在引擎裡閃。
- 每件匯出 `.blend`、`.fbx`（LOD0–2＋碰撞）、`.glb`、`model_info.json`、`validation.json`。
- 驗收：`blender -b <export.blend> -P art/source/qingxi-bamboo-flowers-c/validate_qp.py -- --qa <blender-asset-qa scripts>`，檢查原點、LOD 比例、碰撞、貼圖尺寸與色彩空間、未套用縮放，以及網格檢查（共面重疊 1 mm、懸空、法線、退化面、UV）。
- 烘焙中間檔和掃描照片不進 repo：照片放 `workspaces/tooling/textures/<名稱>/`（或環境變數 `YC_PHOTO_TEX`），中間檔寫到 `workspaces/tooling/bake-cache/qingxi-bamboo-flowers-c/`。用到的都是 ambientCG 的 CC0 掃描（2K JPG）：竹 Bamboo001A、Bamboo001B、Bamboo001C，繩 Rope001，葉 Leaf001。仍是程序材質的：豆藤的莖、豆莢和豆花（在 ambientCG 找過，沒有這種尺寸的植物掃描）。從 `https://ambientcg.com/get?file=<名稱>_2K-JPG.zip` 下載解壓到同名資料夾即可重建；匯出的圖集已經烘好，Unity 不需要這些照片。
- Unity：`UNITY=<Unity.exe 6000.3.28f1> sh art/source/qingxi-bamboo-flowers-c/unity/run_unity_check.sh`，結果在 `art/previews/qingxi-bamboo-flowers-c/unity/report.txt`。21 件全部通過（尺寸、原點、每層 LOD 三角面和物件數、材質和貼圖、圖集尺寸、碰撞射線、豆藤的雙面材質和每層 LOD 的風資料），報告 170 項 PASS、0 FAIL；這個檢查只把模型暫時複製進專案，跑完刪掉，`apps/game` 沒有變動。
- 不寫幀率，也沒有在手機上驗證。

## 重建

在 repo 根目錄；`B` 是 Blender 4.5.3，掃描照片放在 `workspaces/tooling/textures/`。

| 做什麼 | 指令 |
|---|---|
| 找出竹子掃描每根竹竿的中心和竹節（已存 `qp_culm_nodes.json`，換掃描才要重跑） | `python art/source/qingxi-bamboo-flowers-c/qp_culm_scan.py workspaces/tooling/textures art/source/qingxi-bamboo-flowers-c/qp_culm_nodes.json Bamboo001B` |
| 建模、烘焙、LOD、匯出一件 | `B -b --factory-startup -P art/source/qingxi-bamboo-flowers-c/build_qp_export.py -- <模組> <件>`，模組 `build_qp04a`（Straight_A／B／C、Corner、End）、`build_qp04b`（Straight_A／B、Vine_A／B、End）、`build_qp04c`（Straight_A／B、Gap、End）、`build_qp07`（Stake_A–E、Rope_A／B） |
| 驗收一件 | `B -b art/exports/qingxi-bamboo-flowers-c/<ID>/<件>/<件>.blend -P art/source/qingxi-bamboo-flowers-c/validate_qp.py -- --qa <blender-asset-qa scripts>` |
| 小場景（三種竹籬各接成 8 m、竹樁拉繩、轉角接兩段） | `B -b --factory-startup -P art/source/qingxi-bamboo-flowers-c/qp_scene.py -- <輸出資料夾>` |
| Unity 匯入檢查 | `UNITY=<Unity.exe 6000.3.28f1> sh art/source/qingxi-bamboo-flowers-c/unity/run_unity_check.sh` |

程式：`qp_bamboo.py`（竹竿、剖竹條、麻繩、X 綁、接頭剖開、材質）、`qp_plants.py`（豆藤）、`qp_scan.py`（掃描貼圖）、`build_qp04a.py`／`build_qp04b.py`／`build_qp04c.py`／`build_qp07.py`（各件）、`qp_common.py`（烘焙、LOD、匯出，和 12/07 的共用工具相同）。

## 件表

| 件 | 名稱 | 外框 m（寬 × 深 × 高） | 三角面 LOD0 / 1 / 2 | 圖集 | 碰撞 | 其他 | 驗收 |
|---|---|---|---|---|---|---|---|
| `QP04a_Corner` | 低竹籬轉角 | 1.10 × 1.11 × 0.72 | 33,884 / 16,942 / 5,080 | 2048 | 有 | — | PASS |
| `QP04a_End` | 低竹籬端頭 | 2.05 × 0.16 × 0.71 | 40,698 / 20,349 / 6,098 | 2048 | 有 | — | PASS |
| `QP04a_Straight_A` | 低竹籬直段 A | 2.00 × 0.16 × 0.69 | 35,708 / 17,853 / 5,355 | 2048 | 有 | — | PASS |
| `QP04a_Straight_B` | 低竹籬直段 B | 2.00 × 0.16 × 0.70 | 36,452 / 18,226 / 5,463 | 2048 | 有 | — | PASS |
| `QP04a_Straight_C` | 低竹籬直段 C | 2.00 × 0.16 × 0.69 | 35,340 / 17,670 / 5,293 | 2048 | 有 | — | PASS |
| `QP04b_End` | 交叉竹籬端頭 | 2.06 × 0.19 × 1.26 | 55,736 / 27,867 / 8,356 | 2048 | 有 | — | PASS |
| `QP04b_Straight_A` | 交叉竹籬直段 A | 2.00 × 0.18 × 1.24 | 52,982 / 26,490 / 7,942 | 2048 | 有 | — | PASS |
| `QP04b_Straight_B` | 交叉竹籬直段 B | 2.00 × 0.18 × 1.24 | 52,426 / 26,212 / 7,860 | 2048 | 有 | — | PASS |
| `QP04b_Vine_A` | 交叉竹籬帶豆藤 A | 2.02 × 0.35 × 1.28 | 75,102 / 37,550 / 11,236 | 2048 | 有 | 風、雙面 | PASS |
| `QP04b_Vine_B` | 交叉竹籬帶豆藤 B | 2.01 × 0.33 × 1.26 | 74,919 / 37,459 / 11,202 | 2048 | 有 | 風、雙面 | PASS |
| `QP04c_End` | 密直竹籬端頭 | 2.04 × 0.14 × 1.40 | 61,714 / 30,856 / 9,253 | 2048 | 有 | — | PASS |
| `QP04c_Gap` | 密直竹籬缺幾根 | 2.00 × 0.14 × 1.39 | 52,468 / 26,234 / 7,870 | 2048 | 有 | — | PASS |
| `QP04c_Straight_A` | 密直竹籬直段 A | 2.00 × 0.12 × 1.39 | 60,000 / 29,999 / 8,998 | 2048 | 有 | — | PASS |
| `QP04c_Straight_B` | 密直竹籬直段 B | 2.00 × 0.12 × 1.40 | 60,118 / 30,059 / 9,010 | 2048 | 有 | — | PASS |
| `QP07_Rope_A` | 樁間麻繩 A | 1.88 × 0.02 × 0.09 | 684 / 342 / 102 | 1024 | 無 | 掛 z = 0.725 | PASS |
| `QP07_Rope_B` | 樁間麻繩 B | 1.88 × 0.04 × 0.13 | 1,044 / 522 / 156 | 1024 | 無 | 掛 z = 0.68 | PASS |
| `QP07_Stake_A` | 田邊竹樁 A | 0.24 × 0.12 × 1.24 | 4,224 / 2,112 / 632 | 1024 | 有 | — | PASS |
| `QP07_Stake_B` | 田邊竹樁 B | 0.22 × 0.11 × 1.02 | 3,872 / 1,936 / 580 | 1024 | 有 | — | PASS |
| `QP07_Stake_C` | 田邊竹樁 C | 0.23 × 0.12 × 1.13 | 4,650 / 2,324 / 696 | 1024 | 有 | — | PASS |
| `QP07_Stake_D` | 田邊竹樁 D | 0.22 × 0.11 × 0.93 | 4,096 / 2,048 / 614 | 1024 | 有 | — | PASS |
| `QP07_Stake_E` | 田邊竹樁 E | 0.24 × 0.13 × 1.30 | 4,952 / 2,476 / 742 | 1024 | 有 | — | PASS |

外框寬是 x（沿籬笆），深是 y，高是 z。驗收 21 件全部 PASS。

## 怎麼排

- **竹籬一段接一段**：每段中心距 2 m，接頭在 x = ±1。一排的右端放 `End`，左端放同一件 `End` 再把 x 縮放 −1。中間的直段可以任意排，也可以 180° 轉（背面的綁法比較少，但看得過去）。
- **QP04a 轉角**：原點在轉角樁的樁腳，兩條 1 m 的臂往 +x 和 +y。+x 臂接直段照原方向放在 (2, 0)；+y 臂的正面朝 −x，接上去的直段要轉 −90° 放在 (0, 2)。`art/previews/qingxi-bamboo-flowers-c/scene/corner.jpg` 就是這樣接的。
- **QP07**：竹樁 2 m 一根，繩子放在兩根樁中間、z = `mountOffsetZ`（Rope_A 0.725、Rope_B 0.68），繩頭剛好搭在上面那道繩箍上。
- `End`、`Corner` 和傾斜的竹樁外框不置中，`model_info.json` 的 `origin_x_centre_m`、`origin_note` 寫了原點在哪。

## 和設計圖對照（三輪）

用工作包的 `tools/render_item.py`（白天同一盞太陽、正面／左側／背面／特寫、1.75 m 人形尺）和 `tools/compare.py`，四件代表：QP04a_Straight_A、QP04b_Vine_A、QP04c_Gap、QP07_Stake_C。第一輪和最後一輪在 `art/previews/qingxi-bamboo-flowers-c/review/`（`*_vs_design_v1.jpg`、`*_vs_design_v3.jpg`）。

| 輪 | 差最多的一點 | 改了什麼 |
|---|---|---|
| 1 → 2 | 竹子太鮮黃、看起來太新（設計圖是曬舊的褐黃）；低竹籬的細直條太稀（E2、H2 約 15 cm 一根，上下兩道都綁）；田邊竹樁只有一道兩圈的繩（A1、A2 是上下兩道粗繩箍） | 四種竹色都降飽和、壓暗；低竹籬直條 13–15 根，每根上下兩道都綁；竹樁改成 z = 0.80、0.30 m 兩道各四圈 |
| 2 → 3 | 近看竹皮太乾淨：竹節沒有一圈深色線，褐色縱紋和斑點太淡 | 竹節凸起那一圈加深褐色（並且比較粗糙，不反光），縱向暗紋和斑點加強 |

每一輪都重新烘焙、匯出、驗收全部 21 件，所以每件的貼圖都是第三輪的材質。

## 小場景

`art/previews/qingxi-bamboo-flowers-c/scene/`：`overview.jpg`（全部）、`QP04a_run.jpg`／`QP04b_run.jpg`／`QP04c_run.jpg`（各一排 8 m：鏡像的端頭＋兩段＋端頭）、`*_joint.jpg`（兩段相接的接頭特寫：半根樁拼成一整根、橫竹連續）、`QP07_run.jpg`／`QP07_closeup.jpg`（五根竹樁拉繩）、`corner.jpg`（轉角接兩段直段）。都是用匯出的 LOD0 和烘好的圖集拍的，旁邊有 1.75 m 人形尺。

## 還不夠好的地方

- 設計圖是傍晚的金色光，這裡的驗收渲染是白天，比的是形狀和材質；竹子沒有照夕陽調成橘色。
- 只有四件代表做了三輪對照，其他 17 件跟著同一套材質和做法改，沒有各自對設計圖拍對照圖（它們的烘焙前後對照、LOD 對照在 `art/previews/qingxi-bamboo-flowers-c/<ID>/`）。
- 竹子掃描的取樣方式是「一根竹竿中間的一條、繞一圈鏡像」，近看竹身會看到幾條由鏡像造成的對稱縱紋。
- 竹節深色環在側光下不算明顯；近看還是比設計圖淡一點。
- 繩子貼在竹面外約 1.2 mm，不咬進竹子（原因見上面「麻繩」）；近距離側看，繩圈和竹子之間有一條很細的縫。
- 豆藤的莖、豆莢、豆花是程序材質；有 2–3 片小葉因為平貼在別的東西上被整片拿掉。
- QP04c 一段約 5–6 萬三角面、QP04b 帶豆藤約 7.5 萬，是這批最重的；LOD1／LOD2 照規定減到 50％／15％，遠處用 LOD2。沒有實測幀率，也沒有在手機上驗證。
- 樣品（QP04a 直段）沒有先單獨送審就把整批做完了，審查時如果要改做法，整批會一起改。

# 青溪柴棚 QP05：木板頂（第二批樣品）

一座小柴棚，背面靠牆放。棚裡 130 根劈柴，柴縫後半段另塞 412 根細木條，門前掉了三根。只做了木板頂這一款，先當樣品審。

| 件 | 名稱 | 外框 m（寬 × 深 × 高） | 三角面 LOD0 / 1 / 2 | 圖集 | 碰撞 | 驗收 |
|---|---|---|---|---|---|---|
| `QP05_Board_A` | 木板頂柴棚 | 棚體 2.03 × 0.71 × 1.50；連門前掉落的柴深 1.04 | 164,242 / 82,117 / 24,533 | 3 張 2048（Stack、Frame、Roof） | 有 | PASS |

- **柴**：十二種劈法（對半、四分之一、薄楔、帶樹皮的邊板、去心、小圓枝等），每一根的粗細、輪廓、裂縫、長度和顏色都另外算，沒有整根複製。鋸面的年輪圍著那根柴自己的樹心，裂縫是真的凹下去的縫，外側留樹皮。
- **堆法**：由下往上一根一根放，先找位置，再把整根網格往下放到碰到下面的柴為止，所以每根都有東西撐著。接觸的地方互相吃進約 1 mm，近看不會有縫。
- **棚架**：四根沒削皮的細圓木柱，柱頂挖弧形凹口，前後兩根長樑躺在凹口裡，麻繩從樑上斜拉過柱子、扣在柱上的木釘下面；左右的橫木綁在柱子外側較低的地方，不和樑撞在同一個高度。
- **屋頂**：舊木板前後向，由背面往正面微降。下層七片排到只剩 1–2 cm 的縫，上層六片蓋住每一條縫；長短不齊，板頭爛成鋸齒狀，幾片缺角，上層略歪。從正上方看，屋頂範圍透光 0.04%。前後長樑正上方各有一根壓木，照板面的高低微彎，每一根都壓到全部六片上層板（最大間隙 0.3 mm），兩端用麻繩束到長樑。和 `village-houses-b` 的 H21 柴棚（七片並排的板、椽條、石墊、圓木柴、砧木）輪廓不同。
- **麻繩**：`art/source/qingxi-bamboo-flowers-c/qp_lash.py`，之後的 QP06a 圍籬和 QP06b 木樁可以直接用。繩線先大略繞出來，再對著真正的木頭網格拉緊，所以會跟著樹皮和彎度走，一圈圈並排；`square` 綁交叉的柱和橫桿，`over_peg` 把樑拉到木釘，`cinch` 把上下兩根平行的木頭束在一起，`collar` 單純繞一根。繩徑 9 mm，三股絞紋。
- **材質**：ambientCG CC0 掃描 TreeEnd002（鋸面）、Wood059（劈面）、Wood062（舊木板）、Bark012（樹皮）、Rope001（麻繩），疊上曬灰、靠地面的濕痕和屋頂的苔。照片不進 repo。
- **三張圖集**：柴（Stack）；柱、樑、壓木、橫桿和門前掉落的柴（Frame）；屋頂板和麻繩（Roof）。每根木頭、每段繩子都順著木紋拉成直條，和像素格對齊；看不到的面縮小；島照真實輪廓塞滿（`qp_pack.py`，通用的 UV 排版，圖集實用 75–84%）。

  | 看得到的面，px/m | 柱 | 長樑 | 壓木 | 橫桿 | 屋頂板 | 麻繩 | 正面鋸面 | 柴劈面 | 柴樹皮 | 掉落的柴皮 |
  |---|---|---|---|---|---|---|---|---|---|---|
  | 第三版 | 472 | 463 | 469 | 463 | 468 | 672 | 889 | 320 | 332 | 551 |
  | 第四版 | 989 | 993 | 988 | 989 | 918 | 983 | 874 | 530 | 527 | 670 |

  比第三版多一個材質、三張遊戲用貼圖（Albedo、Normal、MaskURP）；以 BC7 加 mipmap 估，貼圖記憶體約多 17 MB（33.6 → 50.3 MB，估算，沒有在引擎裡量）。只有柴的顏色圖做輕度銳化，另外兩張沒有銳化。
- **看不到的面**：從外面 900 萬條視線都打不到的柴面刪掉（1,652 面），烘焙時仍留著擋光。另用 200 萬條視線比對，刪除前後第一個碰到的位置有 11 條不同。
- `QP05_Board_A_Detail_Fallen_LOD*` 是門前掉落的三根柴和碎屑，低畫質可以隱藏。
- 碰撞 `QP05_Board_A_Collision`：棚體一塊、斜屋頂一塊；門前掉落的柴沒有碰撞。

| 輪 | 差最多的一點 | 改了什麼 |
|---|---|---|
| 1 → 2 | 柴堆左上有一條看穿的直縫 | 重排柴堆，窄縫扣分、跨在兩根柴上的加分，比較十二種排法選洞最小的 |
| 2 → 3 | 每根柴顏色太像 | 每根給自己的木色（紅褐、蜜色、淡色、灰褐），鋸面加深色心材 |
| 3 → 4 | 屋頂板太薄、太淡、太整齊 | 板厚加約一半，顏色壓舊，加苔，長短和翹曲加大 |
| 第一版 | 高度超過 1.5 m、柴的紅褐略偏橘；鋸面裂縫處有重疊面 | 降樑、降飽和、重做鋸面網格 |
| 樣品修改 | 粗柴偏少、柴縫透光、鋸面近看偏軟 | 大塊對半柴從 1 根變 7 根，重選排法；柴縫後半段塞細木條；鋸面貼圖密度 683 → 888 px/m |
| 樣品第三版 | 壓木浮在板上、麻繩鬆開懸空、屋頂板太稀 | 屋頂改成上下兩層搭接，壓木改兩根並貼住板面，麻繩全部重做；柴堆沒有動 |
| 樣品第四版 | 貼近看樹皮、木紋有像素格 | 只改貼圖：UV 重新攤平和排版，棚架拆成兩張 2048；外形、面數都和第三版相同 |

第三版／第四版同角度並排：`art/previews/qingxi-bamboo-flowers-c/QP05/revision_v4/compare_*.jpg`；和 `docs/standards/material-kit` 木頭樣板並排：`revision_v4/compare_kit_press.jpg`、`compare_kit_corner.jpg`（樣板沒烘焙，這裡用同一組光線和距離重拍）。

第二版／第三版同角度並排：`art/previews/qingxi-bamboo-flowers-c/QP05/revision_v3/compare_*.jpg`（正面、斜角、特寫、屋頂、壓木、橫桿綁點、端頭綁繩）。

第一版／第二版／設計圖同角度並排：`art/previews/qingxi-bamboo-flowers-c/QP05/revision_v2/compare_front.jpg`、`compare_oblique.jpg`、`compare_closeup.jpg`、`compare_macro.jpg`。

對照圖：`art/previews/qingxi-bamboo-flowers-c/QP05/`，第一輪 `round1/QP05_vs_design_v1.jpg`，定稿 `final/QP05_vs_design_final.jpg`。

重建（在 repo 根目錄）：
- `B -b --factory-startup -P art/source/qingxi-bamboo-flowers-c/build_qp05.py -- export`
- 清掉模型檔裡的本機路徑（Blender 會自己寫進去，提交前要跑）：`python art/source/qingxi-bamboo-flowers-c/strip_local_paths.py art/exports/qingxi-bamboo-flowers-c/QP05/QP05_Board_A`
- 驗收同上面的 `validate_qp.py`；Unity 用 `UNITY=<Unity.exe 6000.3.28f1> sh art/source/qingxi-bamboo-flowers-c/unity/run_unity_check_qp05.sh`，結果在 `art/previews/qingxi-bamboo-flowers-c/QP05/unity/report.txt`（8 項 PASS、0 FAIL，跑完 `apps/game` 沒有變動）。

還不夠好的地方：
- 正對著看，柴和柴之間還有幾條細縫透光（離 3.6 m、眼高 0.8 m 時佔柴堆面積 0.16%，修改前 0.38%）；靠牆放就看不到。
- 柴的側面和樹皮約 530 px/m，仍比鋸面和棚架疏；貼到 40 cm 內看偏軟，Unity 裡斜看柴的上面也偏軟。柴縫深處有幾小塊看起來是平滑色塊。
- 背面鋸面只給約 300 px/m（背面靠牆放）；不靠牆擺時，貼近看背面會比正面糊。
- 三張 2048、三個材質，手機上可能要降成 1024，還沒試。
- 前後壓木和下層板之間有空隙，平視屋簷時從板子上面看得到一點天空；板子本身不透。
- LOD0 約 16.4 萬面，比第二版多 11%，多在麻繩和木板；柴仍佔大半。沒有實測幀率，也沒有在手機上驗證，沒有放進正式場景。
