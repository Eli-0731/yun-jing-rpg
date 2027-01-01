// 村子走得到的範圍檢查：從廣場用跟主角一樣大的膠囊往外擴散，找出走不進去的地方、掉下去出不來的地方、被什麼擋住
//   -executeMethod YunJing.Editor.A12Reach.Run  → Captures/A12/reach.bin、reach_top.png、reach.txt
using System.Collections.Generic; using System.IO; using System.Linq; using UnityEditor; using UnityEditor.SceneManagement; using UnityEngine;
namespace YunJing.Editor
{
    public static class A12Reach
    {
        const float X0 = -110, X1 = 100, Z0 = -176, Z1 = 46, S = .35f, R = .24f, H = 1.32f, STEP = .35f, SLOPE = 47;
        struct Node { public int i, j; public float y; public int comp; }
        static readonly RaycastHit[] hits = new RaycastHit[64]; static readonly Collider[] cols = new Collider[16];
        // 全圖水深：水面高 − 地面高，0.5 公尺一格（給涉水判斷用）
        public static void Water()
        {
            const string cap = "Captures/A12/"; EditorSceneManager.OpenScene("Assets/YunJing/Generated/A2/A12_HeroineTrial.unity", OpenSceneMode.Single); foreach (var p in Object.FindObjectsByType<HeroinePlayer>(FindObjectsSortMode.None)) p.gameObject.SetActive(false); foreach (var p in Object.FindObjectsByType<HeroineTarget>(FindObjectsSortMode.None)) p.gameObject.SetActive(false);
            const int L = 30; int nw = 0; var names = new SortedDictionary<string, string>();
            foreach (var mr in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None)) { var m = mr.sharedMaterial; if (!m || !m.shader || !System.Text.RegularExpressions.Regex.IsMatch(m.shader.name + " " + m.name, "Water|water|Paddy")) continue; if (mr.name.StartsWith("LOD") && mr.name != "LOD0") continue; var f = mr.GetComponent<MeshFilter>(); if (!f || !f.sharedMesh) continue; foreach (var c in mr.GetComponents<Collider>()) Object.DestroyImmediate(c); mr.gameObject.layer = L; mr.gameObject.AddComponent<MeshCollider>().sharedMesh = f.sharedMesh; nw++; names[m.name + " <" + m.shader.name + ">"] = $"{mr.bounds.min:F0}..{mr.bounds.max:F0}"; }
            Physics.SyncTransforms(); foreach (var k in names) Debug.Log("A12 water mat " + k.Key + " " + k.Value);
            float x0 = -150, z0 = -440, s = .5f; int nx = 540, nz = 972; using var w = new BinaryWriter(File.Create(cap + "water.bin")); w.Write(nx); w.Write(nz); w.Write(x0); w.Write(z0); w.Write(s); int wet = 0;
            for (int i = 0; i < nx; i++) for (int j = 0; j < nz; j++) { float x = x0 + i * s, z = z0 + j * s, wy = -99, gy = -99; int n = Physics.RaycastNonAlloc(new Vector3(x, 60, z), Vector3.down, hits, 120, 1 << L); for (int k = 0; k < n; k++) wy = Mathf.Max(wy, hits[k].point.y); if (wy > -90) { if (Physics.Raycast(new Vector3(x, wy + .02f, z), Vector3.down, out var h, 30, ~(1 << L), QueryTriggerInteraction.Ignore)) gy = h.point.y; wet++; } w.Write(wy); w.Write(gy); }
            Debug.Log($"A12 water meshes {nw} wet cells {wet}");
        }
        public static void Run()
        {
            const string cap = "Captures/A12/"; EditorSceneManager.OpenScene("Assets/YunJing/Generated/A2/A12_HeroineTrial.unity", OpenSceneMode.Single);
            foreach (var p in Object.FindObjectsByType<HeroinePlayer>(FindObjectsSortMode.None)) p.gameObject.SetActive(false); foreach (var p in Object.FindObjectsByType<HeroineTarget>(FindObjectsSortMode.None)) p.gameObject.SetActive(false); Physics.SyncTransforms();
            int nx = Mathf.RoundToInt((X1 - X0) / S), nz = Mathf.RoundToInt((Z1 - Z0) / S); var N = new List<Node>(); var at = new List<int>[nx * nz]; float WX(int i) => X0 + (i + .5f) * S; float WZ(int j) => Z0 + (j + .5f) * S;
            int Find(int i, int j, float y) { var l = at[i * nz + j]; if (l == null) return -1; foreach (var k in l) if (Mathf.Abs(N[k].y - y) < .3f) return k; return -1; }
            int Add(int i, int j, float y) { int k = N.Count; N.Add(new Node { i = i, j = j, y = y, comp = -1 }); (at[i * nz + j] ??= new List<int>()).Add(k); return k; }
            var block = new Dictionary<string, int>(); var blockAt = new Dictionary<int, string>();
            string Name(Collider c) { var t = c.transform; return c is BoxCollider || c is CapsuleCollider ? "[" + t.name + "]" : t.parent && t.parent.parent ? t.parent.parent.name + "/" + t.parent.name : t.name; }
            bool Clear(float x, float y, float z, out string who) { who = null; int n = Physics.OverlapCapsuleNonAlloc(new Vector3(x, y + R + .26f, z), new Vector3(x, y + H - R, z), R, cols, ~0, QueryTriggerInteraction.Ignore); if (n > 0) { who = Name(cols[0]); return false; } return true; }
            // 從 y 高度走到旁邊一格：回傳落腳高度；-999 擋住
            float To(float x, float z, float y, out string who) { who = null; if (!Physics.SphereCast(new Vector3(x, y + STEP + R + .03f, z), R * .6f, Vector3.down, out var h, 4.5f, ~0, QueryTriggerInteraction.Ignore)) { who = "(空)"; return -999; } float g = h.point.y; if (g - y > STEP + .02f) { who = Name(h.collider) + "(高)"; return -999; } if (Vector3.Angle(h.normal, Vector3.up) > SLOPE && Physics.Raycast(new Vector3(x, y + STEP + .3f, z), Vector3.down, out var h2, 4.5f) && Vector3.Angle(h2.normal, Vector3.up) > SLOPE) { who = Name(h.collider) + "(陡)"; return -999; } if (!Clear(x, g, z, out who)) return -999; return g; }
            var fwd = new List<List<int>>(); int comps = 0; var size = new List<int>();
            void Flood(int seed) { int c = comps++; int cnt = 0; var q = new Queue<int>(); q.Enqueue(seed); { var s = N[seed]; s.comp = c; N[seed] = s; }
                while (q.Count > 0) { int k = q.Dequeue(); cnt++; var a = N[k]; while (fwd.Count <= k) fwd.Add(null); var e = fwd[k] = new List<int>(8);
                    for (int di = -1; di <= 1; di++) for (int dj = -1; dj <= 1; dj++) { if ((di | dj) == 0) continue; int i = a.i + di, j = a.j + dj; if (i < 0 || j < 0 || i >= nx || j >= nz) continue; float g = To(WX(i), WZ(j), a.y, out var who); if (g < -900) { if (c == 0) { block[who] = block.TryGetValue(who, out var v) ? v + 1 : 1; blockAt[i * nz + j] = who; } continue; } int m = Find(i, j, g); if (m < 0) m = Add(i, j, g); e.Add(m); if (N[m].comp < 0) { var s = N[m]; s.comp = c; N[m] = s; q.Enqueue(m); } } }
                size.Add(cnt); }
            { Physics.Raycast(new Vector3(-13, 6, -20), Vector3.down, out var h, 60); int i = (int)((-13 - X0) / S), j = (int)((-20 - Z0) / S); Flood(Add(i, j, h.point.y)); }
            int mainN = N.Count; // 主區之外：每格所有能站的面
            for (int i = 0; i < nx; i++) for (int j = 0; j < nz; j++) { float x = WX(i), z = WZ(j); int n = Physics.RaycastNonAlloc(new Vector3(x, 60, z), Vector3.down, hits, 120, ~0, QueryTriggerInteraction.Ignore); if (n == 0) continue; float low = hits.Take(n).Min(q => q.point.y); for (int k = 0; k < n; k++) { var h = hits[k]; if (h.point.y > low + 1.6f || h.normal.y < .72f) continue; if (Find(i, j, h.point.y) >= 0) continue; if (!Clear(x, h.point.y, z, out _)) continue; Flood(Add(i, j, h.point.y)); } }
            // 出不來：主區裡走不回廣場的
            var rev = new List<int>[N.Count]; for (int k = 0; k < fwd.Count; k++) if (fwd[k] != null) foreach (var m in fwd[k]) (rev[m] ??= new List<int>()).Add(k); var ok = new bool[N.Count]; var qq = new Queue<int>(); qq.Enqueue(0); ok[0] = true; while (qq.Count > 0) { int k = qq.Dequeue(); if (rev[k] == null) continue; foreach (var m in rev[k]) if (!ok[m]) { ok[m] = true; qq.Enqueue(m); } }
            using (var w = new BinaryWriter(File.Create(cap + "reach.bin"))) { w.Write(nx); w.Write(nz); w.Write(X0); w.Write(Z0); w.Write(S); w.Write(N.Count); for (int k = 0; k < N.Count; k++) { w.Write(N[k].i); w.Write(N[k].j); w.Write(N[k].y); w.Write(N[k].comp); w.Write(ok[k] ? 1 : 0); } }
            using (var w = new StreamWriter(cap + "reach.txt")) { w.WriteLine($"nodes {N.Count} main {size[0]} ({size[0] * S * S:F0} m2) trapped {Enumerable.Range(0, N.Count).Count(k => N[k].comp == 0 && !ok[k])} comps {comps}"); foreach (var b in block.OrderByDescending(b => b.Value).Take(400)) w.WriteLine($"B\t{b.Value}\t{b.Key}"); foreach (var b in blockAt) w.WriteLine($"C\t{b.Key / nz}\t{b.Key % nz}\t{b.Value}"); }
            var g2 = new GameObject("o", typeof(Camera)); var cam = g2.GetComponent<Camera>(); cam.orthographic = true; cam.orthographicSize = 111; cam.transform.SetPositionAndRotation(new Vector3(-5, 200, -65), Quaternion.Euler(90, 0, 0)); cam.farClipPlane = 500; var rt = new RenderTexture(2100, 2220, 24); cam.targetTexture = rt; for (int i = 0; i < 3; i++) cam.Render(); RenderTexture.active = rt; var t = new Texture2D(2100, 2220, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 2100, 2220), 0, 0); t.Apply(); File.WriteAllBytes(cap + "reach_top.png", t.EncodeToPNG()); RenderTexture.active = null;
            Debug.Log($"A12 reach nodes {N.Count} main {size[0]} comps {comps}");
        }
    }
}
