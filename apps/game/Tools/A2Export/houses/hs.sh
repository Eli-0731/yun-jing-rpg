# hs.sh <腳本> [shot]：蓋一棟、拍照
cd "D:/chengtian/4-素材與快取/a1-scene"; python bl.py ../a2-plan/houses/$1.log -b --factory-startup -P ../a2-plan/houses/$1.py -- "${@:2}" >/dev/null; grep -a "^HK\|Error\|line [0-9]*, in" ../a2-plan/houses/$1.log | cut -c1-260 | tail -8
