// 殘影：只有邊緣亮、中間透
Shader "YunJing/HeroGhost"
{
    Properties { _Col ("Colour", Color) = (.38,.7,1,1) _Fade ("Fade", Range(0,1)) = 1 }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+5" "RenderPipeline"="UniversalPipeline" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        half4 _Col; float _Fade;
        struct A { float4 p : POSITION; float3 n : NORMAL; };
        struct V { float4 cs : SV_POSITION; float3 n : TEXCOORD0; float3 ws : TEXCOORD1; };
        V vert(A i) { V o; o.ws = TransformObjectToWorld(i.p.xyz); o.cs = TransformWorldToHClip(o.ws); float4 q = TransformWorldToHClip(o.ws - normalize(GetWorldSpaceViewDir(o.ws)) * .45); o.cs.z = q.z / q.w * o.cs.w; o.n = TransformObjectToWorldNormal(i.n); return o; }
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" } Blend One OneMinusSrcAlpha ZWrite Off Cull Back
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            half4 frag(V i) : SV_Target
            {
                float f = 1 - abs(dot(normalize(i.n), normalize(GetWorldSpaceViewDir(i.ws)))); f = .12 + .88 * f * f;
                float a = f * _Fade * .75; return half4(_Col.rgb * 1.5 * a, a * .5);
            }
            ENDHLSL
        }
    }
}
