// 12/22 白牆試做：照 Blender 材質 H*_Plaster（42 棟房子共用的 33 節點版）即時算
// 輸入：物件座標 Po（匯出時存在 UV0.xy、UV1.x）；掃描灰泥照片 _MainTex，box 投影
#ifndef A1_WALL_INCLUDED
#define A1_WALL_INCLUDED
#include "A1Pave.hlsl"

half3 wl_overlay(half3 base, half3 col, half fac)
{
    half facm = 1 - fac; half3 o;
    [unroll] for (int k = 0; k < 3; k++) o[k] = base[k] < .5 ? base[k] * (facm + 2 * fac * col[k]) : 1 - (facm + 2 * fac * (1 - col[k])) * (1 - base[k]);
    return o;
}
half3 wl_hsv(half3 c, half sat, half val)
{
    // Blender 色相/飽和度/明度節點：色相 0.5 = 不變；飽和度、明度用乘的
    half mx = max(c.r, max(c.g, c.b)); half mn = min(c.r, min(c.g, c.b));
    half3 grey = mx; half3 s = lerp(grey, c, sat);   // 保持最大值、按比例縮小與最大值的差 = 調飽和度
    return s * val;
}
void A1WallSurface(float3 Po, TEXTURE2D_PARAM(tex, smp), out half3 albedo)
{
    float3 pm = Po * 0.455;
    float3 no = normalize(cross(ddx(Po), ddy(Po)));
    float3 w = pow(abs(no), 4); w /= (w.x + w.y + w.z);
    half3 img = SAMPLE_TEXTURE2D(tex, smp, pm.yz).rgb * w.x + SAMPLE_TEXTURE2D(tex, smp, pm.xz).rgb * w.y + SAMPLE_TEXTURE2D(tex, smp, pm.yx).rgb * w.z;
    float wd = max(length(fwidth(Po)), 1e-5);
    half3 C = wl_hsv(img, .42, 1.12);
    half f0 = pv_mr01(pv_fbm(Po, .35, 4, .5, wd), .42, .6);
    half3 A = lerp(C, half3(.86, .81, .7), f0);
    A = wl_overlay(A, C, .5);
    float3 ps = Po * float3(7, 7, .22); float ws = max(length(fwidth(ps)), 1e-5);
    A *= pv_ramp2(pv_fbm(ps, 3, 4, .5, ws), .58, 1, .8, half3(.72, .66, .56));
    A *= pv_ramp2(pv_fbm(Po + 5.1, 14, 6, .7, wd), .58, 1, .68, half3(.58, .52, .44));
    A *= pv_ramp2(pv_fbm(Po + 9.7, 2.2, 8, .7, wd), .45, 1, .75, half3(.74, .66, .54));
    half dirt = (1 - pv_mr01(Po.z, .1, .9)) * .55;
    albedo = lerp(A, half3(.3, .25, .18), dirt);
}
#endif
