"""gen_sfx.py — S3-13 V6 100% Real CC0 Cinema Foley, 3D Spatial Acoustics & Loft Tech Studio FDN Bus (<= 310L)."""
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
import p13_contract as C  # noqa: E402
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
ROOM = "studio_loft"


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
    """Build S3-13 V5 split Hero SFX, Foley+Loft FDN Return, and Tech-Studio Ambience stems (0 synth violations)."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(V.DURATION_S * SR))
    hero_buf = np.zeros((n_tot, 2), dtype=np.float32)
    foley_buf = np.zeros((n_tot, 2), dtype=np.float32)
    rev_buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_sil0 = _t("bgm_silence_start", 1086)   # 18.1000s
    t_hit = _t("bullet_stop", 1098)          # 18.3000s
    t_res = _t("bgm_resume", 1104)           # 18.4000s
    sil_win = (t_sil0, t_hit - 0.006)        # 18.1000..18.2940s pure breath right into f1098!
    lipo_pos = (-0.012, C.Y_BATT2_SHOT1 + 0.009, C.Z_LINE + 0.012)

    # 1. SHOT 1 HOOK (0.000s, cold_open=True): 4-layer 9mm Glock + wood-floor brass + Doppler Bullet-Cam
    t_br1 = _t("brass_casing_1", 16)
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, 0.000, caliber="9mm", surface=ROOM, cold_open=True,
        seed=1, pan=-0.06, gain=0.98, room_key=ROOM, brass_delay_s=t_br1,
    )
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=1.34, bp=(250.0, 950.0), dur=0.065, fade_in=0.0005), t_br1, gain=0.22, ndc_x=0.22, dist_m=1.10, room_key=ROOM)
    bc1 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.44, fade_in=0.004), 16000.0, 850.0, 14000.0, -0.56, 0.52, 1.18, 0.84)
    mix_into_buffer(foley_buf, bc1, int(round(0.28 * SR)), gain=0.46)

    # 2. LAPTOP #1 PUNCH-THROUGH (lap1_hit=f156): LCD glass + PCB snap + CNC aluminum clang + sub
    t_l1 = _t("lap1_hit", 156)
    ndc_l1, dist_l1 = _sp((0.0, C.Y_LAP1_SHOT1, C.Z_LINE), 156.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("lcd_glass_crackle_0ms.wav", rate=1.08, hp=1100.0, dur=0.24, fade_in=0.0004), t_l1, gain=0.74, ndc_x=ndc_l1, dist_m=dist_l1, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("pcb_snap_crackle_0ms.wav", rate=1.04, bp=(320.0, 6200.0), dur=0.22, fade_in=0.0004), t_l1 + 0.002, gain=0.68, ndc_x=ndc_l1 + 0.08, dist_m=dist_l1, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_impact_clang.wav", rate=1.28, bp=(280.0, 5200.0), dur=0.22, fade_in=0.0004), t_l1 + 0.004, gain=0.72, ndc_x=ndc_l1 - 0.06, dist_m=dist_l1, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_l1 + 0.005, gain=0.44, rate=0.92, hp=32.0, lp=85.0, offset_s=0.20, dur=0.22, auto_trim=False, fade_in=0.003)

    # 3. FIX V4 BUG — BEAT 1C Li-Po BATTERY HISS + FLARE IGNITE AT EXACT f238 (3.967s, was missing until f372!)
    t_flr = 238.0 / float(V.FPS)
    ndc_fl, dist_fl = _sp(lipo_pos, 238.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("gas_hiss_pressurized.wav", rate=1.18, bp=(720.0, 6200.0), dur=0.82, fade_in=0.005, fade_out=0.08), t_flr, gain=0.42, ndc_x=ndc_fl, dist_m=dist_fl, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("fire_whoosh_ignite.wav", rate=1.14, bp=(150.0, 4200.0), dur=0.58, fade_in=0.004, fade_out=0.08), t_flr + 0.008, gain=0.52, ndc_x=ndc_fl + 0.06, dist_m=dist_fl, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("electric_spark_zap.wav", rate=1.24, hp=850.0, dur=0.24, fade_in=0.0005), t_flr + 0.016, gain=0.40, ndc_x=ndc_fl - 0.08, dist_m=dist_fl, room_key=ROOM)

    # 4. LAPTOP #2 PUNCH-THROUGH (lap2_hit=f264) + RUBBERBAND SLOW-MO GLASS/PCB SHARD BURST
    t_l2 = _t("lap2_hit", 264)
    ndc_l2, dist_l2 = _sp((0.0, C.Y_LAP2_SHOT1, C.Z_LINE), 264.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("lcd_glass_crackle_0ms.wav", rate=0.96, hp=1000.0, dur=0.26, fade_in=0.0004), t_l2, gain=0.72, ndc_x=ndc_l2, dist_m=dist_l2, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("pcb_snap_crackle_0ms.wav", rate=0.94, bp=(280.0, 5800.0), dur=0.24, fade_in=0.0004), t_l2 + 0.003, gain=0.68, ndc_x=ndc_l2 - 0.08, dist_m=dist_l2, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_tear_rupture.wav", rate=1.20, bp=(240.0, 4600.0), dur=0.26, fade_in=0.0005), t_l2 + 0.005, gain=0.66, ndc_x=ndc_l2 + 0.06, dist_m=dist_l2, room_key=ROOM)
    shards2 = rubberband_slowmo_wav(load_foley("lcd_glass_crackle_0ms.wav", bp=(480.0, 6800.0), dur=0.16, fade_in=0.001), tempo=0.28, pitch=0.72, transients="crisp")[: int(0.46 * SR)]
    place_spatial_cue(foley_buf, rev_buf, shards2, t_l2 + 0.014, gain=0.38, ndc_x=ndc_l2 + 0.14, dist_m=dist_l2, room_key=ROOM)

    # 5. LITHIUM POUCH SLICE (battery_slice=f372) + THERMAL RUNAWAY (f480/f528/f576)
    t_bat = _t("battery_slice", 372)
    ndc_b, dist_b = _sp(lipo_pos, 372.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_tear_rupture.wav", rate=1.42, bp=(520.0, 6200.0), dur=0.22, fade_in=0.0006), t_bat, gain=0.58, ndc_x=ndc_b, dist_m=dist_b, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("pcb_snap_crackle_0ms.wav", rate=1.18, bp=(420.0, 6200.0), dur=0.20, fade_in=0.0005), t_bat + 0.004, gain=0.48, ndc_x=ndc_b + 0.10, dist_m=dist_b, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("gas_hiss_pressurized.wav", rate=1.12, bp=(680.0, 5600.0), dur=0.70, fade_in=0.008, fade_out=0.08), t_bat + 0.016, gain=0.40, ndc_x=ndc_b - 0.08, dist_m=dist_b, room_key=ROOM)

    t_spk, t_smk, t_fir = _t("short_spark", 480), _t("smoke_vent", 528), _t("fire_jet", 576)
    ndc_tr, dist_tr = _sp(lipo_pos, 528.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("electric_spark_zap.wav", rate=1.12, hp=450.0, dur=0.30, fade_in=0.0004), t_spk, gain=0.66, ndc_x=ndc_tr - 0.08, dist_m=dist_tr, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("electric_taser_arc.wav", rate=1.18, bp=(520.0, 5800.0), dur=0.36, fade_in=0.002), t_spk + 0.024, gain=0.44, ndc_x=ndc_tr + 0.10, dist_m=dist_tr, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("smoke_hiss_vent.wav", rate=1.08, bp=(420.0, 4800.0), dur=1.35, fade_in=0.014, fade_out=0.10), t_smk, gain=0.42, ndc_x=ndc_tr + 0.06, dist_m=dist_tr, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("fire_whoosh_ignite.wav", rate=1.02, bp=(120.0, 3800.0), dur=0.84, fade_in=0.004, fade_out=0.09), t_fir, gain=0.68, ndc_x=ndc_tr, dist_m=dist_tr, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("fire_crackle_loop.wav", rate=1.10, bp=(380.0, 5200.0), dur=1.05, fade_in=0.020, fade_out=0.10), t_fir + 0.060, gain=0.40, ndc_x=ndc_tr + 0.10, dist_m=dist_tr, room_key=ROOM)

    # 6. COAXIAL TIME REWIND (rewind_start=f646..rewind_end=f704): reversed whooshes -> dry Glock slide
    t_rew0, t_rew1 = _t("rewind_start", 646), _t("rewind_end", 704)
    place_foley(foley_buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.52, rate=1.22, bp=(220.0, 4800.0), dur=0.44, pan=-0.16)
    _place_rev_whoosh(foley_buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.14, 0.58, 1.24, (260.0, 5200.0), 0.44)
    _place_rev_whoosh(foley_buf, "fire_whoosh_ignite.wav", t_rew0 + 0.36, 0.46, 1.36, (280.0, 4600.0), 0.42)
    place_foley(foley_buf, "gun_cock_slide.wav", t_rew1 - 0.08, gain=0.64, rate=1.16, hp=320.0, dur=0.16, pan=-0.18, fade_in=0.0008)

    # 7. 3-LAPTOP TIGHT CNC ALUMINUM STACK SLAM (f708..768): golden-ratio varied camera-locked 3D clanks!
    t_st0, t_st1 = _t("stack_start", 708), _t("stack_lock", 768)
    base_clnk = load_foley("metal_clank_heavy.wav", bp=(220.0, 4400.0), dur=0.20, fade_in=0.0008)
    base_ltch = load_foley("metal_latch_snap.wav", hp=380.0, dur=0.13, fade_in=0.0006)
    base_plst = load_foley("plastic_shell_clack_0ms.wav", bp=(300.0, 4800.0), dur=0.14, fade_in=0.0006)
    for idx in range(3):
        u = idx / 2.0
        ti = t_st0 + u * (t_st1 - t_st0 - 0.05)
        ndc_i, dist_i = _sp(C.stack_laptop_pos_at(idx, ti * V.FPS), ti * V.FPS)
        vel_i = 0.78 + 0.22 * u
        place_spatial_cue(hero_buf, rev_buf, vary_foley(base_clnk, k=idx, seed=0.23, vel=vel_i), ti, gain=0.70, ndc_x=ndc_i, dist_m=dist_i, room_key=ROOM)
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_ltch, k=idx + 7, seed=0.47, vel=vel_i), ti + 0.006, gain=0.52, ndc_x=ndc_i, dist_m=dist_i, room_key=ROOM)
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_plst, k=idx + 13, seed=0.71, vel=vel_i), ti + 0.010, gain=0.42, ndc_x=ndc_i, dist_m=dist_i, room_key=ROOM)

    # 8. SHOT 2 (shot2_fire=f780, SPEECH-FREE GAP!): 4-layer 9mm Glock + wood brass + Doppler Bullet-Cam
    t_s2, t_br2 = _t("shot2_fire", 780), _t("brass_casing_2", 794)
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_s2, caliber="9mm", surface=ROOM, cold_open=False,
        seed=2, pan=0.06, gain=0.96, room_key=ROOM, brass_delay_s=t_br2 - t_s2,
    )
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=1.38, bp=(250.0, 950.0), dur=0.065, fade_in=0.0005), t_br2, gain=0.22, ndc_x=-0.22, dist_m=1.10, room_key=ROOM)
    bc2 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.46, fade_in=0.003), 18000.0, 650.0, 15000.0, 0.56, -0.58, 1.20, 0.80)
    mix_into_buffer(foley_buf, bc2, int(round(_t("bullet_cam_2", 798) * SR)), gain=0.56)

    # 9. X-RAY CNC ALUMINUM FLATTENING SUB-SPACE (f830..1024, 0% REVERB, +3dB@120Hz MACRO PROXIMITY!)
    t_xr0, t_xr1 = _t("xray_start", 830), _t("xray_end", 1024)
    place_bed(foley_buf, "underwater_rumble.wav", t_xr0, t_xr1, gain=0.042, lo=38.0, hi=160.0, fade_s=0.16, rate=0.78)
    place_bed(foley_buf, "smoke_hiss_vent.wav", t_xr0 + 0.10, t_xr1, gain=0.032, lo=420.0, hi=3000.0, fade_s=0.16, rate=0.92)
    xr_clng = load_foley("metal_impact_clang.wav", bp=(240.0, 4400.0), dur=0.18, fade_in=0.0006)
    xr_scpe = load_foley("metal_scrape_slide.wav", bp=(320.0, 3600.0), dur=0.26, fade_in=0.003)
    xr_pcb = load_foley("pcb_snap_crackle_0ms.wav", bp=(340.0, 5600.0), dur=0.16, fade_in=0.0005)
    for ki, (ev_k, df, vel_x, pan_x) in enumerate((("stack_entry", 834, 0.96, -0.22), ("shell2_hit", 930, 0.84, 0.22))):
        tx = _t(ev_k, df)
        place_spatial_cue(foley_buf, None, vary_foley(xr_clng, k=ki + 20, seed=0.31, vel=vel_x), tx, gain=0.46, ndc_x=pan_x, dist_m=0.24, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
        place_spatial_cue(foley_buf, None, vary_foley(xr_pcb, k=ki + 25, seed=0.53, vel=vel_x), tx + 0.004, gain=0.40, ndc_x=-pan_x, dist_m=0.24, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
        place_spatial_cue(foley_buf, None, vary_foley(xr_scpe, k=ki + 30, seed=0.67, vel=vel_x), tx + 0.012, gain=0.34, ndc_x=pan_x * 0.6, dist_m=0.24, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    # Beat 5 Shell #3 pre-impact aluminum shear (f1054) + offset-sliced tension riser peaking 15ms pre-silence!
    t_sh3 = _t("shell3_hit", 1054)
    ndc_s3, dist_s3 = _sp((0.0, C.Y_LAP3_FRONT, C.Z_LINE), 1054.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_impact_clang.wav", rate=0.86, bp=(220.0, 4200.0), dur=0.22, fade_in=0.0006), t_sh3, gain=0.56, ndc_x=ndc_s3, dist_m=dist_s3, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("pcb_snap_crackle_0ms.wav", rate=0.88, bp=(300.0, 5200.0), dur=0.20, fade_in=0.0005), t_sh3 + 0.005, gain=0.46, ndc_x=ndc_s3 + 0.10, dist_m=dist_s3, room_key=ROOM)
    place_foley(foley_buf, "cinema_riser_tension.wav", t_sil0 - 1.46, gain=0.44, rate=1.00, bp=(160.0, 3400.0), offset_s=0.95, dur=1.44, fade_in=0.08, fade_out=0.012, auto_trim=False)

    # 10. DEDUPED CLIMAX f1098 SHELL #3 DEAD-STOP (single authoritative 4-layer crunch) + f1104 SUB DROP
    ndc_c, dist_c = _sp((0.0, C.Y_BULLET_STOP, C.Z_LINE), 1098.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("lcd_glass_crackle_0ms.wav", rate=1.06, hp=420.0, dur=0.26, fade_in=0.0004), t_hit, gain=0.88, ndc_x=ndc_c - 0.08, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_clank_heavy.wav", rate=0.78, lp=2600.0, dur=0.28, fade_in=0.0005), t_hit + 0.002, gain=0.94, ndc_x=ndc_c + 0.06, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("car_crash_crunch.wav", rate=1.14, bp=(180.0, 4200.0), dur=0.24, fade_in=0.0006), t_hit + 0.003, gain=0.74, ndc_x=ndc_c, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=0.80, lp=620.0, dur=0.22, fade_in=0.0006), t_hit + 0.004, gain=0.78, ndc_x=ndc_c, dist_m=dist_c, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hit + 0.004, gain=0.78, rate=0.86, hp=32.0, lp=84.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.003)
    spall3 = rubberband_slowmo_wav(load_foley("pcb_snap_crackle_0ms.wav", bp=(360.0, 6200.0), dur=0.14, fade_in=0.001), tempo=0.28, pitch=0.72, transients="crisp")[: int(0.42 * SR)]
    place_spatial_cue(foley_buf, rev_buf, spall3, t_hit + 0.012, gain=0.44, ndc_x=ndc_c + 0.14, dist_m=dist_c, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_res, gain=0.78, rate=0.86, hp=32.0, lp=165.0, offset_s=0.20, dur=0.42, auto_trim=False, fade_in=0.003)
    place_spatial_cue(foley_buf, rev_buf, load_foley("airbag_pop_deploy.wav", rate=1.36, bp=(260.0, 4600.0), dur=0.14, fade_in=0.0006), t_res + 0.004, gain=0.38, ndc_x=0.08, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("gas_hiss_pressurized.wav", rate=1.16, bp=(720.0, 6200.0), dur=0.52, fade_in=0.008, fade_out=0.08), t_res + 0.016, gain=0.30, ndc_x=0.10, dist_m=dist_c, room_key=ROOM)

    # 11. ACT 5 RELIEF (stare f1156) -> SUDDEN V6 SHOCK HEADSHOT (f1238=20.633s fire, f1242 impact, f1246 exit!)
    t_st = _t("stare_beat", 1156)
    ndc_st, dist_st = _sp((0.0, C.Y_STACK_BACK, C.Z_LINE), 1156.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.68, bp=(820.0, 6200.0), dur=0.10, fade_in=0.0005), t_st, gain=0.42, ndc_x=ndc_st - 0.10, dist_m=dist_st, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("plastic_shell_clack_0ms.wav", rate=1.32, bp=(480.0, 5600.0), dur=0.14, fade_in=0.0005), t_st + 0.09, gain=0.36, ndc_x=ndc_st + 0.14, dist_m=dist_st, room_key=ROOM)

    t_hs = _t("headshot_fire", 1238)       # 20.6333s (0ms shock gunshot right after "You'll survive." & 20.62s BGM cut!)
    t_imp = _t("headshot_impact", 1242)    # 20.7000s (sharp non-gore head-snap thwack)
    t_ext = _t("headshot_exit", 1246)      # 20.7667s (supersonic exit shock-pop)
    ndc_hs, dist_hs = _sp(C.HERO_HEAD_CENTER, 1242.0)
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_hs, caliber="9mm", surface=ROOM, cold_open=True,
        seed=3, pan=-0.28, gain=1.02, room_key=ROOM, brass_delay_s=0.22,
    )
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=1.36, bp=(260.0, 980.0), dur=0.065, fade_in=0.0005), t_hs + 0.22, gain=0.20, ndc_x=-0.26, dist_m=1.15, room_key=ROOM)
    zip_hs = doppler_lpf_sweep(load_foley("bullet_whizz.wav", rate=1.28, bp=(900.0, 9500.0), dur=0.16, fade_in=0.0005, fade_out=0.03), 16000.0, 1400.0, 14000.0, -0.78, 0.78, 1.16, 0.86)
    mix_into_buffer(hero_buf, zip_hs, int(round((t_hs + 0.014) * SR)), gain=0.68)
    place_spatial_cue(hero_buf, rev_buf, load_foley("card_deal_slap_0ms.wav", rate=0.86, bp=(420.0, 7200.0), dur=0.12, fade_in=0.0003), t_imp, gain=0.86, ndc_x=ndc_hs, dist_m=dist_hs, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=1.08, bp=(110.0, 3200.0), dur=0.22, fade_in=0.0004), t_imp + 0.002, gain=0.90, ndc_x=ndc_hs, dist_m=dist_hs, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.92, lp=520.0, dur=0.24, fade_in=0.0008), t_imp + 0.004, gain=0.72, ndc_x=ndc_hs, dist_m=dist_hs, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_imp + 0.004, gain=0.74, rate=0.88, hp=32.0, lp=88.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.002)
    place_spatial_cue(foley_buf, rev_buf, load_foley("airbag_pop_deploy.wav", rate=1.44, bp=(320.0, 6200.0), dur=0.16, fade_in=0.0004), t_ext, gain=0.46, ndc_x=0.42, dist_m=dist_hs, room_key=ROOM)

    # 12. UNIFIED SINGLE STUDIO-LOFT FDN BUS (RT60 0.52s) + CONTINUOUS STUDIO AMBIENCE + PRE-CATCH SILENCE LOCK
    wet_room = convolve_room_bus(rev_buf, room_key=ROOM, sr=SR, climax_sil=sil_win)
    foley_buf = (foley_buf + wet_room).astype(np.float32)
    zero_silence_window(hero_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    zero_silence_window(foley_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    amb_buf = build_room_ambience_bed(ROOM, V.DURATION_S, climax_sil=sil_win, sr=SR, episode_samples_dir=AUDIO_DIR / "samples")

    pk_h = _write_clean_wav(hero_buf, out_wav, preserve_0ms=True)
    pk_f = _write_clean_wav(foley_buf, FOLEY_WAV, preserve_0ms=False)
    pk_a = _write_clean_wav(amb_buf, AMB_WAV, preserve_0ms=False)
    print(f"[gen_sfx] S3-13 V6 Real CC0 Foley + Loft FDN -> {out_wav.name} (dur={V.DURATION_S:.2f}s, hero={pk_h:.2f}, foley={pk_f:.2f}, amb={pk_a:.4f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
