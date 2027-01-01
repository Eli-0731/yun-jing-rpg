# rc.sh <名稱> <鏡頭> [參數]：建場景＋對照圖（失敗就停）
cd "D:/chengtian/4-素材與快取/a2-plan"; rm -f scene/$1/*.png; bash run9.sh "$@"; F=${2%%,*}; [ -f scene/$1/$F.png ] && python cmp.py scene/$1/cmp.jpg $2 ${PREV:+$PREV,}$1 ${W:-800} || { echo FAILED; exit 1; }
