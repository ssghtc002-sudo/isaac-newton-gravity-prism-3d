"""gen_sfx.py — S3-21 V6 100% Real CC0 Cinema Foley, 3D Spatial Acoustics & Shock Headshot (23.60s, <= 345L)."""
from __future__ import annotations

import sys, wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_voice as V  # noqa: E402
import p21_contract as C  # noqa: E402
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
ROOM = "workshop"  # Bright concrete/metal ballistic workshop FDN: 11ms pre-delay, RT60 0.88s, 5.0kHz HF damp

POLYCARB_SNAP_F = 218   # Exact polycarbonate front-shell crack sync (+2f post f216 single_nokia_hit)
BOOT_LOCK_F = 1268      # Exact keypad_click_0ms + Nokia 8-bit boot chime sync (21.13..21.65s)


def _t(ev_key: str) -> float:
    return float(C.EV[ev_key]) / float(C.FPS)


def _f_s(frame: float) -> float:
    return float(frame) / float(C.FPS)


def _sp(world_pos: tuple[float, float, float], f: float) -> tuple[float, float]:
    return world_to_spatial_params(world_pos, C.camera_pose_tuple, f)


def _place_rev_foley(buf: np.ndarray, name: str, t_s: float, gain: float, rate: float, bp: tuple[float, float], dur: float) -> None:
    sig = load_foley(name, rate=rate, bp=bp, dur=dur, fade_in=0.014, fade_out=0.008)
    mix_into_buffer(buf, sig[::-1].copy(), int(round(t_s * SR)), gain=gain)


def _build_workshop_ambience(dur_s: float, climax_sil: tuple[float, float]) -> np.ndarray:
    """Continuous stereo `room_tone_workshop_loop.wav` bed (-29.0 LUFS gaps, vocal-pocket dipped, climax-zeroed)."""
    n_tot = int(round(float(dur_s) * SR))
    bed = np.zeros((n_tot, 2), dtype=np.float32)
    place_bed(bed, "room_tone_workshop_loop.wav", 0.0, float(dur_s), gain=1.0, lo=75.0, hi=3600.0, fade_s=0.10, xfade_s=0.28, rate=1.0)
    bed = sosfilt(butter(2, 28.0, btype="highpass", fs=SR, output="sos"), bed, axis=0).astype(np.float32)
    bed -= 0.29 * sosfilt(butter(2, [300.0, 3400.0], btype="bandpass", fs=SR, output="sos"), bed, axis=0).astype(np.float32)
    bed *= float(10.0 ** (-29.0 / 20.0)) / float(np.sqrt(np.mean(bed ** 2) + 1e-12))
    fi, fo = min(n_tot // 6, int(0.10 * SR)), min(n_tot // 6, int(0.14 * SR))
    bed[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    bed[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    zero_silence_window(bed, climax_sil[0], climax_sil[1], fade_out_ms=12.0, fade_in_ms=6.0, sr=SR)
    return bed.astype(np.float32)


def _write_clean_wav(buf: np.ndarray, out_wav: Path, preserve_0ms: bool = False) -> float:
    """Write un-crushed float32 bus to PCM16 WAV (ZERO pre-master `tanh`!)."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    y = np.nan_to_num(buf.copy(), nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
    if not preserve_0ms:
        y = sosfilt(butter(2, 16500.0, btype="lowpass", fs=SR, output="sos"), y, axis=0).astype(np.float32)
    n_fi = int(round((0.0004 if preserve_0ms else 0.006) * SR))
    n_fo = int(round(0.120 * SR))
    y[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    y[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(y))) or 1.0
    if pk > 0.92:
        y *= 0.92 / pk
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(y * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    return float(np.max(np.abs(y)))


def build_sfx_stem(out_wav: Path = SFX_WAV) -> Path:
    """Build S3-21 V5 split Hero SFX, Foley+Workshop FDN Return, and Workshop Ambience stems (0 synth violations)."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(C.DURATION_S * SR))
    hero_buf = np.zeros((n_tot, 2), dtype=np.float32)
    foley_buf = np.zeros((n_tot, 2), dtype=np.float32)
    rev_buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_sil0, t_hit, t_res = _t("bgm_silence_start"), _t("bullet_stop"), _t("bgm_resume")
    sil_win = (t_sil0, t_hit - 0.006)  # 18.3000..18.4940s pure master breath right into f1110 dead-stop!

    # 1. SHOT 1 HOOK (0.000s, cold_open=True): 4-layer 9mm Glock + bench-wood brass bounces + Doppler Bullet-Cam
    t_br1 = _t("brass_casing_1")
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, 0.000, caliber="9mm", surface="workshop_bench", cold_open=True,
        seed=21, pan=-0.06, gain=0.98, room_key=ROOM, brass_delay_s=t_br1,
    )
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=1.24, bp=(250.0, 950.0), dur=0.08, fade_in=0.0005), t_br1, gain=0.26, ndc_x=0.24, dist_m=1.12, room_key=ROOM)
    bc1 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.44, fade_in=0.006), 14500.0, 880.0, 13000.0, -0.52, 0.50, 1.18, 0.84)
    mix_into_buffer(foley_buf, bc1, int(round(0.28 * SR)), gain=0.44)

    # 2. SINGLE NOKIA VICE CLAMP (1.52s) + PIERCE (f216) + EXACT f218 POLYCARBONATE SNAP + EXIT SHRED (f240)
    ndc_v0, dist_v0 = _sp((0.0, C.Y_SINGLE_NOKIA, C.Z_LINE), 92.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.08, bp=(260.0, 4400.0), dur=0.14, fade_in=0.0006), 1.52, gain=0.38, ndc_x=ndc_v0, dist_m=dist_v0, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("plastic_shell_clack_0ms.wav", rate=0.96, bp=(280.0, 4800.0), dur=0.14, fade_in=0.0005), 1.56, gain=0.32, ndc_x=ndc_v0, dist_m=dist_v0, room_key=ROOM)

    t_h1 = _t("single_nokia_hit")
    ndc_h1, dist_h1 = _sp((0.0, C.Y_SINGLE_FRONT, C.Z_LINE), float(C.EV["single_nokia_hit"]))
    place_spatial_cue(hero_buf, rev_buf, load_foley("lcd_glass_crackle_0ms.wav", rate=1.12, hp=1050.0, dur=0.26, fade_in=0.0004), t_h1, gain=0.78, ndc_x=ndc_h1, dist_m=dist_h1, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("car_crash_crunch.wav", rate=1.24, bp=(180.0, 4400.0), dur=0.26, fade_in=0.0005), t_h1 + 0.003, gain=0.72, ndc_x=ndc_h1 + 0.06, dist_m=dist_h1, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("pcb_snap_crackle_0ms.wav", rate=1.08, bp=(320.0, 6200.0), dur=0.26, fade_in=0.0004), t_h1 + 0.006, gain=0.70, ndc_x=ndc_h1 - 0.06, dist_m=dist_h1, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_h1 + 0.004, gain=0.48, rate=0.92, hp=32.0, lp=86.0, offset_s=0.20, dur=0.24, auto_trim=False, fade_in=0.003)
    place_spatial_cue(foley_buf, rev_buf, load_foley("electric_spark_zap.wav", rate=1.18, hp=720.0, dur=0.20, fade_in=0.0005), t_h1 + 0.014, gain=0.46, ndc_x=ndc_h1 + 0.12, dist_m=dist_h1, room_key=ROOM)

    # CRITICAL SYNC FIX: Crisp polycarbonate shell snap locked at exact f218 (3.6333s)!
    t_snap = _f_s(POLYCARB_SNAP_F)
    ndc_sn, dist_sn = _sp((0.0, C.Y_SINGLE_FRONT, C.Z_LINE), float(POLYCARB_SNAP_F))
    place_spatial_cue(hero_buf, rev_buf, load_foley("plastic_shell_clack_0ms.wav", rate=1.18, bp=(380.0, 6800.0), dur=0.24, fade_in=0.0003), t_snap, gain=0.86, ndc_x=ndc_sn, dist_m=dist_sn, room_key=ROOM)

    # Voronoi burst slow-mo shards (f222) + clean rear exit blowout (single_nokia_exit=f240)
    rb_poly = rubberband_slowmo_wav(load_foley("plastic_shell_clack_0ms.wav", bp=(340.0, 6400.0), dur=0.16, fade_in=0.001), tempo=0.28, pitch=0.72, transients="crisp")[: int(0.46 * SR)]
    place_spatial_cue(foley_buf, rev_buf, rb_poly, _f_s(222), gain=0.44, ndc_x=ndc_sn + 0.12, dist_m=dist_sn, room_key=ROOM)
    t_ex1 = _t("single_nokia_exit")
    ndc_ex1, dist_ex1 = _sp((0.0, C.Y_SINGLE_BACK, C.Z_LINE), float(C.EV["single_nokia_exit"]))
    place_spatial_cue(hero_buf, rev_buf, load_foley("glass_shatter_heavy.wav", rate=1.22, bp=(420.0, 6400.0), dur=0.28, fade_in=0.0005), t_ex1, gain=0.60, ndc_x=ndc_ex1 + 0.08, dist_m=dist_ex1, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("debris_fall_dirt.wav", rate=1.30, bp=(380.0, 5600.0), dur=0.34, fade_in=0.002), t_ex1 + 0.030, gain=0.42, ndc_x=ndc_ex1 + 0.16, dist_m=dist_ex1, room_key=ROOM)
    whz1 = doppler_lpf_sweep(load_foley("bullet_whizz.wav", hp=280.0, dur=0.34, fade_in=0.004), 15000.0, 680.0, 14000.0, -0.52, 0.56, 1.22, 0.78)
    mix_into_buffer(foley_buf, whz1, int(round((t_ex1 + 0.012) * SR)), gain=0.46)

    # 3. BEAT 2 PCB SHRED MACRO (pcb_shred_peak=f360 / 6.000s): cracked PCB + sparking traces + bench keycap clacks
    t_pcb = _t("pcb_shred_peak")
    ndc_p2, dist_p2 = _sp((0.0, C.Y_SINGLE_BACK, C.Z_LINE), float(C.EV["pcb_shred_peak"]))
    place_spatial_cue(foley_buf, rev_buf, load_foley("pcb_snap_crackle_0ms.wav", rate=1.14, bp=(360.0, 6400.0), dur=0.34, fade_in=0.0006), t_pcb, gain=0.56, ndc_x=ndc_p2 - 0.06, dist_m=dist_p2, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("electric_spark_zap.wav", rate=1.28, hp=780.0, dur=0.18, fade_in=0.0005), t_pcb + 0.024, gain=0.40, ndc_x=ndc_p2 + 0.10, dist_m=dist_p2, room_key=ROOM)
    kp_base = load_foley("keypad_click_0ms.wav", bp=(480.0, 6400.0), dur=0.11, fade_in=0.0004)
    for ki, dt_k in enumerate((0.18, 0.34, 0.48)):
        place_spatial_cue(foley_buf, rev_buf, vary_foley(kp_base, k=ki + 3, seed=0.29, vel=0.76 - 0.14 * ki), t_pcb + dt_k, gain=0.36, ndc_x=0.12 + 0.08 * ki, dist_m=dist_p2 + 0.12, room_key=ROOM)

    # 4. BEAT 3A COAXIAL TIME REWIND (f491..540): reversed shell/PCB/whoosh suction slamming into dry Glock slide
    t_rew0, t_rew1 = _t("rewind_start"), _t("rewind_end")
    place_foley(foley_buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.52, rate=1.22, bp=(220.0, 4800.0), dur=0.44, pan=-0.16)
    _place_rev_foley(foley_buf, "plastic_shell_clack_0ms.wav", t_rew0 + 0.06, 0.56, 1.24, (340.0, 6200.0), 0.28)
    _place_rev_foley(foley_buf, "pcb_snap_crackle_0ms.wav", t_rew0 + 0.16, 0.52, 1.28, (360.0, 6000.0), 0.30)
    _place_rev_foley(foley_buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.28, 0.60, 1.24, (260.0, 5200.0), 0.44)
    place_foley(foley_buf, "gun_cock_slide.wav", t_rew1 - 0.06, gain=0.66, rate=1.16, hp=320.0, dur=0.16, pan=-0.16, fade_in=0.0008)

    # 5. BEAT 3B 4-NOKIA TIGHT STACK & BENCH VICE CLAMP (stack_start=f544..stack_lock=f616)
    t_st0, t_st1 = _t("stack_start"), _t("stack_lock")
    base_plst = load_foley("plastic_shell_clack_0ms.wav", bp=(260.0, 5600.0), dur=0.16, fade_in=0.0005)
    base_thmp = load_foley("punch_hit_heavy.wav", lp=640.0, dur=0.14, fade_in=0.0008)
    for idx in range(4):
        u = idx / 3.0
        ti = t_st0 + u * (t_st1 - t_st0 - 0.10)
        ndc_i, dist_i = _sp(C.stack_nokia_pos_at(idx, ti * C.FPS), ti * C.FPS)
        vel_i = 0.74 + 0.26 * u
        place_spatial_cue(hero_buf, rev_buf, vary_foley(base_plst, k=idx + 12, seed=0.19, vel=vel_i), ti, gain=0.74, ndc_x=ndc_i, dist_m=dist_i, room_key=ROOM)
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_thmp, k=idx + 22, seed=0.43, vel=vel_i), ti + 0.004, gain=0.46, ndc_x=ndc_i, dist_m=dist_i, room_key=ROOM)
    ndc_lk, dist_lk = _sp((0.0, C.Y_STACK_FRONT, C.Z_LINE), float(C.EV["stack_lock"]))
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_scrape_slide.wav", rate=1.24, bp=(320.0, 4400.0), dur=0.15, fade_in=0.001), t_st1 - 0.05, gain=0.44, ndc_x=ndc_lk - 0.08, dist_m=dist_lk, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_clank_heavy.wav", rate=1.12, bp=(180.0, 4000.0), dur=0.18, fade_in=0.0006), t_st1, gain=0.72, ndc_x=ndc_lk, dist_m=dist_lk, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.18, hp=380.0, dur=0.12, fade_in=0.0005), t_st1 + 0.008, gain=0.52, ndc_x=ndc_lk + 0.08, dist_m=dist_lk, room_key=ROOM)

    # 6. BEAT 4A SHOT 2 (shot2_fire=f646, SPEECH-FREE GAP!): 4-layer 9mm Glock + bench brass + Doppler Bullet-Cam
    t_s2, t_br2 = _t("shot2_fire"), _t("brass_casing_2")
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_s2, caliber="9mm", surface="workshop_bench", cold_open=False,
        seed=42, pan=0.06, gain=0.96, room_key=ROOM, brass_delay_s=t_br2 - t_s2,
    )
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=1.28, bp=(250.0, 950.0), dur=0.08, fade_in=0.0005), t_br2, gain=0.24, ndc_x=-0.24, dist_m=1.12, room_key=ROOM)
    bc2 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.46, fade_in=0.006), 14500.0, 680.0, 13500.0, 0.50, -0.52, 1.20, 0.80)
    mix_into_buffer(foley_buf, bc2, int(round(_t("bullet_cam_2") * SR)), gain=0.44)

    # 7. BEATS 4B & 4C X-RAY SHELLS/BATTERIES/STEEL SUB-SPACE (f710..984, 0% ROOM REVERB, +3dB@120Hz PROXIMITY!)
    t_xr0, t_xr1 = _t("xray_start"), _t("xray_end")
    place_bed(foley_buf, "underwater_rumble.wav", t_xr0, t_xr1, gain=0.042, lo=38.0, hi=160.0, fade_s=0.16, rate=0.78)
    place_bed(foley_buf, "smoke_hiss_vent.wav", t_xr0, t_xr1, gain=0.034, lo=360.0, hi=2600.0, fade_s=0.16, rate=0.88)
    xr_plst = load_foley("plastic_shell_clack_0ms.wav", bp=(260.0, 4800.0), dur=0.14, fade_in=0.0005)
    xr_pcb = load_foley("pcb_snap_crackle_0ms.wav", bp=(320.0, 5600.0), dur=0.14, fade_in=0.0005)
    xr_batt = load_foley("concrete_crush.wav", bp=(180.0, 3200.0), dur=0.16, fade_in=0.0006)
    for si in range(8):
        u = si / 7.0
        ts = t_xr0 + 0.04 + (t_xr1 - t_xr0 - 0.16) * (u ** 1.25)
        vel_x, pan_x = 0.96 - 0.34 * u, (-0.28 if (si % 2 == 0) else 0.28)
        src_x = xr_plst if (si % 3 == 0) else (xr_pcb if (si % 3 == 1) else xr_batt)
        place_spatial_cue(foley_buf, None, vary_foley(src_x, k=si + 40, seed=0.31, pitch_pct=0.042, vel=vel_x), ts, gain=0.38, ndc_x=pan_x, dist_m=0.22, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    # Stamped stainless steel mid-frame impact (steel_frame_hit=f842 / 14.0333s)
    t_stl = _t("steel_frame_hit")
    place_spatial_cue(hero_buf, None, load_foley("metal_impact_clang.wav", rate=1.16, bp=(260.0, 5000.0), dur=0.22, fade_in=0.0004), t_stl, gain=0.56, ndc_x=-0.10, dist_m=0.22, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("metal_tear_rupture.wav", rate=1.22, bp=(320.0, 4800.0), dur=0.20, fade_in=0.0005), t_stl + 0.006, gain=0.44, ndc_x=0.12, dist_m=0.22, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("electric_spark_zap.wav", rate=1.24, hp=760.0, dur=0.18, fade_in=0.0005), t_stl + 0.016, gain=0.38, ndc_x=0.16, dist_m=0.22, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)

    # 8. BEAT 5 PHONE #3 STRAIN (f1032..1096) + OFFSET-SLICED TENSION RISER peaking 15ms before f1098 silence!
    t_str = _f_s(1038)
    place_spatial_cue(foley_buf, rev_buf, load_foley("plastic_shell_clack_0ms.wav", rate=0.72, bp=(180.0, 2400.0), dur=0.34, fade_in=0.012, fade_out=0.025), t_str, gain=0.40, ndc_x=0.06, dist_m=0.38, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=0.74, bp=(220.0, 2200.0), dur=0.38, fade_in=0.014, fade_out=0.025), t_str + 0.14, gain=0.36, ndc_x=-0.06, dist_m=0.38, room_key=ROOM)
    place_foley(foley_buf, "cinema_riser_tension.wav", t_sil0 - 1.46, gain=0.44, rate=1.00, bp=(160.0, 3400.0), offset_s=0.95, dur=1.44, fade_in=0.08, fade_out=0.012, auto_trim=False)

    # 9. DEDUPLICATED CLIMAX PHONE #3 DEAD-STOP (f1110) + RUBBERBAND SHARDS + SINGLE SUB DROP (f1116)
    ndc_c, dist_c = _sp((0.0, C.Y_BULLET_STOP, C.Z_LINE), float(C.EV["bullet_stop"]))
    place_spatial_cue(hero_buf, rev_buf, load_foley("plastic_shell_clack_0ms.wav", rate=0.94, bp=(260.0, 5800.0), dur=0.24, fade_in=0.0004), t_hit, gain=0.92, ndc_x=ndc_c - 0.06, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("lcd_glass_crackle_0ms.wav", rate=1.06, hp=480.0, dur=0.24, fade_in=0.0004), t_hit + 0.002, gain=0.74, ndc_x=ndc_c + 0.08, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_clank_heavy.wav", rate=0.84, lp=2400.0, dur=0.26, fade_in=0.0005), t_hit + 0.003, gain=0.90, ndc_x=ndc_c, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=0.78, lp=620.0, dur=0.24, fade_in=0.0006), t_hit + 0.004, gain=0.84, ndc_x=ndc_c, dist_m=dist_c, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hit + 0.004, gain=0.78, rate=0.85, hp=32.0, lp=84.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.003)
    rb_clx = rubberband_slowmo_wav(load_foley("pcb_snap_crackle_0ms.wav", bp=(340.0, 6200.0), dur=0.14, fade_in=0.001), tempo=0.28, pitch=0.72, transients="crisp")[: int(0.42 * SR)]
    place_spatial_cue(foley_buf, rev_buf, rb_clx, t_hit + 0.010, gain=0.46, ndc_x=ndc_c + 0.14, dist_m=dist_c, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_res, gain=0.78, rate=0.86, hp=32.0, lp=165.0, offset_s=0.20, dur=0.42, auto_trim=False, fade_in=0.003)

    # 10. ACT 5 PHONE #4 LIFT (f1168), BUZZ (f1212/1241), LOCKED f1268 KEYPAD+BOOT CHIME & f1340 SNAKE DOUBLE-BEEP!
    t_lft = _t("phone4_lift")
    ndc_l4, dist_l4 = _sp(C.stack_nokia_pos_at(3, float(C.EV["phone4_lift"])), float(C.EV["phone4_lift"]))
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.18, bp=(320.0, 4800.0), dur=0.14, fade_in=0.0006), t_lft, gain=0.44, ndc_x=ndc_l4 - 0.10, dist_m=dist_l4, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_scrape_slide.wav", rate=1.34, bp=(420.0, 4200.0), dur=0.16, fade_in=0.002), t_lft + 0.06, gain=0.26, ndc_x=ndc_l4 + 0.06, dist_m=dist_l4, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("plastic_shell_clack_0ms.wav", rate=1.10, bp=(300.0, 4600.0), dur=0.12, fade_in=0.001), t_lft + 0.14, gain=0.30, ndc_x=ndc_l4, dist_m=dist_l4, room_key=ROOM)

    # Subtle Phone #4 double vibration buzz synced to p21_v4_upgrade (f1212..1234 & f1241..1260), clean pre-f1268!
    ndc_bz, dist_bz = _sp(C.PHONE4_HERO_POS, 1236.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("machinery_servo.wav", rate=0.88, bp=(115.0, 420.0), dur=0.33, fade_in=0.008, fade_out=0.025, auto_trim=False), _f_s(1212), gain=0.24, ndc_x=ndc_bz, dist_m=dist_bz, room_key=ROOM, wet_scale=0.35)
    place_spatial_cue(foley_buf, rev_buf, load_foley("machinery_servo.wav", rate=0.90, bp=(115.0, 420.0), dur=0.28, fade_in=0.008, fade_out=0.025, auto_trim=False), _f_s(1241), gain=0.22, ndc_x=ndc_bz, dist_m=dist_bz, room_key=ROOM, wet_scale=0.35)

    # CRITICAL SYNC LOCK (+/-1f): Tactile silicone keypad_click_0ms @ EXACT f1268 + Nokia 8-bit boot chime (21.13..21.65s)!
    t_boot = _f_s(BOOT_LOCK_F)
    ndc_bt, dist_bt = _sp(C.PHONE4_HERO_POS, float(BOOT_LOCK_F))
    place_spatial_cue(hero_buf, rev_buf, load_foley("keypad_click_0ms.wav", rate=1.04, bp=(260.0, 6400.0), dur=0.12, fade_in=0.0003), t_boot, gain=0.68, ndc_x=ndc_bt, dist_m=dist_bt, room_key=ROOM, wet_scale=0.45)
    for dt_b, r_b, d_b, g_b in ((0.008, 0.412, 0.105, 0.44), (0.116, 0.520, 0.105, 0.42), (0.224, 0.618, 0.110, 0.44), (0.336, 0.824, 0.185, 0.48)):
        place_spatial_cue(hero_buf, rev_buf, load_foley("nokia_8bit_beep_0ms.wav", rate=r_b, bp=(680.0, 6800.0), dur=d_b, fade_in=0.0004, fade_out=0.012), t_boot + dt_b, gain=g_b, ndc_x=ndc_bt, dist_m=dist_bt, room_key=ROOM, wet_scale=0.55)

    # 11. BEAT 6C SHOCK HEADSHOT (headshot_fire=f1344 / 22.400s): 4-layer 9mm gunshot + supersonic zip + sharp impact thwack!
    t_hs_fire, t_hs_imp, t_hs_exit = _t("headshot_fire"), _t("headshot_impact"), _t("headshot_exit")
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_hs_fire, caliber="9mm", surface="workshop_bench", cold_open=True,
        seed=69, pan=-0.18, gain=1.00, room_key=ROOM, brass_delay_s=0.28,
    )
    zip_hs = doppler_lpf_sweep(load_foley("bullet_whizz.wav", rate=1.28, hp=520.0, dur=0.14, fade_in=0.0005, fade_out=0.012), 16500.0, 950.0, 14000.0, -0.45, 0.25, 1.24, 0.86)
    mix_into_buffer(hero_buf, zip_hs, int(round((t_hs_fire + 0.008) * SR)), gain=0.78)
    place_spatial_cue(foley_buf, rev_buf, load_foley("bullet_cam_whoosh_0ms.wav", rate=1.42, bp=(800.0, 9500.0), dur=0.10, fade_in=0.0004, fade_out=0.012), t_hs_fire + 0.010, gain=0.52, ndc_x=-0.14, dist_m=0.85, room_key=ROOM)

    ndc_hs, dist_hs = _sp(C.HERO_HEAD_CENTER, float(C.EV["headshot_impact"]))
    place_spatial_cue(hero_buf, rev_buf, load_foley("resin_shatter_dense_0ms.wav", rate=1.18, bp=(550.0, 7200.0), dur=0.16, fade_in=0.0003), t_hs_imp, gain=0.84, ndc_x=ndc_hs, dist_m=dist_hs, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=1.08, bp=(110.0, 3200.0), dur=0.22, fade_in=0.0003), t_hs_imp + 0.001, gain=0.96, ndc_x=ndc_hs, dist_m=dist_hs, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=1.16, bp=(160.0, 4200.0), dur=0.18, fade_in=0.0003), t_hs_imp + 0.002, gain=0.88, ndc_x=ndc_hs + 0.04, dist_m=dist_hs, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hs_imp + 0.003, gain=0.62, rate=0.96, hp=34.0, lp=92.0, offset_s=0.20, dur=0.22, auto_trim=False, fade_in=0.002)

    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=1.22, bp=(420.0, 6200.0), dur=0.15, fade_in=0.0004), t_hs_exit, gain=0.58, ndc_x=ndc_hs + 0.14, dist_m=dist_hs, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("bullet_whizz.wav", rate=0.92, bp=(480.0, 8200.0), dur=0.18, fade_in=0.001), t_hs_exit + 0.008, gain=0.42, ndc_x=0.42, dist_m=1.10, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("plastic_shell_clack_0ms.wav", rate=1.02, bp=(280.0, 5200.0), dur=0.14, fade_in=0.0004), t_hs_exit + 0.24, gain=0.38, ndc_x=0.10, dist_m=0.95, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.82, lp=420.0, dur=0.24, fade_in=0.006), t_hs_exit + 0.38, gain=0.32, ndc_x=ndc_hs, dist_m=dist_hs + 0.25, room_key=ROOM)

    # 12. UNIFIED SINGLE WORKSHOP FDN BUS (RT60=0.88s) + CONTINUOUS `room_tone_workshop_loop` BED + SILENCE LOCK
    wet_room = convolve_room_bus(rev_buf, room_key=ROOM, sr=SR, climax_sil=sil_win)
    wm, ws = 0.5 * (wet_room[:, 0] + wet_room[:, 1]), 0.5 * (wet_room[:, 0] - wet_room[:, 1]) * 0.68
    foley_buf = (foley_buf + np.column_stack([wm + ws, wm - ws])).astype(np.float32)
    zero_silence_window(hero_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    zero_silence_window(foley_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    amb_buf = _build_workshop_ambience(C.DURATION_S, climax_sil=sil_win)

    pk_h = _write_clean_wav(hero_buf, out_wav, preserve_0ms=True)
    pk_f = _write_clean_wav(foley_buf, FOLEY_WAV, preserve_0ms=False)
    pk_a = _write_clean_wav(amb_buf, AMB_WAV, preserve_0ms=False)
    print(f"[gen_sfx] S3-21 V6 Real CC0 Foley + Workshop FDN (23.60s, f1268 boot, f1344 shock headshot) -> {out_wav.name} (hero={pk_h:.2f}, foley={pk_f:.2f}, amb={pk_a:.4f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
