// A2 天空：照 Blender 節點（A2Common），同一套調色
Shader "YunJing/A2Sky"
{
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" } Cull Off ZWrite Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "A2Common.hlsl"
            struct V { float4 p : SV_POSITION; float3 d : TEXCOORD0; };
            V vert(float4 v : POSITION) { V o; o.p = TransformObjectToHClip(v.xyz); o.d = v.xyz; return o; }
            half4 frag(V i) : SV_Target
            {
                float3 d = normalize(i.d); half3 c = A2Sky(float3(d.x, max(d.y, 0), d.z)) * .59; half l = dot(c, half3(.2126, .7152, .0722)); c = max(0, lerp(l.xxx, c, 1.28));
                half g = pow(saturate(dot(d, _A2SunDir.xyz) * .5 + .5), 5); half3 fc = lerp(half3(.52, .55, .58), half3(1.35, 1.0, .68), g * _A2Haze.z) * _A2AmbUp.w; c = lerp(c, fc, exp(-max(d.y, 0) * 16) * .85); return half4(A2Dither(A2GradeC(c), i.p.xy), 1);
            }
            ENDHLSL
        }
    }
}
