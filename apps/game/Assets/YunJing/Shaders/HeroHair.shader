// 12/25 髮絲片：不透明主體＋柔邊兩層（_Soft），沿髮絲方向的雙層反光（Kajiya-Kay），貼圖 R 明暗、G 反光偏移、B 前後、A 透明
Shader "YunJing/HeroHair"
{
    Properties
    {
        _MainTex ("Strands", 2D) = "white" {}
        _Dark ("Root colour", Color) = (.0085,.0080,.0085,1)
        _Light ("Strand colour", Color) = (.105,.098,.098,1)
        _Spec1 ("Sharp sheen", Range(0,1)) = .075
        _Spec2 ("Wide sheen", Range(0,1)) = .022
        _Cut ("Cut", Range(0,1)) = .5
        [Toggle] _Soft ("Soft edge layer", Float) = 0
        _Exp ("Exposure (stops)", Float) = 0
        [Enum(Off,0,On,1)] _ZW ("ZWrite", Float) = 1
        [Enum(UnityEngine.Rendering.BlendMode)] _Src ("Src", Float) = 1
        [Enum(UnityEngine.Rendering.BlendMode)] _Dst ("Dst", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType"="TransparentCutout" "Queue"="Transparent-390" "RenderPipeline"="UniversalPipeline" }
        Cull Off
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _MainTex_ST, _MainTex_TexelSize; half4 _Dark, _Light; half _Spec1, _Spec2, _Cut, _Soft, _Exp, _ZW, _Src, _Dst;
        CBUFFER_END
        TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
        // 遠看 mipmap 會把細絲平均掉：依縮小倍率把透明度補回來
        half Cover(half a, float2 uv) { float2 dx = ddx(uv * _MainTex_TexelSize.zw), dy = ddy(uv * _MainTex_TexelSize.zw); float m = max(0, .5 * log2(max(dot(dx, dx), dot(dy, dy)) + 1e-6)); return saturate(a * (1 + m * .22)); }
        ENDHLSL
        Pass
        {
            Name "ForwardLit" Tags { "LightMode"="UniversalForward" } ZWrite [_ZW] Blend [_Src] [_Dst]
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            struct A { float4 p : POSITION; float3 n : NORMAL; float4 t : TANGENT; float2 uv : TEXCOORD0; float2 ao : TEXCOORD1; };
            struct V { float4 cs : SV_POSITION; float4 uv : TEXCOORD0; float3 ws : TEXCOORD1; float3 n : TEXCOORD2; float3 d : TEXCOORD3; float fog : TEXCOORD4; };
            V vert(A i)
            {
                V o; o.ws = TransformObjectToWorld(i.p.xyz); o.cs = TransformWorldToHClip(o.ws); o.uv = float4(i.uv, i.ao); o.n = TransformObjectToWorldNormal(i.n);
                float3 t = TransformObjectToWorldDir(i.t.xyz); o.d = cross(o.n, t) * i.t.w; o.fog = ComputeFogFactor(o.cs.z); return o;
            }
            half3 AgX(half3 c)
            {
                const float3x3 inM = float3x3(0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336, 0.0792237451477643, 0.0791661274605434, 0.879142973793104);
                const float3x3 outM = float3x3(1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241, -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
                float3 v = mul(max(c, 1e-10), inM); v = clamp(log2(v), -12.47393, 4.026069); v = (v + 12.47393) / 16.49999;
                float3 x2 = v * v, x4 = x2 * x2; v = 15.5 * x4 * x2 - 40.14 * x4 * v + 31.96 * x4 - 6.868 * x2 * v + 0.4298 * x2 + 0.1191 * v - 0.00232;
                return pow(saturate(mul(v, outM)), 2.2);
            }
            half Lobe(float3 d, float3 h, half e) { half c = dot(d, h); return smoothstep(-1, 0, c) * pow(saturate(sqrt(saturate(1 - c * c))), e); }
            half4 frag(V i) : SV_Target
            {
                half4 tx = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv.xy); half a = Cover(tx.a, i.uv.xy);
                if (_Soft > .5) { clip(a - .04); a = saturate(a * 1.15); } else clip(a - _Cut);
                float3 n = normalize(i.n), d = normalize(i.d), v = normalize(GetWorldSpaceViewDir(i.ws)); if (dot(n, v) < -.2) n = normalize(n - 1.3 * dot(n, v) * v);
                half sh = tx.r, ao = i.uv.z * lerp(.72, 1, tx.b), rnd = i.uv.w;
                half3 al = lerp(_Dark.rgb, _Light.rgb, saturate(pow(sh, 2.2) * 2.4)) * lerp(.85, 1.15, rnd);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws)); half3 sunC = min(sun.color, 2.2);
                half ndl = dot(n, sun.direction), s = smoothstep(-.45, .85, ndl) * lerp(1, sun.shadowAttenuation, .75);
                half3 amb = max(SampleSH(n), SampleSH(float3(0,1,0)) * .45);
                half3 col = al * (sunC * lerp(.34, .80, s) + amb * .9) * ao;
                float3 h = normalize(sun.direction + v); half sft = (tx.g - .5) * .34 + (rnd - .5) * .05;
                half s1 = Lobe(normalize(d + n * (sft - .10)), h, 170), s2 = Lobe(normalize(d + n * (sft + .14)), h, 26);
                half fr = saturate(ndl * 1.2 + .25) * lerp(.15, 1, s) * ao * ao;
                col += sunC * fr * (s1 * _Spec1 * half3(.92,.95,1.0) * smoothstep(.2, .75, sh) * 1.4 + s2 * _Spec2 * half3(.70,.68,.70) * (.4 + .8 * sh));
                // 天光：頭頂一圈很淡的柔亮
                half sk = Lobe(normalize(d + n * sft), normalize(float3(0,1,0) + v), 14); col += amb * sk * .030 * ao * smoothstep(.25, .8, tx.r) * (.4 + sh);
                col = MixFog(max(col, 0), i.fog); col *= exp2(_Exp); col = .18 * pow(max(col, 1e-5) / .18, 1.10);
                return half4(AgX(col), _Soft > .5 ? a : 1);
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
            struct V { float4 cs : SV_POSITION; float2 uv : TEXCOORD0; };
            V vert(float4 p : POSITION, float3 n : NORMAL, float2 uv : TEXCOORD0)
            {
                V o; float3 w = TransformObjectToWorld(p.xyz) - _LightDirection * .012; float4 c = TransformWorldToHClip(ApplyShadowBias(w, TransformObjectToWorldNormal(n), _LightDirection));
                #if UNITY_REVERSED_Z
                    c.z = min(c.z, UNITY_NEAR_CLIP_VALUE);
                #else
                    c.z = max(c.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                o.cs = c; o.uv = uv; return o;
            }
            half4 frag(V i) : SV_Target { clip(_Soft > .5 ? -1 : SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a - .4); return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            struct V { float4 cs : SV_POSITION; float2 uv : TEXCOORD0; };
            V vert(float4 p : POSITION, float2 uv : TEXCOORD0) { V o; o.cs = TransformObjectToHClip(p.xyz); o.uv = uv; return o; }
            half4 frag(V i) : SV_Target { clip(_Soft > .5 ? -1 : Cover(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a, i.uv) - _Cut); return 0; }
            ENDHLSL
        }
    }
    FallBack Off
}
