| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-12-07/C-150h-shop-interiors.md（第一批：QN01–QN02） |
| ID | QN01、QN02a、QN02b、QN02c、QN02d、QN02e、QN02f、QN02g、QN02h |
| 分支／PR | art/c-1207-qn-pharmacy ／ z1nnz/chengtian#166 |
| 版本 | r7 匾框、釘頭、藥籤與繫繩細修。r6 主櫃檯與短檯改深赭色、石板地依動線磨亮及牆角積灰；QN01 第二輪材質（r2，2026-12-13，照 #166 審查改：木頭、牆面剝落與上半段舊痕、石板地；新增兩款靠牆石板地）；QN02b、QN02c、QN02e 的木頭改成栗褐（r3c，照使用者給的舊藥鋪參考圖取色），重新烘焙匯出（檔名不變，QN02b 仍帶 `_v001`）；QN02a 照參考圖二重排（r3c）並補上多寶格、匾、櫃頂陶罐、藥籤吊桿（r3d）；QN02d 是 v001；QN02f–QN02h 是 v001（r3d 新增） |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，r3d 後 38 件 297 項全部通過） ／ Visually Verified（Blender 審圖）／ In-game Verified：未驗（沒放進正式場景） |
| 素材來源 | 原創；三視圖與情境圖在 `art/references/QN01/`、`QN02a/`–`QN02h/`，選圖和取捨寫在各自的 `prompt.txt`。QN01 r2 的照片材質：ambientCG（CC0）Wood062（舊木）、Plaster007（灰泥）、Ground103（泥漿、石縫泥）、Rock001（石板），只取明暗，放 repo 外 `workspaces/tooling/textures/` |

# 青溪藥鋪室內：房間殼套件 QN01、藥鋪 QN02a–QN02h

12/07 C 包第一批：一套可以拼出店內空間的房間殼（牆、牆角、地面、門、窗、屋架），用它拼成的青溪藥鋪（H01），和藥鋪裡的家具小物。

**共同做法**
- 每件先出三視圖（各 4 張）、自評挑一張，分數和「哪裡不要照做」寫在 `art/references/<ID>/prompt.txt`，再建模；至少三輪對照，每輪改差最多的一點。
- 單位公尺，Blender −Y 是正面（FBX／Unity 是 −Z）。原點在底部中心 z = 0；例外寫在各件說明。
- 一件一張圖集：比人大的 2048、比人小的 1024；Albedo（sRGB）、Normal（OpenGL +Y）、ORM（R AO、G 粗糙、B 金屬）、MaskURP（R 金屬、G AO、A 光滑）。百子櫃兩款例外：木料一張 2048、銅拉環和紙籤一張 1024。
- LOD0 不刪細節，LOD1 約 50%、LOD2 約 15%。可有可無的小東西放 `Detail_*`（標準畫質可關）。
- 會擋路的件有 `<ID>_Collision`（Unity 用 MeshCollider、不顯示）；吊掛的乾藥草和屋架在頭頂上，不做碰撞，model_info 寫 `collision: false`。
- 光不烘進貼圖。QN02a 用 `Light_Window_*`、`Light_Door_*`、`Light_Lamp_*` 空物件標位置。
- 每件匯出 `.blend`、`.fbx`（LOD0–2＋碰撞）、`.glb`、`model_info.json`、`validation.json`。
- 驗收：`blender -b <export.blend> -P art/source/qingxi-interiors-c/validate_qn.py -- --qa <blender-asset-qa scripts>`，檢查原點、LOD 比例、碰撞、貼圖尺寸與色彩空間、未套用縮放，以及網格檢查（共面重疊 1 mm、毫米級的 `Detail_*` 之間 0.2 mm；懸空、法線、退化面、UV）。全部 38 件通過（r2：QN01 20 件重新驗收；r3d：QN02f–QN02h 三件新驗收）。
- Unity：`UNITY=<Unity.exe 6000.3.28f1> sh art/source/qingxi-interiors-c/unity/run_unity_check.sh`，結果在 `art/previews/qingxi-interiors-c/unity/report.txt`。38 件 297 項全部通過（r7 重跑，含新版百子櫃、匾額和藥籤吊桿）：尺寸、原點、各 LOD 三角面與物件數、材質與圖集尺寸、碰撞（含射線測試）；另拍正、側、背、斜、特寫與 LOD0–2 審圖。
- 烘焙中間檔和照片材質不進 repo：照片放 `workspaces/tooling/textures/<名稱>/`（QN01 用 Wood062、Plaster007、Ground103、Rock001；QN02 用 Wood060；或環境變數 `YC_PHOTO_TEX`），中間檔寫到 `workspaces/tooling/bake-cache/qingxi-interiors-c/`。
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
