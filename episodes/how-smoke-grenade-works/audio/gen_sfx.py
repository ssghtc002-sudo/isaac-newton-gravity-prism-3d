"""gen_sfx.py — Studio Real-Foley Engine M18 Smoke Grenade SFX (`studio_sfx_engine`, ZERO synth waves, <= 230 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
REPO_SRC = EP_ROOT.parents[1] / "src"
for _p in (str(EP_ROOT / "src"), str(REPO_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import smoke_contract as C  # noqa: E402
import studio_sfx_engine as SFX  # noqa: E402

SR = SFX.SR
N_SAMPLES = int(round(C.DURATION_S * SR))
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _write_wav_int16(path: Path, stereo: np.ndarray) -> float:
    peak = float(np.max(np.abs(stereo))) if len(stereo) else 0.0
    if peak > 0.92:
        stereo = stereo * (0.92 / peak)
        peak = 0.92
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return peak


def build_sfx_stem(out_wav: Path) -> Path:
    """Place crisp, frequency-sculpted real CC0 Foley locked +/-0f to `C.EV` (VO-first vocal pocket)."""
    SFX.set_episode_samples_dir(AUDIO_DIR / "samples")
    ev_s = lambda k: float(C.EV[k]) / float(C.FPS)
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)

    # 1. Subtle sunlit proving-yard outdoor breeze (Beats 1 & 4) vs quiet internal acoustic bed (Beats 2–3)
    t_cut0, t_cut1 = ev_s("cutaway_open"), ev_s("cutaway_close")
    SFX.place_bed(buf, "wind_rush_freefall.wav", 0.0, t_cut0, gain=0.015, lo=75.0, hi=520.0, fade_s=0.18, rate=0.74)
    SFX.place_bed(buf, "gas_hiss_pressurized.wav", t_cut0, t_cut1, gain=0.008, lo=65.0, hi=260.0, fade_s=0.16, rate=0.58)
    SFX.place_bed(buf, "wind_rush_freefall.wav", t_cut1, C.DURATION_S, gain=0.018, lo=80.0, hi=620.0, fade_s=0.20, rate=0.76)

    # 2. Beat 1A–1B: Cotter pin yank + ring jingle -> safety spoon spring snap & concrete bounces -> canister settle
    SFX.place_layered(
        buf,
        (
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.22, "hp": 520.0, "dur": 0.22, "pan": -0.22},
            {"name": "metal_scrape_slide.wav", "offset_ms": 16.0, "gain": 0.46, "rate": 1.34, "bp": (2200.0, 8800.0), "dur": 0.26, "pan": -0.18},
            {"name": "brass_casing_drop.wav", "offset_ms": 48.0, "gain": 0.54, "rate": 1.42, "bp": (2800.0, 10500.0), "dur": 0.28, "pan": -0.16},
            {"name": "gun_click_sear.wav", "offset_ms": 84.0, "gain": 0.44, "rate": 1.28, "hp": 1400.0, "dur": 0.18, "pan": -0.10},
        ),
        ev_s("pin_pull"),
        master_gain=0.72,
        reverb=0.12,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 1.26, "hp": 420.0, "dur": 0.28, "pan": 0.14},
            {"name": "metal_latch_snap.wav", "offset_ms": 6.0, "gain": 0.58, "rate": 1.42, "hp": 1600.0, "dur": 0.18, "pan": 0.20},
            {"name": "brass_casing_drop.wav", "offset_ms": 240.0, "gain": 0.54, "rate": 1.18, "bp": (1600.0, 9600.0), "dur": 0.32, "pan": 0.26},
            {"name": "brass_casing_drop.wav", "offset_ms": 410.0, "gain": 0.32, "rate": 1.32, "bp": (2000.0, 9800.0), "dur": 0.22, "pan": 0.34},
        ),
        ev_s("spoon_ping"),
        master_gain=0.76,
        reverb=0.16,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 1.08, "bp": (95.0, 1900.0), "dur": 0.30, "sub_hz": 64.0, "sub_gain": 0.18},
            {"name": "concrete_crush.wav", "offset_ms": 18.0, "gain": 0.24, "rate": 1.35, "bp": (1800.0, 6800.0), "dur": 0.14},
        ),
        ev_s("canister_clunk"),
        master_gain=0.68,
        pan=0.04,
        reverb=0.14,
    )

    # 3. Beat 1C: M201A1 spring striker snap -> crisp primer spark pop -> airy controlled delay fuse sizzle
    SFX.place_layered(
        buf,
        (
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.38, "hp": 540.0, "dur": 0.24},
            {"name": "gun_click_sear.wav", "offset_ms": 8.0, "gain": 0.82, "rate": 1.16, "hp": 620.0, "dur": 0.20},
            {"name": "metal_latch_snap.wav", "offset_ms": 14.0, "gain": 0.62, "rate": 1.36, "hp": 1400.0, "dur": 0.18, "sub_hz": 58.0, "sub_gain": 0.18},
        ),
        ev_s("striker_snap"),
        master_gain=0.76,
        reverb=0.12,
    )
    fuse_end = ev_s("chem_burn_start") + 0.25
    SFX.place_layered(
        buf,
        (
            {"name": "electric_spark_zap.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 1.32, "bp": (2400.0, 11000.0), "dur": 0.20},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 10.0, "gain": 0.32, "rate": 1.48, "bp": (2200.0, 9800.0), "dur": 0.28},
        ),
        ev_s("fuse_sizzle"),
        master_gain=0.72,
        reverb=0.10,
    )
    SFX.place_bed(buf, "fire_crackle_loop.wav", ev_s("fuse_sizzle"), fuse_end, gain=0.16, lo=3200.0, hi=10800.0, fade_s=0.06, xfade_s=0.18, rate=1.26)

    # 4. Beat 2: CNC cutaway open -> gentle cool 485C chemical burn -> high-air dye sublimation hiss
    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.48, "rate": 1.14, "bp": (680.0, 4800.0), "dur": 0.34},
            {"name": "pneumatic_release.wav", "offset_ms": 20.0, "gain": 0.26, "rate": 1.22, "bp": (1800.0, 7600.0), "dur": 0.24},
            {"name": "metal_latch_snap.wav", "offset_ms": 180.0, "gain": 0.36, "rate": 0.96, "hp": 520.0, "dur": 0.16},
        ),
        ev_s("cutaway_open"),
        master_gain=0.64,
        pan=-0.06,
        reverb=0.10,
    )
    SFX.place_foley(buf, "fire_whoosh_ignite.wav", ev_s("chem_burn_start"), gain=0.34, rate=0.92, bp=(140.0, 1400.0), dur=0.62, fade_in=0.04, fade_out=0.22)
    SFX.place_bed(buf, "fire_crackle_loop.wav", ev_s("chem_burn_start"), ev_s("bgm_silence_start") - 0.04, gain=0.13, lo=3400.0, hi=10500.0, fade_s=0.14, xfade_s=0.22, rate=0.98)
    SFX.place_bed(buf, "steam_catapult_hiss.wav", ev_s("dye_sublimate"), ev_s("bgm_silence_start") - 0.04, gain=0.14, lo=3200.0, hi=10200.0, fade_s=0.16, xfade_s=0.24, rate=1.18)
    # Foil bulge micro-strain ending cleanly right before the 300ms silence drop
    SFX.place_foley(buf, "pneumatic_release.wav", ev_s("bgm_silence_start") - 0.14, gain=0.22, rate=1.36, bp=(2800.0, 9800.0), dur=0.16, fade_in=0.03, fade_out=0.03)

    # 5. Beat 3A Climax: 4 foil burst-seals pop/tear + pressurized top-vent jet eruption (sculpted vocal pocket!)
    SFX.place_layered(
        buf,
        (
            {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 1.12, "hp": 180.0, "dur": 0.45, "sub_hz": 52.0, "sub_gain": 0.28},
            {"name": "metal_tear_rupture.wav", "offset_ms": 4.0, "gain": 0.56, "rate": 1.42, "bp": (2200.0, 10200.0), "dur": 0.26},
            {"name": "cinema_sub_drop.wav", "offset_ms": 8.0, "gain": 0.62, "rate": 0.96, "lp": 155.0, "dur": 0.68},
            {"name": "smoke_hiss_vent.wav", "offset_ms": 12.0, "gain": 0.44, "rate": 1.10, "bp": (3200.0, 10200.0), "dur": 1.65},
        ),
        ev_s("vent_eruption"),
        master_gain=0.78,
        reverb=0.18,
    )
    # Dual-band vocal-pocket pressurized vent jet bed (silky high air >3.6kHz + warm low resonance <260Hz)
    SFX.place_bed(buf, "gas_hiss_pressurized.wav", ev_s("vent_eruption") + 0.12, ev_s("cutaway_close"), gain=0.16, lo=3600.0, hi=10800.0, fade_s=0.12, xfade_s=0.22, rate=1.22)
    SFX.place_bed(buf, "smoke_hiss_vent.wav", ev_s("vent_eruption") + 0.12, ev_s("cutaway_close"), gain=0.12, lo=90.0, hi=260.0, fade_s=0.12, xfade_s=0.24, rate=0.88)

    # 6. Beat 3B: Cool-air aerosol condensation shimmer + cutaway crisp steel seal
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.38, "rate": 0.92, "bp": (140.0, 1100.0), "dur": 0.85, "pan": -0.16},
            {"name": "steam_catapult_hiss.wav", "offset_ms": 30.0, "gain": 0.28, "rate": 1.26, "bp": (3400.0, 10500.0), "dur": 0.95, "pan": 0.16},
        ),
        ev_s("cool_air_condense"),
        master_gain=0.64,
        reverb=0.16,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.36, "rate": 1.28, "bp": (3200.0, 10600.0), "dur": 0.65, "pan": -0.14},
            {"name": "smoke_hiss_vent.wav", "offset_ms": 25.0, "gain": 0.30, "rate": 1.02, "bp": (120.0, 420.0), "dur": 0.85, "pan": 0.14},
        ),
        ev_s("dust_condense_burst"),
        master_gain=0.62,
        reverb=0.16,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.58, "rate": 1.14, "bp": (140.0, 2600.0), "dur": 0.28},
            {"name": "metal_latch_snap.wav", "offset_ms": 14.0, "gain": 0.52, "rate": 0.96, "hp": 420.0, "dur": 0.18},
        ),
        ev_s("cutaway_close"),
        master_gain=0.72,
        reverb=0.14,
    )

    # 7. Beat 4 Payoff: Deep sub-swell + soft billowing smoke wall during VO, blooming cleanly after VO ends (24.45s+)
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 0.88, "lp": 145.0, "dur": 1.15},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 20.0, "gain": 0.42, "rate": 0.72, "bp": (110.0, 680.0), "dur": 1.40},
        ),
        ev_s("smoke_wall_surge"),
        master_gain=0.68,
        reverb=0.22,
    )
    SFX.place_bed(buf, "wind_rush_freefall.wav", ev_s("smoke_wall_surge"), C.DURATION_S, gain=0.16, lo=80.0, hi=280.0, fade_s=0.22, xfade_s=0.28, rate=0.82)
    SFX.place_bed(buf, "smoke_hiss_vent.wav", ev_s("smoke_wall_surge"), C.DURATION_S, gain=0.15, lo=3400.0, hi=9800.0, fade_s=0.22, xfade_s=0.28, rate=0.92)
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 0.82, "lp": 140.0, "dur": 1.15},
            {"name": "wind_rush_freefall.wav", "offset_ms": 15.0, "gain": 0.34, "rate": 0.80, "bp": (110.0, 460.0), "dur": 1.45},
        ),
        ev_s("wall_full_billow"),
        master_gain=0.66,
        reverb=0.22,
    )
    # Post-narration finale smoke bloom (24.46s..25.75s, zero speech overlap!)
    SFX.place_bed(buf, "smoke_hiss_vent.wav", 24.46, C.DURATION_S, gain=0.38, lo=180.0, hi=6800.0, fade_s=0.22, xfade_s=0.24, rate=0.86)
    SFX.place_bed(buf, "wind_rush_freefall.wav", 24.46, C.DURATION_S, gain=0.26, lo=100.0, hi=1800.0, fade_s=0.22, xfade_s=0.24, rate=0.78)

    buf = (np.tanh(buf * 1.06) / np.tanh(1.06)).astype(np.float32)
    peak = _write_wav_int16(out_wav, buf)
    print(f"[gen_sfx] Real-Foley stem written: {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
