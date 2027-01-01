// A2 效能測試：執行檔加 -a2bench <輸出檔>，站在幾個觀景點，逐一關掉東西量每格時間（CPU／GPU）
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
namespace YunJing
{
    public class A2Bench : MonoBehaviour
    {
        string outp; [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)] static void Boot() { var a = System.Environment.GetCommandLineArgs(); int i = System.Array.IndexOf(a, "-a2bench"); if (i >= 0) new GameObject("A2Bench").AddComponent<A2Bench>().outp = a[i + 1]; }
        IEnumerator Meas(string n)
        {
            for (int i = 0; i < 25; i++) yield return null; var t = new List<float>(); double cpu = 0, gpu = 0, rt = 0; int k = 0; var ft = new FrameTiming[1]; float el = 0; while (el < 1.3f) { FrameTimingManager.CaptureFrameTimings(); yield return null; el += Time.unscaledDeltaTime; t.Add(Time.unscaledDeltaTime * 1000); if (FrameTimingManager.GetLatestTimings(1, ft) > 0) { cpu += ft[0].cpuMainThreadFrameTime; rt += ft[0].cpuRenderThreadFrameTime; gpu += ft[0].gpuFrameTime; k++; } }
            t.Sort(); File.AppendAllText(outp, $"{n,-22} {t.Average():F1} ms  {1000 / t.Average():F0} fps  main {cpu / Mathf.Max(k, 1):F1} render {rt / Mathf.Max(k, 1):F1} gpu {gpu / Mathf.Max(k, 1):F1}  tris {A2World.DrawnTris / 1000}k\n");
        }
        IEnumerator Start()
        {
            File.WriteAllText(outp, ""); QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1; Application.runInBackground = true; var w = GameObject.Find("World").GetComponent<A2World>(); var cam = Camera.main; foreach (var h in FindObjectsByType<HeroineCamera>(FindObjectsSortMode.None)) h.enabled = false; var pl = FindFirstObjectByType<HeroinePlayer>(); if (pl) pl.gameObject.SetActive(false); var urp = (UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline; var cd = cam.GetUniversalAdditionalCameraData(); for (int i = 0; i < 60; i++) yield return null;
            var a1 = GameObject.Find("A1_QingxiVillage");
            if (a1)       // 官道＋村子
            {
                var cells = a1.transform.Find("Cells").gameObject; var sc = a1.transform.Find("A1_Ground").GetComponent<A2World>(); var fd = a1.transform.Find("A1_Things").GetComponent<A2World>();
                foreach (var (n, p, q) in new[] { ("start", new Vector3(-8.4f, -7.3f, -425.5f), new Vector3(-4, -7.6f, -380)), ("seam", new Vector3(-6, 3.6f, -186), new Vector3(-2, 1.8f, -120)), ("lane", new Vector3(.5f, 2.2f, -88), new Vector3(0, 1.6f, -40)), ("plaza", new Vector3(-2, 2.4f, -32), new Vector3(-6, 2, 0)), ("plazaW", new Vector3(-16, 2.4f, -18), new Vector3(-60, 2, -30)) })
                {
                    cam.transform.position = p; cam.transform.rotation = Quaternion.LookRotation(q - p); yield return Meas(n + " base"); fd.enabled = false; yield return Meas("  -A1 field"); fd.enabled = true; sc.enabled = false; yield return Meas("  -A1 scatter"); sc.enabled = true; cells.SetActive(false); yield return Meas("  -A1 cells"); cells.SetActive(true); w.enabled = false; yield return Meas("  -A2 world"); w.enabled = true; cd.renderShadows = false; yield return Meas("  -shadows"); cd.renderShadows = true; float rs = urp.renderScale; urp.renderScale = .5f; yield return Meas("  res 50%"); urp.renderScale = rs;
                }
                File.AppendAllText(outp, "END\n"); Application.Quit(); yield break;
            }
            var pts = new[] { ("start", new Vector3(-8.4f, -7.3f, -425.5f), new Vector3(-4, -7.6f, -380)), ("farm", new Vector3(26, -1.2f, -268), new Vector3(72, -1, -250)), ("tea", new Vector3(-8, -2.2f, -300), new Vector3(-32, -1.3f, -286)), ("inn", new Vector3(-14, -4.6f, -356), new Vector3(-36, -4.2f, -364)), ("creek", new Vector3(-130, .5f, -304), new Vector3(-150, -5, -284)), ("village", new Vector3(-20, 2.2f, -228), new Vector3(-2, 1, -120)) };
            foreach (var (n, p, q) in pts)
            {
                cam.transform.position = p; cam.transform.rotation = Quaternion.LookRotation(q - p); yield return Meas(n + " base"); if (n != "start" && n != "farm" && n != "tea") continue;
                foreach (var (g, pre) in new[] { ("lawn", new[] { "Lawn" }), ("grass", new[] { "Grass" }), ("rice", new[] { "Rice" }), ("flora", new[] { "Flora", "GF_" }), ("trees", new[] { "wa1", "wb1", "wc1", "cf", "pk4", "bolt" }), ("bamboo", new[] { "bam" }), ("crops", new[] { "Tea", "Buck", "Lotus" }), ("everything", new[] { "" }) }) { w.Skip(n2 => pre.Any(x => n2.StartsWith(x))); yield return Meas("  -" + g); } w.Skip(_ => false);
                cam.GetUniversalAdditionalCameraData().renderShadows = false; yield return Meas("  -shadows"); cd.renderShadows = true; float s = urp.renderScale; urp.renderScale = .5f; yield return Meas("  res 50%"); urp.renderScale = s; cd.requiresColorTexture = false; cd.requiresDepthTexture = false; yield return Meas("  -depth/colour copy"); cd.requiresColorTexture = cd.requiresDepthTexture = true; cd.antialiasing = AntialiasingMode.None; yield return Meas("  -TAA"); cd.antialiasing = AntialiasingMode.TemporalAntiAliasing;
                var water = GameObject.Find("Water"); if (water) { water.SetActive(false); yield return Meas("  -water"); water.SetActive(true); } var ter = GameObject.Find("Terrain"); ter.SetActive(false); yield return Meas("  -terrain"); ter.SetActive(true);
            }
            File.AppendAllText(outp, "END\n"); Application.Quit();
        }
    }
}
