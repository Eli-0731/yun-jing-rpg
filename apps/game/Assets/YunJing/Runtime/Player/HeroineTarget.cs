using System.Collections.Generic;
using UnityEngine;

namespace YunJing
{
    // 練習靶：被砍到會往後晃、彈回來。只是畫面試做，沒有血量。
    public sealed class HeroineTarget : MonoBehaviour
    {
        public static readonly List<HeroineTarget> All = new List<HeroineTarget>();
        public float radius = .2f, chest = 1.25f;
        Vector2 tilt, vel; Quaternion rest; bool ready;
        void OnEnable() { if (!All.Contains(this)) All.Add(this); }
        void OnDisable() { All.Remove(this); }
        void Update() { Step(Time.deltaTime); }
        public Vector3 Chest => transform.position + Vector3.up * chest;
        public void Strike(Vector3 dir, float power) { vel += new Vector2(dir.x, dir.z) * power; }
        public void Step(float dt)
        {
            if (!ready) { rest = transform.rotation; ready = true; }
            for (int i = 0; i < 4; i++) { float h = dt / 4; vel += (-tilt * 210f - vel * 7f) * h; tilt += vel * h; }
            transform.rotation = Quaternion.AngleAxis(tilt.magnitude, new Vector3(tilt.y, 0, -tilt.x).normalized) * rest;
        }
        // 前方最近、夠得到的靶
        public static HeroineTarget Ahead(Vector3 p, Vector3 fwd, float reach)
        {
            HeroineTarget best = null; float bd = reach;
            foreach (var t in All) { if (!t) continue; var d = Vector3.ProjectOnPlane(t.transform.position - p, Vector3.up); if (d.magnitude < bd && Vector3.Dot(d.normalized, fwd) > .5f) { bd = d.magnitude; best = t; } }
            return best;
        }
    }
}
