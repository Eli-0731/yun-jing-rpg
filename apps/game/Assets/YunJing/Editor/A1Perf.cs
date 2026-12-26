// 12/23 流暢度：依「在畫面上佔多大」決定每個物件用近／中／遠哪一版；重複物件轉成 A1Field 一次畫完。
//   舊設定是固定比例，24 萬面的樹大約 700 m 內都用最細的版本。
//   新規則：下一級的三角形平均小於 PxPerTri 個像素時才換過去 → 換的時候看不太出來；小於 CullPx 像素的小東西不畫。
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace YunJing.Editor
{
    public static class A1Perf
    {
        public const float PxPerTri = 10f, CullPx = 3f, ScreenH = 1440f, LodBias = 2f;   // LodBias＝目前畫質等級 Ultra 的值
        const string Scene = "Assets/YunJing/Generated/A1_QingxiVillage.unity", Source = "D:/chengtian/1-進行中/a1bench/scene_backup/A1_QingxiVillage_v7.unity";

        static long T(Mesh m) { long t = 0; for (int s = 0; s < m.subMeshCount; s++) t += m.GetIndexCount(s) / 3; return t; }
        static long Tris(LOD l) { long t = 0; foreach (var r in l.renderers) { var mf = r ? r.GetComponent<MeshFilter>() : null; if (mf && mf.sharedMesh) t += T(mf.sharedMesh); } return t; }
        const float LeafPx = 5f;   // 葉子晚一點換：放大的葉片近看會看出來
        static float Thr(long nextTris, float px = PxPerTri) => Mathf.Min(.98f, Mathf.Sqrt(px * nextTris) / ScreenH);
        static bool Leafy(string n) => n.Contains("Leaves") || n.Contains("Flowers");

        public static void Optimise()
        {
            A1LeafLods.Begin(); Crown(); ToField(); A1Chunks.Split(); A1LodCheck.Run(); TuneLods(); ShadowProxies(); Cameras(); A1LeafLods.End();
        }

        // 大樟樹樹冠：中遠景版重做，影子用中景版
        static void Crown()
        {
            foreach (var lg in Object.FindObjectsByType<LODGroup>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(g => System.Text.RegularExpressions.Regex.IsMatch(g.name, "^A1B_CrownLeaves|^A1B_Strand")))
            {
                var ls = lg.GetLODs(); if (ls.Length < 3 || ls[0].renderers.Length != 1 || ls[1].renderers.Length == 0 || ls[2].renderers.Length == 0) continue; bool crown = lg.name.StartsWith("A1B_CrownLeaves"); var r0 = ls[0].renderers[0]; var m0 = r0.GetComponent<MeshFilter>().sharedMesh; int t0 = (int)T(m0);
                for (int i = 1; i < 3; i++) for (int k = 0; k < ls[i].renderers.Length; k++) { var mf = ls[i].renderers[k].GetComponent<MeshFilter>(); if (k == 0) mf.sharedMesh = crown ? A1LeafLods.Prune(m0, i == 1 ? t0 / 5 : t0 / 25) : A1LeafLods.Prune(m0, i == 1 ? t0 / 4 : t0 / 16, .42f, lg.name.Contains("Strand") ? 1.8f : 2.5f); else mf.sharedMesh = null; mf.transform.localPosition = r0.transform.localPosition; mf.transform.localRotation = r0.transform.localRotation; mf.transform.localScale = r0.transform.localScale; }
                if (!crown) continue;
                var sg = Object.Instantiate(ls[1].renderers[0].gameObject, r0.transform.parent); sg.name = "LOD0_Shadow"; var sr = sg.GetComponent<Renderer>(); sr.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
                foreach (var r in ls[0].renderers) r.shadowCastingMode = ShadowCastingMode.Off;
                ls[0].renderers = ls[0].renderers.Append(sr).ToArray(); lg.SetLODs(ls);
            }
        }

        // 抗鋸齒：TAA（走動、轉頭測過沒有殘影，幾乎不花時間）
        static void Cameras()
        {
            foreach (var c in Object.FindObjectsByType<Camera>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                var d = c.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>(); if (!d) d = c.gameObject.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
                d.renderPostProcessing = true; d.antialiasing = UnityEngine.Rendering.Universal.AntialiasingMode.TemporalAntiAliasing; d.antialiasingQuality = UnityEngine.Rendering.Universal.AntialiasingQuality.High;
            }
        }

        static void ToField()
        {
            var inst = GameObject.Find("Instances"); if (!inst) { Debug.LogWarning("A1_FIELD no Instances"); return; }
            var kinds = new List<A1Field.Kind>(); var mats = new List<Matrix4x4>(); int left = 0, holders = 0;
            foreach (Transform g in inst.transform.Cast<Transform>().ToList())
            {
                // 每個擺放點：各級的網格清單
                var hs = g.Cast<Transform>().ToList(); if (hs.Count == 0) continue;
                var lg0 = hs[0].GetComponent<LODGroup>(); var lods = lg0 ? lg0.GetLODs().Select(l => l.renderers).ToList() : new List<Renderer[]> { hs[0].GetComponentsInChildren<Renderer>(true) };
                int parts = lods[0].Length;
                bool same = parts > 0 && lods.All(l => l.Length == parts) && lods.All(l => Enumerable.Range(0, parts).All(p => (l[p].transform.localToWorldMatrix.GetColumn(0) - lods[0][p].transform.localToWorldMatrix.GetColumn(0)).magnitude < 1e-4f && (l[p].transform.position - lods[0][p].transform.position).magnitude < 1e-3f));
                bool a1 = same && lods.All(l => l.All(r => r.sharedMaterial && r.sharedMaterial.shader.name == "YunJing/A1Lit"));
                if (!a1) { left += hs.Count; Debug.LogWarning($"A1_FIELD skip {g.name} parts {string.Join("/", lods.Select(l => l.Length))}"); continue; }
                for (int p = 0; p < parts; p++)
                {
                    var ms = lods.Select(l => l[p].GetComponent<MeshFilter>().sharedMesh).ToList(); bool leafy = Leafy(g.name); int t0 = (int)T(ms[0]);
                    if (leafy && t0 > 3000) { var m0 = ms[0]; ms = new List<Mesh> { m0 }; foreach (int q in new[] { 5, 20, 80 }) if (t0 / q >= 250) ms.Add(A1LeafLods.Prune(m0, t0 / q)); }
                    var thr = new float[ms.Count]; for (int i = 0; i < ms.Count; i++) { thr[i] = i + 1 < ms.Count ? Thr(T(ms[i + 1]), leafy ? LeafPx : PxPerTri) : CullPx / ScreenH; if (i > 0) thr[i] = Mathf.Min(thr[i], thr[i - 1] * .98f); }
                    var b = ms[0].bounds; var k = new A1Field.Kind { name = g.name + (parts > 1 ? "_" + p : ""), lods = ms.ToArray(), thr = thr, material = lods[0][p].sharedMaterial, leafy = leafy && ms.Count > 1, start = mats.Count, count = hs.Count, size = Mathf.Max(b.size.x, Mathf.Max(b.size.y, b.size.z)), centre = b.center, radius = b.extents.magnitude };
                    foreach (var h in hs) mats.Add(p < h.GetComponentsInChildren<Renderer>(true).Length ? h.GetComponentsInChildren<Renderer>(true)[p].transform.localToWorldMatrix : h.localToWorldMatrix);
                    kinds.Add(k);
                }
                holders += hs.Count; Object.DestroyImmediate(g.gameObject);
            }
            var go = new GameObject("Field"); go.transform.SetParent(inst.transform.parent, false); go.SetActive(false);
            var f = go.AddComponent<A1Field>(); f.kinds = kinds.ToArray(); f.matrices = mats.ToArray(); go.SetActive(true);
            Debug.Log($"A1_FIELD kinds {kinds.Count} instances {mats.Count} from {holders} objects, left as objects {left}");
        }

        public static void TuneLods()
        {
            int groups = 0;
            foreach (var lg in Object.FindObjectsByType<LODGroup>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                var ls = lg.GetLODs(); float prev = .98f;
                for (int i = 0; i < ls.Length; i++)
                {
                    float t = Mathf.Min(prev * .98f, (i + 1 < ls.Length ? Thr(Tris(ls[i + 1]), lg.name.Contains("Leaves") || lg.name.Contains("Strand") ? LeafPx : PxPerTri) : CullPx / ScreenH) * LodBias); prev = t;
                    ls[i].screenRelativeTransitionHeight = t; ls[i].fadeTransitionWidth = 0;
                }
                lg.SetLODs(ls); groups++;
            }
            Debug.Log($"A1_LOD groups {groups}");
        }

        // 影子用下一級的簡化形狀：影子邊緣本來就是柔的，看不出差別，但影子要畫 4 層，省最多
        static void ShadowProxies()
        {
            int n = 0; var cells = GameObject.Find("Cells"); if (!cells) return;
            foreach (var lg in cells.GetComponentsInChildren<LODGroup>(true))
            {
                if (lg.name.StartsWith("A1B_CrownLeaves")) continue;
                var ls = lg.GetLODs(); var orig = ls.Select(l => l.renderers.Where(r => r).ToArray()).ToArray();
                for (int i = 0; i + 1 < ls.Length; i++)
                {
                    if (Tris(ls[i]) < 6000 || orig[i + 1].Length == 0 || orig[i].All(r => r.shadowCastingMode == ShadowCastingMode.Off)) continue;
                    var add = new List<Renderer>();
                    foreach (var r in orig[i + 1]) { var g = Object.Instantiate(r.gameObject, r.transform.parent); g.name = $"LOD{i}_Shadow"; var q = g.GetComponent<Renderer>(); q.shadowCastingMode = ShadowCastingMode.ShadowsOnly; add.Add(q); }
                    foreach (var r in orig[i]) r.shadowCastingMode = ShadowCastingMode.Off;
                    ls[i].renderers = orig[i].Concat(add).ToArray(); n++;
                }
                lg.SetLODs(ls);
            }
            Debug.Log($"A1_SHADOW proxies {n}");
        }

        public static void TuneScene()   // 測試用：從 v7 完整場景重新轉換（不用整個重建）
        {
            A1SceneBuilder.SetupRendering(); File.Copy(Source, Scene, true); AssetDatabase.ImportAsset(Scene);
            var sc = EditorSceneManager.OpenScene(Scene, OpenSceneMode.Single);
            Optimise(); var st = Object.FindFirstObjectByType<A1Scatter>(); if (st) { st.hiDist = 14; EditorUtility.SetDirty(st); }
            EditorSceneManager.MarkSceneDirty(sc); EditorSceneManager.SaveScene(sc);
        }
    }
}
