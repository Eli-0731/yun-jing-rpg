using System.Collections.Generic;
using UnityEngine;

namespace YunJing
{
    // 殘影：衝刺時把當下的身體、頭髮拍成網格留在原地，藍色邊光，很快淡掉
    public sealed class HeroineGhosts : MonoBehaviour
    {
        public SkinnedMeshRenderer[] parts; public Material material; public float life = .3f, power = 1;
        class G { public GameObject go; public Mesh[] m; public MeshRenderer[] r; public float age = 99; }
        readonly List<G> pool = new List<G>(); MaterialPropertyBlock mpb; float due = -1, gap; int left;
        static readonly int FadeId = Shader.PropertyToID("_Fade");
        void Update() { Step(Time.deltaTime); }
        public void Burst(int n, float every, float pow = 1) { power = pow; left = n; gap = every; due = 0; }
        public void Step(float dt)
        {
            if (left > 0) { due -= dt; if (due <= 0) { Snap(); left--; due = gap; } }
            mpb ??= new MaterialPropertyBlock();
            foreach (var g in pool) { if (g.age > life) continue; g.age += dt; bool on = g.age <= life; g.go.SetActive(on); if (on) { mpb.SetFloat(FadeId, power * Mathf.Pow(1 - g.age / life, 1.3f)); foreach (var r in g.r) r.SetPropertyBlock(mpb); } }
        }
        void Snap()
        {
            G g = pool.Find(x => x.age > life);
            if (g == null)
            {
                g = new G { go = new GameObject("Ghost"), m = new Mesh[parts.Length], r = new MeshRenderer[parts.Length] }; g.go.hideFlags = HideFlags.DontSave;
                for (int i = 0; i < parts.Length; i++) { var c = new GameObject("G" + i) { hideFlags = HideFlags.DontSave }; c.transform.SetParent(g.go.transform, false); g.m[i] = new Mesh(); g.m[i].MarkDynamic(); c.AddComponent<MeshFilter>().sharedMesh = g.m[i]; g.r[i] = c.AddComponent<MeshRenderer>(); g.r[i].sharedMaterial = material; g.r[i].shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; }
                pool.Add(g);
            }
            for (int i = 0; i < parts.Length; i++) { parts[i].BakeMesh(g.m[i], true); var t = g.r[i].transform; t.SetPositionAndRotation(parts[i].transform.position, parts[i].transform.rotation); t.localScale = parts[i].transform.lossyScale; }
            g.age = 0; g.go.SetActive(true);
        }
        void OnDestroy() { foreach (var g in pool) if (g.go) { if (Application.isPlaying) Destroy(g.go); else DestroyImmediate(g.go); } }
    }
}
