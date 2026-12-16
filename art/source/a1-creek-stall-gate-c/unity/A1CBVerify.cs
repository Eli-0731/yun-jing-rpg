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
    // Unity check of C's A1 batch B (DK01 creekside platform, MS04 bamboo rack stall, GT01 yard gate; art/exports/a1-creek-stall-gate-c/<ID>/,
    // Eli-0731), made from the batch-A check (a1-pavilion-cottage-c/unity/A1CVerify.cs). It does not change apps/game: run_unity_check.sh
    // copies this file in for one batch run and removes it with the temporary model copies.
    // Per piece: imports the FBX (material slots kept by name: M_<ID>_Main / _RoofTiles) and Textures/, builds one URP Lit per slot (atlas:
    // Albedo, Normal, MaskURP = R metal, G AO, A smoothness; roof tiles: Josh's shared VL_RoofTiles_*), compares with model_info.json (size
    // within 2 cm, lowest point at model_info's bounds_min z (DK01: the pile feet under the water surface), triangles per LOD, objects,
    // materials, atlas size = texture_size_px), adds the LOD group and the MeshCollider from <ID>_Collision, checks the GT01 leaves (own
    // objects on their hinges, swing about Unity Y), and renders review shots with a 1.75 m figure.
    //   Unity -batchmode -quit -projectPath apps/game -executeMethod YunJing.Editor.A1CBVerify.Run -logFile <log>
    // Output: art/previews/a1-creek-stall-gate-c/unity/*.png and report.txt; the run fails when a check fails.
    public static class A1CBVerify
    {
        const string Root = "Assets/YunJing/Models/A1CB";   // temporary copy, removed by the run script
        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", ".."));
        static string Exports => Path.Combine(Repo, "art/exports/a1-creek-stall-gate-c");
        static string Out => Path.Combine(Repo, "art/previews/a1-creek-stall-gate-c/unity");
        static readonly string[] Slots = { "Main", "RoofTiles" };
        static readonly List<string> Report = new List<string>();
        static int failures;

        [Serializable] class Budget { public int triangles, objects, materials; }
        [Serializable] class Budgets { public Budget LOD0, LOD1, LOD2; public Budget[] All => new[] { LOD0, LOD1, LOD2 }; }
        [Serializable] class Info { public string asset, version, minTier; public float[] dimensions_m, size_limit_m, bounds_min_m; public Budgets budget_per_lod; public bool collision; public int texture_size_px; }

        static string[] Ids => Directory.GetDirectories(Exports).Select(Path.GetFileName).Where(d => File.Exists(Path.Combine(Exports, d, "model_info.json"))).OrderBy(d => d).ToArray();
        static Info InfoOf(string id) => JsonUtility.FromJson<Info>(File.ReadAllText(Path.Combine(Exports, id, "model_info.json")));
        static string Fbx(string id) => $"{Root}/{id}/{id}_{InfoOf(id).version}.fbx";

        public static void Run()
        {
            Report.Clear(); failures = 0; Directory.CreateDirectory(Out);
            QingxiUrpUpgrade.EnsurePipeline();
            foreach (var id in Ids) { Copy(id); }
            AssetDatabase.Refresh();
            foreach (var id in Ids) Configure(id);
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
            Report.Add($"Unity {Application.unityVersion}, pipeline {GraphicsSettings.currentRenderPipeline?.name ?? "built-in"}");
            foreach (var id in Ids) Inspect(id);
            Shots();
            File.WriteAllLines(Path.Combine(Out, "report.txt"), Report);
            foreach (var line in Report) Debug.Log("A1CB " + line);
            if (failures > 0) throw new Exception($"A1CB_VERIFY {failures} check(s) failed, see {Out}/report.txt");
            Debug.Log($"A1CB_VERIFY_DONE all checks passed, output {Out}");
        }

        static void Check(bool ok, string line) { Report.Add((ok ? "PASS " : "FAIL ") + line); if (!ok) failures++; }

        static void Copy(string id)
        {
            var src = Path.Combine(Exports, id); var dst = Path.Combine(Repo, "apps", "game", Root, id);
            Directory.CreateDirectory(Path.Combine(dst, "Textures"));
            foreach (var file in Directory.GetFiles(src, "*.fbx").Concat(Directory.GetFiles(Path.Combine(src, "Textures"), "*.png")))
            {
                if (new FileInfo(file).Length < 1024 && File.ReadAllText(file).StartsWith("version https://git-lfs"))
                    throw new InvalidOperationException("Git LFS pointer instead of asset; run git lfs pull: " + file);
                File.Copy(file, Path.Combine(dst, file.Substring(src.Length + 1)), true);
            }
        }

        static void Configure(string id)
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(Fbx(id));
            importer.bakeAxisConversion = true; importer.isReadable = true;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;   // keeps the slot names to map onto
            importer.materialLocation = ModelImporterMaterialLocation.InPrefab;
            importer.importAnimation = false; importer.importCameras = false; importer.importLights = false; importer.addCollider = false;
            importer.importNormals = ModelImporterNormals.Import;
            importer.SaveAndReimport();
            foreach (var tex in Directory.GetFiles(Path.Combine(Repo, "apps", "game", Root, id, "Textures"), "*.png"))
            {
                var path = $"{Root}/{id}/Textures/{Path.GetFileName(tex)}";
                var ti = (TextureImporter)AssetImporter.GetAtPath(path);
                bool normal = path.EndsWith("_Normal.png");
                bool data = path.EndsWith("_MaskURP.png") || path.EndsWith("_ORM.png") || path.EndsWith("_MetallicSmoothness.png") || path.EndsWith("_Roughness.png");
                ti.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                ti.sRGBTexture = !normal && !data; ti.maxTextureSize = 4096; ti.mipmapEnabled = true;
                ti.wrapMode = path.Contains("VL_RoofTiles_") ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;
                ti.SaveAndReimport();
            }
        }

        static Texture2D Tex(string id, string file) => AssetDatabase.LoadAssetAtPath<Texture2D>($"{Root}/{id}/Textures/{file}");
        static string Prefix(string id, string slot) => slot == "Main" ? id : $"{id}_{slot}";

        static readonly Dictionary<string, Material> Mats = new Dictionary<string, Material>();
        static Material Mat(string id, string slot)
        {
            var key = id + "/" + slot; if (Mats.TryGetValue(key, out var m0)) return m0;
            var path = $"{Root}/{id}_{slot}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null) { mat = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(mat, path); }
            if (slot == "RoofTiles")
            {
                mat.SetTexture("_BaseMap", Tex(id, "VL_RoofTiles_BaseColor.png")); mat.SetTexture("_BumpMap", Tex(id, "VL_RoofTiles_Normal.png"));
                mat.SetTexture("_MetallicGlossMap", Tex(id, "VL_RoofTiles_MetallicSmoothness.png"));
            }
            else
            {
                var p = Prefix(id, slot); var mask = Tex(id, p + "_MaskURP.png");
                mat.SetTexture("_BaseMap", Tex(id, p + "_Albedo.png")); mat.SetTexture("_BumpMap", Tex(id, p + "_Normal.png"));
                mat.SetTexture("_MetallicGlossMap", mask); mat.SetTexture("_OcclusionMap", mask); mat.EnableKeyword("_OCCLUSIONMAP");
            }
            mat.SetColor("_BaseColor", Color.white); mat.EnableKeyword("_NORMALMAP"); mat.EnableKeyword("_METALLICSPECGLOSSMAP"); mat.SetFloat("_Smoothness", 1);
            EditorUtility.SetDirty(mat); Mats[key] = mat; return mat;
        }

        static GameObject Place(string id, Vector3 at, float yaw = 0)
        {
            var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Fbx(id)));
            PrefabUtility.UnpackPrefabInstance(go, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            go.transform.SetPositionAndRotation(at, Quaternion.Euler(0, yaw, 0));
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                if (r.name.EndsWith("_Collision")) { r.enabled = false; continue; }
                r.sharedMaterials = r.sharedMaterials.Select(m =>
                {
                    var name = m != null ? m.name : "";
                    var slot = Slots.OrderByDescending(s => s.Length).FirstOrDefault(s => name.EndsWith("_" + s)) ?? "Main";
                    return Mat(id, slot);
                }).ToArray();
            }
            var cut = new[] { .1f, .035f, .006f };
            var group = go.GetComponent<LODGroup>() ?? go.AddComponent<LODGroup>();
            group.SetLODs(Enumerable.Range(0, 3).Select(i => new LOD(cut[i], go.GetComponentsInChildren<Renderer>(true).Where(r => r.name.EndsWith("_LOD" + i)).ToArray())).ToArray());
            foreach (var col in go.GetComponentsInChildren<MeshFilter>(true).Where(m => m.name.EndsWith("_Collision")))
                col.gameObject.AddComponent<MeshCollider>().sharedMesh = col.sharedMesh;
            return go;
        }

        static Renderer[] Level(GameObject go, int i, bool detail = true) =>
            go.GetComponentsInChildren<Renderer>(true).Where(r => r.name.EndsWith("_LOD" + i) && (detail || !r.name.Contains("_Detail_"))).ToArray();
        static int Tris(IEnumerable<Renderer> rs) => rs.Sum(r => { var m = r.GetComponent<MeshFilter>().sharedMesh; return Enumerable.Range(0, m.subMeshCount).Sum(s => (int)m.GetIndexCount(s)) / 3; });
        static Bounds Box(IEnumerable<Renderer> rs) { var a = rs.ToArray(); var b = a[0].bounds; foreach (var r in a) b.Encapsulate(r.bounds); return b; }

        static void Inspect(string id)
        {
            var info = InfoOf(id); var go = Place(id, Vector3.zero);
            var b = Box(Level(go, 0)); var d = info.dimensions_m;
            Check(Mathf.Abs(b.size.x - d[0]) <= .02f && Mathf.Abs(b.size.z - d[1]) <= .02f && Mathf.Abs(b.size.y - d[2]) <= .02f,
                $"{id}: imported size {b.size.x:0.000} x {b.size.z:0.000} x {b.size.y:0.000} m matches model_info {d[0]} x {d[1]} x {d[2]} within 2 cm");
            var low = info.bounds_min_m != null && info.bounds_min_m.Length == 3 ? info.bounds_min_m[2] : 0f;
            Check(Mathf.Abs(b.min.y - low) < .005f, $"{id}: lowest point at y = {b.min.y:0.000} (model_info {low:0.000}; 0 = origin on the ground{(low < 0 ? ", DK01: z = 0 is the water surface" : "")})");
            var lv = info.budget_per_lod.All; var tris = Enumerable.Range(0, 3).Select(i => Tris(Level(go, i))).ToArray();
            Check(Enumerable.Range(0, 3).All(i => Mathf.Abs(tris[i] - lv[i].triangles) <= lv[i].triangles * .01f),
                $"{id}: triangles LOD0/1/2 = {tris[0]} / {tris[1]} / {tris[2]} ({100f * tris[1] / tris[0]:0}% / {100f * tris[2] / tris[0]:0}%), model_info {lv[0].triangles} / {lv[1].triangles} / {lv[2].triangles}");
            var objs = Enumerable.Range(0, 3).Select(i => Level(go, i).Length).ToArray();
            Check(Enumerable.Range(0, 3).All(i => objs[i] == lv[i].objects), $"{id}: objects per LOD {string.Join(" / ", objs)} (model_info {string.Join(" / ", lv.Select(l => l.objects))})");
            var mats = Level(go, 0).SelectMany(r => r.sharedMaterials).Distinct().ToArray();
            Check(mats.Length == lv[0].materials && mats.All(m => m.GetTexture("_BaseMap") != null && m.GetTexture("_BumpMap") != null && m.GetTexture("_MetallicGlossMap") != null),
                $"{id}: {mats.Length} URP Lit materials ({string.Join(", ", mats.Select(m => m.name))}), every one with base, normal and mask maps");
            var atlases = mats.Where(m => !m.name.EndsWith("_RoofTiles")).Select(m => m.GetTexture("_BaseMap")).ToArray();
            int Src(Texture t) { ((TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(t))).GetSourceTextureWidthAndHeight(out var w, out var h); return Mathf.Min(w, h); }
            Check(atlases.All(t => Src(t) == info.texture_size_px), $"{id}: baked atlases {string.Join(", ", atlases.Select(t => $"{t.name} {Src(t)} (imported {t.width})"))} (model_info {info.texture_size_px}: 1024 for a prop, 2048 for the gate, larger than a person)");
            var col = go.GetComponentsInChildren<MeshCollider>(true).FirstOrDefault();
            Check(col != null && col.sharedMesh.triangles.Length > 0, $"{id}: {id}_Collision imported as a MeshCollider ({(col ? col.sharedMesh.triangles.Length / 3 : 0)} triangles)");
            if (col != null)
            {
                Physics.SyncTransforms();
                RaycastHit hit = default; bool blocked = false; Vector3 from = Vector3.zero;
                foreach (var x in new[] { 0f, -1.2f, 1.2f })
                    foreach (var y in new[] { .2f, .8f })
                        if (!blocked) { from = new Vector3(x, y, 20); blocked = Physics.Raycast(from, Vector3.back, out hit, 40) && hit.collider == col; }
                Check(blocked, $"{id}: a ray from behind (+Z) at x = {from.x:0.0}, y = {from.y:0.0} m stops on the collider at z = {(blocked ? hit.point.z : float.NaN):0.00}");
            }
            var leaves = go.GetComponentsInChildren<Transform>(true).Where(t => t.name.Contains("_Door") && t.name.EndsWith("_LOD0")).ToArray();
            if (id.StartsWith("GT01"))
            {
                Check(leaves.Length == 2 && leaves.All(t => Mathf.Abs(Mathf.Abs(t.localPosition.x) - .764f) < .01f && Mathf.Abs(t.localPosition.y) < .001f),
                    $"{id}: two leaves on their hinges: {string.Join("; ", leaves.Select(t => $"{t.name} at ({t.localPosition.x:0.000}, {t.localPosition.y:0.000}, {t.localPosition.z:0.000}), rest angle {Mathf.DeltaAngle(0, t.localEulerAngles.y):0} deg about Y"))}");
                foreach (var t in leaves)       // swing each leaf shut and fully open: its hinge stays put and it reaches into the yard
                {
                    var keep = t.localRotation; var r = t.GetComponent<Renderer>();
                    t.localRotation = Quaternion.identity; var shut = r.bounds;
                    t.localRotation = Quaternion.Euler(0, t.name.Contains("DoorL") ? -90 : 90, 0); var open = r.bounds;
                    t.localRotation = keep;
                    Check(shut.size.z < .2f && open.size.x < .2f && open.max.z > .6f,
                        $"{id}: {t.name} swings about its hinge: shut {shut.size.x:0.00} x {shut.size.z:0.00} m, opened 90 deg into the yard {open.size.x:0.00} x {open.size.z:0.00} m (reaches z = {open.max.z:0.00})");
                }
            }
            UnityEngine.Object.DestroyImmediate(go);
        }

        static Camera cam; static RenderTexture target; static Light sun; static Material groundMat, rulerMat;

        static void Shots()
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
            sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.shadows = LightShadows.Soft;
            sun.transform.rotation = Quaternion.Euler(34, -40, 0); sun.color = new Color(1, .86f, .66f); sun.intensity = 1.7f;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(.52f, .60f, .74f); RenderSettings.ambientEquatorColor = new Color(.50f, .50f, .48f); RenderSettings.ambientGroundColor = new Color(.30f, .27f, .22f);
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.transform.localScale = Vector3.one * 8;
            groundMat = Flat("ground", new Color(.40f, .38f, .33f)); ground.GetComponent<Renderer>().sharedMaterial = groundMat;
            rulerMat = Flat("ruler", new Color(.30f, .42f, .55f));
            cam = new GameObject("Review Camera").AddComponent<Camera>(); cam.nearClipPlane = .05f; cam.farClipPlane = 300;
            UnityEngine.Rendering.Universal.CameraExtensions.GetUniversalAdditionalCameraData(cam).renderPostProcessing = true;
            target = new RenderTexture(1280, 960, 24) { antiAliasing = 4 }; cam.targetTexture = target;
            cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.62f, .72f, .86f);
            var front = Vector3.back; var side = Vector3.right; var tq = (front - side).normalized + Vector3.up * .45f;
            foreach (var id in Ids)
            {
                var go = Place(id, Vector3.zero); var b = Box(Level(go, 0));
                var ruler = Ruler(new Vector3(b.max.x + .6f, 0, b.min.z + .3f));
                var all = b; all.Encapsulate(ruler.GetComponent<Renderer>().bounds);
                foreach (var (view, dir) in new[] { ("front", front), ("side", side), ("back", -front), ("threequarter", tq) })
                    Frame($"{id}/{id}-{view}", all, dir);
                UnityEngine.Object.DestroyImmediate(ruler);
                Shot($"{id}/{id}-eye", b.center + new Vector3(-1.2f, 0, 0) + front * (b.extents.z + 4.5f) + Vector3.up * (1.6f - b.center.y), b.center + Vector3.up * (-.4f), 50);
                for (int i = 0; i < 3; i++) { go.GetComponent<LODGroup>().ForceLOD(i); Frame($"{id}/{id}-lod{i}", b, tq); }
                go.GetComponent<LODGroup>().ForceLOD(-1);
                UnityEngine.Object.DestroyImmediate(go);
            }
            Report.Add("INFO renders written to art/previews/a1-creek-stall-gate-c/unity");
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
