# 用法：bash ub.sh <名稱>
cd "/d/chengtian/1-進行中/unity63-main/apps/game"; L="D:/chengtian/4-素材與快取/a1-scene/zones/unity_$1.log"
"/c/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe" -batchmode -projectPath . -executeMethod YunJing.Editor.A1SceneBuilder.BuildAndCapture -quit -logFile "$L"; echo EXIT $?; grep -a "error CS\|Shader error\|A1 missing\|Exception\|A1_BUILT\|A1 no mesh" "$L" | sort | uniq -c | head -12 | cut -c1-260
cd "D:/chengtian/4-素材與快取/a1-scene/zones"; python bigsheet.py $1 H1,H2,H3,N1,P1,P2,P3,P4,K1,K2,X1,X2,E1,E3,OV1 ${2:-D:/chengtian/1-進行中/a1cap_v2prev} | tail -1; python regs.py
