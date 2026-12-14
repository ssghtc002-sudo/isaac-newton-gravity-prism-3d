"""gen_sfx.py — V2 Real CC0 Studio Foley Engine for `how-pistol-works` (ZERO synth, <= 170 lines)."""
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

import pistol_contract as C  # noqa: E402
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
    """Assemble 100% real CC0 recorded Foley synced +/-1f to `pistol_contract.EV`."""
    SFX.set_episode_samples_dir(SAMPLES_DIR)
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    ev_s = lambda k: C.EV[k] / float(C.FPS)

    # Continuous sunlit outdoor range breeze bed (gentle bandpass ambience)
    SFX.place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.022, lo=95.0, hi=540.0, fade_s=0.35)

    # ── BEAT 1: Trigger pull -> Sear latch release -> Striker spring -> Primer smash -> Powder ignite ──
    SFX.place_foley(
        buf, "gun_click_sear.wav", ev_s("trigger_start"),
        gain=0.58, pan=-0.10, rate=0.92, hp=420.0, dur=0.28, reverb=0.06,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.18, "hp": 580.0},
            {"name": "metal_latch_snap.wav", "offset_ms": 10.0, "gain": 0.78, "rate": 1.35, "hp": 850.0, "dur": 0.24},
        ],
        ev_s("sear_latch_release"), master_gain=0.95, pan=-0.06, reverb=0.08,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 1.55, "bp": (680.0, 7400.0), "dur": 0.32},
            {"name": "gun_click_sear.wav", "offset_ms": 12.0, "gain": 0.46, "rate": 1.42, "hp": 1150.0},
        ],
        ev_s("striker_release"), master_gain=0.90, pan=-0.04, reverb=0.08,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 1.05, "rate": 1.52, "hp": 480.0, "dur": 0.26, "sub_hz": 66.0, "sub_gain": 0.36},
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.65, "hp": 1400.0},
            {"name": "brass_casing_drop.wav", "offset_ms": 4.0, "gain": 0.56, "rate": 1.35, "hp": 1800.0, "dur": 0.18},
        ],
        ev_s("primer_strike"), master_gain=1.00, pan=0.0, reverb=0.10,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.24, "bp": (120.0, 6200.0), "dur": 1.22},
            {"name": "cinema_sub_drop.wav", "offset_ms": 16.0, "gain": 0.46, "rate": 1.08, "lp": 220.0, "dur": 0.90},
        ],
        ev_s("powder_ignite"), master_gain=0.95, pan=0.02, reverb=0.14,
    )

    # ── BEAT 2: 35,000 PSI 9mm blast -> Bullet whizz -> Slide kickback -> Barrel unlock -> Brass fling ──
    SFX.place_layered(
        buf,
        [
            {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.00, "dur": 1.25, "sub_hz": 54.0, "sub_gain": 0.68},
            {"name": "pd_gunshot_a.wav", "offset_ms": 3.0, "gain": 0.70, "rate": 1.02, "dur": 0.95},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.52, "rate": 0.96, "lp": 180.0, "dur": 0.72},
        ],
        ev_s("bullet_launch"), master_gain=1.04, pan=0.0, reverb=0.18,
    )
    SFX.place_foley(
        buf, "bullet_whizz.wav", ev_s("muzzle_exit"),
        gain=0.86, pan=0.28, rate=1.18, hp=320.0, dur=0.48, reverb=0.14,
    )
    SFX.place_foley(
        buf, "gun_cock_slide.wav", ev_s("slide_kick_back"),
        gain=0.90, pan=-0.08, rate=1.24, dur=0.56, reverb=0.12,
    )
    SFX.place_foley(
        buf, "metal_latch_snap.wav", ev_s("slide_full_rear"),
        gain=0.92, pan=-0.10, rate=0.88, dur=0.28, sub_hz=64.0, sub_gain=0.38, reverb=0.10,
    )
    SFX.place_foley(
        buf, "metal_latch_snap.wav", ev_s("barrel_unlock"),
        gain=0.84, pan=-0.04, rate=0.78, dur=0.26, sub_hz=72.0, sub_gain=0.28, reverb=0.10,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.74, "rate": 1.52, "hp": 1400.0},
            {"name": "brass_casing_drop.wav", "offset_ms": 14.0, "gain": 0.66, "rate": 1.18, "hp": 1200.0, "dur": 0.45},
        ],
        ev_s("casing_eject"), master_gain=0.90, pan=0.18, reverb=0.12,
    )
    SFX.place_foley(
        buf, "brass_casing_drop.wav", ev_s("brass_bench_bounce"),
        gain=0.90, pan=0.34, rate=1.04, hp=950.0, dur=0.68, reverb=0.16,
    )

    # ── BEAT 3: Zigzag magazine spring feed -> Recoil spring slide forward slam & chamber lockup ──
    SFX.place_foley(
        buf, "spring_release.wav", ev_s("mag_spring_push"),
        gain=0.78, pan=-0.06, rate=1.12, bp=(360.0, 6200.0), dur=0.95, reverb=0.08,
    )
    SFX.place_foley(
        buf, "metal_latch_snap.wav", ev_s("round_feed_top"),
        gain=0.82, pan=-0.04, rate=1.42, hp=900.0, dur=0.24, reverb=0.08,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 1.35, "bp": (440.0, 5800.0), "dur": 0.46},
            {"name": "gun_cock_slide.wav", "offset_ms": 12.0, "gain": 0.92, "rate": 1.18, "dur": 0.64},
        ],
        ev_s("recoil_slide_forward"), master_gain=0.96, pan=0.04, reverb=0.12,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.95, "dur": 0.30, "sub_hz": 60.0, "sub_gain": 0.42},
            {"name": "gun_click_sear.wav", "offset_ms": 10.0, "gain": 0.74, "rate": 1.25, "hp": 1000.0},
        ],
        ev_s("chamber_lock_shut"), master_gain=0.94, pan=0.06, reverb=0.10,
    )

    # ── BEAT 4: Blazing real-time supersonic whip -> synthetic head pierce (f=1464) -> exit shockwave (f=1470) -> cap pop ──
    SFX.place_layered(
        buf,
        [
            {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.38, "hp": 360.0, "pan": -0.45, "dur": 0.28},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 15.0, "gain": 0.62, "rate": 1.35, "bp": (240.0, 5200.0), "pan": -0.28, "dur": 0.26},
        ],
        ev_s("head_entry") - 0.14, master_gain=0.98, pan=-0.30, reverb=0.10,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.24, "bp": (90.0, 4800.0), "dur": 0.28, "sub_hz": 58.0, "sub_gain": 0.64},
            {"name": "wood_creak_snap.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.68, "hp": 650.0, "dur": 0.18},
            {"name": "airbag_pop_deploy.wav", "offset_ms": 6.0, "gain": 0.76, "rate": 1.45, "hp": 380.0, "dur": 0.24},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.08, "lp": 180.0, "dur": 0.56},
        ],
        ev_s("head_entry"), master_gain=1.06, pan=-0.06, reverb=0.14,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 0.95, "rate": 1.42, "bp": (110.0, 6800.0), "dur": 0.42, "sub_hz": 52.0, "sub_gain": 0.58},
            {"name": "bullet_whizz.wav", "offset_ms": 8.0, "gain": 1.08, "rate": 1.12, "hp": 280.0, "pan": 0.58, "dur": 0.46},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 14.0, "gain": 0.72, "rate": 1.18, "hp": 260.0, "pan": 0.48, "dur": 0.44},
        ],
        ev_s("head_exit"), master_gain=1.05, pan=0.22, reverb=0.16,
    )
    SFX.place_foley(
        buf, "fabric_whip_flapping.wav", ev_s("cap_pop"),
        gain=0.68, pan=-0.04, rate=1.55, hp=380.0, dur=0.30, reverb=0.10,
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
