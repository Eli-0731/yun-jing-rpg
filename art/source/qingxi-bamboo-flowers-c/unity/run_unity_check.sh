#!/bin/sh
# Unity check of C's 12/04 batch one (bamboo fences QP04a/b/c, field stakes QP07) without changing apps/game: copies QPVerify.cs into the project for one batch run, then
# removes it, the temporary model copies and the URP settings the run switches on.
#   UNITY=<Unity.exe 6000.3.28f1> sh art/source/qingxi-bamboo-flowers-c/unity/run_unity_check.sh   (from the repo root)
# Results: art/previews/qingxi-bamboo-flowers-c/unity/report.txt and renders; log in artifacts/unity-qpc.log.
set -e
U="${UNITY:?set UNITY to Unity.exe (6000.3.28f1, the version main uses since #92)}";HERE=art/source/qingxi-bamboo-flowers-c/unity
ED=apps/game/Assets/YunJing/Editor;M=apps/game/Assets/YunJing/Models/QPC
cleanup(){
  rm -f "$ED/QPVerify.cs" "$ED/QPVerify.cs.meta"; rm -rf "$M" "$M.meta"
  git checkout -- apps/game/Assets/WebGLTemplates.meta apps/game/ProjectSettings/GraphicsSettings.asset apps/game/ProjectSettings/QualitySettings.asset apps/game/ProjectSettings/ShaderGraphSettings.asset 2>/dev/null || true
}
trap cleanup EXIT
cp "$HERE/QPVerify.cs" "$ED/"
mkdir -p artifacts
"$U" -batchmode -quit -projectPath apps/game -executeMethod YunJing.Editor.QPVerify.Run -logFile artifacts/unity-qpc.log || true
grep -E "QPC_VERIFY|error CS" artifacts/unity-qpc.log || echo "no verify line, see artifacts/unity-qpc.log"
