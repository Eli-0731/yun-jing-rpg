"""Write art/exports/a1-creek-stall-gate-c/README.md from each piece's model_info.json and validation.json (run from the repo root:
python art/source/a1-creek-stall-gate-c/write_readme.py). Numbers come from the files, so the README matches the delivery."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / 'art/exports/a1-creek-stall-gate-c'
PRE = 'art/previews/a1-creek-stall-gate-c'
BRANCH = 'art/c-1128-dk-ms-gt-creek-stall-gate'

ITEMS = [
    ('DK01_01_CreekPlatform', 'DK01', '溪邊木平台（照三視圖）', 'A1 溪邊（石拱橋旁）', 'cand-2（91）', ['concept4']),
    ('DK01_02_CreekPlatformStep', 'DK01', '溪邊木平台（帶低踏板、繫船繩）', 'A1 溪邊', 'cand-2（91）', []),
    ('MS04_01_HerbRack', 'MS04', '竹架貨台（照三視圖）', 'A1 廣場攤位', 'cand-2（92）', ['concept3']),
    ('MS04_02_HerbRackHerbs', 'MS04', '竹架貨台（只賣藥草）', 'A1 廣場攤位', 'cand-2（92）', []),
    ('MS04_03_HerbRackChilli', 'MS04', '竹架貨台（辣椒玉米）', 'A1 廣場攤位', 'cand-2（92）', []),
    ('MS04_04_HerbRackClosed', 'MS04', '竹架貨台（收攤後）', 'A1 廣場攤位', 'cand-2（92）', []),
    ('GT01_01_YardGate', 'GT01', '院門（照三視圖）', 'A1 民居巷', 'cand-2（92）', []),
    ('GT01_02_YardGateShut', 'GT01', '院門（兩扇關）', 'A1 民居巷', 'cand-2（92）', []),
    ('GT01_03_YardGateOld', 'GT01', '院門（舊）', 'A1 民居巷', 'cand-2（92）', []),
    ('GT01_04_YardGateHung', 'GT01', '院門（掛辣椒玉米，照概念圖 6）', 'A1 民居巷', 'cand-2（92）', ['concept6']),
]
SAME = {'DK01': 'DK01_01', 'MS04': 'MS04_01', 'GT01': 'GT01_04'}

HEAD = f"""| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-11-28/C-150h-A1-pavilion-cottage-and-yard.md B 批（共同標準：00-150h-A1-共同標準.md） |
| ID | DK01（兩件：DK01_01–02）、MS04（四件：MS04_01–04）、GT01（四件：GT01_01–04） |
| 分支／PR | {BRANCH} ／ #165 |
| 版本 | GT01_01 為 v004、MS04_01 為 v003（#165 複審），GT01_01 保留 `v001/`–`v003/`、MS04_01 保留 `v001/`、`v002/`。GT01_02–04 為 v002（12-18，保留 `v001/`）；其他五件維持 v001 |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，見下）／ Visually Verified（Blender 與 Unity 審圖、和概念圖同方向並排）／ In-game Verified：未驗（沒放進正式場景） |
| 素材來源 | 原創；三視圖參考在 `art/references/DK01/`、`art/references/MS04/`、`art/references/GT01/`；材質、瓦片貼圖與零件函式沿用 Josh 的 `art/source/village-houses-b/`，烘焙與貼圖輸出沿用 A 批的 `art/source/a1-pavilion-cottage-c/build_a1.py`（同一個專案內，都未複製、未修改）；木頭和石頭疊了 ambientCG 的照片掃描材質（CC0：Wood062、Wood060、Wood059、Rock020、Rock001），圖檔不放進 repo |
| 實際工時 | 約 1.6 小時（2026-12-01 22:15–23:55，三件三視圖、建模、烘焙與三輪修正、Unity 檢查與對圖）；12-07 木頭、竹子、石頭改疊照片掃描材質，再重建 10 件；工作包估 36 小時 |

# A1 青溪村 溪邊木平台、竹架貨台、院門（DK01、MS04、GT01）

11/28 工作包 B 批：DK01 溪邊木平台（兩件）、MS04 竹架貨台（四件）、GT01 院門（四件）。工作包要 DK01 先交樣品；照使用者的做法整批先做完，審查再慢慢看。這一批疊在 A 批（PV01、VH06，#147）的分支上，因為建置直接 import A 批的 `build_a1.py`。

**共同做法**
- 先生成三視圖（每件 4 張）、自評選一張（分數和取捨在 `art/references/<ID>/prompt.txt`），再建模。
- 木頭、石頭、瓦、竹、麻繩的顏色和舊化以 Josh 的 VL／VH 民居為準：直接用 `village-houses-b` 的材質（vh_wood、cr_mats、mk_mats、vl_mats）、VL 筒瓦板瓦（vl_roof）、竹盤竹簍（vh_court）和乾玉米（vl_lived）。
- 建置走 Josh 的流程（`build_village_houses_b.run`：合併、UV 圖集、烘焙、LOD、碰撞、FBX／GLB、十視圖、驗收），貼圖輸出用 A 批換好的 **Albedo／Normal／ORM（R AO、G 粗糙、B 金屬）／MaskURP（R 金屬、G AO、A 光滑）**。
- **照片掃描材質（12-07）**：木頭、竹子和石頭在 Josh 的程序材質上再疊一層 ambientCG 照片（CC0）。只取照片的明暗、粗糙度和高度變化，原本的顏色、苔、濕痕、磨損都保留（`photo_tex.py`）。木頭照片沿每根料的紋理方向貼（每塊板、每根梁柱各自錯開），所以木紋跟著板子走；石頭用世界座標六面投影。DK01 板面、梁和繫船柱用 Wood062，水中木樁用 Wood060，岸石用 Rock020；MS04 竹竿和竹片用 Wood059 拉長的細纖維，不帶照片的色相；GT01 門框和門板用 Wood062，石牆和柱礎用 Rock001。照片不放進 repo：重建前先從 ambientCG 下載這五組及下列兩組 2K-JPG，解壓到 `workspaces/tooling/textures/<編號>/`（或用環境變數 `YC_PHOTO_TEX` 指到別的資料夾）。
- 貼圖：DK01 和 MS04_02–04 各用一張 1024 圖集，MS04_01 v003 和 GT01 各用一張 2048 圖集。GT01 另用瓦片 `VL_RoofTiles_*`（1024，自帶 UV）。
- LOD0 不減細節；LOD1 約 50%、LOD2 約 15%（先拿掉小零件再塌縮）；瓦片每個 LOD 各自生成。草、苔、釘頭等小東西在 `Detail_Small`（標準畫質可關）。
- 碰撞：`<ID>_Collision`（Unity 用 MeshCollider）。
- 原點：底部中心、地面 z = 0；**DK01 例外：z = 0 是水面**，木樁往下插到 z = −0.72 m。Blender −Y 是正面（DK01 是水端、MS04 是客人站的那面、GT01 是巷子那面），FBX／Unity 是 −Z。
- 重建：`blender -b --factory-startup -P art/source/a1-creek-stall-gate-c/build_b.py -- <ID> --force`；概念圖對照：`art/source/a1-pavilion-cottage-c/render_concept.py`；Unity：`UNITY=<Unity.exe 6000.3.28f1> sh art/source/a1-creek-stall-gate-c/unity/run_unity_check.sh`。

**GT01 的門扇**：每扇門是自己的物件（`<ID>_DoorL_LOD0–2`、`<ID>_DoorR_LOD0–2`），原點在門軸上（Blender x = ±0.764、y = 0.05、z = 0；Unity 是 x = ±0.764、y = 0、z = 0.05），繞 Blender Z（Unity Y）轉就能開關：0° 是關，往院內（+Y）開，左扇角度為正、右扇為負。各件的靜止角度寫在 model_info 的 `parts.leaves`。門扇沒有碰撞（框、牆和屋簷有），遊戲裡要擋人的話在門扇物件上加 BoxCollider 跟著轉。兩側石牆斷面和 R01_DryStoneWall_Straight 一樣（0.62 m 厚、0.95 m 高），端面在 x = ±1.45 m（`Socket_Wall_L`／`_R`），R01 直段從那裡接出去；GT01_01 自 v002 起的石牆延長到 x = ±2.0 m（端面插座跟著移）。

## 第五輪（GT01_02–04 v002，12-18）

使用者要求把 GT01_01 的新做法套到另外三款院門：GT01_02（兩扇關）、GT01_03（舊）、GT01_04（掛辣椒玉米）。

- **套上的：**
  - 霧面深灰陶土瓦（細孔取自 Bricks058），瓦溝中線和搭接邊上方有小塊苔墊和落葉；
  - 屋脊、脊頭、瓦當用同一種陶土，瓦當有壓邊；
  - 柱樑和門板是沿紋開裂、灰化的舊木；
  - 牆石換成較深、帶苔的石頭；
  - 右側石墩是大小亂石錯縫。
- **沒套的（只有 GT01_01 有）：** 石牆延長到 1 m、左牆抹石灰。三款的石牆維持 0.45 m，端面仍在 x = ±1.45 m，和 R01 接的位置不變。
- **程式：** `gt01.py` 把原本只看 `r2` 的地方分成兩種。材質用 `mat_v4()`，四款都會套；牆長和石灰還是只看 `r2`。
- **對照（左 v001、右 v002，同一個鏡頭）：** [GT01_02](../../previews/a1-creek-stall-gate-c/GT01_02_YardGateShut/compare/GT01_02_YardGateShut-v001-vs-v002.jpg) · [GT01_03](../../previews/a1-creek-stall-gate-c/GT01_03_YardGateOld/compare/GT01_03_YardGateOld-v001-vs-v002.jpg) · [GT01_04](../../previews/a1-creek-stall-gate-c/GT01_04_YardGateHung/compare/GT01_04_YardGateHung-v001-vs-v002.jpg)
- **檢查：** 三款驗收全部通過；Unity 6000.3.28f1 匯入檢查 92 項全部通過（三款佔 33 項）。
- **還不夠好：** GT01_03（舊）原本瓦上的苔比其他款多，換成新瓦面後和另外兩款差不多，只剩正脊上的草和缺板看得出舊。

## 第四輪（GT01_01 v004，12-16，#165 複審）

只改 GT01_01 的瓦面和屋脊，其他沒動。每次只改一項、同一個鏡頭前後比。

- **瓦面**：v003 的瓦像深色大理石。原因是取 RoofingTiles001（石板魚鱗瓦）時把它的瓦片輪廓和斜向刮痕也帶進來，法線貼圖把這些輪廓畫成一道道白色 V 紋；搭接邊又加了一條淺色磨亮帶，變成白色橫條。v004 拿掉這張石板照片，改從 [ambientCG Bricks058](https://ambientcg.com/view?id=Bricks058)（CC0，青磚，和小青瓦是同一種窯燒灰陶）只取磚面內的細孔和砂粒：每個取樣窗都落在一塊磚面裡、不碰灰縫，只取高頻細節，瓦保留自己的深灰。白色斑點和淺色搭接帶拿掉，搭接邊只少一點煙灰；粗糙度提高到 0.74–0.98，霧面、幾乎不反光。
- **苔**：v003 的苔是瓦溝裡一條條黃色橫線。v004 改成橄欖綠、一小塊一小塊（約 2–4 cm）的苔墊，只長在積水和積砂的地方：板瓦瓦溝中線、下一片瓦的搭接邊上方；筒瓦上不長。瓦溝的 UV 橫向壓縮，所以苔墊的雜訊在 x 方向縮小，放回屋頂上才是圓的。
- **屋脊、脊頭、瓦當**：v003 用村屋共用的陶瓦材質，在這個尺度看起來是一條平滑的灰帶，苔是模糊大塊。v004 換成和瓦面同一套陶土：三層深淺（大塊窯色、中尺度斑、細砂）各自拉開對比、細孔、少量淺色砂粒；苔墊小而邊緣清楚，長在朝上的面和接縫裡。
- 對照（左 v003、右 v004，同一個鏡頭）：[院門眼高](../../previews/a1-creek-stall-gate-c/GT01_01_YardGate/compare/GT01_01_YardGate-v003-vs-v004.jpg) · [屋瓦近景](../../previews/a1-creek-stall-gate-c/GT01_01_YardGate/compare/GT01_01_YardGate-detail-v004.jpg) · [15 m](../../previews/a1-creek-stall-gate-c/GT01_01_YardGate/compare/GT01_01_YardGate-15m-v004.jpg)

## 第三輪（v003，#165 複審）

- MS04_01 保留兩串辣椒和上下層貨物，將 11 束乾藥草改為 7 大束。每束有 23 枝乾葉、21 枝黃花或 29 枝紫穗，吊結以下約 55–61 cm，最寬處約 21–29 cm。增加葉片寬度、下垂長度和花穗厚度。
- GT01_01 瓦片沿用 VL 的 UV，取 [ambientCG RoofingTiles001](https://ambientcg.com/view?id=RoofingTiles001)（CC0，2K-JPG）瓦面內部的明暗、法線和粗糙度，避開原圖接縫，在深灰舊瓦上增加窯燒色差、細孔和搭接邊，讓凹凸和粗糙度對應磨損。瓦當加上立體壓邊。瓦溝積苔，搭接處卡落葉。柱樑沿用 DK01 舊木和 Wood062，順著木紋做乾裂、灰化及裂縫邊緣磨損。右側石墩混砌大小石頭，牆端接點和門扇角度不變。
- MS04_01 乾葉與花穗沿用同一張 2048 圖集，右側 128 像素分成 3 款乾葉和 5 款花苞共用。葉片沿主脈對齊，邊緣枯黃。紫穗每枝有四層花苞與頂芽，共 13 顆。辣椒沿用原來的造型和材質。[掛束近景對照](../../previews/a1-creek-stall-gate-c/MS04_01_HerbRack/compare/MS04_01_HerbRack-herbs-v003.jpg)
- 重建掛束需要兩份 CC0 素材。[ambientCG Leaf001](https://ambientcg.com/view?id=Leaf001) 的 2K-JPG Color 放在材質目錄的 Leaf001 子目錄。[Lavender Flower Closeup 2.jpg](https://commons.wikimedia.org/wiki/File:Lavender_Flower_Closeup_2.jpg) 原圖以 `Lavender_Flower_Closeup_2.jpg` 存在材質目錄根層。由 `herb_cells.py` 取樣並寫入圖集，法線與粗糙度由表面明暗推算。原圖不隨模型交付。
- MS04_01 三盤保留原位置和傾角。紅豆與小米依堆面分布立體顆粒，豆皮略亮，穀粒偏霧。右盤放了 72 片乾藥根，切面分出外皮和根芯。
- v003 局部調整前後對照：[三盤近景](../../previews/a1-creek-stall-gate-c/MS04_01_HerbRack/compare/MS04_01_HerbRack-detail-v003.jpg) · [屋瓦近景](../../previews/a1-creek-stall-gate-c/GT01_01_YardGate/v003/compare/GT01_01_YardGate-detail-v003.jpg)
- 匯出模型同角度對照：[乾藥草](../../previews/a1-creek-stall-gate-c/MS04_01_HerbRack/compare/MS04_01_HerbRack-v002-vs-v003.jpg) · [院門](../../previews/a1-creek-stall-gate-c/GT01_01_YardGate/v003/compare/GT01_01_YardGate-v002-vs-v003.jpg)

## 第二輪（v002，2026-12-13，#165 審查）

審查要 MS04_01 先改一件、同角度前後對照，看過再改其他三款；GT01 要改門和兩側石牆。這輪只重做 **MS04_01** 和 **GT01_01**，其他八件沒動。做法照核心組的 `docs/standards/material-kit/核心組的做法細節.md`：髒和磨損用位置決定、每根料自己的深淺、顏色先求舊。對照圖：`{PRE}/MS04_01_HerbRack/v002/compare/MS04_01_HerbRack-v001-vs-v002.jpg`、`{PRE}/GT01_01_YardGate/v002/compare/GT01_01_YardGate-v001-vs-v002.jpg`（左概念圖、中 v001、右 v002，同一個方向）。匯出後的近景前後比較見 [竹簍](../../previews/a1-creek-stall-gate-c/MS04_01_HerbRack/v002/compare/MS04_01_HerbRack-detail.jpg) 和 [石灰牆](../../previews/a1-creek-stall-gate-c/GT01_01_YardGate/v002/compare/GT01_01_YardGate-detail.jpg)；玩家眼高 1.6 m、白天光看匯出的 glb：`{PRE}/MS04_01_HerbRack/v002/compare/MS04_01_HerbRack-player-view.jpg`、`{PRE}/GT01_01_YardGate/v002/compare/GT01_01_YardGate-player-view.jpg`。

- **MS04_01 形狀**：竹竿加粗（立竿直徑 8.6 cm、掛竿 7.8 cm、頂橫竿 6.8 cm、層架承竿 6.4 cm、橫檔 6 cm、竹板 3.4 cm、斜撐 5.6 cm；v001 的橫檔和竹板只有 2–4 cm，看起來像細枝）；竹盤加大到直徑 0.75 m、往客人那邊斜 4–7°；紅豆和小米堆成中間高 17 cm、邊緣散開的小山，山上和盤邊共 460 顆紅豆／320 粒小米；下層兩個大竹簍（1.7、1.55 倍）中間一袋穀子；地上加兩個大竹簍和一個打開、袋口往下捲的麻袋（底下寬、塌一點、平面有點方、袋口下有鬆垮的直皺、底部有橫皺、整個微斜；捲邊粗細高低不一；穀子在捲邊上面堆成一座小山，地上散幾粒）（所以整件佔地約 3.96 × 1.86 m，竹架本身仍是 2.5 × 1 × 2 m）；掛竿有 11 束藥草（每束葉材 14 枝、黃花 16 枝或紫穗 17 枝）和兩串辣椒。四只竹簍分別用交叉篾條、直向補強條、高提把及低提把辨認，細編紋保留竹篾的深淺差異。
- **MS04_01 竹皮與掛物（12-15）**。另用 ambientCG 的 [Bamboo001C](https://ambientcg.com/view?id=Bamboo001C) 和 [Leaf001](https://ambientcg.com/view?id=Leaf001)（CC0）。竹皮取自程序材質 Bamboo001C 的四段單竿，依實際節距對齊竹節，疊在 Wood059 底紋上，連同粗糙度和高度一起烘焙。藥葉的折脊和捲邊用模型做出來，沿葉脈投射 Leaf001。吊繩繞竿兩圈，各束高低錯開，辣椒有果萼和彎曲的尖端。圖集保持 2048，增加掛竿、立竹和葉片的 UV 面積權重。[掛物同角度比較](../../previews/a1-creek-stall-gate-c/MS04_01_HerbRack/v002/compare/MS04_01_HerbRack-hanging.jpg)
- **MS04_01 材質**：竹竿呈舊茶褐色、每根竹子自己的深淺、竹節一圈深色、立竿 0.9–1.4 m 手抓的地方磨亮；竹盤竹簍底部變深（放在地上吸濕）、凹處 AO 暗；竹盤竹簍整體再灰、再暗一些（曬過、煙燻過，不是新剖的竹篾），加幾片手摸、沾污的深色斑；麻繩髒；乾藥草葉子改成乾掉的橄欖、黃褐、褐色，不是鮮綠；麻袋用細的平織（竹編材質縮小）＋靠地髒。圖集從 1024 改 2048（整件 3.96 m，1024 會把竹編和麻袋的織紋烘糊）。
- **GT01_01 的門**：審查說「兩扇都關那件右扇是開的」——GT01_01 照三視圖本來就是左扇關、右扇半開（−62°）；兩扇都關的是 **GT01_02**，兩扇的靜止角度都是 0°（model_info `parts.leaves`），十視圖也是關的。
- **GT01_01 的牆**：兩側石牆從 0.45 m 延長到 1 m（0.62 m 厚、0.95 m 高，和 R01 一樣）；照概念圖 6，左牆兩面抹一層 8 mm 厚的石灰（`plaster_skin`），剝落照真的亂石牆上石灰掉的方式：一塊石頭一塊石頭整片脫落（後面的灰縫鬆了），所以缺口的邊大多沿著石縫走、繞著整顆石頭轉彎；越靠牆腳、越靠外端掉得越多。另外有少數斷口橫過石頭、靠門柱和牆帽下偶爾露一點、手掌大的小崩點。碎片和針孔清掉、只留最大一塊（不會懸空），斷口邊是方的（不是圓滑的蠟邊），顏色比表面淺（新斷面），旁邊凹處積髒。石灰貼著後面的石頭走（每個頂點往周圍 4.5 cm 的石面打射線取平均，以 76% 的權重跟隨石面起伏），看得到底下一層層石頭的起伏，不是立在石頭前面的一塊平板；顏色是放了很多年的戶外石灰：灰黃、一塊塊黴黑、粗砂顆粒，牆帽下往下流的水痕、牆腳濺上來的泥和青苔。左牆裸石留下少量殘灰，灰縫加入 Ground103 泥土細節。右牆是乾砌石。石頭苔加多（moss 1.7–2.0），牆頭苔片從 3 片加到 9 片。
"""


def tri(b, k): return b[k]['triangles']


def section(aid, ref, zh, where, pick, compares):
    f = EXP / aid / 'model_info.json'
    if not f.exists(): return f'### {aid}\n\n（尚未建置）\n'
    i = json.loads(f.read_text(encoding='utf-8')); v = json.loads((EXP / aid / 'validation.json').read_text(encoding='utf-8'))
    b = i['budget_per_lod']; d = i['dimensions_m']; td = i.get('texel_density_px_per_m') or {}
    tex = sorted(i['texture_resolution_px'].items())
    atl = '、'.join(f"{k.replace(aid + '_', '').replace('.png', '')} {w[0]}" for k, w in tex if 'Albedo' in k)
    roof = any('RoofTiles' in m for m in i['materials'])
    dens = '、'.join(f"{k} {round(x['visible']['median'])}" for k, x in td.items() if x.get('visible'))
    fails = [c['check'] for c in v['checks'] if not c['pass']]
    cmp_ = '；'.join(f'`{PRE}/{aid}/compare/{aid}-vs-{c}.jpg`' for c in compares) or f'（同 {SAME[ref]} 的造型，見 {SAME[ref]}）'
    objs = b['LOD0']['objects']; ver = i.get('version', 'v001')
    if ver == 'v004':
        cmp_ = f'`{PRE}/{aid}/compare/{aid}-v003-vs-v004.jpg`（v003／v004 同角度）'
    elif ver == 'v003':
        cmp_ = f'`{PRE}/{aid}/compare/{aid}-v002-vs-v003.jpg`（v002／v003 同角度）'
    elif ver != 'v001':
        cmp_ = f'`{PRE}/{aid}/compare/{aid}-v001-vs-v002.jpg`（概念圖／v001／v002 同方向並排）'
    parts = '本體 1' + ('、門扇 2' if ref == 'GT01' else '') + ('、Detail_Small 1' if any(o.endswith('_Detail_Small') for o in i.get('detailObjects', [])) else '')
    return f"""### {aid} {zh}

{i['note']}

| 項目 | 數字 |
|---|---|
| 擺放 | {where} |
| 三視圖 | `art/references/{ref}/`，選用 {pick} |
| 尺寸（x × y × 高） | {d[0]:.2f} × {d[1]:.2f} × {d[2]:.2f} m{'（含水面下的木樁 0.72 m）' if ref == 'DK01' else ''} |
| 三角面 LOD0／1／2 | {tri(b, 'LOD0'):,}／{tri(b, 'LOD1'):,}／{tri(b, 'LOD2'):,}（{tri(b, 'LOD1') / tri(b, 'LOD0'):.0%}／{tri(b, 'LOD2') / tri(b, 'LOD0'):.0%}） |
| 物件／材質（每個 LOD） | {objs} 個物件（{parts}）／{b['LOD0']['materials']} 個材質 |
| 圖集 | {atl}{'；專用深灰瓦 1024' if roof and ver in ('v003', 'v004') else '；共用瓦片 1024' if roof else ''} |
| 貼圖密度（看得到的面，中位數 px/m） | {dens} |
| 碰撞 | {'有（' + aid + '_Collision）' if i.get('collision') else '無'} |
| 檔案 | `art/exports/a1-creek-stall-gate-c/{aid}/{aid}_{ver}.fbx`、`.glb`、`Textures/`、`model_info.json`、`validation.json`；`art/source/a1-creek-stall-gate-c/blend/{aid}_{ver}.blend`{'；v001 在 `' + aid + '/v001/`' if ver != 'v001' else ''} |
| 預覽 | `{PRE}/{aid}/`（hero、線框、LOD 對照、十視圖） |
| 概念圖對照 | {cmp_} |
| Blender 驗收 | {'全部通過' if not fails else '未過：' + '、'.join(fails)}（{len(v['checks'])} 項） |
"""


TAIL = """
## 和概念圖的差別（自評）

{SCORES}

## Unity 檢查

`art/source/a1-creek-stall-gate-c/unity/`（從 A 批那份改的）：把 FBX 和貼圖複製進 apps/game 暫存資料夾，依材質槽名接上 URP Lit，比對 model_info（尺寸 2 cm 內、最低點、各 LOD 三角面、物件數、材質數、圖集大小），加 LOD Group 與 MeshCollider，從背後打射線確認碰撞擋得住；GT01 另外檢查兩扇門是獨立物件、軸心在門軸上，並把門轉到關和全開確認是繞門軸轉。結果在 `{PRE}/unity/report.txt`。跑完會刪掉暫存檔，不改 apps/game。

## 限制

- 沒有放進正式場景，也沒有在遊戲裡走過；FPS 與手機效能沒有測。
- DK01 的水、岸邊泥地由核心組做；平台的岸端擱在一塊扁石上，擺的時候石頭要半埋進岸。
- GT01_01 v004 的 VL_RoofTiles_* 四張貼圖為專用深灰版，匯入時須從該件 Textures 載入。重建時將 Bricks058_2K-JPG 的 Color 放在 YC_PHOTO_TEX 指向的目錄下的 Bricks058 子目錄（v003 用的 RoofingTiles001 已不需要）。GT01_02–04 沿用原共用瓦。
- MS04 的藥草束是一枝一枝的葉片（沒有葉片卡），面數較多；LOD1／LOD2 照比例減。MS04_01 v003 的 LOD0 共 209,018 個三角面（v001 約 11 萬）。近看 2048 圖集中的細編紋比原材質柔和，提把和補強篾條保留立體輪廓。
- GT01_01 左牆的石灰（v003 起，v004 沒動）只抹正反兩面，沒有包到牆的外端面；近看斷口邊比真的石灰略厚（8 mm），表面的粗砂顆粒在 hero 距離看不太出來。
"""


def main(scores=''):
    parts = [HEAD]
    for it in ITEMS: parts.append(section(*it))
    parts[0] = parts[0].replace('{PRE}', PRE)
    parts.append(TAIL.replace('{SCORES}', scores or '（待補）').replace('{PRE}', PRE))
    (EXP / 'README.md').write_text('\n'.join(parts), encoding='utf-8')
    print('README written', EXP / 'README.md')


SCORES = """- DK01_01 對概念圖 4（石拱橋旁的木平台）：**約 80%**。順向木板、板縫、水端兩根繫船柱、水端橫梁、四根樁、岸端擱在石上、舊木色都對得上。差別：概念圖的板面看起來離水較高（約 0.8 m），這件照工作包做 0.4 m；z = 0 是水面，擺的時候可依水位調。
- MS04_01 v001 對概念圖 3（廣場右邊的竹架）：**約 80%**。竹架、綁繩、背面斜撐、頂竿倒掛的藥草束與辣椒、中層竹盤（紅豆、穀子）、下層竹簍都對得上。差別：概念圖的藥草束更粗、竹盤往前斜放，架邊還堆了更多籃子和麻袋。v002 已加大並前傾竹盤，補上地面竹簍和麻袋。
- GT01_04 對概念圖 6（巷子左邊的院門）：**約 78%**。兩根木柱、門楣、小瓦簷、往院內開的兩扇門、兩側乾砌石牆、柱外掛的辣椒串和玉米都對得上。差別：概念圖的柱子更粗、瓦簷連著旁邊房子的屋簷；瓦色比概念圖淺（Josh 共用瓦片，同 A 批）。
- v001 面數：MS04 的藥草束、綁繩和竹盤讓 LOD0 約 8–11 萬面（已從第一版約 24 萬減下來），是這批最重的；DK01 約 2.2–2.8 萬、GT01 約 2.9 萬（GT01_04 多了辣椒串和玉米，約 4.2 萬）。"""

if __name__ == '__main__':
    main(SCORES)
