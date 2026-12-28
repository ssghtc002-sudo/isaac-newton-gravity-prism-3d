"""gen_sfx.py — S3-19 V5 100% Real CC0 Cinema Foley, 3D Spatial Acoustics & Steel Bank Vault FDN (<= 345L)."""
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
import p19_contract as C  # noqa: E402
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
ROOM = "gold_vault"


def _t(ev_key: str, default_f: int) -> float:
    return float(V.EV.get(ev_key, default_f)) / float(V.FPS)


def _sp(world_pos: tuple[float, float, float], f: float) -> tuple[float, float]:
    return world_to_spatial_params(world_pos, C.camera_pose_tuple, f)


def _place_rev_foley(buf: np.ndarray, name: str, t_s: float, gain: float, rate: float, dur: float, bp: tuple[float, float] | None = None, lp: float | None = None) -> None:
    sig = load_foley(name, rate=rate, bp=bp, lp=lp, dur=dur, fade_in=0.014, fade_out=0.008)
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
    """Build S3-19 V5 Hero SFX, Foley+Steel Vault FDN (RT60=1.45s), and Vault Ambience stems (0 synth violations)."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(V.DURATION_S * SR))
    hero_buf = np.zeros((n_tot, 2), dtype=np.float32)
    foley_buf = np.zeros((n_tot, 2), dtype=np.float32)
    rev_buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_hit = _t("bullet_stop", 1056)          # 17.6000s buried gold dead-stop
    t_res = _t("bgm_resume", 1062)           # 17.7000s F-Major triumph bloom
    t_sil0 = t_hit - 0.286                   # 17.3140s -> exact 280ms pure digital silence (17.314..17.594s)!
    sil_win = (t_sil0, t_hit - 0.006)

    # 1. SHOT 1 HOOK (0.000s, cold_open=True): 4-layer 9mm Glock + 5 bright vault_steel brass bounces + Doppler Bullet-Cam
    t_br1 = _t("brass_casing_1", 16)
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, 0.000, caliber="9mm", surface="vault_steel", cold_open=True,
        seed=19, pan=-0.04, gain=0.62, room_key=ROOM, brass_delay_s=t_br1,
    )
    # Vault steel floor high-ring glint reinforcement on brass bounces 1 & 2 (HPF 4.5kHz)
    for dt_g, g_g, rt_g in ((0.0, 0.16, 1.18), (0.115, 0.10, 1.24)):
        place_spatial_cue(foley_buf, rev_buf, load_foley("brass_casing_drop.wav", rate=rt_g, hp=4500.0, dur=0.12, fade_in=0.0004), t_br1 + dt_g, gain=g_g, ndc_x=0.24, dist_m=1.15, room_key=ROOM)
    bc1 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.44, fade_in=0.003), 16500.0, 820.0, 14500.0, -0.52, 0.48, 1.18, 0.84)
    mix_into_buffer(foley_buf, bc1, int(round(0.28 * SR)), gain=0.46)

    # 2. BULLET-CAM FLIGHT (f80) -> LIVE PUNCH INTO SOLID 24K GOLD (f276, LPF <= 1.2kHz, ZERO steel ricochet ping!)
    whz1 = doppler_lpf_sweep(load_foley("bullet_whizz.wav", hp=260.0, dur=0.40, fade_in=0.002), 18000.0, 650.0, 16000.0, -0.54, 0.54, 1.20, 0.80)
    mix_into_buffer(foley_buf, whz1, int(round(_t("bullet_cam_1", 80) * SR)), gain=0.48)

    t_imp = _t("live_impact", 276)
    ndc_im, dist_im = _sp((0.0, C.Y_BAR_FRONT, C.Z_LINE), 276.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("gold_lead_thud_dull_0ms.wav", rate=0.86, lp=1100.0, dur=0.34, fade_in=0.0004), t_imp, gain=0.94, ndc_x=ndc_im, dist_m=dist_im, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=0.76, lp=740.0, dur=0.26, fade_in=0.0005), t_imp + 0.002, gain=0.86, ndc_x=ndc_im, dist_m=dist_im, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_clank_heavy.wav", rate=0.65, lp=950.0, dur=0.26, fade_in=0.0006), t_imp + 0.004, gain=0.66, ndc_x=ndc_im - 0.06, dist_m=dist_im, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("mud_squelch.wav", rate=0.86, bp=(180.0, 1150.0), dur=0.22, fade_in=0.001), t_imp + 0.008, gain=0.48, ndc_x=ndc_im + 0.06, dist_m=dist_im, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("ship_hull_groan.wav", rate=0.86, bp=(120.0, 920.0), dur=0.34, fade_in=0.006), t_imp + 0.020, gain=0.30, ndc_x=ndc_im, dist_m=dist_im, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_imp + 0.004, gain=0.58, rate=0.81, hp=32.0, lp=82.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.003)

    # 3. COAXIAL TIME REWIND (rewind_start=f372..rewind_end=f438): reversed whoosh + dull gold thud -> crisp lock
    t_rew0, t_rew1 = _t("rewind_start", 372), _t("rewind_end", 438)
    place_foley(foley_buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.54, rate=1.18, bp=(220.0, 4600.0), dur=0.46, pan=-0.14)
    _place_rev_foley(foley_buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.16, 0.58, 1.20, 0.50, bp=(260.0, 5000.0))
    _place_rev_foley(foley_buf, "gold_lead_thud_dull_0ms.wav", t_rew0 + 0.54, 0.42, 1.06, 0.40, lp=1150.0)
    place_foley(foley_buf, "metal_latch_snap.wav", t_rew1 - 0.06, gain=0.52, rate=1.10, hp=360.0, dur=0.14, pan=0.14, fade_in=0.0008)

    # 4. TACTILE MOHS-2.5 FINGERNAIL SCRATCH ON PURE 24K GOLD (nail_touch=f492, nail_scratch=f528..588)
    t_nt, t_ns = _t("nail_touch", 492), _t("nail_scratch", 528)
    ndc_nt, dist_nt = _sp(C.SCRATCH_CORNER_WORLD, 492.0)
    ndc_ns, dist_ns = _sp(C.SCRATCH_CORNER_WORLD, 540.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=1.62, bp=(750.0, 3800.0), dur=0.055, fade_in=0.0008), t_nt, gain=0.34, ndc_x=ndc_nt, dist_m=dist_nt, room_key=ROOM, wet_scale=0.35)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_scrape_slide.wav", rate=1.30, bp=(950.0, 4400.0), dur=0.76, fade_in=0.012, fade_out=0.06), t_ns, gain=0.46, ndc_x=ndc_ns, dist_m=dist_ns, room_key=ROOM, wet_scale=0.40)
    place_spatial_cue(foley_buf, rev_buf, load_foley("paper_card_rip_0ms.wav", rate=0.66, bp=(480.0, 2400.0), dur=0.54, fade_in=0.014, fade_out=0.05), t_ns + 0.03, gain=0.34, ndc_x=ndc_ns + 0.06, dist_m=dist_ns, room_key=ROOM, wet_scale=0.30)
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=1.38, bp=(600.0, 2800.0), dur=0.16, fade_in=0.004), t_ns + 0.28, gain=0.26, ndc_x=ndc_ns, dist_m=dist_ns, room_key=ROOM, wet_scale=0.30)

    # 5. SLOW-MO CRATER CARVE & CLAY-LIKE DUCTILE GOLD PEEL (f636..f720, LPF <= 1.2kHz — ZERO bright steel ring!)
    t_sl0, t_pl = _t("slow_impact", 636), _t("clay_peel_peak", 720)
    ndc_sl, dist_sl = _sp((0.0, C.Y_BAR_FRONT, C.Z_LINE), 636.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("gold_lead_thud_dull_0ms.wav", rate=0.68, lp=920.0, dur=0.38, fade_in=0.001), t_sl0, gain=0.78, ndc_x=ndc_sl, dist_m=dist_sl, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=0.66, lp=620.0, dur=0.32, fade_in=0.001), t_sl0 + 0.003, gain=0.68, ndc_x=ndc_sl, dist_m=dist_sl, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("mud_squelch.wav", rate=0.72, bp=(160.0, 1150.0), dur=0.44, fade_in=0.008), t_sl0 + 0.012, gain=0.50, ndc_x=ndc_sl + 0.08, dist_m=dist_sl, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_sl0 + 0.004, gain=0.46, rate=0.80, hp=32.0, lp=82.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.003)

    ndc_pl, dist_pl = _sp((0.0, C.Y_BAR_FRONT + 0.014, C.Z_LINE), 720.0)
    peel_sl = rubberband_slowmo_wav(load_foley("metal_tear_rupture.wav", lp=1150.0, dur=0.22, fade_in=0.004), tempo=0.30, pitch=0.68, transients="crisp")[: int(0.74 * SR)]
    place_spatial_cue(foley_buf, rev_buf, peel_sl, t_pl, gain=0.46, ndc_x=ndc_pl, dist_m=dist_pl, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("mud_squelch.wav", rate=0.64, bp=(140.0, 1080.0), dur=0.48, fade_in=0.012), t_pl + 0.018, gain=0.44, ndc_x=ndc_pl - 0.06, dist_m=dist_pl, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("ship_hull_groan.wav", rate=0.80, bp=(110.0, 900.0), dur=0.56, fade_in=0.020), t_pl + 0.026, gain=0.38, ndc_x=ndc_pl, dist_m=dist_pl, room_key=ROOM)

    # 6. X-RAY 2.5x DENSITY CUTAWAY (f798..1044, 0% REVERB, +3dB@120Hz MACRO PROXIMITY!) + OFFSET-SLICED RISER
    t_xr0, t_den, t_msh = _t("xray_start", 798), _t("density_pulse", 864), _t("mushroom_peak", 996)
    place_bed(foley_buf, "underwater_rumble.wav", t_xr0, t_sil0 - 0.02, gain=0.044, lo=38.0, hi=155.0, fade_s=0.14, rate=0.78)
    place_bed(foley_buf, "smoke_hiss_vent.wav", t_xr0, t_sil0 - 0.04, gain=0.026, lo=280.0, hi=1800.0, fade_s=0.16, rate=0.76)
    place_spatial_cue(foley_buf, None, load_foley("sonar_ping.wav", rate=1.16, bp=(360.0, 2400.0), dur=0.42, fade_in=0.004), t_xr0, gain=0.26, ndc_x=-0.10, dist_m=0.35, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(hero_buf, None, load_foley("gold_lead_thud_dull_0ms.wav", rate=0.58, lp=820.0, dur=0.38, fade_in=0.003), t_den, gain=0.66, ndc_x=0.0, dist_m=0.32, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("ship_hull_groan.wav", rate=0.74, bp=(105.0, 840.0), dur=0.46, fade_in=0.012), t_den + 0.018, gain=0.38, ndc_x=0.08, dist_m=0.32, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_den + 0.004, gain=0.42, rate=0.80, hp=32.0, lp=82.0, offset_s=0.20, dur=0.26, auto_trim=False, fade_in=0.003)

    g_tick = load_foley("gold_lead_thud_dull_0ms.wav", lp=950.0, dur=0.14, fade_in=0.001)
    m_tick = load_foley("mud_squelch.wav", bp=(150.0, 1050.0), dur=0.16, fade_in=0.002)
    for k in range(6):
        u = k / 5.0
        tk = t_den + 0.16 + (t_sil0 - t_den - 0.34) * (u ** 1.35)
        clip_k = vary_foley(g_tick if (k % 2 == 0) else m_tick, k=k + 19, seed=0.31, pitch_pct=0.04, vel=0.90 - 0.34 * u)
        place_spatial_cue(foley_buf, None, clip_k, tk, gain=0.32, ndc_x=-0.22 if (k % 2 == 0) else 0.22, dist_m=0.26, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("metal_tear_rupture.wav", rate=0.62, lp=1100.0, dur=0.44, fade_in=0.004), t_msh, gain=0.36, ndc_x=0.08, dist_m=0.30, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_spatial_cue(foley_buf, None, load_foley("gold_lead_thud_dull_0ms.wav", rate=0.72, lp=920.0, dur=0.30, fade_in=0.002), t_msh + 0.012, gain=0.42, ndc_x=-0.06, dist_m=0.30, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
    place_foley(foley_buf, "cinema_riser_tension.wav", t_sil0 - 1.46, gain=0.44, rate=1.00, bp=(150.0, 3200.0), offset_s=0.95, dur=1.44, fade_in=0.08, fade_out=0.012, auto_trim=False)

    # 7. CLIMAX BURIED DEAD-STOP (bullet_stop=f1056 / 17.600s, LPF <= 1.2kHz!) + bgm_resume SUB DROP (f1062)
    ndc_st, dist_st = _sp((0.0, C.Y_BULLET_STOP, C.Z_LINE), 1056.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("gold_lead_thud_dull_0ms.wav", rate=0.72, lp=960.0, dur=0.38, fade_in=0.0004), t_hit, gain=0.96, ndc_x=ndc_st, dist_m=dist_st, room_key=ROOM, xray_weight=0.65)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=0.70, lp=560.0, dur=0.28, fade_in=0.0005), t_hit + 0.002, gain=0.88, ndc_x=ndc_st, dist_m=dist_st, room_key=ROOM, xray_weight=0.65)
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.70, lp=460.0, dur=0.28, fade_in=0.0008), t_hit + 0.004, gain=0.76, ndc_x=ndc_st, dist_m=dist_st, room_key=ROOM, xray_weight=0.65)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hit + 0.004, gain=0.78, rate=0.81, hp=32.0, lp=82.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.003)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_res, gain=0.76, rate=0.84, hp=32.0, lp=165.0, offset_s=0.20, dur=0.44, auto_trim=False, fade_in=0.003)

    # 8. ACT 5 COMEDY PAYOFF — CRITICAL SYNC FIX: f1284 strap snap, f1309/f1332 bar slam+bounce, f1356 EXHALE ONLY!
    ndc_ar, dist_ar = _sp((0.0, 0.96, C.HERO_CHEST_ARMOR_Z0), 1140.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("fabric_whip_flapping.wav", rate=0.86, bp=(160.0, 2200.0), dur=0.32, fade_in=0.010), _t("armor_reveal", 1140), gain=0.44, ndc_x=ndc_ar, dist_m=dist_ar, room_key=ROOM)

    t_str = _t("strap_strain", 1212)
    ndc_sn, dist_sn = _sp((0.0, 0.96, C.HERO_CHEST_ARMOR_Z0), 1212.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=0.76, bp=(200.0, 2800.0), dur=0.36, fade_in=0.006), t_str, gain=0.58, ndc_x=ndc_sn, dist_m=dist_sn, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("burlap_tear_0ms.wav", rate=0.78, bp=(260.0, 3400.0), dur=0.22, fade_in=0.004), t_str + 0.060, gain=0.46, ndc_x=ndc_sn + 0.06, dist_m=dist_sn, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=0.96, hp=400.0, dur=0.14, fade_in=0.001), t_str + 0.120, gain=0.42, ndc_x=ndc_sn - 0.06, dist_m=dist_sn, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=0.82, bp=(180.0, 2200.0), dur=0.24, fade_in=0.008), _t("slump_start", 1272), gain=0.38, ndc_x=ndc_sn, dist_m=dist_sn, room_key=ROOM)

    # Exact STRAP_SNAP_FRAME = 1284 (21.400s): clean real leather/canvas rip + buckle fly-open (ZERO corrupt cable_snap_whip!)
    t_snap = float(C.STRAP_SNAP_FRAME) / float(V.FPS)
    ndc_sp, dist_sp = _sp((0.0, 0.94, 1.12), float(C.STRAP_SNAP_FRAME))
    place_spatial_cue(hero_buf, rev_buf, load_foley("burlap_tear_0ms.wav", rate=1.24, bp=(300.0, 5600.0), dur=0.18, fade_in=0.0004), t_snap, gain=1.28, ndc_x=ndc_sp, dist_m=dist_sp, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=1.18, bp=(280.0, 5200.0), dur=0.18, fade_in=0.0005), t_snap + 0.002, gain=0.92, ndc_x=ndc_sp + 0.06, dist_m=dist_sp, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("bowstring_twang.wav", rate=1.34, bp=(320.0, 3800.0), dur=0.15, fade_in=0.0005), t_snap + 0.003, gain=0.72, ndc_x=ndc_sp - 0.06, dist_m=dist_sp, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.22, hp=380.0, dur=0.14, fade_in=0.0005), t_snap + 0.004, gain=0.90, ndc_x=ndc_sp + 0.08, dist_m=dist_sp, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("fabric_whip_flapping.wav", rate=1.18, bp=(180.0, 2600.0), dur=0.24, fade_in=0.006), 1299.0 / float(V.FPS), gain=0.52, ndc_x=0.14, dist_m=2.10, room_key=ROOM)

    # Exact BAR_FLOOR_HIT_FRAME = 1309 (21.817s): single authoritative 27.4-lb gold bar vault-steel floor slam!
    t_flr = float(C.BAR_FLOOR_HIT_FRAME) / float(V.FPS)
    ndc_fl, dist_fl = _sp((0.0, 0.90, 0.04), float(C.BAR_FLOOR_HIT_FRAME))
    place_spatial_cue(hero_buf, rev_buf, load_foley("gold_lead_thud_dull_0ms.wav", rate=0.72, lp=1400.0, dur=0.42, fade_in=0.0004), t_flr, gain=1.38, ndc_x=ndc_fl, dist_m=dist_fl, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_impact_clang.wav", rate=0.72, bp=(140.0, 4200.0), dur=0.58, fade_in=0.0004), t_flr + 0.002, gain=1.18, ndc_x=ndc_fl - 0.05, dist_m=dist_fl, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_clank_heavy.wav", rate=0.66, lp=2000.0, dur=0.46, fade_in=0.0005), t_flr + 0.004, gain=1.12, ndc_x=ndc_fl + 0.05, dist_m=dist_fl, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("ship_hull_groan.wav", rate=0.82, bp=(110.0, 960.0), dur=0.44, fade_in=0.006), t_flr + 0.018, gain=0.52, ndc_x=ndc_fl, dist_m=dist_fl, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_flr + 0.004, gain=0.78, rate=0.80, hp=32.0, lp=86.0, offset_s=0.20, dur=0.32, auto_trim=False, fade_in=0.003)

    # Hero panicked hop-back boots land (f1325) + Secondary 27-lb gold bar floor bounce locked strictly to f1332!
    ndc_bt, dist_bt = _sp((0.0, 1.18, 0.05), 1325.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=1.12, lp=460.0, dur=0.16, fade_in=0.001), 1325.0 / float(V.FPS), gain=0.54, ndc_x=ndc_bt, dist_m=dist_bt, room_key=ROOM)

    t_bnc = 1332.0 / float(V.FPS)  # 22.200s exact secondary bounce!
    ndc_bn, dist_bn = _sp((0.0, 0.90, 0.04), 1332.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("gold_lead_thud_dull_0ms.wav", rate=0.84, lp=1500.0, dur=0.28, fade_in=0.0006), t_bnc, gain=0.96, ndc_x=ndc_bn, dist_m=dist_bn, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_clank_heavy.wav", rate=0.84, lp=2200.0, dur=0.24, fade_in=0.0008), t_bnc + 0.004, gain=0.78, ndc_x=ndc_bn, dist_m=dist_bn, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("brass_shell_carpet_0ms.wav", rate=0.78, hp=420.0, dur=0.16, fade_in=0.001), t_bnc + 0.014, gain=0.40, ndc_x=ndc_bn - 0.06, dist_m=dist_bn, room_key=ROOM)

    # f1356 (22.600s): ZERO phantom metal slam! Only crisp exasperated exhale/sigh + defeated shoulder drop!
    t_exh = float(V.EV.get("slump_land", 1356)) / float(V.FPS)
    ndc_ex, dist_ex = _sp(C.hero_eyes_world_at(1356.0), 1356.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("pneumatic_release.wav", rate=0.66, bp=(260.0, 1750.0), offset_s=0.12, dur=0.52, fade_in=0.065, fade_out=0.24, auto_trim=False), t_exh, gain=0.34, ndc_x=ndc_ex, dist_m=dist_ex, room_key=ROOM, wet_scale=0.35)
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=0.62, lp=920.0, dur=0.30, fade_in=0.040, fade_out=0.12), t_exh + 0.06, gain=0.28, ndc_x=ndc_ex, dist_m=dist_ex, room_key=ROOM, wet_scale=0.30)

    # 9. UNIFIED SINGLE STEEL VAULT FDN (RT60=1.45s, HF damp=7.2kHz) + CONTINUOUS -31 LUFS VAULT AMBIENCE + SILENCE LOCK
    wet_room = convolve_room_bus(rev_buf, room_key=ROOM, sr=SR, climax_sil=sil_win)
    wm, ws = 0.5 * (wet_room[:, 0] + wet_room[:, 1]), 0.5 * (wet_room[:, 0] - wet_room[:, 1]) * 0.68
    foley_buf = (foley_buf + np.column_stack([wm + ws, wm - ws])).astype(np.float32)
    zero_silence_window(hero_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    zero_silence_window(foley_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    amb_buf = build_room_ambience_bed(ROOM, V.DURATION_S, climax_sil=sil_win, sr=SR, episode_samples_dir=AUDIO_DIR / "samples", target_lufs=-31.0)

    pk_h = _write_clean_wav(hero_buf, out_wav, preserve_0ms=True)
    pk_f = _write_clean_wav(foley_buf, FOLEY_WAV, preserve_0ms=False)
    pk_a = _write_clean_wav(amb_buf, AMB_WAV, preserve_0ms=False)
    print(f"[gen_sfx] S3-19 V5 Real CC0 Foley + Steel Vault FDN (RT60=1.45s, f1309/f1332 slam, f1356 sigh) -> {out_wav.name} (hero={pk_h:.2f}, foley={pk_f:.2f}, amb={pk_a:.4f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
