// 12/26 合併場景的定點拍照和物件清單（修東西用）。鏡頭檔：每行「名 px py pz tx ty tz 視角」；清單檔：每行「x y z 半徑」
using System.IO; using System.Linq; using System.Collections.Generic; using UnityEditor; using UnityEditor.SceneManagement; using UnityEngine;
namespace YunJing.Editor
{
    public static class A12View
    {
        const string Src = "D:/chengtian/4-素材與快取/a2-plan/unity/view/"; static readonly System.Globalization.CultureInfo C = System.Globalization.CultureInfo.InvariantCulture;
        static float F(string s) => float.Parse(s, C);
        public static void Shots() { EditorSceneManager.OpenScene(A12Join.Joined, OpenSceneMode.Single); Take(); }
        public static void List()
        {
            EditorSceneManager.OpenScene(A12Join.Joined, OpenSceneMode.Single); var sb = new System.Text.StringBuilder(); var q = File.ReadAllText(Src + "list.txt").Split((char[])null, System.StringSplitOptions.RemoveEmptyEntries).Select(F).ToArray(); var c = new Vector3(q[0], q[1], q[2]); float r = q[3];
            foreach (var mr in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None)) { if (mr.name.StartsWith("LOD") && mr.name != "LOD0") continue; var b = mr.bounds; if ((b.ClosestPoint(c) - c).magnitude > r) continue; var m = mr.GetComponent<MeshFilter>().sharedMesh; if (!m) continue; int near = 0; var l = mr.transform.localToWorldMatrix; foreach (var v in m.vertices) if ((l.MultiplyPoint3x4(v) - c).sqrMagnitude < r * r) near++; if (near == 0) continue; var mt = mr.sharedMaterial; sb.AppendLine($"{mr.transform.parent?.parent?.name}/{mr.transform.parent?.name}/{mr.name} | {mt?.name} | {mt?.shader.name} | {string.Join(" ", mt ? mt.shaderKeywords : new string[0])} | near {near}/{m.vertexCount} | y {b.min.y:F2}..{b.max.y:F2} size {b.size:F1} | {AssetDatabase.GetAssetPath(m)}"); }
            File.WriteAllText(Src + "list_out.txt", sb.ToString()); Debug.Log("A12 list done");
        }
        internal static void Take()
        {
            var bl = Object.FindFirstObjectByType<A12Blend>(); var g = new GameObject("vcam", typeof(Camera)); var cam = g.GetComponent<Camera>(); cam.farClipPlane = 2500; cam.nearClipPlane = .1f; cam.clearFlags = CameraClearFlags.Skybox; var cd = g.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>(); cd.requiresDepthTexture = true; cd.requiresColorTexture = true; Object.FindFirstObjectByType<A1Scatter>().Load(); foreach (var w in Object.FindObjectsByType<A2World>(FindObjectsSortMode.None)) w.Load();
            foreach (var o in Object.FindObjectsByType<Camera>(FindObjectsSortMode.None)) if (o != cam) o.gameObject.SetActive(false); Directory.CreateDirectory(Src + "out");
            foreach (var ln in File.ReadAllLines(Src + "cams.txt")) { var a = ln.Split((char[])null, System.StringSplitOptions.RemoveEmptyEntries); if (a.Length < 8 || a[0][0] == '#') continue; Vector3 p = new Vector3(F(a[1]), F(a[2]), F(a[3])), q = new Vector3(F(a[4]), F(a[5]), F(a[6])); cam.fieldOfView = F(a[7]); cam.transform.SetPositionAndRotation(p, Quaternion.LookRotation(q - p)); bl.At(p.z); bl.Cull(cam); var rt = new RenderTexture(1600, 900, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 }; cam.targetTexture = rt; for (int i = 0; i < 4; i++) cam.Render(); RenderTexture.active = rt; var t = new Texture2D(1600, 900, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 1600, 900), 0, 0); t.Apply(); File.WriteAllBytes(Src + "out/" + a[0] + ".png", t.EncodeToPNG()); RenderTexture.active = null; cam.targetTexture = null; rt.Release(); }
            Object.DestroyImmediate(g); Debug.Log("A12 shots done");
        }
        public static void ListShots() { List(); Take(); }
    }
}
