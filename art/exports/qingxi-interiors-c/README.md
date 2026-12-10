| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-12-07/C-150h-shop-interiors.md（第一批 QN01–QN02、第二批 QN03–QN04、第三批 QN05–QN07） |
| ID | 第一批 QN01、QN02a–QN02e；第二批 QN03a–QN03d、QN04a–QN04c；第三批 QN05a–QN05b、QN06、QN07 |
| 分支／PR | 第一批 art/c-1207-qn-pharmacy ／ z1nnz/chengtian#166；第二批 art/c-1207-qn-tea-pottery（接在第一批後面）／ 尚未開；第三批 art/c-1207-qn-grocery-empty（接在第二批後面）／ 尚未開 |
| 版本 | v001（QN02b 檔名帶 `_v001`；其餘第一版不帶版號，之後改版另存 v002，不覆寫） |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，733 項全部通過） ／ Visually Verified（Blender 審圖）／ In-game Verified：未驗（沒放進正式場景） |
| 素材來源 | 原創；三視圖與情境圖在 `art/references/QN01/`、`QN02a/`–`QN02e/`、`QN03a/`–`QN03d/`、`QN04a/`–`QN04c/`、`QN05a/`、`QN05b/`、`QN06/`、`QN07/`，選圖和取捨寫在各自的 `prompt.txt` |

# 青溪的店：房間殼套件 QN01、藥鋪 QN02、茶屋 QN03、陶器店 QN04、雜貨鋪 QN05、半塌空屋 QN06–QN07

12/07 C 包：一套可以拼出店內空間的房間殼（牆、牆角、地面、門、窗、屋架）；第一批用它拼成的青溪藥鋪（H01）和藥鋪裡的家具小物，第二批的茶屋（H06）、陶器店一樓（H07），第三批的雜貨鋪（H15）和半塌的空屋（H13 巷6，荒廢版與打掃過的版本）寫在後半。

**共同做法**
- 每件先出三視圖（各 4 張）、自評挑一張，分數和「哪裡不要照做」寫在 `art/references/<ID>/prompt.txt`，再建模；至少三輪對照，每輪改差最多的一點。
- 單位公尺，Blender −Y 是正面（FBX／Unity 是 −Z）。原點在底部中心 z = 0；例外寫在各件說明。
- 一件一張圖集：比人大的 2048、比人小的 1024；Albedo（sRGB）、Normal（OpenGL +Y）、ORM（R AO、G 粗糙、B 金屬）、MaskURP（R 金屬、G AO、A 光滑）。百子櫃兩款例外：木料一張 2048、銅拉環和紙籤一張 1024。
- LOD0 不刪細節，LOD1 約 50%、LOD2 約 15%。可有可無的小東西放 `Detail_*`（標準畫質可關）。
- 會擋路的件有 `<ID>_Collision`（Unity 用 MeshCollider、不顯示）；吊掛的乾藥草和屋架在頭頂上，不做碰撞，model_info 寫 `collision: false`。
- 光不烘進貼圖。QN02a 用 `Light_Window_*`、`Light_Door_*`、`Light_Lamp_*` 空物件標位置。
- 每件匯出 `.blend`、`.fbx`（LOD0–2＋碰撞）、`.glb`、`model_info.json`、`validation.json`。
- 驗收：`blender -b <export.blend> -P art/source/qingxi-interiors-c/validate_qn.py -- --qa <blender-asset-qa scripts>`，檢查原點、LOD 比例、碰撞、貼圖尺寸與色彩空間、未套用縮放，以及網格檢查（共面重疊 1 mm、毫米級的 `Detail_*` 之間 0.2 mm；懸空、法線、退化面、UV）。全部 96 件通過。
- Unity：`UNITY=<Unity.exe 6000.3.28f1> sh art/source/qingxi-interiors-c/unity/run_unity_check.sh`，結果在 `art/previews/qingxi-interiors-c/unity/report.txt`。96 件全部通過（三批一起跑：尺寸、原點、每層 LOD 三角面和物件數、材質和貼圖、圖集尺寸、碰撞射線、雙面材質、發光材質），報告 733 項 PASS、0 FAIL；第三批 26 件是新加的，其中 14 件換上掃描材質後重新匯出再跑過一次。
- 烘焙中間檔和掃描材質照片不進 repo：照片放 `workspaces/tooling/textures/<名稱>/`（或環境變數 `YC_PHOTO_TEX`），中間檔寫到 `workspaces/tooling/bake-cache/qingxi-interiors-c/`。用到的都是 ambientCG 的 CC0 掃描（2K JPG）：木頭 Wood060；第二批另有磚 Bricks058、灰泥 Plaster007、樹皮 Bark012、原木切面 TreeEnd002、繩 Rope001、舊銅 Metal047B、竹 Bamboo002C（第三批的竹貨架、米桶竹箍、掃帚、草蓆竹竿也用它，麻繩用 Rope001、凳子、米桶和空屋的屋架斷椽用 Wood060）；第三批另有瓦 RoofingTiles001、泥地 Ground103、葉 Leaf001（落葉調成枯黃、雜草保持綠色）、草編 Wicker005（草蓆、草鞋）、細編 Wicker013（斗笠、米桶編蓋）、紙 Paper001（香的紅紙封條）、釉陶 GlazedTerracotta001（鹽罐、油壺的釉面）。兩組草編掃描的顏色圖幾乎是平的、編紋在高度圖裡，所以材質用高度圖和 AO 圖把編縫壓暗，遠看才看得出編紋。仍是程序材質的：蠟燭的蠟、米粒、蜘蛛絲、香條本身，在 ambientCG 找過沒有合用的掃描（蜘蛛絲和香條也細到貼了看不出紋理）。從 `https://ambientcg.com/get?file=<名稱>_2K-JPG.zip` 下載解壓到同名資料夾即可重建；匯出的圖集已經烘好，Unity 不需要這些照片。
- 不寫幀率，也沒有在手機上驗證。

## 重建

| 件 | 指令（在 repo 根目錄；`B` 是 Blender 4.5.3） |
|---|---|
| QN01 全部或指定件 | `$B -b --factory-startup -P art/source/qingxi-interiors-c/build_qn01_export.py -- [QN01_Wall_Solid_Old ...]` |
| QN02a 擺放與照片 | `$B -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02a_layout.py`，再 `$B -b art/exports/qingxi-interiors-c/QN02a/QN02a_Pharmacy/QN02a_Pharmacy.blend -P art/source/qingxi-interiors-c/build_qn02a_photos.py` |
| QN02b 整面／半面 | `$B -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02b_pipeline.py -- full`（或 `half`） |
| QN02c 櫃檯 | `$B -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02c_export.py` |
| QN02d 各件 | `build_qn02d_grinder.py`、`build_qn02d_jars.py`、`build_qn02d_scale.py`、`build_qn02d_packets.py`、`build_qn02d_herbs.py`，各加 `-- --stage export` |
| QN02e 病床角 | `$B -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02e_export.py` |
| QN03b–QN04c、QN03a 板門、QN04a 樓梯和樓板 | `$B -b --factory-startup -P art/source/qingxi-interiors-c/build_qn_items_export.py -- <build_qn03b／build_qn03c／build_qn03d／build_qn04b／build_qn04c／build_qn03a／build_qn04a> <件> [件 ...]`（例：`-- build_qn03b Table_A Bench_A`） |
| QN05a–QN07 各件 | `$B -b --factory-startup -P art/source/qingxi-interiors-c/build_qn_items_export.py -- <build_qn05a／build_qn05b／build_qn06／build_qn07> <件> [件 ...]`（例：`-- build_qn06 RoofBroken TileHeap`） |
| QN05a、QN06／QN07 擺放與照片 | `$B -b --factory-startup -P art/source/qingxi-interiors-c/build_qn05a_layout.py`（或 `build_qn06_layout.py`，一次出 QN06 和 QN07），再 `$B -b <拼好的 .blend> -P art/source/qingxi-interiors-c/qn_room_photos.py -- QN05a_Grocery`（或 `QN06_EmptyHouse`、`QN07_EmptyHouse`） |
| QN03a、QN04a 擺放與照片 | `$B -b --factory-startup -P art/source/qingxi-interiors-c/build_qn03a_layout.py`（或 `build_qn04a_layout.py`），再 `$B -b <拼好的 .blend> -P art/source/qingxi-interiors-c/qn_room_photos.py -- QN03a_TeaHouse`（或 `QN04a_PotteryShop`） |
| 對照圖 | `$B -b --factory-startup -P docs/execution/2026-12-04/tools/render_item.py -- <blend> <資料夾> <ID>`，再 `python art/source/qingxi-interiors-c/qn_compare.py <三視圖> <資料夾> <ID> <輪次>` |

## QN01 房間殼套件

以後每間店都用這套拼：牆厚 0.35 m、牆段 1 m 一格、高 3.2 m；室內尺寸＝房子外寬、外深各減 0.7 m。牆面白灰泥，下半截髒、剝落（2.5 cm 真厚度的灰泥殼，不是貼圖），牆腳 0.4 m 露出凸出 4–5 cm 的亂石。牆段兩端平切，相鄰兩段直接接上不露縫。

| 件 | 說明 |
|---|---|
| `QN01_Wall_Solid_Old`／`_New` | 實牆 1 m。舊款剝落到 0.65–0.95 m、灰泥露出底下的石砌；較新款只有零星小缺角和水漬 |
| `QN01_Wall_Half_Old`／`_New` | 半段實牆 0.5 m，做法同實牆；偶數寬的牆要讓門窗置中時，在門窗兩邊各補一段（藥鋪背牆就是這樣拼） |
| `QN01_Wall_Window_Old`／`_New` | 窗洞牆 1 m，洞 0.9 × 0.9 m、窗台高 1.0 m；洞口四邊灰泥收口、上緣木過樑 |
| `QN01_Wall_Door_Old`／`_New` | 門洞牆 2 m（兩格），洞 1.0 × 2.1 m，左右各 0.5 m 牆墩，上緣木過樑 |
| `QN01_Wall_Corner_Old`／`_New` | 90° 牆角，兩臂各 1 m（兩段牆拼成 L）；原點在 1 × 1 m 格子中心，外角在 (−0.5, −0.5)，室內在 +X、+Y 那一側 |
| `QN01_Floor_Flagstone` | 舊石板地 2 × 2 m、厚 0.15 m（頂面 z = 0.15）：大小錯縫的青石板、縫略陷、崩角 |
| `QN01_Floor_PackedEarth` | 壓實泥地 2 × 2 m、厚 0.15 m：踏實的微起伏，半埋的小石子是 `Detail_Pebbles` |
| `QN01_Door_A` | 雙扇木門，立拼板＋背面三道橫枋、正面兩道鐵箍、雙面門環；木門檻、兩側門枕石 |
| `QN01_Door_B` | 雙扇框板門：上下鑲板、上方一排直條通氣格、背面一根木門閂 |
| `QN01_Window_A` | 0.9 × 0.9 m 木格窗，步步錦格紋，無玻璃；室內側一片窗台板 |
| `QN01_Window_B` | 同框，直欞八格加兩道橫檔 |
| `QN01_Roof_8x6`／`_9x6` | 8 × 6、9 × 6 m 房子的外露屋架：圓木拉樑兩組（9 m 三組）、瓜柱、斜撐、五根桁條、間距 24 cm 的椽子、瓦底（一片片微下垂），兩端山牆的三角灰泥補到瓦底下。原點在牆頂、房間中心（擺在 z = 3.2），屋脊下緣在 1.4（室內 4.6 m） |

- 門：門框是 `<ID>_LOD0`，兩扇門各自是 `<ID>_LeafL_LOD0`、`<ID>_LeafR_LOD0`，原點在門軸，繞 Z 軸往室內（+Y）開；門軸位置寫在 model_info 的 `leaves`。碰撞最後一塊是關著的門扇，開門時要關掉。
- 窗：原點在窗洞底部中心（窗台），擺在窗洞牆的 z = 1.0。
- 碰撞照洞口切開：門洞、窗洞不擋。屋架不做碰撞。
- 已知限制：每段牆各自一張圖集，相鄰兩段的灰泥斑紋在接縫處不連續（形狀接得上，花紋會換）；牆角兩臂的外角端面是平切面，從室外看得到。

## QN02a 青溪藥鋪（H01）

外 8 × 6 m、室內 7.3 × 5.3 m，全部用 QN01 在 1 m 格線上拼：四個牆角、正面「實牆、窗、門（2 m）、窗、實牆」、背面五段實牆加一個窗、兩側各四段實牆；地面十二塊舊石板；QN01_Roof_8x6。門用 B 款（店門），正面兩扇窗用 A 款、背面用 B 款。原點在室內地面中心，地面 z = 0（石板頂面），比門外高 0.15 m；正面朝 −Y。

它不是一個合併的網格：`QN02a_Pharmacy_Layout.json` 列出每一件（檔案、位置、繞 Z 旋轉），遊戲照這份拼；`QN02a_Pharmacy.blend` 是拼好的預覽。光源只有空物件：`Light_Window_FrontL`／`FrontR`／`Back`、`Light_Door_Front`、`Light_Lamp_Counter`、`Light_Lamp_Bed`。

擺設：背牆整面兩座百子櫃（整面款在左、半面款在右），櫃前 1.28 m 的工作走道；L 形櫃檯（直段＋轉角段，轉角段往櫃子那邊），客人站的那邊離正門 2.8 m；病床角靠右牆、床頭朝前、矮几在房間這一側；三束乾藥草吊在第一根拉樑下（最低點離地 2.6 m）；銅秤和兩個藥罐在轉角段上、藥包在直段上、兩個大藥罐和藥碾子放地上。

走道檢查（`walkways`，寬不足 0.9 m 或被家具擋住就不通過）：

| 走道 | 寬 | 擋到的家具 | 結果 |
|---|---|---|---|
| 正門到櫃檯 | 0.9 m | 無 | 通過 |
| 櫃檯前客人站的地方 | 0.9 m | 無 | 通過 |
| 正門沿前牆到病床 | 0.9 m | 無 | 通過 |
| 櫃檯後、百子櫃前的工作走道 | 1.281 m | 無 | 通過 |
| 櫃檯左端到左牆（店家進出） | 1.45 m | 無 | 通過 |

- 背牆牆角之間 6 m：實牆 1＋1、半段牆 0.5、窗洞牆 1、半段牆 0.5、實牆 1＋1，背窗正對中線（x = 0）；兩座百子櫃各離窗邊 0.2 m。
- 照片在 `art/previews/qingxi-interiors-c/QN02a/`：門口眼高 1.6 m、俯視（屋頂隱藏、1.75 m 人形、綠色是 0.9 m 走道）、櫃檯特寫。

## QN02b 百子櫃（2 款）

| 件 | 說明 |
|---|---|
| `QN02b_Full` | 整面款，八欄七排抽屜，每格銅拉環＋無字淡紙籤，幾格拉出一半（分開的物件 `DrawerOpen_*`，裡面有乾藥材 `Detail_DrawerHerbs`）；外露穿榫和木銷是 `Detail_JoineryPins`。第一批樣品，材質在這件定下 |
| `QN02b_Half` | 半面款：下半三排八欄抽屜（兩格半開），腰間 4.5 cm 厚的工作檯沿，上半三層開放層板（左右格較寬、中段 2–3 mm 下垂、角牙托木），看得到直拼背板；層板留空給藥罐擺場 |

## QN02c 藥鋪櫃檯

| 件 | 說明 |
|---|---|
| `QN02c_Counter_Straight` | 直段 2.4 × 0.6 × 1.0 m，檯面磨亮、圓鼻邊；檯上的秤、研缽、一疊包藥紙是 `Detail_*`，和檯面分開烘，影子不會烘進檯面 |
| `QN02c_Counter_Return` | 轉角段：轉 90° 放在直段的 (0.90, 0.90, 0) 就接上 |

## QN02d 藥鋪小物（10 件）

| 件 | 說明 |
|---|---|
| `QN02d_Scale` | 小銅秤（戥子）：方木 T 形架，秤桿用繩吊在橫木下、在立柱前方；深色秤桿嵌銅星點（無數字），短端三繩吊淺銅盤、長端吊梨形銅砣；架底兩枚備用砝碼是 `Detail_SpareWeights` |
| `QN02d_Grinder` | 藥碾子：船形鑄鐵槽＋碾輪木柄 |
| `QN02d_Jar_A`–`_D` | 陶藥罐四款：A 深褐直筒階肩、B 青灰矮圓寬口、C 深色梨形窄頸、D 淺灰卵形雙耳穿繩；蓋子可取 |
| `QN02d_Packets` | 藥包一串：四包黃褐粗草紙包、斜折角、厚薄不同，麻繩十字綑、頂上提環（`Socket_HangLoop`）；可直立擺檯面也可掛 |
| `QN02d_Herb_A` | 乾根束 0.46 m：十四條扭曲漸細的淡黃褐根，綁繩處幾片捲縮枯葉 |
| `QN02d_Herb_B` | 乾艾草 0.58 m：分枝木莖綴滿小而捲縮、分裂的灰橄欖綠葉，束形中段寬、往下收尖 |
| `QN02d_Herb_C` | 乾棗枝 0.44 m：細枝垂掛約五十顆深紅褐皺皮乾棗，綁繩處夾幾片枯萼葉 |

- 三束乾藥草原點在底部中心，頂上綁繩中心是 `Socket_HangTie`（model_info 的 `sockets_blender_xyz`），掛在樑下時用它對齊；不做碰撞。
- 密葉裡互相貼平（1 mm 內）會閃爍的葉片和根，建模時自動沿法線推開，每塊最多 4 mm；B 束還有 29 片推不開，直接拿掉（約佔一成）。根、莖和麻繩不會被拿掉。乾根束的細鬚根沒有做成獨立細管（會從主根脫開），改用十四條較細的主根。

## QN02e 病床角

木床 1.9 × 0.9 m（床面高 0.44、只有床頭板、床尾平開）、平鋪包邊草蓆、床頭側邊一張矮几（0.45 m）、几上一盆半滿的清水、素布巾（`Detail_Washcloth`）。乾淨但舊：稜角磨淺、沒有血跡和亂被褥。受傷的新人在這裡醒來（重生點）。一組一個圖集 2048，碰撞是床和矮几兩個方塊。原點在整組底部中心，床沿 X、床頭在 +X，矮几在床頭的 −Y 側。
- 已知限制：一組一張 2048，木紋照片烘進去以後近看比烘焙前糊、帶一點雜斑（對照 `art/previews/qingxi-interiors-c/QN02e/QN02e_pre_vs_post_bake.png`）。

---

# 第二批：茶屋 QN03a–QN03d、陶器店 QN04a–QN04c

12/07 C 包第二批：用 QN01 拼出的茶屋（H06）和陶器店一樓（H07），加上裡面的桌凳、茶具、爐灶、層架和陶器貨。做法同上（三視圖先行、至少三輪對照、一件一張圖集、LOD、碰撞、驗收、Unity 檢查）。這一批另外兩條：

- 小東西用「落下」擺：茶具、陶器在擺放腳本裡從上方往下落，用射線找到桌面、茶盤、灶面或層板（層板中段被壓彎也一樣），落在上面 0.4 mm；`*_Layout.json` 的每件記下 `rests_on`（落在哪一件上）。
- 新的殼構件（茶屋正面板門、陶器店樓梯和樓板）一樣先出三視圖再建模，寫在 `art/references/QN03a/`、`QN04a/` 的 `prompt.txt`。
- 材質以真實掃描為底（`art/source/qingxi-interiors-c/qn_scan.py`）：木頭件用 Wood060；爐灶的磚、灰泥補塊、柴的樹皮和年輪切口、草繩和麻繩、大銅水壺、竹篾和竹提樑各用一組掃描，再疊上茶漬、煙燻、潮痕等。磚是一塊塊建的，所以每塊磚只取掃描裡的一塊磚面（從掃描的高度圖找出灰縫），不會疊出兩層灰縫；柴的切口把年輪中心對到劈開那一面的中線。陶瓷釉、鐵件、炭火還是程序材質（找不到合適的掃描）。

## QN03a 茶屋（H06）

外 9 × 6 m、室內 8.3 × 5.3 m。牆中線前後 y = ±2.825、左右 x = ±4.325；正面「牆角、實牆、窗、可拆板門 3 m、窗、實牆、牆角」，背面「三段實牆、窗（正中）、三段實牆」，兩側各四段實牆；壓實泥地十五塊；QN01_Roof_9x6。窗：正面 A 款、背面 B 款。

| 件 | 說明 |
|---|---|
| `QN03a_PlankBay` | 正面可拆板門，取代 3 m 牆：兩支方柱、帶槽門檻（兩道唇、中間 5 cm 槽，中段被踩凹）、帶槽門楣，門楣以上木板壁和頂梁到 3.2 m；左端三塊插板還在槽裡，五塊拆下的板斜靠在它們的室內側（不靠窗牆，免得擋窗）。原點跟 QN01 牆段一樣在開間底部中心、牆中線上 |

擺設：爐灶在後右角、柴捆朝房間；三張方桌各配長凳（A 兩張、B 一張、C 一張）；圓竹盤和側把壺、兩只茶碗在桌 A，方木盤和黑釉小壺、一只茶碗在桌 B，缺口碗和提樑壺在桌 C，大銅水壺在灶面兩個灶口之間。光源空物件：`Light_Window_FrontL`／`FrontR`／`Back`、`Light_Door_Front`、`Light_Lamp_TableA`、`Light_Lamp_TableC`、`Light_Fire_Stove`（灶膛的火光）。

走道檢查：

| 走道 | 寬 | 擋到的家具 | 結果 |
|---|---|---|---|
| 板門口直走進屋 | 0.9 m | 無 | 通過 |
| 前面走道到桌 A | 0.9 m | 無 | 通過 |
| 前面走道到桌 C | 1.42 m | 無 | 通過 |
| 桌 B 繞到爐灶前 | 1.126 m | 無 | 通過 |
| 桌 A 左端到後面 | 0.95 m | 無 | 通過 |

照片在 `art/previews/qingxi-interiors-c/QN03a/`：從板門口眼高 1.6 m、俯視（屋頂隱藏、1.75 m 人形、綠色是走道）、爐灶角特寫。

## QN03b 茶桌和板凳（桌 3、凳 4）

| 件 | 說明 |
|---|---|
| `QN03b_Table_A` | 樣品。方桌 0.9 × 0.9 m、高 0.78 m：四塊前後向桌面板（1.5 mm 縫）、牙板加八片角牙、腳間低橫棖前後 0.105／左右 0.128 m 錯開；桌面五圈茶漬、三道刀痕 |
| `QN03b_Table_B` | 三塊寬厚桌面板（6.8 cm、四邊磨圓）、腿外張 2.2 cm、窄牙板沒有角牙、橫棖在腿中段 |
| `QN03b_Table_C` | 五塊窄板、中間一塊裂縫上兩個蝴蝶榫（比桌面高 1.5 mm）、左邊低橫棖是後來換的淺色新木、顏色最舊 |
| `QN03b_Bench_A` | 樣品。長 1.2 m 八字腳（X、Y 都外張）、長橫棖＋端橫棖；右前腳短 12 mm、腳下墊一片碎青瓦 |
| `QN03b_Bench_B` | 窄厚座板、直腳、上下兩層橫棖 |
| `QN03b_Bench_C` | 座面中段坐凹 12 mm、兩端出頭長、腳是削圓的（十面） |
| `QN03b_Bench_D` | 修過的：左前腳換成淺色新木，一道鐵箍和兩根釘；座板一端裂了用麻繩綁三圈（掃描的扭股繩） |

- 茶漬和刀痕做在材質裡（烘進 Albedo 和 Normal），桌面不加幾何。
- 圖集 2048：比人小但近看（坐在桌邊），1024 烘出來的木紋、茶漬、刀痕糊掉（`QN03b_Table_A_pre_vs_post_bake.png` 可比 1024 和 2048 的差別），所以這七件都用 2048，跟上面「比人小用 1024」不同。

## QN03c 茶具（10 件）

| 件 | 說明 |
|---|---|
| `QN03c_Teapot_A` | 褐釉提樑壺：圓胖壺身、肩上淡青灰的流釉往下流成指狀、竹提樑纏五道藤、兩個陶耳；原點在壺身軸上，壺嘴伸向 −X（model_info 的 `origin_x_centre_m`） |
| `QN03c_Teapot_B` | 青灰釉側把壺：矮扁、開片明顯、肩部流淡；壺嘴和側把成九十度 |
| `QN03c_Teapot_C` | 黑釉小壺，耳形把 |
| `QN03c_Bowl_A`–`D` | 小茶碗：米白開片、青釉、茶褐（口沿往下的深褐垂流）、米白缺角（真的 V 形缺口，缺口露胎） |
| `QN03c_Tray_A` | 圓竹編盤 0.31 m：盤底是一上一下真的編起來的竹篾，口緣兩道竹圈、六十四根立篾、四處藤條纏繞；竹篾、竹圈、立篾都用掃描的舊竹，竹纖維順著每條篾走 |
| `QN03c_Tray_B` | 長方木盤 0.36 × 0.22 m，兩塊底板、四邊框，盤底兩圈茶漬 |
| `QN03c_Kettle` | 大銅水壺 0.33 m（含提樑）：掃描的舊銅（髒污、氧化斑）加鎚打紋，下半被灶火燻黑（邊緣不齊）；原點在壺身軸上，壺嘴伸向 +X |

- 都放在桌上或灶上，不擋路，沒有碰撞（model_info `collision: false`）。圖集 1024。

## QN03d 燒水的磚灶

| 件 | 說明 |
|---|---|
| `QN03d_Stove` | 1.4 × 0.7 × 0.8 m：一塊塊青灰磚（凸出灰縫 6 mm，順砌、錯半磚，遇到拱口就切磚），灶面三塊厚木板、一大一小兩個灶口有鐵口圈；正面兩個拱形添柴口，拱圈是楔形立磚，灶膛裡灰燼和炭火；每塊磚取掃描磚的一塊磚面、灰泥補塊用掃描的舊灰泥，添柴口上方的煙燻往上散開、灶面前緣燻黑、牆腳潮痕。左邊一捆劈柴（整根和半根，樹皮和年輪切口都是掃描），草繩綁兩道 |

- 炭火是獨立的發光材質 `M_QN03d_Stove_Embers`（物件 `QN03d_Stove_Embers_LOD0/1/2`），自己一張 512 圖集，Albedo 兼 Emission map；model_info 的 `emissive` 寫了 Unity 怎麼設。要熄火就換掉這個材質。
- 原點在磚灶底部中心，柴捆在 −X 那邊（`origin_x_centre_m`）。碰撞盒包含柴捆。

## QN04a 陶器店一樓（H07）

外 8 × 6 m，殼跟藥鋪一樣（正面門 A 款和兩扇窗、背窗用兩段半段牆置中），地面改壓實泥地；屋架換成樓板。

| 件 | 說明 |
|---|---|
| `QN04a_UpperFloor` | 一樓頂上的木樓板：擱柵 12 × 18 cm 沿 Y 每 0.6 m 一根、兩端擱在牆頂（伸到牆中線），上面沿 X 鋪 3 cm 木地板；後左角 1.0 × 2.25 m 樓梯口，兩根托梁和一根較深的橫梁圍著。原點 z = 0 是那根橫梁的底面，擺在 z = 3.17（model_info `mountOffsetZ`），擱柵底剛好在牆頂 3.2。頭頂上，不做碰撞 |
| `QN04a_Stair` | 寬 0.8 m、水平 2.2 m、升到樓板面 3.411 m；兩根梯梁夾 14 階踏板（不封踢面，每階中間踩凹 7 mm），+X 側三支立柱和扶手。原點在樓梯中線、腳下 |

擺設：樓梯在後左角往 +Y 爬進樓梯口；層架 A 靠後牆右、B 靠右牆（正面朝房間）、C 靠左牆前段；青釉大缸在後右、缺口褐缸和醬褐甕在後左，黑甕、灰青甕在前面兩角。層架照包裡「擺滿」：碗盤疊、小罐、油燈、甕一件件落到層板上（同樣十三件模型重複擺，共 72 件），破碗那一疊在層架 C 第二層。光源空物件：`Light_Window_*`、`Light_Door_Front`、`Light_Lamp_Shop`、`Light_Upstairs_Opening`。

走道檢查：

| 走道 | 寬 | 擋到的家具 | 結果 |
|---|---|---|---|
| 正門走到店中間 | 0.9 m | 無 | 通過 |
| 樓梯腳前 | 0.95 m | 無 | 通過 |
| 右牆層架前 | 0.95 m | 無 | 通過 |
| 左牆層架前 | 0.95 m | 無 | 通過 |
| 後牆層架前（過青釉缸） | 1.15 m | 無 | 通過 |

照片在 `art/previews/qingxi-interiors-c/QN04a/`：門口眼高 1.6 m、俯視（樓板隱藏）、層架特寫。

## QN04b 陶器層架（3 款）

| 件 | 說明 |
|---|---|
| `QN04b_Shelf_A` | 2.0 × 0.45 × 2.0 m，五層厚板高低不一（0.10／0.48／0.80／1.36／1.93 m），層板擱在出頭的側檔上、中段被壓得下彎；背面交叉斜撐 |
| `QN04b_Shelf_B` | 較粗、較深（0.52 m），四層，最底層離地 0.25 m 留空放大缸；背面一根長斜撐 |
| `QN04b_Shelf_C` | 六層較密，右前柱下墊一塊磚，頂層是換過的淺色新板 |

## QN04c 陶器貨（13 件）

| 件 | 說明 |
|---|---|
| `QN04c_Vat_A`／`_B` | 大水缸約 0.9 m：青釉（口沿往下流）、深褐釉（口沿前右缺一角，缺口露胎） |
| `QN04c_Jar_A`–`C` | 帶蓋甕約 0.41–0.44 m：醬褐、黑、灰青，肩上流釉 |
| `QN04c_Stack_A`–`C` | 一疊五只青碗（旁邊一只破了口沿的青碗，三片碎片撿起來放在它裡面）、六只褐盤、六只黑盤；疊的高度照剖面算，上下兩只之間的最近距離 1.5 mm（擱住、不穿插） |
| `QN04c_Lamp_A`／`_B` | 陶油燈：高座燈盞、矮燈盞帶小把，燈嘴捏出、一根燈芯 |
| `QN04c_Pot_A`–`C` | 小罐：青釉捲口、醬褐帶蓋、黑釉 |

- 大缸和甕站在地上，有碰撞；碗盤、油燈、小罐擺在架上，沒有碰撞。`QN04c_Stack_A` 原點在那一疊的中心，破碗在 +X（`origin_x_centre_m`）。圖集 1024。

## 第二批的已知限制

- 自評（對三視圖）：桌凳 80–82、茶具 82、爐灶 78、層架 80、陶器 80、板門 78、樓梯 80、樓板 82；沒有到 85。對照輪數：桌凳、茶具、爐灶、陶器、板門三輪以上；層架兩輪（第二輪改粗、改淡、加深下彎）；樓梯和樓板各一輪（結構對上三視圖，材質沿用層架的舊木，沒有再單獨調）。爐灶頂板比三視圖亮、柴捆的草繩是一圈圈硬的方框，不像真繩那樣陷進柴裡。
- 換成掃描材質的五件（`QN03d_Stove`、`QN03c_Teapot_A`、`QN03c_Tray_A`、`QN03c_Kettle`、`QN03b_Bench_D`）重新匯出、Blender 驗收通過，各對照兩輪（`*_vs_threeview_scan.jpg` 是調色後那一輪）；柴的切口和劈開面在茶屋燈光下還是比三視圖淺。換材質後 Unity 重跑，全部通過。
- 陶器店層架上的貨是同樣十三件重複擺；顏色、方向不同，但近看認得出是同一只。
- 落下擺放只用每件中心一條射線：放在下彎層板靠端點的地方，底面一邊可能離板幾公釐。
- 大銅水壺比灶口小，擺在灶面兩個灶口之間（不是坐在灶口上）。
- 對照圖（第一輪和最後一輪）：各件在 `art/previews/qingxi-interiors-c/<ID>/` 的 `*_vs_threeview_v*.jpg`；茶具和陶器是整排並排 `QN03c_lineup_vs_threeview_v1／v3.jpg`、`QN04c_lineup_vs_threeview_v1／v3.jpg`。


---

# 第三批：雜貨鋪 QN05a–QN05b、半塌的空屋 QN06、打掃過的空屋 QN07

12/07 C 包第三批：用 QN01 拼出的雜貨鋪（H15）和半塌的空屋（H13 巷6），加上雜貨、荒屋裡的東西和打掃過後的東西。做法同上。這一批另外幾條：

- **分組**：空屋照包裡的要求分成 `Shell`（牆、地、門窗、塌角屋架，兩版相同）、`Debris_Ruined`（荒廢版才有）、`Debris_Cleaned`（打掃版才有）。`QN06_EmptyHouse_Layout.json` 和 `QN07_EmptyHouse_Layout.json` 每件都記 `group`，拼好的 `.blend` 裡也各放在同名的 collection；遊戲載入 Shell 再加其中一組。
- **擺放點**：放在房間裡固定位置的件（斷椽、瓦堆、積灰落葉、蓋洞草蓆、掃到牆角的瓦堆、蜘蛛網）原點是它在房間裡的擺放點，不在自己的盒子中心；model_info 的 `origin_x_centre_m` 和 `origin_note` 寫明。layout 照這個點擺回去。
- **雙面**：落葉、草葉是單面的薄片，model_info 寫 `double_sided: true`，Unity 材質要設 Render Face Both（`_Cull` = Off）；Unity 檢查會設定並驗證。
- **掛的貨**：掛貨竹竿用兩條繩吊在中間兩榀屋架的大樑底下（間距 2.075 m），麻繩、草鞋、斗笠的原點在最低點、頂上是掛環，layout 把它們掛到竹竿的木鉤上（竹竿原點高度＋鉤彎 0.018 m＝掛環頂）。
- **小東西落下的方式**：竹貨架的層板是一根根剖竹條，中間有縫；落下時在四周再打四條射線、取最高的那個（`qn_room.py`），貨才不會從縫裡掉到地上。
- **蜘蛛網**：絲做成 2 mm 粗的細三角管（不用透明貼圖）；網中心的絲結和網頂那條絲是本體，其餘的絲放 `Detail_Silk`（標準畫質可關，共面檢查在 0.2 mm）。

## QN05a 雜貨鋪（H15）

外 9 × 6 m、室內 8.3 × 5.3 m，舊石板地十五塊、QN01_Roof_9x6。正面「牆角、窗、半段牆、臨街正面 4 m、半段牆、窗、牆角」，背面「三段實牆、窗（正中）、三段實牆」，兩側各四段實牆。

| 件 | 說明 |
|---|---|
| `QN05a_Frontage` | 臨街的正面，取代 4 m 牆：三支方柱、門楣，門楣以上木板壁和頂梁到 3.2 m。左半是板門（帶槽門檻中段踩凹、帶槽門楣，三塊插板在槽裡、三塊拆下的斜靠在室內側）；右半是櫃檯窗口：1.0 m 高、0.48 m 深的厚檯板（面磨亮、兩道舊刀痕，街側兩個三角托），下面一排直立木板壁，上面一塊上緣掛在門楣外側的木板窗，用一根木棍撐開約 65 度。原點跟 QN01 牆段一樣在開間底部中心、牆中線上 |

擺設：兩座高竹貨架在後面兩個角落，兩座矮竹貨架靠左右牆（正面朝房間）；兩個米桶在後牆中間、掛貨竹竿吊在它們上面（不在走道上）；櫃檯上一捆蠟燭、鹽罐、一束香。貨架照包裡「東西多而雜」擺滿：香、蠟燭、鹽罐、油壺，加上陶器店的小罐、碗疊、油燈和小甕（QN04c 同樣的模型再擺一次，店裡也賣），一件件落到層板上，架上共 109 件。光源空物件：`Light_Window_FrontL`／`FrontR`／`Back`、`Light_Door_Front`、`Light_Counter_Front`（櫃檯窗口）、`Light_Lamp_Shop`。

走道檢查：

| 走道 | 寬 | 擋到的家具 | 結果 |
|---|---|---|---|
| 板門口走到店中間 | 0.95 m | 無 | 通過 |
| 櫃檯後（店家站的地方） | 0.95 m | 無 | 通過 |
| 後面兩座高架和米桶前 | 1.102 m | 無 | 通過 |
| 右牆矮架前 | 0.93 m | 無 | 通過 |
| 左牆矮架前 | 0.93 m | 無 | 通過 |

照片在 `art/previews/qingxi-interiors-c/QN05a/`：從板門口眼高 1.6 m、俯視（屋頂隱藏、1.75 m 人形、綠色是走道）、米桶和掛貨特寫。

## QN05b 雜貨（12 件）

| 件 | 說明 |
|---|---|
| `QN05b_Shelf_A` | 高竹貨架 1.6 × 0.45 m、高 2.0 m：四支竹竿柱、每層前後橫竿和三根托竿用麻繩綁兩圈，四層剖竹條層板（竹皮朝上、中段微垂，最上一層在頂框下），背面交叉兩根斜撐。圖集 2048 |
| `QN05b_Shelf_B` | 矮寬竹貨架 1.8 × 0.5 m、高 1.2 m：三層，兩側竹柱往下外張，整架往右歪 3.5 公分，中層中間一根竹條斷成兩截、斷頭往下掉。圖集 2048 |
| `QN05b_RiceVat_A` | 大木桶米缸徑 0.6、高 0.7 m：二十塊桶板、兩道剖竹箍，白米八分滿；圓木蓋往一邊推開一半擱在桶口，蓋上一只木米升。原點在桶的軸上 |
| `QN05b_RiceVat_B` | 小木桶米缸徑 0.45、高 0.5 m：十六塊桶板、三道竹箍，竹編低拱圓蓋 |
| `QN05b_HangPole` | 掛貨竹竿 2.3 m：兩頭繞三圈麻繩、往上 0.85 m 綁到大樑底下，五支樹杈削的木鉤用繩套掛在竿上 |
| `QN05b_Rope` | 麻繩三捆（粗 17、中 12、細 8 mm），每捆七到九圈，頂上一道繩箍把每圈綁住，三捆的提繩在鉤上打成一個結 |
| `QN05b_Sandals` | 一串五雙草鞋，鞋底對鞋底，一條麻繩從腳跟穿起、一雙接一雙往下，鞋面有前帶和兩側繩耳；隔一雙轉一點角度 |
| `QN05b_Hats` | 四頂竹葉斗笠（徑 0.48、高 0.175 m）一頂比一頂低 5.8 公分疊著，最外一頂深色竹條包邊，頂尖一條繩打掛環 |
| `QN05b_Incense` | 一束香立著（外圈一根根的香紋、頂上散開二十根，香腳染紅、紅紙箍不寫字），兩捆躺著、一捆壓在另一捆上 |
| `QN05b_Candles` | 六支紅蠟燭（高 0.16 m、頂上蠟淚和燈芯）用麻繩綁兩道立著，兩支散的躺在旁邊、一支橫在另一支上 |
| `QN05b_SaltJar` | 矮胖褐釉鹽罐徑 0.24、高 0.23 m：釉往下流、底足露胎，圓木蓋加提鈕，蓋縫下一圈白鹽霜，一支小木勺靠在罐肩 |
| `QN05b_OilPot` | 高窄口醬黑釉油壺高 0.39 m：壺口一圈往下流的深色油漬，竹勺長柄橫擱在壺口、竹筒勺頭掛在一邊 |

- 貨架有碰撞盒；米桶有；掛的貨、竹竿、香燭、罐壺沒有（頭頂上或放在架上）。

## QN06 半塌的空屋（H13 巷6，荒廢版）

外 7 × 6 m、室內 6.3 × 5.3 m。牆中線前後 y = ±2.825、左右 x = ±3.325；牆全用舊款；正面「牆角、半段牆、窗、門（A 款）、窗、半段牆、牆角」，背面「兩段實牆、窗（正中）、兩段實牆」，兩側各四段實牆；壓實泥地十二塊。屋頂是新做的 7 × 6 m 塌角屋架。

| 件 | 組 | 說明 |
|---|---|---|
| `QN06_RoofBroken` | Shell | 照 QN01 的屋架做法做 7 × 6 m（兩榀屋架、脊桁、前後桁、牆上桁、0.24 m 一根的椽、瓦底、山牆）；背面右角塌了：破洞裡的椽子斷在洞邊、斷口劈裂，後坡桁條斷在破洞邊，瓦底挖出不規則的洞、洞邊掛著九片瓦，從洞看得到天。原點在牆頂的房間中心，擺在 z = 3.2（`mountOffsetZ`）。圖集 2048 |
| `QN06_FallenRafters` | Debris_Ruined | 從洞掉下來的：一段斷桁條躺在瓦堆旁，一根短斷椽橫在桁條和地上，一根長斷椽從桁條上斜靠到右牆頂，上段還黏兩片瓦；斷口都劈裂。圖集 2048 |
| `QN06_TileHeap` | Debris_Ruined | 破洞底下的一圈灰土（混白灰泥碎屑）堆起約 0.2 m，上面半埋一百多片整瓦、半瓦和碎片（有正有反），十四塊掉下來的灰泥土坯塊，二十幾片落葉 |
| `QN06_FloorLitter` | Debris_Ruined | 一層積灰鋪滿地（3 mm 上下、底面離地 2 mm，不和地面打架），四百片上下的乾落葉和四十六片碎瓦壓在灰裡：破洞底下和門口最多、靠牆一圈積著、屋中間少。圖集 2048 |
| `QN06_Weeds_A` | Debris_Ruined | 牆腳一溜矮草，從一條土縫裡長出來（擺三處：後牆左、左牆前、右牆前角） |
| `QN06_Weeds_B` | Debris_Ruined | 破洞下面一叢高草（0.55 m）和三株闊葉雜草 |
| `QN06_Cobweb_A` | Debris_Ruined | 牆角的蜘蛛網：放射絲從網中心的絲結拉到兩面牆和牆角線，一圈圈下垂的橫絲，幾條掛灰的垂絲（擺在左後角和右前角） |
| `QN06_Cobweb_B` | Debris_Ruined | 垂在左邊大樑底下的一片舊網：網頂一條絲、一圈圈下垂的絲兜、橫絲、七條掛灰的垂絲 |
| `QN06_Stool_Toppled` | Debris_Ruined | 翻倒側躺的舊木凳（座板一邊和那側兩隻腳著地） |
| `QN06_Stool` | Debris_Cleaned | 同一張舊木凳扶正：灰白風化木、厚座板、四支外撇方腳、長短橫棖上下錯開，右前腳下半截裂出一條木片 |

光源空物件：`Light_Window_*`、`Light_Door_Front`、`Light_Hole`（破洞口，照片裡陽光從這裡斜照到地上；不烘進貼圖）。

走道檢查（積灰落葉、草、蜘蛛網不擋路，不算）：

| 走道 | 寬 | 擋到的家具 | 結果 |
|---|---|---|---|
| 門口走到屋中間 | 0.9 m | 無 | 通過 |
| 沿前牆走過門口 | 0.9 m | 無 | 通過 |
| 屋中間到背窗 | 0.9 m | 無 | 通過 |
| 屋中間到瓦堆前 | 0.95 m | 無 | 通過 |

照片在 `art/previews/qingxi-interiors-c/QN06/`：從門口眼高 1.6 m 往破洞看、俯視、瓦堆和斷椽特寫。

## QN07 空屋打掃過的版本

同一個殼（Shell 完全相同），只換地上的東西和破洞上的蓋子。

| 件 | 組 | 說明 |
|---|---|---|
| `QN07_TilePile` | Debris_Cleaned | 碎瓦掃到左後牆角堆成一堆（灰土堆約 0.2 m，六十片整瓦和碎片疊在上面，夾著幾片乾葉） |
| `QN07_Broom` | Debris_Cleaned | 竹掃帚：竹竿柄 1.18 m、細竹枝紮成的扁帚頭往下散開、二十二根散枝從兩邊和尖端支出來、兩道麻繩，斜 14 度靠在後牆 |
| `QN07_MatCover` | Debris_Cleaned | 破洞從室內用一大張草蓆蓋住：草蓆（2.1 × 1.9 m，四邊麻布包邊）順著屋頂斜面撐在椽子底下 0.2 m（避開後坡桁條），綁在三根橫竹竿上（每根三道麻繩），兩根竹竿從地上斜撐；蓆邊和後牆頂之間留一道縫漏光。圖集 2048 |

扶正的凳子用 `QN06_Stool`，靠後牆。`Light_Hole` 改標在草蓆和後牆頂之間那道縫。

走道檢查：

| 走道 | 寬 | 擋到的家具 | 結果 |
|---|---|---|---|
| 門口走到屋中間 | 0.9 m | 無 | 通過 |
| 沿前牆走過門口 | 0.9 m | 無 | 通過 |
| 屋中間到背窗 | 0.9 m | 無 | 通過 |
| 沿左牆到牆角瓦堆 | 0.9 m | 無 | 通過 |
| 草蓆前橫過屋子（整張草蓆的範圍都算，實際落地的只有兩根竹撐） | 0.91 m | 無 | 通過 |

照片在 `art/previews/qingxi-interiors-c/QN07/`：門口、俯視（屋頂和草蓆隱藏）、草蓆特寫；荒廢和打掃過的並排在 `QN07/QN06_QN07_ruined_vs_cleaned.jpg`。

## 第三批的對照和限制

- 對照圖（`*_vs_threeview_r1.jpg`、`_r2.jpg`）：雜貨鋪正面、高竹貨架（兩輪）、大米桶、斗笠（兩輪）、油壺、凳子、瓦堆、蓋洞草蓆。高竹貨架第二輪把頂層改成實際層板、綁繩加粗；斗笠第二輪加高、拉開層次（第一輪疊得太緊，看不出是斗笠）。其他件只對照一輪，沒有到包裡要的三輪。
- 空屋照片改過三輪光：第一輪空氣裡的薄霧太濃把畫面洗白、灰土和瓦堆顏色太淺；第二輪灰土太深、瓦堆和地面同色；第三輪灰土改成比瓦淺的暖褐、補光調低、陽光從破洞斜照到地上。光束本身（空氣裡看得到的那道光）在照片裡還很淡，沒有情境圖那麼明顯。
- 竹貨架的麻繩綁紮比三視圖細，近看才看得到；三視圖上每個接頭的交叉綁法沒有照做（做成繞兩圈）。
- 草鞋串遠看像一條長的編織物，鞋形不夠清楚；斗笠和草鞋已換成掃描的草編，但編紋方向是沿著件的長軸鋪，斗笠的放射狀編法沒有照做；蠟燭和香條還是程序材質。
- QN01 的舊牆每段剝落的形狀一樣，空屋裡排起來看得出重複（套件本身的限制，這一批沒改）。
- 換上掃描材質後（瓦、泥地、落葉、雜草、草蓆、草鞋、斗笠、米桶編蓋、香的紙封、鹽罐和油壺的釉面、屋架木料）重新烘焙、匯出、驗收，照片和 Unity 檢查都重跑過。
- 自評（對三視圖或情境圖）：雜貨鋪 80、雜貨 75–80、空屋荒廢版 78、打掃版 80；都還沒到 85。

## 各件數字（由 model_info.json 產生）

### QN01_Door_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.007 × 0.2572 × 2.1003 m |
| 三角面 LOD0 / LOD1 / LOD2 | 6,544 / 3,272 / 978 |
| 物件數 LOD0 / LOD1 / LOD2 | 4 / 4 / 4 |
| 材質 | 1（`M_QN01_Door_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Door_A_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Door_A/QN01_Door_A.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Door_A/QN01_Door_A.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Door_A/QN01_Door_A.blend` |

### QN01_Door_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.007 × 0.2572 × 2.1003 m |
| 三角面 LOD0 / LOD1 / LOD2 | 6,184 / 3,092 / 916 |
| 物件數 LOD0 / LOD1 / LOD2 | 3 / 3 / 3 |
| 材質 | 1（`M_QN01_Door_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Door_B_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Door_B/QN01_Door_B.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Door_B/QN01_Door_B.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Door_B/QN01_Door_B.blend` |

### QN01_Floor_Flagstone
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.0 × 2.0 × 0.1538 m |
| 三角面 LOD0 / LOD1 / LOD2 | 848 / 424 / 116 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Floor_Flagstone`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Floor_Flagstone_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Floor_Flagstone/QN01_Floor_Flagstone.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Floor_Flagstone/QN01_Floor_Flagstone.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Floor_Flagstone/QN01_Floor_Flagstone.blend` |

### QN01_Floor_PackedEarth
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.0 × 2.0 × 0.162 m |
| 三角面 LOD0 / LOD1 / LOD2 | 1,598 / 798 / 218 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 1（`M_QN01_Floor_PackedEarth`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Floor_PackedEarth_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Floor_PackedEarth/QN01_Floor_PackedEarth.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Floor_PackedEarth/QN01_Floor_PackedEarth.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Floor_PackedEarth/QN01_Floor_PackedEarth.blend` |

### QN01_Roof_8x6
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 8.0 × 6.5736 × 1.6815 m |
| 三角面 LOD0 / LOD1 / LOD2 | 82,824 / 41,412 / 12,422 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Roof_8x6`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Roof_8x6/QN01_Roof_8x6.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Roof_8x6/QN01_Roof_8x6.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Roof_8x6/QN01_Roof_8x6.blend` |

### QN01_Roof_9x6
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 9.0 × 6.5736 × 1.683 m |
| 三角面 LOD0 / LOD1 / LOD2 | 95,520 / 47,760 / 14,328 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Roof_9x6`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Roof_9x6/QN01_Roof_9x6.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Roof_9x6/QN01_Roof_9x6.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Roof_9x6/QN01_Roof_9x6.blend` |

### QN01_Wall_Corner_New
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.0498 × 1.0509 × 3.2003 m |
| 三角面 LOD0 / LOD1 / LOD2 | 19,184 / 9,592 / 2,876 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Corner_New`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Corner_New_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Corner_New/QN01_Wall_Corner_New.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Corner_New/QN01_Wall_Corner_New.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Corner_New/QN01_Wall_Corner_New.blend` |

### QN01_Wall_Corner_Old
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.0442 × 1.0501 × 3.2002 m |
| 三角面 LOD0 / LOD1 / LOD2 | 23,512 / 11,756 / 3,525 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Corner_Old`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Corner_Old_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Corner_Old/QN01_Wall_Corner_Old.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Corner_Old/QN01_Wall_Corner_Old.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Corner_Old/QN01_Wall_Corner_Old.blend` |

### QN01_Wall_Door_New
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.0017 × 0.4497 × 3.2003 m |
| 三角面 LOD0 / LOD1 / LOD2 | 15,344 / 7,672 / 2,300 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Door_New`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Door_New_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Door_New/QN01_Wall_Door_New.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Door_New/QN01_Wall_Door_New.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Door_New/QN01_Wall_Door_New.blend` |

### QN01_Wall_Door_Old
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.0016 × 0.4466 × 3.2002 m |
| 三角面 LOD0 / LOD1 / LOD2 | 18,364 / 9,182 / 2,754 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Door_Old`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Door_Old_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Door_Old/QN01_Wall_Door_Old.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Door_Old/QN01_Wall_Door_Old.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Door_Old/QN01_Wall_Door_Old.blend` |

### QN01_Wall_Half_New
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.5021 × 0.4501 × 3.2001 m |
| 三角面 LOD0 / LOD1 / LOD2 | 6,280 / 3,140 / 942 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Half_New`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Half_New_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Half_New/QN01_Wall_Half_New.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Half_New/QN01_Wall_Half_New.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Half_New/QN01_Wall_Half_New.blend` |

### QN01_Wall_Half_Old
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.5021 × 0.4432 × 3.2002 m |
| 三角面 LOD0 / LOD1 / LOD2 | 8,052 / 4,026 / 1,205 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Half_Old`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Half_Old_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Half_Old/QN01_Wall_Half_Old.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Half_Old/QN01_Wall_Half_Old.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Half_Old/QN01_Wall_Half_Old.blend` |

### QN01_Wall_Solid_New
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.0014 × 0.4474 × 3.2004 m |
| 三角面 LOD0 / LOD1 / LOD2 | 11,288 / 5,644 / 1,692 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Solid_New`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Solid_New_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Solid_New/QN01_Wall_Solid_New.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Solid_New/QN01_Wall_Solid_New.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Solid_New/QN01_Wall_Solid_New.blend` |

### QN01_Wall_Solid_Old
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.0021 × 0.4463 × 3.2002 m |
| 三角面 LOD0 / LOD1 / LOD2 | 14,520 / 7,260 / 2,178 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Solid_Old`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Solid_Old_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Solid_Old/QN01_Wall_Solid_Old.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Solid_Old/QN01_Wall_Solid_Old.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Solid_Old/QN01_Wall_Solid_Old.blend` |

### QN01_Wall_Window_New
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.0019 × 0.4517 × 3.2004 m |
| 三角面 LOD0 / LOD1 / LOD2 | 10,328 / 5,164 / 1,542 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Window_New`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Window_New_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Window_New/QN01_Wall_Window_New.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Window_New/QN01_Wall_Window_New.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Window_New/QN01_Wall_Window_New.blend` |

### QN01_Wall_Window_Old
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.0018 × 0.4514 × 3.2003 m |
| 三角面 LOD0 / LOD1 / LOD2 | 12,620 / 6,310 / 1,886 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Window_Old`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Window_Old_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Window_Old/QN01_Wall_Window_Old.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Window_Old/QN01_Wall_Window_Old.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Window_Old/QN01_Wall_Window_Old.blend` |

### QN01_Window_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.0 × 0.2211 × 0.9 m |
| 三角面 LOD0 / LOD1 / LOD2 | 3,276 / 1,638 / 490 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Window_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN01_Window_A_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Window_A/QN01_Window_A.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Window_A/QN01_Window_A.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Window_A/QN01_Window_A.blend` |

### QN01_Window_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.0 × 0.2211 × 0.9 m |
| 三角面 LOD0 / LOD1 / LOD2 | 2,712 / 1,356 / 406 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Window_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN01_Window_B_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Window_B/QN01_Window_B.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Window_B/QN01_Window_B.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Window_B/QN01_Window_B.blend` |

### QN02b_Full
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.4003 × 0.6089 × 2.2002 m |
| 三角面 LOD0 / LOD1 / LOD2 | 70,804 / 34,652 / 10,375（不含 Detail_ 的 LOD0：65,820） |
| 物件數 LOD0 / LOD1 / LOD2 | 10 / 10 / 10 |
| 材質 | 2（`M_QN02b_Full_Wood`、`M_QN02b_Full_Hardware`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，Wood 2048、Hardware 1024 |
| 碰撞 | `QN02b_Full_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02b/QN02b_Full/QN02b_Full_v001.fbx`、`art/exports/qingxi-interiors-c/QN02b/QN02b_Full/QN02b_Full_v001.glb`、`art/exports/qingxi-interiors-c/QN02b/QN02b_Full/QN02b_Full_v001.blend` |

### QN02b_Half
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.4003 × 0.5888 × 2.2002 m |
| 三角面 LOD0 / LOD1 / LOD2 | 42,332 / 20,545 / 6,275（不含 Detail_ 的 LOD0：38,204） |
| 物件數 LOD0 / LOD1 / LOD2 | 8 / 8 / 8 |
| 材質 | 2（`M_QN02b_Half_Wood`、`M_QN02b_Half_Hardware`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，Wood 2048、Hardware 1024 |
| 碰撞 | `QN02b_Half_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02b/QN02b_Half/QN02b_Half_v001.fbx`、`art/exports/qingxi-interiors-c/QN02b/QN02b_Half/QN02b_Half_v001.glb`、`art/exports/qingxi-interiors-c/QN02b/QN02b_Half/QN02b_Half_v001.blend` |

### QN02c_Counter_Return
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.2 × 0.6 × 1.0 m |
| 三角面 LOD0 / LOD1 / LOD2 | 8,188 / 4,094 / 1,228 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN02c_Return`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN02c_Counter_Return_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02c/QN02c_Counter_Return/QN02c_Counter_Return.fbx`、`art/exports/qingxi-interiors-c/QN02c/QN02c_Counter_Return/QN02c_Counter_Return.glb`、`art/exports/qingxi-interiors-c/QN02c/QN02c_Counter_Return/QN02c_Counter_Return.blend` |

### QN02c_Counter_Straight
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.4 × 0.6 × 1.3332 m |
| 三角面 LOD0 / LOD1 / LOD2 | 21,484 / 10,742 / 3,196 |
| 物件數 LOD0 / LOD1 / LOD2 | 6 / 6 / 6 |
| 材質 | 1（`M_QN02c_Straight`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN02c_Counter_Straight_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02c/QN02c_Counter_Straight/QN02c_Counter_Straight.fbx`、`art/exports/qingxi-interiors-c/QN02c/QN02c_Counter_Straight/QN02c_Counter_Straight.glb`、`art/exports/qingxi-interiors-c/QN02c/QN02c_Counter_Straight/QN02c_Counter_Straight.blend` |

### QN02d_Grinder
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.522 × 0.3384 × 0.1839 m |
| 三角面 LOD0 / LOD1 / LOD2 | 13,300 / 6,650 / 2,074 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 1（`M_QN02d_Grinder`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN02d_Grinder_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02d/QN02d_Grinder/QN02d_Grinder.fbx`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Grinder/QN02d_Grinder.glb`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Grinder/QN02d_Grinder.blend` |

### QN02d_Herb_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.0921 × 0.1076 × 0.4607 m |
| 三角面 LOD0 / LOD1 / LOD2 | 5,096 / 2,548 / 824 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 1（`M_QN02d_Herb_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02d/QN02d_Herb_A/QN02d_Herb_A.fbx`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Herb_A/QN02d_Herb_A.glb`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Herb_A/QN02d_Herb_A.blend` |

### QN02d_Herb_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.174 × 0.1994 × 0.5751 m |
| 三角面 LOD0 / LOD1 / LOD2 | 22,864 / 11,431 / 3,710 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 1（`M_QN02d_Herb_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02d/QN02d_Herb_B/QN02d_Herb_B.fbx`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Herb_B/QN02d_Herb_B.glb`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Herb_B/QN02d_Herb_B.blend` |

### QN02d_Herb_C
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1523 × 0.185 × 0.4352 m |
| 三角面 LOD0 / LOD1 / LOD2 | 7,576 / 3,787 / 1,244 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 1（`M_QN02d_Herb_C`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02d/QN02d_Herb_C/QN02d_Herb_C.fbx`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Herb_C/QN02d_Herb_C.glb`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Herb_C/QN02d_Herb_C.blend` |

### QN02d_Jar_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1455 × 0.1479 × 0.24 m |
| 三角面 LOD0 / LOD1 / LOD2 | 12,036 / 6,018 / 1,824 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 1（`M_QN02d_Jar_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN02d_Jar_A_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02d/QN02d_Jar_A/QN02d_Jar_A.fbx`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Jar_A/QN02d_Jar_A.glb`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Jar_A/QN02d_Jar_A.blend` |

### QN02d_Jar_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1971 × 0.1986 × 0.16 m |
| 三角面 LOD0 / LOD1 / LOD2 | 9,600 / 4,800 / 1,440 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN02d_Jar_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN02d_Jar_B_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02d/QN02d_Jar_B/QN02d_Jar_B.fbx`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Jar_B/QN02d_Jar_B.glb`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Jar_B/QN02d_Jar_B.blend` |

### QN02d_Jar_C
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1634 × 0.1646 × 0.28 m |
| 三角面 LOD0 / LOD1 / LOD2 | 12,480 / 6,240 / 1,872 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN02d_Jar_C`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN02d_Jar_C_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02d/QN02d_Jar_C/QN02d_Jar_C.fbx`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Jar_C/QN02d_Jar_C.glb`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Jar_C/QN02d_Jar_C.blend` |

### QN02d_Jar_D
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1828 × 0.1664 × 0.204 m |
| 三角面 LOD0 / LOD1 / LOD2 | 13,864 / 6,932 / 2,224 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 1（`M_QN02d_Jar_D`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN02d_Jar_D_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02d/QN02d_Jar_D/QN02d_Jar_D.fbx`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Jar_D/QN02d_Jar_D.glb`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Jar_D/QN02d_Jar_D.blend` |

### QN02d_Packets
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1269 × 0.0993 × 0.1928 m |
| 三角面 LOD0 / LOD1 / LOD2 | 6,072 / 3,036 / 986 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 1（`M_QN02d_Packets`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN02d_Packets_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02d/QN02d_Packets/QN02d_Packets.fbx`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Packets/QN02d_Packets.glb`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Packets/QN02d_Packets.blend` |

### QN02d_Scale
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.368 × 0.1249 × 0.311 m |
| 三角面 LOD0 / LOD1 / LOD2 | 5,632 / 2,816 / 912 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 1（`M_QN02d_Scale`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN02d_Scale_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02d/QN02d_Scale/QN02d_Scale.fbx`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Scale/QN02d_Scale.glb`、`art/exports/qingxi-interiors-c/QN02d/QN02d_Scale/QN02d_Scale.blend` |

### QN02e_Sickbed
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.912 × 1.39 × 0.88 m |
| 三角面 LOD0 / LOD1 / LOD2 | 15,552 / 7,776 / 2,330 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 1（`M_QN02e_Sickbed`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN02e_Sickbed_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02e/QN02e_Sickbed/QN02e_Sickbed.fbx`、`art/exports/qingxi-interiors-c/QN02e/QN02e_Sickbed/QN02e_Sickbed.glb`、`art/exports/qingxi-interiors-c/QN02e/QN02e_Sickbed/QN02e_Sickbed.blend` |

### QN03a_PlankBay
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.9999 × 0.9417 × 3.2 m |
| 三角面 LOD0 / LOD1 / LOD2 | 26,396 / 13,198 / 3,958 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03a_PlankBay`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN03a_PlankBay_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03a/QN03a_PlankBay/QN03a_PlankBay.fbx`、`art/exports/qingxi-interiors-c/QN03a/QN03a_PlankBay/QN03a_PlankBay.glb`、`art/exports/qingxi-interiors-c/QN03a/QN03a_PlankBay/QN03a_PlankBay.blend` |

### QN03b_Bench_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.2 × 0.2824 × 0.4501 m |
| 三角面 LOD0 / LOD1 / LOD2 | 5,672 / 2,836 / 850 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03b_Bench_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN03b_Bench_A_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03b/QN03b_Bench_A/QN03b_Bench_A.fbx`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Bench_A/QN03b_Bench_A.glb`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Bench_A/QN03b_Bench_A.blend` |

### QN03b_Bench_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.2 × 0.2114 × 0.4504 m |
| 三角面 LOD0 / LOD1 / LOD2 | 5,360 / 2,680 / 804 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03b_Bench_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN03b_Bench_B_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03b/QN03b_Bench_B/QN03b_Bench_B.fbx`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Bench_B/QN03b_Bench_B.glb`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Bench_B/QN03b_Bench_B.blend` |

### QN03b_Bench_C
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.22 × 0.2404 × 0.4503 m |
| 三角面 LOD0 / LOD1 / LOD2 | 5,656 / 2,828 / 848 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03b_Bench_C`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN03b_Bench_C_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03b/QN03b_Bench_C/QN03b_Bench_C.fbx`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Bench_C/QN03b_Bench_C.glb`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Bench_C/QN03b_Bench_C.blend` |

### QN03b_Bench_D
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.2 × 0.2744 × 0.4603 m |
| 三角面 LOD0 / LOD1 / LOD2 | 6,452 / 3,226 / 966 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03b_Bench_D`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN03b_Bench_D_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03b/QN03b_Bench_D/QN03b_Bench_D.fbx`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Bench_D/QN03b_Bench_D.glb`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Bench_D/QN03b_Bench_D.blend` |

### QN03b_Table_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.9013 × 0.9 × 0.7809 m |
| 三角面 LOD0 / LOD1 / LOD2 | 14,680 / 7,340 / 2,202 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03b_Table_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN03b_Table_A_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03b/QN03b_Table_A/QN03b_Table_A.fbx`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Table_A/QN03b_Table_A.glb`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Table_A/QN03b_Table_A.blend` |

### QN03b_Table_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.9023 × 0.9 × 0.7809 m |
| 三角面 LOD0 / LOD1 / LOD2 | 13,064 / 6,532 / 1,958 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03b_Table_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN03b_Table_B_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03b/QN03b_Table_B/QN03b_Table_B.fbx`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Table_B/QN03b_Table_B.glb`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Table_B/QN03b_Table_B.blend` |

### QN03b_Table_C
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.9017 × 0.9 × 0.7815 m |
| 三角面 LOD0 / LOD1 / LOD2 | 15,504 / 7,752 / 2,324 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03b_Table_C`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN03b_Table_C_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03b/QN03b_Table_C/QN03b_Table_C.fbx`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Table_C/QN03b_Table_C.glb`、`art/exports/qingxi-interiors-c/QN03b/QN03b_Table_C/QN03b_Table_C.blend` |

### QN03c_Bowl_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.0848 × 0.0848 × 0.052 m |
| 三角面 LOD0 / LOD1 / LOD2 | 5,920 / 2,960 / 888 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03c_Bowl_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03c/QN03c_Bowl_A/QN03c_Bowl_A.fbx`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Bowl_A/QN03c_Bowl_A.glb`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Bowl_A/QN03c_Bowl_A.blend` |

### QN03c_Bowl_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.0808 × 0.0808 × 0.05 m |
| 三角面 LOD0 / LOD1 / LOD2 | 5,760 / 2,880 / 864 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03c_Bowl_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03c/QN03c_Bowl_B/QN03c_Bowl_B.fbx`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Bowl_B/QN03c_Bowl_B.glb`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Bowl_B/QN03c_Bowl_B.blend` |

### QN03c_Bowl_C
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.0828 × 0.0828 × 0.054 m |
| 三角面 LOD0 / LOD1 / LOD2 | 5,760 / 2,880 / 864 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03c_Bowl_C`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03c/QN03c_Bowl_C/QN03c_Bowl_C.fbx`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Bowl_C/QN03c_Bowl_C.glb`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Bowl_C/QN03c_Bowl_C.blend` |

### QN03c_Bowl_D
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.0868 × 0.0868 × 0.051 m |
| 三角面 LOD0 / LOD1 / LOD2 | 5,920 / 2,960 / 888 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03c_Bowl_D`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03c/QN03c_Bowl_D/QN03c_Bowl_D.fbx`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Bowl_D/QN03c_Bowl_D.glb`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Bowl_D/QN03c_Bowl_D.blend` |

### QN03c_Kettle
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.3145 × 0.2052 × 0.3271 m |
| 三角面 LOD0 / LOD1 / LOD2 | 19,748 / 9,874 / 2,962 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03c_Kettle`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03c/QN03c_Kettle/QN03c_Kettle.fbx`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Kettle/QN03c_Kettle.glb`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Kettle/QN03c_Kettle.blend` |

### QN03c_Teapot_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.214 × 0.1575 × 0.2446 m |
| 三角面 LOD0 / LOD1 / LOD2 | 14,476 / 7,238 / 2,170 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03c_Teapot_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03c/QN03c_Teapot_A/QN03c_Teapot_A.fbx`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Teapot_A/QN03c_Teapot_A.glb`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Teapot_A/QN03c_Teapot_A.blend` |

### QN03c_Teapot_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.2035 × 0.1963 × 0.097 m |
| 三角面 LOD0 / LOD1 / LOD2 | 11,668 / 5,834 / 1,750 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03c_Teapot_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03c/QN03c_Teapot_B/QN03c_Teapot_B.fbx`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Teapot_B/QN03c_Teapot_B.glb`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Teapot_B/QN03c_Teapot_B.blend` |

### QN03c_Teapot_C
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1635 × 0.1064 × 0.1 m |
| 三角面 LOD0 / LOD1 / LOD2 | 10,524 / 5,262 / 1,578 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03c_Teapot_C`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03c/QN03c_Teapot_C/QN03c_Teapot_C.fbx`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Teapot_C/QN03c_Teapot_C.glb`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Teapot_C/QN03c_Teapot_C.blend` |

### QN03c_Tray_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.3178 × 0.3177 × 0.0353 m |
| 三角面 LOD0 / LOD1 / LOD2 | 44,896 / 22,448 / 6,734 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03c_Tray_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03c/QN03c_Tray_A/QN03c_Tray_A.fbx`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Tray_A/QN03c_Tray_A.glb`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Tray_A/QN03c_Tray_A.blend` |

### QN03c_Tray_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.3596 × 0.22 × 0.0399 m |
| 三角面 LOD0 / LOD1 / LOD2 | 1,920 / 960 / 288 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03c_Tray_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03c/QN03c_Tray_B/QN03c_Tray_B.fbx`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Tray_B/QN03c_Tray_B.glb`、`art/exports/qingxi-interiors-c/QN03c/QN03c_Tray_B/QN03c_Tray_B.blend` |

### QN03d_Stove
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.7651 × 0.7416 × 0.8115 m |
| 三角面 LOD0 / LOD1 / LOD2 | 26,240 / 13,120 / 3,909 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 2（`M_QN03d_Stove`、`M_QN03d_Stove_Embers`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN03d_Stove_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03d/QN03d_Stove/QN03d_Stove.fbx`、`art/exports/qingxi-interiors-c/QN03d/QN03d_Stove/QN03d_Stove.glb`、`art/exports/qingxi-interiors-c/QN03d/QN03d_Stove/QN03d_Stove.blend` |

### QN04a_Stair
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.847 × 2.4285 × 4.111 m |
| 三角面 LOD0 / LOD1 / LOD2 | 12,688 / 6,344 / 1,902 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04a_Stair`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN04a_Stair_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04a/QN04a_Stair/QN04a_Stair.fbx`、`art/exports/qingxi-interiors-c/QN04a/QN04a_Stair/QN04a_Stair.glb`、`art/exports/qingxi-interiors-c/QN04a/QN04a_Stair/QN04a_Stair.blend` |

### QN04a_UpperFloor
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 7.65 × 5.65 × 0.2419 m |
| 三角面 LOD0 / LOD1 / LOD2 | 58,280 / 29,140 / 8,742 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04a_UpperFloor`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04a/QN04a_UpperFloor/QN04a_UpperFloor.fbx`、`art/exports/qingxi-interiors-c/QN04a/QN04a_UpperFloor/QN04a_UpperFloor.glb`、`art/exports/qingxi-interiors-c/QN04a/QN04a_UpperFloor/QN04a_UpperFloor.blend` |

### QN04b_Shelf_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.0 × 0.511 × 2.0 m |
| 三角面 LOD0 / LOD1 / LOD2 | 17,424 / 8,712 / 2,612 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04b_Shelf_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN04b_Shelf_A_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04b/QN04b_Shelf_A/QN04b_Shelf_A.fbx`、`art/exports/qingxi-interiors-c/QN04b/QN04b_Shelf_A/QN04b_Shelf_A.glb`、`art/exports/qingxi-interiors-c/QN04b/QN04b_Shelf_A/QN04b_Shelf_A.blend` |

### QN04b_Shelf_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.0 × 0.5605 × 2.0 m |
| 三角面 LOD0 / LOD1 / LOD2 | 14,516 / 7,258 / 2,176 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04b_Shelf_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN04b_Shelf_B_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04b/QN04b_Shelf_B/QN04b_Shelf_B.fbx`、`art/exports/qingxi-interiors-c/QN04b/QN04b_Shelf_B/QN04b_Shelf_B.glb`、`art/exports/qingxi-interiors-c/QN04b/QN04b_Shelf_B/QN04b_Shelf_B.blend` |

### QN04b_Shelf_C
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.023 × 0.5115 × 2.0 m |
| 三角面 LOD0 / LOD1 / LOD2 | 20,564 / 10,282 / 3,084 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04b_Shelf_C`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN04b_Shelf_C_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04b/QN04b_Shelf_C/QN04b_Shelf_C.fbx`、`art/exports/qingxi-interiors-c/QN04b/QN04b_Shelf_C/QN04b_Shelf_C.glb`、`art/exports/qingxi-interiors-c/QN04b/QN04b_Shelf_C/QN04b_Shelf_C.blend` |

### QN04c_Jar_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.3816 × 0.3787 × 0.444 m |
| 三角面 LOD0 / LOD1 / LOD2 | 33,280 / 16,640 / 4,992 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Jar_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN04c_Jar_A_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Jar_A/QN04c_Jar_A.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Jar_A/QN04c_Jar_A.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Jar_A/QN04c_Jar_A.blend` |

### QN04c_Jar_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.3328 × 0.3346 × 0.41 m |
| 三角面 LOD0 / LOD1 / LOD2 | 31,040 / 15,520 / 4,656 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Jar_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN04c_Jar_B_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Jar_B/QN04c_Jar_B.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Jar_B/QN04c_Jar_B.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Jar_B/QN04c_Jar_B.blend` |

### QN04c_Jar_C
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.3292 × 0.3311 × 0.433 m |
| 三角面 LOD0 / LOD1 / LOD2 | 31,840 / 15,920 / 4,776 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Jar_C`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN04c_Jar_C_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Jar_C/QN04c_Jar_C.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Jar_C/QN04c_Jar_C.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Jar_C/QN04c_Jar_C.blend` |

### QN04c_Lamp_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.122 × 0.112 × 0.1071 m |
| 三角面 LOD0 / LOD1 / LOD2 | 10,768 / 5,384 / 1,614 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Lamp_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Lamp_A/QN04c_Lamp_A.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Lamp_A/QN04c_Lamp_A.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Lamp_A/QN04c_Lamp_A.blend` |

### QN04c_Lamp_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.148 × 0.112 × 0.0301 m |
| 三角面 LOD0 / LOD1 / LOD2 | 5,428 / 2,714 / 814 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Lamp_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Lamp_B/QN04c_Lamp_B.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Lamp_B/QN04c_Lamp_B.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Lamp_B/QN04c_Lamp_B.blend` |

### QN04c_Pot_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1361 × 0.1362 × 0.1647 m |
| 三角面 LOD0 / LOD1 / LOD2 | 11,040 / 5,520 / 1,656 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Pot_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_A/QN04c_Pot_A.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_A/QN04c_Pot_A.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_A/QN04c_Pot_A.blend` |

### QN04c_Pot_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1248 × 0.1239 × 0.163 m |
| 三角面 LOD0 / LOD1 / LOD2 | 13,760 / 6,880 / 2,064 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Pot_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_B/QN04c_Pot_B.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_B/QN04c_Pot_B.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_B/QN04c_Pot_B.blend` |

### QN04c_Pot_C
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1158 × 0.1168 × 0.1308 m |
| 三角面 LOD0 / LOD1 / LOD2 | 11,040 / 5,520 / 1,656 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Pot_C`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_C/QN04c_Pot_C.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_C/QN04c_Pot_C.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_C/QN04c_Pot_C.blend` |

### QN04c_Stack_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.2957 × 0.1908 × 0.1429 m |
| 三角面 LOD0 / LOD1 / LOD2 | 42,632 / 21,316 / 6,394 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Stack_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_A/QN04c_Stack_A.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_A/QN04c_Stack_A.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_A/QN04c_Stack_A.blend` |

### QN04c_Stack_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.2071 × 0.2068 × 0.0792 m |
| 三角面 LOD0 / LOD1 / LOD2 | 45,120 / 22,560 / 6,768 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Stack_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_B/QN04c_Stack_B.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_B/QN04c_Stack_B.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_B/QN04c_Stack_B.blend` |

### QN04c_Stack_C
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1817 × 0.182 × 0.0737 m |
| 三角面 LOD0 / LOD1 / LOD2 | 40,320 / 20,160 / 6,048 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Stack_C`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_C/QN04c_Stack_C.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_C/QN04c_Stack_C.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_C/QN04c_Stack_C.blend` |

### QN04c_Vat_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.7219 × 0.7193 × 0.883 m |
| 三角面 LOD0 / LOD1 / LOD2 | 46,240 / 23,120 / 6,936 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Vat_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN04c_Vat_A_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Vat_A/QN04c_Vat_A.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Vat_A/QN04c_Vat_A.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Vat_A/QN04c_Vat_A.blend` |

### QN04c_Vat_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.7127 × 0.7166 × 0.8725 m |
| 三角面 LOD0 / LOD1 / LOD2 | 44,960 / 22,480 / 6,744 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Vat_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN04c_Vat_B_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Vat_B/QN04c_Vat_B.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Vat_B/QN04c_Vat_B.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Vat_B/QN04c_Vat_B.blend` |

### QN05a_Frontage
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 4.0 × 2.0186 × 3.2 m |
| 三角面 LOD0 / LOD1 / LOD2 | 33,032 / 16,516 / 4,954 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN05a_Frontage`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN05a_Frontage_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN05a/QN05a_Frontage/QN05a_Frontage.fbx`、`art/exports/qingxi-interiors-c/QN05a/QN05a_Frontage/QN05a_Frontage.glb`、`art/exports/qingxi-interiors-c/QN05a/QN05a_Frontage/QN05a_Frontage.blend` |

### QN05b_Candles
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.252 × 0.1522 × 0.1727 m |
| 三角面 LOD0 / LOD1 / LOD2 | 3,876 / 1,938 / 572 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN05b_Candles`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN05b/QN05b_Candles/QN05b_Candles.fbx`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Candles/QN05b_Candles.glb`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Candles/QN05b_Candles.blend` |

### QN05b_HangPole
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.3 × 0.0566 × 0.9967 m |
| 三角面 LOD0 / LOD1 / LOD2 | 1,988 / 994 / 294 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN05b_HangPole`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN05b/QN05b_HangPole/QN05b_HangPole.fbx`、`art/exports/qingxi-interiors-c/QN05b/QN05b_HangPole/QN05b_HangPole.glb`、`art/exports/qingxi-interiors-c/QN05b/QN05b_HangPole/QN05b_HangPole.blend` |

### QN05b_Hats
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.493 × 0.4929 × 0.4964 m |
| 三角面 LOD0 / LOD1 / LOD2 | 4,382 / 2,190 / 654 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN05b_Hats`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN05b/QN05b_Hats/QN05b_Hats.fbx`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Hats/QN05b_Hats.glb`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Hats/QN05b_Hats.blend` |

### QN05b_Incense
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.368 × 0.2342 × 0.3613 m |
| 三角面 LOD0 / LOD1 / LOD2 | 1,696 / 792 / 198 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN05b_Incense`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN05b/QN05b_Incense/QN05b_Incense.fbx`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Incense/QN05b_Incense.glb`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Incense/QN05b_Incense.blend` |

### QN05b_OilPot
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.2811 × 0.2105 × 0.4237 m |
| 三角面 LOD0 / LOD1 / LOD2 | 21,280 / 10,640 / 3,192 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN05b_OilPot`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN05b/QN05b_OilPot/QN05b_OilPot.fbx`、`art/exports/qingxi-interiors-c/QN05b/QN05b_OilPot/QN05b_OilPot.glb`、`art/exports/qingxi-interiors-c/QN05b/QN05b_OilPot/QN05b_OilPot.blend` |

### QN05b_RiceVat_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.8198 × 0.6297 × 0.7929 m |
| 三角面 LOD0 / LOD1 / LOD2 | 5,968 / 2,984 / 892 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN05b_RiceVat_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN05b_RiceVat_A_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN05b/QN05b_RiceVat_A/QN05b_RiceVat_A.fbx`、`art/exports/qingxi-interiors-c/QN05b/QN05b_RiceVat_A/QN05b_RiceVat_A.glb`、`art/exports/qingxi-interiors-c/QN05b/QN05b_RiceVat_A/QN05b_RiceVat_A.blend` |

### QN05b_RiceVat_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.466 × 0.4659 × 0.573 m |
| 三角面 LOD0 / LOD1 / LOD2 | 6,368 / 3,183 / 954 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN05b_RiceVat_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN05b_RiceVat_B_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN05b/QN05b_RiceVat_B/QN05b_RiceVat_B.fbx`、`art/exports/qingxi-interiors-c/QN05b/QN05b_RiceVat_B/QN05b_RiceVat_B.glb`、`art/exports/qingxi-interiors-c/QN05b/QN05b_RiceVat_B/QN05b_RiceVat_B.blend` |

### QN05b_Rope
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.266 × 0.2006 × 0.4158 m |
| 三角面 LOD0 / LOD1 / LOD2 | 6,518 / 3,249 / 965 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN05b_Rope`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN05b/QN05b_Rope/QN05b_Rope.fbx`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Rope/QN05b_Rope.glb`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Rope/QN05b_Rope.blend` |

### QN05b_SaltJar
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.3015 × 0.2468 × 0.3064 m |
| 三角面 LOD0 / LOD1 / LOD2 | 16,340 / 8,170 / 2,450 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN05b_SaltJar`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN05b/QN05b_SaltJar/QN05b_SaltJar.fbx`、`art/exports/qingxi-interiors-c/QN05b/QN05b_SaltJar/QN05b_SaltJar.glb`、`art/exports/qingxi-interiors-c/QN05b/QN05b_SaltJar/QN05b_SaltJar.blend` |

### QN05b_Sandals
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1037 × 0.0646 × 0.8385 m |
| 三角面 LOD0 / LOD1 / LOD2 | 1,562 / 780 / 231 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN05b_Sandals`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN05b/QN05b_Sandals/QN05b_Sandals.fbx`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Sandals/QN05b_Sandals.glb`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Sandals/QN05b_Sandals.blend` |

### QN05b_Shelf_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.616 × 0.4772 × 2.0084 m |
| 三角面 LOD0 / LOD1 / LOD2 | 20,400 / 10,200 / 3,044 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN05b_Shelf_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN05b_Shelf_A_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN05b/QN05b_Shelf_A/QN05b_Shelf_A.fbx`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Shelf_A/QN05b_Shelf_A.glb`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Shelf_A/QN05b_Shelf_A.blend` |

### QN05b_Shelf_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.8467 × 0.595 × 1.2096 m |
| 三角面 LOD0 / LOD1 / LOD2 | 16,644 / 8,322 / 2,495 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN05b_Shelf_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN05b_Shelf_B_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN05b/QN05b_Shelf_B/QN05b_Shelf_B.fbx`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Shelf_B/QN05b_Shelf_B.glb`、`art/exports/qingxi-interiors-c/QN05b/QN05b_Shelf_B/QN05b_Shelf_B.blend` |

### QN06_Cobweb_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.3154 × 0.4799 × 0.7935 m |
| 三角面 LOD0 / LOD1 / LOD2 | 1,890 / 939 / 263 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 1（`M_QN06_Cobweb_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN06/QN06_Cobweb_A/QN06_Cobweb_A.fbx`、`art/exports/qingxi-interiors-c/QN06/QN06_Cobweb_A/QN06_Cobweb_A.glb`、`art/exports/qingxi-interiors-c/QN06/QN06_Cobweb_A/QN06_Cobweb_A.blend` |

### QN06_Cobweb_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.8 × 0.0366 × 0.4608 m |
| 三角面 LOD0 / LOD1 / LOD2 | 1,432 / 704 / 185 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 1（`M_QN06_Cobweb_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN06/QN06_Cobweb_B/QN06_Cobweb_B.fbx`、`art/exports/qingxi-interiors-c/QN06/QN06_Cobweb_B/QN06_Cobweb_B.glb`、`art/exports/qingxi-interiors-c/QN06/QN06_Cobweb_B/QN06_Cobweb_B.blend` |

### QN06_FallenRafters
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.2326 × 1.0805 × 3.2671 m |
| 三角面 LOD0 / LOD1 / LOD2 | 1,620 / 810 / 227 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN06_FallenRafters`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN06_FallenRafters_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN06/QN06_FallenRafters/QN06_FallenRafters.fbx`、`art/exports/qingxi-interiors-c/QN06/QN06_FallenRafters/QN06_FallenRafters.glb`、`art/exports/qingxi-interiors-c/QN06/QN06_FallenRafters/QN06_FallenRafters.blend` |

### QN06_FloorLitter
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 6.26 × 5.2731 × 0.0695 m |
| 三角面 LOD0 / LOD1 / LOD2 | 13,460 / 6,729 / 2,018 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN06_FloorLitter`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN06/QN06_FloorLitter/QN06_FloorLitter.fbx`、`art/exports/qingxi-interiors-c/QN06/QN06_FloorLitter/QN06_FloorLitter.glb`、`art/exports/qingxi-interiors-c/QN06/QN06_FloorLitter/QN06_FloorLitter.blend` |

### QN06_RoofBroken
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 7.0 × 6.5735 × 1.6822 m |
| 三角面 LOD0 / LOD1 / LOD2 | 67,984 / 33,992 / 10,196 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN06_RoofBroken`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN06/QN06_RoofBroken/QN06_RoofBroken.fbx`、`art/exports/qingxi-interiors-c/QN06/QN06_RoofBroken/QN06_RoofBroken.glb`、`art/exports/qingxi-interiors-c/QN06/QN06_RoofBroken/QN06_RoofBroken.blend` |

### QN06_Stool
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.5 × 0.222 × 0.455 m |
| 三角面 LOD0 / LOD1 / LOD2 | 2,588 / 1,294 / 388 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN06_Stool`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN06_Stool_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN06/QN06_Stool/QN06_Stool.fbx`、`art/exports/qingxi-interiors-c/QN06/QN06_Stool/QN06_Stool.glb`、`art/exports/qingxi-interiors-c/QN06/QN06_Stool/QN06_Stool.blend` |

### QN06_Stool_Toppled
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.5 × 0.455 × 0.2219 m |
| 三角面 LOD0 / LOD1 / LOD2 | 2,588 / 1,294 / 388 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN06_Stool_Toppled`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN06_Stool_Toppled_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN06/QN06_Stool_Toppled/QN06_Stool_Toppled.fbx`、`art/exports/qingxi-interiors-c/QN06/QN06_Stool_Toppled/QN06_Stool_Toppled.glb`、`art/exports/qingxi-interiors-c/QN06/QN06_Stool_Toppled/QN06_Stool_Toppled.blend` |

### QN06_TileHeap
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.8684 × 1.7154 × 0.3302 m |
| 三角面 LOD0 / LOD1 / LOD2 | 16,430 / 8,215 / 2,457 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN06_TileHeap`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN06/QN06_TileHeap/QN06_TileHeap.fbx`、`art/exports/qingxi-interiors-c/QN06/QN06_TileHeap/QN06_TileHeap.glb`、`art/exports/qingxi-interiors-c/QN06/QN06_TileHeap/QN06_TileHeap.blend` |

### QN06_Weeds_A
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.161 × 0.3928 × 0.3171 m |
| 三角面 LOD0 / LOD1 / LOD2 | 2,986 / 1,493 / 447 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN06_Weeds_A`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN06/QN06_Weeds_A/QN06_Weeds_A.fbx`、`art/exports/qingxi-interiors-c/QN06/QN06_Weeds_A/QN06_Weeds_A.glb`、`art/exports/qingxi-interiors-c/QN06/QN06_Weeds_A/QN06_Weeds_A.blend` |

### QN06_Weeds_B
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.7454 × 0.5913 × 0.4975 m |
| 三角面 LOD0 / LOD1 / LOD2 | 3,522 / 1,761 / 528 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN06_Weeds_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN06/QN06_Weeds_B/QN06_Weeds_B.fbx`、`art/exports/qingxi-interiors-c/QN06/QN06_Weeds_B/QN06_Weeds_B.glb`、`art/exports/qingxi-interiors-c/QN06/QN06_Weeds_B/QN06_Weeds_B.blend` |

### QN07_Broom
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.3711 × 0.401 × 1.4327 m |
| 三角面 LOD0 / LOD1 / LOD2 | 1,152 / 573 / 153 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN07_Broom`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN07/QN07_Broom/QN07_Broom.fbx`、`art/exports/qingxi-interiors-c/QN07/QN07_Broom/QN07_Broom.glb`、`art/exports/qingxi-interiors-c/QN07/QN07_Broom/QN07_Broom.blend` |

### QN07_MatCover
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.2703 × 1.776 × 4.2362 m |
| 三角面 LOD0 / LOD1 / LOD2 | 7,028 / 3,514 / 1,054 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN07_MatCover`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN07_MatCover_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN07/QN07_MatCover/QN07_MatCover.fbx`、`art/exports/qingxi-interiors-c/QN07/QN07_MatCover/QN07_MatCover.glb`、`art/exports/qingxi-interiors-c/QN07/QN07_MatCover/QN07_MatCover.blend` |

### QN07_TilePile
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.9338 × 0.8489 × 0.3516 m |
| 三角面 LOD0 / LOD1 / LOD2 | 7,558 / 3,779 / 1,132 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN07_TilePile`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN07/QN07_TilePile/QN07_TilePile.fbx`、`art/exports/qingxi-interiors-c/QN07/QN07_TilePile/QN07_TilePile.glb`、`art/exports/qingxi-interiors-c/QN07/QN07_TilePile/QN07_TilePile.blend` |
