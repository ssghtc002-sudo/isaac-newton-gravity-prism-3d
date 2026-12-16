"""gen_sfx.py — Real Studio CC0 Foley for S2-18 Bomb Disposal Suit (`studio_sfx_engine`, ZERO synth, <= 210 lines)."""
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

import eod_contract as C  # noqa: E402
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

    # Ambient desert proving pad wind bed (fading into muffled suit-interior cavity rumble during Beat 3B X-ray)
    t_xr0, t_xr1 = _t("xray_reveal_start"), _t("xray_fade_out")
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_xr0 + 0.15, gain=0.018, lo=110.0, hi=880.0, fade_s=0.30, rate=0.74)
    place_bed(buf, "underwater_rumble.wav", t_xr0, t_xr1, gain=0.028, lo=36.0, hi=170.0, fade_s=0.22, rate=0.82)
    place_bed(buf, "wind_rush_freefall.wav", t_xr1 - 0.10, C.DURATION_S, gain=0.018, lo=110.0, hi=880.0, fade_s=0.25, rate=0.76)

    # Beat 1A: 80-lb ballistic webbing cinch + heavy metal buckle snap + 28mm blast helmet visor detent lock
    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 1.18, "bp": (380.0, 3200.0), "dur": 0.36},
        {"name": "metal_latch_snap.wav", "offset_ms": 16.0, "gain": 1.08, "rate": 1.10, "hp": 260.0},
        {"name": "metal_clank_heavy.wav", "offset_ms": 24.0, "gain": 0.88, "rate": 1.14, "hp": 160.0, "dur": 0.40},
    ], _t("strap_buckle_clink"), master_gain=0.96, pan=-0.12, reverb=0.10)

    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 0.94, "sub_hz": 58.0, "sub_gain": 0.38, "dur": 0.38},
        {"name": "metal_latch_snap.wav", "offset_ms": 8.0, "gain": 1.10, "rate": 1.04, "hp": 280.0},
        {"name": "pneumatic_release.wav", "offset_ms": 14.0, "gain": 0.44, "rate": 1.34, "bp": (720.0, 5200.0), "dur": 0.24},
    ], _t("visor_latch_lock"), master_gain=0.98, pan=0.08, reverb=0.10)

    # Beat 1C: Seismic C4 detonation crack + chest concussion + deep boom + shrapnel tear & dirt fallout
    place_layered(buf, [
        {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 1.04, "hp": 80.0, "dur": 1.10},
        {"name": "explosion_concussion.wav", "offset_ms": 4.0, "gain": 1.16, "rate": 0.94, "sub_hz": 40.0, "sub_gain": 0.88, "dur": 1.65},
        {"name": "explosion_deep_boom.wav", "offset_ms": 10.0, "gain": 1.12, "rate": 0.90, "lp": 520.0, "dur": 2.35},
        {"name": "metal_tear_rupture.wav", "offset_ms": 16.0, "gain": 0.62, "rate": 1.16, "hp": 900.0, "dur": 0.48, "pan": -0.14},
        {"name": "debris_fall_dirt.wav", "offset_ms": 95.0, "gain": 0.66, "rate": 1.00, "dur": 1.45, "pan": 0.16},
    ], _t("blast_detonation"), master_gain=1.10, pan=0.0, reverb=0.18)

    # Blistering thermal flash sweeping across Nomex weave (tightened vocal-safe fire wash & crisp crackle)
    place_layered(buf, [
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 1.02, "rate": 0.94, "dur": 1.45, "fade_out": 0.24},
        {"name": "flamethrower_roar.wav", "offset_ms": 30.0, "gain": 0.76, "rate": 0.98, "bp": (120.0, 2600.0), "dur": 1.55, "fade_in": 0.06, "fade_out": 0.26},
        {"name": "fire_crackle_loop.wav", "offset_ms": 70.0, "gain": 0.68, "rate": 1.08, "hp": 950.0, "dur": 1.65, "fade_in": 0.05, "fade_out": 0.24},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 18.0, "gain": 0.58, "rate": 1.06, "bp": (240.0, 2600.0), "dur": 1.10, "pan": -0.18},
    ], _t("nomex_flash_block"), master_gain=0.92, pan=0.0, reverb=0.14)

    place_foley(buf, "fire_whoosh_ignite.wav", _t("thermal_flash_peak") - 0.06, gain=0.62, pan=-0.10, rate=1.12, hp=220.0, dur=0.78, fade_in=0.04, fade_out=0.20, reverb=0.12)

    # Beat 2A: Nomex cutaway peel -> supersonic shrapnel whizz + taut Kevlar aramid fiber catch
    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.60, "rate": 1.26, "bp": (280.0, 3800.0), "dur": 0.38},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 16.0, "gain": 0.68, "rate": 1.18, "bp": (420.0, 4400.0), "dur": 0.44},
    ], _t("kevlar_cutaway_open"), master_gain=0.84, pan=0.0, reverb=0.08)

    for dt_s, pan_v, g_v, r_v in ((0.00, -0.22, 1.04, 1.00), (0.14, 0.18, 0.92, 1.08), (0.31, -0.12, 0.84, 0.95), (0.52, 0.22, 0.76, 1.14)):
        place_layered(buf, [
            {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.86, "rate": r_v * 1.08, "hp": 620.0, "dur": 0.24},
            {"name": "punch_hit_heavy.wav", "offset_ms": 12.0, "gain": 0.96, "rate": r_v * 0.94, "sub_hz": 52.0, "sub_gain": 0.48, "dur": 0.30},
            {"name": "cable_snap_whip.wav", "offset_ms": 14.0, "gain": 0.64, "rate": r_v * 1.18, "hp": 850.0, "dur": 0.22},
            {"name": "fabric_whip_flapping.wav", "offset_ms": 18.0, "gain": 0.70, "rate": r_v * 1.24, "bp": (420.0, 5600.0), "dur": 0.28},
        ], _t("kevlar_shrapnel_catch") + dt_s, master_gain=g_v, pan=pan_v, reverb=0.10)

    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.52, "rate": 1.24, "dur": 0.28},
        {"name": "metal_latch_snap.wav", "offset_ms": 38.0, "gain": 0.72, "rate": 1.14, "hp": 340.0},
    ], _t("kevlar_cutaway_close"), master_gain=0.80, pan=0.0, reverb=0.08)

    # Beat 2B: Polycarbonate visor ricochet + angled Boron-Carbide ceramic chest plate clang, tile crack & sparks
    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.80, "rate": 1.18, "hp": 680.0, "dur": 0.20},
        {"name": "glass_crack_impact.wav", "offset_ms": 10.0, "gain": 1.04, "rate": 1.08, "hp": 360.0, "dur": 0.58},
        {"name": "bullet_ricochet.wav", "offset_ms": 14.0, "gain": 1.10, "rate": 1.16, "hp": 460.0},
        {"name": "metal_impact_clang.wav", "offset_ms": 12.0, "gain": 0.76, "rate": 1.34, "hp": 860.0, "dur": 0.46},
    ], _t("visor_shard_ricochet"), master_gain=1.04, pan=-0.18, reverb=0.12)

    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.16, "rate": 0.96, "sub_hz": 56.0, "sub_gain": 0.46},
        {"name": "concrete_crush.wav", "offset_ms": 4.0, "gain": 0.86, "rate": 1.38, "hp": 520.0, "dur": 0.38},
        {"name": "bullet_ricochet.wav", "offset_ms": 8.0, "gain": 1.08, "rate": 0.92, "hp": 380.0},
        {"name": "debris_fall_dirt.wav", "offset_ms": 34.0, "gain": 0.58, "rate": 1.14, "dur": 0.55},
    ], _t("chest_plate_deflect"), master_gain=1.08, pan=0.18, reverb=0.14)

    # Beat 3A: Hidden-threat tension riser ending cleanly before 300ms exact digital BGM silence
    riser_dur = max(0.8, _t("bgm_silence_start") - _t("hidden_threat_swell") - 0.05)
    place_foley(buf, "cinema_riser_tension.wav", _t("hidden_threat_swell"), gain=0.42, rate=0.96, bp=(90.0, 2200.0), dur=riser_dur, fade_in=0.18, fade_out=0.14, reverb=0.12)

    # Beat 3B CLIMAX: Supersonic overpressure shockwave slam right at bgm_resume (LP sculpted for VO intelligibility!)
    place_layered(buf, [
        {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 1.16, "rate": 0.84, "sub_hz": 38.0, "sub_gain": 0.90, "dur": 1.40},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 1.06, "rate": 0.88, "lp": 220.0, "dur": 1.45},
        {"name": "explosion_deep_boom.wav", "offset_ms": 8.0, "gain": 0.98, "rate": 0.82, "lp": 360.0, "dur": 1.65},
        {"name": "body_impact_thud.wav", "offset_ms": 14.0, "gain": 0.90, "rate": 0.86, "lp": 480.0, "dur": 0.60},
    ], _t("pressure_wave_hit"), master_gain=1.10, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 0.82, "lp": 190.0, "dur": 1.05},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 8.0, "gain": 0.66, "rate": 0.80, "lp": 780.0, "dur": 0.72},
        {"name": "body_impact_thud.wav", "offset_ms": 12.0, "gain": 0.68, "rate": 0.78, "lp": 320.0, "dur": 0.48},
    ], _t("pressure_wave_pass"), master_gain=0.90, pan=0.0, reverb=0.14)

    # Internal visceral lung barotrauma double-squeeze + tympanic eardrum rupture pop & crisp high tinnitus ring
    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 1.04, "rate": 0.74, "lp": 240.0, "sub_hz": 44.0, "sub_gain": 0.66},
        {"name": "cinema_sub_drop.wav", "offset_ms": 10.0, "gain": 0.84, "rate": 0.80, "lp": 180.0, "dur": 0.98},
        {"name": "body_impact_thud.wav", "offset_ms": 340.0, "gain": 0.80, "rate": 0.70, "lp": 220.0, "dur": 0.48},
        {"name": "punch_hit_heavy.wav", "offset_ms": 8.0, "gain": 0.62, "rate": 0.72, "lp": 280.0, "dur": 0.40},
    ], _t("lung_squeeze_peak"), master_gain=1.00, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.74, "rate": 1.48, "bp": (320.0, 1800.0), "dur": 0.14},
        {"name": "ear_ring_tinnitus.wav", "offset_ms": 14.0, "gain": 0.56, "rate": 1.00, "bp": (2600.0, 6400.0), "dur": 1.15, "fade_in": 0.025, "fade_out": 0.32},
    ], _t("eardrum_rupture_ring"), master_gain=0.86, pan=0.0, reverb=0.10)

    # Beat 4: Tracked EOD UGV electric servo actuator + hydraulic hiss + rubber tread gravel roll at safe standoff
    robot_dur = max(2.2, C.DURATION_S - _t("robot_servo_roll") - 0.08)
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.06, "bp": (200.0, 3800.0), "dur": robot_dur, "fade_in": 0.10, "fade_out": 0.28},
        {"name": "hydraulic_hiss.wav", "offset_ms": 180.0, "gain": 0.34, "rate": 1.12, "bp": (520.0, 4400.0), "dur": min(1.3, robot_dur * 0.55), "fade_in": 0.08, "fade_out": 0.22},
        {"name": "debris_fall_dirt.wav", "offset_ms": 40.0, "gain": 0.44, "rate": 0.78, "bp": (110.0, 880.0), "dur": min(2.2, robot_dur), "fade_in": 0.12, "fade_out": 0.30},
    ], _t("robot_servo_roll"), master_gain=0.80, pan=0.12, reverb=0.12)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley S2-18 EOD Suit V3 -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
