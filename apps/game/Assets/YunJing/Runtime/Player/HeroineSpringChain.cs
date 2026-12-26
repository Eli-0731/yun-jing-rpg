using UnityEngine;

namespace YunJing
{
    // 12/22 主角試做：長袖、頭髮這種沒有動畫的骨鏈，用簡單的彈簧讓它跟著身體晃（Verlet + 長度約束 + 身體球體碰撞）。
    // 遊戲中每格 LateUpdate 跑；批次截圖時由建置程式呼叫 Step(dt)。
    public sealed class HeroineSpringChain : MonoBehaviour
    {
        public Transform[] bones;
        public float stiffness = .08f, damping = .18f, gravity = 2.5f;
        public Transform[] colliders; public float[] colliderRadius;
        public Transform[] capA, capB; public float[] capRadius;   // 12/22 v2：腿用膠囊（大腿、小腿），裙子被腿推開
        public float maxAngle = 0;   // 12/24 每節最多偏離原本方向幾度（0＝不限）；裙子不會整片飛起來
        public float hang = 0;   // 12/24 長髮：往下垂的比例（0＝跟著骨頭原方向）
        public float[] tailRadius;   // 12/24 每節自己跟身體的最小距離（站姿量的），頭髮不陷進衣服
        Quaternion[] rest; Vector3[] tailDir; float[] len; Vector3[] cur, prev; bool ready;

        void Init()
        {
            int n = bones.Length; rest = new Quaternion[n]; tailDir = new Vector3[n]; len = new float[n]; cur = new Vector3[n]; prev = new Vector3[n];
            for (int i = 0; i < n; i++)
            {
                rest[i] = bones[i].localRotation;
                Vector3 tail = i + 1 < n ? bones[i + 1].position : bones[i].position + (bones[i].position - bones[i - 1].position);
                len[i] = Vector3.Distance(bones[i].position, tail);
                tailDir[i] = Quaternion.Inverse(bones[i].rotation) * (tail - bones[i].position).normalized;
                cur[i] = prev[i] = tail;
            }
            ready = true;
        }

        public void ResetState() { ready = false; }

        void LateUpdate() { if (Application.isPlaying) Step(Time.deltaTime); }

        public void Step(float dt)
        {
            if (bones == null || bones.Length < 2) return;
            if (!ready) Init();
            for (int i = 0; i < bones.Length; i++)
            {
                var b = bones[i]; b.localRotation = rest[i];
                Vector3 dir = b.rotation * tailDir[i]; if (hang > 0) dir = Vector3.Slerp(dir, Vector3.down, i == 0 ? hang * .5f : hang).normalized;
                Vector3 target = b.position + dir * len[i];
                Vector3 vel = (cur[i] - prev[i]) * (1 - damping);
                Vector3 next = cur[i] + vel + (target - cur[i]) * stiffness + Vector3.down * gravity * dt * dt;
                if (maxAngle > 0)
                {
                    Vector3 want = dir, got = next - b.position; float an = Vector3.Angle(want, got);
                    if (an > maxAngle) next = b.position + Vector3.Slerp(want, got.normalized, maxAngle / an) * len[i];
                }
                if (colliders != null)
                    for (int c = 0; c < colliders.Length; c++)
                    {
                        if (colliders[c] == null) continue;
                        Vector3 d = next - colliders[c].position; float r = colliderRadius[c] + .015f;
                        if (d.sqrMagnitude < r * r) next = colliders[c].position + d.normalized * r;
                    }
                if (capA != null)
                    for (int c = 0; c < capA.Length; c++)
                    {
                        if (capA[c] == null || capB[c] == null) continue;
                        Vector3 a = capA[c].position, ab = capB[c].position - a;
                        float u = Mathf.Clamp01(Vector3.Dot(next - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-6f));
                        Vector3 q = a + ab * u, d = next - q; float r = tailRadius != null && tailRadius.Length == bones.Length ? tailRadius[i] : capRadius[c] + .01f;
                        if (d.sqrMagnitude < r * r) next = q + (d.sqrMagnitude > 1e-8f ? d.normalized : b.rotation * tailDir[i]) * r;
                    }
                if (capA != null && (tailRadius == null || tailRadius.Length == 0))   // 12/24 骨節中段也不能穿過腿
                    for (int c = 0; c < capA.Length; c++)
                    {
                        if (capA[c] == null || capB[c] == null) continue;
                        Vector3 mid = (b.position + next) * .5f, a = capA[c].position, ab = capB[c].position - a;
                        float u = Mathf.Clamp01(Vector3.Dot(mid - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-6f)); Vector3 q = a + ab * u, d = mid - q; float r = capRadius[c];
                        if (d.sqrMagnitude < r * r && d.sqrMagnitude > 1e-8f) next += d.normalized * (r - d.magnitude) * 2f;
                    }
                next = b.position + (next - b.position).normalized * len[i];
                prev[i] = cur[i]; cur[i] = next;
                b.rotation = Quaternion.FromToRotation(b.rotation * tailDir[i], next - b.position) * b.rotation;
            }
        }
    }
}
