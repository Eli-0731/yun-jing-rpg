// 12/23 白天天空：上深下淺的漸層（照 Blender 算圖的天空量的顏色），地平線接霧色
Shader "YunJing/A1Sky"
{
    Properties { _Top ("Top", Color) = (.3,.45,.65,1) _Mid ("Mid", Color) = (.4,.55,.7,1) _Hor ("Horizon", Color) = (.6,.7,.78,1) }
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" }
        Cull Off ZWrite Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            half4 _Top, _Mid, _Hor;
            struct V { float4 p : SV_POSITION; float3 d : TEXCOORD0; };
            V vert(float4 v : POSITION) { V o; o.p = TransformObjectToHClip(v.xyz); o.d = v.xyz; return o; }
            half4 frag(V i) : SV_Target { float y = saturate(normalize(i.d).y); return half4(y < .25 ? lerp(_Hor.rgb, _Mid.rgb, smoothstep(0, .25, y)) : lerp(_Mid.rgb, _Top.rgb, saturate((y - .25) / .6)), 1); }
            ENDHLSL
        }
    }
}
