// 12/26 把 A1 青溪村和 A2 村外官道接在一起：先檢查，再合併
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace YunJing.Editor
{
    public static class A12Join
    {
        const string A1 = "Assets/YunJing/Generated/A1_QingxiVillage.unity", A2 = "Assets/YunJing/Generated/A2/A2_Road.unity"; static readonly string Cap = "Captures/A12/";
        static void Ortho(string n, Vector3 c, float half, int w, int h)
        {
            var g = new GameObject("ortho", typeof(Camera)); var cam = g.GetComponent<Camera>(); cam.orthographic = true; cam.orthographicSize = half; cam.transform.SetPositionAndRotation(c + Vector3.up * 300, Quaternion.Euler(90, 0, 0)); cam.farClipPlane = 700; cam.nearClipPlane = 1; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.magenta; var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32); cam.targetTexture = rt; for (int i = 0; i < 3; i++) cam.Render(); RenderTexture.active = rt; var t = new Texture2D(w, h, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, w, h), 0, 0); t.Apply(); File.WriteAllBytes(Cap + n + ".png", t.EncodeToPNG()); RenderTexture.active = null; Object.DestroyImmediate(g); rt.Release();
        }
        // A1 地面高度取樣（接縫用）：near＝1 m 一格、far＝10 m 一格；另存打到的是哪一種物件
        public static void Heights()
        {
            Directory.CreateDirectory(Cap); EditorSceneManager.OpenScene(A1, OpenSceneMode.Single); var rx = new System.Text.RegularExpressions.Regex("V_Hills|A1F_|A1C_-?\\d+_-?\\d+_s|M_Earth|M_Pave|Ground|Terrain"); int n = 0; var used = new HashSet<string>();
            foreach (var mr in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None)) { if (mr.name.StartsWith("LOD") && mr.name != "LOD0") continue; var path = mr.transform.parent?.parent?.name + "/" + mr.transform.parent?.name + "/" + mr.name; if (!rx.IsMatch(path)) continue; var m = mr.GetComponent<MeshFilter>().sharedMesh; if (!m) continue; mr.gameObject.AddComponent<MeshCollider>().sharedMesh = m; n++; used.Add(path.Split('/').FirstOrDefault(x => rx.IsMatch(x))); }
            Physics.SyncTransforms(); void Grid(string f, float x0, float x1, float z0, float z1, float st) { int a = Mathf.RoundToInt((x1 - x0) / st) + 1, b = Mathf.RoundToInt((z1 - z0) / st) + 1; using var w = new BinaryWriter(File.Create(Cap + f)); w.Write(a); w.Write(b); w.Write(x0); w.Write(z0); w.Write(st); for (int i = 0; i < a; i++) for (int j = 0; j < b; j++) { var o = new Vector3(x0 + i * st, 900, z0 + j * st); w.Write(Physics.Raycast(o, Vector3.down, out var h, 2000) ? h.point.y : -999f); } }
            Grid("h_near.bin", -260, 200, -260, -100, 1); Grid("h_far.bin", -1600, 1600, -420, -100, 10); foreach (var x in new[] { -100f, -5f, 60f, 130f }) for (float z = -150; z > -215; z -= 10) if (Physics.Raycast(new Vector3(x, 900, z), Vector3.down, out var h, 2000)) Debug.Log($"A12 h x {x} z {z} y {h.point.y:F2} {h.collider.transform.parent.parent?.name}/{h.collider.transform.parent.name}"); Debug.Log("A12 heights colliders " + n);
        }
        // 列出 A1 水面、路在接縫附近的頂點位置
        public static void Water()
        {
            EditorSceneManager.OpenScene(A1, OpenSceneMode.Single); foreach (var mr in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (mr.name.StartsWith("LOD") && mr.name != "LOD0") continue; var m = mr.sharedMaterial; var path = mr.transform.parent?.parent?.name + "/" + mr.transform.parent?.name; bool w = m && (m.shader.name.Contains("Water") || path.Contains("Water")), rd = path.Contains("M_Earth"); if (!w && !rd) continue; var me = mr.GetComponent<MeshFilter>().sharedMesh; var v = me.vertices; var l = mr.transform.localToWorldMatrix;
                foreach (var z0 in new[] { -150f, -165f, -177f, -190f }) { float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f; int c = 0; foreach (var q in v) { var p = l.MultiplyPoint3x4(q); if (Mathf.Abs(p.z - z0) > 1.5f || (rd && Mathf.Abs(p.x) > 16)) continue; c++; x0 = Mathf.Min(x0, p.x); x1 = Mathf.Max(x1, p.x); y0 = Mathf.Min(y0, p.y); y1 = Mathf.Max(y1, p.y); } if (c > 0) Debug.Log($"A12 {(w ? "WATER" : "road")} {path} mat {m?.name} z {z0} x {x0:F1}..{x1:F1} y {y0:F2}..{y1:F2} n {c}"); }
            }
            foreach (var n in new[] { "V_Hills", "_s" }) { } Debug.Log("A12 water done");
        }
        public const string Joined = "Assets/YunJing/Generated/A2/A12_World.unity"; const float Seam = -181f;
        static Mesh Clip(Mesh m, Matrix4x4 l2w, float z0, A1MeshPack pack)
        {
            var v = m.vertices; var keep = new int[v.Length]; for (int i = 0; i < keep.Length; i++) keep[i] = -1; var wz = new float[v.Length]; for (int i = 0; i < v.Length; i++) wz[i] = l2w.MultiplyPoint3x4(v[i]).z; var o = new List<int>(); var subs = new List<int[]>(); int cut = 0;
            for (int s = 0; s < m.subMeshCount; s++) { var t = m.GetTriangles(s); var r = new List<int>(t.Length); for (int i = 0; i < t.Length; i += 3) { if (Mathf.Max(wz[t[i]], Mathf.Max(wz[t[i + 1]], wz[t[i + 2]])) < z0) { cut++; continue; } for (int k = 0; k < 3; k++) { int q = t[i + k]; if (keep[q] < 0) { keep[q] = o.Count; o.Add(q); } r.Add(keep[q]); } } subs.Add(r.ToArray()); }
            if (cut == 0) return m; if (o.Count == 0) return null; T[] Pick<T>(T[] a) { if (a == null || a.Length != v.Length) return null; var b = new T[o.Count]; for (int i = 0; i < b.Length; i++) b[i] = a[o[i]]; return b; }
            var n = new Mesh { name = m.name + "_cut", indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 }; n.vertices = Pick(v); var nn = Pick(m.normals); if (nn != null) n.normals = nn; var tt = Pick(m.tangents); if (tt != null) n.tangents = tt; var c = Pick(m.colors32); if (c != null) n.colors32 = c;
            for (int ch = 0; ch < 4; ch++) { var l = new List<Vector4>(); m.GetUVs(ch, l); if (l.Count == v.Length) n.SetUVs(ch, Pick(l.ToArray())); } n.subMeshCount = subs.Count; for (int s = 0; s < subs.Count; s++) n.SetTriangles(subs[s], s); n.RecalculateBounds(); AssetDatabase.AddObjectToAsset(n, pack); return n;
        }
        public static void Build()
        {
            var s2 = EditorSceneManager.OpenScene(A2, OpenSceneMode.Single); var B2 = Grab(); var s1 = EditorSceneManager.OpenScene(A1, OpenSceneMode.Single); var B1 = Grab(); var root = s1.GetRootGameObjects().First(g => g.name == "A1_QingxiVillage").transform; var cells = root.Find("Cells");
            string pp = "Assets/YunJing/Generated/A2/A12_Clip.asset"; AssetDatabase.DeleteAsset(pp); var pack = ScriptableObject.CreateInstance<A1MeshPack>(); AssetDatabase.CreateAsset(pack, pp); var ground = new System.Text.RegularExpressions.Regex("V_Hills|A1F_|A1C_-?\\d+_-?\\d+_[sw]|M_Earth|M_Pave|M_Rock|CrackGrass|Strand|A1C_-?\\d+_-?\\d+_[dp]"); int del = 0, cutN = 0; var cache = new Dictionary<Mesh, Mesh>();
            foreach (var mr in cells.GetComponentsInChildren<MeshRenderer>(true).ToList())
            {
                var b = mr.bounds; if (b.min.z >= Seam) continue; var path = mr.transform.parent?.parent?.name + "/" + mr.transform.parent?.name; bool gr = ground.IsMatch(path); if (b.max.z < Seam || (!gr && b.center.z < Seam + 2)) { Object.DestroyImmediate(mr.gameObject); del++; continue; } if (!gr) continue;
                var mf = mr.GetComponent<MeshFilter>(); if (!mf.sharedMesh) continue; bool water = path.Contains("_w"); var nm = Clip(mf.sharedMesh, mr.transform.localToWorldMatrix, water ? -176.5f : Seam, pack); if (nm == null) { Object.DestroyImmediate(mr.gameObject); del++; } else if (nm != mf.sharedMesh) { mf.sharedMesh = nm; var mc = mr.GetComponent<MeshCollider>(); if (mc) mc.sharedMesh = nm; cutN++; }
            }
            foreach (var lg in cells.GetComponentsInChildren<LODGroup>(true)) { var L = lg.GetLODs(); bool ch = false; for (int i = 0; i < L.Length; i++) { var r = L[i].renderers.Where(x => x).ToArray(); if (r.Length != L[i].renderers.Length) { L[i].renderers = r; ch = true; } } if (!ch) continue; if (L.All(l => l.renderers.Length == 0)) Object.DestroyImmediate(lg.gameObject); else { lg.SetLODs(L); lg.RecalculateBounds(); } }
            AssetDatabase.SaveAssets(); var sc = root.GetComponentInChildren<A1Scatter>(true); sc.minZ = Seam + 3; sc.Load(); var fd = root.GetComponentInChildren<A1Field>(true); fd.minZ = Seam + 3; fd.Load();
            A12Weir.Apply(root);   // 12/26 重做的石壩
            Faster(root, pack);
            s2 = EditorSceneManager.OpenScene(A2, OpenSceneMode.Additive); SceneManager.MergeScenes(s2, s1); var r2 = GameObject.Find("A2_Road").transform; var look = r2.GetComponentInChildren<A2Look>(true); var sun = root.Find("Sun").GetComponent<Light>(); var l2 = look.GetComponent<Light>(); if (l2) { l2.enabled = false; } look.light1 = null; sun.shadowBias = .04f; sun.shadowNormalBias = .35f; RenderSettings.sun = sun; RenderSettings.skybox = AssetDatabase.LoadAssetAtPath<Material>("Assets/YunJing/Generated/A2/Mat/sky.mat"); RenderSettings.fog = true; RenderSettings.fogMode = FogMode.ExponentialSquared; RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
            A12Seam.Pebbles(root, r2);   // 12/26 溪底鵝卵石延伸過接縫
            var bl = new GameObject("A12_Blend").AddComponent<A12Blend>(); bl.paveTop = paveMap.t; bl.paveRect = paveMap.r; bl.Pave(); bl.sun = sun; bl.look = look; bl.a2 = B2; bl.a1 = B1; Tune(bl); bl.At(-400); EditorSceneManager.SaveScene(s1, Joined, true); Debug.Log($"A12 joined del {del} cut {cutN}"); Views(bl);
        }
        // 每一小片（連通塊）抽掉一部分、剩下的放寬：遠處的草用
        static Mesh Thin(Mesh m, float frac, float grow, A1MeshPack pack)
        {
            var v = m.vertices; var weld = new Dictionary<Vector3Int, int>(); var id = new int[v.Length]; for (int i = 0; i < v.Length; i++) { var k = Vector3Int.RoundToInt(v[i] * 20000); if (!weld.TryGetValue(k, out int w)) weld[k] = w = weld.Count; id[i] = w; } var up = Enumerable.Range(0, weld.Count).ToArray(); int Find(int a) { while (up[a] != a) a = up[a] = up[up[a]]; return a; }
            var T = m.triangles; for (int i = 0; i < T.Length; i += 3) { int a = Find(id[T[i]]), b = Find(id[T[i + 1]]), c = Find(id[T[i + 2]]); up[b] = a; up[Find(c)] = a; } var comps = new Dictionary<int, Bounds>(); for (int i = 0; i < v.Length; i++) { int r = Find(id[i]); if (comps.TryGetValue(r, out var b)) { b.Encapsulate(v[i]); comps[r] = b; } else comps[r] = new Bounds(v[i], Vector3.zero); }
            if (comps.Count < 5) return null; var rnd = new System.Random(5); var keepC = new HashSet<int>(comps.Keys.Where(_ => rnd.NextDouble() < frac)); if (keepC.Count == 0) keepC.Add(comps.Keys.First()); var map = new int[v.Length]; for (int i = 0; i < map.Length; i++) map[i] = -1; var o = new List<int>(); var nt = new List<int>(); foreach (int q in T) { }
            for (int i = 0; i < T.Length; i += 3) { if (!keepC.Contains(Find(id[T[i]]))) continue; for (int k = 0; k < 3; k++) { int q = T[i + k]; if (map[q] < 0) { map[q] = o.Count; o.Add(q); } nt.Add(map[q]); } }
            var nv = new Vector3[o.Count]; for (int i = 0; i < nv.Length; i++) { var p = v[o[i]]; var b = comps[Find(id[o[i]])]; var e = b.size; int ax = e.x >= e.y && e.x >= e.z ? 0 : e.y >= e.z ? 1 : 2; for (int k = 0; k < 3; k++) if (k != ax) p[k] = b.center[k] + (p[k] - b.center[k]) * grow; nv[i] = p; }
            X[] Pick<X>(X[] a) => a != null && a.Length == v.Length ? o.Select(q => a[q]).ToArray() : null; var n = new Mesh { name = m.name + "_far", indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 }; n.vertices = nv; var nn = Pick(m.normals); if (nn != null) n.normals = nn; var tt = Pick(m.tangents); if (tt != null) n.tangents = tt; var cc = Pick(m.colors32); if (cc != null) n.colors32 = cc; for (int ch = 0; ch < 4; ch++) { var l = new List<Vector4>(); m.GetUVs(ch, l); if (l.Count == v.Length) n.SetUVs(ch, Pick(l.ToArray())); }
            n.triangles = nt.ToArray(); n.RecalculateBounds(); AssetDatabase.AddObjectToAsset(n, pack); return n;
        }
        internal class Bag { public List<A2World.Kind> K = new List<A2World.Kind>(); public List<float> F = new List<float>(); public List<int> T = new List<int>(); public int n; }
        internal static void Put(Bag B, A2World.Kind k, List<(Matrix4x4 m, Vector4 t)> L, float cell)
        {
            if (L.Count == 0) return; var rnd = new System.Random(3); k.start = B.n; k.count = L.Count; k.tileStart = B.T.Count / 2; foreach (var g in L.GroupBy(q => (Mathf.FloorToInt(q.m.m03 / cell), Mathf.FloorToInt(q.m.m23 / cell)))) { B.T.Add(B.n); B.T.Add(g.Count()); foreach (var (m, t) in g.OrderBy(_ => rnd.Next())) { for (int r = 0; r < 3; r++) for (int c = 0; c < 4; c++) B.F.Add(m[r, c]); B.F.Add(t.x); B.F.Add(t.y); B.F.Add(t.z); B.n++; } } k.tileCount = B.T.Count / 2 - k.tileStart; B.K.Add(k);
        }
        internal static A2World Save(Bag B, string name, Transform root)
        {
            string p = "Assets/YunJing/Generated/A2/" + name + ".bytes"; using (var w = new BinaryWriter(File.Create(p))) { w.Write(new[] { (byte)'A', (byte)'2', (byte)'W', (byte)'2' }); w.Write(B.n); w.Write(B.T.Count / 2); foreach (var f in B.F) w.Write(f); foreach (var t in B.T) w.Write(t); } AssetDatabase.ImportAsset(p);
            var g = new GameObject(name); g.transform.SetParent(root); g.SetActive(false); var W = g.AddComponent<A2World>(); W.data = AssetDatabase.LoadAssetAtPath<TextAsset>(p); W.kinds = B.K.ToArray(); g.SetActive(true); return W;
        }
        // 石板高度：石板底下長出來的草只會露出葉尖（看起來像黑點）→ 被石面蓋住一半以上的那一叢就不要，石縫裡的留著
        sealed class Pave : System.IDisposable
        {
            readonly List<(GameObject g, int l, MeshCollider c)> tmp = new List<(GameObject, int, MeshCollider)>(); public int n;
            public Pave(Transform root) { foreach (var mr in root.Find("Cells").GetComponentsInChildren<MeshRenderer>(true)) { if (mr.name != "LOD0") continue; var nm = mr.transform.parent.name + mr.transform.parent.parent.name; bool pv = nm.Contains("Pave"); if (!pv && !System.Text.RegularExpressions.Regex.IsMatch(nm, "V_Hills|A1F_|A1C_-?\\d+_-?\\d+_s|M_Earth|Ground|Terrain")) continue; var m = mr.GetComponent<MeshFilter>().sharedMesh; if (!m) continue; var c = mr.gameObject.AddComponent<MeshCollider>(); c.sharedMesh = m; tmp.Add((mr.gameObject, mr.gameObject.layer, c)); mr.gameObject.layer = pv ? 31 : 30; if (pv) n++; } Physics.SyncTransforms(); }
            // 石板頂面高度圖，6 公分一格；埋在泥土底下看不見的石板不算（不然泥土上的草會被一起拿掉）
            public (Texture2D t, Vector4 r) Bake(string path)
            {
                const float S = .06f; var b = new Bounds(); bool f = true; foreach (var (g, _, c) in tmp) { if (g.layer != 31) continue; var q = c.bounds; if (q.max.z < -115 || Mathf.Abs(q.center.x) > 90) continue; if (f) { b = q; f = false; } else b.Encapsulate(q); } float x0 = Mathf.Max(b.min.x, -90), z0 = Mathf.Max(b.min.z, -115), x1 = Mathf.Min(b.max.x, 90), z1 = Mathf.Min(b.max.z, 60); int w = Mathf.CeilToInt((x1 - x0) / S), h = Mathf.CeilToInt((z1 - z0) / S);
                var d = new ushort[w * h]; int hit = 0; ushort none = Mathf.FloatToHalf(-100); for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) { if (Physics.Raycast(new Vector3(x0 + (i + .5f) * S, 4, z0 + (j + .5f) * S), Vector3.down, out var q, 9, 1 << 31) && !(Physics.Raycast(new Vector3(x0 + (i + .5f) * S, 4, z0 + (j + .5f) * S), Vector3.down, out var q2, 9, 1 << 30) && q2.point.y > q.point.y - .004f)) { d[j * w + i] = Mathf.FloatToHalf(q.point.y); hit++; } else d[j * w + i] = none; }
                var t = new Texture2D(w, h, TextureFormat.RHalf, false, true) { name = "PaveTop", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp }; t.SetPixelData(d, 0); t.Apply(false, false); AssetDatabase.DeleteAsset(path); AssetDatabase.CreateAsset(t, path); Debug.Log($"A12 pave map {w}x{h} x {x0:F0}..{x1:F0} z {z0:F0}..{z1:F0} covered {100f * hit / d.Length:F0}%"); return (t, new Vector4(x0, z0, 1 / (w * S), 1 / (h * S)));
            }
            public void Dispose() { foreach (var (g, l, c) in tmp) { Object.DestroyImmediate(c); g.layer = l; } }
        }
        // 每根草記住自己的根在哪（存在第 4 組貼圖座標）
        static Mesh Rooted(Mesh m, Vector3 up, A1MeshPack pack)
        {
            var v = m.vertices; var weld = new Dictionary<Vector3Int, int>(); var id = new int[v.Length]; for (int i = 0; i < v.Length; i++) { var k = Vector3Int.RoundToInt(v[i] * 20000); if (!weld.TryGetValue(k, out int w)) weld[k] = w = weld.Count; id[i] = w; } var p = Enumerable.Range(0, weld.Count).ToArray(); int Find(int a) { while (p[a] != a) a = p[a] = p[p[a]]; return a; }
            var T = m.triangles; for (int i = 0; i < T.Length; i += 3) { int a = Find(id[T[i]]); p[Find(id[T[i + 1]])] = a; p[Find(id[T[i + 2]])] = a; } var low = new Dictionary<int, (float h, Vector3 q)>(); for (int i = 0; i < v.Length; i++) { int r = Find(id[i]); float h = Vector3.Dot(v[i], up); if (!low.TryGetValue(r, out var l) || h < l.h) low[r] = (h, v[i]); }
            var uv = new Vector4[v.Length]; for (int i = 0; i < v.Length; i++) { var q = low[Find(id[i])].q; uv[i] = new Vector4(q.x, q.y, q.z, 2); } var n = Object.Instantiate(m); n.name = m.name + "_r"; n.SetUVs(3, uv); AssetDatabase.AddObjectToAsset(n, pack); return n;
        }
        static (Texture2D t, Vector4 r) paveMap;
        public static void RootDbg()
        {
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath("Assets/YunJing/Generated/A2/A12_Clip.asset")) if (o is Mesh m && m.name.EndsWith("_r")) { var uv = new List<Vector4>(); m.GetUVs(3, uv); var v = m.vertices; var d = new Dictionary<Vector3, float>(); for (int i = 0; i < v.Length; i++) { var q = (Vector3)uv[i]; float r = (v[i] - q).magnitude; d[q] = d.TryGetValue(q, out float e) ? Mathf.Max(e, r) : r; } var l = d.Values.OrderBy(x => x).ToList(); Debug.Log($"A12 root {m.name} tris {m.GetIndexCount(0) / 3} roots {l.Count} reach med {l[l.Count / 2]:F2} p90 {l[(int)(l.Count * .9f)]:F2} max {l[l.Count - 1]:F2} size {m.bounds.size:F2} w {uv[0].w}"); }
        }
        static void Faster(Transform root, A1MeshPack pack)
        {
            using (var pave = new Pave(root)) paveMap = pave.Bake("Assets/YunJing/Generated/A2/PaveTop.asset"); int rooted = 0;
            // 樹、花叢、村裡重複的小物件
            var fd = root.GetComponentInChildren<A1Field>(true); var B = new Bag(); foreach (var k in fd.kinds) { var L = new List<(Matrix4x4, Vector4)>(); for (int i = k.start; i < k.start + k.count; i++) if (fd.matrices[i].m23 >= fd.minZ) L.Add((fd.matrices[i], Vector4.one)); Put(B, new A2World.Kind { name = k.name, lods = k.lods, thr = k.thr.Select((t, i) => i == k.thr.Length - 1 ? Mathf.Max(t, .0035f) : t * 1.12f).ToArray(), mat = k.material, leafy = k.leafy, shadow = true, size = k.size, radius = k.radius, centre = k.centre }, L, 24); }
            var W = Save(B, "A1_Things", root); W.shadowDist = 150; W.minShadow = .006f; W.regions = W.nextShadow = true; W.Load(); fd.enabled = false; int n1 = B.n;
            // 地上的草、碎石、稻子
            var sc = root.GetComponentInChildren<A1Scatter>(true); B = new Bag(); using (var r = new BinaryReader(new MemoryStream(sc.data.bytes)))
            {
                r.ReadChars(4); int ver = r.ReadInt32(), kinds = r.ReadInt32(); for (int k = 0; k < kinds; k++)
                {
                    int nb = r.ReadInt32(); r.ReadBytes(nb); if (ver >= 2) { nb = r.ReadInt32(); r.ReadBytes(nb); } int n = r.ReadInt32(); bool leaf = sc.hiNoShadow != null && k < sc.hiNoShadow.Length && sc.hiNoShadow[k]; var L = new List<(Matrix4x4, Vector4)>(n);
                    for (int j = 0; j < n; j++) { var m = Matrix4x4.identity; for (int a = 0; a < 3; a++) for (int c = 0; c < 4; c++) m[a, c] = r.ReadSingle(); var t = new Vector4(r.ReadSingle(), r.ReadSingle(), r.ReadSingle(), r.ReadSingle()); float z = m.m23; if (z < sc.minZ) continue; if (leaf && z < -115) { float w = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(-115, -178, z)); t.x *= Mathf.Lerp(1, 1.20f, w); t.y *= Mathf.Lerp(1, 1.03f, w); t.z *= Mathf.Lerp(1, .62f, w); } if (sc.locals != null && k < sc.locals.Length) m = m * sc.locals[k]; L.Add((m, t)); }
                    if (k >= sc.meshes.Length || sc.meshes[k] == null || L.Count == 0) continue; var hi = sc.meshesHi != null && k < sc.meshesHi.Length ? sc.meshesHi[k] : null; var lo = sc.meshes[k]; if (leaf) { var up = L[0].Item1.inverse.MultiplyVector(Vector3.up).normalized; lo = Rooted(lo, up, pack); if (hi) hi = Rooted(hi, up, pack); rooted++; } float wd = sc.kindWiden != null && k < sc.kindWiden.Length ? sc.kindWiden[k] : 1; if (wd > 1) { var q = Thin(lo, 2f, wd, pack); if (q) lo = q; } var f1 = Thin(lo, .34f, 1.65f, pack); var f2 = Thin(lo, .12f, 2.6f, pack); float far = sc.kindFar != null && k < sc.kindFar.Length && sc.kindFar[k] > 0 ? sc.kindFar[k] : 1;
                    var bn = lo.bounds; if (hi) bn.Encapsulate(hi.bounds); var ss = L.Select(q => q.Item1.lossyScale).Select(q => Mathf.Max(q.x, Mathf.Max(q.y, q.z))).OrderBy(q => q).ToList(); float md = ss[ss.Count / 2]; var lods = new List<Mesh>(); var ds = new List<float>(); if (hi) { lods.Add(hi); ds.Add(17); } lods.Add(lo); ds.Add(f1 ? 34 : 230 * far); if (f1) { lods.Add(f1); ds.Add(f2 ? 80 : 230 * far); } if (f1 && f2) { lods.Add(f2); ds.Add(230 * far); }
                    Put(B, new A2World.Kind { name = "S_" + k + "_" + lo.name, lods = lods.ToArray(), thr = ds.Select(d => md * 1.07f / d).ToArray(), mat = sc.kindMaterials != null && k < sc.kindMaterials.Length && sc.kindMaterials[k] ? sc.kindMaterials[k] : sc.material, leafy = false, shadow = !leaf, thin = true, size = 1, radius = bn.extents.magnitude, centre = bn.center }, L, 12.5f);
                }
            }
            W = Save(B, "A1_Ground", root); W.shadowDist = 45; W.minShadow = .004f; W.thinFrom = 70; W.thinTo = 230; W.thinMin = .4f; W.Load(); sc.canopyOnly = true; sc.Load();
            // 小東西（籃子、罐子…）離太遠就不畫；用圖層的距離剔除
            int sm = 0, mid = 0; foreach (Transform h in root.Find("Cells")) { var rs = h.GetComponentsInChildren<Renderer>(true); if (rs.Length == 0 || System.Text.RegularExpressions.Regex.IsMatch(h.name, "Roof|_M_|V_Hills|A1F_|A1C_|Crown|Wood|Tile")) continue; foreach (var r in rs) { float d = r.bounds.size.magnitude; int ly = d < 9 ? 28 : d < 22 ? 29 : 0; if (ly == 0) continue; r.gameObject.layer = ly; if (ly == 28) sm++; else mid++; } }
            Debug.Log("A12 rooted kinds " + rooted); AssetDatabase.SaveAssets(); Debug.Log($"A12 faster things {n1} ground {B.n} kinds {B.K.Count} small {sm} mid {mid} | " + string.Join(" ", B.K.Select(k => $"{k.name}:{k.count}:{string.Join("/", k.lods.Select(l => l.GetIndexCount(0) / 3))}")));
        }
        static A12Blend.Look Grab()
        {
            var s = RenderSettings.sun; var k = Object.FindFirstObjectByType<A2Look>(); var L = new A12Blend.Look { toSun = -s.transform.forward, light = s.color, intensity = s.intensity, sky = RenderSettings.ambientSkyColor, side = RenderSettings.ambientEquatorColor, ground = RenderSettings.ambientGroundColor, fog = RenderSettings.fogColor, fogDensity = RenderSettings.fog ? RenderSettings.fogDensity : 0 };
            if (k) { L.sun = k.sun; L.sunPower = k.sunPower; L.up = k.ambUp; L.sideA = k.ambSide; L.down = k.ambDown; L.haze = k.haze; L.grade = k.grade; } Debug.Log($"A12 look sun {L.light} {L.intensity} sky {L.sky} side {L.side} ground {L.ground} fog {L.fog} {L.fogDensity}"); return L;
        }
        static void Tune(A12Blend b)
        {   // A1 是高太陽的白天：A2 的草木在村口也用同樣的光
            var L = b.a1; L.sun = new Color(1f, .84f, .62f); L.sunPower = 4.9f; L.up = new Vector3(.42f, .52f, .74f); L.sideA = new Vector3(.32f, .35f, .40f); L.down = new Vector3(.16f, .14f, .08f); L.haze = new Vector4(.0009f, 16, .35f, .85f); L.grade = b.a2.grade; b.a1 = L; var M = b.a2; M.fog = new Color(.56f, .64f, .74f); M.fogDensity = .00105f; b.a2 = M;
        }
        public static void ViewsOnly() { EditorSceneManager.OpenScene(Joined, OpenSceneMode.Single); var b = Object.FindFirstObjectByType<A12Blend>(); b.a1.sun = default; Tune(b); Views(b); }
        static void Views(A12Blend b)
        {
            Directory.CreateDirectory(Cap); var g = new GameObject("vcam", typeof(Camera)); var cam = g.GetComponent<Camera>(); cam.farClipPlane = 2500; cam.nearClipPlane = .1f; cam.fieldOfView = 50; cam.clearFlags = CameraClearFlags.Skybox; var cd = g.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>(); cd.requiresDepthTexture = true; cd.requiresColorTexture = true; Object.FindFirstObjectByType<A1Scatter>().Load(); foreach (var w in Object.FindObjectsByType<A2World>(FindObjectsSortMode.None)) w.Load();
            foreach (var c in Object.FindObjectsByType<Camera>(FindObjectsSortMode.None)) if (c != cam) c.gameObject.SetActive(false);
            foreach (var (n, p, q) in new[] { ("N1", new Vector3(-7.5f, 2.4f, -262), new Vector3(-6, 2.6f, -180)), ("N2", new Vector3(-7, 2.8f, -214), new Vector3(-5, 2.4f, -150)), ("N3", new Vector3(-6.2f, 3.3f, -184), new Vector3(-2, 1.8f, -120)), ("S1", new Vector3(-3, 1.9f, -146), new Vector3(-7, 2.4f, -215)), ("S2", new Vector3(-6, 3.4f, -172), new Vector3(-8, .4f, -240)), ("E1", new Vector3(26, 4.6f, -192), new Vector3(-30, 1.5f, -172)), ("W1", new Vector3(-78, 3.4f, -160), new Vector3(-122, -1, -204)), ("H1", new Vector3(20, 48, -255), new Vector3(-10, 0, -150)) })
            { cam.transform.SetPositionAndRotation(p, Quaternion.LookRotation(q - p)); b.At(p.z); b.Cull(cam); var rt = new RenderTexture(1500, 844, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 }; cam.targetTexture = rt; for (int i = 0; i < 4; i++) cam.Render(); RenderTexture.active = rt; var t = new Texture2D(1500, 844, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 1500, 844), 0, 0); t.Apply(); File.WriteAllBytes(Cap + n + ".png", t.EncodeToPNG()); RenderTexture.active = null; cam.targetTexture = null; rt.Release(); }
            Object.DestroyImmediate(g); Debug.Log("A12 views done");
        }
        // A1 村子的碰撞：規則跟主角在村裡那版一樣（樹葉、草、旗子不擋），範圍改成整個村子；外圍加看不見的牆
        public static void Colliders(Transform root, Transform a2)
        {
            const System.Text.RegularExpressions.RegexOptions I = System.Text.RegularExpressions.RegexOptions.IgnoreCase; int nc = 0; long tris = 0; bool M(string s, string p) => System.Text.RegularExpressions.Regex.IsMatch(s, p, I);
            foreach (var mr in root.Find("Cells").GetComponentsInChildren<MeshRenderer>(true))
            {
                if (mr.name != "LOD0" || mr.GetComponent<Collider>()) continue; var cn = mr.transform.parent.name + " " + mr.transform.parent.parent.name; if (M(cn, "Crown|Leaf|Leaves|Tree|TR\\d|Bamboo|Vine|Ivy|Grass|Fern|Flower|Shrub|Bush|Lantern|Flag|Banner|Bunting|Rope|Strand|_veg_|_dry_|Corn|Chil|Herb|Garlic|Onion|Straw|Reed|Paper|Wisp|Smoke|Twig|Seed|Petal|Moss|Weed|Rice|Wheat|Bean|_w ")) continue;
                var b = mr.bounds; var c = new Vector3(-5, b.center.y, -80); var q = b.ClosestPoint(c); if (Mathf.Abs(q.x + 5) > 105 || q.z > 45) continue; var m = mr.GetComponent<MeshFilter>().sharedMesh; if (!m) continue; long full = m.GetIndexCount(0) / 3;
                if (full > 1500 && !M(cn, "Pave|Ground|Terrain|Road|Step|Stair|Floor|Soil|Bank|Bridge|Earth|_s ")) foreach (Transform sib in mr.transform.parent) { var f2 = sib.GetComponent<MeshFilter>(); if (sib.name.StartsWith("LOD") && f2 && f2.sharedMesh && f2.sharedMesh.GetIndexCount(0) > 90 && f2.sharedMesh.GetIndexCount(0) < m.GetIndexCount(0)) m = f2.sharedMesh; }
                mr.gameObject.AddComponent<MeshCollider>().sharedMesh = m; nc++; tris += m.GetIndexCount(0) / 3;
            }
            var g = a2.Find("Colliders"); foreach (Transform t in g.Cast<Transform>().ToList()) if (t.name == "edge" && t.position.z > -200 && Mathf.Abs(t.position.x + 27) < 5) Object.DestroyImmediate(t.gameObject);
            foreach (var (c, s) in new[] { (new Vector3(-112, 0, -65), new Vector3(2, 80, 230)), (new Vector3(102, 0, -65), new Vector3(2, 80, 230)), (new Vector3(-5, 0, 48), new Vector3(220, 80, 2)), (new Vector3(-167, 0, -180), new Vector3(112, 80, 2)), (new Vector3(135, 0, -180), new Vector3(68, 80, 2)) }) { var o = new GameObject("edge1"); o.transform.SetParent(g); o.transform.position = c; o.AddComponent<BoxCollider>().size = s; }
            var fd = root.GetComponentInChildren<A1Field>(true); int nt = 0; foreach (var k in fd.kinds) if (M(k.name, "Wood|Bark|Trunk|Culm|TR\\d") && !M(k.name, "Leaf|Leaves|Card")) for (int i = k.start; i < k.start + k.count; i++) { var p = (Vector3)fd.matrices[i].GetColumn(3); if (p.z < Seam || p.z > 45 || Mathf.Abs(p.x + 5) > 105 || k.size * fd.matrices[i].lossyScale.y < 3) continue; var o = new GameObject("t_" + k.name); o.transform.SetParent(g); o.transform.position = p; var cc = o.AddComponent<CapsuleCollider>(); cc.radius = .32f; cc.height = 4; cc.center = Vector3.up * 1.8f; nt++; }
            Debug.Log($"A12 colliders {nc} tris {tris} trunks {nt} kinds " + string.Join(",", fd.kinds.Select(k => k.name).Take(40)));
        }
        public static void BuildGame()
        {
            PlayerSettings.enableFrameTimingStats = true; var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { "Assets/YunJing/Generated/A2/A12_HeroineTrial.unity" }, target = BuildTarget.StandaloneWindows64, locationPathName = "D:/chengtian/1-進行中/a12-play/A12Play.exe", options = BuildOptions.None }); foreach (var st in r.steps) foreach (var ms in st.messages) if (ms.type == LogType.Error || ms.type == LogType.Exception || ms.type == LogType.Assert) Debug.Log($"A12 game message [{st.name}] {ms.type}: {ms.content}"); Debug.Log($"A12 game {r.summary.result} {r.summary.totalSize / 1048576} MB errors {r.summary.totalErrors}"); if (r.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) EditorApplication.Exit(1);
        }
        public static void Probe()
        {
            Directory.CreateDirectory(Cap); var sb = new StringBuilder(); var c = new Vector3(0, 0, -170);
            var s1 = EditorSceneManager.OpenScene(A1, OpenSceneMode.Single); foreach (var r in s1.GetRootGameObjects()) { sb.AppendLine("ROOT " + r.name + " " + string.Join(",", r.GetComponents<Component>().Select(x => x.GetType().Name))); foreach (Transform t in r.transform) sb.AppendLine("   " + t.name + " ch " + t.childCount + " " + string.Join(",", t.GetComponents<Component>().Select(x => x.GetType().Name))); }
            var l = RenderSettings.sun; sb.AppendLine($"sun {l?.name} fwd {l?.transform.forward} int {l?.intensity} col {l?.color} fog {RenderSettings.fog} {RenderSettings.fogDensity} {RenderSettings.fogColor} sky {RenderSettings.skybox?.name} amb {RenderSettings.ambientMode} {RenderSettings.ambientLight}");
            foreach (var mr in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)) { var b = mr.bounds; if (b.min.z < -100 && b.size.magnitude > 12 && (mr.name == "LOD0" || !mr.name.StartsWith("LOD"))) sb.AppendLine($"S {mr.transform.parent?.parent?.name}/{mr.transform.parent?.name}/{mr.name} x {b.min.x:F0}..{b.max.x:F0} z {b.min.z:F0}..{b.max.z:F0} y {b.min.y:F1}..{b.max.y:F1}"); }
            Ortho("top_a1", c, 110, 1600, 1100);
            float Hit(float x, float z) { float best = -99; foreach (var mf in s1.GetRootGameObjects()[0].GetComponentsInChildren<MeshFilter>()) { } return best; }
            EditorSceneManager.OpenScene(A2, OpenSceneMode.Single); Ortho("top_a2", c, 110, 1600, 1100); EditorSceneManager.OpenScene(A1, OpenSceneMode.Additive); Ortho("top_both", c, 110, 1600, 1100); File.WriteAllText(Cap + "probe.txt", sb.ToString()); Debug.Log("A12 probe done");
        }
    }
}
