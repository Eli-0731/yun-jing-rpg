// A2 村外官道建置（12/26）：讀 a2-plan/unity/out 的網格和座標表 → 網格資產、材質、場景 A2_Road.unity → 用跟 Blender 一樣的鏡頭拍照
//   Unity.exe -batchmode -projectPath … -executeMethod YunJing.EditorTools.A2Builder.All -quit
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using YunJing.Editor;

namespace YunJing.EditorTools
{
    public static class A2Builder
    {
        const string Src = "D:/chengtian/4-素材與快取/a2-plan/unity/", Root = "Assets/YunJing/Generated/A2/", Scene = Root + "A2_Road.unity", Cap = "Captures/A2/";
        [Serializable] class JKind { public string name, mat, collide, pack; public string[] lods; public float[] thr; public bool leafy, shadow; public float size, maxrel; public int start, count, tileStart, tileCount, thin; }
        [Serializable] class JWorld { public JKind[] kinds; }
        [Serializable] class JTile { public string name, kind; public string[] lods; public float[] centre; }
        [Serializable] class JTiles { public JTile[] tiles; }
        static readonly Dictionary<string, Mesh> M = new Dictionary<string, Mesh>(); static readonly Dictionary<string, Material> Mat = new Dictionary<string, Material>();

        public static void All() { Textures(); Materials(); Meshes(); BuildScene(); Capture(); }
        public static void Look() { Materials(); EditorSceneManager.OpenScene(Scene); BuildLook(); Capture(); }          // 只改材質、光
        public static void SceneOnly() { Materials(); LoadMeshes(); BuildScene(); Capture(); }
        public static void Shots() => Capture();
        public static void WaterDbg() { EditorSceneManager.OpenScene(Scene); AssetDatabase.LoadAssetAtPath<Material>(Root + "Mat/water_creek.mat").SetFloat("_Speed", -1); Capture(); AssetDatabase.LoadAssetAtPath<Material>(Root + "Mat/water_creek.mat").SetFloat("_Speed", .55f); }
        public static void Rebuild() { Textures(); Materials(); Meshes(); BuildScene(); Capture(); }

        static void Dir(string p) { if (!AssetDatabase.IsValidFolder(p.TrimEnd('/'))) { Directory.CreateDirectory(p); AssetDatabase.Refresh(); } }
        static void Textures()
        {
            Dir(Root); Dir(Root + "Tex/"); foreach (var f in Directory.GetFiles(Src + "tex", "*.png")) { var t = Root + "Tex/" + Path.GetFileName(f); if (!File.Exists(t) || File.GetLastWriteTimeUtc(t) < File.GetLastWriteTimeUtc(f)) File.Copy(f, t, true); }
            AssetDatabase.Refresh(); AssetDatabase.StartAssetEditing();
            try
            {
                foreach (var f in Directory.GetFiles(Root + "Tex", "*.png"))
                {
                    var p = f.Replace('\\', '/'); var n = Path.GetFileNameWithoutExtension(p); var im = (TextureImporter)AssetImporter.GetAtPath(p); if (im == null) continue; bool nr = n.EndsWith("_n"), cut = n.StartsWith("leaf_") || n.StartsWith("imp_") || n == "needle" || n.StartsWith("flag") || n.StartsWith("glb_hay"), big = n == "wall_INN" || n == "wall_INN_n";
                    im.textureType = nr ? TextureImporterType.NormalMap : TextureImporterType.Default; im.sRGBTexture = !nr; im.mipmapEnabled = true; im.anisoLevel = 8; im.wrapMode = cut || n.StartsWith("wall_") ? TextureWrapMode.Clamp : TextureWrapMode.Repeat; im.maxTextureSize = big ? 4096 : 2048; im.mipMapsPreserveCoverage = cut && !nr; im.alphaTestReferenceValue = .45f; im.alphaIsTransparency = false; im.alphaSource = cut ? TextureImporterAlphaSource.FromInput : TextureImporterAlphaSource.None; im.textureCompression = TextureImporterCompression.CompressedHQ; im.isReadable = false; im.streamingMipmaps = false; im.SaveAndReimport();
                }
            }
            finally { AssetDatabase.StopAssetEditing(); }
            AssetDatabase.Refresh(); Debug.Log("A2B textures");
        }
        static Texture2D T(string n) => AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "Tex/" + n + ".png");
        [Serializable] class Info { public float size; public float[] mean; }
        static Vector3 Mean(string k) { var s = File.ReadAllText(Src + "tex/info.json"); int i = s.IndexOf("\"" + k + "\""); i = s.IndexOf("mean", i); i = s.IndexOf('[', i) + 1; var v = s.Substring(i, s.IndexOf(']', i) - i).Split(',').Select(x => float.Parse(x.Trim(), System.Globalization.CultureInfo.InvariantCulture)).ToArray(); return new Vector3(v[0], v[1], v[2]); }
        static Material Get(string n, string sh = "YunJing/A2Lit")
        {
            Dir(Root + "Mat/"); var p = Root + "Mat/" + n + ".mat"; var m = AssetDatabase.LoadAssetAtPath<Material>(p); var s = Shader.Find(sh); if (m == null) { m = new Material(s); AssetDatabase.CreateAsset(m, p); } m.shader = s; foreach (var k in m.shaderKeywords) m.DisableKeyword(k); m.enableInstancing = false; if (sh.EndsWith("Lit")) m.SetFloat("_Sheen", .4f); Mat[n] = m; return m;
        }
        static Material UV(string n, string tex, Vector4 gain, bool cut = false, string nrm = null, float bump = 1, float uvs = 1) { var m = Get(n); m.EnableKeyword("_MAP_UV"); m.SetFloat("_A", 1); m.SetTexture("_MainTex", T(tex)); m.SetVector("_Gain", gain); m.SetVector("_Mul", Vector4.one); m.SetFloat("_UVS", uvs); m.SetFloat("_Cull", 0); if (cut) { m.EnableKeyword("_CUT"); m.SetFloat("_D", 1); } if (nrm != null) { m.EnableKeyword("_NRM"); m.SetFloat("_E", 1); m.SetTexture("_BumpMap", T(nrm)); m.SetFloat("_Bump", bump); } return m; }
        static Material Tri(string n, string tex, float size, float amt, float bump) { var m = Get(n); var a = Mean(tex); m.EnableKeyword("_MAP_TRI"); m.SetFloat("_B", 1); m.SetTexture("_MainTex", T(tex)); m.SetVector("_Gain", new Vector4(1 / a.x, 1 / a.y, 1 / a.z, 1)); m.SetFloat("_UVS", 1 / size); m.SetFloat("_TriAmt", amt); m.EnableKeyword("_NRM"); m.SetFloat("_E", 1); m.SetTexture("_BumpMap", T(tex + "_n")); m.SetFloat("_Bump", bump); return m; }
        static Material Veg(Material m, float trans, float wrap, float wind, float aoMin = 0) { m.SetFloat("_Trans", trans); m.SetFloat("_Sheen", .06f); m.SetFloat("_Wrap", wrap); m.SetFloat("_Wind", wind); m.SetFloat("_AOMin", aoMin); return m; }
        static void Materials()
        {
            Dir(Root); var one = Vector4.one; var vg = Veg(Get("veg"), .20f, .10f, .03f, .08f); vg.SetVector("_Mul", new Vector4(.84f, .80f, .74f, 1)); vg.SetFloat("_Sat", 1.12f); var g = Veg(Get("grass"), .60f, .35f, .035f, .30f); g.SetFloat("_Vary", .16f); g.SetVector("_Mul", new Vector4(1.58f, 1.46f, 1.0f, 1)); var cv = Veg(Get("clover"), .16f, .10f, .012f, .22f); cv.SetFloat("_Vary", .14f); cv.SetFloat("_Sheen", .30f); cv.SetVector("_Mul", new Vector4(1.05f, 1.02f, .85f, 1)); var rc = Veg(Get("rice"), .30f, .25f, .05f, .1f); rc.SetVector("_Mul", new Vector4(.62f, .60f, .42f, 1)); foreach (var n in new[] { "plain", "pebble", "culm", "bolt" }) Get(n); Get("cloth").SetFloat("_Wrap", .3f); Get("gloss").SetFloat("_Gloss", .55f); Veg(Get("bamleaf"), .35f, .25f, .05f, .05f); { var bb = Get("bamleaf"); bb.SetVector("_Mul", new Vector4(.88f, .88f, .72f, 1)); bb.SetFloat("_Sat", 1.12f); } Get("ember").SetFloat("_Emit", 7);
            UV("bark_oak", "bark_oak", one, false, "bark_oak_n", 1.4f); UV("bark_persimmon", "bark_persimmon", one, false, "bark_persimmon_n", 1.4f); UV("bark_pine", "bark_pine", one, false, "bark_pine_n", 1.2f); { var lb = Veg(UV("leaf_broad", "leaf_broad", one, true), .27f, .08f, .05f); lb.SetVector("_Mul", new Vector4(.84f, .79f, .64f, 1)); lb.SetFloat("_Sat", 1.15f); } Veg(UV("leaf_persimmon", "leaf_persimmon", one, true), .40f, .25f, .05f); Veg(UV("leaf_rice", "leaf_rice", one, true), .35f, .3f, .05f, .2f); foreach (var n in new[] { "leaf_scallion", "leaf_squash", "leaf_sweetpotato" }) Veg(UV(n, n, one, true), .35f, .25f, .02f, .2f);
            Veg(UV("needle", "needle", new Vector4(1.05f, 1.05f, 1.05f, 1), true), .15f, .15f, .03f); UV("wood", "wood", new Vector4(2, 2, 2, 1), false, "wood_n", 2f); Tri("rock", "boulder", 3, .8f, 1.3f); Tri("slab", "slab", 3, .8f, 1.3f); Tri("tile", "tile", 2, .55f, 1f); foreach (var n in new[] { "flag_jar", "flag_tea" }) { var m = UV(n, n, one, true); m.SetFloat("_Sheen", .15f); m.SetFloat("_Wrap", .3f); m.SetFloat("_Trans", .15f); }
            foreach (var n in new[] { "INN", "FARM", "FARM2" }) UV("wall_" + n, "wall_" + n, one, false, "wall_" + n + "_n", 1f);
            foreach (var f in Directory.GetFiles(Src + "tex", "*.png")) { var n = Path.GetFileNameWithoutExtension(f); if (n.EndsWith("_n")) continue; if (n.StartsWith("glb_")) { var m = UV(n, n, one, n.StartsWith("glb_hay"), File.Exists(Src + "tex/" + n + "_n.png") ? n + "_n" : null); if (n.StartsWith("glb_UG")) Veg(m, .2f, .2f, .015f, .2f); } if (n.StartsWith("imp_")) { var m = UV(n, n, new Vector4(1.0f, 1.0f, .95f, 1), true); m.SetFloat("_Wrap", .40f); m.SetFloat("_Sheen", .05f); m.SetFloat("_Trans", .10f); m.SetFloat("_Cutoff", .4f); } }
            var gr = Get("ground"); gr.EnableKeyword("_TERRAIN"); gr.SetFloat("_Sheen", .75f); gr.SetFloat("_C", 1); gr.SetTexture("_MainTex", T("g_road")); var tn = new[] { "g_grass", "g_road", "g_mud", "g_bed", "g_rut" }; for (int i = 0; i < 5; i++) gr.SetTexture("_T" + i, T(tn[i])); gr.SetTexture("_N1", T("g_road_n")); gr.SetTexture("_N3", T("g_bed_n")); gr.SetFloat("_Cull", 2); var gm = Mean("g_grass"); gr.SetVector("_Gain", new Vector4(.058f / gm.x, .064f / gm.y, .0085f / gm.z, 1));
            foreach (var (n, c, a0, a1, d, fl, sp, rp, fq) in new[] { ("creek", new Color(.005f, .034f, .040f), .05f, .90f, 1.5f, new Vector3(.25f, 0, -1), .55f, .10f, 1f), ("channel", new Color(.005f, .034f, .040f), .05f, .90f, 1.2f, new Vector3(-.1f, 0, -1), .45f, .06f, 1.5f), ("paddy", new Color(.040f, .042f, .030f), .62f, .90f, 1.5f, new Vector3(1, 0, .3f), .05f, .012f, 1f), ("pond", new Color(.010f, .026f, .017f), .30f, .92f, 1f, new Vector3(1, 0, .3f), .08f, .02f, 1f), ("puddle", new Color(.030f, .022f, .014f), .75f, .9f, .1f, new Vector3(1, 0, .3f), .03f, .006f, 1f) })
            { var m = Get("water_" + n, "YunJing/A2Water"); m.SetVector("_Deep", new Vector4(c.r, c.g, c.b, 1)); m.SetFloat("_A0", a0); m.SetFloat("_A1", a1); m.SetFloat("_D1", d); m.SetVector("_Flow", fl); m.SetFloat("_Speed", sp); m.SetFloat("_Ripple", rp); m.SetFloat("_Freq", fq); }
            foreach (var n in new[] { "bark_oak", "bark_pine", "bark_persimmon", "culm" }) Mat[n].SetFloat("_AOMin", .30f); Mat["bolt"].SetFloat("_AOMin", .55f); Mat["bolt"].SetVector("_Mul", new Vector4(1.5f, 1.45f, 1.4f, 1)); Mat["leaf_broad"].SetFloat("_AOMin", .26f);
            Get("sky", "YunJing/A2Sky"); foreach (var m in Mat.Values) EditorUtility.SetDirty(m); AssetDatabase.SaveAssets(); Debug.Log("A2B materials " + Mat.Count);
        }

        static void Meshes()
        {
            var tan = new HashSet<string>(); foreach (var k in JsonUtility.FromJson<JWorld>(File.ReadAllText(Src + "out/world.json")).kinds) if (Mat.TryGetValue(k.mat, out var mm) && mm.IsKeywordEnabled("_MAP_UV") && mm.IsKeywordEnabled("_NRM")) foreach (var l in k.lods) tan.Add(l);
            foreach (var pack in new[] { "flora", "ground", "lawn", "trees", "props", "walls", "terrain" })
            {
                var path = Root + "mesh_" + pack + ".asset"; AssetDatabase.DeleteAsset(path); var holder = ScriptableObject.CreateInstance<A1MeshPack>(); AssetDatabase.CreateAsset(holder, path); int n = 0; long tris = 0;
                using (var r = new BinaryReader(File.OpenRead(Src + "out/" + pack + ".a2m")))
                {
                    r.ReadBytes(4); int cnt = r.ReadInt32();
                    for (int i = 0; i < cnt; i++)
                    {
                        int nl = r.ReadInt32(), nv = r.ReadInt32(), ni = r.ReadInt32(); var name = System.Text.Encoding.UTF8.GetString(r.ReadBytes(nl)); var m = new Mesh { name = name, indexFormat = nv > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
                        m.vertices = Arr<Vector3>(r, nv, 12); m.normals = Arr<Vector3>(r, nv, 12); m.colors32 = Arr<Color32>(r, nv, 4); m.uv = Arr<Vector2>(r, nv, 8); m.SetIndices(Arr<int>(r, ni, 4), MeshTopology.Triangles, 0); m.RecalculateBounds(); if (tan.Contains(name)) m.RecalculateTangents(); m.UploadMeshData(false); AssetDatabase.AddObjectToAsset(m, path); M[name] = m; n++; tris += ni / 3;
                    }
                }
                AssetDatabase.SaveAssets(); Debug.Log($"A2B mesh {pack} {n} tris {tris}");
            }
        }
        static T2[] Arr<T2>(BinaryReader r, int n, int sz) where T2 : struct { var b = r.ReadBytes(n * sz); return System.Runtime.InteropServices.MemoryMarshal.Cast<byte, T2>(b).ToArray(); }
        static void LoadMeshes() { foreach (var p in new[] { "flora", "ground", "lawn", "trees", "props", "walls", "terrain" }) foreach (var o in AssetDatabase.LoadAllAssetsAtPath(Root + "mesh_" + p + ".asset")) if (o is Mesh m) M[m.name] = m; Debug.Log("A2B loaded meshes " + M.Count); }

        static void BuildScene()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); var root = new GameObject("A2_Road").transform; File.Copy(Src + "out/world.bytes", Root + "world.bytes", true); AssetDatabase.ImportAsset(Root + "world.bytes"); File.Copy(Src + "out/soil.bytes", Root + "soil.bytes", true); AssetDatabase.ImportAsset(Root + "soil.bytes");
            var w = JsonUtility.FromJson<JWorld>(File.ReadAllText(Src + "out/world.json")); var go = new GameObject("World"); go.transform.SetParent(root); go.SetActive(false); var W = go.AddComponent<A2World>(); W.data = AssetDatabase.LoadAssetAtPath<TextAsset>(Root + "world.bytes"); W.soil = AssetDatabase.LoadAssetAtPath<TextAsset>(Root + "soil.bytes"); var ks = new List<A2World.Kind>();
            foreach (var k in w.kinds) { if (!Mat.TryGetValue(k.mat, out var mt)) { Debug.LogError("A2B no material " + k.mat); mt = Mat["plain"]; } var ls = k.lods.Select(l => M[l]).ToArray(); var b = ls[0].bounds; ks.Add(new A2World.Kind { name = k.name, lods = ls, thr = k.thr, mat = mt, leafy = k.leafy, shadow = k.shadow, thin = k.thin == 1, maxrel = k.maxrel, size = k.size, radius = b.extents.magnitude, centre = b.center, start = k.start, count = k.count, tileStart = k.tileStart, tileCount = k.tileCount }); }
            W.kinds = ks.ToArray(); go.SetActive(true);
            var tj = JsonUtility.FromJson<JTiles>(File.ReadAllText(Src + "out/terrain_tiles.json")); var tr = new GameObject("Terrain").transform; tr.SetParent(root); var wr = new GameObject("Water").transform; wr.SetParent(root);
            foreach (var t in tj.tiles)
            {
                bool water = t.kind.StartsWith("water_"); var o = new GameObject(t.name); o.transform.SetParent(water ? wr : tr); var rs = new List<Renderer>(); for (int i = 0; i < t.lods.Length; i++) { var c = t.lods.Length == 1 ? o : new GameObject("L" + i); if (c != o) c.transform.SetParent(o.transform); c.AddComponent<MeshFilter>().sharedMesh = M[t.lods[i]]; var mr = c.AddComponent<MeshRenderer>(); mr.sharedMaterial = Mat[water ? t.kind : "ground"]; mr.shadowCastingMode = water || i > 1 ? ShadowCastingMode.Off : ShadowCastingMode.On; rs.Add(mr); }
                if (t.lods.Length == 3) { var lg = o.AddComponent<LODGroup>(); float a = t.kind == "road" ? .45f : .55f; lg.SetLODs(new[] { new LOD(a, new[] { rs[0] }), new LOD(a * .32f, new[] { rs[1] }), new LOD(.0005f, new[] { rs[2] }) }); lg.RecalculateBounds(); }
            }
            BuildLookIn(root); EditorSceneManager.SaveScene(scene, Scene); Debug.Log($"A2B scene kinds {ks.Count}");
        }
        static void BuildLookIn(Transform root)
        {
            var old = GameObject.Find("Look"); if (old) UnityEngine.Object.DestroyImmediate(old); var g = new GameObject("Look"); g.transform.SetParent(root); var l = g.AddComponent<Light>(); l.type = LightType.Directional; l.intensity = 2.2f; l.color = new Color(1, .80f, .58f); l.shadows = LightShadows.Soft; l.shadowStrength = 1; l.shadowBias = .04f; l.shadowNormalBias = .35f; g.AddComponent<UniversalAdditionalLightData>(); var k = g.AddComponent<A2Look>(); k.light1 = l; k.Apply(); RenderSettings.sun = l; RenderSettings.skybox = AssetDatabase.LoadAssetAtPath<Material>(Root + "Mat/sky.mat"); RenderSettings.ambientMode = AmbientMode.Trilight; RenderSettings.ambientSkyColor = new Color(.62f, .72f, .90f); RenderSettings.ambientEquatorColor = new Color(.60f, .62f, .66f); RenderSettings.ambientGroundColor = new Color(.38f, .33f, .22f); RenderSettings.fog = false;
        }
        static void BuildLook() { var s = EditorSceneManager.OpenScene(Scene); BuildLookIn(GameObject.Find("A2_Road").transform); EditorSceneManager.SaveScene(s); }

        // 碰撞：地面、路、房子道具（用簡化網格）、大石、樹幹（膠囊）、場景邊界
        public static void Colliders(Transform root)
        {
            var old = root.Find("Colliders"); if (old) UnityEngine.Object.DestroyImmediate(old.gameObject); var g = new GameObject("Colliders").transform; g.SetParent(root); int nm = 0, nt = 0;
            foreach (Transform t in root.Find("Terrain")) { var mf = t.childCount > 0 ? t.GetChild(t.name.StartsWith("rd_") ? 1 : 0).GetComponent<MeshFilter>() : t.GetComponent<MeshFilter>(); if (t.name == "far") continue; var o = new GameObject("c_" + t.name); o.transform.SetParent(g); o.AddComponent<MeshCollider>().sharedMesh = mf.sharedMesh; nm++; }
            var raw = File.ReadAllBytes(Root + "world.bytes"); var w = JsonUtility.FromJson<JWorld>(File.ReadAllText(Src + "out/world.json")); float F(int i) => BitConverter.ToSingle(raw, 12 + i * 4); if (M.Count == 0) LoadMeshes();
            foreach (var k in w.kinds)
            {
                bool mesh = k.collide == "mesh", trunk = k.collide == "trunk"; if (!mesh && !trunk) continue; if (k.name.Contains("cloth") || k.name.Contains("flag") || k.name.StartsWith("DK") || k.name.StartsWith("EG") || k.name.Contains("veg")) continue; float rad = k.name.StartsWith("bam") ? .85f : k.name.StartsWith("bolt") ? 1.05f : k.name.StartsWith("cfD") ? .16f : k.name.StartsWith("cf") ? .28f : k.name.StartsWith("pk4") ? .25f : .46f; if (k.name == "bolt_bark_oak") continue; var m = mesh ? M[k.lods[Mathf.Min(k.lods.Length - 1, k.pack == "flora" ? 2 : 1)]] : null;
                for (int i = 0; i < k.count; i++)
                {
                    int q = (k.start + i) * 12; var x = new Vector3(F(q), F(q + 4), F(q + 8)); var y = new Vector3(F(q + 1), F(q + 5), F(q + 9)); var z = new Vector3(F(q + 2), F(q + 6), F(q + 10)); var p = new Vector3(F(q + 3), F(q + 7), F(q + 11)); if (p.x < -245 || p.x > 185 || p.z < -485 || p.z > -105) continue; var o = new GameObject(k.name); o.transform.SetParent(g); o.transform.SetPositionAndRotation(p, Quaternion.LookRotation(z, y)); o.transform.localScale = new Vector3(x.magnitude, y.magnitude, z.magnitude);
                    if (mesh) { var c = o.AddComponent<MeshCollider>(); c.sharedMesh = m; nm++; } else { var c = o.AddComponent<CapsuleCollider>(); c.radius = rad; c.height = 5; c.center = Vector3.up * 2.2f; nt++; }
                }
            }
            foreach (var (c, s) in new[] { (new Vector3(-222, 0, -295), new Vector3(2, 80, 360)), (new Vector3(168, 0, -295), new Vector3(2, 80, 360)), (new Vector3(-27, 0, -468), new Vector3(400, 80, 2)), (new Vector3(-27, 0, -122), new Vector3(400, 80, 2)) }) { var o = new GameObject("edge"); o.transform.SetParent(g); o.transform.position = c; o.AddComponent<BoxCollider>().size = s; }
            Debug.Log($"A2B colliders mesh {nm} trunk {nt}");
        }
        public static void BuildGame()
        {
            PlayerSettings.enableFrameTimingStats = true;
            var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { "Assets/YunJing/Generated/A2/A2_HeroineTrial.unity" }, target = BuildTarget.StandaloneWindows64, locationPathName = "D:/chengtian/1-進行中/a2-play/A2Play.exe", options = BuildOptions.None }); Debug.Log($"A2B game {r.summary.result} {r.summary.totalSize / 1048576} MB errors {r.summary.totalErrors}"); if (r.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) EditorApplication.Exit(1);
        }

        static void Capture()
        {
            var args = Environment.GetCommandLineArgs(); int ai = Array.IndexOf(args, "-a2shots"); var only = ai >= 0 ? args[ai + 1].Split(',') : null; int si = Array.IndexOf(args, "-a2ss"); int ss = si >= 0 ? int.Parse(args[si + 1]) : 2;
            if (EditorSceneManager.GetActiveScene().path != Scene) EditorSceneManager.OpenScene(Scene); Directory.CreateDirectory(Cap); ShaderUtil.allowAsyncCompilation = false; var raw = File.ReadAllText(Src + "out/cams.json"); var cams = raw.Trim('[', ']').Split(new[] { "], [" }, StringSplitOptions.None); var cg = new GameObject("cam"); var cam = cg.AddComponent<Camera>(); var ud = cg.AddComponent<UniversalAdditionalCameraData>(); ud.requiresColorTexture = true; ud.requiresDepthTexture = true; ud.renderPostProcessing = false; cam.nearClipPlane = .08f; cam.farClipPlane = 2500; cam.clearFlags = CameraClearFlags.Skybox; const int Wd = 1536, Hd = 1024; int done = 0;
            foreach (var line in cams)
            {
                var v = line.Split(','); var name = v[0].Trim(' ', '"', '['); if (only != null && !only.Contains(name)) continue; float F(int i) => float.Parse(v[i].Trim(' ', ']'), System.Globalization.CultureInfo.InvariantCulture); var p = new Vector3(F(1), F(3), F(2)); var q = new Vector3(F(4), F(6), F(5)); cg.transform.position = p; cg.transform.rotation = Quaternion.LookRotation(q - p); cam.fieldOfView = 2 * Mathf.Atan(18f / F(7) * Hd / Wd) * Mathf.Rad2Deg;
                var big = new RenderTexture(Wd * ss, Hd * ss, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { filterMode = FilterMode.Bilinear }; cam.targetTexture = big; if (done == 0) for (int i = 0; i < 3; i++) cam.Render(); A2World.Stats = new System.Text.StringBuilder(); cam.Render(); File.WriteAllText(Cap + name + "_stats.txt", A2World.Stats.ToString()); A2World.Stats = null; var rt = new RenderTexture(Wd, Hd, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); Graphics.Blit(big, rt); RenderTexture.active = rt; var t = new Texture2D(Wd, Hd, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, Wd, Hd), 0, 0); t.Apply(); File.WriteAllBytes(Cap + name + ".png", t.EncodeToPNG()); RenderTexture.active = null; cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(t); rt.Release(); big.Release(); done++; Debug.Log($"A2B shot {name} tris {A2World.DrawnTris / 1000}k inst {A2World.DrawnInst}");
            }
            UnityEngine.Object.DestroyImmediate(cg); Debug.Log("A2B shots " + done);
        }
    }
}
