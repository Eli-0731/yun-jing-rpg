# as.sh <名稱> [shot]：做一件新加的東西、拍照
cd "D:/chengtian/4-素材與快取/a1-scene"; python bl.py ../a2-plan/adds/$1.log -b --factory-startup -P ../a2-plan/adds/$1.py -- "${@:2}" >/dev/null; grep -a "^HK\|Error\|line [0-9]*, in" ../a2-plan/adds/$1.log | cut -c1-260 | tail -8
