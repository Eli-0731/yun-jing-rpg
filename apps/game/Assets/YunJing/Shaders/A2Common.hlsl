// A2 村外官道共用：打光、天空、霧、調色。數字照 Blender 的 a2_look.py（太陽方位 24°、仰角 25°、強度 13.5、天光 1.28、曝光 +0.62、AgX 中高對比）
#ifndef A2_COMMON
#define A2_COMMON
float4 _A2SunDir, _A2SunCol, _A2AmbUp, _A2AmbSide, _A2AmbDown, _A2Haze, _A2Grade, _A2Tint, _A2Seam;   // Haze：密度, 高度, 太陽光暈, 上限；Grade：曝光檔數, 對比, 飽和, 1
float a2h(float2 p) { p = frac(p * float2(.1031, .1030)); p += dot(p, p.yx + 33.33); return frac((p.x + p.y) * p.x); }
float a2n(float2 p) { float2 i = floor(p), f = frac(p), u = f * f * (3 - 2 * f); return lerp(lerp(a2h(i), a2h(i + float2(1, 0)), u.x), lerp(a2h(i + float2(0, 1)), a2h(i + float2(1, 1)), u.x), u.y); }
float a2fbm(float2 p, int o) { float a = .5, s = 0, w = 0; for (int i = 0; i < o; i++) { s += a * a2n(p); w += a; a *= .5; p = p * 2.03 + 17.1; } return s / w; }
half3 A2AgX(half3 c)
{
    const float3x3 inM = float3x3(0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336, 0.0792237451477643, 0.0791661274605434, 0.879142973793104);
    const float3x3 outM = float3x3(1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241, -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
    float3 v = mul(max(c, 1e-10), inM); v = clamp(log2(v), -12.47393, 4.026069); v = (v + 12.47393) / 16.49999; v = saturate((v - .5931) * _A2Grade.y + .5931); float3 x2 = v * v, x4 = x2 * x2;
    v = 15.5 * x4 * x2 - 40.14 * x4 * v + 31.96 * x4 - 6.868 * x2 * v + 0.4298 * x2 + 0.1191 * v - 0.00232; v = lerp(dot(v, float3(.2126, .7152, .0722)).xxx, v, _A2Grade.z); v = saturate(mul(v, outM) * .984); return v <= .04045 ? v / 12.92 : pow((v + .055) / 1.055, 2.4);   // 12/26 用 Blender 色票對出來的（誤差約 1%）
}
// 畫面緩衝區的藍色只有 5 位元，遠處霧裡會一格一格 → 加一點點雜訊打散
half3 A2Dither(half3 c, float2 px) { float n = frac(52.9829189 * frac(dot(px + frac(_Time.y * 3.7) * 47, float2(.06711056, .00583715)))); return c * (1 + (n - .5) * .036); }
half3 A2GradeC(half3 c)
{
    return A2AgX(max(c, 0) * exp2(_A2Grade.x) * _A2Tint.rgb);
}
// 天空（照 Blender 節點）：地平線暖白 → 藍，太陽附近暖光暈，薄雲
half3 A2SkyBase(float3 d)
{
    float z = saturate(d.y); half3 c = z < .05 ? lerp(half3(.80, .74, .66), half3(.70, .74, .80), z / .05) : z < .16 ? lerp(half3(.70, .74, .80), half3(.36, .53, .86), (z - .05) / .11) : z < .5 ? lerp(half3(.36, .53, .86), half3(.15, .32, .74), (z - .16) / .34) : lerp(half3(.15, .32, .74), half3(.09, .22, .60), (z - .5) / .5);
    float t = dot(d, _A2SunDir.xyz); half g = t < 0 ? 0 : t < .55 ? t / .55 * .05 : t < .86 ? lerp(.05, .38, (t - .55) / .31) : lerp(.38, 1, (t - .86) / .14); return lerp(c, half3(1.45, 1.02, .62), g);
}
half3 A2Sky(float3 d)
{
    half3 c = A2SkyBase(d); float2 q = d.xz / max(d.y + .16, .06); float s = sin(.5), k = cos(.5); q = float2(q.x * k - q.y * s, q.x * s + q.y * k); q = q * float2(.55, 1.5); q += .45 * float2(a2fbm(q * 1.3 + 3, 3), a2fbm(q * 1.3 + 9, 3)); float n = a2fbm(q * 1.15, 6);
    half cl = saturate((n - .53) / .24) * .55, f = d.y < .02 ? 0 : d.y < .10 ? (d.y - .02) / .08 : lerp(1, .35, saturate((d.y - .1) / .5)); return lerp(c, half3(1.12, 1.0, .90), cl * f);
}
half3 A2Ambient(float3 n) { return n.y > 0 ? lerp(_A2AmbSide.rgb, _A2AmbUp.rgb, n.y * n.y) : lerp(_A2AmbSide.rgb, _A2AmbDown.rgb, n.y * n.y); }
// 貼地的暖霧：越低越濃，逆光時更亮
half3 A2Fog(half3 c, float3 ws)
{
    float3 v = ws - _WorldSpaceCameraPos; float d = length(v); float3 r = v / max(d, 1e-3); float h0 = max(_WorldSpaceCameraPos.y + 9, 0), h1 = max(ws.y + 9, 0), hm = exp(-min(h0, 200) / _A2Haze.y) * .5 + exp(-min(h1, 200) / _A2Haze.y) * .5;
    float a = 1 - exp(-d * _A2Haze.x * hm); a = min(a, _A2Haze.w); half g = pow(saturate(dot(r, _A2SunDir.xyz) * .5 + .5), 5); half3 fc = lerp(half3(.52, .55, .58), half3(1.35, 1.0, .68), g * _A2Haze.z) * _A2AmbUp.w; return lerp(c, fc, a);
}
#endif
