"""gen_sfx.py — S3-15 V1 100% Real CC0 Studio Foley (`studio_sfx_engine`, 0 synth violations, <= 340 lines)."""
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

import gen_voice as V  # noqa: E402
from studio_sfx_engine import (  # noqa: E402
    SR,
    place_bed,
    place_foley,
    place_layered,
    set_episode_samples_dir,
)
from studio_v4_audio_punch import (  # noqa: E402
    apply_room_acoustic_reverb,
    enforce_climax_silence_drop,
    layer_climax_ending_foley,
)

SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _t(ev_key: str, default_f: int) -> float:
    return float(V.EV.get(ev_key, default_f)) / float(V.FPS)


def _enforce_pre_explode_breath(buf: np.ndarray) -> None:
    """Drop SFX cleanly to 0.00000 across the pre-shatter breath right before f1056 ball explode."""
    n_tot = len(buf)
    s0 = max(0, min(n_tot, int(round(_t("bgm_silence_start", 1044) * SR))))
    s_hit = max(s0, min(n_tot, int(round((_t("ball_explode", 1056) - 0.006) * SR))))
    fade = int(round(0.014 * SR))
    if s0 > fade:
        buf[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    buf[s0:s_hit] = 0.0


def _write_sfx_wav(buf: np.ndarray, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_fi = int(round(0.0008 * SR))  # Preserve 0ms opening 9mm Glock transient!
    n_fo = int(round(0.140 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    _enforce_pre_explode_breath(buf)
    buf = np.tanh(buf * 1.15).astype(np.float32)
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.94:
        buf = buf * (0.94 / pk)
    _enforce_pre_explode_breath(buf)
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

    t_sil0 = _t("bgm_silence_start", 1044)  # 17.4000s
    t_res = _t("bgm_resume", 1062)          # 17.7000s

    # Subtle bowling alley hall room tone split cleanly around exact 300ms silence
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_sil0 - 0.02, gain=0.005, lo=85.0, hi=520.0, fade_s=0.14, rate=0.58)
    place_bed(buf, "wind_rush_freefall.wav", t_res + 0.04, V.DURATION_S - 0.08, gain=0.005, lo=85.0, hi=500.0, fade_s=0.14, rate=0.58)

    # 1. SHOT 1 HOOK (f2 / 0.00s, 0ms attack, SPEECH-FREE 0.00..0.46s!): GOYAL S MO Glock 9mm + slide + brass
    place_foley(buf, "gun_click_sear.wav", 0.000, gain=0.66, rate=1.12, pan=-0.12, reverb=0.06, fade_in=0.0002)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.00, "sub_hz": 52.0, "sub_gain": 0.62, "fade_in": 0.0002, "pan": -0.05},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.44, "rate": 1.12, "lp": 340.0, "dur": 0.24, "fade_in": 0.0008, "pan": -0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.72, "rate": 1.20, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": -0.18},
    ], 0.002, master_gain=0.96, reverb=0.16)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_1", 16), gain=0.66, rate=1.12, hp=520.0, dur=0.22, pan=-0.26, reverb=0.16, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", 0.34, gain=0.56, rate=1.08, dur=0.40, pan=0.08, reverb=0.12, fade_in=0.001)

    # 2. HERO GRABS & HEFTS 15-LB BOWLING BALL (hero_brace=f90)
    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.54, "rate": 0.86, "lp": 420.0, "dur": 0.22, "pan": 0.06, "fade_in": 0.004},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 14.0, "gain": 0.34, "rate": 0.90, "bp": (160.0, 2200.0), "dur": 0.26, "pan": -0.06, "fade_in": 0.008},
    ], _t("hero_brace", 90), master_gain=0.72, reverb=0.10)

    # 3. 9MM CRACKS CURVED URETHANE SHELL (ball_hit_9mm=f264)
    place_layered(buf, [
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.94, "hp": 320.0, "dur": 0.32, "pan": -0.08, "fade_in": 0.0004},
        {"name": "concrete_crush.wav", "offset_ms": 6.0, "gain": 0.84, "rate": 1.15, "bp": (260.0, 4800.0), "dur": 0.26, "pan": 0.08, "fade_in": 0.0005},
        {"name": "punch_hit_heavy.wav", "offset_ms": 8.0, "gain": 0.88, "rate": 0.82, "lp": 480.0, "sub_hz": 48.0, "sub_gain": 0.52, "dur": 0.24, "pan": 0.0},
    ], _t("ball_hit_9mm", 264), master_gain=0.90, reverb=0.14)

    # 4. X-RAY #1: 9MM DRILLING & STOPPING DEAD IN DENSE RESIN CORE (xray1_start=f408 .. bullet9_stop=f528)
    t_x10, t_x1s = _t("xray1_start", 408), _t("bullet9_stop", 528)
    place_bed(buf, "smoke_hiss_vent.wav", t_x10, _t("xray1_end", 570), gain=0.045, lo=280.0, hi=2600.0, fade_s=0.16, rate=0.82)
    for k in range(5):
        tk = t_x10 + 0.14 + k * 0.34
        place_foley(buf, "concrete_crush.wav", tk, gain=0.30 - 0.02 * k, rate=1.10 - 0.06 * k, bp=(220.0, 3200.0), dur=0.16, pan=(-0.14 if k % 2 == 0 else 0.14), fade_in=0.002)
    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.74, "lp": 520.0, "sub_hz": 46.0, "sub_gain": 0.56, "dur": 0.24, "fade_in": 0.001},
        {"name": "wood_creak_snap.wav", "offset_ms": 8.0, "gain": 0.44, "rate": 0.88, "bp": (260.0, 2600.0), "dur": 0.22, "fade_in": 0.002},
    ], t_x1s, master_gain=0.86, reverb=0.12)

    # 5. SWAP PISTOL -> 5.56MM RIFLE (swap_rifle=f618, rifle_rack=f660)
    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 1.24, "bp": (200.0, 4200.0), "dur": 0.34, "pan": -0.16},
        {"name": "metal_clank_heavy.wav", "offset_ms": 55.0, "gain": 0.74, "rate": 1.08, "hp": 220.0, "dur": 0.24, "pan": 0.10},
        {"name": "metal_latch_snap.wav", "offset_ms": 110.0, "gain": 0.68, "rate": 1.12, "hp": 360.0, "dur": 0.18, "pan": 0.16},
    ], _t("swap_rifle", 618), master_gain=0.80, reverb=0.12)
    place_foley(buf, "gun_cock_slide.wav", _t("rifle_rack", 660), gain=0.74, rate=0.92, hp=240.0, dur=0.22, pan=0.12, reverb=0.12, fade_in=0.001)

    # 6. 5.56MM RIFLE BLAST + MACH BULLET-CAM (rifle_fire=f774, SPEECH-FREE GAP 12.66..13.48s!)
    t_rf = _t("rifle_fire", 774)
    place_foley(buf, "gun_click_sear.wav", t_rf - 0.020, gain=0.68, rate=1.08, pan=0.10, reverb=0.06, fade_in=0.0003)
    place_layered(buf, [
        {"name": "gunshot_rifle.wav", "offset_ms": 0.0, "gain": 1.28, "rate": 1.02, "sub_hz": 48.0, "sub_gain": 0.72, "fade_in": 0.0002, "pan": 0.04},
        {"name": "gunshot_heavy.wav", "offset_ms": 3.0, "gain": 0.72, "rate": 1.06, "lp": 2400.0, "dur": 0.32, "fade_in": 0.0005, "pan": -0.04},
        {"name": "metal_latch_snap.wav", "offset_ms": 24.0, "gain": 0.56, "rate": 1.28, "hp": 420.0, "dur": 0.14, "fade_in": 0.001, "pan": 0.20},
    ], t_rf, master_gain=0.96, reverb=0.18)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_2", 786), gain=0.58, rate=1.22, hp=600.0, dur=0.22, pan=0.28, reverb=0.14, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", _t("rifle_cam", 790), gain=0.76, rate=1.28, dur=0.52, pan=-0.06, reverb=0.10, fade_in=0.001)
    place_foley(buf, "bullet_whizz.wav", _t("rifle_cam", 790) + 0.55, gain=0.52, rate=1.32, bp=(320.0, 5200.0), dur=0.50, pan=0.10, reverb=0.10)

    # 7. X-RAY #2: RIGID RESIN CORE STRESS & BRITTLE FRACTURE RISER (xray2_start=f942 .. t_sil0=17.40s)
    place_layered(buf, [
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 1.18, "hp": 360.0, "dur": 0.28, "pan": -0.10},
        {"name": "wood_creak_snap.wav", "offset_ms": 40.0, "gain": 0.58, "rate": 1.14, "bp": (260.0, 3800.0), "dur": 0.36, "pan": 0.12},
    ], _t("rifle_impact", 960), master_gain=0.76, reverb=0.10)
    place_foley(buf, "glass_crack_impact.wav", _t("core_fracture", 1002), gain=0.74, rate=1.02, bp=(320.0, 4800.0), dur=0.34, pan=0.0, reverb=0.10)
    place_foley(buf, "cinema_riser_tension.wav", t_sil0 - 1.75, gain=0.46, rate=1.10, bp=(150.0, 3400.0), dur=1.70, fade_out=0.03, reverb=0.08)

    # 8. CLIMAX BALL EXPLODES CLEAN IN HALF (ball_explode=f1056 inside 300ms BGM silence) + SUB DROP (bgm_resume=f1062)
    place_layered(buf, [
        {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.06, "sub_hz": 44.0, "sub_gain": 0.74, "dur": 0.42, "fade_in": 0.0004},
        {"name": "glass_shatter_heavy.wav", "offset_ms": 4.0, "gain": 0.94, "rate": 0.92, "hp": 260.0, "dur": 0.54, "pan": -0.12, "fade_in": 0.0005},
        {"name": "concrete_crush.wav", "offset_ms": 12.0, "gain": 0.86, "rate": 0.98, "bp": (180.0, 4600.0), "dur": 0.48, "pan": 0.14, "fade_in": 0.0008},
    ], _t("ball_explode", 1056), master_gain=0.96, reverb=0.18)
    place_foley(buf, "cinema_sub_drop.wav", t_res, gain=0.88, rate=0.86, lp=180.0, dur=0.58, reverb=0.08, fade_in=0.003)
    place_foley(buf, "debris_fall_dirt.wav", _t("chunks_blast", 1068), gain=0.56, rate=1.16, bp=(260.0, 4800.0), dur=0.85, pan=0.08, reverb=0.16)

    # 9. BOTH CLEAVED HALVES LAND & ROLL DOWN LANE (halves_land=f1170 .. pins_hit=f1314)
    t_land, t_pins = _t("halves_land", 1170), _t("pins_hit", 1314)
    place_foley(buf, "body_impact_thud.wav", t_land, gain=0.68, rate=0.84, lp=440.0, sub_hz=50.0, sub_gain=0.42, dur=0.22, pan=-0.16, reverb=0.14)
    place_foley(buf, "body_impact_thud.wav", t_land + 0.045, gain=0.64, rate=0.88, lp=440.0, dur=0.22, pan=0.16, reverb=0.14)
    place_bed(buf, "metal_scrape_slide.wav", t_land + 0.06, t_pins - 0.04, gain=0.14, lo=70.0, hi=540.0, fade_s=0.16, rate=0.62)

    # 10. 7-10 SPLIT SIMULTANEOUS STRIKE (pins_hit=f1314) + SPARE CHIME (spare_glow=f1380)
    place_layered(buf, [
        {"name": "bottle_smash.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.82, "bp": (320.0, 4200.0), "dur": 0.42, "pan": -0.34, "fade_in": 0.0006},
        {"name": "wood_creak_snap.wav", "offset_ms": 6.0, "gain": 0.92, "rate": 1.18, "bp": (260.0, 4800.0), "dur": 0.38, "pan": 0.34, "fade_in": 0.0006},
        {"name": "punch_hit_heavy.wav", "offset_ms": 10.0, "gain": 0.78, "rate": 0.90, "lp": 560.0, "sub_hz": 54.0, "sub_gain": 0.44, "dur": 0.26, "pan": 0.0},
        {"name": "debris_fall_dirt.wav", "offset_ms": 70.0, "gain": 0.56, "rate": 1.06, "bp": (240.0, 3800.0), "dur": 0.72, "pan": 0.04},
    ], t_pins, master_gain=0.92, reverb=0.20)
    place_foley(buf, "metal_latch_snap.wav", _t("spare_glow", 1380), gain=0.38, rate=1.45, bp=(680.0, 5200.0), dur=0.14, pan=0.0, reverb=0.18)

    # 11. V4 Climax & Comedy-Ending Foley Punch + Bowling Alley Room Acoustics + Climax Silence Drop
    buf *= 0.86
    buf = layer_climax_ending_foley(buf, SR, "can-bowling-ball-stop-bullet", V.EV, V.DURATION_S)
    buf = apply_room_acoustic_reverb(buf, SR, room_type="bowling_alley", wet=0.14)
    _, buf = enforce_climax_silence_drop(None, buf, SR, drop_start_s=_t("ball_explode", 1056) - 0.286, drop_dur_s=0.280)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] S3-15 V4 100% Real-Foley + Bowling Alley Reverb + Climax Punch -> {out_wav.name} ({V.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
