| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-04/A-150h-stone-and-water.md 第一批（共同標準：00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QS01（12 顆：大 3、中 4、小 5，另有 3 組石堆） |
| 分支／PR | art/a-1204-qs-boulders ／ draft PR（未開） |
| 版本 | v002 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染、和設計圖同方向並排）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2 腳本），材質用核心組 material-kit 的 `ct_mats.py`（stone、rock、mossify）加 `st08_stone.py` 的水痕帶寫法；三視圖參考在 `art/references/QS01/`（Codex CLI 生成，option3 選定） |

# QS01 溪岸大石

青溪溪岸的天然大石。設計圖（K1、K4、K5、A2）的溪石是灰褐色、被水磨圓但還有幾個斜切的大面，下半截泡過水又黑又濕，朝上的面長一片片青苔。

## 水線（給核心組 QR12、我的 QW 包）

- **每顆石頭的水線都在 z = 0.30 m**（石頭接地處往上 30 公分），代表同一個舊水位。
- 每個 FBX 裡有空物件 `Socket_Waterline`，位置就是水線。
- 水線以下：顏色深 25%、粗糙度從 .88 降到 .48（濕）；水線下 8–17 公分一圈綠藻；水線上緣一條褐色水漬帶，邊緣用雜訊打散，不是直線。

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 大斑駁、中斑塊、三層礦物顆粒（大中小） | `ct_mats.stone()`，三個尺度疊在一起 |
| 朝上的面曬淺、雨水直痕 | 法線朝上 × 雜訊；直向拉長的雜訊 |
| 凹處積髒、稜線磨淺 | Pointiness |
| 青苔 | 朝上的面（往側面爬一點）× 大尺度雜訊；橄欖綠，不是黃綠 |
| 濕痕帶、水漬線、綠藻 | 物件高度 z 對水線（見上） |

顏色先求舊：灰褐花崗岩，不是夕陽的橘色；驗收是白天的光。

## 每一輪改了什麼（同角度對照：`art/previews/qingxi-stone-a/QS01/rounds/`）

| 輪 | 只改一件事 | 結果 |
|---|---|---|
| r1 | 基準：核心組 stone()＋st08 水痕帶 | 偏藍灰，小石頭有白色地衣塊 |
| r2 | 顏色改灰褐、地衣減到 .08 | 顏色對了 |
| r3 | 形狀：圓度減半、多兩個斜切大面 | 輪廓接近三視圖 |
| r4 | 苔加厚 | 整顆被蓋住，**退回** |
| r5 | 苔改回 1.05 | 一片片，石頭露出 |
| r6 | 石腳往外微張（埋土的部分） | 斜坡上不再看到懸空的底 |
| r7–r8 | 苔顏色改暗橄欖綠 | 不再是黃綠色 |
| 烘焙後 | 綠藻帶收窄到水線下 8–17 cm、濕面粗糙度 .48 | 小石頭不再整顆發綠、不像塑膠 |

## 款式

每顆換 seed，**也換長寬高比例、圓度、切面數、苔量和色調**（不是只換 seed）。

| 款 | 大小（長×寬×露出高，m） | 特徵 |
|---|---|---|
| QS01_L1 | 約 2.4 × 1.7 × 1.25 | 寬平頂 |
| QS01_L2 | 約 1.95 × 1.55 × 1.55 | 高聳斜切 |
| QS01_L3 | 約 2.6 × 1.35 × 0.95 | 長低臥石 |
| QS01_M1–M4 | 1.1–1.55 m | 一般、扁、尖頂、圓 |
| QS01_S1–S5 | 0.55–0.9 m | 一般、扁、圓、三角、長 |
| QS01_Pile1–3 | 一大二中三小 | 三種排法，`model_info.json` 有每顆的位置和旋轉 |

（實際尺寸以各資料夾 `model_info.json` 為準。）

## 規格

- 原點：底部中心、z = 0 在地面；正面 Blender −Y（FBX／Unity −Z）。
- 埋土：大石往下延伸 0.40 m、中 0.26–0.30 m、小 0.10–0.16 m，可以放在不平的地上。
- LOD：LOD0 大 7000、中 3500、小 1800 三角面；LOD1 50%、LOD2 15%。
- 碰撞：`<ID>_Collision`，凸包約 180 面（Unity MeshCollider，Convex）。
- 貼圖：大石 2048、中小 1024；Albedo（sRGB）、Normal（OpenGL）、ORM（R AO、G 粗糙、B 金屬）、MaskURP（R 金屬、G AO、A 光滑）。
- 石堆：用同一套網格和貼圖；Unity 建議用單顆 prefab 照 `model_info.json` 的位置組。

## 重建

```
blender -b --factory-startup -P art/source/qingxi-stone-a/build_qs01.py -- docs/standards/material-kit art/exports/qingxi-stone-a [QS01_L1 ...] [--force]
```

## v002（2026-12-13）質感重做

依審查意見「不夠細緻、跟三視圖和現有青溪村風格不同」整包重做材質，幾何與尺寸、插槽、碰撞、Socket 不變（另有註明者除外）。

- 石料：改用 Poly Haven `mossy_rock` 掃描（CC0）當底色與法線，去飽和後往原本的色調拉；每塊石頭各自明暗；朝上乾面長橄欖色地衣，底部返潮、石縫長苔，近水處有濕帶；凹處用曲率壓暗。
- 泥土與爛泥：改用 `brown_mud_02` 掃描（CC0）；樹皮殘片用 `bark_brown_02` 掃描（CC0）。原始掃描檔不進版控，只有烘焙後的貼圖。
- 木料：整體壓暗（在 v002 的暖色日光下原本會發白）。
- 檔名從 `<ID>_v001` 改為 `<ID>_v002`，照核心組慣例直接取代 v001；貼圖檔名不變、內容更新。

- 重建 v002 需要 Poly Haven 掃描（CC0，2k）：`mossy_rock`、`brown_mud_02`、`bark_brown_02`，放同一個資料夾（檔名 `<名稱>_diff_2k.png`、`_nor_gl_2k.png`、`_rough_2k.png`），用環境變數 `YJ_POLYHAVEN` 指過去（預設 `D:/yj-assets/polyhaven/`）。共用外觀在 `look_v2.py`；驗收場景渲染用 `scene_v2.py`，各類總表在 `art/previews/<包>/<類>/<類>_v002_scene.jpg`。
