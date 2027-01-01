# kit：建模工具

從同一位作者（joshsu54）的院子包複製過來，讓 A2 官道包可以單獨重建，不用等院子包合併。

| 檔案 | 來源 | 內容 |
|---|---|---|
| `qy_common.py` | `art/source/qingxi-yards-b/` | 材質、看圖、烘焙、LOD、碰撞、匯出（這裡只改了專案路徑和輸出資料夾） |
| `qy03_parts.py`、`tool_parts.py`、`bamboo_parts.py`、`shrine_parts.py`、`jar_parts.py`、`roof_parts.py`、`stove_parts.py` | 同上 | 木料、繩子、鐵件、竹子、石塊、陶缸、瓦頂 |
| `clay_sdf.py` | `art/source/qingxi-topup-b/` | 距離場雕刻（石碑、石樁用） |

GD21 馬棚用的是舊一版的 `../gd_common.py`，不受影響。
