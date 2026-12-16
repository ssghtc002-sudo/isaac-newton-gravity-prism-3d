"""gen_sfx.py — Real Studio CC0 Foley for S2-13 Claymore Mine V2 (`studio_sfx_engine`, ZERO synth, <= 210 lines)."""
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

import claymore_contract as C  # noqa: E402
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

    # Sun-dappled pine proving-ground outdoor breeze bed (real CC0 wind recording)
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.022, lo=110.0, hi=1050.0, fade_s=0.35, rate=0.72)

    # Beat 1A: M57 handheld clacker lever squeeze pre-load -> crisp double-click detent & piezo snap (f=18, 74, 84)
    place_foley(buf, "metal_scrape_slide.wav", _t("clacker_squeeze_start"), gain=0.28, pan=-0.24, rate=1.18, bp=(550.0, 4800.0), dur=0.72, fade_in=0.06, fade_out=0.10, reverb=0.06)
    place_layered(buf, [
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 1.05, "rate": 1.14, "hp": 320.0},
        {"name": "metal_latch_snap.wav", "offset_ms": 4.0, "gain": 0.84, "rate": 1.24, "hp": 420.0, "dur": 0.24},
    ], _t("clacker_click_1"), master_gain=0.96, pan=-0.22, reverb=0.10)

    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.02, "hp": 220.0, "dur": 0.28},
        {"name": "gun_click_sear.wav", "offset_ms": 3.0, "gain": 1.04, "rate": 0.94, "hp": 260.0},
        {"name": "electric_spark_zap.wav", "offset_ms": 10.0, "gain": 0.62, "rate": 1.32, "hp": 1100.0, "dur": 0.16},
    ], _t("clacker_click_2"), master_gain=1.08, pan=-0.16, reverb=0.12)

    # Beat 1B: High-voltage electric pulse racing left-to-right down twin firing wire (f=102..276)
    t_w0, t_w1 = _t("wire_pulse_start"), _t("wire_pulse_arrive")
    wire_span = max(0.8, t_w1 - t_w0)
    for step, frac, pan, rate_arc, rate_zap in (
        (0, 0.00, -0.58, 0.92, 1.04),
        (1, 0.22, -0.32, 1.04, 1.14),
        (2, 0.46, -0.02, 1.18, 1.26),
        (3, 0.70,  0.24, 1.32, 1.38),
        (4, 0.88,  0.34, 1.46, 1.48),
    ):
        ts = t_w0 + wire_span * frac
        place_layered(buf, [
            {"name": "electric_taser_arc.wav", "offset_ms": 0.0, "gain": 0.64, "rate": rate_arc, "bp": (750.0, 9200.0), "dur": 0.68, "fade_in": 0.06, "fade_out": 0.12},
            {"name": "electric_spark_zap.wav", "offset_ms": 18.0, "gain": 0.56 if step % 2 == 0 else 0.46, "rate": rate_zap, "hp": 1400.0, "dur": 0.34, "fade_in": 0.02, "fade_out": 0.08},
        ], ts, master_gain=0.84, pan=pan, reverb=0.08)

    # Beat 1C: Razor-sharp copper M4 electric blasting cap detonation snap inside top well (f=324)
    place_layered(buf, [
        {"name": "electric_spark_zap.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.38, "hp": 1200.0, "dur": 0.24},
        {"name": "explosion_crack_c4.wav", "offset_ms": 2.0, "gain": 0.92, "rate": 1.48, "hp": 850.0, "dur": 0.36, "sub_hz": 58.0, "sub_gain": 0.36},
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.34, "hp": 520.0},
        {"name": "metal_latch_snap.wav", "offset_ms": 5.0, "gain": 0.62, "rate": 1.52, "hp": 1400.0, "dur": 0.20},
    ], _t("blasting_cap_snap"), master_gain=1.06, pan=0.04, reverb=0.14)

    # Beat 2: CNC cutaway open -> curved C-4 slow-mo shock wave -> normal-vector fan -> casing seal lock
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.08, "hp": 260.0, "dur": 0.26},
        {"name": "metal_scrape_slide.wav", "offset_ms": 18.0, "gain": 0.44, "rate": 1.15, "bp": (420.0, 4800.0), "dur": 0.55, "fade_in": 0.04, "fade_out": 0.12},
    ], _t("cutaway_open"), master_gain=0.72, pan=0.0, reverb=0.10)

    place_layered(buf, [
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.86, "lp": 240.0, "dur": 2.60, "fade_in": 0.08, "fade_out": 0.35},
        {"name": "explosion_concussion.wav", "offset_ms": 24.0, "gain": 0.72, "rate": 0.72, "bp": (55.0, 620.0), "dur": 2.50, "fade_in": 0.12, "fade_out": 0.40},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 60.0, "gain": 0.54, "rate": 0.84, "bp": (260.0, 3800.0), "dur": 1.95, "fade_in": 0.14, "fade_out": 0.35},
    ], _t("c4_shock_wave"), master_gain=0.84, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "electric_taser_arc.wav", "offset_ms": 0.0, "gain": 0.40, "rate": 1.24, "bp": (1200.0, 7400.0), "dur": 1.15, "fade_in": 0.12, "fade_out": 0.24},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 30.0, "gain": 0.42, "rate": 1.08, "bp": (280.0, 3200.0), "dur": 0.95, "fade_in": 0.10, "fade_out": 0.20},
    ], _t("normal_vectors_show"), master_gain=0.62, pan=0.0, reverb=0.12)

    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 0.96, "hp": 220.0, "dur": 0.28},
        {"name": "gun_click_sear.wav", "offset_ms": 6.0, "gain": 0.76, "rate": 0.92, "hp": 280.0},
    ], _t("cutaway_seal"), master_gain=0.82, pan=0.0, reverb=0.10)

    # Beat 3A CLIMAX: Massive directional M18A1 C-4 detonation right after 300ms BGM silence (f=984)
    place_layered(buf, [
        {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 1.00, "hp": 55.0},
        {"name": "explosion_concussion.wav", "offset_ms": 4.0, "gain": 1.16, "rate": 0.94, "sub_hz": 42.0, "sub_gain": 0.82},
        {"name": "explosion_deep_boom.wav", "offset_ms": 10.0, "gain": 1.08, "rate": 0.90, "dur": 2.40},
        {"name": "cinema_sub_drop.wav", "offset_ms": 12.0, "gain": 0.86, "rate": 0.92, "lp": 180.0, "dur": 1.85},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 14.0, "gain": 0.74, "rate": 0.96, "hp": 140.0, "dur": 1.45},
    ], _t("claymore_detonate"), master_gain=1.18, pan=0.0, reverb=0.24)

    # Supersonic 700-steel-ball 60-degree lethal wall + ground dirt/pine-needle blast kickup (f=986..1095)
    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.22, "hp": 360.0, "dur": 0.95},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 10.0, "gain": 0.82, "rate": 1.18, "hp": 220.0, "dur": 1.10},
        {"name": "debris_fall_dirt.wav", "offset_ms": 22.0, "gain": 0.86, "rate": 1.06, "hp": 160.0, "dur": 1.65, "pan": -0.18},
    ], _t("balls_fan_launch"), master_gain=1.00, pan=0.0, reverb=0.16)

    t_fan = _t("balls_fan_launch")
    for dt_s, pan_w, rate_w, g_w in (
        (0.04, -0.72, 1.18, 0.82), (0.14,  0.66, 0.98, 0.86),
        (0.28, -0.38, 1.08, 0.84), (0.44,  0.42, 1.24, 0.80),
        (0.64, -0.64, 0.92, 0.78), (0.86,  0.70, 1.12, 0.82),
        (1.12, -0.22, 1.04, 0.84), (1.42,  0.32, 1.16, 0.80),
    ):
        place_foley(buf, "bullet_whizz.wav", t_fan + dt_s, gain=g_w, pan=pan_w, rate=rate_w, hp=480.0, reverb=0.12)

    # Beat 3B: Violent 60-deg barrage shredding all 5 birch plywood silhouettes (f=1098..1208)
    t_rip = _t("plywood_rip_start")
    for dt_s, pan_t, rate_w, g_t in (
        (0.00, -0.78, 1.06, 1.02), (0.09, -0.40, 0.96, 1.06),
        (0.18,  0.00, 1.12, 1.12), (0.28,  0.42, 0.92, 1.08),
        (0.38,  0.78, 1.04, 1.02), (0.52, -0.58, 1.18, 0.96),
        (0.68,  0.22, 0.88, 1.02), (0.86, -0.16, 1.14, 0.96),
        (1.04,  0.60, 0.98, 0.92), (1.24, -0.44, 1.08, 0.86),
    ):
        place_layered(buf, [
            {"name": "wood_creak_snap.wav", "offset_ms": 0.0, "gain": 1.12, "rate": rate_w, "hp": 180.0, "dur": 0.42},
            {"name": "bullet_whizz.wav", "offset_ms": 4.0, "gain": 0.68, "rate": rate_w * 1.08, "hp": 620.0},
            {"name": "bullet_ricochet.wav", "offset_ms": 14.0, "gain": 0.44, "rate": rate_w * 1.12, "hp": 900.0, "dur": 0.34},
        ], t_rip + dt_s, master_gain=g_t, pan=pan_t, reverb=0.14)

    place_layered(buf, [
        {"name": "debris_fall_dirt.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.14, "bp": (240.0, 6200.0), "dur": 1.70, "pan": -0.30},
        {"name": "debris_fall_dirt.wav", "offset_ms": 120.0, "gain": 0.84, "rate": 0.94, "bp": (220.0, 5600.0), "dur": 1.65, "pan": 0.34},
        {"name": "wood_creak_snap.wav", "offset_ms": 180.0, "gain": 0.78, "rate": 0.84, "hp": 160.0, "dur": 0.48, "pan": 0.08},
    ], _t("plywood_rip_peak"), master_gain=0.96, pan=0.0, reverb=0.16)

    # Beat 4: Rear hot-gas backblast pressure wave & pine-needle settle (ZERO steel-ball impacts toward soldier!)
    place_layered(buf, [
        {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 0.76, "lp": 420.0, "dur": 1.80, "fade_in": 0.06, "fade_out": 0.38},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 20.0, "gain": 0.72, "rate": 0.80, "lp": 1100.0, "dur": 1.90, "fade_in": 0.08, "fade_out": 0.42},
        {"name": "cinema_sub_drop.wav", "offset_ms": 10.0, "gain": 0.62, "rate": 0.82, "lp": 140.0, "dur": 1.60, "fade_in": 0.05, "fade_out": 0.35},
    ], _t("backblast_plume"), master_gain=0.88, pan=-0.12, reverb=0.18)

    place_foley(buf, "debris_fall_dirt.wav", _t("backblast_dissipate") - 0.35, gain=0.52, pan=0.16, rate=0.92, bp=(260.0, 4400.0), dur=1.65, fade_in=0.12, fade_out=0.35, reverb=0.14)
    place_layered(buf, [
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.42, "rate": 1.38, "hp": 900.0, "dur": 0.14},
        {"name": "metal_latch_snap.wav", "offset_ms": 6.0, "gain": 0.34, "rate": 1.46, "hp": 1100.0, "dur": 0.16},
    ], _t("soldier_safe_payoff") - 0.08, master_gain=0.72, pan=-0.10, reverb=0.08)
    place_foley(buf, "wind_rush_freefall.wav", _t("soldier_safe_payoff") - 0.20, gain=0.22, pan=0.0, rate=0.68, bp=(120.0, 1200.0), dur=1.80, fade_in=0.25, fade_out=0.45, reverb=0.10)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Claymore V2 -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
