// A2 的水：照 Blender 的做法——越深越不透明（深青綠），表面倒映岸邊和天空；改自 A1Water
Shader "YunJing/A2Water"
{
    Properties { _Deep ("Deep", Vector) = (.005,.034,.040,1) _A0 ("Shallow opacity", Float) = .05 _A1 ("Deep opacity", Float) = .9 _D1 ("Depth for full", Float) = 1.5 _Flow ("Flow", Vector) = (0,0,1,0) _Speed ("Speed", Float) = .4 _Ripple ("Ripple", Float) = .12 _Freq ("Ripple size", Float) = 1 _Refract ("Refraction", Float) = .03 _ReflMul ("Reflection", Float) = 1 }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" } ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"
            #include "A2Common.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float4 _Deep, _Flow; float _A0, _A1, _D1, _Speed, _Ripple, _Freq, _Refract, _ReflMul;
            CBUFFER_END
            struct V { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float4 sp : TEXCOORD1; float fog : TEXCOORD2; };
            V vert(float4 p : POSITION) { V o; o.ws = TransformObjectToWorld(p.xyz); o.cs = TransformWorldToHClip(o.ws); o.sp = ComputeScreenPos(o.cs); o.fog = ComputeFogFactor(o.cs.z); return o; }
            float rip(float2 m, float2 f) { float t = _Time.y * _Speed; return a2n(m * 1.1 - f * t) * .55 + a2n(m * 2.9 + float2(t * .2, 0) - f * t * 1.9) * .30 + a2n(m * 7.3 - f * t * 3.1) * .15; }
            half4 frag(V i) : SV_Target
            {
                float2 f = normalize(_Flow.xz + 1e-4), m = i.ws.xz * _Freq; const float e = .06; float h = rip(m, f); float3 v = normalize(_WorldSpaceCameraPos - i.ws); float dist = length(_WorldSpaceCameraPos - i.ws); float rp = _Ripple / (1 + dist * .02);
                float3 n = normalize(float3(-(rip(m + float2(e, 0), f) - h) / e * rp, 1, -(rip(m + float2(0, e), f) - h) / e * rp)); float2 uv = i.sp.xy / i.sp.w; float se = i.sp.w;
                float d0 = LinearEyeDepth(SampleSceneDepth(uv), _ZBufferParams) - se; float2 ru = uv + n.xz * _Refract * saturate(d0); float d1 = LinearEyeDepth(SampleSceneDepth(ru), _ZBufferParams) - se; if (d1 < 0) { ru = uv; d1 = d0; }
                float3 vr = (i.ws - _WorldSpaceCameraPos) / se; float dep = max(d1, 0) * abs(vr.y);   // 垂直水深（跟 Blender 一樣，不看視線角度）
                if (_Speed < 0) return half4(dep / 2, d1 / 10, LinearEyeDepth(SampleSceneDepth(uv), _ZBufferParams) / 40, 1); half3 bed = SampleSceneColor(ru);
                // 畫面上的底色已經調過色 → 先當成顯示色混合，水色也走同一套調色
                half a = lerp(_A0, _A1, smoothstep(.02, _D1, dep)); Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws)); half3 deep = _Deep.rgb * (A2Ambient(float3(0, 1, 0)) + _A2SunCol.rgb * _A2SunDir.y * sun.shadowAttenuation); bed *= lerp(1, 1 - a, .92) * lerp(half3(1, 1, 1), half3(.45, .95, 1), a);       // 水面擋掉一部分照到水底的光；紅色先被吃掉
                half3 col = lerp(bed, A2GradeC(A2Fog(deep * 1.35, i.ws)), a);
                float3 rd = reflect(-v, normalize(lerp(float3(0, 1, 0), n, .6))); rd.y = abs(rd.y); half3 refl = A2GradeC(A2Fog(A2Sky(rd) * .75, i.ws)); float t = .25; bool hit = false; float2 hu = 0;
                [loop] for (int k = 0; k < 44; k++) { float4 pc = TransformWorldToHClip(i.ws + rd * t), sp = ComputeScreenPos(pc); float2 q = sp.xy / sp.w; if (any(q < 0) || any(q > 1)) break; float df = pc.w - LinearEyeDepth(SampleSceneDepth(q), _ZBufferParams); if (df > 0 && df < t * .35 + .4) { hit = true; hu = q; break; } t *= 1.13; }
                if (hit) refl = lerp(refl, SampleSceneColor(hu) * .92, saturate(min(min(hu.x, 1 - hu.x), min(hu.y, 1 - hu.y)) * 8));
                half3 hitc = hit ? SampleSceneColor(hu) : 0; half fr = .03 + .80 * pow(1 - saturate(dot(n, v)), 5); col = lerp(col, refl, saturate(fr * _ReflMul)); float3 hv = normalize(_A2SunDir.xyz + v); col += half3(1, .85, .6) * pow(saturate(dot(n, hv)), 260) * .6 * sun.shadowAttenuation; col = saturate(col);
                // 12/26 靠近村子的接縫：慢慢換成村裡溪水（A1Water）的算法，兩邊才接得起來
                float ws = _A2Seam.y > 0 ? smoothstep(-38, -3, i.ws.z + 177 + (a2n(i.ws.xz * .16) - .5) * 16) : 0; if (i.ws.z > -178.5) ws = _A2Seam.y > 0 ? 1 : 0;
                if (ws > 0)
                {
                    const half3 Sh = half3(.0331, .0685, .0331), Dp = half3(.0039, .0220, .0137), Sk = half3(.1067, .1965, .1067); half3 raw = SampleSceneColor(ru); float dp = min(max(d1, 0), .5) * saturate(v.y + .3); half3 tint = lerp(Sh, Dp, smoothstep(.25, .75, a2n(i.ws.xz * .12)) * .3); half3 ab = exp(-dp * .8 * (1.6 - tint * 2.2));
                    half3 c1 = raw * ab * lerp(half3(.82, .97, .84), tint * 3, saturate(dp * .6)) + Dp * (1 - ab) * .9; half3 rf = lerp(Sk, GlossyEnvironmentReflection(reflect(-v, n), i.ws, .15, 1), .2); if (hit) rf = lerp(rf, hitc * .85, saturate(min(min(hu.x, 1 - hu.x), min(hu.y, 1 - hu.y)) * 8));
                    c1 = lerp(c1, rf, saturate(pow(1 - saturate(dot(n, v)), 4) * .85 + .1)); c1 += sun.color * pow(saturate(dot(n, normalize(sun.direction + v))), 180) * .12; c1 = MixFog(c1, i.fog); col = lerp(col, c1, ws);
                }
                return half4(col, 1);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
