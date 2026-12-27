"""gen_sfx.py — S3-17 V1 100% Real CC0 Studio Foley (`studio_sfx_engine`, 0 synth violations, <= 340 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_voice as V  # noqa: E402
from studio_sfx_engine import (  # noqa: E402
    SR,
    place_bed,
    place_foley,
    place_layered,
    set_episode_samples_dir,
)
from studio_v4_audio_punch import (  # noqa: E402
    apply_room_acoustic_reverb,
    enforce_climax_silence_drop,
    layer_climax_ending_foley,
)

SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _t(ev_key: str, default_f: int) -> float:
    return float(V.EV.get(ev_key, default_f)) / float(V.FPS)


def _enforce_pivot_breath(buf: np.ndarray) -> None:
    """Drop SFX cleanly to 0.00000 across the pre-burst tension breath inside the 300ms pivot silence."""
    n_tot = len(buf)
    s0 = max(0, min(n_tot, int(round(_t("bgm_silence_start", 924) * SR))))
    s_hit = max(s0, min(n_tot, int(round((_t("bgm_resume", 942) - 0.025) * SR))))
    fade = int(round(0.014 * SR))
    if s0 > fade:
        buf[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    buf[s0:s_hit] = 0.0


def _write_sfx_wav(buf: np.ndarray, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_fi = int(round(0.0008 * SR))  # Preserve 0ms opening 9mm Glock transient!
    n_fo = int(round(0.140 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    _enforce_pivot_breath(buf)
    buf = np.tanh(buf * 1.14).astype(np.float32)
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.94:
        buf = buf * (0.94 / pk)
    _enforce_pivot_breath(buf)
    pk_out = float(np.max(np.abs(buf)))
    pcm = np.clip(buf * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return pk_out


def build_sfx_stem(out_wav: Path = SFX_WAV) -> Path:
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(V.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_sil0 = _t("bgm_silence_start", 924)  # 15.4000s
    t_res = _t("bgm_resume", 942)          # 15.7000s

    # Subtle open-air shooting range breeze split cleanly around exact 300ms pivot silence
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_sil0 - 0.02, gain=0.006, lo=110.0, hi=680.0, fade_s=0.14, rate=0.62)
    place_bed(buf, "wind_rush_freefall.wav", t_res + 0.04, V.DURATION_S - 0.08, gain=0.006, lo=110.0, hi=650.0, fade_s=0.14, rate=0.62)

    # 1. SHOT 1 HOOK (f2 / 0.00s, 0ms attack, SPEECH-FREE 0.00..0.46s!): GOYAL S MO Glock 9mm + slide + brass
    place_foley(buf, "gun_click_sear.wav", 0.000, gain=0.66, rate=1.12, pan=-0.10, reverb=0.08, fade_in=0.0002)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.00, "sub_hz": 52.0, "sub_gain": 0.62, "fade_in": 0.0002, "pan": -0.04},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.42, "rate": 1.12, "lp": 340.0, "dur": 0.24, "fade_in": 0.0008, "pan": -0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.70, "rate": 1.20, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": -0.16},
    ], 0.002, master_gain=0.96, reverb=0.16)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_1", 16), gain=0.64, rate=1.12, hp=520.0, dur=0.22, pan=-0.24, reverb=0.14, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", 0.34, gain=0.56, rate=1.08, dur=0.38, pan=0.08, reverb=0.10, fade_in=0.001)

    # 2. BEAT 1B: SOLID BRICK CRACK (f108) vs SINGLE SANDBAG DEAD-STOP THUD (f168)
    place_layered(buf, [
        {"name": "concrete_crush.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.08, "hp": 180.0, "dur": 0.44, "pan": -0.22, "fade_in": 0.0005},
        {"name": "glass_crack_impact.wav", "offset_ms": 3.0, "gain": 0.56, "rate": 0.88, "bp": (550.0, 4600.0), "dur": 0.24, "pan": -0.18, "fade_in": 0.0005},
        {"name": "debris_fall_dirt.wav", "offset_ms": 28.0, "gain": 0.62, "rate": 1.04, "dur": 0.42, "pan": -0.26, "fade_in": 0.004},
    ], _t("brick_hit_1", 108), master_gain=0.82, reverb=0.14)
    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 0.78, "lp": 640.0, "sub_hz": 46.0, "sub_gain": 0.52, "dur": 0.22, "pan": 0.16, "fade_in": 0.0008},
        {"name": "debris_fall_dirt.wav", "offset_ms": 8.0, "gain": 0.48, "rate": 1.18, "bp": (350.0, 4200.0), "dur": 0.28, "pan": 0.18, "fade_in": 0.002},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 4.0, "gain": 0.42, "rate": 0.92, "lp": 1800.0, "dur": 0.18, "pan": 0.12, "fade_in": 0.001},
    ], _t("sandbag_stop_1", 168), master_gain=0.82, reverb=0.10)

    # 3. BEAT 1C: RIGID BRICK CHIPPING APART UNDER REPEATED GUNFIRE (f234, f282, f324)
    for ev_k, df, g_m, rt in (("brick_hit_2", 234, 0.74, 1.12), ("brick_hit_3", 282, 0.78, 1.02), ("brick_shatter", 324, 0.86, 0.94)):
        place_layered(buf, [
            {"name": "concrete_crush.wav", "offset_ms": 0.0, "gain": 0.88, "rate": rt, "hp": 150.0, "dur": 0.36, "pan": -0.18, "fade_in": 0.0005},
            {"name": "debris_fall_dirt.wav", "offset_ms": 18.0, "gain": 0.64, "rate": rt + 0.06, "dur": 0.38, "pan": -0.22, "fade_in": 0.003},
            {"name": "wood_creak_snap.wav", "offset_ms": 4.0, "gain": 0.46, "rate": 1.32, "bp": (800.0, 5200.0), "dur": 0.16, "pan": -0.10, "fade_in": 0.0006},
        ], _t(ev_k, df), master_gain=g_m, reverb=0.14)

    # 4. BEAT 2: SHOT 2 + 40-DEG BULLET-CAM + BURLAP ENTRY (f366..482)
    t_s2 = _t("shot2_fire", 366)
    place_foley(buf, "gun_click_sear.wav", t_s2 - 0.022, gain=0.58, rate=1.14, pan=0.12, reverb=0.06, fade_in=0.0003)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.02, "sub_hz": 52.0, "sub_gain": 0.54, "fade_in": 0.0002, "pan": 0.06},
        {"name": "gun_cock_slide.wav", "offset_ms": 20.0, "gain": 0.60, "rate": 1.22, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": 0.16},
    ], t_s2, master_gain=0.80, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_2", 380), gain=0.52, rate=1.14, hp=520.0, dur=0.22, pan=0.24, reverb=0.12, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", _t("bullet_cam_2", 386), gain=0.68, rate=1.04, dur=0.48, pan=-0.06, reverb=0.10, fade_in=0.001)
    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.14, "bp": (220.0, 3800.0), "dur": 0.22, "fade_in": 0.0006},
        {"name": "punch_hit_heavy.wav", "offset_ms": 4.0, "gain": 0.78, "rate": 0.86, "lp": 720.0, "sub_hz": 48.0, "sub_gain": 0.44, "dur": 0.20, "fade_in": 0.001},
    ], _t("bag_entry", 482), master_gain=0.78, reverb=0.10)

    # 5. BEATS 3 & 4: X-RAY QUARTZ FRICTION CHAINS & 4.9-INCH DEAD STOP (f487..858)
    t_xr0, t_stp = _t("xray_start", 487), _t("bullet_stop", 822)
    place_bed(buf, "debris_fall_dirt.wav", t_xr0, t_stp, gain=0.075, lo=420.0, hi=4800.0, fade_s=0.20, rate=1.12)
    for si in range(10):
        u = si / 9.0
        ts = t_xr0 + 0.10 + (t_stp - t_xr0 - 0.18) * (u ** 1.16)
        pan_x = -0.18 if (si % 2 == 0) else 0.18
        place_foley(buf, "concrete_crush.wav", ts, gain=0.26 - 0.008 * si, rate=1.42 - 0.04 * si, bp=(480.0, 4200.0), dur=0.14, pan=pan_x, fade_in=0.002)
    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.72, "lp": 540.0, "sub_hz": 44.0, "sub_gain": 0.54, "dur": 0.26, "fade_in": 0.001},
        {"name": "cinema_sub_drop.wav", "offset_ms": 4.0, "gain": 0.58, "rate": 0.90, "lp": 170.0, "dur": 0.46, "fade_in": 0.003},
    ], t_stp, master_gain=0.82, reverb=0.10)
    place_foley(buf, "cinema_riser_tension.wav", t_sil0 - 1.40, gain=0.34, rate=1.08, bp=(160.0, 3200.0), dur=1.36, fade_out=0.03, reverb=0.08)

    # 6. BEAT 5: EXACT 300ms SILENCE -> DRY SEAR CLICK -> 3-ROUND RAPID BURST SAME HOLE (f942, f972, f1002)
    place_foley(buf, "gun_click_sear.wav", t_res - 0.020, gain=0.72, rate=1.18, pan=0.0, reverb=0.06, fade_in=0.0002)
    for idx, b_key in enumerate(("burst_shot_1", "burst_shot_2", "burst_shot_3")):
        tb = _t(b_key, 942 + idx * 30)
        place_layered(buf, [
            {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 0.99 + 0.02 * idx, "sub_hz": 50.0, "sub_gain": 0.56, "fade_in": 0.0002, "pan": -0.06 + 0.06 * idx},
            {"name": "fabric_whip_flapping.wav", "offset_ms": 14.0, "gain": 0.62, "rate": 1.18 + 0.05 * idx, "bp": (260.0, 4400.0), "dur": 0.18, "fade_in": 0.001},
            {"name": "paper_shred_pop_0ms.wav", "offset_ms": 16.0, "gain": 0.56, "rate": 1.04, "dur": 0.14, "fade_in": 0.0005},
        ], tb, master_gain=0.84, reverb=0.14)
        place_foley(buf, "brass_casing_drop.wav", tb + 0.22, gain=0.46, rate=1.10 + 0.03 * idx, hp=560.0, dur=0.18, pan=0.22, reverb=0.12)

    # 7. BEAT 6 & 7: SAND WATERFALL DRAINING SHIELD (f1044..1172) + LIMP SACK COLLAPSE + DEADPAN BRICK GLANCE
    t_pour0, t_pour1 = _t("sand_pour_start", 1044), _t("sack_collapse_end", 1172)
    place_bed(buf, "debris_fall_dirt.wav", t_pour0, t_pour1 + 0.15, gain=0.14, lo=340.0, hi=5600.0, fade_s=0.18, rate=1.16)
    place_bed(buf, "smoke_hiss_vent.wav", t_pour0 + 0.08, t_pour1, gain=0.055, lo=1100.0, hi=6400.0, fade_s=0.22, rate=1.08)
    place_foley(buf, "fabric_whip_flapping.wav", _t("hero_glance_brick", 1308), gain=0.28, rate=0.82, lp=1400.0, dur=0.34, pan=-0.16, reverb=0.06, fade_in=0.020)

    # 8. V4 AUDIO PUNCH: CLIMAX ENDING FOLEY + OUTDOOR RANGE REVERB + EXACT CLIMAX SILENCE DROP
    layer_climax_ending_foley(buf, SR, "how-many-sandbags-stop-bullet", V.EV, V.DURATION_S)
    buf = apply_room_acoustic_reverb(buf, SR, room_type="outdoor_range", wet=0.14)
    enforce_climax_silence_drop(None, buf, SR, t_sil0, drop_dur_s=0.280)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] S3-17 V4 100% Real-Foley + Outdoor Range Reverb + Climax Punch -> {out_wav.name} ({V.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
