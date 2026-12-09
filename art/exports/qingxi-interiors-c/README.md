| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-12-07/C-150h-shop-interiors.md（第一批：QN01–QN02） |
| ID | QN01、QN02a、QN02b、QN02c、QN02d、QN02e |
| 分支／PR | art/c-1207-qn-pharmacy ／ z1nnz/chengtian#166 |
| 版本 | v001（QN02b 檔名帶 `_v001`；其餘第一版不帶版號，之後改版另存 v002，不覆寫） |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，259 項全部通過） ／ Visually Verified（Blender 審圖）／ In-game Verified：未驗（沒放進正式場景） |
| 素材來源 | 原創；三視圖與情境圖在 `art/references/QN01/`、`QN02a/`–`QN02e/`，選圖和取捨寫在各自的 `prompt.txt` |

# 青溪藥鋪室內：房間殼套件 QN01、藥鋪 QN02a–QN02e

12/07 C 包第一批：一套可以拼出店內空間的房間殼（牆、牆角、地面、門、窗、屋架），用它拼成的青溪藥鋪（H01），和藥鋪裡的家具小物。

**共同做法**
- 每件先出三視圖（各 4 張）、自評挑一張，分數和「哪裡不要照做」寫在 `art/references/<ID>/prompt.txt`，再建模；至少三輪對照，每輪改差最多的一點。
- 單位公尺，Blender −Y 是正面（FBX／Unity 是 −Z）。原點在底部中心 z = 0；例外寫在各件說明。
- 一件一張圖集：比人大的 2048、比人小的 1024；Albedo（sRGB）、Normal（OpenGL +Y）、ORM（R AO、G 粗糙、B 金屬）、MaskURP（R 金屬、G AO、A 光滑）。百子櫃兩款例外：木料一張 2048、銅拉環和紙籤一張 1024。
- LOD0 不刪細節，LOD1 約 50%、LOD2 約 15%。可有可無的小東西放 `Detail_*`（標準畫質可關）。
- 會擋路的件有 `<ID>_Collision`（Unity 用 MeshCollider、不顯示）；吊掛的乾藥草和屋架在頭頂上，不做碰撞，model_info 寫 `collision: false`。
- 光不烘進貼圖。QN02a 用 `Light_Window_*`、`Light_Door_*`、`Light_Lamp_*` 空物件標位置。
- 每件匯出 `.blend`、`.fbx`（LOD0–2＋碰撞）、`.glb`、`model_info.json`、`validation.json`。
- 驗收：`blender -b <export.blend> -P art/source/qingxi-interiors-c/validate_qn.py -- --qa <blender-asset-qa scripts>`，檢查原點、LOD 比例、碰撞、貼圖尺寸與色彩空間、未套用縮放，以及網格檢查（共面重疊 1 mm、毫米級的 `Detail_*` 之間 0.2 mm；懸空、法線、退化面、UV）。全部 33 件通過。
- Unity：`UNITY=<Unity.exe 6000.3.28f1> sh art/source/qingxi-interiors-c/unity/run_unity_check.sh`，結果在 `art/previews/qingxi-interiors-c/unity/report.txt`。33 件全部通過：尺寸、原點、各 LOD 三角面與物件數、材質與圖集尺寸、碰撞（含射線測試）；另拍正、側、背、斜、特寫與 LOD0–2 審圖。
- 烘焙中間檔和木紋照片不進 repo：照片放 `workspaces/tooling/textures/Wood060`（或環境變數 `YC_PHOTO_TEX`），中間檔寫到 `workspaces/tooling/bake-cache/qingxi-interiors-c/`。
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
