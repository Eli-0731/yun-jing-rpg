// 12/23 葉子、花的中遠景版：原本用減面把葉子刪掉九成多 → 遠處的樹只剩枝條。
//   改成「隨機留下一部分葉片，留下的放大」→ 面數少很多，樹冠一樣茂密、輪廓一樣。
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace YunJing.Editor
{

    public static class A1LeafLods
    {
        const string PackPath = "Assets/YunJing/Generated/A1_LeafLods.asset"; static A1MeshPack pack;
        public static void Begin() { AssetDatabase.DeleteAsset(PackPath); pack = ScriptableObject.CreateInstance<A1MeshPack>(); AssetDatabase.CreateAsset(pack, PackPath); }
        public static void End() { EditorUtility.SetDirty(pack); AssetDatabase.SaveAssets(); Debug.Log($"A1_LEAF pack {pack.meshes.Count} meshes {new FileInfo(PackPath).Length >> 20} MB"); }

        public static Mesh Prune(Mesh src, int targetTris, float power = .42f, float maxScale = 5f, bool store = true)
        {
            var v = src.vertices; var idx = src.triangles; int tn = idx.Length / 3;
            // 同位置的點視為相連 → 找出一片一片的葉子
            var map = new Dictionary<Vector3, int>(v.Length); var par = new int[v.Length];
            for (int i = 0; i < v.Length; i++) { if (map.TryGetValue(v[i], out int f)) par[i] = f; else { map[v[i]] = i; par[i] = i; } }
            int Find(int a) { while (par[a] != a) { par[a] = par[par[a]]; a = par[a]; } return a; }
            for (int t = 0; t < tn; t++) { int a = Find(idx[t * 3]), b = Find(idx[t * 3 + 1]), c = Find(idx[t * 3 + 2]); par[b] = a; par[Find(c)] = a; }
            var comp = new Dictionary<int, List<int>>();
            for (int t = 0; t < tn; t++) { int r = Find(idx[t * 3]); if (!comp.TryGetValue(r, out var l)) comp[r] = l = new List<int>(); l.Add(t); }
            var list = new List<List<int>>(comp.Values); var rng = new System.Random(7);
            for (int i = list.Count - 1; i > 0; i--) { int j = rng.Next(i + 1); (list[i], list[j]) = (list[j], list[i]); }
            var keep = new List<List<int>>(); int have = 0; foreach (var l in list) { if (have >= targetTris) break; keep.Add(l); have += l.Count; }
            float ratio = have / (float)tn, sc = Mathf.Min(maxScale, Mathf.Pow(1 / ratio, power));
            var n = src.normals; var tg = src.tangents; var col = src.colors; var uvs = new List<Vector2>[3]; var ouv = new List<Vector2>[3];
            for (int u = 0; u < 3; u++) { uvs[u] = new List<Vector2>(); src.GetUVs(u, uvs[u]); ouv[u] = new List<Vector2>(); }
            var ov = new List<Vector3>(); var on = new List<Vector3>(); var ot = new List<Vector4>(); var oc = new List<Color>(); var oi = new List<int>();
            foreach (var l in keep)
            {
                var c = Vector3.zero; foreach (int t in l) for (int q = 0; q < 3; q++) c += v[idx[t * 3 + q]]; c /= l.Count * 3;
                var re = new Dictionary<int, int>();
                foreach (int t in l) for (int q = 0; q < 3; q++)
                {
                    int a = idx[t * 3 + q];
                    if (!re.TryGetValue(a, out int k))
                    {
                        k = ov.Count; re[a] = k; ov.Add(c + (v[a] - c) * sc);
                        if (n.Length > 0) on.Add(n[a]); if (tg.Length > 0) ot.Add(tg[a]); if (col.Length > 0) oc.Add(col[a]);
                        for (int u = 0; u < 3; u++) if (uvs[u].Count > 0) ouv[u].Add(uvs[u][a]);
                    }
                    oi.Add(k);
                }
            }
            var m = new Mesh { name = src.name + "_leaf" + have, indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
            m.SetVertices(ov); if (on.Count > 0) m.SetNormals(on); if (ot.Count > 0) m.SetTangents(ot); if (oc.Count > 0) m.SetColors(oc);
            for (int u = 0; u < 3; u++) if (ouv[u].Count > 0) m.SetUVs(u, ouv[u]);
            m.SetTriangles(oi, 0); m.RecalculateBounds(); m.UploadMeshData(false);
            if (!store) return m;
            AssetDatabase.AddObjectToAsset(m, pack); pack.meshes.Add(m);
            Debug.Log($"A1_LEAF {src.name} {tn} 面 / {list.Count} 片 → {have} 面 / {keep.Count} 片 放大 {sc:F2}");
            return m;
        }
    }
}
