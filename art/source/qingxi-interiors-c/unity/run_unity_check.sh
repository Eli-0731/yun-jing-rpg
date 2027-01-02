#!/bin/sh
# Unity check of C's 12/07 QN pieces (pharmacy, tea house, pottery shop, grocery, empty house) without changing apps/game: copies QNVerify.cs into the project for one batch run, then
# removes it, the temporary model copies and the URP settings the run switches on.
#   UNITY=<Unity.exe 6000.3.28f1> sh art/source/qingxi-interiors-c/unity/run_unity_check.sh   (from the repo root)
# QNC_SHOTS=QN05,QN06,QN07 (optional): pictures of these pieces only; every piece is checked either way.
# Results: art/previews/qingxi-interiors-c/unity/report.txt and renders; log in artifacts/unity-qnc.log.
set -e
U="${UNITY:?set UNITY to Unity.exe (6000.3.28f1, the version main uses since #92)}";HERE=art/source/qingxi-interiors-c/unity
ED=apps/game/Assets/YunJing/Editor;M=apps/game/Assets/YunJing/Models/QNC
cleanup(){
  rm -f "$ED/QNVerify.cs" "$ED/QNVerify.cs.meta"; rm -rf "$M" "$M.meta"
  git checkout -- apps/game/Assets/WebGLTemplates.meta apps/game/ProjectSettings/GraphicsSettings.asset apps/game/ProjectSettings/QualitySettings.asset apps/game/ProjectSettings/ShaderGraphSettings.asset 2>/dev/null || true
}
trap cleanup EXIT
cp "$HERE/QNVerify.cs" "$ED/"
mkdir -p artifacts
"$U" -batchmode -quit -projectPath apps/game -executeMethod YunJing.Editor.QNVerify.Run -logFile artifacts/unity-qnc.log || true
grep -E "QNC_VERIFY|error CS" artifacts/unity-qnc.log || echo "no verify line, see artifacts/unity-qnc.log"
