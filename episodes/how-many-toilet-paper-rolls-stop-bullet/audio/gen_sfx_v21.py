"""gen_sfx_v21.py — S3-11 V21 100% Real CC0 Studio Foley (`studio_sfx_engine`, 0 synth violations, <= 340 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_voice_v21 as V  # noqa: E402
from studio_audio_dsp import mix_into_buffer  # noqa: E402
from studio_sfx_engine import (  # noqa: E402
    SR,
    load_foley,
    place_bed,
    place_foley,
    place_layered,
    set_episode_samples_dir,
)

SFX_WAV = AUDIO_DIR / "output" / "sfx_v21_stem.wav"


def _t(ev_key: str) -> float:
    return float(V.EV_V21[ev_key]) / float(V.FPS)


def _place_reversed_foley(
    buf: np.ndarray,
    name: str,
    t_s: float,
    gain: float = 0.70,
    rate: float = 1.0,
    bp: tuple[float, float] | None = None,
    hp: float | None = None,
    lp: float | None = None,
    dur: float | None = None,
    fade_in: float = 0.008,
    fade_out: float = 0.015,
) -> None:
    """Place a time-reversed real recorded Foley sample (tape rewind / vinyl zip, zero synthesis)."""
    sig = load_foley(name, rate=rate, hp=hp, lp=lp, bp=bp, dur=dur, fade_in=fade_out, fade_out=fade_in)
    rev = sig[::-1].copy()
    mix_into_buffer(buf, rev, int(round(t_s * SR)), gain=gain)


def _enforce_sfx_silence_window(buf: np.ndarray) -> None:
    """Drop SFX strictly to 0.00000 across the exact 300ms silence pause (16.75..17.05s / f1005..1023)."""
    n_tot = len(buf)
    s0 = max(0, min(n_tot, int(round(_t("bgm_silence_start") * SR))))
    s1 = max(s0, min(n_tot, int(round(_t("bgm_resume") * SR))))
    fade = int(round(0.014 * SR))
    if s0 > fade:
        buf[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    buf[s0:s1] = 0.0


def _write_sfx_wav(buf: np.ndarray, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_fi = int(round(0.001 * SR))  # Preserve 0ms opening gunshot transient!
    n_fo = int(round(0.120 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    _enforce_sfx_silence_window(buf)
    buf = np.tanh(buf * 1.16).astype(np.float32)
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.94:
        buf = buf * (0.94 / pk)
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
    n_tot = int(round(V.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    # Subtle tiled-bathroom room tone split cleanly around 16.75..17.05s silence & 20.80..21.15s comedic pause
    place_bed(buf, "wind_rush_freefall.wav", 0.0, _t("bgm_silence_start") - 0.02, gain=0.007, lo=110.0, hi=720.0, fade_s=0.14, rate=0.62)
    place_bed(buf, "wind_rush_freefall.wav", _t("bgm_resume") + 0.02, _t("record_scratch") - 0.03, gain=0.007, lo=110.0, hi=720.0, fade_s=0.10, rate=0.62)
    place_bed(buf, "wind_rush_freefall.wav", 21.16, V.DURATION_S - 0.04, gain=0.006, lo=110.0, hi=680.0, fade_s=0.10, rate=0.62)

    # 1. SHOT 1 HOOK (0.00..0.45s SPEECH-FREE!): 0ms .50 AE Deagle + door splinter + brass (f14) + bullet-cam (f18)
    place_foley(buf, "gun_click_sear.wav", 0.002, gain=0.72, rate=1.10, pan=-0.16, reverb=0.08, fade_in=0.0003)
    place_layered(buf, [
        {"name": "gunshot_deagle_50ae_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.00, "sub_hz": 44.0, "sub_gain": 0.72, "fade_in": 0.0003, "pan": -0.06},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.58, "rate": 1.06, "lp": 380.0, "dur": 0.32, "fade_in": 0.001, "pan": -0.04},
        {"name": "wood_creak_snap.wav", "offset_ms": 14.0, "gain": 0.88, "rate": 1.18, "bp": (220.0, 4800.0), "dur": 0.28, "fade_in": 0.001, "pan": -0.18},
        {"name": "gun_cock_slide.wav", "offset_ms": 26.0, "gain": 0.66, "rate": 1.18, "hp": 260.0, "dur": 0.20, "fade_in": 0.001, "pan": -0.18},
    ], _t("shot1_fire"), master_gain=0.96, reverb=0.18)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_1"), gain=0.66, rate=1.10, hp=500.0, dur=0.24, pan=-0.28, reverb=0.16, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", _t("bullet_cam_1"), gain=0.82, rate=1.02, dur=0.52, pan=0.06, reverb=0.12, fade_in=0.001)

    # 2. CRAZY EYE-POP COMIC-REALISTIC SOUND (1.37..1.70s / f82..102)
    place_foley(buf, "spring_release.wav", _t("eye_pop_start"), gain=0.72, rate=1.68, hp=420.0, dur=0.24, pan=0.08, reverb=0.08, fade_in=0.001)
    place_foley(buf, "cinema_whoosh_fast.wav", _t("eye_pop_snapback") - 0.06, gain=0.58, rate=1.85, bp=(360.0, 5200.0), dur=0.16, pan=-0.10, reverb=0.08)

    # 3. WALL ROLL YANK & PANIC THROW (1.80..2.45s / f108..148)
    place_layered(buf, [
        {"name": "paper_shred_pop_0ms.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.14, "bp": (260.0, 5200.0), "dur": 0.16, "pan": -0.22},
        {"name": "metal_latch_snap.wav", "offset_ms": 28.0, "gain": 0.42, "rate": 1.44, "hp": 680.0, "dur": 0.12, "pan": -0.20},
    ], _t("wall_roll_yank"), master_gain=0.82, reverb=0.12)
    place_foley(buf, "fabric_whip_flapping.wav", 2.16, gain=0.62, rate=1.52, hp=380.0, dur=0.34, pan=0.14, reverb=0.10)

    # 4. SINGLE 2-PLY ROLL SHRED BURST (2.80..2.87s / f168..172)
    place_layered(buf, [
        {"name": "paper_shred_pop_0ms.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.96, "fade_in": 0.0005, "pan": -0.12},
        {"name": "paper_shred_pop_0ms.wav", "offset_ms": 42.0, "gain": 0.78, "rate": 1.18, "fade_in": 0.0005, "pan": 0.14},
        {"name": "airbag_pop_deploy.wav", "offset_ms": 10.0, "gain": 0.48, "rate": 1.24, "bp": (220.0, 4600.0), "dur": 0.28, "pan": 0.05},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 16.0, "gain": 0.44, "rate": 1.48, "hp": 420.0, "dur": 0.34, "pan": 0.10},
    ], _t("single_roll_hit"), master_gain=0.84, reverb=0.12)

    # 5. CLEAN HEAD PASS + SUPERSONIC AIR-BLAST (3.67..4.20s / f220..252)
    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.80, "rate": 1.08, "hp": 280.0, "dur": 0.44, "pan": -0.12},
        {"name": "punch_hit_heavy.wav", "offset_ms": 14.0, "gain": 0.84, "rate": 0.92, "sub_hz": 48.0, "sub_gain": 0.50, "dur": 0.26},
        {"name": "pneumatic_release.wav", "offset_ms": 235.0, "gain": 0.68, "rate": 1.22, "bp": (280.0, 5200.0), "dur": 0.34, "pan": 0.18},
        {"name": "bullet_cam_whoosh_0ms.wav", "offset_ms": 260.0, "gain": 0.54, "rate": 1.32, "dur": 0.26, "pan": 0.20},
    ], _t("head_entry"), master_gain=0.84, reverb=0.12)

    # 6. TIME REWIND (5.60..7.20s / f336..432): Reversed whoosh + crisp heal chime (f366) + slide cock (f430)
    _place_reversed_foley(buf, "cinema_whoosh_fast.wav", _t("rewind_start"), gain=0.72, rate=1.24, bp=(260.0, 5200.0), dur=0.68)
    _place_reversed_foley(buf, "cinema_whoosh_fast.wav", 6.38, gain=0.56, rate=1.42, bp=(320.0, 5400.0), dur=0.52)
    place_foley(buf, "sonar_ping.wav", _t("rewind_heal"), gain=0.48, rate=1.92, hp=1100.0, dur=0.42, pan=0.08, reverb=0.16)
    place_foley(buf, "gun_cock_slide.wav", _t("rewind_gun_cock"), gain=0.76, rate=1.14, hp=240.0, dur=0.22, pan=-0.16, reverb=0.10)

    # 7. BULK BOX CARDBOARD RIP (f448 / 7.47s) + 4 RAPID ZERO-GAP STACK SLAMS (f480, 512, 545, 580)
    place_layered(buf, [
        {"name": "paper_shred_pop_0ms.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 0.88, "dur": 0.22, "pan": -0.14},
        {"name": "wood_creak_snap.wav", "offset_ms": 16.0, "gain": 0.78, "rate": 1.08, "bp": (200.0, 4400.0), "dur": 0.30, "pan": 0.12},
        {"name": "paper_shred_pop_0ms.wav", "offset_ms": 140.0, "gain": 0.62, "rate": 1.12, "dur": 0.16, "pan": 0.16},
    ], _t("box_rip_start"), master_gain=0.86, reverb=0.12)

    for si, ev_k in enumerate(("stack_slam_1", "stack_slam_2", "stack_slam_3", "stack_slam_4")):
        pan_s = -0.24 + 0.16 * si
        rate_s = 0.95 + 0.07 * si
        place_layered(buf, [
            {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.86, "rate": rate_s, "sub_hz": 48.0 + si * 3.0, "sub_gain": 0.46, "dur": 0.22},
            {"name": "wood_creak_snap.wav", "offset_ms": 6.0, "gain": 0.54, "rate": 1.10 + 0.05 * si, "bp": (200.0, 3800.0), "dur": 0.18},
            {"name": "paper_shred_pop_0ms.wav", "offset_ms": 12.0, "gain": 0.56, "rate": 1.08 + 0.04 * si, "dur": 0.12},
            {"name": "metal_latch_snap.wav", "offset_ms": 20.0, "gain": 0.42, "rate": 1.28 + 0.07 * si, "hp": 640.0, "dur": 0.10},
        ], _t(ev_k), master_gain=0.84, pan=pan_s, reverb=0.10)
    place_foley(buf, "metal_latch_snap.wav", _t("stack_build_end") - 0.04, gain=0.46, rate=1.32, hp=600.0, dur=0.12, reverb=0.10)

    # 8. SHOT 2 DOORWAY .50 AE DEAGLE REFIRE (10.17s / f610)
    place_foley(buf, "gun_click_sear.wav", _t("shot2_fire") - 0.025, gain=0.72, rate=1.08, pan=0.18, reverb=0.06, fade_in=0.0004)
    place_layered(buf, [
        {"name": "gunshot_deagle_50ae_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 0.98, "sub_hz": 44.0, "sub_gain": 0.72, "fade_in": 0.0003, "pan": 0.08},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.60, "rate": 1.04, "lp": 380.0, "dur": 0.30, "fade_in": 0.001, "pan": 0.05},
        {"name": "gun_cock_slide.wav", "offset_ms": 26.0, "gain": 0.68, "rate": 1.20, "hp": 260.0, "dur": 0.18, "fade_in": 0.001, "pan": 0.16},
        {"name": "brass_casing_drop.wav", "offset_ms": 205.0, "gain": 0.56, "rate": 1.12, "hp": 500.0, "dur": 0.20, "fade_in": 0.001, "pan": 0.28},
    ], _t("shot2_fire"), master_gain=0.96, reverb=0.16)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", _t("shot2_fire") + 0.18, gain=0.66, rate=1.06, dur=0.42, pan=-0.08, reverb=0.10)

    # 9. X-RAY SCAN HUM + 2-PLY AIR (f696) + 1-PLY PULP (f812) + CUTAWAY TEARDOWN & TENSION (f876..1002)
    place_foley(buf, "sonar_ping.wav", _t("xray_start"), gain=0.22, rate=1.95, hp=1300.0, dur=0.30, reverb=0.10)
    place_bed(buf, "machinery_servo.wav", _t("xray_start") + 0.02, _t("cutaway_start"), gain=0.055, lo=150.0, hi=1250.0, fade_s=0.18, rate=0.78)
    place_foley(buf, "pneumatic_release.wav", _t("hl_2ply_air"), gain=0.36, rate=1.22, bp=(380.0, 4600.0), dur=0.34, pan=-0.12, reverb=0.08)

    place_layered(buf, [
        {"name": "concrete_crush.wav", "offset_ms": 0.0, "gain": 0.32, "rate": 0.90, "bp": (160.0, 2200.0), "dur": 1.20, "pan": -0.06},
        {"name": "paper_shred_pop_0ms.wav", "offset_ms": 40.0, "gain": 0.36, "rate": 1.04, "bp": (260.0, 3400.0), "dur": 0.14, "pan": 0.10},
    ], _t("hl_1ply_pulp"), master_gain=0.72, reverb=0.10)

    # Decelerating roll-by-roll choke micro-pops (f876..996) + rising tension cutting strictly at 16.70s
    roll_pops = (14.62, 14.78, 14.95, 15.13, 15.32, 15.53, 15.76, 16.00, 16.27, 16.56)
    for ri, tp in enumerate(roll_pops):
        pan_r = -0.14 if (ri % 2 == 0) else 0.14
        place_foley(buf, "paper_shred_pop_0ms.wav", tp, gain=0.34 - 0.012 * ri, rate=1.16 - 0.03 * ri, bp=(220.0, 3200.0), dur=0.09, pan=pan_r, fade_in=0.0005)
    place_foley(buf, "concrete_crush.wav", _t("cutaway_start") + 0.10, gain=0.26, rate=0.82, bp=(150.0, 1900.0), dur=1.94, fade_out=0.04, reverb=0.10)
    place_foley(buf, "cinema_riser_tension.wav", _t("tension_rise_start"), gain=0.46, rate=1.02, bp=(140.0, 3600.0), dur=1.96, fade_out=0.03, reverb=0.10)

    # 10. EXACT 300ms HARD SILENCE (16.75..17.05s / f1005..1023) -> HEARTBEAT + BULLET STOP + SMOKE HISS
    dub_ms = max(110.0, (_t("heartbeat_dub") - _t("heartbeat_lub")) * 1000.0)
    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.62, "lp": 150.0, "dur": 0.14, "sub_hz": 44.0, "sub_gain": 0.58, "fade_in": 0.002},
        {"name": "body_impact_thud.wav", "offset_ms": dub_ms, "gain": 0.80, "rate": 0.72, "lp": 170.0, "dur": 0.13, "sub_hz": 50.0, "sub_gain": 0.44, "fade_in": 0.002},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.48, "rate": 0.78, "lp": 125.0, "dur": 0.28, "fade_in": 0.004},
    ], _t("heartbeat_lub"), master_gain=0.96, reverb=0.08)

    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.80, "sub_hz": 42.0, "sub_gain": 0.64, "dur": 0.28},
        {"name": "body_impact_thud.wav", "offset_ms": 8.0, "gain": 0.74, "rate": 0.74, "lp": 280.0, "dur": 0.22},
        {"name": "metal_latch_snap.wav", "offset_ms": 12.0, "gain": 0.46, "rate": 1.38, "hp": 560.0, "dur": 0.14},
        {"name": "sonar_ping.wav", "offset_ms": 14.0, "gain": 0.34, "rate": 1.84, "hp": 1150.0, "dur": 0.48},
    ], _t("bullet_dead_stop"), master_gain=0.92, reverb=0.14)
    place_foley(buf, "smoke_hiss_vent.wav", _t("barrel_smoke") - 0.04, gain=0.42, rate=1.10, bp=(600.0, 5600.0), dur=0.68, pan=0.14, reverb=0.14)

    # 11. COMEDIC RECORD SCRATCH (20.80s / f1248) + EMPTY HOLLOW CARDBOARD TUBE CLACK-CLACK (20.86s & 21.00s) + SPIN!
    place_foley(buf, "wood_creak_snap.wav", _t("empty_tube_tap1"), gain=0.46, rate=1.56, bp=(480.0, 4600.0), dur=0.065, pan=0.14, reverb=0.14, fade_in=0.0005, fade_out=0.010)
    _place_reversed_foley(buf, "metal_scrape_slide.wav", _t("record_scratch"), gain=0.84, rate=2.90, bp=(950.0, 6200.0), dur=0.058, fade_in=0.002, fade_out=0.006)
    place_foley(buf, "cable_snap_whip.wav", _t("record_scratch") + 0.006, gain=0.62, rate=2.25, hp=1400.0, dur=0.048, pan=-0.10, fade_in=0.001, fade_out=0.008)

    place_foley(buf, "wood_creak_snap.wav", 20.860, gain=0.98, rate=1.48, bp=(420.0, 4400.0), dur=0.088, pan=0.16, reverb=0.18, fade_in=0.0005, fade_out=0.012)
    place_foley(buf, "wood_creak_snap.wav", 21.000, gain=0.94, rate=1.62, bp=(450.0, 4600.0), dur=0.086, pan=0.20, reverb=0.18, fade_in=0.0005, fade_out=0.012)
    place_foley(buf, "metal_latch_snap.wav", 21.050, gain=0.78, rate=1.34, hp=560.0, dur=0.13, pan=0.22, reverb=0.14, fade_in=0.0005, fade_out=0.016)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx_v21] V21 100% Real-Foley Bathroom Action/Comedy -> {out_wav.name} ({V.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
