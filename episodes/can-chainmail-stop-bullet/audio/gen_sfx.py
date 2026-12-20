"""gen_sfx.py — 100% Real CC0 Studio Foley for S3-08 Chainmail vs 9mm (`studio_sfx_engine`, ZERO synth, <= 210 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import chainmail_contract as C  # noqa: E402
from studio_sfx_engine import (  # noqa: E402
    SR,
    place_bed,
    place_foley,
    place_layered,
    set_episode_samples_dir,
)

SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _t(ev_key: str) -> float:
    return float(C.EV[ev_key]) / float(C.FPS)


def _write_sfx_wav(buf: np.ndarray, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_fi, n_fo = int(round(0.010 * SR)), int(round(0.16 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.92:
        buf = buf * (0.92 / pk)
    buf = (np.tanh(buf * 1.08) / np.tanh(1.08)).astype(np.float32)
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
    n_tot = int(round(C.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    # Subtle medieval forge armory ambience (warm ember crackle + stone hall air)
    place_bed(buf, "fire_crackle_loop.wav", 0.0, C.DURATION_S, gain=0.026, lo=180.0, hi=2600.0, fade_s=0.35, rate=0.92)
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.014, lo=55.0, hi=520.0, fade_s=0.35, rate=0.58)

    # Shot 1A (0.0-1.3s): Macro 9mm approach whiz + metallic chainmail ring ripple
    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 0.96, "hp": 220.0, "pan": -0.14},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 18.0, "gain": 0.36, "rate": 1.32, "bp": (260.0, 4200.0), "dur": 0.45},
    ], _t("hook_whiz"), master_gain=0.88, pan=0.0, reverb=0.14)
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 1.35, "hp": 650.0, "pan": 0.10},
        {"name": "metal_clank_heavy.wav", "offset_ms": 24.0, "gain": 0.48, "rate": 1.48, "bp": (500.0, 5600.0), "dur": 0.55},
    ], _t("hook_ring_ripple"), master_gain=0.82, pan=0.0, reverb=0.18)

    # Shot 1B-1C: Fullered steel broadsword draw, slash & chainmail force-spread wave
    place_foley(buf, "metal_scrape_slide.wav", _t("blade_draw"), gain=0.52, pan=0.22, rate=1.18, hp=520.0, dur=0.72, reverb=0.20)
    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.15, "bp": (180.0, 3800.0), "dur": 0.42},
        {"name": "arrow_whoosh_thud.wav", "offset_ms": 12.0, "gain": 0.44, "rate": 1.24, "hp": 320.0, "dur": 0.34},
    ], _t("blade_swing"), master_gain=0.88, pan=-0.12, reverb=0.14)

    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.12, "sub_hz": 58.0, "sub_gain": 0.42},
        {"name": "metal_clank_heavy.wav", "offset_ms": 14.0, "gain": 0.78, "rate": 1.26, "hp": 340.0, "dur": 0.85, "pan": 0.16},
        {"name": "electric_spark_zap.wav", "offset_ms": 8.0, "gain": 0.34, "rate": 1.42, "hp": 1400.0, "dur": 0.28, "pan": -0.18},
    ], _t("blade_strike"), master_gain=0.96, pan=0.0, reverb=0.22)

    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.05, "hp": 420.0, "dur": 0.95},
        {"name": "metal_latch_snap.wav", "offset_ms": 40.0, "gain": 0.50, "rate": 1.45, "hp": 800.0, "pan": 0.20},
    ], _t("blade_scrape"), master_gain=0.86, pan=0.0, reverb=0.18)

    # Luminous cyan force-distribution wave rippling across thousands of locked steel rings
    place_layered(buf, [
        {"name": "sonar_ping.wav", "offset_ms": 0.0, "gain": 0.44, "rate": 1.28, "bp": (520.0, 4800.0), "dur": 1.15},
        {"name": "metal_clank_heavy.wav", "offset_ms": 22.0, "gain": 0.52, "rate": 1.56, "hp": 900.0, "dur": 0.68, "pan": -0.22},
        {"name": "metal_latch_snap.wav", "offset_ms": 85.0, "gain": 0.44, "rate": 1.38, "hp": 1000.0, "pan": 0.22},
    ], _t("cyan_wave_start"), master_gain=0.82, pan=0.0, reverb=0.24)
    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.46, "rate": 1.62, "hp": 1100.0, "dur": 0.65, "pan": 0.18},
        {"name": "sonar_ping.wav", "offset_ms": 16.0, "gain": 0.34, "rate": 1.12, "bp": (420.0, 3600.0), "dur": 0.95},
    ], _t("cyan_wave_peak"), master_gain=0.76, pan=0.0, reverb=0.22)
    place_foley(buf, "metal_scrape_slide.wav", _t("blade_deflect_clear"), gain=0.44, pan=0.28, rate=0.95, hp=380.0, dur=0.52, reverb=0.16)

    # Beat 2A: Pivot — 9mm Glock cocks, fires & bullet slams dead-center into hero mail patch
    place_layered(buf, [
        {"name": "gun_cock_slide.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 1.14, "hp": 260.0, "dur": 0.20},
        {"name": "gun_click_sear.wav", "offset_ms": 140.0, "gain": 0.78, "rate": 1.12, "hp": 320.0},
    ], _t("pistol_cock"), master_gain=0.86, pan=-0.28, reverb=0.12)

    place_layered(buf, [
        {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 1.02, "sub_hz": 50.0, "sub_gain": 0.56, "pan": -0.24},
        {"name": "explosion_crack_c4.wav", "offset_ms": 5.0, "gain": 0.30, "rate": 1.38, "hp": 300.0, "dur": 0.40},
        {"name": "brass_casing_drop.wav", "offset_ms": 140.0, "gain": 0.46, "rate": 1.15, "hp": 900.0, "dur": 0.45, "pan": -0.35},
    ], _t("pistol_fire"), master_gain=0.96, pan=0.0, reverb=0.16)

    place_foley(buf, "bullet_whizz.wav", _t("bullet_whiz"), gain=0.82, pan=-0.10, rate=1.08, hp=240.0, dur=0.38, reverb=0.10)

    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.96, "sub_hz": 48.0, "sub_gain": 0.54},
        {"name": "punch_hit_heavy.wav", "offset_ms": 6.0, "gain": 0.78, "rate": 0.88, "lp": 2200.0},
        {"name": "cinema_sub_drop.wav", "offset_ms": 10.0, "gain": 0.64, "rate": 0.95, "lp": 320.0, "dur": 0.95},
    ], _t("bullet_mail_slam"), master_gain=0.98, pan=0.0, reverb=0.18)

    # Beat 2B: Extreme Macro X-Ray stress focusing on 2 tiny rings -> 300ms silence -> RIVETS SNAP!
    place_layered(buf, [
        {"name": "cinema_riser_tension.wav", "offset_ms": 0.0, "gain": 0.46, "rate": 1.08, "hp": 90.0, "lp": 2800.0, "dur": 1.48, "fade_out": 0.04},
        {"name": "ship_hull_groan.wav", "offset_ms": 30.0, "gain": 0.56, "rate": 1.34, "bp": (160.0, 2200.0), "dur": 1.35, "fade_out": 0.05},
    ], _t("xray_stress_focus"), master_gain=0.84, pan=0.0, reverb=0.16)
    place_foley(buf, "metal_scrape_slide.wav", _t("stress_max_glow"), gain=0.58, rate=1.42, hp=600.0, dur=0.22, fade_out=0.03, reverb=0.12)

    # HERO CLIMAX (f=738, right as 300ms BGM silence ends): Steel rivets shear off + sparks!
    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 1.18, "sub_hz": 46.0, "sub_gain": 0.64},
        {"name": "cable_snap_whip.wav", "offset_ms": 6.0, "gain": 0.92, "rate": 1.24, "hp": 360.0, "pan": -0.18},
        {"name": "metal_latch_snap.wav", "offset_ms": 14.0, "gain": 0.82, "rate": 1.45, "hp": 720.0, "pan": 0.20},
        {"name": "electric_spark_zap.wav", "offset_ms": 10.0, "gain": 0.48, "rate": 1.35, "hp": 1200.0, "dur": 0.34},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 0.90, "lp": 280.0, "dur": 1.10},
    ], _t("rivet_snap"), master_gain=1.00, pan=0.0, reverb=0.20)

    # Rings pry open & split wide (f=768, f=828)
    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 0.80, "rate": 0.92, "bp": (220.0, 4800.0), "dur": 0.78},
        {"name": "spring_release.wav", "offset_ms": 18.0, "gain": 0.64, "rate": 1.16, "hp": 480.0, "dur": 0.55, "pan": 0.16},
    ], _t("rings_pry_open"), master_gain=0.90, pan=0.0, reverb=0.16)
    place_layered(buf, [
        {"name": "bullet_ricochet.wav", "offset_ms": 0.0, "gain": 0.46, "rate": 1.28, "bp": (700.0, 5800.0), "dur": 0.48, "pan": -0.16},
        {"name": "metal_clank_heavy.wav", "offset_ms": 12.0, "gain": 0.58, "rate": 1.20, "hp": 420.0, "dur": 0.58, "pan": 0.16},
    ], _t("rings_split_wide"), master_gain=0.86, pan=0.0, reverb=0.18)

    # Beat 3 Payoff: 9mm slips straight through into translucent amber ballistic gel block
    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 0.88, "hp": 200.0, "dur": 0.36},
        {"name": "metal_scrape_slide.wav", "offset_ms": 10.0, "gain": 0.42, "rate": 1.32, "hp": 900.0, "dur": 0.28},
    ], _t("bullet_slip_through"), master_gain=0.84, pan=0.0, reverb=0.12)

    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.86, "sub_hz": 44.0, "sub_gain": 0.54},
        {"name": "water_plunge_submerge.wav", "offset_ms": 12.0, "gain": 0.76, "rate": 1.14, "bp": (140.0, 3200.0), "dur": 0.82},
    ], _t("gel_entry"), master_gain=0.94, pan=0.08, reverb=0.14)

    place_layered(buf, [
        {"name": "underwater_rumble.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 0.92, "lp": 950.0, "dur": 1.15},
        {"name": "mud_squelch.wav", "offset_ms": 24.0, "gain": 0.54, "rate": 0.88, "bp": (180.0, 2600.0), "dur": 0.72},
    ], _t("gel_cavitation_peak"), master_gain=0.86, pan=0.10, reverb=0.14)

    place_foley(buf, "metal_clank_heavy.wav", _t("payoff_settle"), gain=0.40, pan=-0.12, rate=1.32, hp=600.0, dur=0.55, reverb=0.22)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Chainmail vs 9mm -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
