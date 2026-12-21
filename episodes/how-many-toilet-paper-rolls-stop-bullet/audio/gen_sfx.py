"""gen_sfx.py — 100% Real CC0 Studio Foley for S3-11 Toilet Paper vs .50 AE (`studio_sfx_engine`, 0 synth, <= 165 lines)."""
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

import tp_contract as C  # noqa: E402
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


def _enforce_sfx_silence_window(buf: np.ndarray) -> None:
    """Drop SFX cleanly to 0.00000 across the exact 300ms suspense pause right before '26.'."""
    n_tot = len(buf)
    s0 = max(0, min(n_tot, int(round(_t("bgm_silence_start") * SR))))
    s1 = max(s0, min(n_tot, int(round(_t("bgm_resume") * SR))))
    fade = int(round(0.015 * SR))
    if s0 > fade:
        buf[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    buf[s0:s1] = 0.0


def _write_sfx_wav(buf: np.ndarray, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_fi, n_fo = int(round(0.010 * SR)), int(round(0.20 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    _enforce_sfx_silence_window(buf)
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.92:
        buf = buf * (0.92 / pk)
    buf = (np.tanh(buf * 1.06) / np.tanh(1.06)).astype(np.float32)
    _enforce_sfx_silence_window(buf)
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

    # Subtle matte-teal ballistics bench room tone (split cleanly around the 300ms silence pause)
    place_bed(buf, "wind_rush_freefall.wav", 0.0, _t("bgm_silence_start") - 0.02, gain=0.012, lo=90.0, hi=820.0, fade_s=0.25, rate=0.62)
    place_bed(buf, "wind_rush_freefall.wav", _t("bgm_resume") + 0.02, C.DURATION_S, gain=0.012, lo=90.0, hi=820.0, fade_s=0.18, rate=0.62)

    # Shot 1: Chrome .50 AE Desert Eagle hammer drop, massive hand-cannon boom & brass casing bounce
    place_layered(buf, [
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.65, "rate": 1.05, "pan": -0.25},
        {"name": "gun_cock_slide.wav", "offset_ms": 18.0, "gain": 0.42, "rate": 1.25, "dur": 0.14, "pan": -0.22},
    ], _t("shot1_hammer"), master_gain=0.80, reverb=0.10)

    place_layered(buf, [
        {"name": "gunshot_heavy.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.92, "sub_hz": 44.0, "sub_gain": 0.62, "pan": -0.26},
        {"name": "cannon_boom.wav", "offset_ms": 6.0, "gain": 0.66, "rate": 1.15, "lp": 950.0, "dur": 0.72, "pan": -0.20},
        {"name": "metal_latch_snap.wav", "offset_ms": 14.0, "gain": 0.48, "rate": 1.18, "hp": 360.0, "pan": -0.22},
    ], _t("shot1_fire"), master_gain=0.92, reverb=0.16)

    place_layered(buf, [
        {"name": "brass_casing_drop.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 1.04, "hp": 420.0, "dur": 0.65, "pan": -0.32},
        {"name": "bullet_whizz.wav", "offset_ms": 30.0, "gain": 0.72, "rate": 0.96, "hp": 220.0, "dur": 0.55, "pan": -0.06},
    ], _t("shot1_casing"), master_gain=0.82, reverb=0.10)

    # Shot 2: .50 AE slams straight into Dense 1-Ply Roll #1
    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 0.96, "sub_hz": 48.0, "sub_gain": 0.52},
        {"name": "parachute_canopy_snap.wav", "offset_ms": 10.0, "gain": 0.76, "rate": 1.28, "bp": (260.0, 5000.0), "dur": 0.78, "pan": -0.10},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 18.0, "gain": 0.78, "rate": 1.42, "hp": 340.0, "dur": 0.85, "pan": 0.14},
    ], _t("shot1_impact"), master_gain=0.90, reverb=0.14)

    # Shot 3: First rolls explode into paper snow burst
    place_layered(buf, [
        {"name": "airbag_pop_deploy.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 1.14, "bp": (180.0, 4600.0), "dur": 0.70, "pan": -0.12},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 16.0, "gain": 0.78, "rate": 1.52, "hp": 420.0, "dur": 1.10, "pan": 0.14},
        {"name": "debris_fall_dirt.wav", "offset_ms": 40.0, "gain": 0.58, "rate": 1.48, "hp": 950.0, "dur": 1.15, "pan": -0.08},
    ], _t("roll_explode_snow"), master_gain=0.88, reverb=0.15)

    # Shot 4: X-ray cutaway glide, dense paper layer drag & single-ply zero-gap highlight
    place_foley(buf, "cinema_whoosh_fast.wav", _t("xray_cutaway_open"), gain=0.44, rate=1.22, bp=(220.0, 4200.0), dur=0.42, reverb=0.10)

    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 0.94, "bp": (240.0, 4000.0), "dur": 1.25, "pan": -0.12},
        {"name": "metal_scrape_slide.wav", "offset_ms": 22.0, "gain": 0.42, "rate": 0.88, "bp": (320.0, 3800.0), "dur": 0.90, "pan": 0.12},
        {"name": "wood_creak_snap.wav", "offset_ms": 60.0, "gain": 0.44, "rate": 1.16, "bp": (200.0, 3600.0), "dur": 0.70},
    ], _t("paper_drag_peak"), master_gain=0.80, reverb=0.12)

    place_layered(buf, [
        {"name": "wood_creak_snap.wav", "offset_ms": 0.0, "gain": 0.52, "rate": 0.92, "bp": (180.0, 3400.0), "dur": 0.85},
        {"name": "parachute_canopy_snap.wav", "offset_ms": 25.0, "gain": 0.44, "rate": 1.12, "bp": (300.0, 4200.0), "dur": 0.55},
    ], _t("hl_single_ply"), master_gain=0.76, reverb=0.10)

    # Shot 5: Dense brake plug squeeze & Gold 16 dead-stop lock chime
    place_layered(buf, [
        {"name": "ship_hull_groan.wav", "offset_ms": 0.0, "gain": 0.44, "rate": 1.32, "bp": (140.0, 2200.0), "dur": 0.95},
        {"name": "wood_creak_snap.wav", "offset_ms": 25.0, "gain": 0.56, "rate": 0.86, "bp": (160.0, 3000.0), "dur": 0.85},
    ], _t("lane1_decel_grip"), master_gain=0.80, reverb=0.12)

    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.80, "sub_hz": 46.0, "sub_gain": 0.56},
        {"name": "metal_latch_snap.wav", "offset_ms": 8.0, "gain": 0.62, "rate": 1.30, "hp": 500.0},
        {"name": "sonar_ping.wav", "offset_ms": 14.0, "gain": 0.52, "rate": 1.65, "hp": 1050.0, "dur": 0.58},
    ], _t("lane1_stop_16"), master_gain=0.90, reverb=0.16)

    # Shot 6: Fluffy 2-ply air-pocket highlight, Gun 2 blast, 2-ply impact & smashing past Gold 16
    place_layered(buf, [
        {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.42, "rate": 1.18, "bp": (320.0, 4600.0), "dur": 0.52, "pan": 0.14},
        {"name": "smoke_hiss_vent.wav", "offset_ms": 30.0, "gain": 0.34, "rate": 1.10, "bp": (420.0, 5200.0), "dur": 0.60, "pan": -0.10},
    ], _t("hl_two_ply_air"), master_gain=0.72, reverb=0.10)

    place_layered(buf, [
        {"name": "gunshot_heavy.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 0.90, "sub_hz": 44.0, "sub_gain": 0.62, "pan": 0.24},
        {"name": "cannon_boom.wav", "offset_ms": 6.0, "gain": 0.68, "rate": 1.12, "lp": 950.0, "dur": 0.62, "pan": 0.18},
        {"name": "gun_cock_slide.wav", "offset_ms": 14.0, "gain": 0.46, "rate": 1.24, "dur": 0.16, "pan": 0.22},
    ], _t("shot2_fire"), master_gain=0.92, reverb=0.15)

    place_layered(buf, [
        {"name": "brass_casing_drop.wav", "offset_ms": 0.0, "gain": 0.50, "rate": 1.08, "hp": 460.0, "dur": 0.50, "pan": 0.30},
        {"name": "bullet_whizz.wav", "offset_ms": 18.0, "gain": 0.68, "rate": 1.06, "hp": 240.0, "dur": 0.38, "pan": 0.08},
    ], _t("shot2_casing"), master_gain=0.80, reverb=0.10)

    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.04, "sub_hz": 48.0, "sub_gain": 0.48},
        {"name": "airbag_pop_deploy.wav", "offset_ms": 10.0, "gain": 0.78, "rate": 1.24, "bp": (200.0, 4800.0), "dur": 0.62},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 20.0, "gain": 0.74, "rate": 1.56, "hp": 380.0, "dur": 0.72},
    ], _t("shot2_impact"), master_gain=0.88, reverb=0.14)

    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 1.28, "bp": (200.0, 4500.0), "dur": 0.55},
        {"name": "parachute_canopy_snap.wav", "offset_ms": 14.0, "gain": 0.64, "rate": 1.34, "hp": 300.0, "dur": 0.65},
        {"name": "cinema_sub_drop.wav", "offset_ms": 60.0, "gain": 0.62, "rate": 1.10, "lp": 280.0, "dur": 0.72},
    ], _t("shot2_pass_16"), master_gain=0.86, reverb=0.14)

    # Shot 7 Climax (right after exact 300ms digital silence): Gold 26 crisp lock chime & paper-snow settle
    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.76, "sub_hz": 42.0, "sub_gain": 0.68},
        {"name": "metal_impact_clang.wav", "offset_ms": 6.0, "gain": 0.58, "rate": 1.48, "hp": 900.0, "dur": 0.48},
        {"name": "sonar_ping.wav", "offset_ms": 10.0, "gain": 0.62, "rate": 1.92, "hp": 1150.0, "dur": 0.72},
        {"name": "cinema_sub_drop.wav", "offset_ms": 14.0, "gain": 0.78, "rate": 0.90, "lp": 300.0, "dur": 1.20},
        {"name": "debris_fall_dirt.wav", "offset_ms": 115.0, "gain": 0.42, "rate": 1.42, "hp": 950.0, "dur": 1.25, "pan": 0.14},
    ], _t("lane2_stop_26"), master_gain=0.96, reverb=0.18)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley TP Rolls vs .50 AE -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
