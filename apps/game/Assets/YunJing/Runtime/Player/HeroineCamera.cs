using UnityEngine;
using UnityEngine.InputSystem;

namespace YunJing
{
    // 主角跟隨鏡頭：比舊的近、低；被擋住時先抬高找得到人的角度，不會縮進頭裡；跑步時慢慢轉到背後。右鍵拖曳轉視角、滾輪拉遠近
    [DefaultExecutionOrder(100)]
    public sealed class HeroineCamera : MonoBehaviour
    {
        public float distance = 4.4f, minDistance = 2.4f, maxDistance = 8f, pitch = 12f, yaw = 90f, sensitivity = .18f, height = 1.15f;
        Transform target; CharacterController body; Vector3 focus, lastPos; float dist, lift; bool ready;
        readonly RaycastHit[] hits = new RaycastHit[24];

        void OnDisable() => Shader.SetGlobalVector("_HeroFade", Vector4.zero);
        public void SetTarget(Transform t) { target = t; body = t ? t.GetComponent<CharacterController>() : null; ready = false; if (t) yaw = t.eulerAngles.y; }

        void LateUpdate()
        {
            if (!target) return; Shader.SetGlobalVector("_HeroFade", new Vector4(target.position.x, target.position.y + 1.1f, target.position.z, 1)); Shader.SetGlobalFloat("_HeroFrame", Time.frameCount % 64);
            float dt = Time.deltaTime; var m = Mouse.current; bool drag = false;
            if (m != null)
            {
                if (m.rightButton.isPressed) { var d = m.delta.ReadValue(); yaw += d.x * sensitivity; pitch -= d.y * sensitivity; drag = true; }
                distance = Mathf.Clamp(distance - m.scroll.ReadValue().y * .008f, minDistance, maxDistance);
            }
            pitch = Mathf.Clamp(pitch, -8f, 60f);
            var want = target.position + Vector3.up * height; if (!ready) { focus = want; dist = distance; lastPos = target.position; ready = true; }
            // 往側面或前面跑時，鏡頭慢慢轉到背後；朝鏡頭跑（按 S）不轉，才不會繞圈
            var mv = Vector3.ProjectOnPlane(target.position - lastPos, Vector3.up) / Mathf.Max(dt, 1e-4f); lastPos = target.position;
            if (!drag && mv.magnitude > 1f) { float diff = Mathf.DeltaAngle(yaw, Quaternion.LookRotation(mv).eulerAngles.y); if (Mathf.Abs(diff) < 130f) yaw += diff * (1 - Mathf.Exp(-.7f * dt)); }
            focus = Vector3.Lerp(focus, want, 1 - Mathf.Exp(-9f * dt));
            // 找看得到人的位置：先抬高，還是不行就繞到旁邊
            // （每格只試 2 個角度，整輪試完才換結論；目前的角度還看得到人就不用找）
            float need = Mathf.Min(distance, 3f), here = Free(pitch + lift, yaw + side);
            // 竹柱、籃子這種沒碰撞的東西：擋住她超過 0.3 秒才繞開（跑過一根柱子不會亂晃），也不會把鏡頭往前推
            thin = Thin(pitch, yaw) < need ? Mathf.Min(thin + dt, .6f) : Mathf.Max(0, thin - dt * .6f); bool dodge = thin > .3f;
            float flat = Mathf.Abs(lift) + Mathf.Abs(side) < 1f ? here : Free(pitch, yaw); if (dodge) flat = Mathf.Min(flat, Thin(pitch, yaw));
            if (flat >= need) { bestLift = bestSide = 0; best = flat; scan = 0; sBest = 0; }
            else for (int k = 0; k < 2; k++)
            {
                float up = Try[scan].x, sd = Try[scan].y; if (pitch + up <= 65f) { float free = Free(pitch + up, yaw + sd); if (dodge) free = Mathf.Min(free, Thin(pitch + up, yaw + sd)); if (free > sBest + .4f) { sBest = free; sLift = up; sSide = sd; } }
                scan++; if (sBest >= need || scan >= Try.Length) { bestLift = sLift; bestSide = sSide; best = sBest; scan = 0; sBest = 0; break; }
            }
            lift = Mathf.Lerp(lift, bestLift, 1 - Mathf.Exp(-5f * dt)); side = Mathf.Lerp(side, bestSide, 1 - Mathf.Exp(-4f * dt));
            // 轉過去的途中也不能穿牆：以現在這個角度真的有多遠為準
            float goal = Mathf.Clamp(here, .35f, distance);
            dist = goal < dist ? Mathf.Max(goal, Mathf.Lerp(dist, goal, 1 - Mathf.Exp(-30f * dt)) - .02f) : Mathf.Lerp(dist, goal, 1 - Mathf.Exp(-3f * dt));
            var back = Quaternion.Euler(pitch + lift, yaw + side, 0) * Vector3.back; transform.position = focus + back * dist; transform.rotation = Quaternion.LookRotation(-back, Vector3.up);
            // 大招專用鏡頭；結束後停在她正面，敵人在她身後
            if (!hero) { hero = target.GetComponent<HeroinePlayer>(); lens = GetComponent<Camera>(); }
            if (hero)
            {
                if (hero.Cine(out var cp, out var cl, out float cf, out float cw)) { yaw = hero.ExitYaw; pitch = Mathf.Lerp(pitch, 10, 1 - Mathf.Exp(-6f * dt)); if (cw > .99f) { side = lift = bestSide = bestLift = 0; scan = 0; sBest = 0; focus = want; dist = distance; } transform.position = Vector3.Lerp(transform.position, cp, cw); transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(cl - cp), cw); if (lens) lens.fieldOfView = Mathf.Lerp(lens.fieldOfView, cf, cw); }
                transform.position += hero.Shake(dt);
            }
            // 太近就先不畫她（只留影子），免得看到頭裡面
            bool near = dist < 1.1f; if (near != hidden) { hidden = near; foreach (var r in target.GetComponentsInChildren<Renderer>()) r.shadowCastingMode = near && !(r is MeshRenderer && r.name == "SlashTrail") ? UnityEngine.Rendering.ShadowCastingMode.ShadowsOnly : r.name == "SlashTrail" ? UnityEngine.Rendering.ShadowCastingMode.Off : UnityEngine.Rendering.ShadowCastingMode.On; }
        }
        static readonly Vector2[] Try = { new(0, 0), new(8, 0), new(0, 32), new(0, -32), new(8, 32), new(8, -32), new(0, 65), new(0, -65), new(18, 0), new(16, 45), new(16, -45), new(0, 100), new(0, -100), new(28, 0), new(26, 60), new(26, -60), new(40, 0), new(40, 60), new(40, -60) };   // (抬高, 往旁邊)：先繞旁邊，抬高是最後手段
        HeroinePlayer hero; Camera lens; float side, bestLift, bestSide, best, sBest, sLift, sSide; int scan; bool hidden;

        float thin; float Thin(float p, float y) => CamBlockGrid.I ? CamBlockGrid.I.Free(focus, Quaternion.Euler(p, y, 0) * Vector3.back, distance, .55f) : distance;
        float Free(float p, float y)
        {
            var back = Quaternion.Euler(p, y, 0) * Vector3.back; float d = distance; int n = Physics.SphereCastNonAlloc(focus, .16f, back, hits, distance, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++) { if (hits[i].distance <= 0 || hits[i].collider.transform.IsChildOf(target) || hits[i].collider.GetComponent<HeroineTarget>()) continue; d = Mathf.Min(d, hits[i].distance - .1f); }
            return d;
        }
    }
}
