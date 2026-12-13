| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-04/A-150h-stone-and-water.md 第一批（共同標準：00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QS02（路邊苔石 6 顆，每顆附 `_Detail_Ground` 落葉草叢） |
| 分支／PR | art/a-1204-qs-boulders ／ draft PR（未開） |
| 版本 | v002 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染、和設計圖並排）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2），材質用 material-kit `ct_mats.py`（stone、rock、mossify、leaf_mat、grass）；三視圖 `art/references/QS02/`（Codex CLI 生成，option4 選定） |

# QS02 路邊苔石

村路邊、田埂邊的大石，埋進土裡約三分之一，比溪石乾、偏灰、稜角多。頂上一片厚苔，邊緣碎開，石面露出約一半。腳下一圈落葉與小草叢。

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 顆粒、斑駁、雨水直痕 | `ct_mats.stone()` 三個尺度 |
| 苔帽 | 朝上的面 × 大尺度雜訊（mossify，強度 ×0.75），往側面爬 18–30 公分，邊緣碎開 |
| 地衣圓斑 | mossify lichen .35，只長在乾的側面 |
| 濺泥 | 物件高度：地面往上 0–13 公分，雨水把土濺上來，邊緣用雜訊打散 |

## 地面細節 `<ID>_Detail_Ground`

- 獨立物件，低畫質可整個關掉。
- 落葉（四分之三枯黃、四分之一綠）與草叢，貼在石頭接地線外 4 公分一圈。
- 共用貼圖 `_shared/QS_LeafAtlas.png`（512，2×2：草葉／葉片 × 綠／枯）。
- 頂點色 `Tint`：rgb 是深淺（≤1），alpha 是風擺權重（草尖 1、根 0，落葉 0）。

## 每輪改了什麼（同角度比較，一次只改一件）

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1 | 基準 | 苔蓋滿約 85%（要露 30–40% 石面）；落葉全白（貼圖 UV 錯） |
| r2 | 苔強度 ×0.75；葉片貼圖改 2×2、UV 重排 | 石面露出約一半，落葉有顏色；但腳下太稀 |
| r3 | 落葉與草叢數量 ×2.2 | 定稿 |

對照圖：`art/previews/qingxi-stone-a/QS02/QS02_rounds_r1-r3.jpg`、`QS02_vs_design_v002.jpg`。

## 規格

| ID | 名稱 | 長×寬 m | 地上高 m | 埋入 m | 貼圖 |
|---|---|---|---|---|---|
| QS02_A | 路邊大苔石 一（寬，苔帽厚） | 1.969×1.32 | 0.95 | 0.45 | 2048 |
| QS02_B | 路邊大苔石 二（高斜切） | 1.476×1.081 | 1.05 | 0.45 | 2048 |
| QS02_C | 路邊大苔石 三（扁臥） | 1.613×1.165 | 0.62 | 0.32 | 1024 |
| QS02_D | 路邊苔石 四（中，尖背） | 1.159×0.895 | 0.72 | 0.32 | 1024 |
| QS02_E | 路邊苔石 五（小圓） | 0.915×0.732 | 0.48 | 0.24 | 1024 |
| QS02_F | 路邊苔石 六（小，崩一角） | 0.821×0.643 | 0.55 | 0.26 | 1024 |

- 面數：大（地上高 >0.9 m）LOD0 6000、其餘 3200；LOD1 50%、LOD2 15%。
- 貼圖：Albedo、Normal、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 原點在接地面中心 z=0，正面 −Y；碰撞 `_Collision` 為凸包。
- 重建：`blender -b --factory-startup -P art/source/qingxi-stone-a/build_qs02.py -- <material-kit 目錄> art/source/qingxi-stone-a <輸出目錄>`

## v002（2026-12-13）質感重做

依審查意見「不夠細緻、跟三視圖和現有青溪村風格不同」整包重做材質，幾何與尺寸、插槽、碰撞、Socket 不變（另有註明者除外）。

- 石料：改用 Poly Haven `mossy_rock` 掃描（CC0）當底色與法線，去飽和後往原本的色調拉；每塊石頭各自明暗；朝上乾面長橄欖色地衣，底部返潮、石縫長苔，近水處有濕帶；凹處用曲率壓暗。
- 泥土與爛泥：改用 `brown_mud_02` 掃描（CC0）；樹皮殘片用 `bark_brown_02` 掃描（CC0）。原始掃描檔不進版控，只有烘焙後的貼圖。
- 木料：整體壓暗（在 v002 的暖色日光下原本會發白）。
- 檔名從 `<ID>_v001` 改為 `<ID>_v002`，照核心組慣例直接取代 v001；貼圖檔名不變、內容更新。

- 重建 v002 需要 Poly Haven 掃描（CC0，2k）：`mossy_rock`、`brown_mud_02`、`bark_brown_02`，放同一個資料夾（檔名 `<名稱>_diff_2k.png`、`_nor_gl_2k.png`、`_rough_2k.png`），用環境變數 `YJ_POLYHAVEN` 指過去（預設 `D:/yj-assets/polyhaven/`）。共用外觀在 `look_v2.py`；驗收場景渲染用 `scene_v2.py`，各類總表在 `art/previews/<包>/<類>/<類>_v002_scene.jpg`。
