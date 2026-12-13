"""gen_sfx.py — Real Studio Foley for S2-11 Bulletproof Glass (`studio_sfx_engine`, ZERO synth, <= 240 lines)."""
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

import glass_contract as C  # noqa: E402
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

    # Clean ballistic range room-tone bed
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.022, lo=60.0, hi=800.0, fade_s=0.35, rate=0.60)

    # Beat 1A: Actual 9mm pistol firing sequence (slide lock f=3, sear break f=14, muzzle blast f=18, brass eject f=26/44)
    t_fire = float(C.PISTOL_FIRE_START) / float(C.FPS)
    t_muzzle = float(C.PISTOL_MUZZLE_EXIT) / float(C.FPS)
    place_foley(buf, "gun_cock_slide.wav", 3.0 / C.FPS, gain=0.68, pan=-0.35, rate=1.18, hp=220.0, dur=0.22, fade_out=0.03, reverb=0.10)
    place_foley(buf, "gun_click_sear.wav", t_fire, gain=0.90, pan=-0.32, rate=1.14, hp=300.0, reverb=0.08)
    place_layered(buf, [
        {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 1.02, "sub_hz": 50.0, "sub_gain": 0.58, "pan": -0.26},
        {"name": "explosion_crack_c4.wav", "offset_ms": 6.0, "gain": 0.34, "rate": 1.35, "hp": 280.0, "dur": 0.45, "pan": -0.22},
        {"name": "metal_latch_snap.wav", "offset_ms": 14.0, "gain": 0.56, "rate": 1.22, "hp": 350.0, "pan": -0.30},
    ], t_muzzle, master_gain=0.98, pan=0.0, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", 26.0 / C.FPS, gain=0.64, pan=-0.42, rate=1.12, hp=900.0, dur=0.55, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", 44.0 / C.FPS, gain=0.42, pan=-0.30, rate=1.24, hp=1100.0, dur=0.45, reverb=0.16)

    # Bullet supersonic whizz across air gap toward outer strike glass (f=36)
    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 1.06, "hp": 220.0, "pan": -0.10},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 12.0, "gain": 0.40, "rate": 1.42, "bp": (320.0, 5200.0), "dur": 0.48, "pan": 0.08},
    ], _t("bullet_whiz"), master_gain=0.92, pan=0.0, reverb=0.10)

    # Outer soda-lime strike impact (f=66) & purposeful shatter burst (f=203)
    place_layered(buf, [
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.04, "sub_hz": 48.0, "sub_gain": 0.58},
        {"name": "glass_shatter_heavy.wav", "offset_ms": 14.0, "gain": 0.84, "rate": 1.08, "hp": 240.0, "dur": 1.45, "pan": 0.16},
        {"name": "bullet_ricochet.wav", "offset_ms": 22.0, "gain": 0.48, "rate": 1.26, "bp": (550.0, 6500.0), "dur": 0.65, "pan": -0.22},
    ], _t("outer_impact"), master_gain=0.98, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "glass_shatter_heavy.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.96, "hp": 180.0, "sub_hz": 54.0, "sub_gain": 0.38},
        {"name": "glass_crack_impact.wav", "offset_ms": 18.0, "gain": 0.88, "rate": 1.22, "hp": 380.0, "pan": -0.22},
        {"name": "bottle_smash.wav", "offset_ms": 30.0, "gain": 0.72, "rate": 1.08, "hp": 450.0, "pan": 0.22},
    ], _t("outer_shatter"), master_gain=0.94, pan=0.0, reverb=0.16)

    # Beat 1B: Soft copper-lead tip crunch (f=300), flattening (f=318), mushroom peak (f=440)
    place_layered(buf, [
        {"name": "concrete_crush.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.06, "sub_hz": 48.0, "sub_gain": 0.46, "dur": 1.35},
        {"name": "metal_impact_clang.wav", "offset_ms": 14.0, "gain": 0.74, "rate": 0.88, "bp": (180.0, 4800.0), "dur": 1.05, "pan": -0.16},
    ], _t("tip_crunch"), master_gain=0.94, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 1.18, "hp": 260.0, "dur": 0.85, "pan": 0.18},
        {"name": "metal_scrape_slide.wav", "offset_ms": 20.0, "gain": 0.52, "rate": 0.92, "bp": (320.0, 4200.0), "dur": 1.15},
        {"name": "glass_crack_impact.wav", "offset_ms": 28.0, "gain": 0.56, "rate": 1.30, "hp": 600.0, "dur": 0.75},
    ], _t("tip_flatten"), master_gain=0.90, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "concrete_crush.wav", "offset_ms": 0.0, "gain": 0.58, "rate": 0.88, "lp": 2600.0, "dur": 0.95},
        {"name": "metal_clank_heavy.wav", "offset_ms": 12.0, "gain": 0.62, "rate": 0.82, "sub_hz": 50.0, "sub_gain": 0.34, "dur": 0.85},
    ], _t("mushroom_peak"), master_gain=0.88, pan=0.0, reverb=0.12)

    # Beat 2: Hertzian fracture cone pitched glass cascade (f=521, f=561, f=700)
    place_layered(buf, [
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.38, "hp": 420.0, "pan": -0.22},
        {"name": "glass_crack_impact.wav", "offset_ms": 75.0, "gain": 0.74, "rate": 1.16, "hp": 360.0, "pan": 0.18},
        {"name": "wood_creak_snap.wav", "offset_ms": 30.0, "gain": 0.46, "rate": 1.35, "hp": 500.0},
    ], _t("crack_start"), master_gain=0.92, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 1.02, "hp": 320.0, "sub_hz": 52.0, "sub_gain": 0.36, "pan": -0.20},
        {"name": "glass_crack_impact.wav", "offset_ms": 90.0, "gain": 0.80, "rate": 0.86, "hp": 260.0, "pan": 0.22},
        {"name": "glass_shatter_heavy.wav", "offset_ms": 45.0, "gain": 0.68, "rate": 0.92, "bp": (320.0, 6800.0), "dur": 1.45},
        {"name": "bullet_ricochet.wav", "offset_ms": 115.0, "gain": 0.34, "rate": 0.88, "bp": (450.0, 5200.0), "dur": 0.75},
    ], _t("cone_spread"), master_gain=0.94, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 0.78, "hp": 220.0, "pan": 0.14},
        {"name": "bottle_smash.wav", "offset_ms": 35.0, "gain": 0.64, "rate": 0.88, "hp": 350.0, "pan": -0.16},
        {"name": "cinema_sub_drop.wav", "offset_ms": 10.0, "gain": 0.44, "rate": 0.98, "lp": 320.0, "dur": 0.95},
    ], _t("cone_peak"), master_gain=0.90, pan=0.0, reverb=0.15)

    # Beat 3: Elastic PVB polymer stretch soaking kinetic force (f=798, f=890, f=950)
    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.74, "rate": 0.86, "lp": 2800.0, "dur": 1.35, "pan": -0.16},
        {"name": "bowstring_twang.wav", "offset_ms": 20.0, "gain": 0.46, "rate": 0.78, "bp": (140.0, 2600.0), "dur": 0.90},
    ], _t("pvb_engage"), master_gain=0.90, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "cable_snap_whip.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 0.76, "lp": 3200.0, "dur": 0.85},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 24.0, "gain": 0.82, "rate": 0.80, "dur": 1.45, "pan": 0.16},
        {"name": "ship_hull_groan.wav", "offset_ms": 40.0, "gain": 0.34, "rate": 1.18, "bp": (120.0, 1800.0), "dur": 1.20},
    ], _t("pvb_stretch"), master_gain=0.92, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "cable_snap_whip.wav", "offset_ms": 0.0, "gain": 0.48, "rate": 0.88, "bp": (220.0, 3800.0), "dur": 0.65},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 18.0, "gain": 0.64, "rate": 0.74, "dur": 1.05},
    ], _t("pvb_soak_peak"), master_gain=0.88, pan=0.0, reverb=0.12)

    # Beat 4A: Rear polycarbonate trampoline outward bow + tension riser into BGM silence (f=1068, f=1169, f=1228)
    place_layered(buf, [
        {"name": "cinema_riser_tension.wav", "offset_ms": 0.0, "gain": 0.54, "rate": 0.92, "hp": 80.0, "lp": 3600.0, "dur": 2.65, "fade_in": 0.06, "fade_out": 0.05},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 30.0, "gain": 0.68, "rate": 0.74, "dur": 1.55},
    ], _t("polycarb_engage"), master_gain=0.92, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "bowstring_twang.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 0.68, "lp": 2400.0, "dur": 1.05, "sub_hz": 48.0, "sub_gain": 0.36},
        {"name": "cable_snap_whip.wav", "offset_ms": 24.0, "gain": 0.54, "rate": 0.72, "lp": 2800.0, "dur": 0.85},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 40.0, "gain": 0.78, "rate": 0.68, "dur": 1.25},
    ], _t("polycarb_bow"), master_gain=0.94, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "parachute_canopy_snap.wav", "offset_ms": 0.0, "gain": 0.74, "rate": 0.76, "lp": 2600.0, "dur": 0.52, "fade_out": 0.04},
        {"name": "ship_hull_groan.wav", "offset_ms": 12.0, "gain": 0.36, "rate": 1.24, "bp": (160.0, 2200.0), "dur": 0.48, "fade_out": 0.04},
    ], _t("trampoline_peak"), master_gain=0.90, pan=0.0, reverb=0.12)

    # Beat 4B: HERO MONEY-SHOT — flattened slug halts dead at climax of BGM silence (f=1276)
    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 0.78, "sub_hz": 42.0, "sub_gain": 0.72},
        {"name": "cinema_sub_drop.wav", "offset_ms": 8.0, "gain": 0.86, "rate": 0.88, "lp": 360.0, "dur": 1.55},
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 0.86, "lp": 2200.0},
        {"name": "parachute_canopy_snap.wav", "offset_ms": 22.0, "gain": 0.58, "rate": 0.72, "lp": 2400.0, "dur": 1.10},
    ], _t("slug_dead_stop"), master_gain=1.00, pan=0.0, reverb=0.18)

    # Elastic settle & held crystalline shards (f=1337, f=1433, f=1487)
    place_foley(buf, "fabric_whip_flapping.wav", _t("slug_trapped"), gain=0.44, rate=0.68, lp=1800.0, dur=0.95, reverb=0.14)
    place_foley(buf, "glass_crack_impact.wav", _t("shards_held"), gain=0.42, pan=0.18, rate=1.45, hp=1200.0, dur=0.65, reverb=0.18)
    place_foley(buf, "brass_casing_drop.wav", _t("safe_payoff"), gain=0.32, pan=-0.16, rate=0.92, hp=800.0, dur=0.55, reverb=0.20)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Bulletproof Glass -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
