"""gen_sfx.py — S3-16 V1 100% Real CC0 Studio Foley (`studio_sfx_engine`, 0 synth violations, <= 340 lines)."""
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
    """Drop SFX cleanly to 0.00000 across the pre-stop breath right before f1110 Mattress #3 dead-stop."""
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
    buf = np.tanh(buf * 1.14).astype(np.float32)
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

    # Subtle cozy night-bedroom room tone split cleanly around exact 300ms silence
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_sil0 - 0.02, gain=0.005, lo=95.0, hi=540.0, fade_s=0.14, rate=0.55)
    place_bed(buf, "wind_rush_freefall.wav", t_res + 0.04, V.DURATION_S - 0.08, gain=0.005, lo=95.0, hi=520.0, fade_s=0.14, rate=0.55)

    # 1. SHOT 1 HOOK (f2 / 0.00s, 0ms attack, SPEECH-FREE 0.00..0.46s!): ZEV Glock 9mm + slide + brass
    place_foley(buf, "gun_click_sear.wav", 0.000, gain=0.66, rate=1.12, pan=-0.12, reverb=0.06, fade_in=0.0002)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.00, "sub_hz": 52.0, "sub_gain": 0.62, "fade_in": 0.0002, "pan": -0.05},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.44, "rate": 1.12, "lp": 340.0, "dur": 0.24, "fade_in": 0.0008, "pan": -0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.72, "rate": 1.20, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": -0.18},
    ], 0.002, master_gain=0.96, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_1", 16), gain=0.66, rate=1.12, hp=520.0, dur=0.22, pan=-0.26, reverb=0.14, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", 0.34, gain=0.58, rate=1.08, dur=0.40, pan=0.08, reverb=0.10, fade_in=0.001)

    # 2. FLIPPED MATTRESS HEAVE + SPRING CREAK (Beat 1B..1C) + SINGLE MATTRESS PIERCE (f298, f318, f354, f402)
    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 0.78, "bp": (140.0, 2200.0), "dur": 0.36, "fade_in": 0.012},
        {"name": "spring_release.wav", "offset_ms": 28.0, "gain": 0.32, "rate": 0.88, "bp": (320.0, 3800.0), "dur": 0.28, "fade_in": 0.006},
    ], 1.48, master_gain=0.62, pan=0.08, reverb=0.08)
    place_foley(buf, "spring_release.wav", _t("single_cutaway_on", 192), gain=0.30, rate=1.08, bp=(420.0, 4400.0), dur=0.24, pan=-0.08, reverb=0.10)
    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.15, "bp": (180.0, 4500.0), "dur": 0.28, "fade_in": 0.0005},
        {"name": "paper_shred_pop_0ms.wav", "offset_ms": 4.0, "gain": 0.80, "rate": 0.94, "dur": 0.18, "fade_in": 0.0004},
    ], _t("mattress1_entry", 298), master_gain=0.82, pan=-0.08, reverb=0.10)
    place_foley(buf, "spring_release.wav", _t("spring_clip_1", 318), gain=0.58, rate=1.26, bp=(460.0, 5200.0), dur=0.24, pan=0.10, reverb=0.12)
    place_layered(buf, [
        {"name": "parachute_canopy_snap.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.12, "bp": (220.0, 5000.0), "dur": 0.32, "fade_in": 0.0006},
        {"name": "bullet_whizz.wav", "offset_ms": 8.0, "gain": 0.82, "rate": 1.12, "hp": 260.0, "dur": 0.36, "fade_in": 0.002},
    ], _t("mattress1_exit", 354), master_gain=0.84, pan=0.06, reverb=0.12)
    place_foley(buf, "body_impact_thud.wav", _t("hero_pass", 402), gain=0.72, rate=0.92, sub_hz=48.0, sub_gain=0.42, dur=0.24, pan=0.04, reverb=0.10)

    # 3. COAXIAL TIME REWIND (rewind_start=f480..rewind_end=f540): reversed whooshes + Glock re-cock
    t_rew0, t_rew1 = _t("rewind_start", 480), _t("rewind_end", 540)
    place_foley(buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.64, rate=1.22, bp=(220.0, 4800.0), dur=0.46, pan=-0.10, reverb=0.12)
    _place_reversed_foley(buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.14, gain=0.70, rate=1.22, bp=(260.0, 5200.0), dur=0.48)
    _place_reversed_foley(buf, "spring_release.wav", t_rew0 + 0.36, gain=0.44, rate=1.18, bp=(400.0, 4800.0), dur=0.28)
    place_foley(buf, "gun_cock_slide.wav", t_rew1 - 0.08, gain=0.72, rate=1.16, hp=260.0, dur=0.18, pan=-0.16, reverb=0.10)

    # 4. 3-MATTRESS TIGHT ZERO-GAP STACK SLAM (stack_start=f552..stack_lock=f648): 3 heavy bassy mattress thuds + spring settle!
    t_st0, t_st1 = _t("stack_start", 552), _t("stack_lock", 648)
    for idx in range(3):
        u = idx / 2.0
        ti = t_st0 + u * (t_st1 - t_st0 - 0.12)
        pan_i = -0.22 + 0.44 * u
        place_layered(buf, [
            {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 0.78 + 0.04 * idx, "lp": 480.0, "sub_hz": 46.0 + idx * 3.0, "sub_gain": 0.46, "dur": 0.24, "fade_in": 0.002},
            {"name": "fabric_whip_flapping.wav", "offset_ms": 6.0, "gain": 0.68, "rate": 0.86 + 0.05 * idx, "bp": (140.0, 2800.0), "dur": 0.24, "fade_in": 0.002},
            {"name": "spring_release.wav", "offset_ms": 22.0, "gain": 0.34, "rate": 0.90 + 0.06 * idx, "bp": (320.0, 3400.0), "dur": 0.20, "fade_in": 0.004},
        ], ti, master_gain=0.82, pan=pan_i, reverb=0.10)

    # 5. SHOT 2 (shot2_fire=f676, SPEECH-FREE GAP 11.08..11.86s!): ZEV Glock 9mm refire + brass + Bullet-Cam
    t_s2 = _t("shot2_fire", 676)
    place_foley(buf, "gun_click_sear.wav", t_s2 - 0.022, gain=0.66, rate=1.12, pan=0.14, reverb=0.06, fade_in=0.0003)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.02, "sub_hz": 52.0, "sub_gain": 0.62, "fade_in": 0.0002, "pan": 0.06},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.44, "rate": 1.10, "lp": 340.0, "dur": 0.24, "fade_in": 0.0008, "pan": 0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.66, "rate": 1.22, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": 0.16},
    ], t_s2, master_gain=0.94, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_2", 690), gain=0.58, rate=1.14, hp=520.0, dur=0.22, pan=0.26, reverb=0.12, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", _t("bullet_cam_2", 694), gain=0.72, rate=1.06, dur=0.46, pan=-0.06, reverb=0.10, fade_in=0.001)

    # 6. X-RAY STEEL COIL CLIP & TUMBLE (coil_clip=f780..tumble_90=f858): metallic ricochet ping + spring twang + sparks!
    t_xr0, t_clip, t_foam = _t("xray_start", 740), _t("coil_clip", 780), _t("foam_wrap_start", 918)
    place_foley(buf, "paper_shred_pop_0ms.wav", _t("stack_entry", 738), gain=0.64, rate=1.02, bp=(220.0, 3800.0), dur=0.16, pan=-0.08, fade_in=0.0005)
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.48, "hp": 580.0, "dur": 0.28, "fade_in": 0.0004, "pan": -0.06},
        {"name": "bullet_ricochet.wav", "offset_ms": 6.0, "gain": 0.80, "rate": 1.18, "bp": (520.0, 6200.0), "dur": 0.42, "fade_in": 0.0008, "pan": 0.10},
        {"name": "spring_release.wav", "offset_ms": 14.0, "gain": 0.72, "rate": 1.12, "bp": (360.0, 4800.0), "dur": 0.34, "fade_in": 0.001, "pan": -0.14},
        {"name": "electric_spark_zap.wav", "offset_ms": 4.0, "gain": 0.42, "rate": 1.32, "hp": 1400.0, "dur": 0.16, "fade_in": 0.0004, "pan": 0.04},
    ], t_clip, master_gain=0.84, reverb=0.12)
    place_foley(buf, "metal_scrape_slide.wav", _t("tumble_90", 858) - 0.30, gain=0.42, rate=1.18, bp=(420.0, 4200.0), dur=0.46, pan=0.08, reverb=0.10)

    # 7. X-RAY DENSE FOAM WRAP & CHOKING DRAG (foam_wrap_start=f918..t_sil0=18.30s) + TENSION RISER
    place_bed(buf, "smoke_hiss_vent.wav", t_foam, t_sil0 - 0.04, gain=0.055, lo=240.0, hi=2200.0, fade_s=0.18, rate=0.76)
    for fi in range(8):
        u = fi / 7.0
        tf = t_foam + 0.05 + (t_sil0 - t_foam - 0.22) * (u ** 1.15)
        pan_f = -0.14 if (fi % 2 == 0) else 0.14
        place_foley(buf, "fabric_whip_flapping.wav", tf, gain=0.28 - 0.01 * fi, rate=0.92 - 0.04 * fi, bp=(140.0, 1900.0), dur=0.24, pan=pan_f, fade_in=0.008)
        if fi % 2 == 0:
            place_foley(buf, "mud_squelch.wav", tf + 0.04, gain=0.22, rate=0.86 - 0.03 * fi, bp=(160.0, 1400.0), dur=0.18, pan=-pan_f, fade_in=0.006)
    place_foley(buf, "cinema_riser_tension.wav", t_sil0 - 2.10, gain=0.42, rate=1.02, bp=(140.0, 3200.0), dur=2.05, fade_out=0.04, reverb=0.08)

    # 8. MATTRESS #3 CLIMAX DEAD-STOP (bullet_stop=f1110 inside 300ms BGM silence) + SUB DROP (bgm_resume=f1116)
    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.74, "lp": 580.0, "sub_hz": 42.0, "sub_gain": 0.64, "dur": 0.26, "fade_in": 0.001},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 4.0, "gain": 0.56, "rate": 0.80, "lp": 1400.0, "dur": 0.20, "fade_in": 0.001},
        {"name": "spring_release.wav", "offset_ms": 14.0, "gain": 0.28, "rate": 0.76, "bp": (260.0, 2200.0), "dur": 0.20, "fade_in": 0.002},
    ], _t("bullet_stop", 1110), master_gain=0.94, reverb=0.10)
    place_foley(buf, "cinema_sub_drop.wav", t_res, gain=0.86, rate=0.86, lp=180.0, dur=0.56, reverb=0.08, fade_in=0.003)

    # 9. WOODEN LADDER CLIMB RUNGS (f1296, f1332, f1368) + LOFTY MATTRESS FLOP (bed_top_flop=f1398)
    place_foley(buf, "wood_creak_snap.wav", _t("tower_swap", 1207) + 0.08, gain=0.34, rate=0.88, bp=(220.0, 2800.0), dur=0.28, pan=0.18, reverb=0.08)
    for k_step, ev_k in enumerate(("ladder_step_1", "ladder_step_2", "ladder_step_3")):
        place_layered(buf, [
            {"name": "wood_creak_snap.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 0.94 + 0.08 * k_step, "bp": (240.0, 3400.0), "dur": 0.20, "fade_in": 0.002},
            {"name": "body_impact_thud.wav", "offset_ms": 6.0, "gain": 0.30, "rate": 1.15, "lp": 420.0, "dur": 0.14, "fade_in": 0.002},
        ], _t(ev_k, 1296 + 36 * k_step), master_gain=0.66, pan=0.20 - 0.06 * k_step, reverb=0.08)
    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.48, "rate": 0.72, "lp": 1350.0, "dur": 0.56, "fade_in": 0.018},
        {"name": "body_impact_thud.wav", "offset_ms": 14.0, "gain": 0.42, "rate": 0.68, "lp": 320.0, "sub_hz": 46.0, "sub_gain": 0.24, "dur": 0.28, "fade_in": 0.008},
        {"name": "spring_release.wav", "offset_ms": 24.0, "gain": 0.28, "rate": 0.78, "bp": (240.0, 2200.0), "dur": 0.26, "fade_in": 0.006},
    ], _t("bed_top_flop", 1398), master_gain=0.72, pan=0.0, reverb=0.08)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] S3-16 V1 100% Real-Foley 9mm + 3-Mattress + Ladder -> {out_wav.name} ({V.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
