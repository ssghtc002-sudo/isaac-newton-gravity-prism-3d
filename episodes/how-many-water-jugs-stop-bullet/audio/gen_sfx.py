"""gen_sfx.py — Real Studio Foley for S3-05 Water Jugs vs Bullet (`studio_sfx_engine`, ZERO synth, <= 185 lines)."""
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

import waterjugs_contract as C  # noqa: E402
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
    n_fi, n_fo = int(round(0.010 * SR)), int(round(0.20 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.92:
        buf = buf * (0.92 / pk)
    buf = (np.tanh(buf * 1.05) / np.tanh(1.05)).astype(np.float32)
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

    # Subtle open-air desert proving range ambience (low level -> crystal-clear VO!)
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.014, lo=70.0, hi=850.0, fade_s=0.35, rate=0.58)

    # Shot 1A (0..2.5s): 5.56 rifle crack + 9mm pistol shot + supersonic overtake whip
    place_layered(buf, [
        {"name": "gunshot_rifle.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.08, "sub_hz": 56.0, "sub_gain": 0.48, "pan": -0.24},
        {"name": "bullet_whizz.wav", "offset_ms": 45.0, "gain": 0.72, "rate": 1.32, "hp": 320.0, "dur": 0.42, "pan": -0.14},
    ], _t("rifle_fire"), master_gain=0.90, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 0.98, "sub_hz": 48.0, "sub_gain": 0.44, "pan": 0.20},
        {"name": "bullet_whizz.wav", "offset_ms": 60.0, "gain": 0.56, "rate": 0.92, "bp": (200.0, 3200.0), "dur": 0.44, "pan": 0.14},
    ], _t("pistol_fire"), master_gain=0.86, pan=0.0, reverb=0.14)

    place_foley(buf, "cinema_whoosh_fast.wav", _t("bullets_overtake"), gain=0.58, rate=1.35, bp=(260.0, 4800.0), dur=0.45, pan=-0.10, reverb=0.10)

    # Shot 1B (2.5..6.4s): 5.56 slams Top Jug #1 -> 9mm punches Bottom Jug #1 -> 5.56 enters Jug #2
    place_layered(buf, [
        {"name": "water_splash_heavy.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.18, "sub_hz": 50.0, "sub_gain": 0.54},
        {"name": "bottle_smash.wav", "offset_ms": 8.0, "gain": 0.62, "rate": 1.14, "hp": 420.0, "dur": 0.55, "pan": -0.15},
        {"name": "water_plunge_submerge.wav", "offset_ms": 14.0, "gain": 0.76, "rate": 1.12, "dur": 0.72, "pan": 0.12},
    ], _t("rifle_jug1_hit"), master_gain=0.92, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "water_plunge_submerge.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 0.94, "lp": 2400.0, "dur": 0.62},
        {"name": "punch_hit_heavy.wav", "offset_ms": 6.0, "gain": 0.54, "rate": 1.04, "lp": 1600.0, "dur": 0.35, "pan": 0.16},
    ], _t("pistol_jug1_hit"), master_gain=0.84, pan=0.0, reverb=0.12)

    place_layered(buf, [
        {"name": "explosion_underwater.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.12, "lp": 1800.0, "dur": 0.95},
        {"name": "water_splash_heavy.wav", "offset_ms": 20.0, "gain": 0.78, "rate": 1.08, "hp": 220.0, "dur": 0.85, "pan": -0.16},
    ], _t("rifle_jug2_hit"), master_gain=0.88, pan=0.0, reverb=0.16)

    # Shot 1C (6.4..10.3s): 9mm glides into Jug #2 -> 300ms silence -> VIOLENT Top Jug #1-#2 explosion on "It doesn't."!
    place_layered(buf, [
        {"name": "water_plunge_submerge.wav", "offset_ms": 0.0, "gain": 0.70, "rate": 0.92, "dur": 0.55, "pan": 0.15},
        {"name": "underwater_bubbles.wav", "offset_ms": 25.0, "gain": 0.42, "rate": 1.10, "hp": 240.0, "dur": 0.75},
    ], _t("pistol_jug2_hit"), master_gain=0.80, pan=0.0, reverb=0.12)

    place_layered(buf, [
        {"name": "explosion_underwater.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.96, "sub_hz": 44.0, "sub_gain": 0.68},
        {"name": "water_splash_heavy.wav", "offset_ms": 12.0, "gain": 0.96, "rate": 1.04, "hp": 180.0, "dur": 1.35, "pan": -0.14},
        {"name": "bottle_smash.wav", "offset_ms": 18.0, "gain": 0.68, "rate": 0.95, "hp": 360.0, "dur": 0.70, "pan": 0.18},
        {"name": "cinema_sub_drop.wav", "offset_ms": 10.0, "gain": 0.76, "rate": 0.94, "lp": 280.0, "dur": 0.95},
    ], _t("rifle_jug12_burst"), master_gain=0.96, pan=0.0, reverb=0.18)

    # Beat 2 (10.3..19.3s): Cutaway hydrodynamic drag pressure + 9mm gliding Jug #3/#4 + 5.56 SHATTER!
    place_foley(buf, "cinema_whoosh_fast.wav", _t("cutaway_open"), gain=0.44, rate=1.22, bp=(220.0, 3800.0), dur=0.40, reverb=0.10)
    place_bed(buf, "underwater_rumble.wav", _t("cutaway_open"), _t("payoff_pullback") - _t("cutaway_open"),
              gain=0.028, lo=55.0, hi=550.0, fade_s=0.30, rate=0.92)

    place_layered(buf, [
        {"name": "water_plunge_submerge.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 0.96, "dur": 0.50, "pan": 0.18},
        {"name": "underwater_bubbles.wav", "offset_ms": 20.0, "gain": 0.44, "rate": 1.08, "hp": 260.0, "dur": 0.80},
    ], _t("pistol_jug3_hit"), master_gain=0.80, pan=0.0, reverb=0.12)

    place_layered(buf, [
        {"name": "hydraulic_hiss.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 0.88, "bp": (140.0, 2200.0), "dur": 1.30, "pan": -0.14},
        {"name": "underwater_bubbles.wav", "offset_ms": 30.0, "gain": 0.46, "rate": 0.94, "bp": (180.0, 2600.0), "dur": 1.25},
    ], _t("drag_rings_peak"), master_gain=0.80, pan=0.0, reverb=0.14)

    place_foley(buf, "water_plunge_submerge.wav", _t("pistol_jug4_hit"), gain=0.66, rate=0.94, dur=0.52, pan=0.18, reverb=0.12)

    # HERO SHATTER — 5.56 bullet shatters into 16 fragments inside Top Jug #2-#3!
    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.12, "bp": (220.0, 5200.0), "dur": 0.82},
        {"name": "glass_shatter_heavy.wav", "offset_ms": 10.0, "gain": 0.84, "rate": 1.18, "hp": 360.0, "dur": 0.95, "pan": -0.16},
        {"name": "explosion_underwater.wav", "offset_ms": 14.0, "gain": 0.80, "rate": 1.04, "sub_hz": 48.0, "sub_gain": 0.52, "dur": 0.90},
        {"name": "metal_impact_clang.wav", "offset_ms": 28.0, "gain": 0.58, "rate": 1.24, "hp": 420.0, "dur": 0.55, "pan": 0.16},
    ], _t("rifle_shatter"), master_gain=0.94, pan=0.0, reverb=0.16)

    # Beat 3 (19.3..24.5s): 6-jug pullback + intact 9mm punching through Jug #5 & #6 + sunlit water jets!
    place_foley(buf, "cinema_whoosh_fast.wav", _t("payoff_pullback"), gain=0.40, rate=0.96, bp=(180.0, 3200.0), dur=0.45, reverb=0.12)

    place_layered(buf, [
        {"name": "water_plunge_submerge.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 0.92, "dur": 0.65, "pan": 0.14},
        {"name": "water_splash_heavy.wav", "offset_ms": 22.0, "gain": 0.84, "rate": 1.06, "hp": 240.0, "dur": 1.15, "pan": -0.12},
    ], _t("pistol_jug5_hit"), master_gain=0.88, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "water_plunge_submerge.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 0.86, "sub_hz": 50.0, "sub_gain": 0.44, "dur": 0.72, "pan": 0.22},
        {"name": "water_splash_heavy.wav", "offset_ms": 18.0, "gain": 0.88, "rate": 0.98, "hp": 220.0, "dur": 1.45, "fade_out": 0.35},
        {"name": "underwater_bubbles.wav", "offset_ms": 45.0, "gain": 0.54, "rate": 1.04, "hp": 220.0, "dur": 1.45, "fade_out": 0.35},
    ], _t("pistol_jug6_hit"), master_gain=0.90, pan=0.0, reverb=0.16)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Water Jugs vs Bullet -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
