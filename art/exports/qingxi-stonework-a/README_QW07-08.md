| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-12/A-104h-creek-stonework.md 第三批（共同標準 00-共同標準.md；做法 docs/standards/material-kit/核心組的做法細節.md） |
| ID | QW07 石滾（2）、QW08 石水槽（3，樣品：完整） |
| 分支／PR | art/a-1212-qw-village-stone ／ draft PR（未開） |
| 版本 | v002 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2），材質用 material-kit `ct_mats.py`；三視圖在 `art/references/<ID>/`（Codex CLI 生成，選定的 option 寫在 prompt.txt） |

# QW07 石滾、QW08 石水槽

## QW07 石滾（三視圖 option4）

- 石滾：長 0.7 m、直徑 0.4 m，表面一圈 18 道鑿出來的直槽。兩端軸孔周圍一圈磨黑。
- **有木框**：
  - 兩根舊木頭立柱站在底木上，斜撐，下面一根橫木相連。
  - 木軸穿過石滾，軸心高 0.62 m。
- **單獨一顆**：立著，往 +X 靠，擺的時候那邊要有牆。

## QW08 石水槽（三視圖 option1）

- 一整塊石頭鑿空，1.5 × 0.5 × 0.5 m，壁厚 8 cm。槽口邊緣被磨圓。
- 內壁：
  - 有一道淺色水垢線（`water_line_z` = 0.34 m）。
  - 水垢線以下是青苔，顏色比較深、比較濕。
- 水面是 `<ID>_Detail_Water`，一片半透明面片，高度就是 `Socket_WaterSurface`。進 Unity 後可以換成共用水材質。
- 三款：
  - **完整（樣品）**。
  - **裂一道縫**：1.4 m，裂縫下面的地面是濕的。
  - **出水口**：1.7 m，一端鑿了缺口。

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1 | 基準 | 石滾的木框太新、太白；水槽口崩得太碎；裂縫下的濕地用了槽內的青苔色，綠綠的 |
| r2 | 木框顏色壓暗；槽口的崩角強度 1.4→0.6；濕地改成深褐色濕泥，獨立貼圖 | 槽口變圓了，濕地像漏出來的水 |
| r3 | 槽口的苔減少（1.0→0.6） | 木框還偏淺；沒有水面 |
| r4 | 木框顏色再壓暗；加水面 `<ID>_Detail_Water`（半透明面片，在 `water_line_z`） | 定稿 |

## 規格

| ID | 名稱 | 三角形 LOD0/1/2 | 貼圖 px |
|---|---|---|---|
| QW07_Alone | 石滾 單獨一顆（立著靠牆） | 2012/1006/300 | 1024 |
| QW07_Framed | 石滾（裝在兩根舊木頭的木框裡、木軸） | 3500/1750/524 | 1024 |

- 每組貼圖都有 Albedo、Normal、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 草、落葉放在 `<ID>_Detail_Grass`，用共用圖集 `_shared/QS_LeafAtlas.png`。
- 重建：`blender -b --factory-startup -P art/source/qingxi-stonework-a/build_qw78.py -- <material-kit 目錄> art/source/qingxi-stonework-a <輸出目錄> [ID ...]`

## v002（2026-12-13）質感重做

依審查意見「不夠細緻、跟三視圖和現有青溪村風格不同」整包重做材質，幾何與尺寸、插槽、碰撞、Socket 不變（另有註明者除外）。

- 石料：改用 Poly Haven `mossy_rock` 掃描（CC0）當底色與法線，去飽和後往原本的色調拉；每塊石頭各自明暗；朝上乾面長橄欖色地衣，底部返潮、石縫長苔，近水處有濕帶；凹處用曲率壓暗。
- 泥土與爛泥：改用 `brown_mud_02` 掃描（CC0）；樹皮殘片用 `bark_brown_02` 掃描（CC0）。原始掃描檔不進版控，只有烘焙後的貼圖。
- 木料：整體壓暗（在 v002 的暖色日光下原本會發白）。
- 檔名從 `<ID>_v001` 改為 `<ID>_v002`，照核心組慣例直接取代 v001；貼圖檔名不變、內容更新。

- 重建 v002 需要 Poly Haven 掃描（CC0，2k）：`mossy_rock`、`brown_mud_02`、`bark_brown_02`，放同一個資料夾（檔名 `<名稱>_diff_2k.png`、`_nor_gl_2k.png`、`_rough_2k.png`），用環境變數 `YJ_POLYHAVEN` 指過去（預設 `D:/yj-assets/polyhaven/`）。共用外觀在 `look_v2.py`；驗收場景渲染用 `scene_v2.py`，各類總表在 `art/previews/<包>/<類>/<類>_v002_scene.jpg`。

## v002b（2026-12-14）審查修正

依 PR 審查意見修改（檔名仍是 `_v002`，直接覆蓋）：

- QW07_Framed：石滾平躺在木框上、木軸穿過；木框改成兩根粗方木柱加一根橫樑，有裂紋、柱腳長苔；木色改灰褐、不再又黑又滑。
- QW08：槽壁約 10 cm 厚、口緣倒圓；外側長苔和地衣；水改偏綠、上面漂幾片落葉（`<ID>_Detail_Leaves`）。

## v002c（2026-12-14）工作包調整

- QW08 石水槽：依 12/14 工作包調整取消（Eli 的 VG08 已在村裡），模型、貼圖、預覽、三視圖都已從這個 PR 移除；上面 QW08 的段落只留作紀錄。
- QW07_Alone：上一輪漏改，這次改成橫躺在地上（軸沿 X、略陷入地面），不再直立；QW07_Framed 維持橫躺在木框裡。兩件都放曬穀場東側。

## v002d（2026-12-15）審查修正

- 材質改用新的 `qs_common.qs01_stone()`：跟 QS01 同一套暖灰褐細顆粒花崗岩（取代先前偏冷偏藍的掃描版 `qs01_granite`）。
- QW07_Framed：石滾橫躺在地上，兩端各有一塊木框夾住軸心（有軸銷和木楔），兩側有橫木，前面一根約 1.9 m 的拉桿和軛木。滾面溝槽加深。QW07_Alone 同樣換材質、加深溝槽。

## 12/17 核心組修改（QW07 石滾）

- 石滾溝槽從 18–20 條深 V 溝改成 12–14 條較淺的溝（原本遠看像一捆木頭）。
- 木框改成暗暖褐的舊木，苔蘚和地衣減少（原本偏灰白，像石頭）。
- 重建時請設 `YJ_POLYHAVEN` 指到放 brown_mud_02、mossy_rock 掃描貼圖的資料夾。
- 對照圖：`art/previews/qingxi-stonework-a/QW07/QW07_core_fix_1217.jpg`（左改前、右改後）。
