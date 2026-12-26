# play.sh：更新材質 → 主角進場 → 打包 → 用虛擬鍵盤滑鼠測一輪
Q="D:/chengtian/4-素材與快取/a2-plan/unity"; bash "$Q/ub.sh" Look L1 | grep "error\|UNITY"; bash "$Q/hero.sh" | grep "HERO\|error"; bash "$Q/ub.sh" BuildGame | grep "game\|error\|UNITY"; H="D:/chengtian/1-進行中/a2-play"; mkdir -p "$H/test"
timeout 300 "/d/chengtian/1-進行中/a2-play/A2Play.exe" -screen-width 2560 -screen-height 1440 -screen-fullscreen 0 -popupwindow -herotest "$H/test" -logFile "$H/play.log"; echo RUN $?; cut -c1-200 "$H/test/hero.txt"; grep -a "Exception\|Error" "$H/play.log" | sort | uniq -c | head -5
