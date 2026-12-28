"""gen_sfx.py — S3-16 V5 100% Real CC0 Cinema Foley, 3D Spatial Acoustics & Unified Bedroom FDN Bus (<= 310L)."""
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
import p16_contract as C  # noqa: E402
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


def _t(ev_key: str, default_f: int) -> float:
    return float(V.EV.get(ev_key, default_f)) / float(V.FPS)


def _sp(world_pos: tuple[float, float, float], f: float) -> tuple[float, float]:
    return world_to_spatial_params(world_pos, C.camera_pose_tuple, f)


def _place_rev_whoosh(buf: np.ndarray, name: str, t_s: float, gain: float, rate: float, bp: tuple[float, float], dur: float) -> None:
    sig = load_foley(name, rate=rate, bp=bp, dur=dur, fade_in=0.015, fade_out=0.008)
    mix_into_buffer(buf, sig[::-1].copy(), int(round(t_s * SR)), gain=gain)


def _write_clean_wav(buf: np.ndarray, out_wav: Path, preserve_0ms: bool = False) -> float:
    """Write un-crushed float32 bus to PCM16 WAV (ZERO pre-master `tanh`!)."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    y = np.nan_to_num(buf.copy(), nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
    n_fi = int(round((0.0004 if preserve_0ms else 0.006) * SR))
    n_fo = int(round(0.100 * SR))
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
    """Build S3-16 V5 split Hero SFX, Foley+FDN Room Return, and Bedroom Ambience stems (0 synth violations)."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(V.DURATION_S * SR))
    hero_buf = np.zeros((n_tot, 2), dtype=np.float32)
    foley_buf = np.zeros((n_tot, 2), dtype=np.float32)
    rev_buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_sil0 = _t("bgm_silence_start", 1140)   # 19.0000s
    t_hit = _t("bullet_stop", 1152)          # 19.2000s
    t_res = _t("bgm_resume", 1158)           # 19.3000s
    sil_win = (t_sil0, t_hit - 0.006)        # 19.0000..19.1940s pure breath right into f1152 dead-stop!

    # 1. SHOT 1 HOOK (0.000s, cold_open=True): 4-layer 9mm Glock + carpet-damped brass + Doppler Bullet-Cam
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, 0.000, caliber="9mm", surface="bedroom_carpet", cold_open=True,
        seed=16, pan=-0.06, gain=0.98, room_key="bedroom", brass_delay_s=_t("brass_casing_1", 16),
    )
    bc1 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.44, fade_in=0.004), 16000.0, 900.0, 14000.0, -0.58, 0.52, 1.18, 0.84)
    mix_into_buffer(foley_buf, bc1, int(round(0.28 * SR)), gain=0.48)

    # 2. FLIPPED MATTRESS HEAVE (1.48s) + HOLLOW SPRING CUTAWAY (f168) + SINGLE MATTRESS PIERCE (f336..442)
    ndc_m, dist_m = _sp((0.0, C.Y_SINGLE_MATTRESS, C.Z_LINE), 89.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=0.80, lp=2100.0, dur=0.30, fade_in=0.014), 1.48, gain=0.40, ndc_x=ndc_m, dist_m=dist_m, room_key="bedroom")
    place_spatial_cue(foley_buf, rev_buf, load_foley("spring_release.wav", rate=0.86, bp=(300.0, 3600.0), dur=0.26, fade_in=0.008), 1.52, gain=0.26, ndc_x=ndc_m, dist_m=dist_m, room_key="bedroom")
    ndc_cut, dist_cut = _sp((0.0, C.Y_SINGLE_MATTRESS, C.Z_LINE), float(V.EV.get("single_cutaway_on", 168)))
    place_spatial_cue(foley_buf, rev_buf, load_foley("spring_release.wav", rate=1.10, bp=(420.0, 4200.0), dur=0.22, fade_in=0.006), _t("single_cutaway_on", 168), gain=0.24, ndc_x=ndc_cut, dist_m=dist_cut, room_key="bedroom")

    t_m1 = _t("mattress1_entry", 336)
    ndc_e1, dist_e1 = _sp((0.0, C.Y_SINGLE_FRONT, C.Z_LINE), 336.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=1.08, bp=(280.0, 6200.0), dur=0.24, fade_in=0.0004), t_m1, gain=0.84, ndc_x=ndc_e1, dist_m=dist_e1, room_key="bedroom")
    place_spatial_cue(hero_buf, rev_buf, load_foley("pillow_puff_thump_0ms.wav", rate=0.92, lp=1300.0, dur=0.26, fade_in=0.0006), t_m1 + 0.003, gain=0.86, ndc_x=ndc_e1, dist_m=dist_e1, room_key="bedroom")
    place_spatial_cue(hero_buf, rev_buf, load_foley("paper_shred_pop_0ms.wav", rate=0.96, bp=(1100.0, 6000.0), dur=0.14, fade_in=0.0004), t_m1 + 0.002, gain=0.52, ndc_x=ndc_e1, dist_m=dist_e1, room_key="bedroom")

    t_sp1 = _t("spring_clip_1", 356)
    ndc_sp1, dist_sp1 = _sp((0.0, C.Y_SINGLE_MATTRESS, C.Z_LINE), 356.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("spring_release.wav", rate=1.28, bp=(460.0, 5200.0), dur=0.26, fade_in=0.0006), t_sp1, gain=0.52, ndc_x=ndc_sp1, dist_m=dist_sp1, room_key="bedroom")
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_impact_clang.wav", rate=1.56, hp=900.0, dur=0.18, fade_in=0.0004), t_sp1 + 0.002, gain=0.38, ndc_x=ndc_sp1, dist_m=dist_sp1, room_key="bedroom")

    t_ex1 = _t("mattress1_exit", 392)
    ndc_ex1, dist_ex1 = _sp((0.0, C.Y_SINGLE_BACK, C.Z_LINE), 392.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("parachute_canopy_snap.wav", rate=1.12, bp=(220.0, 5000.0), dur=0.26, fade_in=0.0005), t_ex1, gain=0.78, ndc_x=ndc_ex1, dist_m=dist_ex1, room_key="bedroom")
    foam_b1 = rubberband_slowmo_wav(load_foley("cloth_rip_cotton_0ms.wav", bp=(240.0, 4400.0), dur=0.18, fade_in=0.002), tempo=0.28, pitch=0.68, transients="crisp")[: int(0.46 * SR)]
    place_spatial_cue(foley_buf, rev_buf, foam_b1, t_ex1 + 0.010, gain=0.46, ndc_x=ndc_ex1 + 0.12, dist_m=dist_ex1, room_key="bedroom")

    t_hp = _t("hero_pass", 442)
    ndc_hp, dist_hp = _sp(C.HERO_CHEST_WORLD, 442.0)
    whz = doppler_lpf_sweep(load_foley("bullet_whizz.wav", hp=260.0, dur=0.38, fade_in=0.002), 18000.0, 600.0, 18000.0, -0.68, 0.68, 1.22, 0.78)
    mix_into_buffer(foley_buf, whz, int(round((t_hp - 0.04) * SR)), gain=0.60)
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.94, lp=900.0, dur=0.28, fade_in=0.0008), t_hp + 0.006, gain=0.84, ndc_x=ndc_hp, dist_m=dist_hp, room_key="bedroom")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hp + 0.006, gain=0.46, rate=0.94, hp=32.0, lp=85.0, offset_s=0.20, dur=0.26, auto_trim=False, fade_in=0.003)

    # 3. COAXIAL TIME REWIND (f506..558): reversed whooshes + coil rewind -> dry Glock slide
    t_rew0, t_rew1 = _t("rewind_start", 506), _t("rewind_end", 558)
    place_foley(foley_buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.52, rate=1.20, bp=(220.0, 4800.0), dur=0.44, pan=-0.16)
    _place_rev_whoosh(foley_buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.14, 0.60, 1.20, (260.0, 5200.0), 0.46)
    _place_rev_whoosh(foley_buf, "spring_release.wav", t_rew0 + 0.36, 0.38, 1.18, (380.0, 4600.0), 0.28)
    place_foley(foley_buf, "gun_cock_slide.wav", t_rew1 - 0.08, gain=0.66, rate=1.16, hp=320.0, dur=0.16, pan=-0.18, fade_in=0.0008)

    # 4. GROUNDED 3-MATTRESS ZERO-GAP STACK SLAM (exact lock frames f570, f624, f660!)
    base_thud = load_foley("punch_hit_heavy.wav", lp=520.0, dur=0.22, fade_in=0.001)
    base_puff = load_foley("pillow_puff_thump_0ms.wav", lp=1450.0, dur=0.24, fade_in=0.001)
    base_clth = load_foley("cloth_rip_cotton_0ms.wav", bp=(180.0, 3000.0), dur=0.20, fade_in=0.001)
    base_sprg = load_foley("spring_release.wav", bp=(300.0, 3400.0), dur=0.22, fade_in=0.003)
    for idx, f_lock in enumerate((570.0, 624.0, float(V.EV.get("stack_lock", 660)))):
        ti = f_lock / float(V.FPS)
        ndc_i, dist_i = _sp(C.stack_mattress_pos_at(idx, f_lock), f_lock)
        vel_i = 0.78 + 0.11 * idx
        place_spatial_cue(hero_buf, rev_buf, vary_foley(base_thud, k=idx, seed=0.19, vel=vel_i), ti, gain=0.72, ndc_x=ndc_i, dist_m=dist_i, room_key="bedroom")
        place_spatial_cue(hero_buf, rev_buf, vary_foley(base_puff, k=idx + 5, seed=0.31, vel=vel_i), ti + 0.003, gain=0.76, ndc_x=ndc_i, dist_m=dist_i, room_key="bedroom")
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_clth, k=idx + 11, seed=0.41, vel=vel_i), ti + 0.005, gain=0.52, ndc_x=ndc_i, dist_m=dist_i, room_key="bedroom")
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_sprg, k=idx + 17, seed=0.53, vel=vel_i), ti + 0.018, gain=0.34, ndc_x=ndc_i, dist_m=dist_i, room_key="bedroom")

    # 5. SHOT 2 (f680, SPEECH-FREE GAP 11.13..11.88s!): 4-layer 9mm Glock + carpet brass + Doppler Bullet-Cam
    t_s2 = _t("shot2_fire", 680)
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_s2, caliber="9mm", surface="bedroom_carpet", cold_open=False,
        seed=17, pan=0.06, gain=0.96, room_key="bedroom", brass_delay_s=_t("brass_casing_2", 694) - t_s2,
    )
    bc2 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.46, fade_in=0.003), 18000.0, 650.0, 15000.0, 0.56, -0.58, 1.20, 0.80)
    mix_into_buffer(foley_buf, bc2, int(round(_t("bullet_cam_2", 698) * SR)), gain=0.58)

    # 6. X-RAY STEEL COIL CLIP, TUMBLE & VISCO-FOAM WRAP (f742..1140, 0% ROOM REVERB, +3dB@120Hz MACRO PROXIMITY!)
    t_xr0, t_clip, t_tmb, t_foam = _t("xray_start", 744), _t("coil_clip", 786), _t("tumble_90", 864), _t("foam_wrap_start", 924)
    place_spatial_cue(foley_buf, None, load_foley("cloth_rip_cotton_0ms.wav", rate=1.04, bp=(240.0, 4200.0), dur=0.16, fade_in=0.0005), _t("stack_entry", 742), gain=0.52, ndc_x=-0.12, dist_m=0.32, room_key="bedroom", xray_weight=0.6, wet_scale=0.0)
    place_bed(foley_buf, "underwater_rumble.wav", t_xr0, t_sil0 - 0.03, gain=0.042, lo=38.0, hi=160.0, fade_s=0.16, rate=0.78)
    place_bed(foley_buf, "smoke_hiss_vent.wav", t_xr0, t_sil0 - 0.03, gain=0.036, lo=260.0, hi=2200.0, fade_s=0.16, rate=0.82)

    # Metallic coil clip + spring twang + sparks + rubberband slow-mo coil ring at f786
    ndc_cl, dist_cl = _sp((0.0, C.Y_COIL_CLIP, C.Z_LINE), 786.0)
    d_xr = max(0.68, dist_cl)
    place_spatial_cue(hero_buf, None, load_foley("metal_impact_clang.wav", rate=1.44, bp=(580.0, 9200.0), dur=0.24, fade_in=0.0006), t_clip, gain=0.50, ndc_x=ndc_cl, dist_m=d_xr, room_key="bedroom", xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(hero_buf, None, load_foley("spring_release.wav", rate=1.12, bp=(340.0, 4800.0), dur=0.34, fade_in=0.0008), t_clip + 0.008, gain=0.52, ndc_x=ndc_cl - 0.14, dist_m=d_xr, room_key="bedroom", xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("bullet_ricochet.wav", rate=1.18, bp=(520.0, 6200.0), dur=0.34, fade_in=0.0008), t_clip + 0.005, gain=0.46, ndc_x=ndc_cl + 0.16, dist_m=d_xr, room_key="bedroom", xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("electric_spark_zap.wav", rate=1.30, bp=(1400.0, 8800.0), dur=0.14, fade_in=0.0006), t_clip + 0.004, gain=0.28, ndc_x=ndc_cl + 0.06, dist_m=d_xr, room_key="bedroom", xray_weight=1.0, wet_scale=0.0)
    coil_rb = rubberband_slowmo_wav(load_foley("spring_release.wav", bp=(360.0, 4600.0), dur=0.20, fade_in=0.002), tempo=0.32, pitch=0.72, transients="crisp")[: int(0.50 * SR)]
    place_spatial_cue(foley_buf, None, coil_rb, t_clip + 0.018, gain=0.34, ndc_x=ndc_cl + 0.22, dist_m=d_xr, room_key="bedroom", xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("metal_scrape_slide.wav", rate=1.16, bp=(380.0, 4200.0), dur=0.34, fade_in=0.002), t_tmb - 0.22, gain=0.32, ndc_x=0.12, dist_m=d_xr, room_key="bedroom", xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("bowstring_twang.wav", rate=0.92, bp=(240.0, 3200.0), dur=0.32, fade_in=0.002), t_tmb, gain=0.34, ndc_x=-0.16, dist_m=d_xr, room_key="bedroom", xray_weight=1.0, wet_scale=0.0)

    # Decelerating visco-foam wrap & choking drag pulses (f924..1130) + foam stretch creak + offset-sliced riser
    rip_x = load_foley("cloth_rip_cotton_0ms.wav", bp=(220.0, 3200.0), dur=0.16, fade_in=0.0008)
    sq_x = load_foley("mud_squelch.wav", bp=(180.0, 1600.0), dur=0.14, fade_in=0.002)
    for fi in range(10):
        u = fi / 9.0
        tf = t_foam + 0.04 + (t_sil0 - t_foam - 0.16) * (u ** 1.32)
        vel_x, pan_x = 0.94 - 0.34 * u, (-0.30 if (fi % 2 == 0) else 0.30)
        place_spatial_cue(foley_buf, None, vary_foley(rip_x if (fi % 2 == 0) else base_puff, k=fi + 30, seed=0.29, pitch_pct=0.045, vel=vel_x), tf, gain=0.36, ndc_x=pan_x, dist_m=0.58, room_key="bedroom", xray_weight=1.0, wet_scale=0.0)
        if fi % 2 == 1:
            place_spatial_cue(foley_buf, None, vary_foley(sq_x, k=fi + 50, seed=0.61, vel=vel_x), tf + 0.014, gain=0.24, ndc_x=-pan_x, dist_m=0.58, room_key="bedroom", xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("cloth_rip_cotton_0ms.wav", rate=0.68, bp=(180.0, 2200.0), dur=0.38, fade_in=0.018, fade_out=0.024), t_sil0 - 0.42, gain=0.46, ndc_x=0.10, dist_m=0.55, room_key="bedroom", xray_weight=0.8, wet_scale=0.0)
    place_foley(foley_buf, "cinema_riser_tension.wav", t_sil0 - 1.46, gain=0.44, rate=1.00, bp=(160.0, 3400.0), offset_s=0.95, dur=1.44, fade_in=0.08, fade_out=0.012, auto_trim=False)

    # 7. CLIMAX f1152 MATTRESS #3 DEAD-STOP (COIL TWANG + FOAM ARREST + SUB) + f1158 RESUME DROP
    ndc_c, dist_c = _sp((0.0, C.Y_BULLET_STOP, C.Z_LINE), 1152.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("spring_release.wav", rate=0.84, bp=(200.0, 3600.0), dur=0.40, fade_in=0.0005), t_hit, gain=0.86, ndc_x=ndc_c - 0.10, dist_m=dist_c, room_key="bedroom")
    place_spatial_cue(hero_buf, rev_buf, load_foley("bowstring_twang.wav", rate=0.76, bp=(180.0, 2800.0), dur=0.42, fade_in=0.0008), t_hit + 0.006, gain=0.78, ndc_x=ndc_c + 0.12, dist_m=dist_c, room_key="bedroom")
    place_spatial_cue(hero_buf, rev_buf, load_foley("pillow_puff_thump_0ms.wav", rate=0.82, lp=760.0, dur=0.28, fade_in=0.0008), t_hit + 0.002, gain=0.94, ndc_x=ndc_c, dist_m=dist_c, room_key="bedroom")
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.84, lp=520.0, dur=0.26, fade_in=0.001), t_hit + 0.004, gain=0.74, ndc_x=ndc_c, dist_m=dist_c, room_key="bedroom")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hit + 0.004, gain=0.76, rate=0.84, hp=32.0, lp=82.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.003)
    foam_b2 = rubberband_slowmo_wav(load_foley("parachute_canopy_snap.wav", bp=(240.0, 4400.0), dur=0.16, fade_in=0.002), tempo=0.25, pitch=0.65, transients="crisp")[: int(0.42 * SR)]
    place_spatial_cue(foley_buf, rev_buf, foam_b2, t_hit + 0.010, gain=0.48, ndc_x=0.16, dist_m=dist_c, room_key="bedroom")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_res, gain=0.78, rate=0.86, hp=32.0, lp=160.0, offset_s=0.20, dur=0.42, auto_trim=False, fade_in=0.003)

    # 8. ACT 5 COMEDY ENDING: Skyscraper Bed Reveal (f1249), +/-1f Locked Ladder Steps (f1314/1348/1382) & Bed-Top Flop (f1408)
    t_twr = _t("tower_swap", 1249)
    ndc_tw, dist_tw = _sp(C.LADDER_BASE_POS, 1255.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=0.86, bp=(220.0, 2800.0), dur=0.24, fade_in=0.002), t_twr + 0.06, gain=0.44, ndc_x=ndc_tw, dist_m=min(dist_tw, 2.0), room_key="bedroom")

    wood_base = load_foley("wood_creak_snap.wav", bp=(220.0, 3800.0), dur=0.24, fade_in=0.0006)
    step_thud = load_foley("body_thud_real_0ms.wav", lp=460.0, dur=0.16, fade_in=0.001)
    for si, (ek, def_f, lz, rt_s) in enumerate((("ladder_step_1", 1314, 0.36, 0.92), ("ladder_step_2", 1348, 0.72, 1.03), ("ladder_step_3", 1382, 1.08, 1.15))):
        f_st = float(V.EV.get(ek, def_f))
        t_st = f_st / float(V.FPS)
        ndc_s, dist_s = _sp((C.LADDER_BASE_POS[0], C.LADDER_BASE_POS[1], lz), f_st)
        d_s = min(dist_s, 1.85)
        w_clip = load_foley("wood_creak_snap.wav", rate=rt_s, bp=(220.0, 3800.0), dur=0.24, fade_in=0.0006)
        place_spatial_cue(foley_buf, rev_buf, vary_foley(w_clip if len(w_clip) else wood_base, k=si + 70, seed=0.37, pitch_pct=0.015, vel=0.84 + 0.06 * si), t_st, gain=0.86, ndc_x=ndc_s, dist_m=d_s, room_key="bedroom")
        place_spatial_cue(foley_buf, rev_buf, vary_foley(step_thud, k=si + 80, seed=0.63, vel=0.78 + 0.06 * si), t_st + 0.006, gain=0.48, ndc_x=ndc_s, dist_m=d_s, room_key="bedroom")

    f_flp = float(V.EV.get("bed_top_flop", 1408))
    t_flp = f_flp / float(V.FPS)
    ndc_fl, dist_fl = _sp((C.TOWER_CENTER_XY[0], C.TOWER_CENTER_XY[1], C.Z_TOWER_TOP), f_flp)
    d_fl = min(dist_fl, 2.00)
    place_spatial_cue(hero_buf, rev_buf, load_foley("pillow_puff_thump_0ms.wav", rate=0.76, lp=640.0, dur=0.34, fade_in=0.0015), t_flp, gain=0.92, ndc_x=ndc_fl, dist_m=d_fl, room_key="bedroom")
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.72, lp=400.0, dur=0.30, fade_in=0.0015), t_flp + 0.003, gain=0.78, ndc_x=ndc_fl, dist_m=d_fl, room_key="bedroom")
    place_spatial_cue(foley_buf, rev_buf, load_foley("spring_release.wav", rate=0.78, bp=(180.0, 2600.0), dur=0.38, fade_in=0.003), t_flp + 0.012, gain=0.74, ndc_x=ndc_fl - 0.10, dist_m=d_fl, room_key="bedroom")
    place_spatial_cue(foley_buf, rev_buf, load_foley("bowstring_twang.wav", rate=0.72, bp=(160.0, 2200.0), dur=0.36, fade_in=0.004), t_flp + 0.016, gain=0.66, ndc_x=ndc_fl + 0.10, dist_m=d_fl, room_key="bedroom")
    place_spatial_cue(foley_buf, rev_buf, load_foley("fabric_whip_flapping.wav", rate=0.76, lp=1500.0, dur=0.44, fade_in=0.014), t_flp + 0.018, gain=0.68, ndc_x=ndc_fl, dist_m=d_fl, room_key="bedroom")
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=0.72, lp=1400.0, dur=0.30, fade_in=0.010), t_flp + 0.024, gain=0.50, ndc_x=ndc_fl + 0.06, dist_m=d_fl, room_key="bedroom")

    # 9. UNIFIED SINGLE BEDROOM FDN ROOM BUS (RT60=0.34s) + CONTINUOUS BEDROOM AMBIENCE BED + PRE-CATCH SILENCE LOCK
    wet_room = convolve_room_bus(rev_buf, room_key="bedroom", sr=SR, climax_sil=sil_win)
    foley_buf = (foley_buf + wet_room).astype(np.float32)
    zero_silence_window(hero_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    zero_silence_window(foley_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    amb_buf = build_room_ambience_bed("bedroom", V.DURATION_S, climax_sil=sil_win, sr=SR, episode_samples_dir=AUDIO_DIR / "samples")

    pk_h = _write_clean_wav(hero_buf, out_wav, preserve_0ms=True)
    pk_f = _write_clean_wav(foley_buf, FOLEY_WAV, preserve_0ms=False)
    pk_a = _write_clean_wav(amb_buf, AMB_WAV, preserve_0ms=False)
    print(f"[gen_sfx] S3-16 V5 Real CC0 Foley + Bedroom FDN -> {out_wav.name} (hero={pk_h:.2f}, foley={pk_f:.2f}, amb={pk_a:.4f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
