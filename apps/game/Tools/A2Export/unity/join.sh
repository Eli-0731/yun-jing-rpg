# join.sh <方法>：A1＋A2 合併工具
G="D:/chengtian/1-進行中/unity63-main/apps/game"; L="D:/chengtian/4-素材與快取/a2-plan/unity/join.log"; cd "$G"; "/c/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe" -batchmode -projectPath "$G" -executeMethod YunJing.Editor.A12Join.$1 -quit -logFile "$L"; echo JOIN $?; grep -a "error CS\|Exception\|^A12" "$L" | sort -u | cut -c1-260 | head -20
