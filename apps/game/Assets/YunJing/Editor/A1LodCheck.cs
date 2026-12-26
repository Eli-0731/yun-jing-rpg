// 12/24 遠景版自動檢查：跟原版比表面積（少掉一塊／多出來）和最長邊（被拉成長條碎片）。壞的用 Unity 減面從原版重做；還是不行就拿掉，讓較細的版本用久一點。
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace YunJing.Editor
{
    public static class A1LodCheck
    {
        static readonly Regex Skip = new Regex("CrownLeaves|Strand|V_Hills|LeafCard|Hedge|LeafSet|A1T_SH0|A1T_QP0|A1T_TE0|CrackGrass|^Glow");
        const string PackPath = "Assets/YunJing/Generated/A1_LodFix.asset";

        static (float area, float edge) Measure(Mesh m, Vector3 s)
        {
            var v = m.vertices; var t = m.triangles; float a = 0, e = 0; for (int i = 0; i < v.Length; i++) v[i] = Vector3.Scale(v[i], s);
            for (int i = 0; i < t.Length; i += 3) { var p = v[t[i]]; var q = v[t[i + 1]]; var r = v[t[i + 2]]; a += Vector3.Cross(q - p, r - p).magnitude * .5f; e = Mathf.Max(e, Mathf.Max((q - p).sqrMagnitude, Mathf.Max((r - q).sqrMagnitude, (p - r).sqrMagnitude))); }
            return (a, Mathf.Sqrt(e));
        }
        static bool Bad((float area, float edge) o, (float area, float edge) n)
        {
            float k = n.area / Mathf.Max(1e-6f, o.area); if (k < .72f || k > 1.2f) return true;
            return n.edge > o.edge * 1.5f + .3f && Mathf.Abs(k - 1) > .03f;   // 平的地面合併成大三角形沒關係（面積不變）
        }

        public static void Run()
        {
            AssetDatabase.DeleteAsset(PackPath); var pack = ScriptableObject.CreateInstance<A1MeshPack>(); AssetDatabase.CreateAsset(pack, PackPath);
            int bad = 0, redo = 0, drop = 0, seen = 0; var by = new Dictionary<string, int>();
            foreach (var lg in GameObject.Find("Cells").GetComponentsInChildren<LODGroup>(true))
            {
                string nm = lg.name.StartsWith("T") && lg.transform.parent ? lg.transform.parent.name : lg.name; if (Skip.IsMatch(nm)) continue;
                var ls = lg.GetLODs().ToList(); if (ls.Count < 2) continue; var r0 = ls[0].renderers.Where(r => r).ToArray(); if (r0.Length != 1) continue;
                var m0 = r0[0].GetComponent<MeshFilter>().sharedMesh; if (!m0) continue; var sc = r0[0].transform.lossyScale; var o = Measure(m0, sc); int t0 = (int)(m0.GetIndexCount(0) / 3); seen++; bool ch = false;
                for (int i = 1; i < ls.Count; i++)
                {
                    var rs = ls[i].renderers.Where(r => r).ToArray(); var m = rs.Length == 1 ? rs[0].GetComponent<MeshFilter>().sharedMesh : null; if (m && !Bad(o, Measure(m, rs[0].transform.lossyScale))) continue;
                    bad++; by.TryGetValue(nm, out int c); by[nm] = c + 1; ch = true; Mesh fix = null;
                    if (rs.Length == 1 && t0 > 1500) { fix = A1Chunks.Simplify(m0, t0 >> (2 * i)); if (fix && Bad(o, Measure(fix, sc))) { Object.DestroyImmediate(fix); fix = A1Chunks.Simplify(m0, t0 >> (2 * i - 1)); if (fix && Bad(o, Measure(fix, sc))) { Object.DestroyImmediate(fix); fix = null; } } }
                    if (fix && fix.GetIndexCount(0) < .8f * ls[i - 1].renderers[0].GetComponent<MeshFilter>().sharedMesh.GetIndexCount(0))
                    { AssetDatabase.AddObjectToAsset(fix, pack); pack.meshes.Add(fix); rs[0].GetComponent<MeshFilter>().sharedMesh = fix; rs[0].transform.SetPositionAndRotation(r0[0].transform.position, r0[0].transform.rotation); rs[0].transform.localScale = r0[0].transform.localScale; redo++; }
                    else { if (fix) Object.DestroyImmediate(fix); for (int k = ls.Count - 1; k >= i; k--) { foreach (var r in ls[k].renderers) if (r) Object.DestroyImmediate(r.gameObject); ls.RemoveAt(k); drop++; } break; }
                }
                if (ch) { for (int i = 0; i < ls.Count; i++) { var l = ls[i]; l.screenRelativeTransitionHeight = .9f / (1 << i); ls[i] = l; } lg.SetLODs(ls.ToArray()); }
            }
            EditorUtility.SetDirty(pack); AssetDatabase.SaveAssetIfDirty(pack);
            Debug.Log($"A1_CHECK groups {seen} bad {bad} redone {redo} dropped {drop} | " + string.Join(" ", by.OrderByDescending(x => x.Value).Take(12).Select(x => x.Key + ":" + x.Value)));
        }
    }
}
