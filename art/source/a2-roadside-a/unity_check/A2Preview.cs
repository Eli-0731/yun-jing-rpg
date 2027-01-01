// A2 preview (John, 12/22, not committed): A2 items on plain ground, lit and graded exactly like A1SceneBuilder (A1Lit hero
// materials, AgX grade, sun 2.6, trilight sky x0.87, fog), same cameras as the Blender stage render -> Blender vs Unity sheets.
// Unity.exe -batchmode -projectPath apps/game -executeMethod YunJing.Editor.A2Preview.BuildAndCapture -quit -logFile <log>
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace YunJing.Editor
{
    public static class A2Preview
    {
        const string Root = "Assets/A2Preview", Cap = "Captures/A2", Gen = "Assets/YunJing/Generated";
        [Serializable] class P { public string pid; public float[] pos; public float rotZ; }
        [Serializable] class C { public string name; public float[] pos; public float[] target; public float vfov; }
        [Serializable] class St { public P[] place; public C[] cameras; public float[] sunDir; public float[] sky; public float[] fog; public float[] ground; }
        static Vector3 U(float[] b) => new Vector3(b[0], b[2], b[1]);   // Blender (x,y,z) -> Unity (x,z,y), as the A1 export
        static readonly Vector4 GradeTint = new Vector4(1f, .88f, .86f, 1f) * 1.1f;
        const float AmbientScale = .87f, SunIntensity = 2.6f, GroundSat = .72f;
        static Shader lit;

        static void Grade(Material m) { m.SetFloat("_GSat", 1.35f); m.SetFloat("_GWarm", 0f); m.SetFloat("_GExp", .1f); m.SetFloat("_GCon", 1.3f); m.SetFloat("_GAgx", 1f); m.SetVector("_GTint", GradeTint); }

        static Material Hero(string name, Texture2D albedo, Texture2D normal)
        {
            var mp = $"{Root}/_mats/{name}.mat"; var m = AssetDatabase.LoadAssetAtPath<Material>(mp);
            if (m == null) { m = new Material(lit) { enableInstancing = true }; AssetDatabase.CreateAsset(m, mp); }
            m.SetTexture("_MainTex", albedo); m.EnableKeyword("_HERO"); m.SetFloat("_Hero", 1); m.SetFloat("_Wet", 0); Grade(m); m.SetFloat("_GroundSat", GroundSat);
            if (normal != null) { m.SetTexture("_BumpMap", normal); m.SetFloat("_BumpScale", 1f); }
            EditorUtility.SetDirty(m); return m;
        }

        static readonly Dictionary<string, Material> Mats = new Dictionary<string, Material>();
        static Material MatFor(string pid, string matName, string objName)
        {
            var dir = $"{Root}/{pid}/Textures";
            var groups = Directory.GetFiles(dir, "*_Albedo.png").Select(f => Path.GetFileNameWithoutExtension(f)).Select(f => f.Substring(pid.Length + 1, f.Length - pid.Length - 1 - "_Albedo".Length)).ToList();
            string mn = (matName ?? "").Replace(" (Instance)", ""); if (mn.EndsWith("_Mat")) mn = mn.Substring(0, mn.Length - 4);   // FBX material = <pid>_<group>_Mat
            string g = groups.FirstOrDefault(x => mn == pid + "_" + x)
                    ?? groups.Where(x => mn.EndsWith("_" + x) || mn == x).OrderByDescending(x => x.Length).FirstOrDefault()
                    ?? groups.Where(x => objName.EndsWith("_" + x)).OrderByDescending(x => x.Length).FirstOrDefault()
                    ?? groups.Where(x => mn.IndexOf(x, StringComparison.OrdinalIgnoreCase) >= 0).OrderByDescending(x => x.Length).FirstOrDefault();
            if (g == null) { Debug.LogWarning($"A2_NOMAT {pid} mat='{mn}' obj='{objName}' groups={string.Join(",", groups)}"); g = groups[0]; }
            var key = pid + "_" + g;
            if (!Mats.TryGetValue(key, out var m))
            {
                var a = AssetDatabase.LoadAssetAtPath<Texture2D>($"{dir}/{key}_Albedo.png"); var n = AssetDatabase.LoadAssetAtPath<Texture2D>($"{dir}/{key}_Normal.png");
                m = Mats[key] = Hero(key, a, n);
            }
            Debug.Log($"A2_MAP {pid} obj={objName} mat='{mn}' -> {g}");
            return m;
        }

        static void FixImporters()
        {
            AssetDatabase.Refresh();
            foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { Root }))
            {
                var im = AssetImporter.GetAtPath(AssetDatabase.GUIDToAssetPath(guid)) as ModelImporter; if (im == null) continue;
                if (im.bakeAxisConversion && !im.importAnimation && im.indexFormat == ModelImporterIndexFormat.UInt32) continue;
                im.bakeAxisConversion = true; im.materialImportMode = ModelImporterMaterialImportMode.ImportStandard; im.materialLocation = ModelImporterMaterialLocation.InPrefab;
                im.importAnimation = false; im.animationType = ModelImporterAnimationType.None; im.indexFormat = ModelImporterIndexFormat.UInt32;
                im.importBlendShapes = false; im.importCameras = false; im.importLights = false; im.SaveAndReimport();
            }
            foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { Root }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid); var ti = AssetImporter.GetAtPath(path) as TextureImporter; if (ti == null) continue;
                bool nrm = Path.GetFileNameWithoutExtension(path).EndsWith("_Normal");
                var want = nrm ? TextureImporterType.NormalMap : TextureImporterType.Default;
                if (ti.maxTextureSize == 4096 && ti.textureType == want && ti.sRGBTexture == !nrm && ti.anisoLevel >= 4) continue;
                ti.textureType = want; ti.sRGBTexture = !nrm; ti.maxTextureSize = 4096; ti.mipmapEnabled = true; ti.anisoLevel = 8; ti.SaveAndReimport();
            }
        }

        static void Pipeline()
        {
            Directory.CreateDirectory(Gen); AssetDatabase.Refresh();
            var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(Gen + "/Renderer.asset");
            if (renderer == null) { renderer = ScriptableObject.CreateInstance<UniversalRendererData>(); AssetDatabase.CreateAsset(renderer, Gen + "/Renderer.asset"); }
            var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(Gen + "/URP.asset");
            if (pipeline == null) { pipeline = UniversalRenderPipelineAsset.Create(renderer); AssetDatabase.CreateAsset(pipeline, Gen + "/URP.asset"); }
            pipeline.renderScale = 1; GraphicsSettings.defaultRenderPipeline = pipeline; QualitySettings.renderPipeline = pipeline;
            typeof(A1SceneBuilder).GetMethod("SetupRendering", BindingFlags.NonPublic | BindingFlags.Static).Invoke(null, null);   // A1's shadows / SSAO
        }

        static void Shot(Camera cam, string name, RenderTexture rt)
        {
            cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
            var tex = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0); tex.Apply();
            File.WriteAllBytes(Path.Combine(Cap, $"unity_{name}.png"), tex.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(tex); Debug.Log("A2_SHOT " + name);
        }

        public static void Debug24()
        {
            var go = AssetDatabase.LoadAssetAtPath<GameObject>(Root + "/GD24_FieldHut/GD24_FieldHut_v001.fbx");
            foreach (var mf in go.GetComponentsInChildren<MeshFilter>(true))
            {
                var m = mf.sharedMesh; var r = mf.GetComponent<MeshRenderer>(); var uv = new List<Vector2>(); m.GetUVs(0, uv);
                Debug.Log($"A2_DBG {mf.name} verts={m.vertexCount} sub={m.subMeshCount} uvch1={m.HasVertexAttribute(VertexAttribute.TexCoord1)} col={m.HasVertexAttribute(VertexAttribute.Color)}");
                for (int k = 0; k < m.subMeshCount; k++)
                {
                    var idx = m.GetIndices(k); Vector2 lo = Vector2.one * 9, hi = -Vector2.one * 9;
                    foreach (var i in idx) { lo = Vector2.Min(lo, uv[i]); hi = Vector2.Max(hi, uv[i]); }
                    Debug.Log($"A2_DBG   sub{k} tris={idx.Length / 3} mat={(r && k < r.sharedMaterials.Length && r.sharedMaterials[k] ? r.sharedMaterials[k].name : "-")} uv=({lo.x:F2},{lo.y:F2})-({hi.x:F2},{hi.y:F2})");
                }
            }
        }

        public static void BuildAndCapture()
        {
            Pipeline(); FixImporters(); Mats.Clear(); Directory.CreateDirectory(Root + "/_mats"); Directory.CreateDirectory(Cap);
            lit = Shader.Find("YunJing/A1Lit");
            var st = JsonUtility.FromJson<St>(File.ReadAllText(Root + "/stage.json"));
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var placed = new Dictionary<string, GameObject>();
            foreach (var p in st.place)
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{Root}/{p.pid}/{p.pid}_v001.fbx");
                if (prefab == null) { Debug.LogError("A2_MISSING " + p.pid); continue; }
                var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab); go.transform.position = U(p.pos); go.transform.rotation = Quaternion.Euler(0, -p.rotZ, 0);
                placed[p.pid] = go; int tris = 0;
                foreach (var r in go.GetComponentsInChildren<Renderer>(true))
                {
                    var n = r.gameObject.name;
                    if (n.Contains("_LOD1") || n.Contains("_LOD2") || n.Contains("Collision")) { r.gameObject.SetActive(false); continue; }
                    var mats = r.sharedMaterials; for (int k = 0; k < mats.Length; k++) mats[k] = MatFor(p.pid, mats[k] != null ? mats[k].name : null, n); r.sharedMaterials = mats;
                    r.shadowCastingMode = ShadowCastingMode.On; r.receiveShadows = true;
                    Debug.Log($"A2_TEX {n} " + string.Join(" | ", r.sharedMaterials.Select(x => x.name + ":" + (x.GetTexture("_MainTex") ? x.GetTexture("_MainTex").name : "null") + "/" + (x.GetTexture("_BumpMap") ? x.GetTexture("_BumpMap").name : "null"))));
                    var mf = r.GetComponent<MeshFilter>(); if (mf && mf.sharedMesh) tris += (int)(mf.sharedMesh.triangles.Length / 3);
                    var b = r.bounds; Debug.Log($"A2_OBJ {p.pid} {n} centre={(b.center - go.transform.position):F3} size={b.size:F3} pivot={(r.transform.position - go.transform.position):F3}");
                }
                var all = go.GetComponentsInChildren<Renderer>().Select(r => r.bounds).Aggregate((a, c) => { a.Encapsulate(c); return a; });
                Debug.Log($"A2_ITEM {p.pid} tris={tris} min={(all.min - go.transform.position):F3} max={(all.max - go.transform.position):F3}");
            }
            var gtex = new Texture2D(4, 4, TextureFormat.RGB24, false); var gc = new Color(st.ground[0], st.ground[1], st.ground[2]);
            gtex.SetPixels(Enumerable.Repeat(gc, 16).ToArray()); gtex.Apply();
            File.WriteAllBytes(Root + "/_mats/ground.png", gtex.EncodeToPNG()); AssetDatabase.ImportAsset(Root + "/_mats/ground.png");
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.name = "Ground"; ground.transform.position = new Vector3(120, -.002f, 0); ground.transform.localScale = new Vector3(60, 1, 60);
            ground.GetComponent<Renderer>().sharedMaterial = Hero("A2_Ground", AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "/_mats/ground.png"), null);
            { var gm = ground.GetComponent<Renderer>().sharedMaterial; Debug.Log($"A2_TEX Ground {gm.name}:{(gm.GetTexture("_MainTex") ? gm.GetTexture("_MainTex").name : "null")}/{(gm.GetTexture("_BumpMap") ? gm.GetTexture("_BumpMap").name : "null")}"); }

            var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = SunIntensity; sun.shadows = LightShadows.Soft;
            sun.color = Color.Lerp(new Color(1f, .96f, .9f), new Color(1f, .98f, .95f), .7f);
            sun.transform.rotation = Quaternion.LookRotation(new Vector3(st.sunDir[0], st.sunDir[2], st.sunDir[1])); RenderSettings.sun = sun;
            var sky = new Color(st.sky[0], st.sky[1], st.sky[2]); var fogC = new Color(st.fog[0], st.fog[1], st.fog[2]);
            RenderSettings.ambientMode = AmbientMode.Trilight; RenderSettings.ambientSkyColor = sky * 2.2f * AmbientScale;
            RenderSettings.ambientEquatorColor = fogC * 1.5f * AmbientScale; RenderSettings.ambientGroundColor = new Color(.42f, .38f, .30f);
            RenderSettings.fog = true; RenderSettings.fogColor = fogC; RenderSettings.fogMode = FogMode.ExponentialSquared; RenderSettings.fogDensity = .0014f; RenderSettings.skybox = null;

            var cam = new GameObject("Cam").AddComponent<Camera>(); cam.nearClipPlane = .05f; cam.farClipPlane = 3000; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = sky;
            var rt = new RenderTexture(1600, 900, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            // the first frame renders before shadows / lighting are ready (12/22: the first shot each run came out smeared or blown out)
            { var c0 = st.cameras[0]; cam.transform.position = U(c0.pos); cam.transform.LookAt(U(c0.target)); cam.targetTexture = rt; for (int w = 0; w < 3; w++) cam.Render(); cam.targetTexture = null; }
            foreach (var c in st.cameras)
            {
                cam.transform.position = U(c.pos); cam.transform.LookAt(U(c.target)); cam.fieldOfView = c.vfov; Shot(cam, c.name, rt);
            }
            if (Environment.GetCommandLineArgs().Contains("-a2diag"))
            {
                var c = st.cameras.First(x => x.name == "GD24_eye"); cam.transform.position = U(c.pos); cam.transform.LookAt(U(c.target)); cam.fieldOfView = c.vfov;
                Shot(cam, "diag_a_asis", rt);
                placed["GD24_FieldHut"].SetActive(false); Shot(cam, "diag_b_nohut", rt); placed["GD24_FieldHut"].SetActive(true);
                var rd = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(Gen + "/Renderer.asset");
                foreach (var f in rd.rendererFeatures) f.SetActive(false); Shot(cam, "diag_c_nossao", rt); foreach (var f in rd.rendererFeatures) f.SetActive(true);
                sun.shadows = LightShadows.None; Shot(cam, "diag_d_noshadow", rt); sun.shadows = LightShadows.Soft;
                sun.enabled = false; Shot(cam, "diag_e_nosun", rt); sun.enabled = true;
                RenderSettings.fog = false; Shot(cam, "diag_f_nofog", rt); RenderSettings.fog = true;
            }
            // GD04: turn the movable parts about their own origin (Blender Y = Unity Z); a correct pivot keeps every wheel in place
            if (placed.TryGetValue("GD04_ChainPump", out var pump))
            {
                foreach (var t in pump.GetComponentsInChildren<Transform>(true))
                {
                    float a = t.name.EndsWith("_HeadSprocket") || t.name.EndsWith("_TreadleAxle") ? 40 : t.name.EndsWith("_TailSprocket") ? 40 * 1.43f : 0;
                    if (a != 0) { var b0 = t.GetComponent<Renderer>().bounds.center; t.RotateAround(t.position, Vector3.forward, a); Debug.Log($"A2_SPIN {t.name} pivot={t.position:F3} boundsCentre {b0:F3} -> {t.GetComponent<Renderer>().bounds.center:F3}"); }
                }
                var c = st.cameras.First(x => x.name == "GD04_eye"); cam.transform.position = U(c.pos); cam.transform.LookAt(U(c.target)); cam.fieldOfView = c.vfov; Shot(cam, "GD04_spin40", rt);
            }
            if (placed.TryGetValue("GD09_Sluice_Closed", out var sl))
                foreach (var t in sl.GetComponentsInChildren<Transform>(true)) if (t.name.EndsWith("_Gate")) Debug.Log($"A2_GATE pivot={(t.position - sl.transform.position):F3}");
            rt.Release();
            EditorSceneManager.SaveScene(scene, Root + "/A2Preview.unity"); AssetDatabase.SaveAssets();
            Debug.Log("A2_DONE");
        }
    }
}
