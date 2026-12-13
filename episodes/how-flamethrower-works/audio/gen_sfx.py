"""gen_sfx.py — Real Studio CC0 Foley for S2-09 Flamethrower V2 (`studio_sfx_engine`, ZERO synth, <= 200 lines)."""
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

import flamethrower_contract as C  # noqa: E402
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
    buf = (np.tanh(buf * 1.12) / np.tanh(1.12)).astype(np.float32)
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

    # Mode D dusk proving-range twilight wind bed across open concrete firing lane
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.022, lo=85.0, hi=960.0, fade_s=0.35, rate=0.72)

    # Beat 1: Wand trigger squeeze, brass poppet valve clack & backpack reveal whoosh
    place_layered(buf, [
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.04, "hp": 320.0, "dur": 0.28},
        {"name": "metal_latch_snap.wav", "offset_ms": 14.0, "gain": 0.72, "rate": 1.12, "hp": 220.0, "dur": 0.32},
    ], _t("trigger_squeeze"), master_gain=0.92, pan=-0.10, reverb=0.10)

    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 1.08, "rate": 0.94, "sub_hz": 58.0, "sub_gain": 0.34, "dur": 0.36},
        {"name": "gun_click_sear.wav", "offset_ms": 6.0, "gain": 0.88, "rate": 0.96, "hp": 420.0, "dur": 0.26},
        {"name": "pneumatic_release.wav", "offset_ms": 18.0, "gain": 0.42, "rate": 1.24, "bp": (900.0, 6200.0), "dur": 0.22},
    ], _t("valve_clack"), master_gain=1.02, pan=-0.04, reverb=0.12)

    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 0.96, "bp": (140.0, 2800.0), "dur": 0.72},
        {"name": "metal_clank_heavy.wav", "offset_ms": 40.0, "gain": 0.38, "rate": 0.88, "bp": (180.0, 3200.0), "dur": 0.45},
    ], _t("gas_myth_reveal"), master_gain=0.84, pan=-0.08, reverb=0.14)

    # Beat 2: 2,000 PSI pressurized nitrogen valve open, gauge spike, peak push & zero-O2 airtight seal
    place_layered(buf, [
        {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.96, "hp": 160.0, "dur": 0.65},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 20.0, "gain": 0.78, "rate": 1.02, "bp": (850.0, 8600.0), "dur": 2.95, "fade_in": 0.08, "fade_out": 0.24},
        {"name": "hydraulic_hiss.wav", "offset_ms": 80.0, "gain": 0.54, "rate": 0.92, "bp": (180.0, 2600.0), "dur": 2.40, "fade_in": 0.14, "fade_out": 0.22},
    ], _t("nitrogen_valve_open"), master_gain=0.92, pan=-0.08, reverb=0.12)

    place_layered(buf, [
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.48, "hp": 1200.0, "dur": 0.20},
        {"name": "metal_latch_snap.wav", "offset_ms": 10.0, "gain": 0.62, "rate": 1.32, "hp": 800.0, "dur": 0.24},
    ], _t("gauge_spike"), master_gain=0.88, pan=-0.04, reverb=0.10)

    place_layered(buf, [
        {"name": "hydraulic_hiss.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 0.84, "bp": (120.0, 2200.0), "dur": 1.45, "fade_in": 0.12, "fade_out": 0.22},
        {"name": "cinema_sub_drop.wav", "offset_ms": 15.0, "gain": 0.46, "rate": 0.92, "lp": 160.0, "dur": 0.85, "fade_in": 0.06, "fade_out": 0.18},
    ], _t("nitrogen_push_peak"), master_gain=0.84, pan=0.0, reverb=0.12)

    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.08, "hp": 260.0, "dur": 0.30},
        {"name": "pneumatic_release.wav", "offset_ms": 12.0, "gain": 0.64, "rate": 1.18, "bp": (380.0, 4200.0), "dur": 0.34},
    ], _t("zero_o2_seal"), master_gain=0.88, pan=-0.10, reverb=0.10)

    # Beat 3A: Thick sticky napalm gel reveal, live valve snap & high-pressure gel rope surging down barrel
    place_layered(buf, [
        {"name": "mud_squelch.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.86, "bp": (120.0, 3200.0), "dur": 1.45, "fade_in": 0.06, "fade_out": 0.20},
        {"name": "underwater_bubbles.wav", "offset_ms": 40.0, "gain": 0.46, "rate": 0.80, "bp": (160.0, 1800.0), "dur": 1.95, "fade_in": 0.14, "fade_out": 0.24},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.36, "rate": 0.92, "bp": (160.0, 2200.0), "dur": 0.60},
    ], _t("gel_reveal"), master_gain=0.86, pan=-0.12, reverb=0.12)

    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 0.92, "sub_hz": 56.0, "sub_gain": 0.42, "dur": 0.36},
        {"name": "gun_click_sear.wav", "offset_ms": 4.0, "gain": 0.94, "rate": 0.98, "hp": 360.0, "dur": 0.24},
        {"name": "pneumatic_release.wav", "offset_ms": 16.0, "gain": 0.72, "rate": 1.06, "hp": 220.0, "dur": 0.38},
    ], _t("valve_open"), master_gain=1.02, pan=0.04, reverb=0.12)

    gel_dur = max(1.6, _t("bgm_silence_start") - _t("gel_surge_start") + 0.18)
    place_layered(buf, [
        {"name": "hydraulic_hiss.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.08, "bp": (140.0, 4200.0), "dur": gel_dur, "fade_in": 0.04, "fade_out": 0.12},
        {"name": "mud_squelch.wav", "offset_ms": 20.0, "gain": 0.84, "rate": 1.12, "bp": (160.0, 3600.0), "dur": min(1.5, gel_dur), "fade_in": 0.04, "fade_out": 0.14},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 40.0, "gain": 0.56, "rate": 1.18, "bp": (900.0, 6800.0), "dur": gel_dur, "fade_in": 0.08, "fade_out": 0.12},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 180.0, "gain": 0.62, "rate": 1.14, "bp": (180.0, 3200.0), "dur": 0.95},
    ], _t("gel_surge_start"), master_gain=0.96, pan=0.04, reverb=0.12)

    # Beat 3B CLIMAX: Pyrotechnic flare pop (right after 300ms BGM silence) -> roaring liquid-fire jet
    place_layered(buf, [
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 1.04, "rate": 1.28, "hp": 140.0, "dur": 0.72},
        {"name": "electric_spark_zap.wav", "offset_ms": 4.0, "gain": 0.82, "rate": 1.22, "hp": 1600.0, "dur": 0.48},
        {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.16, "sub_hz": 54.0, "sub_gain": 0.44, "dur": 0.30},
        {"name": "fire_crackle_loop.wav", "offset_ms": 18.0, "gain": 0.58, "rate": 1.12, "hp": 1400.0, "dur": 0.68},
    ], _t("flare_pop"), master_gain=1.06, pan=0.04, reverb=0.14)

    jet_dur = max(3.6, _t("concrete_splash") - _t("muzzle_ignite") + 0.55)
    place_layered(buf, [
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 1.16, "rate": 0.86, "sub_hz": 45.0, "sub_gain": 0.72, "dur": 1.65},
        {"name": "flamethrower_roar.wav", "offset_ms": 12.0, "gain": 1.18, "rate": 0.94, "dur": min(3.4, jet_dur), "fade_in": 0.02, "fade_out": 0.26},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.88, "lp": 190.0, "dur": 1.15},
        {"name": "fire_crackle_loop.wav", "offset_ms": 30.0, "gain": 0.64, "rate": 1.04, "hp": 1100.0, "dur": min(3.2, jet_dur)},
    ], _t("muzzle_ignite"), master_gain=1.12, pan=-0.12, reverb=0.18)

    # Beat 4A: Heavy burning gel rope slicing crosswind across the 100-ft proving range
    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.88, "bp": (140.0, 3800.0), "dur": 1.25},
        {"name": "flamethrower_roar.wav", "offset_ms": 0.0, "gain": 1.04, "rate": 1.02, "dur": 2.95, "fade_in": 0.14, "fade_out": 0.28},
        {"name": "wind_rush_freefall.wav", "offset_ms": 30.0, "gain": 0.52, "rate": 1.16, "bp": (360.0, 4200.0), "dur": 2.40, "fade_in": 0.16, "fade_out": 0.26},
    ], _t("wind_slice_start"), master_gain=1.00, pan=0.06, reverb=0.18)

    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 0.96, "bp": (180.0, 4200.0), "dur": 0.95},
        {"name": "fire_crackle_loop.wav", "offset_ms": 20.0, "gain": 0.62, "rate": 1.08, "hp": 900.0, "dur": 1.65, "fade_in": 0.10, "fade_out": 0.22},
    ], _t("arc_apex"), master_gain=0.92, pan=0.18, reverb=0.18)

    # Beat 4B PAYOFF: Heavy viscous fiery napalm SPLASH onto concrete wall + sustained sticking burn & sizzle
    place_layered(buf, [
        {"name": "mud_squelch.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 0.84, "bp": (90.0, 4400.0), "dur": 1.35},
        {"name": "water_splash_heavy.wav", "offset_ms": 6.0, "gain": 1.06, "rate": 0.88, "bp": (140.0, 5200.0), "dur": 1.55},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 8.0, "gain": 1.12, "rate": 0.90, "sub_hz": 44.0, "sub_gain": 0.76, "dur": 1.45},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.92, "lp": 190.0, "dur": 1.10},
        {"name": "flamethrower_roar.wav", "offset_ms": 20.0, "gain": 0.98, "rate": 0.96, "dur": 2.40, "fade_in": 0.04, "fade_out": 0.26},
    ], _t("concrete_splash"), master_gain=1.12, pan=0.10, reverb=0.20)

    rem_cling = max(0.8, C.DURATION_S - _t("gel_cling_burn") - 0.04)
    place_layered(buf, [
        {"name": "flamethrower_roar.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 0.98, "bp": (110.0, 4400.0), "dur": rem_cling, "fade_in": 0.12, "fade_out": 0.22},
        {"name": "fire_crackle_loop.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.06, "hp": 650.0, "dur": rem_cling, "fade_in": 0.08, "fade_out": 0.20},
        {"name": "mud_squelch.wav", "offset_ms": 60.0, "gain": 0.44, "rate": 1.18, "bp": (260.0, 3800.0), "dur": min(1.1, rem_cling), "fade_in": 0.08, "fade_out": 0.22},
    ], _t("gel_cling_burn"), master_gain=0.94, pan=0.06, reverb=0.16)

    rem_outro = max(0.3, C.DURATION_S - _t("outro_sizzle") - 0.02)
    place_foley(buf, "gas_hiss_pressurized.wav", _t("outro_sizzle"), gain=0.34, pan=0.04, rate=1.24,
                bp=(1800.0, 8200.0), dur=rem_outro, fade_in=0.06, fade_out=0.18, reverb=0.12)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Flamethrower V2 -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
