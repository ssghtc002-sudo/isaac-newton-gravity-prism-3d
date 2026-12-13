"""gen_sfx.py — V2 Real CC0 Studio Foley Engine for `how-crossbow-launches-bolt` (ZERO synth, <= 210 lines)."""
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

import crossbow_contract as C  # noqa: E402
import studio_sfx_engine as SFX  # noqa: E402

SR = SFX.SR
N_SAMPLES = int(round(C.DURATION_S * SR))
SAMPLES_DIR = AUDIO_DIR / "samples"
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _write_stereo_wav(path: Path, stereo: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def build_sfx_stem(out_wav: Path) -> Path:
    """Assemble 100% real CC0 recorded Foley synced +/-1f to `crossbow_contract.EV` (ZERO synth)."""
    SFX.set_episode_samples_dir(SAMPLES_DIR)
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    ev_s = lambda k: C.EV[k] / float(C.FPS)

    # Continuous sunlit pine archery range breeze bed (gentle outdoor air, dips naturally under SFX)
    SFX.place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.018, lo=110.0, hi=680.0, fade_s=0.35)

    # ── BEAT 1A-1B: 200-lb string draw, taut fiberglass limb bend & stored 174 J elastic tension ──
    SFX.place_layered(
        buf,
        [
            {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.48, "rate": 0.68, "bp": (120.0, 1850.0), "dur": 1.85},
            {"name": "metal_scrape_slide.wav", "offset_ms": 20.0, "gain": 0.56, "rate": 0.88, "bp": (360.0, 4600.0), "dur": 1.75},
            {"name": "wood_creak_snap.wav", "offset_ms": 140.0, "gain": 0.82, "rate": 0.78, "bp": (140.0, 3200.0), "dur": 0.48},
        ],
        ev_s("draw_start"), master_gain=0.92, pan=-0.08, reverb=0.10,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "wood_creak_snap.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.66, "bp": (120.0, 2900.0), "sub_hz": 56.0, "sub_gain": 0.28},
            {"name": "metal_scrape_slide.wav", "offset_ms": 30.0, "gain": 0.52, "rate": 0.76, "bp": (420.0, 4200.0), "dur": 1.55},
            {"name": "machinery_servo.wav", "offset_ms": 80.0, "gain": 0.40, "rate": 0.62, "bp": (110.0, 1400.0), "dur": 1.65},
        ],
        ev_s("limb_bend_peak"), master_gain=0.94, pan=0.04, reverb=0.10,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "cinema_riser_tension.wav", "offset_ms": 0.0, "gain": 0.44, "rate": 0.94, "lp": 1650.0, "dur": 2.40, "fade_in": 0.14, "fade_out": 0.25},
            {"name": "wood_creak_snap.wav", "offset_ms": 120.0, "gain": 0.72, "rate": 0.60, "bp": (110.0, 2400.0)},
            {"name": "machinery_servo.wav", "offset_ms": 220.0, "gain": 0.34, "rate": 0.56, "lp": 950.0, "dur": 1.75},
        ],
        ev_s("elastic_glow_start"), master_gain=0.84, pan=0.04, reverb=0.12,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "wood_creak_snap.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 0.58, "lp": 2200.0},
            {"name": "cinema_sub_drop.wav", "offset_ms": 20.0, "gain": 0.52, "rate": 0.86, "lp": 195.0, "dur": 1.25},
        ],
        ev_s("elastic_glow_peak"), master_gain=0.82, pan=0.0, reverb=0.14,
    )

    # ── BEAT 2A-2B: CNC trigger cutaway reveal -> Hardened 4140 steel latch *CLACK* -> Calm aim ──
    SFX.place_layered(
        buf,
        [
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.54, "rate": 1.38, "hp": 620.0, "dur": 0.34},
            {"name": "gun_click_sear.wav", "offset_ms": 18.0, "gain": 0.42, "rate": 0.92, "hp": 700.0},
        ],
        ev_s("latch_cutaway_open"), master_gain=0.80, pan=-0.04, reverb=0.08,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.04, "dur": 0.42, "sub_hz": 58.0, "sub_gain": 0.48},
            {"name": "metal_clank_heavy.wav", "offset_ms": 4.0, "gain": 0.74, "rate": 1.36, "hp": 460.0, "dur": 0.32},
            {"name": "gun_click_sear.wav", "offset_ms": 10.0, "gain": 0.88, "rate": 1.22, "hp": 900.0},
            {"name": "spring_release.wav", "offset_ms": 14.0, "gain": 0.54, "rate": 1.48, "bp": (520.0, 6800.0), "dur": 0.24},
        ],
        ev_s("latch_clack_lock"), master_gain=1.02, pan=0.05, reverb=0.10,
    )
    SFX.place_foley(
        buf, "metal_latch_snap.wav", ev_s("latch_cutaway_close"),
        gain=0.42, pan=-0.04, rate=1.18, hp=520.0, dur=0.20, reverb=0.06,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.34, "rate": 0.68, "bp": (180.0, 1500.0), "dur": 0.58},
            {"name": "wood_creak_snap.wav", "offset_ms": 80.0, "gain": 0.24, "rate": 0.85, "lp": 980.0, "dur": 0.26},
        ],
        ev_s("calm_aim_settle"), master_gain=0.76, pan=-0.06, reverb=0.08,
    )
    SFX.place_foley(
        buf, "wind_rush_freefall.wav", ev_s("breath_hold_start") - 0.12,
        gain=0.16, pan=0.0, rate=1.10, bp=(320.0, 1650.0), dur=0.38, fade_in=0.08, fade_out=0.10,
    )

    # ── BEAT 3A: Gloved trigger squeeze -> 300ms silence -> Razor-sharp <1ms steel sear *SNAP* ──
    SFX.place_layered(
        buf,
        [
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.44, "rate": 1.48, "hp": 820.0, "dur": 0.24},
            {"name": "gun_click_sear.wav", "offset_ms": 45.0, "gain": 0.52, "rate": 0.88, "hp": 620.0},
        ],
        ev_s("trigger_squeeze_start"), master_gain=0.80, pan=-0.04, reverb=0.06,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 1.24, "hp": 480.0, "sub_hz": 62.0, "sub_gain": 0.44},
            {"name": "metal_latch_snap.wav", "offset_ms": 4.0, "gain": 1.02, "rate": 1.44, "hp": 720.0, "dur": 0.26},
            {"name": "spring_release.wav", "offset_ms": 8.0, "gain": 0.86, "rate": 1.38, "bp": (460.0, 7200.0), "dur": 0.42},
        ],
        ev_s("trigger_sear_drop"), master_gain=1.04, pan=0.04, reverb=0.10,
    )
    SFX.place_foley(
        buf, "metal_latch_snap.wav", ev_s("trigger_cutaway_close"),
        gain=0.38, pan=-0.03, rate=1.16, hp=550.0, dur=0.18, reverb=0.06,
    )

    # ── BEAT 3B: Bent limbs whip straight, explosive bowstring *TWANG* & 447 fps rail bolt launch ──
    SFX.place_layered(
        buf,
        [
            {"name": "bowstring_twang.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 0.96, "sub_hz": 50.0, "sub_gain": 0.72},
            {"name": "cable_snap_whip.wav", "offset_ms": 0.0, "gain": 1.10, "rate": 1.12, "dur": 0.72},
            {"name": "spring_release.wav", "offset_ms": 6.0, "gain": 0.68, "rate": 0.92, "bp": (260.0, 6200.0), "dur": 0.48},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 0.98, "lp": 190.0, "dur": 0.72},
        ],
        ev_s("limb_snap_start"), master_gain=1.06, pan=0.0, reverb=0.16,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 2.15, "bp": (1400.0, 8200.0), "dur": 0.28},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 8.0, "gain": 0.74, "rate": 1.48, "hp": 260.0, "dur": 0.46},
        ],
        ev_s("bolt_rail_launch"), master_gain=0.96, pan=0.08, reverb=0.14,
    )

    # ── BEAT 4: 305 mph helical vane Doppler pass -> Dead-center bullseye *THWACK* & shaft quiver ──
    SFX.place_layered(
        buf,
        [
            {"name": "arrow_whoosh_thud.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 1.24, "hp": 260.0, "dur": 0.42},
            {"name": "cable_snap_whip.wav", "offset_ms": 10.0, "gain": 0.56, "rate": 1.56, "hp": 1100.0, "dur": 0.24},
        ],
        ev_s("bolt_muzzle_exit"), master_gain=0.94, pan=-0.22, reverb=0.14,
    )
    SFX.place_foley(
        buf, "cinema_whoosh_fast.wav", ev_s("bolt_doppler_pass") - 0.14,
        gain=0.86, pan=-0.42, rate=1.28, hp=220.0, dur=0.78, reverb=0.14,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 0.92, "hp": 180.0, "dur": 0.72, "pan": 0.44},
            {"name": "arrow_whoosh_thud.wav", "offset_ms": 20.0, "gain": 0.74, "rate": 1.12, "hp": 320.0, "dur": 0.42, "pan": 0.18},
        ],
        ev_s("bolt_doppler_pass") + 0.04, master_gain=0.94, pan=0.16, reverb=0.14,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "arrow_whoosh_thud.wav", "offset_ms": 0.0, "gain": 1.22, "rate": 0.94, "sub_hz": 48.0, "sub_gain": 0.78},
            {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 1.16, "rate": 0.90, "lp": 2900.0},
            {"name": "wood_creak_snap.wav", "offset_ms": 6.0, "gain": 0.86, "rate": 1.06, "hp": 320.0},
            {"name": "cinema_sub_drop.wav", "offset_ms": 4.0, "gain": 0.82, "rate": 0.94, "lp": 180.0, "dur": 0.92},
            {"name": "debris_fall_dirt.wav", "offset_ms": 22.0, "gain": 0.56, "rate": 1.48, "bp": (640.0, 5600.0), "dur": 0.58},
        ],
        ev_s("target_bullseye_hit"), master_gain=1.08, pan=0.12, reverb=0.18,
    )
    SFX.place_foley(
        buf, "bowstring_twang.wav", ev_s("target_bullseye_hit") + 0.045,
        gain=0.52, pan=0.14, rate=1.42, bp=(120.0, 1450.0), dur=0.62, fade_in=0.015, fade_out=0.22, reverb=0.14,
    )

    buf = (np.tanh(buf * 1.08) / np.tanh(1.08)).astype(np.float32)
    peak = float(np.max(np.abs(buf)))
    if peak > 0.94:
        buf *= 0.94 / peak
        peak = 0.94
    _write_stereo_wav(out_wav, buf)
    print(f"[gen_sfx] Wrote {out_wav.name} ({C.DURATION_S:.2f}s, 100% real CC0 Foley, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
