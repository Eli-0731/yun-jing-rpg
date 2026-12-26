// 12/23 掃描石頭／木板／牆頂瓦（Blender 箱型投影）＋木紋、茅草配方，全部在遊戲裡即時算
// 輸入：物件座標 Po（UV0.xy、UV1.x）、種類 kind（UV1.y）、每塊深淺色 tint（頂點色，gamma 2.2、除以 1.25）
#ifndef A1_SCAN_INCLUDED
#define A1_SCAN_INCLUDED
#include "A1Pave.hlsl"
half3 sc_tint(half3 c) { return pow(max(c, 1e-4), 2.2) * 1.25; }
// 沒有切線也能套法線貼圖：用畫面上的位置、貼圖座標變化量推出方向
float3 sc_perturb(float3 N, float3 pos, float2 uv, half3 tn)
{
    float3 dp1 = ddx(pos), dp2 = ddy(pos); float2 d1 = ddx(uv), d2 = ddy(uv);
    float3 r1 = cross(dp2, N), r2 = cross(N, dp1); float det = dot(dp1, r1);
    float3 T = (r1 * d1.x + r2 * d2.x) * sign(det), B = (r1 * d1.y + r2 * d2.y) * sign(det);
    float m = max(dot(T, T), dot(B, B)); if (m < 1e-20) return N;
    float inv = rsqrt(m); float3 r = T * (tn.x * inv) + B * (tn.y * inv) + N * max(tn.z, .1); return r * rsqrt(max(dot(r, r), 1e-12));
}
float3 sc_box(float3 Po)
{
    float3 no = cross(ddx(Po), ddy(Po)); no = abs(no) / max(length(no), 1e-12);
    float3 w = pow(no, 8); return w / max(w.x + w.y + w.z, 1e-6);
}
void A1ScanSurface(float3 Po, float kind, half3 col, float3 W, float3 nWS, float3 posWS, float scale, float bs, bool tile,
    TEXTURE2D_PARAM(tex, smp), TEXTURE2D_PARAM(btex, bsmp), out half3 albedo, out float3 n)
{
    float3 p = Po * scale, w = sc_box(Po);
    half3 img = SAMPLE_TEXTURE2D(tex, smp, p.yz).rgb * w.x + SAMPLE_TEXTURE2D(tex, smp, p.xz).rgb * w.y + SAMPLE_TEXTURE2D(tex, smp, p.yx).rgb * w.z;
    half3 t = sc_tint(col);
    if (tile)
    {   // 牆頂瓦：灰階 → 深灰色階 × 每片深淺，綠多於紅的地方是苔
        half g = dot(img, half3(.2126, .7152, .0722));
        albedo = pv_ramp3(g, .15, half3(.018, .018, .02), .45, half3(.06, .06, .062), .8, half3(.14, .135, .13)) * t;
        albedo = lerp(albedo, half3(.08, .1, .035), saturate((img.g - img.r) / .02));
    }
    else albedo = img * t;
    float3 nx = sc_perturb(nWS, posWS, p.yz, UnpackNormalScale(SAMPLE_TEXTURE2D(btex, bsmp, p.yz), bs));
    float3 ny = sc_perturb(nWS, posWS, p.xz, UnpackNormalScale(SAMPLE_TEXTURE2D(btex, bsmp, p.xz), bs));
    float3 nz = sc_perturb(nWS, posWS, p.yx, UnpackNormalScale(SAMPLE_TEXTURE2D(btex, bsmp, p.yx), bs));
    n = normalize(nx * w.x + ny * w.y + nz * w.z);
    if (kind > .5 && kind < 2.5)
    {   // 乾砌石牆：朝上的面長苔
        float ww = max(length(fwidth(Po)), 1e-5);
        half m = saturate((pv_fbm(Po, 2, 8, .65, ww) * saturate(nWS.y) - .42) / .08);
        albedo = kind < 1.5 ? lerp(albedo, half3(.06, .066, .028), m * .55) : lerp(albedo, half3(.12, .15, .05), m);
    }
    else if (kind > 2.5)
    {   // 牆腳石：苔（跟石板路同一套）
        float ww = max(length(fwidth(W)), 1e-5);
        half m = pv_mr01(pv_mr01(nWS.y, .05, .7) * .098 + pv_fbm(W, 1.6, 9, .68, ww), .7, .8);
        float n70 = pv_fbm(W + 4.4, 70, 6, .6, ww);
        albedo = lerp(albedo, pv_ramp2(n70, .3, half3(.04, .05, .013), .72, half3(.17, .18, .048)), m);
    }
}
// 木紋：Po.x = 木紋方向。tint = 中間色；深色 0.27 倍、亮色 1.95 倍（量過每種木頭都差不多）
void A1FibreSurface(float3 Po, float kind, half3 col, float3 nWS, float3 posWS, out half3 albedo, out float3 n)
{
    half3 t = sc_tint(col); float ww = max(length(fwidth(Po)), 1e-5);
    if (kind < .5)
    {
        float3 q1 = Po * float3(1.6, 38, 38), q2 = Po * float3(.9, 11, 11);
        float w1 = max(length(fwidth(q1)), 1e-5), w2 = max(length(fwidth(q2)), 1e-5);
        float n1 = pv_fbm(q1, 1, 8, .65, w1);
        float s = n1 * .45 + pv_fbm(q2 + 3.7, 1, 4, .5, w2) * .3 + pv_fbm(Po + 8.1, 2.3, 4, .6, ww) * .25;
        albedo = t * pv_ramp3(s, .36, half3(.26, .27, .28), .5, 1, .66, half3(1.83, 2.03, 2.14)) * pv_ramp2(n1, .36, half3(.25, .22, .2), .42, 1);
        n = pv_bump(nWS, n1, .006, .7 * saturate(1.6 - w1 * 1.2), posWS);
    }
    else if (kind > 4.5)
    {   // 木柴：兩頭是年輪、側面是深色樹皮
        float3 no = cross(ddx(Po), ddy(Po)); float cap = pv_mr01(abs(no.z) / max(length(no), 1e-12), .6, .75);
        half3 bark = pv_ramp3(pv_fbm(Po, 8, 8, .6, ww), .3, half3(.08, .055, .035), .6, half3(.16, .11, .07), .8, half3(.24, .18, .12));
        float r = length(Po.xy) * 180 + (pv_fbm(Po + 3.1, 9, 3, .5, ww) - .5) * 6;
        float ring = lerp(.5, .5 + .5 * sin(r), saturate(1.6 - ww * 180 * .6));
        half3 cut = pv_ramp3(ring, .2, half3(.42, .3, .17), .6, half3(.62, .47, .29), .9, half3(.7, .55, .35));
        albedo = lerp(bark, cut, cap); n = pv_bump(nWS, pv_fbm(Po + 5.5, 40, 8, .7, ww), .003, .5 * saturate(1.6 - ww * 40 * 3), posWS);
    }
    else if (kind > 2.5)
    {   // 素陶甕：直的深淺紋＋口、底一圈淺土色
        float3 q = Po * float3(35, 35, 3); float wq = max(length(fwidth(q)), 1e-5); float gz = (kind - 3) / .95;
        albedo = pv_ramp3(pv_fbm(q, 1, 5, .55, wq), .3, half3(.06, .03, .015), .55, half3(.14, .07, .03), .75, half3(.24, .12, .05));
        albedo = lerp(albedo, half3(.42, .28, .18), max(1 - pv_mr01(gz, .08, .12), pv_mr01(gz, .92, .96)) * .75);
        n = pv_bump(nWS, pv_fbm(Po * float3(3, 3, 60), 1, 4, .6, max(ww * 60, 1e-5)), .006, .3, posWS);
    }
    else if (kind > 1.5)
    {   // 陶罐：深褐斑駁＋細白點＋拉坯的橫紋
        albedo = t * pv_ramp3(pv_fbm(Po, 5, 8, .65, ww), .3, half3(.35, .4, .48), .55, 1, .75, half3(1.88, 1.98, 1.96));
        albedo = lerp(albedo, half3(.2, .16, .11), pv_mr01(pv_fbm(Po + 4.4, 26, 5, .6, ww), .62, .68) * .5);
        float3 q = Po * float3(3, 3, 60); float wq = max(length(fwidth(q)), 1e-5);
        n = pv_bump(nWS, pv_fbm(q, 1, 4, .6, wq), .006, .35 * saturate(1.6 - wq * 1.2), posWS);
    }
    else
    {   // 茅草
        float3 q1 = Po * float3(2.5, 60, 60); float w1 = max(length(fwidth(q1)), 1e-5);
        float n1 = pv_fbm(q1, 1, 6, .7, w1);
        albedo = t * pv_ramp3(n1, .25, half3(.33, .34, .36), .5, 1, .75, half3(1.67, 1.77, 1.82));
        albedo = lerp(albedo, half3(.09, .085, .07), pv_mr01(pv_fbm(Po + 2.2, 2, 5, .6, ww), .5, .7) * .7);
        albedo = lerp(albedo, half3(.05, .07, .025), pv_mr01(pv_fbm(Po + 6.2, 5, 5, .6, ww), .62, .74) * .6);
        n = pv_bump(nWS, n1, .01, .8 * saturate(1.6 - w1 * 1.2), posWS);
    }
}
// 地面（kind 0：頂點色 = Blender 地面顏色）與土路（kind 1：頂點色 = 濕、乾、路邊程度）；P = 世界座標（Blender 軸向）
void A1EarthSurface(float3 P, float kind, half3 c, float3 nWS, float3 posWS, TEXTURE2D_PARAM(tex, smp), out half3 albedo, out float3 n)
{
    float ww = max(length(fwidth(P)), 1e-5); half3 A = sc_tint(c);
    float n26 = pv_fbm(P, 2.6, 8, .68, ww);
    if (kind < .5)
    {
        float n22 = pv_fbm(P + 3.3, 22, 6, .7, ww);
        half3 bs = A * pv_ramp3(n26, .33, half3(.55, .52, .48), .5, 1, .68, half3(1.5, 1.45, 1.35)) * pv_ramp3(n22, .34, half3(.68, .66, .62), .5, 1, .66, half3(1.3, 1.28, 1.2));
        half green = pv_mr01(A.g - A.r * .8, 0, .018);
        half3 mud = SAMPLE_TEXTURE2D(tex, smp, P.xy * .4).rgb * half3(.62, .56, .42);
        half f = pv_mr(pv_fbm(P + 5.5, .55, 6, .5, ww), .36, .6, .25, .85) * pv_mr(pv_fbm(P + 7.7, 9, 5, .5, ww), .34, .6, .45, 1);
        half mx = max(bs.r, max(bs.g, bs.b)); half3 g2 = lerp(mx.xxx, bs, .82) * .62;
        albedo = lerp(bs, lerp(g2, mud, f), green);
        albedo = lerp(albedo, half3(.068, .092, .03), green * .65 * smoothstep(60, 160, distance(_WorldSpaceCameraPos, posWS)));   // 12/23 遠處的草變疏 → 地面帶上草色
        n = pv_bump(nWS, n26, .05, .45, posWS); n = pv_bump(n, n22, .015, 1 * saturate(1.5 - ww * 22 * 3), posWS);
    }
    else if (kind > 3.5)
    {   // 田埂泥土：掃描泥土＋大塊濕痕（Blender ZN06_RidgeMud）
        half3 mud = SAMPLE_TEXTURE2D(tex, smp, P.xy * .455).rgb;
        albedo = mud * lerp(1, half3(.5, .455, .41), pv_mr01(pv_fbm(P + 4.1, .18, 2, .5, ww), .52, .66)) * half3(.62, .52, .38);
        n = pv_bump(nWS, n26, .03, .5, posWS); n = pv_bump(n, dot(mud, 1), .01, .6, posWS);
    }
    else if (kind > 2.5)
    {   // 院子泥地：掃描泥土＋大塊濕痕
        half3 mud = SAMPLE_TEXTURE2D(tex, smp, P.xy * .4545).rgb;
        albedo = mud * lerp(1, half3(.8, .728, .656), pv_mr01(pv_fbm(P + 4.1, .18, 2, .5, ww), .52, .66)) * half3(1.35, 1.18, .95);
        n = pv_bump(nWS, n26, .03, .5, posWS); n = pv_bump(n, dot(mud, 1), .01, .6, posWS);
    }
    else if (kind > 1.5)
    {   // 石板縫的土＋青苔
        half3 so = pv_ramp3(pv_fbm(P, 3, 8, .7, ww), .35, half3(.075, .056, .036), .55, half3(.135, .102, .066), .7, half3(.19, .15, .1));
        albedo = lerp(so, pv_ramp2(pv_fbm(P + 6.1, 60, 5, .6, ww), .3, half3(.045, .058, .014), .7, half3(.14, .155, .045)), pv_mr01(pv_fbm(P + 2.9, 1.1, 7, .65, ww), .47, .58));
        n = pv_bump(nWS, pv_fbm(P + 1.4, 45, 8, .7, ww), .01, .8 * saturate(1.6 - ww * 45 * 3), posWS);
    }
    else
    {
        float s = n26 * .62 + pv_fbm(P + 1.9, .35, 5, .6, ww) * .38;
        half3 b = s < .57 ? pv_ramp3(s, .36, half3(.07, .046, .025), .47, half3(.125, .085, .045), .57, half3(.185, .132, .074)) : pv_ramp2(s, .57, half3(.185, .132, .074), .7, half3(.275, .205, .122));
        float n60 = pv_fbm(P + 8.3, 60, 4, .75, ww), n14 = pv_fbm(P + 2.7, 14, 8, .72, ww);
        b *= pv_ramp3(n60, .32, half3(.62, .58, .53), .5, 1, .7, half3(1.35, 1.32, 1.28));
        b *= pv_ramp3(A.r, 0, half3(1.06, 1.05, 1.03), .5, half3(.72, .68, .63), 1, half3(.48, .44, .4)) * pv_ramp2(A.g, .2, half3(.88, .86, .84), .9, half3(1.16, 1.15, 1.12));
        b = lerp(b, pv_ramp2(n26, .4, half3(.075, .068, .03), .65, half3(.16, .135, .062)), saturate(A.b * .55));
        albedo = b * pv_ramp3(n14, .36, half3(.66, .64, .6), .5, 1, .66, half3(1.28, 1.25, 1.2));
        n = pv_bump(nWS, n26, .05, .8, posWS); n = pv_bump(n, n14, .018, .8 * saturate(1.5 - ww * 14 * 3), posWS); n = pv_bump(n, n60, .004, .5 * saturate(1.5 - ww * 60 * 3), posWS);
    }
}
#endif
