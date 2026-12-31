"""gen_sfx.py — S3-27 V7 100% Real CC0 Cinema Foley & 3D Spatial Acoustics (21.10s, 0 synth, <= 220L)."""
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
    import p27_contract as _C  # type: ignore[import-not-found]
except ImportError:
    _C = None  # type: ignore[assignment]

OUT_DIR = AUDIO_DIR / "output"
SFX_WAV = OUT_DIR / "sfx_stem.wav"
FOLEY_WAV = OUT_DIR / "foley_stem.wav"
AMB_WAV = OUT_DIR / "amb_stem.wav"
ROOM = "workshop"
FPS = int(getattr(_C, "FPS", V.FPS))
DURATION_S = float(getattr(_C, "DURATION_S", V.DURATION_S))
EV: dict[str, int] = dict(getattr(_C, "EV", V.EV))


def _t(key: str) -> float:
    return float(EV[key]) / float(FPS)


def _sp(pos: tuple[float, float, float], frame: float, fb: tuple[float, float] = (0.0, 0.90)) -> tuple[float, float]:
    cam_fn = getattr(_C, "camera_pose_tuple", None)
    return world_to_spatial_params(pos, cam_fn, frame) if callable(cam_fn) else fb


def _place_rev(buf: np.ndarray, name: str, t_s: float, gain: float, rate: float, bp: tuple[float, float], dur: float) -> None:
    sig = load_foley(name, rate=rate, bp=bp, dur=dur, fade_in=0.012, fade_out=0.008)
    mix_into_buffer(buf, sig[::-1].copy(), int(round(t_s * SR)), gain=gain)


def _write_clean_wav(buf: np.ndarray, out_wav: Path, preserve_0ms: bool = False) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    y = np.nan_to_num(buf.copy(), nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
    if not preserve_0ms:
        y = sosfilt(butter(2, 16500.0, btype="lowpass", fs=SR, output="sos"), y, axis=0).astype(np.float32)
    n_fi = int(round((0.0004 if preserve_0ms else 0.006) * SR))
    n_fo = int(round(0.110 * SR))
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
    """Build S3-27 V7 Hero SFX + Spatial Foley + 0.00000 Noise-Free Ambience (0 synth violations)."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(DURATION_S * SR))
    hero_buf = np.zeros((n_tot, 2), dtype=np.float32)
    foley_buf = np.zeros((n_tot, 2), dtype=np.float32)
    rev_buf = np.zeros((n_tot, 2), dtype=np.float32)
    sil_win = (_t("bgm_silence_start"), _t("bgm_resume"))  # Exact 300.0ms digital silence!

    # 1. SHOT 1 COLD OPEN (0.000s): 4-layer 9mm Glock + bench brass + Doppler Bullet-Cam
    t_br1 = _t("brass_casing_1")
    place_hollywood_gunshot_4layer(hero_buf, rev_buf, 0.000, caliber="9mm", surface="workshop_bench", cold_open=True, seed=27, pan=-0.06, gain=0.98, room_key=ROOM, brass_delay_s=t_br1)
    bc1 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.42, fade_in=0.006), 14500.0, 860.0, 13000.0, -0.50, 0.48, 1.18, 0.84)
    mix_into_buffer(foley_buf, bc1, int(round(0.26 * SR)), gain=0.44)

    # 2. SMALL RUBBER BAND BALL RIP & ELASTIC SNAP SPRAY (small_ball_hit -> small_ball_exit -> band_shred_peak)
    t_h1, t_ex1, t_sh = _t("small_ball_hit"), _t("small_ball_exit"), _t("band_shred_peak")
    ndc_h1, dist_h1 = _sp((0.0, 0.0, 1.12), float(EV["small_ball_hit"]), (0.0, 0.80))
    place_spatial_cue(hero_buf, rev_buf, load_foley("bowstring_twang.wav", rate=1.42, bp=(320.0, 6800.0), dur=0.22, fade_in=0.0004), t_h1, gain=0.82, ndc_x=ndc_h1, dist_m=dist_h1, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=1.18, bp=(260.0, 5600.0), dur=0.22, fade_in=0.0004), t_h1 + 0.004, gain=0.72, ndc_x=ndc_h1 + 0.06, dist_m=dist_h1, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=1.10, lp=620.0, dur=0.18, fade_in=0.0005), t_h1 + 0.003, gain=0.68, ndc_x=ndc_h1, dist_m=dist_h1, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_h1 + 0.004, gain=0.46, rate=0.92, hp=34.0, lp=86.0, offset_s=0.20, dur=0.22, auto_trim=False, fade_in=0.003)

    snap_base = load_foley("bowstring_twang.wav", rate=1.55, bp=(380.0, 7200.0), dur=0.14, fade_in=0.0004)
    for k, dt in enumerate((0.0, 0.045, 0.11, 0.22)):
        place_spatial_cue(foley_buf, rev_buf, vary_foley(snap_base, k=k + 3, seed=0.27, vel=0.88 - 0.12 * k), t_ex1 + dt, gain=0.52, ndc_x=-0.16 + 0.12 * k, dist_m=0.85, room_key=ROOM)
    rb_rip = rubberband_slowmo_wav(load_foley("burlap_tear_0ms.wav", bp=(300.0, 5400.0), dur=0.18, fade_in=0.001), tempo=0.30, pitch=0.78, transients="crisp")[: int(0.42 * SR)]
    place_spatial_cue(foley_buf, rev_buf, rb_rip, t_sh, gain=0.46, ndc_x=0.10, dist_m=0.75, room_key=ROOM)
    whz1 = doppler_lpf_sweep(load_foley("bullet_whizz.wav", hp=280.0, dur=0.32, fade_in=0.004), 15000.0, 700.0, 14000.0, -0.48, 0.54, 1.22, 0.78)
    mix_into_buffer(foley_buf, whz1, int(round((t_ex1 + 0.015) * SR)), gain=0.44)

    # 3. REWIND & MASSIVE 12-INCH COMPRESSED BALL ROLL-IN (rewind_start..big_ball_lock)
    t_rew0, t_rew1, t_blk = _t("rewind_start"), _t("rewind_end"), _t("big_ball_lock")
    place_foley(foley_buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.50, rate=1.24, bp=(220.0, 4800.0), dur=0.40, pan=-0.14)
    _place_rev(foley_buf, "bowstring_twang.wav", t_rew0 + 0.06, 0.54, 1.32, (340.0, 6200.0), 0.26)
    _place_rev(foley_buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.22, 0.56, 1.26, (260.0, 5200.0), 0.40)
    place_foley(foley_buf, "gun_cock_slide.wav", t_rew1 - 0.05, gain=0.64, rate=1.16, hp=320.0, dur=0.15, pan=-0.16, fade_in=0.0008)
    place_spatial_cue(foley_buf, rev_buf, load_foley("bowling_roll_wood_loop.wav", rate=0.96, bp=(120.0, 1800.0), dur=0.42, fade_in=0.02, fade_out=0.04, auto_trim=False), t_blk - 0.44, gain=0.42, ndc_x=-0.12, dist_m=0.88, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("book_thump_heavy_0ms.wav", rate=0.84, lp=780.0, dur=0.22, fade_in=0.0006), t_blk, gain=0.74, ndc_x=0.0, dist_m=0.80, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("pillow_puff_thump_0ms.wav", rate=0.82, lp=520.0, dur=0.20, fade_in=0.001), t_blk + 0.008, gain=0.48, ndc_x=0.04, dist_m=0.80, room_key=ROOM)

    # 4. SHOT 2 (SPEECH-FREE GAP!) + DOPPLER BULLET-CAM
    t_s2, t_br2 = _t("shot2_fire"), _t("brass_casing_2")
    place_hollywood_gunshot_4layer(hero_buf, rev_buf, t_s2, caliber="9mm", surface="workshop_bench", cold_open=False, seed=54, pan=0.06, gain=0.96, room_key=ROOM, brass_delay_s=t_br2 - t_s2)
    bc2 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.44, fade_in=0.006), 14500.0, 680.0, 13500.0, 0.48, -0.50, 1.20, 0.80)
    mix_into_buffer(foley_buf, bc2, int(round(_t("bullet_cam_2") * SR)), gain=0.44)

    # 5. SOLID CUTAWAY: THOUSANDS OF SNAPPING ELASTIC BANDS WHIPPING & CHOKING SPIN (0% REVERB, ZERO HISS BED!)
    t_cut0, t_cut1, t_whip = _t("cutaway_start"), _t("cutaway_end"), _t("band_whip_peak")
    tw_src = load_foley("bowstring_twang.wav", rate=1.35, bp=(260.0, 6200.0), dur=0.14, fade_in=0.0004)
    sp_src = load_foley("spring_release.wav", rate=1.22, bp=(220.0, 5200.0), dur=0.16, fade_in=0.0005)
    sn_src = load_foley("parachute_canopy_snap.wav", rate=1.14, bp=(200.0, 4800.0), dur=0.15, fade_in=0.0005)
    for si in range(9):
        u = si / 8.0
        ts = t_cut0 + 0.04 + (t_cut1 - t_cut0 - 0.18) * (u ** 1.18)
        src_x = tw_src if (si % 3 == 0) else (sp_src if (si % 3 == 1) else sn_src)
        place_spatial_cue(foley_buf, None, vary_foley(src_x, k=si + 27, seed=0.31, pitch_pct=0.045, vel=0.92 - 0.30 * u), ts, gain=0.42, ndc_x=(-0.26 if si % 2 == 0 else 0.26), dist_m=0.22, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(hero_buf, None, load_foley("burlap_tear_0ms.wav", rate=0.94, bp=(180.0, 4200.0), dur=0.22, fade_in=0.0006), t_whip, gain=0.58, ndc_x=-0.08, dist_m=0.22, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_foley(foley_buf, "cinema_riser_tension.wav", sil_win[0] - 1.32, gain=0.44, rate=1.00, bp=(160.0, 3200.0), offset_s=1.05, dur=1.30, fade_in=0.08, fade_out=0.012, auto_trim=False)

    # 6. CLIMAX DEAD-STOP CORE BOUNCE (bullet_stop = exact end of 300ms silence!) + HERO PAYOFF PAT
    t_hit = _t("bullet_stop")
    place_spatial_cue(hero_buf, rev_buf, load_foley("pillow_puff_thump_0ms.wav", rate=0.76, lp=1200.0, dur=0.26, fade_in=0.0004), t_hit, gain=0.92, ndc_x=0.0, dist_m=0.55, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("bowstring_twang.wav", rate=0.72, bp=(140.0, 2600.0), dur=0.24, fade_in=0.0004), t_hit + 0.002, gain=0.76, ndc_x=0.06, dist_m=0.55, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=0.80, lp=620.0, dur=0.24, fade_in=0.0005), t_hit + 0.003, gain=0.86, ndc_x=-0.04, dist_m=0.55, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hit + 0.003, gain=0.80, rate=0.85, hp=32.0, lp=150.0, offset_s=0.20, dur=0.38, auto_trim=False, fade_in=0.003)
    place_spatial_cue(foley_buf, rev_buf, load_foley("pillow_puff_thump_0ms.wav", rate=1.12, bp=(140.0, 1600.0), dur=0.14, fade_in=0.002), _t("hero_hold_ball"), gain=0.36, ndc_x=0.08, dist_m=0.72, room_key=ROOM)

    # 7. SHOCK 3D FOREHEAD HEADSHOT (headshot_fire = 19.90s): 4-layer 9mm + Doppler zip + crisp forehead thwack
    t_hf, t_hi, t_hx = _t("headshot_fire"), _t("headshot_impact"), _t("headshot_exit")
    place_hollywood_gunshot_4layer(hero_buf, rev_buf, t_hf, caliber="9mm", surface="workshop_bench", cold_open=True, seed=97, pan=-0.18, gain=1.00, room_key=ROOM, brass_delay_s=0.28)
    zip_hs = doppler_lpf_sweep(load_foley("bullet_whizz.wav", rate=1.28, hp=520.0, dur=0.14, fade_in=0.0005, fade_out=0.012), 16500.0, 950.0, 14000.0, -0.45, 0.25, 1.24, 0.86)
    mix_into_buffer(hero_buf, zip_hs, int(round((t_hf + 0.008) * SR)), gain=0.76)
    place_spatial_cue(hero_buf, rev_buf, load_foley("resin_shatter_dense_0ms.wav", rate=1.18, bp=(550.0, 7200.0), dur=0.16, fade_in=0.0003), t_hi, gain=0.84, ndc_x=0.0, dist_m=0.65, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=1.08, bp=(110.0, 3200.0), dur=0.22, fade_in=0.0003), t_hi + 0.001, gain=0.96, ndc_x=0.0, dist_m=0.65, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=1.16, bp=(160.0, 4200.0), dur=0.18, fade_in=0.0003), t_hi + 0.002, gain=0.86, ndc_x=0.04, dist_m=0.65, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hi + 0.003, gain=0.62, rate=0.96, hp=34.0, lp=92.0, offset_s=0.20, dur=0.22, auto_trim=False, fade_in=0.002)
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=1.20, bp=(420.0, 6200.0), dur=0.14, fade_in=0.0004), t_hx, gain=0.54, ndc_x=0.14, dist_m=0.68, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.82, lp=420.0, dur=0.24, fade_in=0.006), t_hx + 0.34, gain=0.32, ndc_x=0.0, dist_m=0.90, room_key=ROOM)

    # 8. UNIFIED WORKSHOP FDN RETURN + STRICT 0.00000 SILENCE LOCK + ZERO BACKGROUND HISS BED
    wet = convolve_room_bus(rev_buf, room_key=ROOM, sr=SR, climax_sil=sil_win)
    wm, ws = 0.5 * (wet[:, 0] + wet[:, 1]), 0.5 * (wet[:, 0] - wet[:, 1]) * 0.68
    foley_buf = (foley_buf + np.column_stack([wm + ws, wm - ws])).astype(np.float32)
    zero_silence_window(hero_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    zero_silence_window(foley_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    amb_buf = np.zeros((n_tot, 2), dtype=np.float32)  # V7 strict 0.00000 digital silence floor!

    pk_h = _write_clean_wav(hero_buf, out_wav, preserve_0ms=True)
    pk_f = _write_clean_wav(foley_buf, FOLEY_WAV, preserve_0ms=False)
    pk_a = _write_clean_wav(amb_buf, AMB_WAV, preserve_0ms=False)
    print(f"[gen_sfx] S3-27 V7 Real CC0 Foley ({DURATION_S:.2f}s) -> {out_wav.name} (hero={pk_h:.2f}, foley={pk_f:.2f}, amb={pk_a:.4f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
