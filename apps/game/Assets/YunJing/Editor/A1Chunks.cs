// 12/23 房子、地面、牆等 50 m 一格的大網格切成 12.5 m 小塊：鏡頭外的不畫、影子每層只畫範圍內的、每塊自己依遠近換精細度。形狀與顏色完全不變。
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace YunJing.Editor
{
    public static class A1Chunks
    {
        static float Size = 12.5f; static readonly System.Text.RegularExpressions.Regex Cards = new System.Text.RegularExpressions.Regex("LeafCard|Hedge|LeafSet|A1T_SH0|A1T_QP0|A1T_TE0|_d$|CrackGrass|Strand"); const string Dir = "Assets/YunJing/Generated/A1_Chunks"; const int MinTris = 40000;

        public static void Split()
        {
            AssetDatabase.DeleteAsset(Dir); Directory.CreateDirectory(Dir); AssetDatabase.Refresh();
            var cells = GameObject.Find("Cells"); if (!cells) return; int src = 0, made = 0, added = 0; long tris = 0;
            foreach (var h in cells.transform.Cast<Transform>().ToList())
            {
                if (h.name.StartsWith("A1B_CrownLeaves")) continue; Size = 12.5f;
                var lg = h.GetComponent<LODGroup>(); var lods = lg ? lg.GetLODs().Select(l => l.renderers.Where(r => r).ToArray()).ToList() : new List<Renderer[]> { h.GetComponentsInChildren<Renderer>(true) };
                if (lods.Count == 0 || lods[0].Length == 0) continue;
                long t0 = lods[0].Sum(r => { var m = r.GetComponent<MeshFilter>()?.sharedMesh; return m ? Enumerable.Range(0, m.subMeshCount).Sum(s => (long)m.GetIndexCount(s) / 3) : 0; });
                var b = lods[0][0].bounds; foreach (var r in lods[0]) b.Encapsulate(r.bounds);
                if (t0 < MinTris || Mathf.Max(b.size.x, b.size.z) < Size * 1.4f) continue;
                // 小塊大小依密度：平均每塊至少 3000 面（遠山這種稀疏的不切碎）
                for (Size = 12.5f; Size < 400; Size *= 2)
                {
                    var keys = new HashSet<Vector2Int>(); foreach (var r in lods[0]) { var m = r.GetComponent<MeshFilter>()?.sharedMesh; if (!m) continue; var vv = m.vertices; var w = r.transform.localToWorldMatrix; for (int i = 0; i < vv.Length; i += 7) { var q = w.MultiplyPoint3x4(vv[i]); keys.Add(new Vector2Int(Mathf.FloorToInt(q.x / Size), Mathf.FloorToInt(q.z / Size))); } }
                    if (t0 / Mathf.Max(1, keys.Count) >= 3000) break;
                }
                bool cards = Cards.IsMatch(h.name);
                var pack = ScriptableObject.CreateInstance<A1MeshPack>(); AssetDatabase.CreateAsset(pack, $"{Dir}/{h.name}.asset");
                var tiles = new Dictionary<Vector2Int, List<Renderer>[]>();
                for (int l = 0; l < lods.Count; l++) foreach (var r in lods[l])
                {
                    var mf = r.GetComponent<MeshFilter>(); if (!mf || !mf.sharedMesh) continue;
                    foreach (var kv in Cut(mf.sharedMesh, r.transform.localToWorldMatrix))
                    {
                        if (!tiles.TryGetValue(kv.Key, out var arr)) { arr = Enumerable.Range(0, lods.Count).Select(_ => new List<Renderer>()).ToArray(); tiles[kv.Key] = arr; }
                        var go = new GameObject("LOD" + l); go.transform.SetParent(h, false); go.transform.SetPositionAndRotation(r.transform.position, r.transform.rotation); go.transform.localScale = r.transform.localScale;
                        go.AddComponent<MeshFilter>().sharedMesh = kv.Value; var nr = go.AddComponent<MeshRenderer>(); nr.sharedMaterial = r.sharedMaterial; nr.shadowCastingMode = r.shadowCastingMode; nr.receiveShadows = r.receiveShadows;
                        arr[l].Add(nr); AssetDatabase.AddObjectToAsset(kv.Value, pack); pack.meshes.Add(kv.Value); made++;
                    }
                }
                foreach (var kv in tiles)
                {
                    var tg = new GameObject($"T{kv.Key.x}_{kv.Key.y}"); tg.transform.SetParent(h, false);
                    foreach (var list in kv.Value) foreach (var r in list) r.transform.SetParent(tg.transform, true);
                    // 沒有遠景版的（牆、石、木、葉片）在這裡補；有的（屋瓦）再加更遠的一級
                    var lv = kv.Value.ToList(); int want = h.name.Contains("Roofs") ? 0 : 4 - lv.Count;   // 屋瓦不再往下減：會露出底板變咖啡色
                    if (lv.Count < 3) foreach (var q0 in new[] { 4, 16, 64 }.Take(want))
                    {
                        var last = lv[lv.Count - 1]; if (last.Count == 0) break; var nl = new List<Renderer>(); bool less = false;
                        foreach (var r in last)
                        {
                            var m = r.GetComponent<MeshFilter>().sharedMesh; int t = (int)(m.GetIndexCount(0) / 3); Mesh e = m;
                            if (t > 400) { e = cards ? A1LeafLods.Prune(m, t / 4, .42f, 2.5f, false) : Simplify(m, t / 4); if (e == null) e = m; }
                            if (e != m) { less = true; AssetDatabase.AddObjectToAsset(e, pack); pack.meshes.Add(e); added++; }
                            var go = Object.Instantiate(r.gameObject, r.transform.parent); go.name = "LOD" + lv.Count; go.GetComponent<MeshFilter>().sharedMesh = e; nl.Add(go.GetComponent<Renderer>());
                        }
                        if (!less) { foreach (var r in nl) Object.DestroyImmediate(r.gameObject); break; }
                        lv.Add(nl);
                    }
                    var g = tg.AddComponent<LODGroup>(); var ls = new List<LOD>(); float q = .9f; foreach (var list in lv) { ls.Add(new LOD(q, list.ToArray())); q *= .5f; }
                    g.SetLODs(ls.ToArray()); g.RecalculateBounds();
                }
                foreach (var rs in lods) foreach (var r in rs) Object.DestroyImmediate(r.gameObject);
                if (lg) Object.DestroyImmediate(lg);
                src++; tris += t0; EditorUtility.SetDirty(pack); AssetDatabase.SaveAssetIfDirty(pack);
                foreach (var m in pack.meshes) m.UploadMeshData(false);
            }
            Debug.Log($"A1_CHUNK {src} big meshes ({tris / 1e6:F1}M tris) -> {made} pieces + {added} new far versions");
        }

        // Unity 6 內建減面（meshoptimizer）：取面數最接近目標的那一級，存成獨立網格
        internal static Mesh Simplify(Mesh m, int target)
        {
            var c = Object.Instantiate(m); c.indexFormat = IndexFormat.UInt32; MeshLodUtility.GenerateMeshLods(c, -1);
            var rs = new List<MeshLodRange>(); c.GetLods(rs, 0); int best = -1;
            for (int i = 1; i < rs.Count; i++) { best = i; if (rs[i].indexCount / 3 <= target * 1.4f) break; }
            if (best < 1 || rs[best].indexCount / 3 > target * 2.6f) { Object.DestroyImmediate(c); return null; }
            var all = new List<int>(); using (var da = Mesh.AcquireReadOnlyMeshData(c)) { var a = new Unity.Collections.NativeArray<int>((int)rs[best].indexCount, Unity.Collections.Allocator.Temp); var raw = da[0].GetIndexData<int>(); int st = (int)rs[best].indexStart; for (int i = 0; i < a.Length; i++) all.Add(raw[st + i]); a.Dispose(); }
            var o = Compact(c, all, m.name + "_s" + all.Count / 3); Object.DestroyImmediate(c); return o;
        }

        static Mesh Compact(Mesh m, List<int> tri, string name)
        {
            var map = new Dictionary<int, int>(); var from = new List<int>(); var t = new int[tri.Count];
            for (int i = 0; i < t.Length; i++) { if (!map.TryGetValue(tri[i], out int k)) { k = from.Count; map[tri[i]] = k; from.Add(tri[i]); } t[i] = k; }
            T[] G<T>(T[] s) { var o = new T[from.Count]; for (int i = 0; i < o.Length; i++) o[i] = s[from[i]]; return o; }
            var q = new Mesh { name = name, indexFormat = from.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 }; q.SetVertices(G(m.vertices));
            var n = m.normals; if (n.Length > 0) q.SetNormals(G(n)); var tg = m.tangents; if (tg.Length > 0) q.SetTangents(G(tg));
            if (m.HasVertexAttribute(VertexAttribute.Color)) { if (m.GetVertexAttributeFormat(VertexAttribute.Color) == VertexAttributeFormat.UNorm8) q.SetColors(G(m.colors32)); else q.SetColors(G(m.colors)); }
            for (int u = 0; u < 3; u++) { var l = new List<Vector2>(); m.GetUVs(u, l); if (l.Count > 0) q.SetUVs(u, G(l.ToArray())); }
            q.SetTriangles(t, 0); q.RecalculateBounds(); return q;
        }

        static Dictionary<Vector2Int, Mesh> Cut(Mesh m, Matrix4x4 w)
        {
            var v = m.vertices; var idx = m.triangles; var n = m.normals; var tg = m.tangents; var col = m.colors32; bool wide = m.HasVertexAttribute(VertexAttribute.Color) && m.GetVertexAttributeFormat(VertexAttribute.Color) != VertexAttributeFormat.UNorm8; var colf = wide ? m.colors : null;
            var uv = new Vector2[3][]; for (int u = 0; u < 3; u++) { var l = new List<Vector2>(); m.GetUVs(u, l); uv[u] = l.ToArray(); }
            var by = new Dictionary<Vector2Int, List<int>>();
            for (int t = 0; t < idx.Length; t += 3)
            {
                var c = w.MultiplyPoint3x4((v[idx[t]] + v[idx[t + 1]] + v[idx[t + 2]]) / 3); var k = new Vector2Int(Mathf.FloorToInt(c.x / Size), Mathf.FloorToInt(c.z / Size));
                if (!by.TryGetValue(k, out var l)) by[k] = l = new List<int>(); l.Add(idx[t]); l.Add(idx[t + 1]); l.Add(idx[t + 2]);
            }
            var res = new Dictionary<Vector2Int, Mesh>(); var map = new int[v.Length]; for (int i = 0; i < map.Length; i++) map[i] = -1;
            foreach (var kv in by)
            {
                var from = new List<int>(); var tri = kv.Value.ToArray();
                for (int i = 0; i < tri.Length; i++) { int a = tri[i]; if (map[a] < 0) { map[a] = from.Count; from.Add(a); } tri[i] = map[a]; }
                T[] G<T>(T[] s) { var o = new T[from.Count]; for (int i = 0; i < o.Length; i++) o[i] = s[from[i]]; return o; }
                var q = new Mesh { name = $"{m.name}_{kv.Key.x}_{kv.Key.y}", indexFormat = from.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
                q.SetVertices(G(v)); if (n.Length > 0) q.SetNormals(G(n)); if (tg.Length > 0) q.SetTangents(G(tg)); if (wide) q.SetColors(G(colf)); else if (col.Length > 0) q.SetColors(G(col));
                for (int u = 0; u < 3; u++) if (uv[u].Length > 0) q.SetUVs(u, G(uv[u]));
                q.SetTriangles(tri, 0); q.RecalculateBounds(); res[kv.Key] = q; foreach (int a in from) map[a] = -1;
            }
            return res;
        }
    }
}
