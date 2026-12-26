using UnityEngine;

namespace YunJing
{
    // 拔劍、收劍只套在上半身，骨盆的角度跟動作裡不同 → 每格把右手拉回劍鞘的軸線、劍身對準鞘、左手扣住鞘口。
    // 由 HeroineCloth.Step 在算布料之前呼叫（動畫之後），所以袖子會跟著修正後的手。
    public sealed class HeroineSheathIK : MonoBehaviour
    {
        public Animator anim; public Transform hold, weapon, sword, rArm, rFore, rHand, lArm, lFore, lHand;
        public Vector3 leftPos; public Quaternion leftRot = Quaternion.identity; public float scale = 1.66f, grip = .142f;
        // 時間、抽出多少（身高比例）、對準的權重；跟 clips_b.py 的 sheath 同一組數字
        static readonly Vector3[] DrawKeys = { new Vector3(.10f, 0, 0), new Vector3(.23f, 0, 1), new Vector3(.32f, 0, 1), new Vector3(.45f, .235f, 1), new Vector3(.53f, .25f, 0) };
        static readonly Vector3[] SheatheKeys = { new Vector3(.62f, .25f, 0), new Vector3(.74f, .235f, 1), new Vector3(1.08f, 0, 1), new Vector3(1.22f, 0, 1), new Vector3(1.36f, 0, 0) };
        static readonly int DrawId = Animator.StringToHash("Draw"), SheatheId = Animator.StringToHash("Sheathe");

        static Vector2 At(Vector3[] k, float t)
        {
            if (t <= k[0].x) return new Vector2(k[0].y, k[0].z);
            for (int i = 1; i < k.Length; i++) if (t < k[i].x) { float f = Mathf.SmoothStep(0, 1, (t - k[i - 1].x) / (k[i].x - k[i - 1].x)); return Vector2.Lerp(new Vector2(k[i - 1].y, k[i - 1].z), new Vector2(k[i].y, k[i].z), f); }
            return new Vector2(k[k.Length - 1].y, k[k.Length - 1].z);
        }

        public float LastGap { get; private set; }   // 修正前差多少公尺（檢查用）
        public void Step()
        {
            if (!anim || !hold || anim.layerCount < 2) return; float lw = anim.GetLayerWeight(1); if (lw < .001f) return;
            var st = anim.GetCurrentAnimatorStateInfo(1); bool draw = st.shortNameHash == DrawId; if (!draw && st.shortNameHash != SheatheId) return;
            Vector2 q = At(draw ? DrawKeys : SheatheKeys, st.normalizedTime * st.length); float w = q.y * lw;
            if (w > .001f)
            {
                Vector3 want = hold.TransformPoint(0, 0, -(grip + q.x * scale)), d = want - weapon.position; LastGap = d.magnitude;
                TwoBone(rArm, rFore, rHand, rHand.position + d * w); weapon.rotation = Quaternion.Slerp(Quaternion.identity, Quaternion.FromToRotation(sword.forward, hold.forward), w) * weapon.rotation;
            }
            float tt = st.normalizedTime * st.length, l = lw * (draw ? 1 - Mathf.SmoothStep(0, 1, (tt - .60f) / .38f) : Mathf.SmoothStep(0, 1, tt / .36f)); if (l < .001f) return;   // 左手：拔劍後半放開、收劍一開始才扣上
            Quaternion lr = Quaternion.Slerp(lHand.rotation, hold.rotation * leftRot, l); TwoBone(lArm, lFore, lHand, Vector3.Lerp(lHand.position, hold.TransformPoint(leftPos), l)); lHand.rotation = lr;
        }

        static void TwoBone(Transform a, Transform b, Transform c, Vector3 target)
        {
            Quaternion keep = c.rotation; float l1 = Vector3.Distance(a.position, b.position), l2 = Vector3.Distance(b.position, c.position), d = Mathf.Clamp(Vector3.Distance(a.position, target), Mathf.Abs(l1 - l2) + .01f, (l1 + l2) * .998f);
            Vector3 u = (a.position - b.position).normalized, f = (c.position - b.position).normalized; float now = Vector3.Angle(u, f), need = Mathf.Acos(Mathf.Clamp((l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2), -1, 1)) * Mathf.Rad2Deg;
            Vector3 ax = Vector3.Cross(u, f); if (ax.sqrMagnitude < 1e-8f) ax = Vector3.Cross(u, Vector3.up); b.rotation = Quaternion.AngleAxis(need - now, ax.normalized) * b.rotation;
            a.rotation = Quaternion.FromToRotation(c.position - a.position, target - a.position) * a.rotation; c.rotation = keep;
        }
    }
}
