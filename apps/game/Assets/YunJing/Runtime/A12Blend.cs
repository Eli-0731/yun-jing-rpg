// 12/26 A1 青溪村 ↔ A2 村外官道：走過接縫時，太陽高度、天光、霧慢慢過渡（兩邊太陽方位一樣，只差高低）
using UnityEngine;
namespace YunJing
{
    [ExecuteAlways]
    public class A12Blend : MonoBehaviour
    {
        [System.Serializable] public struct Look { public Vector3 toSun; public Color light, sky, side, ground, fog; public float intensity, fogDensity; public Color sun; public float sunPower; public Vector3 up, sideA, down; public Vector4 haze, grade; }
        public Look a1, a2; public Light sun; public A2Look look; public float zA2 = -235, zA1 = -120, seam = -181, seamWidth = 16; [Range(0, 1)] public float t; float cur = -1;
        public Texture2D paveTop; public Vector4 paveRect; public void Pave() { if (!paveTop) return; Shader.SetGlobalTexture("_PaveTop", paveTop); Shader.SetGlobalVector("_PaveRect", paveRect); Shader.SetGlobalVector("_PaveSize", new Vector4(paveTop.width, paveTop.height, 0, 0)); }
        void OnEnable() { cur = -1; Pave(); Shader.SetGlobalVector("_A2Seam", new Vector4(seam, seamWidth, 0, 0)); }
        void OnDisable() { Shader.SetGlobalVector("_A2Seam", Vector4.zero); Shader.SetGlobalVector("_PaveRect", Vector4.zero); }
        Camera set;
        void LateUpdate() { var c = Camera.main; if (!Application.isPlaying || !c) return; if (c != set) { set = c; Cull(c); } At(c.transform.position.z); }
        public void Cull(Camera c) { var d = new float[32]; d[28] = 95; d[29] = 230; c.layerCullDistances = d; c.layerCullSpherical = true; if (sun) { var e = new float[32]; e[28] = 45; e[29] = 90; sun.layerShadowCullDistances = e; } }
        public void At(float z) { float w = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(zA2, zA1, z)); if (Mathf.Abs(w - cur) < .002f) return; cur = t = w; Apply(); }
        public void Apply()
        {
            Shader.SetGlobalVector("_A2Seam", new Vector4(seam, seamWidth, 0, 0)); Color C(Color a, Color b) => Color.LerpUnclamped(a, b, t); float F(float a, float b) => Mathf.Lerp(a, b, t); Vector3 V(Vector3 a, Vector3 b) => Vector3.Lerp(a, b, t);
            var d = Vector3.Slerp(a2.toSun.normalized, a1.toSun.normalized, t); if (sun) { sun.transform.rotation = Quaternion.LookRotation(-d); sun.color = C(a2.light, a1.light); sun.intensity = F(a2.intensity, a1.intensity); }
            RenderSettings.ambientSkyColor = C(a2.sky, a1.sky); RenderSettings.ambientEquatorColor = C(a2.side, a1.side); RenderSettings.ambientGroundColor = C(a2.ground, a1.ground); RenderSettings.fogColor = C(a2.fog, a1.fog); RenderSettings.fogDensity = F(a2.fogDensity, a1.fogDensity);
            if (look) { look.toSun = d; look.sun = C(a2.sun, a1.sun); look.sunPower = F(a2.sunPower, a1.sunPower); look.ambUp = V(a2.up, a1.up); look.ambSide = V(a2.sideA, a1.sideA); look.ambDown = V(a2.down, a1.down); look.haze = Vector4.Lerp(a2.haze, a1.haze, t); look.grade = Vector4.Lerp(a2.grade, a1.grade, t); look.Apply(); }
        }
    }
}
