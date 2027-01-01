using UnityEngine;

namespace YunJing
{
    // 鏡頭遮擋格：竹柱、籃子、布棚沒有碰撞，鏡頭會不知道自己被擋住。建場景時把廣場附近的東西存成 20 公分的格子，鏡頭只拿來「挑位置」，不拿來擋人
    public sealed class CamBlockGrid : MonoBehaviour
    {
        public static CamBlockGrid I; public Vector3 origin; public float size = .2f; public int nx, ny, nz; [HideInInspector] public byte[] bits;
        void OnEnable() { I = this; } void OnDisable() { if (I == this) I = null; }
        public bool At(Vector3 p)
        {
            p = (p - origin) / size; int x = Mathf.FloorToInt(p.x), y = Mathf.FloorToInt(p.y), z = Mathf.FloorToInt(p.z); if (x < 0 || y < 0 || z < 0 || x >= nx || y >= ny || z >= nz) return false; int i = (y * nz + z) * nx + x; return (bits[i >> 3] >> (i & 7) & 1) != 0;
        }
        public float Free(Vector3 a, Vector3 dir, float max, float from) { for (float d = from; d < max; d += .1f) if (At(a + dir * d)) return d; return max; }
        // 從 a 看不看得到 b（b 前面 end 公尺不算，免得把她自己貼著的東西算進去）
        public static bool See(Vector3 a, Vector3 b, float end = .45f) { if (!I) return true; var d = b - a; float L = d.magnitude - end; return L <= .15f || I.Free(a, d.normalized, L, 0) >= L; }
    }
}
