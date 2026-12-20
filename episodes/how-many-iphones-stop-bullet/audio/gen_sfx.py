"""gen_sfx.py — Real Studio Foley for S3-09 iPhones vs Bullet (`studio_sfx_engine`, ZERO synth, <= 200 lines)."""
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

import iphones_contract as C  # noqa: E402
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
    buf = (np.tanh(buf * 1.06) / np.tanh(1.06)).astype(np.float32)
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

    # Subtle bright clinical ballistic lab room tone
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.018, lo=80.0, hi=900.0, fade_s=0.35, rate=0.65)

    # Shot 1A (0..1.3s): 9mm shot, supersonic whiz & instant Phone #1 OLED screen glass smash
    place_layered(buf, [
        {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 1.06, "sub_hz": 52.0, "sub_gain": 0.50, "pan": -0.30},
        {"name": "metal_latch_snap.wav", "offset_ms": 10.0, "gain": 0.48, "rate": 1.24, "hp": 380.0, "pan": -0.25},
    ], _t("pistol_fire"), master_gain=0.92, pan=0.0, reverb=0.14)

    place_foley(buf, "bullet_whizz.wav", _t("bullet_whiz"), gain=0.86, pan=-0.12, rate=1.12, hp=240.0, dur=0.28, reverb=0.08)

    place_layered(buf, [
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 1.16, "hp": 260.0, "sub_hz": 48.0, "sub_gain": 0.56},
        {"name": "glass_shatter_heavy.wav", "offset_ms": 14.0, "gain": 0.90, "rate": 1.18, "hp": 340.0, "dur": 1.10, "pan": 0.14},
        {"name": "bottle_smash.wav", "offset_ms": 22.0, "gain": 0.58, "rate": 1.32, "hp": 800.0, "dur": 0.65, "pan": -0.18},
    ], _t("phone1_impact"), master_gain=0.98, pan=0.0, reverb=0.16)

    # Shot 1B (1.3..4.1s): Phone #1 explosive shatter & bullet punching into Phone #2
    place_layered(buf, [
        {"name": "glass_shatter_heavy.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.02, "hp": 260.0, "sub_hz": 52.0, "sub_gain": 0.40},
        {"name": "glass_crack_impact.wav", "offset_ms": 18.0, "gain": 0.84, "rate": 1.28, "hp": 520.0, "pan": -0.18},
        {"name": "metal_impact_clang.wav", "offset_ms": 26.0, "gain": 0.58, "rate": 1.15, "bp": (260.0, 4600.0), "dur": 0.55, "pan": 0.16},
    ], _t("phone1_shatter"), master_gain=0.94, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.10, "hp": 280.0, "sub_hz": 50.0, "sub_gain": 0.42},
        {"name": "metal_tear_rupture.wav", "offset_ms": 16.0, "gain": 0.72, "rate": 1.14, "bp": (220.0, 4800.0), "dur": 0.72},
    ], _t("phone2_impact"), master_gain=0.92, pan=0.0, reverb=0.14)

    # Beat 2 (4.1..9.4s): Cutaway dive — crisp glass -> milled aluminum -> dense lithium battery layers
    place_foley(buf, "cinema_whoosh_fast.wav", _t("cutaway_open"), gain=0.46, rate=1.28, bp=(220.0, 4200.0), dur=0.42, reverb=0.10)

    place_layered(buf, [
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.30, "hp": 420.0, "pan": -0.14},
        {"name": "bottle_smash.wav", "offset_ms": 16.0, "gain": 0.62, "rate": 1.22, "hp": 720.0, "dur": 0.52, "pan": 0.14},
    ], _t("phone3_impact"), master_gain=0.90, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.06, "bp": (220.0, 5200.0), "dur": 0.68},
        {"name": "metal_impact_clang.wav", "offset_ms": 12.0, "gain": 0.72, "rate": 1.18, "hp": 320.0, "dur": 0.56, "pan": 0.14},
        {"name": "metal_scrape_slide.wav", "offset_ms": 24.0, "gain": 0.54, "rate": 1.08, "bp": (420.0, 4600.0), "dur": 0.58},
    ], _t("phone3_alum_tear"), master_gain=0.92, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.90, "lp": 950.0, "sub_hz": 48.0, "sub_gain": 0.50, "dur": 0.64},
        {"name": "concrete_crush.wav", "offset_ms": 14.0, "gain": 0.64, "rate": 1.04, "bp": (160.0, 3200.0), "dur": 0.72},
        {"name": "electric_spark_zap.wav", "offset_ms": 26.0, "gain": 0.36, "rate": 1.24, "hp": 900.0, "dur": 0.36, "pan": 0.12},
    ], _t("phone3_batt_punch"), master_gain=0.92, pan=0.0, reverb=0.14)

    # Beat 3 (9.4..14.4s): Decelerating crunch through Phone #4 -> DEAD STOP inside Phone #5
    place_layered(buf, [
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 0.96, "hp": 260.0},
        {"name": "metal_tear_rupture.wav", "offset_ms": 18.0, "gain": 0.78, "rate": 0.92, "bp": (180.0, 4200.0), "dur": 0.82},
        {"name": "body_impact_thud.wav", "offset_ms": 30.0, "gain": 0.72, "rate": 0.86, "lp": 850.0, "dur": 0.65},
    ], _t("phone4_impact"), master_gain=0.92, pan=0.0, reverb=0.14)

    place_foley(buf, "metal_scrape_slide.wav", _t("phone4_exit"), gain=0.52, rate=0.84, bp=(260.0, 3600.0), dur=0.68, reverb=0.12)

    place_layered(buf, [
        {"name": "cinema_riser_tension.wav", "offset_ms": 0.0, "gain": 0.44, "rate": 1.10, "hp": 90.0, "lp": 2800.0, "dur": 1.22, "fade_out": 0.04},
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 0.88, "hp": 240.0, "dur": 0.56},
        {"name": "metal_clank_heavy.wav", "offset_ms": 22.0, "gain": 0.74, "rate": 0.84, "bp": (150.0, 3200.0), "dur": 0.72},
    ], _t("phone5_impact"), master_gain=0.90, pan=0.0, reverb=0.14)

    # HERO CLIMAX — Bullet grinds to dead stop inside Phone #5 right inside the 350ms BGM silence!
    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.76, "sub_hz": 44.0, "sub_gain": 0.72},
        {"name": "punch_hit_heavy.wav", "offset_ms": 4.0, "gain": 0.74, "rate": 0.82, "lp": 1800.0},
        {"name": "cinema_sub_drop.wav", "offset_ms": 10.0, "gain": 0.82, "rate": 0.90, "lp": 320.0, "dur": 1.25},
        {"name": "brass_casing_drop.wav", "offset_ms": 85.0, "gain": 0.34, "rate": 1.05, "hp": 1100.0, "dur": 0.45, "pan": -0.18},
    ], _t("bullet_dead_stop"), master_gain=0.98, pan=0.0, reverb=0.18)

    # Beat 4 (14.4..20.0s): Twist payoff — punctured batteries hiss, swell & burst into thermal smoke!
    place_layered(buf, [
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.18, "hp": 650.0, "dur": 2.40, "fade_in": 0.04, "fade_out": 0.25, "pan": -0.18},
        {"name": "electric_spark_zap.wav", "offset_ms": 25.0, "gain": 0.56, "rate": 1.30, "hp": 1200.0, "dur": 0.55, "pan": 0.20},
        {"name": "electric_taser_arc.wav", "offset_ms": 140.0, "gain": 0.44, "rate": 1.14, "hp": 900.0, "dur": 0.72, "pan": -0.12},
    ], _t("battery_hiss"), master_gain=0.90, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "hydraulic_hiss.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 0.86, "bp": (140.0, 2600.0), "dur": 1.25, "pan": -0.10},
        {"name": "ship_hull_groan.wav", "offset_ms": 30.0, "gain": 0.46, "rate": 1.38, "bp": (160.0, 2200.0), "dur": 0.95, "pan": 0.12},
        {"name": "wood_creak_snap.wav", "offset_ms": 95.0, "gain": 0.48, "rate": 1.35, "hp": 520.0, "dur": 0.42, "pan": -0.16},
    ], _t("battery_swell"), master_gain=0.88, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.04, "bp": (160.0, 4800.0), "dur": 1.85, "sub_hz": 50.0, "sub_gain": 0.42},
        {"name": "smoke_hiss_vent.wav", "offset_ms": 35.0, "gain": 0.92, "rate": 0.96, "hp": 380.0, "dur": 2.45, "fade_out": 0.35, "pan": 0.14},
        {"name": "steam_catapult_hiss.wav", "offset_ms": 110.0, "gain": 0.68, "rate": 1.08, "hp": 500.0, "dur": 2.35, "fade_out": 0.40, "pan": -0.16},
        {"name": "fire_crackle_loop.wav", "offset_ms": 160.0, "gain": 0.56, "rate": 1.12, "hp": 720.0, "dur": 2.25, "fade_out": 0.45},
    ], _t("smoke_burst"), master_gain=0.94, pan=0.0, reverb=0.18)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley iPhones vs Bullet -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
