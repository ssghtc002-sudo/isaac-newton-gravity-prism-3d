"""gen_sfx.py — Real Studio Foley for S2-19 How a Grenade Launcher Works (`studio_sfx_engine`, ZERO synth, <= 220 lines)."""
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

import grenade_contract as C  # noqa: E402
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
    buf = (np.tanh(buf * 1.10) / np.tanh(1.10)).astype(np.float32)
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

    # Mode C sunlit hillside firing range open-air wind ambience bed
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.022, lo=90.0, hi=950.0, fade_s=0.35, rate=0.64)

    # Shot 1A early trigger squeeze tension (f=14) -> crisp M203 trigger sear pull & click (f=73)
    place_foley(buf, "spring_release.wav", 14.0 / float(C.FPS), gain=0.46, pan=-0.16, rate=0.92, bp=(260.0, 4200.0), dur=0.55, reverb=0.08)
    place_layered(buf, [
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 1.04, "hp": 220.0},
        {"name": "metal_latch_snap.wav", "offset_ms": 7.0, "gain": 0.94, "rate": 1.08, "hp": 240.0},
        {"name": "spring_release.wav", "offset_ms": 14.0, "gain": 0.56, "rate": 1.24, "hp": 320.0, "dur": 0.42},
    ], _t("trigger_pull_click"), master_gain=0.96, pan=-0.10, reverb=0.10)

    # Firing pin striker impact & enclosed copper-cup primer/powder ignition pop (f=91)
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.32, "bp": (320.0, 5600.0), "dur": 0.48},
        {"name": "explosion_crack_c4.wav", "offset_ms": 6.0, "gain": 0.76, "rate": 1.38, "bp": (220.0, 4800.0), "dur": 0.45, "sub_hz": 58.0, "sub_gain": 0.44},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 12.0, "gain": 0.92, "rate": 1.15, "hp": 110.0, "dur": 1.15},
    ], _t("firing_pin_ignite"), master_gain=0.96, pan=0.04, reverb=0.12)

    # Beat 1C: 35,000 PSI pressurized high-pressure copper cup thermal surge (f=286)
    place_layered(buf, [
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 0.96, "lp": 360.0, "dur": 1.30},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 14.0, "gain": 0.84, "rate": 0.88, "bp": (110.0, 3400.0), "dur": 1.75},
        {"name": "cinema_riser_tension.wav", "offset_ms": 20.0, "gain": 0.52, "rate": 1.05, "hp": 90.0, "lp": 3800.0, "dur": 2.00},
    ], _t("high_pressure_spike"), master_gain=0.94, pan=0.0, reverb=0.14)

    # Beat 2A: Pressurized gas bleeding smoothly through 6 small precision vent holes (f=526)
    place_layered(buf, [
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.24, "bp": (850.0, 7400.0), "dur": 2.45, "pan": -0.14},
        {"name": "pneumatic_release.wav", "offset_ms": 18.0, "gain": 0.74, "rate": 1.14, "bp": (380.0, 5600.0), "dur": 1.35, "pan": 0.14},
    ], _t("vent_gas_bleed"), master_gain=0.94, pan=0.0, reverb=0.12)

    # Beat 2B: Wide low-pressure emerald-cyan expansion chamber fill (f=664) & 3,000 PSI settle (f=776)
    place_layered(buf, [
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.80, "bp": (160.0, 2600.0), "dur": 2.20},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 20.0, "gain": 0.48, "rate": 0.72, "bp": (120.0, 1400.0), "dur": 1.65},
    ], _t("low_chamber_fill"), master_gain=0.90, pan=0.0, reverb=0.14)
    place_foley(buf, "cinema_sub_drop.wav", _t("low_pressure_3000"), gain=0.52, pan=0.0, rate=1.18, lp=260.0, dur=0.90, reverb=0.10)

    # Beat 2C: Iconic hollow M203 40mm THOOMP launch (f=935) + gentle cushioned shoulder recoil push (f=983)
    place_layered(buf, [
        {"name": "grenade_launcher_thump.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 0.98, "sub_hz": 52.0, "sub_gain": 0.62},
        {"name": "cinema_sub_drop.wav", "offset_ms": 4.0, "gain": 0.74, "rate": 0.94, "lp": 320.0, "dur": 1.05},
        {"name": "pneumatic_release.wav", "offset_ms": 14.0, "gain": 0.56, "rate": 0.86, "bp": (160.0, 2200.0), "dur": 0.95},
    ], _t("thoomp_launch"), master_gain=1.06, pan=0.0, reverb=0.18)

    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 0.86, "lp": 620.0, "dur": 0.48},
        {"name": "spring_release.wav", "offset_ms": 18.0, "gain": 0.54, "rate": 0.88, "bp": (180.0, 2400.0), "dur": 0.50},
    ], _t("gentle_shoulder_push"), master_gain=0.88, pan=-0.16, reverb=0.10)

    # Beat 3A: 6-groove helical rifling copper-band spin down transparent barrel (f=1057..1242)
    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 1.24, "bp": (360.0, 6200.0), "dur": 2.40, "pan": -0.14},
        {"name": "machinery_servo.wav", "offset_ms": 22.0, "gain": 0.62, "rate": 1.38, "bp": (320.0, 5200.0), "dur": 2.35, "pan": 0.14},
    ], _t("rifled_barrel_spin"), master_gain=0.88, pan=0.0, reverb=0.12)

    # Beat 3B: Whistling 3,600 RPM spinning flight right after 300ms BGM silence (f=1261)
    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.88, "hp": 220.0, "pan": -0.18},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 24.0, "gain": 0.66, "rate": 1.08, "bp": (260.0, 4200.0), "dur": 1.65, "pan": 0.18},
    ], _t("spin_flight_start"), master_gain=0.92, pan=0.0, reverb=0.14)

    # Centrifugal safety weights flinging outward on springs (f=1304) -> razor-sharp 15m brass arming CLICK (f=1389)
    place_layered(buf, [
        {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.28, "hp": 260.0, "dur": 0.75},
        {"name": "metal_scrape_slide.wav", "offset_ms": 14.0, "gain": 0.54, "rate": 1.42, "bp": (520.0, 6400.0), "dur": 0.65},
    ], _t("safety_weights_fling"), master_gain=0.92, pan=0.0, reverb=0.10)

    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.22, "hp": 320.0},
        {"name": "gun_click_sear.wav", "offset_ms": 4.0, "gain": 1.02, "rate": 1.32, "hp": 380.0},
        {"name": "metal_impact_clang.wav", "offset_ms": 8.0, "gain": 0.56, "rate": 1.65, "hp": 600.0, "dur": 0.35},
    ], _t("arming_click_15m"), master_gain=1.02, pan=0.06, reverb=0.10)

    # HERO IMPACT: MASSIVE 22m live 40mm sandbag berm detonation (f=1468) + dirt/sandbag blast shower
    place_layered(buf, [
        {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.00, "sub_hz": 44.0, "sub_gain": 0.72},
        {"name": "explosion_deep_boom.wav", "offset_ms": 8.0, "gain": 1.14, "rate": 0.94, "lp": 2400.0, "dur": 1.45},
        {"name": "explosion_concussion.wav", "offset_ms": 14.0, "gain": 0.78, "rate": 0.98, "dur": 1.20},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.86, "lp": 280.0, "dur": 1.10},
        {"name": "debris_fall_dirt.wav", "offset_ms": 95.0, "gain": 0.86, "rate": 1.04, "hp": 140.0, "dur": 1.35, "pan": 0.16},
    ], _t("distant_sandbag_puff"), master_gain=1.08, pan=0.10, reverb=0.22)

    # Beat 3C Payoff: Comedic 5m close-range hollow plywood BONK dud (f=1533) + two harmless grass tumble thuds
    place_layered(buf, [
        {"name": "wood_creak_snap.wav", "offset_ms": 0.0, "gain": 1.16, "rate": 1.14, "bp": (180.0, 3400.0), "dur": 0.52},
        {"name": "punch_hit_heavy.wav", "offset_ms": 4.0, "gain": 0.96, "rate": 1.24, "bp": (140.0, 2200.0), "dur": 0.42},
        {"name": "metal_clank_heavy.wav", "offset_ms": 8.0, "gain": 0.46, "rate": 1.36, "bp": (320.0, 3600.0), "dur": 0.32},
    ], _t("plywood_bonk_dud"), master_gain=1.02, pan=0.14, reverb=0.14)
    place_foley(buf, "body_impact_thud.wav", _t("plywood_bonk_dud") + 0.68, gain=0.62, pan=-0.10, rate=1.18, lp=1200.0, dur=0.38, reverb=0.08)
    place_foley(buf, "debris_fall_dirt.wav", _t("plywood_bonk_dud") + 0.72, gain=0.38, pan=-0.12, rate=1.12, bp=(200.0, 2800.0), dur=0.45, reverb=0.08)
    place_foley(buf, "body_impact_thud.wav", _t("plywood_bonk_dud") + 1.08, gain=0.40, pan=-0.24, rate=1.28, lp=1100.0, dur=0.30, reverb=0.06)

    pk_out = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Wrote {out_wav.name} ({C.DURATION_S:.2f}s, peak={pk_out:.3f}, 100% real studio Foley)", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
