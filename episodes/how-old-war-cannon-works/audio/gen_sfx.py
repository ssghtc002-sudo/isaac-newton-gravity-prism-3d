"""gen_sfx.py — Studio Real-Foley Engine for `how-old-war-cannon-works` V2 (ZERO synth, +/-1f C.EV, <= 220 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cannon_contract as C  # noqa: E402
import studio_sfx_engine as SFX  # noqa: E402

SR = SFX.SR
N_SAMPLES = int(round(C.DURATION_S * SR))
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _ev_s(key: str) -> float:
    return float(C.EV[key]) / float(C.FPS)


def build_sfx_stem(out_wav: Path = SFX_WAV) -> Path:
    """Assemble 100% genuine CC0 recorded naval cannon, X-ray blast, comedic face-impact & rope Foley."""
    SFX.set_episode_samples_dir(AUDIO_DIR / "samples")
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)

    # 1. Warship gun-deck ambience bed: wooden hull groans, Atlantic sea breeze & hull wave lap
    SFX.place_bed(buf, "ship_hull_groan.wav", 0.0, C.DURATION_S, gain=0.048, lo=55.0, hi=380.0, fade_s=0.35)
    SFX.place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.026, lo=160.0, hi=900.0, fade_s=0.35)
    for tw in (1.4, 7.2, 13.8, 19.2, 23.6):
        SFX.place_foley(buf, "water_splash_heavy.wav", tw, gain=0.030, pan=0.35, rate=0.82, lp=880.0, dur=1.2, fade_in=0.12, fade_out=0.35)

    # 2. Beat 1A: Ramming crimson cloth black-powder bag down cast-bronze bore -> seating THUMP
    t_ram0, t_ram1 = _ev_s("powder_ram_start"), _ev_s("powder_ram_thud")
    SFX.place_foley(buf, "wood_creak_snap.wav", t_ram0, gain=0.46, pan=0.20, rate=0.88, bp=(220.0, 2600.0), dur=1.8, fade_in=0.08, fade_out=0.14)
    SFX.place_foley(buf, "metal_scrape_slide.wav", t_ram0 + 0.12, gain=0.34, pan=0.14, rate=0.78, bp=(180.0, 1800.0), dur=max(0.6, t_ram1 - t_ram0 - 0.12), fade_in=0.10, fade_out=0.12)
    SFX.place_layered(buf, (
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 0.85, "lp": 950.0, "sub_hz": 54.0, "sub_gain": 0.44},
        {"name": "wood_creak_snap.wav", "offset_ms": 5.0, "gain": 0.68, "rate": 0.92, "bp": (180.0, 2400.0), "dur": 0.45},
    ), t_ram1, master_gain=0.94, pan=-0.05, reverb=0.18)

    # 3. Beat 1B: Heavy 24-lb solid iron cannonball rumbling down bore -> bronze-on-iron seating CLANK
    t_b0, t_b1 = _ev_s("ball_ram_start"), _ev_s("ball_seat_clank")
    SFX.place_foley(buf, "metal_scrape_slide.wav", t_b0, gain=0.46, pan=0.18, rate=0.72, bp=(95.0, 2200.0), dur=max(0.8, t_b1 - t_b0), fade_in=0.08, fade_out=0.08)
    SFX.place_layered(buf, (
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.88, "sub_hz": 52.0, "sub_gain": 0.38},
        {"name": "metal_impact_clang.wav", "offset_ms": 8.0, "gain": 0.74, "rate": 0.82, "hp": 220.0},
        {"name": "wood_creak_snap.wav", "offset_ms": 34.0, "gain": 0.46, "rate": 1.04, "dur": 0.35},
    ), t_b1, master_gain=0.96, pan=-0.04, reverb=0.20)

    # 4. Beat 2A: Glowing slow-match lights loose priming powder at rear touchhole -> pressurized vent jet
    t_match, t_spark, t_jet = _ev_s("match_approach"), _ev_s("touchhole_spark"), _ev_s("flame_jet_inside")
    SFX.place_foley(buf, "fire_crackle_loop.wav", t_match, gain=0.34, pan=-0.16, rate=1.12, hp=900.0, dur=2.2, fade_in=0.15, fade_out=0.25)
    SFX.place_layered(buf, (
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.18, "hp": 240.0},
        {"name": "fire_crackle_loop.wav", "offset_ms": 18.0, "gain": 0.78, "rate": 1.25, "hp": 1400.0, "dur": 1.65},
    ), t_spark, master_gain=0.92, pan=-0.10, reverb=0.14)
    SFX.place_layered(buf, (
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.14, "bp": (420.0, 5400.0), "dur": 1.20},
        {"name": "smoke_hiss_vent.wav", "offset_ms": 24.0, "gain": 0.48, "rate": 1.06, "hp": 650.0, "dur": 1.05},
    ), t_jet, master_gain=0.86, pan=-0.06, reverb=0.12)

    # 5. Beat 2B: 1,000x superheated black-powder gas pressure surge inside breech -> crisp tension riser
    t_flash, t_surge, t_sil = _ev_s("powder_flash"), _ev_s("pressure_surge"), _ev_s("bgm_silence_start")
    SFX.place_layered(buf, (
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 0.86, "lp": 3600.0},
        {"name": "flamethrower_roar.wav", "offset_ms": 30.0, "gain": 0.74, "rate": 0.94, "bp": (110.0, 3000.0), "dur": max(1.0, t_sil - t_flash + 0.22)},
    ), t_flash, master_gain=0.88, pan=0.0, reverb=0.16)
    SFX.place_foley(buf, "cinema_riser_tension.wav", t_surge, gain=0.62, pan=0.0, rate=1.08, dur=max(0.8, t_sil - t_surge + 0.16), fade_in=0.08, fade_out=0.06)

    # 6. Beat 3A: X-Ray Bore Launch & Colossal 24-Pounder Black-Powder Naval Cannon BOOM!
    t_blast, t_muzzle = _ev_s("cannon_blast"), _ev_s("muzzle_exit")
    SFX.place_layered(buf, (
        {"name": "cannon_boom.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 0.92, "sub_hz": 44.0, "sub_gain": 0.62},
        {"name": "explosion_deep_boom.wav", "offset_ms": 10.0, "gain": 0.96, "rate": 0.88, "lp": 1350.0},
        {"name": "explosion_concussion.wav", "offset_ms": 5.0, "gain": 0.94, "rate": 0.92},
        {"name": "cinema_sub_drop.wav", "offset_ms": 14.0, "gain": 0.76, "rate": 0.96, "lp": 175.0},
    ), t_blast, master_gain=1.15, pan=0.0, reverb=0.28)
    SFX.place_layered(buf, (
        {"name": "gunshot_heavy.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 0.84},
        {"name": "explosion_crack_c4.wav", "offset_ms": 4.0, "gain": 0.72, "rate": 0.92, "hp": 260.0},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 12.0, "gain": 0.76, "rate": 0.80},
    ), t_muzzle, master_gain=0.96, pan=0.06, reverb=0.22)

    # 7. Beat 3B: Supersonic iron cannonball Mach whizz -> Redcoat hull-breach impact & oak splinters!
    t_sonic = _ev_s("sonic_crack")
    t_impact = float(C.TARGET_IMPACT_F) / float(C.FPS)
    SFX.place_layered(buf, (
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.82, "pan": -0.25},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 22.0, "gain": 0.84, "rate": 1.10, "pan": 0.22, "dur": 0.68},
        {"name": "rpg_launch_whoosh.wav", "offset_ms": 10.0, "gain": 0.46, "rate": 1.18, "lp": 2400.0, "dur": 0.52},
    ), t_sonic, master_gain=0.95, pan=0.0, reverb=0.14)

    SFX.place_layered(buf, (
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 0.88, "sub_hz": 48.0, "sub_gain": 0.54},
        {"name": "metal_impact_clang.wav", "offset_ms": 4.0, "gain": 0.84, "rate": 1.10, "hp": 320.0},
        {"name": "wood_creak_snap.wav", "offset_ms": 14.0, "gain": 1.02, "rate": 1.04},
        {"name": "body_impact_thud.wav", "offset_ms": 10.0, "gain": 0.90, "rate": 0.92},
        {"name": "debris_fall_dirt.wav", "offset_ms": 42.0, "gain": 0.80, "rate": 1.05, "dur": 0.92},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 1.02, "lp": 160.0},
    ), t_impact, master_gain=1.12, pan=0.08, reverb=0.22)

    # 8. Beat 4: Heavy oak carriage recoil roll -> taut 65mm hemp breeching rope YANK SNAP -> deck settle
    t_rec, t_snap, t_settle = _ev_s("recoil_start"), _ev_s("rope_taut_snap"), _ev_s("carriage_settle")
    roll_dur = max(1.0, t_snap - t_rec)
    SFX.place_foley(buf, "ship_hull_groan.wav", t_rec, gain=0.78, pan=-0.10, rate=1.06, bp=(65.0, 920.0), dur=roll_dur, fade_in=0.06, fade_out=0.06)
    SFX.place_foley(buf, "metal_scrape_slide.wav", t_rec + 0.08, gain=0.46, pan=-0.06, rate=0.66, lp=1350.0, dur=roll_dur - 0.08, fade_in=0.08, fade_out=0.08)
    SFX.place_foley(buf, "wood_creak_snap.wav", t_rec + 0.48, gain=0.64, pan=-0.14, rate=0.82, dur=1.45, fade_in=0.05, fade_out=0.10)

    SFX.place_layered(buf, (
        {"name": "cable_snap_whip.wav", "offset_ms": 0.0, "gain": 1.16, "rate": 0.80, "sub_hz": 46.0, "sub_gain": 0.50},
        {"name": "wood_creak_snap.wav", "offset_ms": 8.0, "gain": 0.94, "rate": 0.76},
        {"name": "ship_hull_groan.wav", "offset_ms": 12.0, "gain": 0.62, "rate": 0.92, "lp": 820.0, "dur": 0.75},
        {"name": "body_impact_thud.wav", "offset_ms": 14.0, "gain": 0.84, "rate": 0.76, "lp": 720.0},
        {"name": "cinema_sub_drop.wav", "offset_ms": 6.0, "gain": 0.64, "rate": 0.90, "lp": 150.0},
    ), t_snap, master_gain=1.08, pan=0.0, reverb=0.20)
    SFX.place_foley(buf, "wood_creak_snap.wav", t_settle, gain=0.46, pan=-0.08, rate=0.72, lp=1100.0, dur=0.55, fade_out=0.15)

    # Clean soft-knee limiting & peak normalization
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
    print(f"[gen_sfx] Real-Foley V2 stem -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
