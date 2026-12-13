"""gen_sfx.py — Permanent Real-Foley Engine for S2-28 Space Rocket Engine (`studio_sfx_engine`, ZERO synth, <= 220 lines)."""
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

import rocket_contract as C  # noqa: E402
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
    n_fi, n_fo = int(round(0.012 * SR)), int(round(0.22 * SR))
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

    t_cut = _t("cutaway_open")
    t_chm = _t("chamber_ignite_3300c")
    t_sil0 = _t("bgm_silence_start")
    t_bell = _t("bell_supersonic_kick")
    t_recoil = _t("newton_recoil_surge")

    # Continuous structure-borne orbital hull resonance + real rocket vacuum thrust beds (zero atmospheric air hiss in void)
    place_bed(buf, "ship_hull_groan.wav", 0.0, t_chm + 0.20, gain=0.075, lo=38.0, hi=210.0, fade_s=0.35, rate=0.78)
    place_bed(buf, "rocket_engine_roar.wav", 0.0, t_cut + 0.15, gain=0.095, lo=50.0, hi=420.0, fade_s=0.30, rate=0.92)
    place_bed(buf, "gas_hiss_pressurized.wav", _t("cryo_valve_hiss"), t_chm, gain=0.042, lo=1600.0, hi=6800.0, fade_s=0.25, rate=1.18)
    place_bed(buf, "rocket_engine_roar.wav", t_chm, t_sil0 + 0.05, gain=0.14, lo=65.0, hi=2400.0, fade_s=0.22, rate=1.04)
    place_bed(buf, "rocket_engine_roar.wav", t_bell, C.DURATION_S, gain=0.20, lo=55.0, hi=3200.0, fade_s=0.25, rate=1.12)
    place_bed(buf, "jet_afterburner_roar.wav", t_recoil - 0.10, C.DURATION_S, gain=0.14, lo=70.0, hi=2600.0, fade_s=0.30, rate=0.96)

    # Beat 1A: Orbital vacuum bell presence & structural hum (f=4)
    place_layered(buf, [
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 0.88, "lp": 280.0, "dur": 1.65},
        {"name": "rocket_engine_roar.wav", "offset_ms": 15.0, "gain": 0.72, "rate": 0.94, "bp": (55.0, 900.0), "dur": 1.85},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 28.0, "gain": 0.42, "rate": 1.06, "bp": (140.0, 2600.0), "dur": 1.60},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.36, "rate": 0.92, "bp": (90.0, 2400.0), "dur": 1.15},
    ], _t("orbital_hum_start"), master_gain=0.90, pan=0.0, reverb=0.14)

    # Beat 1B: Air-breathing jet turbine choking & flaming out dark in empty space (f=110)
    place_layered(buf, [
        {"name": "jet_afterburner_roar.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.82, "bp": (160.0, 3200.0), "dur": 0.85, "fade_out": 0.38},
        {"name": "pneumatic_release.wav", "offset_ms": 18.0, "gain": 0.86, "rate": 0.86, "bp": (260.0, 3600.0), "dur": 0.72},
        {"name": "metal_clank_heavy.wav", "offset_ms": 30.0, "gain": 0.64, "rate": 1.14, "hp": 180.0, "dur": 0.48},
        {"name": "smoke_hiss_vent.wav", "offset_ms": 120.0, "gain": 0.56, "rate": 0.76, "bp": (300.0, 2800.0), "dur": 1.10},
    ], _t("jet_choke_flameout"), master_gain=0.96, pan=-0.20, reverb=0.12)

    # Beat 2A: CNC white upper-stage fairing unlatches & glides open (f=217)
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 1.08, "hp": 220.0},
        {"name": "machinery_servo.wav", "offset_ms": 16.0, "gain": 0.78, "rate": 1.12, "bp": (220.0, 4800.0), "dur": 1.15},
        {"name": "pneumatic_release.wav", "offset_ms": 38.0, "gain": 0.58, "rate": 1.18, "hp": 360.0, "dur": 0.85},
        {"name": "metal_clank_heavy.wav", "offset_ms": 48.0, "gain": 0.44, "rate": 0.96, "bp": (140.0, 2200.0), "dur": 0.55},
    ], t_cut, master_gain=0.92, pan=-0.08, reverb=0.12)

    # Beat 2A->2B: High-pressure cryogenic manifold valve release & propellant line pressurization (f=351)
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 1.24, "hp": 380.0},
        {"name": "pneumatic_release.wav", "offset_ms": 14.0, "gain": 0.84, "rate": 1.16, "hp": 320.0, "dur": 0.95},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 22.0, "gain": 0.94, "rate": 1.12, "hp": 1100.0, "dur": 2.10},
        {"name": "hydraulic_hiss.wav", "offset_ms": 50.0, "gain": 0.52, "rate": 1.06, "bp": (240.0, 4200.0), "dur": 1.55},
    ], _t("cryo_valve_hiss"), master_gain=0.94, pan=0.10, reverb=0.12)

    # Beat 2B: -183C cryogenic liquid oxygen boiling simmer & rime-ice crystal crackles (f=466)
    t_lox = _t("lox_frost_boil")
    place_layered(buf, [
        {"name": "steam_catapult_hiss.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.22, "bp": (900.0, 7800.0), "dur": 2.65},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 35.0, "gain": 0.78, "rate": 1.36, "hp": 2200.0, "dur": 2.90},
        {"name": "underwater_bubbles.wav", "offset_ms": 60.0, "gain": 0.72, "rate": 1.28, "bp": (320.0, 3800.0), "dur": 3.10},
    ], t_lox, master_gain=0.90, pan=0.06, reverb=0.14)
    for k, (off_s, pan_c, rt) in enumerate(((0.18, -0.22, 1.65), (0.84, 0.24, 1.82), (1.58, -0.18, 1.94), (2.36, 0.20, 1.74))):
        place_foley(buf, "glass_crack_impact.wav", t_lox + off_s, gain=0.38, pan=pan_c, rate=rt, hp=2400.0, dur=0.42, reverb=0.10)

    # Beat 2C: Twin 36,000 RPM turbopumps spool screaming up (staggered ascending servo + turbine whine, f=722)
    t_pump = _t("turbopump_spool")
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 1.08, "bp": (260.0, 5200.0), "dur": 1.35, "pan": -0.22},
        {"name": "machinery_servo.wav", "offset_ms": 260.0, "gain": 0.84, "rate": 1.46, "bp": (380.0, 6400.0), "dur": 1.45, "pan": 0.22},
        {"name": "machinery_servo.wav", "offset_ms": 640.0, "gain": 0.88, "rate": 1.88, "bp": (520.0, 7600.0), "dur": 1.55, "pan": 0.0},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 140.0, "gain": 0.62, "rate": 1.38, "bp": (420.0, 6800.0), "dur": 2.40},
        {"name": "hydraulic_hiss.wav", "offset_ms": 40.0, "gain": 0.48, "rate": 1.26, "hp": 450.0, "dur": 1.90},
    ], t_pump, master_gain=0.94, pan=0.0, reverb=0.12)

    # Beat 2C->3A: Pressurized LOX + RP-1 propellant blast through injector manifold (f=790)
    place_layered(buf, [
        {"name": "steam_catapult_hiss.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.18, "bp": (340.0, 6800.0), "dur": 2.15},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 18.0, "gain": 0.84, "rate": 1.24, "hp": 900.0, "dur": 2.25},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 45.0, "gain": 0.72, "rate": 1.16, "bp": (180.0, 4200.0), "dur": 1.65},
    ], _t("injector_mix_rush"), master_gain=0.96, pan=0.0, reverb=0.14)

    # Beat 3A: 3,300C pressurized combustion chamber ignition & sustained burn roar (f=969)
    place_layered(buf, [
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 1.02, "rate": 0.96, "sub_hz": 46.0, "sub_gain": 0.64},
        {"name": "explosion_concussion.wav", "offset_ms": 8.0, "gain": 0.94, "rate": 0.94, "lp": 2400.0},
        {"name": "cinema_sub_drop.wav", "offset_ms": 14.0, "gain": 0.78, "rate": 0.92, "lp": 320.0, "dur": 1.45},
        {"name": "rocket_engine_roar.wav", "offset_ms": 24.0, "gain": 0.98, "rate": 1.04, "hp": 65.0, "dur": 3.40},
    ], t_chm, master_gain=1.02, pan=0.0, reverb=0.18)

    # Beat 3A->3B: Hourglass de Laval throat Mach-1 choke squeeze + tension riser into 300ms BGM silence (f=1110)
    place_layered(buf, [
        {"name": "steam_catapult_hiss.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.32, "bp": (520.0, 6200.0), "dur": 1.95},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 20.0, "gain": 0.78, "rate": 1.24, "bp": (180.0, 4400.0), "dur": 2.05},
        {"name": "ship_hull_groan.wav", "offset_ms": 40.0, "gain": 0.56, "rate": 1.18, "bp": (65.0, 580.0), "dur": 1.85},
    ], _t("throat_choke_squeeze"), master_gain=0.94, pan=0.0, reverb=0.14)
    place_foley(buf, "cinema_riser_tension.wav", t_sil0 - 1.15, gain=0.62, rate=1.10, hp=110.0, lp=4600.0, dur=1.42, fade_in=0.12, fade_out=0.03)

    # HERO MONEY-SHOT (Beat 3B): Exact 300ms BGM silence exit -> 7,000+ mph flared bell supersonic expansion kick (f=1242)
    place_layered(buf, [
        {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 1.10, "rate": 0.96, "sub_hz": 44.0, "sub_gain": 0.74},
        {"name": "explosion_deep_boom.wav", "offset_ms": 8.0, "gain": 0.96, "rate": 0.92, "lp": 2200.0},
        {"name": "cinema_sub_drop.wav", "offset_ms": 12.0, "gain": 0.88, "rate": 0.88, "lp": 340.0, "dur": 1.75},
        {"name": "rpg_launch_whoosh.wav", "offset_ms": 16.0, "gain": 0.86, "rate": 1.06, "hp": 110.0, "dur": 1.85},
        {"name": "rocket_engine_roar.wav", "offset_ms": 22.0, "gain": 1.06, "rate": 1.16, "hp": 60.0, "dur": 3.55},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 28.0, "gain": 0.78, "rate": 1.08, "hp": 180.0, "dur": 1.50},
    ], t_bell, master_gain=1.06, pan=0.0, reverb=0.22)

    # Beat 3B->4A: CNC aerospace fairing glides shut & locks airtight before exterior orbital payoff (f=1446)
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.16, "bp": (240.0, 4600.0), "dur": 0.42},
        {"name": "metal_clank_heavy.wav", "offset_ms": 72.0, "gain": 0.94, "rate": 1.02, "sub_hz": 54.0, "sub_gain": 0.44},
        {"name": "metal_latch_snap.wav", "offset_ms": 86.0, "gain": 0.88, "rate": 1.10, "hp": 260.0},
        {"name": "pneumatic_release.wav", "offset_ms": 96.0, "gain": 0.56, "rate": 1.24, "hp": 420.0, "dur": 0.48},
    ], _t("cutaway_close"), master_gain=0.94, pan=0.06, reverb=0.10)

    # Beat 4A: Wide orbital vacuum recoil surge driving spacecraft forward (f=1456)
    place_layered(buf, [
        {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.90, "lp": 1800.0, "sub_hz": 45.0, "sub_gain": 0.58},
        {"name": "rocket_engine_roar.wav", "offset_ms": 14.0, "gain": 1.00, "rate": 1.08, "hp": 55.0, "dur": 3.40},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 24.0, "gain": 0.82, "rate": 1.12, "bp": (90.0, 3400.0), "dur": 3.20},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.58, "rate": 0.96, "hp": 90.0, "dur": 1.25},
    ], t_recoil, master_gain=1.00, pan=0.0, reverb=0.18)

    # Beat 4B: Peak vacuum thrust across Earth's glowing blue horizon (zero outside air backpressure, f=1678)
    place_layered(buf, [
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.80, "rate": 0.90, "lp": 300.0, "dur": 1.85},
        {"name": "rocket_engine_roar.wav", "offset_ms": 16.0, "gain": 0.96, "rate": 1.18, "hp": 60.0, "dur": 3.60},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 24.0, "gain": 0.78, "rate": 1.04, "bp": (80.0, 3200.0), "dur": 3.40},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 10.0, "gain": 0.62, "rate": 0.88, "hp": 80.0, "dur": 1.45},
    ], _t("vacuum_peak_thrust"), master_gain=0.98, pan=0.0, reverb=0.18)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Space Rocket Engine -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
