// 漣漪和水花：uv.xy＝-1..1，z＝0..1 漣漪進度、2＝水滴，w＝透明度
Shader "YunJing/WaterFx"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+60" "RenderType"="Transparent" }
        Pass
        {
            Blend SrcAlpha OneMinusSrcAlpha ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            struct A { float4 p : POSITION; float4 t : TEXCOORD0; };
            struct V { float4 c : SV_POSITION; float4 t : TEXCOORD0; float3 w : TEXCOORD1; };
            V vert(A i) { V o; o.w = i.p.xyz; o.c = TransformWorldToHClip(i.p.xyz); o.t = i.t; return o; }
            half4 frag(V i) : SV_Target
            {
                float r = length(i.t.xy); Light l = GetMainLight(TransformWorldToShadowCoord(i.w)); half3 amb = SampleSH(half3(0, 1, 0)); half sh = lerp(.35, 1, l.shadowAttenuation); half a; half3 c = amb * .95 + l.color * sh * .42;
                if (i.t.z > 1.5) { a = saturate(1.2 - r * r * 1.2) * i.t.w; c *= 1.25; }
                else
                {
                    float w = lerp(.15, .05, i.t.z), e = max(fwidth(r) * 1.4, .004);   // 細的水紋：朝光的一邊亮、背光的一邊暗，不是白圈
                    float o1 = smoothstep(1, 1 - w * .45 - e, r) * smoothstep(1 - w * 2.2 - e, 1 - w * .55, r), r2 = r / .62, o2 = smoothstep(1, 1 - w - e, r2) * smoothstep(1 - w * 3 - e, 1 - w, r2) * .45;
                    float3 V3 = normalize(_WorldSpaceCameraPos - i.w); float2 n = i.t.xy / max(r, .01); float br = .72 + .28 * sin(atan2(n.y, n.x) * 3 + i.w.x * 5 + i.t.z * 4), s = dot(n, normalize(l.direction.xz + 1e-4)); float2 q = o1 + o2; c = lerp(amb * .16, amb * .85 + l.color * sh * .30, smoothstep(-.35, .45, s)); a = q.x * i.t.w * br * lerp(.26, .32, smoothstep(-.2, .6, s));
                }
                return half4(c, saturate(a));
            }
            ENDHLSL
        }
    }
}
