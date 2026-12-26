| 誰做的 | 工作包 | ID | 資料夾 |
|---|---|---|---|
| 核心組 | A1 青溪村搬進 Unity | A1-UNITY | apps/game/Tools/A1Export |

# A1 青溪村：Blender → Unity

1. Blender（村子 l57）跑匯出：`blender -b A1_village_l57.blend -P village_zones.py -- uexp exp_out=<資料夾>`
   - 村子裡的東西（房子、牆、地面、攤子）每樣烘自己的清楚貼圖＋凹凸（每公尺 96 像素），植物用頂點色。
   - 只重做村子附近：`exp_only=<格子> skiphuge`（遠山不重做）。
2. 檔案和 A1_layout.json 放進 `Assets/YunJing/Models/A1/`（約 7 GB，不進 git，各自在電腦上產生）。
3. Unity：`YunJing.Editor.A1SceneBuilder.BuildAndCapture` 建場景、拍對照圖到 `Captures/A1/`。
   - 著色器 A1Lit：AgX 色調（跟 Blender 一樣）、陰影 250 m、角落陰影（SSAO）。植物另用 `_Veg` 材質（深橄欖綠）。
4. 12/20 大樟樹（Unity 裡又亮又平、樹幹灰白）：Blender 樹冠擋住天光，Unity 天光均勻。
   - `crown_fix.py`：樹冠重匯出；減面時保留葉形（拿掉整片葉子、留下的放大補覆蓋）；每片葉子算「看得到多少天空」存進頂點 alpha。A1Lit `_VegAO` 只用它壓暗天光，太陽照到的外層照樣亮（`A1_VertexColour_Crown.mat`，增益 `CrownAOGain`）。
   - `trunk_ao.py`、`cell_ao.py`：樹幹和樹下四格（-1_-1、0_-1、-1_0、0_0）的貼圖烘 AO（連樹冠一起擋），存成底色 PNG 的 alpha；`apply_cellao.py` 複製進 Unity、layout 改成 .png。
   - `remap_ao.py <下限>`：不用重烘，直接調暗的程度（現在 0.5）。
5. 12/20 顏色：Unity 整體比 Blender 偏綠偏藍（12 個鏡頭量 R .95 G .89 B .88）→ A1Lit 加 `_GTint` 白平衡，A1SceneBuilder `GradeTint`（1, .88, .86）。
6. 12/20 地上撒的東西（草、碎石、溪石、稻子，59.5 萬個）改成 GPU instancing：11 GB → 39 MB。
   - `scat_inst.py`（Blender）：每種一份網格 `A1K_*.fbx`，每一個的位置＋顏色深淺寫進 `A1_scatter.bytes`。顏色照舊整格烘頂點色，再拆成每種的平均色＋每一個的倍率。
   - Unity `Runtime/A1Scatter.cs` 畫（120 m 內全畫、250 m 內一半、450 m 外不畫）；A1Lit `_SCATTER` 讀每一個的顏色。有 `A1_scatter.bytes` 時舊的 `A1S_*` 格子會跳過。
7. 12/20 竹林：竹竿原本用牆石的調色（又亮又鮮的黃綠）→ 改用植物調色；A1Lit `_HAO` 依高度壓暗（竹林裡互相遮光，地面 30%，`BambooAOMin`），竹葉用 `A1_VertexColour_Bamboo.mat`。
8. 12/20 稻田：稻子減到 140 面只剩幾根（看起來稀、偏綠）→ `scat_inst.py` 另存完整網格 `A1K_*_HI.fbx`（最多 1500 面），A1Scatter 25 m 內用完整網格（`hiDist`）。所有種類都用。
9. 12/20 近處的草：完整網格轉顏色時抓到簡化網格裡沒用到的點（顏色 0）→ 一片黑。`scat_inst.py` 已修；`hi_recolour.py` 可以不重匯出、直接從簡化 FBX 重轉顏色。葉子類完整網格不投影（`hiNoShadow`）。
10. 12/20 大樟樹葉色：Unity 偏藍、不飽和 → 樹冠材質 `CrownSat`、`CrownWarm`、`CrownTint`（往黃橄欖偏；Blender 葉子紅≈綠）。
11. 12/20 亮度和影子：中間亮度跟 Blender 一樣，但影子太亮、亮部不夠（12 個鏡頭最暗一成／中間／最亮一成 59/122/168 vs Blender 47/121/176）→ 天光 ×0.87（`AmbientScale`）、太陽 2.6（`SunIntensity`）、整體 ×1.1（`GradeTint`）→ 52/118/169。
12. 12/21 外圍大樹和稻田：大樹樹幹（A1P_FW_*_Wood）原本用牆石調色（發白）→ `A1_VertexColour_TreeWood.mat` 壓暗；樹葉（鏤空貼圖）天光 ×0.55（A1Lit `_AmbMul`），樹冠裡面暗、受光面亮。稻子單獨材質 `_Rice.mat`（A1Scatter `kindMaterials`），淡米金色。
13. 12/21 溪水改成真的水（A1Water）：讀畫面顏色和深度，看穿到溪底、跟著波紋扭動、越深越綠。要開 URP 的 Depth/Opaque Texture，Renderer 的 Copy Depth 要設「畫完不透明物」（原本設在畫完透明物之後，水讀不到）。溪底鵝卵石是批次畫的（A1Scatter）、不寫進深度，所以深度最多算 0.5 m。
14. 12/21 樹葉：A1Lit `_Trans` 背光透亮（鏤空葉片 0.9、大樟樹 0.72）。鏤空葉片貼圖開 `mipMapsPreserveCoverage`（遠處縮小時透明邊被平均掉 → 葉子被裁掉，遠處樹林變稀）。
15. 12/21 稻田：稻子透光（`_Trans` 0.7，逆光才看得到）；A1Scatter `kindFar`（稻子距離 ÷3，高空也畫）和 `kindWiden`（遠處簡化版橫向放寬 1.8 倍，細莖從上往下看才不會透出泥土）。
16. 12/21 高空稻田：A1Scatter `kindCanopy`（稻子 1.5 m 格），離鏡頭 60 m 以外在稻子中間高度鋪一層稻草色的面（每格一點深淺），從上往下看才是整片金黃。
17. 12/21 溪水倒影：A1Water 沿反射方向在畫面裡走（最多 40 步），碰到岸、樹、房子就拿它的顏色；畫面外的用天光。外圍樹的近處葉片改不簡化（匯出旗標 `fullleaf`，只換 LOD0，差別很小）。
18. 12/21 大樟樹高空偏黃：樹冠透光是黃色、樹冠裡天光太亮 → 樹冠 `_Trans` 0.72→0.27、`_AmbMul` 0.6、`CrownTint` 紅 1.3→1.06。高空三張樹冠顏色跟 Blender 一致（OV2 122/134/66 vs 117/128/54），地面看不變。
19. 12/21 霧：指數霧（.0011）讓 150–300 m 的村子在高空圖整片灰濛濛 → 改平方指數霧 .0014（200 m 約 8%、800 m 約 74%），村子清楚、遠處樹林才有霧。
20. 12/21 地面、路面：烘出來的顏色在 Unity 比 Blender 鮮豔一倍（鮮豔度 0.4 vs 0.2，偏橘黃）→ A1Lit `_GroundSat`：朝上的面（法線 y > 0.9）降飽和到 0.72；牆、屋頂斜面、植物、散佈的草不動（0.5 太灰紫）。
21. 12/21 散佈的草：鮮豔度 0.6 vs Blender 0.42、偏綠 → 散佈材質 `ScatSat` 1（原 1.35）、`ScatWarm` 0.05；稻子有自己的材質不受影響。另試過外圍大樹樹幹貼掃描樹皮（三向投影），近看看不出、高空樹林反而變暗 → 撤回（unity_src/A1Lit_bark_try.shader 留著）。
22. 12/23 材質改成即時算（消除全村黑點）：以前把一整格的東西烘進同一張貼圖，碎片之間會吃到黑邊。現在分三條路，工具在 `realtime/`：
   - 石板、白牆、屋瓦、石頭、木頭、泥土、陶器：`m_export.py`（分類規則 `matfamlib.py`）只匯出形狀和物件座標，顏色由 A1Lit 在遊戲裡照 Blender 的配方算（A1Pave／A1Wall／A1Roof／A1Scan.hlsl）。
   - 本來就有貼圖的東西：`tex_export.py` 直接用原圖和原本的貼圖座標，不重烘。
   - 其他才烘焙：`a1_unity_export.py`，每樣各自攤開、方格間留 16 像素，一定要輸出到新的空資料夾。
   - 窗紙、燈籠、炊煙：`glow_export.py`（A1Glow／A1Smoke／A1Sky.shader）。最後 `v_merge4.py` 合併進 `Models/A1`，`ub.sh <名稱>` 建場景並出原尺寸對照圖（`bigsheet.py`）。
   - 注意：布棚這類「材質掛在物件上」的要先轉成單獨資料，不然顏色會拿錯；JPG 葉片貼圖要另外給透明圖；凹凸太陡會變黑點。
23. 12/23～24 流暢度（RTX 5070 Ti、2560×1440、28 個鏡頭）：平均 6.5 → 59 幀（最低 41、最高 110）。瓶頸是三角形太多，降解析度幾乎沒用。
   - 草切成 12.5 m 小塊、精細版只留近處 14 m；位置放 GPU（`A1Gpu`、`A1Field`、`A1Scatter`、`A1Inst.hlsl`）。
   - 遠近版本依畫面上的大小切換（`A1Perf`）；大網格切塊（`A1Chunks`）；葉子遠景用「減少片數、放大剩下的」（`A1LeafLods`）；壞掉的遠景版自動剔除（`A1LodCheck`）。
   - 這些會在 `Generated/` 產生約數 GB 的檔案，不進 git，用 `A1Perf` 重新產生。它讀的來源場景路徑寫死在核心組電腦，換電腦要先改。
   - 量幀數：`bench.sh`（打包）→ `benchrun.sh <名稱> "<設定>"` → `btab.py` 比較。
   - `QingxiAdaptiveQuality` 在 `A1_` 開頭的場景停用：它會把解析度降到 60%、影子縮到 14 m，村子會沒有影子。
24. 還沒做：從頭完整重建一次驗證、手機版。跟 Blender 還有差：大樟樹葉子沒那麼蓬、村口青銅爐偏暗、部分屋頂青苔偏綠。
