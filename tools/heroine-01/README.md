# HEROINE-01 主角（遊戲可操作版）

| 項目 | 內容 |
|---|---|
| 誰做的 | 核心組（z1nnz） |
| 工作包 | 無（核心組自訂，2026-12-22 ～ 12-25） |
| ID | HEROINE-01 |
| 分支／PR | `game/core-1225-heroine-01` |
| 版本 | v29（頭 v25 組合、動作 12/25） |
| 狀態 | 試做版：可操作，尚未接進正式場景 |
| 素材來源 | 設計圖：Heroine-01 原設計。模型：Tripo 付費方案依設計圖生成，再於 Blender 拆件、改骨架、改材質。動作：自己寫的 Blender 程式產生，姿勢參考市售遊戲的公開影片，沒有使用任何遊戲的檔案 |

![預覽](preview.jpg)

## 檔案在哪裡

| 內容 | 資料夾 |
|---|---|
| 模型、動作、貼圖、材質、prefab、動作控制器 | `apps/game/Assets/YunJing/Characters/Heroine01/` |
| 控制器、鏡頭、布料、表情、特效、練習靶 | `apps/game/Assets/YunJing/Runtime/Player/` |
| 著色器（皮膚布料、頭髮、薄紗、殘影、刀光冰晶） | `apps/game/Assets/YunJing/Shaders/Hero*.shader`、`SlashTrail.shader` |
| 建置程式（匯入、做 prefab、拍片、存試玩場景） | `apps/game/Assets/YunJing/Editor/HeroineTrialBuilder.cs` |
| 動作原始程式（Blender） | `tools/heroine-01/motion/` |

## 操作

| 按鍵 | 動作 |
|---|---|
| WASD／Shift／Ctrl | 跑／閃避、疾跑／切換走路 |
| 滑鼠左鍵 | 六刀連打；跑步中為衝刺斬；空中為下落攻擊 |
| E／Q／R／F | 技能／大招／重擊／格擋（格擋中按左鍵反擊） |
| 空白鍵 | 跳；空中再按為二段跳；下落時按住為滑翔 |
| X／C／1～6 | 拔劍收劍／打坐／表情動作 |

## 使用前要知道

- 建置程式和 `motion/` 裡的路徑寫死在核心組電腦（`D:/chengtian/...`），其他電腦要先改路徑才能重新產生；直接使用 prefab 不受影響。
- Blender 原檔、匯出前的 FBX 中間檔不在這個 PR。
- `HeroineAudio.cs` 目前停用，沒有附聲音檔。
- 試玩場景 `Generated/A1_HeroineTrial.unity` 由建置程式產生，不進版本庫；它需要 A1 村子場景。

## 已知缺項

- 沒有手機精簡版：頭部約 45 萬面，遠近版本還沒做。
- 踩進溪水沒有水花；髮飾偏白，缺少設計圖的銀色金屬感。
- 試玩版在 RTX 5070 Ti、2560×1440 約 45～60 幀（含 A1 村子）。
