"""gen_sfx.py — S3-20 V1 100% Real CC0 Studio Foley (`studio_sfx_engine`, 0 synth violations, <= 340 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_voice as V  # noqa: E402
from studio_audio_dsp import mix_into_buffer  # noqa: E402
from studio_sfx_engine import (  # noqa: E402
    SR,
    load_foley,
    place_bed,
    place_foley,
    place_layered,
    set_episode_samples_dir,
)

SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _t(ev_key: str, default_f: int) -> float:
    return float(V.EV.get(ev_key, default_f)) / float(V.FPS)


def _place_reversed_foley(
    buf: np.ndarray,
    name: str,
    t_s: float,
    gain: float = 0.70,
    rate: float = 1.0,
    bp: tuple[float, float] | None = None,
    hp: float | None = None,
    lp: float | None = None,
    dur: float | None = None,
    fade_in: float = 0.008,
    fade_out: float = 0.015,
) -> None:
    """Place a time-reversed real recorded Foley clip for coaxial time-rewind (zero synthesis)."""
    sig = load_foley(name, rate=rate, hp=hp, lp=lp, bp=bp, dur=dur, fade_in=fade_out, fade_out=fade_in)
    rev = sig[::-1].copy()
    mix_into_buffer(buf, rev, int(round(t_s * SR)), gain=gain)


def _enforce_pre_catch_breath(buf: np.ndarray) -> None:
    """Drop SFX cleanly to 0.00000 across the pre-catch breath right before f1098 Deck #8 stop."""
    n_tot = len(buf)
    s0 = max(0, min(n_tot, int(round(_t("bgm_silence_start", 1086) * SR))))
    s_hit = max(s0, min(n_tot, int(round((_t("bullet_stop", 1098) - 0.008) * SR))))
    fade = int(round(0.016 * SR))
    if s0 > fade:
        buf[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    buf[s0:s_hit] = 0.0


def _write_sfx_wav(buf: np.ndarray, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_fi = int(round(0.0008 * SR))  # Preserve 0ms opening 9mm Glock transient!
    n_fo = int(round(0.140 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    _enforce_pre_catch_breath(buf)
    buf = np.tanh(buf * 1.14).astype(np.float32)
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.94:
        buf = buf * (0.94 / pk)
    _enforce_pre_catch_breath(buf)
    pk_out = float(np.max(np.abs(buf)))
    pcm = np.clip(buf * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return pk_out


def build_sfx_stem(out_wav: Path = SFX_WAV) -> Path:
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(V.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_sil0 = _t("bgm_silence_start", 1086)  # 18.1000s
    t_res = _t("bgm_resume", 1104)          # 18.4000s

    # Subtle poker-lounge room tone split cleanly around exact 300ms climax silence
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_sil0 - 0.02, gain=0.0045, lo=95.0, hi=520.0, fade_s=0.14, rate=0.55)
    place_bed(buf, "wind_rush_freefall.wav", t_res + 0.04, V.DURATION_S - 0.08, gain=0.0045, lo=95.0, hi=500.0, fade_s=0.14, rate=0.55)

    # 1. SHOT 1 HOOK (f2 / 0.00s, 0ms attack, SPEECH-FREE 0.00..0.46s!): ZEV Glock 9mm + slide + brass
    place_foley(buf, "gun_click_sear.wav", 0.000, gain=0.66, rate=1.12, pan=-0.12, reverb=0.06, fade_in=0.0002)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.00, "sub_hz": 52.0, "sub_gain": 0.62, "fade_in": 0.0002, "pan": -0.05},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.44, "rate": 1.12, "lp": 340.0, "dur": 0.24, "fade_in": 0.0008, "pan": -0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.72, "rate": 1.20, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": -0.18},
    ], 0.002, master_gain=0.96, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_1", 16), gain=0.66, rate=1.14, hp=520.0, dur=0.22, pan=-0.26, reverb=0.14, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", 0.34, gain=0.56, rate=1.08, dur=0.38, pan=0.08, reverb=0.10, fade_in=0.001)

    # 2. SINGLE POCKET DECK SHRED (deck1_hit=f144): crisp paper-stack blowthrough + fluttering card scatter
    place_layered(buf, [
        {"name": "paper_shred_pop_0ms.wav", "offset_ms": 0.0, "gain": 1.05, "rate": 1.02, "dur": 0.22, "pan": -0.06, "fade_in": 0.0003},
        {"name": "wood_creak_snap.wav", "offset_ms": 5.0, "gain": 0.62, "rate": 1.42, "bp": (360.0, 5200.0), "dur": 0.16, "pan": 0.10, "fade_in": 0.0005},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 14.0, "gain": 0.68, "rate": 1.28, "bp": (260.0, 5400.0), "dur": 0.28, "pan": 0.14, "fade_in": 0.002},
    ], _t("deck1_hit", 144), master_gain=0.86, reverb=0.12)

    # 3. FIVE-DECK WILD WEST SHRED SEQUENCE (five_deck_1..5: f270, f296, f322, f346, f368)
    place_foley(buf, "bullet_whizz.wav", _t("five_deck_1", 270) - 0.12, gain=0.62, rate=1.12, hp=280.0, dur=0.36, pan=-0.18)
    for idx, ev_k in enumerate(("five_deck_1", "five_deck_2", "five_deck_3", "five_deck_4", "five_deck_5")):
        pan_i = -0.24 + 0.12 * idx
        place_layered(buf, [
            {"name": "paper_shred_pop_0ms.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.98 + 0.06 * idx, "dur": 0.16, "fade_in": 0.0003},
            {"name": "wood_creak_snap.wav", "offset_ms": 4.0, "gain": 0.56, "rate": 1.32 + 0.05 * idx, "bp": (340.0, 5000.0), "dur": 0.12, "fade_in": 0.0005},
        ], _t(ev_k, 270 + idx * 24), master_gain=0.82, pan=pan_i, reverb=0.10)

    # 4. COAXIAL TIME REWIND (rewind_start=f394..rewind_end=f462): reversed whooshes + Glock re-cock
    t_rew0, t_rew1 = _t("rewind_start", 394), _t("rewind_end", 462)
    place_foley(buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.64, rate=1.20, bp=(220.0, 4800.0), dur=0.50, pan=-0.10, reverb=0.12)
    _place_reversed_foley(buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.15, gain=0.70, rate=1.22, bp=(260.0, 5200.0), dur=0.52)
    _place_reversed_foley(buf, "cinema_whoosh_fast.wav", t_rew0 + 0.52, gain=0.60, rate=1.38, bp=(280.0, 5400.0), dur=0.46)
    place_foley(buf, "gun_cock_slide.wav", t_rew1 - 0.08, gain=0.72, rate=1.18, hp=260.0, dur=0.18, pan=-0.16, reverb=0.10)

    # 5. 8-DECK STACK SLAM + HEAVY STEEL C-CLAMP LOCK (stack_start=f476..stack_lock=f600..clamp_lock=f636)
    t_st0, t_st1 = _t("stack_start", 476), _t("stack_lock", 600)
    for idx in range(8):
        u = idx / 7.0
        ti = t_st0 + u * (t_st1 - t_st0 - 0.08)
        pan_i = -0.26 + 0.52 * u
        place_layered(buf, [
            {"name": "paper_shred_pop_0ms.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 1.15 + 0.04 * idx, "bp": (260.0, 4200.0), "dur": 0.11, "fade_in": 0.0005},
            {"name": "wood_creak_snap.wav", "offset_ms": 5.0, "gain": 0.64, "rate": 1.04 + 0.04 * idx, "lp": 2400.0, "dur": 0.13, "fade_in": 0.001},
        ], ti, master_gain=0.72, pan=pan_i, reverb=0.08)
    # Heavy machined steel clamp bolt torque & lock!
    t_cl = _t("clamp_lock", 636)
    place_foley(buf, "metal_scrape_slide.wav", t_st1 + 0.04, gain=0.52, rate=1.24, bp=(420.0, 4600.0), dur=0.48, pan=-0.12, reverb=0.10)
    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.08, "sub_hz": 54.0, "sub_gain": 0.44, "dur": 0.24, "fade_in": 0.0008},
        {"name": "metal_latch_snap.wav", "offset_ms": 14.0, "gain": 0.76, "rate": 1.16, "hp": 480.0, "dur": 0.16, "fade_in": 0.0005},
    ], t_cl, master_gain=0.84, pan=0.08, reverb=0.12)

    # 6. SHOT 2 (shot2_fire=f686, SPEECH-FREE GAP 11.36..12.32s!): ZEV Glock refire + brass + Bullet-Cam
    t_s2 = _t("shot2_fire", 686)
    place_foley(buf, "gun_click_sear.wav", t_s2 - 0.022, gain=0.66, rate=1.12, pan=0.14, reverb=0.06, fade_in=0.0003)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.02, "sub_hz": 52.0, "sub_gain": 0.62, "fade_in": 0.0002, "pan": 0.06},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.44, "rate": 1.10, "lp": 340.0, "dur": 0.24, "fade_in": 0.0008, "pan": 0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.66, "rate": 1.22, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": 0.16},
    ], t_s2, master_gain=0.95, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_2", 700), gain=0.58, rate=1.14, hp=520.0, dur=0.22, pan=0.26, reverb=0.12, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", _t("bullet_cam_2", 704), gain=0.72, rate=1.06, dur=0.46, pan=-0.06, reverb=0.10, fade_in=0.001)

    # 7. X-RAY CARD-RESISTANCE & LEAD-SLUG PANCAKING (xray_start=f746..xray_end=f956)
    t_xr0, t_xr1 = _t("xray_start", 746), _t("xray_end", 956)
    place_bed(buf, "smoke_hiss_vent.wav", t_xr0, t_xr1, gain=0.055, lo=360.0, hi=3200.0, fade_s=0.16, rate=0.92)
    for si in range(12):
        u = si / 11.0
        ts = t_xr0 + 0.05 + (t_xr1 - t_xr0 - 0.12) * (u ** 1.16)
        pan_x = -0.16 if (si % 2 == 0) else 0.16
        place_foley(buf, "paper_shred_pop_0ms.wav", ts, gain=0.30 - 0.006 * si, rate=1.22 - 0.03 * si, bp=(260.0, 3400.0), dur=0.09, pan=pan_x, fade_in=0.0005)
        if si % 3 == 0:
            place_foley(buf, "metal_scrape_slide.wav", ts + 0.03, gain=0.22, rate=0.88 - 0.03 * si, bp=(240.0, 2600.0), dur=0.22, pan=-pan_x, fade_in=0.008)
    # Heavy wide-slug friction drag + riser into exact 18.10s silence!
    place_foley(buf, "metal_scrape_slide.wav", t_xr1 + 0.12, gain=0.34, rate=0.72, bp=(180.0, 2200.0), dur=0.85, pan=0.06, fade_in=0.030)
    place_foley(buf, "cinema_riser_tension.wav", t_sil0 - 2.15, gain=0.40, rate=1.02, bp=(140.0, 3200.0), dur=2.10, fade_out=0.04, reverb=0.08)

    # 8. DECK #8 CLIMAX DEAD-STOP (bullet_stop=f1098 inside 300ms BGM silence) + SUB DROP (bgm_resume=f1104)
    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.78, "lp": 680.0, "sub_hz": 44.0, "sub_gain": 0.62, "dur": 0.24, "fade_in": 0.001},
        {"name": "paper_shred_pop_0ms.wav", "offset_ms": 3.0, "gain": 0.58, "rate": 0.82, "lp": 2200.0, "dur": 0.14, "fade_in": 0.0008},
    ], _t("bullet_stop", 1098), master_gain=0.94, reverb=0.10)
    place_foley(buf, "cinema_sub_drop.wav", t_res, gain=0.86, rate=0.86, lp=180.0, dur=0.56, reverb=0.08, fade_in=0.003)

    # 9. POCKET HAND REVEAL (card_reveal=f1236) + DEADPAN 2-7 FOLD ON FELT (cards_drop=f1356)
    t_rev = _t("card_reveal", 1236)
    place_foley(buf, "paper_shred_pop_0ms.wav", t_rev, gain=0.34, rate=1.42, bp=(420.0, 4800.0), dur=0.10, pan=-0.10, fade_in=0.001)
    place_foley(buf, "gun_click_sear.wav", t_rev + 0.14, gain=0.28, rate=1.55, bp=(600.0, 4400.0), dur=0.06, pan=0.12, fade_in=0.001)
    t_drp = _t("cards_drop", 1356)
    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.36, "rate": 1.18, "bp": (200.0, 3200.0), "dur": 0.18, "fade_in": 0.004},
        {"name": "body_impact_thud.wav", "offset_ms": 18.0, "gain": 0.28, "rate": 1.10, "lp": 420.0, "dur": 0.16, "fade_in": 0.004},
    ], t_drp, master_gain=0.72, pan=0.0, reverb=0.08)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] S3-20 V1 100% Real-Foley 9mm + 8-Deck Cards -> {out_wav.name} ({V.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
