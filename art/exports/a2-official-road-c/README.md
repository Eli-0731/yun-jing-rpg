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
