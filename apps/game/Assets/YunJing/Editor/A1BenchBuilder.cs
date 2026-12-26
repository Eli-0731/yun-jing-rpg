using UnityEditor;
using UnityEngine;
namespace YunJing.Editor
{
    public static class A1BenchBuilder
    {
        public static void Build()
        {
            A1Perf.TuneScene();
            // 12/23 後製資料沒掛 → SMAA / TAA 不會啟動
            var rd = AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.Universal.UniversalRendererData>("Assets/YunJing/Generated/Renderer.asset");
            if (rd != null && rd.postProcessData == null) { rd.postProcessData = AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.Universal.PostProcessData>("Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset"); EditorUtility.SetDirty(rd); AssetDatabase.SaveAssets(); Debug.Log("A1_BENCH_BUILD ppdata " + (rd.postProcessData != null)); }
            bool old = PlayerSettings.enableFrameTimingStats; PlayerSettings.enableFrameTimingStats = true;
            var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { "Assets/YunJing/Generated/A1_QingxiVillage.unity" }, target = BuildTarget.StandaloneWindows64, locationPathName = "D:/chengtian/1-進行中/a1bench/A1Bench.exe", options = BuildOptions.Development });
            PlayerSettings.enableFrameTimingStats = old; AssetDatabase.SaveAssets();
            Debug.Log($"A1_BENCH_BUILD {r.summary.result} {r.summary.totalSize / 1048576} MB {r.summary.totalTime} errors {r.summary.totalErrors}");
            if (r.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) EditorApplication.Exit(1);
        }

        // 12/25 可以玩的主角試玩版（村子＋主角＋稻草靶）
        public static void BuildHero()
        {
            var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { "Assets/YunJing/Generated/A1_HeroineTrial.unity" }, target = BuildTarget.StandaloneWindows64, locationPathName = "D:/chengtian/1-進行中/hero-play/HeroPlay.exe", options = BuildOptions.None });
            Debug.Log($"HERO_BUILD {r.summary.result} {r.summary.totalSize / 1048576} MB {r.summary.totalTime} errors {r.summary.totalErrors}");
            if (r.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) EditorApplication.Exit(1);
        }
    }
}
