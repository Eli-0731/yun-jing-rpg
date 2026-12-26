// A2 的光：把 Blender 的太陽、天光、霧、曝光數字送進 shader（A2Common.hlsl）
using UnityEngine;
namespace YunJing
{
    [ExecuteAlways]
    public class A2Look : MonoBehaviour
    {
        public Vector3 toSun = new Vector3(.3686f, .4226f, -.8279f); public Color sun = new Color(1f, .66f, .33f); public float sunPower = 4.75f;
        public Vector3 ambUp = new Vector3(.34f, .47f, .78f), ambSide = new Vector3(.27f, .30f, .38f), ambDown = new Vector3(.13f, .10f, .04f); public float ambMul = .88f, fogBright = 1f;
        public Vector4 haze = new Vector4(.0011f, 16f, .8f, .90f); public Vector4 grade = new Vector4(.3713f, 1.3315f, .9213f, 1f); public Vector4 tint = new Vector4(1, 1, 1, 1); public Light light1;
        void OnEnable() => Apply(); void OnValidate() => Apply(); void Update() => Apply();
        public void Apply()
        {
            var d = toSun.normalized; Shader.SetGlobalVector("_A2SunDir", d); Shader.SetGlobalVector("_A2SunCol", new Vector4(sun.r, sun.g, sun.b, 1) * sunPower); Vector4 V(Vector3 a, float w) => new Vector4(a.x * ambMul, a.y * ambMul, a.z * ambMul, w);
            Shader.SetGlobalVector("_A2AmbUp", V(ambUp, fogBright)); Shader.SetGlobalVector("_A2AmbSide", V(ambSide, 1)); Shader.SetGlobalVector("_A2AmbDown", V(ambDown, 1)); Shader.SetGlobalVector("_A2Haze", haze); Shader.SetGlobalVector("_A2Grade", grade); Shader.SetGlobalVector("_A2Tint", tint); if (light1) light1.transform.rotation = Quaternion.LookRotation(-d);
        }
    }
}
