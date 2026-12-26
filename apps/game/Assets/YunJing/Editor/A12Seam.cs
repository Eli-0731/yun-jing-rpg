// 12/26 接縫的溪底：村子那邊的鵝卵石鋪到交界就斷了 → 把最後 30 公尺的石頭鏡射過去，沿著官道的溪走，越遠越少
using System.Collections.Generic; using System.IO; using System.Linq; using UnityEditor; using UnityEngine;
namespace YunJing.Editor
{
    static class A12Seam
    {
        const float Z = -177f, Len = 30f;
        public static void Pebbles(Transform root, Transform a2)
        {
            var W = root.GetComponentsInChildren<A2World>(true).First(w => w.name == "A1_Ground"); var b = W.data.bytes; int n = System.BitConverter.ToInt32(b, 4); var F = new float[n * 15]; System.Buffer.BlockCopy(b, 12, F, 0, F.Length * 4);
            int nx, nz; float x0, z0, s; short[] lv; using (var r = new BinaryReader(File.OpenRead("Assets/YunJing/Generated/A2/Wade.bytes"))) { nx = r.ReadInt32(); nz = r.ReadInt32(); x0 = r.ReadSingle(); z0 = r.ReadSingle(); s = r.ReadSingle(); lv = new short[nx * nz]; for (int i = 0; i < lv.Length; i++) lv[i] = r.ReadInt16(); }
            float L(float x, float z) { int i = Mathf.RoundToInt((x - x0) / s), j = Mathf.RoundToInt((z - z0) / s); if (i < 0 || j < 0 || i >= nx || j >= nz) return -99; var v = lv[i * nz + j]; return v <= -9000 ? -99 : v * .01f; }
            var tmp = new List<(GameObject g, int l, MeshCollider c)>(); void Col(MeshRenderer mr, int layer) { var m = mr.GetComponent<MeshFilter>()?.sharedMesh; if (!m) return; var c = mr.gameObject.AddComponent<MeshCollider>(); c.sharedMesh = m; tmp.Add((mr.gameObject, mr.gameObject.layer, c)); mr.gameObject.layer = layer; }
            var near = new Bounds(new Vector3(-105, 0, Z), new Vector3(90, 60, 80)); var rx = new System.Text.RegularExpressions.Regex("V_Hills|A1F_|A1C_-?\\d+_-?\\d+_s|M_Earth|Ground|Terrain");
            foreach (var mr in root.Find("Cells").GetComponentsInChildren<MeshRenderer>(true)) if (mr.name == "LOD0" && mr.bounds.Intersects(near) && rx.IsMatch(mr.transform.parent.name + mr.transform.parent.parent.name)) Col(mr, 31);
            foreach (var mr in a2.GetComponentsInChildren<MeshRenderer>(true)) if (mr.sharedMaterial && mr.sharedMaterial.name == "ground" && mr.bounds.Intersects(near) && (mr.name == "L0" || !mr.name.StartsWith("L"))) Col(mr, 30);
            Physics.SyncTransforms(); bool Bed(float x, float z, int layer, out float y) { bool h = Physics.Raycast(new Vector3(x, 20, z), Vector3.down, out var q, 60, 1 << layer); y = q.point.y; return h; }
            // 每一排溪水的中線和寬度
            var row = new Dictionary<int, (float c, float w)>(); (float c, float w) Row(float z) { int j = Mathf.RoundToInt((z - z0) / s); if (row.TryGetValue(j, out var o)) return o; float a = 1e9f, e = -1e9f; for (float x = -150; x < -70; x += s) { float l = L(x, z), g; if (l < -90 || !Bed(x, z, z > Z ? 31 : 30, out g) || g > l) continue; a = Mathf.Min(a, x); e = Mathf.Max(e, x); } return row[j] = e > a ? ((a + e) / 2, e - a) : (0, 0); }
            var B = new A12Join.Bag(); var rnd = new System.Random(12); int seen = 0, put = 0; foreach (var k in W.kinds)
            {
                if (!k.name.Contains("A1K_c") && !k.name.Contains("A1K_r") && !k.name.Contains("A1K_b")) continue; var o = new List<(Matrix4x4, Vector4)>();
                for (int i = k.start; i < k.start + k.count; i++)
                {
                    int q = i * 15; var m = Matrix4x4.identity; for (int r = 0; r < 3; r++) for (int c = 0; c < 4; c++) m[r, c] = F[q + r * 4 + c]; float x = m.m03, y = m.m13, z = m.m23; if (z < Z || z > Z + Len || x > -70) continue; float l = L(x, z); if (l < -90 || y > l + .15f) continue; seen++; float z2 = 2 * Z - z, t = (z - Z) / Len; if (rnd.NextDouble() < t * t * .9f) continue;
                    var A = Row(z); var C = Row(z2); if (A.w < 1 || C.w < 1) continue; float x2 = C.c + (x - A.c) / A.w * C.w; if (!Bed(x, z, 31, out float h1) || !Bed(x2, z2, 30, out float h2)) continue; float l2 = L(x2, z2); if (l2 < -90 || h2 > l2 + .1f) continue; m.m03 = x2; m.m23 = z2; m.m13 = h2 + Mathf.Clamp(y - h1, -.25f, .15f); o.Add((m, new Vector4(F[q + 12], F[q + 13], F[q + 14], 1))); put++;
                }
                A12Join.Put(B, new A2World.Kind { name = k.name + "_seam", lods = k.lods, thr = k.thr, mat = k.mat, leafy = k.leafy, shadow = k.shadow, thin = k.thin, size = k.size, radius = k.radius, centre = k.centre }, o, 12.5f);
            }
            foreach (var (g, l, c) in tmp) { Object.DestroyImmediate(c); g.layer = l; }
            Debug.Log($"A12 seam pebbles near {seen} placed {put} colliders {tmp.Count} widths {Row(Z + 5).w:F1} {Row(Z - 5).w:F1} {Row(Z - 25).w:F1}"); if (B.n == 0) return; var S = A12Join.Save(B, "Seam_Pebbles", root); S.shadowDist = 45; S.minShadow = .004f; S.thinFrom = 70; S.thinTo = 230; S.thinMin = .4f; S.Load();
        }
    }
}
