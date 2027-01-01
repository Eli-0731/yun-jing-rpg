using UnityEngine;

namespace YunJing
{
    // 測試用：記下主角撞到什麼（只有 -herotest 時才會掛上）
    public sealed class HeroHitLog : MonoBehaviour
    {
        public string last = ""; void OnControllerColliderHit(ControllerColliderHit h) { if (h.normal.y > .7f) return; var c = h.collider; last = $"{c.transform.parent?.parent?.name}/{c.transform.parent?.name}/{c.name} n {h.normal} at {h.point} dir {h.moveDirection} b {c.bounds.size}"; }
    }
}
