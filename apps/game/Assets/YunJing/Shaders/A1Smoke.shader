// 12/23 炊煙：一片永遠朝向鏡頭的直立面，雜訊往上飄、越高越散
Shader "YunJing/A1Smoke"
{
    Properties { _Alpha ("Opacity", Float) = .9  _Colour ("Colour", Color) = (.86,.87,.88,1) }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "DisableBatching"="True" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off ZWrite Off Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial) float _Alpha; half4 _Colour; CBUFFER_END
            struct A { float4 p : POSITION; };
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; float fog : TEXCOORD1; float2 seed : TEXCOORD2; float size : TEXCOORD3; float lean : TEXCOORD4; };
            float h(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
            float ns(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + 1), f.x), f.y); }
            float fb(float2 p) { float a = .5, s = 0; for (int k = 0; k < 5; k++) { s += a * ns(p); p = p * 2.03 + 17.1; a *= .5; } return s / .97; }
            V vert(A i)
            {
                V o; float3 c = float3(UNITY_MATRIX_M._m03, UNITY_MATRIX_M._m13, UNITY_MATRIX_M._m23);
                float sx = length(float3(UNITY_MATRIX_M._m00, UNITY_MATRIX_M._m10, UNITY_MATRIX_M._m20)), sy = length(float3(UNITY_MATRIX_M._m01, UNITY_MATRIX_M._m11, UNITY_MATRIX_M._m21));
                float3 f = _WorldSpaceCameraPos - c; f.y = 0; f = normalize(f + float3(1e-4, 0, 0)); float3 r = normalize(cross(float3(0, 1, 0), f));
                float3 w = c + r * i.p.x * sx + float3(0, i.p.y * sy, 0);
                o.p = TransformWorldToHClip(w); o.uv = i.p.xy + .5; o.fog = ComputeFogFactor(o.p.z); o.size = sy; o.lean = dot(float2(.21, -.37), r.xz); o.seed = frac(c.xz * .37) * 20; return o;
            }
            half4 frag(V i) : SV_Target
            {
                float y = i.uv.y, t = _Time.y * .12, hh = i.size;
                float x = (i.uv.x - .5) * hh * 1.4 - i.lean * pow(y, 1.15) * hh;            // 公尺；風把煙往同一邊帶（Blender 同方向）
                x += (fb(float2(y * hh * .35 - t * 3, i.seed.x)) - .5) * .28 * hh * y;
                float rad = lerp(.22, .15 * hh, pow(y, .75));
                float d = fb(float2(x * .9, y * hh * .7 - t * 6) + i.seed);
                float a = smoothstep(1, .25, abs(x) / rad + (d - .5) * 1.5) * smoothstep(0, .015, y) * smoothstep(1, .3, y);
                half3 c = _Colour.rgb * lerp(.8, 1.12, fb(float2(x * 1.3 + .3, y * hh - t * 7) + i.seed));
                return half4(MixFog(c, i.fog), saturate(a * _Alpha));
            }
            ENDHLSL
        }
    }
}
