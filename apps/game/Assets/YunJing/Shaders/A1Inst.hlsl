// 12/23 草、樹、物件的位置一次放進顯示卡（A1Gpu.cs），這裡依編號取出來。C# 用 Graphics.RenderMeshPrimitives 畫。
#ifndef A1_INST_INCLUDED
#define A1_INST_INCLUDED
#if defined(_A1BUF)
struct A1InstData { float4 r0, r1, r2, tint; };   // 物件→世界的前三列；tint.rgb = 每一個的顏色深淺，tint.w = 鏡像（-1）或正常（1）
StructuredBuffer<A1InstData> _A1Inst; StructuredBuffer<uint> _A1Idx; uint _A1Base;
static A1InstData a1i;
// 12/26 擋在鏡頭和主角中間、或貼到鏡頭前面的樹葉樹枝：用細點變透明（_HeroFade.xyz＝主角胸口，w＝開關；TAA 會把細點抹平）
float4 _HeroFade; float _HeroFrame;
void A1CamFade(float4 cs)
{
    if (_HeroFade.w < .5) return; float3 ws = ComputeWorldSpacePosition(GetNormalizedScreenSpaceUV(cs), cs.z, UNITY_MATRIX_I_VP), c = _WorldSpaceCameraPos, ax = _HeroFade.xyz - c, v = ws - c; float near = length(v); if (near > 9) return;
    float t = saturate(dot(v, ax) / max(dot(ax, ax), .01)), d = length(v - ax * t), k = t > .88 ? 1 : smoothstep(.32, .95, d); k = min(k, smoothstep(.45, 1.6, near)); if (k > .995) return;
    float2 p = cs.xy + 5.588238 * _HeroFrame; clip(k - frac(52.9829189 * frac(dot(p, float2(.06711056, .00583715)))) * .98 - .012);
}
void A1Setup(uint id) { a1i = _A1Inst[_A1Idx[_A1Base + id]]; }
float3 A1ToWorld(float3 p) { float4 q = float4(p, 1); return float3(dot(a1i.r0, q), dot(a1i.r1, q), dot(a1i.r2, q)); }
// 12/26 根長在石板底下的草葉整根收掉（不然只有葉尖從石面戳出來，看起來像黑點）。root.xyz＝這根草的根（物件座標）、w＝2 才有；_PaveTop＝石板頂面高度圖
TEXTURE2D(_PaveTop); float4 _PaveRect, _PaveSize;
float3 A1Bury(float3 ws, float4 root)
{
    if (root.w < 1.5 || _PaveRect.z <= 0) return ws; float3 r = A1ToWorld(root.xyz); float2 uv = (r.xz - _PaveRect.xy) * _PaveRect.zw; if (any(uv < 0) || any(uv >= 1)) return ws;
    return LOAD_TEXTURE2D_LOD(_PaveTop, int2(uv * _PaveSize.xy), 0).r > r.y + .008 ? r : ws;
}
float3 A1DirToWorld(float3 d) { float3 w = float3(dot(a1i.r0.xyz, d), dot(a1i.r1.xyz, d), dot(a1i.r2.xyz, d)); return w * rsqrt(max(dot(w, w), 1e-12)); }
float3 A1NormalToWorld(float3 n)
{
    float3 w = float3(dot(cross(a1i.r1.xyz, a1i.r2.xyz), n), dot(cross(a1i.r2.xyz, a1i.r0.xyz), n), dot(cross(a1i.r0.xyz, a1i.r1.xyz), n)) * a1i.tint.w;
    return w * rsqrt(max(dot(w, w), 1e-20));
}
#endif
#endif
