using System.Collections.Generic;
using UnityEngine;

namespace YunJing
{
    // 刀光特效（遊戲中和批次截圖共用，全部自己推時間），合成一個網格一次畫完：
    // 多層月牙刀光、碎光、花瓣、光帶、光劍、突刺劍氣、落地震波、冰晶、命中閃光
    [RequireComponent(typeof(MeshFilter), typeof(MeshRenderer))]
    public sealed class HeroineSlashTrail : MonoBehaviour
    {
        public Transform bladeBase, bladeTip;
        public float life = .36f, reach = .28f, shardRate = 340f; public int maxSamples = 120;
        public Color colour = new Color(.45f, .74f, 1f, 1f), petal = new Color(.72f, .88f, 1f, 1f);
        public bool emitting; public Transform footL, footR, root; [Range(0, 1)] public float glow; public Color dust = new Color(1f, .97f, .92f, 1f);
        struct Puff { public Vector3 p, v; public float age, life, r0, r1, a, seed; } readonly List<Puff> puffs = new List<Puff>(); bool upL, upR; float loL = 9, loR = 9; public int DustCount { get; private set; } public System.Action<float> OnStep; Vector3 lastRoot; float glowNow;
        struct Shard { public Vector3 p, v, axis; public float age, life, size, spin; public bool petal, ice; }
        struct Burst { public int kind; public Vector3 p, dir; public float age, life, s; public int seed; }
        struct Ribbon { public Transform on; public Vector3 at; public float age, life, a0, turns, r0, r1, y0, y1, w; }
        struct Blade { public Vector3 p, dir; public float age, wait, speed, life, len, ground; public bool stuck; }
        readonly List<(Vector3 a, Vector3 b, float t, int id)> s = new List<(Vector3, Vector3, float, int)>();
        readonly List<Shard> shards = new List<Shard>(); readonly List<Burst> bursts = new List<Burst>(); readonly List<Ribbon> ribbons = new List<Ribbon>(); readonly List<Blade> blades = new List<Blade>();
        readonly List<Vector3> v = new List<Vector3>(); readonly List<Color> c = new List<Color>(); readonly List<Vector4> uv = new List<Vector4>(); readonly List<int> tri = new List<int>();
        readonly System.Random rnd = new System.Random(7);
        Mesh mesh; float clock, owed; int id; bool was; Vector3 lastTip;

        void Awake() { Ensure(); }
        void Ensure() { if (mesh == null) { mesh = new Mesh { name = "SlashTrail" }; mesh.MarkDynamic(); mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32; GetComponent<MeshFilter>().sharedMesh = mesh; } }
        void LateUpdate() { if (Application.isPlaying) Step(Time.deltaTime); }
        float R(float a, float b) => Mathf.Lerp(a, b, (float)rnd.NextDouble());
        Vector3 Rv() => new Vector3(R(-1, 1), R(-1, 1), R(-1, 1));
        void AddShard(Vector3 p, Vector3 vel, float size, float lf, bool pt = false) => shards.Add(new Shard { p = p, v = vel, axis = (Rv() + Vector3.up * .01f).normalized, life = lf, size = size, spin = pt ? R(-260, 260) : R(-900, 900), petal = pt });
        void Petals(Vector3 p, int n, float rad, Vector3 push, float up) { for (int i = 0; i < n; i++) { var r = Rv(); AddShard(p + r * rad, push * R(.3f, 1f) + r * 1.6f + Vector3.up * R(0, up), R(.02f, .042f), R(.7f, 1.5f), true); } }
        void AddRibbon(Transform on, float lf, float a0, float turns, float r0, float r1, float y0, float y1, float w) => ribbons.Add(new Ribbon { on = on, at = on.position, life = lf, a0 = a0, turns = turns, r0 = r0, r1 = r1, y0 = y0, y1 = y1, w = w });

        // 霜蝶：繞著飛下來、停在掌心、再飛走
        struct WispT { public Transform hand; public float age, land, leave, life; public Vector3 from, pos, fwd; } readonly List<WispT> wisps = new List<WispT>(); float wispOwed;
        public void Wisp(Transform hand, Transform hero, float land, float leave) => wisps.Add(new WispT { hand = hand, land = land, leave = leave, life = leave + 1.5f, from = hero.right * .75f + Vector3.up * .85f + hero.forward * .55f, pos = hand.position + hero.right * .75f + Vector3.up * .85f + hero.forward * .55f, fwd = -hero.right });
        void StepWisps(float dt)
        {
            for (int i = wisps.Count - 1; i >= 0; i--)
            {
                var q = wisps[i]; q.age += dt; if (q.age > q.life || !q.hand) { wisps.RemoveAt(i); continue; } var palm = q.hand.position + Vector3.up * (.135f + .008f * Mathf.Sin(q.age * 2.1f)); Vector3 to;
                if (q.age < q.land) { float u = Mathf.SmoothStep(0, 1, q.age / q.land), r = .26f * (1 - u); to = palm + q.from * (1 - u) + new Vector3(Mathf.Cos(q.age * 5.2f) * r, Mathf.Sin(q.age * 8f) * .05f * (1 - u), Mathf.Sin(q.age * 5.2f) * r); }
                else if (q.age < q.leave) to = palm; else { float u = (q.age - q.leave) / (q.life - q.leave), r = .30f * u; to = palm + q.from * (u * u * 1.6f) + Vector3.up * u * .5f + new Vector3(Mathf.Sin(q.age * 5f) * r, Mathf.Sin(q.age * 8f) * .05f * u, (Mathf.Cos(q.age * 5f) - 1) * r); }
                var d = to - q.pos; if (d.magnitude > .002f) q.fwd = Vector3.Slerp(q.fwd, d.normalized, 1 - Mathf.Exp(-6f * dt)); q.pos = Vector3.Lerp(q.pos, to, 1 - Mathf.Exp(-14f * dt)); wisps[i] = q;
                wispOwed += dt * (q.age > q.land && q.age < q.leave ? 9f : 26f); while (wispOwed > 1) { wispOwed--; AddShard(q.pos + Rv() * .02f, Rv() * .12f, R(.004f, .010f), R(.5f, 1.1f), R(0, 1) < .35f); }
            }
        }
        // 塵土：n 團，往 push 方向散開
        public static System.Func<Vector3, float> Soil;      // 場景告訴它這裡是不是土路（草地上不揚塵）；沒給就當作都是土
        public void Dust(Vector3 p, int n, Vector3 push, float spread, float size, float alpha)
        {
            if (HeroineWater.At(p) > .015f) return;   // 踩在水裡不揚塵（水花由 HeroineWater 畫）
            if (Soil != null) { alpha *= Soil(p); if (alpha < .04f) return; }
            for (int i = 0; i < n; i++) { DustCount++; float g = R(0, Mathf.PI * 2); var d = new Vector3(Mathf.Cos(g), 0, Mathf.Sin(g)); puffs.Add(new Puff { p = p + d * R(0, .12f) + Vector3.up * size * .35f, v = push * R(.4f, 1f) + d * spread * R(.5f, 1f) + Vector3.up * R(.15f, .55f), life = R(.65f, 1.25f), r0 = size * R(.45f, .7f), r1 = size * R(1.5f, 2.3f), a = alpha * R(.6f, 1f), seed = R(0, 1) }); }
        }
        // 腳落地那一下才起塵；跑得越快越多，慢走不起
        void Feet(float dt)
        {
            if (!root) return; Vector3 vel = (root.position - lastRoot) / Mathf.Max(dt, 1e-4f); lastRoot = root.position; vel.y = 0; float sp = vel.magnitude; if (sp > 25) return;
            foreach (var left in new[] { true, false })
            {
                var ft = left ? footL : footR; if (!ft) continue; float y = ft.position.y - root.position.y; bool up = left ? upL : upR;
                float lo = left ? loL : loR; lo = Mathf.Min(lo + .02f * dt, y); if (left) loL = lo; else loR = lo; bool slow = sp < 2.4f; if (y > lo + (slow ? .034f : .09f)) up = true; else if (up && y < lo + (slow ? .013f : .04f)) { up = false; if (sp > .35f) OnStep?.Invoke(sp); if (sp > 2.6f) Dust(new Vector3(ft.position.x, root.position.y, ft.position.z), sp > 5 ? 8 : 6, -vel.normalized * .35f, .42f, sp > 5 ? .24f : .19f, sp > 5 ? .85f : .70f); }
                if (left) upL = up; else upR = up;
            }
        }

        public void Clear() { shards.Clear(); bursts.Clear(); ribbons.Clear(); blades.Clear(); puffs.Clear(); fields.Clear(); s.Clear(); was = false; domeWant = domeA = 0; }
        // ---- 技能、大招 ----
        // 冰晶群：0 大招結霜的冰林、1 炸開的冰華、2 技能往前竄的一線冰刺、3 技能落地一圈
        struct Field { public Vector3 p; public float age, life, frost; public int kind, seed; public List<Cry> c; } readonly List<Field> fields = new List<Field>(); float wipeOwed; public bool skillRing;
        struct Cry { public Vector3 b, ax; public float h, w, d; }
        void AddField(int kind, Vector3 p, Vector3 dir, float life, float len = 3f)
        {
            float N(float a, float b) => R(a, b); var L = new List<Cry>(); Vector3 rt = Vector3.Cross(Vector3.up, dir).normalized; int n = kind == 0 ? 66 : kind == 1 ? 46 : kind == 2 ? 22 : 38;
            for (int j = 0; j < n; j++)
            {
                float an = j * 2.399f + N(-.3f, .3f), u = j / (float)n; Vector3 d = new Vector3(Mathf.Cos(an), 0, Mathf.Sin(an));
                if (kind == 0) { float rr = .28f + 2.45f * Mathf.Sqrt(u), f = rr / 2.7f, hh = Mathf.Lerp(2.25f, .75f, Mathf.Pow(f, .8f)) * N(.55f, 1.15f); if (j % 4 == 3) hh *= .42f; L.Add(new Cry { b = p + d * rr - Vector3.up * .05f, ax = (Vector3.up + d * N(.15f, .75f) * (.4f + f) + new Vector3(N(-.12f, .12f), 0, N(-.12f, .12f))).normalized, h = hh, w = hh * N(.048f, .080f) + .012f, d = .03f + f * .40f + N(0, .12f) }); }
                else if (kind == 1) { float el = Mathf.Lerp(86f, 14f, Mathf.Pow(u, .75f)) * Mathf.Deg2Rad, hh = N(1.7f, 3.4f) * (1.05f - .25f * u); L.Add(new Cry { b = p + d * N(.05f, .5f) + Vector3.up * N(0, .3f), ax = (d * Mathf.Cos(el) + Vector3.up * Mathf.Sin(el)).normalized, h = hh, w = hh * N(.028f, .055f) + .02f, d = N(0, .035f) }); }
                else if (kind == 2) { float x = .35f + u * len; L.Add(new Cry { b = p + dir * x + rt * N(-.30f, .30f) * (1.1f - .4f * u) - Vector3.up * .05f, ax = (Vector3.up + dir * N(.10f, .55f) + rt * N(-.45f, .45f)).normalized, h = Mathf.Lerp(.45f, 1.45f, u) * N(.55f, 1.1f), w = N(.035f, .075f) * (.7f + .5f * u), d = u * .15f + N(0, .03f) }); }
                else { L.Add(new Cry { b = p + d * N(.95f, 1.55f) - Vector3.up * .05f, ax = (Vector3.up + d * N(.20f, .70f)).normalized, h = N(.30f, .90f), w = N(.040f, .072f), d = N(0, .06f) }); }
            }
            fields.Add(new Field { p = p, life = life, kind = kind, seed = rnd.Next(1000), c = L, frost = kind == 0 ? 3.2f : kind == 3 ? 2.0f : 0 });
        }
        void Break(Field q, float power)   // 冰晶碎掉
        {
            foreach (var x in q.c) for (int i = 0; i < (q.kind == 1 ? 6 : x.h > .9f ? 3 : 2); i++) { var o = Vector3.ProjectOnPlane(x.b + x.ax * .4f - q.p, Vector3.up).normalized; shards.Add(new Shard { p = x.b + x.ax * x.h * R(.1f, 1f), v = (o * R(.6f, 4.5f) + Vector3.up * R(.4f, 4.5f)) * power + Rv() * .9f, axis = (Rv() + Vector3.up * .01f).normalized, life = R(.6f, 1.5f), size = R(.018f, .062f) * (q.kind == 1 ? 1.25f : 1f), spin = R(-700, 700), ice = true }); }
        }
        public void Dash(Vector3 p, Vector3 dir, float len) { bursts.Add(new Burst { kind = 7, p = p, dir = dir.normalized, life = .85f, s = len, seed = rnd.Next(1000) }); for (int i = 0; i < 5; i++) Dust(p - Vector3.up * .95f + dir * len * (i / 5f), 5, dir * 1.4f, .7f, .24f, .7f); for (int i = 0; i < 60; i++) AddShard(p + dir * R(0, len) + Rv() * .25f, dir * R(1f, 7f) + Rv() * .8f, R(.01f, .028f), R(.3f, .8f), R(0, 1) < .25f); }
        public void IceField(Vector3 p, float life) => AddField(0, p, Vector3.forward, life);
        public void Wipe(float at, float dt) { if (!bladeBase || !bladeTip) return; var p = Vector3.Lerp(bladeBase.position, bladeTip.position, at); wipeOwed += dt * 150f; while (wipeOwed > 1) { wipeOwed--; AddShard(p + Rv() * .012f, Rv() * .35f + Vector3.down * .15f, R(.004f, .012f), R(.25f, .7f)); } }
        // 冰華炸開：冰林裡竄出一朵大冰花，停一下再全部碎掉；地面震波、花瓣、往上的光
        public void Shatter()
        {
            foreach (var q in fields.ToArray())
            {
                if (q.kind != 0) continue; fields.Remove(q); Break(q, 1.3f); AddField(1, q.p, Vector3.forward, .40f);
                for (int i = 0; i < 130; i++) { var r = Rv(); AddShard(q.p + Vector3.up * R(.2f, 1.6f) + r * .5f, r * R(3f, 12f) + Vector3.up * R(0, 5f), R(.012f, .042f), R(.3f, .8f)); }
                Petals(q.p + Vector3.up * 1f, 60, 1.1f, Vector3.zero, 4.5f); Dust(q.p, 30, Vector3.zero, 4.2f, .42f, .6f);
                bursts.Add(new Burst { kind = 1, p = q.p, dir = Vector3.up, life = .75f, s = 2.1f, seed = 1 }); bursts.Add(new Burst { kind = 8, p = q.p + Vector3.up * 1.2f, dir = Vector3.up, life = .70f, s = 1, seed = rnd.Next(1000) });
            }
        }
        // 霜華領域：大招時周圍暗成夜色，只留她和冰晶亮著（一圈牆＋地面漸層，比她先畫）
        MeshRenderer dome; MaterialPropertyBlock domeB; float domeA; public float domeWant; public Vector3 domeAt;
        void StepDome(float dt)
        {
            domeA = Mathf.MoveTowards(domeA, domeWant, dt * (domeWant > domeA ? 4.5f : 2.2f)); if (domeA <= 0) { if (dome && dome.enabled) dome.enabled = false; return; }
            if (!dome)
            {
                var g = new GameObject("UltDome") { hideFlags = HideFlags.DontSave }; g.transform.SetParent(null); dome = g.AddComponent<MeshRenderer>(); dome.sharedMaterial = new Material(GetComponent<MeshRenderer>().sharedMaterial) { renderQueue = 2505 }; dome.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; dome.receiveShadows = false; domeB = new MaterialPropertyBlock();
                var P = new List<Vector3>(); var C = new List<Color>(); var W = new List<Vector4>(); var T = new List<int>(); const int N = 48; float[] rs = { 2.2f, 4.2f, 6.6f, 6.6f, 6.3f, 5.2f, 3.0f, 0f }, ys = { .06f, .06f, .06f, 2.4f, 4.6f, 6.8f, 8.4f, 9f }, al = { 0, .42f, .80f, .84f, .88f, .90f, .92f, .92f };
                for (int j = 0; j < rs.Length; j++) for (int i = 0; i <= N; i++) { float a = i * Mathf.PI * 2 / N; P.Add(new Vector3(Mathf.Cos(a) * rs[j], ys[j], Mathf.Sin(a) * rs[j])); C.Add(new Color(1, 1, 1, al[j])); W.Add(new Vector4(-13, ys[j] / 9f, i / (float)N * 6f, 0)); if (j > 0 && i < N) { int o = P.Count - 1 - (N + 1), q = P.Count - 1; T.Add(o); T.Add(o + 1); T.Add(q); T.Add(o + 1); T.Add(q + 1); T.Add(q); } }
                var m = new Mesh { name = "UltDome", hideFlags = HideFlags.DontSave }; m.SetVertices(P); m.SetColors(C); m.SetUVs(0, W); m.SetTriangles(T, 0); m.RecalculateBounds(); g.AddComponent<MeshFilter>().sharedMesh = m;
            }
            dome.enabled = true; dome.transform.position = domeAt; domeB.SetFloat("_Dome", Mathf.SmoothStep(0, 1, domeA)); dome.SetPropertyBlock(domeB);
        }
        void OnDestroy() { if (dome) { if (Application.isPlaying) Destroy(dome.gameObject); else DestroyImmediate(dome.gameObject); } }

        // 每段開始出刀時的配套：光帶、光劍、花瓣
        public void Begin(int combo, Transform hero)
        {
            Vector3 p = hero.position, f = hero.forward, r = hero.right, chest = p + Vector3.up * 1.15f;
            if (combo == 20)   // 技能起手：上撩光柱、冰刺、光帶繞身往上
            {
                bursts.Add(new Burst { kind = 5, p = p + f * .75f, dir = f, life = .42f, s = 1, seed = rnd.Next(1000) }); AddField(2, p, f, .62f, 2.7f); Petals(p + f * .7f + Vector3.up * .3f, 36, .35f, Vector3.up * 3f, 4.5f); Dust(p, 22, Vector3.zero, 2.4f, .28f, .7f);
                for (int k = 0; k < 3; k++) AddRibbon(hero, .70f, k * Mathf.PI * 2 / 3, 1.6f, .55f, 1.15f, .05f, 2.7f, .15f); for (int i = 0; i < 46; i++) AddShard(p + f * .75f + new Vector3(R(-.25f, .25f), R(0, .5f), R(-.25f, .25f)), Vector3.up * R(3f, 12f) + Rv() * .9f, R(.012f, .034f), R(.25f, .65f)); return;
            }
            if (combo == 21) { AddField(3, p + f * .3f, f, .85f); bursts.Add(new Burst { kind = 6, p = p + Vector3.up * .92f, dir = f, life = .48f, s = 1, seed = rnd.Next(1000) }); Petals(chest + f * .9f, 44, .7f, f * 2.6f, 1.8f); return; }   // 落地：左右展開的交叉斬
            if (combo == 22) { for (int k = 0; k < 2; k++) AddRibbon(hero, .60f, k * Mathf.PI, 1.3f, 1.0f, 2.1f, .75f, 1.35f, .19f); Petals(chest, 26, .9f, f * 1.5f, 1.0f); return; }   // 大招環斬
            Petals(chest + f * .6f, combo == 3 ? 34 : combo >= 4 ? 30 : 14, .5f, f * 2.2f, 1.2f);
            if (combo == 3) { for (int k = 0; k < 2; k++) AddRibbon(hero, .55f, k * Mathf.PI, 1.35f, .8f, 1.75f, .55f, 1.25f, .17f); }
            // 第 3 刀劍指朝天：三把冰劍落在前方
            if (combo == 12) { Vector3 q = p + f * 1.25f; for (int k = 0; k < 3; k++) { var d = (r * (k - 1) + f * (k == 1 ? .55f : 0)) * .55f; blades.Add(new Blade { p = q + d + Vector3.up * (3.0f + k * .15f) - f * .35f, dir = (Vector3.down * 3f + f * .35f).normalized, wait = .02f + k * .045f, speed = 22f, life = .85f, len = 1.0f, ground = p.y }); } return; }
            if (combo == 4) for (int k = 0; k < 3; k++) AddRibbon(hero, .62f, k * Mathf.PI * 2 / 3, 1.5f, 1.15f, .55f, .05f, 2.5f, .15f);
            if (combo == 5)
            {
                for (int k = 0; k < 2; k++) AddRibbon(hero, .55f, k * Mathf.PI, 1.4f, .5f, 1.35f, .3f, 2.1f, .15f);
                Vector3 q = p + f * 1.3f; for (int k = 0; k < 9; k++) { float g = k * Mathf.PI * 2 / 9; var d = new Vector3(Mathf.Cos(g), 0, Mathf.Sin(g)); blades.Add(new Blade { p = q + d * 1.7f + Vector3.up * 3.2f, dir = (Vector3.down * 3.2f - d * .55f).normalized, wait = .24f + k * .012f, speed = 24f, life = .95f, len = 1.05f, ground = p.y }); }
            }
        }

        // kind 0 = 突刺劍氣、1 = 落地震波、2/3 = 命中閃光（小／大）、4 = 冰晶
        public void Hit(int kind, Vector3 p, Vector3 dir)
        {
            bursts.Add(new Burst { kind = kind, p = p, dir = dir.normalized, s = 1, life = kind == 0 ? .24f : kind == 1 ? .45f : kind == 4 ? .85f : .20f, seed = rnd.Next(1000) });
            if (kind == 4) return; if (kind == 1) Dust(p, 22, Vector3.zero, 2.8f, .30f, .55f);
            for (int i = 0; i < (kind == 0 ? 46 : kind == 1 ? 80 : kind == 2 ? 26 : 60); i++)
            {
                var r = Rv();
                if (kind == 0) AddShard(p + dir * R(0, 2f) + r * .06f, dir * R(2, 9) + r * 1.1f, R(.012f, .035f), R(.2f, .5f));
                else if (kind >= 2) AddShard(p + r * .05f, (r - dir * .4f) * R(1.5f, kind == 3 ? 8f : 5f), R(.012f, .032f), R(.2f, .5f));
                else { r.y = 0; r.Normalize(); AddShard(p + r * R(.2f, .7f), r * R(1.5f, 5f) + Vector3.up * R(.6f, 3f), R(.012f, .04f), R(.3f, .65f)); }
            }
            if (kind == 1) { Petals(p + Vector3.up * .3f, 60, .5f, Vector3.zero, 3.4f); if (dir.y > .5f && dir.y < .999f) return; if (!skillRing) Hit(4, p, Vector3.up); skillRing = false; }
            if (kind == 3) Petals(p, 24, .2f, dir * 2f, 1.5f);
        }

        public void Step(float dt, bool build = true)
        {
            Ensure(); clock += dt; Feet(dt); StepWisps(dt); glowNow = Mathf.Lerp(glowNow, emitting ? 1f : glow, 1 - Mathf.Exp(-(emitting ? 30f : 5f) * dt));
            for (int i = puffs.Count - 1; i >= 0; i--) { var q = puffs[i]; q.age += dt; q.p += q.v * dt; q.v *= Mathf.Exp(-3.2f * dt); if (q.age > q.life) puffs.RemoveAt(i); else puffs[i] = q; }
            if (emitting && bladeBase && bladeTip)
            {
                if (!was) id++;
                Vector3 dir = (bladeTip.position - bladeBase.position).normalized, A = bladeBase.position, B = bladeTip.position + dir * reach;
                if (was && s.Count > 0)
                {
                    // 兩格之間補點：刀柄走直線、刀身方向走球面 → 圓弧
                    var last = s[s.Count - 1]; Vector3 d0 = last.b - last.a, d1 = B - A; int n = Mathf.Clamp(Mathf.CeilToInt(Vector3.Angle(d0, d1) / 3f), 1, 48);
                    for (int k = 1; k < n; k++) { float f = k / (float)n; var a = Vector3.Lerp(last.a, A, f); s.Add((a, a + Vector3.Slerp(d0, d1, f), Mathf.Lerp(last.t, clock, f), id)); }
                    Vector3 vel = (B - lastTip) / Mathf.Max(dt, 1e-4f); float sp = vel.magnitude;
                    owed += shardRate * dt * Mathf.Clamp01(sp / 14f);
                    while (owed >= 1) { owed--; float f = R(0, 1); bool pt = R(0, 1) < .22f; AddShard(Vector3.Lerp(lastTip, B, f) - dir * R(0, .55f), Vector3.ClampMagnitude(vel, 40) * R(.03f, .12f) + dir * R(.2f, 1.6f) + Rv() * .7f, pt ? R(.018f, .036f) : R(.008f, .028f), pt ? R(.6f, 1.2f) : R(.25f, .6f), pt); }
                }
                s.Add((A, B, clock, id)); lastTip = B;
            }
            was = emitting;
            for (int i = shards.Count - 1; i >= 0; i--) { var q = shards[i]; q.age += dt; q.p += q.v * dt; q.v *= Mathf.Exp((q.petal ? -2.6f : -3.5f) * dt); q.v.y -= (q.petal ? .9f : 1.2f) * dt; if (q.petal) q.v += new Vector3(Mathf.Sin(q.age * 5 + q.spin), 0, Mathf.Cos(q.age * 4 + q.spin)) * .9f * dt; if (q.age > q.life) shards.RemoveAt(i); else shards[i] = q; }
            for (int i = bursts.Count - 1; i >= 0; i--) { var q = bursts[i]; q.age += dt; if (q.age > q.life) bursts.RemoveAt(i); else bursts[i] = q; }
            bool late = false; for (int i = fields.Count - 1; i >= 0; i--) { var q = fields[i]; q.age += dt; fields[i] = q; if (q.age > q.life) { if (q.kind == 0) late = true; else { fields.RemoveAt(i); Break(q, q.kind == 1 ? 1.5f : .6f); if (q.kind == 1) Petals(q.p + Vector3.up * 1.4f, 70, 1.4f, Vector3.zero, 2.5f); } } } if (late) Shatter(); StepDome(dt);
            for (int i = ribbons.Count - 1; i >= 0; i--) { var q = ribbons[i]; q.age += dt; if (q.on) q.at = q.on.position; if (q.age > q.life) ribbons.RemoveAt(i); else ribbons[i] = q; }
            for (int i = blades.Count - 1; i >= 0; i--)
            {
                var q = blades[i]; q.age += dt;
                if (q.age > q.wait && !q.stuck) { q.p += q.dir * q.speed * dt; if (q.p.y - .25f < q.ground) { q.stuck = true; q.p.y = q.ground + .25f; for (int k = 0; k < 6; k++) AddShard(new Vector3(q.p.x, q.ground + .03f, q.p.z), Rv() * 1.6f + Vector3.up * 1.8f, R(.01f, .025f), R(.2f, .45f)); } }
                if (q.age > q.life) blades.RemoveAt(i); else blades[i] = q;
            }
            s.RemoveAll(p => clock - p.t > life);
            while (s.Count > maxSamples * 3) s.RemoveAt(0);
            if (build) Build();
        }

        void V(Vector3 p, float a, float x, float y, float z = 0, float w = 0) { v.Add(p); c.Add(new Color(colour.r, colour.g, colour.b, a)); uv.Add(new Vector4(x, y, z, w)); }
        void I(Vector3 p, float a, float y, float z, float w, float hot) { v.Add(p); c.Add(new Color(hot, 0, 0, a)); uv.Add(new Vector4(-12, y, z, w)); }
        void Spear(Vector3 p, Vector3 d, float L, float w, float a, Vector3 cf)   // 兩頭尖的細長光
        {
            var n = Vector3.Cross(d, cf); if (n.sqrMagnitude < 1e-4f) return; n = n.normalized * w; int o = v.Count; const int N = 8; for (int i = 0; i <= N; i++) { float u = i / (float)N, ww = Mathf.Sin(Mathf.PI * Mathf.Pow(u, .6f)); V(p + d * L * u - n * ww, a, -7, 0, u); V(p + d * L * u + n * ww, a, -7, 1, u); if (i < N) Quad(o + i * 2, o + i * 2 + 1, o + i * 2 + 2, o + i * 2 + 3); }
        }
        void Quad(int a, int b, int d, int e) { tri.Add(a); tri.Add(b); tri.Add(d); tri.Add(b); tri.Add(e); tri.Add(d); }

        // uv.x：0～1 = 刀光（年齡）；-1 = 碎光；-2 = 震波、劍氣、光劍；-3 = 花瓣；-4 = 冰（光劍、冰晶）
        public void Build()
        {
            Ensure(); transform.position = Vector3.zero; transform.rotation = Quaternion.identity; transform.localScale = Vector3.one;
            mesh.Clear(); v.Clear(); c.Clear(); uv.Clear(); tri.Clear();
            var cm = Camera.main; Vector3 cr = cm ? cm.transform.right : Vector3.right, cu = cm ? cm.transform.up : Vector3.up, cf = cm ? cm.transform.forward : Vector3.forward, cp = cm ? cm.transform.position : Vector3.zero;
            // 塵土（先畫，墊在刀光下面）
            // 冰華：地面結霜 → 冰晶一圈圈往外竄出（只畫朝鏡頭的面，遠的先畫）
            foreach (var q in fields)
            {
                float gr = 1 - Mathf.Exp(-q.age * 5f), fa = Mathf.SmoothStep(0, 1, q.age / .12f) * (q.kind == 3 ? Mathf.Clamp01((q.life - q.age) * 4f) : 1), hot = q.kind == 1 ? Mathf.Pow(Mathf.Clamp01(1 - q.age / .30f), 1.5f) : Mathf.Clamp01(1 - q.age / .12f) * .5f; const int N = 48; int o = v.Count; float R1 = q.frost * gr;
                if (q.frost > 0) for (int i = 0; i <= N; i++) { float g = i * Mathf.PI * 2 / N; var d = new Vector3(Mathf.Cos(g), 0, Mathf.Sin(g)); V(q.p + Vector3.up * .035f, fa, -11, 0, i / (float)N * 4f, q.seed * .13f); V(q.p + d * R1 + Vector3.up * .035f, fa, -11, 1, i / (float)N * 4f, q.seed * .13f); if (i < N) Quad(o + i * 2, o + i * 2 + 1, o + i * 2 + 2, o + i * 2 + 3); }
                var L = q.c; L.Sort((x, y) => (y.b - cp).sqrMagnitude.CompareTo((x.b - cp).sqrMagnitude));
                foreach (var x in L)
                {
                    float u = Mathf.Clamp01((q.age - x.d) / (q.kind == 1 ? .07f : .13f)); if (u <= 0) continue; u = 1 - (1 - u) * (1 - u) * (1 - u); u *= 1 + .06f * Mathf.Sin(Mathf.Clamp01((q.age - x.d) / .3f) * Mathf.PI); float H = x.h * u, W = x.w * Mathf.Lerp(.5f, 1, u); Vector3 e1 = Vector3.Cross(x.ax, Mathf.Abs(x.ax.x) < .9f ? Vector3.right : Vector3.forward).normalized, e2 = Vector3.Cross(x.ax, e1), tip = x.b + x.ax * H;
                    for (int k = 0; k < 6; k++)
                    {
                        float a0 = k * Mathf.PI / 3, a1 = a0 + Mathf.PI / 3, am = (a0 + a1) * .5f; Vector3 d0 = e1 * Mathf.Cos(a0) + e2 * Mathf.Sin(a0), d1 = e1 * Mathf.Cos(a1) + e2 * Mathf.Sin(a1), n = e1 * Mathf.Cos(am) + e2 * Mathf.Sin(am); if (Vector3.Dot(n, x.b + x.ax * H * .5f - cp) > 0) continue;
                        float sh = Mathf.Clamp01(.38f + .45f * n.y + .32f * Vector3.Dot(n, new Vector3(.45f, .3f, -.6f)) + (k % 2) * .14f), sc = .78f + .22f * (k * 7 % 5) / 5f; Vector3 b0 = x.b + d0 * W, b1 = x.b + d1 * W, m0 = x.b + x.ax * H * (.66f + .10f * (k % 3)) + d0 * W * .82f, m1 = x.b + x.ax * H * (.66f + .10f * ((k + 1) % 6 % 3)) + d1 * W * .82f; int z = v.Count;
                        I(b0, 1, sh, 0, -1, hot); I(b1, 1, sh, 0, 1, hot); I(m0, 1, sh, .7f, -1, hot); I(m1, 1, sh, .7f, 1, hot); I(tip, 1, Mathf.Clamp01(sh + .2f), 1, 0, hot); Quad(z, z + 1, z + 2, z + 3); tri.Add(z + 2); tri.Add(z + 3); tri.Add(z + 4);
                    }
                }
            }
            foreach (var q in puffs)
            {
                float k = q.age / q.life, r = Mathf.Lerp(q.r0, q.r1, 1 - (1 - k) * (1 - k)), a = q.a * Mathf.SmoothStep(0, 1, k / .08f) * Mathf.Pow(1 - k, 1.4f); int o = v.Count; var col = new Color(dust.r, dust.g, dust.b, a);
                for (int i = 0; i < 4; i++) { float x = i % 2, y = i / 2; v.Add(q.p + cr * (x * 2 - 1) * r + cu * (y * 2 - 1) * r * .72f); c.Add(col); uv.Add(new Vector4(-5, y, x, q.seed)); }
                Quad(o, o + 1, o + 2, o + 3);
            }
            foreach (var q in wisps)
            {
                float a = Mathf.SmoothStep(0, 1, q.age / .35f) * Mathf.SmoothStep(0, 1, (q.life - q.age) / .6f), rest = q.age > q.land && q.age < q.leave ? 1 : 0, fl = Mathf.Lerp(Mathf.Sin(q.age * 26f) * 62f, 34f + Mathf.Sin(q.age * 3.2f) * 26f, rest); var f = q.fwd; f.y *= .3f; f.Normalize(); var rt = Vector3.Cross(Vector3.up, f).normalized; const float S = .088f;
                int g0 = v.Count; float gr = .20f; for (int i = 0; i < 4; i++) { float x = i % 2, y = i / 2; V(q.pos + cr * (x * 2 - 1) * gr + cu * (y * 2 - 1) * gr, a, -9, y, x); } Quad(g0, g0 + 1, g0 + 2, g0 + 3);
                for (int sd = -1; sd <= 1; sd += 2)
                {
                    var w = Quaternion.AngleAxis(-sd * fl, f) * (rt * sd); var n = Vector3.up * .004f; int o = v.Count; var p0 = q.pos;
                    V(p0 + f * S * .35f, a, -10, 1f, 0); V(p0 + w * S * 1.0f + f * S * .95f, a, -10, 0.25f, 0); V(p0 - f * S * .1f, a, -10, 1f, 0); V(p0 + w * S * 1.15f + f * S * .15f, a, -10, 0.5f, 0); Quad(o, o + 1, o + 2, o + 3);   // 前翅
                    o = v.Count; V(p0 - f * S * .05f, a, -10, 0.9f, 0); V(p0 + w * S * .85f + f * S * .02f, a, -10, 0.35f, 0); V(p0 - f * S * .45f, a, -10, 0.9f, 0); V(p0 + w * S * .62f - f * S * .85f, a, -10, 0.15f, 0); Quad(o, o + 1, o + 2, o + 3);   // 後翅
                }
            }
            // 劍身微光
            if (glowNow > .02f && bladeBase && bladeTip && bladeTip.gameObject.activeInHierarchy)
            {
                Vector3 a0 = bladeBase.position, b0 = bladeTip.position, d = (b0 - a0).normalized, sd = Vector3.Cross(d, (a0 - cp).normalized).normalized * Mathf.Lerp(.035f, .075f, glowNow); b0 += d * .06f; int o = v.Count; float a = glowNow * .8f, fl = clock * .35f;
                V(a0 - sd, a, -6, 0, 0, fl); V(a0 + sd, a, -6, 1, 0, fl); V(b0 - sd, a, -6, 0, 1, fl); V(b0 + sd, a, -6, 1, 1, fl); Quad(o, o + 1, o + 2, o + 3);
            }
            // 刀光：主弧一道，外面再疊三道細弧，稍微歪一點、慢半拍
            var first = new Dictionary<int, int>(); var end = new Dictionary<int, int>();
            for (int i = 0; i < s.Count; i++) { if (!first.ContainsKey(s[i].id)) first[s[i].id] = i; end[s[i].id] = i; }
            Vector3 fw0 = transform.parent ? transform.parent.forward : Vector3.forward;
            for (int e = 0; e < 4; e++)
            {
                var tilt = Quaternion.AngleAxis(e == 0 ? 0 : e == 1 ? 5f : e == 2 ? -5f : 9f, fw0); float grow = e == 0 ? 1f : e == 1 ? .97f : e == 2 ? .80f : 1.07f, thin = e == 0 ? 1f : e == 1 ? .80f : .10f, late = e == 1 ? .16f : e * .07f;
                for (int i = 0; i < s.Count; i++)
                {
                    float n0 = Mathf.Max(1, end[s[i].id] - first[s[i].id]), g = (i - first[s[i].id]) / n0, w = Mathf.SmoothStep(0, 1, g / .45f) * Mathf.SmoothStep(0, 1, (1 - g) / .22f);   // 頭尾都收尖
                    float age = Mathf.Clamp01((clock - s[i].t) / life + late), a = Mathf.Pow(1 - age, 1.15f) * Mathf.Lerp(.15f, 1, w) * (e == 0 ? 1 : e == 1 ? .42f : .55f); int o = v.Count;
                    Vector3 h = s[i].a, t = e == 0 ? s[i].b : h + tilt * (s[i].b - h) * grow;
                    V(Vector3.Lerp(h, t, 1 - (1 - Mathf.Lerp(.24f, .80f, Mathf.Pow(age, .9f))) * Mathf.Max(w, .02f) * thin), a, age, e == 0 ? 0 : .35f, s[i].t * 4.2f, s[i].id * .37f + e * .21f); V(t, a, age, 1, s[i].t * 4.2f, s[i].id * .37f + e * .21f);
                    if (i + 1 < s.Count && s[i + 1].id == s[i].id) Quad(o, o + 1, o + 2, o + 3);
                }
            }
            foreach (var q in shards)
            {
                float k = q.age / q.life; int o = v.Count; var rot = Quaternion.AngleAxis(q.spin * q.age, q.axis);
                if (q.ice)
                {   // 碎冰：八面體小冰塊
                    Vector3 X = rot * Vector3.right * q.size * .45f, Y = rot * Vector3.up * q.size, Z = rot * Vector3.forward * q.size * .45f; float a = Mathf.Min(1, (1 - k) * 2.5f); var rim = new[] { X, Z, -X, -Z };
                    for (int j = 0; j < 4; j++) for (int s2 = -1; s2 <= 1; s2 += 2) { Vector3 A = rim[j], C = rim[(j + 1) % 4], T0 = Y * s2, n = Vector3.Cross(C - A, T0 - A) * s2; if (Vector3.Dot(n, q.p - cp) > 0) continue; float sh = Mathf.Clamp01(.45f + .5f * n.normalized.y + .15f * (j % 2)); int z = v.Count; I(q.p + A, a, sh, .5f, -1, 0); I(q.p + C, a, sh, .5f, 1, 0); I(q.p + T0, a, Mathf.Clamp01(sh + .2f), 1, 0, 0); tri.Add(z); tri.Add(z + 1); tri.Add(z + 2); }
                    continue;
                }
                if (q.petal)
                {
                    Vector3 x = rot * Vector3.right * q.size * .62f, y = rot * Vector3.up * q.size, z = rot * Vector3.forward * q.size * .28f; float a = Mathf.Min(1, (1 - k) * 2.2f); var col = new Color(petal.r, petal.g, petal.b, a);
                    void Pv(Vector3 p, float yy) { v.Add(p); c.Add(col); uv.Add(new Vector4(-3, yy, 0, 0)); }
                    Pv(q.p - y, 0); Pv(q.p - x + z, .6f); Pv(q.p + x + z, .6f); Pv(q.p + y * .9f, 1); Quad(o, o + 1, o + 2, o + 3); continue;
                }
                {
                    float z = q.size * (1 - k * .6f), a = Mathf.Min(1, (1 - k) * 1.8f); var fw = q.v.sqrMagnitude > .01f ? q.v.normalized : Vector3.up;
                    Vector3 x = rot * Vector3.right * z, y = fw * z * (1.6f + Mathf.Min(q.v.magnitude * .35f, 3f));
                    V(q.p - x, a, -1, 0); V(q.p + y, a, -1, 1); V(q.p - y, a, -1, 1); V(q.p + x, a, -1, 0); Quad(o, o + 1, o + 2, o + 3);
                }
            }
            foreach (var q in ribbons)
            {
                float k = q.age / q.life, hd = Mathf.Clamp01(1 - (1 - k) * (1 - k) * 1.05f + .05f), tl = Mathf.Clamp01(hd - .62f * Mathf.Sin(Mathf.PI * Mathf.Clamp01(k * .9f + .1f))), a = Mathf.Min(1, (1 - k) * 2.4f); const int N = 54; int o = v.Count;
                for (int i = 0; i <= N; i++)
                {
                    float g = i / (float)N, u = Mathf.Lerp(tl, hd, g), an = q.a0 - u * q.turns * Mathf.PI * 2, r = Mathf.Lerp(q.r0, q.r1, u), w = q.w * Mathf.Sin(Mathf.PI * Mathf.Pow(g, 1.4f)); var c0 = q.at + new Vector3(Mathf.Cos(an) * r, Mathf.Lerp(q.y0, q.y1, u) + .06f * Mathf.Sin(u * 15), Mathf.Sin(an) * r); var up = (Vector3.up + new Vector3(Mathf.Cos(an), 0, Mathf.Sin(an)) * .5f).normalized;
                    V(c0 - up * w, a * Mathf.Lerp(.2f, 1, g), .25f + .45f * k, .12f, u * 1.8f, q.a0); V(c0 + up * w, a * Mathf.Lerp(.2f, 1, g), .25f + .45f * k, .95f, u * 1.8f, q.a0); if (i < N) Quad(o + i * 2, o + i * 2 + 1, o + i * 2 + 2, o + i * 2 + 3);
                }
            }
            foreach (var q in blades)
            {
                float show = Mathf.SmoothStep(0, 1, q.age / .09f), a = show * Mathf.Min(1, (q.life - q.age) * 5f); if (a <= 0) continue;
                Vector3 d = q.dir, view = (q.p - cp).normalized, side = Vector3.Cross(d, view).normalized; float L = q.len * show, w = .03f; Vector3 hilt = q.p - d * L * .62f, tip = q.p + d * L * .5f, gd = q.p - d * L * .36f;
                int o = v.Count; V(hilt - side * .11f, 0, -4, 0); V(hilt, a * .3f, -4, .5f); V(hilt + side * .11f, 0, -4, 0); V(tip - side * .07f, 0, -4, 0); V(tip, a * .3f, -4, .5f); V(tip + side * .07f, 0, -4, 0); Quad(o, o + 1, o + 3, o + 4); Quad(o + 1, o + 2, o + 4, o + 5);   // 光暈
                o = v.Count; V(gd - side * w, a, -4, .1f); V(gd, a, -4, .92f); V(gd + side * w, a, -4, .1f); V(tip - d * L * .12f - side * w * .8f, a, -4, .1f); V(tip - d * L * .12f, a, -4, 1); V(tip - d * L * .12f + side * w * .8f, a, -4, .1f); V(tip, a, -4, .8f);
                Quad(o, o + 1, o + 3, o + 4); Quad(o + 1, o + 2, o + 4, o + 5); tri.Add(o + 3); tri.Add(o + 4); tri.Add(o + 6); tri.Add(o + 4); tri.Add(o + 5); tri.Add(o + 6);
                o = v.Count; V(gd - side * .11f - d * .03f, a, -4, .1f); V(gd + d * .028f, a, -4, .9f); V(gd - d * .028f, a, -4, .7f); V(gd + side * .11f - d * .03f, a, -4, .1f); Quad(o, o + 1, o + 2, o + 3);   // 護手
                o = v.Count; V(hilt - side * .01f, a, -4, .35f); V(hilt + side * .01f, a, -4, .6f); V(gd - side * .01f, a, -4, .35f); V(gd + side * .01f, a, -4, .6f); Quad(o, o + 1, o + 2, o + 3);
                if (q.age > q.wait && !q.stuck) { float T = Mathf.Min((q.age - q.wait) * q.speed, 2.2f); o = v.Count; V(gd - side * .035f, a * .5f, -4, .3f); V(gd + side * .035f, a * .5f, -4, .3f); V(gd - d * T, 0, -4, .6f); tri.Add(o); tri.Add(o + 1); tri.Add(o + 2); }
            }
            foreach (var q in bursts)
            {
                float k = q.age / q.life, e = 1 - (1 - k) * (1 - k) * (1 - k), a = (1 - k) * (1 - k);
                if (q.kind == 1)
                {
                    for (int z = 0; z < 2; z++)
                    {
                        float r1 = Mathf.Lerp(.3f, z == 0 ? 2.9f : 1.9f, e) * q.s, r0 = r1 * Mathf.Lerp(.62f, z == 0 ? .90f : .97f, e); const int N = 64; int o = v.Count;
                        for (int i = 0; i <= N; i++) { float g = i * Mathf.PI * 2 / N; var d = new Vector3(Mathf.Cos(g), 0, Mathf.Sin(g)); V(q.p + d * r0 + Vector3.up * .05f, a * .62f, -8, 0, i / (float)N * 5f, k); V(q.p + d * r1 + Vector3.up * .05f, a * .62f, -8, 1, i / (float)N * 5f, k); if (i < N) Quad(o + i * 2, o + i * 2 + 1, o + i * 2 + 2, o + i * 2 + 3); }
                    }
                }
                else if (q.kind == 5)
                {   // 上撩：貼地往前、再衝天的一道弧光，加一支直立的光刃
                    var c0 = q.p - q.dir * .75f + Vector3.up * 1.55f; const int N = 40; float hd = Mathf.Clamp01(q.age / .13f); int o = v.Count;
                    for (int i = 0; i <= N; i++) { float u = i / (float)N * hd, th = Mathf.Lerp(-2.15f, 1.75f, u), w = Mathf.Sin(Mathf.PI * Mathf.Pow(u / Mathf.Max(hd, .01f), 1.6f)); var d = q.dir * Mathf.Cos(th) + Vector3.up * Mathf.Sin(th); float ro = 1.95f + .9f * Mathf.Max(0, th) * .35f, ri = ro - (.10f + .75f * w) * (1 - k * .6f); V(c0 + d * ri + Vector3.Cross(Vector3.up, q.dir) * (.42f * w), (1 - k) * w, k, 0, u * 2.2f, q.seed * .1f); V(c0 + d * ro, (1 - k) * w, k, 1, u * 2.2f, q.seed * .1f); if (i < N) Quad(o + i * 2, o + i * 2 + 1, o + i * 2 + 2, o + i * 2 + 3); }
                    foreach (var (off, L, wd) in new[] { (0f, 4.4f, .30f), (.32f, 2.6f, .13f), (-.30f, 2.2f, .12f) }) Spear(q.p + cr * off - Vector3.up * .1f, Vector3.up, L * Mathf.SmoothStep(.15f, 1, q.age / .10f), wd * (1 - k), a * (off == 0 ? 1 : .7f), cf);
                }
                else if (q.kind == 6)
                {   // 交叉斬：兩道斜的大弧，像張開的翅膀
                    var rt = Vector3.Cross(Vector3.up, q.dir).normalized; const int N = 44;
                    for (int j = 0; j < 2; j++)
                    {
                        float sg = j == 0 ? 1 : -1, hd = Mathf.Clamp01(q.age / .10f); var ax = (rt + Vector3.up * .36f * sg).normalized; int o = v.Count;
                        for (int i = 0; i <= N; i++) { float g = i / (float)N, u = sg > 0 ? g * hd : 1 - g * hd, th = Mathf.Lerp(-.25f, Mathf.PI + .25f, u), w = Mathf.Sin(Mathf.PI * Mathf.Clamp01(g)); var d = ax * Mathf.Cos(th) + (q.dir + Vector3.up * .06f) * Mathf.Sin(th) * .74f; float ro = Mathf.Lerp(2.3f, 2.95f, e), ri = ro - (.08f + .72f * w) * (1 - k * .55f); V(q.p + d * ri - Vector3.up * (.62f * w), (1 - k) * w, k * .9f, 0, u * 2.6f, q.seed * .1f + j); V(q.p + d * ro, (1 - k) * w, k * .9f, 1, u * 2.6f, q.seed * .1f + j); if (i < N) Quad(o + i * 2, o + i * 2 + 1, o + i * 2 + 2, o + i * 2 + 3); }
                    }
                }
                else if (q.kind == 7)
                {   // 掠身：一線長光，慢慢收細
                    float L = q.s * Mathf.Clamp01(q.age / .10f); foreach (var (up, wd, al) in new[] { (0f, .055f, 1f), (.20f, .022f, .7f), (-.24f, .026f, .6f) }) Spear(q.p + Vector3.up * up, q.dir, L, wd * Mathf.Pow(1 - k, 1.2f) + .004f, Mathf.Pow(1 - k, .8f) * al, cf);
                }
                else if (q.kind == 8)
                {   // 炸開：一團柔光加往上散的光芒
                    int o = v.Count; float gr = Mathf.Lerp(1.6f, 3.9f, e); for (int i = 0; i < 4; i++) { float x = i % 2, y = i / 2; V(q.p + cr * (x * 2 - 1) * gr + cu * (y * 2 - 1) * gr, 1.5f * Mathf.Pow(1 - k, 1.6f), -9, y, x); } Quad(o, o + 1, o + 2, o + 3);
                    var g = new System.Random(q.seed); for (int j = 0; j < 9; j++) { float an = j * 2.399f, tl = .25f + .55f * (float)g.NextDouble(); var d = (Vector3.up + new Vector3(Mathf.Cos(an), 0, Mathf.Sin(an)) * tl).normalized; Spear(q.p - Vector3.up * .9f + d * .3f, d, Mathf.Lerp(1.2f, 4.6f, e) * (.6f + .5f * (float)g.NextDouble()), .13f * (1 - k), a * .9f, cf); }
                }
                else if (q.kind == 4)
                {
                    // 冰晶：瞬間竄出、停一下、碎掉淡出
                    var g = new System.Random(q.seed); float up = Mathf.SmoothStep(0, 1, q.age / .08f), fade = Mathf.Clamp01((1 - k) * 2.4f) * .92f;
                    for (int j = 0; j < 17; j++)
                    {
                        float an = j * 2.399f, rr = .35f + 1.25f * Mathf.Sqrt(j / 17f), hh = (.35f + .75f * (float)g.NextDouble()) * (1.25f - rr * .35f) * up, w = .03f + .035f * (float)g.NextDouble(); Vector3 d = new Vector3(Mathf.Cos(an), 0, Mathf.Sin(an)), b = q.p + d * rr, t = b + (Vector3.up + d * (.3f + .75f * (float)g.NextDouble())).normalized * hh; Vector3 x = Vector3.Cross(d, Vector3.up) * w, y = d * w;
                        var cs = new[] { b - x, b - y, b + x, b + y }; Vector3 mid = Vector3.Lerp(b, t, .72f) - b;
                        for (int f = 0; f < 4; f++) { int o = v.Count; float sh = f == 0 ? .75f : f == 1 ? .3f : f == 2 ? .5f : .15f; V(cs[f], fade * .55f, -4, sh * .3f); V(cs[(f + 1) % 4], fade * .55f, -4, sh * .3f); V(cs[f] + mid, fade, -4, sh); V(cs[(f + 1) % 4] + mid, fade, -4, sh); V(t, fade, -4, 1); Quad(o, o + 1, o + 2, o + 3); tri.Add(o + 2); tri.Add(o + 3); tri.Add(o + 4); }
                    }
                }
                else if (q.kind >= 2)
                {
                    // 命中斬痕：一長一短交叉的細光，先長後縮
                    { var g2 = new System.Random(q.seed + 5); float ba = (float)g2.NextDouble() * .7f - .35f + (q.seed % 2 == 0 ? .6f : -.6f); for (int j = 0; j < (q.kind == 3 ? 2 : 1); j++) { float g0 = j == 0 ? ba : -ba * 1.25f, L = (q.kind == 3 ? 1.35f : .8f) * (j == 0 ? 1 : .7f) * Mathf.SmoothStep(.35f, 1, q.age / .05f), w = (q.kind == 3 ? .13f : .085f) * (1 - k * .85f); Vector3 d = cr * Mathf.Cos(g0) + cu * Mathf.Sin(g0), n = Vector3.Cross(d, cf).normalized * w, o3 = q.p - cf * .32f; int o = v.Count; const int N = 8; for (int i = 0; i <= N; i++) { float u = i / (float)N, ww = Mathf.Sin(Mathf.PI * u); V(o3 + d * L * (u * 2 - 1) - n * ww, a, -7, 0, u); V(o3 + d * L * (u * 2 - 1) + n * ww, a, -7, 1, u); if (i < N) Quad(o + i * 2, o + i * 2 + 1, o + i * 2 + 2, o + i * 2 + 3); } } }
                    // 命中閃光：放射狀的尖光，一長配幾短，永遠正對鏡頭
                    var g = new System.Random(q.seed); float big = q.kind == 3 ? 1.25f : .85f, tw = (float)g.NextDouble() * Mathf.PI;
                    for (int j = 0; j < 10; j++)
                    {
                        float g0 = tw + j * Mathf.PI / 5 + ((float)g.NextDouble() - .5f) * .35f, L = (j % 5 == 0 ? .95f : .28f + .3f * (float)g.NextDouble()) * big * Mathf.Lerp(.55f, 1.15f, e), w = .026f * big * (1 - k); Vector3 d = cr * Mathf.Cos(g0) + cu * Mathf.Sin(g0), n = Vector3.Cross(d, cf).normalized, o3 = q.p - cf * .3f;
                        int o = v.Count; V(o3 - d * .04f, a, -2, 1); V(o3 + d * L * .22f + n * w, a, -2, .5f); V(o3 + d * L * .22f - n * w, a, -2, .5f); V(o3 + d * L, a, -2, 1); foreach (var x in new[] { 0, 1, 2, 1, 3, 2 }) tri.Add(o + x);
                    }
                }
                else
                {
                    float L = Mathf.Lerp(1.2f, 3.4f, e), w = .17f * (1 - k); Vector3 side = Vector3.Cross(q.dir, Vector3.up).normalized;
                    foreach (var n in new[] { side, Vector3.up })
                    {
                        int o = v.Count; Vector3 b = q.p + q.dir * L * k * .4f, m = b + q.dir * L * .3f, t = b + q.dir * L;
                        V(b, a, -2, 1); V(m + n * w, a, -2, 0); V(m, a, -2, 1); V(m - n * w, a, -2, 0); V(t, a, -2, 1);
                        foreach (var x in new[] { 0, 1, 2, 0, 2, 3, 2, 1, 4, 3, 2, 4 }) tri.Add(o + x);
                    }
                }
            }
            if (tri.Count == 0) return;
            mesh.SetVertices(v); mesh.SetColors(c); mesh.SetUVs(0, uv); mesh.SetTriangles(tri, 0); mesh.RecalculateBounds();
        }
    }
}
