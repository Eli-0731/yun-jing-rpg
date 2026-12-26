// A2 村外官道（12/26）：頂點色＝Blender 材質的底色（sRGB），alpha＝天空可見度；需要細紋的再疊一張可重複鋪的圖。
//   _MAP_UV 用模型 UV 的圖（樹皮、葉、牆、木紋）；_MAP_TRI 三向投影（石頭）；_TERRAIN 地面五種混合；_CUT 透明裁切
Shader "YunJing/A2Lit"
{
    Properties
    {
        _MainTex ("Map", 2D) = "white" {}  [Normal] _BumpMap ("Normal", 2D) = "bump" {}
        _Gain ("Map gain", Vector) = (1,1,1,1)  _UVS ("UV scale", Float) = 1  _Bump ("Normal strength", Float) = 1  _TriAmt ("Triplanar amount", Float) = 1
        _Cutoff ("Cutoff", Float) = .45  _Trans ("Translucency", Float) = 0  _Wrap ("Wrap", Float) = 0  _Gloss ("Gloss", Float) = 0  _Wind ("Wind", Float) = 0  _Emit ("Emission", Float) = 0  _Vary ("World tint variation", Float) = 0  _AOMin ("AO floor", Float) = 0  _Sat ("Saturation", Float) = 1  _Sheen ("Rough sky sheen", Float) = .4  _Mul ("Colour multiply", Vector) = (1,1,1,1)
        _T0 ("Grass", 2D) = "white" {} _T1 ("Road", 2D) = "white" {} _T2 ("Mud", 2D) = "white" {} _T3 ("Bed", 2D) = "white" {} _T4 ("Rut", 2D) = "white" {}
        [Normal] _N1 ("Road n", 2D) = "bump" {} [Normal] _N3 ("Bed n", 2D) = "bump" {}
        [Toggle(_MAP_UV)] _A ("uv", Float) = 0 [Toggle(_MAP_TRI)] _B ("tri", Float) = 0 [Toggle(_TERRAIN)] _C ("terrain", Float) = 0 [Toggle(_CUT)] _D ("cut", Float) = 0 [Toggle(_NRM)] _E ("normal", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }
        Cull [_Cull]
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "A1Inst.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _MainTex_ST, _Gain, _Mul; float _UVS, _Bump, _TriAmt, _Cutoff, _Trans, _Wrap, _Gloss, _Wind, _Emit, _Vary, _AOMin, _Sat, _Sheen, _Cull, _A, _B, _C, _D, _E;
        CBUFFER_END
        TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex); TEXTURE2D(_BumpMap);
        float3 A2Wind(float3 ws, float hos)       // 微風：整株慢慢擺＋葉尖輕顫
        {
            if (_Wind <= 0) return ws; float k = _Wind * saturate(hos * .55); float t = _Time.y; float a = sin(t * 1.1 + ws.x * .23 + ws.z * .17) + .5 * sin(t * 2.3 + ws.x * .9 - ws.z * .7); float b = sin(t * 5.1 + ws.x * 3.1 + ws.y * 2.7) * .22; return ws + float3(.8, 0, .6) * (a * .5 + b) * k;
        }
        ENDHLSL
        Pass
        {
            Name "ForwardLit" Tags { "LightMode" = "UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_local _ _A1BUF
            #pragma multi_compile_local_fragment _ _CAMFADE
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma shader_feature_local _MAP_UV
            #pragma shader_feature_local _MAP_TRI
            #pragma shader_feature_local _TERRAIN
            #pragma shader_feature_local _CUT
            #pragma shader_feature_local _NRM
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "A2Common.hlsl"
            #if defined(_TERRAIN)
            TEXTURE2D(_T0); TEXTURE2D(_T1); TEXTURE2D(_T2); TEXTURE2D(_T3); TEXTURE2D(_T4); TEXTURE2D(_N1); TEXTURE2D(_N3); SAMPLER(sampler_T1);
            #define TX(T, u) SAMPLE_TEXTURE2D(T, sampler_T1, u)
            #else
            #define TX(T, u) SAMPLE_TEXTURE2D(T, sampler_MainTex, u)
            #endif
            struct A { float4 p : POSITION; float3 n : NORMAL; float4 t : TANGENT; float2 uv : TEXCOORD0; float4 c : COLOR; };
            struct V { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; half4 c : TEXCOORD2; float2 uv : TEXCOORD3; float4 t : TEXCOORD4; float4 os : TEXCOORD5; float3 on : TEXCOORD6; };
            V vert(A v
                #if defined(_A1BUF)
                , uint id : SV_InstanceID
                #endif
                )
            {
                V o; o.c = v.c; o.uv = v.uv; o.on = v.n; float m = 1;
                #if defined(_A1BUF)
                A1Setup(id); o.ws = A1ToWorld(v.p.xyz); o.n = A1NormalToWorld(v.n); o.t = float4(A1DirToWorld(v.t.xyz), v.t.w * a1i.tint.w); m = a1i.tint.w;
                #else
                o.ws = TransformObjectToWorld(v.p.xyz); o.n = TransformObjectToWorldNormal(v.n); o.t = float4(TransformObjectToWorldDir(v.t.xyz), v.t.w);
                #endif
                o.os = float4(v.p.xyz, m); o.ws = A2Wind(o.ws, v.p.y); o.cs = TransformWorldToHClip(o.ws); return o;
            }
            half4 frag(V i, bool front : SV_IsFrontFace) : SV_Target
            {
                #if defined(_CAMFADE) && defined(_A1BUF)
                A1CamFade(i.cs);
                #endif
                if (i.os.w < 0) front = !front; float3 n = i.n * rsqrt(max(dot(i.n, i.n), 1e-12)); 
                #if !defined(_TERRAIN)
                if (_Cull < .5 && _Trans <= 0 && !front) n = -n;
                #endif
                half ao = 1, rough = 1; half3 alb;
                half shn = 1;
                #if defined(_TERRAIN)
                    if (_A2Seam.y > 0) { float st = (i.ws.z - _A2Seam.x) / _A2Seam.y; if (st > 0) clip(a2fbm(i.ws.xz * .8, 4) * .75 + a2h(floor(i.cs.xy) + frac(_Time.y * 7) * 61) * .25 - .12 - st * .8); }       // 接 A1：地面用不規則的邊慢慢換成村子的土
                    float2 p = i.ws.xz; float f = a2fbm(p * .9, 4), f2 = a2n(p * .055 + 7), q = smoothstep(.35, .65, a2fbm(p * .11 + 3, 3)); float2 u = p / 8, w = float2(u.x * .81 - u.y * .59, u.x * .59 + u.y * .81) * .73 + .37;
                    half3 g = lerp(TX(_T0, u).rgb, TX(_T0, w).rgb, q) * lerp(.80, 1.25, f2) * _Gain.rgb; g *= lerp(.60, 1, max(smoothstep(8, 70, distance(_WorldSpaceCameraPos, i.ws)), smoothstep(.0, .22, i.c.r)));       // 近處的地被草遮住，比較暗
                    half3 r = lerp(TX(_T1, u).rgb, TX(_T1, w).rgb, q), rt = TX(_T4, u).rgb, md = TX(_T2, u).rgb, bd = lerp(TX(_T3, u * 1.6).rgb, TX(_T3, w * 1.6).rgb, q);
                    half wr = smoothstep(.38, .62, i.c.r + (f - .5) * .7), wm = smoothstep(.35, .65, i.c.g + (f - .5) * .4), wb = smoothstep(.35, .65, i.c.b + (f - .5) * .6), wt = saturate(i.c.a * 1.15);
                    r = lerp(r, rt, wt); alb = lerp(g, md, wm); alb = lerp(alb, r, wr); alb = lerp(alb, bd, wb); shn = lerp(lerp(.12, 1, smoothstep(30, 120, distance(_WorldSpaceCameraPos, i.ws))), 1, saturate(wr + wm + wb)); rough = lerp(1, .35, wm);
                    half3 tn = lerp(half3(0, 0, 1), UnpackNormalScale(lerp(TX(_N1, u), TX(_N1, w), q), 1.3 * _Bump), saturate(wr + wm * .5)); tn = lerp(tn, UnpackNormalScale(TX(_N3, u * 1.6), 1.6 * _Bump), wb); n = normalize(float3(n.x * tn.z + tn.x * n.y, n.y * tn.z, n.z * tn.z + tn.y * n.y));
                #else
                    alb = SRGBToLinear(i.c.rgb); ao = lerp(_AOMin, 1, i.c.a);
                    if (_Vary > 0) alb *= lerp(1 - _Vary, 1 + _Vary, a2fbm(i.ws.xz * .13, 3)) * lerp(half3(1.10, 1, .92), half3(.93, 1, 1.02), a2n(i.ws.xz * .045));
                  #if defined(_MAP_UV)
                    float2 uv = i.uv * _UVS; half4 tx = TX(_MainTex, uv);
                    #if defined(_CUT)
                    clip(tx.a - _Cutoff);
                    #endif
                    alb *= tx.rgb * _Gain.rgb;
                    #if defined(_NRM)
                    half3 tn = UnpackNormalScale(TX(_BumpMap, uv), _Bump); float3 tw = i.t.xyz; tw = dot(tw, tw) > 1e-8 ? tw * rsqrt(dot(tw, tw)) : 0; float3 bw = cross(n, tw) * (i.t.w < 0 ? -1 : 1); float3 nn = tn.x * tw + tn.y * bw + tn.z * n; n = dot(nn, nn) > 1e-8 ? nn * rsqrt(dot(nn, nn)) : n;
                    #endif
                  #elif defined(_MAP_TRI)
                    float3 op = i.os.xyz * _UVS; float3 wn = pow(abs(normalize(i.on)), 5); wn /= wn.x + wn.y + wn.z; half3 tx = TX(_MainTex, op.zy).rgb * wn.x + TX(_MainTex, op.xz).rgb * wn.y + TX(_MainTex, op.xy).rgb * wn.z; alb *= lerp(1, tx * _Gain.rgb, _TriAmt);
                    #if defined(_NRM)
                    half3 a = UnpackNormalScale(TX(_BumpMap, op.zy), _Bump), b = UnpackNormalScale(TX(_BumpMap, op.xz), _Bump), c = UnpackNormalScale(TX(_BumpMap, op.xy), _Bump); float3 dn = float3(0, a.y, a.x) * wn.x + float3(b.x, 0, b.y) * wn.y + float3(c.x, c.y, 0) * wn.z;
                      #if defined(_A1BUF)
                      n = normalize(n + dn);
                      #else
                      n = normalize(n + TransformObjectToWorldDir(dn, false));
                      #endif
                    #endif
                  #endif
                    alb *= _Mul.rgb;
                    if (_Sat != 1) { half l = dot(alb, half3(.2126, .7152, .0722)); alb = lerp(l.xxx, alb, _Sat); }
                #endif
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws)); float3 L = _A2SunDir.xyz, v = normalize(_WorldSpaceCameraPos - i.ws); half sh = sun.shadowAttenuation, sD = 1, sI = 1;
                #if defined(_SCREEN_SPACE_OCCLUSION)
                AmbientOcclusionFactor af = GetScreenSpaceAmbientOcclusion(GetNormalizedScreenSpaceUV(i.cs)); sD = af.directAmbientOcclusion; sI = af.indirectAmbientOcclusion; if (_Trans > 0) { sD = lerp(1, sD, .25); sI = lerp(1, sI, .5); }
                #endif
                half dl = dot(n, L), nd = saturate((dl + _Wrap) / (1 + _Wrap)); half3 S = _A2SunCol.rgb * sh * sD * lerp(1, ao, .35);
                half3 lit = alb * (S * nd + A2Ambient(n) * ao * sI);
                if (_Trans > 0) { half bk = saturate(-dl * .75 + .25), lk = pow(saturate(dot(-v, L)), 3); lit += alb * half3(1.15, 1.25, .55) * S * _Trans * bk * (.45 + .9 * lk); }
                if (_Gloss > 0 || rough < .9) { float3 h = normalize(L + v); half g = max(_Gloss, 1 - rough); half fr = .04 + .5 * pow(1 - saturate(dot(n, v)), 5); lit += _A2SunCol.rgb * sh * pow(saturate(dot(n, h)), lerp(12, 160, g)) * g * .35 + A2SkyBase(reflect(-v, n)) * fr * g * .7 * ao; }
                { float3 rd = reflect(-v, n); rd.y = max(rd.y, .12); half e = (.035 + .13 * pow(1 - saturate(dot(n, v)), 3)) * _Sheen * shn; lit += A2SkyBase(normalize(rd)) * 1.28 * e * ao * sI; }       // 粗糙面斜看時的天光（Blender 的路因此偏粉、不是橘）
                if (_Emit > 0) lit += alb * _Emit;
                lit = A2Fog(lit, i.ws); return half4(A2Dither(A2GradeC(lit), i.cs.xy), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster" Tags { "LightMode" = "ShadowCaster" } ZWrite On ColorMask 0
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_local _ _A1BUF
            #pragma shader_feature_local _CUT
            #pragma shader_feature_local _TERRAIN
            float4 _A2Seam;
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection;
            struct A { float4 p : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; }; struct V { float4 cs : SV_POSITION; float2 uv : TEXCOORD0; };
            V vert(A v
                #if defined(_A1BUF)
                , uint id : SV_InstanceID
                #endif
                )
            {
                V o; o.uv = v.uv * _UVS;
                #if defined(_A1BUF)
                A1Setup(id); float3 ws = A1ToWorld(v.p.xyz), n = A1NormalToWorld(v.n);
                #else
                float3 ws = TransformObjectToWorld(v.p.xyz), n = TransformObjectToWorldNormal(v.n);
                #endif
                #if defined(_TERRAIN)
                if (_A2Seam.y > 0 && ws.z > _A2Seam.x - 1) ws.y -= 1.2;       // 接縫那一段的地面不要在下面的 A1 地面投影
                #endif
                ws = A2Wind(ws, v.p.y); if (_Trans > 0) n = 0; o.cs = TransformWorldToHClip(ApplyShadowBias(ws, n, _LightDirection));
                #if UNITY_REVERSED_Z
                o.cs.z = min(o.cs.z, UNITY_NEAR_CLIP_VALUE);
                #else
                o.cs.z = max(o.cs.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                return o;
            }
            half4 frag(V i) : SV_Target
            {
                #if defined(_CUT)
                clip(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a - _Cutoff);
                #endif
                return 0;
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode" = "DepthOnly" } ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_local _ _A1BUF
            #pragma multi_compile_local_fragment _ _CAMFADE
            #pragma shader_feature_local _CUT
            struct A { float4 p : POSITION; float2 uv : TEXCOORD0; }; struct V { float4 cs : SV_POSITION; float2 uv : TEXCOORD0; };
            V vert(A v
                #if defined(_A1BUF)
                , uint id : SV_InstanceID
                #endif
                )
            {
                V o; o.uv = v.uv * _UVS;
                #if defined(_A1BUF)
                A1Setup(id); float3 ws = A1ToWorld(v.p.xyz);
                #else
                float3 ws = TransformObjectToWorld(v.p.xyz);
                #endif
                o.cs = TransformWorldToHClip(A2Wind(ws, v.p.y)); return o;
            }
            half4 frag(V i) : SV_Target
            {
                #if defined(_CAMFADE) && defined(_A1BUF)
                A1CamFade(i.cs);
                #endif
                #if defined(_CUT)
                clip(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a - _Cutoff);
                #endif
                return i.cs.z;
            }
            ENDHLSL
        }
    }
    FallBack Off
}
