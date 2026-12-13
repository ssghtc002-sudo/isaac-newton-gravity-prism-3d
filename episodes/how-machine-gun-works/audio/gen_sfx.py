"""gen_sfx.py — V20 Real CC0 Studio Foley Engine for `how-machine-gun-works` (ZERO synth, <= 220 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import mg_contract as C  # noqa: E402
import studio_sfx_engine as SFX  # noqa: E402

SR = SFX.SR
N_SAMPLES = int(round(C.DURATION_S * SR))
SAMPLES_DIR = AUDIO_DIR / "samples"
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"

_BURST_SHOT_SAMPLES: tuple[tuple[str, float, float], ...] = (
    ("pd_gunshot_a.wav", 0.96, 0.34),
    ("pd_gunshot_b.wav", 0.92, 0.34),
    ("gunshot_rifle.wav", 1.04, 0.30),
    ("pd_gunshot_c.wav", 1.00, 0.34),
    ("pd_gunshot_a.wav", 1.03, 0.32),
    ("pd_gunshot_b.wav", 0.95, 0.34),
)
_BURST_PANS: tuple[float, ...] = (-0.12, 0.06, 0.14, -0.05, 0.10, -0.14, 0.03)
_CASING_RATES: tuple[float, ...] = (0.96, 1.05, 1.14, 0.92, 1.09, 1.18)


def _write_stereo_wav(path: Path, stereo: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def build_sfx_stem(out_wav: Path) -> Path:
    """Assemble 100% real recorded CC0 Foley synced +/-1f to `mg_contract.EV`."""
    SFX.set_episode_samples_dir(SAMPLES_DIR)
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    ev_s = lambda k: C.EV[k] / float(C.FPS)

    # Arid desert firing-lane wind bed (clears cleanly across climax BGM silence window)
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    SFX.place_bed(buf, "cc0_howling_wind.wav", 0.0, t_sil0 - 0.03, gain=0.034, lo=85.0, hi=780.0, fade_s=0.22)
    SFX.place_bed(buf, "cc0_howling_wind.wav", t_sil1 + 0.02, C.DURATION_S, gain=0.044, lo=85.0, hi=860.0, fade_s=0.22)

    # ── BEAT 1 (0.0..10.0s): Trigger Pull -> Sear Drop -> Open-Bolt Slam -> Strip -> Lock -> Shot #1 FIRE ──
    SFX.place_foley(
        buf, "gun_click_sear.wav", ev_s("trigger_pull"),
        gain=0.68, pan=-0.16, rate=0.94, hp=460.0, dur=0.26, reverb=0.08,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.16, "hp": 520.0},
            {"name": "metal_latch_snap.wav", "offset_ms": 8.0, "gain": 0.84, "rate": 1.28, "hp": 720.0, "dur": 0.24},
            {"name": "spring_release.wav", "offset_ms": 14.0, "gain": 0.42, "rate": 1.48, "bp": (820.0, 6800.0), "dur": 0.22},
        ],
        ev_s("sear_drop"), master_gain=0.96, pan=-0.12, reverb=0.10,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.08, "bp": (320.0, 5600.0), "dur": 0.82},
            {"name": "gun_cock_slide.wav", "offset_ms": 12.0, "gain": 0.94, "rate": 1.06, "dur": 0.86, "sub_hz": 58.0, "sub_gain": 0.38},
            {"name": "metal_scrape_slide.wav", "offset_ms": 28.0, "gain": 0.56, "rate": 1.22, "bp": (880.0, 5400.0), "dur": 0.78},
        ],
        ev_s("bolt_slam_start"), master_gain=0.92, pan=-0.06, reverb=0.12,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.42, "hp": 860.0, "dur": 0.26},
            {"name": "brass_casing_drop.wav", "offset_ms": 14.0, "gain": 0.68, "rate": 1.32, "hp": 1450.0, "dur": 0.28},
        ],
        ev_s("round_strip"), master_gain=0.90, pan=0.14, reverb=0.10,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.16, "dur": 0.34, "sub_hz": 60.0, "sub_gain": 0.44},
            {"name": "metal_latch_snap.wav", "offset_ms": 12.0, "gain": 0.84, "rate": 1.08, "dur": 0.26},
            {"name": "gun_click_sear.wav", "offset_ms": 20.0, "gain": 0.64, "rate": 1.30, "hp": 1050.0},
        ],
        ev_s("bolt_lock_shut"), master_gain=0.98, pan=0.0, reverb=0.12,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "gunshot_heavy.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 0.96, "dur": 1.45, "sub_hz": 50.0, "sub_gain": 0.72},
            {"name": "pd_gunshot_b.wav", "offset_ms": 4.0, "gain": 0.82, "rate": 0.78, "dur": 0.56},
            {"name": "pd_explosion_blast.wav", "offset_ms": 6.0, "gain": 0.56, "lp": 1800.0, "dur": 1.05},
        ],
        ev_s("shot_1_fire"), master_gain=1.06, pan=0.04, reverb=0.24,
    )
    SFX.place_foley(
        buf, "bullet_whizz.wav", ev_s("muzzle_exit_1"),
        gain=0.84, pan=0.26, rate=1.14, hp=340.0, dur=0.46, reverb=0.16,
    )

    # ── BEAT 2 (10.0..17.8s): Slow-Mo Barrel Gas-Port Bleed -> Long-Stroke Piston Kick -> Unlock -> Brass Eject ──
    SFX.place_layered(
        buf,
        [
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.06, "bp": (420.0, 9600.0), "dur": 2.02, "fade_in": 0.03, "fade_out": 0.22},
            {"name": "steam_catapult_hiss.wav", "offset_ms": 18.0, "gain": 0.54, "rate": 0.92, "bp": (180.0, 3400.0), "dur": 1.85, "fade_in": 0.04, "fade_out": 0.24},
        ],
        ev_s("gas_port_bleed"), master_gain=0.90, pan=0.12, reverb=0.14,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.88, "dur": 0.68, "sub_hz": 52.0, "sub_gain": 0.62},
            {"name": "metal_clank_heavy.wav", "offset_ms": 6.0, "gain": 0.88, "rate": 0.94, "dur": 0.52},
            {"name": "pd_explosion_blast.wav", "offset_ms": 4.0, "gain": 0.44, "lp": 680.0, "dur": 0.62},
        ],
        ev_s("piston_kick"), master_gain=0.98, pan=0.02, reverb=0.16,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "gun_cock_slide.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.18, "dur": 0.56},
            {"name": "metal_latch_snap.wav", "offset_ms": 8.0, "gain": 0.84, "rate": 0.92, "dur": 0.28, "sub_hz": 64.0, "sub_gain": 0.34},
        ],
        ev_s("bolt_unlock"), master_gain=0.90, pan=-0.10, reverb=0.12,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.60, "rate": 1.55, "hp": 1500.0},
            {"name": "brass_casing_drop.wav", "offset_ms": 14.0, "gain": 0.94, "rate": 1.06, "hp": 900.0, "dur": 0.78},
        ],
        ev_s("brass_eject_1"), master_gain=0.92, pan=-0.26, reverb=0.16,
    )
    SFX.place_foley(
        buf, "brass_casing_drop.wav", (C.EV["brass_eject_1"] + 16) / float(C.FPS),
        gain=0.62, pan=0.18, rate=1.22, hp=1200.0, dur=0.62, reverb=0.16,
    )

    # ── BEAT 3 (17.8..25.8s): Feed-Lever Ratchet -> Belt Snap -> Drive Spring -> 30-Round 10 rds/sec Burst ──
    SFX.place_layered(
        buf,
        [
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 1.25, "bp": (1100.0, 6400.0), "dur": 0.56},
            {"name": "gun_click_sear.wav", "offset_ms": 20.0, "gain": 0.78, "rate": 1.28, "hp": 1200.0},
            {"name": "metal_latch_snap.wav", "offset_ms": 150.0, "gain": 0.74, "rate": 1.45, "hp": 1000.0, "dur": 0.22},
            {"name": "gun_click_sear.wav", "offset_ms": 300.0, "gain": 0.84, "rate": 1.18, "hp": 1100.0},
        ],
        ev_s("feed_lever_pull"), master_gain=0.92, pan=0.14, reverb=0.10,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.32, "hp": 820.0, "dur": 0.26},
            {"name": "brass_casing_drop.wav", "offset_ms": 12.0, "gain": 0.54, "rate": 1.38, "hp": 1500.0, "dur": 0.22},
        ],
        ev_s("belt_link_snap"), master_gain=0.88, pan=0.08, reverb=0.10,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 1.14, "bp": (280.0, 5600.0), "dur": 0.60},
            {"name": "gun_cock_slide.wav", "offset_ms": 18.0, "gain": 0.86, "rate": 1.12, "dur": 0.54},
        ],
        ev_s("drive_spring_loop"), master_gain=0.88, pan=-0.05, reverb=0.10,
    )

    # Climax 10 rds/sec (600 RPM = exact 6f = 100.0 ms spacing, 30 real recorded gunshots!)
    SFX.place_foley(
        buf, "cc0_sub_braam.wav", ev_s("burst_start"),
        gain=0.78, pan=0.0, rate=0.985, dur=1.65, reverb=0.14,
    )
    for idx, sf in enumerate(C.BURST_SHOT_FRAMES):
        t_shot = sf / float(C.FPS)
        sample_name, rate, dur = _BURST_SHOT_SAMPLES[idx % len(_BURST_SHOT_SAMPLES)]
        pan_s = _BURST_PANS[idx % len(_BURST_PANS)]
        accent = idx % 3 == 0
        SFX.place_foley(
            buf, sample_name, t_shot,
            gain=0.84 if accent else 0.72, pan=pan_s, rate=rate, dur=dur,
            sub_hz=50.0, sub_gain=0.40 if accent else 0.30, reverb=0.20, fade_out=0.06,
        )
        SFX.place_foley(
            buf, "gun_click_sear.wav", t_shot + 0.048,
            gain=0.30, pan=-0.18, rate=1.22 if accent else 1.32, hp=950.0, dur=0.10, reverb=0.06,
        )
        if idx % 2 == 0:
            SFX.place_foley(
                buf, "brass_casing_drop.wav", (sf + 5) / float(C.FPS),
                gain=0.38, pan=-0.32 + 0.08 * (idx % 4),
                rate=_CASING_RATES[idx % len(_CASING_RATES)], hp=1200.0, dur=0.42, reverb=0.12,
            )

    # ── BEAT 4 (25.8..30.0s): Trigger Release -> Resonant Open-Bolt Catch CLANK -> Chamber Cooling Hiss ──
    SFX.place_foley(
        buf, "gun_click_sear.wav", ev_s("trigger_release"),
        gain=0.76, pan=-0.14, rate=1.10, hp=520.0, dur=0.24, reverb=0.08,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.96, "dur": 0.72, "sub_hz": 56.0, "sub_gain": 0.58},
            {"name": "metal_clank_heavy.wav", "offset_ms": 10.0, "gain": 0.88, "rate": 0.88, "dur": 0.58},
            {"name": "metal_latch_snap.wav", "offset_ms": 24.0, "gain": 0.78, "rate": 1.06, "dur": 0.28},
        ],
        ev_s("bolt_lock_open"), master_gain=1.02, pan=-0.06, reverb=0.20,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "smoke_hiss_vent.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 1.12, "bp": (2200.0, 10400.0), "dur": 1.68, "fade_in": 0.08, "fade_out": 0.26},
            {"name": "gun_click_sear.wav", "offset_ms": 260.0, "gain": 0.24, "rate": 1.85, "hp": 2600.0, "dur": 0.08, "pan": -0.18},
            {"name": "gun_click_sear.wav", "offset_ms": 720.0, "gain": 0.22, "rate": 1.70, "hp": 2400.0, "dur": 0.08, "pan": 0.06},
            {"name": "gun_click_sear.wav", "offset_ms": 1180.0, "gain": 0.20, "rate": 1.95, "hp": 2800.0, "dur": 0.08, "pan": 0.16},
        ],
        ev_s("chamber_cool_hiss"), master_gain=0.82, pan=0.04, reverb=0.14,
    )

    # Preserve clean dramatic breath inside BGM silence window before burst_start
    s0, s1 = int(round(t_sil0 * SR)), int(round(t_sil1 * SR))
    buf[s0:s1] *= 0.14

    buf = (np.tanh(buf * 1.08) / np.tanh(1.08)).astype(np.float32)
    buf[: int(0.018 * SR)] *= np.linspace(0.0, 1.0, int(0.018 * SR), dtype=np.float32)[:, None]
    buf[-int(0.16 * SR) :] *= np.linspace(1.0, 0.0, int(0.16 * SR), dtype=np.float32)[:, None]
    peak = float(np.max(np.abs(buf))) or 1.0
    if peak > 0.94:
        buf *= 0.94 / peak
        peak = 0.94
    _write_stereo_wav(out_wav, buf)
    print(f"[gen_sfx] Wrote {out_wav.name} ({C.DURATION_S:.2f}s, 100% real CC0 Foley, 30x 10rds/s burst, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
