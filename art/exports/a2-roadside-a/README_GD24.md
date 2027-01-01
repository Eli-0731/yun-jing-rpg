# GD24 看田寮（小）— 樣品

> 作者：Johnnnny0823（John）。工作包：`docs/execution/2026-12-21/A-96h-john.md`。放在 A2 擺放圖 ⑤ 南邊那戶梯田邊。
> 這件是 A2 包的**樣品**，先看風格和材質對不對，再做其他件。

| 件 | 說明 | 三角面 LOD0 / LOD1 / LOD2 | 材質數 | 碰撞 | Socket |
|---|---|---|---:|---|---|
| `GD24_FieldHut` | 四根竹柱、三面竹編牆（正面 −Y 敞開）、單坡茅草頂（前低後高）、竹床＋舊草蓆、踩實的泥地 | 48162 / 24081 / 7182 | 7 | 5 個凸包盒（後牆、兩側牆、竹床、屋頂） | `Socket_Bed`（床面中央） |

- 尺寸：4.36 × 3.67 × 3.37 m（上限 6 × 4.5 × 3.5）。竹柱插進土裡 25 cm；前柱 2.15 m、後柱 2.8 m；屋簷前伸 0.6 m、兩側 0.4 m。竹床 1.9 × 0.95 m、高 0.45 m，靠後牆。
- 材質（7 組，各自烘 Albedo / Normal / ORM / MaskURP）：
  - Bamboo：竹柱、樑、椽、牆外橫竹、竹床。核心組的舊竹顏色（灰黃褐），雨淋灰斑、苔、柱腳沾泥。
  - Weave：竹編牆，一格一格深淺不同，下緣濺泥。
  - Thatch：茅草頂，照核心組 ST11 的茅草做法，六層由後往前疊，每層下緣參差不齊、往下捲；屋面有順著坡向的草溝。
  - Straw：簷口、兩側、後簷和每層邊緣垂下的草束（約 2000 根）。
  - Mat：竹床上的舊草蓆，中間被躺得顏色深，一角翹起。
  - Rope：柱樑接頭和壓草竹竿的麻繩。
  - Ground：寮子下面和門口踩實的泥地。
- 原點在底部中心 z=0（地面），正面 Blender −Y（FBX −Z）。

## 三視圖和對照

- 參考：`art/references/GD24/`（四張 option 和 `prompt.txt`，選 option1）。設計圖 OV1、OV2 只看得到遠處小寮，所以形狀以三視圖為準。
- 並排：`art/previews/a2-roadside-a/GD24/`（四視圖、`GD24_v001_scene.jpg` 白天場景、`GD24_vs_design_v001.jpg` 三視圖 vs 模型）。

## 六輪對照（`art/previews/a2-roadside-a/GD24/rounds/`）

| 輪 | 差最多的地方 | 改法 |
|---|---|---|
| r1 | 茅草頂平、薄、太淺，像一張毯子 | — |
| r2 | 改成六層，但看不出疊層；細草莖發黑 | 層與層加高低差、草莖改粗 |
| r3 | 疊層出來了；垂草像一排尖牙、屋面草束像黑刺 | 垂草改細而密、拿掉屋面草束、顏色加深 |
| r4 | 白天場景裡每層邊緣像麵包捲；垂草烘焙後變黑白冰柱 | 邊緣隆起壓低、不規則 |
| r5 | 草束減面後網格壞掉 | 改三角柱草莖，總面數低於預算不減面 |
| r6 | 草莖貼圖 69% 空白（自動攤 UV 的島比一個像素還小），所以又黑又亮 | 草莖改用規則格子 UV 烘焙，空白 0.1% |

## Unity 檢查（照 A1-UNITY 的做法）

- 在 Unity 6000.3.28f1 裡用 A1 的 `YunJing/A1Lit` 主角模式，以及 `A1SceneBuilder` 的燈光、調色、霧、陰影、SSAO 數值拍過。Blender 用同一組鏡頭和太陽方向再拍一次。
- 對照圖：`art/previews/a2-roadside-a/GD24/GD24_design_blender_unity_v001.jpg`（左設計圖 OV1，中間 Blender，右邊 Unity）。
- 七組材質都對到自己的貼圖。竹編格子、茅草層和垂草在 Unity 裡都看得到，尺寸和方向跟 Blender 一樣。
- 跟其他件一樣，Unity 的立面比 Blender 鮮豔約一倍，竹子和茅草偏黃。這是全隊共用的 A1Lit 調色，沒有改。
- 工具和其他八件的結果在 `art/a-1221-gd-roadside-props` 分支的 `art/source/a2-roadside-a/unity_check/`。

## 還沒做到／已知問題

- 正面看，六層茅草的邊緣還是稍嫌整齊，三視圖的草更蓬亂。
- 竹編牆的格子偏規則、偏小。
- 只放在空地上看過，還沒和 A2 真正的地形、樹、霧一起放進場景。

## 重建

`blender -b --factory-startup -P art/source/a2-roadside-a/build_gd24.py -- docs/standards/material-kit art/source/qingxi-yard-stone-a art/source/qingxi-yard-stone-a <輸出目錄> --force`

共用的 `qm_common.py`、`qs_common.py`、`look_v2.py` 用 `art/source/qingxi-yard-stone-a/` 裡的版本（`ct_mats.py` 沒改）。掃描貼圖請設 `YJ_POLYHAVEN` 指到放 brown_mud_02 的資料夾。
