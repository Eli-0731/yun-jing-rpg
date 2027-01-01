# reach.sh：檢查村子哪裡走得到、哪裡走不進去
G="D:/chengtian/1-進行中/unity63-main/apps/game"; L="D:/chengtian/4-素材與快取/a2-plan/unity/water.log"; cd "$G"; "/c/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe" -batchmode -projectPath "$G" -executeMethod YunJing.Editor.A12Reach.Water -quit -logFile "$L"; echo REACH $?; grep -a "error CS\|Exception\|^A12" "$L" | sort -u | cut -c1-300 | head; 
