using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;

namespace YunJing
{
    // 執行檔加 -herotest <資料夾> 才會動：用虛擬滑鼠、鍵盤真的操作主角，記錄每格時間、打到第幾段、位置
    public sealed class HeroPlayTest : MonoBehaviour
    {
        string dir;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var a = System.Environment.GetCommandLineArgs(); int i = System.Array.IndexOf(a, "-herotest"); if (i < 0 || i + 1 >= a.Length) return;
            var b = new GameObject("HeroPlayTest").AddComponent<HeroPlayTest>(); b.dir = a[i + 1];
        }
        void Log(string s) { File.AppendAllText(Path.Combine(dir, "hero.txt"), s + "\n"); }
        IEnumerator Shot(string n) { yield return new WaitForEndOfFrame(); var t = new Texture2D(Screen.width, Screen.height, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, Screen.width, Screen.height), 0, 0); t.Apply(); File.WriteAllBytes(Path.Combine(dir, n + ".jpg"), t.EncodeToJPG(88)); Destroy(t); yield return null; yield return null; }
        float peak; float Loud() { float q = peak; peak = 0; return q; } readonly float[] buf = new float[1024]; void Update() { AudioListener.GetOutputData(buf, 0); foreach (var x in buf) peak = Mathf.Max(peak, Mathf.Abs(x)); }
        IEnumerator Run(string n, float sec, HeroinePlayer h, bool shots)
        {
            var t = new List<double>(); var an = h.GetComponentInChildren<Animator>(); var seq = new List<int>(); int last = -9, k = 0; float el = 0, next = .35f; Vector3 p0 = h.transform.position;
            while (el < sec)
            {
                yield return null; el += Time.unscaledDeltaTime; t.Add(Time.unscaledDeltaTime * 1000.0);
                int c = HeroinePlayer.ComboIndex(an.GetCurrentAnimatorStateInfo(0)); if (c != last) { seq.Add(c + 1); last = c; }
                if (shots && el > next && k < 6) { yield return Shot(n + "_" + k++); next += .5f; el += .001f; yield return null; }
            }
            if (shots) t = t.OrderBy(x => x).Take(t.Count - 18).ToList();   // 拍照那幾格不算
            t.Sort(); double avg = t.Average(); Log($"{n}: avg {1000 / avg:F0} fps ({avg:F1} ms) p99 {t[(int)(t.Count * .99)]:F1} ms frames {t.Count} combo [{string.Join(",", seq)}] moved {Vector3.Distance(p0, h.transform.position):F2} m y {h.transform.position.y:F2} steps {(h.sfx ? h.sfx.Steps : -1)} on {(h.sfx ? h.sfx.Ground : "")} loud {Loud():F3}"); if (h.sfx) h.sfx.Steps = 0;
        }
        IEnumerator Start()
        {
            Directory.CreateDirectory(dir); File.WriteAllText(Path.Combine(dir, "hero.txt"), ""); QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1; Application.runInBackground = true;
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            foreach (var d in InputSystem.devices.Where(d => d is Mouse || d is Keyboard).ToList()) InputSystem.DisableDevice(d);
            var ms = InputSystem.AddDevice<Mouse>("TestMouse"); var kb = InputSystem.AddDevice<Keyboard>("TestKeys"); ms.MakeCurrent(); kb.MakeCurrent();
            var h = FindFirstObjectByType<HeroinePlayer>(); var tg = FindFirstObjectByType<HeroineTarget>();
            Log($"# {SystemInfo.graphicsDeviceName} {Screen.width}x{Screen.height} hero {(h != null)} target {(tg != null)} cam {(Camera.main ? Camera.main.name : "none")}");
            for (int i = 0; i < 90; i++) yield return null;
            Log("start pos " + h.transform.position + " target " + (tg ? tg.transform.position.ToString() : "-"));
            yield return Run("idle", 3, h, false); yield return Shot("idle");
            if (tg) { var cc = h.GetComponent<CharacterController>(); cc.enabled = false; var d = Vector3.right; h.transform.position = tg.transform.position - d * 2.6f + Vector3.up * .1f; h.transform.rotation = Quaternion.LookRotation(d); cc.enabled = true; for (int i = 0; i < 30; i++) yield return null; }
            InputSystem.QueueStateEvent(ms, new MouseState { buttons = 1 }); yield return Run("combo", 6, h, false); yield return Run("comboshot", 4, h, true);
            InputSystem.QueueStateEvent(ms, new MouseState()); yield return Run("release", 1.6f, h, false);
            InputSystem.QueueStateEvent(ms, new MouseState { buttons = 1 }); for (int i = 0; i < 4; i++) yield return null; InputSystem.QueueStateEvent(ms, new MouseState()); yield return Run("oneclick", 1.6f, h, false);
            foreach (var (n, key, sec) in new[] { ("skill", Key.E, 2.4f), ("heavy", Key.R, 2.4f), ("guard", Key.F, 1.2f), ("burst", Key.Q, 4.4f), ("sheathe", Key.X, 2.4f), ("draw", Key.X, 2.0f), ("jump", Key.Space, 1.6f), ("dodge", Key.LeftShift, 1.2f), ("sheathe2", Key.X, 2.6f), ("salute", Key.Digit1, 3.0f), ("sit", Key.C, 3.0f), ("situp", Key.C, 2.0f) })
            { InputSystem.QueueStateEvent(kb, new KeyboardState(key)); for (int i = 0; i < 4; i++) yield return null; InputSystem.QueueStateEvent(kb, new KeyboardState()); yield return Run(n, sec * .45f, h, false); yield return Shot(n); Log("   state " + (h.Now != null ? h.Now.name : "loco") + " armed " + h.Armed); yield return Run(n + "_b", sec * .55f, h, false); }
            // 大招換三個方向各放一次，每個鏡頭拍一張；順便量鏡頭有沒有震
            if (tg) for (int k = 0; k < 3; k++)
            {
                var cc = h.GetComponent<CharacterController>(); cc.enabled = false; var d = Quaternion.Euler(0, k * 100 + 50, 0) * Vector3.right; h.transform.position = tg.transform.position - d * 2.8f + Vector3.up * .1f; h.transform.rotation = Quaternion.LookRotation(d); cc.enabled = true; h.ForceArm(); for (int i = 0; i < 40; i++) yield return null;
                InputSystem.QueueStateEvent(kb, new KeyboardState(Key.Q)); for (int i = 0; i < 4; i++) yield return null; InputSystem.QueueStateEvent(kb, new KeyboardState()); float el = 0, jit = 0; int n = 0; var ts = new[] { .62f, 1.45f, 2.15f, 4.4f }; int s = 0; Vector3 a = Camera.main.transform.position, b = a;
                while (el < 4.6f) { yield return null; el += Time.unscaledDeltaTime; var p = Camera.main.transform.position; var j = p - 2 * a + b; if (j.magnitude < .4f && el > 2.0f && el < 2.5f) jit = Mathf.Max(jit, j.magnitude); b = a; a = p; if (s < 4 && el > ts[s]) { yield return Shot("ult" + k + "_" + s++); } n++; }
                Log($"ult{k}: camera shake max {jit * 100:F1} cm per frame");
            }
            var hl = h.gameObject.AddComponent<HeroHitLog>(); void Why(string w) { Log("  HIT " + hl.last); var q = h.transform.position; var cm = Vector3.ProjectOnPlane(Camera.main.transform.forward, Vector3.up).normalized; var cc = h.GetComponent<CharacterController>(); Log($"WHY {w} pos {q} state {(h.Now != null ? h.Now.name : "loco")} speed {h.MoveSpeed:F2} grounded {cc.isGrounded} flags {cc.collisionFlags} camfwd {cm} cc h{cc.height} r{cc.radius} c{cc.center} step{cc.stepOffset}"); foreach (var x in Physics.OverlapCapsule(q + Vector3.up * .3f, q + Vector3.up * 1.4f, .3f)) Log("  overlap " + x.transform.parent?.name + "/" + x.name); foreach (var x in Physics.CapsuleCastAll(q + Vector3.up * .45f, q + Vector3.up * 1.4f, .2f, -cm, 1.2f)) Log($"  ahead {x.collider.transform.parent?.name}/{x.collider.name} d {x.distance:F2} n {x.normal} at {x.point}"); }
            Why("before"); InputSystem.QueueStateEvent(kb, new KeyboardState(Key.S)); for (int i = 0; i < 30; i++) yield return null; Why("pressing S"); yield return Run("walk", 2.5f, h, false); yield return Shot("walk");
            InputSystem.QueueStateEvent(kb, new KeyboardState(Key.S, Key.LeftShift)); yield return Run("run", 1.2f, h, false); yield return Shot("run"); yield return Run("runwall", 1.5f, h, false); yield return Shot("runwall"); foreach (var r in h.GetComponentsInChildren<Renderer>()) r.enabled = false; yield return Run("runwall_nohero", 1.2f, h, false); if (System.Environment.GetCommandLineArgs().Contains("-prof"))
            {   // 這個角度每種材質各花多少：關掉一種、量一次
                var vis = FindObjectsByType<Renderer>(FindObjectsSortMode.None).Where(r => r.enabled && r.isVisible).ToArray(); Log("PROF visible " + vis.Length + " shaders " + string.Join(" | ", vis.GroupBy(r => r.sharedMaterial ? r.sharedMaterial.shader.name : "-").Select(g => g.Key + "=" + g.Count())));
                foreach (var g in vis.GroupBy(r => r.sharedMaterial ? r.sharedMaterial.shader.name + "/" + System.Text.RegularExpressions.Regex.Replace(r.sharedMaterial.name, "[0-9]+.*$", "") : "-").OrderByDescending(g => g.Count()).Take(26)) { foreach (var r in g) r.enabled = false; yield return Run("PROF -" + g.Key + " x" + g.Count(), .45f, h, false); foreach (var r in g) r.enabled = true; }
                foreach (var r in vis) r.enabled = false; yield return Run("PROF none", .5f, h, false); foreach (var r in vis) r.enabled = true;
                var l = FindObjectsByType<Light>(FindObjectsSortMode.None); foreach (var x in l) x.shadows = LightShadows.None; yield return Run("PROF noshadow", .6f, h, false); foreach (var x in l) x.shadows = LightShadows.Soft;
                var rp = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline as UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset; if (rp) { float o = rp.renderScale; rp.renderScale = .5f; yield return Run("PROF halfres", .6f, h, false); rp.renderScale = o; }
            } foreach (var r in h.GetComponentsInChildren<Renderer>()) r.enabled = true; h.GetComponentInChildren<HeroineCloth>().enabled = false; yield return Run("runwall_nocloth", 1.2f, h, false); h.GetComponentInChildren<HeroineCloth>().enabled = true; InputSystem.QueueStateEvent(kb, new KeyboardState(Key.D, Key.LeftShift)); yield return Run("runside", 2.5f, h, false); yield return Shot("runside");
            InputSystem.QueueStateEvent(kb, new KeyboardState()); yield return Run("stop", 1f, h, false);
            // 同一個鏡頭，把她藏起來 → 她花了多少
            yield return Run("with_her", 3, h, false); foreach (var r in h.GetComponentsInChildren<Renderer>()) r.enabled = false; yield return Run("without_her", 3, h, false);
            Log("DONE"); Application.Quit();
        }
    }
}
