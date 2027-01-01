// A2 村外官道：草、花、樹、房子、道具全部用「一份網格＋座標表」畫。每種東西依畫面大小換精細度，太小就不畫。
//   資料：Generated/A2/world.bytes（a2-plan/unity/pack_world.py 產生）。畫法沿用 A1Gpu（位置放顯示卡）。
using System;
using System.IO;
using Unity.Burst;
using Unity.Collections;
using Unity.Jobs;
using Unity.Mathematics;
using UnityEngine;
using UnityEngine.Rendering;

namespace YunJing
{
    [ExecuteAlways]
    public class A2World : MonoBehaviour
    {
        [Serializable] public class Kind
        {
            public string name; public Mesh[] lods; public float[] thr; public Material mat; public bool leafy, shadow, thin; public float maxrel, size, radius; public Vector3 centre; public int start, count, tileStart, tileCount;
        }
        public TextAsset data, soil; public Kind[] kinds; public bool regions, nextShadow; public float nearBox = 30f;      // 12/26 A1 村子的樹和物件也改用這支（regions：影子分區；nextShadow：影子一律用下一級）
        public float shadowDist = 110f, minShadow = .010f, quality = 1f, thinFrom = 28f, thinTo = 95f, thinMin = .30f;
        const int MAXL = 6, NB = MAXL * 11, OFF = MAXL * 5, ONLY = MAXL * 6;      // 每種東西最多 6 級精細度 ×（畫＋影 5 區、只畫、只影 5 區）；5 區＝身邊、東、西、南、北，近處那幾層影子就不用把遠處的再畫一遍
        struct Tile { public int start, count; public float3 c; public float r, smin, smax; }
        struct Chunk { public int kind, t0, t1, o; }
        struct KindN { public float radius, size, maxrel; public int L; public bool leafy, shadow, thin, skip; }
        A1Gpu gpu; NativeArray<float4> cs; NativeArray<Tile> tiles; NativeArray<Chunk> chunks; NativeArray<KindN> kn; NativeArray<float> thr; NativeArray<int> tmp, cnt, offs, ids; NativeArray<float3> lo, hi; NativeArray<float4> planes; int[] ck; int[,] trisOf;
        public static int DrawnTris, DrawnInst; public static System.Text.StringBuilder Stats;
        void OnEnable() { Load(); RenderPipelineManager.beginCameraRendering += Draw; Shader.SetGlobalFloat("_A2On", 1); sb = soil ? soil.bytes : null; if (sb != null) HeroineSlashTrail.Soil = Soil; }
        byte[] sb;
        float Soil(Vector3 p) { int a = BitConverter.ToInt32(sb, 0), b = BitConverter.ToInt32(sb, 4); float r = BitConverter.ToSingle(sb, 16); int i = Mathf.RoundToInt((p.x - BitConverter.ToSingle(sb, 8)) / r), j = Mathf.RoundToInt((p.z - BitConverter.ToSingle(sb, 12)) / r); return i < 0 || j < 0 || i >= a || j >= b ? 0 : sb[20 + i * b + j] / 255f * .75f; }
        void OnDisable() { if (HeroineSlashTrail.Soil == Soil) HeroineSlashTrail.Soil = null; RenderPipelineManager.beginCameraRendering -= Draw; Free(); }
        void Free() { gpu?.Dispose(); gpu = null; if (!cs.IsCreated) return; cs.Dispose(); tiles.Dispose(); chunks.Dispose(); kn.Dispose(); thr.Dispose(); tmp.Dispose(); cnt.Dispose(); offs.Dispose(); ids.Dispose(); lo.Dispose(); hi.Dispose(); planes.Dispose(); }

        public void Load()
        {
            Free(); if (!data || kinds == null || !A1Gpu.Supported) return;
            var raw = data.bytes; int n = BitConverter.ToInt32(raw, 4), nt = BitConverter.ToInt32(raw, 8), sd = raw[3] == (byte)'2' ? 15 : 12; var m = new float[n * sd]; Buffer.BlockCopy(raw, 12, m, 0, n * sd * 4); var ti = new int[nt * 2]; Buffer.BlockCopy(raw, 12 + n * sd * 4, ti, 0, nt * 8);       // A2W2 多三個數字：每一株的顏色深淺
            var d = new A1Gpu.Inst[n]; var c = new Vector3[n]; var s = new float[n]; const Allocator P = Allocator.Persistent; tiles = new NativeArray<Tile>(nt, P); cs = new NativeArray<float4>(n, P); kn = new NativeArray<KindN>(kinds.Length, P); thr = new NativeArray<float>(kinds.Length * MAXL, P); planes = new NativeArray<float4>(6, P);
            var cl = new System.Collections.Generic.List<Chunk>(); ck = new int[kinds.Length + 1]; int outN = 0, ki = 0; trisOf = new int[kinds.Length, MAXL];
            foreach (var k in kinds)
            {
                for (int i = k.start; i < k.start + k.count; i++)
                {
                    int q = i * sd; var a = new Vector4(m[q], m[q + 1], m[q + 2], m[q + 3]); var b = new Vector4(m[q + 4], m[q + 5], m[q + 6], m[q + 7]); var e = new Vector4(m[q + 8], m[q + 9], m[q + 10], m[q + 11]); var u = new Vector3(a.x, b.x, e.x); var v = new Vector3(a.y, b.y, e.y); var w = new Vector3(a.z, b.z, e.z);
                    d[i] = new A1Gpu.Inst { r0 = a, r1 = b, r2 = e, tint = new Vector4(sd > 12 ? m[q + 12] : 1, sd > 12 ? m[q + 13] : 1, sd > 12 ? m[q + 14] : 1, Vector3.Dot(Vector3.Cross(u, v), w) < 0 ? -1 : 1) }; s[i] = Mathf.Sqrt(Mathf.Max(u.sqrMagnitude, Mathf.Max(v.sqrMagnitude, w.sqrMagnitude)));
                    c[i] = new Vector3(a.w, b.w, e.w) + u * k.centre.x + v * k.centre.y + w * k.centre.z; cs[i] = new float4(c[i], s[i]);
                }
                for (int t = k.tileStart; t < k.tileStart + k.tileCount; t++)
                {
                    int st = ti[t * 2], cn = ti[t * 2 + 1]; Vector3 lo = c[st], hi = c[st]; float s0 = s[st], s1 = s[st]; for (int i = st; i < st + cn; i++) { lo = Vector3.Min(lo, c[i]); hi = Vector3.Max(hi, c[i]); s0 = Mathf.Min(s0, s[i]); s1 = Mathf.Max(s1, s[i]); }
                    tiles[t] = new Tile { start = st, count = cn, c = (lo + hi) * .5f, r = (hi - lo).magnitude * .5f + k.radius * s1, smin = s0, smax = s1 };
                }
                ck[ki] = cl.Count; kn[ki] = new KindN { radius = k.radius, size = k.size, maxrel = k.maxrel, L = Mathf.Min(k.lods.Length, MAXL), leafy = k.leafy, shadow = k.shadow, thin = k.thin }; for (int l = 0; l < k.lods.Length && l < MAXL; l++) { thr[ki * MAXL + l] = k.thr[l]; trisOf[ki, l] = k.lods[l] ? (int)(k.lods[l].GetIndexCount(0) / 3) : 0; }
                for (int t = k.tileStart, te = t + k.tileCount; t < te;) { int t0 = t, m0 = 0; while (t < te && m0 < 6000) m0 += tiles[t++].count; cl.Add(new Chunk { kind = ki, t0 = t0, t1 = t, o = outN }); outN += m0 * 2; }
                ki++;
            }
            ck[ki] = cl.Count; chunks = new NativeArray<Chunk>(cl.ToArray(), P); tmp = new NativeArray<int>(Mathf.Max(outN, 1), P, NativeArrayOptions.UninitializedMemory); ids = new NativeArray<int>(Mathf.Max(outN, 1), P, NativeArrayOptions.UninitializedMemory); cnt = new NativeArray<int>(cl.Count * NB, P); offs = new NativeArray<int>(cl.Count * NB, P); lo = new NativeArray<float3>(cl.Count * NB, P); hi = new NativeArray<float3>(cl.Count * NB, P);
            gpu = new A1Gpu(d);
        }

        // 逐株挑選：在畫面裡嗎、多大、用哪一級、要不要影子。分成幾百包，讓所有核心一起做
        [BurstCompile(FloatMode = FloatMode.Fast)]
        struct Pick : IJobParallelFor
        {
            [ReadOnly] public NativeArray<float4> cs, planes; [ReadOnly] public NativeArray<Tile> tiles; [ReadOnly] public NativeArray<Chunk> chunks; [ReadOnly] public NativeArray<KindN> kn; [ReadOnly] public NativeArray<float> thr;
            [NativeDisableParallelForRestriction] public NativeArray<int> tmp, cnt; [NativeDisableParallelForRestriction] public NativeArray<float3> lo, hi; public bool regions, next; public float3 cp, sun; public float nearBox, h, shadowDist, minShadow, thinFrom, thinTo, thinMin;
            bool Vis(float3 c, float r) { for (int i = 0; i < 6; i++) if (math.dot(planes[i].xyz, c) + planes[i].w < -r) return false; return true; }
            bool ShVis(float3 c, float r) { for (int i = 0; i < 6; i++) { float a = math.dot(planes[i].xyz, c) + planes[i].w, b = a + math.dot(planes[i].xyz, sun) * 45f; if (a < -r && b < -r) return false; } return true; }
            int Lod(int q, float rel, int L) { int l = 0; while (l < L - 1 && rel < thr[q + l]) l++; return l; }
            void Put(int q, int b, float3 c, float r, int id, ref int o) { tmp[o++] = id | (b << 24); cnt[q + b]++; lo[q + b] = math.min(lo[q + b], c - r); hi[q + b] = math.max(hi[q + b], c + r); }
            void Run(int q, int b, in Tile T, int n, ref int o) { for (int i = 0; i < n; i++) tmp[o + i] = (T.start + i) | (b << 24); o += n; cnt[q + b] += n; lo[q + b] = math.min(lo[q + b], T.c - T.r); hi[q + b] = math.max(hi[q + b], T.c + T.r); }
            int Reg(float3 c) { if (!regions) return 0; float dx = c.x - cp.x, dz = c.z - cp.z; return MAXL * (dx > nearBox ? 1 : dx < -nearBox ? 2 : dz > nearBox ? 3 : dz < -nearBox ? 4 : 0); }
            public void Execute(int ci)
            {
                var C = chunks[ci]; var k = kn[C.kind]; int q = ci * NB, tq = C.kind * MAXL, o = C.o, L = k.L; for (int b = 0; b < NB; b++) { cnt[q + b] = 0; lo[q + b] = 1e9f; hi[q + b] = -1e9f; }
                if (L == 0 || k.skip) return; float kh = k.size * h, cull = thr[tq + L - 1];
                for (int t = C.t0; t < C.t1; t++)
                {
                    var T = tiles[t]; float dc = math.distance(T.c, cp), d0 = math.max(dc - T.r, .01f), d1 = dc + T.r, rMax = kh * T.smax / d0, rMin = kh * T.smin / d1; if (rMax < cull || (k.maxrel > 0 && rMin >= k.maxrel)) continue;
                    bool vis = Vis(T.c, T.r), cast = k.shadow && d0 < shadowDist && rMax > minShadow; if (!vis && !(cast && ShVis(T.c, T.r))) continue;
                    int n = T.count; if (k.thin && dc > thinFrom) n = (int)math.ceil(n * math.lerp(1f, thinMin, math.saturate((dc - thinFrom) / (thinTo - thinFrom)))); int l0 = Lod(tq, rMax, L), l1 = Lod(tq, rMin, L);
                    if (l0 == l1 && rMin >= cull && (k.maxrel <= 0 || rMax < k.maxrel) && T.count > 3)
                    {
                        int sl = k.leafy || (next && l0 > 0) ? math.min(l0 + 1, L - 1) : l0, g = Reg(T.c); if (vis) { if (cast && sl == l0) Run(q, g + l0, T, n, ref o); else { Run(q, OFF + l0, T, n, ref o); if (cast) Run(q, ONLY + g + sl, T, n, ref o); } } else Run(q, ONLY + g + sl, T, n, ref o); continue;
                    }
                    for (int i = T.start, e = i + n; i < e; i++)
                    {
                        var v = cs[i]; float dist = math.distance(v.xyz, cp), rel = kh * v.w / math.max(dist, .01f); if (rel < cull || (k.maxrel > 0 && rel >= k.maxrel)) continue;
                        float r = k.radius * v.w; bool iv = vis && Vis(v.xyz, r), ic = cast && dist - r < shadowDist && rel > minShadow; if (!iv && !(ic && ShVis(v.xyz, r))) continue;
                        int l = Lod(tq, rel, L), sl = k.leafy || (next && l > 0) ? math.min(l + 1, L - 1) : l, g = Reg(v.xyz); if (iv) { if (ic && sl == l) Put(q, g + l, v.xyz, r, i, ref o); else { Put(q, OFF + l, v.xyz, r, i, ref o); if (ic) Put(q, ONLY + g + sl, v.xyz, r, i, ref o); } } else Put(q, ONLY + g + sl, v.xyz, r, i, ref o);
                    }
                }
            }
        }
        // 把每一包挑出來的編號，放到它那一級該在的位置
        [BurstCompile]
        struct Sort : IJobParallelFor
        {
            [ReadOnly] public NativeArray<Chunk> chunks; [ReadOnly] public NativeArray<int> tmp, cnt; [NativeDisableParallelForRestriction] public NativeArray<int> offs, ids;
            public void Execute(int ci) { int q = ci * NB, n = 0; for (int b = 0; b < NB; b++) n += cnt[q + b]; int o = chunks[ci].o; for (int i = o; i < o + n; i++) { int v = tmp[i], b = v >> 24; ids[offs[q + b]++] = v & 0xFFFFFF; } }
        }

        public void Skip(Func<string, bool> f) { for (int i = 0; i < kinds.Length; i++) { var k = kn[i]; k.skip = f(kinds[i].name); kn[i] = k; } }   // 測效能用
        static readonly ShadowCastingMode[] Mode = { ShadowCastingMode.On, ShadowCastingMode.Off, ShadowCastingMode.ShadowsOnly };
        void Draw(ScriptableRenderContext ctx, Camera cam)
        {
            if (gpu == null || cam.cameraType == CameraType.Preview) return;
            gpu.Cull(cam); gpu.Begin(); for (int i = 0; i < 6; i++) { var p = gpu.Planes[i]; planes[i] = new float4(p.normal, p.distance); }
            new Pick { cs = cs, planes = planes, tiles = tiles, chunks = chunks, kn = kn, thr = thr, tmp = tmp, cnt = cnt, lo = lo, hi = hi, cp = cam.transform.position, sun = gpu.Sun, regions = regions, next = nextShadow, nearBox = nearBox, h = quality / (2f * Mathf.Tan(cam.fieldOfView * .5f * Mathf.Deg2Rad)), shadowDist = shadowDist, minShadow = minShadow, thinFrom = thinFrom, thinTo = thinTo, thinMin = thinMin }.Schedule(chunks.Length, 2).Complete();
            int used = 0, dt = 0, di = 0;
            for (int k = 0; k < kinds.Length; k++)
                for (int b = 0; b < NB; b++)
                {
                    int st = used; float3 a = 1e9f, z = -1e9f; for (int ci = ck[k]; ci < ck[k + 1]; ci++) { int q = ci * NB + b, m = cnt[q]; if (m == 0) continue; offs[q] = used; used += m; a = math.min(a, lo[q]); z = math.max(z, hi[q]); }
                    if (used == st) continue; int l = b % MAXL, md = b < OFF ? 0 : b < ONLY ? 1 : 2; if (md < 2) { dt += trisOf[k, l] * (used - st); di += used - st; }
                    if (Stats != null) Stats.Append(kinds[k].name).Append(' ').Append(l).Append(' ').Append(md < 2 ? used - st : 0).Append(' ').Append(md != 1 ? used - st : 0).Append(' ').Append(trisOf[k, l]).Append('\n');
                    gpu.PushRange(st, used - st, a, z, kinds[k].lods[l], kinds[k].mat, Mode[md], md < 2 && l < 2 && !kinds[k].thin && kinds[k].radius > .12f && Application.isPlaying);
                }
            DrawnTris = dt; DrawnInst = di; if (used == 0) return;
            new Sort { chunks = chunks, tmp = tmp, cnt = cnt, offs = offs, ids = ids }.Schedule(chunks.Length, 4).Complete(); gpu.End(cam, ids, used);
        }
    }
}
