using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace YunJing.Editor
{
    // A1 青溪村 Unity v1（Claude Code, 12/18），做法跟 D2SceneBuilder 一樣。
    // Blender（a1-scene/zones/a1_unity_export.py，village_zones.py 的 uexp 旗標）匯出：
    //   Assets/YunJing/Models/A1/A1P_*.fbx   重複擺放的原型（草、花、石頭、竹…），三級 LOD，位置在 A1_layout.json
    //   Assets/YunJing/Models/A1/A1C_x_y_d   每 50 m 一格合併的「密」物件（葉、草）：顏色在頂點色
    //   Assets/YunJing/Models/A1/A1C_x_y_s   每 50 m 一格合併的「疏」物件（牆、瓦、地面、石板）：烘好的底色貼圖 *_Albedo.png
    //   Assets/YunJing/Models/A1/A1B_*       單獨減面的大物件（大樟樹、石板廣場…）
    // 材質全部用 YunJing/A1Lit（D2VertexColour 的複製＋_CUT 葉片裁切；_HERO = 用貼圖）。
    // 批次：Unity.exe -batchmode -projectPath apps/game -executeMethod YunJing.Editor.A1SceneBuilder.BuildAndCapture -quit -logFile <log>
    public static class A1SceneBuilder
    {
        const string Root = "Assets/YunJing/Models/A1";
        const string ScenePath = "Assets/YunJing/Generated/A1_QingxiVillage.unity";
        const string MatPath = Root + "/A1_VertexColour.mat";
        const string CaptureDir = "Captures/A1";   // apps/game/Captures/A1（不進 git）
        const string FirstCam = "E1";

        [Serializable] class Proto { public string name; public string fbx; public string[] lods; public string albedo; public int cut; public int tris; public int count; }
        [Serializable] class Inst { public string proto; public float[] pos; public float[] rot; public float[] scl; }
        [Serializable] class Cell { public string fbx; public string[] lods; public string albedo; public string normal; public int cut; public int water; public int tris; public int objects; public string cell; }
        [Serializable] class Cam { public string name; public float[] pos; public float[] target; public float vfov; }
        [Serializable] class Layout { public Proto[] prototypes; public Inst[] instances; public Cell[] cells; public Cam[] cameras; public float[] sunDir; public float[] sunColour; public float sunEnergy; public float[] fogColour; public float[] skyColour; }

        struct Part { public Mesh mesh; public Matrix4x4 local; }

        static string AssetPath(string f) => Root + "/" + f;

        [MenuItem("YunJing/A1/Build scene")]
        public static void Build() => BuildScene();

        [MenuItem("YunJing/A1/Build scene and capture views")]
        public static void BuildAndCapture() => Capture(BuildScene());

        static readonly Dictionary<string, Material> TexMats = new Dictionary<string, Material>();

        // 12/19 Blender 用 AgX 算圖會把顏色壓淡；Unity 沒有 → 石板、屋瓦偏橘。A1 材質飽和度調低、不加暖
        static readonly System.Text.RegularExpressions.Regex VegRx = new System.Text.RegularExpressions.Regex(@"_d(_LOD\d)?\.fbx$|_d$|crown|leaf|leaves|grass|fern|flower|weed|moss|shrub|bush|hedge|bamboo|clover|herb|reed|plant|vine|ivy|crop|rice|tuft|clump|TR\d", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
        const float CrownAOGain = 6f;
        const float ScatSat = .8f, ScatWarm = .05f;   // 12/21 草：鮮豔度 0.6 vs Blender 0.42、偏綠（R/G 0.8 vs 0.9）；稻子有自己的材質不受影響
        const float GroundSat = .72f;   /* v2：.5 變灰紫 */   // 12/21 地面、路面：Unity 鮮豔度 0.4 vs Blender 0.2（偏橘黃）
        const float BambooAOMin = .3f;
        const float RiceSat = .85f, RiceExp = .4f, RiceWarm = .1f, RiceTrans = .7f;   // v1 .7/.3 變灰銀色   // 12/21 稻子太黃太鮮（Blender 淡米金 164/151/88）
        const float LeafExp = -.45f, LeafSat = .95f, LeafAmb = .42f, LeafTrans = .9f, WoodExp = -.45f, WoodSat = 1f, WoodAmb = .7f;   // 12/21 樹葉（貼圖鏤空）：比 Blender 暗又太綠（71/98/40 vs 94/116/64）；原 -.85/.95
        const float AmbientScale = .87f, SunIntensity = 2.6f;   // v1 .78/2.2 太暗（41/103/155）   // 12/20 影子比 Blender 亮（最暗一成 59 vs 47）、亮部不夠（168 vs 176）→ 天光減、太陽加
        const float CrownSat = 1.0f, CrownWarm = .05f; static readonly Vector4 CrownTint = new Vector4(1.02f, .99f, .82f, 1f);   /* 12/21 1.3→1.06 高空偏黃（v2） */   // v2：1.35 變純綠 → 往黃橄欖偏（Blender 紅≈綠）   // 12/20 樹冠葉子比 Blender 偏藍、不夠飽和（藍 56 vs 27）   // 12/20 竹林最下面的亮度（Blender 竹林裡面最暗約一半）
        static bool IsVeg(string n) => !string.IsNullOrEmpty(n) && VegRx.IsMatch(n);
        static readonly Vector4 GradeTint = new Vector4(1f, .88f, .86f, 1f) * 1.1f;   // 12/20 ×1.1：天光減弱後中間亮度 114 vs 121   // 12/20 白平衡：12 個鏡頭量 Blender/Unity = R .95 G .89 B .88 → 綠藍壓下（線性空間）
        static void A1Grade(Material m) { m.SetFloat("_GSat", 1.08f); m.SetFloat("_GWarm", 0f); m.SetFloat("_GExp", .1f); m.SetFloat("_GCon", 1.25f); m.SetFloat("_GAgx", 1f); m.SetVector("_GTint", GradeTint); }   // 12/20 v2：量過 Blender vs Unity（亮度 .51/.60、對比 .22/.17、飽和 .31/.14）→ 暗 .4 檔、對比、飽和拉回   // 12/20：加 AgX（跟 Blender 一樣收亮部）   // 12/19 v7：整體比 Blender 暗約三成（石板 131 vs 175）→ 曝光 +.25 → +.5

        static Material TexMat(string albedo, Material fallback, bool cut = false, string normal = null)
        {
            if (string.IsNullOrEmpty(albedo)) return fallback;
            if (TexMats.TryGetValue(albedo, out var m)) return m;
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(AssetPath(albedo));
            if (tex == null) { Debug.LogWarning("A1 missing texture " + albedo); return fallback; }
            if (cut && AssetImporter.GetAtPath(AssetPath(albedo)) is TextureImporter ti && !ti.mipMapsPreserveCoverage)
            {   // 12/21 葉片貼圖縮小（遠處）時透明邊被平均掉 → 大部分葉子被裁掉，遠處的樹越看越稀。保留覆蓋面積。
                ti.mipMapsPreserveCoverage = true; ti.alphaTestReferenceValue = .5f; ti.SaveAndReimport();
                tex = AssetDatabase.LoadAssetAtPath<Texture2D>(AssetPath(albedo));
            }
            var mp = AssetPath(Path.GetFileNameWithoutExtension(albedo) + ".mat");
            m = AssetDatabase.LoadAssetAtPath<Material>(mp);
            if (m == null)
            {
                m = new Material(Shader.Find("YunJing/A1Lit")) { enableInstancing = true };
                AssetDatabase.CreateAsset(m, mp);
            }
            m.SetTexture("_MainTex", tex); m.EnableKeyword("_HERO"); m.SetFloat("_Hero", 1); m.SetFloat("_Wet", 0); A1Grade(m); if (!cut) { m.SetFloat("_GSat", .92f); m.SetFloat("_GCon", 1.2f); }   // 12/23 1.35 是補以前的灰，現在讓陶罐、布太鮮豔
            m.SetFloat("_GroundSat", cut ? 1 : fallback.GetFloat("_GroundSat"));   // 12/21 植物、葉片不動
            if (!string.IsNullOrEmpty(normal))   // 12/19 tex2：Blender 烘的切線空間法線（石縫、灰泥起伏）
            {
                var nt = AssetDatabase.LoadAssetAtPath<Texture2D>(AssetPath(normal));
                if (nt != null) { m.SetTexture("_BumpMap", nt); m.SetFloat("_BumpScale", 1f); } else Debug.LogWarning("A1 missing normal " + normal);
            }
            if (albedo.StartsWith("A1B_CrownWood") || albedo.StartsWith("A1B_Strand")) { m.SetFloat("_GExp", -.3f); m.SetFloat("_AmbMul", .6f); }   // 12/23 大樟樹樹幹發白
            if (cut) { m.EnableKeyword("_CUT"); m.SetFloat("_Cut", 1); m.SetFloat("_Wrap", .45f); m.renderQueue = 2450; m.SetFloat("_GExp", LeafExp); m.SetFloat("_GSat", LeafSat); m.SetFloat("_AmbMul", LeafAmb); m.SetFloat("_Trans", LeafTrans); m.SetFloat("_GWarm", .04f); }   // 12/20 v3：飽和 1.3 變螢光綠 → 葉子壓暗、偏橄欖   // 12/19 v9：1.05 太鮮綠（132,184,33）；v8：天光加強後樹葉太亮太淡（177,212,123 vs Blender 138,162,65）→ 葉子單獨壓暗、飽和度回來
            EditorUtility.SetDirty(m);
            TexMats[albedo] = m;
            return m;
        }

        static Material ProcMat(string name, string kw, Material baseMat)
        {
            var mp = Root + "/" + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(mp);
            if (m == null) { m = new Material(baseMat); AssetDatabase.CreateAsset(m, mp); }
            m.CopyPropertiesFromMaterial(baseMat); m.shaderKeywords = new string[0];
            m.SetFloat("_VegAO", 0); m.SetFloat("_GroundSat", 1); m.SetFloat("_HAO", 0); m.SetFloat("_Trans", 0); m.SetColor("_Tint", Color.white);
            m.SetFloat("_ZOffF", 0); m.SetFloat("_ZOffU", 0);
            m.EnableKeyword(kw); if (kw == "_FIBRE") { m.SetFloat("_GSat", .62f); m.SetFloat("_GCon", 1.2f); } m.SetFloat(kw == "_WALL" ? "_Wall" : kw == "_FIBRE" ? "_Fibre" : kw == "_SCAN" ? "_Scan" : kw == "_EARTH" ? "_Earth" : kw == "_PAVE" ? "_Pave" : "_Roof", 1);
            if (kw == "_WALL") m.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "/rough_plaster_broken_diff_1k.jpg"));
            EditorUtility.SetDirty(m); return m;
        }

        static Material PaveMat(Material b) { var m = ProcMat("A1_PaveProcedural", "_PAVE", b); m.SetFloat("_GExp", b.GetFloat("_GExp") + .15f); m.SetFloat("_GSat", .68f); m.SetFloat("_GCon", 1.1f); m.SetFloat("_ObjSpace", 0); EditorUtility.SetDirty(m); return m; }
        static Material RockMat(Material b) { var m = ProcMat("A1_RockProcedural", "_PAVE", b); m.SetFloat("_GSat", .95f); m.SetFloat("_GCon", 1.15f); m.SetFloat("_ObjSpace", 0); EditorUtility.SetDirty(m); return m; }
        [Serializable] class TexRec { public string key; public int cut; public int nrm; public float[] mul; public int vc; }
        [Serializable] class TexList { public TexRec[] tex; }
        [Serializable] class SmokeRec { public string name; public float[] at; public float[] lo; public float[] hi; }
        [Serializable] class SmokeList { public SmokeRec[] smoke; }
        static readonly System.Text.RegularExpressions.Regex LeafyTex = new System.Text.RegularExpressions.Regex(@"UG0|SH0|Fern|Hedge|Leaf|Vine|Rice|Shrub|Plant|Vegetable|Crop|Flower|Grass|TE02|FieldQC|QC01", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
        // 12/23 本來就有貼圖的東西：用原圖、原 UV（pave-trial/tex_export.py）
        static Material OrigMat(TexRec r, Material fallback)
        {
            var m = TexMat("A1T_" + r.key + ".png", fallback, r.cut == 1, r.nrm == 1 ? "A1T_" + r.key + "_Normal.png" : null);
            bool leafy = LeafyTex.IsMatch(r.key);
            if (r.cut == 1 && !leafy) { m.SetFloat("_GExp", .1f); m.SetFloat("_GSat", 1.05f); m.SetFloat("_AmbMul", 1); m.SetFloat("_Trans", .25f); m.SetFloat("_GWarm", 0); m.SetFloat("_Wrap", 0); m.SetFloat("_GCon", 1.2f); }
            if (r.cut == 0 && leafy) { m.SetFloat("_GExp", -.4f); m.SetFloat("_GSat", .85f); m.SetFloat("_GWarm", .04f); }
            m.SetFloat("_VMul", r.vc);
            if (r.mul != null && r.mul.Length == 3) m.SetColor("_Tint", new Color(r.mul[0], r.mul[1], r.mul[2]));
            EditorUtility.SetDirty(m); return m;
        }

        static Color Tone(Color c, float r, float g, float b) => new Color(c.r * r, c.g * g, c.b * b);
        static Material EarthMat(Material baseMat, Material groundMat)
        {
            var m = ProcMat("A1_EarthProcedural", "_EARTH", groundMat); m.SetFloat("_GroundSat", GroundSat); m.SetFloat("_GSat", .95f); m.SetFloat("_GCon", 1.2f);
            m.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "/A1M_brown_mud_02.png")); EditorUtility.SetDirty(m); return m;
        }
        // 12/23 掃描照片箱型投影（石頭、木板、牆頂瓦）
        static Material ScanMat(string name, string tex, float scale, float bump, float tile, Material baseMat)
        {
            var m = ProcMat(name, "_SCAN", baseMat);
            m.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "/A1M_" + tex + ".png")); m.SetTexture("_BumpMap", AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "/A1M_" + tex + "_Normal.png"));
            m.SetFloat("_ScanScale", scale); m.SetFloat("_BumpScale", bump); m.SetFloat("_ScanTile", tile); EditorUtility.SetDirty(m); return m;
        }

        static Material PlankMat(Material b) { var m = ScanMat("A1_PlankScan", "old_planks_02", .714f, 1f, 0, b); m.SetFloat("_GSat", .6f); m.SetFloat("_GExp", -.25f); EditorUtility.SetDirty(m); return m; }   // 12/23 橋柱太紅
        // 溪水：不烘焙，用 A1Water 著色器（世界座標漣漪、天空反射、霧）
        static Material WaterMat()
        {
            var mp = AssetPath("A1_Water.mat");
            var m = AssetDatabase.LoadAssetAtPath<Material>(mp);
            if (m == null) { m = new Material(Shader.Find("YunJing/A1Water")); AssetDatabase.CreateAsset(m, mp); }
            // 12/21 溪水：太不透明、偏青藍（Blender 清、偏暗綠、看得到底下石頭）
            m.SetColor("_Shallow", new Color(.20f, .29f, .20f)); m.SetColor("_Deep", new Color(.07f, .13f, .09f));
            m.SetColor("_Sky", new Color(.36f, .48f, .36f)); m.SetColor("_Deep", new Color(.05f, .16f, .12f)); m.SetFloat("_Absorb", .8f); m.SetFloat("_Refract", .035f); EditorUtility.SetDirty(m);
            return m;
        }

        // 12/19 光線第一步：原本只有 1 層陰影、50 m 內才有影子、硬邊 → 遠處沒影子（高空圖很平）、近處鋸齒。
        //       改 4 層、250 m、柔邊、4096；加 URP 的 SSAO（A1Lit 讀它）。URP.asset／Renderer.asset 是全專案共用的，D2 也會變好（影子更遠更柔），D2 的 shader 不讀 SSAO。
        internal static void SetupRendering()
        {
            var urp = AssetDatabase.LoadAssetAtPath<ScriptableObject>("Assets/YunJing/Generated/URP.asset");
            if (urp != null)
            {
                var so = new SerializedObject(urp);
                void F(string k, float v) { var p = so.FindProperty(k); if (p != null) p.floatValue = v; else Debug.LogWarning("A1_RS missing " + k); }
                void I(string k, int v) { var p = so.FindProperty(k); if (p != null) p.intValue = v; else Debug.LogWarning("A1_RS missing " + k); }
                I("m_RequireDepthTexture", 1); I("m_RequireOpaqueTexture", 1); I("m_OpaqueDownsampling", 0);   // 12/21 溪水折射、深淺要用
                void B(string k, bool v) { var p = so.FindProperty(k); if (p != null) p.boolValue = v; else Debug.LogWarning("A1_RS missing " + k); }
                F("m_ShadowDistance", 250); I("m_ShadowCascadeCount", 3); { var c3 = so.FindProperty("m_Cascade3Split"); if (c3 != null) c3.vector2Value = new Vector2(.05f, .24f); } I("m_MainLightShadowmapResolution", 4096);
                B("m_SoftShadowsSupported", true); I("m_SoftShadowQuality", 3);
                var c4 = so.FindProperty("m_Cascade4Split"); if (c4 != null) c4.vector3Value = new Vector3(.04f, .14f, .4f);
                so.ApplyModifiedPropertiesWithoutUndo(); EditorUtility.SetDirty(urp);
            }
            var rd = AssetDatabase.LoadAssetAtPath<ScriptableObject>("Assets/YunJing/Generated/Renderer.asset");
            if (rd != null) { var so0 = new SerializedObject(rd); var cdm = so0.FindProperty("m_CopyDepthMode"); if (cdm != null) { cdm.intValue = 0; so0.ApplyModifiedPropertiesWithoutUndo(); } }   // 12/21 深度在畫水之前就準備好（原本 1＝畫完透明物才複製 → 水讀不到溪底）
            var t = Type.GetType("UnityEngine.Rendering.Universal.ScreenSpaceAmbientOcclusion, Unity.RenderPipelines.Universal.Runtime");
            if (rd != null && t != null)
            {
                var so = new SerializedObject(rd); var list = so.FindProperty("m_RendererFeatures"); var maps = so.FindProperty("m_RendererFeatureMap");
                ScriptableObject ssao = null;
                for (int k = 0; k < list.arraySize; k++) { var o = list.GetArrayElementAtIndex(k).objectReferenceValue as ScriptableObject; if (o != null && o.GetType() == t) ssao = o; }
                if (ssao == null)
                {
                    ssao = ScriptableObject.CreateInstance(t); ssao.name = "SSAO";
                    AssetDatabase.AddObjectToAsset(ssao, rd);
                    list.arraySize++; list.GetArrayElementAtIndex(list.arraySize - 1).objectReferenceValue = ssao;
                    if (maps != null && AssetDatabase.TryGetGUIDAndLocalFileIdentifier(ssao, out string _, out long lid)) { maps.arraySize++; maps.GetArrayElementAtIndex(maps.arraySize - 1).longValue = lid; }
                    so.ApplyModifiedPropertiesWithoutUndo();
                }
                var ss = new SerializedObject(ssao); var st = ss.FindProperty("m_Settings");
                if (st != null)
                {
                    void SF(string k, float v) { var p = st.FindPropertyRelative(k); if (p != null) p.floatValue = v; else Debug.LogWarning("A1_RS ssao missing " + k); }
                    SF("Intensity", .6f); SF("Radius", .6f); SF("DirectLightingStrength", .3f); SF("Falloff", 120f);
                    var src = st.FindPropertyRelative("Source"); if (src != null) src.enumValueIndex = 0; var aft = st.FindPropertyRelative("AfterOpaque"); if (aft != null) aft.boolValue = true;   /* 12/23 畫完再加角落陰影：不用先把整個場景多畫一遍（每格省 7 ms） */   // Depth（A1Lit 沒有 DepthNormals pass）
                }
                ss.ApplyModifiedPropertiesWithoutUndo(); EditorUtility.SetDirty(ssao); EditorUtility.SetDirty(rd);
            }
            else Debug.LogWarning("A1_RS no SSAO type " + (t == null));
            AssetDatabase.SaveAssets();
            Debug.Log("A1_RS done");
        }

        static Layout BuildScene()
        {
            SetupRendering();
            FixImporters();
            TexMats.Clear();
            var layout = JsonUtility.FromJson<Layout>(File.ReadAllText(AssetPath("A1_layout.json")));
            var mat = AssetDatabase.LoadAssetAtPath<Material>(MatPath);
            if (mat == null)
            {
                mat = new Material(Shader.Find("YunJing/A1Lit")) { enableInstancing = true };
                AssetDatabase.CreateAsset(mat, MatPath);
            }
            mat.SetFloat("_Wet", 0); A1Grade(mat); mat.SetFloat("_GroundSat", GroundSat);   // 12/21 地面、路面朝上的面降飽和
            // 12/20：頂點色的植物（格子 _d、樹冠、草叢原型）飽和 1.35 會變螢光綠 → 另一個材質，壓暗、偏橄欖（跟 Blender 的深綠一樣）
            var vegMat = AssetDatabase.LoadAssetAtPath<Material>(MatPath.Replace(".mat", "_Veg.mat"));
            if (vegMat == null) { vegMat = new Material(mat); AssetDatabase.CreateAsset(vegMat, MatPath.Replace(".mat", "_Veg.mat")); }
            vegMat.CopyPropertiesFromMaterial(mat); vegMat.SetFloat("_GroundSat", 1); vegMat.SetFloat("_GExp", -.55f); vegMat.SetFloat("_GSat", .9f); vegMat.SetFloat("_GWarm", .04f);
            // 12/20：大樟樹樹冠 — 頂點 alpha 是天空可見度，只壓暗天光（太陽照到的外層照樣亮）
            var crownMat = AssetDatabase.LoadAssetAtPath<Material>(MatPath.Replace(".mat", "_Crown.mat"));
            if (crownMat == null) { crownMat = new Material(vegMat); AssetDatabase.CreateAsset(crownMat, MatPath.Replace(".mat", "_Crown.mat")); }
            crownMat.CopyPropertiesFromMaterial(vegMat); crownMat.SetFloat("_VegAO", 1); crownMat.SetFloat("_Trans", LeafTrans * .3f); crownMat.SetFloat("_AmbMul", .38f);   /* 12/21 高空偏黃：透光是黃的、樹冠裡天光太亮 → 少透光、壓天光 */ crownMat.SetFloat("_AOGain", CrownAOGain); crownMat.SetFloat("_AOStr", 1); crownMat.SetFloat("_GSat", CrownSat); crownMat.SetFloat("_GWarm", CrownWarm); crownMat.SetVector("_GTint", Vector4.Scale(GradeTint, CrownTint)); crownMat.SetFloat("_GExp", -.1f); crownMat.SetFloat("_GCon", 1.5f); EditorUtility.SetDirty(crownMat);

            var bambooLeafMat = AssetDatabase.LoadAssetAtPath<Material>(MatPath.Replace(".mat", "_Bamboo.mat"));
            if (bambooLeafMat == null) { bambooLeafMat = new Material(vegMat); AssetDatabase.CreateAsset(bambooLeafMat, MatPath.Replace(".mat", "_Bamboo.mat")); }
            bambooLeafMat.CopyPropertiesFromMaterial(vegMat);

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var root = new GameObject("A1_QingxiVillage").transform;

            // 格子與大物件：LOD0 近、LOD1 中、LOD2 遠（格子 50 m，大約在 60 m / 200 m 換）
            long cellTris = 0;
            var cells = new GameObject("Cells").transform; cells.SetParent(root, false);
            float[] ch = { .30f, .07f, .004f };
            var scatPath = Root + "/A1_scatter.bytes";
            var scatData = AssetDatabase.LoadAssetAtPath<TextAsset>(scatPath);
            Material rockA(string nm, Vector4 hi, float k) { var r = ProcMat(nm, "_PAVE", mat); r.SetFloat("_ObjSpace", 1); r.SetVector("_RockHi", hi); r.SetFloat("_RockK", k); r.SetFloat("_GSat", .8f); r.SetFloat("_GCon", 1.15f); r.enableInstancing = true; EditorUtility.SetDirty(r); return r; }
            foreach (var c in layout.cells)
            {
                if (scatData != null && c.fbx.StartsWith("A1S_")) continue;   // 12/20 地上撒的東西改用 instancing（A1Scatter）
                var m = c.water == 1 ? WaterMat() : c.fbx.StartsWith("A1B_CrownLeaves") ? crownMat : TexMat(c.albedo, IsVeg(c.fbx) ? vegMat : mat, c.cut == 1, c.normal);
                var files = c.lods != null && c.lods.Length > 0 ? c.lods : new[] { c.fbx };
                var hold = new GameObject(Path.GetFileNameWithoutExtension(c.fbx)).transform; hold.SetParent(cells, false);
                var la = new List<LOD>();
                for (int li = 0; li < files.Length; li++)
                {
                    var rs = new List<Renderer>();
                    foreach (var part in Meshes(files[li])) { rs.Add(Make(hold, "LOD" + li, part, m, true)); if (li == 0) cellTris += part.mesh.GetIndexCount(0) / 3; }
                    if (rs.Count > 0) la.Add(new LOD(ch[Mathf.Min(li, ch.Length - 1)], rs.ToArray()));
                }
                if (la.Count > 1) { var lg = hold.gameObject.AddComponent<LODGroup>(); lg.SetLODs(la.ToArray()); lg.RecalculateBounds(); }
            }

            // 12/22 即時算材質：牆（H*_Plaster）、屋瓦（QX_OldTile）照 Blender 配方在遊戲裡算，不烘貼圖 → 靠多近都清楚、沒有黑點
            foreach (var fp in Directory.GetFiles(Root, "A1H_*.fbx"))
            {
                var f = Path.GetFileName(fp); if (f.Contains("_LOD1")) continue;
                var pm = f.Contains("Walls") ? ProcMat("A1_WallProcedural", "_WALL", vegMat) : f.Contains("_M_Plaster") ? ProcMat("A1_WallProcedural", "_WALL", vegMat) : f.Contains("_M_Rock") ? RockMat(mat) : f.Contains("Roofs") ? ProcMat("A1_RoofProcedural", "_ROOF", vegMat)
                    : f.Contains("_M_Stone") ? ScanMat("A1_StoneScan", "japanese_stone_wall", .625f, 1.2f, 0, vegMat)
                    : f.Contains("_M_Planks") ? PlankMat(vegMat)
                    : f.Contains("_M_CapTile") ? ScanMat("A1_CapTileScan", "ceramic_roof_01", .833f, 1f, 1, vegMat)
                    : f.Contains("_M_Earth") ? EarthMat(vegMat, mat) : f.Contains("_M_Pave") ? PaveMat(mat) : f.Contains("_M_Fibre") ? ProcMat("A1_FibreProcedural", "_FIBRE", vegMat) : null;
                if (pm == null) continue;
                var hold = new GameObject(Path.GetFileNameWithoutExtension(f)).transform; hold.SetParent(cells, false);
                var l0 = new List<Renderer>(); foreach (var part in Meshes(f)) { l0.Add(Make(hold, "LOD0", part, pm, true)); cellTris += part.mesh.GetIndexCount(0) / 3; }
                var f1 = f.Replace(".fbx", "_LOD1.fbx");
                if (File.Exists(Root + "/" + f1)) { var l1 = new List<Renderer>(); foreach (var part in Meshes(f1)) l1.Add(Make(hold, "LOD1", part, pm, true)); var lg = hold.gameObject.AddComponent<LODGroup>(); lg.SetLODs(new[] { new LOD(.45f, l0.ToArray()), new LOD(.004f, l1.ToArray()) }); lg.RecalculateBounds(); }
            }

            // 12/23 發光面與炊煙
            Material plain(string nm, string sh) { var mp = MatPath.Replace(".mat", nm + ".mat"); var q = AssetDatabase.LoadAssetAtPath<Material>(mp); if (q == null) { q = new Material(Shader.Find(sh)); AssetDatabase.CreateAsset(q, mp); } return q; }
            if (File.Exists(Root + "/A1H_Glow.fbx")) { var gm = plain("_Glow", "YunJing/A1Glow"); foreach (var part in Meshes("A1H_Glow.fbx")) { var gr = Make(cells, "Glow", part, gm, false); gr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; } }
            if (File.Exists(Root + "/A1_smoke.json"))
                foreach (var k in JsonUtility.FromJson<SmokeList>(File.ReadAllText(Root + "/A1_smoke.json")).smoke)
                {
                    var sg = GameObject.CreatePrimitive(PrimitiveType.Quad); UnityEngine.Object.DestroyImmediate(sg.GetComponent<Collider>()); sg.name = "Smoke_" + k.name; sg.transform.SetParent(cells, false);
                    float hh = (k.hi[1] - k.lo[1]) * 1.15f; sg.transform.position = new Vector3(k.at[0], k.at[1] + hh / 2, k.at[2]);
                    sg.transform.localScale = new Vector3(hh * 1.4f, hh, 1);
                    var qr = sg.GetComponent<MeshRenderer>(); qr.sharedMaterial = plain("_Smoke", "YunJing/A1Smoke"); qr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                }

            // 12/23 原圖物件
            var tj = Root + "/A1T_tex.json";
            if (File.Exists(tj))
                foreach (var r in JsonUtility.FromJson<TexList>(File.ReadAllText(tj)).tex)
                {
                    Material om = null;
                    foreach (var fp in Directory.GetFiles(Root, "A1T_" + r.key + "_*.fbx"))
                    {
                        if (om == null) om = OrigMat(r, mat);
                        var hold = new GameObject(Path.GetFileNameWithoutExtension(fp)).transform; hold.SetParent(cells, false); var rs = new List<Renderer>();
                        foreach (var part in Meshes(Path.GetFileName(fp))) { rs.Add(Make(hold, "LOD0", part, om, true)); cellTris += part.mesh.GetIndexCount(0) / 3; }
                        if (rs.Count > 0) { var lg = hold.gameObject.AddComponent<LODGroup>(); lg.SetLODs(new[] { new LOD(.01f, rs.ToArray()) }); lg.RecalculateBounds(); }
                    }
                }

            // 12/20 地上撒的東西：每種一份網格 + GPU instancing
            if (scatData != null)
            {
                var names = new List<string>(); var hiNames = new List<string>();
                using (var br = new BinaryReader(new MemoryStream(scatData.bytes)))
                {
                    br.ReadChars(4); int ver = br.ReadInt32(); int kinds = br.ReadInt32();
                    for (int k = 0; k < kinds; k++)
                    {
                        int nb = br.ReadInt32(); names.Add(System.Text.Encoding.UTF8.GetString(br.ReadBytes(nb)));
                        string hn = ""; if (ver >= 2) { nb = br.ReadInt32(); hn = System.Text.Encoding.UTF8.GetString(br.ReadBytes(nb)); }
                        hiNames.Add(hn);
                        int cnt = br.ReadInt32(); br.BaseStream.Seek((long)cnt * 64, SeekOrigin.Current);
                    }
                }
                var scatMat = AssetDatabase.LoadAssetAtPath<Material>(MatPath.Replace(".mat", "_Scatter.mat"));
                if (scatMat == null) { scatMat = new Material(mat); AssetDatabase.CreateAsset(scatMat, MatPath.Replace(".mat", "_Scatter.mat")); }
                scatMat.CopyPropertiesFromMaterial(mat); scatMat.SetFloat("_GroundSat", 1); scatMat.SetFloat("_GExp", mat.GetFloat("_GExp") + .25f); scatMat.SetFloat("_GSat", ScatSat); scatMat.SetFloat("_GWarm", ScatWarm); scatMat.EnableKeyword("_SCATTER"); scatMat.enableInstancing = true; EditorUtility.SetDirty(scatMat);
                var ms = new Mesh[names.Count]; var ls = new Matrix4x4[names.Count];
                for (int k = 0; k < names.Count; k++)
                {
                    var parts = Meshes(names[k]);
                    if (parts.Count > 0) { ms[k] = parts[0].mesh; ls[k] = parts[0].local; }
                    if (parts.Count > 1) Debug.LogWarning("A1 scatter kind has several meshes " + names[k]);
                }
                var mh = new Mesh[names.Count]; int nhi = 0; var noSh = new bool[names.Count];
                for (int k = 0; k < names.Count; k++) noSh[k] = names[k].StartsWith("A1K_l") || names[k].StartsWith("A1K_p");
                for (int k = 0; k < names.Count; k++)
                {
                    if (string.IsNullOrEmpty(hiNames[k])) continue;
                    var parts = Meshes(hiNames[k]);
                    if (parts.Count == 0) continue;
                    mh[k] = parts[0].mesh; nhi++;
                    if (parts[0].local != ls[k]) Debug.LogWarning("A1 scatter hi local differs " + hiNames[k]);
                }
                var sgo = new GameObject("Scatter"); sgo.transform.SetParent(root, false);
                var sct = sgo.AddComponent<A1Scatter>(); sct.data = scatData; sct.meshes = ms; sct.meshesHi = mh; sct.hiNoShadow = noSh; 
                var riceMat = AssetDatabase.LoadAssetAtPath<Material>(MatPath.Replace(".mat", "_Rice.mat"));
                if (riceMat == null) { riceMat = new Material(scatMat); AssetDatabase.CreateAsset(riceMat, MatPath.Replace(".mat", "_Rice.mat")); }
                riceMat.CopyPropertiesFromMaterial(scatMat); riceMat.SetFloat("_GSat", RiceSat); riceMat.SetFloat("_GExp", RiceExp); riceMat.SetFloat("_GWarm", RiceWarm); riceMat.SetFloat("_Trans", RiceTrans); EditorUtility.SetDirty(riceMat);
                var kms = new Material[names.Count]; for (int k = 0; k < names.Count; k++) if (names[k].Contains("Rice")) kms[k] = riceMat;
                {   // 12/23 碎石、路石板、溪底卵石、岸石 → 即時花崗岩
                    Material pb = rockA("A1_RockPebble", new Vector4(.31f, .245f, .165f), 1f), sl = rockA("A1_RockSlab", new Vector4(.235f, .198f, .15f), 1.134f), bk = rockA("A1_RockBank", new Vector4(.2f, .175f, .13f), 2.504f), cb = rockA("A1_RockCobble", new Vector4(.24f, .215f, .17f), 1.2f);
                    for (int k = 0; k < names.Count; k++) { var q = names[k]; if (q.StartsWith("A1K_r")) kms[k] = int.Parse(q.Substring(5, 2)) < 10 ? pb : sl; else if (q.StartsWith("A1K_b")) kms[k] = bk; else if (q.StartsWith("A1K_c")) kms[k] = cb; }
                }
                sct.kindMaterials = kms; var kf = new float[names.Count]; for (int k = 0; k < names.Count; k++) if (names[k].Contains("Rice")) kf[k] = 3f; sct.kindFar = kf; var kw = new float[names.Count]; for (int k = 0; k < names.Count; k++) if (names[k].Contains("Rice")) kw[k] = 1.8f; sct.kindWiden = kw; var kc = new float[names.Count]; for (int k = 0; k < names.Count; k++) if (names[k].Contains("Rice")) kc[k] = 1.5f; sct.kindCanopy = kc; sct.canopyMaterial = vegMat; sct.locals = ls; sct.material = scatMat; sct.Load();
                Debug.Log($"A1_SCATTER kinds={names.Count} hi={nhi} inst={sct.InstanceCount}");
            }

            // 原型：每種三級
            var protoLods = new Dictionary<string, List<List<Part>>>();
            var protoMat = new Dictionary<string, Material>();
            foreach (var p in layout.prototypes)
            {
                var lods = new List<List<Part>>();
                foreach (var f in (p.lods != null && p.lods.Length > 0 ? p.lods : new[] { p.fbx }))
                {
                    var parts = Meshes(f);
                    if (parts.Count > 0) lods.Add(parts);
                }
                protoLods[p.name] = lods; protoMat[p.name] = TexMat(p.albedo, IsVeg(p.name) ? vegMat : mat, p.cut == 1);
                if (p.name.StartsWith("A1P_FW_") && p.name.EndsWith("_Wood"))   // 12/21 外圍大樹樹幹：原本用牆石調色（發白）→ 壓暗、天光減
                {
                    var wm = AssetDatabase.LoadAssetAtPath<Material>(MatPath.Replace(".mat", "_TreeWood.mat"));
                    if (wm == null) { wm = new Material(mat); AssetDatabase.CreateAsset(wm, MatPath.Replace(".mat", "_TreeWood.mat")); }
                    wm.CopyPropertiesFromMaterial(mat); wm = ScanMat("A1_TreeBarkScan", "oak_bark", .5f, 1.3f, 0, mat); wm.SetFloat("_ObjSpace", 1); wm.SetColor("_Tint", new Color(.8f, .75f, .69f)); wm.SetFloat("_GExp", -.15f); wm.SetFloat("_GSat", .75f); wm.SetFloat("_AmbMul", WoodAmb); wm.enableInstancing = true; EditorUtility.SetDirty(wm);   // 12/23 舊烘焙太糊又發黑 → 直接投影掃描樹皮
                    protoMat[p.name] = wm;
                }
                if (p.name.StartsWith("A1P_Bamboo_Clump") && lods.Count > 0)   // 12/20 竹林：竹竿原本用牆石的調色（太亮太鮮）→ 跟植物一樣；越下面越暗
                {
                    float top = 0; foreach (var part in lods[0]) top = Mathf.Max(top, part.mesh.bounds.max.y);
                    var bm = p.albedo != null ? protoMat[p.name] : bambooLeafMat;
                    bm.SetFloat("_GExp", .27f); bm.SetFloat("_GSat", .85f); bm.SetFloat("_GWarm", vegMat.GetFloat("_GWarm"));
                    bm.SetFloat("_HAO", 1); bm.SetFloat("_HAOTop", Mathf.Max(1, top)); bm.SetFloat("_HAOMin", BambooAOMin); EditorUtility.SetDirty(bm);
                    protoMat[p.name] = bm;
                    Debug.Log($"A1_BAMBOO {p.name} top={top:F1} mat={bm.name}");
                }
            }
            var inst = new GameObject("Instances").transform; inst.SetParent(root, false);
            var groups = new Dictionary<string, Transform>();
            int n = 0;
            float[] h = { .06f, .015f, .002f };
            foreach (var i in layout.instances)
            {
                if (!protoLods.TryGetValue(i.proto, out var lods) || lods.Count == 0) continue;
                var pm = protoMat[i.proto];
                if (!groups.TryGetValue(i.proto, out var g)) { g = new GameObject(i.proto).transform; g.SetParent(inst, false); groups[i.proto] = g; }
                var holder = new GameObject(i.proto).transform; holder.SetParent(g, false);
                holder.SetPositionAndRotation(new Vector3(i.pos[0], i.pos[1], i.pos[2]), new Quaternion(i.rot[0], i.rot[1], i.rot[2], i.rot[3]));
                holder.localScale = new Vector3(i.scl[0], i.scl[1], i.scl[2]);
                if (lods.Count == 1) { foreach (var m in lods[0]) Make(holder, "LOD0", m, pm, false); }
                else
                {
                    var lodArr = new LOD[lods.Count];
                    for (int li = 0; li < lods.Count; li++)
                    {
                        var rs = new List<Renderer>();
                        foreach (var m in lods[li]) rs.Add(Make(holder, "LOD" + li, m, pm, false));
                        lodArr[li] = new LOD(h[Mathf.Min(li, h.Length - 1)], rs.ToArray());
                    }
                    var lg = holder.gameObject.AddComponent<LODGroup>(); lg.SetLODs(lodArr); lg.RecalculateBounds();
                }
                n++;
            }

            // 白天：高太陽、藍天、淡淡的空氣感（Blender 算圖是白天，看得清楚細節）
            var sunGo = new GameObject("Sun"); sunGo.transform.SetParent(root, false);
            var sun = sunGo.AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = SunIntensity;
            sun.color = layout.sunColour != null && layout.sunColour.Length >= 3 ? new Color(layout.sunColour[0], layout.sunColour[1], layout.sunColour[2]) : new Color(1f, .96f, .9f);
            sun.shadows = LightShadows.Soft;
            var sd = layout.sunDir != null && layout.sunDir.Length == 3 ? new Vector3(layout.sunDir[0], layout.sunDir[1], layout.sunDir[2]) : new Vector3(-.3f, -.85f, .4f);
            if (sd.y > 0) sd = -sd;   // Blender 太陽的 -Z 是照射方向；換算後朝上就反過來
            sunGo.transform.rotation = Quaternion.LookRotation(sd);
            RenderSettings.sun = sun;
            sun.color = Color.Lerp(sun.color, new Color(1f, .98f, .95f), .7f);   // 12/19 Blender AgX 會把黃色陽光壓白；Unity 照原色 → 石板偏橘

            var sky = new Color(layout.skyColour[0], layout.skyColour[1], layout.skyColour[2]);
            var fogC = new Color(layout.fogColour[0], layout.fogColour[1], layout.fogColour[2]);
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = Tone(sky, 1.02f, .97f, .91f) * 2.2f * AmbientScale;   // 12/19 v7：陰影裡的白牆 37 vs Blender 127 → 天光再加強   // 12/19 天空藍色補光加強（原 1.1）
            RenderSettings.ambientEquatorColor = Tone(fogC, .97f, .91f, .83f) * 1.5f * AmbientScale;   // 12/23 陰影裡的牆 155/155/152 vs Blender 145/132/107 → 側面天光改暖
            RenderSettings.ambientGroundColor = new Color(.42f, .38f, .30f);   // 地面反光（Blender 有）
            RenderSettings.fog = true; RenderSettings.fogColor = fogC; RenderSettings.fogMode = FogMode.ExponentialSquared; RenderSettings.fogDensity = .0014f;   /* 12/21 近處清楚、遠處才霧（200 m 約 8%、800 m 約 74%） */   // 12/19 高空圖霧太濃（原 .0022）
            var skyM = AssetDatabase.LoadAssetAtPath<Material>(Root + "/A1_Sky.mat");
            if (skyM == null) { skyM = new Material(Shader.Find("YunJing/A1Sky")); AssetDatabase.CreateAsset(skyM, Root + "/A1_Sky.mat"); }
            skyM.SetColor("_Top", new Color(.53f, .65f, .78f)); skyM.SetColor("_Mid", new Color(.60f, .71f, .81f)); skyM.SetColor("_Hor", new Color(.67f, .74f, .80f)); EditorUtility.SetDirty(skyM);
            RenderSettings.skybox = skyM;

            var camRoot = new GameObject("Cameras").transform; camRoot.SetParent(root, false);
            foreach (var c in layout.cameras)
            {
                var go = new GameObject("Cam_" + c.name); go.transform.SetParent(camRoot, false);
                var cam = go.AddComponent<Camera>();
                go.transform.position = new Vector3(c.pos[0], c.pos[1], c.pos[2]);
                go.transform.LookAt(new Vector3(c.target[0], c.target[1], c.target[2]));
                cam.fieldOfView = c.vfov; cam.nearClipPlane = .1f; cam.farClipPlane = 3000;
                cam.clearFlags = CameraClearFlags.Skybox; cam.backgroundColor = sky;
                go.SetActive(c.name == FirstCam);
            }

            A1Perf.Optimise();   // 12/23 遠近版本、葉子中遠景版、重複物件一次畫完
            Directory.CreateDirectory(Path.GetDirectoryName(ScenePath));
            EditorSceneManager.SaveScene(scene, ScenePath);
            AssetDatabase.SaveAssets();
            Debug.Log($"A1_BUILT cells={layout.cells.Length} cellTris={cellTris} protos={layout.prototypes.Length} instances={n} -> {ScenePath}");
            return layout;
        }

        static void Capture(Layout layout)
        {
            Directory.CreateDirectory(CaptureDir);
            var big = new RenderTexture(3200, 1800, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4, filterMode = FilterMode.Bilinear }; var rt = new RenderTexture(1600, 900, 0, RenderTextureFormat.ARGB32);   // 12/23 兩倍解析度拍再縮小＝抗鋸齒（遊戲裡用 TAA）
            var camRoot = GameObject.Find("A1_QingxiVillage")?.transform.Find("Cameras");
            ShaderUtil.allowAsyncCompilation = false; bool warm = false;   // 12/23 等著色器編好再拍（第一張會全白）
            foreach (var c in layout.cameras)
            {
                var camT = camRoot != null ? camRoot.Find("Cam_" + c.name) : null;
                if (camT == null) continue;
                var go = camT.gameObject; go.SetActive(true);
                var cam = go.GetComponent<Camera>();
                cam.targetTexture = big; if (!warm) { cam.Render(); cam.Render(); warm = true; } cam.Render(); Graphics.Blit(big, rt);
                RenderTexture.active = rt;
                var tex = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
                tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0); tex.Apply();
                File.WriteAllBytes(Path.Combine(CaptureDir, $"A1_unity_{c.name}.png"), tex.EncodeToPNG());
                RenderTexture.active = null; cam.targetTexture = null;
                UnityEngine.Object.DestroyImmediate(tex);
                go.SetActive(c.name == FirstCam);
                Debug.Log("A1_CAPTURED " + c.name);
            }
            rt.Release(); big.Release();
        }

        static Renderer Make(Transform parent, string name, Part part, Material mat, bool isStatic)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = part.local.GetColumn(3);
            go.transform.localRotation = part.local.rotation;
            go.transform.localScale = part.local.lossyScale;
            go.AddComponent<MeshFilter>().sharedMesh = part.mesh;
            var r = go.AddComponent<MeshRenderer>();
            var mats = new Material[Mathf.Max(1, part.mesh.subMeshCount)];
            for (int k = 0; k < mats.Length; k++) mats[k] = mat;
            r.sharedMaterials = mats;
            r.shadowCastingMode = ShadowCastingMode.On; r.receiveShadows = true;
            if (mat != null && mat.shader != null && mat.shader.name == "YunJing/A1Water") r.shadowCastingMode = ShadowCastingMode.Off;
            if (isStatic) GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccluderStatic);
            return r;
        }

        static List<Part> Meshes(string fbx)
        {
            var list = new List<Part>();
            var go = AssetDatabase.LoadAssetAtPath<GameObject>(AssetPath(fbx));
            if (go != null)
                foreach (var mf in go.GetComponentsInChildren<MeshFilter>(true))
                    if (mf.sharedMesh != null) list.Add(new Part { mesh = mf.sharedMesh, local = mf.transform.localToWorldMatrix });
            if (list.Count == 0) Debug.LogWarning("A1 no mesh in " + fbx);
            return list;
        }

        static void FixImporters()
        {
            AssetDatabase.Refresh();
            foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { Root }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                if (!(AssetImporter.GetAtPath(path) is ModelImporter im)) continue;
                bool dirty = !im.bakeAxisConversion || im.materialImportMode != ModelImporterMaterialImportMode.None || im.importAnimation
                             || im.indexFormat != ModelImporterIndexFormat.UInt32 || im.importBlendShapes || im.importCameras || im.importLights;
                bool rd = Path.GetFileName(path).StartsWith("A1K_V_Rice"); if (rd && !im.isReadable) { im.isReadable = true; dirty = true; }   // 12/23 稻子遠處要由程式加寬，打包後必須可讀
                if (!dirty) continue;
                im.bakeAxisConversion = true;
                im.materialImportMode = ModelImporterMaterialImportMode.None;
                im.importAnimation = false; im.animationType = ModelImporterAnimationType.None;
                im.indexFormat = ModelImporterIndexFormat.UInt32; im.importBlendShapes = false; im.importCameras = false; im.importLights = false;
                im.SaveAndReimport();
            }
            foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { Root }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                if (!(AssetImporter.GetAtPath(path) is TextureImporter ti)) continue;
                bool nrm = Path.GetFileNameWithoutExtension(path).EndsWith("_Normal");
                var want = nrm ? TextureImporterType.NormalMap : TextureImporterType.Default;
                if (ti.maxTextureSize == 4096 && ti.textureType == want && ti.sRGBTexture == !nrm && ti.mipmapEnabled && ti.anisoLevel >= 4) continue;
                ti.textureType = want; ti.sRGBTexture = !nrm; ti.maxTextureSize = 4096; ti.mipmapEnabled = true; ti.anisoLevel = 8;   // 地面斜看才不糊
                ti.SaveAndReimport();
            }
        }
    }
}
