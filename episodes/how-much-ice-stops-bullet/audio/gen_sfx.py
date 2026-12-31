"""gen_sfx.py — S3-22 V7 100% Real CC0 Ice Ballistic Foley, 3D Spatial Acoustics & Headshot (21.40s, <= 220L)."""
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
from studio_audio_dsp import mix_into_buffer  # noqa: E402
from studio_sfx_engine import (  # noqa: E402
    SR, load_foley, place_foley, place_hollywood_gunshot_4layer, set_episode_samples_dir, vary_foley,
)
from studio_spatial_audio import (  # noqa: E402
    convolve_room_bus, doppler_lpf_sweep, place_spatial_cue, rubberband_slowmo_wav,
    world_to_spatial_params, zero_silence_window,
)

try:
    import p22_contract as _C  # type: ignore[import-not-found]  # noqa: E402
except ImportError:
    _C = None  # type: ignore[assignment]

OUT_DIR = AUDIO_DIR / "output"
SFX_WAV, FOLEY_WAV, AMB_WAV = OUT_DIR / "sfx_stem.wav", OUT_DIR / "foley_stem.wav", OUT_DIR / "amb_stem.wav"
FPS = int(getattr(_C, "FPS", V.FPS))
DURATION_S = float(getattr(_C, "DURATION_S", V.DURATION_S))
EV = {**V.EV, **dict(getattr(_C, "EV", {}))}
ROOM = "workshop"


def _t(key: str) -> float:
    return float(EV[key]) / float(FPS)


def _sp(world_pos: tuple[float, float, float], frame_f: float, fallback: tuple[float, float] = (0.0, 1.15)) -> tuple[float, float]:
    cam_fn = getattr(_C, "camera_pose_tuple", None)
    return world_to_spatial_params(world_pos, cam_fn, frame_f) if callable(cam_fn) else fallback


def _place_rev(buf: np.ndarray, name: str, t_s: float, gain: float, rate: float, bp: tuple[float, float], dur: float) -> None:
    sig = load_foley(name, rate=rate, bp=bp, dur=dur, fade_in=0.012, fade_out=0.008)
    mix_into_buffer(buf, sig[::-1].copy(), int(round(t_s * SR)), gain=gain)


def _build_zero_ambience(dur_s: float) -> np.ndarray:
    """V7 Zero Background Hiss Law: pure 0.00000 digital silence (ZERO continuous ambience loops)."""
    return np.zeros((int(round(float(dur_s) * SR)), 2), dtype=np.float32)


def _write_clean_wav(buf: np.ndarray, out_wav: Path, preserve_0ms: bool = False) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    y = np.nan_to_num(buf.copy(), nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
    if not preserve_0ms:
        y = sosfilt(butter(2, 16500.0, btype="lowpass", fs=SR, output="sos"), y, axis=0).astype(np.float32)
    n_fi, n_fo = int(round((0.0004 if preserve_0ms else 0.006) * SR)), int(round(0.120 * SR))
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
    """Build S3-22 V7 real CC0 Ice Ballistic SFX, Foley+FDN Return, and 0.00000 Ambience stems."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(DURATION_S * SR))
    hero_buf = np.zeros((n_tot, 2), dtype=np.float32)
    foley_buf = np.zeros((n_tot, 2), dtype=np.float32)
    rev_buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_sil0, t_hit, t_res = _t("bgm_silence_start"), _t("bullet_stop"), _t("bgm_resume")
    sil_win = (t_sil0, t_hit - 0.006)

    # 1. SHOT 1 HOOK (0.000s speech-free): 4-layer 9mm Glock + brass + Doppler Bullet-Cam
    t_br1 = _t("brass_casing_1")
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, 0.000, caliber="9mm", surface="workshop_bench", cold_open=True,
        seed=22, pan=-0.06, gain=0.98, room_key=ROOM, brass_delay_s=t_br1,
    )
    bc1 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.44, fade_in=0.006), 14500.0, 880.0, 13000.0, -0.50, 0.48, 1.18, 0.84)
    mix_into_buffer(foley_buf, bc1, int(round(_t("bullet_cam_1") * SR)), gain=0.44)

    # 2. 6-INCH ICE SLAB SHATTER (ice_slab_hit, ice_slab_exit, ice_shatter_peak)
    t_h1, t_ex1, t_sh = _t("ice_slab_hit"), _t("ice_slab_exit"), _t("ice_shatter_peak")
    ndc_1, dist_1 = _sp((0.0, 0.65, 1.25), float(EV["ice_slab_hit"]), (0.04, 1.05))
    place_spatial_cue(hero_buf, rev_buf, load_foley("glass_crack_impact.wav", rate=0.92, hp=480.0, dur=0.22, fade_in=0.0004), t_h1, gain=0.68, ndc_x=ndc_1, dist_m=dist_1, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("glass_shatter_heavy.wav", rate=0.86, bp=(320.0, 6800.0), dur=0.32, fade_in=0.0005), t_h1 + 0.006, gain=0.64, ndc_x=ndc_1 + 0.08, dist_m=dist_1, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_h1 + 0.004, gain=0.42, rate=0.92, hp=34.0, lp=88.0, offset_s=0.20, dur=0.20, auto_trim=False, fade_in=0.003)
    rb_ice = rubberband_slowmo_wav(load_foley("lcd_glass_crackle_0ms.wav", bp=(480.0, 7200.0), dur=0.14, fade_in=0.001), tempo=0.30, pitch=0.76, transients="crisp")[: int(0.42 * SR)]
    place_spatial_cue(foley_buf, rev_buf, rb_ice, t_ex1, gain=0.44, ndc_x=0.14, dist_m=0.95, room_key=ROOM)
    ice_base = load_foley("glass_shatter_heavy.wav", bp=(420.0, 6800.0), dur=0.18, fade_in=0.0006)
    for k, dt in enumerate((0.0, 0.16, 0.34)):
        place_spatial_cue(foley_buf, rev_buf, vary_foley(ice_base, k=k + 10, seed=0.22, vel=0.78 - 0.14 * k), t_sh + dt, gain=0.40, ndc_x=-0.16 + 0.18 * k, dist_m=1.10, room_key=ROOM)

    # 3. REWIND & 24-INCH SOLID ICE BLOCK LOCK
    t_rw0, t_rw1, t_b0, t_b1 = _t("rewind_start"), _t("rewind_end"), _t("block_start"), _t("block_lock")
    place_foley(foley_buf, "cinema_whoosh_fast.wav", t_rw0, gain=0.48, rate=1.22, bp=(220.0, 4800.0), dur=0.42, pan=-0.16)
    _place_rev(foley_buf, "glass_shatter_heavy.wav", t_rw0 + 0.08, 0.50, 1.18, (380.0, 6200.0), 0.32)
    _place_rev(foley_buf, "bullet_cam_whoosh_0ms.wav", t_rw0 + 0.28, 0.54, 1.24, (260.0, 5200.0), 0.42)
    place_foley(foley_buf, "gun_cock_slide.wav", t_rw1 - 0.06, gain=0.60, rate=1.14, hp=340.0, dur=0.15, pan=-0.14, fade_in=0.0008)
    place_spatial_cue(foley_buf, rev_buf, load_foley("concrete_crush.wav", rate=0.78, bp=(110.0, 2200.0), dur=0.24, fade_in=0.001), t_b0 + 0.12, gain=0.52, ndc_x=-0.06, dist_m=1.15, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_clank_heavy.wav", rate=1.08, bp=(180.0, 3800.0), dur=0.18, fade_in=0.0006), t_b1, gain=0.58, ndc_x=0.04, dist_m=1.05, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.16, hp=420.0, dur=0.12, fade_in=0.0005), t_b1 + 0.010, gain=0.48, ndc_x=0.08, dist_m=1.05, room_key=ROOM)

    # 4. SHOT 2 (speech-free gap) + DOPPLER CHASE
    t_s2, t_br2 = _t("shot2_fire"), _t("brass_casing_2")
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_s2, caliber="9mm", surface="workshop_bench", cold_open=False,
        seed=44, pan=0.06, gain=0.96, room_key=ROOM, brass_delay_s=t_br2 - t_s2,
    )
    bc2 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.44, fade_in=0.006), 14500.0, 700.0, 13200.0, 0.48, -0.50, 1.20, 0.80)
    mix_into_buffer(foley_buf, bc2, int(round(_t("bullet_cam_2") * SR)), gain=0.44)

    # 5. SOLID CUTAWAY TEARDOWN: FRACTURE CONE CRUSH + PRESSURE-MELT SLUSH (0% room reverb, discrete cues)
    t_td0, t_td1, t_sl = _t("teardown_start"), _t("teardown_end"), _t("slush_melt_peak")
    crk_base = load_foley("glass_crack_impact.wav", bp=(360.0, 6200.0), dur=0.14, fade_in=0.0005)
    ice_crsh = load_foley("concrete_crush.wav", bp=(160.0, 3200.0), dur=0.16, fade_in=0.0006)
    for si in range(7):
        u = si / 6.0
        ts = t_td0 + 0.08 + (t_td1 - t_td0 - 0.24) * (u ** 1.18)
        src = crk_base if (si % 2 == 0) else ice_crsh
        place_spatial_cue(foley_buf, None, vary_foley(src, k=si + 30, seed=0.27, vel=0.90 - 0.30 * u), ts, gain=0.38, ndc_x=(-0.24 if si % 2 == 0 else 0.24), dist_m=0.26, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("water_splash_heavy.wav", rate=1.12, bp=(260.0, 4600.0), dur=0.22, fade_in=0.002), t_sl, gain=0.36, ndc_x=0.08, dist_m=0.24, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("mud_squelch.wav", rate=1.18, bp=(240.0, 3600.0), dur=0.20, fade_in=0.002), t_sl + 0.14, gain=0.34, ndc_x=-0.08, dist_m=0.24, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_foley(foley_buf, "cinema_riser_tension.wav", t_sil0 - 1.38, gain=0.40, rate=1.00, bp=(160.0, 3200.0), offset_s=0.95, dur=1.36, fade_in=0.08, fade_out=0.012, auto_trim=False)

    # 6. CLIMAX FREEZE DEAD-STOP (bullet_stop) + SUB DROP (bgm_resume)
    ndc_c, dist_c = _sp((0.0, 0.90, 1.25), float(EV["bullet_stop"]), (0.0, 0.55))
    place_spatial_cue(hero_buf, rev_buf, load_foley("glass_crack_impact.wav", rate=0.82, bp=(320.0, 6200.0), dur=0.22, fade_in=0.0004), t_hit, gain=0.88, ndc_x=ndc_c - 0.05, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("concrete_crush.wav", rate=0.84, lp=2200.0, dur=0.24, fade_in=0.0005), t_hit + 0.003, gain=0.84, ndc_x=ndc_c, dist_m=dist_c, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hit + 0.004, gain=0.76, rate=0.86, hp=32.0, lp=84.0, offset_s=0.20, dur=0.26, auto_trim=False, fade_in=0.003)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_res, gain=0.72, rate=0.88, hp=32.0, lp=155.0, offset_s=0.20, dur=0.38, auto_trim=False, fade_in=0.003)

    # 7. SHOCK 3D FOREHEAD HEADSHOT (headshot_fire / impact / exit)
    t_hf, t_hi, t_hx = _t("headshot_fire"), _t("headshot_impact"), _t("headshot_exit")
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_hf, caliber="9mm", surface="workshop_bench", cold_open=True,
        seed=88, pan=-0.16, gain=1.00, room_key=ROOM, brass_delay_s=0.26,
    )
    zip_hs = doppler_lpf_sweep(load_foley("bullet_whizz.wav", rate=1.28, hp=520.0, dur=0.14, fade_in=0.0005, fade_out=0.012), 16500.0, 950.0, 14000.0, -0.45, 0.25, 1.24, 0.86)
    mix_into_buffer(hero_buf, zip_hs, int(round((t_hf + 0.008) * SR)), gain=0.76)
    ndc_h, dist_h = _sp((0.0, 1.45, 1.62), float(EV["headshot_impact"]), (0.0, 0.72))
    place_spatial_cue(hero_buf, rev_buf, load_foley("resin_shatter_dense_0ms.wav", rate=1.18, bp=(550.0, 7200.0), dur=0.16, fade_in=0.0003), t_hi, gain=0.84, ndc_x=ndc_h, dist_m=dist_h, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=1.08, bp=(110.0, 3200.0), dur=0.22, fade_in=0.0003), t_hi + 0.001, gain=0.94, ndc_x=ndc_h, dist_m=dist_h, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=1.16, bp=(160.0, 4200.0), dur=0.18, fade_in=0.0003), t_hi + 0.002, gain=0.86, ndc_x=ndc_h + 0.04, dist_m=dist_h, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hi + 0.003, gain=0.62, rate=0.96, hp=34.0, lp=92.0, offset_s=0.20, dur=0.22, auto_trim=False, fade_in=0.002)
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=1.20, bp=(420.0, 6200.0), dur=0.15, fade_in=0.0004), t_hx, gain=0.56, ndc_x=ndc_h + 0.14, dist_m=dist_h, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.82, lp=420.0, dur=0.24, fade_in=0.006), t_hx + 0.36, gain=0.32, ndc_x=ndc_h, dist_m=dist_h + 0.25, room_key=ROOM)

    # 8. UNIFIED FDN ROOM BUS + EXACT SILENCE LOCK + ZERO AMBIENCE FLOOR
    wet = convolve_room_bus(rev_buf, room_key=ROOM, sr=SR, climax_sil=sil_win)
    wm, ws = 0.5 * (wet[:, 0] + wet[:, 1]), 0.5 * (wet[:, 0] - wet[:, 1]) * 0.68
    foley_buf = (foley_buf + np.column_stack([wm + ws, wm - ws])).astype(np.float32)
    zero_silence_window(hero_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    zero_silence_window(foley_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    amb_buf = _build_zero_ambience(DURATION_S)

    pk_h, pk_f, pk_a = _write_clean_wav(hero_buf, out_wav, True), _write_clean_wav(foley_buf, FOLEY_WAV, False), _write_clean_wav(amb_buf, AMB_WAV, False)
    print(f"[gen_sfx] S3-22 V7 Ice Real CC0 Foley ({DURATION_S:.2f}s) -> {out_wav.name} (hero={pk_h:.2f}, foley={pk_f:.2f}, amb={pk_a:.4f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
