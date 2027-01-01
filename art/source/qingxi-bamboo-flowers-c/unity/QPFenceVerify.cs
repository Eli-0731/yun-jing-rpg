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
    // Unity check of C's training-ground fence (QP06a, art/exports/qingxi-bamboo-flowers-c/QP06a/<asset>/, Eli-0731), made from
    // QPPostVerify.cs: same checks, only the QP06a folder, plus the pieces set up as a fence (layout.txt, written by qp06a.py layout).
    // It does not change apps/game: run_unity_check_qp06a.sh copies this file in for one batch run and removes it with the model copies.
    // Output: art/previews/qingxi-bamboo-flowers-c/QP06a/unity/*.png and report.txt; the run fails when a check fails.
    public static class QPFenceVerify
    {
        const string Root = "Assets/YunJing/Models/QPF";   // temporary copy, removed by the run script
        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", ".."));
        static string Exports => Path.Combine(Repo, "art/exports/qingxi-bamboo-flowers-c/QP06a");
        static string Out => Path.Combine(Repo, "art/previews/qingxi-bamboo-flowers-c/QP06a/unity");
        static readonly List<string> Report = new List<string>();
        static int failures;

        // atlas side: each group of pieces shares one 2048 atlas and one material (qp06a.GROUPS)
        static int ExpectedSize(string prefix) => new[] { "QP06a_PostsAB", "QP06a_PostsCD", "QP06a_RailsAB", "QP06a_RailCorner", "QP06a_Gate" }.Contains(prefix) ? 2048 : -1;

        [Serializable] class Budget { public int triangles, objects, materials; }
        [Serializable] class Budgets { public Budget LOD0, LOD1, LOD2; public Budget[] All => new[] { LOD0, LOD1, LOD2 }; }
        [Serializable] class Info { public string asset, version; public float[] dimensions_m, bounds_min_m; public Budgets budget_per_lod; public bool collision, double_sided, wind, off_the_ground; public float earth_below_ground_m; }

        static string[] Dirs => Directory.GetFiles(Exports, "model_info.json", SearchOption.AllDirectories).Select(Path.GetDirectoryName).OrderBy(d => d).ToArray();
        static string Id(string dir) => Path.GetFileName(dir);
        static Info InfoOf(string dir) => JsonUtility.FromJson<Info>(File.ReadAllText(Path.Combine(dir, "model_info.json")));
        static string Fbx(string dir) => $"{Root}/{Id(dir)}/{Path.GetFileName(Directory.GetFiles(dir, "*.fbx").Single())}";
        static IEnumerable<string> Pngs(string dir) => Directory.GetFiles(dir, "*.png", SearchOption.AllDirectories).Where(f => !f.Contains(".fbm"));

        public static void Run()
        {
            Report.Clear(); failures = 0; Directory.CreateDirectory(Out);
            QingxiUrpUpgrade.EnsurePipeline();
            foreach (var d in Dirs) Copy(d);
            AssetDatabase.Refresh();
            foreach (var d in Dirs) Configure(d);
            ConfigureTextures();
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
            Report.Add($"Unity {Application.unityVersion}, pipeline {GraphicsSettings.currentRenderPipeline?.name ?? "built-in"}");
            foreach (var d in Dirs) Inspect(d);
            Shots();
            File.WriteAllLines(Path.Combine(Out, "report.txt"), Report);
            foreach (var line in Report) Debug.Log("QPF " + line);
            if (failures > 0) throw new Exception($"QPF_VERIFY {failures} check(s) failed, see {Out}/report.txt");
            Debug.Log($"QPF_VERIFY_DONE all checks passed, output {Out}");
        }

        static void Check(bool ok, string line) { Report.Add((ok ? "PASS " : "FAIL ") + line); if (!ok) failures++; }

        static void Copy(string dir)
        {
            var dst = Path.Combine(Repo, "apps", "game", Root, "Textures");   // the maps are shared: one folder beside the pieces
            Directory.CreateDirectory(dst); Directory.CreateDirectory(Path.Combine(Repo, "apps", "game", Root, Id(dir)));
            foreach (var file in Directory.GetFiles(dir, "*.fbx").Concat(Pngs(Path.Combine(Exports, "Textures"))))
            {
                if (new FileInfo(file).Length < 1024 && File.ReadAllText(file).StartsWith("version https://git-lfs"))
                    throw new InvalidOperationException("Git LFS pointer instead of asset; run git lfs pull: " + file);
                var to = file.EndsWith(".fbx") ? Path.Combine(Path.GetDirectoryName(dst), Id(dir), Path.GetFileName(file)) : Path.Combine(dst, Path.GetFileName(file));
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
        }

        static void ConfigureTextures()
        {
            foreach (var tex in Directory.GetFiles(Path.Combine(Repo, "apps", "game", Root, "Textures"), "*.png"))
            {
                var path = $"{Root}/Textures/{Path.GetFileName(tex)}";
                var ti = (TextureImporter)AssetImporter.GetAtPath(path);
                bool normal = path.EndsWith("_Normal.png");
                bool data = path.EndsWith("_MaskURP.png") || path.EndsWith("_ORM.png");
                ti.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                ti.sRGBTexture = !normal && !data; ti.maxTextureSize = 4096; ti.mipmapEnabled = true; ti.wrapMode = TextureWrapMode.Clamp;
                ti.SaveAndReimport();
            }
        }

        static Texture2D Tex(string file) => AssetDatabase.LoadAssetAtPath<Texture2D>($"{Root}/Textures/{file}");

        static readonly Dictionary<string, Material> Mats = new Dictionary<string, Material>();
        static Material Mat(string slot)   // slot: the FBX material name, M_<prefix>
        {
            var p = slot.StartsWith("M_") ? slot.Substring(2) : slot; var key = p;
            if (Mats.TryGetValue(key, out var m0)) return m0;
            var path = $"{Root}/{p}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null) { mat = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(mat, path); }
            var mask = Tex(p + "_MaskURP.png");
            mat.SetTexture("_BaseMap", Tex(p + "_Albedo.png")); mat.SetTexture("_BumpMap", Tex(p + "_Normal.png"));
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
                r.sharedMaterials = r.sharedMaterials.Select(m => Mat((m != null ? m.name : "").Split(' ')[0])).ToArray();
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
        // Over the vertices themselves: Renderer.bounds of a part that lies askew (the pole of the entrance) reaches beyond it.
        static Bounds Box(IEnumerable<Renderer> rs)
        {
            // The edge of the trodden earth goes on below the ground on purpose (model_info earth_below_ground_m); that part is looked at by itself.
            var pts = rs.SelectMany(r => { var m = r.transform.localToWorldMatrix; return r.GetComponent<MeshFilter>().sharedMesh.vertices.Select(v => m.MultiplyPoint3x4(v)).Where(p => p.y >= -.0005f || !r.name.Contains("_Detail_Earth")); });
            var first = true; var b = new Bounds();
            foreach (var p in pts) { if (first) { b = new Bounds(p, Vector3.zero); first = false; } else b.Encapsulate(p); }
            return b;
        }

        static void Inspect(string dir)
        {
            var id = Id(dir); var info = InfoOf(dir); var go = Place(dir, Vector3.zero);
            var b = Box(Level(go, 0)); var d = info.dimensions_m;
            Check(Mathf.Abs(b.size.x - d[0]) <= .02f && Mathf.Abs(b.size.z - d[1]) <= .02f && Mathf.Abs(b.size.y - d[2]) <= .02f,
                $"{id}: imported size {b.size.x:0.000} x {b.size.z:0.000} x {b.size.y:0.000} m matches model_info {d[0]} x {d[1]} x {d[2]} within 2 cm");
            if (info.off_the_ground)   // rails without a prop hang between their posts
                Check(b.min.y > .1f && Mathf.Abs(b.min.y - info.bounds_min_m[2]) < .01f, $"{id}: lowest point at y = {b.min.y:0.000}, off the ground as model_info says ({info.bounds_min_m[2]}); the origin is on the floor");
            else
                Check(Mathf.Abs(b.min.y) < .006f, $"{id}: lowest point at y = {b.min.y:0.000} (origin on the floor)");
            if (info.earth_below_ground_m > 0)
            {
                var low = Level(go, 0).Where(r => r.name.Contains("_Detail_Earth")).Min(r => { var m = r.transform.localToWorldMatrix; return r.GetComponent<MeshFilter>().sharedMesh.vertices.Min(v => m.MultiplyPoint3x4(v).y); });
                Check(Mathf.Abs(low + info.earth_below_ground_m) < .002f, $"{id}: the edge of its earth goes on to y = {low:0.000}, {info.earth_below_ground_m} m below the ground as model_info says");
            }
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
                $"{id}: baked atlases {string.Join(", ", mats.Select(m => $"{m.name} {Src(m.GetTexture("_BaseMap"))}"))} (shared 2048, every piece of the group uses the same material)");
            if (info.double_sided)
                Check(mats.All(m => m.GetFloat("_Cull") == (float)CullMode.Off), $"{id}: material renders both faces (Cull Off), as model_info double_sided asks");
            var col = go.GetComponentsInChildren<MeshCollider>(true).FirstOrDefault();
            if (!info.collision)
                Check(col == null, $"{id}: no collision, as model_info says (never in the way)");
            else
            {
                Check(col != null && col.sharedMesh.triangles.Length > 0, $"{id}: {id}_Collision imported as a MeshCollider ({(col ? col.sharedMesh.triangles.Length / 3 : 0)} triangles)");
                if (col != null)
                {
                    Physics.SyncTransforms();   // several rays across the width: a door or window wall's collider is open in the middle
                    var c = col.bounds.center; var ex = col.bounds.extents.x; RaycastHit hit = default; Vector3 from = default; bool blocked = false;
                    foreach (var k in new[] { 0f, -.8f, .8f, -.5f, .5f })
                    {
                        from = new Vector3(c.x + k * ex, Mathf.Min(c.y, .3f), 20);
                        if (Physics.Raycast(from, Vector3.back, out hit, 40) && hit.collider == col) { blocked = true; break; }
                    }
                    Check(blocked, $"{id}: a ray from behind (+Z) at x = {from.x:0.00}, y = {from.y:0.00} m stops on the collider at z = {(blocked ? hit.point.z : float.NaN):0.00}");
                    if (id.StartsWith("QP06a_Gate"))   // open: a person can walk through
                        Check(!Physics.CheckBox(new Vector3(0, .95f, 0), new Vector3(1.05f, .9f, 3f)), $"{id}: the opening is free over 2.1 m of width, 1.85 m of height and 3 m to the front and the back");
                }
            }
            UnityEngine.Object.DestroyImmediate(go);
        }

        static Camera cam; static RenderTexture target; static Material groundMat, rulerMat;

        static void Shots()
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
            var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.shadows = LightShadows.Soft;
            sun.transform.rotation = Quaternion.Euler(34, -40, 0); sun.color = new Color(1, .86f, .66f); sun.intensity = 1.7f;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(.52f, .60f, .74f); RenderSettings.ambientEquatorColor = new Color(.50f, .50f, .48f); RenderSettings.ambientGroundColor = new Color(.30f, .27f, .22f);
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.transform.localScale = Vector3.one * 8;
            groundMat = Flat("ground", new Color(.40f, .38f, .33f)); ground.GetComponent<Renderer>().sharedMaterial = groundMat;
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
                foreach (var (view, v) in new[] { ("front", front), ("side", side), ("back", -front), ("threequarter", tq) })
                    Frame($"{id}/{id}-{view}", all, v);
                UnityEngine.Object.DestroyImmediate(ruler);
                Frame($"{id}/{id}-closeup", new Bounds(b.center + Vector3.up * b.extents.y * .5f, b.size * .35f), tq);
                for (int i = 0; i < 3; i++) { go.GetComponent<LODGroup>().ForceLOD(i); Frame($"{id}/{id}-lod{i}", b, tq); }
                go.GetComponent<LODGroup>().ForceLOD(-1);
                UnityEngine.Object.DestroyImmediate(go);
            }
            // the fence as it stands round the training ground: one line per piece, "name x y turn" in Blender's metres and degrees
            foreach (var line in File.ReadAllLines(Path.Combine(Out, "layout.txt")).Where(l => l.Trim().Length > 0))
            {
                var w = line.Trim().Split(' '); float F(int k) => float.Parse(w[k], System.Globalization.CultureInfo.InvariantCulture);
                var go = Place(Dirs.Single(d => Id(d) == "QP06a_" + w[0]), new Vector3(F(1), 0, F(2)));
                go.transform.rotation = Quaternion.Euler(0, -F(3), 0) * go.transform.rotation;
                go.GetComponent<LODGroup>().ForceLOD(0);
            }
            Ruler(new Vector3(3.4f, 0, 1.6f));
            Shot("QP06a-run-eye", new Vector3(1.1f, 1.62f, -2.8f), new Vector3(5.2f, .55f, .9f), 58);
            Shot("QP06a-run-inside", new Vector3(4.5f, 1.62f, 6.2f), new Vector3(4.4f, .5f, .4f), 58);
            Shot("QP06a-run-gate", new Vector3(-3.1f, 1.62f, -3.7f), new Vector3(-1.2f, .62f, .4f), 50);
            Shot("QP06a-run-far", new Vector3(3.5f, 2.6f, -16f), new Vector3(4.5f, .5f, .6f), 40);
            Report.Add("INFO renders written to art/previews/qingxi-bamboo-flowers-c/QP06a/unity");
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
