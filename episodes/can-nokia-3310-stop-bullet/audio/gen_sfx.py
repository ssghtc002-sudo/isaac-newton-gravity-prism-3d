"""gen_sfx.py — S3-21 V1 100% Real CC0 Studio Foley (`studio_sfx_engine`, 0 synth violations, <= 340 lines)."""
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
from studio_audio_dsp import mix_into_buffer  # noqa: E402
from studio_sfx_engine import (  # noqa: E402
    SR,
    load_foley,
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


def _place_reversed_foley(
    buf: np.ndarray,
    name: str,
    t_s: float,
    gain: float = 0.70,
    rate: float = 1.0,
    bp: tuple[float, float] | None = None,
    hp: float | None = None,
    lp: float | None = None,
    dur: float | None = None,
    fade_in: float = 0.008,
    fade_out: float = 0.015,
) -> None:
    """Place a time-reversed real recorded Foley clip for coaxial time-rewind (zero synthesis)."""
    sig = load_foley(name, rate=rate, hp=hp, lp=lp, bp=bp, dur=dur, fade_in=fade_out, fade_out=fade_in)
    rev = sig[::-1].copy()
    mix_into_buffer(buf, rev, int(round(t_s * SR)), gain=gain)


def _enforce_pre_catch_breath(buf: np.ndarray) -> None:
    """Drop SFX cleanly to 0.00000 across the pre-catch breath right before f1110 Phone #3 stop."""
    n_tot = len(buf)
    s0 = max(0, min(n_tot, int(round(_t("bgm_silence_start", 1098) * SR))))
    s_hit = max(s0, min(n_tot, int(round((_t("bullet_stop", 1110) - 0.008) * SR))))
    fade = int(round(0.016 * SR))
    if s0 > fade:
        buf[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    buf[s0:s_hit] = 0.0


def _write_sfx_wav(buf: np.ndarray, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_fi = int(round(0.0008 * SR))  # Preserve 0ms opening 9mm Glock transient!
    n_fo = int(round(0.140 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    _enforce_pre_catch_breath(buf)
    buf = np.tanh(buf * 1.15).astype(np.float32)
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.94:
        buf = buf * (0.94 / pk)
    _enforce_pre_catch_breath(buf)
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

    t_sil0 = _t("bgm_silence_start", 1098)  # 18.3000s
    t_res = _t("bgm_resume", 1116)          # 18.6000s

    # Subtle ballistic workshop room tone split cleanly around exact 300ms silence
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_sil0 - 0.02, gain=0.005, lo=85.0, hi=480.0, fade_s=0.14, rate=0.52)
    place_bed(buf, "wind_rush_freefall.wav", t_res + 0.04, V.DURATION_S - 0.08, gain=0.005, lo=85.0, hi=460.0, fade_s=0.14, rate=0.52)

    # 1. SHOT 1 HOOK (f2 / 0.00s, 0ms attack, SPEECH-FREE 0.00..0.46s!): ZEV Glock 9mm + slide + brass
    place_foley(buf, "gun_click_sear.wav", 0.000, gain=0.66, rate=1.12, pan=-0.12, reverb=0.06, fade_in=0.0002)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.00, "sub_hz": 52.0, "sub_gain": 0.62, "fade_in": 0.0002, "pan": -0.05},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.44, "rate": 1.12, "lp": 340.0, "dur": 0.24, "fade_in": 0.0008, "pan": -0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.72, "rate": 1.20, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": -0.18},
    ], 0.002, master_gain=0.96, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_1", 16), gain=0.66, rate=1.12, hp=520.0, dur=0.22, pan=-0.26, reverb=0.14, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", 0.34, gain=0.56, rate=1.08, dur=0.40, pan=0.08, reverb=0.10, fade_in=0.001)

    # 2. SINGLE NOKIA 3310 CLAMP & SHRED (single_nokia_hit=f216, exit=f240, pcb_shred_peak=f372)
    place_foley(buf, "metal_latch_snap.wav", 1.55, gain=0.42, rate=1.08, bp=(260.0, 4200.0), dur=0.14, pan=-0.10, reverb=0.08)
    place_layered(buf, [
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.14, "bp": (300.0, 5600.0), "dur": 0.26, "pan": -0.08, "fade_in": 0.0004},
        {"name": "car_crash_crunch.wav", "offset_ms": 4.0, "gain": 0.78, "rate": 1.28, "bp": (180.0, 4400.0), "sub_hz": 58.0, "sub_gain": 0.42, "dur": 0.28, "pan": 0.06, "fade_in": 0.0006},
        {"name": "electric_spark_zap.wav", "offset_ms": 14.0, "gain": 0.64, "rate": 1.18, "hp": 600.0, "dur": 0.22, "pan": 0.14, "fade_in": 0.001},
    ], _t("single_nokia_hit", 216), master_gain=0.88, reverb=0.12)
    place_layered(buf, [
        {"name": "glass_shatter_heavy.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 1.24, "bp": (420.0, 6200.0), "dur": 0.30, "pan": 0.10},
        {"name": "debris_fall_dirt.wav", "offset_ms": 38.0, "gain": 0.50, "rate": 1.32, "bp": (360.0, 5200.0), "dur": 0.36, "pan": 0.18},
    ], _t("single_nokia_exit", 240), master_gain=0.76, reverb=0.12)
    place_layered(buf, [
        {"name": "wood_creak_snap.wav", "offset_ms": 0.0, "gain": 0.44, "rate": 1.48, "bp": (480.0, 5200.0), "dur": 0.18, "pan": -0.10},
        {"name": "electric_spark_zap.wav", "offset_ms": 20.0, "gain": 0.40, "rate": 1.32, "hp": 720.0, "dur": 0.18, "pan": 0.12},
    ], _t("pcb_shred_peak", 372), master_gain=0.68, reverb=0.10)

    # 3. COAXIAL TIME REWIND (rewind_start=f488..rewind_end=f548): reversed whoosh/shatter + Glock re-cock
    t_rew0, t_rew1 = _t("rewind_start", 488), _t("rewind_end", 548)
    place_foley(buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.64, rate=1.22, bp=(220.0, 4800.0), dur=0.46, pan=-0.10, reverb=0.12)
    _place_reversed_foley(buf, "glass_shatter_heavy.wav", t_rew0 + 0.10, gain=0.58, rate=1.32, bp=(360.0, 5800.0), dur=0.44)
    _place_reversed_foley(buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.34, gain=0.68, rate=1.26, bp=(260.0, 5200.0), dur=0.48)
    place_foley(buf, "gun_cock_slide.wav", t_rew1 - 0.06, gain=0.72, rate=1.16, hp=260.0, dur=0.18, pan=-0.16, reverb=0.10)

    # 4. 4-NOKIA STACK & BENCH VICE CLAMP (stack_start=f556..stack_lock=f620)
    t_st0, t_st1 = _t("stack_start", 556), _t("stack_lock", 620)
    for idx in range(4):
        u = idx / 3.0
        ti = t_st0 + u * (t_st1 - t_st0 - 0.12)
        pan_i = -0.22 + 0.44 * u
        place_layered(buf, [
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 0.96 + 0.07 * idx, "bp": (260.0, 4800.0), "dur": 0.14, "fade_in": 0.001},
            {"name": "punch_hit_heavy.wav", "offset_ms": 6.0, "gain": 0.52, "rate": 1.05 + 0.05 * idx, "lp": 620.0, "dur": 0.12, "fade_in": 0.001},
        ], ti, master_gain=0.74, pan=pan_i, reverb=0.08)
    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.48, "rate": 1.24, "bp": (300.0, 4200.0), "dur": 0.16},
        {"name": "metal_clank_heavy.wav", "offset_ms": 50.0, "gain": 0.74, "rate": 1.12, "bp": (180.0, 3800.0), "dur": 0.20},
    ], t_st1 - 0.05, master_gain=0.78, reverb=0.10)

    # 5. SHOT 2 (shot2_fire=f646, SPEECH-FREE GAP!): ZEV Glock 9mm refire + brass + Bullet-Cam whoosh
    t_s2 = _t("shot2_fire", 646)
    place_foley(buf, "gun_click_sear.wav", t_s2 - 0.022, gain=0.66, rate=1.12, pan=0.14, reverb=0.06, fade_in=0.0003)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.02, "sub_hz": 52.0, "sub_gain": 0.62, "fade_in": 0.0002, "pan": 0.06},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.44, "rate": 1.10, "lp": 340.0, "dur": 0.24, "fade_in": 0.0008, "pan": 0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.66, "rate": 1.22, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": 0.16},
    ], t_s2, master_gain=0.94, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_2", 660), gain=0.58, rate=1.14, hp=520.0, dur=0.22, pan=0.26, reverb=0.12, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", _t("bullet_cam_2", 664), gain=0.70, rate=1.06, dur=0.46, pan=-0.06, reverb=0.10, fade_in=0.001)

    # 6. X-RAY SHELLS, DENSE BATTERIES & STEEL MID-FRAMES (xray_start=f710..xray_end=f1016)
    t_xr0, t_xr1 = _t("xray_start", 710), _t("xray_end", 1016)
    place_bed(buf, "smoke_hiss_vent.wav", t_xr0, t_xr1, gain=0.055, lo=320.0, hi=2800.0, fade_s=0.18, rate=0.86)
    for si in range(6):
        u = si / 5.0
        ts = t_xr0 + 0.04 + (t_xr1 - t_xr0 - 0.30) * (u ** 1.15)
        pan_x = -0.16 if (si % 2 == 0) else 0.16
        clip = "concrete_crush.wav" if si < 3 else "metal_tear_rupture.wav"
        place_foley(buf, clip, ts, gain=0.34 - 0.02 * si, rate=1.24 - 0.06 * si, bp=(220.0, 3800.0), dur=0.16, pan=pan_x, fade_in=0.001)
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 1.16, "bp": (260.0, 4800.0), "dur": 0.24, "pan": -0.08},
        {"name": "electric_spark_zap.wav", "offset_ms": 18.0, "gain": 0.36, "rate": 1.24, "hp": 720.0, "dur": 0.18, "pan": 0.10},
    ], _t("steel_frame_hit", 904), master_gain=0.72, reverb=0.10)
    place_foley(buf, "cinema_riser_tension.wav", t_sil0 - 2.15, gain=0.38, rate=1.02, bp=(140.0, 3200.0), dur=2.10, fade_out=0.04, reverb=0.08)

    # Enforce exact 300ms digital silence drop on all pre-climax beds & risers before f1110 Phone #3 stop
    enforce_climax_silence_drop(None, buf, SR, drop_start_s=t_sil0, drop_dur_s=0.30)

    # 7. PHONE #3 CLIMAX DEAD-STOP (bullet_stop=f1110 inside 300ms BGM silence) + SUB DROP (bgm_resume=f1116)
    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.78, "lp": 640.0, "sub_hz": 44.0, "sub_gain": 0.62, "dur": 0.24, "fade_in": 0.001},
        {"name": "metal_clank_heavy.wav", "offset_ms": 4.0, "gain": 0.68, "rate": 0.88, "bp": (160.0, 2600.0), "dur": 0.22, "fade_in": 0.001},
    ], _t("bullet_stop", 1110), master_gain=0.94, reverb=0.10)
    place_foley(buf, "cinema_sub_drop.wav", t_res, gain=0.84, rate=0.86, lp=180.0, dur=0.56, reverb=0.08, fade_in=0.003)

    # 8. PHONE #4 LIFT (phone4_lift=f1168), DOUBLE VIBRATION BUZZ (20.20s & 20.68s) & UNTOUCHED BOOT CHIME
    place_foley(buf, "metal_latch_snap.wav", _t("phone4_lift", 1168), gain=0.44, rate=1.18, bp=(320.0, 4800.0), dur=0.14, pan=-0.12, reverb=0.08)
    place_foley(buf, "metal_scrape_slide.wav", _t("phone4_lift", 1168) + 0.08, gain=0.28, rate=1.36, bp=(420.0, 4200.0), dur=0.18, pan=0.08)
    place_foley(buf, "machinery_servo.wav", 20.20, gain=0.36, rate=0.88, bp=(110.0, 460.0), dur=0.34, pan=0.04, reverb=0.06, fade_in=0.008, fade_out=0.025)
    place_foley(buf, "machinery_servo.wav", 20.68, gain=0.34, rate=0.90, bp=(110.0, 460.0), dur=0.30, pan=0.04, reverb=0.06, fade_in=0.008, fade_out=0.025)
    t_boot = _t("boot_chime", 1268)
    place_foley(buf, "metal_latch_snap.wav", t_boot - 0.14, gain=0.38, rate=1.65, bp=(680.0, 5600.0), dur=0.06, pan=0.04, reverb=0.06)
    place_foley(buf, "sonar_ping.wav", t_boot, gain=0.44, rate=2.10, bp=(780.0, 6200.0), dur=0.28, pan=0.0, reverb=0.14, fade_in=0.002)
    place_foley(buf, "sonar_ping.wav", t_boot + 0.20, gain=0.38, rate=2.64, bp=(920.0, 6800.0), dur=0.34, pan=0.06, reverb=0.14, fade_in=0.002)

    # 9. V4 CLIMAX/ENDING FOLEY PUNCH + WORKSHOP ACOUSTIC REVERB (100% Real CC0 WAVs, 0 synth)
    layer_climax_ending_foley(buf, SR, "can-nokia-3310-stop-bullet", V.EV, V.DURATION_S)
    buf = apply_room_acoustic_reverb(buf, SR, room_type="workshop", wet=0.14)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] S3-21 V4 100% Real-Foley + Workshop Reverb -> {out_wav.name} ({V.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
