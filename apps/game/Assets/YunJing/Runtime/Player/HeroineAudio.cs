using System.Collections.Generic;
using UnityEngine;

namespace YunJing
{
    // 主角音效（12/25，sound/synth.py 合成）。每個動作在第幾秒出什麼聲音寫在 Cues；命中、腳步由控制器呼叫。M 鍵靜音
    public sealed class HeroineAudio : MonoBehaviour
    {
        public AudioClip[] clips; [Range(0, 1)] public float volume = .85f; public bool mute;
        public static System.Action<string, float, float> Log;   // 批次拍片：記下幾秒播了什麼，之後混進影片
        readonly Dictionary<string, List<AudioClip>> map = new Dictionary<string, List<AudioClip>>(); readonly Dictionary<string, int> last = new Dictionary<string, int>(); AudioSource[] pool; int next; readonly System.Random rnd = new System.Random(5);
        readonly string[] nm = new string[2]; readonly float[] tm = { -1, -1 };

        static readonly Dictionary<string, (float t, string id, float v, float p)[]> Cues = new Dictionary<string, (float, string, float, float)[]>
        {
            ["Slash1"] = new[] { (.11f, "swing", .85f, 1f), (.10f, "cloth", .8f, 1f) },
            ["Slash2"] = new[] { (.14f, "swing", .85f, 1.06f), (.12f, "cloth", .8f, 1f), (.345f, "swing", .9f, .94f) },
            ["Slash3"] = new[] { (.09f, "swing", .9f, .96f), (.08f, "cloth", .8f, 1f), (.47f, "ice_grow", .45f, 1.12f) },
            ["Slash4"] = new[] { (.02f, "cloth_spin", .55f, 1.15f), (.085f, "swing", .95f, .92f) },
            ["Slash5"] = new[] { (.05f, "swing", .95f, 1.10f), (.04f, "cloth", .8f, 1f) },
            ["Slash6"] = new[] { (.04f, "jump", .6f, 1f), (.12f, "cloth_spin", .7f, 1.1f), (.44f, "swing_heavy", 1f, 1f), (.66f, "land", .7f, .95f), (.78f, "ice_grow", .5f, .95f) },
            ["SlashDash"] = new[] { (0f, "dodge", .7f, 1.05f), (.085f, "swing", 1f, .9f) },
            ["Heavy"] = new[] { (.05f, "cloth", .9f, .9f), (.52f, "swing_heavy", 1f, .95f), (.72f, "ice_grow", .55f, .9f) },
            ["AirPlunge"] = new[] { (0f, "swing_heavy", .7f, 1.15f) }, ["PlungeLand"] = new[] { (0f, "land", 1f, .8f), (0f, "ice_break", .8f, .9f) },
            ["Parry"] = new[] { (0f, "swing", .7f, 1.1f), (.04f, "parry", .8f, 1f) },
            ["Skill"] = new[] { (0f, "cloth", 1f, .9f), (.09f, "skill_up", .95f, 1f), (.30f, "ice_grow", .75f, 1f), (.42f, "cloth_spin", .8f, 1f), (.88f, "ice_break", .5f, 1.1f), (.885f, "skill_cross", 1f, 1f), (.96f, "land", .7f, .9f), (1.00f, "ice_grow", .5f, 1.1f), (1.84f, "ice_break", .35f, 1.15f) },
            ["Burst"] = new[] { (.05f, "swing_heavy", .9f, 1.05f), (.03f, "cloth_spin", .6f, 1.1f), (.50f, "ult_dash", 1f, 1f), (.52f, "ult_domain", .85f, 1f), (.63f, "ice_field", .8f, 1f), (1.36f, "ult_wipe", .75f, 1f), (1.76f, "swing", .8f, .9f), (1.87f, "ult_bloom", 1f, 1f), (2.17f, "ice_shatter", .8f, 1f) },
            ["Dodge"] = new[] { (0f, "dodge", .8f, 1f) }, ["DodgeBack"] = new[] { (0f, "dodge", .7f, 1.08f) }, ["JumpStart"] = new[] { (0f, "jump", .8f, 1f) }, ["AirJump"] = new[] { (0f, "jump", .9f, 1.12f), (.02f, "cloth", .9f, 1f) }, ["Land"] = new[] { (0f, "land", .7f, 1f) }, ["Halt"] = new[] { (.05f, "cloth", 1f, .9f) },
            ["Draw"] = new[] { (.235f, "sword_draw", .85f, 1f) }, ["Sheathe"] = new[] { (.685f, "sword_sheathe", .8f, 1f) }, ["Flourish"] = new[] { (.35f, "flourish", .9f, 1f) },
        };

        void Init()
        {
            if (map.Count > 0 || clips == null) return; foreach (var c in clips) { if (!c) continue; var id = System.Text.RegularExpressions.Regex.Replace(c.name, "_\\d+$", ""); if (!map.TryGetValue(id, out var l)) map[id] = l = new List<AudioClip>(); l.Add(c); }
            if (!Application.isPlaying) return; pool = new AudioSource[16];
            for (int i = 0; i < pool.Length; i++) { var s = pool[i] = gameObject.AddComponent<AudioSource>(); s.playOnAwake = false; s.spatialBlend = .45f; s.minDistance = 4; s.maxDistance = 60; s.rolloffMode = AudioRolloffMode.Logarithmic; s.dopplerLevel = 0; }
        }
        public void Play(string id, float v = 1, float p = 1)
        {
            Init(); if (!map.TryGetValue(id, out var l)) return; int k = rnd.Next(l.Count); if (l.Count > 1 && last.TryGetValue(id, out int o) && o == k) k = (k + 1) % l.Count; last[id] = k; p *= 1 + ((float)rnd.NextDouble() - .5f) * (l.Count > 1 ? .07f : .02f); v *= 1 - (float)rnd.NextDouble() * .10f;
            Log?.Invoke(l[k].name, v, p); if (pool == null || mute) return; var s = pool[next]; for (int i = 0; i < pool.Length && s.isPlaying; i++) { next = (next + 1) % pool.Length; s = pool[next]; } next = (next + 1) % pool.Length; s.clip = l[k]; s.volume = v * volume; s.pitch = p; s.Play();
        }
        // slot 0 = 全身動作、1 = 上半身（拔劍收劍）；t 是動作播到第幾秒
        public void Cue(int slot, string name, float t)
        {
            if (name != nm[slot]) { nm[slot] = name; tm[slot] = -1; } else if (t < tm[slot] - .15f) tm[slot] = -1; if (name == null) return; float a = tm[slot]; tm[slot] = t; if (!Cues.TryGetValue(name.StartsWith("Halt") ? "Halt" : name, out var L)) return; foreach (var q in L) if (a < q.t && t >= q.t) Play(q.id, q.v, q.p);
        }
        int hard = -1; float since;
        public void Step(float speed)   // 腳落地
        {
            float k = Mathf.InverseLerp(.8f, 4.6f, speed); bool stone = true; if (Application.isPlaying && Physics.Raycast(transform.position + Vector3.up * .5f, Vector3.down, out var h, 1.2f, ~0, QueryTriggerInteraction.Ignore)) { Ground = h.collider.transform.parent ? h.collider.transform.parent.name : h.collider.name; stone = !System.Text.RegularExpressions.Regex.IsMatch(Ground, "Terrain|Soil|Grass|Dirt|Bank|Bed|Earth|Hill|Road"); }
            Steps++; Play(stone ? "step_stone" : "step_soft", Mathf.Lerp(.75f, 1f, k)); if (k > .5f) Play("cloth", Mathf.Lerp(.3f, .75f, k));
        }
        [System.NonSerialized] public int Steps; [System.NonSerialized] public string Ground = "";
    }
}
