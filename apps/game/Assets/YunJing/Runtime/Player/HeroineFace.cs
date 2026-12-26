using UnityEngine;

namespace YunJing
{
    // 12/25 表情：自動眨眼（每 3～6 秒，0.18 秒）、微笑、瞇眼、專注；情緒由 HeroinePlayer.Mood 決定
    [DefaultExecutionOrder(150)]
    public sealed class HeroineFace : MonoBehaviour
    {
        public SkinnedMeshRenderer head; public HeroinePlayer hero;
        int blink = -1, half = -1, eyeSmile = -1, smile = -1, up = -1, focus = -1; float next = 2f, t = 9, vH, vE, vS, vU, vF; bool twice, ready; System.Random rnd = new System.Random(7);
        void Init() { ready = true; if (!head) return; var m = head.sharedMesh; int I(string n) { for (int i = 0; i < m.blendShapeCount; i++) if (m.GetBlendShapeName(i).EndsWith(n)) return i; return -1; } blink = I("Blink"); half = I("EyeHalf"); eyeSmile = I("EyeSmile"); smile = I("Smile"); if (smile == eyeSmile) for (int i = 0; i < m.blendShapeCount; i++) { var n = m.GetBlendShapeName(i); if (n.EndsWith("Smile") && !n.EndsWith("EyeSmile")) smile = i; } up = I("BrowUp"); focus = I("BrowFocus"); }
        void LateUpdate() { if (Application.isPlaying) Step(Time.deltaTime); }
        public void Step(float dt)
        {
            if (!ready) Init(); if (!head) return; string mood = hero ? hero.Mood : ""; float a = 1 - Mathf.Exp(-7f * dt);
            vS = Mathf.Lerp(vS, mood == "smile" ? 1f : mood == "" ? .22f : 0, a); vE = Mathf.Lerp(vE, mood == "smile" ? .55f : 0, a); vH = Mathf.Lerp(vH, mood == "yawn" ? 1.25f : 0, a); vU = Mathf.Lerp(vU, mood == "yawn" ? .8f : 0, a); vF = Mathf.Lerp(vF, mood == "focus" ? 1 : 0, a); float shut = mood == "rest" ? 1 : 0; rest = Mathf.Lerp(rest, shut, 1 - Mathf.Exp(-4f * dt));
            next -= dt; if (next <= 0) { t = 0; twice = !twice && rnd.NextDouble() < .2; next = twice ? .28f : 3f + (float)rnd.NextDouble() * 3f; } t += dt;
            float b = t < .07f ? t / .07f : t < .10f ? 1 : t < .20f ? 1 - (t - .10f) / .10f : 0; b = Mathf.Max(b, rest); float open = 1 - b;   // 眼皮只由一個形狀負責，不疊加
            Set(blink, b); Set(half, vH * open); Set(eyeSmile, vE * open); Set(smile, vS); Set(up, vU); Set(focus, vF);
        }
        float rest; void Set(int i, float v) { if (i >= 0) head.SetBlendShapeWeight(i, Mathf.Clamp(v, 0, 1.4f) * 100); }
    }
}
