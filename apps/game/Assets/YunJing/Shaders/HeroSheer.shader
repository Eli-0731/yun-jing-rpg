// 12/25 薄紗：真的半透明，斜看比較密；先畫背面再畫正面。
// 12/24 主角專用：柔光（陰影帶膚色、不死黑）、頭髮順著髮絲的光澤、金屬反天光；調色跟村子一樣用 AgX
Shader "YunJing/HeroSheer"
{
    Properties
    {
        _MainTex ("Albedo", 2D) = "white" {}
        _Tint ("Tint", Color) = (1,1,1,1)
        [Normal] _BumpMap ("Normal", 2D) = "bump" {}
        _BumpScale ("Normal strength", Range(0,2)) = 1
        _MS ("Metal (R) smoothness (A)", 2D) = "black" {}
        _Metal ("Metal on", Range(0,1)) = 0
        _Smooth ("Smoothness", Range(0,1)) = .3
        _Spec ("Specular", Range(0,1)) = .15
        _HairDark ("Dark pixels are hair", Range(0,1)) = 0
        _HairSpec ("Hair sheen", Range(0,1)) = .3
        _HairTight ("Narrow broken hair sheen", Range(0,1)) = 0
        _HairWide ("Hair soft sheen (real strands)", Range(0,1)) = 0
        _ShadowTint ("Shadow colour", Color) = (.62,.56,.62,1)
        _ShadowRecv ("Received shadow", Range(0,1)) = .7
        _Amb ("Ambient", Float) = 1
        _Rim ("Rim light", Range(0,1)) = .12
        _Exp ("Exposure (stops)", Float) = .15
        _Con ("Contrast", Float) = 1.12
        _True ("Keep painted skin colour", Range(0,1)) = 0
        _EyeOn ("Alpha is eye mask", Range(0,1)) = 0
        _Push ("Draw behind by (m)", Float) = 0
        _Emi ("Self light of blue parts", Range(0,2)) = 0
        _Dens ("Cloth density", Range(0,2)) = 1
        _Thru ("Light through", Range(0,1)) = .5
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Transparent-300" "RenderPipeline"="UniversalPipeline" }
        Cull Off
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _MainTex_ST; half4 _Tint, _ShadowTint; half _BumpScale, _Metal, _Smooth, _Spec, _HairDark, _HairSpec, _ShadowRecv, _Amb, _Rim, _Exp, _Con, _Emi, _True, _EyeOn; float _Push, _HairTight, _HairWide; half _Dens, _Thru;
        CBUFFER_END
        // 襯裙：深度往後推幾公分，外裙永遠蓋在上面，只有裂縫看得到它
        float4 HeroClip(float3 ws) { float4 c = TransformWorldToHClip(ws); if (_Push > 0) { float4 q = TransformWorldToHClip(ws - normalize(GetWorldSpaceViewDir(ws)) * _Push); c.z = q.z / q.w * c.w; } return c; }
        ENDHLSL
        Pass
        {
            Name "Back" Tags { "LightMode"="SRPDefaultUnlit" } Blend SrcAlpha OneMinusSrcAlpha, One OneMinusSrcAlpha ZWrite Off Cull Front
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex); TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap); TEXTURE2D(_MS); SAMPLER(sampler_MS);
            struct A { float4 p : POSITION; float3 n : NORMAL; float4 t : TANGENT; float2 uv : TEXCOORD0; };
            struct V { float4 cs : SV_POSITION; float2 uv : TEXCOORD0; float3 ws : TEXCOORD1; float3 n : TEXCOORD2; float4 t : TEXCOORD3; float fog : TEXCOORD4; };
            V vert(A i)
            {
                V o; o.ws = TransformObjectToWorld(i.p.xyz); o.cs = HeroClip(o.ws); o.uv = i.uv; o.n = TransformObjectToWorldNormal(i.n);
                o.t = float4(TransformObjectToWorldDir(i.t.xyz), i.t.w); o.fog = ComputeFogFactor(o.cs.z); return o;
            }
            half3 AgX(half3 c)
            {
                const float3x3 inM = float3x3(0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336, 0.0792237451477643, 0.0791661274605434, 0.879142973793104);
                const float3x3 outM = float3x3(1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241, -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
                float3 v = mul(max(c, 1e-10), inM); v = clamp(log2(v), -12.47393, 4.026069); v = (v + 12.47393) / 16.49999;
                float3 x2 = v * v, x4 = x2 * x2; v = 15.5 * x4 * x2 - 40.14 * x4 * v + 31.96 * x4 - 6.868 * x2 * v + 0.4298 * x2 + 0.1191 * v - 0.00232;
                return pow(saturate(mul(v, outM)), 2.2);
            }
            half4 frag(V i, bool front : SV_IsFrontFace) : SV_Target
            {
                half4 tx = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv); half3 al = tx.rgb * _Tint.rgb, al0 = al; half eye = (1 - tx.a) * _EyeOn;
                half hl = dot(al, half3(.2126,.7152,.0722)), hair = _HairDark * (1 - smoothstep(.02, .07, hl));
                al = lerp(al, lerp(hl.xxx, al, lerp(.35, 1, _HairTight)) * 1.05, hair);
                half skinK = saturate((al.r - al.b) * 5) * saturate(hl * 4) * saturate(1 - _Metal);
                float3 N = dot(i.n, i.n) > 1e-10 ? normalize(i.n) : float3(0,1,0);
                half3 tn = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv), _BumpScale);
                float3 T = dot(i.t.xyz, i.t.xyz) > 1e-8 ? normalize(i.t.xyz) : float3(0,0,0), B = cross(N, T) * (i.t.w < 0 ? -1 : 1);
                float3 n = normalize(tn.x * T + tn.y * B + tn.z * N + 1e-6) * (front ? 1 : -1);
                float3 v = normalize(GetWorldSpaceViewDir(i.ws));
                if (dot(n, v) < 0 && dot(N * (front ? 1 : -1), v) > 0) n = normalize(n - dot(n, v) * v);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws));
                half ao = 1;
                #if defined(_SCREEN_SPACE_OCCLUSION)
                    ao = lerp(1, GetScreenSpaceAmbientOcclusion(GetNormalizedScreenSpaceUV(i.cs)).indirectAmbientOcclusion, .3);
                #endif
                half ndl = dot(n, sun.direction), s = smoothstep(-.35, .75, ndl) * lerp(1, sun.shadowAttenuation, _ShadowRecv);
                half3 sunC = min(sun.color, 2.2);
                half3 key = sunC * lerp(lerp(half3(.62,.64,.74), _ShadowTint.rgb, skinK) * .34, 1, s) * .62;
                s = max(s, _Thru * smoothstep(-.2, .8, -ndl)); key = sunC * lerp(half3(.62,.64,.74) * .34, 1, s) * .62;   // 背光也透亮
                half3 amb = max(SampleSH(n), SampleSH(float3(0,1,0)) * .45) * _Amb * ao;
                float3 h = normalize(sun.direction + v); half sm = _Smooth;
                half4 ms = SAMPLE_TEXTURE2D(_MS, sampler_MS, i.uv); half met = _Metal * lerp(.35, 1, ms.r); sm = lerp(sm, max(ms.a, .55), _Metal);
                half3 col = al * (key + amb) * (1 - .55 * met);
                half sp = pow(saturate(dot(n, h)), exp2(3 + 6 * sm)) * _Spec * (1 - hair);
                col += sunC * sp * s;
                // 頭髮：沿髮絲方向（大致往下）的光環
                float3 up = float3(0,1,0), ht = normalize(up - n * dot(up, n) + 1e-4); half th = dot(normalize(ht + n * .12), h); half hs = pow(saturate(sqrt(saturate(1 - th * th))), lerp(90, 260, _HairTight)); hs *= lerp(1, saturate(hl * 45 + .1), _HairTight);   // 長髮片：反光窄一點，照髮絲明暗斷開
                col += hair * _HairSpec * half3(.22,.235,.27) * hs * (.35 + .65 * s) * sunC;
                // 12/25 高精度髮絲：真的幾何起伏接住一圈柔光＋天光，髮絲才分得開
                half sn = sqrt(saturate(1 - th * th)); float3 hv = normalize(up + v); half tv = dot(normalize(ht + n * .30), hv);
                half cre = saturate(dot(n, v)); col += hair * _HairWide * half3(1.0,.93,.88) * ((pow(saturate(sn), 22) * .16 * s * sunC) + amb * pow(saturate(sqrt(saturate(1 - tv * tv))), 9) * .16) * cre * cre;
                // 金屬：反射天空／地面
                float3 r = reflect(-v, n); half fr = .55 + .45 * pow(1 - saturate(dot(n, v)), 4);
                half3 sky = lerp(half3(.16,.17,.19), half3(.80,.90,1.05), smoothstep(-.25, .55, r.y)); half3 f0 = lerp(half3(.5,.5,.5), saturate(al * 1.25 + .08), .75);
                col += met * f0 * (sky * fr + sunC * pow(saturate(dot(n, h)), 90) * 1.6 * s);
                half blue = saturate((al.b - al.r) * 3); col += al * blue * _Emi;
                col += _Rim * pow(1 - saturate(dot(n, v)), 4) * (.4 + .6 * s) * half3(.8,.9,1) * (1 - .6 * hair);
                col = MixFog(max(col, 0), i.fog);
                col *= exp2(_Exp); col = .18 * pow(max(col, 1e-5) / .18, _Con);
                half3 o = AgX(col); const half3 W = half3(.2126,.7152,.0722);
                // 調色會把膚色沖灰：亮度照光線，色相照原畫；眼睛直接用原畫的顏色，只跟著明暗
                o = lerp(o, al0 * min(dot(o, W) / max(dot(al0, W), .02), 1.15), _True * skinK * (1 - hair));
                o = lerp(o, al0 * lerp(.78, 1.0, s), eye);
                half fr2 = pow(1 - saturate(abs(dot(n, v))), 2.2); half a = saturate(tx.a * _Dens); a = saturate(a + (1 - a) * fr2 * .38);
                return half4(o, a);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ForwardLit" Tags { "LightMode"="UniversalForward" } Blend SrcAlpha OneMinusSrcAlpha, One OneMinusSrcAlpha ZWrite Off Cull Back
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex); TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap); TEXTURE2D(_MS); SAMPLER(sampler_MS);
            struct A { float4 p : POSITION; float3 n : NORMAL; float4 t : TANGENT; float2 uv : TEXCOORD0; };
            struct V { float4 cs : SV_POSITION; float2 uv : TEXCOORD0; float3 ws : TEXCOORD1; float3 n : TEXCOORD2; float4 t : TEXCOORD3; float fog : TEXCOORD4; };
            V vert(A i)
            {
                V o; o.ws = TransformObjectToWorld(i.p.xyz); o.cs = HeroClip(o.ws); o.uv = i.uv; o.n = TransformObjectToWorldNormal(i.n);
                o.t = float4(TransformObjectToWorldDir(i.t.xyz), i.t.w); o.fog = ComputeFogFactor(o.cs.z); return o;
            }
            half3 AgX(half3 c)
            {
                const float3x3 inM = float3x3(0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336, 0.0792237451477643, 0.0791661274605434, 0.879142973793104);
                const float3x3 outM = float3x3(1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241, -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
                float3 v = mul(max(c, 1e-10), inM); v = clamp(log2(v), -12.47393, 4.026069); v = (v + 12.47393) / 16.49999;
                float3 x2 = v * v, x4 = x2 * x2; v = 15.5 * x4 * x2 - 40.14 * x4 * v + 31.96 * x4 - 6.868 * x2 * v + 0.4298 * x2 + 0.1191 * v - 0.00232;
                return pow(saturate(mul(v, outM)), 2.2);
            }
            half4 frag(V i, bool front : SV_IsFrontFace) : SV_Target
            {
                half4 tx = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv); half3 al = tx.rgb * _Tint.rgb, al0 = al; half eye = (1 - tx.a) * _EyeOn;
                half hl = dot(al, half3(.2126,.7152,.0722)), hair = _HairDark * (1 - smoothstep(.02, .07, hl));
                al = lerp(al, lerp(hl.xxx, al, lerp(.35, 1, _HairTight)) * 1.05, hair);
                half skinK = saturate((al.r - al.b) * 5) * saturate(hl * 4) * saturate(1 - _Metal);
                float3 N = dot(i.n, i.n) > 1e-10 ? normalize(i.n) : float3(0,1,0);
                half3 tn = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv), _BumpScale);
                float3 T = dot(i.t.xyz, i.t.xyz) > 1e-8 ? normalize(i.t.xyz) : float3(0,0,0), B = cross(N, T) * (i.t.w < 0 ? -1 : 1);
                float3 n = normalize(tn.x * T + tn.y * B + tn.z * N + 1e-6) * (front ? 1 : -1);
                float3 v = normalize(GetWorldSpaceViewDir(i.ws));
                if (dot(n, v) < 0 && dot(N * (front ? 1 : -1), v) > 0) n = normalize(n - dot(n, v) * v);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws));
                half ao = 1;
                #if defined(_SCREEN_SPACE_OCCLUSION)
                    ao = lerp(1, GetScreenSpaceAmbientOcclusion(GetNormalizedScreenSpaceUV(i.cs)).indirectAmbientOcclusion, .3);
                #endif
                half ndl = dot(n, sun.direction), s = smoothstep(-.35, .75, ndl) * lerp(1, sun.shadowAttenuation, _ShadowRecv);
                half3 sunC = min(sun.color, 2.2);
                half3 key = sunC * lerp(lerp(half3(.62,.64,.74), _ShadowTint.rgb, skinK) * .34, 1, s) * .62;
                s = max(s, _Thru * smoothstep(-.2, .8, -ndl)); key = sunC * lerp(half3(.62,.64,.74) * .34, 1, s) * .62;   // 背光也透亮
                half3 amb = max(SampleSH(n), SampleSH(float3(0,1,0)) * .45) * _Amb * ao;
                float3 h = normalize(sun.direction + v); half sm = _Smooth;
                half4 ms = SAMPLE_TEXTURE2D(_MS, sampler_MS, i.uv); half met = _Metal * lerp(.35, 1, ms.r); sm = lerp(sm, max(ms.a, .55), _Metal);
                half3 col = al * (key + amb) * (1 - .55 * met);
                half sp = pow(saturate(dot(n, h)), exp2(3 + 6 * sm)) * _Spec * (1 - hair);
                col += sunC * sp * s;
                // 頭髮：沿髮絲方向（大致往下）的光環
                float3 up = float3(0,1,0), ht = normalize(up - n * dot(up, n) + 1e-4); half th = dot(normalize(ht + n * .12), h); half hs = pow(saturate(sqrt(saturate(1 - th * th))), lerp(90, 260, _HairTight)); hs *= lerp(1, saturate(hl * 45 + .1), _HairTight);   // 長髮片：反光窄一點，照髮絲明暗斷開
                col += hair * _HairSpec * half3(.22,.235,.27) * hs * (.35 + .65 * s) * sunC;
                // 12/25 高精度髮絲：真的幾何起伏接住一圈柔光＋天光，髮絲才分得開
                half sn = sqrt(saturate(1 - th * th)); float3 hv = normalize(up + v); half tv = dot(normalize(ht + n * .30), hv);
                half cre = saturate(dot(n, v)); col += hair * _HairWide * half3(1.0,.93,.88) * ((pow(saturate(sn), 22) * .16 * s * sunC) + amb * pow(saturate(sqrt(saturate(1 - tv * tv))), 9) * .16) * cre * cre;
                // 金屬：反射天空／地面
                float3 r = reflect(-v, n); half fr = .55 + .45 * pow(1 - saturate(dot(n, v)), 4);
                half3 sky = lerp(half3(.16,.17,.19), half3(.80,.90,1.05), smoothstep(-.25, .55, r.y)); half3 f0 = lerp(half3(.5,.5,.5), saturate(al * 1.25 + .08), .75);
                col += met * f0 * (sky * fr + sunC * pow(saturate(dot(n, h)), 90) * 1.6 * s);
                half blue = saturate((al.b - al.r) * 3); col += al * blue * _Emi;
                col += _Rim * pow(1 - saturate(dot(n, v)), 4) * (.4 + .6 * s) * half3(.8,.9,1) * (1 - .6 * hair);
                col = MixFog(max(col, 0), i.fog);
                col *= exp2(_Exp); col = .18 * pow(max(col, 1e-5) / .18, _Con);
                half3 o = AgX(col); const half3 W = half3(.2126,.7152,.0722);
                // 調色會把膚色沖灰：亮度照光線，色相照原畫；眼睛直接用原畫的顏色，只跟著明暗
                o = lerp(o, al0 * min(dot(o, W) / max(dot(al0, W), .02), 1.15), _True * skinK * (1 - hair));
                o = lerp(o, al0 * lerp(.78, 1.0, s), eye);
                half fr2 = pow(1 - saturate(abs(dot(n, v))), 2.2); half a = saturate(tx.a * _Dens); a = saturate(a + (1 - a) * fr2 * .38);
                return half4(o, a);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster" Tags { "LightMode"="ShadowCaster" } ZWrite On ColorMask 0
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection;
            float4 vert(float4 p : POSITION, float3 n : NORMAL) : SV_POSITION
            {
                float4 c = TransformWorldToHClip(ApplyShadowBias(TransformObjectToWorld(p.xyz), TransformObjectToWorldNormal(n), _LightDirection));
                #if UNITY_REVERSED_Z
                    c.z = min(c.z, UNITY_NEAR_CLIP_VALUE);
                #else
                    c.z = max(c.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                return c;
            }
            half4 frag() : SV_Target { return 0; }
            ENDHLSL
        }
    }
    FallBack Off
}
