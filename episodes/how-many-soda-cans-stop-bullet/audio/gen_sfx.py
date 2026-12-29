"""gen_sfx.py — S3-18 V6 100% Real CC0 Cinema Foley, 3D Patio Spatial Acoustics & Headshot Can Boom (<= 270L)."""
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
import p18_contract as C  # noqa: E402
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


def _t(ev_key: str, default_f: int) -> float:
    return float(V.EV.get(ev_key, default_f)) / float(V.FPS)


def _sp(world_pos: tuple[float, float, float], f: float) -> tuple[float, float]:
    return world_to_spatial_params(world_pos, C.camera_pose_tuple, f)


def _place_rev_foley(buf: np.ndarray, name: str, t_s: float, gain: float, rate: float, bp: tuple[float, float], dur: float) -> None:
    sig = load_foley(name, rate=rate, bp=bp, dur=dur, fade_in=0.015, fade_out=0.008)
    mix_into_buffer(buf, sig[::-1].copy(), int(round(t_s * SR)), gain=gain)


def _build_patio_ambience_bed(dur_s: float, sil_win: tuple[float, float], target_dbfs: float = -28.5) -> np.ndarray:
    """Continuous stereo patio room-tone bed from `room_tone_patio_loop.wav` (vocal-dipped, climax-zeroed)."""
    n_tot = int(round(dur_s * SR))
    bed = np.zeros((n_tot, 2), dtype=np.float32)
    place_bed(bed, "room_tone_patio_loop.wav", 0.0, dur_s, gain=1.0, lo=110.0, hi=5400.0, fade_s=0.10, xfade_s=0.32)
    bed = sosfilt(butter(2, 28.0, btype="highpass", fs=SR, output="sos"), bed, axis=0).astype(np.float32)
    bed -= 0.29 * sosfilt(butter(2, [300.0, 3400.0], btype="bandpass", fs=SR, output="sos"), bed, axis=0).astype(np.float32)
    rms = float(np.sqrt(np.mean(bed ** 2) + 1e-12))
    bed *= float(10.0 ** (target_dbfs / 20.0)) / rms
    fi, fo = min(n_tot // 6, int(0.10 * SR)), min(n_tot // 6, int(0.14 * SR))
    bed[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    bed[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    zero_silence_window(bed, sil_win[0], sil_win[1], fade_out_ms=12.0, fade_in_ms=6.0, sr=SR)
    return bed.astype(np.float32)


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
    """Build S3-18 V5 split Hero SFX, Foley+Patio FDN (`RT60=0.58s, 16ms` slap), and Patio Ambience (0 synth)."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(V.DURATION_S * SR))
    hero_buf = np.zeros((n_tot, 2), dtype=np.float32)
    foley_buf = np.zeros((n_tot, 2), dtype=np.float32)
    rev_buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_sil0 = _t("bgm_silence_start", 1119)   # 18.6500s
    t_hit = _t("bullet_stop", 1131)          # 18.8500s
    t_res = _t("bgm_resume", 1137)           # 18.9500s
    sil_win = (t_sil0, t_hit - 0.006)        # 18.6500..18.8440s pure breath right into f1131!

    # 1. SHOT 1 HOOK (0.000s, cold_open=True): 4-layer 9mm Glock + stone-tile brass + Doppler Bullet-Cam whoosh
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, 0.000, caliber="9mm", surface="patio_stone", cold_open=True,
        seed=1, pan=-0.06, gain=0.98, room_key="patio", brass_delay_s=_t("brass_casing_1", 16),
    )
    bc1 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.44, fade_in=0.004), 16000.0, 900.0, 14000.0, -0.58, 0.52, 1.18, 0.84)
    mix_into_buffer(foley_buf, bc1, int(round(0.26 * SR)), gain=0.48)

    # 2. CAN #1 ENTRY PIERCE (can1_hit=f204): 4-layer aluminum puncture + CO2 pop + splash + clink
    t_c1 = _t("can1_hit", 204)
    ndc_c1, dist_c1 = _sp((0.0, C.can_center_y(0), C.Z_LINE), 204.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.38, hp=1400.0, dur=0.14, fade_in=0.0004), t_c1, gain=0.86, ndc_x=ndc_c1, dist_m=dist_c1, room_key="patio")
    place_spatial_cue(hero_buf, rev_buf, load_foley("airbag_pop_deploy.wav", rate=1.18, bp=(160.0, 4000.0), dur=0.18, fade_in=0.0005), t_c1 + 0.003, gain=0.78, ndc_x=ndc_c1, dist_m=dist_c1, room_key="patio")
    place_spatial_cue(foley_buf, rev_buf, load_foley("pneumatic_release.wav", rate=1.26, bp=(550.0, 6500.0), dur=0.22, fade_in=0.0008), t_c1 + 0.004, gain=0.66, ndc_x=ndc_c1, dist_m=dist_c1, room_key="patio")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_c1 + 0.004, gain=0.46, rate=0.90, hp=32.0, lp=85.0, offset_s=0.20, dur=0.22, auto_trim=False, fade_in=0.003)
    place_spatial_cue(foley_buf, rev_buf, load_foley("water_splash_heavy.wav", rate=1.18, bp=(260.0, 5600.0), dur=0.30, fade_in=0.001), t_c1 + 0.012, gain=0.68, ndc_x=ndc_c1 + 0.08, dist_m=dist_c1, room_key="patio")
    place_spatial_cue(foley_buf, rev_buf, load_foley("soda_can_clink_0ms.wav", rate=1.22, hp=480.0, dur=0.24, fade_in=0.0006), t_c1 + 0.024, gain=0.52, ndc_x=ndc_c1 - 0.06, dist_m=dist_c1, room_key="patio")

    # 3. CANS #2..#9 DOMINO GRENADES (f294..414) + V5 SLOW-MO BACKLIT COLA SWELL (f330..395)
    t_b0, t_b1 = _t("can_burst_start", 294), _t("can9_burst", 414)
    base_pop = load_foley("airbag_pop_deploy.wav", bp=(150.0, 3800.0), dur=0.18, fade_in=0.0005)
    base_tear = load_foley("metal_tear_rupture.wav", hp=540.0, dur=0.16, fade_in=0.0008)
    base_spl = load_foley("water_splash_heavy.wav", bp=(260.0, 5800.0), dur=0.28, fade_in=0.001)
    base_clk = load_foley("soda_can_clink_0ms.wav", hp=520.0, dur=0.20, fade_in=0.0006)
    for idx in range(8):
        u = idx / 7.0
        ti = t_b0 + u * (t_b1 - t_b0)
        ndc_i, dist_i = _sp((0.0, C.can_center_y(idx + 1), C.Z_LINE), ti * V.FPS)
        vel_i = 0.78 + 0.22 * u
        place_spatial_cue(hero_buf, rev_buf, vary_foley(base_pop, k=idx, seed=0.23, vel=vel_i), ti, gain=0.72, ndc_x=ndc_i, dist_m=dist_i, room_key="patio")
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_tear, k=idx + 11, seed=0.41, vel=vel_i), ti + 0.005, gain=0.48, ndc_x=ndc_i, dist_m=dist_i, room_key="patio")
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_spl, k=idx + 23, seed=0.67, vel=vel_i), ti + 0.012, gain=0.66, ndc_x=ndc_i, dist_m=dist_i, room_key="patio")
        if idx % 2 == 1:
            place_spatial_cue(foley_buf, rev_buf, vary_foley(base_clk, k=idx + 37, seed=0.19, vel=vel_i), ti + 0.022, gain=0.42, ndc_x=ndc_i, dist_m=dist_i, room_key="patio")
    # Crisp 4x rubberband slow-mo amber cola crown swell across f330..395 (5.50s..6.58s) + fizz mist
    t_sm0, t_sm1 = 330.0 / float(V.FPS), 395.0 / float(V.FPS)
    cola_sm = rubberband_slowmo_wav(load_foley("water_splash_heavy.wav", bp=(220.0, 5600.0), dur=0.30, fade_in=0.002), tempo=0.28, pitch=0.68, transients="crisp")[: int((t_sm1 - t_sm0) * SR)]
    ndc_sm, dist_sm = _sp((0.0, C.can_center_y(4), C.Z_LINE), 362.0)
    place_spatial_cue(foley_buf, rev_buf, cola_sm, t_sm0, gain=0.58, ndc_x=ndc_sm, dist_m=dist_sm, room_key="patio")
    place_bed(foley_buf, "soda_fizz_carbonation_loop.wav", t_sm0, t_sm1 + 0.14, gain=0.11, lo=1400.0, hi=10500.0, fade_s=0.12)
    place_foley(foley_buf, "gas_hiss_pressurized.wav", t_b0 + 0.14, gain=0.18, rate=1.10, bp=(700.0, 6200.0), dur=1.80, fade_in=0.05, fade_out=0.22)

    # 4. COAXIAL TIME REWIND (rewind_start=f436..rewind_end=f526): reversed splash + whoosh -> dry Glock slide
    t_rew0, t_rew1 = _t("rewind_start", 436), _t("rewind_end", 526)
    place_foley(foley_buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.56, rate=1.18, bp=(220.0, 4800.0), dur=0.48, pan=-0.14)
    _place_rev_foley(foley_buf, "water_splash_heavy.wav", t_rew0 + 0.12, 0.56, 1.22, (320.0, 5400.0), 0.64)
    _place_rev_foley(foley_buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.54, 0.62, 1.20, (260.0, 5200.0), 0.50)
    place_foley(foley_buf, "gun_cock_slide.wav", t_rew1 - 0.08, gain=0.68, rate=1.16, hp=320.0, dur=0.16, pan=-0.18, fade_in=0.0008)

    # 5. SHOT 2 RELAUNCH + BULLET-CAM (shot2_fire=f540, brass_casing_2=f554, bullet_cam_2=f558)
    t_s2 = _t("shot2_fire", 540)
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_s2, caliber="9mm", surface="patio_stone", cold_open=False,
        seed=2, pan=0.06, gain=0.96, room_key="patio", brass_delay_s=_t("brass_casing_2", 554) - t_s2,
    )
    bc2 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.48, fade_in=0.003), 18000.0, 650.0, 15000.0, 0.56, -0.58, 1.20, 0.80)
    mix_into_buffer(foley_buf, bc2, int(round(_t("bullet_cam_2", 558) * SR)), gain=0.58)

    # 6. X-RAY HYDRAULIC SUB-SPACE (f640..1008, 0% ROOM REVERB, +3dB@120Hz MACRO PROXIMITY!)
    t_xr0, t_xr1 = _t("xray_start", 640), _t("xray_end", 1008)
    place_bed(foley_buf, "underwater_rumble.wav", t_xr0, t_xr1, gain=0.048, lo=38.0, hi=180.0, fade_s=0.16, rate=0.88)
    place_bed(foley_buf, "underwater_bubbles.wav", t_xr0, t_xr1, gain=0.056, lo=260.0, hi=3400.0, fade_s=0.16, rate=1.08)
    place_bed(foley_buf, "soda_fizz_carbonation_loop.wav", t_xr0, t_xr1, gain=0.040, lo=1600.0, hi=9600.0, fade_s=0.16)
    base_hyd = load_foley("explosion_underwater.wav", bp=(70.0, 1200.0), dur=0.22, fade_in=0.001)
    base_mt = load_foley("metal_tear_rupture.wav", bp=(480.0, 3800.0), dur=0.12, fade_in=0.001)
    for si in range(10):
        u = si / 9.0
        ts = t_xr0 + 0.06 + (t_xr1 - t_xr0 - 0.16) * (u ** 1.22)
        vel_x, pan_x = 0.96 - 0.34 * u, (-0.28 if (si % 2 == 0) else 0.28)
        place_spatial_cue(foley_buf, None, vary_foley(base_hyd, k=si + 40, seed=0.29, pitch_pct=0.045, vel=vel_x), ts, gain=0.38, ndc_x=pan_x, dist_m=0.22, room_key="patio", xray_weight=1.0, wet_scale=0.0)
        place_spatial_cue(foley_buf, None, vary_foley(base_mt, k=si + 60, seed=0.53, pitch_pct=0.040, vel=vel_x), ts + 0.006, gain=0.24, ndc_x=-pan_x, dist_m=0.22, room_key="patio", xray_weight=1.0, wet_scale=0.0)

    # 7. CAN #11 ENTRY (f1024) + OFFSET-SLICED TENSION RISER peaking 15ms pre-silence!
    t_c11 = _t("can11_entry", 1024)
    ndc_11, dist_11 = _sp((0.0, C.Y_CAN11_CENTER, C.Z_LINE), 1024.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("water_plunge_submerge.wav", rate=0.96, bp=(160.0, 2800.0), dur=0.44, fade_in=0.004), t_c11, gain=0.48, ndc_x=ndc_11, dist_m=dist_11, room_key="patio")
    place_foley(foley_buf, "cinema_riser_tension.wav", t_sil0 - 1.46, gain=0.44, rate=1.00, bp=(160.0, 3400.0), offset_s=0.95, dur=1.44, fade_in=0.08, fade_out=0.012, auto_trim=False)

    # 8. CLIMAX f1131 CAN #11 DEAD-STOP + f1137 SUB-DROP + f1164 SPENT BULLET FLOOR CLINK
    ndc_st, dist_st = _sp((0.0, C.Y_BULLET_STOP, C.Z_LINE), 1131.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("water_splash_heavy.wav", rate=1.14, bp=(260.0, 6200.0), dur=0.46, fade_in=0.0005), t_hit, gain=0.92, ndc_x=ndc_st - 0.12, dist_m=dist_st, room_key="patio")
    place_spatial_cue(hero_buf, rev_buf, load_foley("soda_can_clink_0ms.wav", rate=1.16, hp=420.0, dur=0.38, fade_in=0.0005), t_hit + 0.002, gain=0.88, ndc_x=ndc_st + 0.10, dist_m=dist_st, room_key="patio")
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=0.82, lp=580.0, dur=0.24, fade_in=0.0008), t_hit + 0.003, gain=0.84, ndc_x=ndc_st, dist_m=dist_st, room_key="patio")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hit + 0.004, gain=0.76, rate=0.86, hp=32.0, lp=85.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.003)
    place_spatial_cue(foley_buf, rev_buf, load_foley("gas_hiss_pressurized.wav", rate=1.22, bp=(900.0, 6800.0), dur=0.44, fade_in=0.004), t_hit + 0.018, gain=0.42, ndc_x=ndc_st, dist_m=dist_st, room_key="patio")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_res, gain=0.78, rate=0.86, hp=32.0, lp=160.0, offset_s=0.20, dur=0.42, auto_trim=False, fade_in=0.003)

    t_flr = _t("bullet_drop_floor", 1164)
    ndc_fl, dist_fl = _sp((0.0, C.Y_BULLET_STOP, C.Z_CAN_FLOOR), 1164.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("soda_can_clink_0ms.wav", rate=0.94, hp=480.0, dur=0.32, fade_in=0.0006), t_flr, gain=0.66, ndc_x=ndc_fl, dist_m=dist_fl, room_key="patio")
    place_spatial_cue(foley_buf, rev_buf, load_foley("water_plunge_submerge.wav", rate=1.35, bp=(300.0, 3800.0), dur=0.18, fade_in=0.002), t_flr + 0.008, gain=0.36, ndc_x=ndc_fl, dist_m=dist_fl, room_key="patio")

    # 9. BEAT 6A..6B SEALED CAN #12 -> TAB-POP + FIZZ + GULP (20.20..20.95s, right before f1264 shock boom!)
    t_pop, t_sip = 20.25, 20.66
    ndc_pop, dist_pop = _sp((-0.066, 1.048, 1.364), t_pop * V.FPS)
    place_spatial_cue(foley_buf, rev_buf, load_foley("soda_can_open_0ms.wav", rate=1.02, hp=220.0, dur=0.58, fade_in=0.0005), t_pop, gain=0.84, ndc_x=ndc_pop, dist_m=dist_pop, room_key="patio")
    place_spatial_cue(foley_buf, rev_buf, load_foley("pneumatic_release.wav", rate=1.42, bp=(1500.0, 7400.0), dur=0.22, fade_in=0.001), t_pop + 0.032, gain=0.38, ndc_x=ndc_pop + 0.05, dist_m=dist_pop, room_key="patio")
    place_bed(foley_buf, "soda_fizz_carbonation_loop.wav", t_pop + 0.04, 21.05, gain=0.14, lo=1200.0, hi=12000.0, fade_s=0.08)
    ndc_sip, dist_sip = _sp((0.008, 1.168, 1.505), t_sip * V.FPS)
    place_spatial_cue(foley_buf, rev_buf, load_foley("liquid_gulp_0ms.wav", rate=1.04, bp=(120.0, 4200.0), dur=0.38, fade_in=0.002), t_sip, gain=0.86, ndc_x=ndc_sip, dist_m=min(0.42, dist_sip), room_key="patio")

    # 10. BEAT 6C SHOCK HEADSHOT + EXPLODING CAN #12 BOOM (EV["headshot_fire"]=1264 @ 21.07s, 100% real CC0 WAVs!)
    t_hf = _t("headshot_fire", 1264)      # 21.0667s (4-layer 9mm gunshot)
    t_cb = (V.EV.get("headshot_fire", 1264) + 2.0) / float(V.FPS)  # 21.1000s (held Can #12 explodes!)
    t_hi = _t("headshot_impact", 1268)    # 21.1333s (supersonic punch-through)
    t_he = _t("headshot_exit", 1272)      # 21.2000s (exit shards & splash wash)
    ndc_hd, dist_hd = _sp(C.HERO_HEAD_CENTER, float(V.EV.get("headshot_impact", 1268)))
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_hf, caliber="9mm", surface="patio_stone", cold_open=False,
        seed=3, pan=-0.18, gain=0.68, room_key="patio", brass_delay_s=0.28,
    )
    zip1 = doppler_lpf_sweep(load_foley("bullet_whizz.wav", rate=1.18, bp=(650.0, 6000.0), dur=0.24, fade_in=0.0012), 11000.0, 1400.0, 10000.0, -0.78, 0.82, 1.24, 0.82)
    mix_into_buffer(hero_buf, zip1, int(round((t_hf + 0.006) * SR)), gain=0.40)
    zip2 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.26, fade_in=0.0015), 10000.0, 1100.0, 9500.0, -0.64, 0.74, 1.22, 0.80)
    mix_into_buffer(foley_buf, zip2, int(round((t_hi - 0.018) * SR)), gain=0.30)

    # Hilarious exploding soda-can burst + flying aluminum shards + big fizzy liquid splash!
    place_spatial_cue(hero_buf, rev_buf, load_foley("airbag_pop_deploy.wav", rate=1.24, bp=(160.0, 3600.0), dur=0.22, fade_in=0.0012), t_cb - 0.003, gain=0.46, ndc_x=ndc_hd - 0.08, dist_m=dist_hd, room_key="patio")
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.42, bp=(1400.0, 6000.0), dur=0.14, fade_in=0.0010), t_cb + 0.002, gain=0.34, ndc_x=ndc_hd, dist_m=dist_hd, room_key="patio")
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_tear_rupture.wav", rate=1.18, bp=(520.0, 5600.0), dur=0.24, fade_in=0.0012), t_cb + 0.006, gain=0.34, ndc_x=ndc_hd + 0.10, dist_m=dist_hd, room_key="patio")
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=0.92, bp=(90.0, 1500.0), dur=0.20, fade_in=0.0012), t_hi + 0.004, gain=0.38, ndc_x=ndc_hd, dist_m=dist_hd, room_key="patio")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hi + 0.004, gain=0.44, rate=0.88, hp=34.0, lp=92.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.002)

    place_spatial_cue(foley_buf, rev_buf, load_foley("water_splash_heavy.wav", rate=1.14, bp=(220.0, 4400.0), dur=0.52, fade_in=0.0018), t_cb + 0.012, gain=0.42, ndc_x=-0.22, dist_m=dist_hd, room_key="patio")
    place_spatial_cue(foley_buf, rev_buf, vary_foley(base_spl, k=91, seed=0.73, vel=0.86), t_hi + 0.068, gain=0.42, ndc_x=0.32, dist_m=dist_hd, room_key="patio")
    place_spatial_cue(foley_buf, rev_buf, load_foley("pneumatic_release.wav", rate=1.30, bp=(1100.0, 5800.0), dur=0.34, fade_in=0.0018), t_cb + 0.014, gain=0.28, ndc_x=0.14, dist_m=dist_hd, room_key="patio")
    place_spatial_cue(foley_buf, rev_buf, load_foley("gas_hiss_pressurized.wav", rate=1.16, bp=(950.0, 6000.0), dur=0.72, fade_in=0.004, fade_out=0.18), t_hi + 0.024, gain=0.30, ndc_x=0.0, dist_m=dist_hd, room_key="patio")
    place_bed(foley_buf, "soda_fizz_carbonation_loop.wav", t_cb + 0.02, min(V.DURATION_S - 0.12, 22.26), gain=0.22, lo=1100.0, hi=12000.0, fade_s=0.10)
    for si, (dt_s, pan_s, g_s) in enumerate(((0.04, -0.52, 0.56), (0.16, 0.44, 0.46), (0.31, 0.68, 0.36))):
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_clk, k=110 + si * 7, seed=0.31, vel=0.86 - si * 0.12), t_he + dt_s, gain=g_s, ndc_x=pan_s, dist_m=dist_hd + 0.3, room_key="patio")
    place_spatial_cue(foley_buf, rev_buf, load_foley("water_plunge_submerge.wav", rate=1.22, bp=(280.0, 4400.0), dur=0.32, fade_in=0.002), t_he + 0.08, gain=0.58, ndc_x=-0.16, dist_m=dist_hd, room_key="patio")
    place_spatial_cue(foley_buf, rev_buf, load_foley("mud_squelch.wav", rate=1.32, bp=(320.0, 3800.0), dur=0.18, fade_in=0.003), t_he + 0.15, gain=0.34, ndc_x=0.12, dist_m=dist_hd, room_key="patio")
    place_spatial_cue(foley_buf, rev_buf, load_foley("water_plunge_submerge.wav", rate=1.68, bp=(500.0, 4200.0), dur=0.14, fade_in=0.002), 22.02, gain=0.42, ndc_x=0.04, dist_m=dist_hd, room_key="patio")

    # 11. UNIFIED SINGLE PATIO FDN ROOM BUS (`RT60=0.58s, 16ms` slap) + PATIO AMBIENCE + SILENCE LOCK
    wet_room = convolve_room_bus(rev_buf, room_key="patio", sr=SR, climax_sil=sil_win)
    foley_buf = (foley_buf + wet_room).astype(np.float32)
    zero_silence_window(hero_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    zero_silence_window(foley_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    amb_buf = _build_patio_ambience_bed(V.DURATION_S, sil_win, target_dbfs=-28.5)

    pk_h = _write_clean_wav(hero_buf, out_wav, preserve_0ms=True)
    pk_f = _write_clean_wav(foley_buf, FOLEY_WAV, preserve_0ms=False)
    pk_a = _write_clean_wav(amb_buf, AMB_WAV, preserve_0ms=False)
    print(f"[gen_sfx] S3-18 V6 Real CC0 Foley + Patio FDN ({V.DURATION_S:.2f}s) -> {out_wav.name} (hero={pk_h:.2f}, foley={pk_f:.2f}, amb={pk_a:.4f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
