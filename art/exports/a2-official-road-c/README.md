| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-12-21/C-94h-eli.md（A2 村外官道） |
| ID | GD22（樣品） |
| 分支／PR | art/c-1221-gd-official-road ／ draft PR（樣品送審），編號見 `docs/registry/prs.md` |
| 版本 | v001 |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，14 項全部通過）／ Visually Verified（Blender、Unity 自己看過，還沒送審）／ In-game Verified：未驗（沒放進 A2 場景） |
| 素材來源 | 原創模型；三視圖和細部圖在 `art/references/GD22/`，選圖和取捨寫在 `prompt.txt`；材質用 ambientCG 的 CC0 掃描（見下） |
| 實際工時 | 約 2.2 小時（12-22 23:10 開分支，到 12-23 01:21，時鐘時間，含第二輪修改）；工作包估 22 小時 |

# A2 村外官道：GD22 四柱茶亭（樣品）

方形石台基、四根老方木柱、黑灰小瓦四坡頂；左右兩側各一張固定長木凳、一捲收起的竹簾；前後全開、中間留空。

**和工作包對照**
- 尺寸 7.131 × 5.969 × 4.391 m。工作包寫 6 × 5 × 4.5：我把 6 × 5 當成台基尺寸，屋簷照 T1 伸出台基外面。如果 6 × 5 是連屋簷都算進去的上限，請在審查時說，要縮。
- 茶桌和茶爐沒做。GD22 那一列寫由 Eli 做，00-說明 的分配表寫由 John 做，照分配表。
- 只有一款，沒有文字。

**怎麼做的**
- 屋架是真的搭起來的：大樑、短柱、桁條、脊桁、角樑、圓椽、望板、瓦，抬頭看得到。瓦一仰一覆、一片一片疊，大小一致，只有輕微歪斜。
- 五張 2048 圖集：石板地、台基石頭、木料、屋架、瓦。烘焙密度約 379／429／309／233 px/m，脊瓦 256 px/m。每張有 Albedo、Normal（OpenGL +Y）、ORM、MaskURP。
- 光沒有烘進貼圖。
- 草是 `Detail_Grass`，標準畫質可以關。

**用到的掃描（ambientCG，CC0，2K JPG）**

| 掃描 | 用在哪 |
|---|---|
| Wood062、TreeEnd002 | 柱、樑、椽、望板、長凳；木料端面 |
| Granite002B、Rock001 | 台基、地面、石墩、踏石 |
| Ground103 | 石縫的土、瓦底和脊的灰泥 |
| RoofingTiles001 | 瓦的明暗和顆粒（只取明暗，不取它的瓦形） |
| Bamboo002C、Rope001 | 竹簾、麻繩 |
| Moss001 | 柱腳、石縫、瓦上的青苔 |

掃描照片不進版本庫，放 `workspaces/tooling/textures/<名稱>/`。

**面數**（只供參考）

| | 三角面 | 物件 |
|---|---:|---:|
| LOD0 | 170,598 | 2 |
| LOD1 | 88,259（52%） | 2 |
| LOD2 | 26,187（15%） | 2 |
| 碰撞 | 168 | 1 |

LOD1、LOD2 的瓦是另外做的，不是自動減面；LOD2 一片瓦蓋兩排。

**檢查結果**
- Blender 驗收（含網格檢查）通過，結果在 `GD22_TeaPavilion/validation.json`。
- Unity 14 項全部通過：尺寸、原點、面數、物件數、材質、圖集、碰撞；地面 0.25 m、踏石 0.125 m；前後走得穿、頭上 2.7 m 內沒有東西、柱子擋得住人、長凳高 0.705 m（離亭內地面 0.455 m）、屋頂是實心的。結果在 `art/previews/a2-official-road-c/unity/report.txt`。
- `.glb`、`.fbx` 重新匯入 Blender，面數和材質數一樣。
- 沒有測手機效能，也沒有放進 A2 場景。

**放進場景時**
- 原點在台基底部中心，z = 0 是地面，正面朝 −Y（Unity −Z）。
- 貼圖匯入建議 `anisoLevel` 設 8，不然低角度看石板地會糊。
- 陰影用 A1 場景那組設定（250 m、四層、柔邊）檢查過，屋頂底下沒有漏光；專案預設的一層陰影沒有用最後這版驗過。

**第二輪修改（12-23）**
- 石板地和台基各用一張圖集，烘焙密度從 272 提高到 379 和 429 px/m，顏色貼圖再輕微銳化。
- 石縫原本是空的縫，斜光下全黑；現在縫裡填了泥土和青苔，填到接近石面。
- 竹簾放低 8 公分、加粗，改成淡稻草色；捲心兩端補了塞片，不會透光。
- 柱腳、石縫、台基側面的青苔加多。
- 樑、椽、望板的顏色調亮，煙燻減少；暗處的 AO 設了下限。
- 草：葉片法線朝上是給遊戲引擎用的，Blender 的 Cycles 會把這種面算成黑色；看圖工具改成先拿掉這組法線，匯出檔維持不變。

**已知不夠好的地方**
- 貼近到 1–2 公尺看，台基側面和石墩還是有點軟。
- 少數石縫在斜光下仍有一條細暗線。
- 屋頂底下在 Unity 裡只亮了一點，仍比 T1 暗；T1 的暖色反光要靠場景打光。
- 多了一個材質（5 個），因為石頭拆成兩張圖集。

**預覽圖**（`art/previews/a2-official-road-c/GD22_TeaPavilion/`）
- `GD22-vs-T1.jpg`、`GD22-vs-T2.jpg`：設計圖和模型並排。
- `GD22-vs-three-view.jpg`：三視圖和模型。
- `GD22-views.jpg`：各角度近照；簷角、仰看、竹簾三張調亮過，才看得到暗處。
- `GD22-before-after-unity.jpg`：第二輪修改前後，Unity 同角度。
- `GD22-lod0-vs-lod1-nodetail.jpg`：LOD0、LOD1（關掉 Detail）和 LOD2。

**重建**

```
blender -b --factory-startup -P art/source/a2-official-road-c/gd_export.py -- gd22
blender -b art/exports/a2-official-road-c/GD22_TeaPavilion/GD22_TeaPavilion.blend -P art/source/qingxi-interiors-c/validate_qn.py -- --qa <blender-asset-qa scripts>
UNITY=<Unity.exe 6000.3.28f1> sh art/source/a2-official-road-c/unity/run_unity_check.sh
```

用 Blender 4.5.3。

---

# A2 村外官道：GD02 岔路路牌、GD08 路邊告示板、GD34 路燈柱兩款

| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-12-21/C-94h-eli.md（A2 村外官道） |
| ID | GD02、GD08、GD34a、GD34b |
| 分支／PR | 還沒開 PR |
| 版本 | v001 |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，四件共 43 項全部通過）／ Visually Verified（Blender、Unity 自己看過，還沒送審）／ In-game Verified：未驗（沒放進 A2 場景） |
| 素材來源 | 原創模型；三視圖在 `art/references/GD02/`、`GD08/`、`GD34/`，選圖和取捨寫在各自的 `prompt.txt`；材質用 ambientCG 的 CC0 掃描（見下） |
| 實際工時 | 約 1.3 小時（12-23 23:42 到 12-24 00:58，時鐘時間）；工作包估 24 小時 |

工作包寫茶亭樣品先過審才做其他件。這四件是在 GD22 送審前先做的，木料、石頭、瓦都沿用 GD22 的材質；GD22 審查時如果改風格，這四件要跟著改。

**四件**

| 資料夾 | 樣子 |
|---|---|
| `GD02_ForkSignpost` | 一根老方木柱，兩塊箭頭木牌一左一右、一高一低。右邊刻水波（往溪邊），左邊刻山（往山上），沒有文字 |
| `GD08_NoticeBoard` | 兩根方柱、一面舊木板、小瓦頂；釘五張舊紙，大小、破法、捲角、水漬都不同，全部空白 |
| `GD34a_LampPost_Straight` | 直的方木柱，方橫木穿過柱子，一根彎的斜撐，鐵鉤 |
| `GD34b_LampPost_Leaning` | 去皮的圓樹幹，微彎、往一邊斜，細圓木橫臂用麻繩綁上去，分叉的樹枝當斜撐，鐵鉤 |

**和工作包對照**

| | 工作包（寬 × 深 × 高） | 實際 | 差在哪 |
|---|---|---|---|
| GD02 | 1.2 × 0.4 × 2.6 | 1.202 × 0.487 × 2.580 | 柱腳壓石凸出 |
| GD08 | 2 × 0.6 × 2.4 | 2.019 × 0.722 × 2.400 | 瓦頂本身約 0.6 深，多的是柱腳壓石和草 |
| GD34a | 0.8 × 0.3 × 3 | 0.848 × 0.467 × 3.003 | 柱腳壓石凸出 |
| GD34b | 0.8 × 0.3 × 3 | 0.849 × 0.584 × 2.997 | 柱子斜，加上柱腳壓石 |

- **告示板沒有設計圖可以對。** 工作包寫參考 T1，但 T1 和其他設計圖都沒有畫到告示板。外形照工作包文字和三視圖，木頭和瓦照同一張 T1 裡的茶亭。
- **路牌：** S1 只看得到一塊牌，兩塊牌和刻紋照工作包文字。
- **燈籠沒做。** 工作包寫沿用 LT01，但庫裡的 LT01 是石燈籠。庫裡最接近設計圖的紅紙燈籠是 `LF02a_Lantern_Red`（`art/exports/codex-a1-v1/life/`），掛鉤的高度和離柱距離照它留；它比 S1 畫的圓、也小一點。V2 畫的是有頂的方燈籠，庫裡沒有。請審查時確認要掛哪一種。
- **V1 的燈柱沒有照做。** V1 的紅燈籠直接坐在柱頂，沒有橫臂；兩款照 S1 和 V2 的掛法做。

**掛燈籠**
- 兩款燈柱的根物件底下都有一個空物件 `Socket_Lantern`，把 LF02a 的原點放上去就掛在鉤子上。FBX、GLB 都有。
- 位置（Unity，公尺）：a 是 (−0.470, 2.549, 0)，b 是 (−0.485, 2.485, −0.081)。
- 預覽圖裡的紅燈籠只是示意，不在交付檔裡。

**面數和貼圖**（面數只供參考）

| | LOD0 | LOD1 | LOD2 | 碰撞 | 材質 | 烘焙密度 px/m |
|---|---:|---:|---:|---:|---:|---|
| GD02 | 10,578 | 5,288（50%） | 1,586（15%） | 24 | 1 | 1,115 |
| GD08 | 37,776 | 18,888（50%） | 6,348（17%） | 48 | 2 | 板和紙 870、柱架和瓦 597 |
| GD34a | 7,756 | 3,878（50%） | 1,163（15%） | 24 | 1 | 1,233 |
| GD34b | 18,628 | 9,314（50%） | 2,793（15%） | 48 | 1 | 1,086 |

- 每個材質一張 2048 圖集，有 Albedo、Normal（OpenGL +Y）、ORM、MaskURP。光沒有烘進貼圖。
- 告示板 LOD2 的瓦是把每片瓦的弧面合併成三段，不是自動減面，所以遠看還是圓的。
- 草是 `Detail_Grass`，標準畫質可以關。

**用到的掃描（ambientCG，CC0，2K JPG）**

| 掃描 | 用在哪 |
|---|---|
| Wood062、TreeEnd002 | 木柱、木牌、木板、橫臂；木料端面 |
| Granite002B、Rock001 | 柱腳壓石 |
| Ground103 | 柱腳的土、屋脊的灰泥 |
| RoofingTiles001 | 瓦的明暗和顆粒 |
| Paper001 | 舊紙 |
| Rope001 | 麻繩 |
| Metal052C | 鐵鉤、鐵釘 |
| Moss001 | 柱腳、壓石、瓦上的青苔 |

**檢查結果**
- Blender 驗收（含網格檢查）四件都通過，結果在各資料夾的 `validation.json`。
- Unity 四件共 43 項全部通過：尺寸、原點、面數、物件數、材質、圖集、碰撞；柱子擋得住人；木牌、橫臂底下走得過去；告示板的板面和瓦頂是實心的；`Socket_Lantern` 的位置、方向、比例正確。結果在 `art/previews/a2-official-road-c/unity/report.txt`（同一份報告也有 GD22）。
- 沒有測手機效能，也沒有放進 A2 場景。

**改了幾輪**
- 路牌、燈柱：圓木原本有假的直溝，削平；麻繩改成貼著樹幹繞；木頭加了乾裂和節疤。
- 告示板：紙離板 7 毫米，木板不會穿出來；板條換三種木色並留縫；釘子都碰到木板。
- 告示板在 Unity 裡低角度看，屋脊的蓋瓦底下會透出天空：蓋瓦補了內面，底下墊灰泥，山尖的空隙填到望板。
- 各件資料夾裡的 `*-first-vs-final.jpg` 是第一輪和定稿的對照。

**已知不夠好的地方**
- 告示板的柱架和瓦密度比板面低，貼到 1 公尺內看木紋會軟。
- 壓石的顆粒偏細，近看像粗砂岩。
- GD34b 斜撐的樹枝比三視圖細。

**放進場景時**
- 原點在柱腳（告示板在兩柱中間），z = 0 是地面，正面朝 −Y（Unity −Z）；燈柱的橫臂伸向 −X，要換邊就轉 180 度。

**預覽圖**（`art/previews/a2-official-road-c/<資料夾>/`）
- `GD02-vs-S1.jpg`、`GD34a-vs-S1.jpg`、`GD34b-vs-V2.jpg`：設計圖和模型並排。告示板沒有設計圖，只有三視圖對照。
- `*-vs-three-view.jpg`、`*-views.jpg`、`*-first-vs-final.jpg`、`*-lod0-lod1-lod2-nodetail.jpg`。
- Unity 眼高畫面在 `unity/<資料夾>/`，四件合圖是 `GD02-GD08-GD34-unity.jpg`。

**重建**

```
blender -b --factory-startup -P art/source/a2-official-road-c/gd_export.py -- gd02      # gd08、gd34a、gd34b
blender -b art/exports/a2-official-road-c/<資料夾>/<資料夾>.blend -P art/source/qingxi-interiors-c/validate_qn.py -- --qa <blender-asset-qa scripts>
UNITY=<Unity.exe 6000.3.28f1> sh art/source/a2-official-road-c/unity/run_unity_check.sh
```

用 Blender 4.5.3。

---

# A2 村外官道：GD23 梯田農舍（大）

| 項目 | 內容 |
|---|---|
| 誰做的 | C（Eli-0731） |
| 工作包 | docs/execution/2026-12-21/C-94h-eli.md（A2 村外官道） |
| ID | GD23 |
| 分支／PR | 還沒開 PR |
| 版本 | v001 |
| 狀態 | Exported ／ Imported（Unity 6000.3.28f1 獨立匯入檢查，18 項全部通過）／ Visually Verified（Blender、Unity 自己看過，還沒送審）／ In-game Verified：未驗（沒放進 A2 場景） |
| 素材來源 | 原創模型；三視圖和細部圖在 `art/references/GD23/`，選圖和取捨寫在 `prompt.txt`；材質用 ambientCG、Poly Haven 的 CC0 掃描（見下） |
| 實際工時 | 約 2.7 小時（12-24 03:30 到 05:35、06:35 到 07:15，時鐘時間）；工作包估 16 小時 |

夯土牆、稻草四坡頂的小田舍：一扇板門、一扇直欄小窗，前簷用三根圓木柱撐成前廊，廊下一排三個竹曬架，右前屋角一塊圓石墊放水缸。

工作包寫茶亭樣品先過審才做其他件。這件是在 GD22 送審前先做的，木料和石頭沿用 GD22 的材質；GD22 審查時如果改風格，這件要跟著改。

**和工作包對照**
- **尺寸：** 7.916 × 4.942 × 4.389 m，在上限 8 × 5 × 4.5 以內。
- **設計圖和文字不一樣：** F1 那一戶畫的是瓦頂和淺色石灰牆，工作包文字寫夯土牆、茅草頂。材質照文字；外形、小窗、板門、斜的曬架照 F1，牆上留了幾塊剝落的舊白灰。
- **前廊是我加的：** 工作包只寫「前簷下一排竹曬架」。屋簷要遮得住曬架，所以前坡伸長，加了三根柱子。
- **門、窗都關著，屋裡是空的。** 不能進去。
- **水缸不含在內。** 掛點是 `Socket_WaterVat`，Unity 位置 (3.57, 0.13, −1.60)，在簷口滴水的正下方。預覽圖裡放的是 QN 的 `QN04c_Vat_A`，只是示意。
- F1 裡的稻草堆、雞籠、柴堆、曬衣架沒有做，工作包寫沿用別件。

**怎麼做的**
- 稻草頂約 2,800 束稻草，一排一排從簷口往上疊，轉角跟著坡面轉。每束的草尖都是分開的。所有稻草共用 36 束烘焙好的，分成舊灰、半新、金黃、長青苔、簷口潮濕五種。
- 簷下看得到圓椽、竹條和稻草底面。
- 牆是一層 37 公分的夯層，層縫上方有剝落；有插竿洞、土裡的石子和碎草、窗角一道裂縫、牆腳潮痕和青苔。
- 七張 2048 圖集：前牆、側牆、背牆、石頭和地、木料、竹、稻草。每張有 Albedo、Normal（OpenGL +Y）、ORM、MaskURP。光沒有烘進貼圖。
- 烘焙密度（px/m）：前牆 483、側牆 508、背牆 475、石頭和地 280、木料 422、竹 944、稻草 690。
- 草是 `Detail_Grass`，標準畫質可以關。

**用到的掃描（CC0，2K JPG）**

| 掃描 | 來源 | 用在哪 |
|---|---|---|
| clay_plaster | Poly Haven | 夯土牆的凹凸和明暗 |
| thatch_roof_angled | Poly Haven | 稻草 |
| Ground103 | ambientCG | 牆裡的石子和土、前廊的泥地、石縫 |
| Plaster007 | ambientCG | 剝落的白灰 |
| Wood062、TreeEnd002 | ambientCG | 柱、樑、椽、門窗；木料端面 |
| Granite002B、Rock001 | ambientCG | 石腳、柱腳石、踏石、水缸墊石 |
| Bamboo002C、Rope001 | ambientCG | 竹竿、竹簾；草繩 |
| Moss001 | ambientCG | 牆腳、石頭、稻草上的青苔 |

掃描照片不進版本庫，放 `workspaces/tooling/textures/<名稱>/`。

**面數**（只供參考）

| | 三角面 | 物件 |
|---|---:|---:|
| LOD0 | 184,227 | 2 |
| LOD1 | 99,831（54%） | 2 |
| LOD2 | 33,595（18%） | 2 |
| 碰撞 | 156 | 1 |

LOD1、LOD2 的稻草是另外做的，不是自動減面。面數比茶亭多約 8%，約一半是稻草。

**檢查結果**
- Blender 驗收（含網格檢查）通過，結果在 `GD23_TerraceFarmhouse/validation.json`。
- Unity 18 項全部通過：尺寸、原點、面數、物件數、材質、圖集、碰撞；牆、門、柱子、曬架擋得住人；前廊從門前走得過去；簷下淨高 2.30 m；踏石高 0.14 m；屋頂是實心的；`Socket_WaterVat` 的位置、方向、比例正確。結果在 `art/previews/a2-official-road-c/unity/report.txt`。
- 沒有測手機效能，也沒有放進 A2 場景。

**改了幾輪**
- 第一輪：稻草像木片、屋脊像一根木頭、牆太平。稻草改成一根根收尖的草梢，屋脊改成真的草捲，牆加了夯層的剝落和凹凸。
- 第二、三輪：簷角補滿稻草；白灰改成從屋簷往下、邊緣破碎的剝落；石子不再像圓點。
- 第四、五輪：土色調亮，牆腳加潮痕和青苔；曬架分開，不再互相穿插；深度縮到 5 公尺以內。
- 稻草之間有上千處貼得太近、會閃爍，現在產生模型時會自動錯開，檢查結果是 0 處。
- 在 Unity 裡，門縫和窗邊會透出後面的天空：補了深色擋板。背光的屋頂幾乎全黑：減輕了稻草貼圖的 AO。
- 定稿後又修一輪：側牆和背牆原本擠在一張圖集（303 px/m），拆成兩張；補上從屋簷往下掛的舊白灰；前廊裡淋不到雨的土調淺，AO 減輕；屋脊草繩從 2.5 公分加粗到 3.7 公分；插竿洞的邊緣改成崩碎的；稻草每束從 10 根草梢減為 8 根，少約兩萬面。

**已知不夠好的地方**
- 石腳和前廊泥地的密度只有 280 px/m，貼到 1–2 公尺看會軟。
- 前廊裡的牆調亮過，但大半仍在屋簷的影子裡，比 F1 暗，要靠場景打光。
- LOD2 的簷口草梢比較粗，近看像鋸齒；正常的切換距離下看不出來，場景裡還沒驗。
- 屋頂底下沒有內部屋架，只有前廊和屋簷下看得到的部分。

**放進場景時**
- 原點在屋頂投影的中心，z = 0 是地面，正面朝 −Y（Unity −Z）。
- 前廊的泥地比地面高約 5 公分，邊緣貼到地面；地形不平時要先整平。

**預覽圖**（`art/previews/a2-official-road-c/GD23_TerraceFarmhouse/`）
- `GD23-vs-F1.jpg`：設計圖和模型並排。
- `GD23-vs-three-view.jpg`、`GD23-vs-details.jpg`：三視圖、細部圖和模型。
- `GD23-views.jpg`：各角度近照。
- `GD23-first-vs-final.jpg`：第一輪和定稿。
- `GD23-lod0-lod1-lod2-nodetail.jpg`：三層 LOD。
- Unity 眼高畫面在 `unity/GD23_TerraceFarmhouse/`，合圖是 `GD23-unity.jpg`。

**重建**

```
blender -b --factory-startup -P art/source/a2-official-road-c/gd_export.py -- gd23
blender -b art/exports/a2-official-road-c/GD23_TerraceFarmhouse/GD23_TerraceFarmhouse.blend -P art/source/qingxi-interiors-c/validate_qn.py -- --qa <blender-asset-qa scripts>
UNITY=<Unity.exe 6000.3.28f1> sh art/source/a2-official-road-c/unity/run_unity_check.sh
```

用 Blender 4.5.3。
