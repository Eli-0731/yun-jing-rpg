# 用法：bash benchrun.sh <名稱> "<設定>"   只執行、不重建
D="D:/chengtian/1-進行中/a1bench"; timeout 900 "/d/chengtian/1-進行中/a1bench/A1Bench.exe" -screen-width 2560 -screen-height 1440 -screen-fullscreen 0 -popupwindow -a1bench "$D/$1" -a1cfg "${2:-x=0}" -logFile "$D/$1.log" >/dev/null; echo "RUN $1 $?"; tail -1 "$D/$1/bench.txt"
