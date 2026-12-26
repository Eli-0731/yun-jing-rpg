# run9.sh <名稱> <鏡頭,鏡頭> [其他參數]
cd "D:/chengtian/4-素材與快取/a1-scene"; N=$1; C=$2; shift 2; mkdir -p ../a2-plan/scene/$N; python bl.py ../a2-plan/scene/$N/l.log -b --factory-startup -P ../a2-plan/a2_v9.py -- out=$N only=$C "$@" >/dev/null; grep -a "Error\|line [0-9]*, in\|MISSING" ../a2-plan/scene/$N/l.log | tail -6; grep -a "^A2S" ../a2-plan/scene/$N/l.log | tail -${T:-14}
