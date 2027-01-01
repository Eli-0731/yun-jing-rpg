// 12/26 石壩的落水、白沫、水花（三種模式同一個檔）。資料由 a2-plan/weir/weir.py 算好放在頂點裡：
//   水簾：uv＝(沿壩公尺, 流動時間)、uv1＝(落下秒數, 撞石頭的白度)、色 R＝水量 B＝上游淡入
//   白沫：uv＝壩座標、色 R＝落水帶 G＝往下游的白線 B＝邊緣淡出
//   水花：uv＝四角、uv1＝(隨機, 壽命)、色 xyz＝初速 w＝大小（負的＝薄霧）
Shader "YunJing/A1Fall"
{
    Properties
    {
        _Gain ("White brightness", Float) = 1
        _Film ("Clear water tint", Color) = (.07, .16, .10, 1)
        _FilmA ("Clear water opacity", Range(0, 1)) = .34
        _Speed ("Flow speed", Float) = 1
        [KeywordEnum(Sheet, Foam, Splash)] _Kind ("Kind", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent+10" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma shader_feature_local _KIND_SHEET _KIND_FOAM _KIND_SPLASH
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Film; float _Gain, _FilmA, _Speed, _Kind;
            CBUFFER_END
            struct A { float4 p : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; float2 uv1 : TEXCOORD1; float4 c : COLOR; };
            struct V2F { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float4 uv : TEXCOORD2; float4 c : TEXCOORD3; float4 sp : TEXCOORD4; float fog : TEXCOORD5; };
            float h21(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
            float vn(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * f * (f * (f * 6 - 15) + 10); return lerp(lerp(h21(i), h21(i + float2(1, 0)), f.x), lerp(h21(i + float2(0, 1)), h21(i + 1), f.x), f.y); }
            float fb(float2 p) { return vn(p) * .55 + vn(p * 2.07 + 11.3) * .29 + vn(p * 4.3 + 5.7) * .16; }
            V2F vert(A v)
            {
                V2F o; float3 w = TransformObjectToWorld(v.p.xyz); o.n = TransformObjectToWorldNormal(v.n); o.uv = float4(v.uv, v.uv1); o.c = v.c;
                #if defined(_KIND_SPLASH)
                    float a = frac(_Time.y * _Speed / v.uv1.y + v.uv1.x), t = a * v.uv1.y; bool mist = v.c.w < 0; float sz = abs(v.c.w) * (mist ? .6 + a * 1.1 : 1);
                    w += v.c.xyz * t; w.y -= mist ? 0 : 4.9 * t * t; float3 r = UNITY_MATRIX_V[0].xyz, u = UNITY_MATRIX_V[1].xyz; float st = 1; if (!mist) { float3 vel = v.c.xyz - float3(0, 9.8 * t, 0); float2 vv = float2(dot(vel, r), dot(vel, u)); float vl = length(vv) + 1e-3; float3 u2 = (r * vv.x + u * vv.y) / vl; r = (r * vv.y - u * vv.x) / vl; u = u2; st = 1 + vl * 1.5; } w += (r * v.uv.x + u * v.uv.y * st) * sz; o.c = float4(mist ? 1 : 0, mist ? sin(a * 3.14159) : saturate((1 - a) * 6), 0, 0); o.n = float3(0, 1, 0);
                #endif
                o.ws = w; o.cs = TransformWorldToHClip(w); o.sp = ComputeScreenPos(o.cs); o.fog = ComputeFogFactor(o.cs.z); return o;
            }
            half4 frag(V2F i, bool front : SV_IsFrontFace) : SV_Target
            {
                float T = _Time.y * _Speed; float3 view = normalize(GetWorldSpaceViewDir(i.ws)); float3 n = normalize(i.n); if (dot(n, view) < 0) n = -n;
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws)); half sh = sun.shadowAttenuation; half foam = 0, film = 0, spark = 0; float gap = LinearEyeDepth(SampleSceneDepth(i.sp.xy / i.sp.w), _ZBufferParams) - i.sp.w;
                #if defined(_KIND_FOAM)
                    float2 p = i.uv.xy; float2 wp = float2(vn(p * .9 + float2(0, T * .10)), vn(p * .9 + float2(7.7, T * .12 + 3))) - .5;
                    float2 q = float2(p.x, p.y + T * .55); float bub = vn(q * 34 + wp * 3) * .5 + vn(q * 71) * .5; float bAA = saturate(1.5 - fwidth(p.x) * 40); bub = lerp(.5, bub, bAA);
                    float boil = fb(float2(p.x * 3.1, p.y * 3.4 + T * 1.5) + wp * 1.6) * .62 + fb(float2(p.x * 7.3 + T * .22, p.y * 6.1 + T * 2.1)) * .38;
                    float dr = saturate(i.c.r * 1.7); float th = lerp(1.02, .34, dr); foam = smoothstep(th - .10, th + .16, boil + (bub - .5) * .34) * saturate(dr * 3) * lerp(.55, .92, bub);
                    float dn = saturate(i.c.g * 1.2); float2 pf = float2(p.x, p.y + T * .42);
                    // 往下游漂的泡沫：一團團先碎成小片，再變成斷斷續續的細絲
                    float2 w2 = float2(fb(pf * float2(1.7, 1.1) + 3.3), fb(pf * float2(1.7, 1.1) + 21.7)) - .5; float cl = fb(pf * float2(4.6, 2.1) + w2 * 3.4), fine = fb(pf * float2(15, 8) + w2 * 6);
                    float pat = smoothstep(.40, .66, fb(float2(p.x * .8, (p.y + T * .33) * .42) + 9)); float cov = dn * (.35 + .65 * pat); float th2 = lerp(.90, .47, cov);
                    float clump = smoothstep(th2 - .05, th2 + .13, cl * .66 + fine * .34); float rd = 1 - abs(2 * fb(pf * float2(2.3, .75) + w2 * 2.6) - 1); float aw = fwidth(p.x) * 2; float wisp = smoothstep(.955 - aw - dn * .03, 1.0, rd) * smoothstep(.42, .62, fine) * pat;
                    foam = saturate(foam + clump * lerp(.30, .80, bub) * smoothstep(0, .1, i.c.g) + wisp * .55 * smoothstep(.01, .18, i.c.g));
                    float ring = saturate(1 - gap / .10) * step(0, gap); foam = saturate(foam + ring * smoothstep(.48, .78, fb(float2(p.x * 9, p.y * 9 + T * .9)) + ring * .10) * smoothstep(.05, .5, i.c.g) * .5 * (.3 + bub));
                    foam *= i.c.b; n = normalize(float3((bub - .5) * .5, 1, (boil - .5) * .6));
                #elif defined(_KIND_SPLASH)
                    float r = length(i.uv.xy); clip(1 - r); if (i.c.r > .5) { foam = pow(1 - r, 1.6) * .085 * i.c.g * saturate(gap / .15); } else { foam = smoothstep(1, .2, r) * .62 * i.c.g; }
                #else
                    float u = i.uv.x, ph = i.uv.y - T, t = i.uv.z, hit = i.uv.w, q = i.c.r; float fall = saturate(t / .30); u += (vn(float2(u * 2.3, T * .5 + i.uv.y * 2)) - .5) * .07 * fall;
                    float fw = fwidth(i.uv.x); float s1 = vn(float2(u * 11, ph * 4.5)), s2 = lerp(.5, vn(float2(u * 29 + 3, ph * 10)), saturate(1.7 - fw * 29)), s3 = lerp(.5, vn(float2(u * 74 + 8, ph * 19)), saturate(1.7 - fw * 74)); float lump = vn(float2(u * 5.5 + 2, ph * 8.5)) * .6 + vn(float2(u * 13 + 6, ph * 15)) * .4;   // 一團團往下衝的水
                    float st = s1 * .30 + s2 * .30 + s3 * .18 + lump * .22; st += (lump - .5) * .30 * fall; float W = saturate(q * (.06 + 1.05 * fall) + hit * .35 * q); float th = lerp(.86, .27, W); foam = smoothstep(th - .15, th + .22, st) * lerp(.45, .93, W) * (.72 + .28 * s2);
                    float body = smoothstep(.02, .30, q + (st - .5) * lerp(.10, .75, fall)); film = body * lerp(_FilmA, _FilmA * .75, fall); foam *= body; foam *= i.c.b; film *= i.c.b * i.c.b;
                    float3 al = float3(.93969, 0, -.34202); float g = (vn(float2((u + .012) * 29 + 3, ph * 10)) - vn(float2((u - .012) * 29 + 3, ph * 10))) * saturate(1.7 - fw * 29) + (vn(float2((u + .03) * 11, ph * 4.5)) - vn(float2((u - .03) * 11, ph * 4.5))) * .8; n = normalize(n - al * g * lerp(.35, 1.3, fall));
                    float3 hv = normalize(sun.direction + view); spark = pow(saturate(dot(n, hv)), 120) * .13 * body * i.c.b;
                #endif
                half nl = saturate(dot(n, sun.direction) * .55 + .45); half3 lit = half3(.80, .83, .82) * (sun.color * nl * sh * .30 + SampleSH(n) * .80) * _Gain; half a = saturate(foam + film * (1 - foam));
                half3 c = lit * foam; if (film > 0) { half fr = .03 + .30 * pow(1 - saturate(dot(n, view)), 4); half3 sky = lerp(unity_AmbientEquator.rgb, unity_AmbientSky.rgb, .5); c += (1 - foam) * film * (_Film.rgb * (sun.color * sh * .3 + SampleSH(n)) + sky * fr); c += sun.color * sh * spark; }
                c = MixFogColor(c, unity_FogColor.rgb * a, i.fog); return half4(c, a);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
