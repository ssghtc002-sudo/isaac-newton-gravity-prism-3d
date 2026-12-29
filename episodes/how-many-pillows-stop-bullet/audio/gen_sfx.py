"""gen_sfx.py — S3-12 V5 100% Real CC0 Cinema Foley, 3D Spatial Acoustics & Unified Bedroom FDN Bus (<= 310L)."""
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
import p12_contract as C  # noqa: E402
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
    """Build S3-12 V5 split Hero SFX, Foley+FDN Room Return, and Bedroom Ambience stems (0 synth violations)."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(V.DURATION_S * SR))
    hero_buf = np.zeros((n_tot, 2), dtype=np.float32)
    foley_buf = np.zeros((n_tot, 2), dtype=np.float32)
    rev_buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_sil0 = _t("bgm_silence_start", 1086)   # 18.1000s
    t_hit = _t("bullet_stop", 1098)          # 18.3000s
    t_res = _t("bgm_resume", 1104)           # 18.4000s
    sil_win = (t_sil0, t_hit - 0.006)        # 18.1000..18.2940s pure breath right into f1098!

    # 1. SHOT 1 HOOK (0.000s, cold_open=True): 4-layer 9mm Glock + bedroom carpet brass + Doppler Bullet-Cam whoosh
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, 0.000, caliber="9mm", surface="bedroom_carpet", cold_open=True,
        seed=1, pan=-0.06, gain=0.98, room_key="bedroom", brass_delay_s=_t("brass_casing_1", 16),
    )
    bc1 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.44, fade_in=0.004), 16000.0, 900.0, 14000.0, -0.58, 0.52, 1.18, 0.84)
    mix_into_buffer(foley_buf, bc1, int(round(0.28 * SR)), gain=0.48)

    # 2. SINGLE PILLOW GRAB (1.50s) + PIERCE & RUBBERBAND SLOW-MO FEATHER BURST (f296..328)
    ndc_g, dist_g = _sp((0.0, C.Y_SINGLE_PILLOW, C.Z_LINE), 90.0)
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=0.84, lp=2200.0, dur=0.28, fade_in=0.012), 1.50, gain=0.38, ndc_x=ndc_g, dist_m=dist_g, room_key="bedroom")

    t_p1 = _t("pillow1_hit", 296)
    ndc_p1, dist_p1 = _sp((0.0, C.Y_SINGLE_PILLOW, C.Z_LINE), 296.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=1.08, bp=(300.0, 6200.0), dur=0.26, fade_in=0.0004), t_p1, gain=0.86, ndc_x=ndc_p1, dist_m=dist_p1, room_key="bedroom")
    place_spatial_cue(hero_buf, rev_buf, load_foley("pillow_puff_thump_0ms.wav", rate=0.96, lp=1400.0, dur=0.28, fade_in=0.0006), t_p1 + 0.003, gain=0.88, ndc_x=ndc_p1, dist_m=dist_p1, room_key="bedroom")
    place_spatial_cue(hero_buf, rev_buf, load_foley("paper_shred_pop_0ms.wav", rate=0.98, bp=(1200.0, 6200.0), dur=0.16, fade_in=0.0004), t_p1 + 0.002, gain=0.58, ndc_x=ndc_p1, dist_m=dist_p1, room_key="bedroom")
    # Crisp 4x rubberband slow-mo feather-whoosh burst across f296..328 (0.53s)
    feath1 = rubberband_slowmo_wav(load_foley("parachute_canopy_snap.wav", bp=(240.0, 4800.0), dur=0.18, fade_in=0.002), tempo=0.25, pitch=0.65, transients="crisp")[: int(0.54 * SR)]
    place_spatial_cue(foley_buf, rev_buf, feath1, t_p1 + 0.012, gain=0.54, ndc_x=ndc_p1 + 0.14, dist_m=dist_p1, room_key="bedroom")

    # 3. HEAD PASS (head_entry=f342): Doppler supersonic whizz + clean real body thud (replaces corrupt hiss WAV!)
    t_hd = _t("head_entry", 342)
    ndc_h, dist_h = _sp(C.HERO_FACE_IMPACT_WORLD, 342.0)
    whz = doppler_lpf_sweep(load_foley("bullet_whizz.wav", hp=260.0, dur=0.38, fade_in=0.002), 18000.0, 600.0, 18000.0, -0.68, 0.68, 1.22, 0.78)
    mix_into_buffer(foley_buf, whz, int(round((t_hd - 0.04) * SR)), gain=0.62)
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.94, lp=900.0, dur=0.30, fade_in=0.0008), t_hd + 0.008, gain=0.90, ndc_x=ndc_h, dist_m=dist_h, room_key="bedroom")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hd + 0.008, gain=0.48, rate=0.94, hp=32.0, lp=85.0, offset_s=0.20, dur=0.26, auto_trim=False, fade_in=0.003)

    # 4. COAXIAL TIME REWIND (rewind_start=f382..rewind_end=f460): reversed whooshes -> dry Glock slide
    t_rew0, t_rew1 = _t("rewind_start", 382), _t("rewind_end", 460)
    place_foley(foley_buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.54, rate=1.18, bp=(220.0, 4800.0), dur=0.48, pan=-0.16)
    _place_rev_whoosh(foley_buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.16, 0.62, 1.18, (260.0, 5200.0), 0.54)
    _place_rev_whoosh(foley_buf, "cinema_whoosh_fast.wav", t_rew0 + 0.56, 0.56, 1.36, (280.0, 5400.0), 0.48)
    place_foley(foley_buf, "gun_cock_slide.wav", t_rew1 - 0.08, gain=0.68, rate=1.16, hp=320.0, dur=0.16, pan=-0.18, fade_in=0.0008)

    # 5. 7-PILLOW GROUNDED ZERO-GAP STACK SLAM (f474..594): golden-ratio varied camera-locked 3D thumps!
    t_st0, t_st1 = _t("stack_start", 474), _t("stack_lock", 594)
    base_puff = load_foley("pillow_puff_thump_0ms.wav", lp=1600.0, dur=0.22, fade_in=0.001)
    base_clth = load_foley("cloth_rip_cotton_0ms.wav", bp=(220.0, 3400.0), dur=0.18, fade_in=0.001)
    for idx in range(7):
        u = idx / 6.0
        ti = t_st0 + u * (t_st1 - t_st0 - 0.06)
        ndc_i, dist_i = _sp(C.stack_pillow_pos_at(idx, ti * V.FPS), ti * V.FPS)
        vel_i = 0.72 + 0.28 * u
        place_spatial_cue(hero_buf, rev_buf, vary_foley(base_puff, k=idx, seed=0.19, vel=vel_i), ti, gain=0.78, ndc_x=ndc_i, dist_m=dist_i, room_key="bedroom")
        place_spatial_cue(foley_buf, rev_buf, vary_foley(base_clth, k=idx + 11, seed=0.41, vel=vel_i), ti + 0.004, gain=0.52, ndc_x=ndc_i, dist_m=dist_i, room_key="bedroom")

    # 6. SHOT 2 (shot2_fire=f626, SPEECH-FREE GAP!): 4-layer 9mm Glock + sear + carpet brass + Doppler Bullet-Cam
    t_s2 = _t("shot2_fire", 626)
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_s2, caliber="9mm", surface="bedroom_carpet", cold_open=False,
        seed=2, pan=0.06, gain=0.96, room_key="bedroom", brass_delay_s=_t("brass_casing_2", 640) - t_s2,
    )
    bc2 = doppler_lpf_sweep(load_foley("bullet_cam_whoosh_0ms.wav", dur=0.46, fade_in=0.003), 18000.0, 650.0, 15000.0, 0.56, -0.58, 1.20, 0.80)
    mix_into_buffer(foley_buf, bc2, int(round(_t("bullet_cam_2", 644) * SR)), gain=0.58)

    # 7. X-RAY COTTON-SNOWBALL SUB-SPACE (f702..928, 0% ROOM REVERB, +3dB@120Hz MACRO PROXIMITY!)
    t_xr0, t_xr1 = _t("xray_start", 702), _t("xray_end", 928)
    place_bed(foley_buf, "underwater_rumble.wav", t_xr0, t_xr1, gain=0.045, lo=38.0, hi=160.0, fade_s=0.16, rate=0.78)
    place_bed(foley_buf, "smoke_hiss_vent.wav", t_xr0, t_xr1, gain=0.038, lo=340.0, hi=2400.0, fade_s=0.16, rate=0.86)
    rip_s = load_foley("cloth_rip_cotton_0ms.wav", bp=(240.0, 3600.0), dur=0.14, fade_in=0.0006)
    pop_s = load_foley("paper_shred_pop_0ms.wav", bp=(260.0, 3200.0), dur=0.10, fade_in=0.0005)
    for si in range(12):
        u = si / 11.0
        ts = t_xr0 + 0.05 + (t_xr1 - t_xr0 - 0.14) * (u ** 1.35)
        vel_x = 0.96 - 0.36 * u
        pan_x = -0.32 if (si % 2 == 0) else 0.32
        clip_x = vary_foley(rip_s if (si % 2 == 0) else pop_s, k=si + 30, seed=0.29, pitch_pct=0.045, vel=vel_x)
        place_spatial_cue(foley_buf, None, clip_x, ts, gain=0.40, ndc_x=pan_x, dist_m=0.24, room_key="bedroom", xray_weight=1.0, wet_scale=0.0)
        if si % 3 == 0:
            place_spatial_cue(foley_buf, None, vary_foley(base_puff, k=si + 50, seed=0.61, vel=vel_x), ts + 0.014, gain=0.30, ndc_x=-pan_x, dist_m=0.24, room_key="bedroom", xray_weight=1.0, wet_scale=0.0)

    # 8. COTTON-STRETCH CREAK (f1060..1085) + OFFSET-SLICED TENSION RISER peaking 15ms pre-silence!
    t_crk = 1060.0 / float(V.FPS)  # 17.667s -> ends cleanly at 18.083s before 18.100s silence
    place_spatial_cue(foley_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=0.68, bp=(180.0, 2200.0), dur=0.39, fade_in=0.018, fade_out=0.025), t_crk, gain=0.52, ndc_x=0.10, dist_m=0.35, room_key="bedroom")
    place_spatial_cue(foley_buf, rev_buf, load_foley("wood_creak_snap.wav", rate=0.72, bp=(260.0, 1800.0), dur=0.36, fade_in=0.015, fade_out=0.025), t_crk + 0.02, gain=0.36, ndc_x=-0.08, dist_m=0.35, room_key="bedroom")
    place_foley(foley_buf, "cinema_riser_tension.wav", t_sil0 - 1.46, gain=0.44, rate=1.00, bp=(160.0, 3400.0), offset_s=0.95, dur=1.44, fade_in=0.08, fade_out=0.012, auto_trim=False)

    # 9. CLIMAX f1098 FABRIC-SNAP + SUB-THUD + RUBBERBAND FEATHER BLOOM (f1098..1122) + f1104 SUB DROP
    ndc_c, dist_c = _sp((0.0, C.Y_BULLET_STOP, C.Z_LINE), 1098.0)
    place_spatial_cue(hero_buf, rev_buf, load_foley("cloth_rip_cotton_0ms.wav", rate=1.14, bp=(260.0, 5600.0), dur=0.22, fade_in=0.0004), t_hit, gain=0.92, ndc_x=ndc_c, dist_m=dist_c, room_key="bedroom")
    place_spatial_cue(hero_buf, rev_buf, load_foley("parachute_canopy_snap.wav", rate=1.18, bp=(220.0, 4400.0), dur=0.24, fade_in=0.0005), t_hit + 0.002, gain=0.80, ndc_x=ndc_c, dist_m=dist_c, room_key="bedroom")
    place_spatial_cue(hero_buf, rev_buf, load_foley("pillow_puff_thump_0ms.wav", rate=0.84, lp=780.0, dur=0.26, fade_in=0.0008), t_hit + 0.003, gain=0.96, ndc_x=ndc_c, dist_m=dist_c, room_key="bedroom")
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.86, lp=520.0, dur=0.24, fade_in=0.001), t_hit + 0.004, gain=0.72, ndc_x=ndc_c, dist_m=dist_c, room_key="bedroom")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_hit + 0.004, gain=0.76, rate=0.86, hp=32.0, lp=82.0, offset_s=0.20, dur=0.28, auto_trim=False, fade_in=0.003)
    feath2 = rubberband_slowmo_wav(load_foley("parachute_canopy_snap.wav", bp=(260.0, 4600.0), dur=0.16, fade_in=0.002), tempo=0.25, pitch=0.65, transients="crisp")[: int(0.46 * SR)]
    place_spatial_cue(foley_buf, rev_buf, feath2, t_hit + 0.010, gain=0.50, ndc_x=0.16, dist_m=dist_c, room_key="bedroom")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_res, gain=0.78, rate=0.86, hp=32.0, lp=160.0, offset_s=0.20, dur=0.42, auto_trim=False, fade_in=0.003)

    # 10. V6 SHOCKING HEADSHOT FINALE (f1192=19.867s): 4-layer 9mm gunshot + supersonic bullet zip + sharp impact thwack
    t_hs = _t("headshot_fire", 1192)
    t_himp = _t("headshot_impact", 1196)
    t_hex = _t("headshot_exit", 1200)
    place_hollywood_gunshot_4layer(
        hero_buf, rev_buf, t_hs, caliber="9mm", surface="bedroom_carpet", cold_open=True,
        seed=3, pan=-0.42, gain=1.02, room_key="bedroom", brass_delay_s=0.22,
    )
    hs_zip = doppler_lpf_sweep(load_foley("bullet_whizz.wav", rate=1.16, hp=320.0, dur=0.28, fade_in=0.001), 18000.0, 850.0, 18000.0, -0.78, 0.82, 1.28, 0.76)
    mix_into_buffer(foley_buf, hs_zip, int(round((t_hs + 0.010) * SR)), gain=0.78)
    ndc_hs, dist_hs = _sp(C.HERO_HEAD_CENTER, float(V.EV.get("headshot_impact", 1196)))
    place_spatial_cue(hero_buf, rev_buf, load_foley("punch_hit_heavy.wav", rate=1.12, bp=(180.0, 5800.0), dur=0.22, fade_in=0.0004), t_himp, gain=0.96, ndc_x=ndc_hs, dist_m=dist_hs, room_key="bedroom")
    place_spatial_cue(hero_buf, rev_buf, load_foley("body_thud_real_0ms.wav", rate=0.96, lp=1200.0, dur=0.28, fade_in=0.0005), t_himp + 0.002, gain=0.92, ndc_x=ndc_hs, dist_m=dist_hs, room_key="bedroom")
    place_spatial_cue(foley_buf, rev_buf, load_foley("parachute_canopy_snap.wav", rate=1.34, bp=(420.0, 6800.0), dur=0.18, fade_in=0.0004), t_hex, gain=0.58, ndc_x=min(0.85, ndc_hs + 0.28), dist_m=dist_hs, room_key="bedroom")
    place_foley(hero_buf, "cinema_sub_drop.wav", t_himp + 0.004, gain=0.72, rate=0.90, hp=32.0, lp=95.0, offset_s=0.20, dur=0.34, auto_trim=False, fade_in=0.002)

    # 11. UNIFIED SINGLE BEDROOM FDN ROOM BUS + CONTINUOUS BEDROOM AMBIENCE BED + PRE-CATCH SILENCE LOCK
    wet_room = convolve_room_bus(rev_buf, room_key="bedroom", sr=SR, climax_sil=sil_win)
    foley_buf = (foley_buf + wet_room).astype(np.float32)
    zero_silence_window(hero_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    zero_silence_window(foley_buf, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=1.0, sr=SR)
    amb_buf = build_room_ambience_bed("bedroom", V.DURATION_S, climax_sil=sil_win, sr=SR, episode_samples_dir=AUDIO_DIR / "samples")

    pk_h = _write_clean_wav(hero_buf, out_wav, preserve_0ms=True)
    pk_f = _write_clean_wav(foley_buf, FOLEY_WAV, preserve_0ms=False)
    pk_a = _write_clean_wav(amb_buf, AMB_WAV, preserve_0ms=False)
    print(f"[gen_sfx] S3-12 V6 Real CC0 Foley + Headshot + Bedroom FDN -> {out_wav.name} (hero={pk_h:.2f}, foley={pk_f:.2f}, amb={pk_a:.4f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
