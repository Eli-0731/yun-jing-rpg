| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-12-15/C-150h-eli.md（室內第二批），規格沿用 docs/execution/2026-12-07/C-150h-shop-interiors.md |
| ID | 第一批 QN01、QN02a–QN02h；第二批 QN03a–QN03d、QN04a–QN04c |
| 分支／PR | 第一批 art/c-1207-qn-pharmacy ／ z1nnz/chengtian#166；第二批 art/c-1207-qn-tea-pottery（已整合 #166） |
| 版本 | 第一批採 #166 審查後版本。第二批沿用未送審的 v001 檔名，本輪更新泥地、木作、陶釉與兩間店的擺設。 |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，632 項全部通過） ／ Visually Verified（Blender 審圖）／ In-game Verified：未驗（沒放進正式場景） |
| 素材來源 | 原創；三視圖與情境圖在 `art/references/QN01/`、`QN02a/`–`QN02h/`、`QN03a/`–`QN03d/`、`QN04a/`–`QN04c/`，選圖和取捨寫在各自的 `prompt.txt` |

# 青溪的店：房間殼套件 QN01、藥鋪 QN02、茶屋 QN03、陶器店 QN04

12/07 C 包：一套可以拼出店內空間的房間殼（牆、牆角、地面、門、窗、屋架）；第一批用它拼成的青溪藥鋪（H01）和藥鋪裡的家具小物，第二批的茶屋（H06）、陶器店一樓（H07）和裡面的東西寫在後半。

**共同做法**
- 每件先出三視圖（各 4 張）、自評挑一張，分數和「哪裡不要照做」寫在 `art/references/<ID>/prompt.txt`，再建模；至少三輪對照，每輪改差最多的一點。
- 單位公尺，Blender −Y 是正面（FBX／Unity 是 −Z）。原點在底部中心 z = 0；例外寫在各件說明。
- 一件一張圖集：比人大的 2048、比人小的 1024；Albedo（sRGB）、Normal（OpenGL +Y）、ORM（R AO、G 粗糙、B 金屬）、MaskURP（R 金屬、G AO、A 光滑）。百子櫃兩款例外：木料一張 2048、銅拉環和紙籤一張 1024。
- LOD0 不刪細節，LOD1 約 50%、LOD2 約 15%。可有可無的小東西放 `Detail_*`（標準畫質可關）。
- 會擋路的件有 `<ID>_Collision`（Unity 用 MeshCollider、不顯示）；吊掛的乾藥草和屋架在頭頂上，不做碰撞，model_info 寫 `collision: false`。
- 光不烘進貼圖。QN02a 用 `Light_Window_*`、`Light_Door_*`、`Light_Lamp_*` 空物件標位置。
- 每件匯出 `.blend`、`.fbx`（LOD0–2＋碰撞）、`.glb`、`model_info.json`、`validation.json`。
- 驗收：`blender -b <export.blend> -P art/source/qingxi-interiors-c/validate_qn.py -- --qa <blender-asset-qa scripts>`，檢查原點、LOD 比例、碰撞、貼圖尺寸與色彩空間、未套用縮放，以及網格檢查（共面重疊 1 mm、毫米級的 `Detail_*` 之間 0.2 mm；懸空、法線、退化面、UV）。全部 83 件通過。
- Unity：`UNITY=<Unity.exe 6000.3.28f1> sh art/source/qingxi-interiors-c/unity/run_unity_check.sh`，結果在 `art/previews/qingxi-interiors-c/unity/report.txt`。83 件全部通過：尺寸、原點、各 LOD 三角面與物件數、材質與圖集尺寸、碰撞（含射線測試）、爐灶炭火的發光材質；另拍正、側、背、斜、特寫與 LOD0–2 審圖。
- 烘焙中間檔和掃描材質照片不進 repo：照片放 `workspaces/tooling/textures/<名稱>/`（或環境變數 `YC_PHOTO_TEX`），中間檔寫到 `workspaces/tooling/bake-cache/qingxi-interiors-c/`。用到的都是 ambientCG 的 CC0 掃描（2K JPG）：木頭 Wood060、Wood062、泥地 Ground103、石板 Rock001、陶釉 GlazedTerracotta001，第二批另有磚 Bricks058、灰泥 Plaster007、樹皮 Bark012、原木切面 TreeEnd002、繩 Rope001、舊銅 Metal047B、竹 Bamboo002C，茶屋第四輪另有錫 Metal062C、鑄鐵 Metal052C、粗麻布 Fabric063、棕櫚纖維 ThatchedRoof001A。從 `https://ambientcg.com/get?file=<名稱>_2K-JPG.zip` 下載解壓到同名資料夾即可重建；匯出的圖集已經烘好，Unity 不需要這些照片。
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
| QN02f 多寶格／QN02g 匾額／QN02h 藥籤吊桿 | `$B -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02fgh.py -- shelf`（或 `plaque`、`tagrod`；走 QN02b 同一條烘焙管線） |
| QN03b–QN04c、QN03a 板門、QN04a 樓梯和樓板 | `$B -b --factory-startup -P art/source/qingxi-interiors-c/build_qn_items_export.py -- <build_qn03b／build_qn03c／build_qn03d／build_qn04b／build_qn04c／build_qn03a／build_qn04a> <件> [件 ...]`（例：`-- build_qn03b Table_A Bench_A`） |
| QN03a、QN04a 擺放與照片 | `$B -b --factory-startup -P art/source/qingxi-interiors-c/build_qn03a_layout.py`（或 `build_qn04a_layout.py`），再 `$B -b <拼好的 .blend> -P art/source/qingxi-interiors-c/qn_room_photos.py -- QN03a_TeaHouse`（或 `QN04a_PotteryShop`） |
| 對照圖 | `$B -b --factory-startup -P docs/execution/2026-12-04/tools/render_item.py -- <blend> <資料夾> <ID>`，再 `python art/source/qingxi-interiors-c/qn_compare.py <三視圖> <資料夾> <ID> <輪次>` |

## QN01 房間殼套件

### 第二輪（r2，2026-12-13，#166 審查）

審查說的三點，照核心組的做法（`docs/standards/material-kit/核心組的做法細節.md`、#167 `qb01_mill.py` 的 `_loss()`）改。QN01 除了門窗和泥地以外全部重新烘焙、匯出、驗收；審查第 1 點說的百子櫃、櫃檯、病床也一起改。程式在 `build_qn01_lib.py` 的 `wood_mat`、`flagstone_mat`、`_plaster_loss`、`_build_plaster_face_obj`，家具在 `qn_oldwood.py`；照片只取明暗（除以平均值）疊在程序底色上。

- **房間的木頭（樑、桁、椽、門、窗、過樑、門檻）**：從橘紅改成灰褐（最亮一格約 (0.135, 0.108, 0.080)），樑柱最深、門窗稍淺偏灰；每根木料一個深淺值 `tv`（×0.78–1.22）；Wood062 掃描順著木料長邊；裂紋 1.35。髒有原因：離地 30 cm 內發黑（`gz` 頂點屬性＝裝好後離地高度）、高處朝上的面積灰變淺灰、門環一帶和門扇相合處、門檻中段磨亮偏暖（`wr` 屬性）。
- **家具的木頭（百子櫃兩款、櫃檯兩段、病床角）**：原本是 Wood060 照片（本身橘紅，線性平均 0.135, 0.056, 0.027）直接乘染色，紅色是藍色的十倍。改成照片只取明暗、乘灰褐底色（百子櫃最深、約 (0.019, 0.015, 0.011)，櫃檯、床稍淺）；手摸、拉環周圍磨出的木色也從橘色改成暖灰褐。櫃檯檯面加「中間磨亮、四邊積髒變暗」（邊緣 10 cm 內暗、中間一大片亮、粗糙度低）。凹處積灰、離地髒、每塊木料深淺不同照舊。
  - r3c（12-13）：使用者給了兩張藥鋪參考圖，家具改照圖裡的栗褐（舊藥鋪櫃子取樣約 sRGB 91, 68, 57）：底色改成 `qn_oldwood.CABINET` 等栗褐值，紅大約是藍的 2.5 倍，不回 v001 的橘紅（約 8 倍）。前兩輪調深沒效果，原因是磨亮的 `wear` 是頂點屬性、抽屜面只有四角幾個頂點，角上的值內插成整面磨亮蓋掉底色；改成只取 0.55 以上（稜邊、拉環周圍）。積灰色跟著底色走（底色 × 0.45）；櫃檯檯面反光從 0.30 降到 0.18（斜看時反射白牆，檯面發灰）。白天照片裡櫃檯正面約 (89, 64, 54)。
  - r6：主櫃檯和左牆短檯共用深赭色，檯面稍亮、框料最深。Wood060 只取明暗，保留順紋、邊緣積灰和手摸亮面。藥櫃、病床與矮几沿用原色。
- **牆面剝落**：不再是牆中間一團團雜訊（像貼紙），改成：牆腳上方一條參差的帶子（上緣像海岸線，一公尺裡有好幾個起伏，有的段高、有的幾乎沒有）、外牆角和門窗邊各掉一條、牆中間只剩手掌大的小崩點且越往上越少。小崩點只露深色泥漿；大片掉的地方後面才有石塊（凸出牆心 1.8 cm，在灰泥面以內），邊緣看得到 2.5 cm 灰泥厚度。室內的凹角不掉（第一次做成掉一條，看起來像一道黑裂縫）。
- **模組接縫看不出來**：帶子在牆段兩端固定在同一個高度（兩端各 8 cm），相鄰兩段在同一高度接上；灰泥殼的倒角只做剝落邊，牆段兩端的邊保持方的、法線分開（之前整圈倒 4 mm，拼起來每公尺一條小溝，像一片片板子）。藥鋪兩側牆的實牆段一段正放、一段轉 180°，室內輪流看到兩面。
- **灰泥牆面（上半段不再是平的）**：Plaster007 照片明暗、米白偏暖；刷過幾次石灰水的大片深淺；面層石灰水一片片起皮、露出底下偏黃偏暗的舊層（離地 0.9 m 以上，邊上一圈細黑線、凹一層）；幾塊後來補的灰（較白較乾淨、邊上一圈抹刀推起的小稜）；成片的細龜裂（越往下越多）；屋頂下 2.1 m 以上被煙燻得灰褐（煎藥的爐、油燈）；牆腳往上 0.7–1.4 m 的濕氣；屋簷下往下的水痕。新款牆的舊痕少一半。
- **石板地**：底色降暗並從偏藍改成暖灰；每塊深淺差加大（×0.52–1.48）；Rock001 掃描明暗、三層細顆粒、Voronoi 小坑、Pointiness 凹處積髒×0.5／稜線×1.25；從門口帶進來的一層薄土（一大片一大片）、幾塊邊比中間深的舊漬、少數石板有細裂紋；走過的地方磨亮但收一點（之前太亮、反天光像現代地磚）。石板大小差加大、每塊轉 ±0.6°，石縫不是一樣寬的直線；石縫 1.2 cm、塞土褐泥到石板頂下 6.5 mm。**靠牆積灰**做成兩款新地塊：`QN01_Floor_Flagstone_Edge`（+Y 那邊積灰）、`QN01_Floor_Flagstone_Corner`（+X、+Y 兩邊積灰），積灰從地塊邊往內 0.35 m（牆的內面）開始、到 0.75 m 淡掉；原本的 `QN01_Floor_Flagstone` 是走道款。藥鋪四角用牆角款、靠牆用靠牆款，中間和門內用走道款。
- 前後對照（同一個相機）：`art/previews/qingxi-interiors-c/QN02a/QN02a_r2_compare_door.jpg`、`QN02a_r2_compare_closeup.jpg`。

以後每間店都用這套拼：牆厚 0.35 m、牆段 1 m 一格、高 3.2 m；室內尺寸＝房子外寬、外深各減 0.7 m。牆面白灰泥，下半截髒、剝落（2.5 cm 真厚度的灰泥殼，不是貼圖），牆腳 0.4 m 露出凸出 4–5 cm 的亂石。牆段兩端平切，相鄰兩段直接接上不露縫。

| 件 | 說明 |
|---|---|
| `QN01_Wall_Solid_Old`／`_New` | 實牆 1 m。舊款牆腳上方一條高低不齊的剝落帶、大片缺口露出底下的石砌，上半段有起皮、補灰、細裂和煙燻；較新款剝落帶低而淡，只有零星小缺角和水漬 |
| `QN01_Wall_Half_Old`／`_New` | 半段實牆 0.5 m，做法同實牆；偶數寬的牆要讓門窗置中時，在門窗兩邊各補一段（藥鋪背牆就是這樣拼） |
| `QN01_Wall_Window_Old`／`_New` | 窗洞牆 1 m，洞 0.9 × 0.9 m、窗台高 1.0 m；洞口四邊灰泥收口、上緣木過樑 |
| `QN01_Wall_Door_Old`／`_New` | 門洞牆 2 m（兩格），洞 1.0 × 2.1 m，左右各 0.5 m 牆墩，上緣木過樑 |
| `QN01_Wall_Corner_Old`／`_New` | 90° 牆角，兩臂各 1 m（兩段牆拼成 L）；原點在 1 × 1 m 格子中心，外角在 (−0.5, −0.5)，室內在 +X、+Y 那一側 |
| `QN01_Floor_Flagstone` | 舊石板地 2 × 2 m、厚 0.15 m（頂面 z = 0.15）：大小錯縫的青石板、縫裡塞泥、崩角；走道款（走過的地方磨亮） |
| `QN01_Floor_Flagstone_Edge`／`_Corner` | r2 新增：同上，靠牆那一邊（Edge：+Y）或兩邊（Corner：+X、+Y）積灰；擺的時候把積灰那邊轉向牆 |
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

外 8 × 6 m、室內 7.3 × 5.3 m，全部用 QN01 在 1 m 格線上拼：四個牆角、正面「實牆、窗、門（2 m）、窗、實牆」、背面全部實牆（r3c 起不開背窗）、兩側各四段實牆（r2 起一段正放一段轉 180°）；地面十二塊舊石板（r2：四角牆角款、四塊靠牆款、四塊走道款）；QN01_Roof_8x6。門用 B 款（店門），正面兩扇窗用 A 款（Window_B 這間沒用到）。原點在室內地面中心，地面 z = 0（石板頂面），比門外高 0.15 m；正面朝 −Y。

它不是一個合併的網格：`QN02a_Pharmacy_Layout.json` 列出每一件（檔案、位置、繞 Z 旋轉），遊戲照這份拼；`QN02a_Pharmacy.blend` 是拼好的預覽。光源只有空物件：`Light_Window_FrontL`／`FrontR`、`Light_Door_Front`、`Light_Lamp_Counter`、`Light_Lamp_Bed`。

補做（r3d，2026-12-13，照參考圖二補上缺的擺設）：右牆靠後擺多寶格 `QN02f_Shelf`，格裡放十一個陶罐（QN02d 四款輪流、轉不同角度）和一串藥包；多寶格頂上的牆面掛匾 `QN02g_Plaque`（不放字，下緣離地 2.24 m）；兩座百子櫃頂上各擺五個陶罐；櫃前 0.25 m 掛藥籤吊桿 `QN02h_TagRod`，兩條吊繩的繩圈掛在兩根拉樑下，籤下緣離地約 2.0 m，店家在工作走道走動不會碰頭。原本放地上的兩個大藥罐收到多寶格上。

擺設（r5）：兩座百子櫃並排靠背牆，主櫃檯對準兩櫃中線和正門。1.2 m 短檯獨立靠左牆，開口朝室內，與藥碾同側。店家由右側進出，客人可使用整段 2.4 m 檯面；病床角靠右牆、床頭朝前、矮几在房間這一側；六束乾藥草吊在兩根拉樑下、正好在櫃檯上方一排（最低點離地約 2.6 m）；兩個藥罐在轉角段上、藥包在直段上（直段本身帶一把秤），另一把銅秤放在半面百子櫃腰間的工作檯沿、藥碾子放地上。

石板地（r6）：從門口到主櫃檯，兩側走道款的 +X 邊相接，右半轉 180°。中線磨亮，兩側漸淡；靠牆款與牆角款壓暗牆腳，雙牆交界再加深。縫裡用 Ground103 泥土。石面以 Pointiness 將凹處乘 0.5，凸稜乘 1.20–1.25；二維 Voronoi（38）靠近中心處作深色粗糙小坑。三層細粒的尺度為 90、210、430，振幅分別為 ±0.12、±0.14、±0.09。

走道檢查（`walkways`，寬不足 0.9 m 或被家具擋住就不通過）：

| 走道 | 寬 | 擋到的家具 | 結果 |
|---|---|---|---|
| 正門到櫃檯 | 0.9 m | 無 | 通過 |
| 櫃檯前客人站的地方（直段全寬） | 0.9 m | 無 | 通過 |
| 正門沿前牆到病床 | 0.9 m | 無 | 通過 |
| 櫃檯後、百子櫃前的工作走道 | 0.931 m | 無 | 通過 |
| 櫃檯右端到病床（店家進出） | 1.04 m | 無 | 通過 |
| 多寶格前站人的地方（病床外緣線到多寶格正面） | 1.051 m | 無 | 通過 |

- 背牆牆角之間 6 m：實牆 1＋1、半段牆 0.5、實牆 1、半段牆 0.5、實牆 1＋1；兩座百子櫃（各寬 2.4 m）在中線兩邊並排貼齊，合起來 4.8 m。
- 照片在 `art/previews/qingxi-interiors-c/QN02a/`：門口眼高 1.6 m、俯視（屋頂隱藏、1.75 m 人形、綠色是 0.9 m 走道）、櫃檯特寫、和參考圖二同方向的左前角斜看（`QN02a_ref_view.png`）。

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

## QN02f 多寶格、QN02g 匾額、QN02h 藥籤吊桿（r3d 補做）

r7 保留匾心和藥籤的空白。紙籤下緣各有不同的斜摺與缺口，繫繩從籤面穿出。同角度前後比較見 [匾額](../../previews/qingxi-interiors-c/QN02a/QN02a_r7_plaque.jpg) 和 [藥籤](../../previews/qingxi-interiors-c/QN02a/QN02a_r7_tags.jpg)。

使用者 12/13 給的舊藥鋪參考圖二裡，背牆藥櫃、櫃檯之外還有右牆的瓷罐高架、牆上的匾、櫃前一排紅紙籤；照規定先出三視圖（各 3 張、自評選一張，寫在 `art/references/QN02f/`–`QN02h/prompt.txt`）再建模。三件都走百子櫃同一條烘焙管線（`build_qn02b_pipeline.py`，加了 `register_variant`），建模在 `build_qn02fgh.py`。

| 件 | 說明 |
|---|---|
| `QN02f_Shelf` | 多寶格 1.22 × 0.36 × 2.10 m（三視圖 cand-1，92 分）：上半六塊層板、五條豎隔板錯落成階梯格（位置照三視圖量），下半對開兩扇框板門、百子櫃同款銅拉環；背板、側板直拼搭接（縫看得到、不透光）；外露穿榫是 `Detail_Tenon_*`。木料和百子櫃同一套栗褐舊木。木料 2048、銅拉環 1024，碰撞一個方塊 |
| `QN02g_Plaque` | 匾額 1.30 × 0.42 m、厚約 5 cm（cand-2，92 分）：三片橫拼板、四周加凸線，直框順木紋磨出栗褐底色，釘頭下方留有水痕、四角和背撐各兩枚舊鐵釘、上緣兩個帶墊片的鐵環。匾心不放字，黑漆日曬褪成灰黑褐、上半褪得多，稜邊和起皮處露出栗褐木，朝上的面和框內角積灰。在頭頂上，不做碰撞 |
| `QN02h_TagRod` | 藥籤吊桿（cand-2，90 分）：2.5 m 深褐圓木桿、兩端麻繩纏五圈往上 0.65 m 打結成繩圈（間距 2.433 m，對上藥鋪兩根拉樑）；桿下十二張褪色紅紙籤（寬 11–13 cm、長 34–46 cm，下半往前捲、有的缺角撕口）、三個牛皮紙藥包（紙瓣回摺、十字綁繩與正面繩結）、一個頸部纏繩的乾葫蘆，各用一圈短繩套掛在桿上。籤上完全空白。原點在最低點的底部中心；在頭頂上，不做碰撞 |

- 照片材質（ambientCG CC0，只取明暗、放 repo 外）：Wood060（木）、Paper001（紅紙、牛皮紙）、Rope001（麻繩）、Metal047B（舊鐵）。
- 髒的位置：多寶格前緣、門梃拉環周圍磨亮，腳和下櫃積灰；匾上半曬褪、上緣和框內角積灰；紅紙籤下半曬淡、邊緣發黃，繩子靠桿那段較髒；葫蘆腰身和底部手摸變深。
- 已知限制：匾額照規定不放字，近看是一塊空白的舊匾；紙籤是 1.2 mm 厚的薄片，Unity 用單面材質，兩面都有實際的面。

---

# 第二批：茶屋 QN03a–QN03d、陶器店 QN04a–QN04c

## 第五輪（r5，12-17）：兩間店的櫃檯、陶器店補擺設 QN04d–QN04i

使用者看了陶器店，要補擺設，也指出兩間店都沒有櫃檯。先請另一個工具找參考圖：老陶器店、店鋪櫃檯、古裝劇店鋪的劇照，共 23 張，放在 `workspaces/tooling/refs/pottery/`，不進 repo。每個 ID 先出三張三視圖選稿，選稿理由寫在 `art/references/QN04d … QN04i/prompt.txt`，再建模。

| ID | 件 | 說明 |
|---|---|---|
| `QN04d_Counter` | 掌櫃木櫃檯 1.80 × 0.60 × 0.95 | 兩塊厚板檯面、四根方柱。正面和兩端是直板，夾在上下橫檔之間；掌櫃那側開放，一層底板、一層中板，右上一個抽屜。檯面前緣磨亮，有水漬；踢腳沾黏土灰。有碰撞。2048。 |
| `QN04e_Abacus` | 算盤 | 十三檔，上二下五珠，幾檔撥了珠；珠子是光滑的手磨深色木。茶屋櫃檯也用。 |
| `QN04e_Ledger` | 帳本、毛筆、硯台 | 線裝帳本合著，封面一角翹起，左邊四道縫線；黑硯上擱一支竹桿毛筆。 |
| `QN04e_CashBox` | 錢箱 | 板拼木箱，蓋上一道投錢縫，看得到裡面暗；兩條鐵鉸鏈，一個鐵扣搭。 |
| `QN04e_Steelyard` | 桿秤 | 60 cm 秤桿，掛在牆上的鐵鉤；吊一只淺竹編秤盤，秤砣用繩圈掛著。 |
| `QN04f_StrawJar_A` | 草繩網兜的甕 | 褐釉甕，套草繩菱形網（五圈、每圈八個結）；頸上一圈繩，口上一道提繩，網下塞稻草。有碰撞。 |
| `QN04f_StrawJar_B` | 兩只綁在一起的小罐 | 腹和肩各繞一道草繩，中間塞一把直立的稻草。 |
| `QN04f_BowlBundle` | 草繩十字捆的一疊碗 | 八只米白釉碗，兩道草繩十字捆，碗沿之間塞稻草。 |
| `QN04g_StrawPile` | 墊貨的稻草堆 | 稻草面的矮丘，上面三百根稻稈。 |
| `QN04g_StrawBundle` | 一捆稻草 | 90 cm，兩道草繩勒出腰，外面有散稈，頂上一叢切口。 |
| `QN04h_BrokenJar` | 破甕 | 側躺，肩上破一個洞、兩層壁真的挖穿，破口是陶胎色。有碰撞。 |
| `QN04h_ShardPile` | 碎陶片堆 | 碎屑矮丘上落三十多片弧形碎片，最上面一只缺了大半邊的碗。 |
| `QN04i_PoleBaskets` | 扁擔和兩只竹筐 | 筐放在地上，墊稻草放碗，三條繩的結倒在碗上；扁擔靠在後牆。 |

材質都是 CC0 掃描：
- 木 Wood060／062；
- 繩 Rope001，調成草繩的淡金色；
- 稻草 ThatchedRoof001A，細稈用盒狀投影，沒有 UV 也看得到纖維；
- 竹編 Wicker005／013；
- 硯 Rock020；
- 紙 Paper001；
- 鐵 Metal052C；
- 陶器沿用 QN04c 的拉坯和釉。

**陶器店怎麼排**
- 櫃檯在門右邊，正面朝門口進來的走道。客人那一側到門口走道 0.94 m，掌櫃那一側到右牆層架 1.07 m。
- 檯面上放算盤、帳本、錢箱，還有一捆給客人的碗；桿秤掛在櫃檯旁的右牆。
- 破甕和碎陶片堆在櫃檯後的前右角。
- 左半邊是打包的地方：稻草堆、草繩網兜的甕、兩只綁在一起的小罐、一捆碗。稻草捆靠在樓梯邊，扁擔竹筐靠在門左邊的前牆（避開窗）。
- 原本在櫃檯位置的褐釉甕 Jar_B 移到左邊。

**茶屋的櫃檯**
- 青磚櫃檯原本側著擺在房間深處，看起來像工作台。現在轉成正面朝門，放在灶和茶葉架前面。
- 掌櫃在櫃檯和灶之間，從櫃檯左端進去（0.93 m）。客人那一側到桌 C 的長凳有 0.96 m。
- 檯面加上算盤和帳本、筆硯。功夫茶具、碗疊往右挪，錫壺放在右端。
- 水缸太大，緊貼後牆也會伸進櫃檯後的通道，所以通道量到水缸前為止，深 1.09 m。

**檢查**
- 13 件全部通過驗收和網格檢查。
- 陶器店 200 件，七條走道都 ≥ 0.9 m（櫃檯前 0.94、櫃檯後 1.07）；茶屋 112 件，八條走道都 ≥ 0.9 m。
- Unity 6000.3.28f1 匯入檢查 883 項全部 PASS，新件 94 項，`apps/game` 沒有變動。
- 照片：
  - `QN04a/QN04a_PotteryShop_r4_compare.jpg`（門口新舊對照）；
  - `QN04a/QN04a_PotteryShop_r4_corners.jpg`（櫃檯和打包角）；
  - `QN03a/QN03a_TeaHouse_counter_compare.jpg`（茶屋櫃檯新舊對照）；
  - 另有 `QN04a_PotteryShop_counter.png`、`_packing.png`、`QN03a_TeaHouse_counter.png`。

**重做三件（12-18）**
- **稻草堆（約 85 分）：**
  - 矮丘改成放射狀網格，邊緣是自然不規則的圓，不再一階一階。
  - 稻稈改成「從上面一根根落下」：每根硬硬地架在草堆或先落下的稈上，往上跨過、不穿過。高度用每 3 mm 取樣、對前面稈的線段算，交叉處不會漏。這樣不必丟掉稈，六百根可以鋪滿到邊。
- **稻草捆（約 80 分）：**
  - 表面每隔一欄做一條稈的稜，材質沿長度拉出約 5 mm 寬的稈紋，稈與稈之間是暗縫，每根是金或灰各自的色。
  - 頂上是平的切口，用自己的材質畫出一圈圈中空的稈頭，只留二十幾根長稈往外散。
- **碎陶片堆（約 82 分）：**
  - 底下改成放射狀、邊緣參差、只有 1.3 cm 高的紅褐陶土碎屑層，有 2–6 mm 的顆粒和少數淺色釉屑，顏色接近地面。
  - 四十片碎片傾斜較小、躺得比較平，高度上限壓低，所以往外攤開、不再疊成塔；邊上再散十六片小碎片。
- **稻稈顏色**調成較暖的舊金色，用到稻稈的六件一起重新匯出。

**重做後的檢查**
- 稻草堆、稻草捆、碎陶片堆，加上稻稈換色的四件（兩個草繩罐、碗捆、擔子竹筐），全部通過驗收和網格檢查。
- 陶器店 200 件，七條走道都 ≥ 0.9 m。
- Unity 6000.3.28f1 匯入檢查 883 項全部 PASS，新件 94 項，`apps/game` 沒有變動。
- 前後對照：`QN04a/QN04a_r5_redo_pieces.jpg`（三件單件）、`QN04a/QN04a_PotteryShop_r5_redo_compare.jpg`（打包角和櫃檯角）。

**稻草堆移到牆角（12-18）**
- 原本稻草堆攤在地板中間，跟網罐疊成一團，像隨手丟在走道上。
- 現在移到樓梯旁、稻草捆腳下，夾在稻草捆和大缸之間（−1.98, 0.62），打包用的稻草集中在一起，地板中間空出來，網罐也看得清楚。
- 「打包角」照片改成對著新位置拍：`QN04a/QN04a_PotteryShop_packing.png`；前後對照 `QN04a/QN04a_PotteryShop_strawpile_moved.jpg`。
- 七條走道都 ≥ 0.9 m，Unity 883 項全部 PASS。

**匯出流程新增 `uv_strip`**
- 細管子（稻稈）的每一面原本被拆成一個獨立的 UV 小島。六百根稈有兩萬多個小島，貼圖間距就把空間吃光，中位數只有 1 個像素，烘出來一部分稈是黑的。
- 現在標了 `uv_strip` 的管子側面，保留管子本身沿長度展開的 UV，一根稈是一條長島，比例對齊其他面的密度；其他面照舊用 smart project。
- 改完後稻草堆稈面的中位數變成 12.9 個像素，黑色稈消失。沒有標記的件匯出方式完全不變。

**還不夠好**
- **竹筐裡的碗**顯得太小。
- **秤盤**看起來像一個碟子。
- **碎陶片堆**有幾片小碎片厚得像小石頭；最上面那只破碗墊得有點高。
- **稻草捆**的稈紋是材質畫的，近看是平的，不是一根根的稈；頂上切口在房間裡幾乎看不到。
- **稻草堆**的底丘在稈的縫隙裡看得到，顏色偏素。

**中間踩到的坑**
- **黏土灰原本照每個零件自己的高度算**，每塊板的下半截都變白。改成每個頂點寫入它在整件裡的高度（`zw` 屬性）再算。
- **板拼的物件邊緣碰到柱子會被判重疊**：木頭表面的起伏讓 3–8 mm 的距離變成不到 1 mm。改成板子離柱子 2 mm，伸進上下橫檔 3 mm 來接上。
- **檢查不把地板算支撐**，所以單獨躺在地上的零件算懸空。碎陶片堆加一層碎屑矮丘當底，每片都用往下打射線的方式落在矮丘或下面的碎片上。
- **細稻稈都要兩頭插進支撐、中間拱起**，不能貼著表面；新的稈和已經放好的稈幾乎平行又很近時，就換一根重新產生。
- **繩子貼著釉面時**，內側的面離釉面只有 0.4 mm，所以繩子改成半埋在罐身裡。

## 第四輪（r4，12-16～12-17）：茶屋補擺設 QN03e–QN03n

茶屋看起來太單調。這輪先找參考，再補擺設：
- 參考來源：老茶館照片和古裝劇茶館劇照，放在 repo 外的 `workspaces/tooling/refs/teahouse/`，不進 repo。
- 茶屋原本只有桌凳和一座灶。參考裡最常見、我們卻沒有的是：
  - 櫃檯和背後一整面茶葉罐架；
  - 灶上好幾把燻黑的大壺，旁邊的水缸；
  - 牆上掛的蓑衣、斗笠、茶簍、價目牌；
  - 樑下的燈籠和捲起的竹簾。
- 十個 ID 都先出三視圖給使用者看過，自評 90–92 分，才開始建模。選稿和「不照做」寫在 `art/references/QN03e`…`QN03n/prompt.txt`。
- 建模程式是 `art/source/qingxi-interiors-c/build_qn03e.py`：一支程式裡有 22 件，每件用 `ITEM_SPEC` 指定自己的 ID、圖集大小、碰撞和參考圖。匯出沿用 `build_qn_items_export.py`，現在可以一個模組帶多個 ID。
- 每件都和三視圖並排比對過至少兩輪，大件三輪。

| 件 | 尺寸（m） | 三角面 LOD0／1／2 | 圖集 | 說明 |
|---|---|---|---|---|
| `QN03l_Counter` | 1.85 × 0.65 × 0.95 | 45,888／22,944／6,882 | 2048 | 青磚一塊塊砌（沿用灶的砌法，每塊磚取掃描裡的一塊磚面）。石灰是真的一層，約 1.2 cm 厚，會跨過磚縫：上半段還在，往下剝落成不規則的邊，看得到厚度。三塊厚木檯面，前緣磨亮，有茶漬。站人那一側有木板襯裡、兩層格，右上一個抽屜（照背視圖）。有碰撞。 |
| `QN03e_TeaShelf` | 2.49 × 0.45 × 2.02 | 26,776／13,388／4,016 | 2048 | 三格五層，長層板中段下垂；側檔出頭榫；直拼背板相鄰重疊、前後錯開，背面不透光。頂部被灶煙燻黑。左前柱上一根木釘和一根彎鐵釘。有碰撞。原點在框的中心；木釘往 −X 多伸出 7 cm，model_info 有寫。 |
| `QN03k_Vat` | 0.74 × 0.73 × 0.82 | 30,100／15,050／4,514 | 1024 | 黑褐釉大缸：圓肚，捲口的釉被磨掉。白色水垢是一道時有時無、高低不平的線，線下是一塊塊水漬，腳邊潮黑。七塊木板拼的圓蓋、兩根橫檔、U 形提把，蓋上擱一把葫蘆瓢。有碰撞。 |
| `QN03k_Bucket` | 0.32 × 0.31 × 0.51 | 1,938／968／262 | 1024 | 十八片桶板、兩道鐵箍、兩片桶板高出當耳，麻繩提把。 |
| `QN03m_Kettle_Copper` | 0.30 × 0.21 × 0.41 | 22,372／11,186／3,354 | 1024 | 錘紋銅壺：身上三處撞凹，直的錐形壺嘴從腰部斜上，鐵提樑；下半截燻黑往上漸淡，蓋子不燻。 |
| `QN03m_Kettle_Iron` | 0.35 × 0.30 × 0.28 | 18,560／9,280／2,784 | 1024 | 矮胖鑄鐵壺：短嘴，兩個耳環掛鐵環提樑。材質是 Metal052C 鐵掃描（中尺度起伏）＋4 mm、2 mm 兩層砂鑄顆粒，凸點帶鏽褐反光、凹處黑；底部被火燻黑，壺嘴根部有水垢，提樑握手處磨出鐵色。 |
| `QN03m_Kettle_Tin` | 0.37 × 0.26 × 0.37 | 21,192／10,596／3,178 | 1024 | 圓肚錫壺：鵝頸嘴、兩處凹痕、木蓋鈕，竹提樑纏九道藤。材質是 Metal062C 舊銀色金屬掃描（凹坑、腐蝕斑）＋灰色氧化斑；下半截燻黑，燻黑邊緣一圈火烤的金褐色，壺嘴口有白色水垢，提耳旁被手摸亮。 |
| `QN03h_PriceBoard` | 1.40 × 0.05 × 0.60 | 9,900／4,950／1,430 | 1024 | 深色木橫板、兩片鐵掛耳，九個鐵鉤掛九塊空白淺色木牌。牌頭一段磚紅舊漆，底下是紮好的布流蘇加幾股散線。牌面不寫字。 |
| `QN03i_HangLamp` | 0.34 × 0.34 × 1.36 | 7,048／3,524／1,051 | 1024 | 木角柱、上下兩圈竹條，麻繩綁。四面琥珀色舊油紙，有皺、破角、補丁；頂蓋燻黑。麻繩接鐵 S 鉤；底下兩根交叉竹條托著錫油盞。白天不點燈，不做發光。 |
| `QN03j_BlindRoll` | 1.91 × 0.17 × 0.47 | 12,636／6,318／1,888 | 1024 | 竹篾橫條間隔 2.6 mm，看得出是一條條的；麻線方繩編、轉 45°。捲用一條螺旋帶子做，兩端看得到一圈圈。上緣褪色藍布包邊，兩條麻繩從鐵鉤繞過捲底，幾根斷篾翹出捲的兩端。竹子曬成灰褐。 |
| `QN03f_Jar_A`、`_Jar_B` | 0.21 × 0.21 × 0.32／0.31 | 24,000／23,360 | 1024 | 深紅褐釉茶葉罐，肩部淡色垂流、細開片，底足露胎，平蓋帶鈕；B 較矮胖、垂流較長。 |
| `QN03f_Jar_Cloth` | 0.26 × 0.26 × 0.22 | 18,506 | 1024 | 灰綠釉矮罐，口上蒙粗布，麻線綁兩圈，布邊一褶一褶垂到肩，線頭垂下。 |
| `QN03f_Tin_A`、`_Tin_B` | 0.12／0.10 寬，0.20／0.22 高 | 7,040／7,168 | 1024 | 直筒錫茶葉罐，套蓋，有撞凹。錫面同錫壺，用 Metal062C 掃描。 |
| `QN03f_Tube` | 0.09 × 0.09 × 0.34 | 1,848 | 1024 | 一節粗竹當茶筒，底下留竹節，車木木塞，腰纏三圈藤。 |
| `QN03f_Basket` | 0.16 × 0.16 × 0.16 | 2,292 | 1024 | 有蓋竹編小茶簍（Wicker005 編紋），兩道竹圈，藤圈提手。 |
| `QN03f_BowlStack` | 0.11 × 0.11 × 0.13 | 60,160 | 1024 | 八只米白／青釉粗碗疊起來，最上面一只缺口。碗壁是直錐，才能一只疊進一只。 |
| `QN03f_SaucerStack` | 0.13 × 0.13 × 0.06 | 36,960 | 1024 | 七只淺碟，米白、青釉相間。 |
| `QN03n_Gongfu` | 0.60 × 0.35 × 0.15 | 74,090／37,044／11,112 | 1024 | 舊木茶盤，盤面微凹，五道排水淺槽，四圈茶漬，沒有銅格。上面有紫砂小壺、米白開片蓋碗連碟、紫砂公道杯（捏出流口）、六個小杯（第四個缺口），還有一支竹茶則。 |
| `QN03g_PegRail` | 1.68 × 0.28 × 0.97 | 11,776／5,888／1,763 | 2048 | 1.6 m 木條、兩根大鐵釘、五根斜上的木釘，由左到右掛：<br>• 棕櫚蓑衣（12-17 重做）：繩環套在木釘上，環下有綁帶，正面開襟。身體是一個往下張開的暗色鐘形殼，外面分四層（肩膀那層三排、其餘兩排），共 153 束棕毛：每束根部長在殼上、往外翹、分五股，尾端參差；<br>• 竹編斗笠；<br>• 深竹茶簍（麻繩背帶）；<br>• 一捆麻繩，七圈各在自己的平面；<br>• 綁口的舊布袋。 |
| `QN03g_Sieve` | 0.82 × 0.12 × 0.82 | 6,788 | 1024 | 0.8 m 淺竹匾（Wicker013），兩道竹圈，藤條綁十處，背後一個十字撐，掛在一根鐵釘上。 |

**要注意**
- 掛牆的件（`PegRail`、`BlindRoll`、`PriceBoard`、`Sieve`）原點在最低點：`validate_qn.py` 要求 LOD0 從 z = 0 開始。在房間裡往上放：木條在 1.70 m，價目牌底在 2.09 m，竹簾捲底在 1.96 m。model_info 的 `origin_note` 有寫。
- 碗疊 60k、功夫茶具 74k 三角面，和陶器店的盤疊（40–47k）同一級。小東西都有 LOD1／LOD2。

**茶屋的新擺法**（`build_qn03a_layout.py` r4）
- **右牆是賣茶的一側：**
  - 櫃檯 `(2.00, 0.95)` 轉 270°，站人那面朝牆。後端停在灶的左邊，兩個添柴口都不擋。
  - 茶葉架靠右牆 `(3.92, 0.70)`，和櫃檯之間留一條 1.35 m 的通道，一直通到灶前。
  - 價目牌掛在茶葉架上方的牆上。
- **茶葉架：** 五層照格子擺罐、錫罐、碗疊、碟疊、茶簍，有空格。竹茶筒太高放不進一格（扣掉層板下垂空間不夠），和兩個罐子一起放在架頂。
- **灶上：** 原本小灶口上有一把銅壺；新的銅壺放在兩個灶口之間的磚面上，鑄鐵壺放在右端。大灶口沒有爐架，留給鍋。
- **櫃檯面：** 功夫茶具、碗疊和碟疊在面向客人那半邊，錫壺在站人那半邊。
- **後牆、櫃檯後端左邊：** 水缸 `(1.30, 2.25)` 和水桶。
- **左牆：** 木釘排（掛蓑衣、斗笠、茶簍、麻繩、布袋），後角掛大竹匾。
- **樑下：** 桌 A、桌 C 上方各吊一盞紙燈籠（排在最後才放，免得桌上的茶具落在燈上）。
- **門口：** 正面板門的門楣下捲著竹簾。
- **桌 C 這組：** 往前搬到 `(2.30, −1.78)`，轉 −6°，讓出櫃檯前的路，凳 D 也不碰前牆；桌上的茶具跟著移。
- **走道：** 八條都 ≥ 0.9 m。最窄的是從板門口進來那條，0.90 m；櫃檯前 1.04 m，進櫃檯後 0.96 m，櫃檯後到灶前 1.35 m。

**檢查**
- 22 件的 `validate_qn.py` 加 mesh QA（qa_check game）全部通過。中間修過的：
  - 拉坯件軸上的重疊點；
  - 背板、灰泥和磚、價目牌掛耳和釘、竹簾編繩和篾、蓑衣披片的共面；
  - 櫃檯磚的法線；
  - 懸空的襯板、竹匾的釘子、碟疊的間距；
  - 竹匾材質名稱和烘焙材質撞名。
- Unity 6000.3.28f1 匯入檢查：`unity/QNVerify.cs` 加上新件的圖集大小（櫃檯、茶葉架、木釘排 2048，其餘 1024）。結果：
  - 全部 789 項 PASS、0 FAIL，其中新件 157 項；
  - `apps/game` 沒有變動。

**照片**（`art/previews/qingxi-interiors-c/QN03a/`）
- `QN03a_TeaHouse_door_view.png`：門口眼高 1.6 m。
- `QN03a_TeaHouse_closeup.png`：改成櫃檯、茶葉架和灶。
- `QN03a_TeaHouse_leftwall.png`：左牆掛的東西。
- `QN03a_TeaHouse_watercorner.png`：水缸角落。
- `QN03a_TeaHouse_top_view.png`：俯視和走道。
- `QN03a_TeaHouse_r4_compare.jpg`：門口和俯視，改之前、改之後並排。
- `QN03a_TeaHouse_r4_corners.jpg`：三個新角落加門口地面。
- 每件和三視圖的並排在 `art/previews/qingxi-interiors-c/QN03e`…`QN03n/`。

**12-17 錫與鑄鐵重做**

錫壺、鑄鐵壺的材質原本不夠細，改了六輪，每輪同角度和三視圖並排（`QN03m/QN03m_Kettles_material_rounds.jpg`）：
- **錫（錫壺、錫罐、燈籠油盞）：** 底層換成 Metal062C 舊銀色金屬掃描（凹坑、腐蝕斑）。往上疊三層：
  - 1.5–4 cm 的灰色氧化斑；
  - 細擦痕；
  - 從上到下：亮錫、火烤的金褐色帶、黑色燻底。燻黑的上緣是一條條往上竄的火舌，壺嘴伸出壺身外所以不燻。

  髒污都照原因放：壺嘴口有水垢，提耳旁被手摸亮，蓋縫有一圈蒸汽留下的水垢。
- **鑄鐵壺：** 底層是 Metal052C 鐵掃描，只取中尺度起伏，主紋路是 4 mm 和 2 mm 兩層砂鑄顆粒：凸點帶鏽褐反光，凹處黑。另外有三處照原因放的痕跡：
  - 底部被火燻黑；
  - 壺嘴根部有水垢；
  - 提樑握手處磨出鐵色。
- 中間踩到一個坑：掃描的高度圖起伏很小（標準差 0.04），要拉到 0–1 才有凹凸；鋪得太密時，顆粒比烘焙貼圖的一個像素還小，會整片變平。
- 重新匯出 5 件（Kettle_Iron、Kettle_Tin、Tin_A、Tin_B、HangLamp）：
  - 驗收和網格檢查都通過，烘前烘後一致；
  - Unity 789 項全部 PASS，這 5 件 35 項；
  - `apps/game` 沒有變動。
- 茶屋照片已重拍，新舊對照：`QN03a/QN03a_TeaHouse_metal_compare.jpg`。

**12-17 布與蓑衣換成掃描**
- 蒙布、布袋、竹簾包邊換成 Fabric063 粗麻布，照實際尺寸鋪，顏色調成淺褐。
- 蓑衣：
  - 材質換成 ThatchedRoof001A，顏色調成紅褐；
  - 每層披片後面加一片錯開半條纖維的背片，鋪中間七成，固定在前片後 3 mm；
  - 纖維放寬；上段不擺動，鄰近的纖維才不會碰在一起；
  - 領子往前挪 3.5 mm，兩端也往外鼓，蓋住第二層。
- 網格檢查中間抓到的重疊（背片和前片交叉、相鄰纖維擺到一起、領子邊緣貼到第二層），都改到 0 對。
- 重新匯出 Jar_Cloth、PegRail、BlindRoll：
  - 驗收全過；
  - Unity 789 項全部 PASS，這三件 21 項；
  - `apps/game` 沒有變動。
- 左牆新舊對照：`QN03a/QN03a_TeaHouse_cloth_coir_compare.jpg`；蓑衣重做前後：`QN03a/QN03a_TeaHouse_cape_compare.jpg`，肩膀修改前後：`QN03a/QN03a_TeaHouse_cape_shoulders.jpg`。

**還不夠好**
- **錫和鑄鐵已換成真的掃描（12-17）：** 錫罐、錫壺、油盞用 ambientCG Metal062C，鑄鐵壺用 Metal052C。錫罐側面看得到掃描本身的直向流痕，三視圖沒有這個。
- **布和棕櫚纖維也已換成掃描（12-17）：** 布袋、蒙布、竹簾包邊用 Fabric063（粗平織麻布，一格 40 cm，照實際大小）；蓑衣用 ThatchedRoof001A 的纖維。原本預定的 Fabric019 放大來看是針織布，不像麻布，沒有用。
- **蓑衣重做（12-17）：** 原本是一層層切條的平片，看起來就是一片草。現在改成「鐘形殼＋一叢叢毛束」：
  - 殼是暗色的，從縫隙看到的是編織的身體，不是牆；
  - 毛束根部都長在殼上，所以沒有懸空；
  - 同一排相鄰的毛束翹度輪流用 10°、16°、21°，不會互相平行；
  - 下一排一定從上一排後面開始；
  - 偶爾幾束翹到 29°，打散輪廓。

  過程中網格檢查抓到的重疊都修到 0 對：
  - 外翹束相鄰；
  - 肩膀轉角處網格太粗；
  - 同一束的分股交叉；
  - 長段落抄近路切進後排；
  - 邊緣硬切後折疊。

  肩膀再修一輪：毛束改成實際寬度固定（不跟著殼往下變寬），最上層改成三排、每排從上一排後面長出來，原本像攤開棕葉的寬片變成一條條下垂的細棕毛；顏色調亮。共 153 束，網格檢查 0 重疊。我評約 88 分；右側下擺還是稍微蓋到斗笠邊。
  - **貼圖份額：** 蓑衣的毛束面積很大，整件木釘排共用一張 2048 貼圖，原本被蓑衣分走大半，斗笠、布袋解析度掉下來。匯出流程（`build_qn_items_export.py`）新增 `uv_small` 面屬性：標記的面攤平後先縮小再排版，只拿到該有份額的一部分（線性 0.5，約四分之一面積），屬性排版後刪掉。蓑衣是重複的細纖維，解析度低一點看不出來。
  - 中間踩到一個坑：在物件模式改 UV 之後回編輯模式，那些面在 UV 裡是未選取，排版只排了其他零件，蓑衣疊在原處、烘焙出白條紋。改成排版時開 UV 與網格同步選取。
  - 預覽渲染裡斗笠的細編紋在遠處會出現波紋：Blender 渲染不做 mipmap，貼圖本身是乾淨的，Unity 有 mipmap。
- **灶上方的牆還沒有燻黑：** 這要改茶屋的牆件或另做一片煙燻貼片，這輪沒做。
- **紙燈籠：** 破洞是方格切出來的，近看偏規則。

## 第三輪（r3，12-16 內部複審）

每次只改一項，改完用同一個鏡頭跟上一版比。

- **換過的新木（QN03b_Table_C 的低橫棖、QN03b_Bench_D 的左前腳）**：上一版混到接近米白、看不出木紋，像沒上材質。改成換上幾年的木頭：比其他料亮、偏暖，木紋和毛孔都留著（`teahouse_wood(fresh=…)`）。那根橫棖本來就是水平的，從門口看是透視讓它像斜的。[桌 C 前後](../../previews/qingxi-interiors-c/QN03b/QN03b_Table_C_r3_compare.jpg) · [凳 D 前後](../../previews/qingxi-interiors-c/QN03b/QN03b_Bench_D_r3_compare.jpg)
- **地上的小白點**：原本每塊 2 × 2 m 泥地平均撒 28 顆一樣大的碎石，看起來像撒芝麻。泥地模組（`QN01_Floor_PackedEarth`）只留一兩小撮大小不一的碎粒和一顆小石，貼著泥地的實際起伏放。真正的砂土改由每間店自己的 `QN03a_FloorGrit`／`QN04a_FloorGrit`（`qn_grit.py`）照那間房的牆、門、家具和走道擺：
  - 牆腳一條往外變薄、沿牆時多時少的砂土帶，牆角最多；
  - 門口內側一片鞋子帶進來的砂土，兩邊多、正中被踩開；
  - 桌腳、凳腳邊各一小撮，凳子底下一點碎屑；層架、缸底沿邊積灰；茶屋爐口前有草木灰和炭渣；
  - 走道上幾乎沒有，和其他地方之間逐漸變少，不畫出直線；
  - 顆粒多半 3–7 mm，約三分之一 6–16 mm 小石、少數 16–32 mm 卵石，每粒半埋在泥地裡；另有一層最厚約 4.5 mm 的細土膜（Ground103，比踩實的泥地淡一點、灰一點），邊緣沉進泥地，所以牆腳和門口從門口看得出積灰。
  - 放在房間原點（0, 0, 0，不轉）。顆粒半埋，所以最低點在 z = 0 以下幾公分；model_info 的 `floor_dressing` 寫明範圍，`validate_qn.py` 和 Unity 檢查改成和這個範圍比。[茶屋門口地面](../../previews/qingxi-interiors-c/QN03a/QN03a_TeaHouse_floor_closeup.png) · [陶器店門口地面](../../previews/qingxi-interiors-c/QN04a/QN04a_PotteryShop_floor_closeup.png)
- **茶屋太空、三張桌子太像**：桌 B 搬到後牆窗下、只在前面放一張凳（靠窗的座位），桌 A 轉 −10°、桌 C 轉 −14°，凳子跟著桌子轉；第四張凳靠左牆、在門邊當等人的凳。七條走道都 ≥ 0.9 m。
- **陶器店釉紋重複、架上太整齊**：架上重複最多的六件各加一個「另一窯」版本（`QN04c_Pot_A2`、`_B2`、`_C2`、`Stack_B2`、`Stack_C2`、`Jar_B2`）：同一個器形（同一張三視圖），釉的種子、深淺和淋釉從哪裡開始、流多長都不同；擺的時候兩個版本不會並排。架上偶爾空一格（賣掉了，0.10–0.24 m），幾只小罐被拉到層板前緣，幾疊盤子上放一只小罐。
- **還沒做**：茶屋上半面牆的茶簍、竹掛架和爐灶上方煙燻的牆、圓桌，陶器店地上包草繩或破掉的罐子，都是新的東西，要先出三視圖再建模，這輪沒有做。

## 12/15 工作包複核

- 沿用 #166 的牆、門窗、樑架和舊木做法。牆段交錯轉向，壓實泥地獨立展開表面、側裙和碎石。藥鋪的石板與深赭色櫃檯維持原樣。
- 茶屋前方保留拆板開口。桌邊與凳面沿木紋磨亮，腳底留暗色積塵。爐邊草繩沿柴捆外輪廓收緊。
- 陶器店四架分層擺貨，後窗留空，樓梯通到樓板開口。相同器皿共用網格，每件分別記錄位置、角度和支撐物。
- [茶屋門口前後對照](../../previews/qingxi-interiors-c/QN03a/QN03a_TeaHouse_compare.jpg) · [爐灶](../../previews/qingxi-interiors-c/QN03a/QN03a_TeaHouse_closeup.png) · [茶屋走道](../../previews/qingxi-interiors-c/QN03a/QN03a_TeaHouse_top_view.png)
- [陶器店門口前後對照](../../previews/qingxi-interiors-c/QN04a/QN04a_PotteryShop_compare.jpg) · [貨架](../../previews/qingxi-interiors-c/QN04a/QN04a_PotteryShop_closeup.png) · [陶器店走道](../../previews/qingxi-interiors-c/QN04a/QN04a_PotteryShop_top_view.png)


12/07 C 包第二批：用 QN01 拼出的茶屋（H06）和陶器店一樓（H07），加上裡面的桌凳、茶具、爐灶、層架和陶器貨。做法同上（三視圖先行、至少三輪對照、一件一張圖集、LOD、碰撞、驗收、Unity 檢查）。本批做法：

- 小東西用「落下」擺：茶具、陶器在擺放腳本裡從上方往下落，用射線找到桌面、茶盤、灶面或層板（層板中段被壓彎也一樣），先留 0.4 mm，再依實際網格校正接觸高度，避免穿進竹編縫或彎曲的桌面；`*_Layout.json` 的每件記下 `rests_on`（落在哪一件上）。
- 新的殼構件（茶屋正面板門、陶器店樓梯和樓板）一樣先出三視圖再建模，寫在 `art/references/QN03a/`、`QN04a/` 的 `prompt.txt`。
- 材質以真實掃描為底（`art/source/qingxi-interiors-c/qn_scan.py`）：木頭件用 Wood060；爐灶的磚、灰泥補塊、柴的樹皮和年輪切口、草繩和麻繩、大銅水壺、竹篾和竹提樑各用一組掃描，再疊上茶漬、煙燻、潮痕等。磚是一塊塊建的，所以每塊磚只取掃描裡的一塊磚面（從掃描的高度圖找出灰縫），不會疊出兩層灰縫；柴的切口把年輪中心對到劈開那一面的中線。陶釉用 GlazedTerracotta001 的明暗、凹凸和粗糙度，疊加釉流、開片與胎土。鐵件、炭火採用程序材質。

## QN03a 茶屋（H06）

外 9 × 6 m、室內 8.3 × 5.3 m。牆中線前後 y = ±2.825、左右 x = ±4.325；正面「牆角、實牆、窗、可拆板門 3 m、窗、實牆、牆角」，背面「三段實牆、窗（正中）、三段實牆」，兩側各四段實牆；壓實泥地十五塊；QN01_Roof_9x6。窗：正面 A 款、背面 B 款。

| 件 | 說明 |
|---|---|
| `QN03a_PlankBay` | 正面可拆板門，取代 3 m 牆：兩支方柱、帶槽門檻（兩道唇、中間 5 cm 槽，中段被踩凹）、帶槽門楣，門楣以上木板壁和頂梁到 3.2 m；左端三塊插板還在槽裡，五塊拆下的板斜靠在它們的室內側（不靠窗牆，免得擋窗）。原點跟 QN01 牆段一樣在開間底部中心、牆中線上 |

擺設（r3）：爐灶在後右角、柴捆朝房間；桌 A（轉 −10°）和桌 C（轉 −14°）各配兩張長凳，桌 B 靠後牆窗下、前面一張凳，第四張凳靠左牆當等人的凳；圓竹盤和側把壺、三只茶碗在桌 A，方木盤和黑釉小壺、兩只茶碗在桌 B，兩只茶碗（含缺口碗）和提樑壺在桌 C，大銅水壺坐在小灶口的三根承壺鐵條上。光源空物件：`Light_Window_FrontL`／`FrontR`／`Back`、`Light_Door_Front`、`Light_Lamp_TableA`、`Light_Lamp_TableC`、`Light_Fire_Stove`（灶膛的火光）。

走道檢查：

| 走道 | 寬 | 擋到的家具 | 結果 |
|---|---|---|---|
| 板門口直走到窗下的桌 | 0.9 m | 無 | 通過 |
| 前面走道到桌 A（從轉過的桌子底下過） | 0.92 m | 無 | 通過 |
| 窗下的桌與桌 C 之間 | 1.09 m | 無 | 通過 |
| 前面走道到桌 C | 1.254 m | 無 | 通過 |
| 桌 C 繞到爐灶前 | 1.323 m | 無 | 通過 |
| 桌 A 左端到後面 | 0.969 m | 無 | 通過 |
| 左前方、等人的凳前面 | 2.313 m | 無 | 通過 |

照片在 `art/previews/qingxi-interiors-c/QN03a/`：從板門口眼高 1.6 m、俯視（屋頂隱藏、1.75 m 人形、綠色是走道）、爐灶角特寫、門口地面特寫（r3）。

## QN03b 茶桌和板凳（桌 3、凳 4）

| 件 | 說明 |
|---|---|
| `QN03b_Table_A` | 樣品。方桌 0.9 × 0.9 m、高 0.78 m：四塊前後向桌面板（1.5 mm 縫）、牙板加八片角牙、腳間低橫棖前後 0.105／左右 0.128 m 錯開；桌面五圈茶漬、三道刀痕 |
| `QN03b_Table_B` | 三塊寬厚桌面板（6.8 cm、四邊磨圓）、腿外張 2.2 cm、窄牙板沒有角牙、橫棖在腿中段 |
| `QN03b_Table_C` | 五塊窄板、中間一塊裂縫上兩個蝴蝶榫（比桌面高 1.5 mm）、左邊低橫棖是後來換的較新木料（r3：偏暖、較亮，木紋留著）、顏色最舊 |
| `QN03b_Bench_A` | 樣品。長 1.2 m 八字腳（X、Y 都外張）、長橫棖＋端橫棖；右前腳短 12 mm、腳下墊一片碎青瓦 |
| `QN03b_Bench_B` | 窄厚座板、直腳、上下兩層橫棖 |
| `QN03b_Bench_C` | 座面中段坐凹 12 mm、兩端出頭長、腳是削圓的（十面） |
| `QN03b_Bench_D` | 修過的：左前腳換成較新的木料（r3：偏暖、較亮，木紋留著），一道鐵箍和兩根釘；座板一端裂了用麻繩綁三圈（掃描的扭股繩） |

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
| `QN03d_Stove` | 1.4 × 0.7 × 0.8 m：一塊塊青灰磚（凸出灰縫 6 mm，順砌、錯半磚，遇到拱口就切磚），灶面三塊厚木板、一大一小兩個灶口有鐵口圈，小灶口加三根承壺鐵條；正面兩個拱形添柴口，拱圈是楔形立磚，灶膛裡灰燼和炭火；每塊磚取掃描磚的一塊磚面、灰泥補塊用掃描的舊灰泥，添柴口上方的煙燻往上散開、灶面前緣燻黑、牆腳潮痕。左邊一捆劈柴（整根和半根，樹皮和年輪切口都是掃描），草繩綁兩道 |

- 炭火是獨立的發光材質 `M_QN03d_Stove_Embers`（物件 `QN03d_Stove_Embers_LOD0/1/2`），自己一張 512 圖集，Albedo 兼 Emission map；model_info 的 `emissive` 寫了 Unity 怎麼設。要熄火就換掉這個材質。
- 原點在磚灶底部中心，柴捆在 −X 那邊（`origin_x_centre_m`）。碰撞盒包含柴捆。

## QN04a 陶器店一樓（H07）

外 8 × 6 m，殼跟藥鋪一樣（正面門 A 款和兩扇窗、背窗用兩段半段牆置中），地面改壓實泥地；屋架換成樓板。

| 件 | 說明 |
|---|---|
| `QN04a_UpperFloor` | 一樓頂上的木樓板：擱柵 12 × 18 cm 沿 Y 每 0.6 m 一根、兩端擱在牆頂（伸到牆中線），上面沿 X 鋪 3 cm 木地板；後左角 1.0 × 2.25 m 樓梯口，兩根托梁和一根較深的橫梁圍著，四面牆頂增設封邊木樑。原點 z = 0 是那根橫梁的底面，擺在 z = 3.17（model_info `mountOffsetZ`），擱柵底剛好在牆頂 3.2。頭頂上，不做碰撞 |
| `QN04a_Stair` | 寬 0.8 m、水平 2.2 m、升到樓板面 3.411 m；兩根梯梁夾 14 階踏板（不封踢面，每階中間踩凹 7 mm），+X 側三支立柱和扶手。原點在樓梯水平投影的中點、地面高度 |

擺設（r3 架上改成有空格、拉到前緣、盤上放罐，見上面第三輪）：樓梯在後左角往 +Y 爬進樓梯口；層架 A 靠後牆右、B 各一座靠右牆和後窗左邊、C 靠左牆前段；青釉大缸在後右、缺口褐缸和醬褐甕在後左，黑甕、灰青甕在前面兩角。層架照包裡「擺滿」：碗盤疊、小罐、油燈、甕一件件落到層板上（r3：架上共 134 件，其中 4 只小罐放在盤疊上；另有落地大缸與甕），破碗那一疊在層架 C 第二層。光源空物件：`Light_Window_*`、`Light_Door_Front`、`Light_Lamp_Shop`、`Light_Upstairs_Opening`。

走道檢查：

| 走道 | 寬 | 擋到的家具 | 結果 |
|---|---|---|---|
| 正門走到店中間 | 0.9 m | 無 | 通過 |
| 樓梯腳前 | 0.95 m | 無 | 通過 |
| 右牆層架前 | 0.95 m | 無 | 通過 |
| 左牆層架前 | 0.95 m | 無 | 通過 |
| 後牆層架前（過青釉缸） | 1.15 m | 無 | 通過 |

照片在 `art/previews/qingxi-interiors-c/QN04a/`：門口眼高 1.6 m、俯視（樓板隱藏）、層架特寫、門口地面特寫（r3）。

## QN04b 陶器層架（3 款）

| 件 | 說明 |
|---|---|
| `QN04b_Shelf_A` | 2.0 × 0.45 × 2.0 m，五層厚板高低不一（0.10／0.48／0.80／1.36／1.93 m），層板擱在出頭的側檔上、中段被壓得下彎；背面交叉斜撐 |
| `QN04b_Shelf_B` | 較粗、較深（0.52 m），四層，最底層離地 0.25 m 留空放大缸；背面一根長斜撐 |
| `QN04b_Shelf_C` | 六層較密，右前柱下墊一塊磚，頂層是換過的淺色新板 |

## QN04c 陶器貨（13 件＋r3 另一窯 6 件）

| 件 | 說明 |
|---|---|
| `QN04c_Vat_A`／`_B` | 大水缸約 0.9 m：青釉（口沿往下流）、深褐釉（口沿前右缺一角，缺口露胎） |
| `QN04c_Jar_A`–`C` | 帶蓋甕約 0.41–0.44 m：醬褐、黑、灰青，肩上流釉 |
| `QN04c_Stack_A`–`C` | 一疊五只青碗（旁邊一只破了口沿的青碗，三片碎片撿起來放在它裡面）、六只褐盤、六只黑盤；疊的高度照剖面算，上下兩只之間的最近距離 1.5 mm（擱住、不穿插） |
| `QN04c_Lamp_A`／`_B` | 陶油燈：高座燈盞、矮燈盞帶小把，燈嘴捏出、一根燈芯 |
| `QN04c_Pot_A`–`C` | 小罐：青釉捲口、醬褐帶蓋、黑釉 |
| `QN04c_Pot_A2`–`C2`、`QN04c_Stack_B2`、`QN04c_Stack_C2`、`QN04c_Jar_B2` | r3「另一窯」：和 A–C、Stack_B／C、Jar_B 同一個器形，釉的種子、深淺和淋釉位置不同（小罐 A2 的淡青垂流 0.13→0.07 m、B2 的淡褐垂流 0.12→0.05 m、C2 口沿下褐色釉薄處、甕 B2 的褐色釉薄處 0.30→0.13 m），盤疊 B2 五只、C2 七只 |

- 大缸和甕站在地上，有碰撞；碗盤、油燈、小罐擺在架上，沒有碰撞。`QN04c_Stack_A` 原點在那一疊的中心，破碗在 +X（`origin_x_centre_m`）。圖集 1024。

## 第二批的已知限制

- 上一輪的對照圖保留作過程紀錄。兩店以 0.9 m 淨寬檢查 11 段走道，並在平面上用直徑 0.9 m 的圓檢查從門口到桌旁、爐灶、層架及梯腳的路徑。遊戲內未驗。本輪以重新匯出的成品、門口同角度照片和走道檢查為準。照片採用調整過的日照、室內補光與爐火亮度。
- 前一輪換成掃描材質的五件（`QN03d_Stove`、`QN03c_Teapot_A`、`QN03c_Tray_A`、`QN03c_Kettle`、`QN03b_Bench_D`）重新匯出、Blender 驗收通過，各對照兩輪（`*_vs_threeview_scan.jpg` 是調色後那一輪）；柴的切口和劈開面在茶屋燈光下還是比三視圖淺。換材質後 Unity 重跑，全部通過。
- 陶器店共有 19 款陶器（r3 加了六件另一窯），架上用其中 17 款，兩款大缸落地。同一款的兩件仍是同一張貼圖，只是轉不同角度；兩個版本不會並排，但同一面架上隔幾格還是可能看到同一件。
- 茶具和陶器以射線定位，再檢查底部與支撐面的網格是否交疊。器物保持直立，曲面高處接觸，低處可能留幾毫米空隙。
- 對照圖（第一輪和最後一輪）：各件在 `art/previews/qingxi-interiors-c/<ID>/` 的 `*_vs_threeview_v*.jpg`；茶具和陶器是整排並排 `QN03c_lineup_vs_threeview_v1／v3.jpg`、`QN04c_lineup_vs_threeview_v1／v3.jpg`。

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
| 三角面 LOD0 / LOD1 / LOD2 | 6,184 / 3,092 / 924 |
| 物件數 LOD0 / LOD1 / LOD2 | 3 / 3 / 3 |
| 材質 | 1（`M_QN01_Door_B`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Door_B_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Door_B/QN01_Door_B.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Door_B/QN01_Door_B.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Door_B/QN01_Door_B.blend` |

### QN01_Floor_Flagstone
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.0 × 2.0 × 0.153 m |
| 三角面 LOD0 / LOD1 / LOD2 | 936 / 468 / 130 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Floor_Flagstone`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Floor_Flagstone_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Floor_Flagstone/QN01_Floor_Flagstone.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Floor_Flagstone/QN01_Floor_Flagstone.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Floor_Flagstone/QN01_Floor_Flagstone.blend` |

### QN01_Floor_Flagstone_Corner
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.0 × 2.0 × 0.1532 m |
| 三角面 LOD0 / LOD1 / LOD2 | 760 / 380 / 98 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Floor_Flagstone_Corner`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Floor_Flagstone_Corner_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Floor_Flagstone_Corner/QN01_Floor_Flagstone_Corner.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Floor_Flagstone_Corner/QN01_Floor_Flagstone_Corner.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Floor_Flagstone_Corner/QN01_Floor_Flagstone_Corner.blend` |

### QN01_Floor_Flagstone_Edge
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.0 × 2.0 × 0.1537 m |
| 三角面 LOD0 / LOD1 / LOD2 | 672 / 336 / 88 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Floor_Flagstone_Edge`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Floor_Flagstone_Edge_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Floor_Flagstone_Edge/QN01_Floor_Flagstone_Edge.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Floor_Flagstone_Edge/QN01_Floor_Flagstone_Edge.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Floor_Flagstone_Edge/QN01_Floor_Flagstone_Edge.blend` |

### QN01_Floor_PackedEarth
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2 × 2 × 0.1595 m |
| 三角面 LOD0 / LOD1 / LOD2 | 1,238 / 616 / 176 |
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
| 碰撞 | 無（頭頂上，不擋路） |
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
| 碰撞 | 無（頭頂上，不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Roof_9x6/QN01_Roof_9x6.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Roof_9x6/QN01_Roof_9x6.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Roof_9x6/QN01_Roof_9x6.blend` |

### QN01_Wall_Corner_New
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.0499 × 1.0509 × 3.2003 m |
| 三角面 LOD0 / LOD1 / LOD2 | 30,374 / 15,186 / 4,556 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Corner_New`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Corner_New_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Corner_New/QN01_Wall_Corner_New.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Corner_New/QN01_Wall_Corner_New.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Corner_New/QN01_Wall_Corner_New.blend` |

### QN01_Wall_Corner_Old
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.044 × 1.0501 × 3.2001 m |
| 三角面 LOD0 / LOD1 / LOD2 | 31,156 / 15,578 / 4,672 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Corner_Old`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Corner_Old_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Corner_Old/QN01_Wall_Corner_Old.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Corner_Old/QN01_Wall_Corner_Old.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Corner_Old/QN01_Wall_Corner_Old.blend` |

### QN01_Wall_Door_New
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.0018 × 0.4497 × 3.2004 m |
| 三角面 LOD0 / LOD1 / LOD2 | 24,572 / 12,286 / 3,684 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Door_New`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Door_New_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Door_New/QN01_Wall_Door_New.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Door_New/QN01_Wall_Door_New.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Door_New/QN01_Wall_Door_New.blend` |

### QN01_Wall_Door_Old
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.0017 × 0.4466 × 3.2004 m |
| 三角面 LOD0 / LOD1 / LOD2 | 23,576 / 11,788 / 3,536 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Door_Old`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Door_Old_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Door_Old/QN01_Wall_Door_Old.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Door_Old/QN01_Wall_Door_Old.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Door_Old/QN01_Wall_Door_Old.blend` |

### QN01_Wall_Half_New
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.5024 × 0.4501 × 3.2001 m |
| 三角面 LOD0 / LOD1 / LOD2 | 8,994 / 4,496 / 1,348 |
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
| 三角面 LOD0 / LOD1 / LOD2 | 9,274 / 4,636 / 1,390 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Half_Old`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Half_Old_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Half_Old/QN01_Wall_Half_Old.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Half_Old/QN01_Wall_Half_Old.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Half_Old/QN01_Wall_Half_Old.blend` |

### QN01_Wall_Solid_New
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.0018 × 0.4474 × 3.2003 m |
| 三角面 LOD0 / LOD1 / LOD2 | 17,390 / 8,694 / 2,608 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Solid_New`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Solid_New_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Solid_New/QN01_Wall_Solid_New.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Solid_New/QN01_Wall_Solid_New.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Solid_New/QN01_Wall_Solid_New.blend` |

### QN01_Wall_Solid_Old
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.0023 × 0.4463 × 3.2003 m |
| 三角面 LOD0 / LOD1 / LOD2 | 17,820 / 8,910 / 2,672 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Solid_Old`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Solid_Old_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Solid_Old/QN01_Wall_Solid_Old.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Solid_Old/QN01_Wall_Solid_Old.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Solid_Old/QN01_Wall_Solid_Old.blend` |

### QN01_Wall_Window_New
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.0021 × 0.4517 × 3.2004 m |
| 三角面 LOD0 / LOD1 / LOD2 | 14,994 / 7,496 / 2,248 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN01_Wall_Window_New`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN01_Wall_Window_New_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN01/QN01_Wall_Window_New/QN01_Wall_Window_New.fbx`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Window_New/QN01_Wall_Window_New.glb`、`art/exports/qingxi-interiors-c/QN01/QN01_Wall_Window_New/QN01_Wall_Window_New.blend` |

### QN01_Wall_Window_Old
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.002 × 0.4514 × 3.2005 m |
| 三角面 LOD0 / LOD1 / LOD2 | 15,444 / 7,722 / 2,316 |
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

### QN02f_Shelf
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.2202 × 0.3565 × 2.1003 m |
| 三角面 LOD0 / LOD1 / LOD2 | 16,148 / 7,878 / 2,506（不含 Detail_ 的 LOD0：14,852） |
| 物件數 LOD0 / LOD1 / LOD2 | 3 / 3 / 3 |
| 材質 | 2（`M_QN02f_Shelf_Wood`、`M_QN02f_Shelf_Hardware`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，Wood 2048、Hardware 1024 |
| 碰撞 | `QN02f_Shelf_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02f/QN02f_Shelf/QN02f_Shelf_v001.fbx`、`art/exports/qingxi-interiors-c/QN02f/QN02f_Shelf/QN02f_Shelf_v001.glb`、`art/exports/qingxi-interiors-c/QN02f/QN02f_Shelf/QN02f_Shelf_v001.blend` |

### QN02g_Plaque
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 1.3006 × 0.0702 × 0.4885 m |
| 三角面 LOD0 / LOD1 / LOD2 | 4,452 / 2,225 / 684（不含 Detail_ 的 LOD0：4,452） |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 2（`M_QN02g_Plaque_Wood`、`M_QN02g_Plaque_Hardware`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，Wood 1024、Hardware 1024 |
| 碰撞 | 無（在頭頂上，model_info 寫 collision: false） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02g/QN02g_Plaque/QN02g_Plaque_v001.fbx`、`art/exports/qingxi-interiors-c/QN02g/QN02g_Plaque/QN02g_Plaque_v001.glb`、`art/exports/qingxi-interiors-c/QN02g/QN02g_Plaque/QN02g_Plaque_v001.blend` |

### QN02h_TagRod
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 2.5002 × 0.1376 × 1.2241 m |
| 三角面 LOD0 / LOD1 / LOD2 | 18,368 / 8,930 / 2,530（不含 Detail_ 的 LOD0：18,368） |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 2（`M_QN02h_TagRod_Wood`、`M_QN02h_TagRod_Hardware`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，Wood 1024、Hardware 1024 |
| 碰撞 | 無（在頭頂上，model_info 寫 collision: false） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN02h/QN02h_TagRod/QN02h_TagRod_v001.fbx`、`art/exports/qingxi-interiors-c/QN02h/QN02h_TagRod/QN02h_TagRod_v001.glb`、`art/exports/qingxi-interiors-c/QN02h/QN02h_TagRod/QN02h_TagRod_v001.blend` |

### QN03a_FloorGrit
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 8.336 × 5.3529 × 0.0457 m |
| 三角面 LOD0 / LOD1 / LOD2 | 60,046 / 30,014 / 9,000 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN03a_FloorGrit`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | 無（地面砂土，不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03a/QN03a_FloorGrit/QN03a_FloorGrit.fbx`、`art/exports/qingxi-interiors-c/QN03a/QN03a_FloorGrit/QN03a_FloorGrit.glb`、`art/exports/qingxi-interiors-c/QN03a/QN03a_FloorGrit/QN03a_FloorGrit.blend` |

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
| 尺寸（寬 × 深 × 高） | 1.7607 × 0.7416 × 0.8209 m |
| 三角面 LOD0 / LOD1 / LOD2 | 26,840 / 13,420 / 3,999 |
| 物件數 LOD0 / LOD1 / LOD2 | 2 / 2 / 2 |
| 材質 | 2（`M_QN03d_Stove`、`M_QN03d_Stove_Embers`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | `QN03d_Stove_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN03d/QN03d_Stove/QN03d_Stove.fbx`、`art/exports/qingxi-interiors-c/QN03d/QN03d_Stove/QN03d_Stove.glb`、`art/exports/qingxi-interiors-c/QN03d/QN03d_Stove/QN03d_Stove.blend` |

### QN04a_FloorGrit
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 7.3472 × 5.3347 × 0.0497 m |
| 三角面 LOD0 / LOD1 / LOD2 | 50,348 / 25,172 / 7,540 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04a_FloorGrit`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，2048×2048 |
| 碰撞 | 無（地面砂土，不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04a/QN04a_FloorGrit/QN04a_FloorGrit.fbx`、`art/exports/qingxi-interiors-c/QN04a/QN04a_FloorGrit/QN04a_FloorGrit.glb`、`art/exports/qingxi-interiors-c/QN04a/QN04a_FloorGrit/QN04a_FloorGrit.blend` |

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
| 三角面 LOD0 / LOD1 / LOD2 | 59,528 / 29,764 / 8,928 |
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

### QN04c_Jar_B2
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.3345 × 0.3339 × 0.41 m |
| 三角面 LOD0 / LOD1 / LOD2 | 31,040 / 15,520 / 4,656 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Jar_B2`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | `QN04c_Jar_B2_Collision` |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Jar_B2/QN04c_Jar_B2.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Jar_B2/QN04c_Jar_B2.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Jar_B2/QN04c_Jar_B2.blend` |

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

### QN04c_Pot_A2
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1358 × 0.1359 × 0.1647 m |
| 三角面 LOD0 / LOD1 / LOD2 | 11,040 / 5,520 / 1,656 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Pot_A2`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_A2/QN04c_Pot_A2.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_A2/QN04c_Pot_A2.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_A2/QN04c_Pot_A2.blend` |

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

### QN04c_Pot_B2
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1236 × 0.1241 × 0.163 m |
| 三角面 LOD0 / LOD1 / LOD2 | 13,760 / 6,880 / 2,064 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Pot_B2`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_B2/QN04c_Pot_B2.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_B2/QN04c_Pot_B2.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_B2/QN04c_Pot_B2.blend` |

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

### QN04c_Pot_C2
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.116 × 0.1157 × 0.1308 m |
| 三角面 LOD0 / LOD1 / LOD2 | 11,040 / 5,520 / 1,656 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Pot_C2`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_C2/QN04c_Pot_C2.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_C2/QN04c_Pot_C2.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Pot_C2/QN04c_Pot_C2.blend` |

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

### QN04c_Stack_B2
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.2068 × 0.2069 × 0.0701 m |
| 三角面 LOD0 / LOD1 / LOD2 | 37,600 / 18,800 / 5,640 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Stack_B2`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_B2/QN04c_Stack_B2.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_B2/QN04c_Stack_B2.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_B2/QN04c_Stack_B2.blend` |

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

### QN04c_Stack_C2
| 項目 | 數字 |
|---|---|
| 尺寸（寬 × 深 × 高） | 0.1819 × 0.1818 × 0.0824 m |
| 三角面 LOD0 / LOD1 / LOD2 | 47,040 / 23,520 / 7,056 |
| 物件數 LOD0 / LOD1 / LOD2 | 1 / 1 / 1 |
| 材質 | 1（`M_QN04c_Stack_C2`） |
| 貼圖 | Albedo、Normal、ORM、MaskURP，1024×1024 |
| 碰撞 | 無（不擋路） |
| 驗收 | validation.json 通過 |
| 檔案 | `art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_C2/QN04c_Stack_C2.fbx`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_C2/QN04c_Stack_C2.glb`、`art/exports/qingxi-interiors-c/QN04c/QN04c_Stack_C2/QN04c_Stack_C2.blend` |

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
