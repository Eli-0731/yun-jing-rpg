// A1 青溪村（12/18，複製自 D2VertexColour，加 _CUT 葉片透明裁切）。原註解：D2 古樹神木（Claude Code, 11/26）：Blender 把每個模型材質的底色烘進頂點色，這個 shader 直接拿頂點色當底色。
// 主光＋陰影、環境光（SH）、URP 霧；雙面（葉子、蕨）；支援 GPU instancing（蕨、草、石頭重複擺幾萬份）。
Shader "YunJing/A1Lit"
{
    Properties
    {
        _Tint ("Tint", Color) = (1, 1, 1, 1)
        _Wrap ("Light wrap (leaves)", Range(0, 1)) = 0.25
        _Smooth ("Smoothness", Range(0, 1)) = 0.15
        [Toggle(_CUT)] _Cut ("Alpha cut-out (leaf cards; albedo alpha)", Float) = 0
        _Cutoff ("Cut-out threshold", Range(0, 1)) = 0.5
        [Toggle(_HERO)] _Hero ("Hero (albedo + normal maps, no vertex colour)", Float) = 0
        _MainTex ("Albedo", 2D) = "white" {}
        [Normal] _BumpMap ("Normal", 2D) = "bump" {}
        _BumpScale ("Normal strength", Range(0, 2)) = 1
        [Toggle(_TRI)] _Tri ("Triplanar bark (god tree, like Blender box projection)", Float) = 0
        _TriScale ("Box projection scale (object space)", Vector) = (0.357, 0.357, 0.222, 0)
        _TriBlend ("Box blend", Range(0, 1)) = 0.35
        _BarkMean ("Bark texture mean (linear)", Vector) = (0.2, 0.15, 0.1, 0)
        _BarkLift ("Bark lift luminance", Float) = 0.3
        _Dbg ("Debug view", Float) = 0
        _TriRow0 ("Unity world -> object row 0", Vector) = (1, 0, 0, 0)
        _TriRow1 ("Unity world -> object row 1", Vector) = (0, 0, 1, 0)
        _TriRow2 ("Unity world -> object row 2", Vector) = (0, 1, 0, 0)
        [Toggle(_TILE)] _Tile ("Tiled bark on own UV (V6 arch)", Float) = 0
        _ZOffF ("Depth offset factor (trial overlays)", Float) = 0
        _ZOffU ("Depth offset units (trial overlays)", Float) = 0
        [Toggle(_SCAN)] _Scan ("Box-projected scan (stone, planks, cap tile)", Float) = 0
        _ScanScale ("Scan scale (1/m)", Float) = .625
        _ScanTile ("Scan is roof tile", Float) = 0
        _ObjSpace ("Use object space instead of mesh UVs", Float) = 0
        _RockK ("Rock kind (1 plain, 2 bank) + moss*4", Float) = 0
        _VMul ("Multiply by vertex tint (original-texture objects)", Float) = 0
        _RockHi ("Rock light colour (linear)", Vector) = (.24,.2,.15,1)
        [Toggle(_EARTH)] _Earth ("Procedural ground / dirt road", Float) = 0
        [Toggle(_FIBRE)] _Fibre ("Procedural wood grain / thatch", Float) = 0
        [Toggle(_ROOF)] _Roof ("Procedural roof tile (Blender QX_OldTile recipe)", Float) = 0
        [Toggle(_WALL)] _Wall ("Procedural plaster wall (Blender H*_Plaster recipe)", Float) = 0
        [Toggle(_PAVE)] _Pave ("Procedural paving (Blender PZ_Flag2 recipe)", Float) = 0
        _AOStr ("Baked AO strength", Range(0, 1)) = 1
        _VegAO ("Vertex alpha = sky visibility (crown)", Float) = 0
        _GroundSat ("Up-facing surface saturation", Float) = 1
        _AOGain ("Sky visibility gain", Float) = 6
        _Wet ("Puddle reflection strength", Range(0, 2)) = 1
        // 11/28 D2 調色（Unity 專案沒開後製；改全隊的渲染設定要先問 → 先在 D2 自己的 shader 做）；_Grade = 0 回到沒調色
        _Grade ("D2 grade on", Float) = 1
        _GExp ("Grade exposure (stops)", Float) = 0.25
        _GCon ("Grade contrast", Float) = 1.15
        _GSat ("Grade saturation", Float) = 1.05
        _GWarm ("Grade warmth", Float) = 0.03
        _GAgx ("Grade AgX tonemap", Float) = 0
        _GTint ("Grade white balance", Vector) = (1,1,1,1)
        _HAO ("Height AO on", Float) = 0
        _AmbMul ("Sky light multiplier", Float) = 1
        _Trans ("Leaf back-light translucency", Float) = 0
        _HAOTop ("Height AO top (object m)", Float) = 8
        _HAOMin ("Height AO at ground", Float) = .3
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }
        Cull Off

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Offset [_ZOffF], [_ZOffU]
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile_local _ _A1BUF
            #pragma multi_compile_local_fragment _ _CAMFADE
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #pragma shader_feature_local _HERO
            #pragma shader_feature_local _CUT
            #pragma shader_feature_local _TRI
            #pragma shader_feature_local _TILE
            #pragma shader_feature_local _SCATTER
            #pragma shader_feature_local _PAVE
            #pragma shader_feature_local _WALL
            #pragma shader_feature_local _ROOF
            #pragma shader_feature_local _SCAN
            #pragma shader_feature_local _FIBRE
            #pragma shader_feature_local _EARTH
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "A1Inst.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "A1Pave.hlsl"
            #include "A1Wall.hlsl"
            #include "A1Roof.hlsl"
            #include "A1Scan.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Tint; half _Wrap; half _Smooth; half _BumpScale; float4 _MainTex_ST; float4 _TriScale; half _TriBlend; float4 _BarkMean; half _BarkLift; float4 _TriRow0; float4 _TriRow1; float4 _TriRow2; float _Dbg; half _AOStr; half _Wet; half _Grade; half _GExp; half _GCon; half _GSat; half _GWarm; half _Cutoff; half _GAgx; half _VegAO; half _AOGain; float4 _GTint; half _HAO; half _HAOTop; half _HAOMin; half _AmbMul; half _Trans; half _GroundSat; float _ScanScale; half _ScanTile; half _ObjSpace; half _RockK; float4 _RockHi; half _VMul;
            CBUFFER_END
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);

            #if defined(_SCATTER) && defined(UNITY_INSTANCING_ENABLED)
            UNITY_INSTANCING_BUFFER_START(A1Inst) UNITY_DEFINE_INSTANCED_PROP(float4, _InstTint) UNITY_INSTANCING_BUFFER_END(A1Inst)   // 12/20 地上撒的東西：每一個的顏色深淺
            #endif
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float4 tangentOS : TANGENT; float2 uv : TEXCOORD0; float2 uv1 : TEXCOORD1; float2 uv2 : TEXCOORD2; float4 root : TEXCOORD3; float4 colour : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                half4 colour : TEXCOORD2;
                float fogCoord : TEXCOORD3;
                float2 uv : TEXCOORD4;
                float4 tangentWS : TEXCOORD5;
                float2 uv1 : TEXCOORD6;
                float2 uv2 : TEXCOORD7;
                float hOS : TEXCOORD8;
                #if defined(_A1BUF)
                float4 oP : TEXCOORD9;   // 物件座標 + 鏡像
                #endif
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            Varyings vert(Attributes v
                #if defined(_A1BUF)
                , uint a1id : SV_InstanceID
                #endif
                )
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(v); UNITY_TRANSFER_INSTANCE_ID(v, o);
                o.colour = v.colour;
                #if defined(_A1BUF)
                A1Setup(a1id); o.positionWS = A1Bury(A1ToWorld(v.positionOS.xyz), v.root); o.normalWS = A1NormalToWorld(v.normalOS);
                o.colour.rgb *= a1i.tint.rgb; o.oP = float4(v.positionOS.xyz, a1i.tint.w);
                #else
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                #endif
                o.positionCS = TransformWorldToHClip(o.positionWS);
                #if defined(_SCATTER) && defined(UNITY_INSTANCING_ENABLED)
                o.colour.rgb *= UNITY_ACCESS_INSTANCED_PROP(A1Inst, _InstTint).rgb;
                #endif
                o.uv = v.uv; o.uv1 = v.uv1; o.uv2 = v.uv2; o.hOS = v.positionOS.y;
                #if defined(_A1BUF)
                o.tangentWS = float4(A1DirToWorld(v.tangentOS.xyz), v.tangentOS.w * a1i.tint.w);
                #else
                o.tangentWS = float4(TransformObjectToWorldDir(v.tangentOS.xyz), v.tangentOS.w * GetOddNegativeScale());
                #endif
                o.fogCoord = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            // AgX（Blender 4+ 預設）近似：Benjamin Wrensch 多項式擬合；輸入線性 Rec.709，輸出線性（URP 之後再轉 sRGB）
            half3 A1AgX(half3 c)
            {
                const float3x3 inM = float3x3(0.842479062253094, 0.0423282422610123, 0.0423756549057051,
                                              0.0784335999999992, 0.878468636469772, 0.0784336,
                                              0.0792237451477643, 0.0791661274605434, 0.879142973793104);
                const float3x3 outM = float3x3(1.19687900512017, -0.0528968517574562, -0.0529716355144438,
                                               -0.0980208811401368, 1.15190312990417, -0.0980434501171241,
                                               -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
                float3 v = mul(max(c, 1e-10), inM);
                v = clamp(log2(v), -12.47393, 4.026069); v = (v + 12.47393) / 16.49999;
                float3 x2 = v * v, x4 = x2 * x2;
                v = 15.5 * x4 * x2 - 40.14 * x4 * v + 31.96 * x4 - 6.868 * x2 * v + 0.4298 * x2 + 0.1191 * v - 0.00232;
                v = mul(v, outM);
                return pow(saturate(v), 2.2);
            }

            half4 frag(Varyings i, bool front : SV_IsFrontFace) : SV_Target
            {
                // 11/28 v5：減面版有退化三角形 → 法線長度 0 → normalize 出 NaN（V1 神木遠景整團黑）→ 安全版
                float3 nWS = i.normalWS; nWS = dot(nWS, nWS) > 1e-12 ? nWS * rsqrt(dot(nWS, nWS)) : float3(0, 1, 0);
                UNITY_SETUP_INSTANCE_ID(i);
                #if defined(_CAMFADE) && defined(_A1BUF)
                A1CamFade(i.positionCS);
                #endif
                #if defined(_A1BUF)
                if (i.oP.w < 0) front = !front;
                #define A1_OBJPOS i.oP.xyz
                #else
                #define A1_OBJPOS TransformWorldToObject(i.positionWS)
                #endif
                half ao = 1, rough = 1;
                #if defined(_TRI) || defined(_TILE)
                    // 神木：跟 Blender 一樣用物件座標做盒投影（同一張掃描樹皮、同樣比例）。
                    // 頂點色 A = 樹皮換成平均色時的結果、uv/uv1 存 B = 樹皮換成黑色時的結果 → 顏色 = B + (A−B)·樹皮/平均
                    // Unity 世界 → 神木在 Blender 的物件空間（材質存不了矩陣 → 拆成三列向量）
                  #if defined(_TILE)
                    // V6 拱門：同一張樹皮用模型自己的 UV 鋪（Blender GodTreeBark 材質）
                    half3 bark = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).rgb;
                    half3 B0 = half3(i.uv1.x, i.uv1.y, i.uv2.x); ao = i.uv2.y;
                  #else
                    float3x3 R3 = float3x3(_TriRow0.xyz, _TriRow1.xyz, _TriRow2.xyz);
                    float3 p = (mul(R3, i.positionWS) + float3(_TriRow0.w, _TriRow1.w, _TriRow2.w)) * _TriScale.xyz;
                    float3 nObj = normalize(mul(R3, nWS));
                    float3 w = pow(abs(nObj), lerp(16, 2, _TriBlend)); w /= max(w.x + w.y + w.z, 1e-6);
                    float2 uvX = p.yz, uvY = p.xz, uvZ = p.xy;
                    half3 bark = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uvX).rgb * w.x
                               + SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uvY).rgb * w.y
                               + SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uvZ).rgb * w.z;
                    half3 B0 = half3(i.uv.x, i.uv.y, i.uv1.x); ao = i.uv1.y;
                  #endif
                    // 算式在線性空間（跟 Blender 一樣）；專案是 Gamma 色彩空間時貼圖取樣不會自動轉線性 → 自己轉，算完再轉回去
                    half3 A = SRGBToLinear(i.colour.rgb);
                    #if defined(UNITY_COLORSPACE_GAMMA)
                        bark = SRGBToLinear(bark);
                    #endif
                    half3 B = B0;
                    // 用亮度比（逐色比會把灰白的樹皮凸紋放大成藍白色）；色相留一半
                    half3 lw = half3(.2126, .7152, .0722);
                    half lr = min(dot(bark, lw) / max(dot(_BarkMean.rgb, lw), 1e-3), 3);
                    half3 hue = lerp(1, (bark / max(dot(bark, lw), 1e-3)) / (_BarkMean.rgb / max(dot(_BarkMean.rgb, lw), 1e-3)), .35);
                    half3 albedo = max(0, B + (A - B) * lr * hue) * _Tint.rgb;
                    #if defined(UNITY_COLORSPACE_GAMMA)
                        albedo = LinearToSRGB(albedo);
                    #endif
                    if (_Dbg > 0.5) return half4(_Dbg < 1.5 ? bark : _Dbg < 2.5 ? A : _Dbg < 3.5 ? B * 4 : half3(lr, lr, lr) / 3, 1);
                    half barkAmt = saturate(dot(A - B, half3(.2126, .7152, .0722)) / max(_BarkLift, 1e-3));
                  #if defined(_TILE)
                    half3 tn = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv), _BumpScale * barkAmt);
                    float3 nw = nWS;
                    // 11/28 v5：UV 退化的地方切線是 0 → normalize 出 NaN（V1 神木腳下一團黑／綠）→ 改用安全版
                    float3 tw = i.tangentWS.xyz; tw = dot(tw, tw) > 1e-8 ? tw * rsqrt(dot(tw, tw)) : float3(0, 0, 0);
                    float3 bw = cross(nw, tw) * (i.tangentWS.w < 0 ? -1 : 1);
                    float3 nn = tn.x * tw + tn.y * bw + tn.z * nw;
                    float3 n = (dot(nn, nn) > 1e-8 ? nn * rsqrt(dot(nn, nn)) : nw) * (front ? 1 : -1);
                  #else
                    // 樹皮法線（OpenGL）三向混合；長苔的地方淡掉
                    half3 tX = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uvX), _BumpScale);
                    half3 tY = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uvY), _BumpScale);
                    half3 tZ = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uvZ), _BumpScale);
                    tX = half3(tX.xy + nObj.yz, abs(tX.z) * nObj.x);
                    tY = half3(tY.xy + nObj.xz, abs(tY.z) * nObj.y);
                    tZ = half3(tZ.xy + nObj.xy, abs(tZ.z) * nObj.z);
                    float3 nb = normalize(tX.zxy * w.x + tY.xzy * w.y + tZ.xyz * w.z);
                    nb = normalize(lerp(nObj, nb, barkAmt));
                    float3 n = normalize(mul(nb, R3)) * (front ? 1 : -1);
                  #endif
                #elif defined(_SCAN)
                    half3 albedo; float3 n;
                    A1ScanSurface(_ObjSpace > .5 ? A1_OBJPOS.xzy : float3(i.uv.x, i.uv.y, i.uv1.x), _ObjSpace > .5 ? 0 : i.uv1.y, _ObjSpace > .5 ? half3(.9036, .9036, .9036) : i.colour.rgb, float3(i.positionWS.x, i.positionWS.z, i.positionWS.y), nWS * (front ? 1 : -1), i.positionWS, _ScanScale, _BumpScale, _ScanTile > .5, TEXTURE2D_ARGS(_MainTex, sampler_MainTex), TEXTURE2D_ARGS(_BumpMap, sampler_BumpMap), albedo, n);
                    albedo *= _Tint.rgb; rough = .88;
                #elif defined(_EARTH)
                    half3 albedo; float3 n;
                    A1EarthSurface(float3(i.positionWS.x, i.positionWS.z, i.positionWS.y), i.uv1.y, i.colour.rgb, nWS * (front ? 1 : -1), i.positionWS, TEXTURE2D_ARGS(_MainTex, sampler_MainTex), albedo, n);
                    albedo *= _Tint.rgb; rough = .95;
                #elif defined(_FIBRE)
                    half3 albedo; float3 n;
                    A1FibreSurface(float3(i.uv.x, i.uv.y, i.uv1.x), i.uv1.y, i.colour.rgb, nWS * (front ? 1 : -1), i.positionWS, albedo, n);
                    albedo *= _Tint.rgb; rough = .85;
                #elif defined(_ROOF)
                    // 12/22 屋瓦：Blender 配方即時算；瓦片座標 UV0.xy + UV1.x，每片隨機值 UV1.y
                    half3 albedo; float3 n;
                    A1RoofSurface(float3(i.uv.x, i.uv.y, i.uv1.x), i.uv1.y, float3(i.positionWS.x, i.positionWS.z, i.positionWS.y), nWS, i.positionWS, albedo, n, rough);
                    albedo *= _Tint.rgb; n *= (front ? 1 : -1);
                #elif defined(_WALL)
                    // 12/22 白牆：Blender 配方即時算，物件座標存在 UV0.xy + UV1.x
                    half3 albedo; A1WallSurface(float3(i.uv.x, i.uv.y, i.uv1.x), TEXTURE2D_ARGS(_MainTex, sampler_MainTex), albedo);
                    albedo *= _Tint.rgb; float3 n = nWS * (front ? 1 : -1); rough = .9;
                #elif defined(_PAVE)
                    // 12/22 石板路：Blender 配方即時算；Unity 世界 (x, y, z) → Blender (x, z, y)
                    half3 albedo; float3 n;
                    half3 pvc = sc_tint(i.colour.rgb);
                    float3 Wb = float3(i.positionWS.x, i.positionWS.z, i.positionWS.y);
                    if (_ObjSpace > .5) { float3 os = A1_OBJPOS; A1RockSurface(os.xzy, Wb, nWS * (front ? 1 : -1), i.positionWS, _RockHi.rgb, _RockK, albedo, n); n *= (front ? 1 : -1); }
                    else if (i.uv1.y > .5) { A1RockSurface(float3(i.uv.x, i.uv.y, i.uv1.x), Wb, nWS * (front ? 1 : -1), i.positionWS, pvc, i.uv1.y, albedo, n); n *= (front ? 1 : -1); }
                    else A1PaveSurface(Wb, nWS, nWS.y, pvc.r, pvc.g, albedo, n);
                    albedo *= _Tint.rgb; n *= (front ? 1 : -1); rough = .88;
                #elif defined(_HERO)
                    // 主角物件：Blender 烘的底色貼圖（sRGB 匯入，取樣已是線性）＋切線空間法線
                    half4 albAO = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
                    half3 albedo = albAO.rgb * _Tint.rgb; ao = albAO.a;
                    if (_VMul > .5) albedo *= sc_tint(i.colour.rgb);   // 12/23 衣服染色、葉片深淺存在頂點色
                    #if defined(_CUT)
                        clip(albAO.a - _Cutoff); ao = 1;
                    #endif   // alpha = Blender 烘的 AO（舊圖沒有 alpha → 1）
                    half3 tn = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv), _BumpScale);
                    float3 nw = nWS;
                    // 11/28 v5：UV 退化的地方切線是 0 → normalize 出 NaN（V1 神木腳下一團黑／綠）→ 改用安全版
                    float3 tw = i.tangentWS.xyz; tw = dot(tw, tw) > 1e-8 ? tw * rsqrt(dot(tw, tw)) : float3(0, 0, 0);
                    float3 bw = cross(nw, tw) * (i.tangentWS.w < 0 ? -1 : 1);
                    float3 nn = tn.x * tw + tn.y * bw + tn.z * nw;
                    float3 n = (dot(nn, nn) > 1e-8 ? nn * rsqrt(dot(nn, nn)) : nw) * (front ? 1 : -1);
                #else
                    half3 albedo = i.colour.rgb;   // Blender 匯出的頂點色是 sRGB
                    #if !defined(UNITY_COLORSPACE_GAMMA)
                        albedo = SRGBToLinear(albedo);
                    #endif
                    albedo *= _Tint.rgb;
                    rough = i.colour.a;   // alpha = Blender 的粗糙度（舊匯出沒有 → 1）
                    if (_VegAO > .5) { ao = lerp(.15, 1, saturate(i.colour.a * i.colour.a * _AOGain)); rough = 1; }   // 12/20 大樟樹：alpha = √天空可見度（Blender 樹冠裡面、下面被擋住天光 → 暗）
                    float3 n = nWS * (front ? 1 : -1);
                #endif
                // 12/21 地面、路面、石板：烘出來的顏色比 Blender 畫面鮮豔一倍（偏橘黃）→ 朝上的面降飽和；牆、屋頂斜面不動
                if (_GroundSat < .999) { half up = smoothstep(.9, .97, nWS.y); half lum = dot(albedo, half3(.2126, .7152, .0722)); albedo = lerp(albedo, lerp(lum.xxx, albedo, _GroundSat), up); }
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half ndl = saturate((dot(n, sun.direction) + _Wrap) / (1 + _Wrap));
                float3 v = normalize(GetWorldSpaceViewDir(i.positionWS));
                float3 h = normalize(sun.direction + v);
                half spec = pow(saturate(dot(n, h)), lerp(8, 128, _Smooth)) * _Smooth * 0.5;
                // 11/28 凹縫陰影：環境光整個乘 AO、直射光乘一半（Blender 有全域光照，凹處自然暗）
                ao = lerp(1, saturate(ao), _AOStr);
                if (_HAO > .5) ao *= lerp(_HAOMin, 1, pow(saturate(i.hOS / _HAOTop), .8));   // 12/20 竹林：Blender 裡竹子互相遮光，越下面越暗
                // 12/19 A1：螢幕空間 AO（URP SSAO 功能）— Blender 有全域光照，牆角、屋簷下、樹下自然暗；Unity 沒有就像貼紙
                half ssD = 1, ssI = 1;
                #if defined(_SCREEN_SPACE_OCCLUSION)
                    AmbientOcclusionFactor aof = GetScreenSpaceAmbientOcclusion(GetNormalizedScreenSpaceUV(i.positionCS));
                    ssD = aof.directAmbientOcclusion; ssI = aof.indirectAmbientOcclusion;
                #endif
                half3 lit = albedo * (sun.color * ndl * sun.shadowAttenuation * lerp(1, ao, .5) * ssD + SampleSH(n) * ao * ssI * _AmbMul) + sun.color * spec * sun.shadowAttenuation * ssD;
                #if defined(_ROOF)
                    lit += sun.color * (.05 * ndl * sun.shadowAttenuation * ssD);   // 12/23 受光瓦面反天光（Blender 遠屋瓦 126，原本只有 75）
                #endif
                // 12/21 葉子透光：太陽從葉子背後照 → 光穿過葉片變黃綠發亮（Blender 的葉子有透光，Unity 原本沒有）
                if (_Trans > 0)
                {
                    half back = saturate(dot(-n, sun.direction));
                    half look = pow(saturate(dot(-v, sun.direction)), 3);
                    lit += albedo * half3(1.05, 1.15, .55) * sun.color * _Trans * back * (.35 + .65 * look) * sun.shadowAttenuation * ssD;
                }
                // 11/28 積水、坑裡的水：粗糙度低的地方反射天空（陰天的天光色）＋太陽高光；Fresnel 讓斜看更亮
                half wet = saturate((.2 - rough) / .12) * _Wet;   // 11/28 v5b：.3 時路上整片灰 → 只留真正的水窪（Blender 水窪粗糙度很低）   // 11/28 v5：.55 太寬，整條路變鏡子 → 只有真的積水（粗糙度 < .3）
                if (wet > 0)
                {
                    float3 rv = reflect(-v, n);
                    half3 sky = lerp(unity_AmbientEquator.rgb * .5, unity_AmbientSky.rgb * 1.3, saturate(rv.y * 1.4 + .05));   // 11/28 v5b：森林裡水面大多倒映暗的樹，只有接近正上方才是天
                    half fr = .02 + .98 * pow(1 - saturate(dot(n, v)), 5);
                    half a2 = max(rough * rough, .002);
                    half nh = saturate(dot(n, h));
                    half dd = nh * nh * (a2 - 1) + 1;
                    half ggx = a2 / (PI * dd * dd) * .25;
                    // 11/28 v5b：濕的地方本身變暗、反射上限 60%
                    lit = lerp(lit * lerp(1, .45, wet), sky, min(fr * .9 + .1, .6) * wet) + sun.color * min(ggx, 30) * fr * sun.shadowAttenuation * wet;
                }
                // 11/28 v5：神木遠景減面版有少數像素算出 NaN（整團黑）→ 改用只有環境光的安全色，霧照樣蓋上
                if (any(isnan(lit)) || any(isinf(lit))) lit = max(0, albedo) * SampleSH(nWS);
                lit = max(lit, 0);
                half3 col = MixFog(lit, i.fogCoord);
                if (_Grade > .5)   // 11/28 對照 Blender AgX 中高對比：亮一點、對比強一點、微暖（線性空間、以 18% 灰為中心）
                {
                    col *= exp2(_GExp);
                    col = .18 * pow(max(col, 1e-5) / .18, _GCon);
                    half lum = dot(col, half3(.2126, .7152, .0722));
                    col = max(0, lerp(lum, col, _GSat)) * half3(1 + _GWarm, 1, 1 - _GWarm) * _GTint.rgb;   // 12/20 白平衡：Unity 比 Blender 偏綠偏藍
                    if (_GAgx > .5) col = A1AgX(col);    // 12/20：跟 Blender 一樣用 AgX 收亮部（白牆不再整片爆白，髒污看得到）
                    else col = col / (1 + max(0, col - .8) * .5);   // 亮部柔和收（避免天空、水面直接爆白）
                }
                { float dn = frac(52.9829189 * frac(dot(i.positionCS.xy + frac(_Time.y * 3.7) * 47, float2(.06711056, .00583715)))); col *= 1 + (dn - .5) * .036; }   // 12/26 遠山在霧裡一格一格：畫面緩衝區精度不夠，加一點雜訊打散
                return half4(col, 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ZWrite On ColorMask 0 Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile_local _ _A1BUF
            #pragma shader_feature_local _CUT
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "A1Inst.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection;
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; };
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            CBUFFER_START(UnityPerMaterial)
                half4 _Tint; half _Wrap; half _Smooth; half _BumpScale; float4 _MainTex_ST; float4 _TriScale; half _TriBlend; float4 _BarkMean; half _BarkLift; float4 _TriRow0; float4 _TriRow1; float4 _TriRow2; float _Dbg; half _AOStr; half _Wet; half _Grade; half _GExp; half _GCon; half _GSat; half _GWarm; half _Cutoff; half _GAgx; half _VegAO; half _AOGain; float4 _GTint; half _HAO; half _HAOTop; half _HAOMin; half _AmbMul; half _Trans; half _GroundSat; float _ScanScale; half _ScanTile; half _ObjSpace; half _RockK; float4 _RockHi; half _VMul;
            CBUFFER_END
            Varyings vert(Attributes v
                #if defined(_A1BUF)
                , uint a1id : SV_InstanceID
                #endif
                )
            {
                Varyings o; UNITY_SETUP_INSTANCE_ID(v); o.uv = v.uv;
                #if defined(_A1BUF)
                A1Setup(a1id); float3 ws = A1ToWorld(v.positionOS.xyz), n = A1NormalToWorld(v.normalOS);
                #else
                float3 ws = TransformObjectToWorld(v.positionOS.xyz);
                float3 n = TransformObjectToWorldNormal(v.normalOS);
                #endif
                o.positionCS = TransformWorldToHClip(ApplyShadowBias(ws, n, _LightDirection));
                #if UNITY_REVERSED_Z
                    o.positionCS.z = min(o.positionCS.z, UNITY_NEAR_CLIP_VALUE);
                #else
                    o.positionCS.z = max(o.positionCS.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                return o;
            }
            half4 frag(Varyings i) : SV_Target
            {
                #if defined(_CUT)
                    clip(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a - _Cutoff);
                #endif
                return 0;
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            Offset [_ZOffF], [_ZOffU]
            ZWrite On ColorMask R Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile_local _ _A1BUF
            #pragma multi_compile_local_fragment _ _CAMFADE
            #pragma shader_feature_local _CUT
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "A1Inst.hlsl"
            struct Attributes { float4 positionOS : POSITION; float2 uv : TEXCOORD0; float4 root : TEXCOORD3; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; };
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            CBUFFER_START(UnityPerMaterial)
                half4 _Tint; half _Wrap; half _Smooth; half _BumpScale; float4 _MainTex_ST; float4 _TriScale; half _TriBlend; float4 _BarkMean; half _BarkLift; float4 _TriRow0; float4 _TriRow1; float4 _TriRow2; float _Dbg; half _AOStr; half _Wet; half _Grade; half _GExp; half _GCon; half _GSat; half _GWarm; half _Cutoff; half _GAgx; half _VegAO; half _AOGain; float4 _GTint; half _HAO; half _HAOTop; half _HAOMin; half _AmbMul; half _Trans; half _GroundSat; float _ScanScale; half _ScanTile; half _ObjSpace; half _RockK; float4 _RockHi; half _VMul;
            CBUFFER_END
            Varyings vert(Attributes v
                #if defined(_A1BUF)
                , uint a1id : SV_InstanceID
                #endif
                )
            {
                Varyings o; UNITY_SETUP_INSTANCE_ID(v); o.uv = v.uv;
                #if defined(_A1BUF)
                A1Setup(a1id); o.positionCS = TransformWorldToHClip(A1Bury(A1ToWorld(v.positionOS.xyz), v.root));
                #else
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                #endif
                return o;
            }
            half4 frag(Varyings i) : SV_Target
            {
                #if defined(_CAMFADE) && defined(_A1BUF)
                A1CamFade(i.positionCS);
                #endif
                #if defined(_CUT)
                    clip(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a - _Cutoff);
                #endif
                return 0;
            }
            ENDHLSL
        }
    }
    FallBack Off
}
