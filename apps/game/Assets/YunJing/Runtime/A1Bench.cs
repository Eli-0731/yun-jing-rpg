// 12/23 流暢度測試：執行檔加 -a1bench <輸出資料夾> 才會動。走過所有鏡頭，記錄每格時間；再逐一開關影子、草、AO、抗鋸齒找瓶頸
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace YunJing
{
    public class A1Bench : MonoBehaviour
    {
        string dir; readonly W sb = new W(); class W { public string path; public void AppendLine(string l) { File.AppendAllText(path, l + "\n"); } }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var a = System.Environment.GetCommandLineArgs(); int i = System.Array.IndexOf(a, "-a1bench");
            if (i < 0 || i + 1 >= a.Length) return;
            var b = new GameObject("A1Bench").AddComponent<A1Bench>(); b.dir = a[i + 1]; DontDestroyOnLoad(b.gameObject);
        }
        class R { public double ms, p99, gpu, cpu; }
        IEnumerator Sample(int warm, int n, R r)
        {
            for (int k = 0; k < warm; k++) yield return null;
            var t = new List<double>(); double g = 0, c = 0; int m = 0; var ft = new FrameTiming[1];
            for (int k = 0; k < n; k++)
            {
                yield return null; t.Add(Time.unscaledDeltaTime * 1000.0); FrameTimingManager.CaptureFrameTimings();
                if (FrameTimingManager.GetLatestTimings(1, ft) > 0 && ft[0].gpuFrameTime > 0) { g += ft[0].gpuFrameTime; c += ft[0].cpuMainThreadFrameTime + ft[0].cpuRenderThreadFrameTime; m++; }
            }
            t.Sort(); r.ms = t.Average(); r.p99 = t[(int)(n * .99)]; r.gpu = m > 0 ? g / m : 0; r.cpu = m > 0 ? c / m : 0;
        }
        IEnumerator Shot(string n) { yield return new WaitForEndOfFrame(); var t = new Texture2D(Screen.width, Screen.height, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, Screen.width, Screen.height), 0, 0); t.Apply(); File.WriteAllBytes(Path.Combine(dir, n + ".png"), t.EncodeToPNG()); Destroy(t); yield return null; yield return null; }
        IEnumerator Start()
        {
            Directory.CreateDirectory(dir); sb.path = Path.Combine(dir, "bench.txt"); File.WriteAllText(sb.path, ""); QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1; Application.runInBackground = true;
            var cams = FindObjectsByType<Camera>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(x => x.name.StartsWith("Cam_")).OrderBy(x => x.name).ToList();
            foreach (var x in cams) x.gameObject.SetActive(false);
            var go = new GameObject("BenchCam"); var cam = go.AddComponent<Camera>(); var ad = go.AddComponent<UniversalAdditionalCameraData>();
            void Use(Camera s) { cam.CopyFrom(s); cam.targetTexture = null; cam.transform.SetPositionAndRotation(s.transform.position, s.transform.rotation); cam.ResetAspect(); }
            void AA(AntialiasingMode m, int msaa) { ad.antialiasing = m; ad.antialiasingQuality = AntialiasingQuality.High; ((UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline).msaaSampleCount = msaa; }
            var urp = (UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline; float sd = urp.shadowDistance;
            sb.AppendLine($"# {SystemInfo.graphicsDeviceName} | {SystemInfo.graphicsDeviceType} | {Screen.width}x{Screen.height} | cams {cams.Count}");
            Use(cams[0]); ad.renderPostProcessing = false; for (int k = 0; k < 40; k++) yield return null;
            // 設定：-a1cfg "legacy=1,shd=45,…"；每個設定各開一次執行檔，才不會互相影響
            var args = System.Environment.GetCommandLineArgs(); int ci = System.Array.IndexOf(args, "-a1cfg"); var K = new Dictionary<string, string>();
            if (ci >= 0 && ci + 1 < args.Length) foreach (var kv in args[ci + 1].Split(',')) { var q = kv.Split('='); if (q.Length == 2) K[q[0]] = q[1]; }
            float F(string k, float d) => K.TryGetValue(k, out var v) ? float.Parse(v, System.Globalization.CultureInfo.InvariantCulture) : d;
            var sc = FindFirstObjectByType<A1Scatter>(); var fi = FindFirstObjectByType<A1Field>(); var inst = fi ? fi.gameObject : GameObject.Find("Instances"); if (fi) { fi.lodScale = F("fl", 1); fi.shadowDist = F("fsd", fi.shadowDist); } var cells = GameObject.Find("Cells");
            if (sc) { sc.legacy = F("legacy", 0) > 0; sc.hiDist = F("hi", sc.hiDist); sc.shadowDist = F("shd", sc.shadowDist); if (sc.legacy) sc.Reload(); if (F("scatter", 1) == 0) sc.enabled = false; }
            if (inst && F("trees", 1) == 0) inst.SetActive(false); if (cells && F("cells", 1) == 0) cells.SetActive(false);
            urp.shadowDistance = F("sdist", sd); urp.shadowCascadeCount = (int)F("casc", urp.shadowCascadeCount); urp.renderScale = F("rs", 1); QualitySettings.lodBias = F("lod", QualitySettings.lodBias);
            if (F("ao", 1) == 0) foreach (var f in Resources.FindObjectsOfTypeAll<ScriptableRendererFeature>()) if (f.GetType().Name.Contains("Occlusion")) f.SetActive(false);
            if (F("aoafter", 0) > 0) foreach (var f in Resources.FindObjectsOfTypeAll<ScriptableRendererFeature>()) if (f.GetType().Name.Contains("Occlusion"))
                { var st = f.GetType().GetField("m_Settings", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance)?.GetValue(f); var af = st?.GetType().GetField("AfterOpaque", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance); if (af != null) af.SetValue(st, true); sb.AppendLine("# aoafter " + (af != null)); }
            K.TryGetValue("aa", out var aa); AA(aa == "smaa" ? AntialiasingMode.SubpixelMorphologicalAntiAliasing : aa == "taa" ? AntialiasingMode.TemporalAntiAliasing : AntialiasingMode.None, (int)F("msaa", 1));
            if (aa == "smaa" || aa == "taa") ad.renderPostProcessing = true;
            sb.AppendLine($"# cfg {(ci >= 0 ? args[ci + 1] : "base")} lodBias {QualitySettings.lodBias} aa {ad.antialiasing} msaa {urp.msaaSampleCount} pp {ad.renderPostProcessing}");
            if (K.TryGetValue("cams", out var cl)) { var w = cl.Split('+'); cams = cams.Where(x => w.Contains(x.name.Substring(4))).ToList(); }
            var tri = ProfilerRecorderSafe("Triangles Count"); var dc = ProfilerRecorderSafe("Draw Calls Count"); var sp = ProfilerRecorderSafe("SetPass Calls Count");
            foreach (var c in cams) { Use(c); for (int k = 0; k < 4; k++) yield return null; }   // 先全部走一遍：貼圖、著色器都載好
            double sum = 0;
            foreach (var c in cams)
            {
                Use(c); var r = new R(); yield return Sample(12, 40, r); sum += r.ms;
                sb.AppendLine($"CAM {c.name.Substring(4)} fps {1000 / r.ms:F0} ms {r.ms:F2} p99 {r.p99:F2} gpu {r.gpu:F2} cpu {r.cpu:F2} tris {tri.LastValue / 1e6:F1}M draws {dc.LastValue} setpass {sp.LastValue}");
                if (F("shots", 0) > 0) yield return Shot(c.name.Substring(4));
            }
            // 走動測試：往前走 4 m/s、同時轉頭 40 度/秒，看會不會頓、抗鋸齒有沒有殘影
            if (F("move", 0) > 0) foreach (var c in cams.Where(x => new[] { "Cam_E1", "Cam_P1", "Cam_H1", "Cam_K1", "Cam_X2" }.Contains(x.name)))
            {
                Use(c); for (int k = 0; k < 20; k++) yield return null; var t = new List<double>(); float el = 0; bool shot = false;
                while (el < 4) { float dt = Mathf.Min(Time.unscaledDeltaTime, .05f); el += dt; if (el > .1f) t.Add(Time.unscaledDeltaTime * 1000.0); var f = cam.transform.forward; f.y = 0; cam.transform.position += f.normalized * 4 * dt; cam.transform.Rotate(0, (el < 2 ? 40 : -40) * dt, 0, Space.World); if (el > 1.5f && !shot) { shot = true; yield return Shot("move_" + c.name.Substring(4)); yield return null; el += .02f; continue; } yield return null; }
                t.Sort(); sb.AppendLine($"MOVE {c.name.Substring(4)} avg {t.Average():F1} ms p95 {t[(int)(t.Count * .95)]:F1} p99 {t[(int)(t.Count * .99)]:F1} frames {t.Count}");
            }
            sb.AppendLine($"DONE avg ms {sum / cams.Count:F2} renderScale {urp.renderScale} shadows {urp.shadowDistance} m x{urp.shadowCascadeCount}"); Application.Quit();
        }
        static Unity.Profiling.ProfilerRecorder ProfilerRecorderSafe(string n) => Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Render, n);
    }
}
