// 12/22 石板路試做：照 Blender 材質 PZ_Flag2 的節點配方，在 Unity 即時算（不用烘焙貼圖 → 靠多近都清楚、不會有黑點）
// 輸入：Blender 物件座標 P（= 世界座標，公尺）、法線、頂點色 R = 每塊石板色調 tv、G = 凸角程度 pointiness
#ifndef A1_PAVE_INCLUDED
#define A1_PAVE_INCLUDED
#define PV_AMP 1.3   // v3：量過 Blender 雜訊標準差 0.055、我的（1.0 時）0.042 → 1.3 對齊

float3 pv_hash3(float3 p)
{
    p = float3(dot(p, float3(127.1, 311.7, 74.7)), dot(p, float3(269.5, 183.3, 246.1)), dot(p, float3(113.5, 271.9, 124.6)));
    return frac(sin(p) * 43758.5453123);
}
static float pv_aa = 1.5;   // 細紋路淡出門檻（像素）；屋瓦用較大值，遠處更早淡出
float pv_hash1(float3 p) { return frac(sin(dot(p, float3(12.9898, 78.233, 37.719))) * 43758.5453); }

// Perlin 漸層雜訊（-1..1）
float pv_perlin(float3 p)
{
    float3 i = floor(p), f = frac(p);
    float3 u = f * f * f * (f * (f * 6 - 15) + 10);
    float n000 = dot(pv_hash3(i) * 2 - 1, f);
    float n100 = dot(pv_hash3(i + float3(1, 0, 0)) * 2 - 1, f - float3(1, 0, 0));
    float n010 = dot(pv_hash3(i + float3(0, 1, 0)) * 2 - 1, f - float3(0, 1, 0));
    float n110 = dot(pv_hash3(i + float3(1, 1, 0)) * 2 - 1, f - float3(1, 1, 0));
    float n001 = dot(pv_hash3(i + float3(0, 0, 1)) * 2 - 1, f - float3(0, 0, 1));
    float n101 = dot(pv_hash3(i + float3(1, 0, 1)) * 2 - 1, f - float3(1, 0, 1));
    float n011 = dot(pv_hash3(i + float3(0, 1, 1)) * 2 - 1, f - float3(0, 1, 1));
    float n111 = dot(pv_hash3(i + float3(1, 1, 1)) * 2 - 1, f - float3(1, 1, 1));
    return lerp(lerp(lerp(n000, n100, u.x), lerp(n010, n110, u.x), u.y), lerp(lerp(n001, n101, u.x), lerp(n011, n111, u.x), u.y), u.z) * PV_AMP;
}
// Blender「雜訊紋理」的 Factor（0..1，平均 0.5）；w = 一個像素在 P 空間的大小 → 比像素還細的層淡掉（避免遠處閃爍）
float pv_fbm(float3 p, float scale, float detail, float rough, float w)
{
    p *= scale; float fs = 1, amp = 1, maxamp = 0, sum = 0;
    int oct = (int)floor(detail);
    [loop] for (int k = 0; k <= oct; k++)
    {
        float fade = saturate(2 - 2 * w * scale * fs * pv_aa);
        sum += pv_perlin(p * fs + k * 17.3) * amp * fade; maxamp += amp; amp *= rough; fs *= 2;
        if (fade <= 0) break;
    }
    return saturate(0.5 * sum / max(maxamp, 1e-4) + 0.5);
}
// Voronoi F1 → 最近特徵點所在的格子 → 白雜訊（每顆石粒一個隨機亮度）
float pv_grain(float3 p, float scale)
{
    p *= scale; float3 ip = floor(p), fp = frac(p); float best = 9; float3 bc = 0;
    [unroll] for (int z = -1; z <= 1; z++) [unroll] for (int y = -1; y <= 1; y++) [unroll] for (int x = -1; x <= 1; x++)
    {
        float3 c = float3(x, y, z); float3 d = c + pv_hash3(ip + c) - fp; float dd = dot(d, d);
        if (dd < best) { best = dd; bc = ip + c; }
    }
    return pv_hash1(bc);
}
float pv_mr(float v, float a, float b, float lo, float hi) { return lerp(lo, hi, saturate((v - a) / (b - a))); }
float pv_mr01(float v, float a, float b) { return saturate((v - a) / (b - a)); }
float3 pv_ramp2(float t, float a, float3 ca, float b, float3 cb) { return lerp(ca, cb, saturate((t - a) / (b - a))); }
float3 pv_ramp3(float t, float a, float3 ca, float b, float3 cb, float c, float3 cc) { return t < b ? pv_ramp2(t, a, ca, b, cb) : pv_ramp2(t, b, cb, c, cc); }

float3 pv_bump(float3 n, float h, float dist, float strength, float3 pos)
{
    float3 dpdx = ddx(pos), dpdy = ddy(pos);
    float dhdx = ddx(h) * dist, dhdy = ddy(h) * dist;
    float3 r1 = cross(dpdy, n), r2 = cross(n, dpdx); float det = dot(dpdx, r1);
    float3 g = sign(det) * (dhdx * r1 + dhdy * r2);
    float3 nn = normalize(abs(det) * n - g);
    return normalize(lerp(n, nn, strength));
}

void A1PaveSurface(float3 P, float3 nWS, float nZ, half tv, half pointiness, out half3 albedo, out float3 n)
{
    float w = max(length(fwidth(P)), 1e-5);
    float3 off1 = float3(61.3, 17.9, 123.7), off2 = float3(-41.7, 93.1, 7.3);
    float3 nc = float3(pv_fbm(P, 60, 5, .5, w), pv_fbm(P + off1, 60, 5, .5, w), pv_fbm(P + off2, 60, 5, .5, w));
    float3 Pd = nc * 0.016 + P;
    float3 A = pv_ramp2(pv_fbm(P, 4, 10, .7, w), .32, float3(.08, .066, .048), .68, float3(.215, .18, .135))
             * pv_ramp3(pv_fbm(P + 3.1, 17, 10, .75, w), .34, float3(.42, .4, .37), .5, 1, .68, float3(1.5, 1.46, 1.38));
    float up = pv_mr01(nZ, .6, .95); A = lerp(A, 1 - (1 - A) * (1 - float3(.06, .052, .04)), up);
    // 石粒：三種大小的顆粒（花崗岩斑點）
    float g = pv_mr(pv_grain(Pd, 82.5), 0, 1, -.099, .099) * saturate(2 - 2 * w * 82.5 * 1.5)
            + pv_mr(pv_grain(Pd, 180), 0, 1, -.162, .162) * saturate(2 - 2 * w * 180 * 1.5)
            + pv_mr(pv_grain(Pd, 450), 0, 1, -.126, .126) * saturate(2 - 2 * w * 450 * 1.5);
    float G = g + 1; A *= G;
    float cre = lerp(.05, 1 - pv_mr01(pv_fbm(P + 7.7, 48, 6, .7, w), .34, .43), saturate(2 - w * 48 * 5));   // 12/23 裂縫細到接近一個像素 → 換成平均值，不再變成黑點
    A = lerp(A, float3(.03, .026, .02), saturate(cre * .3));
    A = lerp(A, float3(.035, .035, .028), saturate(pv_mr01(pv_fbm(P + 11.1, 9, 9, .7, w), .6, .66) * .4));
    A = lerp(A, float3(.3, .3, .25), saturate(pv_mr01(pv_fbm(Pd + 5.3, 13, 8, .7, w), .63, .68) * .5));
    A *= pv_ramp3(pointiness, .44, float3(.45, .42, .38), .5, 1, .58, float3(1.35, 1.3, 1.22));
    A *= tv < .5 ? pv_ramp2(tv, 0, float3(.56, .49, .4), .5, float3(.89, .795, .665))
       : tv < .85 ? pv_ramp2(tv, .5, float3(.89, .795, .665), .85, float3(1.22, 1.1, .93))
       : pv_ramp2(tv, .85, float3(1.22, 1.1, .93), 1, float3(1.366, 1.232, 1.042));
    float n19 = pv_fbm(P + 2.2, 1.9, 7, .62, w);
    float r4 = n19 < .4 ? lerp(0, .04, saturate((n19 - .3) / .1)) : n19 < .412 ? lerp(.04, .3, (n19 - .4) / .012) : n19 < .48 ? lerp(.3, .34, (n19 - .412) / .068)
             : n19 < .492 ? lerp(.34, .62, (n19 - .48) / .012) : n19 < .56 ? lerp(.62, .66, (n19 - .492) / .068) : n19 < .572 ? lerp(.66, 1, (n19 - .56) / .012) : 1;
    A *= pv_ramp3(r4, 0, float3(.66, .62, .56), .5, float3(.95, .94, .92), 1, float3(1.16, 1.13, 1.08));
    float m = pv_mr01(pv_mr01(nZ, .11, .73) * .014 + pv_fbm(P + 9.9, 1.6, 9, .68, w), .7, .8);
    float n70 = pv_fbm(P + 4.4, 70, 6, .6, w);
    A = lerp(A, pv_ramp2(n70, .3, float3(.04, .05, .013), .72, float3(.17, .18, .048)), m);
    albedo = max(A, 0);
    float h1 = (G * .12 + pv_fbm(P + 13.3, 17, 12, .75, w)) - cre * .08;
    n = pv_bump(nWS, h1, .016, .32 * saturate(1.6 - w * 17 * 4), P);   // 12/23 遠處凹凸淡掉，不再閃成雜紋
    n = pv_bump(n, r4, .022, .2 * saturate(1.6 - w * 80), P);   // 12/23 剝落層邊緣太陡 → 黑點的真正來源
    n = pv_bump(n, m * .6 + n70 * m * 1.2, .012, .8 * saturate(1.6 - w * 70 * 3), P);
}
// 12/23 花崗岩類（路石、溪石、岸石、石階）：跟石板同一套配方。hi = 亮部底色；kind = 1 一般／2 溪岸（多一層水痕深淺＋厚苔），小數 = 青苔量 ×4
void A1RockSurface(float3 P, float3 W, float3 nWS, float3 posWS, half3 hi, float kind, out half3 albedo, out float3 n)
{
    float w = max(length(fwidth(P)), 1e-5), ww = max(length(fwidth(W)), 1e-5);
    float3 Pd = P + pv_fbm(P, 60, 4, .5, w) * .016;
    float3 A = pv_ramp2(pv_fbm(P, 4, 10, .7, w), .32, hi * float3(.29, .3, .29), .68, hi)
             * pv_ramp3(pv_fbm(P + 3.1, 17, 10, .75, w), .34, float3(.42, .4, .37), .5, 1, .68, float3(1.5, 1.46, 1.38));
    A = lerp(A, 1 - (1 - A) * (1 - float3(.06, .052, .04)), pv_mr01(nWS.y, .6, .95));
    float G = 1 + pv_mr(pv_grain(Pd, 80), 0, 1, -.11, .11) * saturate(2 - 2 * w * 80 * 1.5) + pv_mr(pv_grain(Pd, 175), 0, 1, -.18, .18) * saturate(2 - 2 * w * 175 * 1.5);
    A *= G;
    float cre = lerp(.05, 1 - pv_mr01(pv_fbm(P + 7.7, 48, 6, .7, w), .34, .43), saturate(2 - w * 48 * 5));   // 12/23 裂縫細到接近一個像素 → 換成平均值，不再變成黑點
    A = lerp(A, float3(.018, .016, .012), saturate(cre * .75));
    A = lerp(A, float3(.035, .035, .028), pv_mr01(pv_fbm(P + 11.1, 9, 9, .7, w), .6, .66) * .7);
    A = lerp(A, float3(.3, .3, .25), pv_mr01(pv_fbm(Pd + 5.3, 13, 8, .7, w), .63, .68) * .5);
    float moss = frac(kind) * .25, n70 = pv_fbm(W + 4.4, 70, 6, .6, ww);
    float m = moss > .001 ? pv_mr01(pv_mr01(nWS.y, -.07, .64) * moss + pv_fbm(W + 9.9, 1.6, 9, .68, ww), .7, .8) : 0;
    A = lerp(A, pv_ramp2(n70, .3, float3(.04, .05, .013), .72, float3(.17, .18, .048)), m);
    if (kind >= 2)
    {
        A *= lerp(float3(.44, .405, .34), float3(.74, .695, .595), pv_mr01(pv_fbm(W + 2.2, .9, 5, .5, ww), .35, .65));
        float k = pv_mr01(nWS.y, .22, .78) * pv_mr01(pv_fbm(W + 6.6, 1.3, 6, .5, ww), .41, .56) * pv_mr(pv_fbm(W + 1.3, 24, 4, .5, ww), .3, .58, .35, 1) * .86;
        A = lerp(A, lerp(float3(.03, .048, .012), float3(.105, .125, .035), pv_fbm(W + 5.1, 14, 3, .5, ww)), k); m = max(m, k);
    }
    albedo = max(A, 0);
    float f17 = saturate(1.6 - w * 17 * 4);
    n = pv_bump(nWS, (G * .12 + pv_fbm(P + 13.3, 17, 12, .75, w)) - cre * .35, .016, .9 * f17, posWS);
    n = pv_bump(n, m * .6 + n70 * m * 1.2, .012, .8 * saturate(1.6 - ww * 70 * 3), posWS);
}
#endif
