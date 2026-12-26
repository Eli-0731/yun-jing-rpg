// A1 青溪村的溪水（核心組 12/19）。Blender 匯出的溪面網格沒有固定的 UV 排法，所以全部用世界座標：
//   - 兩層漣漪往下游漂（村裡的溪大致往 -Z 流），擾動法線；
//   - 淺綠到深青的顏色，用一層慢慢變化的雜訊讓溪面有深淺；
//   - 斜看時反射天空（Fresnel）、太陽亮點；
//   - Unity 霧，遠處溪水跟地面一起淡掉（Blender 那邊溪水也套了遠處霧氣）。
Shader "YunJing/A1Water"
{
    Properties
    {
        _Shallow ("Shallow colour", Color) = (0.30, 0.50, 0.44, 1)
        _Deep ("Deep colour", Color) = (0.10, 0.27, 0.27, 1)
        _Sky ("Sky reflection", Color) = (0.70, 0.80, 0.88, 1)
        _Flow ("Flow direction (xz)", Vector) = (0, 0, -1, 0)
        _Speed ("Flow speed (m/s)", Float) = 0.5
        _Ripple ("Ripple strength", Range(0, 1)) = 0.3
        _Gloss ("Sun glint sharpness", Range(16, 512)) = 180
        _Alpha ("Opacity (old, unused)", Range(0, 1)) = 0.82
        _Absorb ("Absorption per metre", Float) = 0.9
        _Refract ("Refraction strength", Float) = 0.035
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Name "Water"
            Tags { "LightMode" = "UniversalForward" }
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Shallow, _Deep, _Sky; float4 _Flow;
                float _Speed, _Ripple, _Gloss, _Alpha, _Absorb, _Refract;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; float fogCoord : TEXCOORD1; float4 screenPos : TEXCOORD2; };

            Varyings vert(Attributes v)
            {
                Varyings o; VertexPositionInputs p = GetVertexPositionInputs(v.positionOS.xyz);
                o.positionCS = p.positionCS; o.positionWS = p.positionWS; o.fogCoord = ComputeFogFactor(p.positionCS.z); o.screenPos = ComputeScreenPos(p.positionCS);
                return o;
            }

            float hash(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
            float noise(float2 p)
            {
                float2 i = floor(p), f = frac(p); float2 u = f * f * (3 - 2 * f);
                return lerp(lerp(hash(i), hash(i + float2(1, 0)), u.x), lerp(hash(i + float2(0, 1)), hash(i + float2(1, 1)), u.x), u.y);
            }
            float ripples(float2 m, float2 fl)
            {
                float t = _Time.y * _Speed;
                return noise(m * 0.9 - fl * t * 1.2) * 0.65 + noise(m * 2.7 + float2(t * 0.15, 0) - fl * t * 2.1) * 0.35;
            }

            half4 frag(Varyings i) : SV_Target
            {
                float2 fl = normalize(_Flow.xz + 1e-4);
                float2 m = i.positionWS.xz; const float e = 0.08;
                float h = ripples(m, fl);
                float dx = (ripples(m + float2(e, 0), fl) - h) / e, dz = (ripples(m + float2(0, e), fl) - h) / e;
                float3 n = normalize(float3(-dx * _Ripple, 1, -dz * _Ripple));
                float3 view = normalize(GetWorldSpaceViewDir(i.positionWS));
                float fresnel = pow(1 - saturate(dot(n, view)), 4);
                // 12/21 真的水：看穿到溪底（折射，跟著波紋扭），越深越綠（吸收），邊緣反射天光
                float2 suv = i.screenPos.xy / i.screenPos.w;
                float surfEye = i.screenPos.w;
                float d0 = LinearEyeDepth(SampleSceneDepth(suv), _ZBufferParams) - surfEye;
                float2 ruv = suv + n.xz * _Refract * saturate(d0 * 2);
                float d1 = LinearEyeDepth(SampleSceneDepth(ruv), _ZBufferParams) - surfEye;
                if (d1 < 0) { ruv = suv; d1 = d0; }               // 折射到水面前面的東西 → 不扭
                float depth = min(max(d1, 0), .5) * saturate(dot(view, float3(0, 1, 0)) + .3);   // 12/21 溪底鵝卵石是批次畫的、不寫深度 → 讀到的是底下地形（好幾公尺）；這條溪很淺，最多算 0.5 m
                half3 bed = SampleSceneColor(ruv);
                half3 tint = lerp(_Shallow.rgb, _Deep.rgb, smoothstep(0.25, 0.75, noise(m * 0.12)) * .3);
                half3 absorb = exp(-depth * _Absorb * (1.6 - tint * 2.2));   // 紅先被吃掉 → 越深越綠
                half3 colour = bed * absorb * lerp(half3(.82, .97, .84), tint * 3, saturate(depth * .6)) + _Deep.rgb * (1 - absorb) * .9;   // 12/21 清水也帶一點綠
                Light sun = GetMainLight();
                half3 refl = lerp(_Sky.rgb, GlossyEnvironmentReflection(reflect(-view, n), i.positionWS, .15, 1), .2);
                // 12/21 倒影：沿反射方向在畫面裡走，碰到東西（岸、樹、房子）就拿它的顏色（Blender 水面映得到岸邊）
                {
                    float3 rd = reflect(-view, normalize(lerp(float3(0, 1, 0), n, .35)));
                    float t = .3; bool hit = false; float2 huv = 0;
                    [loop] for (int k = 0; k < 40; k++)
                    {
                        float3 pw = i.positionWS + rd * t;
                        float4 pc = TransformWorldToHClip(pw);
                        float4 sp = ComputeScreenPos(pc); float2 uv = sp.xy / sp.w;   // 跟水面自己的畫面座標同一套（含 RT 上下翻轉）
                        if (any(uv < 0) || any(uv > 1)) break;
                        float sd = LinearEyeDepth(SampleSceneDepth(uv), _ZBufferParams);
                        float diff = pc.w - sd;
                        if (diff > 0 && diff < t * .35 + .4) { hit = true; huv = uv; break; }
                        t *= 1.13;
                    }
                    if (hit)
                    {
                        float edge = saturate(min(min(huv.x, 1 - huv.x), min(huv.y, 1 - huv.y)) * 8);
                        refl = lerp(refl, SampleSceneColor(huv) * .85, edge);
                    }
                }   // 天空是藍的，Blender 映的是岸邊綠樹
                colour = lerp(colour, refl, saturate(fresnel * .85 + .1));
                float3 hv = normalize(sun.direction + view);
                colour += sun.color * pow(saturate(dot(n, hv)), _Gloss) * .12;   // 12/21 原 1.4 太刺眼
                colour = MixFog(colour, i.fogCoord);
                return half4(colour, 1);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
