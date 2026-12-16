#!/bin/sh
# Unity check of B's Qingxi yard pieces (QY01a …) without changing apps/game: copies QyYardsVerify.cs into the project for one batch run,
# then removes it, the temporary model copies and the URP settings the run switches on.
#   UNITY=<Unity.exe 6000.3.28f1> sh art/source/qingxi-yards-b/unity/run_unity_check.sh   (from the repo root)
# Results: art/previews/qingxi-yards-b/<ID>/unity/report.txt and renders; log in artifacts/unity-qy-yards.log.
set -e
U="${UNITY:?set UNITY to Unity.exe (6000.3.28f1)}";HERE=art/source/qingxi-yards-b/unity
ED=apps/game/Assets/YunJing/Editor;M=apps/game/Assets/YunJing/Models/QyYardsB
cleanup(){
  rm -f "$ED/QyYardsVerify.cs" "$ED/QyYardsVerify.cs.meta"; rm -rf "$M" "$M.meta"
  git checkout -- apps/game/Assets/WebGLTemplates.meta apps/game/ProjectSettings apps/game/Packages 2>/dev/null || true
}
trap cleanup EXIT
cp "$HERE/QyYardsVerify.cs" "$ED/"
mkdir -p artifacts
"$U" -batchmode -quit -projectPath apps/game -executeMethod YunJing.Editor.QyYardsVerify.Run -logFile artifacts/unity-qy-yards.log || true
grep -E "QY_VERIFY|QY (PASS|FAIL|INFO)|error CS" artifacts/unity-qy-yards.log || echo "no verify line, see artifacts/unity-qy-yards.log"
