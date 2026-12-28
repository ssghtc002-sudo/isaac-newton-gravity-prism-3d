"""gen_sfx.py — S3-15 V5 100% Real CC0 Cinema Foley, 3D Spatial Acoustics & Cavernous Alley FDN (<= 340L)."""
from __future__ import annotations

import sys, wave
from pathlib import Path
import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_voice as V  # noqa: E402
import p15_contract as C  # noqa: E402
from studio_audio_dsp import mix_into_buffer  # noqa: E402
from studio_sfx_engine import (  # noqa: E402
    SR,
    load_foley,
    place_bed,
    place_foley,
    place_hollywood_gunshot_4layer,
    set_episode_samples_dir,
    vary_foley,
)
from studio_spatial_audio import (  # noqa: E402
    ROOM_AMBIENCE_SPECS,
    build_room_ambience_bed,
    convolve_room_bus,
    doppler_lpf_sweep,
    place_spatial_cue,
    rubberband_slowmo_wav,
    world_to_spatial_params,
    zero_silence_window,
)

OUT_DIR = AUDIO_DIR / "output"
SFX_WAV = OUT_DIR / "sfx_stem.wav"
FOLEY_WAV = OUT_DIR / "foley_stem.wav"
AMB_WAV = OUT_DIR / "amb_stem.wav"

# Exact 3D rigid-body pin launch frames (`p15_v4_upgrade.py`: V4_Pin_7=f1305, V4_Pin_10=f1307; fixes +9f lag!)
PIN7_LAUNCH_F = 1305
PIN10_LAUNCH_F = 1307


def _t(ev_key: str, default_f: int) -> float:
    return float(V.EV.get(ev_key, default_f)) / float(V.FPS)


def _sp(world_pos: tuple[float, float, float], f: float) -> tuple[float, float]:
    return world_to_spatial_params(world_pos, C.camera_pose_tuple, f)


def _write_clean_wav(buf: np.ndarray, out_wav: Path, preserve_0ms: bool = False) -> float:
    """Write un-crushed float32 bus to PCM16 WAV (ZERO pre-master `tanh`!)."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    y = np.nan_to_num(buf.copy(), nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
    n_fi = int(round((0.0004 if preserve_0ms else 0.006) * SR))
    n_fo = int(round(0.120 * SR))
    y[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    y[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(y))) or 1.0
    if pk > 0.94:
        y *= 0.94 / pk
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(y * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    return float(np.max(np.abs(y)))


def build_sfx_stem(out_wav: Path = SFX_WAV) -> Path:
    """Build S3-15 V5 Hero SFX, Foley + Cavernous Bowling Alley FDN (RT60 1.65s), and Alley Ambience stems."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    ROOM_AMBIENCE_SPECS["bowling_alley"] = (
        "room_tone_alley_loop.wav",
        (("underwater_rumble.wav", 0.70, 0.55), ("wind_rush_freefall.wav", 0.62, 0.45)),
        (70.0, 3200.0),
        -28.5,
    )
    n_tot = int(round(V.DURATION_S * SR))
    hero_buf = np.zeros((n_tot, 2), dtype=np.float32)
    foley_buf = np.zeros((n_tot, 2), dtype=np.float32)
    rev_buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_sil0 = _t("bgm_silence_start", 1044)  # 17.4000s
    t_exp = _t("ball_explode", 1056)        # 17.6000s
    t_res = _t("bgm_resume", 1062)          # 17.7000s
    sil_win = (t_sil0, t_exp - 0.006)       # 17.4000..17.5940s breathless drop right into f1056!

    # 1. SHOT 1 HOOK (0.000s, cold_open=True): 4-layer 9mm Glock + maple-floor brass + Doppler Bullet-Cam
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, 0.000, caliber="9mm", surface="wood", cold_open=True,
        seed=15, pan=-0.04, gain=0.98, room_key="bowling_alley", brass_delay_s=_t("brass_casing_1", 16),
    )
    bc1 = doppler_lpf_sweep(
        load_foley("bullet_cam_whoosh_0ms.wav", dur=0.44, fade_in=0.003),
        16500.0, 820.0, 14500.0, -0.40, 0.38, 1.18, 0.84,
    )
    mix_into_buffer(foley_buf, bc1, int(round(0.28 * SR)), gain=0.46)

    # 2. HERO HEFTS & BRACES 15-LB BOWLING BALL SHIELD (hero_brace=f84 / 1.400s)
    t_br = _t("hero_brace", 84)
    ndc_br, dist_br = _sp(C.BALL_CENTER_WORLD, 84.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.86, lp=460.0, dur=0.22, fade_in=0.004), t_br, gain=0.72, ndc_x=ndc_br, dist_m=dist_br, room_key="bowling_alley")
    place_spatial_cue(foley_buf, rev_buf, load_foley("fabric_whip_flapping.wav", rate=0.92, bp=(180.0, 2200.0), dur=0.24, fade_in=0.008), t_br + 0.014, gain=0.42, ndc_x=ndc_br, dist_m=dist_br, room_key="bowling_alley")

    # 3. 9MM CRACKS CURVED URETHANE COVERSTOCK (ball_hit_9mm=f234 / 3.900s)
    t_h9 = _t("ball_hit_9mm", 234)
    ndc_h9, dist_h9 = _sp((0.0, C.Y_BALL_FRONT, C.Z_LINE), 234.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("resin_shatter_dense_0ms.wav", rate=1.08, bp=(360.0, 8400.0), dur=0.26, fade_in=0.0004), t_h9, gain=0.82, ndc_x=ndc_h9, dist_m=dist_h9, room_key="bowling_alley")
    place_spatial_cue(foley_buf, rev_buf, load_foley("glass_crack_impact.wav", rate=0.96, hp=340.0, dur=0.28, fade_in=0.0005), t_h9 + 0.002, gain=0.74, ndc_x=ndc_h9 - 0.08, dist_m=dist_h9, room_key="bowling_alley")
    place_spatial_cue(foley_buf, rev_buf, load_foley("concrete_crush.wav", rate=1.14, bp=(260.0, 4400.0), dur=0.24, fade_in=0.0006), t_h9 + 0.006, gain=0.66, ndc_x=ndc_h9 + 0.08, dist_m=dist_h9, room_key="bowling_alley")
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=0.84, lp=480.0, dur=0.22, fade_in=0.0008), t_h9 + 0.005, gain=0.76, ndc_x=ndc_h9, dist_m=dist_h9, room_key="bowling_alley")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_h9 + 0.004, gain=0.46, rate=0.88, hp=32.0, lp=84.0, offset_s=0.20, dur=0.24, auto_trim=False, fade_in=0.003)

    # 4. X-RAY #1: 9MM DRILLING & STOPPING DEAD IN DENSE RESIN CORE (f408..f552, 0% REVERB, +3dB@120Hz PROXIMITY!)
    t_x10, t_x1s, t_x1e = _t("xray1_start", 408), _t("bullet9_stop", 516), _t("xray1_end", 552)
    place_bed(foley_buf, "underwater_rumble.wav", t_x10, t_x1e, gain=0.040, lo=38.0, hi=150.0, fade_s=0.14, rate=0.78)
    place_bed(foley_buf, "smoke_hiss_vent.wav", t_x10, t_x1e, gain=0.032, lo=300.0, hi=2200.0, fade_s=0.14, rate=0.84)
    res_base = load_foley("resin_shatter_dense_0ms.wav", bp=(260.0, 4200.0), dur=0.14, fade_in=0.0008)
    crsh_base = load_foley("concrete_crush.wav", bp=(220.0, 3200.0), dur=0.15, fade_in=0.001)
    for k in range(6):
        u = k / 5.0
        tk = t_x10 + 0.08 + (t_x1s - t_x10 - 0.16) * (u ** 1.32)
        clip_k = vary_foley(res_base if (k % 2 == 0) else crsh_base, k=k + 12, seed=0.29, pitch_pct=0.04, vel=0.92 - 0.34 * u)
        place_spatial_cue(foley_buf, None, clip_k, tk, gain=0.34, ndc_x=-0.26 if (k % 2 == 0) else 0.26, dist_m=0.26, room_key="bowling_alley", xray_weight=1.0, wet_scale=0.0)
    ndc_s9, dist_s9 = _sp((0.0, C.Y_9MM_STOP, C.Z_LINE), 516.0)
    place_spatial_cue(hero_buf, None, load_foley("punch_hit_heavy.wav", rate=0.76, lp=520.0, dur=0.22, fade_in=0.0008), t_x1s, gain=0.68, ndc_x=ndc_s9, dist_m=0.32, room_key="bowling_alley", xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("wood_creak_snap.wav", rate=0.88, bp=(260.0, 2600.0), dur=0.20, fade_in=0.001), t_x1s + 0.006, gain=0.40, ndc_x=ndc_s9, dist_m=0.32, room_key="bowling_alley", xray_weight=1.0, wet_scale=0.0)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_x1s + 0.003, gain=0.42, rate=0.88, hp=32.0, lp=82.0, offset_s=0.20, dur=0.22, auto_trim=False, fade_in=0.003)

    # 5. SWAP PISTOL -> 5.56MM M4 RIFLE (swap_rifle=f570 / 9.500s, rifle_rack=f618 / 10.300s)
    t_sw, t_rk = _t("swap_rifle", 570), _t("rifle_rack", 618)
    ndc_sw, dist_sw = _sp(C.RIFLE_ROOT_POS, 570.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("cinema_whoosh_fast.wav", rate=1.24, bp=(200.0, 4200.0), dur=0.32, fade_in=0.006), t_sw, gain=0.88, ndc_x=ndc_sw - 0.14, dist_m=dist_sw, room_key="bowling_alley")
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_clank_heavy.wav", rate=1.08, hp=220.0, dur=0.22, fade_in=0.001), t_sw + 0.055, gain=0.98, ndc_x=ndc_sw + 0.08, dist_m=dist_sw, room_key="bowling_alley")
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.12, hp=360.0, dur=0.16, fade_in=0.001), t_sw + 0.110, gain=0.90, ndc_x=ndc_sw + 0.14, dist_m=dist_sw, room_key="bowling_alley")
    ndc_rk, dist_rk = _sp(C.RIFLE_ROOT_POS, 618.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("gun_cock_slide.wav", rate=0.92, hp=260.0, dur=0.22, fade_in=0.0008), t_rk, gain=1.08, ndc_x=ndc_rk + 0.10, dist_m=dist_rk, room_key="bowling_alley")

    # 6. 5.56MM M4 RIFLE BLAST + MACH BULLET-CAM (rifle_fire=f714 / 11.900s, SPEECH-FREE GAP 11.44..12.50s!)
    t_rf = _t("rifle_fire", 714)
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_rf, caliber="556_rifle", surface="wood", cold_open=False,
        seed=25, pan=0.14, gain=1.00, room_key="bowling_alley", brass_delay_s=_t("brass_casing_2", 726) - t_rf,
    )
    bc2 = doppler_lpf_sweep(
        load_foley("bullet_cam_whoosh_0ms.wav", dur=0.48, fade_in=0.002),
        18000.0, 620.0, 16500.0, 0.62, -0.60, 1.28, 0.82,
    )
    mix_into_buffer(foley_buf, bc2, int(round(_t("rifle_cam", 730) * SR)), gain=0.62)
    whz2 = doppler_lpf_sweep(
        load_foley("bullet_whizz.wav", hp=280.0, dur=0.42, fade_in=0.002),
        18000.0, 650.0, 17000.0, -0.58, 0.62, 1.30, 0.78,
    )
    mix_into_buffer(foley_buf, whz2, int(round((_t("rifle_cam", 730) + 0.56) * SR)), gain=0.44)

    # 7. X-RAY #2: RIGID RESIN CORE STRESS & BRITTLE FRACTURE RISER (f918..f1044, 0% REVERB!)
    t_x20, t_ri, t_cf = _t("xray2_start", 918), _t("rifle_impact", 942), _t("core_fracture", 996)
    place_bed(foley_buf, "underwater_rumble.wav", t_x20, t_sil0 - 0.02, gain=0.044, lo=36.0, hi=150.0, fade_s=0.14, rate=0.82)
    ndc_ri, dist_ri = _sp((0.0, C.Y_BALL_FRONT, C.Z_LINE), 942.0)
    place_spatial_cue(foley_buf, None, load_foley("resin_shatter_dense_0ms.wav", rate=1.18, bp=(360.0, 7800.0), dur=0.26, fade_in=0.0005), t_ri, gain=0.64, ndc_x=ndc_ri, dist_m=0.36, room_key="bowling_alley", xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("wood_creak_snap.wav", rate=1.14, bp=(260.0, 3800.0), dur=0.30, fade_in=0.001), t_ri + 0.032, gain=0.46, ndc_x=-ndc_ri * 0.4, dist_m=0.36, room_key="bowling_alley", xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("resin_shatter_dense_0ms.wav", rate=0.96, bp=(320.0, 6800.0), dur=0.30, fade_in=0.0006), t_cf, gain=0.68, ndc_x=0.0, dist_m=0.34, room_key="bowling_alley", xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("glass_crack_impact.wav", rate=1.04, bp=(340.0, 5200.0), dur=0.28, fade_in=0.0006), t_cf + 0.008, gain=0.58, ndc_x=0.14, dist_m=0.34, room_key="bowling_alley", xray_weight=1.0, wet_scale=0.0)
    # Offset-sliced tension riser peaking 15ms BEFORE 17.400s climax silence!
    place_foley(foley_buf, "cinema_riser_tension.wav", t_sil0 - 1.46, gain=0.46, rate=1.00, bp=(150.0, 3400.0), offset_s=0.95, dur=1.44, fade_in=0.08, fade_out=0.012, auto_trim=False)

    # 8. CLIMAX BALL EXPLODES CLEAN IN HALF (ball_explode=f1056 / 17.600s, UN-DUPLICATED!) + SLOW-MO SPALL + SUB DROP
    ndc_ex, dist_ex = _sp(C.BALL_CENTER_WORLD, 1056.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("explosion_crack_c4.wav", rate=1.05, dur=0.38, fade_in=0.0003), t_exp, gain=1.68, ndc_x=ndc_ex, dist_m=dist_ex, room_key="bowling_alley")
    place_spatial_cue(hero_buf, rev_buf, load_foley("resin_shatter_dense_0ms.wav", rate=0.94, bp=(260.0, 9200.0), dur=0.46, fade_in=0.0004), t_exp + 0.002, gain=1.62, ndc_x=ndc_ex - 0.10, dist_m=dist_ex, room_key="bowling_alley")
    place_spatial_cue(foley_buf, rev_buf, load_foley("glass_shatter_heavy.wav", rate=0.92, hp=280.0, dur=0.48, fade_in=0.0005), t_exp + 0.004, gain=1.32, ndc_x=ndc_ex + 0.12, dist_m=dist_ex, room_key="bowling_alley")
    place_spatial_cue(foley_buf, rev_buf, load_foley("concrete_crush.wav", rate=0.96, bp=(180.0, 4400.0), dur=0.44, fade_in=0.0008), t_exp + 0.010, gain=1.18, ndc_x=ndc_ex, dist_m=dist_ex, room_key="bowling_alley")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_exp + 0.003, gain=0.80, rate=0.82, hp=32.0, lp=82.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.003)
    # Crisp rubberband slow-mo resin spall bloom across f1056..1112 (0.93s)
    spall_sl = rubberband_slowmo_wav(load_foley("resin_shatter_dense_0ms.wav", bp=(320.0, 6200.0), dur=0.24, fade_in=0.002), tempo=0.28, pitch=0.68, transients="crisp")[: int(0.86 * SR)]
    place_spatial_cue(foley_buf, rev_buf, spall_sl, t_exp + 0.018, gain=0.76, ndc_x=0.14, dist_m=dist_ex, room_key="bowling_alley")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_res, gain=0.82, rate=0.84, hp=32.0, lp=160.0, offset_s=0.20, dur=0.44, auto_trim=False, fade_in=0.003)
    place_spatial_cue(foley_buf, rev_buf, load_foley("debris_fall_dirt.wav", rate=1.14, bp=(260.0, 4800.0), dur=0.80, fade_in=0.008), _t("chunks_blast", 1068), gain=0.86, ndc_x=0.12, dist_m=dist_ex, room_key="bowling_alley")

    # 9. BOTH CLEAVED HALVES LAND & ROLL DOWN OILED MAPLE LANE (halves_land=f1170 .. PIN7_LAUNCH_F=f1305!)
    t_land = _t("halves_land", 1170)
    t_pin7, t_pin10 = float(PIN7_LAUNCH_F) / float(V.FPS), float(PIN10_LAUNCH_F) / float(V.FPS)  # 21.750s / 21.783s!
    ndc_ll, dist_ll = _sp(C.ball_half_pos_at(-1, 1170.0), 1170.0)
    ndc_lr, dist_lr = _sp(C.ball_half_pos_at(1, 1170.0), 1170.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.82, lp=440.0, dur=0.24, fade_in=0.001), t_land, gain=1.65, ndc_x=ndc_ll * 0.6, dist_m=dist_ll, room_key="bowling_alley")
    place_spatial_cue(foley_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.88, lp=460.0, dur=0.24, fade_in=0.001), t_land + 0.042, gain=1.55, ndc_x=ndc_lr * 0.6, dist_m=dist_lr, room_key="bowling_alley")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_land + 0.004, gain=0.38, rate=0.96, hp=32.0, lp=88.0, offset_s=0.20, dur=0.22, auto_trim=False, fade_in=0.003)
    # Real wood-lane rolling bed (`bowling_roll_wood_loop.wav`) split L/R across both diverging halves!
    roll_l = load_foley("bowling_roll_wood_loop.wav", rate=0.98, bp=(65.0, 1400.0), dur=max(0.2, t_pin7 - t_land - 0.05), fade_in=0.08, fade_out=0.05, auto_trim=False)
    roll_r = load_foley("bowling_roll_wood_loop.wav", rate=1.04, bp=(70.0, 1500.0), dur=max(0.2, t_pin10 - t_land - 0.07), fade_in=0.08, fade_out=0.05, auto_trim=False)
    place_spatial_cue(foley_buf, rev_buf, roll_l, t_land + 0.04, gain=0.68, ndc_x=-0.40, dist_m=2.45, room_key="bowling_alley", wet_scale=0.65)
    place_spatial_cue(foley_buf, rev_buf, roll_r, t_land + 0.06, gain=0.66, ndc_x=0.40, dist_m=2.45, room_key="bowling_alley", wet_scale=0.65)

    # 10. FIX V4 BUG: EXACT f1305/f1307 7-10 SPLIT STRIKE (`V4_Pin_7` LEFT + `V4_Pin_10` RIGHT!) + SPARE CHIME
    ndc_p7, dist_p7 = _sp(C.PIN7_POS, float(PIN7_LAUNCH_F))
    ndc_p10, dist_p10 = _sp(C.PIN10_POS, float(PIN10_LAUNCH_F))
    pin_base = load_foley("bowling_pins_clatter_0ms.wav", bp=(240.0, 6800.0), dur=0.72, fade_in=0.0004)
    # Left Pin 7 strike @ exact f1305 (21.7500s)
    place_spatial_cue(hero_buf, rev_buf, vary_foley(pin_base, k=1, seed=0.17, pitch_pct=0.03, vel=0.96), t_pin7, gain=1.62, ndc_x=ndc_p7, dist_m=dist_p7, room_key="bowling_alley")
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=1.18, bp=(260.0, 4800.0), dur=0.34, fade_in=0.0005), t_pin7 + 0.002, gain=1.45, ndc_x=ndc_p7, dist_m=dist_p7, room_key="bowling_alley")
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=0.90, lp=540.0, dur=0.22, fade_in=0.0006), t_pin7 + 0.003, gain=1.22, ndc_x=ndc_p7, dist_m=dist_p7, room_key="bowling_alley")
    # Right Pin 10 strike @ exact f1307 (21.7833s, +2f stereo split!)
    place_spatial_cue(hero_buf, rev_buf, vary_foley(pin_base, k=4, seed=0.53, pitch_pct=0.04, vel=0.94), t_pin10, gain=1.58, ndc_x=ndc_p10, dist_m=dist_p10, room_key="bowling_alley")
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=1.24, bp=(280.0, 5000.0), dur=0.34, fade_in=0.0005), t_pin10 + 0.002, gain=1.40, ndc_x=ndc_p10, dist_m=dist_p10, room_key="bowling_alley")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_pin7 + 0.003, gain=0.44, rate=0.98, hp=34.0, lp=90.0, offset_s=0.20, dur=0.22, auto_trim=False, fade_in=0.003)
    # Kickback wall bounces & pit clatter tumble + scoreboard SPARE chime (`f1305` flip + `f1380` spare glow)
    place_spatial_cue(foley_buf, rev_buf, vary_foley(pin_base[: int(0.45 * SR)], k=9, seed=0.71, pitch_pct=0.05, vel=0.72), t_pin7 + 0.18, gain=1.10, ndc_x=-0.58, dist_m=dist_p7 + 0.4, room_key="bowling_alley")
    place_spatial_cue(foley_buf, rev_buf, vary_foley(pin_base[: int(0.42 * SR)], k=12, seed=0.83, pitch_pct=0.05, vel=0.68), t_pin10 + 0.24, gain=1.05, ndc_x=0.58, dist_m=dist_p10 + 0.4, room_key="bowling_alley")
    place_spatial_cue(foley_buf, rev_buf, load_foley("sonar_ping.wav", rate=2.25, bp=(820.0, 6200.0), dur=0.28, fade_in=0.002), _t("spare_glow", 1380), gain=0.48, ndc_x=0.0, dist_m=1.45, room_key="bowling_alley")
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.48, bp=(720.0, 5200.0), dur=0.14, fade_in=0.001), _t("spare_glow", 1380), gain=0.38, ndc_x=0.0, dist_m=1.45, room_key="bowling_alley")

    # 11. UNIFIED SINGLE CAVERNOUS BOWLING ALLEY FDN (RT60=1.65s, 24ms pre-delay) + ALLEY AMBIENCE + SILENCE LOCK
    wet_room = convolve_room_bus(rev_buf, room_key="bowling_alley", sr=SR, climax_sil=sil_win)
    wm, ws = 0.5 * (wet_room[:, 0] + wet_room[:, 1]), 0.5 * (wet_room[:, 0] - wet_room[:, 1]) * 0.68
    foley_buf = (foley_buf + np.column_stack([wm + ws, wm - ws])).astype(np.float32)
    zero_silence_window(hero_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    zero_silence_window(foley_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    amb_buf = build_room_ambience_bed("bowling_alley", V.DURATION_S, climax_sil=sil_win, sr=SR, episode_samples_dir=AUDIO_DIR / "samples")

    pk_h = _write_clean_wav(hero_buf, out_wav, preserve_0ms=True)
    pk_f = _write_clean_wav(foley_buf, FOLEY_WAV, preserve_0ms=False)
    pk_a = _write_clean_wav(amb_buf, AMB_WAV, preserve_0ms=False)
    print(f"[gen_sfx] S3-15 V5 Real CC0 Foley + Alley FDN (RT60=1.65s, f1305/1307 pins) -> {out_wav.name} (hero={pk_h:.2f}, foley={pk_f:.2f}, amb={pk_a:.4f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
