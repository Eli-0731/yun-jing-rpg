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
    // Unity check of B's Qingxi yard pieces (art/exports/qingxi-yards-b, joshsu54), modelled on D2RootsVerify. It does not change apps/game:
    // run_unity_check.sh copies this file in for one batch run and removes it together with the temporary model copies.
    // Imports the delivered FBX and textures, builds one URP Lit per texture set (Albedo, Normal, MaskURP; Thatch two-sided), compares with
    // model_info.json (size within 2 cm, triangles per LOD, materials, 2048 textures), turns the UCX_ boxes into BoxColliders and checks that a
    // 1.75 m walker is stopped by the walls and the gate, then renders review shots.
    //   Unity -batchmode -quit -projectPath apps/game -executeMethod YunJing.Editor.QyYardsVerify.Run -logFile <log>
    // Output: art/previews/qingxi-yards-b/<asset>/unity/*.png and report.txt; the run fails when a check fails.
    public static class QyYardsVerify
    {
        const string Models = "Assets/YunJing/Models/QyYardsB";
        static readonly string[] Ids = { "QY01a_PigPen" };
        static string Version(string id) => "v001";
        static string Short(string id) => id.Split('_')[0];
        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", ".."));
        static string Exports => Path.Combine(Repo, "art/exports/qingxi-yards-b");
        static string Out(string id) => Path.Combine(Repo, "art/previews/qingxi-yards-b", Short(id), "unity");
        static readonly List<string> Report = new List<string>();
        static int failures;

        [Serializable] class Lod { public int triangles, objects, materials; }
        [Serializable] class Lods { public Lod LOD0, LOD1, LOD2; public Lod[] All => new[] { LOD0, LOD1, LOD2 }; }
        [Serializable] class Bounds3 { public float[] min, max, size; }
        [Serializable] class Info { public Bounds3 bounds_m; public Lods budget_per_lod; public string[] sockets; }

        public static void Run()
        {
            Report.Clear(); failures = 0;
            Import();
            QingxiUrpUpgrade.EnsurePipeline();
            Report.Add($"Unity {Application.unityVersion}, pipeline {GraphicsSettings.currentRenderPipeline?.name ?? "built-in"}");
            foreach (var id in Ids)
            {
                Directory.CreateDirectory(Out(id));
                var info = JsonUtility.FromJson<Info>(File.ReadAllText(Path.Combine(Exports, id, "model_info.json")));
                int start = Report.Count;
                EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
                Inspect(id, info);
                Shots(id, info);
                File.WriteAllLines(Path.Combine(Out(id), "report.txt"), new[] { Report[0] }.Concat(Report.Skip(start)));
            }
            foreach (var line in Report) Debug.Log("QY " + line);
            if (failures > 0) throw new Exception($"QY_VERIFY {failures} check(s) failed, see report.txt");
            Debug.Log("QY_VERIFY_DONE all checks passed");
        }

        static void Check(bool ok, string line) { Report.Add((ok ? "PASS " : "FAIL ") + line); if (!ok) failures++; }

        // ------------------------------------------------------------------ import
        static void Import()
        {
            foreach (var id in Ids)
            {
                Copy(Path.Combine(Exports, id), Path.Combine(Repo, "apps/game", Models, id), $"{id}_{Version(id)}.fbx");
                Copy(Path.Combine(Exports, id, "Textures"), Path.Combine(Repo, "apps/game", Models, id, "Textures"), id + "_*.png");
            }
            AssetDatabase.Refresh();
            foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { Models }))
            {
                var importer = (ModelImporter)AssetImporter.GetAtPath(AssetDatabase.GUIDToAssetPath(guid));
                importer.bakeAxisConversion = true; importer.importCameras = false; importer.importLights = false; importer.addCollider = false;
                importer.importAnimation = false; importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
                importer.SaveAndReimport();
            }
            foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { Models }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                var ti = (TextureImporter)AssetImporter.GetAtPath(path);
                bool normal = path.EndsWith("_Normal.png"), linear = normal || path.EndsWith("_MaskURP.png") || path.EndsWith("_ORM.png");
                ti.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default; ti.sRGBTexture = !linear; ti.mipmapEnabled = true; ti.maxTextureSize = 2048;
                ti.SaveAndReimport();
            }
        }

        static void Copy(string sourceDir, string targetDir, string pattern)
        {
            Directory.CreateDirectory(targetDir);
            var files = Directory.GetFiles(sourceDir, pattern);
            if (files.Length == 0) throw new FileNotFoundException($"{sourceDir}/{pattern}");
            foreach (var file in files)
            {
                if (new FileInfo(file).Length < 1024 && File.ReadAllText(file).StartsWith("version https://git-lfs"))
                    throw new InvalidOperationException("Git LFS pointer instead of asset; run git lfs pull: " + file);
                File.Copy(file, Path.Combine(targetDir, Path.GetFileName(file)), true);
            }
        }

        // One URP Lit per texture set; the slot name in the FBX is <id>_<Set>_Mat.
        static readonly Dictionary<string, Material> Mats = new Dictionary<string, Material>();
        static string SetOf(Material m) { var p = (m ? m.name : "").Split('_'); return p.Length >= 2 ? p[p.Length - 2] : "?"; }
        static Material Mat(string id, string set)
        {
            if (Mats.TryGetValue(id + set, out var cached) && cached) return cached;
            var dir = $"{Models}/{id}/Materials"; Directory.CreateDirectory(Path.Combine(Repo, "apps/game", dir));
            var path = $"{dir}/M_{id}_{set}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null) { mat = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(mat, path); }
            Texture2D T(string kind) => AssetDatabase.LoadAssetAtPath<Texture2D>($"{Models}/{id}/Textures/{id}_{set}_{kind}.png");
            var albedo = T("Albedo"); var normal = T("Normal"); var mask = T("MaskURP"); var orm = T("ORM");
            Check(albedo && normal && mask && orm, $"{id} set {set}: Albedo / Normal / ORM / MaskURP textures found");
            var src = new[] { albedo, normal, orm, mask }.Where(t => t).Select(t => { ((TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(t))).GetSourceTextureWidthAndHeight(out int w, out int h); return $"{w}x{h}"; }).Distinct().ToArray();
            Check(src.Length == 1 && src[0] == "2048x2048", $"{id} set {set}: delivered textures {string.Join(", ", src)} (larger than a person: 2048)");
            mat.SetTexture("_BaseMap", albedo); mat.SetColor("_BaseColor", Color.white);
            mat.SetTexture("_BumpMap", normal); mat.EnableKeyword("_NORMALMAP");
            mat.SetTexture("_MetallicGlossMap", mask); mat.EnableKeyword("_METALLICSPECGLOSSMAP"); mat.SetFloat("_Smoothness", 1);
            mat.SetTexture("_OcclusionMap", mask); mat.EnableKeyword("_OCCLUSIONMAP");
            if (set == "Thatch") { mat.SetFloat("_Cull", (float)CullMode.Off); mat.doubleSidedGI = true; }
            EditorUtility.SetDirty(mat); Mats[id + set] = mat;
            return mat;
        }

        static bool IsCollision(Component r) => r.name.StartsWith("UCX_");
        static GameObject Place(string id)
        {
            var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>($"{Models}/{id}/{id}_{Version(id)}.fbx"));
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                if (IsCollision(r))
                {
                    var b = r.GetComponent<MeshFilter>().sharedMesh.bounds;   // UCX_ are boxes: a BoxCollider of the same size, renderer off
                    var bc = r.gameObject.AddComponent<BoxCollider>(); bc.center = b.center; bc.size = b.size; r.enabled = false;
                    continue;
                }
                r.sharedMaterials = r.sharedMaterials.Select(sm => Mat(id, SetOf(sm))).ToArray();
            }
            float[] cut = { .25f, .08f, .015f };
            var kids = go.GetComponentsInChildren<Renderer>(true).Where(r => !IsCollision(r)).ToArray();
            var lg = go.GetComponent<LODGroup>(); if (lg == null) lg = go.AddComponent<LODGroup>();
            lg.SetLODs(Enumerable.Range(0, 3).Select(i => new LOD(cut[i], kids.Where(r => r.name.EndsWith("_LOD" + i)).ToArray())).ToArray());
            Physics.SyncTransforms();
            return go;
        }
        static Renderer[] Level(GameObject go, int i) => go.GetComponentsInChildren<Renderer>(true).Where(r => r.name.EndsWith("_LOD" + i)).ToArray();
        static int Tris(IEnumerable<Renderer> rs) => rs.Sum(r => { var m = r.GetComponent<MeshFilter>().sharedMesh; return Enumerable.Range(0, m.subMeshCount).Sum(s => (int)m.GetIndexCount(s)) / 3; });
        static Bounds Box(IEnumerable<Renderer> rs) { var a = rs.ToArray(); var b = a[0].bounds; foreach (var r in a) b.Encapsulate(r.bounds); return b; }

        // ------------------------------------------------------------------ checks
        static void Inspect(string id, Info info)
        {
            var go = Place(id);
            var body = Box(Level(go, 0));
            var d = info.bounds_m.size;
            Check(Mathf.Abs(body.size.x - d[0]) <= .02f && Mathf.Abs(body.size.z - d[1]) <= .02f && Mathf.Abs(body.size.y - d[2]) <= .02f,
                $"{id}: imported size {body.size.x:0.000} x {body.size.z:0.000} x {body.size.y:0.000} m matches model_info {d[0]} x {d[1]} x {d[2]} within 2 cm");
            Check(body.min.y > -.05f && body.min.y < .01f, $"{id}: lowest point y = {body.min.y:0.000} (origin on the ground)");
            var levels = info.budget_per_lod.All;
            var tris = Enumerable.Range(0, 3).Select(i => Tris(Level(go, i))).ToArray();
            Check(Enumerable.Range(0, 3).All(i => Mathf.Abs(tris[i] - levels[i].triangles) <= levels[i].triangles * .01f),
                $"{id}: triangles LOD0/1/2 = {tris[0]} / {tris[1]} / {tris[2]} ({100f * tris[1] / tris[0]:0}% / {100f * tris[2] / tris[0]:0}%), model_info {levels[0].triangles} / {levels[1].triangles} / {levels[2].triangles}");
            var mats = Level(go, 0).SelectMany(r => r.sharedMaterials).Distinct().ToArray();
            Check(mats.Length == levels[0].materials, $"{id}: {mats.Length} materials ({string.Join(", ", mats.Select(m => m.name))}), model_info {levels[0].materials}");
            Check(mats.Where(m => m.name.EndsWith("_Thatch")).All(m => m.GetFloat("_Cull") == 0), $"{id}: thatch and straw render both faces");
            var sockets = go.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("Socket_")).Select(t => $"{t.name} ({t.position.x:0.00}, {t.position.y:0.00}, {t.position.z:0.00})").ToArray();
            Check(sockets.Length == info.sockets.Length, $"{id}: sockets {string.Join(", ", sockets)}");
            var cols = go.GetComponentsInChildren<BoxCollider>(true);
            Check(cols.Length >= 6, $"{id}: {cols.Length} UCX_ boxes became BoxColliders");
            // a 1.75 m walker (radius 0.35) heading for the middle from the four sides and at the gate is stopped before the centre
            var c = body.center; c.y = 0;
            int stopped = 0, n = 0;
            foreach (var dir in new[] { Vector3.forward, Vector3.back, Vector3.left, Vector3.right })
                foreach (var off in new[] { -.6f, 0f, .6f })
                {
                    var side = Vector3.Cross(Vector3.up, dir) * off;
                    var from = c - dir * 6 + side;
                    n++;
                    if (Physics.CapsuleCast(from + Vector3.up * .45f, from + Vector3.up * 1.4f, .35f, dir, out var hit, 6) && hit.distance < 5.0f) stopped++;
                }
            Check(stopped == n, $"{id}: a walker heading into the pen is stopped at {stopped} of {n} tries (four sides, the gate included, 0.6 m apart)");
            Report.Add($"INFO {id}: wall collision top at the back wall {(Physics.Raycast(new Vector3(c.x, 5, body.max.z - .3f), Vector3.down, out var hb, 6) ? hb.point.y : 0):0.00} m");
            UnityEngine.Object.DestroyImmediate(go);
        }

        // ------------------------------------------------------------------ renders
        static Camera cam; static RenderTexture target;
        static void Shots(string id, Info info)
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
            var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.shadows = LightShadows.Soft;
            sun.transform.rotation = Quaternion.Euler(50, -35, 0); sun.intensity = 1.25f;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(.62f, .7f, .78f); RenderSettings.ambientEquatorColor = new Color(.55f, .58f, .52f); RenderSettings.ambientGroundColor = new Color(.32f, .3f, .26f);
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.transform.localScale = Vector3.one * 3;
            ground.GetComponent<Renderer>().sharedMaterial = Flat("ground", new Color(.30f, .26f, .21f));
            cam = new GameObject("Review Camera").AddComponent<Camera>(); cam.nearClipPlane = .03f; cam.farClipPlane = 300;
            UnityEngine.Rendering.Universal.CameraExtensions.GetUniversalAdditionalCameraData(cam).renderPostProcessing = true;
            cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.66f, .70f, .74f);
            target = new RenderTexture(1536, 864, 24) { antiAliasing = 4 }; cam.targetTexture = target;
            var go = Place(id); var lg = go.GetComponent<LODGroup>();
            var ruler = GameObject.CreatePrimitive(PrimitiveType.Capsule); UnityEngine.Object.DestroyImmediate(ruler.GetComponent<Collider>());
            ruler.transform.position = new Vector3(-2.2f, .875f, -1.6f); ruler.transform.localScale = new Vector3(.42f, .875f, .42f);
            ruler.GetComponent<Renderer>().sharedMaterial = Flat("ruler", new Color(.85f, .85f, .85f));
            var at = new Vector3(0, .7f, 0);
            lg.ForceLOD(0);
            Shot(id, "threequarter-lod0", new Vector3(-3.6f, 2.3f, -4.6f), at, 36);
            Shot(id, "player-eye", new Vector3(2.6f, 1.65f, -3.3f), new Vector3(0, .6f, 0), 45);
            Shot(id, "back", new Vector3(3.0f, 2.6f, 3.2f), new Vector3(0, .9f, .2f), 36);
            Shot(id, "wall-close", new Vector3(-1.9f, .95f, -1.75f), new Vector3(-1.0f, .5f, -1.0f), 40);
            for (int i = 1; i < 3; i++) { lg.ForceLOD(i); Shot(id, $"threequarter-lod{i}", new Vector3(-3.6f, 2.3f, -4.6f), at, 36); }
            lg.ForceLOD(-1);
            Report.Add($"INFO renders written to art/previews/qingxi-yards-b/{Short(id)}/unity");
            UnityEngine.Object.DestroyImmediate(go);
        }

        static void Shot(string id, string file, Vector3 from, Vector3 at, float fov)
        {
            cam.fieldOfView = fov; cam.transform.position = from; cam.transform.LookAt(at); cam.Render();
            RenderTexture.active = target;
            var image = new Texture2D(target.width, target.height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0); image.Apply();
            File.WriteAllBytes(Path.Combine(Out(id), $"{Short(id)}-{file}.png"), image.EncodeToPNG());
            RenderTexture.active = null; UnityEngine.Object.DestroyImmediate(image);
        }

        static Material Flat(string name, Color color)
        {
            var path = $"{Models}/{name}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null) { mat = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(mat, path); }
            mat.SetColor("_BaseColor", color); mat.SetFloat("_Smoothness", .1f);
            return mat;
        }
    }
}
