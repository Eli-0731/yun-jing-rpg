using UnityEngine;

namespace YunJing
{
    // 12/25 即時布料：裙子、外袍、袖子、長髮都用同一個解算器（重量＋空氣阻力＋風＋碰撞），不再播預烘的擺動。
    // 每條骨鏈的節點是粒子，同一圈的鄰鏈互相拉住；固定小步長計算，跟幀數無關。
    [DefaultExecutionOrder(100)]
    public sealed class HeroineCloth : MonoBehaviour
    {
        [System.Serializable] public sealed class Group
        {
            public string name; public int chains, count;      // chains 條，每條 count 根骨頭
            public Transform[] bones;                          // chains*count
            public Transform[] parent;                         // 每條鏈掛在哪根骨頭
            public Vector3[] restPos; public Quaternion[] restRot;   // 綁定姿勢：每節相對 parent（count+1 個點，最後一個是尾端）
            public float[] radius;                             // (chains*(count+1))*膠囊數：離每個膠囊的最小距離
            public bool ring;                                  // 頭尾相接（裙子一圈）
            public float coh = 0;                              // 整片一致：鄰鏈的擺動互相帶（布才不會碎成尖角）
            public float stretch = 1.45f;                      // 鄰鏈最多被拉開幾倍
            public float link = 1;                             // 鄰鏈拉力 0～1
            public float hzRoot = 3, hzTip = .4f, bendHz = 2;  // 回到原形的彈簧頻率、彎曲的順滑
            public float phase = .5f;                          // 相鄰兩條鏈差多少相位
            public float live = 1;                             // 細碎的飄動：越大越靈動
            public float drag = 2.5f, gravity = 9.8f, maxAngle = 70, inertia = .8f, wind = 1;
            public float smoothRun = 0;                       // 跑起來時改用這個（裙子要跟得上腿）
            public float smooth = 0;                          // 輸出平滑（每秒追上幾次），0 = 不用
            public float body = 3;                             // 布本身的阻尼（相對身體的速度），越大越不會亂甩
            public float calmRun = 0;                         // 跑起來時的上限（0 = 跟 calm 一樣）
            public float calm = 1;                             // 站、走、跑時角度上限打幾折（出刀才完全放開）
            public float stream = 0;                          // 跑動時的迎面氣流：穩定往後推（公尺／秒² 每 1 公尺／秒）
            public float legs = 0;                             // 出招時：裙襬順著跨出去的腿張開（0～1）
            public float spin = 0;                             // 轉身時往外張開的力
            public Transform[] dA, dB; public Vector3[] pA, pB; public float[] dW;   // 靠在身上：每個點掛在自己高度的兩根脊椎骨之間（綁定姿勢的形狀）
            public float hangBack;                             // 直線往身後傾多少（公尺／公尺）
            public float hang;                                 // 原形往正下方拉直的比例（長髮靜止時筆直）
            public bool useAnim;                               // 原形跟著動作檔走（胸前長髮貼著胸口）
            public Transform back; public Vector3 backN, backP; // 長髮永遠在背後這個平面的後面，彎腰也不會滑到胸前
            public bool down;                                  // 袖子：掛著的那根骨頭先繞前臂轉到開口朝地，再往下垂
            public Transform[] axis;                           // 每條鏈：掛點骨頭朝向哪個關節（前臂→手、上臂→手肘）
            public Transform[] armA, armB; public float armR = .05f;   // 自己這隻手臂的膠囊，袖子不穿過手
            public int ring2 = -1; public float ringGap = .02f; public bool gapTip;   // 不能陷進哪一組裙圈（長髮、袖子）
            public int over = -1; public float gap = .012f;    // 疊在哪一組外面
        }
        public bool forceHot;   // 批次拍圖用：當成正在出招
        public Group[] groups; public Transform[] capA, capB; public float floor = .02f;
        public Vector3 wind = new Vector3(1.0f, .06f, .62f); public float gust = .07f, step = 1f / 90f;

        sealed class S { public Vector3[] x, p, want, wantPrev; public Quaternion[] pr, prPrev, ar; public int[] caps; public float[] capR; public float[] len, side; public float[] roll; public bool rolled; public Vector3[] vis; }
        S[] st; Vector3[] ca, cb, caP, cbP; Vector3 rootP, velS; Transform hips; float yawP, yawV, energy, airK; Animator anim; float clock, frame = 1f / 60; bool ready;
        public void ResetState() { ready = false; }

        void Targets(Group g, S s)
        {
            int m = g.count + 1;
            for (int c = 0; c < g.chains; c++)
            {
                var t = g.parent[c]; s.pr[c] = t.rotation;
                if (g.down && (c == 0 || g.parent[c] != g.parent[c - 1]))
                {
                    var fa = g.axis[c].position - t.position; if (fa.sqrMagnitude > 1e-6f) { fa.Normalize(); var o0 = t.TransformVector(g.restPos[1] - g.restPos[0]); var a = Vector3.ProjectOnPlane(o0, fa); var b = Vector3.ProjectOnPlane(Vector3.down, fa); if (b.magnitude > .12f && a.sqrMagnitude > 1e-6f) { float want = Mathf.Clamp(Vector3.SignedAngle(a, b, fa), -115, 115) * Mathf.InverseLerp(.12f, .4f, b.magnitude); s.roll[c] = Mathf.Lerp(s.roll[c], want, s.rolled ? .18f : 1); } t.rotation = Quaternion.AngleAxis(s.roll[c], fa) * t.rotation; }
                    s.pr[c] = t.rotation;
                }
                if (g.down)
                {
                    var hd = t.TransformPoint(g.restPos[c * m]); s.want[c * m] = hd; for (int j = 1; j < m; j++) s.want[c * m + j] = s.want[c * m + j - 1] + Vector3.Slerp(t.TransformVector(g.restPos[c * m + j] - g.restPos[c * m + j - 1]).normalized, Vector3.down, .85f) * t.TransformVector(g.restPos[c * m + j] - g.restPos[c * m + j - 1]).magnitude; s.pr[c] = t.rotation; continue;
                }
                if (g.useAnim)
                {
                    for (int j = 0; j < g.count; j++) { var b = g.bones[c * g.count + j]; s.want[c * m + j] = b.position; s.ar[c * m + j] = b.rotation; }
                    s.want[c * m + m - 1] = s.want[c * m + m - 2] * 2 - s.want[c * m + m - 3]; continue;
                }
                for (int j = 0; j < m; j++) s.want[c * m + j] = t.TransformPoint(g.restPos[c * m + j]);
                if (g.legs > 0 && energy > 0) LegSpread(g, s, c, m);
                if (g.dA != null && g.dA.Length > 0) { for (int j = 1; j < m; j++) { int i = c * m + j; s.want[i] = Vector3.Lerp(g.dA[i].TransformPoint(g.pA[i]), g.dB[i].TransformPoint(g.pB[i]), g.dW[i]); } continue; }
                var hd0 = Vector3.down; if (g.hangBack > 0 && g.back) hd0 = (Vector3.down + Vector3.ProjectOnPlane(-g.back.TransformDirection(g.backN), Vector3.up).normalized * g.hangBack).normalized;
                if (g.hang > 0) for (int j = 1; j < m; j++) { var a = t.TransformVector(g.restPos[c * m + j] - g.restPos[c * m + j - 1]); s.want[c * m + j] = s.want[c * m + j - 1] + Vector3.Slerp(a.normalized, hd0, g.hang) * a.magnitude; }
            }
        }
        // 腿往哪邊跨，那一側的裙襬就跟著張開多少（capA/capB 0～3 = 左大腿、左小腿、右大腿、右小腿）
        void LegSpread(Group g, S s, int c, int m)
        {
            var o = Vector3.ProjectOnPlane(s.want[c * m + m - 1] - hips.position, Vector3.up).normalized; Vector3 swing = Vector3.zero;
            for (int l = 0; l < 2; l++)
            {
                Vector3 a = capA[l * 2].position, kn = capB[l * 2].position, an = capB[l * 2 + 1].position; float len = Vector3.Distance(a, kn) + Vector3.Distance(kn, an);
                var hk = Vector3.ProjectOnPlane(kn - a, Vector3.up); var ha = Vector3.ProjectOnPlane(an - a, Vector3.up); var h = ha.sqrMagnitude > hk.sqrMagnitude ? ha : hk; float mag = h.magnitude; if (mag < .02f) continue; var d = h / mag;
                float al = Vector3.Dot(o, d), w = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.05f, .92f, al)); var add = d * (Mathf.Max(0, mag / len - .12f) * w); if (add.sqrMagnitude > swing.sqrMagnitude) swing = add;
            }
            float k = swing.magnitude * g.legs * energy; if (k < .01f) return; var dir = swing.normalized; float ang = Mathf.Min(72, Mathf.Asin(Mathf.Clamp01(k * 1.12f)) * Mathf.Rad2Deg); var axis = Vector3.Cross(Vector3.down, dir); var x0 = s.want[c * m]; var pr = x0;
            for (int j = 1; j < m; j++) { var v = s.want[c * m + j] - pr; pr = s.want[c * m + j]; float cur = Mathf.Atan2(Vector3.Dot(v, dir), -v.y) * Mathf.Rad2Deg, more = Mathf.Max(0, ang - cur) * Mathf.Lerp(.75f, 1f, (float)j / g.count); s.want[c * m + j] = s.want[c * m + j - 1] + Quaternion.AngleAxis(more, axis) * v; }
        }
        void Caps() { for (int i = 0; i < capA.Length; i++) { ca[i] = capA[i].position; cb[i] = capB[i].position; } }

        void Init()
        {
            st = new S[groups.Length]; int k = capA.Length; ca = new Vector3[k]; cb = new Vector3[k]; caP = new Vector3[k]; cbP = new Vector3[k]; Caps(); ca.CopyTo(caP, 0); cb.CopyTo(cbP, 0);
            for (int q = 0; q < groups.Length; q++)
            {
                var g = groups[q]; int m = g.count + 1, n = g.chains * m; var s = st[q] = new S { x = new Vector3[n], p = new Vector3[n], want = new Vector3[n], wantPrev = new Vector3[n], pr = new Quaternion[g.chains], prPrev = new Quaternion[g.chains], len = new float[n], side = new float[n], ar = new Quaternion[n], roll = new float[g.chains] };
                Targets(g, s); s.rolled = true; s.want.CopyTo(s.x, 0); s.want.CopyTo(s.p, 0); s.want.CopyTo(s.wantPrev, 0); s.pr.CopyTo(s.prPrev, 0);
                for (int c = 0; c < g.chains; c++) for (int j = 0; j < m; j++)
                {
                    int i = c * m + j; if (j > 0) s.len[i] = Vector3.Distance(s.want[i], s.want[i - 1]);
                    int d = c + 1 < g.chains ? c + 1 : g.ring ? 0 : -1; if (d >= 0) s.side[i] = Vector3.Distance(s.want[i], s.want[d * m + j]);
                }
            }
            rootP = transform.position; hips = groups[0].parent[0]; yawP = Yaw(); yawV = 0; anim = GetComponentInChildren<Animator>(); ready = true;
        }

        float Yaw() { var f = Vector3.ProjectOnPlane(hips.TransformPoint(groups[0].restPos[0]) - hips.TransformPoint(groups[0].restPos[groups[0].chains / 2 * (groups[0].count + 1)]), Vector3.up); return Mathf.Atan2(f.x, f.z) * Mathf.Rad2Deg; }   // 腰圈左右兩點 → 轉身角度

        public HeroineSheathIK sheathIK;
        void LateUpdate() { if (Application.isPlaying) Step(Time.deltaTime); }

        // 風：慢慢變強變弱，加上往下、往後跑的波紋
        Vector3 Wind(Vector3 x, float t, float seed, float live)
        {
            float g = .55f + .75f * Mathf.PerlinNoise(t * .42f, 3.1f) + .35f * Mathf.PerlinNoise(t * 1.3f, 9.7f);
            var fw = wind.normalized; var side = new Vector3(-wind.z, 0, wind.x).normalized; float a = Vector3.Dot(x, fw) * 5.5f - x.y * 6.5f;
            float r = Mathf.Sin(a - t * 3.7f + seed) * .55f + Mathf.Sin(a * 1.8f - t * 7.1f + seed * 2.3f) * .34f * live + Mathf.Sin(a * 3.1f - t * 12.7f + seed * 4.1f) * .22f * live;
            float q = Mathf.Sin(a * .8f - t * 2.7f + seed * 1.6f) * .45f + Mathf.Sin(a * 2.3f - t * 9.3f + seed * 3.3f) * .22f * live;
            return (wind * g + side * r + fw * q + Vector3.up * (.18f * live * Mathf.Sin(a * 1.5f - t * 8.1f + seed * 2.7f))) * gust;
        }

        public void Step(float dt)
        { if (sheathIK) sheathIK.Step();
            if (groups == null || dt <= 0) return; if (!ready) Init();
            if (dt > .1f) dt = .1f; Shader.SetGlobalFloat("_HeroFootY", transform.position.y);
            Caps(); var move = transform.position - rootP; if (move.sqrMagnitude > 4) { ready = false; Init(); move = Vector3.zero; } rootP = transform.position; { var mv = move / dt; mv.y *= .4f; velS = Vector3.Lerp(velS, Vector3.ClampMagnitude(mv, 6.5f), 1 - Mathf.Exp(-5f * dt)); }
            for (int q = 0; q < groups.Length; q++)
            {
                Targets(groups[q], st[q]); var s = st[q]; var sh = move * (1 - groups[q].inertia);   // 走跑的位移只吃一部分，才不會被拖得太平
                for (int i = 0; i < s.x.Length; i++) { s.x[i] += sh; s.p[i] += sh; }
            }
            float yw = Yaw(); yawV = Mathf.Lerp(yawV, Mathf.DeltaAngle(yawP, yw) / dt * Mathf.Deg2Rad, 1 - Mathf.Exp(-14f * dt)); yawP = yw;
            bool hot = forceHot || anim && (anim.GetCurrentAnimatorStateInfo(0).IsTag("Slash") || anim.IsInTransition(0) && anim.GetNextAnimatorStateInfo(0).IsTag("Slash")); energy = Mathf.MoveTowards(energy, hot ? 1 : 0, dt * (hot ? 5f : 1.4f));
            airK = hips ? Mathf.SmoothStep(0, 1, (hips.position.y - transform.position.y - 1.56f) / .26f) : 0;   // 技能騰得很高時，裙子不准翻過腰（一般六刀跳不到這個高度，不受影響）
            int n = Mathf.Max(1, Mathf.CeilToInt(dt / step - .001f)); float h = dt / n; frame = dt;
            for (int k = 1; k <= n; k++) { float u = (float)k / n; clock += h; for (int q = 0; q < groups.Length; q++) Sub(q, u, h); }
            for (int q = 0; q < groups.Length; q++) { Write(groups[q], st[q]); var s = st[q]; s.want.CopyTo(s.wantPrev, 0); s.pr.CopyTo(s.prPrev, 0); }
            ca.CopyTo(caP, 0); cb.CopyTo(cbP, 0);
        }

        void Sub(int q, float u, float h)
        {
            var g = groups[q]; var s = st[q]; int m = g.count + 1; float keep = Mathf.Exp(-g.drag * h), rate = 1f / frame;
            for (int c = 0; c < g.chains; c++)
            {
                int b = c * m; s.p[b] = s.x[b]; s.x[b] = Vector3.Lerp(s.wantPrev[b], s.want[b], u); float seed = q * 1.7f + c * g.phase, vary = 1 + .16f * Mathf.Min(1, g.live) * Mathf.Sin(c * 2.4f + q);   // live=0：每條骨鏈完全同一種布，跟著腿的節拍
                for (int j = 1; j < m; j++)
                {
                    int i = b + j; var v = (s.x[i] - s.p[i]) / h; float t = (float)j / g.count; var w = Wind(s.x[i], clock, seed, g.live) * (g.wind * t * Mathf.Lerp(.75f, 1.15f, energy));
                    v = w + (v - w) * Mathf.Pow(keep, vary); var vb = (s.want[i] - s.wantPrev[i]) * rate; v = vb + (v - vb) * Mathf.Exp(-g.body * Mathf.Lerp(1.75f, 1f, energy) * h * (1.6f - t)); v += Vector3.down * (g.gravity * h) - velS * (Mathf.Min(1, velS.magnitude / 3.5f) * Mathf.Min(1, 4.2f / Mathf.Max(velS.magnitude, .1f)) * g.stream * t * h);   // 走路很弱、跑步才往後飄、疾跑不再加強（腿才不會露出裙子） if (g.spin > 0) v += Vector3.ProjectOnPlane(s.want[i] - hips.position, Vector3.up).normalized * (g.spin * Mathf.Min(Mathf.Abs(yawV), 14f) * t * h); v = Vector3.ClampMagnitude(v, 11f);
                    s.p[i] = s.x[i]; s.x[i] += v * h;
                }
            }
            // 回復原形（弱）＋彎曲順滑
            for (int c = 0; c < g.chains; c++)
            {
                int b = c * m; Vector3 pr = Vector3.zero, pa = Vector3.zero;
                for (int j = 1; j < m; j++)
                {
                    int i = b + j; float t = (j - 1f) / Mathf.Max(1, g.count - 1); var rest = Vector3.Lerp(s.wantPrev[i], s.want[i], u) - Vector3.Lerp(s.wantPrev[i - 1], s.want[i - 1], u); rest = rest.normalized;
                    float hz = Mathf.Lerp(g.hzRoot, g.hzTip, Mathf.Sqrt(t)) * (g.live <= 0 ? Mathf.Lerp(1, .55f, energy) : 1); float k1 = Mathf.Min(.9f, Sq(6.283f * hz * h));
                    s.x[i] += (s.x[i - 1] + rest * s.len[i] - s.x[i]) * k1;
                    if (j > 1) { var bend = Quaternion.FromToRotation(pr, pa) * rest; float k2 = Mathf.Min(.9f, Sq(6.283f * g.bendHz * h)); s.x[i] += (s.x[i - 1] + bend * s.len[i] - s.x[i]) * k2; }
                    pr = rest; pa = (s.x[i] - s.x[i - 1]).normalized;
                    if (g.maxAngle < 179) { float lim = g.maxAngle * Mathf.Lerp(g.calmRun > 0 ? Mathf.Lerp(g.calm, g.calmRun, Mathf.Clamp01((velS.magnitude - 1.3f) / 1.8f)) : g.calm, 1, energy), an = Vector3.Angle(rest, pa); if (an > lim) { pa = Vector3.Slerp(rest, pa, lim / an).normalized; var y = Vector3.Lerp(s.x[i], s.x[i - 1] + pa * s.len[i], .3f); s.p[i] += (y - s.x[i]) * .8f; s.x[i] = y; } }
                    if (g.legs > 0 && airK > 0) { float cap = 70, dn = Vector3.Angle(Vector3.down, pa); if (dn > cap) { pa = Vector3.Slerp(pa, Vector3.Slerp(Vector3.down, pa, cap / dn).normalized, airK).normalized; var y = Vector3.Lerp(s.x[i], s.x[i - 1] + pa * s.len[i], .5f); s.p[i] += (y - s.x[i]) * .85f; s.x[i] = y; } }
                }
            }
            if (g.coh > 0) for (int j = 1; j < m; j++)
            {
                Vector3 Dev(int c) { int i = c * m + j; return s.x[i] - Vector3.Lerp(s.wantPrev[i], s.want[i], u); }
                Vector3 prevD = Dev(g.ring ? g.chains - 1 : 0), first = Dev(0); for (int c = 0; c < g.chains; c++) { var me = Dev(c); var nx = c + 1 < g.chains ? Dev(c + 1) : g.ring ? first : me; int i = c * m + j; var add = ((prevD + nx) * .5f - me) * (1 - Mathf.Exp(-g.coh * h)); s.x[i] += add; s.p[i] += add; prevD = me; }
            }
            for (int it = 0; it < 2; it++)
            {
                if (g.link > 0) for (int c = 0; c < g.chains; c++)
                {
                    int d = c + 1 < g.chains ? c + 1 : g.ring ? 0 : -1; if (d < 0) continue;
                    for (int j = 1; j < m; j++)
                    {
                        int i = c * m + j, e = d * m + j; var dv = s.x[e] - s.x[i]; float l = dv.magnitude, r = s.side[i]; if (l < 1e-5f) continue;
                        float w = l > r * g.stretch ? r * g.stretch : l < r * .72f ? r * .72f : l; float f = (l - w) * .5f * g.link; if (f == 0) continue; dv *= f / l; s.x[i] += dv; s.x[e] -= dv;
                    }
                }
                Collide(g, s, m, u);
                if (g.back) { var nw = g.back.TransformDirection(g.backN).normalized; var pw = g.back.TransformPoint(g.backP); for (int i = 0; i < s.x.Length; i++) { if (i % m == 0) continue; float dd = Vector3.Dot(s.x[i] - pw, nw); if (dd > 0) { s.x[i] -= nw * dd; s.p[i] -= nw * (dd * .9f); } } }
                if (g.over >= 0) Outside(g, s, st[g.over], m); if (g.ring2 >= 0) KeepOut(g, s, groups[g.ring2], st[g.ring2], m);
                for (int c = 0; c < g.chains; c++) for (int j = 1; j < m; j++) { int i = c * m + j; var d = s.x[i] - s.x[i - 1]; float l = d.magnitude; if (l > 1e-6f) s.x[i] = s.x[i - 1] + d * (s.len[i] / l); }
            }
        }
        static float Sq(float a) => a * a;

        void Collide(Group g, S s, int m, float u)
        {
            float fy = transform.position.y + floor; int nc = capA.Length;
            if (s.caps == null) { var cl = new System.Collections.Generic.List<int>(); var cr = new System.Collections.Generic.List<float>(); for (int k = 0; k < nc; k++) { float mx = 0; for (int i = 0; i < s.x.Length; i++) mx = Mathf.Max(mx, g.radius[i * nc + k]); if (mx > 0) { cl.Add(k); cr.Add(mx); } } s.caps = cl.ToArray(); s.capR = cr.ToArray(); }
            for (int kk = 0; kk < s.caps.Length; kk++)
            {
                int k = s.caps[kk]; Vector3 a = Vector3.Lerp(caP[k], ca[k], u), ab = Vector3.Lerp(cbP[k], cb[k], u) - a; float L = Mathf.Max(ab.sqrMagnitude, 1e-6f), Lh = Mathf.Sqrt(L) * .5f;
                for (int c = 0; c < g.chains; c++) for (int j = 1; j < m; j++)
                {
                    int i = c * m + j; float r = g.radius[i * nc + k]; if (r <= 0) continue; { float ox = s.x[i].x - (a.x + ab.x * .5f), oy = s.x[i].y - (a.y + ab.y * .5f), oz = s.x[i].z - (a.z + ab.z * .5f), far = Lh + s.capR[kk] + s.len[i]; if (ox * ox + oy * oy + oz * oz > far * far) continue; }
                    for (int half = 0; half < 2; half++)   // 節點、節中段各檢查一次
                    {
                        var x = half == 0 ? s.x[i] : (s.x[i] + s.x[i - 1]) * .5f; var pt = a + ab * Mathf.Clamp01(Vector3.Dot(x - a, ab) / L); var d = x - pt; float l = d.magnitude; if (l >= r) continue;
                        var outw = Vector3.ProjectOnPlane(Vector3.Lerp(s.wantPrev[i], s.want[i], u) - hips.position, Vector3.up).normalized;   // 往原本那一側推，不會被推到身體另一邊
                        var dir = (d + outw * (r * .6f)).normalized; float push = r - l; if (half == 0) s.x[i] += dir * push; else { s.x[i] += dir * push; if (j > 1) s.x[i - 1] += dir * (push * .5f); }
                        s.p[i] = Vector3.Lerp(s.p[i], s.x[i] - (s.x[i] - s.p[i]) * .85f, .3f);
                    }
                }
            }
            if (g.armA != null) for (int k = 0; k < g.armA.Length; k++)   // 自己的手臂：袋子掛在手臂下面，不跟手臂重疊
            {
                Vector3 a = g.armA[k].position, ab = g.armB[k].position - a; if (k == g.armA.Length - 1) ab *= 1.6f; float L = Mathf.Max(ab.sqrMagnitude, 1e-6f);
                for (int i = 0; i < s.x.Length; i++)
                {
                    int j = i % m; if (j == 0) continue; float r = Mathf.Min(g.armR * (i / m == 0 ? .35f : 1), Vector3.Distance(s.want[i], s.want[i - j]) * .75f);   // 第 0 條夾在身體和手臂之間：兩邊都推會一直抖
                     var pt = a + ab * Mathf.Clamp01(Vector3.Dot(s.x[i] - a, ab) / L); var d = s.x[i] - pt; float l = d.magnitude; if (l >= r) continue;
                    var side = g.parent[i / m].TransformVector(g.restPos[i] - g.restPos[i - j]); side = Vector3.ProjectOnPlane(side, ab).normalized; var sd = side.normalized; if (sd.y > -.1f) sd = Vector3.ProjectOnPlane(sd, Vector3.up).normalized; var dir = (d + sd * (r * .8f)).normalized; float ps = r - l; s.x[i] += dir * ps; s.p[i] += dir * ps; var ve = s.x[i] - s.p[i]; float inn = Vector3.Dot(ve, dir); s.p[i] += dir * inn; s.p[i] += (s.x[i] - s.p[i]) * .12f;
                }
            }
            for (int i = 0; i < s.x.Length; i++) if (i % m != 0 && s.x[i].y < fy) s.x[i].y = fy;
        }

        // 長髮、袖子留在裙圈外面：用那一圈在同樣高度、同樣方向的半徑
        Vector3[] kc = new Vector3[16];
        void KeepOut(Group g, S s, Group o, S os, int m)
        {
            int om = o.count + 1; for (int lv = 0; lv < om; lv++) { var q = Vector3.zero; for (int c = 0; c < o.chains; c++) q += os.want[c * om + lv]; kc[lv] = q / o.chains; }
            for (int i = 0; i < s.x.Length; i++)
            {
                if (i % m == 0) continue; var x = s.x[i]; int lv = -1; for (int k = 0; k < om - 1; k++) if (x.y <= kc[k].y + (k == 0 ? .07f : 0) && x.y >= kc[k + 1].y) { lv = k; break; } if (lv < 0) continue;
                float f = Mathf.InverseLerp(kc[lv].y, kc[lv + 1].y, x.y); var ctr = Vector3.Lerp(kc[lv], kc[lv + 1], f); float dx = x.x - ctr.x, dz = x.z - ctr.z, l = Mathf.Sqrt(dx * dx + dz * dz); if (l < 1e-4f) continue; dx /= l; dz /= l;
                float w = 0, rr = 0; for (int c = 0; c < o.chains; c++) { var q0 = os.x[c * om + lv]; var q1 = os.x[c * om + lv + 1]; float qx = q0.x + (q1.x - q0.x) * f - ctr.x, qz = q0.z + (q1.z - q0.z) * f - ctr.z, ql = Mathf.Sqrt(qx * qx + qz * qz); if (ql < 1e-4f) continue; float al = (qx * dx + qz * dz) / ql - .82f; if (al <= 0) continue; w += al; rr += al * ql; }
                if (w <= 0) continue; float need = rr / w + g.ringGap * (g.gapTip ? .35f + .65f * (i % m) / (m - 1f) : 1) - l; if (need > 0 && need < .20f) { var push = new Vector3(dx * need, 0, dz * need); s.x[i] += push; s.p[i] += push * .85f; }
            }
        }

        // 外袍永遠在內裙外面
        void Outside(Group g, S s, S o, int m)
        {
            for (int c = 0; c < g.chains; c++) for (int j = 1; j < m; j++)
            {
                int i = c * m + j, l = ((c + g.chains - 1) % g.chains) * m + j, r = ((c + 1) % g.chains) * m + j;
                var nrm = Vector3.Cross(o.x[i] - o.x[i - 1], o.x[r] - o.x[l]).normalized; var outw = o.x[i] - (o.x[l] + o.x[r]) * .5f + Vector3.ProjectOnPlane(o.x[i] - capMid, Vector3.up) * .5f; if (Vector3.Dot(nrm, outw) < 0) nrm = -nrm;
                float d = Vector3.Dot(s.x[i] - o.x[i], nrm), w = g.gap * (.35f + .65f * j / g.count); if (d < w) s.x[i] += nrm * (w - d);
            }
        }
        Vector3 capMid => hips.position;

        void Write(Group g, S s)
        {
            int m = g.count + 1; var X = s.x;
            if (g.smooth > 0)   // 輸出前濾掉每秒十幾次的細抖（出刀時幾乎不濾，才跟得上）
            {
                if (s.vis == null) { s.vis = new Vector3[X.Length]; for (int i = 0; i < X.Length; i++) s.vis[i] = X[i] - X[i - i % m]; }
                float k = 1 - Mathf.Exp(-Mathf.Lerp(g.smoothRun > 0 ? Mathf.Lerp(g.smooth, g.smoothRun, Mathf.Clamp01((velS.magnitude - 1.3f) / 1.2f)) : g.smooth, 80f, energy) * frame); for (int i = 0; i < X.Length; i++) s.vis[i] = Vector3.Lerp(s.vis[i], X[i] - X[i - i % m], k);
                X = new Vector3[s.x.Length]; for (int i = 0; i < X.Length; i++) X[i] = s.x[i - i % m] + s.vis[i];
            }
            for (int c = 0; c < g.chains; c++) for (int j = 0; j < g.count; j++)
            {
                int i = c * m + j; var rest = g.down || g.hang > 0 || g.dA != null && g.dA.Length > 0 ? g.parent[c].TransformVector(g.restPos[i + 1] - g.restPos[i]).normalized : (s.want[i + 1] - s.want[i]).normalized; var act = (X[i + 1] - X[i]).normalized;
                g.bones[c * g.count + j].SetPositionAndRotation(X[i], Quaternion.FromToRotation(rest, act) * (g.useAnim ? s.ar[i] : s.pr[c] * g.restRot[c * g.count + j]));
            }
        }

        // 量測用：各組末端離原形的平均角度
        public float TipAngle(int q) { var g = groups[q]; var s = st[q]; int m = g.count + 1; float a = 0; for (int c = 0; c < g.chains; c++) { int i = c * m + m - 1; a += Vector3.Angle(s.x[i] - s.x[c * m], s.want[i] - s.want[c * m]); } return a / g.chains; }
        public Vector3 WantTip(int q, int c) => st[q].want[(c + 1) * (groups[q].count + 1) - 1]; public Vector3 Root(int q, int c) => st[q].x[c * (groups[q].count + 1)]; public float Roll(int q, int c) => st[q].roll[c];
        public string Chain(int q, int c, Vector3 o) { int m = groups[q].count + 1; var a = ""; for (int j = 0; j < m; j++) { var x = (st[q].x[c * m + j] - o) * 100; var w = (st[q].want[c * m + j] - o) * 100; a += $" ({x.x:F0},{x.y:F0},{x.z:F0})/w({w.x:F0},{w.y:F0},{w.z:F0})"; } return a; }
        public Vector3 Tip(int q, int c) { int m = groups[q].count + 1, i = c * m + m - 1; var s = st[q]; return s.vis != null ? s.x[c * m] + s.vis[i] : s.x[i]; }
    }
}
