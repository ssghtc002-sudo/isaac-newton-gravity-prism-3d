"""gen_sfx.py — S3-18 V1 100% Real CC0 Studio Foley (`studio_sfx_engine`, 0 synth violations, <= 340 lines)."""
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
    gain: float = 0.68,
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


def _enforce_pre_stop_breath(buf: np.ndarray) -> None:
    """Drop SFX cleanly to 0.00000 across the pre-stop breath right before f1131 Can #11 dead-stop."""
    n_tot = len(buf)
    s0 = max(0, min(n_tot, int(round(_t("bgm_silence_start", 1119) * SR))))
    s_hit = max(s0, min(n_tot, int(round((_t("bullet_stop", 1131) - 0.008) * SR))))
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
    _enforce_pre_stop_breath(buf)
    buf = np.tanh(buf * 1.14).astype(np.float32)
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.94:
        buf = buf * (0.94 / pk)
    _enforce_pre_stop_breath(buf)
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

    t_sil0 = _t("bgm_silence_start", 1119)  # 18.6500s
    t_res = _t("bgm_resume", 1137)          # 18.9500s

    # Subtle sunlit outdoor range air bed split cleanly around exact 300ms silence
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_sil0 - 0.02, gain=0.006, lo=110.0, hi=680.0, fade_s=0.14, rate=0.62)
    place_bed(buf, "wind_rush_freefall.wav", t_res + 0.04, V.DURATION_S - 0.08, gain=0.006, lo=110.0, hi=640.0, fade_s=0.14, rate=0.62)

    # 1. SHOT 1 HOOK (f2 / 0.00s, 0ms attack, SPEECH-FREE 0.00..0.46s!): ZEV Glock 9mm + slide + brass
    place_foley(buf, "gun_click_sear.wav", 0.000, gain=0.68, rate=1.12, pan=-0.12, reverb=0.06, fade_in=0.0002)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.00, "sub_hz": 52.0, "sub_gain": 0.62, "fade_in": 0.0002, "pan": -0.05},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.44, "rate": 1.12, "lp": 340.0, "dur": 0.24, "fade_in": 0.0008, "pan": -0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.72, "rate": 1.20, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": -0.18},
    ], 0.002, master_gain=0.96, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_1", 16), gain=0.64, rate=1.14, hp=520.0, dur=0.22, pan=-0.26, reverb=0.14, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", 0.34, gain=0.58, rate=1.08, dur=0.40, pan=0.08, reverb=0.10, fade_in=0.001)

    # 2. CAN #1 ENTRY PIERCE (can1_hit=f204): crisp aluminum puncture + pressurized CO2 hiss + splash
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.38, "hp": 620.0, "dur": 0.14, "fade_in": 0.0004, "pan": -0.14},
        {"name": "pneumatic_release.wav", "offset_ms": 4.0, "gain": 0.72, "rate": 1.24, "bp": (500.0, 6200.0), "dur": 0.22, "fade_in": 0.0008, "pan": 0.04},
        {"name": "water_splash_heavy.wav", "offset_ms": 10.0, "gain": 0.68, "rate": 1.18, "bp": (260.0, 5200.0), "dur": 0.30, "fade_in": 0.001, "pan": 0.10},
    ], _t("can1_hit", 204), master_gain=0.82, reverb=0.10)

    # 3. CANS #2..#9 DOMINO GRENADE DETONATIONS (can_burst_start=f294..can9_burst=f414)
    t_b0, t_b1 = _t("can_burst_start", 294), _t("can9_burst", 414)
    for idx in range(8):
        u = idx / 7.0
        ti = t_b0 + u * (t_b1 - t_b0)
        pan_i = -0.28 + 0.56 * u
        place_layered(buf, [
            {"name": "airbag_pop_deploy.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 1.16 - 0.03 * idx, "bp": (140.0, 3800.0), "dur": 0.18, "fade_in": 0.0005},
            {"name": "metal_tear_rupture.wav", "offset_ms": 5.0, "gain": 0.56, "rate": 1.32 - 0.02 * idx, "hp": 540.0, "dur": 0.16, "fade_in": 0.0008},
            {"name": "water_splash_heavy.wav", "offset_ms": 12.0, "gain": 0.72, "rate": 1.14 - 0.02 * idx, "bp": (280.0, 5600.0), "dur": 0.28, "fade_in": 0.001},
        ], ti, master_gain=0.72, pan=pan_i, reverb=0.10)
    place_foley(buf, "gas_hiss_pressurized.wav", t_b0 + 0.16, gain=0.22, rate=1.10, bp=(700.0, 6200.0), dur=1.90, fade_in=0.05, fade_out=0.22)

    # 4. COAXIAL TIME REWIND (rewind_start=f436..rewind_end=f526): reversed soda spray + whoosh + slide snap
    t_rew0, t_rew1 = _t("rewind_start", 436), _t("rewind_end", 526)
    place_foley(buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.66, rate=1.18, bp=(220.0, 4800.0), dur=0.48, pan=-0.10, reverb=0.12)
    _place_reversed_foley(buf, "water_splash_heavy.wav", t_rew0 + 0.12, gain=0.64, rate=1.22, bp=(320.0, 5400.0), dur=0.66)
    _place_reversed_foley(buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.54, gain=0.72, rate=1.20, bp=(260.0, 5200.0), dur=0.52)
    place_foley(buf, "gun_cock_slide.wav", t_rew1 - 0.08, gain=0.72, rate=1.16, hp=260.0, dur=0.18, pan=-0.16, reverb=0.10)

    # 5. SHOT 2 RELAUNCH + LOCKED BULLET-CAM (shot2_fire=f540, bullet_cam_2=f558)
    t_s2 = _t("shot2_fire", 540)
    place_foley(buf, "gun_click_sear.wav", t_s2 - 0.020, gain=0.62, rate=1.14, pan=0.12, reverb=0.06, fade_in=0.0003)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 1.02, "sub_hz": 52.0, "sub_gain": 0.56, "fade_in": 0.0002, "pan": 0.06},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.40, "rate": 1.10, "lp": 340.0, "dur": 0.22, "fade_in": 0.0008, "pan": 0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.64, "rate": 1.22, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": 0.16},
    ], t_s2, master_gain=0.88, reverb=0.12)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_2", 554), gain=0.54, rate=1.16, hp=520.0, dur=0.22, pan=0.24, reverb=0.10, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", _t("bullet_cam_2", 558), gain=0.68, rate=1.04, dur=0.50, pan=-0.06, reverb=0.10, fade_in=0.001)

    # 6. X-RAY HYDRAULIC SHOCKWAVES & MUSHROOM DRAG (xray_start=f640..xray_end=f1008, Cans #1..#10)
    t_xr0, t_xr1 = _t("xray_start", 640), _t("xray_end", 1008)
    place_bed(buf, "underwater_bubbles.wav", t_xr0, t_xr1, gain=0.085, lo=260.0, hi=3200.0, fade_s=0.18, rate=1.08)
    place_bed(buf, "underwater_rumble.wav", t_xr0, t_xr1, gain=0.065, lo=55.0, hi=420.0, fade_s=0.20, rate=0.92)
    for si in range(10):
        u = si / 9.0
        ts = t_xr0 + 0.08 + (t_xr1 - t_xr0 - 0.18) * (u ** 1.15)
        pan_x = -0.18 if (si % 2 == 0) else 0.18
        place_layered(buf, [
            {"name": "explosion_underwater.wav", "offset_ms": 0.0, "gain": 0.42 - 0.015 * si, "rate": 1.24 - 0.04 * si, "bp": (70.0, 1200.0), "dur": 0.24, "fade_in": 0.001},
            {"name": "metal_tear_rupture.wav", "offset_ms": 6.0, "gain": 0.24, "rate": 1.30 - 0.03 * si, "bp": (480.0, 3800.0), "dur": 0.12, "fade_in": 0.001},
        ], ts, master_gain=0.68, pan=pan_x, reverb=0.08)

    # Can #11 entry splash + tension riser straight into exact 18.65s digital silence!
    place_foley(buf, "water_plunge_submerge.wav", _t("can11_entry", 1024), gain=0.52, rate=0.96, bp=(160.0, 2800.0), dur=0.45, pan=0.04, fade_in=0.005)
    place_foley(buf, "cinema_riser_tension.wav", t_sil0 - 2.05, gain=0.40, rate=1.04, bp=(140.0, 3200.0), dur=2.00, fade_out=0.04, reverb=0.08)

    # 7. CAN #11 CLIMAX DEAD-STOP (bullet_stop=f1131 inside 300ms BGM silence) + SUB DROP (bgm_resume=f1137)
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.48, "bp": (320.0, 4200.0), "dur": 0.22, "fade_in": 0.0005},
        {"name": "punch_hit_heavy.wav", "offset_ms": 3.0, "gain": 0.88, "rate": 0.80, "lp": 580.0, "sub_hz": 45.0, "sub_gain": 0.58, "dur": 0.24, "fade_in": 0.001},
        {"name": "water_plunge_submerge.wav", "offset_ms": 14.0, "gain": 0.52, "rate": 0.88, "lp": 1800.0, "dur": 0.28, "fade_in": 0.002},
    ], _t("bullet_stop", 1131), master_gain=0.94, reverb=0.10)
    place_foley(buf, "cinema_sub_drop.wav", t_res, gain=0.86, rate=0.88, lp=180.0, dur=0.56, reverb=0.08, fade_in=0.003)
    place_foley(buf, "brass_casing_drop.wav", _t("bullet_drop_floor", 1164), gain=0.52, rate=0.84, bp=(420.0, 4400.0), dur=0.18, pan=0.02, reverb=0.12, fade_in=0.001)

    # 8. SEALED CAN #12 SHIMMER + DRENCHED HERO STICKY SODA DRIPS (can12_hero=f1186, drip_nose=f1368)
    place_foley(buf, "metal_latch_snap.wav", _t("can12_hero", 1186), gain=0.38, rate=1.62, bp=(900.0, 5600.0), dur=0.08, pan=0.12, reverb=0.10, fade_in=0.001)
    place_foley(buf, "water_splash_heavy.wav", _t("payoff_cut", 1255) + 0.12, gain=0.36, rate=0.78, lp=2200.0, dur=0.52, pan=-0.08, reverb=0.08, fade_in=0.025)
    place_foley(buf, "mud_squelch.wav", _t("drip_nose", 1368), gain=0.44, rate=1.28, bp=(320.0, 3400.0), dur=0.22, pan=0.04, reverb=0.10, fade_in=0.004)
    place_foley(buf, "water_plunge_submerge.wav", _t("drip_nose", 1368) + 0.18, gain=0.28, rate=1.55, bp=(420.0, 3600.0), dur=0.18, pan=0.06, reverb=0.10, fade_in=0.004)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] S3-18 V1 100% Real-Foley 9mm + 12 Soda Cans -> {out_wav.name} ({V.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
