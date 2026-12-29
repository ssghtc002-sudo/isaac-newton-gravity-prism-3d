"""gen_sfx.py — S3-17 V5 100% Real CC0 Cinema Foley, 3D Spatial Acoustics & Open-Range FDN (<= 340L)."""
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
import p17_contract as C  # noqa: E402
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
ROOM = "outdoor_range"  # Open-range FDN: RT60 0.78s, 32ms pre-delay, room_tone_outdoor_loop

# Exact V6 slow-mo silica-geyser frame
SILICA_GEYSER_1_F = 524


def _t(ev_key: str) -> float:
    return float(C.EV[ev_key]) / float(C.FPS)


def _sp(world_pos: tuple[float, float, float], f: float) -> tuple[float, float]:
    return world_to_spatial_params(world_pos, C.camera_pose_tuple, f)


def _place_range_gunshot(
    hero_buf: np.ndarray, foley_buf: np.ndarray, rev_buf: np.ndarray,
    t_s: float, seed: int, pan: float, gain: float, brass_delay_s: float, cold_open: bool = False,
) -> None:
    """4-layer 9mm Glock + outdoor-range rifle supersonic crack accent + dirt-damped brass bounce."""
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_s, caliber="9mm", surface="dirt", cold_open=cold_open,
        seed=seed, pan=pan, gain=gain, room_key=ROOM, brass_delay_s=brass_delay_s,
    )
    # Open-range supersonic rifle-style air snap accent (`gunshot_rifle.wav`) + dirt brass scuff
    r_crack = vary_foley(load_foley("gunshot_rifle.wav", bp=(1400.0, 11200.0), dur=0.18, fade_in=0.0004), k=seed, seed=0.43, vel=0.86)
    place_spatial_cue(hero_buf, rev_buf, r_crack, t_s + 0.0015, gain=gain * 0.22, ndc_x=pan, dist_m=1.15, room_key=ROOM)
    dirt_b = vary_foley(load_foley("debris_fall_dirt.wav", bp=(260.0, 2200.0), dur=0.14, fade_in=0.002), k=seed + 5, seed=0.61, vel=0.72)
    place_spatial_cue(foley_buf, rev_buf, dirt_b, t_s + brass_delay_s, gain=gain * 0.24, ndc_x=pan + 0.28, dist_m=1.15, room_key=ROOM)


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
    """Build S3-17 V6 Hero SFX, Foley + Open-Range FDN (RT60=0.78s, 32ms), and Outdoor Range Ambience stems."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    ROOM_AMBIENCE_SPECS[ROOM] = (
        "room_tone_outdoor_loop.wav",
        (("wind_rush_freefall.wav", 0.72, 0.70), ("debris_fall_dirt.wav", 0.40, 0.30)),
        (90.0, 4800.0),
        -28.5,
    )
    n_tot = int(round(C.DURATION_S * SR))
    hero_buf = np.zeros((n_tot, 2), dtype=np.float32)
    foley_buf = np.zeros((n_tot, 2), dtype=np.float32)
    rev_buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_sil0, t_res = _t("bgm_silence_start"), _t("bgm_resume")  # 15.4000s .. 15.7000s (exact 300.0ms!)
    sil_win = (t_sil0, t_res)

    # 1. SHOT 1 HOOK (0.000s, cold_open=True, speech-free 0.00..0.46s): 4-layer 9mm+rifle + dirt brass + Doppler Bullet-Cam
    _place_range_gunshot(hero_buf, foley_buf, rev_buf, 0.000, seed=17, pan=-0.05, gain=0.98, brass_delay_s=_t("brass_casing_1"), cold_open=True)
    bc1 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", lp=12500.0, dur=0.44, fade_in=0.003), 13500.0, 820.0, 12500.0, -0.52, 0.48, 1.18, 0.84)
    mix_into_buffer(foley_buf, bc1, int(round(0.28 * SR)), gain=0.44)

    # 2. BEAT 1B: RED CLAY BRICK CRACK (brick_hit_1=f96) vs SINGLE BURLAP SANDBAG DEAD-STOP (sandbag_stop_1=f172)
    t_bh1, t_sb1 = _t("brick_hit_1"), _t("sandbag_stop_1")
    ndc_b1, dist_b1 = _sp(C.BRICK_HIT_POS, float(C.EV["brick_hit_1"]))
    place_spatial_cue(hero_buf, rev_buf, load_foley("concrete_crush.wav", rate=1.08, hp=180.0, dur=0.34, fade_in=0.0004), t_bh1, gain=0.88, ndc_x=ndc_b1, dist_m=dist_b1, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("glass_crack_impact.wav", rate=0.90, bp=(550.0, 4800.0), dur=0.22, fade_in=0.0005), t_bh1 + 0.002, gain=0.58, ndc_x=ndc_b1, dist_m=dist_b1, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("debris_fall_dirt.wav", rate=1.06, dur=0.38, fade_in=0.004), t_bh1 + 0.024, gain=0.56, ndc_x=ndc_b1 - 0.06, dist_m=dist_b1, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_bh1 + 0.004, gain=0.44, rate=0.92, hp=32.0, lp=85.0, offset_s=0.20, dur=0.24, auto_trim=False, fade_in=0.003)

    ndc_s1, dist_s1 = _sp(C.BAG_HOLE_POS, float(C.EV["sandbag_stop_1"]))
    place_spatial_cue(hero_buf, rev_buf, load_foley("burlap_tear_0ms.wav", rate=1.06, bp=(260.0, 5600.0), dur=0.24, fade_in=0.0004), t_sb1, gain=0.82, ndc_x=ndc_s1, dist_m=dist_s1, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.86, lp=620.0, dur=0.26, fade_in=0.0006), t_sb1 + 0.003, gain=0.92, ndc_x=ndc_s1, dist_m=dist_s1, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("pillow_puff_thump_0ms.wav", rate=0.88, lp=1200.0, dur=0.22, fade_in=0.0008), t_sb1 + 0.005, gain=0.54, ndc_x=ndc_s1, dist_m=dist_s1, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("sand_pour_granular_loop.wav", rate=1.12, bp=(600.0, 5200.0), dur=0.26, fade_in=0.003, fade_out=0.06, auto_trim=False), t_sb1 + 0.016, gain=0.46, ndc_x=ndc_s1 + 0.08, dist_m=dist_s1, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_sb1 + 0.004, gain=0.50, rate=0.88, hp=32.0, lp=82.0, offset_s=0.20, dur=0.24, auto_trim=False, fade_in=0.003)

    # 3. BEAT 1C: BRITTLE BRICK PIER CHIPPING APART (brick_hit_2=f308, brick_hit_3=f336, brick_shatter=f356)
    base_conc = load_foley("concrete_crush.wav", hp=160.0, dur=0.30, fade_in=0.0004)
    base_dirt = load_foley("debris_fall_dirt.wav", dur=0.34, fade_in=0.003)
    base_snap = load_foley("wood_creak_snap.wav", bp=(760.0, 5200.0), dur=0.14, fade_in=0.0005)
    for idx, (ev_k, vel_b) in enumerate((("brick_hit_2", 0.76), ("brick_hit_3", 0.86), ("brick_shatter", 1.00))):
        tb = _t(ev_k)
        ndc_bi, dist_bi = _sp(C.BRICK_HIT_POS, float(C.EV[ev_k]))
        place_spatial_cue(hero_buf, rev_buf, vary_foley(base_conc, k=idx + 10, seed=0.19, vel=vel_b), tb, gain=0.78, ndc_x=ndc_bi, dist_m=dist_bi, room_key=ROOM)
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_dirt, k=idx + 20, seed=0.41, vel=vel_b), tb + 0.016, gain=0.60, ndc_x=ndc_bi - 0.06, dist_m=dist_bi, room_key=ROOM)
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_snap, k=idx + 30, seed=0.67, vel=vel_b), tb + 0.003, gain=0.44, ndc_x=ndc_bi + 0.05, dist_m=dist_bi, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", _t("brick_shatter") + 0.003, gain=0.46, rate=0.88, hp=32.0, lp=84.0, offset_s=0.20, dur=0.24, auto_trim=False, fade_in=0.003)

    # 4. BEAT 2: SHOT 2 (f384) + DOPPLER BULLET-CAM (f404) + SLOW-MO SILICA-GEYSER (f524) + BURLAP ENTRY (f536)
    t_s2, t_ent = _t("shot2_fire"), _t("bag_entry")
    _place_range_gunshot(hero_buf, foley_buf, rev_buf, t_s2, seed=29, pan=0.06, gain=0.78, brass_delay_s=_t("brass_casing_2") - t_s2, cold_open=False)
    bc2 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", lp=11500.0, dur=0.46, fade_in=0.003), 13000.0, 650.0, 12000.0, 0.54, -0.54, 1.18, 0.82)
    mix_into_buffer(foley_buf, bc2, int(round(_t("bullet_cam_2") * SR)), gain=0.46)

    # Crisp rubberband slow-mo silica-geyser whoosh approaching & breaching burlap at f524..540 (8.733..9.000s)
    ndc_g1, dist_g1 = _sp(C.BAG_HOLE_POS, float(SILICA_GEYSER_1_F))
    rb_geyser1 = rubberband_slowmo_wav(load_foley("sand_pour_granular_loop.wav", bp=(360.0, 5600.0), dur=0.14, fade_in=0.002, auto_trim=False), tempo=0.25, pitch=0.65, transients="crisp")[: int(0.32 * SR)]
    place_spatial_cue(foley_buf, rev_buf, rb_geyser1, float(SILICA_GEYSER_1_F) / float(C.FPS), gain=0.52, ndc_x=ndc_g1, dist_m=dist_g1, room_key=ROOM)
    ndc_en, dist_en = _sp(C.BAG_HOLE_POS, float(C.EV["bag_entry"]))
    place_spatial_cue(hero_buf, rev_buf, load_foley("burlap_tear_0ms.wav", rate=1.10, bp=(260.0, 6200.0), dur=0.22, fade_in=0.0004), t_ent, gain=0.84, ndc_x=ndc_en, dist_m=dist_en, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("paper_shred_pop_0ms.wav", rate=1.04, bp=(420.0, 6000.0), dur=0.14, fade_in=0.0004), t_ent + 0.002, gain=0.52, ndc_x=ndc_en, dist_m=dist_en, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.88, lp=680.0, dur=0.22, fade_in=0.0006), t_ent + 0.004, gain=0.76, ndc_x=ndc_en, dist_m=dist_en, room_key=ROOM)

    # 5. BEATS 3 & 4: X-RAY QUARTZ FRICTION CHAINS & 4.9-INCH DEAD STOP (f541..858, 0% REVERB, +3dB@120Hz PROXIMITY!)
    t_xr0, t_xr1, t_stp = _t("xray_start"), _t("xray_end"), _t("bullet_stop")
    place_bed(foley_buf, "underwater_rumble.wav", t_xr0, t_xr1, gain=0.042, lo=38.0, hi=155.0, fade_s=0.16, rate=0.78)
    place_bed(foley_buf, "sand_pour_granular_loop.wav", t_xr0, t_stp + 0.12, gain=0.055, lo=480.0, hi=4800.0, fade_s=0.18, rate=0.92)
    xr_grit = load_foley("concrete_crush.wav", bp=(480.0, 4400.0), dur=0.12, fade_in=0.001)
    xr_sand = load_foley("sand_pour_granular_loop.wav", bp=(650.0, 5200.0), dur=0.14, fade_in=0.002, auto_trim=False)
    for si in range(12):
        u = si / 11.0
        ts = t_xr0 + 0.06 + (t_stp - t_xr0 - 0.14) * (u ** 1.28)
        vel_x, pan_x = 0.94 - 0.34 * u, (-0.30 if (si % 2 == 0) else 0.30)
        clip_x = vary_foley(xr_grit if (si % 2 == 0) else xr_sand, k=si + 50, seed=0.29, pitch_pct=0.045, vel=vel_x)
        place_spatial_cue(foley_buf, None, clip_x, ts, gain=0.34, ndc_x=pan_x, dist_m=0.24, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    ndc_st, dist_st = _sp((C.X_BAG, C.Y_BULLET_STOP, C.Z_LINE), float(C.EV["bullet_stop"]))
    place_spatial_cue(hero_buf, None, load_foley("body_thud_real_0ms.wav", rate=0.78, lp=480.0, dur=0.24, fade_in=0.0008), t_stp, gain=0.78, ndc_x=ndc_st, dist_m=0.28, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(hero_buf, None, load_foley("punch_hit_heavy.wav", rate=0.74, lp=460.0, dur=0.22, fade_in=0.0008), t_stp + 0.003, gain=0.66, ndc_x=ndc_st, dist_m=0.28, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_stp + 0.003, gain=0.52, rate=0.84, hp=32.0, lp=82.0, offset_s=0.20, dur=0.26, auto_trim=False, fade_in=0.003)
    # Offset-sliced tension riser peaking 15ms BEFORE exact 15.400s 300ms silence!
    place_foley(foley_buf, "cinema_riser_tension.wav", t_sil0 - 1.46, gain=0.44, rate=1.00, bp=(160.0, 3400.0), offset_s=0.95, dur=1.44, fade_in=0.08, fade_out=0.012, auto_trim=False)

    # 6. BEAT 5: EXACT 300ms SILENCE (15.40..15.70s) -> DEDUPED 3-ROUND SAME-HOLE BURST (f948, f976, f1004)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_res, gain=0.66, rate=0.86, hp=32.0, lp=150.0, offset_s=0.20, dur=0.34, auto_trim=False, fade_in=0.003)
    base_burlap = load_foley("burlap_tear_0ms.wav", bp=(260.0, 5800.0), dur=0.20, fade_in=0.0004)
    base_shred = load_foley("paper_shred_pop_0ms.wav", bp=(360.0, 5600.0), dur=0.14, fade_in=0.0004)
    for idx, b_key in enumerate(("burst_shot_1", "burst_shot_2", "burst_shot_3")):
        tb, fb = _t(b_key), float(C.EV[b_key])
        ndc_bh, dist_bh = _sp(C.BAG_HOLE_POS, fb)
        _place_range_gunshot(hero_buf, foley_buf, rev_buf, tb, seed=171 + idx, pan=-0.06 + 0.06 * idx, gain=0.76 + 0.02 * idx, brass_delay_s=0.22, cold_open=False)
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_burlap, k=idx + 80, seed=0.23, vel=0.82 + 0.07 * idx), tb + 0.012, gain=0.66, ndc_x=ndc_bh, dist_m=dist_bh, room_key=ROOM)
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_shred, k=idx + 90, seed=0.51, vel=0.78 + 0.07 * idx), tb + 0.015, gain=0.42, ndc_x=ndc_bh, dist_m=dist_bh, room_key=ROOM)
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_dirt, k=idx + 100, seed=0.79, vel=0.76 + 0.08 * idx), tb + 0.022, gain=0.40, ndc_x=ndc_bh + 0.10, dist_m=dist_bh, room_key=ROOM)

    # 7. BEAT 6: DEDUPED SAND WATERFALL (f1044..1172) + SLOW-MO SILICA-GEYSER (f1044) + HEAVY BURLAP SLUMP (f1172)
    t_pour0, t_pour1 = _t("sand_pour_start"), _t("sack_collapse_end")
    ndc_p0, dist_p0 = _sp(C.BAG_HOLE_POS, float(C.EV["sand_pour_start"]))
    # Crisp rubberband slow-mo sunlit silica-geyser whoosh across f1044..1084 (0.67s)
    rb_geyser2 = rubberband_slowmo_wav(load_foley("sand_pour_granular_loop.wav", bp=(320.0, 5800.0), dur=0.22, fade_in=0.002, auto_trim=False), tempo=0.25, pitch=0.65, transients="crisp")[: int(0.68 * SR)]
    rb_tear2 = rubberband_slowmo_wav(load_foley("burlap_tear_0ms.wav", bp=(240.0, 4800.0), dur=0.14, fade_in=0.002), tempo=0.28, pitch=0.68, transients="crisp")[: int(0.46 * SR)]
    place_spatial_cue(foley_buf, rev_buf, load_foley("burlap_tear_0ms.wav", rate=0.96, bp=(220.0, 5200.0), dur=0.30, fade_in=0.0005), t_pour0, gain=0.68, ndc_x=ndc_p0, dist_m=dist_p0, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, rb_geyser2, t_pour0 + 0.008, gain=0.60, ndc_x=ndc_p0 + 0.10, dist_m=dist_p0, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, rb_tear2, t_pour0 + 0.025, gain=0.40, ndc_x=ndc_p0 - 0.08, dist_m=dist_p0, room_key=ROOM)
    # Single clean layered granular sand waterfall (`sand_pour_granular_loop.wav` + fine quartz shimmer)
    ndc_pk, dist_pk = _sp(C.BAG_HOLE_POS, float(C.EV["sand_pour_peak"]))
    pour_dur = max(0.3, t_pour1 - t_pour0 + 0.10)
    sand_flow = load_foley("sand_pour_granular_loop.wav", rate=1.02, bp=(360.0, 6200.0), dur=pour_dur, fade_in=0.10, fade_out=0.20, auto_trim=False)
    place_spatial_cue(foley_buf, rev_buf, sand_flow, t_pour0 + 0.04, gain=0.64, ndc_x=ndc_pk, dist_m=dist_pk, room_key=ROOM, wet_scale=0.65)
    place_bed(foley_buf, "debris_fall_dirt.wav", t_pour0 + 0.12, t_pour1 + 0.06, gain=0.085, lo=1100.0, hi=5800.0, fade_s=0.18, rate=1.14)

    # Heavy burlap slump at sack_collapse_end (f1172 / 19.533s)
    ndc_cl, dist_cl = _sp((C.X_BAG, C.Y_BAG_FRONT, C.Z_BENCH + 0.045), float(C.EV["sack_collapse_end"]))
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.74, lp=440.0, dur=0.28, fade_in=0.001), t_pour1, gain=0.78, ndc_x=ndc_cl, dist_m=dist_cl, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("burlap_tear_0ms.wav", rate=0.72, lp=1800.0, dur=0.36, fade_in=0.008), t_pour1 + 0.004, gain=0.62, ndc_x=ndc_cl, dist_m=dist_cl, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("fabric_whip_flapping.wav", rate=0.76, lp=1400.0, dur=0.38, fade_in=0.012), t_pour1 + 0.014, gain=0.50, ndc_x=ndc_cl + 0.06, dist_m=dist_cl, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("sand_pour_granular_loop.wav", rate=0.92, bp=(420.0, 3800.0), dur=0.32, fade_in=0.010, fade_out=0.14, auto_trim=False), t_pour1 + 0.028, gain=0.36, ndc_x=ndc_cl - 0.06, dist_m=dist_cl, room_key=ROOM)

    # 8. BEAT 6B SHOCK HEADSHOT FINALE: HERO DREAD (f1200) -> 0ms 9mm GUNSHOT (f1240) + ZIP + IMPACT THWACK (f1244/1248)
    ndc_sh, dist_sh = _sp(C.HERO_EYES_WORLD, float(C.EV["hero_shock"]))
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=0.80, bp=(180.0, 1800.0), dur=0.22, fade_in=0.010), _t("hero_shock"), gain=0.22, ndc_x=ndc_sh, dist_m=dist_sh, room_key=ROOM)

    t_hs_fire, t_hs_imp, t_hs_exit = _t("headshot_fire"), _t("headshot_impact"), _t("headshot_exit")
    _place_range_gunshot(hero_buf, foley_buf, rev_buf, t_hs_fire, seed=317, pan=-0.04, gain=1.02, brass_delay_s=0.24, cold_open=True)
    hs_zip = doppler_lpf_sweep(load_foley("bullet_whizz.wav", hp=1400.0, dur=0.14, fade_in=0.0005, fade_out=0.02), 14500.0, 950.0, 12500.0, -0.18, 0.18, 1.22, 0.88)
    mix_into_buffer(foley_buf, hs_zip, int(round((t_hs_fire + 0.012) * SR)), gain=0.72)

    ndc_hi, dist_hi = _sp(C.HERO_HEAD_CENTER, float(C.EV["headshot_impact"]))
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.92, lp=920.0, dur=0.26, fade_in=0.0004), t_hs_imp, gain=0.98, ndc_x=ndc_hi, dist_m=dist_hi, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=1.08, bp=(220.0, 4400.0), dur=0.18, fade_in=0.0004), t_hs_imp, gain=0.90, ndc_x=ndc_hi, dist_m=dist_hi, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("resin_shatter_dense_0ms.wav", rate=1.12, bp=(850.0, 6800.0), dur=0.14, fade_in=0.0003), t_hs_imp + 0.002, gain=0.62, ndc_x=ndc_hi, dist_m=dist_hi, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hs_imp + 0.003, gain=0.64, rate=0.86, hp=32.0, lp=85.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.003)

    place_spatial_cue(foley_buf, rev_buf, load_foley("paper_shred_pop_0ms.wav", rate=1.14, bp=(550.0, 6200.0), dur=0.12, fade_in=0.0004), t_hs_exit, gain=0.52, ndc_x=ndc_hi + 0.06, dist_m=dist_hi, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("bullet_whizz.wav", rate=1.16, hp=1800.0, dur=0.12, fade_in=0.0005), t_hs_exit + 0.004, gain=0.42, ndc_x=ndc_hi + 0.14, dist_m=dist_hi, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.72, lp=360.0, dur=0.30, fade_in=0.002), t_hs_exit + 0.30, gain=0.58, ndc_x=ndc_hi, dist_m=dist_hi, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=0.78, lp=1400.0, dur=0.28, fade_in=0.006), t_hs_exit + 0.32, gain=0.32, ndc_x=ndc_hi, dist_m=dist_hi, room_key=ROOM)

    # 9. UNIFIED OPEN-RANGE FDN (RT60=0.78s, 32ms pre-delay) + OUTDOOR RANGE AMBIENCE + EXACT 300ms SILENCE LOCK
    wet_room = convolve_room_bus(rev_buf, room_key=ROOM, sr=SR, climax_sil=sil_win)
    foley_buf = (foley_buf + wet_room).astype(np.float32)
    zero_silence_window(hero_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    zero_silence_window(foley_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    amb_buf = build_room_ambience_bed(ROOM, C.DURATION_S, climax_sil=sil_win, sr=SR, episode_samples_dir=AUDIO_DIR / "samples")

    pk_h = _write_clean_wav(hero_buf, out_wav, preserve_0ms=True)
    pk_f = _write_clean_wav(foley_buf, FOLEY_WAV, preserve_0ms=False)
    pk_a = _write_clean_wav(amb_buf, AMB_WAV, preserve_0ms=False)
    print(f"[gen_sfx] S3-17 V6 Real CC0 Foley + Shock Headshot ({C.DURATION_S:.2f}s) -> {out_wav.name} (hero={pk_h:.2f}, foley={pk_f:.2f}, amb={pk_a:.4f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
