using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace YunJing.Editor
{
    // Work pack 2026-11-07, part 2 (VL01-VL03 empty-house variants of the Dondon StarterHouse) and 2026-11-08 (VL04-VL05 lived-in variants), exported into art/exports/village-houses-b.
    // Imports each model into a gitignored folder, checks it against its model_info.json (size, origin, LOD levels and triangles, objects,
    // Detail_* objects, collider, four material slots: Main / Stone / Wood atlases and the roof-tile material, sockets), then walks a 1.75 m
    // CharacterController: up the three steps onto the porch and against the (closed) door; pushed at the back, left and right walls from
    // outside it stops outside; VL03: from outside the fallen right wall, up the rubble, stopped at the old wall line (nobody gets into the
    // room or stuck in the heap). VL04/VL05: walkers on the porch pushed at the drying rack, the bamboo chair and the bonsai stop at
    // their boxes in <ID>_Detail_Collision, and walk through once that collider is switched off with Detail_Small. URP captures beside a 1.75 m capsule.
    // Work pack 2026-11-09 (B-112h batch A): VH01 two-storey house, its own walks: up the entry step and against the closed door, along the
    // front under the gallery (stopped by the firewood and the jars, which have boxes in the collision mesh) and out past the eave line, and
    // pushed at the back, left and right walls from outside.
    // VH02 L-shaped courtyard house (same pack): from the lane through the open gate, across the yard, up the three steps onto the walk and
    // against the closed door; along the walk to the side wing and back to the jar; across the yard to the side wing; back out through the
    // gate; pushed at the yard walls, the main wing's back and the side wing from outside.
    // VH03 narrow long cottage (same pack): from the side path up the door step against the closed door on the long side; along the
    // east strip from the lane, stopped by the jar's box; into the shed through its open side to its west wall, and inside it up to the
    // firewood; pushed at the lane gable, the west wall, the east wall and the shed's back from outside.
    // RS01 (same pack): the Dondon inn re-textured, exported into art/exports/village-reskin-b: import, size, LODs, the four slots Main / Stone /
    // Wood / Tile, captures; no collision in the source or here, so no walks. RS02 (same pack): the Dondon smithy and materials shop, the same
    // checks, a capture of the forge and anvil (smithy) and of the porch counter (shop) in place of the inn's street side. RS03 (same pack): the Dondon sect gate, the same checks and a capture
    // looking up at the plaque and the bronze fittings from the steps.
    // RS02/RS03 collision (2026-11-10): <ID>_Collision from the build (one fitted box per part a walker can reach, rs_collision.py), walked:
    // gate: up the front steps through the middle bay and down off the back, stopped by the side-bay screens and, from the ground, by the
    // platform edge; smithy: onto the floor from the front and the open right side, stopped by the anvil stump, the forge, the back and
    // the left wall; shop: up the steps against the closed door, along the porch to the counter, pushed at the side and back walls.
    // The smithy's forge embers: <ID>_Emission.png on the Main material (_EmissionMap, HDR white x 3 as the Blender comparison render),
    // checked with two renders of the forge mouth, emission on and off: the centre must be clearly brighter with it on.
    // Work pack 2026-11-09 (B-112h batch B): PS01 old post station, exported into art/exports/roadside-landmarks-b, its own walks: up the
    // three steps onto the hall's plinth and against the door; into the open stall B as far as the feed trough; stopped by the shut gate
    // of stall A and the hanging gate of stall C; stopped by the hitching rail from the road, and round its end to the water trough;
    // pushed at the hall plinth and the stable's plank wall from behind and at the hall plinth from the left.
    // The rest of batch B (same kit): BS01 boundary stone, FS01 field shrine, RI04 scarecrows A/B, FE04 net rack, each pushed at from the front
    // (stops before it); PS02 broken bridge, up the stairs from both road ends, each stopped at its broken edge, and pushed sideways at
    // the balustrade on the deck; BT01 beacon tower, round the outside stair onto the paved top (feet 5.4 m), and pushed at the
    // standing wall from outside. Material slots for these come from model_info's materials (one to four atlases each).
    // Work pack 2026-11-28 (B-150h batch A): VH04 street shop, its own walks: from the street up the step stone into the open right bay
    // and across the shop floor to the back shelves; inside along the floor to the counter's end; along the front under the awning,
    // stopped by the goods set out on the ground; pushed at both gables and the back wall from outside.
    // VH05 house with a side wing round a small yard (same pack, A and B mirrored), its own walks: from the lane across the open yard up the
    // three steps onto the platform, stopped at the closed door; along the platform, stopped by the bench; across the yard up the step stone
    // to the kitchen wing's wall; to the water jar; over the vegetable bed's kerb to the main plinth; along the gap between the two houses,
    // stopped by the firewood; pushed at the main back, the far gable, the wing's outer wall and lane gable from outside. The yard walls are
    // R01 pieces placed by the layout (sockets only), so the lane side is open here.
    // FG01 workshop forge shed (same pack): from the front into the shed, stopped by the anvil's stump; up to the forge front; across
    // from the open left side to the anvil; from the right, stopped by the firewood; from the back, stopped by the tool rack; to the quench
    // trough. The forge's burning coal: Emission map on the Main material, checked with the emission on and off as RS02.
    // Optional: -vhOnly <ID>[,<ID>] on the command line checks only those pieces (the rest of the kit is unchanged).
    // Writes artifacts/village-houses-unity/. Run with -executeMethod YunJing.Editor.VillageHousesModelCheck.Run
    // This is an editor batch check, not play in the game: nothing is placed in the main scene.
    public static class VillageHousesModelCheck
    {
        const string Root = "Assets/YunJing/Generated/VillageHousesB";
        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", ".."));
        static readonly string[] RoadKit = { "PS", "BS", "FS", "RI", "FE", "BT" };
        static bool Road(string id) => RoadKit.Any(k => id.StartsWith(k));
        static bool Qx(string id) => id.StartsWith("H08_") || id.StartsWith("H04_") || id.StartsWith("H02_") || id.StartsWith("H05_") || id.StartsWith("H25_") || id.StartsWith("H16_") || id.StartsWith("H17_") || id.StartsWith("H19_") || id.StartsWith("H20_") || id.StartsWith("H09_") || id.StartsWith("H11_") || id.StartsWith("H12_") || id.StartsWith("H13_") || id.StartsWith("H21_") || id.StartsWith("H24_") || id.StartsWith("H26_");
        static string Exports(string id) => Path.Combine(Repo, "art", "exports", Road(id) ? "roadside-landmarks-b" : id.StartsWith("RS") ? "village-reskin-b" : "village-houses-b");
        static string Out => Path.Combine(Repo, "artifacts", "village-houses-unity");
        static readonly string[] Wanted = { "VL01_LongEmptyHouse", "VL02_MovedInHouse", "VL03_HalfCollapsedHouse", "VL04_DiligentFamilyHouse", "VL05_ElderlyCoupleHouse", "VH01_TwoStoreyHouse", "VH02_LCourtyardHouse", "VH03_NarrowCottage", "VH04_StreetShop", "VH04_StreetShop_B", "VH04_StreetShop_C", "VH05_YardHouse_A", "VH05_YardHouse_B", "H08_Lane1", "H04_TreeYard", "H02_SquareWest", "H05_OldCouple", "H25_NorthEastYard", "H16_NorthRoad1", "H17_NorthRoad2", "H19_CreekHunter", "H20_CreekFisher", "H09_Lane2", "H11_Lane4", "H12_Lane5", "H13_Lane6", "H21_RoadWest1", "H24_RoadEast2", "H26_HerbFarmer", "FG01_ForgeShed", "RS01_TownInn", "RS02_Blacksmith", "RS02_MaterialShop", "RS03_SectGate", "LT01_VillageStoneLantern", "MS01_ClothStall_A", "MS01_ClothStall_B", "MS01_ClothStall_C", "MS01_ClothStall_D", "MS01_ClothStall_E", "MS01_ClothStall_F", "MS01_ClothStall_G", "MS01_ClothStall_H", "MS02_TimberStall_A", "MS02_TimberStall_B", "MS02_TimberStall_C", "YP08_ChiliString_A", "YP08_ChiliString_B", "YP08_ChiliString_C", "YP08_ChiliString_D", "YP08_ChiliString_E", "YP08_ChiliString_F", "YP08_ChiliString_G", "YP08_ChiliString_H", "YP08_CornBunch_A", "YP08_CornBunch_B", "YP08_CornBunch_C", "YP08_CornBunch_D", "YP08_CornBunch_E", "YP08_CornBunch_F", "YP08_GarlicString_A", "YP08_GarlicString_B", "YP08_GarlicString_C", "YP08_GarlicString_D", "YP08_GarlicString_E", "YP08_BambooHat_A", "YP08_BambooHat_B", "YP08_BambooHat_C", "YP08_BambooHat_D", "YP08_BambooHat_E", "YP08_Sieve_A", "YP08_Sieve_B", "YP08_Sieve_C", "YP08_Sieve_D", "YP08_Sieve_E", "YP08_Sieve_F", "YP08_HerbBundle_A", "YP08_HerbBundle_B", "YP08_HerbBundle_C", "YP08_HerbBundle_D", "YP08_HerbBundle_E", "BK01_CarryBasket_A", "BK01_CarryBasket_B", "BK01_CarryBasket_C", "BK01_CarryBasket_D", "BK01_CarryBasket_E", "BK01_CarryBasket_F", "BK01_CarryBasket_G", "BK01_CarryBasket_H", "BK01_CarryBasket_I", "BK01_CarryBasket_J", "BK01_RoundBasket_A", "BK01_RoundBasket_B", "BK01_RoundBasket_C", "BK01_RoundBasket_D", "BK01_RoundBasket_E", "BK01_RoundBasket_F", "BK01_RoundBasket_G", "BK01_RoundBasket_H", "BK01_RoundBasket_I", "BK01_RoundBasket_J", "BK01_ShallowTray_A", "BK01_ShallowTray_B", "BK01_ShallowTray_C", "BK01_ShallowTray_D", "BK01_ShallowTray_E", "BK01_ShallowTray_F", "BK01_ShallowTray_G", "BK01_ShallowTray_H", "BK01_ShallowTray_I", "BK01_ShallowTray_J", "ST01_Beans_A", "ST01_Beans_B", "ST01_Beans_C", "ST01_Beans_D", "ST01_Beans_E", "ST01_Beans_F", "ST01_Beans_G", "ST01_Beans_H", "ST01_Rice_A", "ST01_Rice_B", "ST01_Rice_C", "ST01_Rice_D", "ST01_ChiliTray_A", "ST01_ChiliTray_B", "ST01_ChiliTray_C", "ST01_ChiliTray_D", "ST01_Herb_A", "ST01_Herb_B", "ST01_Herb_C", "ST01_Herb_D", "ST01_Herb_E", "ST01_Herb_F", "ST01_Herb_G", "ST01_Herb_H", "ST01_Herb_I", "ST01_Herb_J", "ST01_Cabbage_A", "ST01_Cabbage_B", "ST01_Radish_A", "ST01_Radish_B", "ST01_Eggplant_A", "ST01_Eggplant_B", "ST01_Pumpkin_A", "ST01_Pumpkin_B", "ST01_Gourd_A", "ST01_Scallion_A", "ST01_Scallion_B", "ST01_BambooShoot_A", "ST01_BambooShoot_B", "ST01_SweetPotato_A", "YP02_DryingRack_A", "YP02_DryingRack_B", "YP02_DryingRack_C", "YP02_DryingRack_D", "YP02_DryingRack_E", "YP02_DryingRack_F", "YP02_DryingRack_G", "YP02_DryingRack_H",
                                            "PS01_OldPostStation", "BS01_BoundaryStone", "FS01_FieldShrine", "RI04_Scarecrow_A", "RI04_Scarecrow_B", "FE04_NetRackMooring", "PS02_BrokenBridge", "BT01_OldBeaconTower" };
        static string[] Slots(string id) => id.StartsWith("LT") || id.StartsWith("MS") ? new[] { "Main" } : id.StartsWith("RS") ? new[] { "Main", "Stone", "Wood", "Tile" } : new[] { "Main", "Stone", "Wood", "RoofTiles" };
        static readonly List<string> Report = new List<string>();
        static int failed;

        [Serializable] class Budget { public int triangles, objects, objects_without_detail, materials; }
        [Serializable] class BudgetPerLod { public Budget LOD0, LOD1, LOD2; }
        [Serializable] class LodTotals { public int LOD0, LOD1, LOD2; }
        [Serializable] class DetailBox { public string prop; public float yaw; public float[] centre_xy, half_m, z; }
        [Serializable] class ModelInfo { public string version, minTier; public float[] dimensions_m, bounds_min_m, bounds_max_m, size_limit_m; public float ground_z_m; public bool collision; public string[] materials; public LodTotals lod_totals; public BudgetPerLod budget_per_lod; public string[] detailObjects; public DetailBox[] detail_collision_boxes; }

        static readonly Dictionary<string, ModelInfo> infos = new Dictionary<string, ModelInfo>();
        static ModelInfo Info(string id)
        {
            if (!infos.TryGetValue(id, out var i)) infos[id] = i = JsonUtility.FromJson<ModelInfo>(File.ReadAllText(Path.Combine(Exports(id), id, "model_info.json")));
            return i;
        }
        static string Fbx(string id) => $"{Root}/{id}/{id}_{Info(id).version}.fbx";
        static string[] SlotsOf(string id)
        {
            var m = Info(id).materials;
            if (m == null || m.Length == 0) return Slots(id);
            return m.Select(x => x.Substring(("M_" + id + "_").Length)).ToArray();
        }
        static void Check(bool ok, string what) { Report.Add((ok ? "PASS " : "FAIL ") + what); if (!ok) failed++; }

        static void UsePipeline()
        {
            var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/YunJing/Generated/URP.asset");
            if (pipeline == null) { ProjectBuilder.Generate(); pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/YunJing/Generated/URP.asset"); }
            if (GraphicsSettings.defaultRenderPipeline != pipeline) GraphicsSettings.defaultRenderPipeline = pipeline;
            if (QualitySettings.renderPipeline != pipeline) QualitySettings.renderPipeline = pipeline;
            pipeline.shadowDistance = 60;
        }

        public static void Run()
        {
            Report.Clear(); failed = 0; infos.Clear();
            UsePipeline();
            if (Directory.Exists(Out)) Directory.Delete(Out, true);
            Directory.CreateDirectory(Out);
            var ids = Wanted.Where(i => File.Exists(Path.Combine(Exports(i), i, "model_info.json"))).ToArray();
            var args = Environment.GetCommandLineArgs(); int oi = Array.IndexOf(args, "-vhOnly");
            if (oi >= 0 && oi + 1 < args.Length) { var only = args[oi + 1].Split(','); ids = ids.Where(only.Contains).ToArray(); }
            Report.Add("INFO checked: " + string.Join(", ", ids.Select(i => $"{i} {Info(i).version}")) + "; not exported yet: " + string.Join(", ", Wanted.Except(ids)));
            foreach (var id in ids) Copy(id);
            AssetDatabase.Refresh();
            foreach (var id in ids) Configure(id);
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Lighting();
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.name = "Placeholder_Ground"; ground.transform.localScale = new Vector3(Mathf.Max(80, ids.Length * 4 + 8), 1, 20);   // the pieces stand 40 m apart from x 0: the ground spans all of them plus 40 m at each end
            ground.transform.position = new Vector3((ids.Length - 1) * 20, -.001f, 0);
            var gm = new Material(Shader.Find("Universal Render Pipeline/Lit")); gm.SetColor("_BaseColor", new Color(.3f, .29f, .24f)); gm.SetFloat("_Smoothness", 0);
            gm.SetFloat("_SpecularHighlights", 0); gm.EnableKeyword("_SPECULARHIGHLIGHTS_OFF");
            gm.SetFloat("_EnvironmentReflections", 0); gm.EnableKeyword("_ENVIRONMENTREFLECTIONS_OFF");
            ground.GetComponent<Renderer>().sharedMaterial = gm;
            for (int n = 0; n < ids.Length; n++)
            {
                var id = ids[n];
                var at = new Vector3(n * 40, -Info(id).ground_z_m, 0);
                var go = Place(id, at); Verify(id, go); Sockets(id, go); placed[id] = go;
                var foot = new Vector3(at.x, 0, at.z); feet[id] = foot;
                bool ps = id.StartsWith("PS01"), prop = Road(id) && !ps;
                bool vh = id.StartsWith("VH"), rs = id.StartsWith("RS");
                bool court = id.StartsWith("VH02_"), lane = id.StartsWith("VH03_"), shop = id.StartsWith("VH04_"), yard = id.StartsWith("VH05_"), lt = id.StartsWith("LT");
                if (lt) LanternChecks(id, go, foot);
                else if (id.StartsWith("MS01")) StallWalks(id, foot);
                else if (id.StartsWith("MS02")) ShedWalks(id, foot);
                else if (id.StartsWith("YP08")) HangChecks(id, go, foot);
                else if (id.StartsWith("BK01")) BasketChecks(id, go, foot);
                else if (id.StartsWith("ST01")) GoodsChecks(id, go, foot);
                else if (id.StartsWith("YP02")) RackWalks(id, go, foot);
                else if (ps) PsWalks(id, foot);
                else if (id.StartsWith("PS02")) BridgeWalks(id, foot);
                else if (id.StartsWith("BT01")) BeaconWalks(id, foot);
                else if (prop) FrontPush(id, foot);
                else if (court) CourtWalks(id, foot);
                else if (lane) LaneWalks(id, foot);
                else if (shop) ShopWalks(id, foot);
                else if (yard) YardWalks(id, foot);
                else if (id.StartsWith("H08_")) QxWalks(id, foot);
                else if (id.StartsWith("H04_")) QxH04Walks(id, foot);
                else if (id.StartsWith("H02_")) QxH02Walks(id, foot);
                else if (id.StartsWith("H05_")) QxH05Walks(id, foot);
                else if (id.StartsWith("H25_")) QxH25Walks(id, foot);
                else if (id.StartsWith("H16_")) QxH16Walks(id, foot);
                else if (id.StartsWith("H17_")) QxH17Walks(id, foot);
                else if (id.StartsWith("H19_")) QxH19Walks(id, foot);
                else if (id.StartsWith("H20_")) QxH20Walks(id, foot);
                else if (id.StartsWith("H09_")) QxH09Walks(id, foot);
                else if (id.StartsWith("H11_")) QxH11Walks(id, foot);
                else if (id.StartsWith("H12_")) QxH12Walks(id, foot);
                else if (id.StartsWith("H13_")) QxH13Walks(id, foot);
                else if (id.StartsWith("H21_")) QxH21Walks(id, foot);
                else if (id.StartsWith("H24_")) QxH24Walks(id, foot);
                else if (id.StartsWith("H26_")) QxH26Walks(id, foot);
                else if (id.StartsWith("FG01")) { ForgeShedWalks(id, foot); ForgeShedGlow(id); }
                else if (vh) { VhDoor(id, foot); VhAlong(id, foot); VhWalls(id, foot); }
                else if (!rs) { UpTheSteps(id, foot); Walls(id, foot); }
                else if (Info(id).collision) RsWalks(id, foot);
                if (id.StartsWith("VL03_")) OverTheRubble(id, foot);
                if (id.StartsWith("VL04_")) AtTheWoodpile(id, foot);
                if (!rs && Info(id).detail_collision_boxes != null && Info(id).detail_collision_boxes.Length > 0) IntoTheProps(id, go, foot);
                var b = LodBounds(go);
                var person = Person(foot + new Vector3(-(b.extents.x + .6f), 0, -2f));
                var both = b; both.Encapsulate(person.GetComponent<Renderer>().bounds);
                float d = both.size.magnitude * 1.25f; var c = both.center;
                Shot(id + "_three_quarter", c, c + new Vector3(.75f, .45f, -.85f).normalized * d, 35);
                Shot(id + "_front", c, c + new Vector3(0, .12f, -1).normalized * d, 35);
                Shot(id + "_back_right", c, c + new Vector3(.85f, .4f, .75f).normalized * d, 35);
                if (Qx(id)) VillageLight(id, c, d);
                person.SetActive(false);
                if (prop)
                {
                    // 1.7 m eye height: a person standing in front of it (and for BT01 on the top, looking out over the breach)
                    float back = Mathf.Max(3.5f, b.extents.z + 2.5f);
                    var eye = foot + new Vector3(-.6f, 1.7f, -(b.extents.z + back));
                    Shot(id + "_eye_1p7", foot + new Vector3(0, Mathf.Min(1.4f, b.size.y * .5f), 0), eye, 50);
                    if (id.StartsWith("BT01"))
                    {
                        var top = foot + new Vector3(-.8f, 5.4f + 1.7f, -.6f);
                        Shot(id + "_eye_1p7_on_top", top + new Vector3(1, -.35f, 1), top, 70);
                        var climb = Person(foot + new Vector3(-.9f, 5.42f, -.3f));
                        Shot(id + "_person_on_top", c, c + new Vector3(-.7f, .45f, -.85f).normalized * d, 35);
                        UnityEngine.Object.DestroyImmediate(climb);
                    }
                    if (id.StartsWith("PS02"))
                    {
                        var stand = Person(foot + new Vector3(-1.45f, 3.5f, 0));
                        Shot(id + "_person_at_gap", c, c + new Vector3(.2f, .3f, -1).normalized * d * .8f, 35);
                        UnityEngine.Object.DestroyImmediate(stand);
                        var ledge = foot + new Vector3(-1.5f, 3.5f + 1.7f, -.3f);
                        Shot(id + "_eye_1p7_at_gap", ledge + new Vector3(1, -.45f, .05f), ledge, 60);
                    }
                }
                // where the player stands at the door (VL / VH / RS); PS01: before the open stall; the road props have no door
                var on = prop ? null : Person(foot + (ps ? new Vector3(3.6f, .02f, -.7f) : rs ? new Vector3(8.3f, 0, 0) : court ? new Vector3(.1f, .4f, .8f) : lane ? new Vector3(2.15f, .125f, -.9f) : shop ? new Vector3(1.9f, .3f, -.55f) : vh ? new Vector3(-.6f, .14f, -2.62f) : new Vector3(-.6f, .54f, -3.1f)));
                var dc = prop ? c : foot + (ps ? new Vector3(3.6f, 1.2f, 1.2f) : rs ? new Vector3(7.6f, 1.6f, 0) : court ? new Vector3(.6f, 1.6f, .5f) : lane ? new Vector3(1.9f, 1.3f, -1.2f) : shop ? new Vector3(.2f, 1.5f, -.6f) : vh ? new Vector3(0, 1.6f, -2.8f) : new Vector3(0, 1.4f, -3.2f));
                if (id.StartsWith("RS01_")) Shot(id + "_street_side", dc, dc + new Vector3(1, .25f, -.55f).normalized * 9f, 40);
                if (id.StartsWith("RS02_Blacksmith")) { var fa = foot + new Vector3(-.6f, .8f, .1f); Shot(id + "_forge_anvil", fa, fa + new Vector3(.6f, .35f, -1).normalized * 4.6f, 40); ForgeGlow(id); ForgeLight(id, go); }
                if (id.StartsWith("RS03_")) { var pq = foot + new Vector3(0, 3.6f, -.5f); Shot(id + "_plaque", pq, pq + new Vector3(.3f, -.45f, -1).normalized * 6f, 40); }
                if (id.StartsWith("RS02_MaterialShop")) { var ct = foot + new Vector3(-2.6f, 1f, -3.4f); Shot(id + "_porch_counter", ct, ct + new Vector3(.45f, .25f, -1).normalized * 4.6f, 40); }
                var porchDir = lane ? new Vector3(1, .3f, -.45f).normalized : new Vector3(.55f, .25f, -1).normalized;   // VH03: its door is on the long east side
                if (ps) Shot(id + "_stable", dc, dc + new Vector3(-.3f, .3f, -1).normalized * 7.5f, 40);
                else if (!prop && !rs && !lt) Shot(id + "_porch", dc, dc + porchDir * 6.5f, 40);
                if (on != null) UnityEngine.Object.DestroyImmediate(on);
                if (id.StartsWith("VL04_"))
                {
                    var wp = foot + new Vector3(4.1f, .5f, -.1f);
                    Shot(id + "_woodpile", wp, wp + new Vector3(1, .35f, -.55f).normalized * 4.2f, 40);
                    var sill = foot + new Vector3(2.2f, 1.1f, -2.86f);
                    Shot(id + "_sill_tray", sill, sill + new Vector3(.25f, .55f, -1).normalized * 1.9f, 40);
                }
                if (court)
                {
                    var yd = foot + new Vector3(-.5f, 1.2f, -1.8f);
                    Shot(id + "_yard", yd, yd + new Vector3(-.7f, .35f, -.8f).normalized * 7.5f, 45);
                    var gate = foot + new Vector3(.8f, 1.4f, -4.6f);
                    Shot(id + "_gate_from_lane", gate, gate + new Vector3(.2f, .15f, -1).normalized * 5.5f, 40);
                }
                else if (lane)
                {
                    var gab = foot + new Vector3(0, 2.2f, -3.8f);
                    Shot(id + "_lane_gable", gab, gab + new Vector3(.3f, .1f, -1).normalized * 7f, 40);
                    var sh = foot + new Vector3(.6f, 1.0f, 3.0f);
                    Shot(id + "_shed", sh, sh + new Vector3(1, .3f, .25f).normalized * 4.5f, 45);
                }
                else if (id.StartsWith("FG01"))
                {
                    var fs = foot + new Vector3(-.4f, 1.0f, .1f);
                    Shot(id + "_front_eye", fs, foot + new Vector3(.8f, 1.6f, -5.5f), 50);
                    var fm = foot + new Vector3(-1.5f, .9f, .6f);
                    Shot(id + "_forge_and_anvil", fm, foot + new Vector3(1.2f, 1.5f, -2.4f), 50);
                }
                else if (yard)
                {
                    float m = id.EndsWith("_B") ? -1 : 1;
                    var yd = foot + new Vector3(m * -.8f, 1.6f, -.6f);
                    Shot(id + "_yard_eye", yd, foot + new Vector3(m * 3.8f, 1.6f, -4.3f), 50);
                    var ln = foot + new Vector3(0, 2.2f, -1f);
                    Shot(id + "_from_lane", ln, foot + new Vector3(m * 7.5f, 2.6f, -11.5f), 40);
                }
                else if (shop)
                {
                    var st = foot + new Vector3(.3f, 2.0f, -.8f);
                    Shot(id + "_street_eye_1p7", st, foot + new Vector3(9.5f, 1.7f, -6.5f), 40);
                    var inside = foot + new Vector3(0, 1.2f, 1.0f);
                    Shot(id + "_shop_inside", inside, foot + new Vector3(.9f, 1.6f, -4.2f), 55);
                }
                else if (vh)
                {
                    var gal = foot + new Vector3(0, 3.5f, -2.7f);
                    Shot(id + "_gallery", gal, gal + new Vector3(.45f, -.05f, -1).normalized * 6.5f, 40);
                }
                if (id.StartsWith("VL05_"))      // Unity (x, up, z) = Blender (x, z, y)
                {
                    var corn = foot + new Vector3(0, 2.95f, -3.46f);
                    Shot(id + "_corn", corn, corn + new Vector3(.3f, -.45f, -1).normalized * 2.6f, 40);
                    var chair = foot + new Vector3(1.36f, .85f, -3.1f);
                    Shot(id + "_chair", chair, chair + new Vector3(-.35f, .3f, -1).normalized * 2.1f, 40);
                    var bon = foot + new Vector3(-1.36f, .85f, -3.0f);
                    Shot(id + "_bonsai", bon, bon + new Vector3(.4f, .3f, -1).normalized * 1.9f, 40);
                    var win = foot + new Vector3(2.35f, 2.0f, -2.6f);
                    Shot(id + "_window_patches", win, win + new Vector3(0, -.05f, -1).normalized * 2.2f, 40);
                }
                var det = go.GetComponentsInChildren<Renderer>(true).Where(r => r.name.Contains("_Detail_")).ToArray();
                if (det.Length > 0)
                {
                    foreach (var r in det) r.enabled = false;
                    if (prop) Shot(id + "_no_detail", c, c + new Vector3(.75f, .45f, -.85f).normalized * d, 35);
                    else Shot(id + "_porch_no_detail", dc, dc + porchDir * 6.5f, 40);
                    foreach (var r in det) r.enabled = true;
                }
                // LOD1 / LOD2 seen from the three-quarter camera (closer than where the group switches to them, so their loss shows).
                // The group is switched off for these: left on it keeps picking LOD0 at this distance and the hand-picked level renders nothing.
                var group = go.GetComponent<LODGroup>(); var lods = group.GetLODs();
                group.enabled = false;
                for (int lv = 1; lv < 3; lv++)
                {
                    for (int k = 0; k < 3; k++) foreach (var r in lods[k].renderers) r.enabled = k == lv;
                    Shot($"{id}_LOD{lv}", c, c + new Vector3(.75f, .45f, -.85f).normalized * d, 35);
                }
                for (int k = 0; k < 3; k++) foreach (var r in lods[k].renderers) r.enabled = true;
                group.enabled = true;
            }
            File.WriteAllText(Path.Combine(Out, "unity-verify-report.txt"), string.Join("\n", Report) + $"\n\nUnity {Application.unityVersion}; failed checks: {failed}; editor batch check only, not placed in the main scene, not played\n");
            Debug.Log("VILLAGE_HOUSES_" + (failed == 0 ? "PASS" : "FAIL") + "\n" + string.Join("\n", Report));
            if (failed > 0 && Application.isBatchMode) EditorApplication.Exit(1);
        }

        // InnGuestRoomBuilder: one model as this check imports it (FBX, atlases, LOD group, MeshCollider), its ground at y = at.y
        internal static GameObject PlaceForDemo(string id, Vector3 at)
        {
            UsePipeline(); infos.Clear(); Copy(id); AssetDatabase.Refresh(); Configure(id);
            return Place(id, at - new Vector3(0, Info(id).ground_z_m, 0));
        }

        static void Copy(string id)
        {
            var src = Path.Combine(Exports(id), id); var dst = Path.Combine(Repo, "apps", "game", Root, id);
            Directory.CreateDirectory(Path.Combine(dst, "Textures"));
            foreach (var old in Directory.GetFiles(dst, "*.fbx").Where(f => !f.EndsWith($"_{Info(id).version}.fbx"))) { File.Delete(old); if (File.Exists(old + ".meta")) File.Delete(old + ".meta"); }
            // a texture the export no longer has (e.g. an earlier version's Emission map) must not stay in the copy and get picked up
            foreach (var old in Directory.GetFiles(Path.Combine(dst, "Textures"), "*.png").Where(f => !File.Exists(Path.Combine(src, "Textures", Path.GetFileName(f))))) { File.Delete(old); if (File.Exists(old + ".meta")) File.Delete(old + ".meta"); }
            foreach (var file in Directory.GetFiles(src, $"{id}_{Info(id).version}.fbx").Concat(Directory.GetFiles(Path.Combine(src, "Textures"), "*.png")))
                File.Copy(file, Path.Combine(dst, file.Substring(src.Length + 1)), true);
        }

        static void Configure(string id)
        {
            var importer = AssetImporter.GetAtPath(Fbx(id)) as ModelImporter;
            if (importer == null) throw new FileNotFoundException("FBX not imported", id);
            importer.bakeAxisConversion = true; importer.isReadable = true;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;     // keeps the FBX slot names (M_<id>_Main ...) to map onto
            importer.materialLocation = ModelImporterMaterialLocation.InPrefab;
            importer.importAnimation = false; importer.importCameras = false; importer.importLights = false; importer.addCollider = false;
            importer.importNormals = ModelImporterNormals.Import;
            importer.SaveAndReimport();
            foreach (var tex in Directory.GetFiles(Path.Combine(Repo, "apps", "game", Root, id, "Textures"), "*.png"))
            {
                var path = $"{Root}/{id}/Textures/{Path.GetFileName(tex)}";
                var ti = AssetImporter.GetAtPath(path) as TextureImporter; if (ti == null) continue;
                bool normal = path.EndsWith("_Normal.png");
                bool data = path.EndsWith("_MetallicSmoothness.png") || path.EndsWith("_Roughness.png") || path.EndsWith("_Metallic.png");
                ti.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                ti.sRGBTexture = !normal && !data; ti.maxTextureSize = 4096;
                ti.wrapMode = path.Contains("_RoofTiles_") ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;   // the atlases are clamped
                ti.SaveAndReimport();
            }
        }

        static Texture2D Tex(string id, string file) => AssetDatabase.LoadAssetAtPath<Texture2D>($"{Root}/{id}/Textures/{file}");

        static string Prefix(string id, string slot) => slot == "Main" ? id : slot == "RoofTiles" ? (id.StartsWith("H04") || id.StartsWith("H02") || id.StartsWith("H05") || id.StartsWith("H25") || id.StartsWith("H16") || id.StartsWith("H17") || id.StartsWith("H19") || id.StartsWith("H20") || id.StartsWith("H09") || id.StartsWith("H11") || id.StartsWith("H12") || id.StartsWith("H13") || id.StartsWith("H21") || id.StartsWith("H24") || id.StartsWith("H26") ? "QX2_RoofTiles" : Qx(id) ? "QX_RoofTiles" : "VL_RoofTiles") : $"{id}_{slot}";

        static Material Mat(string id, string slot)
        {
            var path = $"{Root}/{id}_{slot}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null) { mat = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(mat, path); }
            var p = Prefix(id, slot);
            mat.SetTexture("_BaseMap", Tex(id, p + "_BaseColor.png")); mat.SetColor("_BaseColor", Color.white);
            mat.SetTexture("_BumpMap", Tex(id, p + "_Normal.png")); mat.EnableKeyword("_NORMALMAP");
            mat.SetTexture("_MetallicGlossMap", Tex(id, p + "_MetallicSmoothness.png")); mat.EnableKeyword("_METALLICSPECGLOSSMAP"); mat.SetFloat("_Smoothness", 1);
            var em = Tex(id, p + "_Emission.png");          // RS02 smithy: the forge embers (sRGB, as the BaseColor)
            if (em != null) { mat.SetTexture("_EmissionMap", em); mat.SetColor("_EmissionColor", Color.white * EmissionGain); mat.EnableKeyword("_EMISSION"); mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive; }
            else { mat.SetTexture("_EmissionMap", null); mat.SetColor("_EmissionColor", Color.black); mat.DisableKeyword("_EMISSION"); mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.EmissiveIsBlack; }
            EditorUtility.SetDirty(mat); return mat;
        }

        const float EmissionGain = 3f;      // the strength the Blender comparison render lights the baked emission with

        static readonly Dictionary<string, string> unmapped = new Dictionary<string, string>();

        static GameObject Place(string id, Vector3 position)
        {
            var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Fbx(id)));
            PrefabUtility.UnpackPrefabInstance(go, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            go.transform.position = position;
            var slots = SlotsOf(id); var mats = slots.ToDictionary(s => s, s => Mat(id, s));
            foreach (var s in slots) Check(new[] { "_BaseMap", "_BumpMap", "_MetallicGlossMap" }.All(t => mats[s].GetTexture(t) != null), $"{id}: material {s} has its BaseColor, Normal and MetallicSmoothness textures");
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                if (r.name == id + "_Collision" || r.name == id + "_Detail_Collision") { r.enabled = false; continue; }
                r.sharedMaterials = r.sharedMaterials.Select(m =>
                {
                    var name = m != null ? m.name : "";
                    var slot = slots.OrderByDescending(s => s.Length).FirstOrDefault(s => name.EndsWith("_" + s));
                    if (slot == null) { unmapped[r.name] = name; slot = "Main"; }
                    return mats[slot];
                }).ToArray();
            }
            var cut = new[] { .1f, .035f, .006f };
            var group = go.GetComponent<LODGroup>(); if (group == null) group = go.AddComponent<LODGroup>();
            group.SetLODs(Enumerable.Range(0, 3).Select(i => new LOD(cut[i], go.GetComponentsInChildren<Renderer>(true).Where(r => r.name.EndsWith("_LOD" + i)).ToArray())).ToArray());
            foreach (var col in go.GetComponentsInChildren<MeshFilter>(true).Where(m => m.name == id + "_Collision" || m.name == id + "_Detail_Collision"))
                col.gameObject.AddComponent<MeshCollider>().sharedMesh = col.sharedMesh;
            return go;
        }

        static GameObject Person(Vector3 feet)
        {
            var p = GameObject.CreatePrimitive(PrimitiveType.Capsule); p.name = "Person_1.75m";
            UnityEngine.Object.DestroyImmediate(p.GetComponent<Collider>());
            p.transform.localScale = new Vector3(.45f, .875f, .45f); p.transform.position = feet + Vector3.up * .875f;
            var m = new Material(Shader.Find("Universal Render Pipeline/Lit")); m.SetColor("_BaseColor", new Color(.55f, .57f, .6f)); p.GetComponent<Renderer>().sharedMaterial = m;
            return p;
        }

        static Bounds LodBounds(GameObject go, string suffix = "_LOD0")
        {
            var rs = go.GetComponentsInChildren<Renderer>(true).Where(r => r.name.EndsWith(suffix)).ToArray();
            var b = rs[0].bounds; foreach (var r in rs) b.Encapsulate(r.bounds); return b;
        }

        static void Verify(string id, GameObject go)
        {
            var info = Info(id);
            var b = LodBounds(go); var o = go.transform.position;
            float[] want = info.dimensions_m; Vector3 size = b.size;
            float dx = Mathf.Abs(size.x - want[0]), dy = Mathf.Abs(size.z - want[1]), dz = Mathf.Abs(size.y - want[2]);
            Check(dx < .002f && dy < .002f && dz < .002f, $"{id}: imported size {size.x:F3} x {size.z:F3} x {size.y:F3} m matches model_info (max error {Mathf.Max(dx, dy, dz) * 1000:F1} mm)");
            var lo = b.min - o; var hi = b.max - o;
            float e = Mathf.Max(Mathf.Abs(lo.x - info.bounds_min_m[0]), Mathf.Abs(lo.z - info.bounds_min_m[1]), Mathf.Abs(lo.y - info.bounds_min_m[2]),
                                Mathf.Abs(hi.x - info.bounds_max_m[0]), Mathf.Abs(hi.z - info.bounds_max_m[1]), Mathf.Abs(hi.y - info.bounds_max_m[2]));
            Check(e < .002f, $"{id}: bounds about the origin {lo.x:F3}..{hi.x:F3}, {lo.z:F3}..{hi.z:F3}, {lo.y:F3}..{hi.y:F3} m equal model_info (max error {e * 1000:F1} mm)");
            Report.Add($"INFO {id}: minTier {info.minTier}");
            var lod = go.GetComponent<LODGroup>();
            Check(lod != null && lod.GetLODs().Length == 3 && lod.GetLODs().All(l => l.renderers.Length > 0), $"{id}: LODGroup with 3 filled levels");
            var mfs = go.GetComponentsInChildren<MeshFilter>(true);
            int tri(string s) => mfs.Where(m => m.name.EndsWith(s)).Sum(m => m.sharedMesh.triangles.Length / 3);
            int objs(string s) => mfs.Count(m => m.name.EndsWith(s));
            Check(tri("_LOD0") == info.lod_totals.LOD0 && tri("_LOD1") == info.lod_totals.LOD1 && tri("_LOD2") == info.lod_totals.LOD2,
                  $"{id}: imported LOD triangles {tri("_LOD0")}/{tri("_LOD1")}/{tri("_LOD2")} equal model_info {info.lod_totals.LOD0}/{info.lod_totals.LOD1}/{info.lod_totals.LOD2}");
            if (info.budget_per_lod != null && info.budget_per_lod.LOD0 != null)
            {
                var bl = new[] { info.budget_per_lod.LOD0, info.budget_per_lod.LOD1, info.budget_per_lod.LOD2 };
                Check(Enumerable.Range(0, 3).All(i => objs("_LOD" + i) == bl[i].objects), $"{id}: objects per LOD {objs("_LOD0")}/{objs("_LOD1")}/{objs("_LOD2")} equal model_info {bl[0].objects}/{bl[1].objects}/{bl[2].objects}");
            }
            // every non-Detail LOD0 object together (PS02 exports its balustrade as its own object, PS02_BrokenBridge_Rail_LOD0)
            var bodies = go.GetComponentsInChildren<Renderer>(true).Where(r => r.name.EndsWith("_LOD0") && !r.name.Contains("_Detail_")).ToArray();
            var names = bodies.SelectMany(r => r.sharedMaterials.Select(m => m.name)).Distinct().ToArray();
            var slots = SlotsOf(id);
            Check(names.Length == slots.Length && slots.All(s => names.Contains($"{id}_{s}")),
                  $"{id}: the LOD0 objects ({string.Join(", ", bodies.Select(r => r.name))}) carry the {slots.Length} material slot(s) {string.Join(" / ", slots)}, each mapped from its FBX slot name ({string.Join(", ", names)})");
            Check(!unmapped.Keys.Any(k => k.StartsWith(id)), $"{id}: every FBX material slot name was recognised" + (unmapped.Count > 0 ? " (unmapped: " + string.Join("; ", unmapped.Select(kv => kv.Key + "=" + kv.Value)) + ")" : ""));
            foreach (var d in info.detailObjects ?? new string[0])
            {
                // FE04's net (Detail_Net) is twine that is never decimated: it is whole at LOD0, the main net alone at LOD1, and left out of LOD2
                bool net = d.EndsWith("_Detail_Net"); int levels = net ? 2 : 3;
                Check(Enumerable.Range(0, levels).All(i => mfs.Any(m => m.name == $"{d}_LOD{i}")) && (!net || !mfs.Any(m => m.name == $"{d}_LOD2")),
                      $"{id}: {d} present at LOD0/{(net ? "1 (left out of LOD2 by design)" : "1/2")} as its own object (can be switched off)");
            }
            var col = go.GetComponentsInChildren<MeshCollider>(true).FirstOrDefault(c => c.name == id + "_Collision");
            if (!info.collision) Report.Add($"INFO {id}: no collision mesh (as its source); not walked");
            else Check(col != null && col.sharedMesh.triangles.Length > 0, $"{id}: {id}_Collision imported as MeshCollider ({(col ? col.sharedMesh.triangles.Length / 3 : 0)} triangles), renderer hidden");
            if (col != null)
            {   // the collider stays inside the piece's size limit about its origin (invisible blockers, such as PS02's 1.1 m stop at the gap, may rise above the visible model)
                var box = col.bounds; var lim = info.size_limit_m;
                // within the model bounds (+0.1 m), or within the size-limit box centred on the model's footprint (VL houses: the origin is not the footprint centre)
                var near = b; near.Expand(.1f);
                bool hasLim = lim != null && lim.Length == 3;
                Bounds LimAt(float cx, float cz) => new Bounds(new Vector3(cx, o.y + lim[2] / 2, cz), new Vector3(lim[0], lim[2], lim[1]) + Vector3.one * .02f);
                bool In(Bounds k) => k.Contains(box.min) && k.Contains(box.max);
                bool inNear = In(near), inOrigin = hasLim && In(LimAt(o.x, o.z)), inFoot = hasLim && In(LimAt(b.center.x, b.center.z));
                // BK01 baskets: the collider is taken up to 0.5 m on purpose (see BasketChecks), so only its footprint is held to the size limit
                var raisedLim = hasLim ? new Bounds(new Vector3(b.center.x, o.y + .255f, b.center.z), new Vector3(lim[0] + .02f, .53f, lim[1] + .02f)) : default;
                bool inRaised = hasLim && id.StartsWith("BK01_") && In(raisedLim);
                Check(inNear || inOrigin || inFoot || inRaised, $"{id}: the collider ({box.min - o} .. {box.max - o}) stays {(inNear ? "on the model (bounds + 0.1 m)" : inRaised && !inOrigin && !inFoot ? $"inside the {lim[0]} x {lim[1]} m footprint limit, up to 0.5 m (a basket's collider is raised above the walker's step)" : hasLim ? $"inside the {lim[0]} x {lim[1]} x {lim[2]} m size limit ({(inOrigin ? "about the origin" : "about the footprint centre")})" : "on the model")}");
            }
            if (info.detail_collision_boxes != null && info.detail_collision_boxes.Length > 0)
            {
                var dcol = go.GetComponentsInChildren<MeshCollider>(true).FirstOrDefault(c => c.name == id + "_Detail_Collision");
                var dr = go.GetComponentsInChildren<Renderer>(true).FirstOrDefault(r => r.name == id + "_Detail_Collision");
                Check(dcol != null && dcol.sharedMesh.triangles.Length / 3 == 12 * info.detail_collision_boxes.Length && (dr == null || !dr.enabled),
                      $"{id}: {id}_Detail_Collision imported as its own MeshCollider ({(dcol ? dcol.sharedMesh.triangles.Length / 3 : 0)} triangles = {info.detail_collision_boxes.Length} boxes: {string.Join(", ", info.detail_collision_boxes.Select(x => x.prop))}), renderer hidden");
            }
            Check(!go.GetComponentsInChildren<Renderer>(true).Any(r => r.enabled && r.sharedMaterials.Any(m => m == null || m.shader.name.Contains("Error"))), $"{id}: no missing or error shaders");
            if (Tex(id, id + "_Emission.png") != null)
            {
                var mm = Mat(id, "Main");
                Check(mm.IsKeywordEnabled("_EMISSION") && mm.GetTexture("_EmissionMap") == Tex(id, id + "_Emission.png") && mm.GetColor("_EmissionColor").maxColorComponent >= EmissionGain - .01f,
                      $"{id}: {mm.name} emits through {id}_Emission.png (_EMISSION on, _EmissionColor x {mm.GetColor("_EmissionColor").maxColorComponent:F1})");
            }
            foreach (var t in Directory.GetFiles(Path.Combine(Repo, "apps", "game", Root, id, "Textures"), "*_BaseColor.png"))
            {
                var tex = Tex(id, Path.GetFileName(t)); if (tex != null) Report.Add($"INFO {id}: texture {tex.name} {tex.width}x{tex.height} (+ Normal, MetallicSmoothness of the same size)");
            }
        }

        static void Sockets(string id, GameObject go)
        {
            var text = File.ReadAllText(Path.Combine(Exports(id), id, "model_info.json"));
            int a = text.IndexOf("\"sockets_blender_xyz\""); if (a < 0) { Report.Add($"INFO {id}: no sockets in model_info"); return; }
            int b = text.IndexOf('{', a), e = text.IndexOf('}', b);
            var o = go.transform.position; float worst = 0; int found = 0, wanted = 0;
            foreach (var entry in text.Substring(b + 1, e - b - 1).Split(new[] { "]," }, StringSplitOptions.RemoveEmptyEntries))
            {
                var kv = entry.Split(':'); var name = kv[0].Trim().Trim('"', ' ', (char)10, (char)13);
                var v = kv[1].Replace("[", "").Replace("]", "").Split(',').Select(x => float.Parse(x.Trim(), System.Globalization.CultureInfo.InvariantCulture)).ToArray();
                wanted++;
                var t = go.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == name); if (t == null) continue;
                found++; var p = t.position - o; worst = Mathf.Max(worst, Vector3.Distance(p, new Vector3(v[0], v[2], v[1])));
            }
            Check(found == wanted && worst < .002f, $"{id}: {found}/{wanted} socket empties imported at the model_info positions (max error {worst * 1000:F1} mm)");
        }

        static CharacterController Walker()
        {
            var body = new GameObject("Walker_1.75m"); var cc = body.AddComponent<CharacterController>();
            cc.height = 1.75f; cc.radius = .25f; cc.center = new Vector3(0, .875f, 0); cc.stepOffset = .3f; cc.slopeLimit = 45; cc.skinWidth = .02f;
            return cc;
        }

        static Vector2 Stroll(CharacterController cc, Vector3 o, Vector3 dir, int n)
        {
            float lo = 99, hi = -99;
            for (int f = 0; f < n; f++)
            {
                cc.Move(dir * (1.4f / 60f) + Vector3.down * (9.8f / 60f));
                var p = cc.transform.position - o;
                if (f > 20) { lo = Mathf.Min(lo, p.y); hi = Mathf.Max(hi, p.y); }
            }
            return new Vector2(lo, hi);
        }

        // from the path 1 m in front of the bottom step: up the three 0.18 m steps onto the 0.54 m porch, then against the closed door
        static void UpTheSteps(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            foreach (float x in new[] { -.6f, 0f, .6f })
            {
                cc.transform.position = o + new Vector3(x, .02f, -5.7f); Physics.SyncTransforms();
                var feet = Stroll(cc, o, Vector3.forward, 260); var end = cc.transform.position - o;
                Check(Mathf.Abs(end.y - .54f) < .04f && end.z > -3.0f && end.z < -2.61f - .2f && Mathf.Abs(end.x - x) < .15f,
                      $"{id}: walker on x {x:F1} climbs the steps onto the porch and stops at the closed door (end z {end.z:F2} m, feet {end.y:F3} m, highest {feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // pushed at the back, left and right walls from outside (on the ground): stops outside the wall line (2.61 / 3.61 m)
        static void Walls(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, Func<Vector3, bool> ok)>
            {
                ("back wall", new Vector3(-1.5f, .02f, 4.6f), Vector3.back, p => p.z > 2.61f + .2f),
                ("back wall", new Vector3(1.8f, .02f, 4.6f), Vector3.back, p => p.z > 2.61f + .2f),
                ("left wall", new Vector3(-5.6f, .02f, 0f), Vector3.right, p => p.x < -3.61f - .2f),
            };
            if (!id.StartsWith("VL03_")) tests.Add(("right wall", new Vector3(5.6f, .02f, 0f), Vector3.left, p => p.x > 3.61f + .2f));
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, 240); var end = cc.transform.position - o;
                Check(t.ok(end), $"{id}: a walker pushed at the {t.what} from outside stops outside it (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // VL03: from outside the fallen right wall, three lines across the heap: up the rubble ramp, stopped at the old wall line,
        // then back down the way it came (it is not caught in the heap)
        static void OverTheRubble(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            foreach (float z in new[] { -.4f, .5f, 1.4f })
            {
                cc.transform.position = o + new Vector3(6.0f, .02f, z); Physics.SyncTransforms();
                var feet = Stroll(cc, o, Vector3.left, 260); var mid = cc.transform.position - o;
                Stroll(cc, o, Vector3.right, 260); var back = cc.transform.position - o;
                Check(mid.x > 3.61f + .2f && back.x > 5.5f && back.y < .05f,
                      $"{id}: on z {z:F1} a walker goes up the rubble, stops outside the fallen wall's line (x {mid.x:F2} m, feet up to {feet.y:F3} m) and walks back off it (x {back.x:F2} m, feet {back.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // VL04: the woodpile outside the right gable (x 3.86-4.34, z -1.52..1.32, collision top 0.78 m, higher than the 0.3 m step offset):
        // walkers pushed at it from outside on three lines stop outside it and stay on the ground (nobody climbs the logs)
        static void AtTheWoodpile(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            foreach (float z in new[] { -1.2f, 0f, 1.0f })
            {
                cc.transform.position = o + new Vector3(6.0f, .02f, z); Physics.SyncTransforms();
                var feet = Stroll(cc, o, Vector3.left, 260); var end = cc.transform.position - o;
                Check(end.x > 4.34f + .2f && feet.y < .05f,
                      $"{id}: on z {z:F1} a walker pushed at the woodpile from outside stops outside it (x {end.x:F2} m) and stays on the ground (feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // VL04/VL05: on the porch (feet 0.54 m), two lines 0.1 m apart pushed level at each Detail_Small prop from its open side (the rack
        // and the bonsai from the door side, the chair from the door side too: the bench is behind it). With <ID>_Detail_Collision on the
        // walker stops with its 0.25 m capsule touching the prop's box (gap to the box 0.2-0.32 m from the capsule axis) and stays on the
        // porch floor; with that collider switched off (as with Detail_Small at low quality) the same line walks on past the prop's centre.
        static void IntoTheProps(string id, GameObject go, Vector3 o)
        {
            var dcol = go.GetComponentsInChildren<MeshCollider>(true).FirstOrDefault(c => c.name == id + "_Detail_Collision");
            if (dcol == null) { Check(false, $"{id}: no {id}_Detail_Collision to walk into"); return; }
            Physics.SyncTransforms(); var cc = Walker();
            foreach (var bx in Info(id).detail_collision_boxes)
            {
                float ca = Mathf.Cos(bx.yaw), sa = Mathf.Sin(bx.yaw), cx = bx.centre_xy[0], cy = bx.centre_xy[1];
                float gap(Vector3 q)    // distance in plan from q (relative to o; Unity x, z = Blender x, y) to the turned box
                {
                    float dx = q.x - cx, dy = q.z - cy, u = dx * ca + dy * sa, v = -dx * sa + dy * ca;
                    float ou = Mathf.Max(0, Mathf.Abs(u) - bx.half_m[0]), ov = Mathf.Max(0, Mathf.Abs(v) - bx.half_m[1]);
                    return Mathf.Sqrt(ou * ou + ov * ov);
                }
                float reachX = Mathf.Abs(bx.half_m[0] * ca) + Mathf.Abs(bx.half_m[1] * sa);   // the box's half width along x
                float side = cx < 0 ? 1 : -1;                                                // the door side: towards x = 0
                var dir = new Vector3(-side, 0, 0);
                foreach (float dz in new[] { 0f, .1f })
                {
                    var start = new Vector3(cx + side * (reachX + 1.0f), .56f, cy + dz);
                    dcol.enabled = true; cc.transform.position = o + start; Physics.SyncTransforms();
                    var feet = Stroll(cc, o, dir, 150); var end = cc.transform.position - o; float g = gap(end);
                    Check(g > .2f && g < .32f && Mathf.Abs(feet.y - .54f) < .04f && Mathf.Abs(feet.x - .54f) < .04f,
                          $"{id}: on the porch at z {start.z:F2} a walker pushed at the {bx.prop} stops at its collision box (capsule axis {g:F3} m from the box, x {end.x:F2} m) and stays on the floor (feet {feet.x:F3}-{feet.y:F3} m)");
                    dcol.enabled = false; cc.transform.position = o + start; Physics.SyncTransforms();
                    Stroll(cc, o, dir, 150); var through = cc.transform.position - o;
                    Check(side * (through.x - cx) < 0,
                          $"{id}: with {id}_Detail_Collision switched off the same walker goes on past the {bx.prop} (x {through.x:F2} m, prop centre x {cx:F2} m)");
                }
            }
            dcol.enabled = true;
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // PS01 (Unity x, up, z = Blender x, z, y): hall plinth y -1.3..4.25 m, 0.4 m high, three steps at x -3; hall front wall z -0.5;
        // stable posts on z 0.2, stall gates z 1.36 (A x 0.76..2.59 shut, C x 4.66..6.24 hanging), stall B open to the troughs (z 3.68);
        // hitching rail z -4.5 (x -1.7..5.1), stone water trough x 4.78..6.22, z -1.3..-0.7; stable plank wall z 4.32
        static void PsWalks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, Func<Vector3, Vector2, bool> ok)>
            {
                ("from the yard up the three steps onto the hall plinth stops at the door", new Vector3(-3f, .02f, -4f), Vector3.forward,
                    (p, f) => p.y > .36f && p.y < .46f && p.z > -.9f && p.z < -.68f),
                ("into the open stall B stops at the feed trough", new Vector3(3.6f, .02f, -3.5f), Vector3.forward, (p, f) => p.z > 3.25f && p.z < 3.5f && f.y < .16f),
                ("at the shut gate of stall A stops before it", new Vector3(1.7f, .02f, -3.5f), Vector3.forward, (p, f) => p.z > .95f && p.z < 1.15f),
                ("at the hanging gate of stall C stops before it", new Vector3(5.4f, .02f, -.3f), Vector3.forward, (p, f) => p.z > .95f && p.z < 1.15f),
                ("from the road at the hitching rail stops before it", new Vector3(2f, .02f, -6.5f), Vector3.forward, (p, f) => p.z > -4.95f && p.z < -4.78f && f.y < .05f),
                ("from the road round the rail's end reaches the water trough", new Vector3(5.75f, .02f, -6.5f), Vector3.forward, (p, f) => p.z > -1.65f && p.z < -1.48f && f.y < .06f),
                ("pushed at the hall plinth from behind stops outside it", new Vector3(-3f, .02f, 6.5f), Vector3.back, (p, f) => p.z > 4.4f && f.y < .05f),
                ("pushed at the stable's plank wall from behind stops outside it", new Vector3(3.6f, .02f, 6.5f), Vector3.back, (p, f) => p.z > 4.45f && f.y < .05f),
                ("pushed at the hall plinth from the left stops outside it", new Vector3(-9f, .02f, 1.8f), Vector3.right, (p, f) => p.x < -6.7f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, 400); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {end.y:F3} m, lowest-highest {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // BS01 / FS01 / RI04 / FE04: three lines from 2.5 m in front (Unity -z = Blender -Y, the front) pushed straight at the piece:
        // each stops in front of the origin (nobody walks through it) and stays on the ground or the piece's own low step
        static void FrontPush(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker(); var info = Info(id);
            float front = info.bounds_min_m[1];
            float[] xs = id.StartsWith("FE04") ? new[] { -.95f, 0f, .9f } : new[] { -.08f, 0f, .08f };
            foreach (float x in xs)
            {
                cc.transform.position = o + new Vector3(x, .02f, front - 2.5f); Physics.SyncTransforms();
                var feet = Stroll(cc, o, Vector3.forward, 300); var end = cc.transform.position - o;
                Check(end.z < -.1f && feet.y < .45f,
                      $"{id}: a walker on x {x:F2} pushed at it from the front stops in front of it (end z {end.z:F2} m, front face z {front:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // PS02 (Unity x, up, z = Blender x, z, y): road ends at x -6.95 / 6.95 (ground), 20 risers of 0.175 m up to the deck at 3.5 m;
        // the left half breaks at x -0.95, the right at 1.35 (gap 2.3 m), each edge fenced by an invisible 1.1 m lip in the collision.
        // Up each stair on three lines: the walker climbs and stops at the broken edge, high on the bridge (nobody walks into the gap);
        // then from there pushed sideways at the balustrade: it stays on the deck (|z| < 1.52 m) and does not fall off.
        static void BridgeWalks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            foreach (var (side, edge) in new[] { (-1f, -.95f), (1f, 1.35f) })
                foreach (float z in new[] { -.6f, 0f, .6f })
                {
                    cc.transform.position = o + new Vector3(side * 8.6f, .02f, z); Physics.SyncTransforms();
                    var feet = Stroll(cc, o, new Vector3(-side, 0, 0), 700); var end = cc.transform.position - o;
                    Check(side * end.x > side * edge && Mathf.Abs(end.x - edge) < 1.0f && end.y > 3.0f,
                          $"{id}: from the {(side < 0 ? "left" : "right")} road end on z {z:F1} a walker climbs the stair and stops at the broken edge (end x {end.x:F2} m, edge {edge:F2} m, feet {end.y:F3} m)");
                    if (z == 0f)
                        foreach (float dz in new[] { -1f, 1f })
                        {
                            var at = cc.transform.position; Stroll(cc, o, new Vector3(0, 0, dz), 200); var s2 = cc.transform.position - o;
                            Check(Mathf.Abs(s2.z) < 1.52f && s2.y > 3.0f,
                                  $"{id}: on the {(side < 0 ? "left" : "right")} half near the edge a walker pushed sideways ({(dz < 0 ? "front" : "back")}) stays inside the balustrade (z {s2.z:F2} m, feet {s2.y:F3} m)");
                            cc.transform.position = at; Physics.SyncTransforms();
                        }
                }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // BT01: the stair runs round the outside of the wall clockwise from -100 deg (front) to -240 deg (back-left), 27 risers of
        // 0.2 m, 0.9 m wide on the wall face (radius 2.75 m at the foot, 2.45 m at the 5.4 m top). The walker follows its middle line
        // (steered along the tangent, pulled to the middle radius), and at the end turns in onto the paved top: feet at 5.4 m, inside
        // the wall. Then pushed at the standing wall from outside at -60 deg (between the stair foot and the breach): stops outside it.
        static void BeaconWalks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            float th0 = -100 * Mathf.Deg2Rad, th1 = -240 * Mathf.Deg2Rad;
            float rad(float z) => 2.75f + (2.45f - 2.75f) * Mathf.Clamp(z, 0, 5.4f) / 5.4f;
            float a0 = th0 + 12 * Mathf.Deg2Rad;
            cc.transform.position = o + new Vector3(Mathf.Cos(a0) * 3.2f, .02f, Mathf.Sin(a0) * 3.2f); Physics.SyncTransforms();
            float unwrapped = a0, prev = a0, lowest = 99, highest = -99; int f = 0;
            for (; f < 1400 && unwrapped > th1 + 4 * Mathf.Deg2Rad; f++)      // stop on the last treads (the stair ends at -240 deg; past it the walker steps off into the air)
            {
                var p = cc.transform.position - o; float phi = Mathf.Atan2(p.z, p.x);
                float dphi = Mathf.DeltaAngle(prev * Mathf.Rad2Deg, phi * Mathf.Rad2Deg) * Mathf.Deg2Rad; unwrapped += dphi; prev = phi;
                float rho = new Vector2(p.x, p.z).magnitude, want = rad(p.y) + .45f;
                var tangent = new Vector3(Mathf.Sin(phi), 0, -Mathf.Cos(phi)); var radial = new Vector3(Mathf.Cos(phi), 0, Mathf.Sin(phi));
                var dir = (tangent + radial * Mathf.Clamp((want - rho) * 2f, -.6f, .6f)).normalized;
                cc.Move(dir * (1.4f / 60f) + Vector3.down * (9.8f / 60f));
                if (f > 20) { lowest = Mathf.Min(lowest, p.y); highest = Mathf.Max(highest, p.y); }
            }
            var atEnd = cc.transform.position - o;
            Check(atEnd.y > 5.0f, $"{id}: a walker follows the outside stair from the foot round to its top (turned {(a0 - unwrapped) * Mathf.Rad2Deg:F0} deg in {f} frames, feet now {atEnd.y:F3} m)");
            var inward = -new Vector3(atEnd.x, 0, atEnd.z).normalized;
            var feet = Stroll(cc, o, inward, 110); var end = cc.transform.position - o; float r = new Vector2(end.x, end.z).magnitude;
            Check(Mathf.Abs(end.y - 5.4f) < .08f && r < 2.0f,
                  $"{id}: from the stair head it steps onto the paved top and stands there (radius {r:F2} m, feet {end.y:F3} m, while crossing {feet.x:F3}-{feet.y:F3} m)");
            Stroll(cc, o, Vector3.zero, 60); var still = cc.transform.position - o;
            Check(Mathf.Abs(still.y - end.y) < .02f, $"{id}: standing still on the top it stays there (feet {still.y:F3} m)");
            float aw = -60 * Mathf.Deg2Rad;
            cc.transform.position = o + new Vector3(Mathf.Cos(aw) * 3.9f, .02f, Mathf.Sin(aw) * 3.9f); Physics.SyncTransforms();
            var f2 = Stroll(cc, o, -new Vector3(Mathf.Cos(aw), 0, Mathf.Sin(aw)), 240); var e2 = cc.transform.position - o;
            float r2 = new Vector2(e2.x, e2.z).magnitude;
            Check(r2 > 2.75f && f2.y < .1f, $"{id}: pushed at the standing wall from outside (-60 deg) a walker stops outside it (radius {r2:F2} m, feet {f2.x:F3}-{f2.y:F3} m)");
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // VH01: from the path 2.4 m in front of the wall on three lines, up the 0.14 m entry step and against the closed door
        // (stone face at z -2.39 m; the walker stops on the step, about 0.27 m out from it)
        static void VhDoor(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            foreach (float x in new[] { -.6f, 0f, .6f })
            {
                cc.transform.position = o + new Vector3(x, .02f, -4.8f); Physics.SyncTransforms();
                var feet = Stroll(cc, o, Vector3.forward, 220); var end = cc.transform.position - o;
                Check(end.y > .12f && end.y < .3f && end.z > -2.8f && end.z < -2.55f && Mathf.Abs(end.x - x) < .15f,
                      $"{id}: walker on x {x:F1} steps up the entry step and stops at the closed door (end z {end.z:F2} m, feet {end.y:F3} m, highest {feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // VH01: under the gallery (z -2.7 m, the deck is 2.65 m up) from each end the walker keeps its feet on the ground and is stopped only by
        // the firewood (x -1.68) or the small jar (x 2.01); 0.75 m further out (z -3.45, under the eave line) it walks the whole front
        static void VhAlong(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, Func<Vector3, bool> ok)>
            {
                ("under the gallery from the left, to the firewood", new Vector3(-5.5f, .02f, -2.7f), Vector3.right, p => p.x < -1.68f - .2f && p.x > -1.68f - .4f),
                ("under the gallery from the right, to the small jar", new Vector3(5.5f, .02f, -2.7f), Vector3.left, p => p.x > 2.01f + .2f && p.x < 2.01f + .4f),
                ("along the front under the eave line", new Vector3(-5.5f, .02f, -3.45f), Vector3.right, p => p.x > 4.5f && Mathf.Abs(p.z + 3.45f) < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, 600); var end = cc.transform.position - o;   // 600 frames = 14 m: the eave-line walk is 10 m
                Check(t.ok(end) && feet.y < .05f, $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // VH01: pushed at the back, left and right walls from outside: stops outside the footing (back z 2.42, sides x -/+3.32 m)
        static void VhWalls(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, Func<Vector3, bool> ok)>
            {
                ("back wall", new Vector3(-1.5f, .02f, 4.6f), Vector3.back, p => p.z > 2.42f + .2f),
                ("back wall", new Vector3(1.8f, .02f, 4.6f), Vector3.back, p => p.z > 2.42f + .2f),
                ("left wall", new Vector3(-5.6f, .02f, 0f), Vector3.right, p => p.x < -3.32f - .2f),
                ("right wall", new Vector3(5.6f, .02f, 0f), Vector3.left, p => p.x > 3.32f + .2f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, 240); var end = cc.transform.position - o;
                Check(t.ok(end) && feet.y < .05f, $"{id}: a walker pushed at the {t.what} from outside stops outside it (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // VH02 (Unity x, up, z = Blender x, z, y): gate opening x 0.35..1.25 in the front yard wall (face z -4.77); steps at x 0.6 from z -0.95 up to
        // the 0.4 m walk (z -0.05..1.15), closed main wing from z 1.15; side wing block x 2.65..5.45, z -4.45..1.15; jar box on the walk x -5.1..-4.4;
        // left yard wall face x -5.87; main wing back z 4.45.
        static void CourtWalks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("from the lane through the open gate, across the yard, up the three steps onto the walk, stopped at the closed door",
                    new Vector3(.8f, .02f, -6.5f), Vector3.forward, 450, (p, f) => p.z > .8f && p.z < .95f && Mathf.Abs(p.y - .4f) < .03f),
                ("along the walk from the jar end to the side wing (passes the columns, stays on the 0.4 m walk)",
                    new Vector3(-3.8f, .42f, .75f), Vector3.right, 450, (p, f) => p.x > 2.3f && p.x < 2.45f && Mathf.Abs(f.x - .4f) < .03f && Mathf.Abs(f.y - .4f) < .03f),
                ("back along the walk, stopped by the jar's box",
                    new Vector3(2.0f, .42f, .75f), Vector3.left, 450, (p, f) => p.x > -4.4f + .2f && p.x < -4.4f + .35f && Mathf.Abs(f.x - .4f) < .03f),
                ("across the yard to the side wing's wall by its door",
                    new Vector3(-2f, .02f, -2.0f), Vector3.right, 300, (p, f) => p.x > 2.65f - .35f && p.x < 2.65f - .2f && f.y < .05f),
                ("from the yard back out through the gate to the lane",
                    new Vector3(.8f, .02f, -2f), Vector3.back, 300, (p, f) => p.z < -5.5f && f.y < .05f),
                ("pushed at the front yard wall from the lane", new Vector3(-3f, .02f, -6.5f), Vector3.forward, 200, (p, f) => p.z < -4.77f - .2f && p.z > -4.77f - .35f && f.y < .05f),
                ("pushed at the left yard wall from outside", new Vector3(-7.5f, .02f, -2f), Vector3.right, 200, (p, f) => p.x < -5.87f - .2f && p.x > -5.87f - .35f && f.y < .05f),
                ("pushed at the main wing's back from outside", new Vector3(0f, .02f, 6.5f), Vector3.back, 200, (p, f) => p.z > 4.45f + .2f && p.z < 4.45f + .35f && f.y < .05f),
                ("pushed at the side wing's right wall from outside", new Vector3(7.5f, .02f, -2f), Vector3.left, 200, (p, f) => p.x > 5.45f + .2f && p.x < 5.45f + .35f && f.y < .05f),
                ("pushed at the side wing's front gable from the lane", new Vector3(4.05f, .02f, -6.5f), Vector3.forward, 200, (p, f) => p.z < -4.45f - .2f && p.z > -4.45f - .35f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // VH03 (Unity x, up, z = Blender x, z, y): house block on its footing x -1.95..1.95, z -3.95..2.15 (door closed, flush with the footing);
        // door step x 1.95..2.29, z -1.5..-0.3, top 0.125 m; shed open to the east: back wall z 3.88..4.05, west wall inner face x -1.58,
        // firewood stack x -1.62..1.22, z 3.33..3.88; jar box x 1.97..2.42, z -3.3..-2.8.
        static void LaneWalks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("from the side path up the step to the closed door on the long side (stands on the 0.125 m step)",
                    new Vector3(4.5f, .02f, -.9f), Vector3.left, 300, (p, f) => p.x > 1.95f + .2f && p.x < 1.95f + .35f && Mathf.Abs(p.y - .125f) < .03f),
                ("along the east strip from the lane, stopped by the jar's box",
                    new Vector3(2.3f, .02f, -6.5f), Vector3.forward, 300, (p, f) => p.z < -3.3f - .2f && p.z > -3.3f - .35f && f.y < .05f),
                ("pushed at the lane gable from the lane", new Vector3(0f, .02f, -6.5f), Vector3.forward, 200, (p, f) => p.z < -3.95f - .2f && p.z > -3.95f - .35f && f.y < .05f),
                ("pushed at the west wall from outside", new Vector3(-4.5f, .02f, -1f), Vector3.right, 200, (p, f) => p.x < -1.95f - .2f && p.x > -1.95f - .35f && f.y < .05f),
                ("pushed at the east wall behind the door from outside", new Vector3(4.5f, .02f, 1.5f), Vector3.left, 200, (p, f) => p.x > 1.95f + .2f && p.x < 1.95f + .35f && f.y < .05f),
                ("into the shed through its open east side, across the clear floor to its west wall",
                    new Vector3(4.5f, .02f, 2.75f), Vector3.left, 300, (p, f) => p.x < -1.58f + .35f && p.x > -1.58f + .2f && f.y < .05f),
                ("inside the shed towards the back, stopped by the firewood stack",
                    new Vector3(.5f, .02f, 2.55f), Vector3.forward, 200, (p, f) => p.z < 3.33f - .2f && p.z > 3.33f - .35f && f.y < .05f),
                ("pushed at the shed's back from outside", new Vector3(0f, .02f, 6.5f), Vector3.back, 200, (p, f) => p.z > 4.05f + .2f && p.z < 4.05f + .35f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // VH04 (Unity x, up, z = Blender x, z, y): plinth and shop floor x -3.12..3.12, z -1.65..2.37, top 0.3 m; step stone x 1.35..2.45,
        // z -2.01..-1.65, top 0.15 m; back shelves' front z 1.48 (x -2.03..-0.63 and 0.63..2.68); counter x -0.89..0.89, z -1.06..-0.46;
        // goods on the ground x -0.9..1.15, z -2.25..-1.65; gables' outer faces x -/+3.12 (with the footing), back z 2.37.
        static void ShopWalks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("from the street up the step stone into the open right bay and across the floor to the back shelves (feet on the 0.3 m floor)",
                    new Vector3(1.9f, .02f, -4.5f), Vector3.forward, 420, (p, f) => p.z < 1.48f - .2f && p.z > 1.48f - .4f && Mathf.Abs(p.y - .3f) < .03f),
                ("inside on the shop floor towards the counter, stopped at its end",
                    new Vector3(1.9f, .32f, -.75f), Vector3.left, 200, (p, f) => p.x > .89f + .2f && p.x < .89f + .38f && Mathf.Abs(p.y - .3f) < .03f),
                ("along the shop front under the awning, stopped by the goods on the ground",
                    new Vector3(-4.6f, .02f, -2.1f), Vector3.right, 300, (p, f) => p.x < -.9f - .2f && p.x > -.9f - .38f && f.y < .05f),
                ("pushed at the west gable from outside", new Vector3(-5.5f, .02f, .5f), Vector3.right, 220, (p, f) => p.x < -3.12f - .2f && p.x > -3.12f - .38f && f.y < .05f),
                ("pushed at the east gable from outside", new Vector3(5.5f, .02f, 1.2f), Vector3.left, 220, (p, f) => p.x > 3.12f + .2f && p.x < 3.12f + .38f && f.y < .05f),
                ("pushed at the back wall from outside", new Vector3(1.5f, .02f, 5.5f), Vector3.back, 220, (p, f) => p.z > 2.37f + .2f && p.z < 2.37f + .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // Work pack 2026-12-01 (B-150h A1 16 houses): H08 lane house (Unity x, up, z = Blender x, z, y): the closed house box x -3.15..2.35,
        // z -2.07..1.27; west door step x -3.55..-3.15, z -1.63..-0.47, top 0.175 m; back shed open, posts at z 2.75 (x -3.05, -1.3, 0.45, 2.25,
        // 0.26 m square), jars and basket x -3.8..-1.5, z 2.05..2.98; east stall rack x 2.35..3.0, z -1.65..0.85, awning poles at x 3.75.
        static void QxWalks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("from the west lane up the door step against the closed door (feet on the 0.175 m step)",
                    new Vector3(-5.5f, .02f, -1.05f), Vector3.right, 220, (p, f) => p.x < -3.15f - .2f && p.x > -3.15f - .38f && Mathf.Abs(p.y - .175f) < .03f),
                ("into the open back shed between two posts, stopped at the back wall",
                    new Vector3(-.4f, .02f, 5.0f), Vector3.back, 260, (p, f) => p.z > 1.27f + .2f && p.z < 1.27f + .38f && f.y < .05f),
                ("inside the shed towards its west end, stopped by the jars and the basket",
                    new Vector3(1.5f, .02f, 2.2f), Vector3.left, 220, (p, f) => p.x > -1.5f + .2f && p.x < -1.5f + .38f && f.y < .05f),
                ("from the east between the awning poles, stopped by the herb rack",
                    new Vector3(5.5f, .02f, -.4f), Vector3.left, 220, (p, f) => p.x > 3.0f + .2f && p.x < 3.0f + .38f && f.y < .05f),
                ("pushed at the front wall from outside", new Vector3(-.4f, .02f, -4.5f), Vector3.forward, 200, (p, f) => p.z < -2.07f - .2f && p.z > -2.07f - .38f && f.y < .05f),
                ("pushed at the west gable beside the door from outside", new Vector3(-5.5f, .02f, .6f), Vector3.right, 220, (p, f) => p.x < -3.15f - .2f && p.x > -3.15f - .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H04 (Unity x, up, z = Blender x, z, y): main box x -4.33..3.03, z -0.4..2.58; wing box x -4.33..-1.47, z -3.08..-0.4; terrace top 0.5 m,
        // x -1.47..3.05, z -1.63..-0.4; three steps x -0.05..1.55 from z -2.59; jars on its edge; wing door step x -1.47..-1.06, z -2.43..-1.38,
        // top 0.125; firewood rack x 3.03..3.58, z 0.35..2.35; shed posts x 4.4, z -0.13 / 2.23; chopping block x 3.75..4.15, z -0.1..0.3.
        static void QxH04Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("up the front steps onto the terrace, stopped by the closed door (feet at 0.5 m)",
                    new Vector3(.75f, .02f, -4.5f), Vector3.forward, 260, (p, f) => p.z < -.4f - .2f && p.z > -.4f - .38f && Mathf.Abs(p.y - .5f) < .03f),
                ("onto the wing's door step from the front right", new Vector3(-.6f, .02f, -2.1f), Vector3.left, 160, (p, f) => p.x < -1.47f + .38f && p.x > -1.47f + .2f && Mathf.Abs(p.y - .125f) < .03f),
                ("pushed at the terrace's edge where there are no steps", new Vector3(2.4f, .02f, -4.5f), Vector3.forward, 200, (p, f) => p.z < -1.63f - .2f && p.z > -1.63f - .38f && f.y < .05f),
                ("into the open east shed, stopped by the firewood rack", new Vector3(6.5f, .02f, 1.2f), Vector3.left, 220, (p, f) => p.x > 3.58f + .2f && p.x < 3.58f + .38f && f.y < .05f),
                ("pushed at the back wall", new Vector3(-2.5f, .02f, 5f), Vector3.back, 200, (p, f) => p.z > 2.58f + .2f && p.z < 2.58f + .38f && f.y < .05f),
                ("pushed at the wing's front gable", new Vector3(-2.9f, .02f, -5.5f), Vector3.forward, 200, (p, f) => p.z < -3.08f - .2f && p.z > -3.08f - .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H02 (Unity x, up, z = Blender x, z, y): closed house box x -2.88..2.88, z -1.58..1.58; two steps x 0.5..2.0 from z -2.32, tops 0.13 / 0.28;
        // pots and jars x -2.45..0.5, z -2.17..-1.58; firewood rack x -2.45..-1.05, z 1.58..2.09.
        static void QxH02Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("up the two front steps against the closed door (feet on the 0.28 m step)", new Vector3(1.25f, .02f, -4.5f), Vector3.forward, 240, (p, f) => p.z < -1.58f - .2f && p.z > -1.58f - .38f && Mathf.Abs(p.y - .28f) < .03f),
                ("pushed at the pots by the front window", new Vector3(-1f, .02f, -4.5f), Vector3.forward, 220, (p, f) => p.z < -2.17f - .2f && p.z > -2.17f - .38f && f.y < .05f),
                ("pushed at the firewood rack", new Vector3(-1.75f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 2.09f + .2f && p.z < 2.09f + .38f && f.y < .05f),
                ("pushed at the back wall", new Vector3(0f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 1.58f + .2f && p.z < 1.58f + .38f && f.y < .05f),
                ("pushed at the west gable", new Vector3(-6f, .02f, 0f), Vector3.right, 220, (p, f) => p.x < -2.88f - .2f && p.x > -2.88f - .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H09 (Unity x, up, z = Blender x, z, y): closed house box x -2.88..2.88, z -1.58..1.58; door step x 0.73..1.97, z -2.03..-1.58, top 0.15;
        // planter x -2.64..0.32, z -2.09..-1.58, 0.44 high; jar x 2.05..2.65, z -2.17..-1.58; back basket x -2.0..-1.2, z 1.58..2.15.
        static void QxH09Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("up the door step against the closed door (feet on the 0.15 m step)", new Vector3(1.35f, .02f, -4.5f), Vector3.forward, 240, (p, f) => p.z < -1.58f - .2f && p.z > -1.58f - .38f && Mathf.Abs(p.y - .15f) < .03f),
                ("pushed at the planter under the front window", new Vector3(-1.2f, .02f, -4.5f), Vector3.forward, 220, (p, f) => p.z < -2.09f - .2f && p.z > -2.09f - .38f && f.y < .05f),
                ("pushed at the back basket", new Vector3(-1.6f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 2.15f + .2f && p.z < 2.15f + .38f && f.y < .05f),
                ("pushed at the back wall", new Vector3(2f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 1.58f + .2f && p.z < 1.58f + .38f && f.y < .05f),
                ("pushed at the east gable", new Vector3(6f, .02f, 0f), Vector3.left, 220, (p, f) => p.x > 2.88f + .2f && p.x < 2.88f + .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H11 (Unity x, up, z = Blender x, z, y): closed house box x -3.13..3.13, z -1.63..1.63; two steps x -0.75..0.75 from z -2.37, tops 0.13 / 0.28;
        // planter boxes, pots and jars x -3.1..-1.0 and 0.6..3.08, z -2.08..-1.63; hydrangea x -3.8..-3.13, z -1.6..-0.95; back basket x -2.3..-1.5, z 1.63..2.2.
        static void QxH11Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("up the two front steps against the closed door (feet on the 0.28 m step)", new Vector3(0f, .02f, -4.5f), Vector3.forward, 240, (p, f) => p.z < -1.63f - .2f && p.z > -1.63f - .38f && Mathf.Abs(p.y - .28f) < .03f),
                ("pushed at the planter box under the west window", new Vector3(-1.85f, .02f, -4.5f), Vector3.forward, 220, (p, f) => p.z < -2.08f - .2f && p.z > -2.08f - .38f && f.y < .05f),
                ("pushed at the west gable under the propped window board", new Vector3(-6f, .02f, .5f), Vector3.right, 220, (p, f) => p.x < -3.13f - .2f && p.x > -3.13f - .38f && f.y < .05f),
                ("pushed at the back basket", new Vector3(-1.9f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 2.2f + .2f && p.z < 2.2f + .38f && f.y < .05f),
                ("pushed at the back wall", new Vector3(.5f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 1.63f + .2f && p.z < 1.63f + .38f && f.y < .05f),
                ("pushed at the east gable", new Vector3(6f, .02f, 0f), Vector3.left, 220, (p, f) => p.x > 3.13f + .2f && p.x < 3.13f + .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H13 (Unity x, up, z = Blender x, z, y): two-storey half-fallen house, closed box x -2.73..2.73, z -1.58..1.58 (the gap is closed too);
        // door step x -0.37..0.87 from z -2.03, top 0.15; jar x 0.9..1.55 out to z -2.2; heap of fallen stones x 1.65..3.05, z -2.35..-1.58, 0.6 high.
        static void QxH13Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("under the lean-to and up the door step against the closed door (feet on the 0.15 m step)", new Vector3(.25f, .02f, -4.5f), Vector3.forward, 240, (p, f) => p.z < -1.58f - .2f && p.z > -1.58f - .38f && Mathf.Abs(p.y - .15f) < .03f),
                ("pushed at the jar by the door", new Vector3(1.22f, .02f, -4.5f), Vector3.forward, 220, (p, f) => p.z < -2.2f - .2f && p.z > -2.2f - .38f && f.y < .05f),
                ("pushed at the heap of fallen stones (not climbing it)", new Vector3(2.4f, .02f, -4.5f), Vector3.forward, 220, (p, f) => p.z < -2.35f - .2f && p.z > -2.35f - .38f && f.y < .05f),
                ("pushed at the west gable", new Vector3(-6f, .02f, 0f), Vector3.right, 220, (p, f) => p.x < -2.73f - .2f && p.x > -2.73f - .38f && f.y < .05f),
                ("pushed at the east gable under the broken corner", new Vector3(6f, .02f, .5f), Vector3.left, 220, (p, f) => p.x > 2.73f + .2f && p.x < 2.73f + .38f && f.y < .05f),
                ("pushed at the back wall", new Vector3(0f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 1.58f + .2f && p.z < 1.58f + .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H21 (Unity x, up, z = Blender x, z, y): closed house box x -3.13..3.13, z -1.63..1.63; door step x -2.67..-1.43 from z -2.08, top 0.15;
        // woodshed x 0.8..2.75 out to z -2.3; hydrangea pots on the back x -1.85..-0.3 out to z 2.15.
        static void QxH21Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("up the door step against the closed door (feet on the 0.15 m step)", new Vector3(-2.05f, .02f, -4.5f), Vector3.forward, 240, (p, f) => p.z < -1.63f - .2f && p.z > -1.63f - .38f && Mathf.Abs(p.y - .15f) < .03f),
                ("pushed at the woodshed", new Vector3(1.6f, .02f, -4.5f), Vector3.forward, 220, (p, f) => p.z < -2.3f - .2f && p.z > -2.3f - .38f && f.y < .05f),
                ("pushed at the hydrangea pots on the back", new Vector3(-1.0f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 2.15f + .2f && p.z < 2.15f + .38f && f.y < .05f),
                ("pushed at the back wall", new Vector3(1.5f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 1.63f + .2f && p.z < 1.63f + .38f && f.y < .05f),
                ("pushed at the west gable", new Vector3(-6f, .02f, 0f), Vector3.right, 220, (p, f) => p.x < -3.13f - .2f && p.x > -3.13f - .38f && f.y < .05f),
                ("pushed at the east gable", new Vector3(6f, .02f, 0f), Vector3.left, 220, (p, f) => p.x > 3.13f + .2f && p.x < 3.13f + .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H24 (Unity x, up, z = Blender x, z, y): closed house box x -2.88..2.88, z -1.58..1.58; two steps x -0.8..0.7 from z -2.32, tops 0.13 / 0.28;
        // two jars x -2.75..-1.35 out to z -2.3; a pot x -1.3..-0.8 out to z -2.07.
        static void QxH24Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("up the two stone steps against the closed door (feet on the 0.28 m step)", new Vector3(-.05f, .02f, -4.5f), Vector3.forward, 240, (p, f) => p.z < -1.58f - .2f && p.z > -1.58f - .38f && Mathf.Abs(p.y - .28f) < .03f),
                ("pushed at the two jars", new Vector3(-2.05f, .02f, -4.5f), Vector3.forward, 220, (p, f) => p.z < -2.3f - .2f && p.z > -2.3f - .38f && f.y < .05f),
                ("pushed at the back wall under the window hood", new Vector3(0f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 1.58f + .2f && p.z < 1.58f + .38f && f.y < .05f),
                ("pushed at the west gable", new Vector3(-6f, .02f, 0f), Vector3.right, 220, (p, f) => p.x < -2.88f - .2f && p.x > -2.88f - .38f && f.y < .05f),
                ("pushed at the east gable", new Vector3(6f, .02f, 0f), Vector3.left, 220, (p, f) => p.x > 2.88f + .2f && p.x < 2.88f + .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H26 (Unity x, up, z = Blender x, z, y): closed house box x -2.88..2.88, z -1.43..1.43; door step x -0.25..1.35 from z -1.88, top 0.15;
        // porch posts x -0.78 / 2.28 at z -2.26..-1.98; sieve x -1.95..-0.95 out to z -1.8; front trellis x -2.72..-1.98; gable trellis out to x -3.11 (z -1..1).
        static void QxH26Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("under the porch and up the door step against the closed door (feet on the 0.15 m step)", new Vector3(.55f, .02f, -4.5f), Vector3.forward, 240, (p, f) => p.z < -1.43f - .2f && p.z > -1.43f - .38f && Mathf.Abs(p.y - .15f) < .03f),
                ("pushed at the east porch post", new Vector3(2.28f, .02f, -4.5f), Vector3.forward, 220, (p, f) => p.z < -2.26f - .2f && p.z > -2.26f - .38f && f.y < .05f),
                ("pushed at the sieve under the window", new Vector3(-1.45f, .02f, -4.5f), Vector3.forward, 220, (p, f) => p.z < -1.8f - .2f && p.z > -1.8f - .38f && f.y < .05f),
                ("pushed at the back wall under the window", new Vector3(-.45f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 1.43f + .2f && p.z < 1.43f + .38f && f.y < .05f),
                ("pushed at the trellis on the west gable", new Vector3(-6f, .02f, 0f), Vector3.right, 220, (p, f) => p.x < -3.11f - .2f && p.x > -3.11f - .38f && f.y < .05f),
                ("pushed at the east gable", new Vector3(6f, .02f, 0f), Vector3.left, 220, (p, f) => p.x > 2.88f + .2f && p.x < 2.88f + .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H12 (Unity x, up, z = Blender x, z, y): two-storey closed house box x -3.13..3.13, z -1.58..1.58; door step x 0.01..1.29 from z -2.03, top 0.15;
        // two jars x 1.3..2.7 out to z -2.35; pot x -3.0..-2.2 out to z -2.07; back trellis x -1.95..1.05, z 1.58..1.95. The front lean-to has no posts.
        static void QxH12Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("under the lean-to and up the door step against the closed door (feet on the 0.15 m step)", new Vector3(.65f, .02f, -4.5f), Vector3.forward, 240, (p, f) => p.z < -1.58f - .2f && p.z > -1.58f - .38f && Mathf.Abs(p.y - .15f) < .03f),
                ("pushed at the two jars by the door", new Vector3(2.0f, .02f, -4.5f), Vector3.forward, 220, (p, f) => p.z < -2.35f - .2f && p.z > -2.35f - .38f && f.y < .05f),
                ("pushed at the gourd trellis on the back wall", new Vector3(-.5f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 1.95f + .2f && p.z < 1.95f + .38f && f.y < .05f),
                ("pushed at the back wall beside the trellis", new Vector3(2.2f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 1.58f + .2f && p.z < 1.58f + .38f && f.y < .05f),
                ("pushed at the west gable", new Vector3(-6f, .02f, 0f), Vector3.right, 220, (p, f) => p.x < -3.13f - .2f && p.x > -3.13f - .38f && f.y < .05f),
                ("pushed at the east gable", new Vector3(6f, .02f, 0f), Vector3.left, 220, (p, f) => p.x > 3.13f + .2f && p.x < 3.13f + .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H05 (Unity x, up, z = Blender x, z, y): closed house box x -2.88..3.43, z -1.48..2.03; two steps x 0.475..2.225 from z -2.22, tops 0.13 / 0.28;
        // porch posts x 0.22 and 2.48, z -2.53; stone bench x -1.74..-0.36, z -2.19..-1.75; lean-to posts x -3.59, shelf x -3.35..-2.88, z -0.76..1.31;
        // log stand x -2.65..-0.85, z 2.03..2.56.
        static void QxH05Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("under the porch between its posts and up the two steps against the closed door (feet on the 0.28 m step)", new Vector3(1.35f, .02f, -4.8f), Vector3.forward, 260, (p, f) => p.z < -1.48f - .2f && p.z > -1.48f - .38f && Mathf.Abs(p.y - .28f) < .03f),
                ("pushed at a porch post", new Vector3(2.48f, .02f, -4.8f), Vector3.forward, 220, (p, f) => p.z < -2.67f - .2f && p.z > -2.67f - .38f && f.y < .05f),
                ("pushed at the stone bench", new Vector3(-1f, .02f, -4.8f), Vector3.forward, 220, (p, f) => p.z < -2.19f - .2f && p.z > -2.19f - .38f && f.y < .05f),
                ("in under the west lean-to up to its shelf", new Vector3(-6f, .02f, .3f), Vector3.right, 220, (p, f) => p.x < -3.35f - .2f && p.x > -3.35f - .38f && f.y < .05f),
                ("pushed at the log stand", new Vector3(-1.8f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 2.56f + .2f && p.z < 2.56f + .38f && f.y < .05f),
                ("pushed at the east gable", new Vector3(6.5f, .02f, .3f), Vector3.left, 220, (p, f) => p.x > 3.43f + .2f && p.x < 3.43f + .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H25 (Unity x, up, z = Blender x, z, y): closed house box x -3.03..2.83, z -1.08..2.08; yard walls along z -2.72 (outer face -2.96) and down x -2.74 / 2.54 (outer
        // faces -2.98 / 2.78), top about 0.8-0.9, with a gateway x 0.38..1.62; two steps x 0.275..1.725 from z -1.77, tops 0.13 / 0.28; firewood x -3.52..-3.03.
        static void QxH25Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("through the gateway and up the two steps against the closed door (feet on the 0.28 m step)", new Vector3(1f, .02f, -5f), Vector3.forward, 260, (p, f) => p.z < -1.08f - .2f && p.z > -1.08f - .38f && Mathf.Abs(p.y - .28f) < .03f),
                ("pushed at the front yard wall", new Vector3(-1.9f, .02f, -5f), Vector3.forward, 220, (p, f) => p.z < -2.96f - .2f && p.z > -2.96f - .38f && f.y < .05f),
                ("pushed at the east yard wall", new Vector3(5.5f, .02f, -1.9f), Vector3.left, 220, (p, f) => p.x > 2.78f + .2f && p.x < 2.78f + .38f && f.y < .05f),
                ("pushed at the back wall", new Vector3(-.5f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 2.08f + .2f && p.z < 2.08f + .38f && f.y < .05f),
                ("pushed at the firewood by the west gable", new Vector3(-6.5f, .02f, .85f), Vector3.right, 220, (p, f) => p.x < -3.52f - .2f && p.x > -3.52f - .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H16 (Unity x, up, z = Blender x, z, y): closed house box x -3.23..3.03, z -1.63..1.63; door step x -0.95..0.25 from z -2.08, top 0.15;
        // fenced firewood pen x 1.69..3.81, z -2.80..-1.63, 1 m; pots x -3.1..-0.95 and jar x 0.15..0.8 along the front; basket and tray at the back.
        static void QxH16Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("up the door step against the closed door (feet on the 0.15 m step)", new Vector3(-.35f, .02f, -5f), Vector3.forward, 240, (p, f) => p.z < -1.63f - .2f && p.z > -1.63f - .38f && Mathf.Abs(p.y - .15f) < .03f),
                ("pushed at the front wall between the jar and the pen", new Vector3(1.2f, .02f, -5f), Vector3.forward, 240, (p, f) => p.z < -1.63f - .2f && p.z > -1.63f - .38f && f.y < .05f),
                ("pushed at the firewood pen's front fence", new Vector3(2.75f, .02f, -5.5f), Vector3.forward, 240, (p, f) => p.z < -2.8f - .2f && p.z > -2.8f - .38f && f.y < .05f),
                ("pushed at the firewood pen's east fence", new Vector3(6.5f, .02f, -2.2f), Vector3.left, 240, (p, f) => p.x > 3.81f + .2f && p.x < 3.81f + .38f && f.y < .05f),
                ("pushed at the east gable", new Vector3(6.5f, .02f, 0f), Vector3.left, 240, (p, f) => p.x > 3.03f + .2f && p.x < 3.03f + .38f && f.y < .05f),
                ("pushed at the back wall", new Vector3(1f, .02f, 5f), Vector3.back, 220, (p, f) => p.z > 1.63f + .2f && p.z < 1.63f + .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H17 (Unity x, up, z = Blender x, z, y): two-storey closed house box x -3.88..3.88, z -1.98..1.98; door step x -0.62..0.62 from z -2.43,
        // top 0.15; pots, jar and basket along the front (x -3.7..-0.65, 0.62..1.4, 2.9..3.6, out to z -2.78); firewood x 3.88..4.5, z -0.5..0.9.
        static void QxH17Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("up the door step against the closed door (feet on the 0.15 m step)", new Vector3(0f, .02f, -5.5f), Vector3.forward, 240, (p, f) => p.z < -1.98f - .2f && p.z > -1.98f - .38f && Mathf.Abs(p.y - .15f) < .03f),
                ("pushed at the front wall between the jar and the basket", new Vector3(2.15f, .02f, -5.5f), Vector3.forward, 240, (p, f) => p.z < -1.98f - .2f && p.z > -1.98f - .38f && f.y < .05f),
                ("pushed at the firewood by the east gable", new Vector3(7f, .02f, .2f), Vector3.left, 240, (p, f) => p.x > 4.5f + .2f && p.x < 4.5f + .38f && f.y < .05f),
                ("pushed at the east gable beside the firewood", new Vector3(7f, .02f, -1.4f), Vector3.left, 240, (p, f) => p.x > 3.88f + .2f && p.x < 3.88f + .38f && f.y < .05f),
                ("pushed at the north (west) gable N1 sees", new Vector3(-7f, .02f, 0f), Vector3.right, 240, (p, f) => p.x < -3.88f - .2f && p.x > -3.88f - .38f && f.y < .05f),
                ("pushed at the back wall", new Vector3(-2f, .02f, 5.5f), Vector3.back, 240, (p, f) => p.z > 1.98f + .2f && p.z < 1.98f + .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H19 (Unity x, up, z = Blender x, z, y; the gable is the front): closed house box x -2.13..2.13, z -2.05..2.05; door step x -0.42..1.02
        // from z -2.47, top 0.15; basket and split wood under the rack x 0.95..1.95; log stack on the east x 2.13..2.8, z -0.65..1.05.
        static void QxH19Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("up the door step in the front gable against the closed door (feet on the 0.15 m step)", new Vector3(.3f, .02f, -5f), Vector3.forward, 240, (p, f) => p.z < -2.05f - .2f && p.z > -2.05f - .38f && Mathf.Abs(p.y - .15f) < .03f),
                ("pushed at the front gable under the window", new Vector3(-1.4f, .02f, -5f), Vector3.forward, 240, (p, f) => p.z < -2.05f - .2f && p.z > -2.05f - .38f && f.y < .05f),
                ("pushed at the log stack on the east side", new Vector3(6f, .02f, .2f), Vector3.left, 240, (p, f) => p.x > 2.8f + .2f && p.x < 2.8f + .38f && f.y < .05f),
                ("pushed at the west long side", new Vector3(-6f, .02f, 0f), Vector3.right, 240, (p, f) => p.x < -2.13f - .2f && p.x > -2.13f - .38f && f.y < .05f),
                ("pushed at the back gable", new Vector3(0f, .02f, 5f), Vector3.back, 240, (p, f) => p.z > 2.05f + .2f && p.z < 2.05f + .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // H20 (Unity x, up, z = Blender x, z, y): closed house box x -3.08..3.48, z -1.08..2.08; porch floor x -3.15..3.55, z -2.67..-1.08, 0.12 m;
        // porch posts at x -2.83 / -1.05 / 1.25 / 3.23, z -2.35 (0.3 m); door step x -0.95..0.25 from z -1.47, top 0.21; fish rack x -2.8..-1.4 from
        // z -2.15; flowers x 1.55..3.2 from z -1.75; the boat x -3.93..-3.13, z -0.9..1.9.
        static void QxH20Walks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("onto the porch and up the door step against the closed door (feet on the 0.21 m step)", new Vector3(-.35f, .02f, -5f), Vector3.forward, 260, (p, f) => p.z < -1.08f - .2f && p.z > -1.08f - .38f && Mathf.Abs(p.y - .21f) < .03f),
                ("onto the porch to the front wall right of the door (feet on the 0.12 m porch floor)", new Vector3(.75f, .02f, -5f), Vector3.forward, 260, (p, f) => p.z < -1.08f - .2f && p.z > -1.08f - .38f && Mathf.Abs(p.y - .12f) < .03f),
                ("onto the porch to the fish rack", new Vector3(-2.1f, .02f, -5f), Vector3.forward, 260, (p, f) => p.z < -2.15f - .2f && p.z > -2.15f - .38f && Mathf.Abs(p.y - .12f) < .03f),
                ("pushed at the boat by the west gable", new Vector3(-7f, .02f, .5f), Vector3.right, 240, (p, f) => p.x < -3.93f - .2f && p.x > -3.93f - .38f && f.y < .05f),
                ("pushed at the east gable", new Vector3(7f, .02f, .5f), Vector3.left, 240, (p, f) => p.x > 3.48f + .2f && p.x < 3.48f + .38f && f.y < .05f),
                ("pushed at the back wall", new Vector3(0f, .02f, 5f), Vector3.back, 240, (p, f) => p.z > 2.08f + .2f && p.z < 2.08f + .38f && f.y < .05f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // VH05 A (Unity x, up, z = Blender x, z, y; B mirrors x): main plinth and platform x -5.45..5.45, z 0.1..4.45, top 0.45 m, closed body
        // from z 1.0 (door at x 0); steps x -0.95..0.95 from z -0.8 (0.15 / 0.3 / 0.45 m); bench x 0.9..2.1, z 0.6..0.9 on the platform;
        // wing plinth x -5.45..-2.15, z -4.65..-1.05, top 0.25, body x -5.3..-2.3, z -4.5..-1.2; step stone x -2.2..-1.7, z -2.75..-1.65,
        // 0.12 m; water jar x -2.2..-1.5, z -3.4..-2.7; bed kerb x 2.27..5.13, z -4.13..-1.87, 0.13 m; firewood x -5.0..-3.1, z -0.66..-0.04.
        static void YardWalks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker(); float m = id.EndsWith("_B") ? -1 : 1;
            Func<float, float> X = x => m * x;
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("from the lane across the yard up the three steps onto the platform, stopped at the closed door (feet on the 0.45 m platform)",
                    new Vector3(0f, .02f, -6.5f), Vector3.forward, 450, (p, f) => p.z > 1.0f - .38f && p.z < 1.0f - .2f && Mathf.Abs(p.y - .45f) < .03f),
                ("along the platform by the wall from the door, stopped by the bench's end (the platform's front stays open past it)",
                    new Vector3(0f, .47f, .72f), Vector3.right * m, 200, (p, f) => m * p.x > .9f - .38f && m * p.x < .9f - .2f && Mathf.Abs(f.x - .45f) < .03f),
                ("across the yard up the step stone to the kitchen wing's wall by its door",
                    new Vector3(X(2.5f), .02f, -2.2f), Vector3.left * m, 300, (p, f) => m * p.x > -2.3f + .2f && m * p.x < -2.3f + .38f && f.y < .3f),
                ("across the yard to the water jar by the wing, stopped by it",
                    new Vector3(X(1.0f), .02f, -3.05f), Vector3.left * m, 200, (p, f) => m * p.x > -1.5f + .2f && m * p.x < -1.5f + .38f && f.y < .05f),
                ("from the lane over the vegetable bed's kerb (feet 0.13 m) to the main plinth",
                    new Vector3(X(3.7f), .02f, -6.5f), Vector3.forward, 450, (p, f) => p.z > .1f - .38f && p.z < .1f - .2f && f.y > .1f && f.y < .16f),
                ("along the gap between the two houses, stopped by the firewood",
                    new Vector3(X(-1.0f), .02f, -.4f), Vector3.left * m, 200, (p, f) => m * p.x > -3.1f + .2f && m * p.x < -3.1f + .38f && f.y < .05f),
                ("pushed at the main house's back from outside", new Vector3(0f, .02f, 6.5f), Vector3.back, 200, (p, f) => p.z > 4.45f + .2f && p.z < 4.45f + .38f && f.y < .05f),
                ("pushed at the main house's far gable from outside", new Vector3(X(7.5f), .02f, 2.5f), Vector3.left * m, 200, (p, f) => m * p.x > 5.45f + .2f && m * p.x < 5.45f + .38f && f.y < .05f),
                ("pushed at the wing's outer wall from outside (onto its 0.25 m plinth)", new Vector3(X(-7.5f), .02f, -3f), Vector3.right * m, 200, (p, f) => m * p.x < -5.3f - .2f && m * p.x > -5.3f - .4f),
                ("pushed at the wing's lane gable from the lane (onto its 0.25 m plinth)", new Vector3(X(-3.8f), .02f, -6.5f), Vector3.forward, 200, (p, f) => p.z < -4.5f - .15f && p.z > -4.5f - .4f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // FG01 (Unity x, up, z = Blender x, z, y): floor top 0.03; posts at x -2.1/0/2.1, z +-1.55 (0.34 pads); forge x -2.15..-0.85,
        // z 0.45..1.45; anvil x -0.27..0.81, z -0.52..-0.18, stump x -0.1..0.5, z -0.65..-0.05; trough x 1.3..1.95, z -0.78..-0.3;
        // tool rack z 1.23..1.47 (x 0.25..1.9); firewood x 2.0..2.45, z -1.3..1.3.
        static void ForgeShedWalks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            var tests = new List<(string what, Vector3 start, Vector3 dir, int n, Func<Vector3, Vector2, bool> ok)>
            {
                ("from the front into the shed, stopped by the anvil's stump", new Vector3(.2f, .02f, -4f), Vector3.forward, 300, (p, f) => p.z < -.65f - .2f && p.z > -.65f - .38f && f.y < .06f),
                ("from the front up to the forge's fire mouth", new Vector3(-1.5f, .02f, -4f), Vector3.forward, 300, (p, f) => p.z < .45f - .2f && p.z > .45f - .38f && f.y < .06f),
                ("in through the open left side, stopped by the anvil's heel", new Vector3(-4f, .02f, -.35f), Vector3.right, 300, (p, f) => p.x < -.27f - .2f && p.x > -.27f - .38f && f.y < .06f),
                ("from the right, stopped by the firewood along the edge", new Vector3(4f, .02f, -.6f), Vector3.left, 200, (p, f) => p.x > 2.45f + .2f && p.x < 2.45f + .38f && f.y < .06f),
                ("in from the back between the posts, stopped by the tool rack", new Vector3(1.0f, .02f, 4f), Vector3.back, 250, (p, f) => p.z > 1.47f + .2f && p.z < 1.47f + .38f && f.y < .06f),
                ("from the front to the quench trough", new Vector3(1.62f, .02f, -4f), Vector3.forward, 300, (p, f) => p.z < -.78f - .2f && p.z > -.78f - .38f && f.y < .06f),
            };
            foreach (var t in tests)
            {
                cc.transform.position = o + t.start; Physics.SyncTransforms();
                var feet = Stroll(cc, o, t.dir, t.n); var end = cc.transform.position - o;
                Check(t.ok(end, feet), $"{id}: a walker {t.what} (end x {end.x:F2}, z {end.z:F2} m, feet {feet.x:F3}-{feet.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // FG01's coal (Blender x -1.5, y 0.45..1.15, z 0.43): the forge-mouth picture with the Main emission on, then off (as ForgeGlow)
        static void ForgeShedGlow(string id)
        {
            // the burning coal is baked into every atlas it touches (Main and Stone here): switch them all, and compile the emissive
            // shader variant before the first picture (async compilation drew the first "on" shot without it)
            var mats = new[] { "Main", "Stone", "Wood" }.Select(s => Mat(id, s)).Where(m => m.IsKeywordEnabled("_EMISSION")).ToArray();
            var fire = Foot(id) + new Vector3(-1.5f, .52f, .65f); var eye = fire + new Vector3(.2f, .55f, -1).normalized * 1.9f;
            bool wasAsync = ShaderUtil.allowAsyncCompilation; ShaderUtil.allowAsyncCompilation = false;
            Shot(id + "_forge_glow_on", fire, eye, 40, .3f);
            float on = Shot(id + "_forge_glow_on", fire, eye, 40, .3f);
            var keep = mats.Select(m => m.GetColor("_EmissionColor")).ToArray();
            foreach (var m in mats) { m.SetColor("_EmissionColor", Color.black); m.DisableKeyword("_EMISSION"); }
            Shot(id + "_forge_glow_off", fire, eye, 40, .3f);
            float off = Shot(id + "_forge_glow_off", fire, eye, 40, .3f);
            for (int i = 0; i < mats.Length; i++) { mats[i].SetColor("_EmissionColor", keep[i]); mats[i].EnableKeyword("_EMISSION"); }
            ShaderUtil.allowAsyncCompilation = wasAsync;
            Check(on > off * 1.25f && on - off > .03f, $"{id}: the forge coal glows: the middle of the forge-mouth picture averages {on:F3} with the emission on and {off:F3} with it off (x {on / Mathf.Max(off, 1e-4f):F2}; atlases switched: {string.Join(" / ", mats.Select(m => m.name))})");
        }

        static void Lighting()
        {
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(.62f, .68f, .7f); RenderSettings.ambientEquatorColor = new Color(.45f, .44f, .38f); RenderSettings.ambientGroundColor = new Color(.2f, .18f, .14f);
            var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 1.25f;
            sun.color = new Color(1, .96f, .88f); sun.transform.rotation = Quaternion.Euler(38, -30, 0); sun.shadows = LightShadows.Soft;
            var cam = new GameObject("Main Camera", typeof(Camera)).GetComponent<Camera>(); cam.tag = "MainCamera"; cam.nearClipPlane = .02f; cam.farClipPlane = 300;
            cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.74f, .82f, .84f);
            cam.GetUniversalAdditionalCameraData().renderPostProcessing = false;
        }

        // Work pack 2026-12-01: the same house in the Qingxi village's own light, not this check's: QingxiDayNight's 8:00 and 16:00 keys and
        // QingxiNoviceVillageBuilder.PostCard's grade, copied here (no fog, the profile lives in memory only). Everything is put back afterwards.
        static void VillageLight(string id, Vector3 c, float d)
        {
            var sun = GameObject.Find("Sun").GetComponent<Light>(); var rot = sun.transform.rotation; var col = sun.color; var inten = sun.intensity;
            var sky = RenderSettings.ambientSkyColor; var eq = RenderSettings.ambientEquatorColor; var gr = RenderSettings.ambientGroundColor;
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            profile.Add<Tonemapping>(true).mode.Override(TonemappingMode.ACES);
            var ca = profile.Add<ColorAdjustments>(true); ca.postExposure.Override(.25f); ca.contrast.Override(12); ca.saturation.Override(10);
            var wb = profile.Add<WhiteBalance>(true); wb.temperature.Override(8); wb.tint.Override(-3);
            var vo = new GameObject("VillageLight_Volume").AddComponent<Volume>(); vo.isGlobal = true; vo.sharedProfile = profile;
            var data = Camera.main.GetUniversalAdditionalCameraData(); bool post = data.renderPostProcessing; data.renderPostProcessing = true;
            void Set(Vector3 e, float i, Color l, Color s, Color q, Color g)
            {
                sun.transform.rotation = Quaternion.Euler(e); sun.intensity = i; sun.color = l;
                RenderSettings.ambientSkyColor = s; RenderSettings.ambientEquatorColor = q; RenderSettings.ambientGroundColor = g;
            }
            void Both(string tag)
            {
                Shot(id + "_village_" + tag + "_front", c, c + new Vector3(.75f, .45f, -.85f).normalized * d, 35);
                Shot(id + "_village_" + tag + "_back", c, c + new Vector3(.85f, .4f, .75f).normalized * d, 35);
                Shot(id + "_village_" + tag + "_west", c, c + new Vector3(-.9f, .12f, -.35f).normalized * d, 35);
            }
            Set(new Vector3(48, -35, 0), 1.15f, new Color(1f, .95f, .86f), new Color(.62f, .7f, .78f), new Color(.55f, .58f, .52f), new Color(.32f, .3f, .26f)); Both("08h");
            Set(new Vector3(34, 60, 0), 1.1f, new Color(1f, .9f, .76f), new Color(.62f, .66f, .72f), new Color(.58f, .56f, .5f), new Color(.32f, .28f, .24f)); Both("16h");
            sun.transform.rotation = rot; sun.color = col; sun.intensity = inten; data.renderPostProcessing = post;
            RenderSettings.ambientSkyColor = sky; RenderSettings.ambientEquatorColor = eq; RenderSettings.ambientGroundColor = gr;
            UnityEngine.Object.DestroyImmediate(vo.gameObject); UnityEngine.Object.DestroyImmediate(profile);
        }

        // the smithy's forge mouth (Blender x -2.2..-1.4, y 0.31..1.54, z 0.66..0.85: the burning coal), seen from the front:
        // rendered with the Main material's emission on, then off; the middle of the picture must be clearly brighter with it on
        static void ForgeGlow(string id)
        {
            var mat = Mat(id, "Main"); var fire = Foot(id) + new Vector3(-1.8f, .76f, .9f); var eye = fire + new Vector3(.2f, .55f, -1).normalized * 1.9f;
            float on = Shot(id + "_forge_glow_on", fire, eye, 40, .3f);
            var keep = mat.GetColor("_EmissionColor"); mat.SetColor("_EmissionColor", Color.black); mat.DisableKeyword("_EMISSION");
            float off = Shot(id + "_forge_glow_off", fire, eye, 40, .3f);
            mat.SetColor("_EmissionColor", keep); mat.EnableKeyword("_EMISSION");
            Check(on > off * 1.25f && on - off > .03f, $"{id}: the forge embers glow: the middle of the forge-mouth picture averages {on:F3} with the emission on and {off:F3} with it off (x {on / Mathf.Max(off, 1e-4f):F2})");
        }

        // Socket_ForgeLight (2026-11-11): a warm point light hung on the socket must light the forge front and the anvil, which the
        // emission alone does not; the socket must sit inside the fire chamber, in front of the back lining and over the coal.
        static void ForgeLight(string id, GameObject go)
        {
            var s = go.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Socket_ForgeLight");
            Check(s != null, $"{id}: Socket_ForgeLight imported"); if (s == null) return;
            var p = s.position - go.transform.position;
            Check(p.x > -2.28f && p.x < -1.32f && p.z > .28f && p.z < 1.54f && p.y > .74f && p.y < 1.30f,
                  $"{id}: Socket_ForgeLight sits in the fire chamber (x {p.x:F2}, z {p.z:F2}, {p.y:F2} m up; chamber x -2.28..-1.32, z 0.28..1.54, coal 0.74, vault top 1.30)");
            var target = Foot(id) + new Vector3(-1.2f, .7f, -.2f); var eye = target + new Vector3(.45f, .45f, -1).normalized * 3.6f;
            float off = Shot(id + "_forge_light_off", target, eye, 45, .5f);
            var l = new GameObject("ForgeLight").AddComponent<Light>(); l.type = LightType.Point; l.color = new Color(1f, .52f, .22f);
            l.range = 3f; l.intensity = 2f; l.shadows = LightShadows.None; l.transform.SetParent(s, false);
            float on = Shot(id + "_forge_light_on", target, eye, 45, .5f);
            UnityEngine.Object.DestroyImmediate(l.gameObject);
            Check(on > off * 1.08f, $"{id}: a point light on Socket_ForgeLight lights the forge front: the middle half of the picture averages {on:F3} with it, {off:F3} without (x {on / Mathf.Max(off, 1e-4f):F2})");
        }

        // LT01 (2026-11-11): the stone lantern. A walker stops at its base from the front and from the side; the flame glows through
        // the baked emission (on / off, close up in daylight); a point light hung on Socket_Light lights the chamber and the cap's
        // underside (on / off at night: sun off, ambient dimmed, both restored afterwards).
        // YP08 hanging strings: no collider (a walker goes straight through); the lowest tip on the ground plane; Socket_Hang at the top of the
        // loop; then the piece is lifted so the socket sits on a 2.0 m nail (an eave or a stall's front bar) and shot from eye height.
        static void HangChecks(string id, GameObject go, Vector3 o)
        {
            Check(go.GetComponentsInChildren<Collider>(true).Length == 0, $"{id}: no collider at all (a hanging decoration)");
            var rs = go.GetComponentsInChildren<Renderer>(true).Where(r => r.name.EndsWith("_LOD0")).ToArray();
            var b = rs[0].bounds; foreach (var r in rs) b.Encapsulate(r.bounds);
            Check(Mathf.Abs(b.min.y - o.y) < .005f, $"{id}: the lowest tip on the origin plane ({b.min.y - o.y:F4} m)");
            var s = go.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Socket_Hang");
            var sp = s != null ? s.position - go.transform.position : Vector3.zero;
            Check(s != null && Mathf.Abs(sp.y - (b.max.y - o.y)) < .012f && Mathf.Abs(sp.x) < .02f && Mathf.Abs(sp.z) < .02f,
                  $"{id}: Socket_Hang at the top of the loop ({sp.x:F3}, {sp.y:F3}, {sp.z:F3}; model top {b.max.y - o.y:F3} m)");
            Physics.SyncTransforms(); var cc = Walker();
            cc.transform.position = o + new Vector3(0, .02f, -1.2f); Physics.SyncTransforms();
            Stroll(cc, o, Vector3.forward, 200); var end = cc.transform.position - o;
            Check(end.z > .8f, $"{id}: a walker from the front goes straight through (ends z {end.z:F2} m)");
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
            if (s == null) return;
            var keep = go.transform.position; go.transform.position += new Vector3(0, 2.0f - sp.y, 0);
            var mid = o + new Vector3(0, 2.0f - sp.y / 2, 0);
            Shot(id + "_hung_2m_eye_height", mid, o + new Vector3(.7f, 1.6f, -1.9f), 35, .1f);
            go.transform.position = keep;
        }

        static readonly Dictionary<string, GameObject> placed = new Dictionary<string, GameObject>();

        static Bounds Lod0Bounds(GameObject go)
        {
            var rs = go.GetComponentsInChildren<Renderer>(true).Where(r => r.name.EndsWith("_LOD0")).ToArray();
            var b = rs[0].bounds; foreach (var r in rs) b.Encapsulate(r.bounds); return b;
        }

        // BK01 (work pack 2026-11-28 batch C): bamboo baskets. Carry and round baskets have a collider taken up to 0.5 m (above the walker's
        // 0.3 m step) so a walker from the front stops at the basket instead of stepping onto it; the shallow trays have none (a walker goes
        // over them). The base on the ground plane; Socket_Goods inside the basket, on its axis and below the rim.
        static void BasketChecks(string id, GameObject go, Vector3 o)
        {
            bool tray = id.Contains("ShallowTray"); var b = Lod0Bounds(go);
            int cols = go.GetComponentsInChildren<Collider>(true).Length;
            Check(Mathf.Abs(b.min.y - o.y) < .005f, $"{id}: the base on the origin plane ({b.min.y - o.y:F4} m)");
            var s = go.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Socket_Goods");
            var sp = s != null ? s.position - go.transform.position : Vector3.zero;
            float rim = tray ? .1f : b.max.y - o.y;
            Check(s != null && Mathf.Abs(sp.x) < .01f && Mathf.Abs(sp.z) < .01f && sp.y > 0 && sp.y < rim,
                  $"{id}: Socket_Goods inside on the axis ({sp.x:F3}, {sp.y:F3}, {sp.z:F3}; top {b.max.y - o.y:F3} m)");
            Physics.SyncTransforms(); var cc = Walker();
            cc.transform.position = o + new Vector3(0, .02f, -(b.extents.z + 1.5f)); Physics.SyncTransforms();
            var f = Stroll(cc, o, Vector3.forward, 220); var e = cc.transform.position - o;
            if (tray) Check(cols == 0 && e.z > b.extents.z, $"{id}: no collider; a walker from the front goes over the tray (ends z {e.z:F2} m)");
            else Check(cols > 0 && e.z < -b.extents.z * .8f && e.z > -(b.extents.z + .45f) && f.y < .06f,
                       $"{id}: a walker from the front stops at the basket and does not step onto it (ends z {e.z:F2} m, front {-b.extents.z:F2} m, feet up to {f.y:F3} m)");
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
            var c = o + new Vector3(0, b.size.y * .45f, 0);
            Shot(id + "_close_from_above", c, c + new Vector3(.45f, .75f, -.85f).normalized * Mathf.Max(1.1f, b.size.magnitude * 1.6f), 35, .1f);
        }

        // ST01: stall goods. No collider, the base on the ground plane; small enough for MS01's table (0.68 m deep). A heap of beans or rice
        // is made for one BK01 basket or tray: set on that piece's Socket_Goods it must sit inside the rim (its half width inside the
        // basket's, its foot above the basket's floor).
        static readonly Dictionary<string, string> HeapFits = new Dictionary<string, string> {
            { "ST01_Beans_A", "BK01_CarryBasket_A" }, { "ST01_Beans_B", "BK01_RoundBasket_A" }, { "ST01_Beans_C", "BK01_CarryBasket_H" },
            { "ST01_Beans_D", "BK01_CarryBasket_D" }, { "ST01_Beans_E", "BK01_ShallowTray_B" }, { "ST01_Beans_F", "BK01_RoundBasket_H" },
            { "ST01_Beans_G", "BK01_ShallowTray_H" }, { "ST01_Beans_H", "BK01_CarryBasket_E" }, { "ST01_Rice_A", "BK01_RoundBasket_C" },
            { "ST01_Rice_B", "BK01_RoundBasket_H" }, { "ST01_Rice_C", "BK01_CarryBasket_J" }, { "ST01_Rice_D", "BK01_ShallowTray_A" } };
        static void GoodsChecks(string id, GameObject go, Vector3 o)
        {
            var b = Lod0Bounds(go);
            Check(go.GetComponentsInChildren<Collider>(true).Length == 0, $"{id}: no collider (small goods on a table or in a basket)");
            Check(Mathf.Abs(b.min.y - o.y) < .005f, $"{id}: the lowest point on the origin plane ({b.min.y - o.y:F4} m)");
            Check(Mathf.Min(b.size.x, b.size.z) <= .66f && b.size.y <= .45f, $"{id}: fits on MS01's 0.68 m deep table ({b.size.x:F2} x {b.size.z:F2} m, {b.size.y:F2} m high)");
            Shot(id + "_close", b.center, b.center + new Vector3(.5f, .55f, -.8f).normalized * Mathf.Max(.7f, b.size.magnitude * 1.7f), 35, .1f);
            if (!HeapFits.TryGetValue(id, out var bk) || !placed.TryGetValue(bk, out var basket)) return;
            var s = basket.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Socket_Goods");
            if (s == null) { Check(false, $"{id}: {bk} has no Socket_Goods"); return; }
            var keep = go.transform.position; go.transform.position = s.position; Physics.SyncTransforms();
            var h = Lod0Bounds(go); var k = Lod0Bounds(basket);
            float hw = Mathf.Max(h.extents.x, h.extents.z), kw = Mathf.Min(k.extents.x, k.extents.z) * (bk.Contains("ShallowTray") ? 1f : 1f);
            bool inside = h.min.x > k.min.x && h.max.x < k.max.x && h.min.z > k.min.z && h.max.z < k.max.z && h.min.y > k.min.y;
            Check(inside, $"{id}: set on {bk}'s Socket_Goods it sits inside the rim (heap half width {hw:F3} m, basket {kw:F3} m; heap foot {h.min.y - k.min.y:F3} m above the basket's)");
            var c = k.center + new Vector3(0, k.extents.y * .3f, 0);
            Shot(id + "_in_" + bk, c, c + new Vector3(.4f, .8f, -.8f).normalized * Mathf.Max(1.0f, k.size.magnitude * 1.5f), 35, .1f);
            go.transform.position = keep; Physics.SyncTransforms();
        }

        // YP02: the bamboo drying rack. Colliders on the six legs only: a walker from the front between the tripods passes under the bar
        // and through the hanging clothes; one walking at a tripod stops at its front leg. 2.2 m to the pole tops, about 3 m across.
        static void RackWalks(string id, GameObject go, Vector3 o)
        {
            var b = Lod0Bounds(go);
            Check(Mathf.Abs(b.max.y - o.y - 2.2f) < .03f && b.size.x > 2.85f && b.size.x < 3.15f, $"{id}: 2.2 m high ({b.max.y - o.y:F3}) and about 3 m across ({b.size.x:F2} m)");
            Check(go.GetComponentsInChildren<Collider>(true).Length > 0, $"{id}: has a collider (the legs)");
            Physics.SyncTransforms(); var cc = Walker();
            cc.transform.position = o + new Vector3(.05f, .02f, -2.2f); Physics.SyncTransforms();
            var f = Stroll(cc, o, Vector3.forward, 240); var e = cc.transform.position - o;
            Check(e.z > 1.2f && f.y < .06f, $"{id}: a walker between the tripods passes under the bar and through the clothes (ends z {e.z:F2} m)");
            float lx = b.max.x - o.x - .16f;
            cc.transform.position = o + new Vector3(lx, .02f, -2.2f); Physics.SyncTransforms();
            f = Stroll(cc, o, Vector3.forward, 240); e = cc.transform.position - o;
            Check(e.z < -.35f && e.z > -1.2f && f.y < .06f, $"{id}: a walker at the right tripod (x {lx:F2}) stops at its front leg (ends z {e.z:F2} m)");
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
            Shot(id + "_eye_height", o + new Vector3(0, 1.5f, 0), o + new Vector3(1.6f, 1.6f, -3.6f), 45, .2f);
        }

        static void LanternChecks(string id, GameObject go, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            foreach (var (start, dir, what) in new[] { (new Vector3(0, .02f, -1.6f), Vector3.forward, "from the front"), (new Vector3(-1.6f, .02f, .1f), Vector3.right, "from the left") })
            {
                cc.transform.position = o + start; Physics.SyncTransforms();
                var f = Stroll(cc, o, dir, 200); var end = cc.transform.position - o; float stop = Vector3.Dot(end, dir);
                Check(stop > -.66f && stop < -.5f && end.y < .06f, $"{id}: a walker {what} stops at the base (end {stop:F2} m from the centre: base half-width 0.31 + capsule 0.25; feet {end.y:F3} m)");
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
            var s = go.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Socket_Light");
            var sp = s != null ? s.position - go.transform.position : Vector3.zero;
            Check(s != null && Mathf.Abs(sp.y - 1.30f) < .005f && Mathf.Abs(sp.x) < .005f && Mathf.Abs(sp.z) < .005f, $"{id}: Socket_Light in the chamber centre (x {sp.x:F3}, {sp.y:F3} m up, z {sp.z:F3})");
            var mat = Mat(id, "Main"); var lamp = o + new Vector3(0, 1.27f, .02f); var eye = lamp + new Vector3(.15f, .05f, -1).normalized * 1.2f;
            float on = Shot(id + "_flame_glow_on", lamp, eye, 22, .1f);
            var keep = mat.GetColor("_EmissionColor"); mat.SetColor("_EmissionColor", Color.black); mat.DisableKeyword("_EMISSION");
            float off = Shot(id + "_flame_glow_off", lamp, eye, 22, .1f);
            mat.SetColor("_EmissionColor", keep); mat.EnableKeyword("_EMISSION");
            Check(on > off * 1.1f, $"{id}: the wick flame glows (middle of the close-up {on:F3} with the emission on, {off:F3} off, x {on / Mathf.Max(off, 1e-4f):F2})");
            if (s == null) return;
            var sun = GameObject.Find("Sun").GetComponent<Light>(); var sky = RenderSettings.ambientSkyColor; var eq = RenderSettings.ambientEquatorColor; var gr = RenderSettings.ambientGroundColor;
            sun.enabled = false; RenderSettings.ambientSkyColor = sky * .12f; RenderSettings.ambientEquatorColor = eq * .12f; RenderSettings.ambientGroundColor = gr * .12f;
            var wide = o + new Vector3(0, 1.25f, 0); var e2 = wide + new Vector3(.45f, .2f, -1).normalized * 2.4f;
            float loff = Shot(id + "_night_light_off", wide, e2, 40, .3f);
            var l = new GameObject("LanternLight").AddComponent<Light>(); l.type = LightType.Point; l.color = new Color(1f, .72f, .4f);
            l.range = 2.2f; l.intensity = .5f; l.shadows = LightShadows.None; l.transform.SetParent(s, false);     // 1.5 burnt the chamber white
            float lon = Shot(id + "_night_light_on", wide, e2, 40, .3f);
            UnityEngine.Object.DestroyImmediate(l.gameObject);
            sun.enabled = true; RenderSettings.ambientSkyColor = sky; RenderSettings.ambientEquatorColor = eq; RenderSettings.ambientGroundColor = gr;
            Check(lon > loff * 1.15f, $"{id}: at night a point light on Socket_Light lights the lantern (middle of the picture {lon:F3} with it, {loff:F3} without, x {lon / Mathf.Max(loff, 1e-4f):F2})");
        }

        // MS01 (work pack 2026-11-28 batch B): the cloth-awning stall. Unity (x, up, z) = Blender (x, z, y). A customer walks up to the table
        // and stops at its front (collision y -0.75: capsule 0.25 short); walks along the front under the valance from one side to the other
        // without being stopped (poles at z -0.8, their boxes 0.07: the path at z -1.2 is clear of them); the stallholder walks up behind the
        // table and stops at its back (collision y -0.05).
        static void StallWalks(string id, Vector3 o)
        {
            // A-D are 3 x 2 m (table collision front -0.75, back 0.07), E-H 2 x 1.5 m (front -0.50, back 0.32); stops are a capsule radius (0.25 m) short
            bool small = "EFGH".IndexOf(id[id.Length - 1]) >= 0;
            float front = small ? -.75f : -1.0f, back = small ? .45f : .2f, lane = small ? -.95f : -1.2f, hx = small ? -.45f : -.3f;
            Physics.SyncTransforms(); var cc = Walker();
            cc.transform.position = o + new Vector3(0, .02f, -3f); Physics.SyncTransforms();
            Stroll(cc, o, Vector3.forward, 200); var e = cc.transform.position - o;
            Check(Mathf.Abs(e.z - front) < .06f && e.y < .06f, $"{id}: a customer from the street stops at the table front (z {e.z:F2}, expected about {front:F2}; feet {e.y:F3} m)");
            cc.transform.position = o + new Vector3(-3f, .02f, lane); Physics.SyncTransforms();
            Stroll(cc, o, Vector3.right, 260); e = cc.transform.position - o;
            Check(e.x > 2.5f && Mathf.Abs(e.z - lane) < .1f && e.y < .06f, $"{id}: a walker passes along the front under the valance unhindered (end x {e.x:F2}, z {e.z:F2}; feet {e.y:F3} m)");
            cc.transform.position = o + new Vector3(hx, .02f, 3f); Physics.SyncTransforms();
            Stroll(cc, o, Vector3.back, 200); e = cc.transform.position - o;
            Check(Mathf.Abs(e.z - back) < .06f && e.y < .06f, $"{id}: the stallholder from behind stops at the table back (z {e.z:F2}, expected about {back:F2}; feet {e.y:F3} m)");
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        // MS02 (work pack 2026-11-28 batch B): the timber market shed. Counter collision front at -0.84 (Blender y), so a customer stops at
        // z -1.09; the gap at the counter's end (x +-0.93; B on the left) lets a walker in under the front beam up to the drawer cabinet
        // (collision front 0.49, C 0.32 with its drawer out); a walker passes along the front under the roof's edge.
        static void ShedWalks(string id, Vector3 o)
        {
            bool left = id.EndsWith("_B"), worn = id.EndsWith("_C");
            float cx = left ? .41f : -.41f, ex = left ? -.93f : .93f, cab = worn ? .07f : .24f;
            Physics.SyncTransforms(); var cc = Walker();
            cc.transform.position = o + new Vector3(cx, .02f, -3f); Physics.SyncTransforms();
            Stroll(cc, o, Vector3.forward, 200); var e = cc.transform.position - o;
            Check(Mathf.Abs(e.z + 1.09f) < .06f && e.y < .06f, $"{id}: a customer from the street stops at the counter (z {e.z:F2}, expected about -1.09; feet {e.y:F3} m)");
            cc.transform.position = o + new Vector3(ex, .02f, -3f); Physics.SyncTransforms();
            Stroll(cc, o, Vector3.forward, 260); e = cc.transform.position - o;
            Check(Mathf.Abs(e.z - cab) < .06f && Mathf.Abs(e.x - ex) < .1f && e.y < .06f, $"{id}: the stallholder comes in by the gap at the counter's end and stops at the drawer cabinet (x {e.x:F2}, z {e.z:F2}, expected about {cab:F2}; feet {e.y:F3} m)");
            cc.transform.position = o + new Vector3(-3f, .02f, -1.6f); Physics.SyncTransforms();
            Stroll(cc, o, Vector3.right, 260); e = cc.transform.position - o;
            Check(e.x > 2.5f && Mathf.Abs(e.z + 1.6f) < .1f && e.y < .06f, $"{id}: a walker passes along the front under the roof's edge unhindered (end x {e.x:F2}, z {e.z:F2}; feet {e.y:F3} m)");
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        static readonly Dictionary<string, Vector3> feet = new Dictionary<string, Vector3>();
        static Vector3 Foot(string id) => feet[id];

        // RS02 / RS03: walks against <ID>_Collision. Unity (x, up, z) = Blender (x, z, y). The stops were measured on the collision boxes
        // with level rays in Blender (gate steps and platform 0.16 / 0.32 / 0.48 / 0.50 m, smithy floor 0.18 m, shop porch 0.54 m) and
        // are a capsule radius (0.25 m) short of the surface hit.
        static void RsWalks(string id, Vector3 o)
        {
            Physics.SyncTransforms(); var cc = Walker();
            void Walk(string what, Vector3 start, Vector3 dir, int frames, Func<Vector3, Vector2, bool> ok)
            {
                cc.transform.position = o + start; Physics.SyncTransforms();
                var f = Stroll(cc, o, dir, frames); var end = cc.transform.position - o;
                Check(ok(end, f), $"{id}: {what} (end x {end.x:F2}, z {end.z:F2} m, feet {end.y:F3} m, {f.x:F3}-{f.y:F3} on the way)");
            }
            if (id.StartsWith("RS01_"))
            {
                // v002 stair (rs01_stair.py): ground floor 0.49, half landing 2.566 at the south wall (z -5.83), top landing 3.95 against the
                // guest-room partition (z -1.353), opening east onto the upper corridor (floor edge x -0.99); 20 risers of 0.173 m, treads 0.28 m
                Walk("walker from the street comes up the entry steps through the open front into the dining room (floor 0.49 m)", new Vector3(9f, .02f, -1.5f), Vector3.left, 150,
                     (e, f) => e.x < 6f && Mathf.Abs(e.y - .49f) < .04f);
                Walk("walker in the dining room goes up flight 1 from its foot at the north end to the half landing and stops at the south wall (z -5.83)",
                     new Vector3(-2.65f, .52f, -.6f), Vector3.back, 330, (e, f) => Mathf.Abs(e.y - 2.566f) < .05f && e.z < -5.4f && e.z > -5.7f);
                Walk("walker on the half landing turns and goes up flight 2 to the top landing and stops at the guest-room partition (z -1.353)",
                     new Vector3(-1.55f, 2.6f, -5.3f), Vector3.forward, 260, (e, f) => Mathf.Abs(e.y - 3.95f) < .04f && e.z > -1.75f && e.z < -1.45f);
                Walk("walker on the top landing walks east off it straight into the upper hall, past where the guest-room wall's free end stood (x 0.51, cut back to the partition in v002)",
                     new Vector3(-1.55f, 3.97f, -2.0f), Vector3.right, 150, (e, f) => Mathf.Abs(e.y - 3.95f) < .04f && e.x > 1.5f && f.x > 3.9f);
                Walk("walker on the upper floor walking west at the stair well is stopped by the new balustrade (x -0.95) and does not fall",
                     new Vector3(.6f, 3.97f, -4.2f), Vector3.left, 120, (e, f) => Mathf.Abs(e.y - 3.95f) < .04f && e.x > -.8f && e.x < -.5f && f.x > 3.9f);
                Walk("walker in the dining room walking west is stopped by the screen closing the space under flight 2 (x -0.99)",
                     new Vector3(1.0f, .52f, -3.0f), Vector3.left, 150, (e, f) => e.x > -.85f && e.x < -.55f && e.y < .7f);
                Walk("walker on the ground floor north of the stair walks south into flight 1's foot (x -2.65), not into the closed space beside it",
                     new Vector3(-1.55f, .52f, -.6f), Vector3.back, 120, (e, f) => e.z > -1.4f && Mathf.Abs(e.y - .49f) < .05f);
                Walk("walker in the upper hall walking east is stopped by the dado under the opened windows (x 5.44) and does not get onto the balcony",
                     new Vector3(2.0f, 3.97f, 0f), Vector3.right, 200, (e, f) => Mathf.Abs(e.y - 3.95f) < .04f && e.x > 5.0f && e.x < 5.3f && f.x > 3.9f);
                // two interior captures under a temporary warm point light per floor (the model has no lights of its own)
                var lamps = new[] { new Vector3(-.5f, 3.2f, -3f), new Vector3(-1.5f, 6.2f, -3.5f) }.Select(q =>
                {
                    var g = new GameObject("TempLamp"); var l = g.AddComponent<Light>(); l.type = LightType.Point; l.range = 9; l.intensity = 6; l.color = new Color(1f, .88f, .72f);
                    g.transform.position = o + q; return g;
                }).ToArray();
                Shot(id + "_stair_from_dining_room", o + new Vector3(-2.4f, 1.9f, -3.4f), o + new Vector3(2.6f, 2.0f, 1.2f), 60);
                Shot(id + "_top_landing_upper_floor", o + new Vector3(-1.4f, 4.4f, -3.6f), o + new Vector3(2.4f, 5.6f, -.4f), 60);
                Shot(id + "_upper_hall_open_windows", o + new Vector3(5.5f, 5.3f, .6f), o + new Vector3(1.2f, 5.5f, -2.0f), 60);
                Shot(id + "_balcony_open_shutters", o + new Vector3(5.6f, 5.0f, -1.2f), o + new Vector3(9.5f, 5.8f, 2.6f), 45);
                foreach (var g in lamps) UnityEngine.Object.DestroyImmediate(g);
            }
            else if (id.StartsWith("RS03_"))
            {
                foreach (float x in new[] { -.5f, 0f, .5f })
                    Walk($"walker on x {x:F1} climbs the three front steps onto the 0.50 m platform and walks through the middle bay past the columns (z 0.3-0.6)",
                         new Vector3(x, .02f, -4f), Vector3.forward, 230, (e, f) => Mathf.Abs(e.y - .5f) < .04f && e.z > 1.0f && Mathf.Abs(e.x - x) < .15f);
                Walk("walker on the platform walks on out of the back and down onto the ground behind", new Vector3(0, .52f, 1.2f), Vector3.forward, 120, (e, f) => e.z > 2.5f && e.y < .05f);
                foreach (float x in new[] { -2.6f, 2.6f })
                    Walk($"walker on the platform at x {x:F1} is stopped by the side bay's lattice screen (bars at z 0.38)", new Vector3(x, .55f, -1f), Vector3.forward, 120,
                         (e, f) => e.z < .2f && e.z > -.15f && Mathf.Abs(e.y - .5f) < .04f);
                foreach (float x in new[] { -3f, 3f })
                    Walk($"walker on the ground at x {x:F1} is stopped by the 0.50 m platform edge (z -1.30), higher than its 0.3 m step", new Vector3(x, .02f, -3.5f), Vector3.forward, 150,
                         (e, f) => e.z < -1.45f && e.z > -1.75f && f.y < .05f);
            }
            else if (id.StartsWith("RS02_Blacksmith"))
            {
                foreach (float x in new[] { 0f, .25f, .5f })
                    // the stump's box follows the log's lean (front face z -1.23 at x 0 to -1.12 at x 0.5, about -1.0 at x 0.9): the walker
                    // slides along it to the right a little and stays in front of it, it does not get through to the anvil
                    Walk($"walker on x {x:F2} steps onto the 0.18 m floor from the open front and is stopped in front of the anvil stump (front face z -1.23..-1.0; it slides along the slanted face, not through it)", new Vector3(x, .02f, -4f), Vector3.forward, 200,
                         (e, f) => e.z > -1.65f && e.z < -1.15f && e.x - x > -.1f && e.x - x < .6f && Mathf.Abs(e.y - .18f) < .05f);
                Walk("walker beside the quench tub is stopped by the forge front (z 0.25)", new Vector3(-1.6f, .2f, -.8f), Vector3.forward, 100, (e, f) => e.z > -.15f && e.z < .1f && Mathf.Abs(e.y - .18f) < .05f);
                Walk("walker behind the anvil is stopped by the back wall (z 2.19)", new Vector3(0, .2f, .1f), Vector3.forward, 150, (e, f) => e.z > 1.8f && e.z < 2.0f && Mathf.Abs(e.y - .18f) < .05f);
                Walk("walker is stopped by the low left wall (x -3.08)", new Vector3(-1f, .2f, -.8f), Vector3.left, 120, (e, f) => e.x < -2.7f && e.x > -2.95f && Mathf.Abs(e.y - .18f) < .05f);
                Walk("walker comes in from the open right side onto the floor, between the anvil and the workbench, up to the bellows (x -0.53)", new Vector3(5f, .02f, .6f), Vector3.left, 300,
                     (e, f) => e.x > -.45f && e.x < -.15f && Mathf.Abs(e.y - .18f) < .05f);
            }
            else if (id.StartsWith("RS02_MaterialShop"))
            {
                foreach (float x in new[] { -.35f, 0f, .45f })
                    Walk($"walker on x {x:F2} climbs the three 0.18 m steps onto the 0.54 m porch and stops at the closed door (z -2.755)", new Vector3(x, .02f, -5.6f), Vector3.forward, 240,
                         (e, f) => Mathf.Abs(e.y - .54f) < .04f && e.z > -3.15f && e.z < -2.9f && Mathf.Abs(e.x - x) < .15f);
                Walk("walker on the porch is stopped by the counter (x -1.44)", new Vector3(-.6f, .56f, -3.2f), Vector3.left, 100, (e, f) => e.x > -1.3f && e.x < -1.1f && Mathf.Abs(e.y - .54f) < .04f);
                // the walls stand on a stone footing that runs out to x -3.80 / 3.80 and z 2.80 and is higher than the 0.3 m step offset
                // (the wall face above it is at x -3.575 / 3.575, z 2.60): the walker stays on the ground outside the footing
                Walk("walker pushed at the left wall from outside stops outside its stone footing (x -3.80)", new Vector3(-6f, .02f, 0), Vector3.right, 200, (e, f) => e.x < -3.98f && e.x > -4.2f && f.y < .05f);
                Walk("walker pushed at the right wall from outside stops outside its stone footing (x 3.80)", new Vector3(6f, .02f, 0), Vector3.left, 200, (e, f) => e.x > 3.98f && e.x < 4.2f && f.y < .05f);
                Walk("walker pushed at the back wall from outside stops outside its stone footing (z 2.80)", new Vector3(0, .02f, 4.6f), Vector3.back, 200, (e, f) => e.z > 2.98f && e.z < 3.25f && f.y < .05f);
            }
            UnityEngine.Object.DestroyImmediate(cc.gameObject);
        }

        static void Shot(string file, Vector3 target, Vector3 eye, float fov = 40) => Shot(file, target, eye, fov, 0);

        // renders and saves; returns the mean of the middle `frac` of the picture (sRGB 0..1), or 0 when frac is 0
        static float Shot(string file, Vector3 target, Vector3 eye, float fov, float frac)
        {
            var cam = Camera.main; var rt = new RenderTexture(1600, 900, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            cam.transform.position = eye; cam.transform.LookAt(target); cam.fieldOfView = fov; cam.targetTexture = rt; cam.Render();
            RenderTexture.active = rt; var tex = new Texture2D(1600, 900, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, 1600, 900), 0, 0); tex.Apply();
            File.WriteAllBytes(Path.Combine(Out, file + ".png"), tex.EncodeToPNG());
            float mean = 0;
            if (frac > 0)
            {
                int w = (int)(1600 * frac), h = (int)(900 * frac); var px = tex.GetPixels(800 - w / 2, 450 - h / 2, w, h);
                mean = px.Average(c => (c.r + c.g + c.b) / 3f);
            }
            UnityEngine.Object.DestroyImmediate(tex);
            RenderTexture.active = null; cam.targetTexture = null; rt.Release(); Report.Add("SHOT " + file);
            return mean;
        }
    }
}
