"""gen_sfx.py — S3-20 V5 100% Real CC0 Cinema Foley, 3D Spatial Acoustics & Casino Lounge FDN Bus (<= 345L)."""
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
import p20_contract as C  # noqa: E402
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
ROOM = "poker_lounge"

# Exact Beat 6C physical contact landmarks from p20_v4_upgrade.py & p20_cards_and_clamp.py
CARDS_RELEASE_F = 1356   # Hero fingers open (card_release): airy finger-release card flutter ONLY
CARDS_FELT_HIT_F = 1380  # 2S/7D cards impact emerald poker felt (+24f after release): crisp card_deal_slap_0ms!
SHOULDER_CARD_F = 1398   # Charred stray playing card lands softly on hero's right shoulder
SHOULDER_LAND_WORLD = (0.180, 1.210, 1.190)


def _t(ev_key: str, default_f: int) -> float:
    return float(C.EV.get(ev_key, default_f)) / float(C.FPS)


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
    cap = 0.88 if preserve_0ms else 0.92
    if pk > cap:
        y *= cap / pk
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(y * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    return float(np.max(np.abs(y)))


def build_sfx_stem(out_wav: Path = SFX_WAV) -> Path:
    """Build S3-20 V5 Hero SFX, Foley + Casino Lounge FDN (RT60=0.68s), and Lounge Room-Tone stems (0 synth)."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    ROOM_AMBIENCE_SPECS[ROOM] = (
        "room_tone_lounge_loop.wav",
        (("fire_crackle_loop.wav", 0.55, 0.50), ("smoke_hiss_vent.wav", 0.48, 0.50)),
        (90.0, 2800.0),
        -29.0,
    )
    n_tot = int(round(C.DURATION_S * SR))
    hero_buf = np.zeros((n_tot, 2), dtype=np.float32)
    foley_buf = np.zeros((n_tot, 2), dtype=np.float32)
    rev_buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_sil0 = _t("bgm_silence_start", 1086)   # 18.1000s
    t_hit = _t("bullet_stop", 1098)          # 18.3000s
    t_res = _t("bgm_resume", 1104)           # 18.4000s
    sil_win = (t_sil0, t_hit - 0.006)        # 18.1000..18.2940s pure master breath right into f1098!

    # 1. SHOT 1 HOOK (0.000s, cold_open=True): 4-layer 9mm Glock + felt-damped brass taps + Doppler Bullet-Cam
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, 0.000, caliber="9mm", surface="poker_felt", cold_open=True,
        seed=1, pan=-0.06, gain=0.98, room_key=ROOM, brass_delay_s=_t("brass_casing_1", 16),
    )
    bc1 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.44, fade_in=0.004), 16000.0, 850.0, 14000.0, -0.56, 0.52, 1.18, 0.84)
    mix_into_buffer(foley_buf, bc1, int(round(0.28 * SR)), gain=0.48)

    # 2. BEAT 1B — SINGLE POCKET DECK SHRED (deck1_hit=f132 / 2.200s) + RUBBERBAND SLOW-MO CARD-FLUTTER SWOOSH
    t_d1 = _t("deck1_hit", 132)
    ndc_d1, dist_d1 = _sp(C.HERO_POCKET_WORLD, 132.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("paper_card_rip_0ms.wav", rate=1.06, bp=(260.0, 7400.0), dur=0.26, fade_in=0.0004), t_d1, gain=0.88, ndc_x=ndc_d1, dist_m=dist_d1, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("paper_shred_pop_0ms.wav", rate=1.02, bp=(200.0, 5800.0), dur=0.22, fade_in=0.0004), t_d1 + 0.003, gain=0.84, ndc_x=ndc_d1 - 0.06, dist_m=dist_d1, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_d1 + 0.004, gain=0.46, rate=0.92, hp=32.0, lp=85.0, offset_s=0.20, dur=0.24, auto_trim=False, fade_in=0.003)
    place_spatial_cue(foley_buf, rev_buf, load_foley("card_riffle_whip_0ms.wav", rate=1.12, bp=(300.0, 6800.0), dur=0.34, fade_in=0.001), t_d1 + 0.010, gain=0.68, ndc_x=ndc_d1 + 0.12, dist_m=dist_d1, room_key=ROOM)
    flut1 = rubberband_slowmo_wav(load_foley("card_riffle_whip_0ms.wav", bp=(260.0, 6400.0), dur=0.20, fade_in=0.002), tempo=0.28, pitch=0.70, transients="crisp")[: int(0.50 * SR)]
    place_spatial_cue(foley_buf, rev_buf, flut1, t_d1 + 0.016, gain=0.52, ndc_x=ndc_d1 + 0.18, dist_m=dist_d1, room_key=ROOM)

    # 3. BEAT 1C — FIVE-DECK WILD WEST RACK SHRED (f258, f286, f314, f342, f370): varied zero-clone card explosions!
    whz5 = doppler_lpf_sweep(load_foley("bullet_whizz.wav", hp=260.0, dur=0.38, fade_in=0.002), 18000.0, 650.0, 16000.0, -0.66, 0.60, 1.22, 0.78)
    mix_into_buffer(foley_buf, whz5, int(round((_t("five_deck_1", 258) - 0.12) * SR)), gain=0.52)
    base_rip = load_foley("paper_card_rip_0ms.wav", bp=(280.0, 7200.0), dur=0.20, fade_in=0.0004)
    base_pop = load_foley("paper_shred_pop_0ms.wav", bp=(220.0, 5600.0), dur=0.16, fade_in=0.0004)
    base_rif = load_foley("card_riffle_whip_0ms.wav", bp=(320.0, 6600.0), dur=0.24, fade_in=0.001)
    for idx, ev_k in enumerate(("five_deck_1", "five_deck_2", "five_deck_3", "five_deck_4", "five_deck_5")):
        fr_i = int(C.EV[ev_k])
        ti = float(fr_i) / float(C.FPS)
        ndc_i, dist_i = _sp((0.0, C.FIVE_DECK_YS[idx], C.Z_LINE), float(fr_i))
        vel_i = 0.80 + 0.05 * idx
        place_spatial_cue(hero_buf, rev_buf, vary_foley(base_rip, k=idx, seed=0.17, vel=vel_i), ti, gain=0.80, ndc_x=ndc_i, dist_m=dist_i, room_key=ROOM)
        place_spatial_cue(hero_buf, rev_buf, vary_foley(base_pop, k=idx + 9, seed=0.41, vel=vel_i), ti + 0.003, gain=0.72, ndc_x=ndc_i, dist_m=dist_i, room_key=ROOM)
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_rif, k=idx + 19, seed=0.67, vel=vel_i), ti + 0.012, gain=0.56, ndc_x=ndc_i + (0.14 if idx % 2 else -0.14), dist_m=dist_i, room_key=ROOM)
    # Slow-mo Bullet-Time card-flutter bloom off Deck #5 exit (f370)
    flut5 = rubberband_slowmo_wav(load_foley("paper_riffle_flip_0ms.wav", bp=(280.0, 6200.0), dur=0.18, fade_in=0.002), tempo=0.30, pitch=0.72, transients="crisp")[: int(0.42 * SR)]
    place_spatial_cue(foley_buf, rev_buf, flut5, _t("five_deck_5", 370) + 0.015, gain=0.46, ndc_x=0.22, dist_m=1.45, room_key=ROOM)

    # 4. BEAT 2 — COAXIAL TIME REWIND (rewind_start=f396..rewind_end=f462): reversed card/whoosh zip -> dry Glock slide
    t_rew0, t_rew1 = _t("rewind_start", 396), _t("rewind_end", 462)
    place_foley(foley_buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.54, rate=1.20, bp=(220.0, 4800.0), dur=0.48, pan=-0.16)
    _place_rev_foley(foley_buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.14, 0.60, 1.22, (260.0, 5200.0), 0.50)
    _place_rev_foley(foley_buf, "card_riffle_whip_0ms.wav", t_rew0 + 0.34, 0.52, 1.18, (320.0, 6400.0), 0.44)
    _place_rev_foley(foley_buf, "cinema_whoosh_fast.wav", t_rew0 + 0.56, 0.54, 1.38, (280.0, 5400.0), 0.46)
    place_foley(foley_buf, "gun_cock_slide.wav", t_rew1 - 0.08, gain=0.68, rate=1.18, hp=300.0, dur=0.16, pan=-0.18, fade_in=0.0008)

    # 5. BEAT 3 — 8-DECK STACK SLAM (f476..612) + HEAVY STEEL C-CLAMP TORQUE & LOCK (f684)
    base_slp = load_foley("card_deal_slap_0ms.wav", bp=(220.0, 6800.0), dur=0.18, fade_in=0.0004)
    base_wd = load_foley("wood_creak_snap.wav", lp=2200.0, dur=0.13, fade_in=0.0008)
    for idx in range(C.N_CLAMP_DECKS):
        fr_arr = float(C.EV["stack_start"] + idx * 12 + 28)  # Crisp arrival lock into X=0.0 cradle
        ti = fr_arr / float(C.FPS)
        ndc_i, dist_i = _sp((0.0, C.clamp_deck_y(idx), C.Z_LINE), fr_arr)
        vel_i = 0.72 + 0.28 * (idx / 7.0)
        place_spatial_cue(hero_buf, rev_buf, vary_foley(base_slp, k=idx + 30, seed=0.23, vel=vel_i), ti, gain=0.76, ndc_x=ndc_i, dist_m=dist_i, room_key=ROOM)
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_rif[: int(0.14 * SR)], k=idx + 41, seed=0.47, vel=vel_i), ti - 0.024, gain=0.44, ndc_x=ndc_i + (-0.18 if idx % 2 == 0 else 0.18), dist_m=dist_i, room_key=ROOM)
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_wd, k=idx + 53, seed=0.71, vel=vel_i), ti + 0.004, gain=0.46, ndc_x=ndc_i, dist_m=dist_i, room_key=ROOM)
    # Threaded steel C-clamp screw tightening (f612..f684) -> heavy machined clamp lock!
    t_st1, t_cl = _t("stack_lock", 612), _t("clamp_lock", 684)
    ndc_cl, dist_cl = _sp((0.0, 0.60, C.Z_LINE), 684.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_scrape_slide.wav", rate=1.18, bp=(380.0, 4400.0), dur=0.96, fade_in=0.020, fade_out=0.030), t_st1 + 0.12, gain=0.46, ndc_x=ndc_cl - 0.10, dist_m=dist_cl, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("metal_clank_heavy.wav", rate=1.06, bp=(180.0, 4600.0), dur=0.26, fade_in=0.0005), t_cl, gain=0.86, ndc_x=ndc_cl, dist_m=dist_cl, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_latch_snap.wav", rate=1.18, hp=480.0, dur=0.16, fade_in=0.0005), t_cl + 0.012, gain=0.72, ndc_x=ndc_cl + 0.08, dist_m=dist_cl, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_cl + 0.003, gain=0.44, rate=1.00, hp=34.0, lp=88.0, offset_s=0.20, dur=0.22, auto_trim=False, fade_in=0.003)

    # 6. BEAT 4A — SHOT 2 (shot2_fire=f740, SPEECH-FREE GAP 12.22..12.94s!): 4-layer 9mm Glock + felt brass + Doppler Bullet-Cam
    t_s2 = _t("shot2_fire", 740)
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_s2, caliber="9mm", surface="poker_felt", cold_open=False,
        seed=2, pan=0.06, gain=0.96, room_key=ROOM, brass_delay_s=_t("brass_casing_2", 754) - t_s2,
    )
    bc2 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.46, fade_in=0.003), 18000.0, 650.0, 15000.0, 0.56, -0.58, 1.20, 0.80)
    mix_into_buffer(foley_buf, bc2, int(round(_t("bullet_cam_2", 756) * SR)), gain=0.58)

    # 7. BEAT 4B — OPTICAL X-RAY SUB-SPACE (f786..960, 0% ROOM REVERB, +3dB@120Hz MACRO PROXIMITY!)
    t_xr0, t_xr1 = _t("xray_start", 786), _t("xray_end", 960)
    place_bed(foley_buf, "underwater_rumble.wav", t_xr0, t_xr1, gain=0.042, lo=38.0, hi=160.0, fade_s=0.16, rate=0.78)
    place_bed(foley_buf, "smoke_hiss_vent.wav", t_xr0, t_xr1, gain=0.032, lo=360.0, hi=2800.0, fade_s=0.16, rate=0.90)
    xr_rip = load_foley("paper_card_rip_0ms.wav", bp=(260.0, 4800.0), dur=0.12, fade_in=0.0005)
    xr_rif = load_foley("card_riffle_whip_0ms.wav", bp=(300.0, 5200.0), dur=0.13, fade_in=0.0006)
    xr_scr = load_foley("metal_scrape_slide.wav", bp=(220.0, 2400.0), dur=0.22, fade_in=0.006)
    for si in range(12):
        u = si / 11.0
        ts = t_xr0 + 0.04 + (t_xr1 - t_xr0 - 0.12) * (u ** 1.35)
        vel_x = 0.96 - 0.36 * u
        pan_x = -0.30 if (si % 2 == 0) else 0.30
        clip_x = vary_foley(xr_rip if (si % 2 == 0) else xr_rif, k=si + 70, seed=0.29, pitch_pct=0.045, vel=vel_x)
        place_spatial_cue(foley_buf, None, clip_x, ts, gain=0.40, ndc_x=pan_x, dist_m=0.24, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)
        if si % 3 == 0:
            place_spatial_cue(foley_buf, None, vary_foley(xr_scr, k=si + 90, seed=0.59, vel=vel_x), ts + 0.016, gain=0.28, ndc_x=-pan_x, dist_m=0.24, room_key=ROOM, xray_weight=1.0, wet_scale=0.0)

    # 8. BEAT 5 — WIDE-SLUG FRICTION DRAG + DECK #8 BULGE STRAIN + OFFSET-SLICED TENSION RISER (f960..1086)
    ndc_d8, dist_d8 = _sp((0.0, C.Y_BULLET_STOP, C.Z_LINE), 1040.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("metal_scrape_slide.wav", rate=0.72, bp=(180.0, 2200.0), dur=0.88, fade_in=0.025, fade_out=0.04), t_xr1 + 0.10, gain=0.38, ndc_x=ndc_d8, dist_m=dist_d8, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("paper_card_rip_0ms.wav", rate=0.74, bp=(220.0, 3400.0), dur=0.34, fade_in=0.012, fade_out=0.025), 1054.0 / float(C.FPS), gain=0.46, ndc_x=ndc_d8 + 0.08, dist_m=dist_d8, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=0.76, bp=(240.0, 2000.0), dur=0.32, fade_in=0.015, fade_out=0.025), 1062.0 / float(C.FPS), gain=0.36, ndc_x=ndc_d8 - 0.08, dist_m=dist_d8, room_key=ROOM)
    place_foley(foley_buf, "cinema_riser_tension.wav", t_sil0 - 1.46, gain=0.44, rate=1.00, bp=(160.0, 3400.0), offset_s=0.95, dur=1.44, fade_in=0.08, fade_out=0.012, auto_trim=False)

    # 9. CLIMAX f1098 DECK #8 DEAD-STOP + RUBBERBAND CARD-SPLAY BLOOM + f1104 SUB DROP
    ndc_c, dist_c = _sp((0.0, C.Y_BULLET_STOP, C.Z_LINE), 1098.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("paper_card_rip_0ms.wav", rate=1.04, bp=(260.0, 7400.0), dur=0.30, fade_in=0.0004), t_hit, gain=0.94, ndc_x=ndc_c - 0.08, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("paper_shred_pop_0ms.wav", rate=0.92, bp=(200.0, 5600.0), dur=0.24, fade_in=0.0005), t_hit + 0.002, gain=0.84, ndc_x=ndc_c + 0.08, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=0.80, lp=640.0, dur=0.24, fade_in=0.0008), t_hit + 0.003, gain=0.90, ndc_x=ndc_c, dist_m=dist_c, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hit + 0.004, gain=0.78, rate=0.86, hp=32.0, lp=84.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.003)
    splay_flut = rubberband_slowmo_wav(load_foley("card_riffle_whip_0ms.wav", bp=(280.0, 6600.0), dur=0.18, fade_in=0.002), tempo=0.28, pitch=0.70, transients="crisp")[: int(0.48 * SR)]
    place_spatial_cue(foley_buf, rev_buf, splay_flut, t_hit + 0.010, gain=0.52, ndc_x=ndc_c + 0.16, dist_m=dist_c, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("paper_riffle_flip_0ms.wav", rate=1.18, bp=(320.0, 6200.0), dur=0.58, fade_in=0.002), t_hit + 0.016, gain=0.54, ndc_x=ndc_c - 0.14, dist_m=dist_c, room_key=ROOM)
    place_foley(hero_buf, "cinema_sub_drop.wav", t_res, gain=0.78, rate=0.86, hp=32.0, lp=160.0, offset_s=0.20, dur=0.42, auto_trim=False, fade_in=0.003)

    # 10. ACT 5 RELIEF (f1152), 2-7 REVEAL (f1236) & CRITICAL +24f SYNC FIX (f1356 release -> f1380 felt slap -> f1398 shoulder!)
    t_st, t_rev = _t("stare_beat", 1152), _t("card_reveal", 1236)
    ndc_st, dist_st = _sp(C.HERO_EYES_WORLD, 1152.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("card_riffle_whip_0ms.wav", rate=0.90, bp=(320.0, 4200.0), dur=0.16, fade_in=0.006), t_st, gain=0.26, ndc_x=ndc_st, dist_m=dist_st, room_key=ROOM)

    ndc_rv, dist_rv = _sp(C.CARD_REVEAL_WORLD, 1236.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("card_riffle_whip_0ms.wav", rate=1.18, bp=(360.0, 6800.0), dur=0.24, fade_in=0.001), t_rev, gain=0.62, ndc_x=ndc_rv - 0.06, dist_m=dist_rv, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("paper_page_flip_0ms.wav", rate=1.24, bp=(380.0, 6200.0), dur=0.24, fade_in=0.002), t_rev + 0.018, gain=0.50, ndc_x=ndc_rv + 0.08, dist_m=dist_rv, room_key=ROOM)

    # f1356 (22.600s) finger release ONLY -> crisp light mid-air finger-release card flutter (ZERO table impact!)
    t_rel = float(CARDS_RELEASE_F) / float(C.FPS)
    ndc_rl, dist_rl = _sp(C.CARD_REVEAL_WORLD, float(CARDS_RELEASE_F))
    place_spatial_cue(foley_buf, rev_buf, load_foley("paper_page_flip_0ms.wav", rate=1.34, bp=(520.0, 6800.0), dur=0.14, fade_in=0.001), t_rel, gain=0.38, ndc_x=ndc_rl, dist_m=dist_rl, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("card_riffle_whip_0ms.wav", rate=1.28, bp=(600.0, 7400.0), dur=0.12, fade_in=0.001), t_rel + 0.012, gain=0.30, ndc_x=ndc_rl + 0.06, dist_m=dist_rl, room_key=ROOM)

    # f1380 (23.000s, EXACT +24f felt impact!) -> crisp felt-table card slap (`card_deal_slap_0ms.wav`) + soft felt pad settle
    t_flt = float(CARDS_FELT_HIT_F) / float(C.FPS)
    ndc_fl, dist_fl = _sp(C.CARD_DROP_WORLD, float(CARDS_FELT_HIT_F))
    place_spatial_cue(hero_buf, rev_buf, load_foley("card_deal_slap_0ms.wav", rate=1.04, bp=(220.0, 8200.0), dur=0.24, fade_in=0.0003), t_flt, gain=0.92, ndc_x=ndc_fl - 0.06, dist_m=dist_fl, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=1.26, lp=420.0, dur=0.09, fade_in=0.0008), t_flt + 0.002, gain=0.32, ndc_x=ndc_fl, dist_m=dist_fl, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, vary_foley(load_foley("card_deal_slap_0ms.wav", bp=(240.0, 7800.0), dur=0.20, fade_in=0.0004), k=5, seed=0.61, vel=0.78), t_flt + 0.042, gain=0.64, ndc_x=ndc_fl + 0.10, dist_m=dist_fl, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("fabric_whip_flapping.wav", rate=0.88, lp=850.0, dur=0.14, fade_in=0.006), t_flt + 0.030, gain=0.22, ndc_x=0.0, dist_m=dist_fl, room_key=ROOM)

    # f1398 (23.300s) -> soft shoulder card-land brush on hero's right shoulder!
    t_sh = float(SHOULDER_CARD_F) / float(C.FPS)
    ndc_sh, dist_sh = _sp(SHOULDER_LAND_WORLD, float(SHOULDER_CARD_F))
    place_spatial_cue(foley_buf, rev_buf, load_foley("paper_page_flip_0ms.wav", rate=0.94, bp=(320.0, 4400.0), dur=0.22, fade_in=0.003), t_sh, gain=0.38, ndc_x=ndc_sh, dist_m=dist_sh, room_key=ROOM)
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=0.78, bp=(220.0, 2200.0), dur=0.14, fade_in=0.005), t_sh + 0.006, gain=0.20, ndc_x=ndc_sh, dist_m=dist_sh, room_key=ROOM)

    # 11. UNIFIED SINGLE CASINO LOUNGE FDN BUS (RT60=0.68s) + CONTINUOUS `room_tone_lounge_loop` BED + SILENCE LOCK
    wet_room = convolve_room_bus(rev_buf, room_key=ROOM, sr=SR, climax_sil=sil_win)
    foley_buf = (foley_buf + wet_room).astype(np.float32)
    zero_silence_window(hero_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    zero_silence_window(foley_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    amb_buf = build_room_ambience_bed(ROOM, C.DURATION_S, climax_sil=sil_win, sr=SR, episode_samples_dir=AUDIO_DIR / "samples")

    pk_h = _write_clean_wav(hero_buf, out_wav, preserve_0ms=True)
    pk_f = _write_clean_wav(foley_buf, FOLEY_WAV, preserve_0ms=False)
    pk_a = _write_clean_wav(amb_buf, AMB_WAV, preserve_0ms=False)
    print(f"[gen_sfx] S3-20 V5 Real CC0 Foley + Lounge FDN (RT60=0.68s, f1356/f1380/f1398 sync) -> {out_wav.name} (hero={pk_h:.2f}, foley={pk_f:.2f}, amb={pk_a:.4f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
