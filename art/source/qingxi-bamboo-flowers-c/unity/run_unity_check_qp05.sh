#!/bin/sh
# Unity check of C's 12/04 wood pieces (woodshed QP05) without changing apps/game: copies QPWoodVerify.cs into the project for one batch run, then
# removes it, the temporary model copies and the URP settings the run switches on.
#   UNITY=<Unity.exe 6000.3.28f1> sh art/source/qingxi-bamboo-flowers-c/unity/run_unity_check_qp05.sh   (from the repo root)
# Results: art/previews/qingxi-bamboo-flowers-c/QP05/unity/report.txt and renders; log in artifacts/unity-qpw.log.
set -e
U="${UNITY:?set UNITY to Unity.exe (6000.3.28f1, the version main uses since #92)}";HERE=art/source/qingxi-bamboo-flowers-c/unity
ED=apps/game/Assets/YunJing/Editor;M=apps/game/Assets/YunJing/Models/QPW
cleanup(){
  rm -f "$ED/QPWoodVerify.cs" "$ED/QPWoodVerify.cs.meta"; rm -rf "$M" "$M.meta"
  git checkout -- apps/game/Assets/WebGLTemplates.meta apps/game/ProjectSettings/GraphicsSettings.asset apps/game/ProjectSettings/QualitySettings.asset apps/game/ProjectSettings/ShaderGraphSettings.asset 2>/dev/null || true
}
trap cleanup EXIT
cp "$HERE/QPWoodVerify.cs" "$ED/"
mkdir -p artifacts
"$U" -batchmode -quit -projectPath apps/game -executeMethod YunJing.Editor.QPWoodVerify.Run -logFile artifacts/unity-qpw.log || true
grep -E "QPW_VERIFY|error CS" artifacts/unity-qpw.log || echo "no verify line, see artifacts/unity-qpw.log"
