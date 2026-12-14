"""gen_sfx.py — Real Studio Foley for S2-07 Bounding Landmine (`studio_sfx_engine`, ZERO synth, <= 200 lines)."""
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

import landmine_contract as C  # noqa: E402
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
    n_fi, n_fo = int(round(0.010 * SR)), int(round(0.05 * SR))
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

    # Overcast proving-ground trench wind ambience (real CC0 wind bed)
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.026, lo=85.0, hi=950.0, fade_s=0.35, rate=0.72)

    # Beat 1A: Heavy combat boot squelching into muddy trench & bending buried prong (f=34, f=52, f=184)
    place_layered(buf, [
        {"name": "mud_squelch.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.94, "hp": 60.0, "dur": 0.65},
        {"name": "debris_fall_dirt.wav", "offset_ms": 14.0, "gain": 0.72, "rate": 1.12, "bp": (320.0, 5400.0), "dur": 0.55},
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 0.82, "lp": 420.0, "dur": 0.35, "sub_hz": 50.0, "sub_gain": 0.40},
    ], _t("boot_step_crunch"), master_gain=0.96, pan=-0.10, reverb=0.10)

    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.58, "rate": 0.86, "bp": (420.0, 4800.0), "dur": 1.65, "fade_in": 0.08, "fade_out": 0.14},
        {"name": "metal_tear_rupture.wav", "offset_ms": 220.0, "gain": 0.36, "rate": 0.78, "bp": (600.0, 5200.0), "dur": 1.25},
    ], _t("prong_bend"), master_gain=0.82, pan=-0.04, reverb=0.10)

    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 1.05, "rate": 1.24, "hp": 320.0},
        {"name": "gun_click_sear.wav", "offset_ms": 4.0, "gain": 0.92, "rate": 1.18, "hp": 450.0},
        {"name": "metal_impact_clang.wav", "offset_ms": 8.0, "gain": 0.48, "rate": 1.48, "hp": 1100.0, "dur": 0.38},
    ], _t("pin_snap"), master_gain=1.00, pan=0.0, reverb=0.12)

    # Beat 1B: Coiled spring release, striker slam & percussion primer pop (f=253, f=271, f=363)
    place_layered(buf, [
        {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.10, "hp": 140.0, "dur": 0.65},
        {"name": "metal_latch_snap.wav", "offset_ms": 6.0, "gain": 0.66, "rate": 1.05, "hp": 260.0},
    ], _t("spring_release"), master_gain=0.92, pan=0.05, reverb=0.10)

    place_layered(buf, [
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 1.02, "rate": 0.96, "hp": 240.0},
        {"name": "metal_clank_heavy.wav", "offset_ms": 4.0, "gain": 0.86, "rate": 1.16, "hp": 180.0, "dur": 0.42},
        {"name": "spring_release.wav", "offset_ms": 12.0, "gain": 0.46, "rate": 1.28, "bp": (360.0, 5600.0), "dur": 0.35},
    ], _t("striker_slam"), master_gain=0.96, pan=0.0, reverb=0.10)

    place_layered(buf, [
        {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.32, "hp": 420.0, "dur": 0.24},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 8.0, "gain": 0.82, "rate": 1.26, "hp": 220.0, "dur": 0.55},
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.36, "hp": 600.0},
    ], _t("primer_pop"), master_gain=0.98, pan=0.0, reverb=0.12)

    # Beat 2: Subterranean lifting-charge thump + wet mud/dirt burst + waist-height launch whoosh (f=595, f=651, f=774)
    place_layered(buf, [
        {"name": "grenade_launcher_thump.wav", "offset_ms": 0.0, "gain": 1.04, "rate": 0.90, "sub_hz": 46.0, "sub_gain": 0.62},
        {"name": "explosion_deep_boom.wav", "offset_ms": 8.0, "gain": 0.82, "rate": 0.96, "lp": 520.0, "dur": 0.95},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 14.0, "gain": 0.76, "rate": 1.05, "hp": 140.0, "dur": 0.90},
    ], _t("lifting_charge_fire"), master_gain=1.02, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "rpg_launch_whoosh.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 1.18, "hp": 110.0, "dur": 1.35},
        {"name": "debris_fall_dirt.wav", "offset_ms": 10.0, "gain": 0.94, "rate": 1.04, "hp": 140.0, "dur": 1.45, "pan": -0.14},
        {"name": "mud_squelch.wav", "offset_ms": 18.0, "gain": 0.72, "rate": 1.16, "hp": 180.0, "dur": 0.85, "pan": 0.16},
    ], _t("dirt_burst"), master_gain=0.98, pan=0.0, reverb=0.14)

    place_foley(buf, "debris_fall_dirt.wav", _t("waist_height_apex"), gain=0.44, pan=0.12, rate=0.92, bp=(220.0, 4200.0), dur=0.90, reverb=0.12)

    # Beat 3A: Steel tether zip -> violent whip-snap taut yank -> crisp mid-air detonator sear click (f=850, f=964, f=1115)
    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 1.42, "hp": 680.0, "dur": 1.50, "fade_in": 0.05, "fade_out": 0.08},
        {"name": "cable_snap_whip.wav", "offset_ms": 40.0, "gain": 0.36, "rate": 1.55, "bp": (900.0, 7200.0), "dur": 0.80},
    ], _t("tether_zip"), master_gain=0.84, pan=0.0, reverb=0.10)

    place_layered(buf, [
        {"name": "cable_snap_whip.wav", "offset_ms": 0.0, "gain": 1.08, "rate": 1.02, "sub_hz": 58.0, "sub_gain": 0.36},
        {"name": "metal_latch_snap.wav", "offset_ms": 6.0, "gain": 0.90, "rate": 1.12, "hp": 320.0},
        {"name": "metal_impact_clang.wav", "offset_ms": 10.0, "gain": 0.56, "rate": 1.24, "hp": 420.0, "dur": 0.52},
    ], _t("tether_yank"), master_gain=1.02, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 1.04, "rate": 1.28, "hp": 500.0},
        {"name": "metal_latch_snap.wav", "offset_ms": 4.0, "gain": 0.82, "rate": 1.38, "hp": 680.0},
    ], _t("detonator_click"), master_gain=0.98, pan=0.0, reverb=0.10)

    # Beat 3B CLIMAX: Seismic 360-deg waist-height airburst BOOM right after 300ms exact BGM silence (f=1188)
    place_layered(buf, [
        {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.02, "hp": 65.0},
        {"name": "explosion_concussion.wav", "offset_ms": 4.0, "gain": 1.08, "rate": 0.96, "sub_hz": 40.0, "sub_gain": 0.78},
        {"name": "explosion_deep_boom.wav", "offset_ms": 10.0, "gain": 1.04, "rate": 0.92, "dur": 2.40},
        {"name": "metal_tear_rupture.wav", "offset_ms": 16.0, "gain": 0.72, "rate": 1.14, "hp": 300.0, "dur": 1.10},
    ], _t("airburst_boom"), master_gain=1.08, pan=0.0, reverb=0.22)

    # DIRECT WAIST-HEIGHT TORSO BLAST SLAM (f=1204): pressure punch + shrapnel whizz + strap whip!
    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 0.88, "sub_hz": 48.0, "sub_gain": 0.56},
        {"name": "body_impact_thud.wav", "offset_ms": 6.0, "gain": 0.94, "rate": 0.92, "dur": 0.85},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 12.0, "gain": 0.86, "rate": 1.18, "hp": 220.0, "dur": 1.25, "pan": 0.16},
        {"name": "bullet_whizz.wav", "offset_ms": 8.0, "gain": 0.78, "rate": 1.06, "hp": 600.0, "pan": -0.35},
    ], _t("blast_torso_hit"), master_gain=1.02, pan=0.10, reverb=0.16)

    # Wide stereo shrapnel ring & hot fragment ricochets (f=1284)
    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 0.94, "pan": -0.68},
        {"name": "bullet_whizz.wav", "offset_ms": 48.0, "gain": 0.78, "rate": 1.14, "pan": 0.70},
        {"name": "bullet_ricochet.wav", "offset_ms": 22.0, "gain": 0.68, "rate": 1.08, "hp": 520.0, "pan": 0.34},
        {"name": "debris_fall_dirt.wav", "offset_ms": 60.0, "gain": 0.64, "rate": 0.96, "dur": 1.40},
    ], _t("shrapnel_ring"), master_gain=0.92, pan=0.0, reverb=0.16)

    # Beat 4: Blazing super-fast real-time whip slam -> massive dirt smash -> rapid helmet clang (f=1393..1446)
    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.38, "dur": 0.42},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 8.0, "gain": 0.84, "rate": 1.48, "dur": 0.38, "pan": 0.14},
        {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.24, "lp": 420.0, "dur": 0.36, "sub_hz": 44.0, "sub_gain": 0.46},
    ], _t("dummy_launch"), master_gain=1.02, pan=0.10, reverb=0.12)

    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 1.15, "rate": 0.90, "sub_hz": 42.0, "sub_gain": 0.72, "dur": 0.42},
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.94, "dur": 0.32},
        {"name": "car_crash_crunch.wav", "offset_ms": 4.0, "gain": 0.62, "rate": 1.22, "bp": (260.0, 4600.0), "dur": 0.28},
        {"name": "debris_fall_dirt.wav", "offset_ms": 8.0, "gain": 1.02, "rate": 1.18, "dur": 0.44},
        {"name": "mud_squelch.wav", "offset_ms": 12.0, "gain": 0.70, "rate": 1.06, "dur": 0.34},
    ], _t("dummy_thud_1"), master_gain=1.10, pan=0.18, reverb=0.14)

    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.08, "dur": 0.28},
        {"name": "debris_fall_dirt.wav", "offset_ms": 8.0, "gain": 0.74, "rate": 1.24, "dur": 0.32},
    ], _t("dummy_thud_2"), master_gain=0.94, pan=0.28, reverb=0.10)

    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.04, "rate": 1.26, "hp": 260.0, "dur": 0.22},
        {"name": "metal_impact_clang.wav", "offset_ms": 72.0, "gain": 0.72, "rate": 1.38, "hp": 320.0, "dur": 0.16},
        {"name": "metal_impact_clang.wav", "offset_ms": 135.0, "gain": 0.44, "rate": 1.48, "hp": 380.0, "dur": 0.14},
        {"name": "debris_fall_dirt.wav", "offset_ms": 14.0, "gain": 0.62, "rate": 1.22, "dur": 0.26},
    ], _t("helmet_clatter"), master_gain=1.00, pan=0.36, reverb=0.12)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Bounding Landmine V3 -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
