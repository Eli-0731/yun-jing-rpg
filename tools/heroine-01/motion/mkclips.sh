# 重建全部動作並匯出（出錯就停，不匯出舊的）
D="D:/chengtian/1-進行中/player-trial/tripo_export_v1"; cd "/d/chengtian/4-素材與快取/a1-scene"
python bl.py "$D/clips.log" -b --factory-startup -P "$D/clips_run.py" -- heroine01_anim_v28m.blend clips_a.py clips_b.py clips_c.py clips_d.py clips_e.py clips_f.py clips_g.py clips_s.py >/dev/null
if grep -aq "Error\|line [0-9]*, in" "$D/clips.log"; then grep -a "Error\|line [0-9]*, in" "$D/clips.log"; echo MKCLIPS FAILED; exit 1; fi
grep -a "^MK \(Idle\|Walk\|Run\|Sprint\|Ready\|Draw\|Sheathe\|Emote\)" "$D/clips.log" | cut -c1-130; bash "$D/exp28.sh" anim | head -1 | cut -c1-20
