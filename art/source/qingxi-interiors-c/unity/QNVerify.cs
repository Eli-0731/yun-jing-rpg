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
    // Unity check of C's 12/07 QN pieces (batch one: the pharmacy; batch two: tea house and pottery shop; batch three: grocery and the empty house) (art/exports/qingxi-interiors-c/<QN01|QN02x>/<asset>/, Eli-0731), made from the A1 batch-B check
    // (a1-creek-stall-gate-c/unity/A1CBVerify.cs). It does not change apps/game: run_unity_check.sh copies this file in for one batch run and
    // removes it with the temporary model copies.
    // Per asset: imports the FBX and its baked textures, builds one URP Lit per material slot (slot M_<prefix> -> <prefix>_Albedo / _Normal /
    // _MaskURP = R metal, G AO, A smoothness), compares with model_info.json (size within 2 cm, lowest point at z = 0, triangles per LOD,
    // objects per LOD, materials), checks each atlas is the size the 12/04 standard asks for (Expected below), adds the LOD group and the
    // MeshCollider from <asset>_Collision and shoots a ray at it, and renders review shots with a 1.75 m figure.
    //   Unity -batchmode -quit -projectPath apps/game -executeMethod YunJing.Editor.QNVerify.Run -logFile <log>
    // Output: art/previews/qingxi-interiors-c/unity/*.png and report.txt; the run fails when a check fails.
    public static class QNVerify
    {
        const string Root = "Assets/YunJing/Models/QNC";   // temporary copy, removed by the run script
        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", ".."));
        static string Exports => Path.Combine(Repo, "art/exports/qingxi-interiors-c");
        static string Out => Path.Combine(Repo, "art/previews/qingxi-interiors-c/unity");
        static readonly List<string> Report = new List<string>();
        static int failures;

        // atlas side per texture prefix: 2048 for pieces larger than a person (cabinets 2.2 m, counter 2.4 m, bed 1.9 m, walls, floors,
        // doors, roof frames), 1024 for the rest (windows 0.9 m, the counter's return, hardware sheets, the small props)
        static readonly Dictionary<string, int> Expected = new Dictionary<string, int>
        {
            { "QN02b_Full_Wood", 2048 }, { "QN02b_Full_Hardware", 1024 }, { "QN02b_Half_Wood", 2048 }, { "QN02b_Half_Hardware", 1024 },
            { "QN02c_Straight", 2048 }, { "QN02c_Return", 1024 }, { "QN02e_Sickbed", 2048 },
            // r3d: the jar shelf is 2.1 m tall; the plaque (1.3 m) is smaller than a person; the tag rod is 2.5 m long but only a 35 mm pole
            // and paper strips, so its two sheets stay 1024 (about 900 px/m on the tags)
            { "QN02f_Shelf_Wood", 2048 }, { "QN02f_Shelf_Hardware", 1024 }, { "QN02g_Plaque_Wood", 1024 }, { "QN02g_Plaque_Hardware", 1024 },
            { "QN02h_TagRod_Wood", 1024 }, { "QN02h_TagRod_Hardware", 1024 },
            // r4 tea-house dressing: the counter, the tea shelf and the 1.6 m peg rail 2048; the kettles, jars, lantern, blind,
            // price board, vat, bucket, sieve and gongfu set are smaller than a person (or thin), 1024
            { "QN03e_TeaShelf", 2048 }, { "QN03l_Counter", 2048 }, { "QN03g_PegRail", 2048 }, { "QN03g_Sieve", 1024 }, { "QN04d_Counter", 2048 },
            // r5 (12-18): the round tea table 2048 like the square ones; its stool (0.38 m) 1024
            { "QN03o_RoundTable", 2048 }, { "QN03o_Stool", 1024 },
            // the redone grocery and empty house (27-01-02), a prefix per sheet: the small things on sheets of their own
            { "QN05d_Sacks_Wood", 512 }, { "QN05d_Sacks_B_Wood", 512 }, { "QN06_Cobweb_A_Main", 512 }, { "QN06_Cobweb_B_Main", 512 }, { "QN07_FloorSwept_Crumbs", 512 },
        };
        static readonly string[] R4Small = { "QN03f_", "QN03h_", "QN03i_", "QN03j_", "QN03k_", "QN03m_", "QN03n_",
                                                    "QN04e_", "QN04f_", "QN04g_", "QN04h_", "QN04i_" };
        // the redone grocery and empty house: what is as large as a person, 2048 a sheet - walls, floors and roofs (split left and right, never
        // 4096), shelves, grain bin, mats, brooms, the fallen roof. The rice tubs too: 1024 would leave their staves 430 px/m, under the 512
        // that things seen close up need. The other goods, the webs and the weeds stay 1024
        static readonly string[] R5Big = { "QN05a_", "QN05b_Shelf_", "QN05b_RiceVat_A_Wood", "QN05b_RiceVat_B_Wood", "QN05e_Brooms_", "QN05e_MatRolls_", "QN05f_GrainBin_", "QN05h_Trestle_",
                                           "QN06_Wall_", "QN06_RoofBroken_", "QN06_FloorLitter_", "QN06_FallenRafters_", "QN06_TileHeap_",
                                           "QN07_FloorSwept_", "QN07_MatCover_", "QN07_TilePile_" };
        // batch two: tables and benches 2048 (1024 blurred the tea rings and knife cuts at table distance), the stove,
        // shelves, plank front, stair and upper floor 2048; tea things and pottery 1024; the stove's glowing embers have their
        // own 512 atlas
        static int ExpectedSize(string prefix) =>
            Expected.TryGetValue(prefix, out var e) ? e : prefix.EndsWith("_Embers") ? 512 : prefix.StartsWith("QN01_Window") ? 1024
            : prefix.StartsWith("QN01_") ? 2048 : prefix.StartsWith("QN02d_") || prefix.StartsWith("QN03c_") || prefix.StartsWith("QN04c_") ? 1024
            : R4Small.Any(r => prefix.StartsWith(r)) ? 1024
            : prefix.StartsWith("QN03") || prefix.StartsWith("QN04") || R5Big.Any(r => prefix.StartsWith(r)) ? 2048
            : prefix.StartsWith("QN05") || prefix.StartsWith("QN06") || prefix.StartsWith("QN07") ? 1024 : -1;

        [Serializable] class Budget { public int triangles, objects, materials; }
        [Serializable] class Budgets { public Budget LOD0, LOD1, LOD2; public Budget[] All => new[] { LOD0, LOD1, LOD2 }; }
        [Serializable] class Info { public string asset, version; public float[] dimensions_m, bounds_min_m; public Budgets budget_per_lod; public bool collision, double_sided; }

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
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
            Report.Add($"Unity {Application.unityVersion}, pipeline {GraphicsSettings.currentRenderPipeline?.name ?? "built-in"}");
            foreach (var d in Dirs) Inspect(d);
            Shots();
            File.WriteAllLines(Path.Combine(Out, "report.txt"), Report);
            foreach (var line in Report) Debug.Log("QNC " + line);
            if (failures > 0) throw new Exception($"QNC_VERIFY {failures} check(s) failed, see {Out}/report.txt");
            Debug.Log($"QNC_VERIFY_DONE all checks passed, output {Out}");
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
                ti.sRGBTexture = !normal && !data; ti.maxTextureSize = 4096; ti.mipmapEnabled = true; ti.wrapMode = TextureWrapMode.Clamp;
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
            if (p.EndsWith("_Embers"))   // the stove's fire: its own material, the albedo doubles as the emission map (model_info "emissive")
            {
                mat.SetTexture("_EmissionMap", Tex(id, p + "_Albedo.png")); mat.SetColor("_EmissionColor", Color.white * 4f);
                mat.EnableKeyword("_EMISSION"); mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            }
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
            var glow = mats.Where(m => m.name.EndsWith("_Embers")).ToArray();
            if (glow.Length > 0)
                Check(glow.All(m => m.IsKeywordEnabled("_EMISSION") && m.GetTexture("_EmissionMap") != null),
                    $"{id}: separate emissive material {string.Join(", ", glow.Select(m => m.name))} with its emission map");
            if (!info.collision)   // hung herbs and the roof frame: model_info says they never block the way
                Check(col == null, $"{id}: no collision, as model_info says (never in the way)");
            else
            {
                Check(col != null && col.sharedMesh.triangles.Length > 0, $"{id}: {id}_Collision imported as a MeshCollider ({(col ? col.sharedMesh.triangles.Length / 3 : 0)} triangles)");
                if (col != null)
                {
                    Physics.SyncTransforms();   // several rays across the width: a door or window wall's collider is open in the middle
                    var c = col.bounds.center; var ex = col.bounds.extents.x; RaycastHit hit = default; Vector3 from = default; bool blocked = false;
                    foreach (var k in new[] { 0f, -.8f, .8f, -.5f, .5f, -.95f, .95f })
                    {
                        from = new Vector3(c.x + k * ex, Mathf.Min(c.y, .3f), 20);
                        if (Physics.Raycast(from, Vector3.back, out hit, 40) && hit.collider == col) { blocked = true; break; }
                    }
                    if (id == "QN06_Wall_Front")   // a whole wall in one piece: its doorway has to stay open
                        Check(!Physics.Raycast(new Vector3(0, 1f, 20), Vector3.back, out var h2, 40), $"{id}: the doorway is open (a ray through its middle at y = 1.00 m hits nothing)");
                    Check(blocked, $"{id}: a ray from behind (+Z) at x = {from.x:0.00}, y = {from.y:0.00} m stops on the collider at z = {(blocked ? hit.point.z : float.NaN):0.00}");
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
            var only = (Environment.GetEnvironmentVariable("QNC_SHOTS") ?? "").Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries);   // e.g. QN05,QN06: pictures of these only (the checks always cover every piece)
            foreach (var dir in Dirs.Where(x => only.Length == 0 || only.Any(o => Id(x).StartsWith(o))))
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
            Report.Add("INFO renders written to art/previews/qingxi-interiors-c/unity");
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
