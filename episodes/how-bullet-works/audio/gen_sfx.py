"""gen_sfx.py — Real Studio Foley for S2-02 How a Bullet Works (`studio_sfx_engine`, ZERO synth, <= 220 lines)."""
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

import bullet_contract as C  # noqa: E402
from studio_sfx_engine import (  # noqa: E402
    SR,
    place_bed,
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

    # Subtle gunsmith macro chamber room tone
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.022, lo=60.0, hi=750.0, fade_s=0.35, rate=0.58)

    # Beat 1A: Firing pin cock (f=24), strike (f=59), soft brass primer crush (f=114)
    place_layered(buf, [
        {"name": "gun_cock_slide.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.18, "hp": 220.0, "dur": 0.45, "pan": -0.22},
        {"name": "spring_release.wav", "offset_ms": 22.0, "gain": 0.44, "rate": 1.32, "hp": 350.0, "dur": 0.35, "pan": -0.18},
    ], _t("pin_cock"), master_gain=0.88, pan=0.0, reverb=0.10)

    place_layered(buf, [
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.08, "hp": 240.0},
        {"name": "metal_latch_snap.wav", "offset_ms": 6.0, "gain": 0.94, "rate": 1.12, "hp": 220.0},
        {"name": "metal_impact_clang.wav", "offset_ms": 10.0, "gain": 0.58, "rate": 1.34, "bp": (260.0, 5600.0), "dur": 0.65, "sub_hz": 56.0, "sub_gain": 0.36},
    ], _t("pin_strike"), master_gain=0.96, pan=-0.10, reverb=0.12)

    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.70, "rate": 1.12, "hp": 180.0, "dur": 0.75, "pan": -0.14},
        {"name": "concrete_crush.wav", "offset_ms": 14.0, "gain": 0.54, "rate": 1.24, "bp": (220.0, 3800.0), "dur": 0.65, "pan": 0.14},
    ], _t("primer_crush"), master_gain=0.90, pan=0.0, reverb=0.12)

    # Beat 1B: Priming pellet pinch against steel anvil (f=322) & blinding spark (f=412)
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 1.26, "hp": 280.0, "dur": 0.75, "pan": -0.16},
        {"name": "metal_scrape_slide.wav", "offset_ms": 18.0, "gain": 0.52, "rate": 1.32, "bp": (420.0, 5600.0), "dur": 0.70, "pan": 0.16},
    ], _t("pellet_pinch"), master_gain=0.90, pan=0.0, reverb=0.12)

    place_layered(buf, [
        {"name": "electric_spark_zap.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 1.14, "hp": 240.0, "sub_hz": 56.0, "sub_gain": 0.38},
        {"name": "metal_impact_clang.wav", "offset_ms": 8.0, "gain": 0.68, "rate": 1.42, "hp": 360.0, "dur": 0.65},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 16.0, "gain": 0.60, "rate": 1.28, "hp": 160.0, "dur": 0.75},
    ], _t("primer_spark"), master_gain=0.96, pan=0.0, reverb=0.12)

    # Beat 2A/2B: Flash-hole jet (f=484), smokeless powder ignition (f=604), blistering gas roar (f=674)
    place_layered(buf, [
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 1.18, "hp": 120.0, "dur": 1.25, "sub_hz": 52.0, "sub_gain": 0.42},
        {"name": "pneumatic_release.wav", "offset_ms": 12.0, "gain": 0.54, "rate": 1.26, "bp": (240.0, 5200.0), "dur": 0.85, "pan": 0.14},
    ], _t("flash_jet"), master_gain=0.94, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.94, "dur": 1.50, "sub_hz": 48.0, "sub_gain": 0.48},
        {"name": "fire_crackle_loop.wav", "offset_ms": 20.0, "gain": 0.68, "rate": 1.18, "hp": 320.0, "dur": 1.35, "pan": -0.18},
    ], _t("powder_ignite"), master_gain=0.95, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "rpg_launch_whoosh.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 0.96, "hp": 85.0, "dur": 1.75, "sub_hz": 45.0, "sub_gain": 0.52},
        {"name": "flamethrower_roar.wav", "offset_ms": 24.0, "gain": 0.62, "rate": 1.04, "bp": (120.0, 4200.0), "dur": 1.85, "pan": 0.14},
    ], _t("gas_roar"), master_gain=0.95, pan=0.0, reverb=0.16)

    # Beat 3: 35,000 PSI brass obturation swell (f=788), chamber seal lock (f=904), peak PSI (f=988), bullet shove (f=1142)
    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.74, "rate": 0.96, "bp": (260.0, 4800.0), "dur": 1.55, "pan": -0.18},
        {"name": "cinema_riser_tension.wav", "offset_ms": 24.0, "gain": 0.58, "rate": 0.94, "hp": 80.0, "lp": 3800.0, "dur": 2.25},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 40.0, "gain": 0.56, "rate": 0.94, "bp": (220.0, 5200.0), "dur": 1.75, "pan": 0.18},
    ], _t("brass_swell"), master_gain=0.94, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.88, "sub_hz": 46.0, "sub_gain": 0.48},
        {"name": "metal_latch_snap.wav", "offset_ms": 12.0, "gain": 0.78, "rate": 0.96, "hp": 240.0},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 20.0, "gain": 0.54, "rate": 1.10, "hp": 260.0, "dur": 1.35},
    ], _t("seal_lock"), master_gain=0.94, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "cinema_riser_tension.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 1.14, "hp": 90.0, "dur": 2.10},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 20.0, "gain": 0.68, "rate": 1.22, "hp": 240.0, "dur": 2.00},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 0.96, "lp": 320.0, "dur": 1.15},
    ], _t("pressure_peak"), master_gain=0.94, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 0.92, "sub_hz": 48.0, "sub_gain": 0.46, "dur": 1.15},
        {"name": "metal_scrape_slide.wav", "offset_ms": 18.0, "gain": 0.66, "rate": 1.16, "bp": (360.0, 5600.0), "dur": 1.35},
        {"name": "rpg_launch_whoosh.wav", "offset_ms": 28.0, "gain": 0.58, "rate": 1.12, "hp": 120.0, "dur": 1.35},
    ], _t("bullet_shove"), master_gain=0.94, pan=0.0, reverb=0.14)

    # Beat 4: Helical rifling bite (f=1274, f=1348), 80,000 RPM spin (f=1418) into BGM silence (f=1468..1486)
    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 1.22, "bp": (380.0, 6200.0), "dur": 1.25, "pan": -0.18},
        {"name": "metal_impact_clang.wav", "offset_ms": 14.0, "gain": 0.56, "rate": 1.32, "hp": 340.0, "dur": 0.65},
    ], _t("rifling_enter"), master_gain=0.92, pan=0.0, reverb=0.12)

    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.38, "bp": (480.0, 6800.0), "dur": 1.20, "pan": 0.16},
        {"name": "machinery_servo.wav", "offset_ms": 18.0, "gain": 0.54, "rate": 1.48, "bp": (340.0, 5400.0), "dur": 1.15},
        {"name": "cinema_riser_tension.wav", "offset_ms": 20.0, "gain": 0.52, "rate": 1.32, "hp": 120.0, "dur": 1.85, "fade_out": 0.05},
    ], _t("rifling_bite"), master_gain=0.94, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 1.28, "hp": 320.0, "dur": 0.50},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 30.0, "gain": 0.56, "rate": 1.38, "hp": 220.0, "dur": 0.72, "fade_out": 0.04},
    ], _t("spin_80k"), master_gain=0.92, pan=0.10, reverb=0.12)

    # HERO MONEY-SHOT — Supersonic muzzle exit blast (f=1485) & free flight streak (f=1500)
    place_layered(buf, [
        {"name": "gunshot_heavy.wav", "offset_ms": 0.0, "gain": 1.02, "rate": 1.02, "sub_hz": 42.0, "sub_gain": 0.72},
        {"name": "cinema_sub_drop.wav", "offset_ms": 6.0, "gain": 0.78, "rate": 0.90, "lp": 360.0, "dur": 1.20},
        {"name": "explosion_crack_c4.wav", "offset_ms": 8.0, "gain": 0.58, "rate": 1.22, "hp": 120.0, "dur": 1.10},
        {"name": "bullet_whizz.wav", "offset_ms": 22.0, "gain": 0.94, "rate": 1.14, "hp": 240.0, "pan": 0.26},
    ], _t("muzzle_exit"), master_gain=1.00, pan=0.0, reverb=0.18)

    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.74, "rate": 0.96, "hp": 220.0, "pan": 0.35},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 16.0, "gain": 0.46, "rate": 1.12, "hp": 180.0, "dur": 0.85, "pan": 0.30, "fade_out": 0.15},
    ], _t("flight_cruise"), master_gain=0.88, pan=0.0, reverb=0.14)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Bullet Ignition -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
