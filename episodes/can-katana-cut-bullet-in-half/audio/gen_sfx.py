"""gen_sfx.py — 100% Real CC0 Studio Foley for S3-03 Katana vs 9mm (`studio_sfx_engine`, ZERO synth, <= 160 lines)."""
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

import katana_contract as C  # noqa: E402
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
    n_fi, n_fo = int(round(0.010 * SR)), int(round(0.22 * SR))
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

    # Quiet moody Japanese ballistic dojo room-tone bed
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.016, lo=60.0, hi=680.0, fade_s=0.35, rate=0.55)

    # Shot 1A (0..1.4s): Crisp 9mm muzzle crack + supersonic bullet whizz toward razor blade
    place_layered(buf, [
        {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.05, "sub_hz": 52.0, "sub_gain": 0.38, "pan": -0.30},
        {"name": "metal_latch_snap.wav", "offset_ms": 12.0, "gain": 0.42, "rate": 1.24, "hp": 380.0, "pan": -0.25},
    ], _t("pistol_fire"), master_gain=0.84, pan=0.0, reverb=0.14)
    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 1.06, "hp": 260.0, "pan": -0.10},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 16.0, "gain": 0.34, "rate": 1.35, "bp": (320.0, 5200.0), "dur": 0.44, "pan": 0.08},
    ], _t("bullet_whiz"), master_gain=0.82, pan=0.0, reverb=0.12)

    # Shot 1B (1.42s): Katana steel shimmer draw & heavy vise clamp lock establish
    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 1.36, "bp": (680.0, 7400.0), "dur": 0.58, "pan": 0.14},
        {"name": "metal_clank_heavy.wav", "offset_ms": 22.0, "gain": 0.42, "rate": 0.88, "lp": 2400.0, "dur": 0.48, "pan": -0.12},
    ], _t("katana_reveal"), master_gain=0.78, pan=0.0, reverb=0.18)

    # Shot 1C (4.12s): Slow-motion orbital push-in tension & razor blade-kiss shimmer (f=472)
    place_foley(buf, "cinema_whoosh_fast.wav", _t("tension_push"), gain=0.34, pan=0.0, rate=0.76, bp=(180.0, 2600.0), dur=0.68, reverb=0.14)
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.48, "hp": 420.0, "dur": 0.65, "pan": 0.0},
        {"name": "bullet_ricochet.wav", "offset_ms": 8.0, "gain": 0.46, "rate": 1.32, "bp": (900.0, 7600.0), "dur": 0.42, "pan": 0.12},
        {"name": "electric_spark_zap.wav", "offset_ms": 10.0, "gain": 0.38, "rate": 1.40, "hp": 1100.0, "dur": 0.28, "pan": -0.10},
    ], _t("blade_kiss"), master_gain=0.86, pan=0.0, reverb=0.18)

    # Beat 2 (8.95..13.00s): Macro material contrast — soft lead deformation vs hardened folded steel resonance
    place_foley(buf, "metal_scrape_slide.wav", _t("cutaway_enter"), gain=0.40, pan=-0.10, rate=1.18, bp=(420.0, 5200.0), dur=0.52, reverb=0.14)
    place_foley(buf, "metal_tear_rupture.wav", _t("lead_highlight"), gain=0.52, pan=-0.18, rate=0.84, bp=(180.0, 2400.0), dur=0.78, reverb=0.12)
    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.54, "rate": 1.62, "bp": (1100.0, 8200.0), "dur": 0.88, "pan": 0.18},
        {"name": "cinema_riser_tension.wav", "offset_ms": 40.0, "gain": 0.46, "rate": 1.18, "hp": 120.0, "lp": 2900.0, "dur": 1.68, "fade_out": 0.04},
    ], _t("steel_highlight"), master_gain=0.76, pan=0.0, reverb=0.16)

    # Subtle razor-tension click inside silence ramp before clean split (f=793)
    place_foley(buf, "metal_latch_snap.wav", _t("split_cut"), gain=0.46, pan=0.0, rate=1.55, hp=820.0, dur=0.16, reverb=0.10)

    # Beat 3 HERO MONEY-SHOT (f=800): Clean surgical katana slice + sparkling molten shear + deep sub hit!
    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.54, "bp": (720.0, 9200.0), "dur": 0.82, "pan": 0.0},
        {"name": "metal_tear_rupture.wav", "offset_ms": 6.0, "gain": 0.88, "rate": 1.18, "sub_hz": 46.0, "sub_gain": 0.62, "dur": 0.72},
        {"name": "metal_impact_clang.wav", "offset_ms": 8.0, "gain": 0.78, "rate": 1.68, "hp": 650.0, "dur": 0.95, "pan": 0.08},
        {"name": "cinema_sub_drop.wav", "offset_ms": 10.0, "gain": 0.74, "rate": 0.92, "lp": 310.0, "dur": 1.25},
        {"name": "electric_spark_zap.wav", "offset_ms": 18.0, "gain": 0.48, "rate": 1.45, "hp": 1200.0, "dur": 0.45, "pan": -0.18},
    ], _t("split_climax"), master_gain=0.96, pan=0.0, reverb=0.20)

    # Symmetrical diverging halves curling cleanly past both cheeks of the katana (stereo L/R separation!)
    place_layered(buf, [
        {"name": "bullet_ricochet.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 1.22, "hp": 520.0, "dur": 0.68, "pan": -0.58},
        {"name": "bullet_ricochet.wav", "offset_ms": 22.0, "gain": 0.64, "rate": 1.28, "hp": 580.0, "dur": 0.68, "pan": 0.58},
        {"name": "electric_spark_zap.wav", "offset_ms": 40.0, "gain": 0.36, "rate": 1.32, "hp": 1100.0, "dur": 0.42, "pan": 0.20},
    ], _t("halves_diverge"), master_gain=0.82, pan=0.0, reverb=0.18)

    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 0.94, "hp": 260.0, "dur": 0.70, "pan": -0.68},
        {"name": "bullet_whizz.wav", "offset_ms": 28.0, "gain": 0.66, "rate": 1.02, "hp": 280.0, "dur": 0.70, "pan": 0.68},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 10.0, "gain": 0.38, "rate": 0.86, "bp": (220.0, 3800.0), "dur": 0.78},
    ], _t("fly_past_whoosh"), master_gain=0.80, pan=0.0, reverb=0.18)

    # Clean metallic katana harmonic resonance lingering in silent payoff hold (f=1165)
    place_foley(buf, "metal_impact_clang.wav", _t("payoff_hold"), gain=0.38, pan=0.0, rate=1.78, bp=(900.0, 7200.0), dur=1.05, reverb=0.28)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Katana Split -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
