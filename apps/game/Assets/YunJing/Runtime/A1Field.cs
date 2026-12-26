// 12/23 樹、花叢、竹子、村裡重複的小物件：不再是 3.5 萬個場景物件，改成一份清單，每格挑「看得到的、用哪一級精細度」，相同的一次畫完。
using System;
using UnityEngine;
using UnityEngine.Rendering;

namespace YunJing
{
    [ExecuteAlways]
    public class A1Field : MonoBehaviour
    {
        [Serializable] public class Kind
        {
            public string name; public Mesh[] lods; public float[] thr;   // thr[i]：畫面上的高度比例小於它就換下一級（最後一個＝不畫）
            public Material material; public bool leafy; public int start, count;
            public float size, radius; public Vector3 centre;
        }
        public Kind[] kinds; public Matrix4x4[] matrices;
        public float shadowDist = 260f, lodScale = 1f, minShadow = .005f;   // minShadow：畫面上比這矮的東西不投影

        A1Gpu gpu; Vector3[] c; float[] s; A1Gpu.Bucket[] on, off, only;   // on/only 依方位分 5 區（身邊、東、西、南、北）：近處那幾層影子就不用把遠處的樹再畫一遍
        public float nearBox = 30f, minZ = -1e9f;   // minZ：12/26 接 A2，比這更南邊的不畫
        void OnEnable() { Load(); RenderPipelineManager.beginCameraRendering += Draw; }
        void OnDisable() { RenderPipelineManager.beginCameraRendering -= Draw; gpu?.Dispose(); gpu = null; }

        public void Load()
        {
            gpu?.Dispose(); gpu = null;
            if (kinds == null || matrices == null || !A1Gpu.Supported) return;
            var d = new A1Gpu.Inst[matrices.Length]; c = new Vector3[d.Length]; s = new float[d.Length];
            foreach (var k in kinds) for (int i = k.start; i < k.start + k.count; i++)
            {
                var m = matrices[i]; d[i] = A1Gpu.Pack(m, Vector4.one); c[i] = m.MultiplyPoint3x4(k.centre);
                s[i] = Mathf.Sqrt(Mathf.Max(((Vector3)m.GetColumn(0)).sqrMagnitude, Mathf.Max(((Vector3)m.GetColumn(1)).sqrMagnitude, ((Vector3)m.GetColumn(2)).sqrMagnitude))); if (m.m23 < minZ) s[i] = 0;
            }
            gpu = new A1Gpu(d); on = B(); off = B(); only = B();
        }
        static A1Gpu.Bucket[] B() { var b = new A1Gpu.Bucket[25]; for (int i = 0; i < 25; i++) b[i] = new A1Gpu.Bucket(); return b; }

        void Draw(ScriptableRenderContext ctx, Camera cam)
        {
            if (gpu == null) return;
            var cp = cam.transform.position; float h = 1f / (2f * Mathf.Tan(cam.fieldOfView * .5f * Mathf.Deg2Rad));
            gpu.Cull(cam); gpu.Begin();
            foreach (var k in kinds)
            {
                int L = k.lods.Length; for (int l = 0; l < L; l++) { off[l].Clear(); for (int q = 0; q < 5; q++) { on[q * 5 + l].Clear(); only[q * 5 + l].Clear(); } }
                float cull = k.thr[L - 1] * lodScale;
                for (int i = k.start, e = k.start + k.count; i < e; i++)
                {
                    float dx = c[i].x - cp.x, dy = c[i].y - cp.y, dz = c[i].z - cp.z, dist = Mathf.Sqrt(dx * dx + dy * dy + dz * dz);
                    float rel = k.size * s[i] * h / Mathf.Max(dist, .01f);
                    if (rel < cull) continue;
                    float r = k.radius * s[i]; bool vis = gpu.Visible(c[i], r), cast = dist - r < shadowDist && rel > minShadow;
                    if (!vis && !(cast && gpu.ShadowVisible(c[i], r, 60f))) continue;
                    int l = 0; while (l < L - 1 && rel < k.thr[l] * lodScale) l++;
                    int sl = k.leafy || l > 0 ? Mathf.Min(l + 1, L - 1) : l, q = 5 * (dx > nearBox ? 1 : dx < -nearBox ? 2 : dz > nearBox ? 3 : dz < -nearBox ? 4 : 0);   // 葉子的影子用下一級：形狀看不出差別，面數少很多
                    if (vis) { if (cast && sl == l) on[q + l].Add(i, c[i], r); else { off[l].Add(i, c[i], r); if (cast) only[q + sl].Add(i, c[i], r); } }
                    else only[q + sl].Add(i, c[i], r);
                }
                for (int l = 0; l < L; l++)
                {
                    gpu.Push(off[l], k.lods[l], k.material, ShadowCastingMode.Off);
                    for (int q = 0; q < 5; q++) { gpu.Push(on[q * 5 + l], k.lods[l], k.material, ShadowCastingMode.On); gpu.Push(only[q * 5 + l], k.lods[l], k.material, ShadowCastingMode.ShadowsOnly); }
                }
            }
            gpu.End(cam);
        }
    }
}
