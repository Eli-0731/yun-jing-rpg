// 12/23 大量重複物件一次畫完：位置放在顯示卡的緩衝區，每格只送「要畫哪些編號」。A1Scatter（草石稻子）和 A1Field（樹、花、物件）共用。
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace YunJing
{
    public sealed class A1Gpu : IDisposable
    {
        public struct Inst { public Vector4 r0, r1, r2, tint; }
        public static Inst Pack(in Matrix4x4 m, Vector4 tint) { tint.w = m.determinant < 0 ? -1 : 1; return new Inst { r0 = m.GetRow(0), r1 = m.GetRow(1), r2 = m.GetRow(2), tint = tint }; }

        public sealed class Bucket   // 一次畫的一批：同網格、同材質、同投影方式
        {
            public int[] ids = new int[64]; public int n; public Vector3 lo, hi;
            public void Clear() { n = 0; lo = Vector3.positiveInfinity; hi = Vector3.negativeInfinity; }
            public void Add(int id, Vector3 c, float r) { if (n == ids.Length) Array.Resize(ref ids, n * 2); ids[n++] = id; var e = new Vector3(r, r, r); lo = Vector3.Min(lo, c - e); hi = Vector3.Max(hi, c + e); }
            public void AddRange(int start, int count, in Bounds b)
            {
                if (n + count > ids.Length) Array.Resize(ref ids, Mathf.NextPowerOfTwo(n + count));
                for (int i = 0; i < count; i++) ids[n + i] = start + i;
                n += count; lo = Vector3.Min(lo, b.min); hi = Vector3.Max(hi, b.max);
            }
        }
        struct Draw { public Mesh mesh; public Material mat; public int start, count; public ShadowCastingMode sh; public Bounds b; }

        GraphicsBuffer inst, idx; int[] all = new int[1 << 16]; int used;
        readonly List<Draw> draws = new List<Draw>(); readonly List<MaterialPropertyBlock> blocks = new List<MaterialPropertyBlock>();
        readonly Dictionary<Material, Material> mats = new Dictionary<Material, Material>(), fades = new Dictionary<Material, Material>();   // fades：會在鏡頭前變透明的那一份（只有近處的樹用，因為會讓顯示卡少一種加速）
        static readonly int InstId = Shader.PropertyToID("_A1Inst"), IdxId = Shader.PropertyToID("_A1Idx"), BaseId = Shader.PropertyToID("_A1Base");

        public static bool Supported => SystemInfo.maxComputeBufferInputsVertex >= 2;
        public A1Gpu(Inst[] data) { inst = new GraphicsBuffer(GraphicsBuffer.Target.Structured, Mathf.Max(1, data.Length), 64); inst.SetData(data); }
        public void Dispose()
        {
            inst?.Dispose(); idx?.Dispose(); inst = idx = null;
            foreach (var m in mats.Values) if (m) { if (Application.isPlaying) UnityEngine.Object.Destroy(m); else UnityEngine.Object.DestroyImmediate(m); }
            foreach (var m in fades.Values) if (m) { if (Application.isPlaying) UnityEngine.Object.Destroy(m); else UnityEngine.Object.DestroyImmediate(m); }
            mats.Clear(); fades.Clear();
        }
        Material Mat(Material m, bool fade = false)
        {
            if (fade) { if (!fades.TryGetValue(m, out var f) || f == null) { f = new Material(m) { enableInstancing = false, hideFlags = HideFlags.HideAndDontSave }; f.EnableKeyword("_A1BUF"); f.EnableKeyword("_CAMFADE"); fades[m] = f; } return f; }
            if (!mats.TryGetValue(m, out var c) || c == null) { c = new Material(m) { enableInstancing = false, hideFlags = HideFlags.HideAndDontSave }; c.EnableKeyword("_A1BUF"); mats[m] = c; }
            return c;
        }
        public void Begin() { used = 0; draws.Clear(); }
        public void Push(Bucket k, Mesh mesh, Material mat, ShadowCastingMode sh)
        {
            if (k.n == 0 || mesh == null || mat == null) return;
            if (used + k.n > all.Length) Array.Resize(ref all, Mathf.NextPowerOfTwo(used + k.n));
            Array.Copy(k.ids, 0, all, used, k.n);
            var b = new Bounds(); b.SetMinMax(k.lo, k.hi);
            draws.Add(new Draw { mesh = mesh, mat = Mat(mat), start = used, count = k.n, sh = sh, b = b }); used += k.n;
        }
        // 12/26 A2：編號已經由多核心排好放在一個陣列裡，直接登記「從哪裡開始、幾個」
        public void PushRange(int start, int count, Vector3 lo, Vector3 hi, Mesh mesh, Material mat, ShadowCastingMode sh, bool fade = false) { if (count == 0 || mesh == null || mat == null) return; var b = new Bounds(); b.SetMinMax(lo, hi); draws.Add(new Draw { mesh = mesh, mat = Mat(mat, fade), start = start, count = count, sh = sh, b = b }); }
        public void End(Camera cam, Unity.Collections.NativeArray<int> ids, int n)
        {
            if (n == 0) return; if (idx == null || idx.count < n) { idx?.Dispose(); idx = new GraphicsBuffer(GraphicsBuffer.Target.Structured, Mathf.NextPowerOfTwo(n), 4); }
            idx.SetData(ids, 0, 0, n); Submit(cam);
        }
        public Plane[] Planes => pl; public Vector3 Sun => sun;
        public void End(Camera cam)
        {
            if (used == 0) return;
            if (idx == null || idx.count < used) { idx?.Dispose(); idx = new GraphicsBuffer(GraphicsBuffer.Target.Structured, Mathf.NextPowerOfTwo(used), 4); }
            idx.SetData(all, 0, 0, used); Submit(cam);
        }
        void Submit(Camera cam)
        {
            for (int i = 0; i < draws.Count; i++)
            {
                if (i >= blocks.Count) blocks.Add(new MaterialPropertyBlock());
                var d = draws[i]; var p = blocks[i]; p.SetBuffer(InstId, inst); p.SetBuffer(IdxId, idx); p.SetInteger(BaseId, d.start);
                var rp = new RenderParams(d.mat) { camera = cam, matProps = p, shadowCastingMode = d.sh, receiveShadows = true, worldBounds = d.b };
                for (int s = 0; s < d.mesh.subMeshCount; s++) Graphics.RenderMeshPrimitives(rp, d.mesh, s, d.count);
            }
        }

        // 鏡頭看得到嗎；看不到的話，它的影子會不會掉進畫面（沿太陽方向拉長 reach 公尺再測一次）
        readonly Plane[] pl = new Plane[6]; Vector3 sun; 
        public void Cull(Camera cam) { GeometryUtility.CalculateFrustumPlanes(cam, pl); var s = RenderSettings.sun; sun = s ? s.transform.forward : Vector3.down; }
        public bool Visible(Vector3 c, float r) { for (int i = 0; i < 6; i++) if (pl[i].normal.x * c.x + pl[i].normal.y * c.y + pl[i].normal.z * c.z + pl[i].distance < -r) return false; return true; }
        public bool ShadowVisible(Vector3 c, float r, float reach)
        {
            for (int i = 0; i < 6; i++) { var n = pl[i].normal; float a = n.x * c.x + n.y * c.y + n.z * c.z + pl[i].distance, b = a + (n.x * sun.x + n.y * sun.y + n.z * sun.z) * reach; if (a < -r && b < -r) return false; }
            return true;
        }
    }
}
