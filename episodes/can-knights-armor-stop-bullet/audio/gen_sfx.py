"""gen_sfx.py — 100% Real CC0 Studio Foley for S3-02 Knight's Armor vs 9mm (`studio_sfx_engine`, ZERO synth, <= 170 lines)."""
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

import armor_contract as C  # noqa: E402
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
    n_fi, n_fo = int(round(0.010 * SR)), int(round(0.18 * SR))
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

    # Torchlit dark medieval stone armory vault ambience (braziers + cavernous stone draft)
    place_bed(buf, "fire_crackle_loop.wav", 0.0, C.DURATION_S, gain=0.024, lo=160.0, hi=2500.0, fade_s=0.35, rate=0.90)
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.012, lo=50.0, hi=460.0, fade_s=0.35, rate=0.55)

    # Shot 1A (0.0-1.3s): 9mm gunshot muzzle crack + supersonic bullet whiz toward breastplate
    place_layered(buf, [
        {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.02, "sub_hz": 52.0, "sub_gain": 0.44, "pan": -0.26},
        {"name": "brass_casing_drop.wav", "offset_ms": 140.0, "gain": 0.36, "rate": 1.12, "hp": 900.0, "dur": 0.42, "pan": -0.34},
    ], _t("gunshot_fire"), master_gain=0.90, pan=0.0, reverb=0.18)

    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 0.94, "hp": 220.0, "pan": -0.10},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 22.0, "gain": 0.34, "rate": 1.28, "bp": (240.0, 4000.0), "dur": 0.48},
    ], _t("hook_bullet_whiz"), master_gain=0.84, pan=0.0, reverb=0.14)

    # Shot 1B (1.3-3.6s): Approach whoosh -> Heavy 9mm slam against curved forged-steel breastplate!
    place_foley(buf, "bullet_whizz.wav", _t("bullet_approach_whoosh"), gain=0.74, pan=-0.16, rate=1.08, hp=240.0, dur=0.36, reverb=0.12)

    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 0.92, "sub_hz": 48.0, "sub_gain": 0.62},
        {"name": "bullet_ricochet.wav", "offset_ms": 8.0, "gain": 0.66, "rate": 1.18, "hp": 420.0, "dur": 0.52, "pan": 0.16},
        {"name": "electric_spark_zap.wav", "offset_ms": 4.0, "gain": 0.42, "rate": 1.38, "hp": 1400.0, "dur": 0.30, "pan": -0.14},
        {"name": "cinema_sub_drop.wav", "offset_ms": 6.0, "gain": 0.68, "rate": 0.94, "lp": 280.0, "dur": 0.95},
    ], _t("bullet_plate_impact"), master_gain=1.00, pan=0.0, reverb=0.22)

    # Shot 1C (3.6-8.9s): Soft lead pancake squish-deformation + sideways steel shockwave resonance!
    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 0.84, "bp": (180.0, 3200.0), "dur": 0.82},
        {"name": "concrete_crush.wav", "offset_ms": 18.0, "gain": 0.46, "rate": 1.24, "bp": (260.0, 2800.0), "dur": 0.65},
    ], _t("lead_flatten_start"), master_gain=0.82, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "sonar_ping.wav", "offset_ms": 0.0, "gain": 0.48, "rate": 1.18, "bp": (420.0, 4400.0), "dur": 1.25},
        {"name": "ship_hull_groan.wav", "offset_ms": 20.0, "gain": 0.56, "rate": 1.28, "bp": (140.0, 2200.0), "dur": 1.35},
        {"name": "metal_clank_heavy.wav", "offset_ms": 60.0, "gain": 0.44, "rate": 1.52, "hp": 760.0, "dur": 0.70, "pan": 0.22},
    ], _t("shockwave_start"), master_gain=0.84, pan=0.0, reverb=0.24)

    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.42, "rate": 1.26, "hp": 520.0, "dur": 0.72, "pan": -0.20},
        {"name": "sonar_ping.wav", "offset_ms": 14.0, "gain": 0.34, "rate": 1.06, "bp": (380.0, 3400.0), "dur": 0.90},
    ], _t("shockwave_spread_peak"), master_gain=0.76, pan=0.0, reverb=0.22)

    # Shot 1D (8.9-12.0s): Crushed lead pancake detaches & clinks onto forged-steel armor stand base
    place_foley(buf, "metal_latch_snap.wav", _t("pancake_detach"), gain=0.44, pan=0.0, rate=1.22, hp=480.0, dur=0.25, reverb=0.14)
    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 1.44, "hp": 520.0, "dur": 0.48, "pan": -0.10},
        {"name": "brass_casing_drop.wav", "offset_ms": 18.0, "gain": 0.52, "rate": 0.88, "hp": 700.0, "dur": 0.42, "pan": -0.06},
    ], _t("pancake_land_base"), master_gain=0.84, pan=0.0, reverb=0.20)

    # Shot 2A (12.0-14.0s): Subtle tension swell leading into exact 300ms silence (f=822..840)
    place_foley(buf, "cinema_riser_tension.wav", _t("false_safety_cut") + 0.15, gain=0.42, pan=0.0, rate=1.10, hp=90.0, lp=2400.0, dur=1.42, fade_out=0.06, reverb=0.16)

    # Shot 2B (14.0-17.67s): Cutaway slice -> Inward steel dent slams blunt-trauma wave -> RIBS CRACK!
    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.18, "bp": (180.0, 4200.0), "dur": 0.36},
        {"name": "metal_scrape_slide.wav", "offset_ms": 8.0, "gain": 0.56, "rate": 1.38, "hp": 580.0, "dur": 0.34},
    ], _t("cutaway_slice_open"), master_gain=0.88, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 0.78, "sub_hz": 44.0, "sub_gain": 0.66},
        {"name": "cinema_sub_drop.wav", "offset_ms": 6.0, "gain": 0.82, "rate": 0.88, "lp": 260.0, "dur": 1.10},
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.48, "rate": 0.74, "lp": 1800.0, "dur": 0.58},
    ], _t("dent_flex_slam"), master_gain=1.00, pan=0.0, reverb=0.20)

    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.86, "lp": 2000.0},
        {"name": "car_crash_crunch.wav", "offset_ms": 10.0, "gain": 0.54, "rate": 1.14, "bp": (220.0, 3400.0), "dur": 0.55},
    ], _t("trauma_wave_hit_ribs"), master_gain=0.92, pan=0.04, reverb=0.18)

    # HERO CLIMAX: Ribcage bone fracture crack ("slams into his ribs like a sledgehammer")!
    place_layered(buf, [
        {"name": "wood_creak_snap.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 1.18, "hp": 220.0, "pan": 0.06},
        {"name": "concrete_crush.wav", "offset_ms": 12.0, "gain": 0.78, "rate": 1.32, "bp": (260.0, 4200.0), "dur": 0.48, "pan": -0.06},
        {"name": "punch_hit_heavy.wav", "offset_ms": 4.0, "gain": 0.92, "rate": 0.72, "sub_hz": 42.0, "sub_gain": 0.64},
        {"name": "wood_creak_snap.wav", "offset_ms": 48.0, "gain": 0.82, "rate": 1.36, "hp": 320.0, "pan": -0.10},
    ], _t("rib_crack_snap"), master_gain=1.00, pan=0.0, reverb=0.20)

    place_foley(buf, "cinema_sub_drop.wav", _t("sledgehammer_peak"), gain=0.68, pan=0.0, rate=0.84, lp=240.0, dur=0.95, reverb=0.22)

    # Shot 3 Payoff pull-back settle
    place_foley(buf, "cinema_whoosh_fast.wav", _t("payoff_pullback"), gain=0.44, pan=0.0, rate=0.86, bp=(140.0, 2200.0), dur=0.52, reverb=0.22)

    pk = _write_sfx_wav(buf, out_wav)
    print(f"[SFX] Wrote 100% real-Foley {out_wav.name} ({C.DURATION_S:.2f}s, peak={pk:.3f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
