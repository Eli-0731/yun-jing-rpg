// 12/23 發光面（窗紙、燈籠、爐火）：頂點色 = 畫面上的顏色（gamma 2.2），不受光照影響
Shader "YunJing/A1Glow"
{
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct A { float4 p : POSITION; half4 c : COLOR; };
            struct V { float4 p : SV_POSITION; half3 c : COLOR; float fog : TEXCOORD0; float3 w : TEXCOORD1; };
            V vert(A i) { V o; o.w = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(o.w); o.c = pow(max(i.c.rgb, 1e-4), 2.2); o.fog = ComputeFogFactor(o.p.z); return o; }
            half4 frag(V i) : SV_Target
            {
                half k = .88 + .12 * sin(i.w.x * 7.3 + sin(i.w.y * 9.1) * 1.7 + i.w.z * 6.1);   // 紙的明暗不均
                return half4(MixFog(i.c * k, i.fog), 1);
            }
            ENDHLSL
        }
    }
}
