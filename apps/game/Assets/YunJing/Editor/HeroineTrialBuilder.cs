using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace YunJing.Editor
{
    // 12/22 主角試做（Heroine-01，Tripo 智慧網格＋自動綁骨，Blender 修裙子、加袖子骨鏈）
    // 批次：Unity.exe -batchmode -projectPath apps/game -executeMethod YunJing.Editor.HeroineTrialBuilder.BuildAll -quit -logFile <log>
    //   1. 匯入 FBX（人形骨架、身高 1.66 m）、做動作控制器（待機/走/跑/揮砍）和主角 prefab（彈簧袖子、劍、刀光）
    //   2. 空場景拍姿勢對照（Captures/Heroine/pose_*）
    //   3. 開 A1 村子另存 A1_HeroineTrial.unity，放主角，拍走路和揮砍連續畫面（Captures/Heroine/a1_*）
    public static class HeroineTrialBuilder
    {
        const string Src = "D:/chengtian/1-進行中/player-trial/tripo_export_v1/unity_v28/";   // v8 新頭、長髮、月水劍；v4：手指綁好、自製持劍待機＋三連斬、劍掛在 weapon_R
        const string Dir = "Assets/YunJing/Characters/Heroine01";
        static readonly bool UseSound = false;   // 12/25 他說不好聽，先不要聲音；檔案留著，要用時改 true
        const string Fbx = Dir + "/Heroine01.fbx", AnimFbx = Dir + "/Heroine01_Anim.fbx", Tex = Dir + "/Heroine01_BaseColor.png";
        const string CtrlPath = Dir + "/Heroine01.controller", PrefabPath = Dir + "/Heroine01_Player.prefab";
        const string A1Scene = "Assets/YunJing/Generated/A1_QingxiVillage.unity", TrialScene = "Assets/YunJing/Generated/A1_HeroineTrial.unity";
        const string Cap = "Captures/Heroine";
        const float Height = 1.66f, Dt = 1f / 30f;

        [MenuItem("YunJing/Heroine/Build all + capture")]
        public static void BuildAll() { Import(); var p = MakePrefab(); PoseCapture(p); A1Capture(p); }

        [MenuItem("YunJing/Heroine/Build + pose capture only")]
        public static void BuildPoses() { Import(); PoseCapture(MakePrefab()); }

        public static void A1Only() { A1Capture(AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath)); }

        // ---------- 1. 匯入 ----------
        static void Import()
        {
            Directory.CreateDirectory(Dir);
            File.Copy(Src + "Heroine01.fbx", Fbx, true); File.Copy(Src + "Heroine01_Anim.fbx", AnimFbx, true); File.Copy(Src + "Heroine01_BaseColor.png", Tex, true);
            foreach (var f in new[] { "Scabbard.fbx", "Scabbard_BaseColor.png", "Scabbard_Normal.png", "Scabbard_MS.png", "Sleeve_BaseColor.png", "Sleeve_Normal.png", "Head_BaseColor.png", "Head_Normal.png", "Hair_BaseColor.png", "Hair_Normal.png", "Sword_BaseColor.png", "Sword_Normal.png", "Sword_MS.png", "Sword_Moon.fbx", "StrawTarget.fbx", "StrawTarget_Pal.png", "Lining_BaseColor.png", "HairCard.png", "Robe_BaseColor.jpg", "Inner_BaseColor.png", "Collar_BaseColor.png", "HairT_BaseColor.jpg" }) File.Copy(Src + f, Dir + "/" + f, true);
            AssetDatabase.Refresh(ImportAssetOptions.ForceUpdate);
            foreach (var f in new[] { "Head_BaseColor", "Head_Normal", "Hair_BaseColor", "Hair_Normal", "Sword_BaseColor", "Sword_Normal", "Sword_MS" })
            {
                var t = (TextureImporter)AssetImporter.GetAtPath(Dir + "/" + f + ".png"); t.maxTextureSize = f.StartsWith("Sword") ? 2048 : 4096; t.anisoLevel = 8;
                if (f.EndsWith("Normal")) t.textureType = TextureImporterType.NormalMap; else t.sRGBTexture = f.EndsWith("BaseColor");
                t.SaveAndReimport();
            }
            { foreach (var sn in new[] { "Sleeve_BaseColor", "Sleeve_Normal" }) { var st = (TextureImporter)AssetImporter.GetAtPath(Dir + "/" + sn + ".png"); st.maxTextureSize = 4096; st.anisoLevel = 12; st.wrapMode = TextureWrapMode.Clamp; if (sn.EndsWith("Normal")) st.textureType = TextureImporterType.NormalMap; else { st.alphaIsTransparency = false; st.alphaSource = TextureImporterAlphaSource.FromInput; } st.textureCompression = TextureImporterCompression.CompressedHQ; st.SaveAndReimport(); } }
            { var hc = (TextureImporter)AssetImporter.GetAtPath(Dir + "/HairCard.png"); hc.sRGBTexture = false; hc.alphaIsTransparency = false; hc.wrapMode = TextureWrapMode.Clamp; hc.anisoLevel = 16; hc.maxTextureSize = 2048; hc.mipMapsPreserveCoverage = true; hc.alphaTestReferenceValue = .5f; hc.textureCompression = TextureImporterCompression.CompressedHQ; hc.SaveAndReimport(); }
            { var rt = (TextureImporter)AssetImporter.GetAtPath(Dir + "/Robe_BaseColor.jpg"); rt.maxTextureSize = 8192; rt.anisoLevel = 8; rt.textureCompression = TextureImporterCompression.CompressedHQ; rt.SaveAndReimport(); var it = (TextureImporter)AssetImporter.GetAtPath(Dir + "/Inner_BaseColor.png"); it.maxTextureSize = 4096; it.anisoLevel = 8; it.SaveAndReimport(); }
            { var sci = (ModelImporter)AssetImporter.GetAtPath(Dir + "/Scabbard.fbx"); sci.materialImportMode = ModelImporterMaterialImportMode.None; sci.animationType = ModelImporterAnimationType.None; sci.SaveAndReimport(); foreach (var sn in new[] { "Scabbard_Normal", "Scabbard_MS" }) { var st = (TextureImporter)AssetImporter.GetAtPath(Dir + "/" + sn + ".png"); if (sn.EndsWith("Normal")) st.textureType = TextureImporterType.NormalMap; else st.sRGBTexture = false; st.SaveAndReimport(); } }
            { var smi = (ModelImporter)AssetImporter.GetAtPath(Dir + "/Sword_Moon.fbx"); smi.materialImportMode = ModelImporterMaterialImportMode.None; smi.animationType = ModelImporterAnimationType.None; smi.SaveAndReimport(); }
            var ti = (TextureImporter)AssetImporter.GetAtPath(Tex); ti.maxTextureSize = 4096; ti.sRGBTexture = true; ti.SaveAndReimport();
            var mi = (ModelImporter)AssetImporter.GetAtPath(Fbx);
            mi.isReadable = true; mi.globalScale = 1; mi.materialImportMode = ModelImporterMaterialImportMode.None;
            mi.animationType = ModelImporterAnimationType.Generic; mi.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;   // v5：照 Blender 骨頭原樣播放（人形重定向會吃掉手指的斜向彎曲）
            mi.SaveAndReimport();
            var go = AssetDatabase.LoadAssetAtPath<GameObject>(Fbx);
            var b = Bounds(go); float s = 1.66f;   // 12/24 模型本身高 1 → 固定 1.66 m（之前用外框算，她只有 1.47 m）
            mi.globalScale = s;
            var hipsT = go.GetComponentsInChildren<Transform>(true).First(t => t.name.EndsWith("Hips"));
            var path = new List<string>(); for (var t = hipsT; t != go.transform; t = t.parent) path.Insert(0, t.name);
            mi.motionNodeName = "";   // 骨盆當根：位移不烘進動作（角色由程式移動）
            mi.importAnimation = false; mi.importBlendShapes = true; mi.importBlendShapeNormals = ModelImporterNormals.None; mi.SaveAndReimport();
            var am = (ModelImporter)AssetImporter.GetAtPath(AnimFbx); am.materialImportMode = ModelImporterMaterialImportMode.None; am.animationType = ModelImporterAnimationType.Generic; am.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel; am.globalScale = s; am.motionNodeName = ""; am.animationCompression = ModelImporterAnimationCompression.KeyframeReduction; am.animationRotationError = .15f; am.animationPositionError = .15f; am.importAnimation = true; am.SaveAndReimport();
            var clips = am.defaultClipAnimations.Select(c =>
            {
                c.name = c.takeName.Substring(c.takeName.LastIndexOf('|') + 1); c.loopTime = System.Text.RegularExpressions.Regex.IsMatch(c.name, "Idle|Walk|Run$|Sprint|Ready|AirUp|AirDown|AirPlunge|AirGlide|Sit$|Meditate$"); bool combo = true;   // v9：全部原地動作，骨盆高低、前後都保留
                c.lockRootRotation = c.lockRootHeightY = true; c.lockRootPositionXZ = combo;   // v2：跑步動作本身會往前飄 → 位移不烘進姿勢，丟掉（角色由程式移動）
                c.keepOriginalOrientation = c.keepOriginalPositionXZ = true; c.keepOriginalPositionY = combo; c.heightFromFeet = !combo;   // 12/24 普攻要保留重心前後、高低
                return c;
            }).ToArray();
            am.clipAnimations = clips; am.SaveAndReimport();
            var av = AssetDatabase.LoadAllAssetsAtPath(Fbx).OfType<Avatar>().FirstOrDefault();
            foreach (var cl in AssetDatabase.LoadAllAssetsAtPath(AnimFbx).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__preview")))
            {
                var bs = AnimationUtility.GetCurveBindings(cl);
                var leg = bs.FirstOrDefault(x => x.path.EndsWith("LeftUpLeg") && x.propertyName.Contains("Rotation"));
                float rng = 0; if (leg.path != null) { var cv = AnimationUtility.GetEditorCurve(cl, leg); rng = cv.keys.Max(k => k.value) - cv.keys.Min(k => k.value); }
                Debug.Log($"HERO_CLIP {cl.name} len={cl.length:F2} curves={bs.Length} legPath={leg.path} legRange={rng:F3}");
            }
            Debug.Log($"HERO_IMPORT rawHeight={b.size.y:F3} scale={s:F3} avatarValid={(av != null && av.isValid)} human={(av != null && av.isHuman)} clips={string.Join(",", clips.Select(c => c.name))}");
        }

        static Bounds Bounds(GameObject go)
        {
            var rs = go.GetComponentsInChildren<Renderer>(true); var b = rs[0].bounds;
            foreach (var r in rs) b.Encapsulate(r.bounds);
            return b;
        }

        static AnimationClip Clip(string name) => name == "Idle0" ? null : AssetDatabase.LoadAllAssetsAtPath(AnimFbx).OfType<AnimationClip>().First(c => c.name == name);

        // Blender 匯出的每段時間（換成動作長度的比例）
        static string MetaTxt => File.ReadAllText(Src + "clips_meta.json");
        static string MB(string k) => System.Text.RegularExpressions.Regex.Match(MetaTxt, "\"" + k + "\": \\{([^}]*)\\}").Groups[1].Value;
        static float MV(string b, string k, float d) { var m = System.Text.RegularExpressions.Regex.Match(b, "\"" + k + "\": (-?[\\d.]+)"); return m.Success ? float.Parse(m.Groups[1].Value) : d; }
        static float Spd(string k) => 1.66f * MV(MB(k), "speed", 0);
        static HeroinePlayer.ClipInfo[] Infos()
        {
            var L = new List<HeroinePlayer.ClipInfo>(); var loop = "Idle|Walk|Run$|Sprint|Ready|Air|SitIdle";
            foreach (var cl in AssetDatabase.LoadAllAssetsAtPath(AnimFbx).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__")))
            {
                var b = MB(cl.name); var i = new HeroinePlayer.ClipInfo { name = cl.name, length = cl.length, speed = Spd(cl.name) }; bool atk = System.Text.RegularExpressions.Regex.IsMatch(cl.name, "^(Slash|Skill|Burst|Heavy|Parry|PlungeLand)");
                if (atk) { i.hitFrom = MV(b, "hit0", 0) / 60f; i.hitTo = MV(b, "hit1", 0) / 60f; i.hitAt = MV(b, "hit", 0); i.hitFrom2 = MV(b, "hit0b", 540) / 60f; i.hitTo2 = MV(b, "hit1b", -60) / 60f; i.hitAt2 = MV(b, "hitb", 9); i.hitAt3 = MV(b, "hitc", 9); i.cancel = (MV(b, "cancel", 60) - 1) / 60f; } else i.cancel = cl.name == "Dodge" ? .40f : cl.name == "DodgeBack" ? .38f : cl.name == "Land" ? .16f : cl.name == "Hit" ? .35f : cl.length;
                var m = System.Text.RegularExpressions.Regex.Match(b, "\"root\": \\[([^\\]]*)\\]"); if (m.Success) { var v = m.Groups[1].Value.Split(',').Select(float.Parse).ToArray(); var ks = new List<Keyframe>(); for (int k = 0; k < v.Length; k += 2) ks.Add(new Keyframe(k / 60f, v[k] * 1.66f)); i.root = new AnimationCurve(ks.ToArray()); for (int k = 0; k < i.root.length; k++) { AnimationUtility.SetKeyLeftTangentMode(i.root, k, AnimationUtility.TangentMode.Linear); AnimationUtility.SetKeyRightTangentMode(i.root, k, AnimationUtility.TangentMode.Linear); } }
                if (System.Text.RegularExpressions.Regex.IsMatch(cl.name, loop) && cl.name != "SitIdle") { if (i.speed > 0) L.Add(i); continue; }   // 走跑只登記速度
                L.Add(i);
            }
            return L.ToArray();
        }

        static AnimatorController MakeController()
        {
            AssetDatabase.DeleteAsset(CtrlPath); var ac = AnimatorController.CreateAnimatorControllerAtPath(CtrlPath);
            void Pf(string n) => ac.AddParameter(n, AnimatorControllerParameterType.Float); void Pb(string n) => ac.AddParameter(n, AnimatorControllerParameterType.Bool); void Pt(string n) => ac.AddParameter(n, AnimatorControllerParameterType.Trigger);
            Pf("Speed"); Pf("VSpeed"); Pb("Armed"); Pb("Air"); Pb("Guard"); Pb("Glide"); foreach (var n in new[] { "DashSlash", "Heavy", "Parry", "AirJump", "Plunge", "Halt", "Flourish" }) Pt(n); foreach (var n in new[] { "Slash", "Jump", "Dodge", "DodgeBack", "Skill", "Burst", "Hit", "Sit", "Draw", "Sheathe", "Emote1", "Emote2", "Emote3", "Emote4", "Emote6", "Emote5" }) Pt(n);
            var sm = ac.layers[0].stateMachine; BlendTree Tree(string n, string par, params (string c, float t)[] cs) { ac.CreateBlendTreeInController(n, out var tr, 0); tr.blendParameter = par; tr.useAutomaticThresholds = false; foreach (var c in cs) tr.AddChild(Clip(c.c), c.t); return tr; }
            Tree("Locomotion", "Speed", ("Idle", 0), ("WalkSlow", Spd("WalkSlow")), ("Walk", Spd("Walk")), ("WalkFast", Spd("WalkFast")), ("Run", Spd("Run")), ("Sprint", Spd("Sprint")));
            Tree("LocoArmed", "Speed", ("Ready", 0), ("ReadyWalk", Spd("ReadyWalk")), ("ReadyRun", Spd("ReadyRun")), ("Sprint", Spd("Sprint")));
            Tree("Airborne", "VSpeed", ("AirDown", -1), ("AirUp", 1));
            AnimatorState St(string n) => sm.states.First(x => x.state.name == n).state; var lu = St("Locomotion"); var la = St("LocoArmed"); var air = St("Airborne"); sm.defaultState = lu;
            AnimatorState Add(string n) { var s = sm.AddState(n); s.motion = Clip(n); return s; }
            AnimatorStateTransition T(AnimatorState a, AnimatorState b, float d, float exit = -1) { var t = a.AddTransition(b); t.hasExitTime = exit >= 0; if (exit >= 0) t.exitTime = exit; t.hasFixedDuration = true; t.duration = d; return t; }
            AnimatorStateTransition Any(AnimatorState b, float d, string trig) { var t = sm.AddAnyStateTransition(b); t.hasExitTime = false; t.hasFixedDuration = true; t.duration = d; t.canTransitionToSelf = false; t.AddCondition(AnimatorConditionMode.If, 0, trig); return t; }
            T(lu, la, .28f).AddCondition(AnimatorConditionMode.If, 0, "Armed"); T(la, lu, .35f).AddCondition(AnimatorConditionMode.IfNot, 0, "Armed");
            void Back(AnimatorState s, float exit, float d) { T(s, la, d, exit).AddCondition(AnimatorConditionMode.If, 0, "Armed"); T(s, lu, d, exit).AddCondition(AnimatorConditionMode.IfNot, 0, "Armed"); }
            void Move(AnimatorState s, float from, float d) { var t = T(s, la, d, from); t.AddCondition(AnimatorConditionMode.If, 0, "Armed"); t.AddCondition(AnimatorConditionMode.Greater, .35f, "Speed"); t = T(s, lu, d, from); t.AddCondition(AnimatorConditionMode.IfNot, 0, "Armed"); t.AddCondition(AnimatorConditionMode.Greater, .35f, "Speed"); }
            var info = Infos().ToDictionary(x => x.name); float Cx(string n) => info[n].cancel / info[n].length;
            var ss = new AnimatorState[6]; for (int i = 0; i < 6; i++) { ss[i] = Add("Slash" + (i + 1)); ss[i].tag = "Slash"; }
            foreach (var l in new[] { lu, la }) T(l, ss[0], .07f).AddCondition(AnimatorConditionMode.If, 0, "Slash");
            for (int i = 0; i < 6; i++) { T(ss[i], ss[(i + 1) % 6], i == 5 ? .26f : .09f, Cx(ss[i].name)).AddCondition(AnimatorConditionMode.If, 0, "Slash"); Move(ss[i], Cx(ss[i].name), .18f); Back(ss[i], .93f, .16f); }
            { var ha = Add("HaltA"); T(lu, ha, .09f).AddCondition(AnimatorConditionMode.If, 0, "Halt"); var hb = Add("HaltB"); T(la, hb, .09f).AddCondition(AnimatorConditionMode.If, 0, "Halt"); var fo = Add("Flourish"); T(la, fo, .22f).AddCondition(AnimatorConditionMode.If, 0, "Flourish"); foreach (var s in new[] { ha, hb, fo }) { Move(s, 0, .16f); T(s, ss[0], .08f).AddCondition(AnimatorConditionMode.If, 0, "Slash"); Back(s, .93f, .22f); } }
            var ju = Add("JumpStart"); Any(ju, .05f, "Jump"); T(ju, air, .12f, .82f); foreach (var l in new[] { lu, la }) T(l, air, .15f).AddCondition(AnimatorConditionMode.If, 0, "Air"); var land = Add("Land"); T(air, land, .06f).AddCondition(AnimatorConditionMode.IfNot, 0, "Air"); Move(land, .18f, .18f); Back(land, .80f, .2f);
            foreach (var n in new[] { "Dodge", "DodgeBack", "Skill", "Burst", "Hit" }) { var s = Add(n); if (n == "Skill" || n == "Burst") s.tag = "Slash"; Any(s, .06f, n); Move(s, Cx(n), .16f); T(s, ss[0], .08f, Cx(n)).AddCondition(AnimatorConditionMode.If, 0, "Slash"); Back(s, .92f, .18f); }
            int e = 1; foreach (var n in new[] { "EmoteSalute", "EmoteYawn", "EmoteHair", "EmoteLook", "", "EmoteWisp" }) if (n == "") e++; else { var s = Add(n); T(lu, s, .25f).AddCondition(AnimatorConditionMode.If, 0, "Emote" + e++); Move(s, 0, .25f); T(s, ss[0], .1f).AddCondition(AnimatorConditionMode.If, 0, "Slash"); Back(s, .94f, .25f); }
            var sd = Add("SitDown"); var si = Add("SitIdle"); var su = Add("SitUp"); T(lu, sd, .25f).AddCondition(AnimatorConditionMode.If, 0, "Sit"); T(sd, si, .2f, .95f); T(si, su, .2f).AddCondition(AnimatorConditionMode.If, 0, "Sit"); T(si, su, .15f).AddCondition(AnimatorConditionMode.Greater, .1f, "Speed"); T(si, su, .1f).AddCondition(AnimatorConditionMode.If, 0, "Slash"); Back(su, .92f, .2f);
            // 12/25 第二批：衝刺斬、重擊、格擋反擊、二段跳、輕功、下落攻擊
            foreach (var (n, tg) in new[] { ("SlashDash", "DashSlash"), ("Heavy", "Heavy") }) { var s = Add(n); s.tag = "Slash"; Any(s, .06f, tg); Move(s, Cx(n), .16f); T(s, ss[n == "Heavy" ? 0 : 1], .10f, Cx(n)).AddCondition(AnimatorConditionMode.If, 0, "Slash"); Back(s, .92f, .18f); }
            var gu = Add("GuardIdle"); foreach (var l in new[] { lu, la }) T(l, gu, .12f).AddCondition(AnimatorConditionMode.If, 0, "Guard"); T(gu, la, .18f).AddCondition(AnimatorConditionMode.IfNot, 0, "Guard"); var pa = Add("Parry"); pa.tag = "Slash"; T(gu, pa, .04f).AddCondition(AnimatorConditionMode.If, 0, "Parry"); T(pa, ss[0], .08f, Cx("Parry")).AddCondition(AnimatorConditionMode.If, 0, "Slash"); Back(pa, .9f, .16f);
            var aj = Add("AirJump"); Any(aj, .06f, "AirJump"); T(aj, air, .12f, .92f); var gl = Add("AirGlide"); T(air, gl, .28f).AddCondition(AnimatorConditionMode.If, 0, "Glide"); T(gl, air, .22f).AddCondition(AnimatorConditionMode.IfNot, 0, "Glide"); foreach (var x in new[] { aj, gl }) T(x, land, .08f).AddCondition(AnimatorConditionMode.IfNot, 0, "Air");
            var ap = Add("AirPlunge"); Any(ap, .08f, "Plunge"); var pl2 = Add("PlungeLand"); pl2.tag = "Slash"; T(ap, pl2, .03f).AddCondition(AnimatorConditionMode.IfNot, 0, "Air"); Move(pl2, Cx("PlungeLand"), .18f); T(pl2, ss[0], .1f, Cx("PlungeLand")).AddCondition(AnimatorConditionMode.If, 0, "Slash"); Back(pl2, .92f, .18f);
            // 上半身層：邊走邊拔劍、收劍
            var mask = new AvatarMask { name = "Upper" }; var go = AssetDatabase.LoadAssetAtPath<GameObject>(Fbx); var spine = Find(go.transform, "Spine"); var all = go.GetComponentsInChildren<Transform>(true); mask.transformCount = all.Length; string PathOf(Transform t) { var q = new List<string>(); while (t != go.transform) { q.Insert(0, t.name); t = t.parent; } return string.Join("/", q); }
            for (int i = 0; i < all.Length; i++) { mask.SetTransformPath(i, PathOf(all[i])); mask.SetTransformActive(i, all[i].IsChildOf(spine)); } AssetDatabase.AddObjectToAsset(mask, ac);
            var um = new AnimatorStateMachine { name = "Upper", hideFlags = HideFlags.HideInHierarchy }; AssetDatabase.AddObjectToAsset(um, ac); ac.AddLayer(new AnimatorControllerLayer { name = "Upper", stateMachine = um, avatarMask = mask, defaultWeight = 0, blendingMode = AnimatorLayerBlendingMode.Override });
            var none = um.AddState("None"); um.defaultState = none; foreach (var n in new[] { "Draw", "Sheathe" }) { var s = um.AddState(n); s.motion = Clip(n); var t = um.AddAnyStateTransition(s); t.hasExitTime = false; t.duration = .02f; t.canTransitionToSelf = false; t.AddCondition(AnimatorConditionMode.If, 0, n); var o = s.AddTransition(none); o.hasExitTime = true; o.exitTime = .99f; o.duration = 0; }
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath(CtrlPath)) EditorUtility.SetDirty(o); AssetDatabase.SaveAssets(); Debug.Log("HERO_CTRL saved objects=" + AssetDatabase.LoadAllAssetsAtPath(CtrlPath).Length);
            return ac;
        }

        // ---------- 主角 prefab ----------
        static Transform Find(Transform r, string n) => r.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == n || t.name.EndsWith(":" + n));

        static Material HeroMat()
        {
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(Tex);
            var path = Dir + "/Heroine01.mat"; AssetDatabase.DeleteAsset(path);
            var mat = new Material(Shader.Find("YunJing/HeroLit")); mat.SetTexture("_MainTex", tex); mat.SetFloat("_Smooth", .25f); mat.SetFloat("_Spec", .08f); mat.SetFloat("_Exp", -.55f); mat.SetFloat("_Amb", .8f); mat.SetFloat("_Con", 1.32f);
            mat.enableInstancing = false;
            AssetDatabase.CreateAsset(mat, path);
            Debug.Log("HERO_MAT HeroLit");
            return mat;
        }

        static Texture2D T(string f) => AssetDatabase.LoadAssetAtPath<Texture2D>(Dir + "/" + f + ".png");

        // 12/24 頭、頭髮：跟身體同一種著色器（脖子才接得起來），換貼圖加法線
        static Material PartMat(Material body, string name, Texture2D col, Texture2D nrm, float bump, float smooth, Color tint)
        {
            var path = Dir + "/" + name + ".mat"; AssetDatabase.DeleteAsset(path); var m = new Material(body);
            m.SetTexture("_MainTex", col); m.SetTexture("_BumpMap", nrm); m.SetFloat("_BumpScale", bump); m.SetFloat("_Smooth", smooth); m.SetColor("_Tint", tint);
            AssetDatabase.CreateAsset(m, path); return m;
        }

        static Material Simple(string name, Color c, float metal, float smooth)
        {
            var path = Dir + "/" + name + ".mat"; AssetDatabase.DeleteAsset(path);
            var m = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            m.SetColor("_BaseColor", c); m.SetFloat("_Metallic", metal); m.SetFloat("_Smoothness", smooth);
            AssetDatabase.CreateAsset(m, path); return m;
        }

        static GameObject Box(Transform p, string n, Vector3 pos, Vector3 size, Material m, PrimitiveType t = PrimitiveType.Cube)
        {
            var g = GameObject.CreatePrimitive(t); g.name = n; Object.DestroyImmediate(g.GetComponent<Collider>());
            g.transform.SetParent(p, false); g.transform.localPosition = pos; g.transform.localScale = size; g.GetComponent<Renderer>().sharedMaterial = m;
            return g;
        }

        static GameObject MakePrefab()
        {
            var ctrl = MakeController(); var mat = HeroMat();
            var headMat = PartMat(mat, "Heroine01_Head", T("Head_BaseColor"), T("Head_Normal"), .8f, .28f, Color.white);
            var hairMat = PartMat(mat, "Heroine01_Hair", T("Hair_BaseColor"), T("Hair_Normal"), .6f, .42f, Color.white);
            var hairT = PartMat(mat, "Heroine01_HairT", AssetDatabase.LoadAssetAtPath<Texture2D>(Dir + "/HairT_BaseColor.jpg"), null, 0, .4f, new Color(.95f, .93f, .92f)); hairT.SetFloat("_HairDark", 1); hairT.SetFloat("_HairSpec", .20f); hairT.SetFloat("_HairTight", 0); hairT.SetFloat("_HairWide", .62f); hairT.SetFloat("_Exp", -.30f); hairT.SetFloat("_Con", 1.2f); hairT.SetFloat("_Amb", .8f);
            var robeMat = PartMat(mat, "Heroine01_Robe", AssetDatabase.LoadAssetAtPath<Texture2D>(Dir + "/Robe_BaseColor.jpg"), null, 0, .34f, Color.white); robeMat.SetFloat("_Spec", .10f); robeMat.SetFloat("_Rim", .16f); robeMat.SetFloat("_Exp", -1.0f); robeMat.SetFloat("_Con", 1.38f);
            var legMat = PartMat(mat, "Heroine01_Leg", AssetDatabase.LoadAssetAtPath<Texture2D>(Tex), null, 0, .2f, Color.white); legMat.SetFloat("_Push", .20f); legMat.SetFloat("_PushFoot", 1);
            var collarMat = PartMat(mat, "Heroine01_Collar", T("Collar_BaseColor"), null, 0, .25f, Color.white); collarMat.SetFloat("_Exp", -.62f);
            var innerMat = PartMat(mat, "Heroine01_Inner", T("Inner_BaseColor"), null, 0, .2f, Color.white); innerMat.SetFloat("_Push", .035f); innerMat.SetFloat("_Exp", -.72f);
            Material HairM(string n, bool soft)
            {
                var hp = Dir + "/" + n + ".mat"; AssetDatabase.DeleteAsset(hp); var m = new Material(Shader.Find("YunJing/HeroHair")); m.SetTexture("_MainTex", T("HairCard"));
                if (soft) { m.SetFloat("_Soft", 1); m.SetFloat("_ZW", 0); m.SetFloat("_Src", 5); m.SetFloat("_Dst", 10); m.renderQueue = 2615; } AssetDatabase.CreateAsset(m, hp); return m;
            }
            Material hairCard = HairM("Heroine01_HairCard", false), hairSoft = HairM("Heroine01_HairSoft", true);
            Texture2D skinTex = new Texture2D(4, 4, TextureFormat.RGB24, false); skinTex.SetPixels(Enumerable.Repeat(new Color(.939f, .815f, .795f), 16).ToArray()); skinTex.Apply();
            AssetDatabase.DeleteAsset(Dir + "/Heroine01_SkinTex.asset"); AssetDatabase.CreateAsset(skinTex, Dir + "/Heroine01_SkinTex.asset");
            var skinMat = PartMat(mat, "Heroine01_Skin", skinTex, null, 0, .28f, Color.white);
            var linTex = new Texture2D(4, 4, TextureFormat.RGB24, false); linTex.SetPixels(Enumerable.Repeat(new Color(.80f, .85f, .93f), 16).ToArray()); linTex.Apply(); AssetDatabase.DeleteAsset(Dir + "/Heroine01_LiningTex.asset"); AssetDatabase.CreateAsset(linTex, Dir + "/Heroine01_LiningTex.asset");
            var liningMat = PartMat(mat, "Heroine01_Lining", T("Lining_BaseColor"), null, 0, .2f, Color.white); liningMat.SetFloat("_Push", .07f);
            Material Sheer(string n, float dens, int q) { var path = Dir + "/" + n + ".mat"; AssetDatabase.DeleteAsset(path); var m = new Material(Shader.Find("YunJing/HeroSheer")); m.SetTexture("_MainTex", T("Sleeve_BaseColor")); m.SetTexture("_BumpMap", T("Sleeve_Normal")); m.SetFloat("_BumpScale", .9f); m.SetFloat("_Smooth", .42f); m.SetFloat("_Spec", .16f); m.SetFloat("_Rim", .08f); m.SetFloat("_Dens", dens); m.SetFloat("_Thru", .55f); m.SetFloat("_ShadowRecv", .6f); m.SetFloat("_Exp", -.75f); m.SetFloat("_Con", 1.28f); m.renderQueue = q; AssetDatabase.CreateAsset(m, path); return m; }
            var slvA = Sheer("Heroine01_SleeveA", 1f, 2712); var slvB = Sheer("Heroine01_SleeveB", 1f, 2708);
            var tasMat = PartMat(mat, "Heroine01_Tassel", T("Sleeve_BaseColor"), null, 0, .35f, new Color(.72f, .85f, 1f)); tasMat.SetFloat("_Exp", -.7f);
            var armMat = PartMat(mat, "Heroine01_ArmSkin", AssetDatabase.LoadAssetAtPath<Texture2D>(Tex), null, 0, .25f, Color.white);
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(Fbx);
            var root = new GameObject("Heroine01_Player");
            var body = (GameObject)PrefabUtility.InstantiatePrefab(model); body.name = "Heroine01"; body.transform.SetParent(root.transform, false);
            foreach (var r in body.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                if (r.name.Contains("Hero_Sleeve")) { r.sharedMaterials = new[] { r.name.Contains("SleeveA") ? slvA : slvB }; r.shadowCastingMode = ShadowCastingMode.On; r.updateWhenOffscreen = true; continue; }
                if (r.name.Contains("Hero_Tassel") || r.name.Contains("Hero_Arm")) { r.sharedMaterials = new[] { r.name.Contains("Tassel") ? tasMat : armMat }; r.updateWhenOffscreen = true; continue; }
                if (r.name.Contains("ShadowHead")) { r.sharedMaterials = r.sharedMaterials.Select(_ => headMat).ToArray(); r.shadowCastingMode = ShadowCastingMode.ShadowsOnly; r.updateWhenOffscreen = true; continue; }
                if (r.name.Contains("Hero_Hair")) { r.sharedMaterials = new[] { hairT }; Debug.Log($"HERO_PART {r.name} cards tris={r.sharedMesh.triangles.Length / 3}"); continue; }
                var ms = new Material[r.sharedMaterials.Length]; for (int i = 0; i < ms.Length; i++) ms[i] = r.name.Contains("Hero_Head") ? (r.sharedMesh.GetSubMesh(i).indexCount > 60000 ? headMat : skinMat) : r.name.Contains("Hero_Ribbon") ? hairMat : r.name.Contains("Hero_Robe") ? robeMat : r.name.Contains("Hero_Collar") ? collarMat : r.name.Contains("Hero_Inner") ? innerMat : r.name.Contains("Lining") ? liningMat : i == 1 ? legMat : mat; r.sharedMaterials = ms; Debug.Log($"HERO_PART {r.name} mats={ms.Length} tris={r.sharedMesh.triangles.Length / 3}");
                r.shadowCastingMode = r.name.Contains("Hero_Head") ? ShadowCastingMode.Off : ShadowCastingMode.On; r.updateWhenOffscreen = true;
            }
            var anim = body.GetComponent<Animator>() ?? body.AddComponent<Animator>();
            anim.runtimeAnimatorController = ctrl; anim.applyRootMotion = false; anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            anim.avatar = AssetDatabase.LoadAllAssetsAtPath(Fbx).OfType<Avatar>().FirstOrDefault();
            var cc = root.AddComponent<CharacterController>(); cc.height = 1.32f; cc.radius = .25f; cc.center = Vector3.up * .68f; cc.stepOffset = .35f;
            var pl = root.AddComponent<HeroinePlayer>();

            headMat.SetFloat("_HairDark", 1); headMat.SetFloat("_HairSpec", .20f); headMat.SetFloat("_HairWide", .55f); headMat.SetFloat("_HairTight", 0); headMat.SetFloat("_EyeOn", 1); headMat.SetFloat("_True", .85f); skinMat.SetFloat("_True", .85f); headMat.SetFloat("_Exp", -.22f); skinMat.SetFloat("_Exp", -.22f); hairMat.SetFloat("_Exp", .1f); foreach (var q in new[] { headMat, skinMat, hairMat }) { q.SetFloat("_Amb", .8f); q.SetFloat("_Con", 1.2f); } headMat.SetFloat("_ShadowRecv", .45f); headMat.SetColor("_ShadowTint", new Color(.86f, .66f, .64f)); headMat.SetFloat("_Spec", .07f);
            skinMat.SetFloat("_ShadowRecv", .45f); skinMat.SetColor("_ShadowTint", new Color(.86f, .66f, .64f)); skinMat.SetFloat("_Spec", .05f); hairMat.SetFloat("_HairDark", 1); hairMat.SetFloat("_HairSpec", .26f); hairMat.SetFloat("_HairTight", 1);
            // 角色面向：腳尖方向
            anim.Rebind(); anim.Update(0);
            var lf = Find(body.transform, "LeftFoot"); var lt = Find(body.transform, "LeftToeBase");
            Vector3 fwd = Vector3.ProjectOnPlane(lt.position - lf.position, Vector3.up).normalized;
            if (Vector3.Dot(fwd, Vector3.forward) < .7f) { body.transform.rotation = Quaternion.FromToRotation(fwd, Vector3.forward) * body.transform.rotation; Debug.Log("HERO_FACING fixed from " + fwd); }

            // v9：袖子、裙子、頭髮的跟隨已經烘在動作裡，不再用彈簧（舊版見 player-trial/HeroineTrialBuilder_v8.cs.txt）
            var springs = new List<HeroineSpringChain>(); SetupCloth(root, body);
            pl.springs = springs.ToArray(); pl.clips = Infos(); pl.body = body.transform; { var fc = root.AddComponent<HeroineFace>(); fc.hero = pl; fc.head = body.GetComponentsInChildren<SkinnedMeshRenderer>(true).First(q => q.name.Contains("Hero_Head")); Debug.Log("HERO_FACE shapes=" + fc.head.sharedMesh.blendShapeCount); }

            // 劍：直劍，掛在右手（T 字姿勢時刀身朝角色前方）
            var hand = Find(body.transform, "RightHand"); var mid = Find(body.transform, "RightHandMiddle1") ?? hand;
            var sword = new GameObject("Sword").transform; const float SL = 1.028f;   // 月水長劍，全長 1.15 m；握點在劍柄中間
            var swm = PartMat(mat, "Heroine01_SwordMoon", T("Sword_BaseColor"), T("Sword_Normal"), .7f, .8f, Color.white); swm.SetTexture("_MS", T("Sword_MS")); swm.SetFloat("_Metal", 1); swm.SetFloat("_Exp", -.35f); swm.SetFloat("_Con", 1.35f); swm.SetFloat("_Emi", .25f); swm.SetFloat("_ShadowRecv", .5f);
            var sgo = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Dir + "/Sword_Moon.fbx")); sgo.name = "MoonSword"; foreach (var r in sgo.GetComponentsInChildren<Renderer>()) r.sharedMaterial = swm;
            { var sb = Bounds(sgo); float k = SL / sb.size.y; Debug.Log($"HERO_SWORDFBX size={sb.size} min={sb.min}"); sgo.transform.localScale *= k; sgo.transform.SetParent(sword, false); sgo.transform.localRotation = Quaternion.Euler(90, 0, 0); sgo.transform.localPosition = new Vector3(0, 0, -.092f); }
            var bBase = new GameObject("BladeBase").transform; bBase.SetParent(sword, false); bBase.localPosition = new Vector3(0, 0, .147f);
            var bTip = new GameObject("BladeTip").transform; bTip.SetParent(sword, false); bTip.localPosition = new Vector3(0, 0, .925f);
            Vector3 fingers = (mid.position - hand.position).normalized;
            // v4：劍柄放在 Blender 量好的拳心（weapon_R 骨），刀身沿小指→食指方向穿出拳頭，跟 Blender 動作一致
            var wpn = Find(body.transform, "weapon_R");
            var idx = Find(body.transform, "RightHandIndex1"); var pky = Find(body.transform, "RightHandPinky1");
            Vector3 bladeDir = (idx.position - pky.position).normalized;
            sword.position = wpn != null ? wpn.position : hand.position + fingers * .045f;
            sword.rotation = Quaternion.LookRotation(bladeDir, Vector3.Cross(bladeDir, fingers).normalized * -1);
            sword.SetParent(wpn != null ? wpn : hand, true);
            Debug.Log("HERO_SWORD weapon_R=" + (wpn != null));

            // 劍鞘：掛左腰；收起來的劍另外放一把，拔／收的那一刻切換
            {
                var hip = Find(body.transform, "Hips"); var hold = new GameObject("Scabbard").transform; hold.position = hip.TransformPoint(scabPos); var d = hip.TransformDirection(scabDir); var ou = hip.TransformDirection(scabOut); ou = Vector3.ProjectOnPlane(ou, d).normalized; hold.rotation = Quaternion.LookRotation(d, ou); hold.SetParent(hip, true);
                var scm = PartMat(mat, "Heroine01_Scabbard", T("Scabbard_BaseColor"), T("Scabbard_Normal"), .8f, .75f, Color.white); scm.SetTexture("_MS", T("Scabbard_MS")); scm.SetFloat("_Metal", 1); scm.SetFloat("_Exp", -.35f); scm.SetFloat("_Con", 1.3f); scm.SetFloat("_ShadowRecv", .6f);
                var so = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Dir + "/Scabbard.fbx")); so.name = "ScabbardMesh"; foreach (var r in so.GetComponentsInChildren<Renderer>()) r.sharedMaterial = scm; so.transform.SetParent(hold, false); so.transform.localRotation = Quaternion.Euler(-90, 0, 0); so.transform.localPosition = Vector3.zero;
                var sh = Object.Instantiate(sgo); sh.name = "SheathedSword"; var ss = new GameObject("SheathedSwordRoot").transform; ss.SetParent(hold, false); ss.localPosition = new Vector3(0, 0, -.142f); sh.transform.SetParent(ss, false); sh.transform.localRotation = sgo.transform.localRotation; sh.transform.localPosition = sgo.transform.localPosition; sh.transform.localScale = sgo.transform.localScale;
                pl.handSword = sword.gameObject; pl.sheathSword = ss.gameObject;
            }

            // 殘影
            var gm = new Material(Shader.Find("YunJing/HeroGhost")); AssetDatabase.DeleteAsset(Dir + "/Heroine01_Ghost.mat"); AssetDatabase.CreateAsset(gm, Dir + "/Heroine01_Ghost.mat");
            var gh = root.AddComponent<HeroineGhosts>(); gh.material = gm; gh.parts = body.GetComponentsInChildren<SkinnedMeshRenderer>(true).Where(q => !q.name.Contains("Lining") && !q.name.Contains("Head")).ToArray(); pl.ghosts = gh;

            // 刀光
            var tg = new GameObject("SlashTrail"); tg.transform.SetParent(root.transform, false);
            tg.AddComponent<MeshFilter>(); var tr = tg.AddComponent<MeshRenderer>(); tr.shadowCastingMode = ShadowCastingMode.Off;
            var tm = new Material(Shader.Find("YunJing/SlashTrail")); AssetDatabase.DeleteAsset(Dir + "/Heroine01_SlashTrail.mat"); AssetDatabase.CreateAsset(tm, Dir + "/Heroine01_SlashTrail.mat");
            { var bi = (TextureImporter)AssetImporter.GetAtPath(Dir + "/SlashBrush.png"); bi.sRGBTexture = false; bi.wrapMode = TextureWrapMode.Repeat; bi.alphaSource = TextureImporterAlphaSource.FromInput; bi.alphaIsTransparency = false; bi.anisoLevel = 8; bi.textureCompression = TextureImporterCompression.CompressedHQ; bi.SaveAndReimport(); tm.SetTexture("_Brush", AssetDatabase.LoadAssetAtPath<Texture2D>(Dir + "/SlashBrush.png")); }
            tr.sharedMaterial = tm;
            var trail = tg.AddComponent<HeroineSlashTrail>(); trail.bladeBase = bBase; trail.bladeTip = bTip; pl.trail = trail; if (UseSound) { pl.sfx = root.AddComponent<HeroineAudio>(); pl.sfx.clips = Sounds(); } trail.root = root.transform; trail.footL = Find(root.transform, "LeftFoot"); trail.footR = Find(root.transform, "RightFoot");

            // 拔劍收劍即時對準：左手扣鞘的位置從待機動作量出來
            {
                Transform F(string n) => Find(body.transform, n); var ik = root.AddComponent<HeroineSheathIK>(); ik.anim = body.GetComponentInChildren<Animator>() ?? root.GetComponentInChildren<Animator>(); ik.hold = F("Scabbard"); ik.weapon = F("weapon_R"); ik.sword = sword; ik.rArm = F("RightArm"); ik.rFore = F("RightForeArm"); ik.rHand = F("RightHand"); ik.lArm = F("LeftArm"); ik.lFore = F("LeftForeArm"); ik.lHand = F("LeftHand");
                var all = body.GetComponentsInChildren<Transform>(true); var keep = all.Select(t => (t, t.localPosition, t.localRotation)).ToArray(); Clip("Idle").SampleAnimation(ik.anim.gameObject, 0); ik.leftPos = ik.hold.InverseTransformPoint(ik.lHand.position); ik.leftRot = Quaternion.Inverse(ik.hold.rotation) * ik.lHand.rotation; foreach (var (t, lp, lr) in keep) { t.localPosition = lp; t.localRotation = lr; }
                var clo = root.GetComponentInChildren<HeroineCloth>(); if (clo) clo.sheathIK = ik; pl.ik = ik; Debug.Log("HERO_IK left " + ik.leftPos.ToString("F3") + " hold=" + ik.hold + " cloth=" + (clo != null) + " swordFwdErr=" + Vector3.Angle(ik.sword.forward, ik.weapon.forward));
            }

            var prefab = PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
            Object.DestroyImmediate(root);
            foreach (var gid in AssetDatabase.FindAssets("t:Material", new[] { Dir })) EditorUtility.SetDirty(AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(gid))); AssetDatabase.SaveAssets();
            Debug.Log("HERO_PREFAB " + PrefabPath + " springs=" + springs.Count);
            return prefab;
        }

        static bool NoCloth;
        // 12/25 即時布料：從 FBX 的綁定姿勢量長度、離身體的距離
        static Vector3 scabPos, scabDir, scabOut;   // 劍鞘在骨盆座標裡的位置（綁定姿勢量）
        static void SetupCloth(GameObject root, GameObject body)
        {
            var bind = (GameObject)Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Fbx)); bind.transform.SetPositionAndRotation(body.transform.position, body.transform.rotation); bind.transform.localScale = body.transform.lossyScale;
            {   // FBX 節點停在動作第一格，不是綁定姿勢 → 用蒙皮的 bindpose 擺回去
                var bp = new Dictionary<Transform, Matrix4x4>(); foreach (var k in bind.GetComponentsInChildren<SkinnedMeshRenderer>(true)) { var bs = k.bones; var ps = k.sharedMesh.bindposes; for (int i = 0; i < bs.Length; i++) if (bs[i] && !bp.ContainsKey(bs[i])) bp[bs[i]] = k.transform.localToWorldMatrix * ps[i].inverse; }
                int Dep(Transform t) { int d = 0; while (t) { d++; t = t.parent; } return d; } foreach (var kv in bp.OrderBy(x => Dep(x.Key))) kv.Key.SetPositionAndRotation(kv.Value.GetColumn(3), Quaternion.LookRotation(kv.Value.GetColumn(2), kv.Value.GetColumn(1)));
                Debug.Log("HERO_BIND bones=" + bp.Count + " hips=" + Find(bind.transform, "Hips").position + " lhand=" + Find(bind.transform, "LeftHand").position + " missing=" + string.Join(",", body.GetComponentsInChildren<Transform>().Where(t => (System.Text.RegularExpressions.Regex.IsMatch(t.name, "^(sk_|rb|h[msf]_|slv|ts)")) && !bp.Keys.Any(q => q.name == t.name)).Select(t => t.name))); }
            {
                const float S = 1.66f; Vector3 W(float x, float y, float z) => bind.transform.position + bind.transform.rotation * Quaternion.Inverse(bind.transform.rotation) * new Vector3(-x, z, -y) * S; var hp = Find(bind.transform, "Hips");
                var mouth = W(.100f, -.062f, .640f); var tip = mouth + (W(.045f, .80f, -.56f) - W(0, 0, 0)).normalized; scabPos = hp.InverseTransformPoint(mouth); scabDir = hp.InverseTransformDirection((tip - mouth).normalized); scabOut = hp.InverseTransformDirection(Vector3.left);
            }
            var cl = root.AddComponent<HeroineCloth>(); Transform B(string n) => Find(body.transform, n); Transform R(string n) => Find(bind.transform, n);
            var caps = new (string a, string b, float r)[] { ("LeftUpLeg", "LeftLeg", .088f), ("LeftLeg", "LeftFoot", .062f), ("RightUpLeg", "RightLeg", .088f), ("RightLeg", "RightFoot", .062f), ("Hips", "Spine1", .125f), ("Spine1", "Neck", .115f), ("LeftArm", "RightArm", .075f), ("Neck", "Head", .06f), ("LeftArm", "LeftForeArm", .055f), ("RightArm", "RightForeArm", .055f), ("Neck", "HeadTop_End", .185f) };
            cl.capA = caps.Select(c => B(c.a)).ToArray(); cl.capB = caps.Select(c => B(c.b)).ToArray();
            HeroineCloth.Group G(string name, string[][] ch, int[] use, bool ring)
            {
                int n = ch[0].Length, m = n + 1; var g = new HeroineCloth.Group { name = name, chains = ch.Length, count = n, ring = ring, bones = ch.SelectMany(c => c.Select(B)).ToArray(), parent = ch.Select(c => B(c[0]).parent).ToArray() };
                g.restPos = new Vector3[ch.Length * m]; g.restRot = new Quaternion[ch.Length * n]; g.radius = new float[ch.Length * m * caps.Length];
                for (int c = 0; c < ch.Length; c++)
                {
                    var p = R(ch[c][0]).parent; for (int j = 0; j < m; j++)
                    {
                        Vector3 w = j < n ? R(ch[c][j]).position : R(ch[c][n - 1]).position * 2 - R(ch[c][n - 2]).position; g.restPos[c * m + j] = p.InverseTransformPoint(w); if (j < n) g.restRot[c * n + j] = Quaternion.Inverse(p.rotation) * R(ch[c][j]).rotation;
                        foreach (int k in use) { Vector3 a = R(caps[k].a).position, ab = R(caps[k].b).position - a; float d = Vector3.Distance(w, a + ab * Mathf.Clamp01(Vector3.Dot(w - a, ab) / ab.sqrMagnitude)); g.radius[(c * m + j) * caps.Length + k] = Mathf.Min(caps[k].r, d * .97f); }
                    }
                }
                return g;
            }
            string[] Ch(string pre, int n) => Enumerable.Range(1, n).Select(i => pre + i).ToArray();
            var legs = new[] { 0, 1, 2, 3 }; var torso = new[] { 4, 5, 6, 7 };
            var cj = File.ReadAllText(Src + "chains.json"); var all = System.Text.RegularExpressions.Regex.Matches(cj, "\"([a-zA-Z_0-9]+)\": (\\d+)").Cast<System.Text.RegularExpressions.Match>().Select(m => (n: m.Groups[1].Value, c: int.Parse(m.Groups[2].Value))).ToList();
            string[][] Cs(string pre, int cnt = 0) => all.Where(x => x.n.StartsWith(pre) && (cnt == 0 || x.c == cnt)).Select(x => Ch(x.n + "_", x.c)).ToArray();
            var sk = G("skirt", Cs("sk_"), legs, true); sk.legs = 1f; sk.hzRoot = 3.8f; sk.hzTip = 1.95f; sk.bendHz = 3.2f; sk.smooth = 14f; sk.smoothRun = 70f; sk.stream = 3.4f; sk.drag = 1.9f; sk.body = 11f; sk.gravity = 8.5f; sk.maxAngle = 60; sk.calm = .62f; sk.inertia = .5f; sk.wind = .5f; sk.spin = 1.6f; sk.coh = 1.2f; sk.phase = .3927f; sk.live = 0; sk.link = .12f; sk.stretch = 3.0f;
            HeroineCloth.Group Rb(string s) { var g = G("robe" + s, Cs("rb" + s), legs, false); g.legs = .95f; g.hzRoot = 3.4f; g.hzTip = .9f; g.bendHz = 3.2f; g.stream = 13.0f; g.drag = 2.5f; g.body = 11f; g.gravity = 7.6f; g.maxAngle = 78; g.smooth = 9f; g.smoothRun = 70f; g.calm = .40f; g.calmRun = .92f; g.inertia = .58f; g.wind = .7f; g.spin = 2.2f; g.coh = 1.5f; g.phase = .28f; g.live = 0; g.link = .18f; g.stretch = 2.3f; g.ring2 = 0; g.ringGap = .036f; return g; }
            HeroineCloth.Group Sl(string s, string lay, int cnt)
            {
                var g = G("sleeve" + lay + s, Enumerable.Range(0, 6).Select(c => Ch($"slv{lay}_{s}_{c}_", cnt)).ToArray(), new[] { 0, 2, 4, 5, 10 }, false); bool a = lay == "A"; g.down = true; g.ring2 = 0; g.ringGap = a ? .075f : .062f; g.link = 1f; g.stretch = 1.2f; g.coh = 9f; g.phase = .8f; g.live = a ? 1.7f : 2f;
                g.axis = g.parent.Select(t => B(t.name.StartsWith("silkU") ? s + "ForeArm" : s + "Hand")).ToArray(); g.armA = new[] { B(s + "Arm"), B(s + "ForeArm"), B(s + "Hand") }; g.armB = new[] { B(s + "ForeArm"), B(s + "Hand"), B(s + "HandMiddle1") }; g.armR = a ? .062f : .055f;
                g.smooth = 14f; g.hzRoot = .8f; g.hzTip = a ? .22f : .15f; g.bendHz = 1.4f; g.stream = 1.5f; g.drag = a ? 3.2f : 2.8f; g.body = a ? 6.5f : 5.5f; g.gravity = 8.5f; g.maxAngle = a ? 60 : 68; g.inertia = .5f; g.wind = a ? 1.2f : 1.05f; g.calm = .6f; return g;
            }
            // 長髮、胸前髮：綁定姿勢的點記在對應高度的脊椎骨上
            void Drape(HeroineCloth.Group g)
            {
                var sp = new[] { "Hips", "Spine", "Spine1", "Spine2", "Neck" }; var ry = sp.Select(n => R(n).position.y).ToArray(); int n2 = g.restPos.Length, m2 = g.count + 1; g.dA = new Transform[n2]; g.dB = new Transform[n2]; g.pA = new Vector3[n2]; g.pB = new Vector3[n2]; g.dW = new float[n2];
                for (int i = 0; i < n2; i++) { var par = Find(bind.transform, g.parent[i / m2].name.Replace("mixamorig:", "")); var w = par.TransformPoint(g.restPos[i]); int a = 0; while (a < 3 && w.y > ry[a + 1]) a++; float f = Mathf.Clamp01(Mathf.InverseLerp(ry[a], ry[a + 1], w.y)); if (i % m2 == 0) { a = 3; f = 1; } g.dA[i] = B(sp[a]); g.dB[i] = B(sp[a + 1]); g.pA[i] = R(sp[a]).InverseTransformPoint(w); g.pB[i] = R(sp[a + 1]).InverseTransformPoint(w); g.dW[i] = f; }
            }
            HeroineCloth.Group Hr(string nm, string[][] ch, float link) { var g = G(nm, ch, torso, false); Drape(g); g.ring2 = 0; g.ringGap = .012f; g.back = B("Spine2"); g.backN = R("Spine2").InverseTransformDirection(Vector3.forward); g.backP = R("Spine2").InverseTransformPoint(R("Neck").position + Vector3.back * .012f); g.hzRoot = 2.6f; g.hzTip = .85f; g.bendHz = 2.2f; g.stream = 1.3f; g.drag = 1.7f; g.body = 5.5f; g.gravity = 2.2f; g.maxAngle = 60; g.calm = .55f; g.link = link; g.stretch = 1.6f; g.coh = 0; g.inertia = .5f; g.wind = .42f; g.live = 1.5f; g.phase = 1.3f; return g; }
            var L = new List<HeroineCloth.Group> { sk, Rb("L"), Rb("R"), Sl("Left", "A", 5), Sl("Right", "A", 5), Hr("hairMain", Cs("hm_"), .5f), Sl("Left", "B", 6), Sl("Right", "B", 6) };
            foreach (int c in new[] { 7, 4 }) { var q = Cs("hs_", c); if (q.Length > 0) { var g = Hr("hairLock" + c, q, 0); g.smooth = 16f; g.body = 8f; g.phase = 1.9f; g.wind = .5f; g.hzRoot = 2.3f; g.hzTip = .7f; L.Add(g); } }
            foreach (int c in new[] { 6, 4 }) { var q = Cs("hf_", c); if (q.Length == 0) continue; var g = G("hairFront" + c, q, new[] { 5 }, false); for (int i = 0; i < g.radius.Length; i++) g.radius[i] *= .8f; Drape(g); g.gravity = 5f; g.hzRoot = 2.4f; g.hzTip = .8f; g.bendHz = 2f; g.drag = 1.5f; g.body = 6f; g.maxAngle = 45; g.calm = .35f; g.link = 0; g.inertia = .42f; g.wind = .28f; g.live = 1.4f; g.phase = 1.7f; L.Add(g); }
            { var q = Cs("ts"); if (q.Length > 0) { var g = G("tassel", q, legs, false); g.hzRoot = 1.8f; g.hzTip = .6f; g.bendHz = 1.8f; g.drag = .9f; g.body = 3f; g.maxAngle = 48; g.calm = .7f; g.link = 0; g.inertia = .45f; g.wind = .6f; g.phase = 2.1f; g.ring2 = 0; g.ringGap = .05f; L.Add(g); } }
            cl.groups = L.ToArray();
            Debug.Log("HERO_CLOTH scale=" + body.transform.lossyScale + " skirtlen=" + string.Join(" ", cl.groups.Select(g => g.name + ":" + g.chains + "x" + g.count))); Object.DestroyImmediate(bind);
        }

        // 任何動作的連續圖：上排側面、下排斜前；同時量腳滑
        public static void Sheets()
        {
            Import(); var names = System.Environment.GetEnvironmentVariable("HERO_CLIPS").Split(','); var prefab = MakePrefab(); EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 2.2f; sun.shadows = LightShadows.Soft; sun.transform.rotation = Quaternion.Euler(45, 150, 0); sun.color = new Color(1, .96f, .9f);
            RenderSettings.ambientMode = AmbientMode.Trilight; RenderSettings.ambientSkyColor = new Color(.55f, .6f, .68f); RenderSettings.ambientEquatorColor = new Color(.45f, .45f, .45f); RenderSettings.ambientGroundColor = new Color(.25f, .23f, .2f);
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.transform.localScale = Vector3.one * 8; ground.GetComponent<Renderer>().sharedMaterial = Simple("Heroine01_TestGround", new Color(.42f, .42f, .4f), 0, .1f);
            var cam = new GameObject("Cam").AddComponent<Camera>(); cam.fieldOfView = 26; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.24f, .25f, .27f);
            var r = Spawn(prefab, Vector3.zero, 0); if (r.trail) r.trail.gameObject.SetActive(false); r.trail = null; r.pl.trail = null; r.pl.ghosts = null; HeroineTarget.All.Clear(); if (System.Environment.GetEnvironmentVariable("HERO_BARE") != null) foreach (var q in r.go.GetComponentsInChildren<Renderer>(true)) { Debug.Log("HERO_REND " + q.name); if (System.Text.RegularExpressions.Regex.IsMatch(q.name, "Robe|Inner|Sleeve|Sheer|Lining|Silk|Tassel", System.Text.RegularExpressions.RegexOptions.IgnoreCase)) q.enabled = false; } r.anim.enabled = false; var sword = Find(r.go.transform, "Sword"); var txt = File.ReadAllText(Src + "clips_meta.json");
            foreach (var nm in names)
            {
                var clip = Clip(nm); var mm = System.Text.RegularExpressions.Regex.Match(txt, "\"" + nm + "\": \\{[^}]*\"speed\": ([\\d.]+)"); float sp = mm.Success ? float.Parse(mm.Groups[1].Value) * 1.66f : 0; var rm = System.Text.RegularExpressions.Regex.Match(txt, "\"" + nm + "\": \\{[^}]*\"root\": \\[([^\\]]*)"); float[] root = rm.Success ? rm.Groups[1].Value.Split(',').Select(float.Parse).ToArray() : null;
                r.cloth.forceHot = System.Text.RegularExpressions.Regex.IsMatch(nm, "^(Slash|Skill|Burst|Heavy|Parry|Plunge|AirPlunge)"); bool loop = clip.isLooping;  const float h = 1f / 60f; var pos = Vector3.zero; r.cloth.ResetState(); float L = clip.length; int warm = loop ? 150 : 30; float t = loop ? -warm * h : 0; clip.SampleAnimation(r.anim.gameObject, 0); for (int i = 0; i < 30; i++) r.cloth.Step(h);
                var foot = new[] { Find(r.go.transform, "LeftToeBase"), Find(r.go.transform, "RightToeBase") }; var fp = new Vector3[2]; float slip = 0; int sn = 0; float slipMax = 0; float r0 = 0; int f = 0; int total = Mathf.RoundToInt((loop ? L : L + .4f) / h), every = Mathf.Max(1, total / 11), shot = 0; int[] tset = null; { var ts = System.Environment.GetEnvironmentVariable("HERO_T"); if (!string.IsNullOrEmpty(ts)) tset = ts.Split(',').Select(x => Mathf.RoundToInt(float.Parse(x) * 60)).ToArray(); } int win0 = 0; { var we = System.Environment.GetEnvironmentVariable("HERO_WIN"); if (!string.IsNullOrEmpty(we)) { var q = we.Split(','); win0 = Mathf.RoundToInt(float.Parse(q[0]) * 60); every = Mathf.Max(1, Mathf.RoundToInt((float.Parse(q[1]) * 60 - win0) / 11f)); } }
                for (int i = loop ? -warm : 0; i <= total; i++)
                {
                    float tt = loop ? Mathf.Repeat(i * h, L) : Mathf.Min(i * h, L); r.pl.ShowSword(HeroinePlayer.InHand(nm, tt)); clip.SampleAnimation(r.anim.gameObject, tt); if (root != null) { float rv = root[Mathf.Clamp(Mathf.RoundToInt(tt * 60), 0, root.Length - 1)] * 1.66f; pos += Vector3.forward * (rv - r0); r0 = rv; } else pos += Vector3.forward * sp * h; r.go.transform.position = pos; r.cloth.Step(h);
                    for (int k = 0; k < 2; k++) { var q = foot[k].position; if (i > 0 && q.y - r.go.transform.position.y < .045f && fp[k].y < .045f + r.go.transform.position.y) { float d = Vector3.ProjectOnPlane(q - fp[k], Vector3.up).magnitude; slip += d; sn++; slipMax = Mathf.Max(slipMax, d); } fp[k] = q; }
                    if (tset != null ? tset.Contains(i) : i >= win0 && (i - win0) % every == 0 && shot < 12) { float hy = Mathf.Max(.84f, Find(r.go.transform, "Hips").position.y - .10f); Look(cam, pos + Vector3.up * hy, 90, 5.0f, .05f); Shot(cam, $"sh_{nm}_s{shot:00}", 420, 560); Look(cam, pos + Vector3.up * hy, 35, 5.0f, .25f); Shot(cam, $"sh_{nm}_q{shot:00}", 420, 560); if (tset != null) { Look(cam, pos + Vector3.up * (.78f + Mathf.Max(0, hy + .10f - .98f)), float.Parse(System.Environment.GetEnvironmentVariable("HERO_SIDE") ?? "90"), 5.4f, .22f); Shot(cam, $"sh_{nm}_s{shot:00}", 560, 620); Look(cam, pos + Vector3.up * (.78f + Mathf.Max(0, hy + .10f - .98f)), 0, 5.4f, .22f); Shot(cam, $"sh_{nm}_f{shot:00}", 560, 620); Look(cam, pos + Vector3.up * (.78f + Mathf.Max(0, hy + .10f - .98f)), 180, 5.4f, .22f); Shot(cam, $"sh_{nm}_b{shot:00}", 560, 620); } if (System.Environment.GetEnvironmentVariable("HERO_HANDS") != null) { var ha = Find(r.go.transform, "LeftHand").position; var hb = Find(r.go.transform, "RightHand").position; var hm = (ha + hb) * .5f; float hd = 1.5f + Vector3.Distance(ha, hb) * 1.6f; Look(cam, hm, 12, hd, .06f); Shot(cam, $"hd_{nm}_f{shot:00}", 600, 600); Look(cam, hm, 70, hd, .06f); Shot(cam, $"hd_{nm}_r{shot:00}", 600, 600); Look(cam, hm, -55, hd, .06f); Shot(cam, $"hd_{nm}_l{shot:00}", 600, 600); } shot++; }
                }
                Debug.Log($"HERO_SHEET {nm} len={L:F2} speed={sp:F2} slip/frame avg={(sn > 0 ? slip / sn * 100 : 0):F2}cm max={slipMax * 100:F2}cm shots={shot}");
            }
        }

        static float Kink(HeroineCloth c, int q) { var g = c.groups[q]; float worst = 0; for (int k = 0; k < g.chains; k++) { Vector3 a = g.bones[k * g.count].position, b = c.Tip(q, k), ab = (b - a).normalized; for (int j = 1; j < g.count; j++) { var p = g.bones[k * g.count + j].position - a; worst = Mathf.Max(worst, (p - ab * Vector3.Dot(p, ab)).magnitude); } } return worst * 100; }
        public static void HairShot()
        {
            Import(); var prefab = MakePrefab(); EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 2.2f; sun.shadows = LightShadows.Soft; sun.transform.rotation = Quaternion.Euler(45, 150, 0);
            RenderSettings.ambientMode = AmbientMode.Trilight; RenderSettings.ambientSkyColor = new Color(.55f, .6f, .68f); RenderSettings.ambientEquatorColor = new Color(.45f, .45f, .45f); RenderSettings.ambientGroundColor = new Color(.25f, .23f, .2f); var cam = new GameObject("Cam").AddComponent<Camera>(); cam.fieldOfView = 24; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.62f, .62f, .60f);
            var r = Spawn(prefab, Vector3.zero, 0); r.anim.enabled = false; if (r.trail) r.trail.gameObject.SetActive(false); int hq = System.Array.FindIndex(r.cloth.groups, g => g.name == "hairMain"); Shot(cam, "hr_warm", 64, 64);
            int set = 0; foreach (var ys in new[] { new[] { ("side", 90f), ("back", 180f), ("q", 215f) } })
            {
                foreach (var (nm, sp) in new[] { ("Idle", 0f), ("Walk", Spd("Walk")), ("Run", Spd("Run")), ("Ready", 0f) }) { var c = Clip(nm); var pos = Vector3.zero; r.cloth.ResetState(); for (int i = 0; i < 260; i++) { c.SampleAnimation(r.anim.gameObject, Mathf.Repeat(i / 60f, c.length)); pos += Vector3.forward * sp / 60f; r.go.transform.position = pos; r.cloth.Step(1f / 60f); } foreach (var (v, y) in ys) { Look(cam, pos + Vector3.up * 1.14f, y, 3.0f, .05f); Shot(cam, $"hr_{nm}_{v}", 660, 840); } }
                set++;
            }
        }

        // 規律測試：走、跑時每一步的裙子是不是擺得一樣
        public static void Rhythm()
        {
            var prefab = MakePrefab(); EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); var log = new System.Text.StringBuilder();
            foreach (var set in new[] { "now" }) foreach (var nm in new[] { "Walk", "Run" })
            {
                var r = Spawn(prefab, Vector3.zero, 0); r.anim.enabled = false; var c = Clip(nm); int n = Mathf.RoundToInt(c.length * 60); float sp = Spd(nm); var pos = Vector3.zero; var gs = r.cloth.groups; Tune(gs, set); r.cloth.ResetState(); var tip = new List<Vector3[][]>();
                for (int i = 0; i < n * 9; i++) { c.SampleAnimation(r.anim.gameObject, (i % n) / 60f); pos += Vector3.forward * sp / 60f; r.go.transform.position = pos; r.cloth.Step(1f / 60f); if (i >= n * 7) tip.Add(gs.Select((g, q) => Enumerable.Range(0, g.chains).Select(k => r.cloth.Tip(q, k) - pos).ToArray()).ToArray()); }
                log.Append($"\nRHY {set} {nm}"); for (int q = 0; q < gs.Length; q++) { if (!(gs[q].name == "skirt" || gs[q].name == "robeL" || gs[q].name == "sleeveALeft")) continue; float rep = 0, amp = 0, mir = 0, smo = 0; int K = gs[q].chains; for (int k = 0; k < K; k++) { Vector3 lo = Vector3.one * 9, hi = -lo; for (int f = 0; f < n; f++) { var a = tip[f][q][k]; rep += (a - tip[f + n][q][k]).sqrMagnitude; lo = Vector3.Min(lo, a); hi = Vector3.Max(hi, a); if (gs[q].name == "skirt") { var m = tip[(f + n / 2) % n][q][(16 - k) % 16]; m.x = -m.x; mir += (a - m).sqrMagnitude; } if (k > 0 && k < K - 1) { var d = a * 2 - tip[f][q][k - 1] - tip[f][q][k + 1]; smo += d.sqrMagnitude; } } amp += (hi - lo).magnitude; } log.Append($" | {gs[q].name} rep={Mathf.Sqrt(rep / n / K) * 100:F1} mirror={Mathf.Sqrt(mir / n / K) * 100:F1} swing={amp / K * 100:F0} rough={Mathf.Sqrt(smo / n / Mathf.Max(1, K - 2)) * 100:F1}"); }
                Object.DestroyImmediate(r.go);
            }
            Debug.Log("HERO_RHYTHM" + log);
        }
        // 哪一塊布在甩：每條骨鏈的尾端相對身體的擺幅、走的總長、目標本身有沒有在動、反向次數
        public static void Flap()
        {
            var prefab = MakePrefab(); EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); var log = new System.Text.StringBuilder();
            foreach (var nm in (System.Environment.GetEnvironmentVariable("HERO_CLIPS") ?? "Walk").Split(','))
            {
                var r = Spawn(prefab, Vector3.zero, 0); r.anim.enabled = false; var c = Clip(nm); int n = Mathf.RoundToInt(c.length * 60); float sp = Spd(nm); var pos = Vector3.zero; var gs = r.cloth.groups; r.cloth.ResetState(); var T = new List<Vector3[][][]>();
                for (int i = 0; i < n * 8; i++) { c.SampleAnimation(r.anim.gameObject, (i % n) / 60f); pos += Vector3.forward * sp / 60f; r.go.transform.position = pos; r.cloth.Step(1f / 60f); if (i >= n * 6) T.Add(gs.Select((g, q) => Enumerable.Range(0, g.chains).Select(k => new[] { r.cloth.Tip(q, k) - pos, r.cloth.WantTip(q, k) - pos, r.cloth.Root(q, k) - pos, new Vector3(r.cloth.Roll(q, k), 0, 0) }).ToArray()).ToArray()); }
                for (int q = 0; q < gs.Length; q++) for (int k = 0; k < gs[q].chains; k++)
                {
                    string M(int w) { Vector3 lo = Vector3.one * 999, hi = -lo; float path = 0; int rev = 0; Vector3 pv = Vector3.zero; for (int f = 0; f < 2 * n; f++) { var a = T[f][q][k][w]; lo = Vector3.Min(lo, a); hi = Vector3.Max(hi, a); if (f > 0) { var v = a - T[f - 1][q][k][w]; path += v.magnitude; if (Vector3.Dot(v, pv) < 0) rev++; pv = v; } } var d = (hi - lo) * 100; return $"xyz({d.x:F0},{d.y:F0},{d.z:F0}) path{path * 50:F0} rev{rev / 2f:F0}"; }
                    float ro0 = 999, ro1 = -999; for (int f = 0; f < 2 * n; f++) { ro0 = Mathf.Min(ro0, T[f][q][k][3].x); ro1 = Mathf.Max(ro1, T[f][q][k][3].x); }
                    log.Append($"\nFLAP {nm} {gs[q].name}[{k}] at({T[0][q][k][0].x * 100:F0},{T[0][q][k][0].y * 100:F0},{T[0][q][k][0].z * 100:F0}) tip {M(0)} | want {M(1)} | root {M(2)} roll {ro0:F0}..{ro1:F0} on {gs[q].parent[k].name}");
                }
                for (int q = 0; q < gs.Length; q++) if (gs[q].name.StartsWith("sleeve") && gs[q].name.EndsWith("Right")) for (int k = 0; k < 2; k++) log.Append($"\nCHAIN {nm} {gs[q].name}[{k}]" + r.cloth.Chain(q, k, pos)); { Vector3 J(string n) => (Find(r.go.transform, n).position - pos) * 100; log.Append($"\nCHAIN {nm} arm {J("RightArm"):F0} elbow {J("RightForeArm"):F0} hand {J("RightHand"):F0}"); }
                Object.DestroyImmediate(r.go);
            }
            Debug.Log("HERO_FLAP" + log);
        }
        static void Tune(HeroineCloth.Group[] gs, string set)
        {
            if (set == "now") return; foreach (var g in gs)
            {
                bool sk = g.name == "skirt", rb = g.name.StartsWith("robe"); if (!sk && !rb) continue; g.live = 0; g.phase = sk ? .3927f : .28f; g.wind = sk ? .5f : .7f;
                if (set == "A") { g.hzRoot = sk ? 3.4f : 3f; g.hzTip = sk ? 1.3f : 1f; g.bendHz = 2.6f; g.body = 5f; g.coh = 1.5f; }
                if (set == "B") { g.hzRoot = sk ? 3.6f : 3.2f; g.hzTip = sk ? 1.7f : 1.35f; g.bendHz = 3f; g.body = 7f; g.coh = 2.5f; }
                if (set == "C") { g.hzRoot = sk ? 4f : 3.6f; g.hzTip = sk ? 2.2f : 1.8f; g.bendHz = 3.4f; g.body = 9f; g.coh = 3.5f; }
            }
        }

        // 獨立測試：右腿前踢、右手抬起，其他部位應該不動
        public static void Indep()
        {
            var prefab = MakePrefab(); EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); var log = new System.Text.StringBuilder();
            foreach (var (nm, bone, ang) in new[] { ("none", "", 0f), ("rightleg", "RightUpLeg", -45f), ("leftleg", "LeftUpLeg", -45f), ("rightarm", "RightArm", 60f), ("leftarm", "LeftArm", -60f) })
            {
                var r = Spawn(prefab, Vector3.zero, 0); r.anim.enabled = false; r.cloth.wind = Vector3.forward * .001f; var clip = Clip("Idle"); clip.SampleAnimation(r.anim.gameObject, 0); r.cloth.ResetState(); const float h = 1f / 60f;
                for (int i = 0; i < 240; i++) { clip.SampleAnimation(r.anim.gameObject, 0); r.cloth.Step(h); }
                var gs = r.cloth.groups; var p0 = gs.Select((g, q) => Enumerable.Range(0, g.chains).Select(c => r.cloth.Tip(q, c)).ToArray()).ToArray();
                for (int i = 0; i < 240; i++) { clip.SampleAnimation(r.anim.gameObject, 0); if (bone != "") { var b = Find(r.go.transform, bone); var ax = bone.Contains("Leg") ? r.go.transform.right : r.go.transform.forward; b.rotation = Quaternion.AngleAxis(ang * Mathf.Clamp01(i / 40f), ax) * b.rotation; } r.cloth.Step(h); }
                log.Append("\nINDEP " + nm + " " + string.Join(" ", gs.Select((g, q) => { if (g.name != "skirt") return g.name + "=" + (Enumerable.Range(0, g.chains).Average(c => Vector3.Distance(r.cloth.Tip(q, c), p0[q][c])) * 100).ToString("F1"); float L = 0, R = 0; int nl = 0, nr = 0; for (int c = 0; c < g.chains; c++) { float d = Vector3.Distance(r.cloth.Tip(q, c), p0[q][c]) * 100; if (p0[q][c].x < -.05f) { L += d; nl++; } else if (p0[q][c].x > .05f) { R += d; nr++; } } return $"skirtL={L / nl:F1} skirtR={R / nr:F1}"; })));
                Object.DestroyImmediate(r.go);
            }
            Debug.Log("HERO_INDEP" + log);
        }

        // 近看手臂、手腕、肩、腰（綁骨檢查）
        public static void ArmTest() { Import(); ArmTest2(); }
        static void ArmTest2()
        {
            var prefab = MakePrefab(); EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 2.2f; sun.shadows = LightShadows.Soft; sun.transform.rotation = Quaternion.Euler(45, 150, 0); sun.color = new Color(1, .96f, .9f);
            RenderSettings.ambientMode = AmbientMode.Trilight; RenderSettings.ambientSkyColor = new Color(.55f, .6f, .68f); RenderSettings.ambientEquatorColor = new Color(.45f, .45f, .45f); RenderSettings.ambientGroundColor = new Color(.25f, .23f, .2f);
            var cam = new GameObject("Cam").AddComponent<Camera>(); cam.fieldOfView = 24; cam.nearClipPlane = .02f; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.24f, .25f, .27f);
            var r = Spawn(prefab, Vector3.zero, 0); if (r.trail) r.trail.gameObject.SetActive(false); r.trail = null; r.pl.trail = null; r.pl.ghosts = null; HeroineTarget.All.Clear();
            void Close(string n) { foreach (var sd in new[] { "Left", "Right" }) { var el = Find(r.go.transform, sd + "ForeArm"); var h = Find(r.go.transform, sd + "Hand"); var up = Find(r.go.transform, sd + "Arm"); var mid = (el.position + h.position) * .5f; float yaw = sd == "Left" ? 1 : -1; var side = Vector3.ProjectOnPlane(mid - r.go.transform.position, Vector3.up); float a = Mathf.Atan2(side.x, side.z) * Mathf.Rad2Deg; Look(cam, h.position, a, .8f, .15f); Shot(cam, $"arm_{n}_{sd}_wrist", 600, 600); Look(cam, (up.position + el.position) * .5f, a * .6f, 1.5f, .1f); Shot(cam, $"arm_{n}_{sd}_arm", 600, 600); } }
            r.anim.SetFloat("Speed", 0); r.anim.Play("Locomotion", 0, 0); r.anim.Update(0); const float h2 = 1f / 60f; for (int i = 0; i < 120; i++) Tick(r, h2, false); Close("idle");
            r.anim.SetFloat("Speed", Spd("Run")); for (int i = 0; i < 70; i++) Tick(r, h2, false); Close("run"); r.anim.SetFloat("Speed", 0);
            for (int c = 1; c <= 6; c++) { r.anim.Play("Slash" + c, 0, 0); r.anim.Update(0); float L = Clip("Slash" + c).length; for (float t = 0; t < L * .5f; t += h2) { Tick(r, h2, false); } Close("c" + c); }
            Debug.Log("HERO_ARMTEST done");
        }

        // 快速測試：空場景、無特效，站→走→跑→停→六刀；NoCloth=舊的預烘擺動
        public static void ClothTest() { Import(); ClothTest2(); }
        static void ClothTest2()
        {
            var prefab = MakePrefab(); foreach (bool old in new[] { true, false })
            {
                NoCloth = old; EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 2.2f; sun.shadows = LightShadows.Soft; sun.transform.rotation = Quaternion.Euler(45, 150, 0); sun.color = new Color(1, .96f, .9f);
                RenderSettings.ambientMode = AmbientMode.Trilight; RenderSettings.ambientSkyColor = new Color(.55f, .6f, .68f); RenderSettings.ambientEquatorColor = new Color(.45f, .45f, .45f); RenderSettings.ambientGroundColor = new Color(.25f, .23f, .2f);
                var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.transform.localScale = Vector3.one * 8; ground.GetComponent<Renderer>().sharedMaterial = Simple("Heroine01_TestGround", new Color(.42f, .42f, .4f), 0, .1f);
                var cam = new GameObject("Cam").AddComponent<Camera>(); cam.fieldOfView = 30; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.24f, .25f, .27f);
                var r = Spawn(prefab, Vector3.zero, 0); if (r.trail) r.trail.gameObject.SetActive(false); r.trail = null; r.pl.trail = null; r.pl.ghosts = null; string pre = old ? "ct_old_" : "ct_new_"; int f = 0; var log = new System.Text.StringBuilder(); var pos = Vector3.zero; HeroineTarget.All.Clear();
                r.anim.SetFloat("Speed", 0); r.anim.Play("Locomotion", 0, 0); r.anim.Update(0); const float h = 1f / 60f; float ws = Spd("Walk"), rs = Spd("Run"), sp = 0; for (int i = 0; i < 180; i++) { Tick(r, h, false); if (r.cloth && i >= 60) { string V(Vector3 v) => $"{v.x * 100:F1},{v.y * 100:F1},{v.z * 100:F1}"; log.Append($"\nIDL {i} {V(r.cloth.Tip(5, 2))} {V(r.cloth.Tip(1, 3))} {V(r.cloth.Tip(3, 1))} {V(r.cloth.Tip(0, 0))}"); } }
                for (float t = 0; t < 13.2f; t += h, f++)
                {
                    float want = t < 1.6f ? 0 : t < 3.4f ? ws : t < 5f ? rs : 0; sp = Mathf.MoveTowards(sp, want, h * 12); r.anim.SetFloat("Speed", sp); if (t > 6.6f && t < 12f) r.anim.SetTrigger("Slash"); else r.anim.ResetTrigger("Slash");
                    pos += r.go.transform.forward * (sp * h + 0); r.go.transform.position = pos; Tick(r, h, false);
                    if (r.cloth && f % 6 == 0) log.Append($"\n{t:F1} " + string.Join(" ", Enumerable.Range(0, r.cloth.groups.Length).Select(q => r.cloth.TipAngle(q).ToString("F0"))));
                    if (f % 2 == 0) { float hy = Find(r.go.transform, "Hips").position.y; Look(cam, pos + Vector3.up * Mathf.Max(.85f, hy - .1f), t < 5.8f ? 125 : 40, 5.4f, .3f); Shot(cam, pre + f.ToString("0000"), 720, 720); }
                }
                if (!old) Debug.Log("HERO_CLOTHLOG" + log);
            }
            NoCloth = false; Debug.Log("HERO_CLOTHTEST done");
        }

        // ---------- 批次模擬（編輯模式：手動推動畫、彈簧、刀光） ----------
        class Rig { public HeroinePlayer pl; public GameObject go; public Animator anim; public HeroineSpringChain[] springs; public HeroineCloth cloth; public HeroineSlashTrail trail; public Transform tip; }

        static Rig Spawn(GameObject prefab, Vector3 pos, float yaw)
        {
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab); go.transform.SetPositionAndRotation(pos, Quaternion.Euler(0, yaw, 0));
            var r = new Rig { go = go, anim = go.GetComponentInChildren<Animator>(), springs = go.GetComponentsInChildren<HeroineSpringChain>(), cloth = NoCloth ? null : go.GetComponentInChildren<HeroineCloth>(), trail = go.GetComponentInChildren<HeroineSlashTrail>() };
            r.tip = Find(go.transform, "BladeTip"); r.pl = go.GetComponent<HeroinePlayer>(); r.pl.Setup();
            foreach (var k in go.GetComponentsInChildren<SkinnedMeshRenderer>()) k.forceMatrixRecalculationPerRender = true;   // 批次拍照：同一格拍很多張，皮膚每張都要重算
            r.anim.Rebind(); r.anim.Update(0);
            return r;
        }

        static void Tick(Rig r, float dt, bool emit, bool build = true)
        {
            r.anim.Update(dt);
            foreach (var s in r.springs) s.Step(dt); if (r.cloth) r.cloth.Step(dt);
            if (r.trail) { r.trail.emitting = emit; r.trail.Step(dt, build); }
            if (r.pl && r.pl.ghosts) r.pl.ghosts.Step(dt);
        }

        static void Pose(Rig r, string state, float speed, float seconds)
        {
            r.anim.SetFloat("Speed", speed); r.anim.Play(state, 0, 0); r.anim.Update(0);
            foreach (var s in r.springs) s.ResetState(); if (r.cloth) r.cloth.ResetState();
            for (float t = 0; t < seconds; t += Dt) Tick(r, Dt, false);
        }

        static bool NoShot;
        // 只把新的主角存進可玩場景，不拍照
        public static void SaveTrial() { NoShot = true; Import(); A1Capture(MakePrefab()); NoShot = false; }
        static void Shot(Camera cam, string file, int w = 1200, int h = 1200)
        {
            if (NoShot) return;
            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 8 };
            cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
            var tex = new Texture2D(w, h, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply();
            Directory.CreateDirectory(Cap); File.WriteAllBytes(Path.Combine(Cap, file + ".png"), tex.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null; Object.DestroyImmediate(tex); rt.Release();
        }

        static void Look(Camera cam, Vector3 target, float yawDeg, float dist, float up)
        {
            var dir = Quaternion.Euler(0, yawDeg, 0) * Vector3.forward;
            cam.transform.position = target + dir * dist + Vector3.up * up; cam.transform.LookAt(target);
        }

        // 按住左鍵連打：六段一輪再接回第 1 段；每 every 格拍一張
        static void Combo(Rig r, Camera cam, float seconds, string file, int every, int w, int h, System.Action<Vector3> look, System.Func<Vector3, float> ground = null, float Dt = 1f / 30f)
        {
            Vector3 soft = Vector3.zero; bool first = true;
            r.anim.SetFloat("Speed", 0); r.anim.Play("Locomotion", 0, 0); r.anim.Update(0); for (int i = 0; i < 20; i++) Tick(r, Dt, false);
            Vector3 last = r.tip.position; int f = 0; var log = new System.Text.StringBuilder(); int prevIdx = -2;
            for (float t = 0; t < seconds; t += Dt, f++)
            {
                if (t < seconds - 1.4f) r.anim.SetTrigger("Slash"); else r.anim.ResetTrigger("Slash");
                Vector3 p = r.go.transform.position; for (int q = 0; q < 6; q++) { Tick(r, Dt / 6, r.pl.SlashEmit(r.anim), false); r.pl.HitFx(r.anim); r.pl.StopTick(r.anim, Dt / 6); foreach (var tg in HeroineTarget.All) tg.Step(Dt / 6);  r.go.transform.position = p; }   // 細分 6 步：刀光照真正的弧線走
                if (ground != null) p.y = ground(p); r.go.transform.position = p;
                if (r.trail) { r.trail.Build(); }
                int idx = HeroinePlayer.ComboIndex(r.anim.GetCurrentAnimatorStateInfo(0)); if (idx != prevIdx) { log.Append($" f{f}:{(idx < 0 ? "idle" : "C" + (idx + 1))}"); prevIdx = idx; }
                if (first) { soft = p; first = false; } soft = Vector3.Lerp(soft, p, 1 - Mathf.Exp(-7f * Dt)); var kick = r.pl.Shake(Dt);   // 鏡頭慢半拍跟上，看得到衝刺
                if (f % every == 0) { look(soft); cam.transform.position += kick; float fv0 = cam.fieldOfView; cam.fieldOfView = fv0 + r.pl.FovKick(Dt); if (r.trail) r.trail.Build(); Shot(cam, $"{file}_{f:000}", w, h); cam.fieldOfView = fv0; }
            }
            Debug.Log("HERO_COMBO " + log);
        }

        // ---------- 2. 空場景姿勢對照 ----------
        static void PoseCapture(GameObject prefab)
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 2.2f; sun.shadows = LightShadows.Soft;
            sun.transform.rotation = Quaternion.Euler(45, 150, 0); sun.color = new Color(1, .96f, .9f);
            RenderSettings.ambientMode = AmbientMode.Trilight; RenderSettings.ambientSkyColor = new Color(.55f, .6f, .68f); RenderSettings.ambientEquatorColor = new Color(.45f, .45f, .45f); RenderSettings.ambientGroundColor = new Color(.25f, .23f, .2f);
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.transform.localScale = Vector3.one * 3; ground.GetComponent<Renderer>().sharedMaterial = Simple("Heroine01_TestGround", new Color(.42f, .42f, .4f), 0, .1f);
            var cam = new GameObject("Cam").AddComponent<Camera>(); cam.fieldOfView = 30; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.24f, .25f, .27f);
            var r = Spawn(prefab, Vector3.zero, 0);
            var tgt = new Vector3(0, .85f, 0);
            var poses = new (string n, string st, float sp, float sec)[] { ("idle", "Locomotion", 0, 1.2f), ("walk_a", "Locomotion", Spd("Walk"), 1.0f), ("walk_b", "Locomotion", Spd("Walk"), 1.6f), ("run", "Locomotion", Spd("Run"), 1.2f) };
            foreach (var p in poses)
            {
                Pose(r, p.st, p.sp, p.sec);
                foreach (var v in new[] { ("front", 0f), ("side", 90f), ("back", 180f), ("q", 35f) }) { Look(cam, tgt, v.Item2, 4.2f, .15f); Shot(cam, $"pose_{p.n}_{v.Item1}", 900, 1200); }
            }
            Pose(r, "Locomotion", 0, 1.2f); cam.fieldOfView = 18; var hdT = Find(r.go.transform, "Head");
            foreach (var v in new[] { ("front", 0f), ("q", 40f), ("side", 90f), ("back", 180f) }) { Look(cam, hdT.position + Vector3.up * .06f, v.Item2, 1.7f, .03f); Shot(cam, $"face_{v.Item1}", 1100, 1100); }
            { var bt = Find(r.go.transform, "BladeBase"); foreach (var v in new[] { ("a", 90f), ("b", -30f) }) { Look(cam, bt.position, v.Item2, 2.4f, .1f); Shot(cam, $"sword_{v.Item1}", 1100, 1100); } }
            // v4 握劍特寫
            Pose(r, "Locomotion", 0, 1.2f); cam.fieldOfView = 20;
            var rhT = Find(r.go.transform, "RightHand"); var lhT = Find(r.go.transform, "LeftHand");
            foreach (var v in new[] { ("r1", -130f, rhT), ("r2", -40f, rhT), ("l1", 90f, lhT), ("l2", 20f, lhT) }) { Look(cam, v.Item3.position, v.Item2, .9f, .1f); Shot(cam, $"hand_{v.Item1}", 900, 900); }
            cam.fieldOfView = 30;
            Combo(r, cam, 4.2f, "combo", 2, 900, 900, p => { Look(cam, p + Vector3.up * .95f, 40f, 5.2f, .35f); });
            Debug.Log("HERO_POSES done");
        }

        // ---------- 3. A1 村子 ----------
        // 稻草靶（Blender：straw_target.py）
        // 音效：從 sound/out 匯入（合成的，見 sound/synth.py）
        static AudioClip[] Sounds()
        {
            const string S = "D:/chengtian/1-進行中/player-trial/sound/out/"; var dst = Dir + "/Audio"; if (!AssetDatabase.IsValidFolder(dst)) AssetDatabase.CreateFolder(Dir, "Audio"); bool any = false;
            foreach (var f in Directory.GetFiles(S, "*.wav")) { var to = dst + "/" + Path.GetFileName(f); if (!File.Exists(to) || !File.ReadAllBytes(to).SequenceEqual(File.ReadAllBytes(f))) { File.Copy(f, to, true); any = true; } } if (any) AssetDatabase.Refresh();
            var L = new List<AudioClip>(); foreach (var f in Directory.GetFiles(dst, "*.wav").OrderBy(x => x)) { var p = f.Replace("\\", "/"); var ai = (AudioImporter)AssetImporter.GetAtPath(p); var ss = ai.defaultSampleSettings; if (ss.loadType != AudioClipLoadType.DecompressOnLoad || ss.compressionFormat != AudioCompressionFormat.ADPCM || !ai.forceToMono) { ss.loadType = AudioClipLoadType.DecompressOnLoad; ss.compressionFormat = AudioCompressionFormat.ADPCM; ai.defaultSampleSettings = ss; ai.forceToMono = true; ai.SaveAndReimport(); } L.Add(AssetDatabase.LoadAssetAtPath<AudioClip>(p)); }
            Debug.Log("HERO_SND clips=" + L.Count); return L.ToArray();
        }
        static HeroineTarget MakeTarget()
        {
            var path = Dir + "/StrawTarget.fbx"; var mi = (ModelImporter)AssetImporter.GetAtPath(path); if (mi.materialImportMode != ModelImporterMaterialImportMode.None) { mi.materialImportMode = ModelImporterMaterialImportMode.None; mi.animationType = ModelImporterAnimationType.None; mi.SaveAndReimport(); }
            var ti = (TextureImporter)AssetImporter.GetAtPath(Dir + "/StrawTarget_Pal.png"); if (ti.mipmapEnabled) { ti.mipmapEnabled = false; ti.wrapMode = TextureWrapMode.Clamp; ti.textureCompression = TextureImporterCompression.Uncompressed; ti.SaveAndReimport(); }
            var m = Simple("StrawTarget", Color.white, 0, .12f); m.SetTexture("_BaseMap", T("StrawTarget_Pal")); m.SetFloat("_Cull", 0); m.doubleSidedGI = true;
            var g = new GameObject("StrawTarget"); var b = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path)); b.transform.SetParent(g.transform, false); b.transform.localRotation = Quaternion.Euler(0, 40, 0) * b.transform.localRotation;
            foreach (var r in b.GetComponentsInChildren<Renderer>()) { r.sharedMaterial = m; Debug.Log("HERO_TARGET " + r.bounds); }
            var c = g.AddComponent<CapsuleCollider>(); c.height = 1.8f; c.radius = .18f; c.center = Vector3.up * .9f;
            EditorUtility.SetDirty(m); AssetDatabase.SaveAssets(); return g.AddComponent<HeroineTarget>();
        }

        // A1 村子展示片：用真正的控制器照時間表操作
        public static void Reel()
        {
            Import(); var prefab = MakePrefab(); ReelRun(prefab);
        }
        public static void ReelOnly() => ReelRun(MakePrefab());
        static void ReelRun(GameObject prefab)
        {
            EditorSceneManager.OpenScene(A1Scene, OpenSceneMode.Single); var root = GameObject.Find("A1_QingxiVillage").transform; Vector3 xz = new Vector3(-20, 0, -20);
            foreach (var mr in root.Find("Cells").GetComponentsInChildren<MeshRenderer>(true))
            {
                if (mr.name != "LOD0") continue; var cn = mr.transform.parent.name + " " + mr.transform.parent.parent.name; if (System.Text.RegularExpressions.Regex.IsMatch(cn, "Crown|Leaf|Leaves|Tree|TR\\d|Bamboo|Vine|Ivy|Grass|Fern|Flower|Shrub|Bush|Lantern|Flag|Banner|Bunting|Rope", System.Text.RegularExpressions.RegexOptions.IgnoreCase)) continue;
                var b = mr.bounds; var q = b.ClosestPoint(new Vector3(xz.x, b.center.y, xz.z)); if (Vector2.Distance(new Vector2(q.x, q.z), new Vector2(xz.x, xz.z)) > 45) continue; if (mr.GetComponent<Collider>() == null) mr.gameObject.AddComponent<MeshCollider>().sharedMesh = mr.GetComponent<MeshFilter>().sharedMesh;
            }
            Physics.SyncTransforms(); float last = 0; float G(Vector3 q) { if (Physics.Raycast(new Vector3(q.x, last + 1.2f, q.z), Vector3.down, out var hit, 30)) last = Mathf.Lerp(last, hit.point.y, .35f); return last; }
            last = 60; Physics.Raycast(new Vector3(xz.x, 80, xz.z), Vector3.down, out var h0, 200); last = h0.point.y; var start = new Vector3(xz.x, last, xz.z);
            var src = root.Find("Cameras/Cam_P1"); var cg = Object.Instantiate(src.gameObject); cg.SetActive(true); cg.transform.SetParent(null); foreach (Transform c in root.Find("Cameras")) c.gameObject.SetActive(false); var cam = cg.GetComponent<Camera>(); cam.fieldOfView = 46; var cad = cg.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>(); if (cad) cad.antialiasing = UnityEngine.Rendering.Universal.AntialiasingMode.None;
            var r = Spawn(prefab, start, 90); r.pl.Setup(); r.pl.ground = G; HeroineTarget.All.Clear(); var tg = MakeTarget(); tg.transform.position = new Vector3(500, 0, 500);
            var spec = System.Environment.GetEnvironmentVariable("HERO_REEL"); bool shortRun = spec == "short"; const float h = 1f / 60f;
            // 時間表：起、訖、動作、鏡頭方位、距離、高度
            var E = Vector3.right; var plan = new List<(float t, string k, float yaw, float dist, float up)> { (0, "idle", 60, 3.6f, .25f), (2.6f, "hair", 50, 2.4f, .30f), (6.2f, "slow", 60, 3.4f, .25f), (9.4f, "walk", 100, 3.8f, .3f), (11.8f, "run", 150, 4.0f, .30f), (14.6f, "sprint", 215, 4.8f, .5f), (16.8f, "runjump", 170, 5.0f, .4f), (18.6f, "dodge", 140, 4.6f, .4f), (20.0f, "stop", 60, 4.0f, .3f), (21.2f, "draw", 40, 3.2f, .3f), (23.6f, "ready", 60, 3.4f, .3f), (24.8f, "combo", 45, 5.0f, .45f), (31.6f, "rest", 60, 4.2f, .35f), (32.6f, "skill", 45, 5.2f, .5f), (35.0f, "burst", 40, 6.4f, .4f), (39.2f, "sheathe", 60, 3.4f, .3f), (41.6f, "salute", 80, 3.0f, .3f), (44.6f, "yawn", 60, 2.6f, .35f), (48.6f, "sit", 60, 3.4f, .4f), (53.6f, "stand", 60, 3.6f, .4f), (55.6f, "dash2", 60, 4.8f, .4f), (58.0f, "heavy", 45, 4.6f, .4f), (60.6f, "guard", 40, 3.8f, .3f), (63.4f, "flight", 150, 5.2f, .3f), (68.4f, "plunge", 60, 5.6f, .4f), (72.0f, "armrun", 150, 4.0f, .30f), (74.8f, "end", 48, 3.0f, .30f), (77.2f, "flourish", 40, 3.2f, .35f), (80.2f, "wisp", 36, 2.5f, .32f), (85.6f, "tap", 40, 3.9f, .30f) };
            bool atk = spec == "atk"; float len = 91.4f; if (atk) { plan = new List<(float t, string k, float yaw, float dist, float up)> { (0, "combo", 45, 4.7f, .35f), (6.2f, "combo", 250, 4.4f, .75f), (12.2f, "cslow", 20, 4.4f, .30f), (24.2f, "one1", 40, 4.0f, .30f), (26.3f, "one2", 40, 4.0f, .30f), (28.4f, "one3", 150, 4.0f, .30f), (30.6f, "one4", 40, 4.0f, .30f), (32.7f, "one5", 160, 4.0f, .30f), (34.8f, "one6", 150, 4.4f, .30f) }; len = 37.6f; r.pl.ForceArm(); }
            bool ult = spec == "ult" || spec == "snd"; if (spec == "snd") { plan = new List<(float t, string k, float yaw, float dist, float up)> { (0, "walk", 100, 3.8f, .3f), (3.0f, "run", 150, 4.0f, .30f), (6.0f, "stop", 60, 4.0f, .3f), (6.9f, "draw", 40, 3.2f, .3f), (9.0f, "combo", 45, 4.8f, .40f), (15.6f, "skill2", 264, 4.9f, .85f), (18.8f, "burst", 264, 4.9f, .80f), (22.9f, "sheathe", 40, 3.2f, .3f) }; len = 25.6f; } else if (ult) { plan = new List<(float t, string k, float yaw, float dist, float up)> { (0, "skill", 45, 5.6f, .45f), (3.0f, "skill2", 264, 4.9f, .85f), (6.0f, "sslow", 28, 5.2f, .40f), (11.4f, "burst", 264, 4.9f, .80f), (15.2f, "bslow", 264, 4.9f, .80f), (23.4f, "bplain", 150, 6.2f, .60f) }; len = 27.0f; r.pl.ForceArm(); }
            float block = 1; float gapMax = 0; int f = 0, shots = 0, pi = -1; float cy = 60, cd = 3.6f, cu = .25f; Vector3 soft = start; var seq = new System.Text.StringBuilder(); string prev = ""; var snd = new System.Text.StringBuilder(); float sndT = 0, sndP = 1; HeroineAudio.Log = (n, v, q) => snd.Append($"{sndT:F4} {n} {v:F3} {q * sndP:F3}\n"); r.cloth.ResetState(); for (int i = 0; i < 90; i++) { r.pl.Tick(default, h); r.anim.Update(h); r.cloth.Step(h); } for (int i = 0; i < 3; i++) Shot(cam, "rl_warm", 640, 360);
            for (float t = spec == "fx" ? 21.2f : spec == "fx2" ? 55.6f : spec == "draw" ? 21.2f : spec == "fx4" ? 79.6f : spec == "fx3" ? 11.8f : 0; t < (spec == "face" ? 0f : spec == "fx" ? 39.2f : spec == "draw" ? 23.4f : spec == "fx3" ? 20f : len); t += h, f++)
            {
                int pi0 = pi; while (pi + 1 < plan.Count && t >= plan[pi + 1].t) pi++; var p = plan[pi]; float lt = t - p.t; bool first = pi != pi0; float hh = p.k == "cslow" ? h * .32f : p.k == "sslow" ? h * .36f : p.k == "bslow" ? h * .38f : h; if (first && (p.k == "run" || p.k == "runjump" || p.k == "dodge" || p.k == "stop" || p.k == "combo" || p.k == "cslow" || p.k.StartsWith("one") || p.k == "skill" || p.k == "burst" || p.k == "skill2" || p.k == "sslow" || p.k == "bslow" || p.k == "bplain" || p.k == "salute" || p.k == "dash2" || p.k == "heavy" || p.k == "guard" || p.k == "flight" || p.k == "plunge" || p.k == "armrun")) { last = start.y; var np = start + E * (p.k == "run" || p.k == "flight" || p.k == "armrun" ? 1f : p.k == "runjump" ? 3f : ult && p.k[0] == 'b' ? 2.6f : 5f); G(np); np.y = last; r.go.transform.position = np; r.go.transform.rotation = Quaternion.Euler(0, 90, 0); r.cloth.ResetState(); soft = np + Vector3.up * .95f; cy = p.yaw; cd = p.dist; cu = p.up; } var c = new HeroinePlayer.Cmd();
                switch (p.k)
                {
                    case "hair": if (first) c.emote = 3; break; case "slow": c.move = E * .5f; c.walk = true; break; case "walk": c.move = E; c.walk = true; break; case "run": c.move = E; break; case "sprint": c.move = Quaternion.Euler(0, Mathf.Min(lt * 160, 180), 0) * E; c.sprint = true; break;
                    case "runjump": c.move = E; c.jump = Mathf.Abs(lt - .35f) < h * .6f; break; case "dodge": c.move = -E; c.dodge = first || Mathf.Abs(lt - .62f) < h * .6f; break; case "stop": c.move = lt < .25f ? E * .3f : Vector3.zero; break;
                    case "draw": c.toggleSword = first; break; case "one1": case "one2": case "one3": case "one4": case "one5": case "one6": if (first) { tg.transform.position = new Vector3(500, 0, 500); r.pl.ForceArm(); } if (Mathf.Abs(lt - .15f) < h * .6f) r.anim.CrossFadeInFixedTime("Slash" + p.k[3], .06f, 0, 0); break;
                    case "cslow": case "combo": if (first && atk) r.pl.ForceArm(); if (first) { tg.transform.position = r.go.transform.position + r.go.transform.forward * 3.4f; HeroineTarget.All.Clear(); HeroineTarget.All.Add(tg); } c.attackDown = first; c.attackHeld = p.k == "cslow" || lt < (atk ? 3.6f : 5.6f); break;
                    case "skill": case "skill2": case "sslow": case "burst": case "bslow": case "bplain": if (first && ult) { r.pl.ForceArm(); r.trail.Clear(); tg.transform.position = r.go.transform.position + r.go.transform.forward * (p.k[0] == 's' ? 2.7f : 3.0f); HeroineTarget.All.Clear(); HeroineTarget.All.Add(tg); Physics.SyncTransforms(); r.anim.Play("Locomotion", 0, 0); } if (p.k[0] == 's') c.skill = first; else c.burst = first; break; case "sheathe": c.toggleSword = first; if (first) { tg.transform.position = new Vector3(500, 0, 500); } break; case "salute": if (first) c.emote = 1; break; case "yawn": if (first) c.emote = 2; break; case "sit": c.sit = first; break;
                    case "stand": c.sit = first; break; case "flourish": c.emote = first ? 5 : 0; break; case "wisp": c.emote = first ? 6 : 0; break; case "tap": if (first) r.pl.ForceArm(); c.attackDown = Mathf.Abs(lt - .5f) < h * .6f || Mathf.Abs(lt - 3.0f) < h * .6f || Mathf.Abs(lt - 3.25f) < h * .6f; break; case "armrun": c.move = E; if (first) r.pl.ForceArm(); break; case "dash2": c.move = lt < .9f ? E : Vector3.zero; c.attackDown = Mathf.Abs(lt - .85f) < h * .6f; break; case "heavy": c.heavy = first; break; case "guard": c.guard = lt < 1.5f; c.attackDown = Mathf.Abs(lt - 1.3f) < h * .6f; break;
                    case "flight": c.move = E; c.jump = Mathf.Abs(lt - .3f) < h * .6f || Mathf.Abs(lt - .75f) < h * .6f; c.jumpHeld = lt > 1.0f && lt < 3.6f; break; case "plunge": c.jump = first || Mathf.Abs(lt - .5f) < h * .6f; c.attackDown = Mathf.Abs(lt - 1.0f) < h * .6f; break;
                }
                sndT = t; sndP = hh < h ? .82f : 1; r.pl.Tick(c, hh); r.anim.Update(hh); r.cloth.Step(hh); { var fc = r.go.GetComponent<HeroineFace>(); if (fc) fc.Step(hh); } if (r.trail) r.trail.Step(hh); if (r.pl.ghosts) r.pl.ghosts.Step(hh); foreach (var x in HeroineTarget.All) x.Step(hh);
                string nm = r.pl.Now != null ? r.pl.Now.name : "loco"; if (nm != prev) { seq.Append($" {t:F2}:{nm}"); prev = nm; }
                float a = 1 - Mathf.Exp(-2.2f * h); cy = Mathf.LerpAngle(cy, p.yaw, a); cd = Mathf.Lerp(cd, p.dist, a); cu = Mathf.Lerp(cu, p.up, a); var hip = Find(r.go.transform, "Hips").position; var want = new Vector3(r.go.transform.position.x, Mathf.Lerp(r.go.transform.position.y + .95f, hip.y, .6f), r.go.transform.position.z); if ((p.k == "sit") && lt > 2.2f) want.y = r.go.transform.position.y + .6f; soft = Vector3.Lerp(soft, want, 1 - Mathf.Exp(-9f * h)); var kick = r.pl.Shake(h); float fk = r.pl.FovKick(h);
                { var ik = r.go.GetComponent<HeroineSheathIK>(); if (ik && ik.LastGap > 0 && (p.k == "draw" || p.k == "sheathe")) gapMax = Mathf.Max(gapMax, ik.LastGap); }
                if (atk || ult || f % 2 == 0) { Look(cam, soft, cy, cd, cu); { var bk = cam.transform.position - soft; float bd = bk.magnitude, use = bd; foreach (var bh in Physics.SphereCastAll(soft, .22f, bk / bd, bd, ~0, QueryTriggerInteraction.Ignore)) { if (bh.distance <= 0 || bh.collider.GetComponent<HeroineTarget>() || bh.collider.transform.IsChildOf(r.go.transform)) continue; if (ult && f % 30 == 0) Debug.Log($"BLOCK {t:F2} {bh.collider.transform.parent.name}/{bh.collider.name} {bh.distance:F2}"); use = Mathf.Min(use, Mathf.Max(1.6f, bh.distance - .1f)); } block = Mathf.Lerp(block, use / bd, use < bd * block ? .55f : .08f); cam.transform.position = soft + bk * block; } float fv = cam.fieldOfView, fu = fv; if (p.k != "bplain" && r.pl.Cine(out var cq, out var cl, out float cf, out float cw)) { cam.transform.position = Vector3.Lerp(cam.transform.position, cq, cw); cam.transform.rotation = Quaternion.Slerp(cam.transform.rotation, Quaternion.LookRotation(cl - cq), cw); fu = Mathf.Lerp(fv, cf, cw); cy = p.k == "burst" || p.k == "bslow" ? r.go.transform.eulerAngles.y : cy; } cam.transform.position += kick; cam.fieldOfView = fu + fk; Shot(cam, $"rl_{shots:0000}", 1280, 720); cam.fieldOfView = fv; shots++; }
            }
            { r.pl.ground = G; var fc = r.go.GetComponent<HeroineFace>(); var m = fc.head.sharedMesh; fc.enabled = false; r.anim.Play("Locomotion", 0, 0); r.anim.SetBool("Armed", false); r.anim.SetFloat("Speed", 0); r.go.transform.rotation = Quaternion.Euler(0, 60, 0); for (int i = 0; i < 90; i++) { r.anim.Update(h); r.cloth.Step(h); }
              var hd = Find(r.go.transform, "Head").position + Vector3.up * .09f; cam.fieldOfView = 20; int Ix(string n) { for (int i = 0; i < m.blendShapeCount; i++) { var q = m.GetBlendShapeName(i); if (q == n || q.EndsWith("." + n)) return i; } return -1; }
              foreach (var (nm, w) in new[] { ("rest", new (string, float)[0]), ("blinkhalf", new[] { ("Blink", 50f) }), ("blink", new[] { ("Blink", 100f) }), ("smile", new[] { ("Smile", 100f), ("EyeSmile", 55f) }), ("sleepy", new[] { ("EyeHalf", 110f), ("BrowUp", 70f) }), ("focus", new[] { ("BrowFocus", 100f) }) }) { for (int i = 0; i < m.blendShapeCount; i++) fc.head.SetBlendShapeWeight(i, 0); foreach (var (n, v) in w) if (Ix(n) >= 0) fc.head.SetBlendShapeWeight(Ix(n), v); Look(cam, hd, r.go.transform.eulerAngles.y + 8, 1.25f, .02f); Shot(cam, "fz_" + nm, 900, 900); } }
            HeroineAudio.Log = null; File.WriteAllText("Captures/Heroine/reel_snd.txt", snd.ToString()); Debug.Log("HERO_REEL dust=" + r.trail.DustCount + " ikgap=" + gapMax.ToString("F3") + " shots=" + shots + seq);
        }

        // 鏡頭遮擋格：廣場 64×64 公尺，20 公分一格；離地 35 公分以上的東西才算
        static void BakeCamGrid(Transform root, Vector3 c)
        {
            const float S = .2f; const int NX = 320, NZ = 320, NY = 26; var o = new Vector3(c.x - 24, c.y - 1.2f, c.z - 32); var low = new float[NX * NZ]; for (int i = 0; i < low.Length; i++) low[i] = 99; var bits = new byte[(NX * NY * NZ + 7) / 8]; var area = new Bounds(o + new Vector3(NX, NY, NZ) * S * .5f, new Vector3(NX, NY, NZ) * S); int used = 0; long tris = 0;
            var L = new List<(MeshRenderer r, bool ground)>(); foreach (var mr in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (mr.name != "LOD0" || !mr.bounds.Intersects(area)) continue; var cn = mr.transform.parent.name + " " + (mr.transform.parent.parent ? mr.transform.parent.parent.name : ""); if (System.Text.RegularExpressions.Regex.IsMatch(cn, "Lantern|Flag|Banner|Bunting|Rope|Smoke|Grass|Fern|Weed|Flower|Petal|Water|Rice|Wheat", System.Text.RegularExpressions.RegexOptions.IgnoreCase)) continue;
                L.Add((mr, System.Text.RegularExpressions.Regex.IsMatch(cn, "Pave|Ground|Terrain|Road|Soil", System.Text.RegularExpressions.RegexOptions.IgnoreCase)));
            }
            for (int pass = 0; pass < 2; pass++) foreach (var (mr, gr) in L)
            {
                if (pass == 1 && gr) continue; var m = mr.GetComponent<MeshFilter>().sharedMesh; if (!m) continue; var M = mr.transform.localToWorldMatrix;
                using (var da = MeshUtility.AcquireReadOnlyMeshData(m))
                {
                    var d = da[0]; var vs = new Unity.Collections.NativeArray<Vector3>(d.vertexCount, Unity.Collections.Allocator.Temp); d.GetVertices(vs); var W = new Vector3[vs.Length]; for (int i = 0; i < W.Length; i++) W[i] = M.MultiplyPoint3x4(vs[i]); vs.Dispose();
                    if (pass == 0) { foreach (var p in W) { int x = (int)((p.x - o.x) / S), z = (int)((p.z - o.z) / S); if (p.x < o.x || p.z < o.z || x >= NX || z >= NZ) continue; int k = z * NX + x; if (p.y > c.y - 1.5f && p.y < low[k]) low[k] = p.y; } continue; }
                    used++; for (int sm = 0; sm < d.subMeshCount; sm++)
                    {
                        var ds = d.GetSubMesh(sm); var ix = new Unity.Collections.NativeArray<int>(ds.indexCount, Unity.Collections.Allocator.Temp); d.GetIndices(ix, sm);
                        for (int i = 0; i + 2 < ix.Length; i += 3)
                        {
                            Vector3 A = W[ix[i]], B = W[ix[i + 1]], C = W[ix[i + 2]]; if (!area.Contains(A) && !area.Contains(B) && !area.Contains(C)) continue; tris++; int n = Mathf.Clamp(Mathf.CeilToInt(Mathf.Max((B - A).magnitude, (C - A).magnitude, (C - B).magnitude) / .15f), 1, 60);
                            for (int a = 0; a <= n; a++) for (int b2 = 0; b2 <= n - a; b2++)
                            {
                                var p = A + (B - A) * (a / (float)n) + (C - A) * (b2 / (float)n); int x = (int)((p.x - o.x) / S), y = (int)((p.y - o.y) / S), z = (int)((p.z - o.z) / S); if (p.x < o.x || p.y < o.y || p.z < o.z || x >= NX || y >= NY || z >= NZ) continue; float g = Mathf.Min(low[z * NX + x], c.y + .4f); if (p.y < g + .35f) continue; int q = (y * NZ + z) * NX + x; bits[q >> 3] |= (byte)(1 << (q & 7));
                            }
                        }
                        ix.Dispose();
                    }
                }
            }
            var go = GameObject.Find("CamBlockGrid") ?? new GameObject("CamBlockGrid"); var cg = go.GetComponent<CamBlockGrid>() ?? go.AddComponent<CamBlockGrid>(); cg.origin = o; cg.size = S; cg.nx = NX; cg.ny = NY; cg.nz = NZ; cg.bits = bits; int on = 0; foreach (var b in bits) for (int k = 0; k < 8; k++) on += b >> k & 1; Debug.Log($"HERO_GRID meshes={used} tris={tris} cells={on} of {NX * NY * NZ}");
        }

        // 12/26 A2 村外官道：把主角放在官道起點，存成 A2_HeroineTrial.unity
        public static void A2Trial()
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath); var scene = EditorSceneManager.OpenScene("Assets/YunJing/Generated/A2/A2_Road.unity", OpenSceneMode.Single); var root = GameObject.Find("A2_Road").transform; YunJing.EditorTools.A2Builder.Colliders(root); Physics.SyncTransforms();
            float Ground(Vector3 xz, float fromY = 60) => Physics.Raycast(new Vector3(xz.x, fromY, xz.z), Vector3.down, out var hit, 200) ? hit.point.y : -99; var start = new Vector3(-7.6f, 0, -421f); start.y = Ground(start); Debug.Log("HERO_A2 ground " + start.y);
            var cg = new GameObject("PlayerCam", typeof(Camera)) { tag = "MainCamera" }; var cam = cg.GetComponent<Camera>(); cam.fieldOfView = 50; cam.nearClipPlane = .08f; cam.farClipPlane = 2500; cam.clearFlags = CameraClearFlags.Skybox; var cad = cg.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>(); cad.requiresColorTexture = true; cad.requiresDepthTexture = true; cad.antialiasing = UnityEngine.Rendering.Universal.AntialiasingMode.None;
            var r = Spawn(prefab, start, 0); r.anim.SetFloat("Speed", 0); r.anim.Play("Locomotion", 0, 0); for (int i = 0; i < 40; i++) Tick(r, Dt, false);
            foreach (var (n, p, yaw, camYaw, d, up) in new[] { ("start", start, 0f, 205f, 4.4f, .5f), ("inn", new Vector3(-26.5f, 0, -362.5f), 250f, 60f, 5.2f, .3f), ("tea", new Vector3(-24f, 0, -291.2f), 300f, 125f, 4.8f, .3f), ("creek", new Vector3(-134.4f, 0, -297f), 300f, 120f, 4.6f, .7f), ("pond", new Vector3(-53.6f, 0, -379.6f), 300f, 115f, 4.6f, .5f), ("tree", new Vector3(-55f, 0, -325f), 230f, 45f, 5.2f, .3f), ("tea2", new Vector3(104f, 0, -262f), 60f, 235f, 4.8f, .6f), ("face", start, 0f, 25f, 2.2f, .3f) })
            { var q = p; q.y = Ground(p, n == "tea" ? 3 : 60); r.go.transform.SetPositionAndRotation(q, Quaternion.Euler(0, yaw, 0)); for (int i = 0; i < 24; i++) Tick(r, Dt, false); Look(cam, q + Vector3.up * 1.15f, camYaw, d, up); if (n == "start") for (int i = 0; i < 3; i++) Shot(cam, "a2_warm", 640, 360); Shot(cam, "a2_" + n, 1600, 900); }
            r.go.transform.SetPositionAndRotation(start, Quaternion.identity); var target = MakeTarget(); { var tp = start + new Vector3(.8f, 0, 5f); tp.y = Ground(tp); target.transform.SetPositionAndRotation(tp, Quaternion.identity); HeroineTarget.All.Clear(); }
            cad.antialiasing = UnityEngine.Rendering.Universal.AntialiasingMode.TemporalAntiAliasing; cg.AddComponent<AudioListener>(); EditorSceneManager.SaveScene(scene, "Assets/YunJing/Generated/A2/A2_HeroineTrial.unity", true); Debug.Log("HERO_A2 done");
        }

        // 12/26 官道＋村子接在一起：從官道起點出發，可以一路走進青溪村
        public static void A12Trial()
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath); var scene = EditorSceneManager.OpenScene(A12Join.Joined, OpenSceneMode.Single); var r2 = GameObject.Find("A2_Road").transform; var r1 = GameObject.Find("A1_QingxiVillage").transform; YunJing.EditorTools.A2Builder.Colliders(r2); A12Join.Colliders(r1, r2); Physics.SyncTransforms();
            float Ground(Vector3 xz, float fromY = 60) => Physics.Raycast(new Vector3(xz.x, fromY, xz.z), Vector3.down, out var hit, 200) ? hit.point.y : -99; var start = new Vector3(-7.6f, 0, -421f); start.y = Ground(start); foreach (Transform c in r1.Find("Cameras")) c.gameObject.SetActive(false);
            var cg = new GameObject("PlayerCam", typeof(Camera)) { tag = "MainCamera" }; var cam = cg.GetComponent<Camera>(); cam.fieldOfView = 50; cam.nearClipPlane = .08f; cam.farClipPlane = 2500; cam.clearFlags = CameraClearFlags.Skybox; var cad = cg.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>(); cad.requiresColorTexture = true; cad.requiresDepthTexture = true;
            var r = Spawn(prefab, start, 0); r.anim.SetFloat("Speed", 0); r.anim.Play("Locomotion", 0, 0); for (int i = 0; i < 40; i++) Tick(r, Dt, false);
            var target = MakeTarget(); { var tp = start + new Vector3(.8f, 0, 5f); tp.y = Ground(tp); target.transform.SetPositionAndRotation(tp, Quaternion.identity); HeroineTarget.All.Clear(); }
            { const string wp = "Assets/YunJing/Generated/A2/Wade.bytes", mp = "Assets/YunJing/Generated/A2/Mat/fx_water.mat"; AssetDatabase.ImportAsset(wp); var wm = AssetDatabase.LoadAssetAtPath<Material>(mp); if (!wm) AssetDatabase.CreateAsset(wm = new Material(Shader.Find("YunJing/WaterFx")), mp); var hw = new GameObject("WaterLevel").AddComponent<HeroineWater>(); hw.data = AssetDatabase.LoadAssetAtPath<TextAsset>(wp); hw.mat = wm; Debug.Log("HERO_A12 water " + (hw.data ? hw.data.bytes.Length : 0)); }
            cad.antialiasing = UnityEngine.Rendering.Universal.AntialiasingMode.TemporalAntiAliasing; cg.AddComponent<AudioListener>(); BakeCamGrid(r1, new Vector3(-13, Ground(new Vector3(-13, 0, -20), 6), -20)); EditorSceneManager.SaveScene(scene, "Assets/YunJing/Generated/A2/A12_HeroineTrial.unity", true); Debug.Log("HERO_A12 done start " + start);
        }

        static void A1Capture(GameObject prefab)
        {
            var scene = EditorSceneManager.OpenScene(A1Scene, OpenSceneMode.Single);
            var root = GameObject.Find("A1_QingxiVillage").transform;
            Vector3 spawnXZ = new Vector3(-13, 0, -20);   // v2：從廣場西南往東走，背景是大樟樹和攤子
            int nc = 0; long triFull = 0, triUsed = 0;
            foreach (var mr in root.Find("Cells").GetComponentsInChildren<MeshRenderer>(true))
            {
                if (mr.name != "LOD0") continue;
                var cn = mr.transform.parent.name + " " + mr.transform.parent.parent.name;   // v2：樹冠、葉子、竹子不加碰撞（之前找地面打到樹冠，人跑到樹上）
                if (System.Text.RegularExpressions.Regex.IsMatch(cn, "Crown|Leaf|Leaves|Tree|TR\\d|Bamboo|Vine|Ivy|Grass|Fern|Flower|Shrub|Bush|Lantern|Flag|Banner|Bunting|Rope", System.Text.RegularExpressions.RegexOptions.IgnoreCase)) continue;
                var b = mr.bounds; var p = b.ClosestPoint(new Vector3(spawnXZ.x, b.center.y, spawnXZ.z));
                if (Vector2.Distance(new Vector2(p.x, p.z), new Vector2(spawnXZ.x, spawnXZ.z)) > 45) continue;
                if (mr.GetComponent<Collider>() == null && !System.Text.RegularExpressions.Regex.IsMatch(cn, "Strand|_veg_|_dry_|Corn|Chil|Herb|Garlic|Onion|Straw|Reed|Paper|Wisp|Smoke|Twig|Seed|Petal|Moss|Weed|Rice|Wheat|Bean", System.Text.RegularExpressions.RegexOptions.IgnoreCase))
                {   // 碰撞用最簡化的那一階（地面除外）：精細模型的碰撞會把 CPU 吃滿
                    var cm = mr.GetComponent<MeshFilter>().sharedMesh; long full = cm.GetIndexCount(0) / 3; if (full > 1500 && !System.Text.RegularExpressions.Regex.IsMatch(cn, "Pave|Ground|Terrain|Road|Step|Stair|Floor|Soil|Bank|Bridge", System.Text.RegularExpressions.RegexOptions.IgnoreCase))
                        foreach (Transform sib in mr.transform.parent) { var f2 = sib.GetComponent<MeshFilter>(); if (sib.name.StartsWith("LOD") && f2 && f2.sharedMesh && f2.sharedMesh.GetIndexCount(0) > 90 && f2.sharedMesh.GetIndexCount(0) < cm.GetIndexCount(0)) cm = f2.sharedMesh; }
                    mr.gameObject.AddComponent<MeshCollider>().sharedMesh = cm; nc++; triFull += full; triUsed += cm.GetIndexCount(0) / 3; if (full > 40000) Debug.Log($"HERO_COL big {cn} {full} -> {cm.GetIndexCount(0) / 3}");
                }
            }
            Physics.SyncTransforms();
            float Ground(Vector3 xz, float fromY = 80) => Physics.Raycast(new Vector3(xz.x, fromY, xz.z), Vector3.down, out var hit, 200) ? hit.point.y : 0;
            var start = new Vector3(spawnXZ.x, Ground(spawnXZ), spawnXZ.z);
            Debug.Log($"HERO_A1 coltris {triFull} -> {triUsed} colliders={nc} ground={start.y:F2}");

            var camSrc = root.Find("Cameras/Cam_P1");
            var camGo = camSrc != null ? Object.Instantiate(camSrc.gameObject) : new GameObject("PlayerCam", typeof(Camera));
            camGo.name = "PlayerCam"; camGo.tag = "MainCamera"; camGo.SetActive(true); camGo.transform.SetParent(null);
            foreach (Transform c in root.Find("Cameras")) c.gameObject.SetActive(false);
            var cam = camGo.GetComponent<Camera>(); cam.fieldOfView = 50; var cad = camGo.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>(); if (cad) cad.antialiasing = UnityEngine.Rendering.Universal.AntialiasingMode.None;   // 批次拍照用 MSAA；存場景前改回 TAA
            var r = Spawn(prefab, start, 90);

            // 走：往北（大樟樹）走 4 秒，鏡頭跟在後面
            float ws = Spd("Walk"), rs = Spd("Run"); r.anim.SetFloat("Speed", ws); int f = 0; Vector3 pos = start;
            for (float t = 0; t < 4f; t += Dt, f++)
            {
                pos += Vector3.right * ws * Dt; pos.y = Ground(pos, pos.y + 1.5f); r.go.transform.position = pos;
                Tick(r, Dt, false);
                if (f % 3 == 0) { Look(cam, pos + Vector3.up * 1.35f, 240, 4.0f, .6f); Shot(cam, $"a1_walk_{f:000}", 1280, 720); }
            }
            // 跑 2 秒
            r.anim.SetFloat("Speed", rs);
            for (float t = 0; t < 2f; t += Dt, f++)
            {
                pos += Vector3.right * rs * Dt; pos.y = Ground(pos, pos.y + 1.5f); r.go.transform.position = pos;
                Tick(r, Dt, false);
                if (f % 3 == 0) { Look(cam, pos + Vector3.up * 1.0f, 150, 3.8f, .3f); Shot(cam, $"a1_run_{f:000}", 1280, 720); }
            }
            // 六段普攻，鏡頭在斜前方
            var target = MakeTarget(); { var tp = start + Vector3.left * 3.2f; tp.y = Ground(tp, start.y + 1.5f); target.transform.position = tp; HeroineTarget.All.Clear(); HeroineTarget.All.Add(target); }
            r.go.transform.position = start + Vector3.left * 7f;
            Combo(r, cam, 6.9f, "a1_combo", 1, 1280, 720, p => Look(cam, p + Vector3.up * .95f, 30, 4.3f, .45f), p => Ground(p, p.y + 1.5f), 1f / 60f); pos = r.go.transform.position;
            target.gameObject.SetActive(false);   // 近照不要被靶子擋住
            // 近照
            r.anim.SetFloat("Speed", 0); r.anim.Play("Locomotion", 0, 0); for (int i = 0; i < 30; i++) Tick(r, Dt, false);
            foreach (var v in new[] { ("front", 0f), ("q", 40f), ("back", 180f) }) { Look(cam, pos + Vector3.up * 1.0f, v.Item2 + 90, 3.2f, .3f); Shot(cam, $"a1_still_{v.Item1}", 1280, 720); }

            { var hdT = Find(r.go.transform, "Head"); float fv = cam.fieldOfView; cam.fieldOfView = 22; foreach (var v in new[] { ("a", 90f), ("b", 130f), ("c", 270f) }) { Look(cam, hdT.position + Vector3.up * .02f, v.Item2, 1.9f, .05f); Shot(cam, $"a1_face_{v.Item1}", 2560, 2560); } cam.fieldOfView = fv; }
            // 存成另一個場景（A1 村子原檔不動），放可以操作的主角
            r.go.transform.position = start; r.go.transform.rotation = Quaternion.Euler(0, 90, 0);
            { var tp = start + new Vector3(4f, 0, .6f); tp.y = Ground(tp, start.y + 1.5f); target.transform.SetPositionAndRotation(tp, Quaternion.identity); } target.gameObject.SetActive(true);   // 開場靶子在她正前方
            if (cad) cad.antialiasing = UnityEngine.Rendering.Universal.AntialiasingMode.TemporalAntiAliasing;
            if (!camGo.GetComponent<AudioListener>()) camGo.AddComponent<AudioListener>(); BakeCamGrid(root, start);
            EditorSceneManager.SaveScene(scene, TrialScene, true);
            Debug.Log("HERO_A1 done -> " + TrialScene);
        }
    }
}
