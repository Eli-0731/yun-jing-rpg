using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace YunJing.Editor
{
    // Unity check of C's 12/21 A2 official-road pieces (art/exports/a2-official-road-c/<asset>/, Eli-0731), made from the QN interiors check
    // (qingxi-interiors-c/unity/QNVerify.cs). It does not change apps/game: run_unity_check.sh copies this file in for one batch run and
    // removes it with the temporary model copies.
    // Per asset: imports the FBX and its baked textures, builds one URP Lit per material slot (slot M_<prefix> -> <prefix>_Albedo / _Normal /
    // _MaskURP = R metal, G AO, A smoothness), compares with model_info.json (size within 2 cm, lowest point at z = 0, triangles per LOD,
    // objects per LOD, materials), checks each atlas is 2048 (everything here is larger than a person unless Small says so), adds the LOD
    // group and the MeshCollider from <asset>_Collision and tests it with rays (Walk below: where one must stand, be stopped or get through),
    // and renders review shots with a 1.75 m figure.
    //   Unity -batchmode -quit -projectPath apps/game -executeMethod YunJing.Editor.GDVerify.Run -logFile <log>
    // Output: art/previews/a2-official-road-c/unity/*.png and report.txt; the run fails when a check fails.
    public static class GDVerify
    {
        const string Root = "Assets/YunJing/Models/GDC";   // temporary copy, removed by the run script
        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", ".."));
        static string Exports => Path.Combine(Repo, "art/exports/a2-official-road-c");
        static string Out => Path.Combine(Repo, "art/previews/a2-official-road-c/unity");
        static readonly List<string> Report = new List<string>();
        static int failures;

        static readonly string[] Small = { };              // prefixes of things smaller than a person: 1024
        static int ExpectedSize(string prefix) => Small.Any(prefix.StartsWith) ? 1024 : 2048;

        // rays against the collider, in Unity axes (x right, y up, front = -Z): from, direction, what has to happen (height hit, or NaN = free)
        class Ray3 { public string what; public Vector3 from, dir; public float at, len; }
        static Ray3 R(string what, float x, float y, float z, Vector3 dir, float at, float len = 20) => new Ray3 { what = what, from = new Vector3(x, y, z), dir = dir, at = at, len = len };
        static readonly Dictionary<string, Ray3[]> Walk = new Dictionary<string, Ray3[]>
        {
            { "GD22_TeaPavilion", new[] {
                R("the middle of the floor carries a player at y = 0.25", 0, 1.5f, 0, Vector3.down, .25f), R("the step in front is 0.125 high", 0, 1f, -2.7f, Vector3.down, .125f),
                R("one walks in at the front and out at the back (y = 1.0)", 0, 1f, -6, Vector3.forward, float.NaN, 12), R("nothing overhead up to 2.7 m", 0, .3f, 0, Vector3.up, float.NaN, 2.45f),
                R("a post stops the player (x = -2.5)", -2.5f, 1.2f, -6, Vector3.forward, -2.12f), R("the bench can be sat on at y = 0.705", 2.24f, 2f, 0, Vector3.down, .705f),
                R("the roof is solid from above", 1.5f, 8f, 1.5f, Vector3.down, 3.55f) } },
            { "GD02_ForkSignpost", new[] { R("the post stops the player", 0, 1f, -3, Vector3.forward, -.085f), R("one walks past under the boards", .45f, 1f, -3, Vector3.forward, float.NaN, 6), R("the stones are no step: 0.10 high", .15f, 1f, .13f, Vector3.down, .10f) } },
            { "GD06a_Paving_Whole", new[] { R("the slabs carry the player at y = 0.03", 0, 1f, 0, Vector3.down, .030f), R("nothing to trip over above 0.06", 0, .06f, -4, Vector3.forward, float.NaN, 8), R("the road beside it is free", 1.2f, 1f, 0, Vector3.down, float.NaN, 3) } },
            { "GD06b_Paving_Remains", new[] { R("a slab that is left carries the player at y = 0.034", -.44f, 1f, -.59f, Vector3.down, .034f), R("between the slabs one stands on the road itself", 0, 1f, .15f, Vector3.down, float.NaN, 3), R("nothing to trip over above 0.06", -.44f, .06f, -4, Vector3.forward, float.NaN, 8) } },
            { "GD06c_Paving_Crushed", new[] { R("the slabs carry the player at y = 0.02", 0, 1f, 0, Vector3.down, .020f), R("so do the wheel tracks", .445f, 1f, .3f, Vector3.down, .020f), R("nothing to trip over above 0.06", 0, .06f, -4, Vector3.forward, float.NaN, 8) } },
            { "GD08_NoticeBoard", new[] { R("a post stops the player", -.72f, .5f, -3, Vector3.forward, -.075f), R("the board stops the player", 0, 1.4f, -3, Vector3.forward, -.05f), R("the roof is solid from above", 0, 4f, .2f, Vector3.down, 2.40f), R("nothing below the board", 0, .4f, -3, Vector3.forward, float.NaN, 6) } },
            { "GD23_TerraceFarmhouse", new[] {
                R("the front wall stops the player", -2.4f, 1.3f, -6, Vector3.forward, -1.0f), R("the door is shut (y = 1.0)", 1.4f, 1f, -6, Vector3.forward, -1.0f), R("the back wall stops the player", 0, 1f, 6, Vector3.back, 2.2f),
                R("a porch post stops the player", .1f, 1f, -6, Vector3.forward, -2.2f), R("a drying rack stops the player", -1.46f, .4f, -6, Vector3.forward, -1.94f),
                R("one walks along the porch past the door", .3f, 1f, -1.75f, Vector3.right, float.NaN, 6), R("the step at the door is 0.14 high", 1.4f, 1f, -1.3f, Vector3.down, .14f),
                R("the vat's stone is 0.13 high", 3.57f, 1f, -1.6f, Vector3.down, .13f), R("the eave is 2.30 up, over anyone's head", 1.4f, .3f, -1.7f, Vector3.up, 2.30f), R("the roof is solid from above", 0, 8f, .15f, Vector3.down, 4.20f) } },
            { "GD30_TeaStall", new[] {
                R("the counter stops the player", -.2f, .5f, -4, Vector3.forward, -.902f), R("bowls stand on the counter at y = 0.92", -.2f, 1.7f, -.55f, Vector3.down, .92f),
                R("the shelves behind it are solid", -.2f, 1.2f, -4, Vector3.forward, .406f), R("the keeper walks between counter and shelves", -4, 1f, .1f, Vector3.right, float.NaN, 8),
                R("a bamboo pole stops the player (left)", -1.374f, 1.2f, -4, Vector3.forward, -.908f), R("the banner pole stops the player", .9465f, 1.6f, -.15f, Vector3.back, -.274f),
                R("the cloth is no ceiling for the player", -.2f, 1.0f, .1f, Vector3.up, float.NaN, 3), R("one walks past on the right", 1.25f, 1f, -4, Vector3.forward, float.NaN, 8) } },
            { "GD34a_LampPost_Straight", new[] { R("the post stops the player", 0, 1f, -3, Vector3.forward, -.085f), R("one walks under the arm (left)", -.45f, 1f, -3, Vector3.forward, float.NaN, 6), R("one walks past (right)", .45f, 1f, -3, Vector3.forward, float.NaN, 6) } },
            { "GD34b_LampPost_Leaning", new[] { R("the trunk stops the player", 0, 1.5f, -3, Vector3.forward, -.095f), R("one walks under the arm (left)", -.5f, 1f, -3, Vector3.forward, float.NaN, 6), R("one walks past (right)", .45f, 1f, -3, Vector3.forward, float.NaN, 6) } },
            { "GD39_FishingGear", new[] {
                R("the stool stops the player", -1.04f, .15f, -3, Vector3.forward, -.11f), R("one sits on the stool at y = 0.235", -1.04f, 1f, 0, Vector3.down, .235f), R("the creel stops the player", -.59f, .2f, -3, Vector3.forward, -.125f),
                R("the wedge stones are 0.135 high", -.2f, 1f, .1f, Vector3.down, .135f), R("the rod is no wall: one walks under it", .6f, .5f, -3, Vector3.forward, float.NaN, 6), R("one walks past in front", -4, 1f, -.5f, Vector3.right, float.NaN, 8) } },
        };

        [Serializable] class Budget { public int triangles, objects, materials; }
        [Serializable] class Budgets { public Budget LOD0, LOD1, LOD2; public Budget[] All => new[] { LOD0, LOD1, LOD2 }; }
        [Serializable] class Sockets { public float[] Socket_Lantern, Socket_WaterVat, Socket_TeaStove, Socket_LineTip; }   // Blender metres: x, y, z
        [Serializable] class Info { public string asset, version; public float[] dimensions_m, bounds_min_m; public Budgets budget_per_lod; public Sockets sockets; public bool collision, double_sided; }

        static string[] Dirs => Directory.GetFiles(Exports, "model_info.json", SearchOption.AllDirectories).Select(Path.GetDirectoryName).OrderBy(d => d).ToArray();
        static string Id(string dir) => Path.GetFileName(dir);
        static Info InfoOf(string dir) => JsonUtility.FromJson<Info>(File.ReadAllText(Path.Combine(dir, "model_info.json")));
        static string Fbx(string dir) => $"{Root}/{Id(dir)}/{Path.GetFileName(Directory.GetFiles(dir, "*.fbx").Single())}";
        static IEnumerable<string> Pngs(string dir) => Directory.GetFiles(dir, "*.png", SearchOption.AllDirectories).Where(f => !f.Contains(".fbm"));

        public static void Run()
        {
            Report.Clear(); failures = 0; Directory.CreateDirectory(Out);
            QingxiUrpUpgrade.EnsurePipeline(); SceneShadows();
            foreach (var d in Dirs) Copy(d);
            AssetDatabase.Refresh();
            foreach (var d in Dirs) Configure(d);
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
            Report.Add($"Unity {Application.unityVersion}, pipeline {GraphicsSettings.currentRenderPipeline?.name ?? "built-in"}");
            foreach (var d in Dirs) Inspect(d);
            Shots();
            File.WriteAllLines(Path.Combine(Out, "report.txt"), Report);
            foreach (var line in Report) Debug.Log("GDC " + line);
            if (failures > 0) throw new Exception($"GDC_VERIFY {failures} check(s) failed, see {Out}/report.txt");
            Debug.Log($"GDC_VERIFY_DONE all checks passed, output {Out}");
        }

        // the shadows the A1 / A2 scenes use (A1SceneBuilder.SetupRendering): with one coarse cascade any roof leaks light at its board laps
        static void SceneShadows()
        {
            var so = new SerializedObject(GraphicsSettings.currentRenderPipeline);
            so.FindProperty("m_ShadowDistance").floatValue = 250; so.FindProperty("m_ShadowCascadeCount").intValue = 4; so.FindProperty("m_MainLightShadowmapResolution").intValue = 4096;
            so.FindProperty("m_Cascade4Split").vector3Value = new Vector3(.04f, .14f, .4f);
            so.FindProperty("m_SoftShadowsSupported").boolValue = true; so.FindProperty("m_SoftShadowQuality").intValue = 3;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        static void Check(bool ok, string line) { Report.Add((ok ? "PASS " : "FAIL ") + line); if (!ok) failures++; }

        static void Copy(string dir)
        {
            var dst = Path.Combine(Repo, "apps", "game", Root, Id(dir), "Textures");
            Directory.CreateDirectory(dst);
            foreach (var file in Directory.GetFiles(dir, "*.fbx").Concat(Pngs(dir)))
            {
                if (new FileInfo(file).Length < 1024 && File.ReadAllText(file).StartsWith("version https://git-lfs"))
                    throw new InvalidOperationException("Git LFS pointer instead of asset; run git lfs pull: " + file);
                var to = file.EndsWith(".fbx") ? Path.Combine(Path.GetDirectoryName(dst), Path.GetFileName(file)) : Path.Combine(dst, Path.GetFileName(file));
                File.Copy(file, to, true);
            }
        }

        static void Configure(string dir)
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(Fbx(dir));
            importer.bakeAxisConversion = true; importer.isReadable = true;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;   // keeps the slot names to map onto
            importer.materialLocation = ModelImporterMaterialLocation.InPrefab;
            importer.importAnimation = false; importer.importCameras = false; importer.importLights = false; importer.addCollider = false;
            importer.importNormals = ModelImporterNormals.Import;
            importer.SaveAndReimport();
            foreach (var tex in Directory.GetFiles(Path.Combine(Repo, "apps", "game", Root, Id(dir), "Textures"), "*.png"))
            {
                var path = $"{Root}/{Id(dir)}/Textures/{Path.GetFileName(tex)}";
                var ti = (TextureImporter)AssetImporter.GetAtPath(path);
                bool normal = path.EndsWith("_Normal.png");
                bool data = path.EndsWith("_MaskURP.png") || path.EndsWith("_ORM.png");
                ti.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                ti.sRGBTexture = !normal && !data; ti.maxTextureSize = 4096; ti.mipmapEnabled = true; ti.anisoLevel = 8; ti.wrapMode = TextureWrapMode.Clamp;
                ti.SaveAndReimport();
            }
        }

        static Texture2D Tex(string id, string file) => AssetDatabase.LoadAssetAtPath<Texture2D>($"{Root}/{id}/Textures/{file}");

        static readonly Dictionary<string, Material> Mats = new Dictionary<string, Material>();
        static Material Mat(string id, string slot)   // slot: the FBX material name, M_<prefix>
        {
            var p = slot.StartsWith("M_") ? slot.Substring(2) : slot; var key = id + "/" + p;
            if (Mats.TryGetValue(key, out var m0)) return m0;
            var path = $"{Root}/{id}_{p}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null) { mat = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(mat, path); }
            var mask = Tex(id, p + "_MaskURP.png");
            mat.SetTexture("_BaseMap", Tex(id, p + "_Albedo.png")); mat.SetTexture("_BumpMap", Tex(id, p + "_Normal.png"));
            mat.SetTexture("_MetallicGlossMap", mask); mat.SetTexture("_OcclusionMap", mask); mat.EnableKeyword("_OCCLUSIONMAP");
            mat.SetColor("_BaseColor", Color.white); mat.EnableKeyword("_NORMALMAP"); mat.EnableKeyword("_METALLICSPECGLOSSMAP"); mat.SetFloat("_Smoothness", 1);
            mat.name = p; EditorUtility.SetDirty(mat); Mats[key] = mat; return mat;
        }

        static GameObject Place(string dir, Vector3 at)
        {
            var id = Id(dir);
            var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Fbx(dir)));
            PrefabUtility.UnpackPrefabInstance(go, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            go.transform.SetPositionAndRotation(at, Quaternion.identity);
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                if (r.name.EndsWith("_Collision")) { r.enabled = false; continue; }
                r.sharedMaterials = r.sharedMaterials.Select(m => Mat(id, (m != null ? m.name : "").Split(' ')[0])).ToArray();
            }
            if (InfoOf(dir).double_sided)   // single-sided leaves and blades (model_info "double_sided"): render both faces
                foreach (var m in go.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials).Distinct())
                { m.SetFloat("_Cull", (float)CullMode.Off); m.doubleSidedGI = true; EditorUtility.SetDirty(m); }
            var cut = new[] { .1f, .035f, .006f };
            var group = go.GetComponent<LODGroup>() ?? go.AddComponent<LODGroup>();
            group.SetLODs(Enumerable.Range(0, 3).Select(i => new LOD(cut[i], go.GetComponentsInChildren<Renderer>(true).Where(r => r.name.EndsWith("_LOD" + i)).ToArray())).ToArray());
            foreach (var col in go.GetComponentsInChildren<MeshFilter>(true).Where(m => m.name.EndsWith("_Collision")))
                col.gameObject.AddComponent<MeshCollider>().sharedMesh = col.sharedMesh;
            return go;
        }

        static Renderer[] Level(GameObject go, int i) => go.GetComponentsInChildren<Renderer>(true).Where(r => r.name.EndsWith("_LOD" + i)).ToArray();
        static int Tris(IEnumerable<Renderer> rs) => rs.Sum(r => { var m = r.GetComponent<MeshFilter>().sharedMesh; return Enumerable.Range(0, m.subMeshCount).Sum(s => (int)m.GetIndexCount(s)) / 3; });
        static Bounds Box(IEnumerable<Renderer> rs) { var a = rs.ToArray(); var b = a[0].bounds; foreach (var r in a) b.Encapsulate(r.bounds); return b; }

        static void Inspect(string dir)
        {
            var id = Id(dir); var info = InfoOf(dir); var go = Place(dir, Vector3.zero);
            var b = Box(Level(go, 0)); var d = info.dimensions_m;
            Check(Mathf.Abs(b.size.x - d[0]) <= .02f && Mathf.Abs(b.size.z - d[1]) <= .02f && Mathf.Abs(b.size.y - d[2]) <= .02f,
                $"{id}: imported size {b.size.x:0.000} x {b.size.z:0.000} x {b.size.y:0.000} m matches model_info {d[0]} x {d[1]} x {d[2]} within 2 cm");
            // 12-16: compare with model_info's own lowest point - 0 for every piece except a room's half-buried floor grit
            var z0 = info.bounds_min_m != null && info.bounds_min_m.Length > 2 ? info.bounds_min_m[2] : 0f;
            Check(Mathf.Abs(b.min.y - z0) < .005f, $"{id}: lowest point at y = {b.min.y:0.000} (model_info {z0:0.000}; origin on the floor)");
            var lv = info.budget_per_lod.All; var tris = Enumerable.Range(0, 3).Select(i => Tris(Level(go, i))).ToArray();
            Check(Enumerable.Range(0, 3).All(i => Mathf.Abs(tris[i] - lv[i].triangles) <= lv[i].triangles * .01f),
                $"{id}: triangles LOD0/1/2 = {tris[0]} / {tris[1]} / {tris[2]} ({100f * tris[1] / tris[0]:0}% / {100f * tris[2] / tris[0]:0}%), model_info {lv[0].triangles} / {lv[1].triangles} / {lv[2].triangles}");
            var objs = Enumerable.Range(0, 3).Select(i => Level(go, i).Length).ToArray();
            Check(Enumerable.Range(0, 3).All(i => objs[i] == lv[i].objects), $"{id}: objects per LOD {string.Join(" / ", objs)} (model_info {string.Join(" / ", lv.Select(l => l.objects))})");
            var mats = Level(go, 0).SelectMany(r => r.sharedMaterials).Distinct().ToArray();
            Check(mats.Length == lv[0].materials && mats.All(m => m.GetTexture("_BaseMap") != null && m.GetTexture("_BumpMap") != null && m.GetTexture("_MetallicGlossMap") != null),
                $"{id}: {mats.Length} URP Lit materials ({string.Join(", ", mats.Select(m => m.name))}), every one with base, normal and mask maps");
            int Src(Texture t) { ((TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(t))).GetSourceTextureWidthAndHeight(out var w, out var h); return Mathf.Min(w, h); }
            Check(mats.All(m => Src(m.GetTexture("_BaseMap")) == ExpectedSize(m.name)),
                $"{id}: baked atlases {string.Join(", ", mats.Select(m => $"{m.name} {Src(m.GetTexture("_BaseMap"))}"))} (2048 for pieces larger than a person, 1024 for the rest)");
            if (info.double_sided)
                Check(mats.All(m => m.GetFloat("_Cull") == (float)CullMode.Off), $"{id}: material renders both faces (Cull Off), as model_info double_sided asks");
            var col = go.GetComponentsInChildren<MeshCollider>(true).FirstOrDefault();
            if (!info.collision)   // hung herbs and the roof frame: model_info says they never block the way
                Check(col == null, $"{id}: no collision, as model_info says (never in the way)");
            else
            {
                Check(col != null && col.sharedMesh.triangles.Length > 0, $"{id}: {id}_Collision imported as a MeshCollider ({(col ? col.sharedMesh.triangles.Length / 3 : 0)} triangles)");
                if (col != null)
                {
                    Physics.SyncTransforms();
                    foreach (var w in Walk.TryGetValue(id, out var rays) ? rays : new Ray3[0])
                    {
                        bool any = Physics.Raycast(w.from, w.dir, out var hit, w.len) && hit.collider == col;
                        float got = any ? (w.dir.y != 0 ? hit.point.y : hit.point.z) : float.NaN;
                        Check(float.IsNaN(w.at) ? !any : any && Mathf.Abs(got - w.at) < .03f, $"{id}: {w.what} (ray hit {(any ? got.ToString("0.000") : "nothing")})");
                    }
                }
            }
            foreach (var (socket, at) in new[] { ("Socket_Lantern", info.sockets?.Socket_Lantern), ("Socket_WaterVat", info.sockets?.Socket_WaterVat), ("Socket_TeaStove", info.sockets?.Socket_TeaStove), ("Socket_LineTip", info.sockets?.Socket_LineTip) })
            {
                if (at == null || at.Length != 3) continue;
                var s = go.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == socket);
                Check(s != null && (s.position - new Vector3(at[0], at[2], at[1])).magnitude < .005f && Quaternion.Angle(s.rotation, Quaternion.identity) < .5f && (s.lossyScale - Vector3.one).magnitude < .01f,
                    $"{id}: {socket} at {(s ? s.position.ToString("0.000") : "nowhere")}, turned {(s ? Quaternion.Angle(s.rotation, Quaternion.identity) : -1):0.0} degrees, scale {(s ? s.lossyScale.ToString("0.00") : "-")} (model_info x {at[0]}, height {at[2]})");
            }
            UnityEngine.Object.DestroyImmediate(go);
        }

        // eye-height shots: name, camera, target, vertical field of view
        static readonly Dictionary<string, (string, Vector3, Vector3, float)[]> Eye = new Dictionary<string, (string, Vector3, Vector3, float)[]>
        {
            { "GD22_TeaPavilion", new[] {
                ("eye-road", new Vector3(-6.2f, 1.6f, -8.2f), new Vector3(-.2f, 1.9f, 0), 42f), ("eye-inside", new Vector3(0, 1.65f, -2.3f), new Vector3(.1f, 1.55f, 2f), 62f),
                ("eye-foot", new Vector3(-3.6f, 1.45f, -3.7f), new Vector3(-2.4f, .4f, -1.9f), 34f), ("eye-under", new Vector3(.6f, 1.65f, -1.7f), new Vector3(-.5f, 3.7f, .9f), 60f) } },
            { "GD02_ForkSignpost", new[] { ("eye-road", new Vector3(-1.9f, 1.62f, -3.4f), new Vector3(.02f, 1.35f, 0), 48f), ("eye-boards", new Vector3(-.55f, 1.72f, -1.75f), new Vector3(0, 2.12f, 0), 34f), ("eye-foot", new Vector3(-.75f, .85f, -1.05f), new Vector3(0, .13f, 0), 38f) } },
            { "GD06a_Paving_Whole", new[] { ("eye-road", new Vector3(.2f, 1.6f, -4.1f), new Vector3(0, 0, .15f), 46f), ("eye-walk", new Vector3(0, 1.6f, -2.2f), new Vector3(0, 0, -.35f), 52f), ("eye-side", new Vector3(2.7f, 1.2f, -1.4f), new Vector3(0, 0, .05f), 44f), ("eye-near", new Vector3(.42f, .55f, -.98f), new Vector3(.1f, .01f, -.4f), 42f) } },
            { "GD06b_Paving_Remains", new[] { ("eye-road", new Vector3(.2f, 1.6f, -4.1f), new Vector3(0, 0, .15f), 46f), ("eye-walk", new Vector3(0, 1.6f, -2.2f), new Vector3(0, 0, -.35f), 52f), ("eye-side", new Vector3(2.7f, 1.2f, -1.4f), new Vector3(0, 0, .05f), 44f), ("eye-near", new Vector3(.36f, .62f, -1.66f), new Vector3(.3f, .01f, -.88f), 42f) } },
            { "GD06c_Paving_Crushed", new[] { ("eye-road", new Vector3(.2f, 1.6f, -4.1f), new Vector3(0, 0, .15f), 46f), ("eye-walk", new Vector3(0, 1.6f, -2.2f), new Vector3(0, 0, -.35f), 52f), ("eye-side", new Vector3(2.7f, 1.2f, -1.4f), new Vector3(0, 0, .05f), 44f), ("eye-near", new Vector3(-.44f, .45f, -1.98f), new Vector3(-.44f, 0, -.35f), 42f) } },
            { "GD08_NoticeBoard", new[] { ("eye-road", new Vector3(-1.7f, 1.62f, -2.9f), new Vector3(.02f, 1.3f, 0), 50f), ("eye-papers", new Vector3(-.35f, 1.62f, -1.55f), new Vector3(-.03f, 1.4f, 0), 42f), ("eye-eave", new Vector3(-1.35f, 1.62f, -1.05f), new Vector3(-.62f, 2.03f, 0), 38f), ("eye-foot", new Vector3(-1.45f, .8f, -1.05f), new Vector3(-.72f, .12f, 0), 38f) } },
            { "GD23_TerraceFarmhouse", new[] {
                ("eye-road", new Vector3(-6.6f, 1.6f, -8.4f), new Vector3(-.1f, 1.95f, 0), 44f), ("eye-front", new Vector3(1.6f, 1.6f, -9.6f), new Vector3(0, 1.95f, 0), 46f), ("eye-back", new Vector3(5.6f, 1.6f, 7.6f), new Vector3(0, 1.95f, .4f), 46f),
                ("eye-porch", new Vector3(2.7f, 1.6f, -3.9f), new Vector3(-.2f, 1.35f, -1.1f), 56f), ("eye-wall", new Vector3(-1.0f, 1.55f, -3.3f), new Vector3(-1.7f, 1.2f, -1f), 50f), ("eye-eave", new Vector3(-5.0f, 1.62f, -4.0f), new Vector3(-3.2f, 2.45f, -2f), 40f),
                ("eye-under", new Vector3(-.6f, 1.6f, -2.0f), new Vector3(1.3f, 2.5f, -1.4f), 62f), ("eye-corner", new Vector3(5.4f, 1.6f, -3.6f), new Vector3(3.4f, .75f, -1.2f), 42f) } },
            { "GD30_TeaStall", new[] {
                ("eye-road", new Vector3(-3.0f, 1.6f, -4.6f), new Vector3(.02f, 1.3f, 0), 42f), ("eye-guest", new Vector3(-.25f, 1.6f, -2.3f), new Vector3(-.2f, 1.35f, 0), 62f), ("eye-valance", new Vector3(-1.0f, 1.62f, -2.0f), new Vector3(-.6f, 1.93f, -.88f), 40f),
                ("eye-under", new Vector3(.1f, 1.6f, .1f), new Vector3(-.7f, 2.12f, -.5f), 62f), ("eye-counter", new Vector3(-2.1f, 1.5f, -1.9f), new Vector3(-1.2f, .8f, -.75f), 40f), ("eye-foot", new Vector3(-1.2f, 1.0f, -2.3f), new Vector3(-1.0f, .18f, -.85f), 36f),
                ("eye-flag", new Vector3(.9f, 1.62f, -2.4f), new Vector3(1.1f, 2.25f, -.33f), 40f), ("eye-flagnear", new Vector3(1.12f, 1.68f, -1.60f), new Vector3(1.22f, 2.18f, -.34f), 44f), ("eye-flagback", new Vector3(1.95f, 1.62f, 1.75f), new Vector3(1.16f, 2.20f, -.34f), 34f), ("eye-back", new Vector3(2.6f, 1.6f, 3.9f), new Vector3(0, 1.35f, 0), 46f), ("eye-rack", new Vector3(-.7f, 1.6f, -.75f), new Vector3(-1.1f, 1.3f, .7f), 56f) } },
            { "GD34a_LampPost_Straight", new[] { ("eye-road", new Vector3(-2f, 1.62f, -3.7f), new Vector3(-.15f, 1.55f, 0), 50f), ("eye-arm", new Vector3(-.95f, 1.75f, -1.55f), new Vector3(-.2f, 2.6f, 0), 36f), ("eye-foot", new Vector3(-.75f, .85f, -1.05f), new Vector3(0, .13f, 0), 38f) } },
            { "GD34b_LampPost_Leaning", new[] { ("eye-road", new Vector3(-2f, 1.62f, -3.7f), new Vector3(-.15f, 1.55f, 0), 50f), ("eye-arm", new Vector3(-.95f, 1.75f, -1.55f), new Vector3(-.15f, 2.58f, 0), 36f), ("eye-foot", new Vector3(-.85f, .95f, -1.15f), new Vector3(-.07f, .16f, 0), 38f) } },
            { "GD39_FishingGear", new[] { ("eye-group", new Vector3(-1.35f, 1.62f, -2.75f), new Vector3(-.02f, .56f, 0), 50f), ("eye-creel", new Vector3(-.88f, .72f, -.98f), new Vector3(-.60f, .16f, 0), 36f), ("eye-wedge", new Vector3(-.05f, .72f, -1.05f), new Vector3(-.18f, .16f, 0), 40f) } },
        };

        static Camera cam; static RenderTexture target; static Material groundMat, rulerMat;
        static readonly Color Grey = new Color(.40f, .38f, .33f), RoadSoil = new Color(.45f, .375f, .28f);   // RoadSoil: the mean of the paving's own soil texture

        static void Shots()
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
            var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.shadows = LightShadows.Soft;
            sun.transform.rotation = Quaternion.Euler(34, -40, 0); sun.color = new Color(1, .86f, .66f); sun.intensity = 1.7f;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(.52f, .60f, .74f); RenderSettings.ambientEquatorColor = new Color(.50f, .50f, .48f); RenderSettings.ambientGroundColor = new Color(.30f, .27f, .22f);
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.transform.localScale = Vector3.one * 8;
            groundMat = Flat("ground", Grey); ground.GetComponent<Renderer>().sharedMaterial = groundMat;
            rulerMat = Flat("ruler", new Color(.30f, .42f, .55f));
            cam = new GameObject("Review Camera").AddComponent<Camera>(); cam.nearClipPlane = .02f; cam.farClipPlane = 300;
            UnityEngine.Rendering.Universal.CameraExtensions.GetUniversalAdditionalCameraData(cam).renderPostProcessing = true;
            target = new RenderTexture(1280, 960, 24) { antiAliasing = 4 }; cam.targetTexture = target;
            cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.62f, .72f, .86f);
            var front = Vector3.back; var side = Vector3.right; var tq = (front - side).normalized + Vector3.up * .45f;
            foreach (var dir in Dirs)
            {
                var id = Id(dir); var go = Place(dir, Vector3.zero); var b = Box(Level(go, 0));
                var ruler = Ruler(new Vector3(b.max.x + .5f, 0, b.min.z + .2f));
                var all = b; all.Encapsulate(ruler.GetComponent<Renderer>().bounds);
                var flat = b.max.y < .3f;                                    // paving: seen from above, lying in soil instead of on grey
                groundMat.color = flat ? RoadSoil : Grey;
                foreach (var (view, v) in new[] { ("front", front), ("side", side), ("back", -front), ("threequarter", tq) })
                    Frame($"{id}/{id}-{view}", all, flat && view != "threequarter" ? v + Vector3.up * .55f : v);
                UnityEngine.Object.DestroyImmediate(ruler);
                Frame($"{id}/{id}-closeup", new Bounds(b.center + Vector3.up * b.extents.y * .5f, b.size * .35f), tq);
                for (int i = 0; i < 3; i++) { go.GetComponent<LODGroup>().ForceLOD(i); Frame($"{id}/{id}-lod{i}", b, tq); }
                go.GetComponent<LODGroup>().ForceLOD(0);
                foreach (var e in Eye.TryGetValue(id, out var eyes) ? eyes : new (string, Vector3, Vector3, float)[0]) Shot($"{id}/{id}-{e.Item1}", e.Item2, e.Item3, e.Item4);
                go.GetComponent<LODGroup>().ForceLOD(-1);
                UnityEngine.Object.DestroyImmediate(go);
            }
            Report.Add("INFO renders written to art/previews/a2-official-road-c/unity");
        }

        static GameObject Ruler(Vector3 at)
        {
            var r = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            UnityEngine.Object.DestroyImmediate(r.GetComponent<Collider>());
            r.transform.position = at + Vector3.up * .875f; r.transform.localScale = new Vector3(.42f, .875f, .42f);
            r.GetComponent<Renderer>().sharedMaterial = rulerMat; return r;
        }

        static void Frame(string file, Bounds b, Vector3 dir, float pad = 1.15f)
        {
            float radius = b.extents.magnitude * pad; float dist = radius / Mathf.Sin(15 * Mathf.Deg2Rad);
            Shot(file, b.center + dir.normalized * dist, b.center, 30);
        }

        static void Shot(string file, Vector3 from, Vector3 at, float fov)
        {
            cam.fieldOfView = fov; cam.transform.position = from; cam.transform.LookAt(at); cam.Render();
            RenderTexture.active = target;
            var image = new Texture2D(target.width, target.height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0); image.Apply();
            var path = Path.Combine(Out, file + ".png"); Directory.CreateDirectory(Path.GetDirectoryName(path));
            File.WriteAllBytes(path, image.EncodeToPNG());
            RenderTexture.active = null; UnityEngine.Object.DestroyImmediate(image);
        }

        static Material Flat(string name, Color color)
        {
            var path = $"{Root}/{name}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null) { mat = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(mat, path); }
            mat.SetColor("_BaseColor", color); mat.SetFloat("_Smoothness", .1f); return mat;
        }
    }
}
