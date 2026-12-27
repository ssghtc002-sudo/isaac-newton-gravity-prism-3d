"""gen_sfx.py — S3-19 V1 100% Real CC0 Studio Foley (`studio_sfx_engine`, 0 synth violations, <= 340 lines)."""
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
    gain: float = 0.66,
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
    """Drop SFX cleanly to 0.00000 across the pre-stop breath right before f1062 buried gold stop."""
    n_tot = len(buf)
    s0 = max(0, min(n_tot, int(round(_t("bgm_silence_start", 1050) * SR))))
    s_hit = max(s0, min(n_tot, int(round((_t("bullet_stop", 1062) - 0.008) * SR))))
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
    buf = np.tanh(buf * 1.15).astype(np.float32)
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

    t_sil0 = _t("bgm_silence_start", 1050)  # 17.5000s
    t_res = _t("bgm_resume", 1068)          # 17.8000s

    # Subtle steel bank-vault room tone split cleanly around exact 300ms silence
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_sil0 - 0.02, gain=0.004, lo=80.0, hi=420.0, fade_s=0.14, rate=0.52)
    place_bed(buf, "wind_rush_freefall.wav", t_res + 0.04, V.DURATION_S - 0.08, gain=0.004, lo=80.0, hi=420.0, fade_s=0.14, rate=0.52)

    # 1. SHOT 1 HOOK (f2 / 0.00s, 0ms attack, SPEECH-FREE 0.00..0.46s!): ZEV Glock 9mm + slide + brass
    place_foley(buf, "gun_click_sear.wav", 0.000, gain=0.66, rate=1.12, pan=-0.12, reverb=0.12, fade_in=0.0002)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.00, "sub_hz": 52.0, "sub_gain": 0.62, "fade_in": 0.0002, "pan": -0.05},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.44, "rate": 1.12, "lp": 340.0, "dur": 0.24, "fade_in": 0.0008, "pan": -0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.72, "rate": 1.20, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": -0.18},
    ], 0.002, master_gain=0.96, reverb=0.18)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_1", 16), gain=0.68, rate=1.14, hp=520.0, dur=0.22, pan=-0.26, reverb=0.18, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", 0.36, gain=0.58, rate=1.08, dur=0.38, pan=0.08, reverb=0.12, fade_in=0.001)

    # 2. BULLET-CAM FLIGHT (bullet_cam_1=f80) -> LIVE PUNCH INTO SOLID 24K GOLD (live_impact=f222, ZERO ricochet!)
    place_foley(buf, "bullet_whizz.wav", _t("bullet_cam_1", 80), gain=0.54, rate=1.04, hp=260.0, dur=0.40, pan=-0.10, reverb=0.10)
    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 0.76, "lp": 760.0, "sub_hz": 46.0, "sub_gain": 0.56, "dur": 0.26, "fade_in": 0.0005},
        {"name": "metal_clank_heavy.wav", "offset_ms": 3.0, "gain": 0.64, "rate": 0.70, "lp": 1050.0, "dur": 0.24, "fade_in": 0.0005},
        {"name": "mud_squelch.wav", "offset_ms": 6.0, "gain": 0.42, "rate": 0.88, "bp": (180.0, 1500.0), "dur": 0.18, "fade_in": 0.001},
    ], _t("live_impact", 222), master_gain=0.88, reverb=0.16)

    # 3. COAXIAL TIME REWIND (rewind_start=f312..rewind_end=f396)
    t_rew0, t_rew1 = _t("rewind_start", 312), _t("rewind_end", 396)
    place_foley(buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.62, rate=1.16, bp=(220.0, 4600.0), dur=0.48, pan=-0.10, reverb=0.12)
    _place_reversed_foley(buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.18, gain=0.66, rate=1.18, bp=(260.0, 5000.0), dur=0.52)
    _place_reversed_foley(buf, "metal_impact_clang.wav", t_rew0 + 0.58, gain=0.44, rate=1.12, lp=2200.0, dur=0.46)
    place_foley(buf, "metal_latch_snap.wav", t_rew1 - 0.06, gain=0.52, rate=1.08, hp=340.0, dur=0.16, pan=0.12, reverb=0.12)

    # 4. MOHS-2.5 FINGERNAIL SCRATCH ON PURE 24K GOLD (nail_touch=f456, nail_scratch=f480)
    place_foley(buf, "metal_scrape_slide.wav", _t("nail_scratch", 480), gain=0.44, rate=1.34, bp=(1100.0, 5400.0), dur=0.52, pan=0.14, reverb=0.14, fade_in=0.012, fade_out=0.04)

    # 5. SLOW-MO CRATER CARVE & CLAY-LIKE GOLD PEELING (slow_impact=f588..clay_peel_peak=f672)
    t_sl0, t_pl = _t("slow_impact", 588), _t("clay_peel_peak", 672)
    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 0.66, "lp": 640.0, "sub_hz": 44.0, "sub_gain": 0.44, "dur": 0.34, "fade_in": 0.002},
        {"name": "mud_squelch.wav", "offset_ms": 14.0, "gain": 0.48, "rate": 0.72, "bp": (160.0, 1800.0), "dur": 0.42, "fade_in": 0.008},
    ], t_sl0, master_gain=0.76, reverb=0.14)
    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 0.52, "rate": 0.72, "lp": 2200.0, "dur": 0.56, "fade_in": 0.012},
        {"name": "ship_hull_groan.wav", "offset_ms": 25.0, "gain": 0.42, "rate": 0.84, "bp": (120.0, 960.0), "dur": 0.62, "fade_in": 0.020},
    ], t_pl, master_gain=0.70, reverb=0.16)

    # 6. X-RAY 2.5x DENSITY CUTAWAY (xray_start=f774, density_pulse=f834, mushroom_peak=f978) + RISER
    t_xr0, t_den = _t("xray_start", 774), _t("density_pulse", 834)
    place_foley(buf, "sonar_ping.wav", t_xr0, gain=0.28, rate=1.18, bp=(360.0, 2600.0), dur=0.45, pan=-0.10, reverb=0.16)
    place_bed(buf, "smoke_hiss_vent.wav", t_xr0, t_sil0 - 0.04, gain=0.045, lo=280.0, hi=2400.0, fade_s=0.18, rate=0.80)
    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.58, "rate": 0.60, "lp": 820.0, "sub_hz": 48.0, "sub_gain": 0.42, "dur": 0.34, "fade_in": 0.004},
        {"name": "ship_hull_groan.wav", "offset_ms": 18.0, "gain": 0.40, "rate": 0.76, "bp": (110.0, 880.0), "dur": 0.46, "fade_in": 0.012},
    ], t_den, master_gain=0.72, reverb=0.16)
    place_foley(buf, "metal_tear_rupture.wav", _t("mushroom_peak", 978), gain=0.38, rate=0.66, lp=1800.0, dur=0.46, pan=0.08, reverb=0.12)
    place_foley(buf, "cinema_riser_tension.wav", t_sil0 - 2.15, gain=0.40, rate=1.02, bp=(140.0, 3200.0), dur=2.10, fade_out=0.04, reverb=0.10)

    # 7. V4 CLIMAX SILENCE DROP + BURIED DEAD-STOP (f1056) + 27-LB STRAP SNAP (f1284) & VAULT FLOOR SLAM (f1309) + GOLD VAULT REVERB
    enforce_climax_silence_drop(None, buf, SR, t_sil0, drop_dur_s=0.30)
    place_foley(buf, "fabric_whip_flapping.wav", _t("armor_reveal", 1140), gain=0.38, rate=0.86, bp=(160.0, 2200.0), dur=0.34, pan=-0.10, reverb=0.08)
    place_layered(buf, [
        {"name": "cable_snap_whip.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.08, "bp": (240.0, 4800.0), "dur": 0.24, "fade_in": 0.0005},
        {"name": "metal_latch_snap.wav", "offset_ms": 4.0, "gain": 0.68, "rate": 1.18, "hp": 360.0, "dur": 0.14, "fade_in": 0.0005},
    ], 1284.0 / float(V.FPS), master_gain=0.86, pan=0.06, reverb=0.10)
    place_foley(buf, "fabric_whip_flapping.wav", 1302.0 / float(V.FPS), gain=0.46, rate=1.18, bp=(180.0, 2600.0), dur=0.30, pan=0.14, reverb=0.08)
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 0.72, "bp": (140.0, 4800.0), "sub_hz": 44.0, "sub_gain": 0.68, "dur": 0.68, "fade_in": 0.0004},
        {"name": "metal_clank_heavy.wav", "offset_ms": 4.0, "gain": 0.90, "rate": 0.66, "lp": 2200.0, "dur": 0.50, "fade_in": 0.0005},
        {"name": "cannon_boom.wav", "offset_ms": 6.0, "gain": 0.56, "rate": 0.80, "lp": 240.0, "dur": 0.38, "fade_in": 0.001},
    ], 1309.0 / float(V.FPS), master_gain=0.94, pan=-0.06, reverb=0.16)
    place_foley(buf, "body_impact_thud.wav", 1328.0 / float(V.FPS), gain=0.52, rate=1.08, lp=460.0, dur=0.18, pan=0.18, reverb=0.08)
    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 0.84, "lp": 2600.0, "dur": 0.28, "fade_in": 0.001},
        {"name": "brass_casing_drop.wav", "offset_ms": 14.0, "gain": 0.44, "rate": 0.76, "hp": 320.0, "dur": 0.24, "fade_in": 0.001},
    ], 1332.0 / float(V.FPS), master_gain=0.72, pan=-0.08, reverb=0.14)
    layer_climax_ending_foley(buf, SR, "can-gold-bar-stop-bullet", V.EV, V.DURATION_S)
    buf = apply_room_acoustic_reverb(buf, SR, room_type="gold_vault", wet=0.14)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] S3-19 V4 Real-Foley + Gold-Vault Reverb + 27-lb Floor-Slam Punch -> {out_wav.name} ({V.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
