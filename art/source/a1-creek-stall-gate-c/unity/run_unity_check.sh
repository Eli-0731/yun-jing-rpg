#!/bin/sh
# Unity check of C's A1 batch B (DK01, MS04, GT01) without changing apps/game: copies A1CBVerify.cs into the project for one batch
# run, then removes it, the temporary model copies and the URP settings the run switches on.
#   UNITY=<Unity.exe 6000.3.28f1> sh art/source/a1-creek-stall-gate-c/unity/run_unity_check.sh   (from the repo root)
# Results: art/previews/a1-creek-stall-gate-c/unity/report.txt and renders; log in artifacts/unity-a1cb.log.
set -e
U="${UNITY:?set UNITY to Unity.exe (6000.3.28f1, the version main uses since #92)}";HERE=art/source/a1-creek-stall-gate-c/unity
ED=apps/game/Assets/YunJing/Editor;M=apps/game/Assets/YunJing/Models/A1CB
cleanup(){
  rm -f "$ED/A1CBVerify.cs" "$ED/A1CBVerify.cs.meta"; rm -rf "$M" "$M.meta"
  git checkout -- apps/game/Assets/WebGLTemplates.meta apps/game/ProjectSettings/GraphicsSettings.asset apps/game/ProjectSettings/QualitySettings.asset apps/game/ProjectSettings/ShaderGraphSettings.asset 2>/dev/null || true
}
trap cleanup EXIT
cp "$HERE/A1CBVerify.cs" "$ED/"
mkdir -p artifacts
"$U" -batchmode -quit -projectPath apps/game -executeMethod YunJing.Editor.A1CBVerify.Run -logFile artifacts/unity-a1cb.log || true
grep -E "A1CB_VERIFY|error CS" artifacts/unity-a1cb.log || echo "no verify line, see artifacts/unity-a1cb.log"
