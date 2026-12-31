"""gen_sfx.py — S3-28 V7 100% Real CC0 Cinema Foley & 3D Spatial Acoustics (21.90s, 0 synth, <= 220L)."""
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
    import p28_contract as _C  # type: ignore[import-not-found]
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


def _sp(pos: tuple[float, float, float], frame: float, fb: tuple[float, float] = (0.0, 0.85)) -> tuple[float, float]:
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
    """Build S3-28 V7 Hero SFX + Spatial Foley + 0.00000 Noise-Free Ambience (0 synth violations)."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(DURATION_S * SR))
    hero_buf = np.zeros((n_tot, 2), dtype=np.float32)
    foley_buf = np.zeros((n_tot, 2), dtype=np.float32)
    rev_buf = np.zeros((n_tot, 2), dtype=np.float32)
    sil_win = (_t("bgm_silence_start"), _t("bgm_resume"))  # Exact 300.0ms digital silence!

    # 1. SHOT 1 COLD OPEN (0.000s): 4-layer 9mm Glock + steel-bench brass + Doppler Bullet-Cam
    t_br1 = _t("brass_casing_1")
    place_hollywood_gunshot_4layer(hero_buf, rev_buf, 0.000, caliber="9mm", surface="vault_steel", cold_open=True, seed=28, pan=-0.06, gain=0.98, room_key=ROOM, brass_delay_s=t_br1)
    bc1 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.42, fade_in=0.006), 14500.0, 860.0, 13000.0, -0.50, 0.48, 1.18, 0.84)
    mix_into_buffer(foley_buf, bc1, int(round(0.26 * SR)), gain=0.44)

    # 2. CHEAP BRASS PADLOCK SPLIT & LATCH SNAP (brass_lock_hit -> brass_lock_split -> latch_snap)
    t_h1, t_sp1, t_lt = _t("brass_lock_hit"), _t("brass_lock_split"), _t("latch_snap")
    ndc_h1, dist_h1 = _sp((0.0, 0.0, 1.12), float(EV["brass_lock_hit"]), (0.0, 0.78))
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_impact_clang.wav", rate=1.12, bp=(320.0, 6800.0), dur=0.24, fade_in=0.0004), t_h1, gain=0.84, ndc_x=ndc_h1, dist_m=dist_h1, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_tear_rupture.wav", rate=1.18, bp=(260.0, 5800.0), dur=0.24, fade_in=0.0004), t_h1 + 0.004, gain=0.74, ndc_x=ndc_h1 + 0.06, dist_m=dist_h1, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_h1 + 0.004, gain=0.48, rate=0.92, hp=34.0, lp=86.0, offset_s=0.20, dur=0.22, auto_trim=False, fade_in=0.003)
    place_spatial_cue(foley_buf, rev_buf, load_foley("electric_spark_zap.wav", rate=1.22, hp=780.0, dur=0.18, fade_in=0.0005), t_h1 + 0.012, gain=0.42, ndc_x=0.10, dist_m=dist_h1, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("car_crash_crunch.wav", rate=1.24, bp=(220.0, 5200.0), dur=0.24, fade_in=0.0004), t_sp1, gain=0.68, ndc_x=0.06, dist_m=0.80, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.16, hp=360.0, dur=0.16, fade_in=0.0004), t_lt, gain=0.64, ndc_x=-0.08, dist_m=0.72, room_key=ROOM)
    rb_brk = rubberband_slowmo_wav(load_foley("metal_clank_heavy.wav", bp=(300.0, 5600.0), dur=0.16, fade_in=0.001), tempo=0.28, pitch=0.76, transients="crisp")[: int(0.42 * SR)]
    place_spatial_cue(foley_buf, rev_buf, rb_brk, t_sp1 + 0.02, gain=0.44, ndc_x=-0.10, dist_m=0.78, room_key=ROOM)

    # 3. REWIND & HARDENED BORON-STEEL PADLOCK CLAMP (rewind_start..steel_lock_clamp)
    t_rew0, t_rew1, t_cl = _t("rewind_start"), _t("rewind_end"), _t("steel_lock_clamp")
    place_foley(foley_buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.50, rate=1.24, bp=(220.0, 4800.0), dur=0.40, pan=-0.14)
    _place_rev(foley_buf, "metal_impact_clang.wav", t_rew0 + 0.06, 0.54, 1.24, (320.0, 6200.0), 0.28)
    _place_rev(foley_buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.24, 0.56, 1.26, (260.0, 5200.0), 0.40)
    place_foley(foley_buf, "gun_cock_slide.wav", t_rew1 - 0.05, gain=0.64, rate=1.16, hp=320.0, dur=0.15, pan=-0.16, fade_in=0.0008)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_scrape_slide.wav", rate=1.18, bp=(300.0, 4400.0), dur=0.18, fade_in=0.001), t_cl - 0.10, gain=0.44, ndc_x=-0.08, dist_m=0.78, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_clank_heavy.wav", rate=0.92, bp=(180.0, 4200.0), dur=0.22, fade_in=0.0005), t_cl, gain=0.78, ndc_x=0.0, dist_m=0.76, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.08, hp=380.0, dur=0.14, fade_in=0.0004), t_cl + 0.012, gain=0.56, ndc_x=0.06, dist_m=0.76, room_key=ROOM)

    # 4. SHOT 2 (SPEECH-FREE GAP!) + DOPPLER BULLET-CAM
    t_s2, t_br2 = _t("shot2_fire"), _t("brass_casing_2")
    place_hollywood_gunshot_4layer(hero_buf, rev_buf, t_s2, caliber="9mm", surface="vault_steel", cold_open=False, seed=56, pan=0.06, gain=0.96, room_key=ROOM, brass_delay_s=t_br2 - t_s2)
    bc2 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.44, fade_in=0.006), 14500.0, 680.0, 13500.0, 0.48, -0.50, 1.20, 0.80)
    mix_into_buffer(foley_buf, bc2, int(round(_t("bullet_cam_2") * SR)), gain=0.44)

    # 5. SOLID CNC CUTAWAY: BORON-STEEL CORE CRUSHING 9MM FLAT INTO COPPER SHRAPNEL (0% REVERB, ZERO HISS!)
    t_cut0, t_cut1, t_shr = _t("cutaway_start"), _t("cutaway_end"), _t("shrapnel_spray")
    clg = load_foley("metal_impact_clang.wav", rate=1.14, bp=(260.0, 6400.0), dur=0.18, fade_in=0.0004)
    ld_th = load_foley("gold_lead_thud_dull_0ms.wav", rate=1.04, bp=(140.0, 2800.0), dur=0.16, fade_in=0.0004)
    ric = load_foley("bullet_ricochet.wav", rate=1.18, bp=(420.0, 7400.0), dur=0.18, fade_in=0.0004)
    for si in range(7):
        u = si / 6.0
        ts = t_cut0 + 0.06 + (t_cut1 - t_cut0 - 0.20) * (u ** 1.15)
        src_x = clg if (si % 3 == 0) else (ld_th if (si % 3 == 1) else ric)
        place_spatial_cue(foley_buf, None, vary_foley(src_x, k=si + 28, seed=0.37, pitch_pct=0.04, vel=0.92 - 0.25 * u), ts, gain=0.42, ndc_x=(-0.22 if si % 2 == 0 else 0.22), dist_m=0.22, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(hero_buf, None, load_foley("bullet_ricochet.wav", rate=1.26, hp=520.0, dur=0.22, fade_in=0.0004), t_shr, gain=0.58, ndc_x=0.14, dist_m=0.22, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("electric_spark_zap.wav", rate=1.28, hp=780.0, dur=0.16, fade_in=0.0004), t_shr + 0.012, gain=0.40, ndc_x=-0.14, dist_m=0.22, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_foley(foley_buf, "cinema_riser_tension.wav", sil_win[0] - 1.32, gain=0.44, rate=1.00, bp=(160.0, 3200.0), offset_s=1.05, dur=1.30, fade_in=0.08, fade_out=0.012, auto_trim=False)

    # 6. CLIMAX STEEL PANCAKE DEAD-STOP + HERO SMUG KEY UNLOCK & SHACKLE POP
    t_hit, t_key, t_pop = _t("bullet_stop"), _t("key_unlock"), _t("shackle_pop")
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_impact_clang.wav", rate=0.88, bp=(220.0, 6200.0), dur=0.28, fade_in=0.0003), t_hit, gain=0.92, ndc_x=0.0, dist_m=0.52, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_clank_heavy.wav", rate=0.82, lp=2600.0, dur=0.26, fade_in=0.0004), t_hit + 0.002, gain=0.88, ndc_x=-0.05, dist_m=0.52, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("bullet_ricochet.wav", rate=1.14, hp=600.0, dur=0.22, fade_in=0.0005), t_hit + 0.008, gain=0.54, ndc_x=0.16, dist_m=0.55, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hit + 0.003, gain=0.80, rate=0.85, hp=32.0, lp=150.0, offset_s=0.20, dur=0.38, auto_trim=False, fade_in=0.003)
    place_spatial_cue(foley_buf, rev_buf, load_foley("keypad_click_0ms.wav", rate=1.22, bp=(480.0, 7200.0), dur=0.09, fade_in=0.0003), t_key, gain=0.52, ndc_x=0.06, dist_m=0.55, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_scrape_slide.wav", rate=1.36, bp=(500.0, 6200.0), dur=0.14, fade_in=0.001), t_key + 0.08, gain=0.40, ndc_x=0.06, dist_m=0.55, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.16, bp=(340.0, 6800.0), dur=0.14, fade_in=0.0003), t_pop, gain=0.72, ndc_x=0.04, dist_m=0.52, room_key=ROOM)

    # 7. SHOCK 3D FOREHEAD HEADSHOT (headshot_fire = 20.70s)
    t_hf, t_hi, t_hx = _t("headshot_fire"), _t("headshot_impact"), _t("headshot_exit")
    place_hollywood_gunshot_4layer(hero_buf, rev_buf, t_hf, caliber="9mm", surface="vault_steel", cold_open=True, seed=98, pan=-0.18, gain=1.00, room_key=ROOM, brass_delay_s=0.28)
    zip_hs = doppler_lpf_sweep(load_foley("bullet_whizz.wav", rate=1.28, hp=520.0, dur=0.14, fade_in=0.0005, fade_out=0.012), 16500.0, 950.0, 14000.0, -0.45, 0.25, 1.24, 0.86)
    mix_into_buffer(hero_buf, zip_hs, int(round((t_hf + 0.008) * SR)), gain=0.76)
    place_spatial_cue(hero_buf, rev_buf, load_foley("resin_shatter_dense_0ms.wav", rate=1.18, bp=(550.0, 7200.0), dur=0.16, fade_in=0.0003), t_hi, gain=0.84, ndc_x=0.0, dist_m=0.65, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=1.08, bp=(110.0, 3200.0), dur=0.22, fade_in=0.0003), t_hi + 0.001, gain=0.96, ndc_x=0.0, dist_m=0.65, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=1.16, bp=(160.0, 4200.0), dur=0.18, fade_in=0.0003), t_hi + 0.002, gain=0.86, ndc_x=0.04, dist_m=0.65, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hi + 0.003, gain=0.62, rate=0.96, hp=34.0, lp=92.0, offset_s=0.20, dur=0.22, auto_trim=False, fade_in=0.002)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_clank_heavy.wav", rate=1.10, bp=(300.0, 5200.0), dur=0.16, fade_in=0.0005), t_hx + 0.22, gain=0.40, ndc_x=0.12, dist_m=0.85, room_key=ROOM)

    # 8. UNIFIED WORKSHOP FDN RETURN + STRICT 0.00000 SILENCE LOCK + ZERO BACKGROUND HISS BED
    wet = convolve_room_bus(rev_buf, room_key=ROOM, sr=SR, climax_sil=sil_win)
    wm, ws = 0.5 * (wet[:, 0] + wet[:, 1]), 0.5 * (wet[:, 0] - wet[:, 1]) * 0.68
    foley_buf = (foley_buf + np.column_stack([wm + ws, wm - ws])).astype(np.float32)
    zero_silence_window(hero_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    zero_silence_window(foley_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    amb_buf = np.zeros((n_tot, 2), dtype=np.float32)

    pk_h = _write_clean_wav(hero_buf, out_wav, preserve_0ms=True)
    pk_f = _write_clean_wav(foley_buf, FOLEY_WAV, preserve_0ms=False)
    pk_a = _write_clean_wav(amb_buf, AMB_WAV, preserve_0ms=False)
    print(f"[gen_sfx] S3-28 V7 Real CC0 Foley ({DURATION_S:.2f}s) -> {out_wav.name} (hero={pk_h:.2f}, foley={pk_f:.2f}, amb={pk_a:.4f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
