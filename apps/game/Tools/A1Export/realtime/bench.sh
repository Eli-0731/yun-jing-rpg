# 用法：bash bench.sh <名稱>（只建置；執行用 benchrun.sh）
cd "/d/chengtian/1-進行中/unity63-main/apps/game"; L="D:/chengtian/4-素材與快取/a1-scene/zones/bench_$1.log"
"/c/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe" -batchmode -projectPath . -executeMethod YunJing.Editor.A1BenchBuilder.Build -quit -logFile "$L"; echo BUILD $?; grep -a "error CS\|A1_BENCH_BUILD\|Shader error" "$L" | sort | uniq -c | head -8 | cut -c1-250
[ -f "/d/chengtian/1-進行中/a1bench/A1Bench.exe" ] || exit 1
