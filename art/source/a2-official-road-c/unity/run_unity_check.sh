#!/bin/sh
# Unity check of C's 12/21 A2 official-road pieces without changing apps/game: copies GDVerify.cs into the project for one batch run, then
# removes it, the temporary model copies and the URP settings the run switches on.
#   UNITY=<Unity.exe 6000.3.28f1> sh art/source/a2-official-road-c/unity/run_unity_check.sh   (from the repo root)
# Results: art/previews/a2-official-road-c/unity/report.txt and renders; log in artifacts/unity-gdc.log.
set -e
U="${UNITY:?set UNITY to Unity.exe (6000.3.28f1, the version main uses since #92)}";HERE=art/source/a2-official-road-c/unity
ED=apps/game/Assets/YunJing/Editor;M=apps/game/Assets/YunJing/Models/GDC
cleanup(){
  rm -f "$ED/GDVerify.cs" "$ED/GDVerify.cs.meta"; rm -rf "$M" "$M.meta"
  git checkout -- apps/game/Assets/WebGLTemplates.meta apps/game/ProjectSettings/GraphicsSettings.asset apps/game/ProjectSettings/QualitySettings.asset apps/game/ProjectSettings/ShaderGraphSettings.asset 2>/dev/null || true
}
trap cleanup EXIT
cp "$HERE/GDVerify.cs" "$ED/"
mkdir -p artifacts
"$U" -batchmode -quit -projectPath apps/game -executeMethod YunJing.Editor.GDVerify.Run -logFile artifacts/unity-gdc.log || true
grep -E "GDC_VERIFY|error CS" artifacts/unity-gdc.log || echo "no verify line, see artifacts/unity-gdc.log"
