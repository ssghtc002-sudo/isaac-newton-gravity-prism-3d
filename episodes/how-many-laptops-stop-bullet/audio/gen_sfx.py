"""gen_sfx.py — S3-13 V1 100% Real CC0 Studio Foley (`studio_sfx_engine`, 0 synth violations, <= 340 lines)."""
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
from studio_v4_audio_punch import (  # noqa: E402
    apply_room_acoustic_reverb,
    enforce_climax_silence_drop,
    layer_climax_ending_foley,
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
    """Drop SFX cleanly to 0.00000 across the pre-catch breath right before f1098 Shell #3 dead-stop."""
    n_tot = len(buf)
    s0 = max(0, min(n_tot, int(round(_t("bgm_silence_start", 1086) * SR))))
    s_hit = max(s0, min(n_tot, int(round((_t("bullet_stop", 1098) - 0.008) * SR))))
    fade = int(round(0.016 * SR))
    if s0 > fade:
        buf[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    buf[s0:s_hit] = 0.0


def _write_sfx_wav(buf: np.ndarray, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_fi = int(round(0.0008 * SR))  # Preserve 0ms opening 9mm Glock transient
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

    t_sil0 = _t("bgm_silence_start", 1086)  # 18.1000s
    t_res = _t("bgm_resume", 1104)          # 18.4000s

    # Subtle modern tech-studio room tone split cleanly around exact 300ms silence
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_sil0 - 0.02, gain=0.004, lo=110.0, hi=520.0, fade_s=0.14, rate=0.58)
    place_bed(buf, "wind_rush_freefall.wav", t_res + 0.04, V.DURATION_S - 0.08, gain=0.004, lo=110.0, hi=500.0, fade_s=0.14, rate=0.58)

    # 1. SHOT 1 HOOK (f2 / 0.00s, 0ms attack, SPEECH-FREE 0.00..0.46s!): ZEV Glock 9mm + slide + brass
    place_foley(buf, "gun_click_sear.wav", 0.000, gain=0.66, rate=1.12, pan=-0.12, reverb=0.06, fade_in=0.0002)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.00, "sub_hz": 52.0, "sub_gain": 0.62, "fade_in": 0.0002, "pan": -0.05},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.44, "rate": 1.12, "lp": 340.0, "dur": 0.24, "fade_in": 0.0008, "pan": -0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.72, "rate": 1.20, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": -0.18},
    ], 0.002, master_gain=0.96, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_1", 16), gain=0.64, rate=1.14, hp=520.0, dur=0.22, pan=-0.26, reverb=0.14, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", 0.34, gain=0.54, rate=1.08, dur=0.38, pan=0.08, reverb=0.10, fade_in=0.001)

    # 2. LAPTOP #1 + LAPTOP #2 CNC ALUMINUM PUNCH-THROUGH & LITHIUM POUCH SLICE
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.32, "bp": (320.0, 5600.0), "dur": 0.24, "pan": -0.10, "fade_in": 0.0004},
        {"name": "glass_crack_impact.wav", "offset_ms": 6.0, "gain": 0.72, "rate": 1.18, "hp": 600.0, "dur": 0.22, "pan": 0.08, "fade_in": 0.0005},
    ], _t("lap1_hit", 156), master_gain=0.78, reverb=0.10)

    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.24, "bp": (260.0, 4800.0), "dur": 0.30, "pan": -0.06, "fade_in": 0.0005},
        {"name": "glass_crack_impact.wav", "offset_ms": 8.0, "gain": 0.68, "rate": 1.08, "hp": 520.0, "dur": 0.24, "pan": 0.12, "fade_in": 0.0006},
    ], _t("lap2_hit", 258), master_gain=0.80, reverb=0.10)

    # Lithium pouch battery slice (`battery_slice=f336`): metallic foil rupture + pressurized puncture hiss
    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.48, "bp": (520.0, 6200.0), "dur": 0.26, "pan": 0.04, "fade_in": 0.001},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 18.0, "gain": 0.52, "rate": 1.16, "bp": (650.0, 5200.0), "dur": 0.65, "pan": -0.06, "fade_in": 0.010},
    ], _t("battery_slice", 336), master_gain=0.72, reverb=0.08)

    # 3. THERMAL RUNAWAY (`short_spark=f456`, `smoke_vent=f492`, `fire_jet=f528`): electric arc -> toxic hiss -> flame roar
    place_layered(buf, [
        {"name": "electric_spark_zap.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.12, "hp": 420.0, "dur": 0.34, "pan": -0.10, "fade_in": 0.0004},
        {"name": "electric_taser_arc.wav", "offset_ms": 30.0, "gain": 0.56, "rate": 1.18, "bp": (520.0, 5800.0), "dur": 0.42, "pan": 0.10, "fade_in": 0.002},
    ], _t("short_spark", 456), master_gain=0.78, reverb=0.10)
    place_foley(buf, "smoke_hiss_vent.wav", _t("smoke_vent", 492), gain=0.64, rate=1.08, bp=(420.0, 4800.0), dur=1.45, pan=0.05, reverb=0.10, fade_in=0.015, fade_out=0.10)
    place_layered(buf, [
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.04, "bp": (120.0, 3600.0), "dur": 0.95, "pan": -0.04, "fade_in": 0.005},
        {"name": "fire_crackle_loop.wav", "offset_ms": 80.0, "gain": 0.54, "rate": 1.10, "bp": (380.0, 5200.0), "dur": 1.35, "pan": 0.08, "fade_in": 0.025, "fade_out": 0.12},
    ], _t("fire_jet", 528), master_gain=0.76, reverb=0.12)

    # 4. COAXIAL TIME REWIND (`rewind_start=f624..rewind_end=f684`): reversed whooshes + Glock re-cock
    t_rew0, t_rew1 = _t("rewind_start", 624), _t("rewind_end", 684)
    place_foley(buf, "cinema_whoosh_fast.wav", t_rew0, gain=0.64, rate=1.22, bp=(220.0, 4800.0), dur=0.46, pan=-0.10, reverb=0.12)
    _place_reversed_foley(buf, "bullet_cam_whoosh_0ms.wav", t_rew0 + 0.14, gain=0.70, rate=1.24, bp=(260.0, 5200.0), dur=0.46)
    _place_reversed_foley(buf, "fire_whoosh_ignite.wav", t_rew0 + 0.36, gain=0.54, rate=1.36, bp=(280.0, 4600.0), dur=0.44)
    place_foley(buf, "gun_cock_slide.wav", t_rew1 - 0.08, gain=0.72, rate=1.16, hp=260.0, dur=0.18, pan=-0.16, reverb=0.10)

    # 5. THREE-LAPTOP TIGHT CNC ALUMINUM STACK SLAM (`stack_start=f696..stack_lock=f744`)
    t_st0, t_st1 = _t("stack_start", 696), _t("stack_lock", 744)
    for idx in range(3):
        u = idx / 2.0
        ti = t_st0 + u * (t_st1 - t_st0 - 0.04)
        pan_i = -0.22 + 0.44 * u
        place_layered(buf, [
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 1.12 + 0.08 * idx, "bp": (220.0, 4400.0), "dur": 0.20, "fade_in": 0.001},
            {"name": "metal_latch_snap.wav", "offset_ms": 8.0, "gain": 0.62, "rate": 1.06 + 0.06 * idx, "hp": 360.0, "dur": 0.14, "fade_in": 0.001},
        ], ti, master_gain=0.78, pan=pan_i, reverb=0.08)

    # 6. SHOT 2 (`shot2_fire=f758`, SPEECH-FREE GAP 12.50..13.22s!): ZEV Glock 9mm refire + brass + Bullet-Cam
    t_s2 = _t("shot2_fire", 758)
    place_foley(buf, "gun_click_sear.wav", t_s2 - 0.022, gain=0.66, rate=1.12, pan=0.14, reverb=0.06, fade_in=0.0003)
    place_layered(buf, [
        {"name": "gunshot_9mm_crack_0ms.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.02, "sub_hz": 52.0, "sub_gain": 0.62, "fade_in": 0.0002, "pan": 0.06},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.44, "rate": 1.10, "lp": 340.0, "dur": 0.24, "fade_in": 0.0008, "pan": 0.04},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.66, "rate": 1.22, "hp": 280.0, "dur": 0.18, "fade_in": 0.001, "pan": 0.16},
    ], t_s2, master_gain=0.94, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", _t("brass_casing_2", 772), gain=0.58, rate=1.14, hp=520.0, dur=0.22, pan=0.26, reverb=0.12, fade_in=0.001)
    place_foley(buf, "bullet_cam_whoosh_0ms.wav", _t("bullet_cam_2", 776), gain=0.70, rate=1.06, dur=0.46, pan=-0.06, reverb=0.10, fade_in=0.001)

    # 7. X-RAY CNC ALUMINUM FLATTENING (`xray_start=f818..xray_end=f1022`): metal shear + Li-Po smoke hiss + riser
    t_xr0, t_xr1 = _t("xray_start", 818), _t("xray_end", 1022)
    place_bed(buf, "smoke_hiss_vent.wav", t_xr0 + 0.15, t_xr1, gain=0.048, lo=420.0, hi=3200.0, fade_s=0.16, rate=0.94)
    for ev_k, df, r_m, pan_x in (("stack_entry", 822, 1.24, -0.14), ("shell2_hit", 918, 1.04, 0.14), ("shell3_hit", 1054, 0.84, -0.06)):
        place_layered(buf, [
            {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.66, "rate": r_m, "bp": (240.0, 4200.0), "dur": 0.24, "fade_in": 0.001},
            {"name": "metal_scrape_slide.wav", "offset_ms": 14.0, "gain": 0.44, "rate": r_m * 0.92, "bp": (320.0, 3200.0), "dur": 0.34, "fade_in": 0.006},
        ], _t(ev_k, df), master_gain=0.62, pan=pan_x, reverb=0.08)
    place_foley(buf, "cinema_riser_tension.wav", t_sil0 - 2.05, gain=0.38, rate=1.04, bp=(140.0, 3200.0), dur=2.00, fade_out=0.04, reverb=0.08)

    # Enforce exact 300ms digital silence drop on all pre-climax beds & risers before f1098 Shell #3 trap
    enforce_climax_silence_drop(None, buf, SR, drop_start_s=t_sil0, drop_dur_s=0.30)

    # 8. LAPTOP #3 CLIMAX DENT & DEAD-STOP (`bullet_stop=f1098` inside 300ms BGM silence) + SUB DROP (`bgm_resume=f1104`)
    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.78, "lp": 2400.0, "sub_hz": 46.0, "sub_gain": 0.64, "dur": 0.28, "fade_in": 0.001},
        {"name": "punch_hit_heavy.wav", "offset_ms": 3.0, "gain": 0.82, "rate": 0.80, "lp": 640.0, "dur": 0.22, "fade_in": 0.001},
    ], _t("bullet_stop", 1098), master_gain=0.96, reverb=0.12)
    place_foley(buf, "cinema_sub_drop.wav", t_res, gain=0.86, rate=0.86, lp=180.0, dur=0.56, reverb=0.08, fade_in=0.003)

    # 9. HEAVY 3-LAPTOP BACKPACK HOIST (`pack_hoist=f1248`) + KNEE-BUCKLE CRICK (`back_crick=f1326`) + LOOSE KEYCAP DROP
    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 0.78, "bp": (140.0, 2200.0), "dur": 0.42, "pan": -0.10, "fade_in": 0.015},
        {"name": "body_impact_thud.wav", "offset_ms": 140.0, "gain": 0.52, "rate": 0.76, "lp": 420.0, "dur": 0.26, "pan": 0.04, "fade_in": 0.005},
    ], _t("pack_hoist", 1248), master_gain=0.72, reverb=0.08)
    place_foley(buf, "wood_creak_snap.wav", _t("back_crick", 1326), gain=0.66, rate=1.18, bp=(260.0, 3600.0), dur=0.34, pan=0.08, reverb=0.10, fade_in=0.002)
    place_foley(buf, "brass_casing_drop.wav", _t("back_crick", 1326) + 0.24, gain=0.46, rate=1.72, bp=(850.0, 6600.0), dur=0.18, pan=0.22, reverb=0.10, fade_in=0.001)

    # 10. V4 CLIMAX/ENDING FOLEY PUNCH + STUDIO-LOFT ACOUSTIC REVERB (100% Real CC0 WAVs, 0 synth)
    layer_climax_ending_foley(buf, SR, "how-many-laptops-stop-bullet", V.EV, V.DURATION_S)
    buf = apply_room_acoustic_reverb(buf, SR, room_type="studio_loft", wet=0.14)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] S3-13 V4 100% Real-Foley + Studio-Loft Reverb -> {out_wav.name} ({V.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
