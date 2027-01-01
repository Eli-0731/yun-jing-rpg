// 涉水：場景上放一個，讀水面高度格（A12Reach.Water 量出來的）。主角在淺水變慢、起漣漪和水花；水深超過 MaxDepth 就走不下去，但掉進去可以慢慢走上岸
using System; using System.Collections.Generic; using UnityEngine;
namespace YunJing
{
    public sealed class HeroineWater : MonoBehaviour
    {
        public const float MaxDepth = .72f, None = -999f;
        public TextAsset data; public Material mat; public static HeroineWater I; public static int Rings, Drops;
        byte[] b; int nx, nz; float x0, z0, s; Transform hero; HeroinePlayer pl; Vector3 last; float owed, idle, wasDepth, air; Mesh mesh; float side = 1;
        struct Ring { public Vector3 p; public float age, life, r0, r1, a; } readonly List<Ring> rings = new List<Ring>();
        struct Drop { public Vector3 p, v; public float age, life, r; } readonly List<Drop> drops = new List<Drop>();
        readonly List<Vector3> V = new List<Vector3>(); readonly List<Vector4> T = new List<Vector4>(); readonly List<int> X = new List<int>();
        void OnEnable() { I = this; b = data ? data.bytes : null; if (b != null) { nx = BitConverter.ToInt32(b, 0); nz = BitConverter.ToInt32(b, 4); x0 = BitConverter.ToSingle(b, 8); z0 = BitConverter.ToSingle(b, 12); s = BitConverter.ToSingle(b, 16); } mesh = new Mesh { name = "waterfx" }; mesh.MarkDynamic(); }
        void OnDisable() { if (I == this) I = null; }
        // 這個位置的水面高度（沒有水＝None）
        public static float Level(Vector3 p) { var w = I; if (!w || w.b == null) return None; int i = Mathf.RoundToInt((p.x - w.x0) / w.s), j = Mathf.RoundToInt((p.z - w.z0) / w.s); if (i < 0 || j < 0 || i >= w.nx || j >= w.nz) return None; short v = BitConverter.ToInt16(w.b, 20 + (i * w.nz + j) * 2); return v == short.MinValue ? None : v * .01f; }
        // 站在 p（腳的高度）泡在水裡多深
        public static float At(Vector3 p) { float y = Level(p); return y < -900 ? 0 : Mathf.Max(0, y - p.y); }
        // 走到 p 之後腳會踩到多深（往下找地面、橋面、石頭）
        static float Ahead(Vector3 p) { float y = Level(p); if (y < -900) return 0; return Physics.Raycast(p + Vector3.up * .6f, Vector3.down, out var h, 6f, ~0, QueryTriggerInteraction.Ignore) ? Mathf.Max(0, y - h.point.y) : 9; }
        // 往 d 走會不會進到太深的地方；會的話改成沿著岸邊滑，滑不了就停
        public static Vector3 Limit(Vector3 p, Vector3 d)
        {
            if (!I) return d; var h = new Vector3(d.x, 0, d.z); float m = h.magnitude; if (m < 1e-5f) return d; h /= m; float now = At(p); if (now > MaxDepth - .08f) return d;   // 已經在深水裡（跳進去、掉進去）→ 不擋，慢慢走、跳上岸
            bool Ok(Vector3 u) { float a = Ahead(p + u * .38f); if (a < MaxDepth) return true; return Ahead(p + u * .75f) < .25f && Level(p + u * .38f) < p.y + .12f; }   // 後半：石頭跟石頭之間的縫跨得過去
            if (Ok(h)) return d; foreach (float a in new[] { 40f, -40f, 72f, -72f }) { var u = Quaternion.Euler(0, a, 0) * h; if (Ok(u)) return u * (m * Mathf.Cos(a * Mathf.Deg2Rad)) + Vector3.up * d.y; } return Vector3.up * d.y;
        }
        public static float Slow(float depth) => Mathf.Lerp(1f, .40f, Mathf.InverseLerp(.10f, .75f, depth));
        static float R(float a, float c) => UnityEngine.Random.Range(a, c);
        void AddRing(Vector3 p, float r0, float r1, float life, float a) { if (rings.Count < 90) { Rings++; rings.Add(new Ring { p = p, r0 = r0, r1 = r1, life = life, a = a }); } }
        void Splash(Vector3 p, int n, float up, float outw, Vector3 push) { for (int i = 0; i < n && drops.Count < 160; i++) { Drops++; float g = R(0, 6.283f); drops.Add(new Drop { p = p + new Vector3(Mathf.Cos(g), 0, Mathf.Sin(g)) * R(.02f, .14f), v = new Vector3(Mathf.Cos(g), 0, Mathf.Sin(g)) * outw * R(.3f, 1f) + Vector3.up * up * R(.45f, 1f) + push * R(.2f, 1f), life = R(.35f, .75f), r = R(.006f, .017f) }); } }
        void LateUpdate()
        {
            if (!hero) { pl = FindFirstObjectByType<HeroinePlayer>(); if (!pl) return; hero = pl.transform; last = hero.position; } float dt = Time.deltaTime; if (dt <= 0) return;
            var p = hero.position; var mv = p - last; last = p; float vy = mv.y / dt; mv.y = 0; float sp = mv.magnitude / dt; if (sp > 25) sp = 0; float lv = Level(p), dep = lv < -900 ? 0 : lv - p.y; var at = new Vector3(p.x, lv + .02f, p.z);
            if (dep > .015f)
            {
                float k = Mathf.Clamp01(dep / .35f);
                if (wasDepth <= .015f && (vy < -2.2f || air > .25f)) { for (int i = 0; i < 3; i++) AddRing(at, .10f + i * .10f, .8f + i * .35f + k * .5f, 1.1f + i * .3f, .85f); Splash(at, 14 + (int)(30 * k), 1.8f + 1.6f * k, 1.1f, Vector3.zero); }
                if (sp > .3f)
                {
                    owed += sp * dt; float step = Mathf.Lerp(.42f, .24f, k); var f = mv.normalized; var rt = Vector3.Cross(Vector3.up, f);
                    if (owed > step) { owed = 0; side = -side; var q = at + rt * side * .09f + f * .08f; AddRing(q, .05f + .10f * k, .38f + .55f * k + sp * .05f, .85f + .5f * k, Mathf.Lerp(.55f, .9f, k)); if (sp > 1.8f) Splash(q, (int)(3 + sp * 1.3f + 3 * k), .7f + sp * .20f, .35f + sp * .08f, f * sp * .22f); }
                    idle = .4f;
                }
                else { idle -= dt; if (idle < 0) { idle = R(1.3f, 2.2f); AddRing(at, .12f, .75f, 2f, .35f * k + .12f); } }
            }
            air = pl.Grounded ? 0 : air + dt; wasDepth = dep; Draw(dt);
        }
        void Draw(float dt)
        {
            for (int i = rings.Count - 1; i >= 0; i--) { var r = rings[i]; r.age += dt; if (r.age > r.life) rings.RemoveAt(i); else rings[i] = r; }
            for (int i = drops.Count - 1; i >= 0; i--) { var q = drops[i]; q.age += dt; q.v += Vector3.down * 9.8f * dt; q.p += q.v * dt; float l = Level(q.p); if (l > -900 && q.p.y < l && q.v.y < 0) { if (R(0, 1) < .3f) AddRing(new Vector3(q.p.x, l + .02f, q.p.z), .01f, R(.07f, .16f), .5f, .5f); q.age = 9; } if (q.age > q.life) drops.RemoveAt(i); else drops[i] = q; }
            if (rings.Count + drops.Count == 0 || !mat) return; var cam = Camera.main; if (!cam) return; V.Clear(); T.Clear(); X.Clear(); var cr = cam.transform;
            void Quad(Vector3 c, Vector3 a, Vector3 e, float kind, float al) { int n = V.Count; V.Add(c - a - e); V.Add(c + a - e); V.Add(c + a + e); V.Add(c - a + e); T.Add(new Vector4(-1, -1, kind, al)); T.Add(new Vector4(1, -1, kind, al)); T.Add(new Vector4(1, 1, kind, al)); T.Add(new Vector4(-1, 1, kind, al)); X.Add(n); X.Add(n + 2); X.Add(n + 1); X.Add(n); X.Add(n + 3); X.Add(n + 2); }
            foreach (var r in rings) { float u = r.age / r.life, rad = Mathf.Lerp(r.r0, r.r1, 1 - (1 - u) * (1 - u)); Quad(r.p, Vector3.right * rad, Vector3.forward * rad, u, r.a * (1 - u) * Mathf.Clamp01(u * 12)); }
            foreach (var q in drops) { var up = q.v.sqrMagnitude > .01f ? q.v.normalized : Vector3.up; var a = Vector3.Cross(up, cr.forward).normalized; Quad(q.p, a * q.r, up * q.r * (1.2f + q.v.magnitude * .35f), 2, .9f * Mathf.Clamp01((q.life - q.age) * 6)); }
            mesh.Clear(); mesh.SetVertices(V); mesh.SetUVs(0, T); mesh.SetTriangles(X, 0, false); mesh.bounds = new Bounds(hero.position, Vector3.one * 30); Graphics.RenderMesh(new RenderParams(mat) { worldBounds = mesh.bounds, layer = 0 }, mesh, 0, Matrix4x4.identity);
        }
    }
}
