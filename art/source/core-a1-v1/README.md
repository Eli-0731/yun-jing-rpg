# core-a1-v1：青溪村（A1）核心組模型母稿與組裝腳本

| 欄位 | 內容 |
|---|---|
| 誰做的 | 核心組（z1nnz） |
| 工作包 | 12/01 A1 核心組清單、12/14 新區域、12/15 核心組接手的難件 |
| ID | ST01–ST13 故事地點；ZN01–ZN19（含 QR01–QR05、QR09、QR11、QR12、QS04、QP01–QP03、QB02、SM01） |
| 分支／PR | `art/core-1217-a1-models` |
| 版本 | 每件最新版（檔名上的 vNNN） |
| 狀態 | 母稿 + 腳本已進 Git；FBX／GLB 烘焙匯出在下一個 PR（`art/exports/core-a1-v1/`） |
| 素材來源 | 程序材質 `docs/standards/material-kit/ct_mats.py`；掃描貼圖 Poly Haven、ambientCG（CC0，不放進 repo） |

## 內容

- `blend/`：每件模型的最新 .blend 母稿（30 件）。
- `story/<ID>/*.py`：故事地點的建模腳本。
- `zones/zn*.py`：區域物件的建模腳本；`zones/village_zones.py` 把它們擺進村子並出對照圖。
- `a1_village.py`、`village_*.py`、`qx_house_*.py`、`a1_plan.py`：村子本體（地形、路、房屋、田、水）的組裝腳本。
- `annex/`：附屬小屋、院牆、新稻田的配置；`placement/`：房屋最終位置、區域位置、品質分級資料。

## 整個村子的 .blend 為什麼不在這裡

`A1_village_l16.blend` 單檔 2.79 GB（已壓縮），超過 GitHub LFS 單檔 2 GB 上限。
要重建：依序跑 `a1_village.py` → `village_story.py` → `zones/village_zones.py`（見各腳本開頭的用法）。
腳本裡的路徑目前寫死在 `D:/chengtian/4-素材與快取/a1-scene/`，掃描貼圖在 `D:/chengtian/tooling/textures/`。
