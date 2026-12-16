| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-15/A-150h-john.md 第二批（竹木）（共同標準：docs/execution/2026-12-04/00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QM08（雞公車空車、載兩袋麻袋） |
| 分支／PR | art/a-1215-qm-bamboo-wood ／ PR 未開 |
| 版本 | v001 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染 render_item.py＋白天場景、和三視圖並排）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2 headless），材質用 material-kit `ct_mats.py`（未改）＋ `qs_common.py`（QS01 暖灰褐花崗岩 `qs01_stone()`）＋ `qm_common.py`；三視圖 `art/references/QM08/ 的 QM08b_option1（prompt_b.txt；QM08 的四張畫成輪子在前的西式手推車，不用）`（Codex CLI 生成，選定的 option 和自評寫在 prompt.txt） |

# QM08 獨輪車（雞公車）

川式雞公車：中間一個大輻條木輪（直徑 0.8 m、鐵箍），輪上一個木拱架，輪子兩側各一片平台放貨，後面兩根長把手和兩根支腳。載貨款兩側各一袋紮口麻袋，繩子拉到拱架上。輪子在 +X。

## 檔案

每件一個資料夾：`<ID>_v001.fbx`（LOD0–2＋Collision＋Socket）、`<ID>_v001.glb`、`Textures/`（每種材質一組 Albedo／Normal／ORM／MaskURP）、`model_info.json`。
原點在底部中心、z = 0 是地面，正面朝 Blender −Y（FBX −Z）。

| ID | 名稱 | 三角面 LOD0 / 1 / 2 | 材質數 | 材質 | 碰撞三角面 | Socket |
|---|---|---|---|---|---|---|
| `QM08_Barrow_Empty` | 獨輪車（雞公車）空車 | 6688 / 3344 / 1002 | 3 | Wood, Wheel, Iron | 36 | Socket_GripL, Socket_GripR |
| `QM08_Barrow_Loaded` | 獨輪車（雞公車）載兩袋麻袋 | 10448 / 5224 / 1566 | 5 | Wood, Wheel, Iron, Sack, Rope | 36 | Socket_GripL, Socket_GripR |

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 把手握亮 | X < −1.02 m 的把手末端：變淺、光滑 |
| 輪轂油黑 | 離輪軸 9–16 公分以內壓黑、粗糙度 .3 |
| 輪子濺泥 | 輪子下半 |
| 平台板裂 | 老木裂紋強度 1.6 |
| 麻袋 | 粗織紋＋髒斑 |

## 每輪改了什麼（同角度比較，一次只改一件）

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1 | 基準 | 輪子變成實心圓盤（lathe 兩端自動封面）；斜撐木條穿過輪子 |
| r2 | 輪圈、鐵箍改成開口方斷面環；拿掉斜撐 | 定稿 |

預覽：`art/previews/qingxi-yard-stone-a/QM08/`（四角度驗收、白天場景、第一輪和定稿）。

## 規格

- 面數 LOD1 = 50%、LOD2 = 15%；碰撞 `_Collision*` 為凸包或方盒，不參與渲染。
- 貼圖：Albedo（sRGB）、Normal（OpenGL）、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 原點在底部中心 z=0（地面），正面 Blender −Y（FBX −Z）。
- 尺寸、Socket、擺放說明見各件 `model_info.json`。
- 重建（12/17 起掃描貼圖請設 `YJ_POLYHAVEN` 指到放 brown_mud_02、mossy_rock 的資料夾）：`blender -b --factory-startup -P art/source/qingxi-yard-stone-a/build_qm_bamboo.py -- docs/standards/material-kit art/source/qingxi-yard-stone-a art/source/qingxi-yard-stone-a <輸出目錄> [ID ...] --force`（`qs_common.py`、`look_v2.py` 是這批用的版本，放在同一資料夾；`ct_mats.py` 沒改）

## 12/17 核心組修改

- 骨架改成一對長邊樑：沿著貨台外緣往後延伸、往上翹成把手（原本內側軌另外接出一組把手、外緣又一根長邊條，看起來像兩組把手）。
- 兩邊貨台縮窄（每邊三片板、寬約 22 cm），麻袋往輪子靠；支腳改從邊樑下來。碰撞盒和握把 socket 跟著改。
- 對照圖：`art/previews/qingxi-yard-stone-a/QM08/QM08_core_fix_1217.jpg`（左改前、右改後）。
