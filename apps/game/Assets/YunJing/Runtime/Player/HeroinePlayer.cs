using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

namespace YunJing
{
    // 12/25 主角控制器（重寫）。操作照原神：WASD 跑、Ctrl 切換走路、Shift 閃避（按住衝刺）、空白鍵跳、左鍵六連擊、E 技能、Q 大招、X 拔劍收劍、1～5 表情動作、C 打坐
    [DefaultExecutionOrder(-20)]
    [RequireComponent(typeof(CharacterController))]
    public sealed class HeroinePlayer : MonoBehaviour
    {
        [System.Serializable] public sealed class ClipInfo { public string name; public float length, speed, hitFrom = 9, hitTo = -1, hitAt = 9, hitFrom2 = 9, hitTo2 = -1, hitAt2 = 9, hitAt3 = 9, cancel = 1; public AnimationCurve root; }
        public struct Cmd { public Vector3 move; public bool heavy, guard, jumpHeld, walk, slow, sprint, attackDown, attackHeld, jump, dodge, skill, burst, toggleSword, sit; public int emote; }
        public ClipInfo[] clips; public HeroineAudio sfx; public HeroineSlashTrail trail; public HeroineGhosts ghosts; public HeroineSpringChain[] springs; public GameObject handSword, sheathSword; public Transform body;
        public float gravity = 16f, jumpSpeed = 6.2f, keepAway = 1.15f, turnSpeed = 620f;
        public System.Func<Vector3, float> ground;   // 批次拍片用：沒有物理時的地面高度
        Animator anim; CharacterController cc; Transform cam; readonly Dictionary<int, ClipInfo> map = new Dictionary<int, ClipInfo>();
        float speed, vy, held, baseFov, shake, zoom, stop, calmT, idleT, airT, yawRate, lean, pitchLean, jumpT = -1, lastRoot; int lastHash, fxHash; float fxT; int gaitMode; bool clicked, armed, grounded = true; int seen; ClipInfo cur;
        static readonly int SpeedId = Animator.StringToHash("Speed"), SlashId = Animator.StringToHash("Slash"), ArmedId = Animator.StringToHash("Armed"), AirId = Animator.StringToHash("Air"), VId = Animator.StringToHash("VSpeed");
        public bool Armed => armed; public bool Grounded => grounded; public float Wading { get; private set; } public ClipInfo Now => cur; public float MoveSpeed => speed;
        public string Mood = "";   // 給臉部：smile、yawn、focus…

        public void ShowSword(bool hand) { if (handSword) handSword.SetActive(hand); if (sheathSword) sheathSword.SetActive(!hand); }
        public static bool InHand(string clip, float t) => clip == "Draw" ? t > .30f : clip == "Sheathe" ? t < 1.12f : clip == "AirPlunge" || !System.Text.RegularExpressions.Regex.IsMatch(clip, "^(Idle|Walk|Run|Sprint|Jump|Air|Land|Dodge|Emote|Sit)");

        void Awake() { Setup(); }
        public void Setup() { anim = GetComponentInChildren<Animator>(); cc = GetComponent<CharacterController>(); map.Clear(); foreach (var c in clips) map[Animator.StringToHash(c.name)] = c; ShowSword(false); armed = false; }
        void Start()
        {
            var c = Camera.main; if (c == null) return; cam = c.transform; baseFov = c.fieldOfView; var orbit = c.GetComponent<HeroineCamera>(); if (!orbit) orbit = c.gameObject.AddComponent<HeroineCamera>(); orbit.SetTarget(transform);
        }

        void Update()
        {
            var k = Keyboard.current; var m = Mouse.current; var c = new Cmd(); Vector2 i = Vector2.zero;
            if (k != null)
            {
                if (k.wKey.isPressed) i.y += 1; if (k.sKey.isPressed) i.y -= 1; if (k.dKey.isPressed) i.x += 1; if (k.aKey.isPressed) i.x -= 1;
                if (k.leftCtrlKey.wasPressedThisFrame) gaitMode = (gaitMode + 1) % 3; c.walk = gaitMode > 0; c.slow = gaitMode == 2; c.sprint = k.leftShiftKey.isPressed; c.dodge = gaitMode == 0 && k.leftShiftKey.wasPressedThisFrame; c.jump = k.spaceKey.wasPressedThisFrame; c.jumpHeld = k.spaceKey.isPressed; c.heavy = k.rKey.wasPressedThisFrame; c.guard = k.fKey.isPressed;
                c.skill = k.eKey.wasPressedThisFrame; c.burst = k.qKey.wasPressedThisFrame; c.toggleSword = k.xKey.wasPressedThisFrame; c.sit = k.cKey.wasPressedThisFrame;
                if (k.mKey.wasPressedThisFrame && sfx) sfx.mute = !sfx.mute;
                c.emote = k.digit6Key.wasPressedThisFrame ? 6 : k.digit1Key.wasPressedThisFrame ? 1 : k.digit2Key.wasPressedThisFrame ? 2 : k.digit3Key.wasPressedThisFrame ? 3 : k.digit4Key.wasPressedThisFrame ? 4 : k.digit5Key.wasPressedThisFrame ? 5 : 0;
            }
            if (m != null) { c.attackDown = m.leftButton.wasPressedThisFrame; c.attackHeld = m.leftButton.isPressed; }
            Vector3 f = cam ? Vector3.ProjectOnPlane(cam.forward, Vector3.up).normalized : Vector3.forward; c.move = Vector3.ClampMagnitude(f * i.y + Vector3.Cross(Vector3.up, f) * i.x, 1);
            Tick(c, Time.deltaTime);
        }

        ClipInfo State(out float time, out bool trans)
        {
            var st = anim.GetCurrentAnimatorStateInfo(0); trans = anim.IsInTransition(0); if (trans) { var n = anim.GetNextAnimatorStateInfo(0); if (n.shortNameHash != 0) st = n; }
            map.TryGetValue(st.shortNameHash, out var c); time = c != null ? st.normalizedTime * c.length : 0; return c;
        }
        static bool Is(ClipInfo c, string pre) => c != null && c.name.StartsWith(pre);
        int jumps; bool gliding; static readonly int GlideS = Animator.StringToHash("AirGlide"), AirJumpS = Animator.StringToHash("AirJump"), PlungeS = Animator.StringToHash("AirPlunge");
        public bool Slashing => Is(cur, "Heavy") || Is(cur, "Parry") || Is(cur, "PlungeLand") || Is(cur, "Slash") || Is(cur, "Skill") || Is(cur, "Burst");

        public void Tick(Cmd c, float dt)
        {
            if (!anim) Setup(); cur = State(out float ct, out bool tr); curT = ct; if (sfx) { sfx.Cue(0, cur != null ? cur.name : null, ct); if (trail && trail.OnStep == null) trail.OnStep = v => { if (grounded) sfx.Step(v); }; } bool inUlt = Is(cur, "Burst"); if (ultCol && !inUlt && pend != "Burst" && Vector3.Distance(ultCol.transform.position, transform.position) > .9f) { if (cc) Physics.IgnoreCollision(cc, ultCol, false); ultCol = null; } bool act = cur != null; bool emoting = Is(cur, "Emote") || Is(cur, "Sit") || Is(cur, "Flourish"), attacking = Slashing, dodging = Is(cur, "Dodge");
            bool canCancel = act && ct >= cur.cancel - .001f; bool free = !act || emoting || Is(cur, "Halt") || Is(cur, "Land") || canCancel;
            if (pendT > 0 && (pendT -= dt) <= 0 && pend != null) { anim.ResetTrigger(pend); pend = null; }
            // 攻擊
            int hash = anim.IsInTransition(0) ? anim.GetNextAnimatorStateInfo(0).shortNameHash : anim.GetCurrentAnimatorStateInfo(0).shortNameHash; if (hash != seen) { seen = hash; if (Is(cur, "Slash")) clicked = false; }
            bool guard = c.guard && grounded && !act; if (guard) Arm(); anim.SetBool("Guard", guard); if (c.attackDown && guard) { Fire("Parry"); c.attackDown = false; }
            if (c.attackDown && !grounded && airT > .12f && hash != PlungeS) { Arm(); Fire("Plunge"); vy = -15f; c.attackDown = false; } if (c.attackDown && grounded && !act && speed > 3f) { Arm(); Fire("DashSlash"); c.attackDown = false; }
            held = c.attackHeld ? held + dt : 0; if (c.attackDown) { clicked = true; FaceTarget(c.move, 5f); }
            bool wantSlash = grounded && (clicked || held > .22f && Is(cur, "Slash") && !tr); if (wantSlash && (free || Is(cur, "Slash"))) { anim.SetTrigger(SlashId); if (!armed) { armed = true; ShowSword(true); Flash(); } } else anim.ResetTrigger(SlashId); if (!wantSlash && !Is(cur, "Slash")) clicked = false;
            if (attacking) calmT = 0; else calmT += dt;
            if (grounded && free) 
            {
                if (c.burst) { Arm(); FaceTarget(c.move, 7f); Prep(true); Fire("Burst"); } else if (c.skill) { Arm(); FaceTarget(c.move, 5.5f); Prep(false); Fire("Skill"); }
                else if (c.heavy) { Arm(); FaceTarget(c.move, 5f); Fire("Heavy"); } else if (c.dodge) { if (c.move.sqrMagnitude > .01f) { transform.rotation = Quaternion.LookRotation(c.move); Fire("Dodge"); } else Fire("DodgeBack"); if (ghosts) ghosts.Burst(4, .05f); }
                else if (c.jump && !Is(cur, "Jump")) { Fire("Jump"); jumpT = .09f; }
                else if (!act || emoting || Is(cur, "Halt"))
                {
                    if (c.toggleSword) ToggleSword(); else if (c.sit) Fire("Sit"); else if (c.emote == 5) { if (armed && !UpperBusy()) Fire("Flourish"); } else if (c.emote > 0) { if (armed) { armed = false; ShowSword(false); } Fire("Emote" + c.emote); }
                }
            }
            if (armed && !act && speed < .2f && !UpperBusy()) { if (calmT > 9f && flourished) { flourished = false; ToggleSword(); } else if (calmT > 4f && !flourished) { flourished = true; Fire("Flourish"); } } if (attacking) flourished = false;   // 一段時間沒打 → 自己收劍
            idleT = !act && speed < .05f && !armed && c.move.sqrMagnitude < .01f ? idleT + dt : 0; if (idleT > 11f) { idleT = 0; { int r = Random.Range(2, 7); if (r == 5) Fire("Sit"); else Fire("Emote" + r); } }
            UpperSword();
            // 二段跳、輕功：空中再按一次空白鍵；往下掉時按住就滑翔
            if (grounded) { jumps = 0; gliding = false; } else { if (c.jump && jumps == 0 && airT > .08f && hash != PlungeS) { jumps = 1; vy = 6.6f; Fire("AirJump"); } gliding = c.jumpHeld && vy < 0 && airT > .25f && hash != PlungeS; } anim.SetBool("Glide", gliding);
            if (armed && !UpperBusy()) ShowSword(!(hash == GlideS || hash == AirJumpS));
            // 移動
            bool locked = act && !emoting && !Is(cur, "Land") && !Is(cur, "Halt") && !Is(cur, "Jump") && !canCancel; float mv = c.move.magnitude; string gait = c.walk ? armed ? "ReadyWalk" : c.slow || mv < .6f ? "WalkSlow" : c.sprint ? "WalkFast" : "Walk" : c.sprint ? "Sprint" : armed ? "ReadyRun" : "Run"; float want = locked || mv < .05f ? 0 : Info(gait);
            Wading = grounded ? HeroineWater.At(transform.position) : 0; want *= HeroineWater.Slow(Wading); if (guard) want = 0; if (gliding) want = 6.2f; if (grounded && !act && mv < .05f && speed > 3f && !anim.IsInTransition(0)) { Fire("Halt"); speed = 0; if (trail) trail.Dust(transform.position + transform.forward * .4f, 10, transform.forward * 1.2f, .5f, .22f, .75f); } speed = Mathf.MoveTowards(speed, want, dt * (want > speed ? 11f : 15f)); if (locked) speed = Mathf.MoveTowards(speed, 0, dt * 30f);
            float y0 = transform.eulerAngles.y; if (c.move.sqrMagnitude > .01f && !locked) transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(c.move), turnSpeed * dt * (speed > 4 ? .75f : 1));
            yawRate = Mathf.Lerp(yawRate, Mathf.DeltaAngle(y0, transform.eulerAngles.y) / Mathf.Max(dt, 1e-4f), 1 - Mathf.Exp(-9f * dt));
            if (jumpT > 0) { jumpT -= dt; if (jumpT <= 0) { vy = jumpSpeed; grounded = false; } }
            vy = grounded && vy <= 0 ? -2f : vy - gravity * dt * (vy < 0 ? 1.15f : 1); if (gliding) vy = Mathf.Max(vy, -1.3f); Vector3 d = transform.forward * (speed * dt + RootStep(ct)) + Vector3.up * (vy * dt);
            if (ground != null) { var p = transform.position + d; float gy = ground(p); grounded = p.y <= gy + .001f && vy <= 0; if (p.y < gy) p.y = gy; if (grounded) p.y = gy; transform.position = p; }
            else { if (grounded) d = HeroineWater.Limit(transform.position, d); cc.Move(d); grounded = cc.isGrounded; }
            airT = grounded ? 0 : airT + dt; anim.SetBool(AirId, airT > .10f || vy > .5f && !grounded); anim.SetFloat(VId, Mathf.Clamp(vy / 3f, -1, 1), .08f, dt); anim.SetFloat(SpeedId, speed, .06f, dt); anim.SetBool(ArmedId, armed);
            // 轉彎時身體往內傾、起步往前、煞車往後
            float acc = (want - speed); lean = Mathf.Lerp(lean, Mathf.Clamp(-yawRate * speed * .0052f, -13, 13), 1 - Mathf.Exp(-7f * dt)); pitchLean = Mathf.Lerp(pitchLean, Mathf.Clamp(acc * 1.8f, -8, 6), 1 - Mathf.Exp(-8f * dt)); if (body) body.localRotation = Quaternion.Euler(pitchLean, 0, lean);
            Mood = Is(cur, "Emote2") || cur != null && cur.name == "EmoteYawn" ? "yawn" : cur != null && (cur.name == "EmoteHair" || cur.name == "EmoteSalute" || cur.name == "EmoteWisp") ? "smile" : cur != null && cur.name == "SitIdle" ? "rest" : inUlt && ct > 1.20f && ct < 1.74f ? "rest" : attacking ? "focus" : "";
            if (trail) { trail.emitting = SlashEmit(anim); trail.glow = handSword && handSword.activeSelf ? inUlt ? Mathf.Lerp(.30f, 1, Mathf.InverseLerp(1.36f, 1.70f, ct)) * (ct < 2.1f ? 1 : .4f) : .30f : 0; if (inUlt && ct > 1.38f && ct < 1.72f) trail.Wipe(Mathf.Lerp(.24f, .78f, Mathf.InverseLerp(1.42f, 1.70f, ct)), dt); if (grounded && !wasG && fallV < -4f) trail.Dust(transform.position, fallV < -9f ? 26 : 18, Vector3.zero, fallV < -9f ? 2.8f : 2.2f, .26f, .85f); if (cur != null && cur.name.StartsWith("Dodge") && fxHash != Animator.StringToHash(cur.name)) trail.Dust(transform.position, 14, -transform.forward * .8f, 1.1f, .26f, .80f); wasG = grounded; fallV = grounded ? 0 : vy; } HitFx(anim); StopTick(anim, dt);
        }
        float Info(string n) => map.TryGetValue(Animator.StringToHash(n), out var i) ? i.speed : 1;
        string pend; float pendT; void Fire(string t) { anim.SetTrigger(t); idleT = 0; pend = t; pendT = .15f; }   // 沒被用掉的觸發要清掉，不然會晚幾秒突然做出來
        public void ForceArm() => Arm();
        void Arm() { if (!armed) { armed = true; ShowSword(true); Flash(); } }
        void Flash() { if (trail && handSword) trail.Hit(2, handSword.transform.position, transform.forward); }
        bool UpperBusy() => anim.layerCount > 1 && (anim.IsInTransition(1) || anim.GetCurrentAnimatorStateInfo(1).shortNameHash != Animator.StringToHash("None"));
        void ToggleSword() { if (UpperBusy()) return; armed = !armed; anim.SetTrigger(armed ? "Draw" : "Sheathe"); calmT = 0; }
        void UpperSword()
        {
            if (anim.layerCount < 2) return; var st = anim.GetCurrentAnimatorStateInfo(1); map.TryGetValue(st.shortNameHash, out var c); float w = 0;
            if (sfx) sfx.Cue(1, c != null && !Slashing ? c.name : null, c != null ? st.normalizedTime * c.length : 0);
            if (c != null) { float t = st.normalizedTime * c.length; ShowSword(InHand(c.name, t)); w = Mathf.Clamp01(Mathf.Min(t / .12f, (c.length - t) / .22f)); if (Slashing) { w = 0; ShowSword(true); } }
            anim.SetLayerWeight(1, w);
        }
        float RootStep(float t)
        {
            if (cur == null || cur.root == null || cur.root.length < 2) { lastHash = 0; return 0; } int h = Animator.StringToHash(cur.name); float r = cur.root.Evaluate(Mathf.Min(t, cur.length)); if (h != lastHash) { lastHash = h; lastRoot = cur.root.Evaluate(0); }
            float d = r - lastRoot; lastRoot = r; if (Is(cur, "Burst")) return d * ultK; if (Is(cur, "Skill")) d *= ultK; var tg = HeroineTarget.Ahead(transform.position, transform.forward, 6f); if (tg && d > 0) d = Mathf.Clamp(Vector3.ProjectOnPlane(tg.transform.position - transform.position, Vector3.up).magnitude - keepAway, 0, d); return d;
        }
        void FaceTarget(Vector3 move, float r)
        {
            if (move.sqrMagnitude > .01f) { transform.rotation = Quaternion.LookRotation(move); return; } HeroineTarget b = null; float bd = r;
            foreach (var t in HeroineTarget.All) { if (!t) continue; float d = Vector3.Distance(t.transform.position, transform.position); if (d < bd) { bd = d; b = t; } }
            if (b) { var f = Vector3.ProjectOnPlane(b.transform.position - transform.position, Vector3.up); if (f.sqrMagnitude > .01f) transform.rotation = Quaternion.LookRotation(f); }
        }

        // ---- 打擊感 ----
        public void StopTick(Animator a, float dt) { stop -= dt; a.speed = stop > 0 ? .06f : 1f; }
        void LateUpdate() { if (!cam) return; var c = cam.GetComponent<Camera>(); if (c) c.fieldOfView = baseFov + FovKick(Time.deltaTime) + Mathf.Clamp01((speed - 4) / 1.5f) * 4f; }
        public float FovKick(float dt) { zoom *= Mathf.Exp(-6f * dt); return Mathf.Abs(zoom) < .01f ? 0 : zoom; }
        public Vector3 Shake(float dt) { shake *= Mathf.Exp(-13f * dt); if (shake < .001f) return Vector3.zero; shakeClock += dt * 60f; float t = shakeClock; return new Vector3(Mathf.Sin(t * 1.7f), Mathf.Sin(t * 2.3f + 1f), Mathf.Sin(t * 1.9f + 2f)) * shake; }
        public HeroineSheathIK ik; bool flourished; float shakeClock, fallV; bool wasG = true;
        static int Kind(ClipInfo c) => c == null ? -1 : c.name == "SlashDash" ? 0 : c.name == "Heavy" || c.name == "PlungeLand" ? 5 : c.name == "Parry" ? 1 : c.name.StartsWith("Slash") ? c.name[5] - '1' : c.name == "Skill" ? 20 : c.name == "Burst" ? 21 : -1;
        public void HitFx(Animator a)
        {
            var c = State(out float t, out _); int i = Kind(c), h = c == null ? 0 : Animator.StringToHash(c.name);
            if (h != fxHash && c != null && c.name == "EmoteWisp" && trail && ik) trail.Wisp(ik.rHand, transform, 1.65f, 3.25f);
            if (i >= 20 && h == fxHash) UltFx(c, t);
            else if (i >= 0 && h == fxHash)
            {
                if (fxT < c.hitFrom && t >= c.hitFrom) { if (trail) trail.Begin(i, transform); if (ghosts && i >= 2) ghosts.Burst(i == 4 ? 3 : 5, i == 5 ? .07f : .05f); }
                if (fxT < c.hitAt2 && t >= c.hitAt2 && i == 2 && trail && c.name == "Slash3") trail.Begin(12, transform);
                if ((fxT < c.hitAt && t >= c.hitAt) || (fxT < c.hitAt2 && t >= c.hitAt2))
                {
                    bool big = i == 3 || i == 5; zoom = i == 5 ? -6.5f : i == 3 ? -4f : 0; shake = i == 5 ? .085f : i == 3 ? .055f : .022f;
                    var tg = HeroineTarget.Ahead(transform.position, transform.forward, i == 3 ? 3f : 2.3f); if (tg) { stop = big ? .085f : .045f; shake *= 1.4f; tg.Strike(transform.forward + transform.right * (i % 2 == 0 ? .5f : -.5f), big ? 190f : 105f); if (sfx) sfx.Play(big ? "hit_big" : "hit", .9f); if (trail) trail.Hit(big ? 3 : 2, tg.Chest - transform.forward * tg.radius, transform.forward); }
                    if (trail && i == 5) trail.Hit(1, transform.position + transform.forward * .75f, Vector3.up);
                }
            }
            fxHash = h; fxT = t;
        }
        // ---- 技能、大招 ----
        HeroineTarget ultT; Vector3 ultPos; float ultK = 1, curT; Collider ultCol; bool cineOk;
        // 出招前先看敵人多遠：技能俯衝到敵人面前，大招掠過敵人、停在他身後
        void Prep(bool ult)
        {
            ultT = HeroineTarget.Ahead(transform.position, transform.forward, ult ? 7f : 5.5f); float d = ultT ? Vector3.ProjectOnPlane(ultT.transform.position - transform.position, Vector3.up).magnitude : ult ? 2f : 1.9f;
            ultK = ult ? Mathf.Clamp((d + 1.75f) / 3.65f, .6f, 2.2f) : Mathf.Clamp((d - 1.1f) / .8f, .3f, 4.5f); ultPos = ultT ? ultT.transform.position : transform.position + transform.forward * d;
            if (ultCol && cc) Physics.IgnoreCollision(cc, ultCol, false); ultCol = ult && ultT ? ultT.GetComponent<Collider>() : null; if (ultCol && cc) Physics.IgnoreCollision(cc, ultCol, true);
        }
        void UltFx(ClipInfo c, float t)
        {
            bool At(float k) => fxT < k && t >= k; Vector3 p = transform.position, f = transform.forward;
            void Blow(HeroineTarget g, float reach, float pow, float hold, int kind) { if (!g) return; var d = Vector3.ProjectOnPlane(g.transform.position - p, Vector3.up); if (d.magnitude > reach) return; stop = hold; g.Strike(d.normalized, pow); if (sfx) sfx.Play(kind == 3 ? "hit_big" : "hit", .9f); if (trail) trail.Hit(kind, g.Chest - d.normalized * g.radius, d.normalized); }
            if (c.name == "Skill")
            {
                if (At(c.hitFrom)) { if (trail) trail.Begin(20, transform); if (ghosts) ghosts.Burst(2, .06f); }
                if (At(c.hitAt)) { zoom = -4f; shake = .05f; Blow(ultT, 2.6f, 110f, .05f, 2); }
                if (At(.885f) && ghosts) ghosts.Burst(2, .05f, .75f);
                if (At(c.hitFrom2) && trail) trail.Begin(21, transform);
                if (At(c.hitAt2)) { zoom = -7f; shake = .10f; if (trail) { trail.skillRing = true; trail.Hit(1, p + f * .7f, Vector3.up); } Blow(ultT, 2.6f, 230f, .09f, 3); }
                return;
            }
            if (At(c.hitFrom) && trail) trail.Begin(22, transform);
            if (At(c.hitAt)) { zoom = -3f; shake = .035f; Blow(ultT, 2.8f, 90f, .04f, 2); }
            if (At(.535f)) { if (trail) trail.Dash(p + Vector3.up * .98f, f, 3.65f * ultK); if (ghosts) ghosts.Burst(4, .034f, .7f); }
            if (At(.615f)) { if (trail) trail.IceField(ultPos, 2.2f); zoom = -5f; shake = .06f; Blow(ultT, 9f, 120f, 0, 2); }
            if (At(.47f)) { cineOk = false; cine0 = Pick0(p, f); if (trail) { trail.domeAt = p + f * (3.65f * ultK * .62f); trail.domeAt.y = p.y; } }
            if (At(.86f)) { foreach (var sd in new[] { 1f, -1f }) { aSide = sd; cineOk = Clear(CineA(.5f), .22f) && CamBlockGrid.See(CineA(0), p + Vector3.up * .9f) && CamBlockGrid.See(CineA(1), p + Vector3.up * 1.5f) && CamBlockGrid.See(CineA(1), p + Vector3.up * .9f); if (cineOk) break; } cineOk = cineOk && PickB(); if (cineOk) PickExit(); Debug.Log($"ULT_CAM side={cine0} near={cineOk}({aSide}) far=({bLat:F1},{bDist:F1}) exit={Mathf.DeltaAngle(transform.eulerAngles.y, ExitYaw):F0}"); }
            if (trail) trail.domeWant = (cine0 && t > .50f && t < .90f) || (cineOk && t > .86f && t < 2.30f) ? 1 : 0;
            if (At(c.hitAt3)) { if (trail) trail.Shatter(); zoom = -8f; shake = .16f; stop = .10f; if (ultT) ultT.Strike(-Vector3.ProjectOnPlane(p - ultT.transform.position, Vector3.up).normalized, 320f); }
        }
        // 大招鏡頭：正面近景（抹劍）→ 甩劍那一刻切遠景（身後冰華炸開）→ 慢慢交還給一般鏡頭。旁邊有牆就不切
        Vector3 CineA(float u) => transform.position + transform.forward * Mathf.Lerp(2.45f, 1.80f, u) - transform.right * (aSide * Mathf.Lerp(1.15f, .74f, u)) + Vector3.up * Mathf.Lerp(.80f, 1.22f, u);
        Vector3 CineB(float u) => transform.position + transform.forward * (bDist - .5f + .5f * u) + transform.right * bLat + Vector3.up * Mathf.Lerp(.62f, .85f, u);
        // 掠身那一下：站在側面看她從敵人身邊穿過去（左右挑一邊沒被擋的）
        bool cine0; float aSide = 1; Vector3 c0P, c0L;
        bool Pick0(Vector3 p, Vector3 f)
        {
            float L = 3.65f * ultK; Vector3 mid = p + f * L * .58f, r = Vector3.Cross(Vector3.up, f), e = p + f * L; var look = new[] { p + f * .4f + Vector3.up, mid + Vector3.up * .5f, mid + Vector3.up * 1.4f, e + Vector3.up * .5f, e + Vector3.up * 1.2f }; int best = 0;
            foreach (var ds in new[] { 4.6f, 3.9f, 3.3f }) foreach (var sd in new[] { 1f, -1f }) foreach (var sh in new[] { .5f, -1.0f, 1.6f })
            {
                var c = mid + r * sd * ds + f * sh + Vector3.up * 1.0f; int n = 0; foreach (var q in look) if (CamBlockGrid.See(c, q)) n++; if (n <= best || n < 4) continue; bool ok = true;
                foreach (var q in new[] { look[0], mid + Vector3.up * .85f, e + Vector3.up * .8f }) { Vector3 d = q - c; foreach (var x in Physics.SphereCastAll(c, .15f, d.normalized, d.magnitude * .92f, ~0, QueryTriggerInteraction.Ignore)) if (!x.collider.transform.IsChildOf(transform) && !x.collider.GetComponent<HeroineTarget>()) { ok = false; break; } if (!ok) break; }
                if (ok) { best = n; c0P = c; c0L = mid + Vector3.up * .85f; }
            }
            return best > 0;
        }
        // 遠景挑一個沒有柱子、攤子擋住的位置：先遠後近，左右都試
        float bLat = -.85f, bDist = 4.2f;
        bool PickB()
        {
            float top = -99; bLat = -.95f; bDist = 4.2f; float bl = 0, bd = 0;
            foreach (var ds in new[] { 4.3f, 3.6f, 3.0f, 2.4f }) foreach (var lt in new[] { -.95f, .95f, -.2f, -1.9f, 1.9f, -2.9f, 2.9f })
            {
                bLat = lt; bDist = ds; var c0 = CineB(1f); int n = 0; var sd = Vector3.Cross(Vector3.up, (transform.position - c0).normalized); foreach (float sx in new[] { -.95f, -.4f, 0, .4f, .95f }) foreach (float sy in new[] { .5f, 1.1f, 1.65f }) if (CamBlockGrid.See(c0, transform.position + sd * sx + Vector3.up * sy)) n++;
                float score = n - Mathf.Abs(lt) * .35f - (4.3f - ds) * .9f; if (n < 11 || score <= top || !Clear(c0, .30f)) continue; top = score; bl = lt; bd = ds;
            }
            if (top < -50) return false; bLat = bl; bDist = bd; return true;
        }
        // 大招結束後，一般鏡頭停在哪個方向：從遠景那個方向開始找，左右轉到看得清楚她為止
        public float ExitYaw = 180;
        void PickExit()
        {
            var o = transform.position + Vector3.up * 1.15f; float y0 = Quaternion.LookRotation(Vector3.ProjectOnPlane(transform.position - CineB(1f), Vector3.up)).eulerAngles.y; ExitYaw = y0; float top = -1;
            foreach (var a in new[] { 0f, 20f, -20f, 40f, -40f, 65f, -65f, 90f, -90f, 120f, -120f, 150f, -150f, 180f })
            {
                var back = Quaternion.Euler(12, y0 + a, 0) * Vector3.back; float d = CamBlockGrid.I ? CamBlockGrid.I.Free(o, back, 4.4f, .5f) : 4.4f; foreach (var x in Physics.SphereCastAll(o, .16f, back, d, ~0, QueryTriggerInteraction.Ignore)) if (x.distance > 0 && !x.collider.transform.IsChildOf(transform) && !x.collider.GetComponent<HeroineTarget>()) d = Mathf.Min(d, x.distance); if (d > top + .3f) { top = d; ExitYaw = y0 + a; } if (d > 4.2f) break;
            }
        }
        bool Clear(Vector3 q, float rad) { Vector3 o = transform.position + Vector3.up * 1.2f, d = q - o; foreach (var x in Physics.SphereCastAll(o, rad, d.normalized, d.magnitude, ~0, QueryTriggerInteraction.Ignore)) if (x.distance > 0 && !x.collider.transform.IsChildOf(transform) && !x.collider.GetComponent<HeroineTarget>()) return false; return true; }
        public bool Cine(out Vector3 pos, out Vector3 look, out float fov, out float w)
        {
            pos = look = Vector3.zero; fov = 40; w = 0; if (!Is(cur, "Burst")) { cine0 = cineOk = false; return false; } if (cine0 && curT > .50f && curT < .93f) { pos = c0P; look = Vector3.Lerp(c0L, transform.position + Vector3.up * .85f, .30f); fov = 48; w = 1; return true; } if (!cineOk || curT < .93f || curT > 2.95f) return false;
            if (curT < 1.80f) { float u = Mathf.SmoothStep(0, 1, (curT - .93f) / .66f); pos = CineA(u); look = transform.position - transform.right * (aSide * Mathf.Lerp(.10f, .20f, u)) + Vector3.up * Mathf.Lerp(.78f, 1.30f, u); fov = 38; w = 1; }
            else { float u = 1 - Mathf.Exp(-(curT - 1.80f) * 3f); pos = CineB(u); look = transform.position + Vector3.up * 1.18f; fov = 46; w = Mathf.SmoothStep(1, 0, (curT - 2.45f) / .5f); }
            return true;
        }
        public static int ComboIndex(AnimatorStateInfo st) { for (int i = 1; i <= 6; i++) if (st.shortNameHash == Animator.StringToHash("Slash" + i)) return i - 1; return -1; }
        public bool SlashEmit(Animator a) { var c = State(out float t, out _); return c != null && Kind(c) >= 0 && ((t > c.hitFrom && t < c.hitTo) || (t > c.hitFrom2 && t < c.hitTo2)); }
    }
}
