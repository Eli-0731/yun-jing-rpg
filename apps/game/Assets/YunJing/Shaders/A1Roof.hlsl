// 12/22 屋瓦試做：照 Blender 材質 QX_OldTile 即時算
// 輸入：瓦片物件座標 Po（UV0.xy、UV1.x）、每片隨機值 r（UV1.y）、世界座標 W（Blender 軸向）
#ifndef A1_ROOF_INCLUDED
#define A1_ROOF_INCLUDED
#include "A1Pave.hlsl"
#define RF_MOSS_SHIFT .0
#define RF_SAT .25
#define RF_GAIN 1.9
half3 rf_ramp5(float t)
{
    half3 c0 = half3(.026, .023, .021), c1 = half3(.048, .041, .035), c2 = half3(.074, .062, .05), c3 = half3(.108, .088, .067), c4 = half3(.15, .108, .074);
    return t < .35 ? lerp(c0, c1, t / .35) : t < .7 ? lerp(c1, c2, (t - .35) / .35) : t < .92 ? lerp(c2, c3, (t - .7) / .22) : lerp(c3, c4, saturate((t - .92) / .08));
}
void A1RoofSurface(float3 Po, float r, float3 W, float3 nWS, float3 posWS, out half3 albedo, out float3 n, out half rough)
{
    pv_aa = 4;
    float3 Pv = Po + float3(r * 91, r * 47, 0);
    float wv = max(length(fwidth(Pv)), 1e-5), ww = max(length(fwidth(W)), 1e-5);
    half3 A = rf_ramp5(r) * pv_ramp2(pv_fbm(W, .55, 5, .6, ww), .35, half3(.74, .74, .75), .65, half3(1.28, 1.22, 1.12));
    float n16 = pv_fbm(Pv, 16, 8, .72, wv);
    A *= lerp(1, pv_ramp3(n16, .34, half3(.55, .53, .5), .5, 1, .68, half3(1.55, 1.48, 1.36)), saturate(1.5 - wv * 16 * 3));   // v3 遠處淡掉
    half lich = pv_mr01(pv_fbm(Pv + 3.3, 46, 4, .55, wv), .6, .66) * pv_mr01(pv_fbm(W + 7.1, 1.1, 3, .5, ww), .46, .6) * .7;
    A = lerp(A, half3(.21, .205, .165), lich);
    float s = (1 - pv_mr01(Po.z, .012, .062)) * .085 + pv_fbm(W + 2.9, .8, 4, .6, ww) * .62 + pv_fbm(Pv + 5.7, 24, 6, .7, wv) * .38;
    half m = pv_mr01(s, .555 + RF_MOSS_SHIFT, .605 + RF_MOSS_SHIFT);
    float n60 = pv_fbm(Pv + 8.8, 60, 4, .7, wv);
    half3 moss = n60 < .55 ? pv_ramp2(n60, .3, half3(.028, .036, .01), .55, half3(.072, .082, .02)) : pv_ramp2(n60, .55, half3(.072, .082, .02), .75, half3(.145, .14, .04));
    // v2 校準：Blender 瓦面會反射天光而偏淺灰，Unity 的反光弱 → 底色提亮、偏灰
    half lum = dot(A, half3(.2126, .7152, .0722)); albedo = lerp(lum.xxx, A, RF_SAT) * RF_GAIN;
    albedo = lerp(albedo, moss * 1.25, m * .92);   // 12/23 青苔在提亮、去色之後才疊 → 保留綠色
    rough = lerp(.74, .96, m);
    // v3：細凹凸在遠處淡掉（一個像素比紋路還大時，ddx 算出來的法線會閃成雜點）
    half f16 = saturate(1.5 - wv * 16 * 6), f60 = saturate(1.5 - wv * 60 * 6), f90 = saturate(1.5 - wv * 90 * 6);
    n = pv_bump(nWS, n16, .006, .5 * f16, posWS);
    n = pv_bump(n, pv_fbm(Pv + 1.7, 60, 8, .7, wv), .003, .55 * f60, posWS);
    n = pv_bump(n, m * pv_fbm(Pv + 4.2, 90, 3, .6, wv), .01, .9 * f90, posWS);
    pv_aa = 1.5;
}
#endif
