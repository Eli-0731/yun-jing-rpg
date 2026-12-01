#!/bin/sh
# Unity check of C's A1 pavilion and cottage (PV01, VH06) without changing apps/game: copies A1CVerify.cs into the project for one batch
# run, then removes it, the temporary model copies and the URP settings the run switches on.
#   UNITY=<Unity.exe 6000.3.28f1> sh art/source/a1-pavilion-cottage-c/unity/run_unity_check.sh   (from the repo root)
# Results: art/previews/a1-pavilion-cottage-c/unity/report.txt and renders; log in artifacts/unity-a1c.log.
set -e
U="${UNITY:?set UNITY to Unity.exe (6000.3.28f1, the version main uses since #92)}";HERE=art/source/a1-pavilion-cottage-c/unity
ED=apps/game/Assets/YunJing/Editor;M=apps/game/Assets/YunJing/Models/A1C
cleanup(){
  rm -f "$ED/A1CVerify.cs" "$ED/A1CVerify.cs.meta"; rm -rf "$M" "$M.meta"
  git checkout -- apps/game/Assets/WebGLTemplates.meta apps/game/ProjectSettings/GraphicsSettings.asset apps/game/ProjectSettings/QualitySettings.asset apps/game/ProjectSettings/ShaderGraphSettings.asset 2>/dev/null || true
}
trap cleanup EXIT
cp "$HERE/A1CVerify.cs" "$ED/"
mkdir -p artifacts
"$U" -batchmode -quit -projectPath apps/game -executeMethod YunJing.Editor.A1CVerify.Run -logFile artifacts/unity-a1c.log || true
grep -E "A1C_VERIFY|error CS" artifacts/unity-a1c.log || echo "no verify line, see artifacts/unity-a1c.log"
