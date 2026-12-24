"""gen_sfx.py — S3-12 100% Real CC0 Studio Foley (`studio_sfx_engine`, 0 synth violations, <= 340 lines)."""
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
    """Place a time-reversed real recorded Foley clip for cinematic time-rewind (zero synthesis)."""
    sig = load_foley(name, rate=rate, hp=hp, lp=lp, bp=bp, dur=dur, fade_in=fade_out, fade_out=fade_in)
    rev = sig[::-1].copy()
    mix_into_buffer(buf, rev, int(round(t_s * SR)), gain=gain)


def _enforce_pre_catch_breath(buf: np.ndarray) -> None:
    """Drop SFX cleanly to 0.00000 across the pre-catch breath (14.40..14.59s) right before f876 pillow #8 stop."""
    n_tot = len(buf)
    s0 = max(0, min(n_tot, int(round(_t("bgm_silence_start", 864) * SR))))
    s_hit = max(s0, min(n_tot, int(round((_t("pillow8_stop", 876) - 0.008) * SR))))
    fade = int(round(0.016 * SR))
    if s0 > fade:
        buf[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    buf[s0:s_hit] = 0.0


def _write_sfx_wav(buf: np.ndarray, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_fi = int(round(0.0008 * SR))  # Preserve 0ms opening .45 ACP transient!
    n_fo = int(round(0.140 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    _enforce_pre_catch_breath(buf)
    buf = np.tanh(buf * 1.15).astype(np.float32)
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

    t_sil0 = _t("bgm_silence_start", 864)  # 14.4000s
    t_res = _t("bgm_resume", 882)          # 14.7000s

    # Subtle cozy night-bedroom room tone split cleanly around 14.40..14.70s silence
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_sil0 - 0.02, gain=0.005, lo=95.0, hi=540.0, fade_s=0.14, rate=0.55)
    place_bed(buf, "wind_rush_freefall.wav", t_res + 0.04, V.DURATION_S - 0.06, gain=0.005, lo=95.0, hi=520.0, fade_s=0.14, rate=0.55)

    # 1. SHOT 1 HOOK (f2 / 0.00s, 0ms attack, SPEECH-FREE 0.00..0.46s!): .45 ACP M1911 + slide + brass (f18)
    place_foley(buf, "gun_click_sear.wav", 0.000, gain=0.68, rate=1.08, pan=-0.12, reverb=0.06, fade_in=0.0002)
    place_layered(buf, [
        {"name": "gunshot_deagle_50ae_0ms.wav", "offset_ms": 0.0, "gain": 1.22, "rate": 0.94, "sub_hz": 46.0, "sub_gain": 0.68, "fade_in": 0.0002, "pan": -0.05},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.52, "rate": 1.04, "lp": 360.0, "dur": 0.28, "fade_in": 0.0008, "pan": -0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 24.0, "gain": 0.72, "rate": 1.16, "hp": 260.0, "dur": 0.20, "fade_in": 0.001, "pan": -0.18},
    ], 0.002, master_gain=0.96, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_1", 18), gain=0.68, rate=1.06, hp=480.0, dur=0.24, pan=-0.26, reverb=0.14, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", 0.34, gain=0.62, rate=1.04, dur=0.44, pan=0.08, reverb=0.10, fade_in=0.001)

    # 2. SINGLE PILLOW HIT & GOOSE-DOWN FEATHER BURST (f148 / 2.467s)
    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.18, "bp": (180.0, 4800.0), "dur": 0.36, "pan": -0.12, "fade_in": 0.0005},
        {"name": "paper_shred_pop_0ms.wav", "offset_ms": 4.0, "gain": 0.88, "rate": 0.94, "dur": 0.22, "pan": 0.06, "fade_in": 0.0004},
        {"name": "parachute_canopy_snap.wav", "offset_ms": 14.0, "gain": 0.84, "rate": 1.12, "bp": (220.0, 5200.0), "dur": 0.42, "pan": 0.14, "fade_in": 0.001},
    ], _t("single_pillow_hit", 148), master_gain=0.88, reverb=0.12)

    # 3. HEAD PASS (f200 / 3.333s): bullet whizz + visceral thud
    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.06, "hp": 260.0, "dur": 0.42, "pan": -0.14},
        {"name": "body_impact_thud.wav", "offset_ms": 14.0, "gain": 0.92, "rate": 0.90, "sub_hz": 48.0, "sub_gain": 0.52, "dur": 0.28, "pan": 0.06},
    ], _t("head_pass", 200), master_gain=0.86, reverb=0.12)

    # 4. TIME REWIND (f258..340 / 4.300..5.667s): reversed whoosh + reversed/layered bullet-cam zip + M1911 re-cock
    t_rew0 = _t("rewind_start", 258)
    t_rew1 = _t("rewind_end", 340)
    place_foley(buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.68, rate=1.18, bp=(220.0, 4800.0), dur=0.58, pan=-0.10, reverb=0.12)
    _place_reversed_foley(buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.18, gain=0.76, rate=1.16, bp=(260.0, 5200.0), dur=0.64)
    _place_reversed_foley(buf, "cinema_whoosh_fast.wav", t_rew0 + 0.66, gain=0.64, rate=1.36, bp=(280.0, 5400.0), dur=0.56)
    place_foley(buf, "gun_cock_slide.wav", t_rew1 - 0.08, gain=0.74, rate=1.12, hp=240.0, dur=0.20, pan=-0.16, reverb=0.10)

    # 5. 8-PILLOW RAPID ZERO-GAP STACK SLAM (f350..480 / 5.833..8.000s): 8 tightly spaced compressed pillow thuds!
    t_st0, t_st1 = _t("stack_start", 350), _t("stack_end", 480)
    for idx in range(8):
        u = idx / 7.0
        ti = t_st0 + u * (t_st1 - t_st0 - 0.08)
        pan_i = -0.26 + 0.52 * u
        rate_f = 0.96 + 0.05 * idx
        place_layered(buf, [
            {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.78, "rate": rate_f, "bp": (160.0, 3200.0), "dur": 0.18, "fade_in": 0.001},
            {"name": "punch_hit_heavy.wav", "offset_ms": 8.0, "gain": 0.62, "rate": 0.84 + 0.04 * idx, "lp": 520.0, "sub_hz": 50.0 + idx * 2.0, "sub_gain": 0.32, "dur": 0.16, "fade_in": 0.002},
        ], ti, master_gain=0.80, pan=pan_i, reverb=0.08)

    # 6. SHOT 2 (f502 / 8.367s): .45 ACP M1911 refire + brass (f516) + bullet-cam whoosh (f520)
    t_s2 = _t("shot2_fire", 502)
    place_foley(buf, "gun_click_sear.wav", t_s2 - 0.022, gain=0.68, rate=1.08, pan=0.14, reverb=0.06, fade_in=0.0003)
    place_layered(buf, [
        {"name": "gunshot_deagle_50ae_0ms.wav", "offset_ms": 0.0, "gain": 1.22, "rate": 0.96, "sub_hz": 46.0, "sub_gain": 0.68, "fade_in": 0.0002, "pan": 0.06},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.50, "rate": 1.02, "lp": 360.0, "dur": 0.26, "fade_in": 0.0008, "pan": 0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 24.0, "gain": 0.66, "rate": 1.18, "hp": 260.0, "dur": 0.18, "fade_in": 0.001, "pan": 0.16},
    ], t_s2, master_gain=0.94, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_2", 516), gain=0.60, rate=1.10, hp=480.0, dur=0.22, pan=0.26, reverb=0.12, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", _t("bullet_cam_2", 520), gain=0.72, rate=1.04, dur=0.46, pan=-0.06, reverb=0.10, fade_in=0.001)

    # 7. X-RAY FIBER-WINDING SNOWBALL (f576..856 / 9.600..14.267s): subtle cotton snags + friction hiss + tension ticks
    t_xr0, t_xr1 = _t("xray_start", 576), _t("xray_end", 856)
    place_bed(buf, "smoke_hiss_vent.wav", t_xr0, t_xr1, gain=0.065, lo=320.0, hi=2800.0, fade_s=0.18, rate=0.86)
    # 12 decelerating cotton-layer snag ticks + subtle fabric-wrap swells across 9.60..14.22s
    snag_times = (9.68, 9.96, 10.26, 10.58, 10.92, 11.28, 11.66, 12.06, 12.48, 12.94, 13.44, 13.98)
    for si, ts in enumerate(snag_times):
        pan_x = -0.16 if (si % 2 == 0) else 0.16
        place_foley(buf, "paper_shred_pop_0ms.wav", ts, gain=0.30 - 0.008 * si, rate=1.16 - 0.03 * si, bp=(220.0, 2900.0), dur=0.09, pan=pan_x, fade_in=0.0005)
        if si % 2 == 0:
            place_foley(buf, "fabric_whip_flapping.wav", ts + 0.04, gain=0.26, rate=1.22 - 0.04 * si, bp=(180.0, 2200.0), dur=0.24, pan=-pan_x, fade_in=0.004)
    place_foley(buf, "cinema_riser_tension.wav", 12.20, gain=0.42, rate=1.02, bp=(140.0, 3200.0), dur=2.14, fade_out=0.04, reverb=0.08)

    # 8. PILLOW #8 CLIMAX STOP (f876 / 14.60s tight dead-stop thud inside BGM silence) + SUB DROP (f882 / 14.70s BGM return!)
    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.78, "lp": 640.0, "sub_hz": 44.0, "sub_gain": 0.62, "dur": 0.24, "fade_in": 0.001},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 4.0, "gain": 0.56, "rate": 0.86, "lp": 1600.0, "dur": 0.18, "fade_in": 0.001},
    ], _t("pillow8_stop", 876), master_gain=0.94, reverb=0.10)
    place_foley(buf, "cinema_sub_drop.wav", _t("bgm_resume", 882), gain=0.88, rate=0.86, lp=180.0, dur=0.58, reverb=0.08, fade_in=0.003)

    # 9. BEDROOM CLOCK CHECK (f1142 / 19.033s) + COZY DUVET RUSTLE (f1230 / 20.500s) + SLEEP SETTLE
    t_clk = _t("clock_check", 1142)
    place_foley(buf, "gun_click_sear.wav", t_clk, gain=0.44, rate=1.68, bp=(900.0, 5800.0), dur=0.055, pan=0.24, reverb=0.10, fade_in=0.0005)
    place_foley(buf, "gun_click_sear.wav", t_clk + 0.50, gain=0.38, rate=1.52, bp=(820.0, 5200.0), dur=0.055, pan=0.24, reverb=0.10, fade_in=0.0005)
    t_duv = _t("duvet_rustle", 1230)
    place_foley(buf, "fabric_whip_flapping.wav", t_duv, gain=0.46, rate=0.72, lp=1350.0, dur=0.68, pan=-0.10, reverb=0.08, fade_in=0.035, fade_out=0.08)
    place_foley(buf, "body_impact_thud.wav", 21.38, gain=0.24, rate=0.66, lp=260.0, dur=0.26, pan=0.0, reverb=0.06, fade_in=0.012)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] S3-12 100% Real-Foley Bedroom Ballistics -> {out_wav.name} ({V.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
