// -a2route <檔案>：改走檔案裡的路線（每行：名稱 x z 是否錄影 鏡頭偏角；名稱 w_ 開頭＝水邊測試，走 5 秒走不過去也算正常）
// A2 走一圈測試：執行檔加 -a2walk <資料夾> [-a2film]。用虛擬鍵盤帶主角沿路走過每個地點，記錄卡住、掉落、幀數，每站拍照；-a2film 時固定 30 格存成連續圖片
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
namespace YunJing
{
    public sealed class A2Walk : MonoBehaviour
    {
        string dir, route; bool film; Keyboard kb; HeroinePlayer h; HeroineCamera hc; int shot; bool rec;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)] static void Boot() { var a = System.Environment.GetCommandLineArgs(); int i = System.Array.IndexOf(a, "-a2walk"); if (i < 0 || i + 1 >= a.Length) return; var b = new GameObject("A2Walk").AddComponent<A2Walk>(); b.dir = a[i + 1]; b.film = a.Contains("-a2film"); int k = System.Array.IndexOf(a, "-a2route"); if (k > 0) b.route = a[k + 1]; }
        void Log(string s) => File.AppendAllText(Path.Combine(dir, "walk.txt"), s + "\n");
        void Save(string n) { var t = new Texture2D(Screen.width, Screen.height, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, Screen.width, Screen.height), 0, 0); t.Apply(); File.WriteAllBytes(Path.Combine(dir, n + ".jpg"), t.EncodeToJPG(93)); Destroy(t); }
        IEnumerator Frames(int n) { for (int i = 0; i < n; i++) { if (rec) { yield return new WaitForEndOfFrame(); Save("f_" + (shot++).ToString("D5")); } yield return null; } }
        void Keys(params Key[] k) => InputSystem.QueueStateEvent(kb, new KeyboardState(k));
        // 名稱、x、z、是否錄影、鏡頭偏角
        static readonly (string n, float x, float z, int rec, float side)[] Way = {
            ("road1", -9, -405, 1, 18), ("road2", -6, -376, 1, 18), ("innfront", -27, -365.5f, 1, -30), ("pond1", -37, -371.4f, 0, 0), ("pond2", -50.5f, -373.6f, 1, -20), ("pond3", -40, -371.8f, 0, 0), ("field", -44, -352, 0, 0), ("tree", -56, -334, 1, 25), ("meadow", -40, -312, 0, 0), ("tea1", -24, -297, 1, 0), ("tea2", -21, -290.6f, 1, -45), ("creek1", -50, -292, 0, 0), ("creek2", -90, -291.5f, 0, 0), ("creek3", -124, -289.5f, 1, 10), ("wash", -136, -288.6f, 1, 0), ("bank1", -134.5f, -296, 0, 0), ("bank2", -130.5f, -303.5f, 1, 40), ("bank3", -122, -324, 1, 40), ("back1", -130.5f, -303.5f, 0, 0), ("back2", -134.5f, -294, 0, 0), ("back3", -110, -290, 0, 0), ("back4", -60, -292.5f, 0, 0), ("back5", -12, -290.5f, 0, 0), ("road3", 8, -299, 0, 0), ("farm1", 30, -300, 1, -30), ("farmb", 42.5f, -299.6f, 1, -30), ("farm2", 47.1f, -299.35f, 1, -30), ("farmc", 52, -299.4f, 1, -20), ("farm3", 70, -296.5f, 1, 0), ("farm4", 52, -299.4f, 0, 0), ("farm5", 47.1f, -299.35f, 0, 0), ("farm6", 42.5f, -299.6f, 0, 0), ("road4", 11, -300, 0, 0), ("road5", -4, -267, 1, 20), ("road6", -13, -232, 1, 20), ("road7", -8, -203, 1, 0), ("top", -7, -140, 1, 0) };
        // 接村子版：沿官道直走進村，繞廣場一圈，再走民居巷出來
        static readonly (string n, float x, float z, int rec, float side)[] Way12 = {
            ("road1", -9, -405, 0, 18), ("road2", -6, -372, 1, 18), ("road3", 7, -337, 0, 0), ("road4", 10.5f, -300, 0, 0), ("road5", -4, -267, 1, 20), ("road6", -13, -232, 1, 20), ("rise", -7.4f, -205, 1, 0), ("seam", -5.6f, -180, 1, 0), ("seam2", -4.6f, -160, 1, 0), ("shrine", -3.4f, -146, 1, 25), ("lions", .6f, -127, 1, 0), ("gate", 2, -111, 1, 0), ("lane1", 2.2f, -98, 1, 0), ("lane2", .3f, -84, 1, 15), ("lane3", -1.6f, -66, 1, -15), ("lane4", .8f, -46, 1, 0), ("plaza1", -1, -27, 1, 0), ("plaza2", -13, -20, 1, 30), ("plaza3", -20, -10, 1, 40), ("plaza4", -13, -20, 0, 0), ("plaza5", -1, -27, 0, 0), ("out1", .8f, -46, 0, 0), ("out2", 0, -82, 0, 0), ("out3", 1, -124, 0, 0), ("out4", -5, -165, 1, 0), ("out5", -7.4f, -205, 1, 0) };
        IEnumerator Start()
        {
            Directory.CreateDirectory(dir); File.WriteAllText(Path.Combine(dir, "walk.txt"), ""); QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1; Application.runInBackground = true; InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus; foreach (var d in InputSystem.devices.Where(d => d is Mouse || d is Keyboard).ToList()) InputSystem.DisableDevice(d); var ms = InputSystem.AddDevice<Mouse>("TestMouse"); kb = InputSystem.AddDevice<Keyboard>("TestKeys"); ms.MakeCurrent(); kb.MakeCurrent();
            h = FindFirstObjectByType<HeroinePlayer>(); hc = FindFirstObjectByType<HeroineCamera>(); if (film) Time.captureFramerate = 60; var tg = FindFirstObjectByType<HeroineTarget>(); if (tg) tg.gameObject.SetActive(false); for (int i = 0; i < 60; i++) yield return null; var cur = h.transform.position; float side = 0;
            var way = route == null ? FindFirstObjectByType<A12Blend>() ? Way12 : Way : File.ReadAllLines(route).Where(l => l.Trim().Length > 0).Select(l => l.Split(' ')).Select(l => (n: l[0], x: float.Parse(l[1]), z: float.Parse(l[2]), rec: int.Parse(l[3]), side: float.Parse(l[4]))).ToArray();
            if (route != null) { var c0 = h.GetComponent<CharacterController>(); c0.enabled = false; Physics.Raycast(new Vector3(way[0].x, way[0].side, way[0].z), Vector3.down, out var g0, 200); h.transform.position = g0.point + Vector3.up * .1f; c0.enabled = true; way = way.Skip(1).ToArray(); for (int i = 0; i < 40; i++) yield return null; }
            foreach (var w in way)
            {
                float t = 0, still = 0; var last = h.transform.position; var dts = new List<float>(); rec = film && w.rec == 1; int budget = rec ? 200 : int.MaxValue, k = 0; float slow = 0; string stuck = ""; bool wt = w.n.StartsWith("w_"); float deep = 0;
                while (true)
                {
                    var p = h.transform.position; var d = new Vector3(w.x - p.x, 0, w.z - p.z); if (d.magnitude < 1.1f) break; if (wt && t > (route.Contains("deep") ? 14 : 5)) { stuck += $" water-stop at {p.x:F1},{p.z:F1}"; break; } if (t > 60) { stuck += " TIMEOUT"; break; }
                    side = Mathf.Lerp(side, w.side, 1 - Mathf.Exp(-1.2f * Time.deltaTime)); float want = Quaternion.LookRotation(d).eulerAngles.y; hc.yaw = Mathf.LerpAngle(hc.yaw, want + side, 1 - Mathf.Exp(-2.5f * Time.deltaTime)); hc.pitch = Mathf.Lerp(hc.pitch, 9, .05f);
                    float rel = Mathf.DeltaAngle(hc.yaw, want); var ks = new List<Key>(); if (Mathf.Abs(rel) < 67) ks.Add(Key.W); if (Mathf.Abs(rel) > 113) ks.Add(Key.S); if (rel > 23 && rel < 157) ks.Add(Key.D); if (rel < -23 && rel > -157) ks.Add(Key.A); if (wt && HeroineWater.At(p) > .4f && (t % 1.6f < .08f || t % 1.6f > .42f && t % 1.6f < .50f)) ks.Add(Key.Space); Keys(ks.ToArray());
                    if (rec && k++ >= budget) rec = false; if (rec) { yield return new WaitForEndOfFrame(); Save("f_" + (shot++).ToString("D5")); } yield return null; float dt = Time.deltaTime; t += dt; dts.Add(Time.unscaledDeltaTime * 1000); var q = h.transform.position; deep = Mathf.Max(deep, HeroineWater.At(q)); slow = !wt && Vector3.Distance(q, last) < dt * .45f ? slow + dt : 0; last = q;
                    if (slow > 1.2f) { var hit = ""; foreach (var c in Physics.OverlapSphere(q + Vector3.up * .8f, .75f)) if (!c.GetComponentInParent<HeroinePlayer>()) hit += c.name + ","; stuck += $" STUCK({q.x:F1},{q.y:F1},{q.z:F1} {hit})"; slow = 0; if (still++ > 2) { var cc = h.GetComponent<CharacterController>(); cc.enabled = false; Physics.Raycast(new Vector3(w.x, 60, w.z), Vector3.down, out var g, 200); h.transform.position = g.point + Vector3.up * .2f; cc.enabled = true; stuck += " TELEPORT"; } else { Keys(Key.A); yield return new WaitForSeconds(.8f); } }
                    if (q.y < -40) { stuck += " FELL"; break; }
                }
                dts.Sort(); Log($"{w.n,-10} y {h.transform.position.y:F1} t {t:F1}s fps {(dts.Count > 5 ? 1000 / dts.Average() : 0):F0} worst {(dts.Count > 5 ? dts[(int)(dts.Count * .99f)] : 0):F1}ms{(deep > .02f ? $" deep {deep:F2}" : "")}{stuck}"); Keys(); if (film && w.n.StartsWith("s_")) { rec = true; yield return Frames(200); }   // 停下來看風景
                if (!film) { for (int i = 0; i < 20; i++) yield return null; yield return new WaitForEndOfFrame(); Save("p_" + w.n); }
            }
            Log("END frames " + shot); Application.Quit();
        }
    }
}
