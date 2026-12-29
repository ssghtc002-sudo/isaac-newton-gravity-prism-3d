"""gen_sfx.py — S3-14 V5 100% Real CC0 Cinema Foley, 3D Spatial Acoustics & Unified Loft FDN Bus (<= 340L)."""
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
import p14_contract as C  # noqa: E402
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
ROOM = "studio_loft"  # Loft Ballistic Study FDN: RT60 0.52s, 10ms pre-delay, room_tone_studio_loop


def _t(ev_key: str) -> float:
    return float(C.EV[ev_key]) / float(C.FPS)


def _sp(world_pos: tuple[float, float, float], f: float) -> tuple[float, float]:
    return world_to_spatial_params(world_pos, C.camera_pose_tuple, f)


def _place_rev_foley(buf: np.ndarray, name: str, t_s: float, gain: float, rate: float, bp: tuple[float, float], dur: float) -> None:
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
    """Build S3-14 V5 split Hero SFX, Foley+Loft FDN Return, and Studio Loft Ambience stems (0 synth violations)."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(V.DURATION_S * SR))
    hero_buf = np.zeros((n_tot, 2), dtype=np.float32)
    foley_buf = np.zeros((n_tot, 2), dtype=np.float32)
    rev_buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_sil0, t_hit, t_res = _t("bgm_silence_start"), _t("bullet_stop"), _t("bgm_resume")
    sil_win = (t_sil0, t_hit - 0.006)  # 18.1000..18.2940s pure master breath right into f1098!

    # 1. SHOT 1 HOOK (0.000s, cold_open=True): 4-layer 9mm Glock + wood-bench brass bounces + Doppler Bullet-Cam whoosh
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, 0.000, caliber="9mm", surface="wood_bench", cold_open=True,
        seed=14, pan=-0.06, gain=0.98, room_key=ROOM, brass_delay_s=_t("brass_casing_1"),
    )
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=1.18, bp=(250.0, 950.0), dur=0.09, fade_in=0.0006), _t("brass_casing_1"), gain=0.28, ndc_x=0.22, dist_m=1.15, room_key=ROOM)
    bc1 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.44, fade_in=0.004), 16000.0, 900.0, 14000.0, -0.58, 0.54, 1.18, 0.84)
    mix_into_buffer(foley_buf, bc1, int(round(0.28 * SR)), gain=0.48)

    # 2. TWO CHEST-TAPED PHONE BOOKS HIT (two_books_hit=f172): chest brace + spine pop + paper rip + heavy book thump + flutter
    ndc_c0, dist_c0 = _sp(C.HERO_CHEST_WORLD, 96.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=0.88, bp=(220.0, 3200.0), dur=0.24, fade_in=0.008), 1.56, gain=0.34, ndc_x=ndc_c0, dist_m=dist_c0, room_key=ROOM)

    t_h2 = _t("two_books_hit")
    ndc_h2, dist_h2 = _sp((0.0, C.Y_TWO_FRONT, C.Z_LINE), float(C.EV["two_books_hit"]))
    place_spatial_cue(hero_buf, rev_buf, load_foley("paper_shred_pop_0ms.wav", rate=1.04, bp=(380.0, 6800.0), dur=0.22, fade_in=0.0004), t_h2, gain=0.88, ndc_x=ndc_h2, dist_m=dist_h2, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("paper_card_rip_0ms.wav", rate=1.02, bp=(400.0, 5500.0), dur=0.24, fade_in=0.0005), t_h2 + 0.003, gain=0.82, ndc_x=ndc_h2, dist_m=dist_h2, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("book_thump_heavy_0ms.wav", rate=0.98, lp=1200.0, dur=0.26, fade_in=0.0006), t_h2 + 0.004, gain=0.86, ndc_x=ndc_h2, dist_m=dist_h2, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.94, lp=780.0, dur=0.26, fade_in=0.0008), t_h2 + 0.012, gain=0.72, ndc_x=ndc_h2, dist_m=dist_h2, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_h2 + 0.004, gain=0.52, rate=0.92, hp=32.0, lp=85.0, offset_s=0.20, dur=0.26, auto_trim=False, fade_in=0.003)
    place_spatial_cue(foley_buf, rev_buf, load_foley("book_pages_flutter_0ms.wav", rate=1.10, bp=(420.0, 6200.0), dur=0.34, fade_in=0.002), t_h2 + 0.022, gain=0.56, ndc_x=ndc_h2 + 0.14, dist_m=dist_h2, room_key=ROOM)

    # 3. SIX PHONE BOOKS RIP-THROUGH (six_books_entry=f224..six_books_exit=f316): 6 varied 3D book rips + Doppler exit whizz
    t_s6_0, t_s6_1 = _t("six_books_entry"), _t("six_books_exit")
    b_pop = load_foley("paper_shred_pop_0ms.wav", bp=(340.0, 6400.0), dur=0.16, fade_in=0.0004)
    b_rip = load_foley("paper_card_rip_0ms.wav", bp=(400.0, 5500.0), dur=0.18, fade_in=0.0005)
    b_thm = load_foley("book_thump_heavy_0ms.wav", lp=1100.0, dur=0.18, fade_in=0.0006)
    b_flt = load_foley("book_pages_flutter_0ms.wav", bp=(380.0, 5800.0), dur=0.26, fade_in=0.002)
    for bi in range(6):
        u = bi / 5.0
        tb = t_s6_0 + u * (t_s6_1 - t_s6_0)
        ndc_b, dist_b = _sp((0.0, C.Y_SIX_FRONT + (bi + 0.5) * C.BOOK_THICK, C.Z_LINE), tb * C.FPS)
        vel_b = 0.78 + 0.22 * u
        place_spatial_cue(hero_buf, rev_buf, vary_foley(b_pop, k=bi, seed=0.17, vel=vel_b), tb, gain=0.72, ndc_x=ndc_b, dist_m=dist_b, room_key=ROOM)
        place_spatial_cue(hero_buf, rev_buf, vary_foley(b_rip, k=bi + 9, seed=0.31, vel=vel_b), tb + 0.003, gain=0.66, ndc_x=ndc_b, dist_m=dist_b, room_key=ROOM)
        place_spatial_cue(hero_buf, rev_buf, vary_foley(b_thm, k=bi + 19, seed=0.53, vel=vel_b), tb + 0.005, gain=0.62, ndc_x=ndc_b, dist_m=dist_b, room_key=ROOM)
        if bi % 2 == 1:
            place_spatial_cue(foley_buf, rev_buf, vary_foley(b_flt, k=bi + 29, seed=0.73, vel=vel_b), tb + 0.018, gain=0.46, ndc_x=ndc_b + 0.16, dist_m=dist_b, room_key=ROOM)
    whz = doppler_lpf_sweep(load_foley("bullet_whizz.wav", hp=260.0, dur=0.36, fade_in=0.002), 18000.0, 620.0, 17000.0, -0.66, 0.68, 1.22, 0.78)
    mix_into_buffer(foley_buf, whz, int(round((t_s6_1 + 0.01) * SR)), gain=0.62)
    place_spatial_cue(foley_buf, rev_buf, load_foley("paper_riffle_flip_0ms.wav", rate=1.14, bp=(360.0, 5800.0), dur=0.36, fade_in=0.002), t_s6_1 + 0.015, gain=0.48, ndc_x=0.34, dist_m=1.18, room_key=ROOM)

    # 4. COAXIAL TIME REWIND (rewind_start=f348..rewind_end=f428): reversed paper suction + whooshes -> dry Glock slide
    t_rew0, t_rew1 = _t("rewind_start"), _t("rewind_end")
    place_foley(foley_buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.54, rate=1.20, bp=(220.0, 4800.0), dur=0.48, pan=-0.16)
    _place_rev_foley(foley_buf, "paper_card_rip_0ms.wav", t_rew0 + 0.08, 0.62, 1.10, (300.0, 5400.0), 0.30)
    _place_rev_foley(foley_buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.22, 0.64, 1.20, (260.0, 5200.0), 0.52)
    _place_rev_foley(foley_buf, "cinema_whoosh_fast.wav", t_rew0 + 0.58, 0.56, 1.34, (280.0, 5400.0), 0.46)
    place_foley(foley_buf, "gun_cock_slide.wav", t_rew1 - 0.08, gain=0.68, rate=1.16, hp=320.0, dur=0.16, pan=-0.18, fade_in=0.0008)

    # 5. EIGHT-BOOK ZERO-GAP STACK SLAM (stack_start=f444..stack_lock=f556): 8 varied 3D book slams + steel clamp lock!
    t_st0, t_st1 = _t("stack_start"), _t("stack_lock")
    for idx in range(8):
        u = idx / 7.0
        ti = t_st0 + u * (t_st1 - t_st0 - 0.05)
        ndc_i, dist_i = _sp(C.stack_book_pos_at(idx, ti * C.FPS), ti * C.FPS)
        vel_i = 0.72 + 0.28 * u
        place_spatial_cue(hero_buf, rev_buf, vary_foley(b_thm, k=idx + 40, seed=0.23, vel=vel_i), ti, gain=0.80, ndc_x=ndc_i, dist_m=dist_i, room_key=ROOM)
        place_spatial_cue(foley_buf, rev_buf, vary_foley(b_rip, k=idx + 55, seed=0.47, vel=vel_i), ti + 0.003, gain=0.44, ndc_x=ndc_i, dist_m=dist_i, room_key=ROOM)
        if idx % 2 == 0:
            place_spatial_cue(foley_buf, rev_buf, vary_foley(b_flt, k=idx + 70, seed=0.67, vel=vel_i), ti + 0.010, gain=0.32, ndc_x=ndc_i, dist_m=dist_i, room_key=ROOM)
    ndc_lk, dist_lk = _sp((0.0, C.Y_STACK_FRONT, C.Z_LINE), float(C.EV["stack_lock"]))
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.06, hp=360.0, dur=0.22, fade_in=0.0005), t_st1, gain=0.72, ndc_x=ndc_lk, dist_m=dist_lk, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=0.92, bp=(180.0, 2200.0), dur=0.20, fade_in=0.003), t_st1 + 0.012, gain=0.38, ndc_x=ndc_lk, dist_m=dist_lk, room_key=ROOM)

    # 6. SHOT 2 (FIXED synced to shot2_fire=f572, brass_casing_2=f586, bullet_cam_2=f590 — SPEECH-FREE GAP!)
    t_s2 = _t("shot2_fire")
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_s2, caliber="9mm", surface="wood_bench", cold_open=False,
        seed=28, pan=0.06, gain=0.96, room_key=ROOM, brass_delay_s=_t("brass_casing_2") - t_s2,
    )
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=1.22, bp=(250.0, 950.0), dur=0.09, fade_in=0.0006), _t("brass_casing_2"), gain=0.26, ndc_x=-0.22, dist_m=1.10, room_key=ROOM)
    bc2 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.46, fade_in=0.003), 18000.0, 650.0, 15000.0, 0.56, -0.58, 1.20, 0.80)
    mix_into_buffer(foley_buf, bc2, int(round(_t("bullet_cam_2") * SR)), gain=0.58)

    # 7. X-RAY PAPER-SHAVING & BLUNT PLUG SUB-SPACE (FIXED xray_start=f652..xray_end=f972, 0% REVERB, +3dB@120Hz PROXIMITY!)
    t_xr0, t_xr1, t_plug = _t("xray_start"), _t("xray_end"), _t("plug_form")
    place_bed(foley_buf, "underwater_rumble.wav", t_xr0, t_xr1, gain=0.044, lo=38.0, hi=160.0, fade_s=0.16, rate=0.78)
    place_bed(foley_buf, "smoke_hiss_vent.wav", t_xr0, t_xr1, gain=0.036, lo=360.0, hi=2800.0, fade_s=0.16, rate=0.88)
    xr_pop = load_foley("paper_shred_pop_0ms.wav", bp=(280.0, 3800.0), dur=0.10, fade_in=0.0005)
    xr_rip = load_foley("paper_card_rip_0ms.wav", bp=(320.0, 4200.0), dur=0.12, fade_in=0.0005)
    for si in range(14):
        u = si / 13.0
        ts = t_xr0 + 0.05 + (t_xr1 - t_xr0 - 0.14) * (u ** 1.32)
        vel_x = 0.96 - 0.36 * u
        pan_x = -0.32 if (si % 2 == 0) else 0.32
        clip_x = vary_foley(xr_pop if (si % 2 == 0) else xr_rip, k=si + 90, seed=0.29, pitch_pct=0.045, vel=vel_x)
        place_spatial_cue(foley_buf, None, clip_x, ts, gain=0.38, ndc_x=pan_x, dist_m=0.22, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
        if si % 3 == 0:
            sub_clip = vary_foley(b_thm if ts >= t_plug else b_flt, k=si + 115, seed=0.61, vel=vel_x)
            place_spatial_cue(foley_buf, None, sub_clip, ts + 0.012, gain=0.28, ndc_x=-pan_x, dist_m=0.22, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)

    # 8. PAPER-PLUG COMPRESSION STRAIN (f1054..1084) + OFFSET-SLICED TENSION RISER peaking 15ms pre-silence!
    t_str = 1054.0 / float(C.FPS)  # 17.567s -> finishes cleanly before 18.100s silence
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=0.72, bp=(160.0, 1900.0), dur=0.44, fade_in=0.015, fade_out=0.025), t_str, gain=0.42, ndc_x=0.08, dist_m=0.36, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("book_thump_heavy_0ms.wav", rate=0.76, lp=640.0, dur=0.32, fade_in=0.014, fade_out=0.025), t_str + 0.06, gain=0.36, ndc_x=-0.06, dist_m=0.36, room_key=ROOM)
    place_foley(foley_buf, "cinema_riser_tension.wav", t_sil0 - 1.46, gain=0.44, rate=1.00, bp=(160.0, 3400.0), offset_s=0.95, dur=1.44, fade_in=0.08, fade_out=0.012, auto_trim=False)

    # 9. CLIMAX BOOK #8 DEAD STOP (f1098) + RUBBERBAND SLOW-MO PAPER-CLOUD FLUTTER (f1098..1160) + f1104 SUB DROP
    ndc_c, dist_c = _sp((0.0, C.Y_BULLET_STOP, C.Z_LINE), float(C.EV["bullet_stop"]))
    place_spatial_cue(hero_buf, rev_buf, load_foley("paper_shred_pop_0ms.wav", rate=1.06, bp=(320.0, 6200.0), dur=0.22, fade_in=0.0004), t_hit, gain=0.90, ndc_x=ndc_c, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("paper_card_rip_0ms.wav", rate=1.00, bp=(380.0, 5600.0), dur=0.24, fade_in=0.0004), t_hit + 0.002, gain=0.88, ndc_x=ndc_c, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("book_thump_heavy_0ms.wav", rate=0.84, lp=920.0, dur=0.28, fade_in=0.0006), t_hit + 0.003, gain=0.98, ndc_x=ndc_c, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.86, lp=480.0, dur=0.26, fade_in=0.0008), t_hit + 0.004, gain=0.72, ndc_x=ndc_c, dist_m=dist_c, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hit + 0.004, gain=0.76, rate=0.86, hp=32.0, lp=82.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.003)
    # Crisp rubberband slow-mo paper-cloud flutter synced exactly across f1098..1160 (18.300..19.333s = 1.033s)
    rb_flt = rubberband_slowmo_wav(load_foley("book_pages_flutter_0ms.wav", bp=(260.0, 5600.0), dur=0.28, fade_in=0.002), tempo=0.26, pitch=0.68, transients="crisp")[: int(1.02 * SR)]
    rb_rip = rubberband_slowmo_wav(load_foley("paper_card_rip_0ms.wav", bp=(280.0, 5200.0), dur=0.18, fade_in=0.002), tempo=0.25, pitch=0.65, transients="crisp")[: int(0.68 * SR)]
    place_spatial_cue(foley_buf, rev_buf, rb_flt, t_hit + 0.012, gain=0.60, ndc_x=0.18, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, rb_rip, t_hit + 0.045, gain=0.46, ndc_x=-0.16, dist_m=dist_c, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_res, gain=0.78, rate=0.86, hp=32.0, lp=160.0, offset_s=0.20, dur=0.42, auto_trim=False, fade_in=0.003)

    # 10. ACT 5 PROUD REVEAL (f1204) -> V6 SHOCK HEADSHOT (headshot_fire=f1268 @ 21.133s, impact=f1272, exit=f1276)
    t_stare = _t("stare_beat")
    ndc_st, dist_st = _sp(C.HERO_CHEST_WORLD, float(C.EV["stare_beat"]))
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=0.86, bp=(180.0, 2400.0), dur=0.26, fade_in=0.008), t_stare, gain=0.34, ndc_x=ndc_st, dist_m=dist_st, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("book_thump_heavy_0ms.wav", rate=1.08, lp=900.0, dur=0.18, fade_in=0.002), t_stare + 0.16, gain=0.38, ndc_x=ndc_st, dist_m=dist_st, room_key=ROOM)

    # Sudden shocking 4-layer 9mm gunshot locked +/-1f to headshot_fire=1268 (21.1333s)
    t_hs_fire, t_hs_imp, t_hs_exit = _t("headshot_fire"), _t("headshot_impact"), _t("headshot_exit")
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_hs_fire, caliber="9mm", surface="wood_bench", cold_open=False,
        seed=42, pan=-0.06, gain=0.90, room_key=ROOM, brass_delay_s=0.22,
    )
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=1.20, bp=(250.0, 950.0), dur=0.09, fade_in=0.0006), t_hs_fire + 0.22, gain=0.26, ndc_x=-0.20, dist_m=1.12, room_key=ROOM)

    # Super-fast bullet zip racing across frame between headshot_fire (21.133s) and headshot_impact (21.200s)
    hs_zip = doppler_lpf_sweep(load_foley("bullet_whizz.wav", rate=1.38, bp=(420.0, 9200.0), dur=0.14, fade_in=0.002, fade_out=0.025), 10500.0, 950.0, 9200.0, -0.52, 0.48, 1.28, 0.84)
    mix_into_buffer(foley_buf, hs_zip, int(round((t_hs_fire + 0.022) * SR)), gain=0.46)
    place_spatial_cue(foley_buf, rev_buf, load_foley("bullet_cam_whoosh_0ms.wav", rate=1.55, bp=(550.0, 7800.0), dur=0.10, fade_in=0.002, fade_out=0.02), t_hs_fire + 0.026, gain=0.34, ndc_x=0.12, dist_m=0.95, room_key=ROOM)

    # Sharp impact thwack locked to headshot_impact=1272 (21.200s) + supersonic exit zip @ headshot_exit=1276 (21.267s)
    ndc_hs, dist_hs = _sp(C.HERO_HEAD_CENTER, float(C.EV["headshot_impact"]))
    place_spatial_cue(hero_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=1.22, bp=(800.0, 5600.0), dur=0.10, fade_in=0.0008), t_hs_imp, gain=0.68, ndc_x=ndc_hs, dist_m=dist_hs, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("card_deal_slap_0ms.wav", rate=0.92, bp=(520.0, 5200.0), dur=0.12, fade_in=0.0008), t_hs_imp + 0.002, gain=0.62, ndc_x=ndc_hs, dist_m=dist_hs, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=1.06, bp=(160.0, 2400.0), dur=0.18, fade_in=0.0008), t_hs_imp + 0.004, gain=0.80, ndc_x=ndc_hs, dist_m=dist_hs, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.96, lp=680.0, dur=0.24, fade_in=0.0008), t_hs_imp + 0.006, gain=0.76, ndc_x=ndc_hs, dist_m=dist_hs, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hs_imp + 0.006, gain=0.60, rate=0.92, hp=32.0, lp=88.0, offset_s=0.20, dur=0.24, auto_trim=False, fade_in=0.003)
    hs_out = doppler_lpf_sweep(load_foley("bullet_whizz.wav", rate=1.32, bp=(380.0, 8800.0), dur=0.20, fade_in=0.002, fade_out=0.03), 9800.0, 720.0, 8600.0, 0.08, 0.78, 1.22, 0.80)
    mix_into_buffer(foley_buf, hs_out, int(round(t_hs_exit * SR)), gain=0.42)
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=0.82, bp=(180.0, 2200.0), dur=0.22, fade_in=0.004), t_hs_exit + 0.16, gain=0.32, ndc_x=ndc_hs, dist_m=dist_hs, room_key=ROOM)

    # 11. UNIFIED SINGLE LOFT FDN ROOM BUS (RT60 0.52s) + CONTINUOUS STUDIO LOFT AMBIENCE BED + PRE-CATCH SILENCE LOCK
    wet_room = convolve_room_bus(rev_buf, room_key=ROOM, sr=SR, climax_sil=sil_win)
    foley_buf = (foley_buf + wet_room).astype(np.float32)
    zero_silence_window(hero_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    zero_silence_window(foley_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    amb_buf = build_room_ambience_bed(ROOM, V.DURATION_S, climax_sil=sil_win, sr=SR, episode_samples_dir=AUDIO_DIR / "samples")

    pk_h = _write_clean_wav(hero_buf, out_wav, preserve_0ms=True)
    pk_f = _write_clean_wav(foley_buf, FOLEY_WAV, preserve_0ms=False)
    pk_a = _write_clean_wav(amb_buf, AMB_WAV, preserve_0ms=False)
    print(f"[gen_sfx] S3-14 V6 Real CC0 Foley + Loft FDN ({V.DURATION_S:.2f}s) -> {out_wav.name} (hero={pk_h:.2f}, foley={pk_f:.2f}, amb={pk_a:.4f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
