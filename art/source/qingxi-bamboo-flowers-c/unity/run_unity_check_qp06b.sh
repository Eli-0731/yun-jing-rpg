#!/bin/sh
# Unity check of C's training posts (QP06b) without changing apps/game: copies QPPostVerify.cs into the project for one batch run, then
# removes it, the temporary model copies and the URP settings the run switches on.
#   UNITY=<Unity.exe 6000.3.28f1> sh art/source/qingxi-bamboo-flowers-c/unity/run_unity_check_qp06b.sh   (from the repo root)
# Results: art/previews/qingxi-bamboo-flowers-c/QP06b/unity/report.txt and renders; log in artifacts/unity-qpp.log.
set -e
U="${UNITY:?set UNITY to Unity.exe (6000.3.28f1, the version main uses since #92)}";HERE=art/source/qingxi-bamboo-flowers-c/unity
ED=apps/game/Assets/YunJing/Editor;M=apps/game/Assets/YunJing/Models/QPP
cleanup(){
  rm -f "$ED/QPPostVerify.cs" "$ED/QPPostVerify.cs.meta"; rm -rf "$M" "$M.meta"
  git checkout -- apps/game/Assets/WebGLTemplates.meta apps/game/ProjectSettings/GraphicsSettings.asset apps/game/ProjectSettings/QualitySettings.asset apps/game/ProjectSettings/ShaderGraphSettings.asset 2>/dev/null || true
}
trap cleanup EXIT
cp "$HERE/QPPostVerify.cs" "$ED/"
mkdir -p artifacts
"$U" -batchmode -quit -projectPath apps/game -executeMethod YunJing.Editor.QPPostVerify.Run -logFile artifacts/unity-qpp.log || true
grep -E "QPP_VERIFY|error CS" artifacts/unity-qpp.log || echo "no verify line, see artifacts/unity-qpp.log"
