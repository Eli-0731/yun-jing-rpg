// 刀光 v2（12/25）：毛筆飛白質感。uv.x 種類：0～1 刀光（年齡）、-1 碎光、-2 震波劍氣、-3 花瓣、-4 冰、-5 塵土、-6 劍身微光、-7 命中斬痕
// uv.y 橫向、uv.z 沿刀路、uv.w 層別或亂數
Shader "YunJing/SlashTrail"
{
    Properties { _Boost ("Brightness", Float) = 2.2  _Dome ("Ult dome", Float) = 0  [NoScaleOffset] _Brush ("Brush", 2D) = "gray" {} }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+10" "RenderPipeline"="UniversalPipeline" }
        Blend One OneMinusSrcAlpha  ZWrite Off  Cull Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            float _Boost, _Dome; TEXTURE2D(_Brush); SAMPLER(sampler_Brush);
            struct A { float4 pos : POSITION; float4 col : COLOR; float4 uv : TEXCOORD0; };
            struct V { float4 pos : SV_POSITION; float4 col : COLOR; float4 uv : TEXCOORD0; };
            V vert(A i) { V o; o.pos = TransformObjectToHClip(i.pos.xyz); o.col = i.col; o.uv = i.uv; return o; }
            float4 B(float2 p) { return SAMPLE_TEXTURE2D(_Brush, sampler_Brush, p); }
            half4 frag(V i) : SV_Target
            {
                float y = saturate(i.uv.y), z = i.uv.z, w = i.uv.w, k = i.uv.x;
                if (k < -12.5)   // 大招領域：夜色，靠近地平線有一點藍霧
                {
                    float n = B(float2(z * .5, y * 1.4)).g; float3 c = lerp(float3(.030, .085, .235), float3(.006, .016, .060), smoothstep(0, .55, y + (n - .5) * .35)); float a = i.col.a * _Dome; return half4(c * a, a);
                }
                if (k < -11.5)   // 冰晶：每一面深淺不同，稜線發亮，裡面有裂紋
                {
                    float n = B(float2(w * .22 + y * 1.7, z * .55 + y)).b, m = B(float2(w * .15 + y, z * .9)).g, e = pow(abs(w), 7); float3 c = lerp(float3(.07, .24, .62), float3(.46, .78, 1.05), smoothstep(.1, .95, y)); c = lerp(c, float3(.95, 1.05, 1.12), smoothstep(.62, .85, n) * .55); c += e * float3(.35, .45, .50); c = lerp(c, float3(1.05, 1.12, 1.18), smoothstep(.70, 1, z) * .6) * lerp(.78, 1.12, m); c = c * (1 + 1.5 * i.col.r) + float3(.30, .42, .55) * i.col.r;
                    float a = i.col.a * lerp(.92, .80, z); return half4(c * a, a);
                }
                if (k < -10.5)   // 地面結霜
                {
                    float n = B(float2(z * .5, y * .9 + w)).g * .6 + B(float2(z, y * 1.8 + w)).r * .4, v = smoothstep(.52, .80, B(float2(z * .75, y * 1.3 - w)).b), e = smoothstep(1.02, .60, y + (n - .5) * .7);
                    float3 c = lerp(float3(.22, .48, .95), float3(.90, 1.02, 1.12), saturate(v * .7 + (1 - y) * .35)); float a = i.col.a * e * (.38 + .45 * v); return half4(c * a, a * .85);
                }
                if (k < -9.5)    // 蝶翼：半透明，翅緣深藍、翅根發白，有翅脈
                {
                    float vein = B(float2(z * .30 + .2, y * .35)).b, e = smoothstep(.0, .22, y); float3 c = lerp(float3(.05, .22, .95), float3(.45, .82, 1.35), y); c = lerp(c, float3(1.3, 1.4, 1.5), smoothstep(.55, 1, y) + vein * .25); float a = i.col.a * lerp(.95, .72, y) * lerp(.6, 1, e); return half4(c * 1.35 * a, a * .85);
                }
                if (k < -8.5)    // 圓形柔光
                {
                    float r = length(float2(z, y) * 2 - 1), g = pow(saturate(1 - r), 2.6); float q = g * i.col.a; return half4(lerp(float3(.10, .34, 1.0), float3(.75, 1.0, 1.35), g) * q * .85, q * .10);
                }
                if (k < -7.5)    // 落地震波：毛筆圈，邊緣有飛白，越散越淡
                {
                    float4 q4 = B(float2(z * .7, y * .8 + .1)); float g = smoothstep(w * 1.1 - .25, w * 1.1 + .30, q4.r * .6 + q4.a * .4 + (y - .5) * .4), m = smoothstep(0, .7, y) * smoothstep(1, .90, y), core = smoothstep(.62, .84, y) * smoothstep(.97, .88, y);
                    float3 c = lerp(float3(.12, .38, 1.0), float3(.95, 1.05, 1.15), saturate(core + (q4.b - .5) * .4)); float a = saturate(m * .75 + core * .5) * g * i.col.a; return half4(c * a * 1.35, a * .55);
                }
                if (k < -6.5)    // 命中斬痕：一道細長的白光，藍色外暈
                {
                    float d = abs(y - .5) * 2, core = smoothstep(.34, .05, d), halo = pow(saturate(1 - d), 2.2); float a = i.col.a * smoothstep(0, .25, z) * smoothstep(1, .75, z);
                    float3 c = lerp(float3(.20, .52, 1.2), float3(1.5, 1.6, 1.7), core); float q = saturate(halo * .75 + core) * a; return half4(c * q * 1.7, q * .55);
                }
                if (k < -5.5)    // 劍身微光
                {
                    float d = abs(y - .5) * 2, g = pow(saturate(1 - d), 2.4) * smoothstep(0, .10, z) * smoothstep(1, .72, z) * lerp(.75, 1, B(float2(z * .35 - w, .37)).g); float q = g * i.col.a;
                    return half4(lerp(float3(.22, .50, 1.05), float3(.85, 1.05, 1.3), g) * q * 1.3, q * .12);
                }
                if (k < -4.5)    // 塵土：柔邊、有雲霧紋
                {
                    float2 p = float2(z, y) * 2 - 1; float n = B(float2(z * .22 + w * 3.7, y * .5 + w * 1.3)).g, m = smoothstep(1.0, .15, length(p) + (1 - n) * .62); float a = m * i.col.a;
                    float3 li = GetMainLight().color.rgb; li = li / max(max(li.r, li.g), max(li.b, .01)) * .62 + .30; return half4(i.col.rgb * li * lerp(.86, 1.08, saturate(p.y * .5 + .5)) * a, a);
                }
                if (k < -3.5)
                {
                    float3 ice = lerp(float3(.16, .46, .98), float3(.55, .85, 1.1), smoothstep(0, .55, y)); ice = lerp(ice, float3(1.25, 1.3, 1.35), smoothstep(.6, 1, y));
                    float q = (.30 + .62 * y) * i.col.a; return half4(ice * 1.25 * q, q * .85);
                }
                if (k < -2.5) { float g = lerp(.62, 1, y); return half4(i.col.rgb * g * 1.15 * i.col.a, i.col.a * .95); }
                if (k < -1.5) { float m = smoothstep(0, .8, y), core = smoothstep(.55, 1, y), a = saturate(m * i.col.a); float n = lerp(.55, 1, B(float2(z * .5 + w, y)).r); return half4(lerp(i.col.rgb * float3(.55, .85, 1.15), 1, core) * _Boost * a * n, a * .6 * n); }
                if (k < -.5) { float a = i.col.a; return half4(lerp(i.col.rgb * float3(.55, .85, 1.15), 1, .75) * _Boost * a, a * .6); }

                // 刀光本體：筆絲沿刀路，越舊越被「飛白」咬掉
                float4 t = B(float2(z * .55 + w * .31, y * .92 + w * .17)), t2 = B(float2(z * 1.3 - w * .2, y * .97 + .4));
                float edge = pow(smoothstep(0, .85, y), 1.25) * (1 - smoothstep(.965, 1, y));                       // 內側淡、外緣收
                float bite = t.r * .55 + t.a * .30 + y * .42, gone = smoothstep(k * 1.22 - .34, k * 1.22 + .16, bite);   // 飛白
                float silk = smoothstep(.45, .95, t2.b);
                float core = smoothstep(.76, .93, y) * (1 - smoothstep(.965, 1, y)) * lerp(.72, 1, t2.r) * (1 - k * .8) * step(w, 50);
                float body = edge * lerp(.62, 1, t.r) * gone;
                float3 deep = float3(.05, .20, .78), moon = i.col.rgb * float3(.72, 1.02, 1.18);
                float3 c = lerp(deep, moon, smoothstep(.10, .78, y + (t.r - .5) * .35)); c = lerp(c, float3(1.0, 1.06, 1.12), saturate(core * 1.15 + silk * .45 * smoothstep(.35, .9, y)));
                float a = saturate((body * .92 + core) * i.col.a);
                return half4(c * lerp(1.25, _Boost, saturate(core + silk * .3)) * a, a * .78);
            }
            ENDHLSL
        }
    }
}
