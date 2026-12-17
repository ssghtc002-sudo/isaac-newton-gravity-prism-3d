"""gen_sfx.py — Studio Real-Foley Engine SFX for `what-happens-plug-gun-barrel-mud` (S2-30 V2, ZERO synth, <= 220 lines).

100% genuine recorded CC0 1.0 studio WAVs from `assets/sfx_library/` via `src/studio_sfx_engine.py`,
locked +/-0f to `mudplug_contract.EV` (passes `studio_sfx_engine.audit_sfx_script()` with 0 violations).
"""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
REPO_SRC = EP_ROOT.parents[1] / "src"
for p in (str(EP_ROOT / "src"), str(REPO_SRC)):
    if p not in sys.path:
        sys.path.insert(0, p)

import mudplug_contract as C  # noqa: E402
import studio_sfx_engine as SFX  # noqa: E402

SR = SFX.SR
N_SAMPLES = int(round(C.DURATION_S * SR))
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _ev_s(key: str) -> float:
    return float(C.EV[key]) / float(C.FPS)


def build_sfx_stem(out_wav: Path) -> Path:
    """Assemble multi-layered real CC0 Foley stem locked +/-0f to `mudplug_contract.EV`."""
    SFX.set_episode_samples_dir(AUDIO_DIR / "samples")
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)

    # Outdoor sunlit proving-range natural air ambience (subtly ducked across 300ms silence climax)
    t_sil0, t_sil1 = _ev_s("bgm_silence_start"), _ev_s("bgm_resume")
    SFX.place_bed(buf, "wind_rush_freefall.wav", 0.0, t_sil0 - 0.05, gain=0.022, lo=110.0, hi=950.0, fade_s=0.18)
    SFX.place_bed(buf, "wind_rush_freefall.wav", t_sil1 + 0.05, C.DURATION_S, gain=0.024, lo=110.0, hi=980.0, fade_s=0.18)

    # ── BEAT 1: Wet mud dip squelch -> 1-inch clay pack -> vise steel clamp lock ──
    SFX.place_layered(
        buf,
        (
            {"name": "mud_squelch.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 0.94, "lp": 2400.0},
            {"name": "water_plunge_submerge.wav", "offset_ms": 38.0, "gain": 0.62, "rate": 0.92, "lp": 1350.0, "dur": 0.85},
            {"name": "debris_fall_dirt.wav", "offset_ms": 110.0, "gain": 0.36, "lp": 1600.0, "dur": 0.65},
        ),
        _ev_s("mud_dip_squelch"), master_gain=0.96, pan=0.14, reverb=0.10,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "mud_squelch.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 1.18, "sub_hz": 55.0, "sub_gain": 0.28},
            {"name": "mud_squelch.wav", "offset_ms": 175.0, "gain": 0.74, "rate": 0.86, "lp": 1900.0},
            {"name": "debris_fall_dirt.wav", "offset_ms": 95.0, "gain": 0.38, "bp": (260.0, 2200.0), "dur": 0.55},
        ),
        _ev_s("mud_plug_pack"), master_gain=1.00, pan=0.12, reverb=0.10,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 1.15, "rate": 0.96},
            {"name": "metal_clank_heavy.wav", "offset_ms": 14.0, "gain": 0.84, "lp": 3200.0, "dur": 0.42},
            {"name": "metal_scrape_slide.wav", "offset_ms": 50.0, "gain": 0.46, "hp": 420.0, "dur": 0.35},
        ),
        _ev_s("vise_lanyard_click"), master_gain=1.02, pan=-0.10, reverb=0.14,
    )

    # ── BEAT 2: CNC cutaway glide -> sear click -> 60,000 PSI chamber blast -> trapped air crush ──
    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.82, "hp": 360.0, "lp": 4200.0, "dur": 0.52},
            {"name": "metal_latch_snap.wav", "offset_ms": 10.0, "gain": 0.72, "rate": 1.24, "hp": 1100.0},
        ),
        _ev_s("cutaway_open"), master_gain=0.88, pan=0.0, reverb=0.12,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 1.32, "rate": 1.04},
            {"name": "metal_latch_snap.wav", "offset_ms": 7.0, "gain": 0.68, "hp": 1800.0, "dur": 0.14},
        ),
        _ev_s("trigger_pull_fire"), master_gain=1.12, pan=-0.14, reverb=0.12,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "gunshot_rifle.wav", "offset_ms": 0.0, "gain": 1.30, "sub_hz": 48.0, "sub_gain": 0.52},
            {"name": "gunshot_heavy.wav", "offset_ms": 5.0, "gain": 1.08, "lp": 3800.0},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 14.0, "gain": 0.94, "dur": 1.55},
            {"name": "cinema_sub_drop.wav", "offset_ms": 4.0, "gain": 0.78, "lp": 180.0, "dur": 0.78},
        ),
        _ev_s("powder_blast_60k"), master_gain=1.22, pan=-0.08, reverb=0.18,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 0.0, "gain": 1.02, "rate": 1.14, "hp": 380.0, "dur": 2.30},
            {"name": "bullet_whizz.wav", "offset_ms": 18.0, "gain": 0.76, "rate": 0.80},
            {"name": "cinema_riser_tension.wav", "offset_ms": 60.0, "gain": 0.44, "hp": 220.0, "lp": 3600.0, "dur": 2.10},
        ),
        _ev_s("air_crush_squeeze"), master_gain=1.02, pan=0.12, reverb=0.14,
    )

    # ── BEAT 3: Mud impact -> cyan shockwave rebound -> head-on gas collision -> steel groan -> BANANA-PEEL RUPTURE! ──
    SFX.place_layered(
        buf,
        (
            {"name": "gunshot_heavy.wav", "offset_ms": 0.0, "gain": 1.18, "lp": 900.0, "sub_hz": 44.0, "sub_gain": 0.65},
            {"name": "mud_squelch.wav", "offset_ms": 5.0, "gain": 1.02, "rate": 0.76, "lp": 1600.0},
            {"name": "body_impact_thud.wav", "offset_ms": 3.0, "gain": 0.88, "lp": 720.0},
        ),
        _ev_s("mud_plug_impact"), master_gain=1.18, pan=0.16, reverb=0.16,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "railgun_em_discharge.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.94, "bp": (240.0, 4800.0), "dur": 1.50},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 20.0, "gain": 0.88, "rate": 1.32, "hp": 640.0, "dur": 1.75},
            {"name": "metal_impact_clang.wav", "offset_ms": 8.0, "gain": 0.72, "rate": 1.18, "bp": (420.0, 3800.0), "dur": 0.65},
        ),
        _ev_s("shockwave_rebound"), master_gain=1.08, pan=0.04, reverb=0.16,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 1.28, "sub_hz": 42.0, "sub_gain": 0.74},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 10.0, "gain": 1.02, "rate": 0.86, "dur": 1.95},
            {"name": "gunshot_heavy.wav", "offset_ms": 0.0, "gain": 0.96, "lp": 2400.0},
            {"name": "cinema_sub_drop.wav", "offset_ms": 4.0, "gain": 0.92, "lp": 165.0, "dur": 1.15},
        ),
        _ev_s("headon_gas_collision"), master_gain=1.24, pan=0.0, reverb=0.20,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "ship_hull_groan.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.26, "bp": (105.0, 2800.0), "dur": 1.74},
            {"name": "metal_scrape_slide.wav", "offset_ms": 160.0, "gain": 0.82, "rate": 0.74, "dur": 1.38},
            # Sharp steel yield fracture ticks cleanly inside the 300ms silence window!
            {"name": "metal_tear_rupture.wav", "offset_ms": 1220.0, "gain": 0.74, "rate": 1.35, "hp": 1100.0, "dur": 0.42},
            {"name": "metal_latch_snap.wav", "offset_ms": 1520.0, "gain": 0.88, "rate": 1.40, "hp": 1600.0, "dur": 0.14},
        ),
        _ev_s("steel_bulge_groan"), master_gain=1.10, pan=0.06, reverb=0.16,
    )

    # CLIMAX: Catastrophic 4-strip banana-peel steel rupture + C4 crack + molten blast + mud/shrapnel spray!
    SFX.place_layered(
        buf,
        (
            {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.45, "sub_hz": 38.0, "sub_gain": 0.88},
            {"name": "metal_tear_rupture.wav", "offset_ms": 4.0, "gain": 1.38, "rate": 0.94},
            {"name": "explosion_deep_boom.wav", "offset_ms": 10.0, "gain": 1.24, "lp": 2400.0},
            {"name": "gunshot_heavy.wav", "offset_ms": 16.0, "gain": 1.06, "rate": 0.88},
            {"name": "cinema_sub_drop.wav", "offset_ms": 22.0, "gain": 0.98, "lp": 155.0, "dur": 1.15},
            {"name": "mud_squelch.wav", "offset_ms": 75.0, "gain": 0.94, "rate": 1.14},
            {"name": "debris_fall_dirt.wav", "offset_ms": 125.0, "gain": 1.02, "dur": 1.35},
            {"name": "brass_casing_drop.wav", "offset_ms": 245.0, "gain": 0.82, "pan": 0.28},
            {"name": "metal_impact_clang.wav", "offset_ms": 340.0, "gain": 0.68, "rate": 1.34, "hp": 1400.0, "pan": -0.22, "dur": 0.45},
        ),
        _ev_s("banana_peel_rupture"), master_gain=1.34, pan=0.0, reverb=0.22,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 1.10, "hp": 420.0, "dur": 0.42},
            {"name": "metal_latch_snap.wav", "offset_ms": 30.0, "gain": 0.58, "rate": 0.95},
        ),
        _ev_s("cutaway_close"), master_gain=0.80, pan=0.0, reverb=0.10,
    )

    # ── BEAT 4: Shredded smoking barrel cooling hiss + hot-steel contraction ticks & settling debris ──
    SFX.place_layered(
        buf,
        (
            {"name": "smoke_hiss_vent.wav", "offset_ms": 0.0, "gain": 0.88, "hp": 850.0, "dur": 2.60},
            {"name": "debris_fall_dirt.wav", "offset_ms": 110.0, "gain": 0.56, "dur": 1.15},
            {"name": "brass_casing_drop.wav", "offset_ms": 280.0, "gain": 0.66, "rate": 1.08, "pan": 0.18},
        ),
        _ev_s("shredded_smoke_reveal"), master_gain=0.80, pan=0.12, reverb=0.14,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "smoke_hiss_vent.wav", "offset_ms": 0.0, "gain": 0.72, "hp": 960.0, "dur": 1.85},
            {"name": "metal_impact_clang.wav", "offset_ms": 95.0, "gain": 0.64, "rate": 1.52, "hp": 1800.0, "dur": 0.28},
            {"name": "brass_casing_drop.wav", "offset_ms": 420.0, "gain": 0.58, "rate": 1.24, "pan": -0.16},
            {"name": "debris_fall_dirt.wav", "offset_ms": 220.0, "gain": 0.44, "dur": 0.55},
        ),
        _ev_s("shooter_jump_startle"), master_gain=0.76, pan=0.06, reverb=0.14,
    )

    # Soft-knee transient control & write crisp 48 kHz 16-bit stereo SFX stem
    buf = (np.tanh(buf * 1.12) / np.tanh(1.12)).astype(np.float32)
    peak = float(np.max(np.abs(buf)))
    if peak > 0.94:
        buf *= 0.94 / peak
        peak = 0.94
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(buf * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[gen_sfx] Real-Foley stem wrote {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
