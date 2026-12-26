// 12/20 A1 青溪村地上撒的東西（草、碎石、溪石、稻子…）：每種一份網格，GPU instancing 畫。
//   資料：A1_scatter.bytes（Blender zones/scat_inst.py 匯出）＝每一個的位置矩陣＋顏色深淺。
//   原本 59 萬個合併成 38 格大網格，檔案 11 GB、遠景減面也縮不下來。
//   遠近：依 50 m 一格分組，近處全畫，遠處只畫前面一部分（Blender 已經打亂順序 = 隨機抽）。
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace YunJing
{
    [ExecuteAlways]
    public class A1Scatter : MonoBehaviour
    {
        public TextAsset data;
        public Mesh[] meshes;          // 跟資料裡的種類同順序
        public Mesh[] meshesHi;        // 12/20 近處用的原本網格（沒有就用 meshes）
        public float hiDist = 14f;            // 12/23 到「小塊」邊緣的距離（原本整格 50 m 一起換精細版）
        public float shadowDist = 45f;        // 12/23 比這更遠的草石不投影
        public float minZ = -1e9f;            // 12/26 接 A2：比這更南邊的不要（那裡換成官道）
        public bool canopyOnly;               // 12/26 草石改由 A2World 畫，這裡只留遠處稻田那層面
        public bool legacy;                   // 測試用：照舊做法（整格換、都投影、不剔除）
        public bool[] hiNoShadow;      // 12/20 葉子類地被的完整網格：葉片很密，自己擋自己的影子 → 一片黑；不投影
        public Matrix4x4[] locals;     // FBX 匯入後網格自己的轉換（通常是單位矩陣）
        public Material material;
        public Material[] kindMaterials;   // 12/21 個別種類自己的材質（稻子另外調色）；沒有就用 material
        public float fullDist = 120f, halfDist = 250f, maxDist = 450f;
        public float[] kindFar;
        public float[] kindWiden;   // 12/21 遠處（簡化版）橫向放寬倍數：細莖的稻子從上往下看會透出泥土
        Mesh[] wide;
        public float[] kindCanopy;      // 12/21 遠處在稻子中間高度鋪一層稻草色的面（格子大小 m），高空看稻田才是整片金黃
        public Material canopyMaterial; public Color canopyColour = new Color(.5f, .43f, .2f); public float canopyNear = 60f, canopyHeight = .45f;   // 12/21 個別種類畫得更遠（稻田從高空看原本是光禿禿的土）；距離除以這個數
        public ShadowCastingMode shadows = ShadowCastingMode.On;

        const float Cell = 50f, TileSize = 12.5f;
        const int Chunk = 1023;

        class Tile { public Bounds b; public List<Matrix4x4[]> mats = new List<Matrix4x4[]>(); public List<MaterialPropertyBlock> props = new List<MaterialPropertyBlock>(); }
        class Group
        {
            public Bounds b; public List<Tile> tiles;   // 12/23 近處那幾格再切小塊：只有身邊的用精細版，鏡頭外的整塊略過
            public int kind; public Vector3 centre; public int count; public Mesh canopy;
            public List<Matrix4x4[]> mats = new List<Matrix4x4[]>();
            public List<MaterialPropertyBlock> props = new List<MaterialPropertyBlock>();
        }
        List<Group> groups;
        static readonly int TintId = Shader.PropertyToID("_InstTint");

        public int InstanceCount { get; private set; }

        void OnEnable() { Load(); RenderPipelineManager.beginCameraRendering += Draw; }
        void OnDisable() { RenderPipelineManager.beginCameraRendering -= Draw; gpu?.Dispose(); gpu = null; }

        // 12/23 顯示卡緩衝區版：每種草切 12.5 m 小塊，看得到的塊一次畫完（原本每批都要重送顏色和位置，處理器每格忙 80 ms）
        struct GT { public int start, count; public Bounds b; public Vector3 c; public float r; }
        class GK { public int kind; public GT[] tiles; }
        A1Gpu gpu; List<GK> gks; readonly A1Gpu.Bucket[] bk = { new A1Gpu.Bucket(), new A1Gpu.Bucket(), new A1Gpu.Bucket(), new A1Gpu.Bucket(), new A1Gpu.Bucket() };

        void BuildGpu(Dictionary<int, (List<Matrix4x4> m, List<Vector4> t)> src)
        {
            gpu?.Dispose(); gpu = null; if (legacy || !A1Gpu.Supported) return;
            var all = new List<A1Gpu.Inst>(); gks = new List<GK>();
            foreach (var kv in src)
            {
                int k = kv.Key; var ex = meshes[k].bounds; if (meshesHi != null && k < meshesHi.Length && meshesHi[k] != null) ex.Encapsulate(meshesHi[k].bounds);
                float w = wide != null && k < wide.Length && wide[k] != null ? 1.8f : 1f; var by = new Dictionary<Vector2Int, List<int>>();
                for (int i = 0; i < kv.Value.m.Count; i++) { var m = kv.Value.m[i]; var key = new Vector2Int(Mathf.FloorToInt(m.m03 / TileSize), Mathf.FloorToInt(m.m23 / TileSize)); if (!by.TryGetValue(key, out var l)) by[key] = l = new List<int>(); l.Add(i); }
                var ts = new List<GT>();
                foreach (var t in by.Values)
                {
                    var g = new GT { start = all.Count, count = t.Count }; var ms = new List<Matrix4x4>(t.Count);
                    foreach (int i in t) { ms.Add(kv.Value.m[i]); all.Add(A1Gpu.Pack(kv.Value.m[i], kv.Value.t[i])); }
                    g.b = BoundsOf(ms, ex, w); g.c = g.b.center; g.r = g.b.extents.magnitude; ts.Add(g);
                }
                gks.Add(new GK { kind = k, tiles = ts.ToArray() });
            }
            gpu = new A1Gpu(all.ToArray());
        }

        void DrawGpu(Camera cam, Vector3 cp)
        {
            gpu.Cull(cam); gpu.Begin();
            foreach (var g in gks)
            {
                int k = g.kind; foreach (var b in bk) b.Clear();
                var hiM = meshesHi != null && k < meshesHi.Length ? meshesHi[k] : null; var lo = wide != null && k < wide.Length && wide[k] != null ? wide[k] : meshes[k];
                bool leafy = hiNoShadow != null && k < hiNoShadow.Length && hiNoShadow[k]; float far = kindFar != null && k < kindFar.Length && kindFar[k] > 0 ? kindFar[k] : 1;
                for (int i = 0; i < g.tiles.Length; i++)
                {
                    ref var t = ref g.tiles[i]; float d = Mathf.Sqrt(t.b.SqrDistance(cp)), df = d / far;
                    if (df > maxDist) continue;
                    bool vis = gpu.Visible(t.c, t.r), cast = !leafy && d < shadowDist && shadows != ShadowCastingMode.Off;
                    if (!vis && !(cast && gpu.ShadowVisible(t.c, t.r, 8f))) continue;
                    int n = df < fullDist ? t.count : Mathf.CeilToInt(t.count * (df < halfDist ? .5f : .25f));
                    bool hi = hiM != null && d < hiDist;
                    bk[!vis ? 4 : hi ? (cast ? 0 : 1) : cast ? 2 : 3].AddRange(t.start, n, t.b);
                }
                var km = kindMaterials != null && k < kindMaterials.Length && kindMaterials[k] != null ? kindMaterials[k] : material;
                gpu.Push(bk[0], hiM, km, ShadowCastingMode.On); gpu.Push(bk[1], hiM, km, ShadowCastingMode.Off);
                gpu.Push(bk[2], lo, km, ShadowCastingMode.On); gpu.Push(bk[3], lo, km, ShadowCastingMode.Off); gpu.Push(bk[4], lo, km, ShadowCastingMode.ShadowsOnly);
            }
            gpu.End(cam);
        }

        public void Load()
        {
            wide = null;
            if (kindWiden != null && meshes != null)
            {
                wide = new Mesh[meshes.Length];
                for (int k = 0; k < meshes.Length && k < kindWiden.Length; k++)
                {
                    if (meshes[k] == null || kindWiden[k] <= 1f) continue;
                    var src = meshes[k]; var m = Instantiate(src); var b = src.bounds.size;
                    int up = b.y >= b.x && b.y >= b.z ? 1 : b.z >= b.x ? 2 : 0;   // 最長的軸＝高度，不放寬
                    var v = m.vertices; var c = src.bounds.center;
                    for (int i = 0; i < v.Length; i++) for (int a2 = 0; a2 < 3; a2++) if (a2 != up) v[i][a2] = c[a2] + (v[i][a2] - c[a2]) * kindWiden[k];
                    m.vertices = v; m.RecalculateBounds(); wide[k] = m;
                }
            }
            groups = new List<Group>(); InstanceCount = 0; var gsrc = new Dictionary<int, (List<Matrix4x4> m, List<Vector4> t)>(); bool useGpu = !legacy && A1Gpu.Supported;
            if (data == null || meshes == null) return;
            using (var r = new BinaryReader(new MemoryStream(data.bytes)))
            {
                if (new string(r.ReadChars(4)) != "A1SC") { Debug.LogWarning("A1Scatter: bad data"); return; }
                int ver = r.ReadInt32(); int kinds = r.ReadInt32();
                for (int k = 0; k < kinds; k++)
                {
                    int nb = r.ReadInt32(); r.ReadBytes(nb);
                    if (ver >= 2) { nb = r.ReadInt32(); r.ReadBytes(nb); }
                    int n = r.ReadInt32();
                    var byCell = new Dictionary<Vector2Int, (List<Matrix4x4> m, List<Vector4> t)>();
                    for (int j = 0; j < n; j++)
                    {
                        var m = Matrix4x4.identity;
                        for (int row = 0; row < 3; row++) for (int col = 0; col < 4; col++) m[row, col] = r.ReadSingle();
                        var t = new Vector4(r.ReadSingle(), r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
                        var p = m.GetColumn(3); if (p.z < minZ) continue;
                        if (minZ > -1e8f && p.z < -115 && hiNoShadow != null && k < hiNoShadow.Length && hiNoShadow[k]) { float w = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(-115, -178, p.z)); t.x *= Mathf.Lerp(1, 1.20f, w); t.y *= Mathf.Lerp(1, 1.03f, w); t.z *= Mathf.Lerp(1, .62f, w); }   // 草色往官道那邊慢慢變金黃
                        var key = new Vector2Int(Mathf.FloorToInt(p.x / Cell), Mathf.FloorToInt(p.z / Cell));
                        if (!byCell.TryGetValue(key, out var lst)) { lst = (new List<Matrix4x4>(), new List<Vector4>()); byCell[key] = lst; }
                        if (locals != null && k < locals.Length) m = m * locals[k];
                        lst.m.Add(m); lst.t.Add(t);
                    }
                    if (k >= meshes.Length || meshes[k] == null) continue;
                    if (useGpu) { var am = new List<Matrix4x4>(n); var at = new List<Vector4>(n); foreach (var kv in byCell) { am.AddRange(kv.Value.m); at.AddRange(kv.Value.t); } gsrc[k] = (am, at); }
                    foreach (var kv in byCell)
                    {
                        var g = new Group { kind = k, count = kv.Value.m.Count };
                        var sum = Vector3.zero; foreach (var m in kv.Value.m) sum += (Vector3)m.GetColumn(3);
                        g.centre = sum / g.count;
                        if (!useGpu) for (int s = 0; s < g.count; s += Chunk)
                        {
                            int c = Mathf.Min(Chunk, g.count - s);
                            g.mats.Add(kv.Value.m.GetRange(s, c).ToArray());
                            var mp = new MaterialPropertyBlock(); mp.SetVectorArray(TintId, kv.Value.t.GetRange(s, c)); g.props.Add(mp);
                        }
                        var ex = meshes[k].bounds; if (meshesHi != null && k < meshesHi.Length && meshesHi[k] != null) ex.Encapsulate(meshesHi[k].bounds);
                        if (!useGpu) g.b = BoundsOf(kv.Value.m, ex, wide != null && wide[k] != null ? 1.8f : 1f);
                        if (!useGpu && meshesHi != null && k < meshesHi.Length && meshesHi[k] != null) g.tiles = Split(kv.Value.m, kv.Value.t, ex);
                        if (kindCanopy != null && k < kindCanopy.Length && kindCanopy[k] > 0) g.canopy = Canopy(kv.Value.m, kindCanopy[k]);
                        groups.Add(g); InstanceCount += g.count;
                    }
                }
            }
            if (useGpu && !canopyOnly) BuildGpu(gsrc);
        }

        static Bounds BoundsOf(List<Matrix4x4> ms, Bounds mb, float widen)
        {
            var b = new Bounds(); bool first = true; float r = mb.extents.magnitude * widen;
            foreach (var m in ms)
            {
                float s = Mathf.Sqrt(Mathf.Max(((Vector3)m.GetColumn(0)).sqrMagnitude, Mathf.Max(((Vector3)m.GetColumn(1)).sqrMagnitude, ((Vector3)m.GetColumn(2)).sqrMagnitude)));
                var o = new Bounds(m.MultiplyPoint3x4(mb.center), Vector3.one * (2 * r * s));
                if (first) { b = o; first = false; } else b.Encapsulate(o);
            }
            return b;
        }

        static List<Tile> Split(List<Matrix4x4> ms, List<Vector4> ts, Bounds mb)
        {
            var by = new Dictionary<Vector2Int, (List<Matrix4x4> m, List<Vector4> t)>();
            for (int i = 0; i < ms.Count; i++)
            {
                var key = new Vector2Int(Mathf.FloorToInt(ms[i].m03 / TileSize), Mathf.FloorToInt(ms[i].m23 / TileSize));
                if (!by.TryGetValue(key, out var l)) { l = (new List<Matrix4x4>(), new List<Vector4>()); by[key] = l; }
                l.m.Add(ms[i]); l.t.Add(ts[i]);
            }
            var r = new List<Tile>();
            foreach (var kv in by)
            {
                var t = new Tile { b = BoundsOf(kv.Value.m, mb, 1f) };
                for (int s = 0; s < kv.Value.m.Count; s += Chunk)
                {
                    int c = Mathf.Min(Chunk, kv.Value.m.Count - s); t.mats.Add(kv.Value.m.GetRange(s, c).ToArray());
                    var mp = new MaterialPropertyBlock(); mp.SetVectorArray(TintId, kv.Value.t.GetRange(s, c)); t.props.Add(mp);
                }
                r.Add(t);
            }
            return r;
        }

        void DrawNew(Camera cam, Vector3 cp, Group g, float d)
        {
            var km = kindMaterials != null && g.kind < kindMaterials.Length && kindMaterials[g.kind] != null ? kindMaterials[g.kind] : material;
            bool leafy = hiNoShadow != null && g.kind < hiNoShadow.Length && hiNoShadow[g.kind];
            var lo = wide != null && g.kind < wide.Length && wide[g.kind] != null ? wide[g.kind] : meshes[g.kind];
            float near = Mathf.Sqrt(g.b.SqrDistance(cp));
            if (g.tiles != null && near < hiDist)
            {
                foreach (var t in g.tiles)
                {
                    float td = Mathf.Sqrt(t.b.SqrDistance(cp)); bool hi = td < hiDist;
                    var sh = leafy || td > shadowDist ? ShadowCastingMode.Off : shadows;
                    for (int c = 0; c < t.mats.Count; c++)
                        Graphics.RenderMeshInstanced(new RenderParams(km) { camera = cam, matProps = t.props[c], shadowCastingMode = sh, receiveShadows = true, worldBounds = t.b }, hi ? meshesHi[g.kind] : lo, 0, t.mats[c], t.mats[c].Length);
                }
                return;
            }
            float frac = d < fullDist ? 1f : d < halfDist ? .5f : .25f; int want = Mathf.CeilToInt(g.count * frac);
            var s2 = leafy || near > shadowDist ? ShadowCastingMode.Off : shadows;
            for (int c = 0; c < g.mats.Count && want > 0; c++)
            {
                int n = Mathf.Min(want, g.mats[c].Length); want -= n;
                Graphics.RenderMeshInstanced(new RenderParams(km) { camera = cam, matProps = g.props[c], shadowCastingMode = s2, receiveShadows = true, worldBounds = g.b }, lo, 0, g.mats[c], n);
            }
        }

        public void Reload() { Load(); }

        Mesh Canopy(List<Matrix4x4> ms, float gs)
        {
            var cells = new Dictionary<Vector2Int, Vector2>();
            foreach (var m in ms)
            {
                var p = (Vector3)m.GetColumn(3); float top = p.y + canopyHeight * ((Vector3)m.GetColumn(1)).magnitude;
                var key = new Vector2Int(Mathf.FloorToInt(p.x / gs), Mathf.FloorToInt(p.z / gs));
                cells.TryGetValue(key, out var a); cells[key] = new Vector2(a.x + top, a.y + 1);
            }
            var v = new List<Vector3>(); var tri = new List<int>(); var col = new List<Color>(); var nrm = new List<Vector3>();
            float av = 0; foreach (var kv in cells) av += kv.Value.y; av /= Mathf.Max(1, cells.Count);
            foreach (var kv in cells)
            {
                if (kv.Value.y < av * .3f) continue;   // 12/23 田邊不鋪，不然露出一條橘色
                float y = kv.Value.x / kv.Value.y, x0 = kv.Key.x * gs, z0 = kv.Key.y * gs; int b = v.Count;
                v.Add(new Vector3(x0, y, z0)); v.Add(new Vector3(x0 + gs, y, z0)); v.Add(new Vector3(x0 + gs, y, z0 + gs)); v.Add(new Vector3(x0, y, z0 + gs));
                float jit = .94f + .1f * Mathf.Abs(Mathf.Sin(kv.Key.x * 12.9898f + kv.Key.y * 78.233f) * 43758.5453f % 1f); var cc = canopyColour * jit; cc.a = 1;   // 每格一點深淺
                for (int i = 0; i < 4; i++) { nrm.Add(Vector3.up); col.Add(cc); }
                tri.Add(b); tri.Add(b + 2); tri.Add(b + 1); tri.Add(b); tri.Add(b + 3); tri.Add(b + 2);
            }
            var me = new Mesh { indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
            me.SetVertices(v); me.SetNormals(nrm); me.SetColors(col); me.SetTriangles(tri, 0); me.RecalculateBounds();
            return me;
        }

        void Draw(ScriptableRenderContext ctx, Camera cam)
        {
            if (groups == null || material == null) return;
            var cp = cam.transform.position; if (gpu != null) DrawGpu(cam, cp);
            foreach (var g in groups)
            {
                float d = Vector3.Distance(cp, g.centre) - Cell * .7f;
                if (g.canopy != null && canopyMaterial != null && d > canopyNear) Graphics.RenderMesh(new RenderParams(canopyMaterial) { shadowCastingMode = ShadowCastingMode.Off, receiveShadows = true }, g.canopy, 0, Matrix4x4.identity);
                if (gpu != null || canopyOnly) continue;
                if (kindFar != null && g.kind < kindFar.Length && kindFar[g.kind] > 0) d /= kindFar[g.kind];
                if (d > maxDist) continue;
                if (!legacy) { DrawNew(cam, cp, g, d); continue; }
                float frac = d < fullDist ? 1f : d < halfDist ? .5f : .25f;
                int want = Mathf.CeilToInt(g.count * frac);
                var mesh = d < 25f && meshesHi != null && g.kind < meshesHi.Length && meshesHi[g.kind] != null ? meshesHi[g.kind] : meshes[g.kind];
                bool hiUsed = mesh != meshes[g.kind];
                if (!hiUsed && wide != null && g.kind < wide.Length && wide[g.kind] != null) mesh = wide[g.kind];
                var sh = hiUsed && hiNoShadow != null && g.kind < hiNoShadow.Length && hiNoShadow[g.kind] ? ShadowCastingMode.Off : shadows;
                for (int c = 0; c < g.mats.Count && want > 0; c++)
                {
                    int n = Mathf.Min(want, g.mats[c].Length); want -= n;
                    var km = kindMaterials != null && g.kind < kindMaterials.Length && kindMaterials[g.kind] != null ? kindMaterials[g.kind] : material;
                    var rp = new RenderParams(km) { camera = cam, matProps = g.props[c], shadowCastingMode = sh, receiveShadows = true,
                        worldBounds = new Bounds(g.centre, Vector3.one * Cell * 2f) };
                    Graphics.RenderMeshInstanced(rp, mesh, 0, g.mats[c], n);
                }
            }
        }
    }
}
