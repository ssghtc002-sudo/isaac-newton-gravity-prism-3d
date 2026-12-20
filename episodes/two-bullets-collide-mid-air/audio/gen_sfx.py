"""gen_sfx.py — 100% Real CC0 Studio Foley for S3-04 Two Bullets Collide (`studio_sfx_engine`, ZERO synth, <= 165 lines)."""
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

import collide_contract as C  # noqa: E402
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
    n_fi, n_fo = int(round(0.010 * SR)), int(round(0.16 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.92:
        buf = buf * (0.92 / pk)
    buf = (np.tanh(buf * 1.06) / np.tanh(1.06)).astype(np.float32)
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

    # Subtle indoor ballistics chronography bay air-tone (silenced cleanly across 300 ms silence window)
    place_bed(buf, "wind_rush_freefall.wav", 0.0, _t("bgm_silence_start") - 0.02, gain=0.015, lo=65.0, hi=720.0, fade_s=0.18, rate=0.52)
    place_bed(buf, "wind_rush_freefall.wav", _t("bgm_resume") + 0.06, C.DURATION_S, gain=0.014, lo=65.0, hi=720.0, fade_s=0.22, rate=0.52)

    # Shot 1A: Twin opposing Ransom barrel cracks (stereo L/R) + supersonic opposing bullet whizzes
    place_layered(buf, [
        {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.04, "sub_hz": 54.0, "sub_gain": 0.42, "pan": -0.45},
        {"name": "gunshot_pistol.wav", "offset_ms": 4.0, "gain": 0.86, "rate": 0.99, "sub_hz": 50.0, "sub_gain": 0.42, "pan": 0.45},
        {"name": "metal_latch_snap.wav", "offset_ms": 12.0, "gain": 0.34, "rate": 1.15, "hp": 360.0, "pan": 0.0},
    ], _t("twin_fire"), master_gain=0.84, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.08, "hp": 220.0, "pan": -0.32},
        {"name": "bullet_whizz.wav", "offset_ms": 16.0, "gain": 0.84, "rate": 1.02, "hp": 220.0, "pan": 0.32},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 22.0, "gain": 0.36, "rate": 1.32, "bp": (300.0, 4800.0), "dur": 0.55, "pan": 0.0},
    ], _t("bullet_whiz"), master_gain=0.82, pan=0.0, reverb=0.12)

    # Shot 1B: Extreme slow-mo Doppler air-compression approaching millimeter tension before dead-center slam
    place_foley(buf, "cinema_whoosh_fast.wav", _t("cut_to_tension") + 0.15, gain=0.40, rate=0.68, bp=(160.0, 2200.0), dur=1.45, fade_in=0.12, fade_out=0.18, reverb=0.14)
    place_foley(buf, "cinema_riser_tension.wav", _t("pre_contact_hold") - 0.15, gain=0.44, rate=1.18, hp=90.0, lp=3200.0, dur=0.65, fade_in=0.06, fade_out=0.04, reverb=0.10)

    # Shot 1C (f=222): VIOLENT DEAD-CENTER HEAD-ON SLAM + molten spark burst + dense lead-core crushing!
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.94, "bp": (140.0, 5600.0), "sub_hz": 48.0, "sub_gain": 0.62},
        {"name": "cinema_sub_drop.wav", "offset_ms": 4.0, "gain": 0.86, "rate": 0.95, "lp": 240.0, "dur": 1.10},
        {"name": "metal_tear_rupture.wav", "offset_ms": 18.0, "gain": 0.72, "rate": 0.92, "hp": 260.0, "dur": 0.95, "pan": -0.14},
        {"name": "electric_spark_zap.wav", "offset_ms": 10.0, "gain": 0.52, "rate": 1.18, "bp": (1200.0, 6800.0), "dur": 0.42, "pan": 0.18},
    ], _t("impact_slam"), master_gain=0.96, pan=0.0, reverb=0.16)

    # Sustained plastic lead-core compression & copper-jacket petal peeling (f=270..460)
    place_layered(buf, [
        {"name": "car_crash_crunch.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 0.72, "bp": (140.0, 2600.0), "dur": 1.85, "fade_in": 0.14, "fade_out": 0.28},
        {"name": "metal_scrape_slide.wav", "offset_ms": 95.0, "gain": 0.40, "rate": 0.84, "bp": (320.0, 3800.0), "dur": 1.55, "fade_in": 0.12, "fade_out": 0.26, "pan": 0.12},
    ], _t("impact_slam") + 0.55, master_gain=0.72, pan=0.0, reverb=0.14)

    # Beat 2: CNC macro cutaway opens (f=564) + surging pressure compression riser leading into 300ms silence!
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.44, "rate": 1.14, "bp": (240.0, 3400.0), "dur": 0.65, "fade_out": 0.08},
        {"name": "metal_scrape_slide.wav", "offset_ms": 20.0, "gain": 0.32, "rate": 1.24, "bp": (380.0, 4400.0), "dur": 0.52, "fade_out": 0.08},
    ], _t("cutaway_open_start"), master_gain=0.68, pan=0.0, reverb=0.10)

    riser_dur = max(0.35, (_t("bgm_silence_start") - 0.025) - _t("pressure_peak"))
    place_layered(buf, [
        {"name": "cinema_riser_tension.wav", "offset_ms": 0.0, "gain": 0.48, "rate": 0.96, "hp": 80.0, "lp": 2800.0, "dur": riser_dur, "fade_in": 0.14, "fade_out": 0.02},
        {"name": "ship_hull_groan.wav", "offset_ms": 60.0, "gain": 0.36, "rate": 0.88, "bp": (90.0, 1200.0), "dur": max(0.25, riser_dur - 0.08), "fade_in": 0.12, "fade_out": 0.02},
    ], _t("pressure_peak"), master_gain=0.72, pan=0.0, reverb=0.14)

    # Cold-Weld Lock (f=834, exact moment after 300ms silence): crystalline metallic bond lock + solid sub-thump!
    place_layered(buf, [
        {"name": "railgun_em_discharge.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.12, "bp": (280.0, 5600.0), "dur": 0.58, "fade_out": 0.14},
        {"name": "metal_latch_snap.wav", "offset_ms": 6.0, "gain": 0.62, "rate": 0.90, "hp": 220.0, "dur": 0.32},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.06, "lp": 200.0, "dur": 0.75},
    ], _t("weld_lock"), master_gain=0.88, pan=0.0, reverb=0.16)

    # Beat 3: Cutaway seals shut (f=846) -> gravity drop air-fall (f=978) -> heavy fused-lead lump hits steel tray!
    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.32, "rate": 1.10, "bp": (300.0, 3600.0), "dur": 0.50, "fade_out": 0.06},
        {"name": "metal_latch_snap.wav", "offset_ms": 340.0, "gain": 0.42, "rate": 0.96, "hp": 240.0, "dur": 0.25},
    ], _t("cutaway_close_start"), master_gain=0.62, pan=0.0, reverb=0.10)

    place_foley(buf, "cinema_whoosh_fast.wav", _t("drop_release"), gain=0.38, rate=0.74, bp=(140.0, 1800.0), dur=0.95, fade_in=0.10, fade_out=0.16, reverb=0.10)

    # Heavy dead-lead thud + brushed-steel chronograph tray ring (f=1058) + damped bounces (f=1084, f=1102)
    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 0.88, "bp": (120.0, 4800.0), "sub_hz": 58.0, "sub_gain": 0.44},
        {"name": "body_impact_thud.wav", "offset_ms": 2.0, "gain": 0.64, "rate": 0.84, "lp": 520.0, "dur": 0.36},
        {"name": "brass_casing_drop.wav", "offset_ms": 14.0, "gain": 0.38, "rate": 0.82, "hp": 720.0, "dur": 0.42, "pan": 0.08},
    ], _t("tray_impact"), master_gain=0.92, pan=0.0, reverb=0.14)

    place_foley(buf, "metal_clank_heavy.wav", _t("tray_bounce_2"), gain=0.46, rate=0.96, bp=(180.0, 4200.0), dur=0.28, fade_out=0.08, reverb=0.12)
    place_foley(buf, "brass_casing_drop.wav", _t("tray_settle"), gain=0.26, rate=0.88, bp=(420.0, 3800.0), dur=0.24, fade_out=0.08, reverb=0.10)

    # Guarantee exact 300 ms TRUE DIGITAL SILENCE window (f=816..834) right before the cold-weld lock!
    s0 = int(round(_t("bgm_silence_start") * SR))
    s1 = int(round(_t("bgm_resume") * SR))
    fade = int(round(0.014 * SR))
    buf[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    buf[s0:s1] = 0.0

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Two Bullets Collide -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
