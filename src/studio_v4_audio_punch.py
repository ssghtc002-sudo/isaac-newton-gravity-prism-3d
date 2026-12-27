"""studio_v4_audio_punch.py — V4 Climax Foley, Room-Acoustic Reverb & Silence-Drop Engine (<= 280 lines).

100% real CC0 WAV Foley across S3-12..S3-21 (ZERO synthesized waveforms/noise; passes `audit_sfx_script`):
- `apply_room_acoustic_reverb`: 8 per-set multi-tap ER + decaying feedback comb spaces (SFX-only!)
- `enforce_climax_silence_drop`: Exact 280-340ms digital silence (`0.00000`) on BGM + bed SFX pre-hit
- `layer_climax_ending_foley`: Verified CC0 climax & comedy-ending Foley layers for S3-12..S3-21
"""
from __future__ import annotations

from fractions import Fraction
from typing import Any, Mapping
import numpy as np
from scipy.signal import butter, resample_poly, sosfilt

from studio_audio_dsp import mix_into_buffer
from studio_sfx_engine import SR, STUDIO_ROOT, place_bed, place_foley, place_layered, resolve_foley_path

EXTRA_SAMPLES_DIR = STUDIO_ROOT / "episodes" / "how-many-dollar-bills-stop-bullet" / "audio" / "samples"

# Room presets: (lp_hz, er_taps[(ms_l, ms_r, gain)], comb_delays_ms[(l, r)], comb_fb, wet_scale)
ROOM_PRESETS: dict[str, tuple[float, tuple[tuple[float, float, float], ...], tuple[tuple[float, float], ...], float, float]] = {
    "bedroom": (2600.0, ((7.2, 8.9, 0.44), (13.4, 15.8, 0.30), (21.5, 24.1, 0.19), (30.8, 34.2, 0.11)), ((17.3, 18.7), (23.1, 24.9), (29.7, 31.3), (37.1, 39.2)), 0.28, 0.88),
    "studio_loft": (4400.0, ((11.2, 13.5, 0.44), (22.4, 26.1, 0.32), (37.8, 42.3, 0.22), (52.6, 58.4, 0.14)), ((29.3, 31.1), (37.9, 40.3), (47.3, 50.1), (59.1, 62.7)), 0.38, 1.00),
    "bowling_alley": (5800.0, ((16.4, 19.7, 0.46), (34.2, 39.5, 0.36), (58.1, 66.4, 0.26), (84.7, 96.2, 0.18)), ((43.1, 46.7), (59.3, 63.1), (73.7, 78.9), (89.3, 94.7)), 0.52, 1.15),
    "outdoor_range": (3200.0, ((22.5, 27.1, 0.38), (54.0, 62.3, 0.24), (92.4, 104.8, 0.15), (124.0, 135.5, 0.09)), ((67.3, 71.9), (89.1, 95.3), (113.2, 121.4), (137.1, 146.3)), 0.24, 0.82),
    "patio": (4800.0, ((12.1, 14.6, 0.42), (25.8, 30.2, 0.28), (44.3, 50.7, 0.18), (61.5, 68.4, 0.11)), ((31.1, 33.7), (41.3, 44.9), (53.7, 57.3), (67.1, 71.3)), 0.32, 0.92),
    "gold_vault": (6800.0, ((8.4, 10.1, 0.48), (17.9, 20.8, 0.38), (31.2, 35.6, 0.28), (43.5, 48.9, 0.20)), ((23.3, 25.1), (31.7, 34.3), (43.1, 46.3), (53.9, 57.7)), 0.58, 1.20),
    "poker_lounge": (3100.0, ((9.3, 11.4, 0.44), (18.6, 21.9, 0.31), (29.4, 33.8, 0.20), (38.9, 42.7, 0.12)), ((21.1, 22.9), (29.3, 31.7), (37.7, 40.1), (47.1, 50.3)), 0.34, 0.94),
    "workshop": (5200.0, ((10.1, 12.2, 0.45), (21.3, 24.8, 0.33), (35.4, 40.1, 0.23), (47.2, 52.6, 0.15)), ((27.1, 29.3), (35.3, 38.1), (45.7, 49.1), (57.3, 61.1)), 0.42, 1.04),
}

EPISODE_ROOM_MAP: dict[str, str] = {
    "S3-12": "bedroom", "S3-13": "studio_loft", "S3-14": "studio_loft", "S3-15": "bowling_alley",
    "S3-16": "bedroom", "S3-17": "outdoor_range", "S3-18": "patio", "S3-19": "gold_vault",
    "S3-20": "poker_lounge", "S3-21": "workshop",
}

_SLUG_ALIASES: dict[str, str] = {
    "s3-12": "S3-12", "s3_12": "S3-12", "p12": "S3-12", "pillows": "S3-12", "how-many-pillows-stop-bullet": "S3-12",
    "s3-13": "S3-13", "s3_13": "S3-13", "p13": "S3-13", "laptops": "S3-13", "how-many-laptops-stop-bullet": "S3-13",
    "s3-14": "S3-14", "s3_14": "S3-14", "p14": "S3-14", "phone-books": "S3-14", "how-many-phone-books-stop-bullet": "S3-14",
    "s3-15": "S3-15", "s3_15": "S3-15", "p15": "S3-15", "bowling": "S3-15", "can-bowling-ball-stop-bullet": "S3-15",
    "s3-16": "S3-16", "s3_16": "S3-16", "p16": "S3-16", "mattresses": "S3-16", "how-many-mattresses-stop-bullet": "S3-16",
    "s3-17": "S3-17", "s3_17": "S3-17", "p17": "S3-17", "sandbags": "S3-17", "how-many-sandbags-stop-bullet": "S3-17",
    "s3-18": "S3-18", "s3_18": "S3-18", "p18": "S3-18", "soda-cans": "S3-18", "how-many-soda-cans-stop-bullet": "S3-18",
    "s3-19": "S3-19", "s3_19": "S3-19", "p19": "S3-19", "gold-bar": "S3-19", "can-gold-bar-stop-bullet": "S3-19",
    "s3-20": "S3-20", "s3_20": "S3-20", "p20": "S3-20", "playing-cards": "S3-20", "how-many-playing-cards-stop-bullet": "S3-20",
    "s3-21": "S3-21", "s3_21": "S3-21", "p21": "S3-21", "nokia": "S3-21", "can-nokia-3310-stop-bullet": "S3-21",
}


def _L(name: str, off: float = 0.0, g: float = 1.0, r: float = 1.0, dur: float | None = None,
       bp: tuple[float, float] | None = None, hp: float | None = None, lp: float | None = None,
       pan: float = 0.0, sub: float = 0.0, sg: float = 0.0, fi: float = 0.002, fo: float = 0.02) -> dict[str, Any]:
    return {"name": name, "offset_ms": off, "gain": g, "rate": r, "dur": dur, "bp": bp, "hp": hp, "lp": lp, "pan": pan, "sub_hz": sub, "sub_gain": sg, "fade_in": fi, "fade_out": fo}


# Climax & ending Foley recipes: {"beds": [(wav, k0, df0, off0, k1, df1, off1, g, lo, hi, r)], "hits": [(ev_k, df, off_s, mg, pan, rev, [layers])]}
EPISODE_CLIMAX_CUES: dict[str, dict[str, list[tuple[Any, ...]]]] = {
    "S3-12": {"beds": [], "hits": [
        ("bullet_stop", 1098, 0.0, 0.88, 0.0, 0.08, [_L("parachute_canopy_snap.wav", 0, 0.82, 1.18, 0.24, bp=(220, 4400), fi=0.0005), _L("punch_hit_heavy.wav", 2, 0.88, 0.78, 0.22, lp=620, sub=44, sg=0.56, fi=0.001), _L("cinema_whoosh_fast.wav", 18, 0.56, 1.32, 0.36, bp=(320, 4200), pan=0.14)]),
        ("bgm_resume", 1104, 0.0, 0.78, 0.0, 0.06, [_L("cinema_sub_drop.wav", 0, 1.0, 0.86, 0.50, lp=180)]),
        ("clock_cut", 1213, 0.0, 0.58, 0.22, 0.08, [_L("gun_click_sear.wav", 0, 0.74, 1.72, 0.055, bp=(900, 5800)), _L("metal_latch_snap.wav", 480, 0.62, 1.56, 0.065, bp=(820, 5400))]),
        ("blanket_pull", 1296, 0.0, 0.66, -0.06, 0.06, [_L("fabric_whip_flapping.wav", 0, 0.72, 0.76, 0.55, lp=1500, fi=0.02), _L("body_impact_thud.wav", 90, 0.58, 0.68, 0.28, lp=290, fi=0.01)]),
    ]},
    "S3-13": {"beds": [], "hits": [
        ("bullet_stop", 1098, 0.0, 0.90, 0.0, 0.10, [_L("glass_crack_impact.wav", 0, 0.86, 1.12, 0.28, hp=360, pan=-0.10), _L("car_crash_crunch.wav", 4, 0.72, 1.18, 0.26, bp=(180, 4200), sub=46, sg=0.54), _L("metal_clank_heavy.wav", 8, 0.80, 0.82, 0.26, lp=2800, pan=0.10)]),
        ("bgm_resume", 1104, 0.0, 0.76, 0.08, 0.08, [_L("airbag_pop_deploy.wav", 0, 0.64, 1.38, 0.16, bp=(260, 4600)), _L("gas_hiss_pressurized.wav", 14, 0.54, 1.16, 0.62, bp=(720, 6200), fo=0.12), _L("electric_spark_zap.wav", 35, 0.48, 1.24, 0.20, hp=800)]),
        ("stare_beat", 1156, 0.0, 0.62, -0.14, 0.10, [_L("brass_casing_drop.wav", 0, 0.78, 1.56, 0.26, bp=(680, 6400)), _L("metal_latch_snap.wav", 85, 0.60, 1.74, 0.12, bp=(820, 6200), pan=0.22)]),
        ("pack_hoist", 1248, 0.0, 0.78, 0.0, 0.08, [_L("body_impact_thud.wav", 60, 0.84, 0.74, 0.28, lp=420, sub=48, sg=0.46), _L("wood_creak_snap.wav", 190, 0.74, 1.16, 0.30, bp=(260, 3600), pan=0.10)]),
    ]},
    "S3-14": {"beds": [], "hits": [
        ("bullet_stop", 1098, 0.0, 0.92, 0.0, 0.10, [_L("paper_shred_pop_0ms.wav", 0, 0.96, 0.92, 0.26, fi=0.0004), _L("paper_card_rip_0ms.wav", 5, 0.90, 0.98, 0.30, bp=(280, 5600), pan=-0.12), _L("punch_hit_heavy.wav", 2, 0.90, 0.76, 0.24, lp=600, sub=44, sg=0.60), _L("concrete_crush.wav", 10, 0.46, 1.04, 0.22, lp=1300, pan=0.12)]),
        ("bgm_resume", 1104, 0.02, 0.72, 0.0, 0.12, [_L("paper_riffle_flip_0ms.wav", 0, 0.76, 1.12, 0.68, bp=(360, 5800), pan=-0.18), _L("paper_page_flip_0ms.wav", 90, 0.68, 1.24, 0.56, bp=(420, 6200), pan=0.20), _L("cinema_sub_drop.wav", 0, 0.74, 0.86, 0.52, lp=180)]),
        ("walk_attempt", 1284, 0.0, 0.80, -0.10, 0.10, [_L("grenade_launcher_thump.wav", 0, 0.70, 0.72, 0.28, lp=380, sub=48, sg=0.48), _L("wood_creak_snap.wav", 18, 0.62, 0.70, 0.36, lp=1600)]),
        ("knees_buckle", 1344, 0.0, 0.82, 0.10, 0.10, [_L("body_impact_thud.wav", 0, 0.88, 0.66, 0.32, lp=360, sub=44, sg=0.52)]),
    ]},
    "S3-15": {"beds": [("metal_scrape_slide.wav", "halves_land", 1170, 0.06, "pins_hit", 1314, -0.04, 0.18, 65.0, 520.0, 0.60)], "hits": [
        ("rifle_fire", 714, 0.0, 0.90, -0.06, 0.16, [_L("gunshot_rifle.wav", 0, 1.00, 1.02, sub=50, sg=0.58, fi=0.0002), _L("gunshot_deagle_50ae_0ms.wav", 4, 0.56, 1.12, 0.30, hp=320)]),
        ("ball_explode", 1056, 0.0, 0.94, 0.0, 0.18, [_L("explosion_crack_c4.wav", 0, 0.98, 1.06, 0.42, sub=44, sg=0.68, fi=0.0004), _L("glass_shatter_heavy.wav", 4, 0.92, 0.92, 0.54, hp=260, pan=-0.14), _L("concrete_crush.wav", 12, 0.84, 0.98, 0.48, bp=(180, 4600), pan=0.14)]),
        ("halves_land", 1170, 0.0, 0.78, 0.0, 0.16, [_L("body_impact_thud.wav", 0, 0.78, 0.84, 0.24, lp=460, pan=-0.32), _L("body_impact_thud.wav", 45, 0.74, 0.88, 0.24, lp=460, pan=0.32)]),
        ("pins_hit", 1314, 0.0, 0.92, 0.0, 0.20, [_L("bottle_smash.wav", 0, 0.92, 0.82, 0.44, bp=(320, 4600), pan=-0.44), _L("wood_creak_snap.wav", 6, 0.94, 1.18, 0.38, bp=(260, 4800), pan=0.44), _L("debris_fall_dirt.wav", 60, 0.62, 1.06, 0.65, bp=(240, 3800))]),
        ("spare_glow", 1380, 0.0, 0.48, 0.0, 0.16, [_L("sonar_ping.wav", 0, 1.0, 2.25, 0.32, bp=(820, 6400))]),
    ]},
    "S3-16": {"beds": [], "hits": [
        ("bullet_stop", 1152, 0.0, 0.92, 0.0, 0.10, [_L("spring_release.wav", 0, 0.94, 0.86, 0.44, bp=(200, 3600), pan=-0.10), _L("bowstring_twang.wav", 8, 0.86, 0.78, 0.46, bp=(180, 2800), pan=0.12), _L("punch_hit_heavy.wav", 2, 0.88, 0.74, 0.26, lp=560, sub=42, sg=0.60)]),
        ("bgm_resume", 1158, 0.0, 0.76, 0.0, 0.08, [_L("cinema_sub_drop.wav", 0, 1.0, 0.86, 0.50, lp=180)]),
        ("ladder_step_1", 1314, 0.0, 0.74, 0.20, 0.08, [_L("wood_creak_snap.wav", 0, 0.86, 0.92, 0.24, bp=(220, 3400)), _L("body_impact_thud.wav", 8, 0.44, 1.12, 0.16, lp=420)]),
        ("ladder_step_2", 1348, 0.0, 0.76, 0.12, 0.08, [_L("wood_creak_snap.wav", 0, 1.0, 1.02, 0.24, bp=(240, 3600))]),
        ("ladder_step_3", 1382, 0.0, 0.78, 0.04, 0.08, [_L("wood_creak_snap.wav", 0, 1.0, 1.14, 0.24, bp=(260, 3800))]),
        ("bed_top_flop", 1408, 0.0, 0.80, 0.0, 0.08, [_L("body_impact_thud.wav", 0, 0.76, 0.68, 0.28, lp=340), _L("bowstring_twang.wav", 14, 0.68, 0.72, 0.34, bp=(160, 2200)), _L("fabric_whip_flapping.wav", 18, 0.62, 0.76, 0.42, lp=1400)]),
    ]},
    "S3-17": {"beds": [
        ("debris_fall_dirt.wav", "sand_pour_start", 1044, 0.0, "sack_collapse_end", 1172, 0.18, 0.34, 340.0, 5600.0, 1.16),
        ("smoke_hiss_vent.wav", "sand_pour_start", 1044, 0.06, "sack_collapse_end", 1172, 0.04, 0.14, 1100.0, 6400.0, 1.08),
    ], "hits": [
        ("burst_shot_1", 948, 0.0, 0.88, -0.08, 0.14, [_L("gunshot_9mm_crack_0ms.wav", 0, 1.05, 0.99, sub=50, sg=0.54, fi=0.0002), _L("paper_shred_pop_0ms.wav", 14, 0.64, 1.06, 0.14)]),
        ("burst_shot_2", 976, 0.0, 0.88, 0.0, 0.14, [_L("gunshot_9mm_crack_0ms.wav", 0, 1.05, 1.02, sub=50, sg=0.54, fi=0.0002), _L("gunshot_mg_burst.wav", 6, 0.44, 1.08, 0.18)]),
        ("burst_shot_3", 1004, 0.0, 0.90, 0.08, 0.14, [_L("gunshot_9mm_crack_0ms.wav", 0, 1.08, 1.05, sub=50, sg=0.56, fi=0.0002), _L("brass_casing_drop.wav", 95, 0.54, 1.14, 0.22, hp=560, pan=0.24)]),
        ("sack_collapse_end", 1172, 0.0, 0.80, 0.0, 0.08, [_L("fabric_whip_flapping.wav", 0, 0.78, 0.72, 0.46, lp=1500, fi=0.015), _L("body_impact_thud.wav", 20, 0.74, 0.66, 0.28, lp=320), _L("mud_squelch.wav", 38, 0.46, 0.88, 0.26, bp=(220, 1800))]),
    ]},
    "S3-18": {"beds": [], "hits": [
        ("bullet_stop", 1131, 0.0, 0.92, 0.0, 0.12, [_L("water_splash_heavy.wav", 0, 0.92, 1.14, 0.52, bp=(260, 6200), pan=-0.14), _L("soda_can_clink_0ms.wav", 2, 0.88, 1.16, 0.42, hp=420, pan=0.12), _L("punch_hit_heavy.wav", 3, 0.84, 0.80, 0.24, lp=580, sub=45, sg=0.58), _L("gas_hiss_pressurized.wav", 18, 0.48, 1.22, 0.48, bp=(900, 6800))]),
        ("bullet_drop_floor", 1164, 0.0, 0.68, 0.06, 0.10, [_L("soda_can_clink_0ms.wav", 0, 1.0, 0.94, 0.34, hp=480)]),
        ("can12_hero", 1186, 0.0, 0.84, 0.04, 0.08, [_L("soda_can_open_0ms.wav", 0, 0.98, 1.00, 0.95, hp=220, fi=0.0005), _L("pneumatic_release.wav", 48, 0.36, 1.38, 0.44, bp=(1400, 7200))]),
        ("drip_nose", 1368, 0.0, 0.56, 0.0, 0.08, [_L("water_plunge_submerge.wav", 0, 0.62, 1.56, 0.20, bp=(380, 3800))]),
    ]},
    "S3-19": {"beds": [], "hits": [
        ("bullet_stop", 1056, 0.0, 0.94, 0.0, 0.14, [_L("punch_hit_heavy.wav", 0, 0.98, 0.70, 0.28, lp=540, sub=42, sg=0.66), _L("body_impact_thud.wav", 4, 0.84, 0.66, 0.26, lp=420)]),
        ("bgm_resume", 1062, 0.0, 0.80, 0.0, 0.12, [_L("cinema_sub_drop.wav", 0, 1.0, 0.84, 0.56, lp=180)]),
        ("strap_strain", 1212, 0.0, 0.66, 0.10, 0.12, [_L("wood_creak_snap.wav", 0, 0.68, 0.78, 0.36, bp=(200, 2600)), _L("cable_snap_whip.wav", 110, 0.54, 0.86, 0.24, bp=(260, 3600))]),
        ("slump_land", 1356, 0.0, 0.96, 0.0, 0.22, [_L("metal_impact_clang.wav", 0, 1.00, 0.76, 0.72, bp=(160, 5200), fi=0.0005), _L("metal_clank_heavy.wav", 4, 0.92, 0.68, 0.52, lp=2400, sub=44, sg=0.68), _L("cannon_boom.wav", 8, 0.54, 0.82, 0.42, lp=260), _L("ship_hull_groan.wav", 22, 0.38, 0.84, 0.56, bp=(140, 1200))]),
    ]},
    "S3-20": {"beds": [], "hits": [
        ("bullet_stop", 1098, 0.0, 0.92, 0.0, 0.10, [_L("paper_card_rip_0ms.wav", 0, 0.96, 1.04, 0.34, pan=-0.14, fi=0.0004), _L("paper_riffle_flip_0ms.wav", 12, 0.92, 1.18, 0.74, bp=(320, 6200), pan=0.14), _L("punch_hit_heavy.wav", 2, 0.88, 0.78, 0.24, lp=660, sub=44, sg=0.60)]),
        ("card_reveal", 1236, 0.0, 0.66, -0.06, 0.08, [_L("paper_page_flip_0ms.wav", 0, 0.82, 1.24, 0.28, bp=(380, 5800))]),
        ("cards_drop", 1356, 0.0, 0.82, 0.0, 0.08, [_L("paper_card_rip_0ms.wav", 0, 0.86, 1.48, 0.09, bp=(360, 5200), pan=-0.18), _L("body_impact_thud.wav", 4, 0.42, 1.28, 0.10, lp=480, pan=-0.18), _L("paper_card_rip_0ms.wav", 95, 0.90, 1.36, 0.10, bp=(340, 5200), pan=0.18), _L("body_impact_thud.wav", 99, 0.46, 1.20, 0.10, lp=460, pan=0.18)]),
    ]},
    "S3-21": {"beds": [], "hits": [
        ("bullet_stop", 1110, 0.0, 0.92, 0.0, 0.12, [_L("concrete_crush.wav", 0, 0.88, 1.24, 0.32, bp=(260, 5400), pan=-0.10), _L("glass_crack_impact.wav", 4, 0.82, 1.18, 0.28, hp=420, pan=0.12), _L("metal_clank_heavy.wav", 6, 0.86, 0.86, 0.28, lp=2400, sub=44, sg=0.62)]),
        ("bgm_resume", 1116, 0.0, 0.78, 0.0, 0.08, [_L("cinema_sub_drop.wav", 0, 1.0, 0.86, 0.52, lp=180)]),
        ("boot_screen_on", 1258, 0.0, 0.74, 0.0, 0.10, [_L("metal_latch_snap.wav", 0, 0.84, 1.66, 0.07, bp=(680, 5800)), _L("machinery_servo.wav", 16, 0.58, 1.48, 0.16, bp=(180, 2200)), _L("electric_spark_zap.wav", 22, 0.42, 1.32, 0.12, bp=(520, 4600))]),
        ("boot_chime", 1268, 0.0, 0.68, 0.04, 0.14, [_L("sonar_ping.wav", 0, 0.78, 2.10, 0.24, bp=(780, 6200)), _L("sonar_ping.wav", 190, 0.72, 2.64, 0.30, bp=(920, 6800), pan=0.08)]),
    ]},
}


def resolve_episode_id(episode_slug: str) -> str:
    key = str(episode_slug).strip().lower().replace(" ", "-")
    if key in _SLUG_ALIASES:
        return _SLUG_ALIASES[key]
    for alias, ep_id in _SLUG_ALIASES.items():
        if alias in key:
            return ep_id
    raise ValueError(f"Unknown episode_slug '{episode_slug}' (expected S3-12..S3-21 or full slug)")


def get_episode_room_type(episode_slug: str) -> str:
    return EPISODE_ROOM_MAP[resolve_episode_id(episode_slug)]


def _comb_channel(x: np.ndarray, delay: int, fb: float) -> np.ndarray:
    n = len(x)
    y = np.zeros(n, dtype=np.float32)
    if delay <= 0 or delay >= n:
        return y
    y[delay:] = x[: n - delay]
    for pos in range(2 * delay, n, delay):
        m = min(delay, n - pos)
        y[pos : pos + m] += fb * y[pos - delay : pos - delay + m]
    return y


def apply_room_acoustic_reverb(stereo_buf: np.ndarray, sr: int, room_type: str = "bedroom", wet: float = 0.14) -> np.ndarray:
    """Apply subtle per-set multi-tap ER + decaying comb acoustic space to SFX (keeps VO dry)."""
    arr = np.asarray(stereo_buf, dtype=np.float32)
    is_1d = arr.ndim == 1
    if arr.size == 0 or wet <= 1e-5:
        return arr.copy()
    st = np.column_stack([arr, arr]) if is_1d else arr[:, :2].copy()
    n, w = len(st), float(np.clip(wet, 0.0, 0.85))
    lp_hz, er_taps, comb_ms, fb, scale = ROOM_PRESETS.get(str(room_type).strip().lower(), ROOM_PRESETS["bedroom"])
    send = sosfilt(butter(2, min(lp_hz, sr * 0.45), btype="lowpass", fs=sr, output="sos"),
                   sosfilt(butter(2, min(110.0, sr * 0.10), btype="highpass", fs=sr, output="sos"), st, axis=0), axis=0).astype(np.float32)
    er, comb = np.zeros_like(st), np.zeros_like(st)
    for ms_l, ms_r, g in er_taps:
        dl, dr = int(round(ms_l * 1e-3 * sr)), int(round(ms_r * 1e-3 * sr))
        if 0 < dl < n:
            er[dl:, 0] += send[: n - dl, 0] * g + send[: n - dl, 1] * (g * 0.28)
        if 0 < dr < n:
            er[dr:, 1] += send[: n - dr, 1] * g + send[: n - dr, 0] * (g * 0.28)
    for ms_l, ms_r in comb_ms:
        dl, dr = max(16, int(round(ms_l * 1e-3 * sr))), max(16, int(round(ms_r * 1e-3 * sr)))
        comb[:, 0] += _comb_channel(send[:, 0] * 0.82 + send[:, 1] * 0.18, dl, fb)
        comb[:, 1] += _comb_channel(send[:, 1] * 0.82 + send[:, 0] * 0.18, dr, fb)
    comb = sosfilt(butter(1, min(lp_hz * 0.72, sr * 0.42), btype="lowpass", fs=sr, output="sos"), comb, axis=0).astype(np.float32)
    comb *= float(np.sqrt(max(0.05, 1.0 - fb * fb))) / float(len(comb_ms))
    out = np.nan_to_num(st + (er * 0.56 + comb * 0.64) * (w * scale), nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
    pk = float(np.max(np.abs(out)))
    if pk > 0.96:
        out *= 0.96 / pk
    return out[:, 0].copy() if is_1d else out


def _zero_window(buf: np.ndarray | None, i0: int, i1: int, fo_n: int, fi_n: int) -> None:
    if buf is None or len(buf) == 0:
        return
    n = len(buf)
    a, b = max(0, min(i0, n)), max(0, min(i1, n))
    fo, fi = min(a, max(0, fo_n)), min(n - b, max(0, fi_n))
    if fo > 1:
        r = np.linspace(1.0, 0.0, fo, dtype=buf.dtype)
        buf[a - fo : a] *= r[:, None] if buf.ndim == 2 else r
    if b > a:
        buf[a:b] = 0.0
    if fi > 1:
        r = np.linspace(0.0, 1.0, fi, dtype=buf.dtype)
        buf[b : b + fi] *= r[:, None] if buf.ndim == 2 else r


def enforce_climax_silence_drop(bgm_buf: np.ndarray | None, sfx_buf: np.ndarray | None, sr: int, drop_start_s: float, drop_dur_s: float = 0.30) -> tuple[np.ndarray | None, np.ndarray | None]:
    """Guarantee exact 280-340ms digital silence (`0.00000`) on BGM + bed SFX right before climax reveal."""
    dur = float(np.clip(drop_dur_s, 0.280, 0.340))
    i0, i1 = int(round(float(drop_start_s) * sr)), int(round((float(drop_start_s) + dur) * sr))
    _zero_window(bgm_buf, i0, i1, int(round(0.012 * sr)), int(round(0.006 * sr)))
    _zero_window(sfx_buf, i0, i1, int(round(0.010 * sr)), int(round(0.0006 * sr)))
    return bgm_buf, sfx_buf


def _ev_time(ev_dict: Mapping[str, Any] | None, key: str, default_f: int, total_dur_s: float) -> float:
    fps = float(ev_dict.get("fps", 60.0)) if ev_dict else 60.0
    if ev_dict and key in ev_dict:
        v = ev_dict[key]
        return float(v) if (isinstance(v, float) and v <= total_dur_s + 0.5) else float(v) / fps
    t = float(default_f) / 60.0
    return t * (total_dur_s / 24.0) if total_dur_s < 20.0 else min(max(0.0, total_dur_s - 0.05), t)


def layer_climax_ending_foley(sfx_buf: np.ndarray, sr: int, episode_slug: str, ev_dict: Mapping[str, Any] | None, total_dur_s: float) -> np.ndarray:
    """Layer 100% verified real CC0 WAV climax & comedy-ending Foley for S3-12..S3-21."""
    cues = EPISODE_CLIMAX_CUES[resolve_episode_id(episode_slug)]
    ep_dir = EXTRA_SAMPLES_DIR if EXTRA_SAMPLES_DIR.is_dir() else None
    work = np.zeros((max(1, int(round(float(total_dur_s) * SR))), 2), dtype=np.float32)
    for wav, k0, df0, off0, k1, df1, off1, g, lo, hi, r in cues["beds"]:
        t0, t1 = max(0.0, _ev_time(ev_dict, k0, df0, total_dur_s) + off0), min(float(total_dur_s), _ev_time(ev_dict, k1, df1, total_dur_s) + off1)
        if t1 - t0 > 0.04:
            place_bed(work, wav, t0, t1, gain=g, lo=lo, hi=hi, fade_s=0.14, rate=r, episode_samples_dir=ep_dir)
    for ev_k, df, off_s, mg, pan, rev, layers in cues["hits"]:
        ts = max(0.0, _ev_time(ev_dict, ev_k, df, total_dur_s) + off_s)
        if len(layers) == 1:
            it = layers[0]
            place_foley(work, str(it["name"]), ts, gain=mg * float(it.get("gain", 1.0)), pan=pan, rate=float(it.get("rate", 1.0)),
                        hp=it.get("hp"), lp=it.get("lp"), bp=it.get("bp"), dur=it.get("dur"), sub_hz=float(it.get("sub_hz", 0.0)),
                        sub_gain=float(it.get("sub_gain", 0.0)), reverb=rev, fade_in=float(it.get("fade_in", 0.002)),
                        fade_out=float(it.get("fade_out", 0.02)), episode_samples_dir=ep_dir)
        else:
            place_layered(work, layers, ts, master_gain=mg, pan=pan, reverb=rev, episode_samples_dir=ep_dir)
    if int(sr) != SR:
        frac = Fraction(int(sr), SR).limit_denominator(128)
        work = resample_poly(work, frac.numerator, frac.denominator, axis=0).astype(np.float32)
    mix_into_buffer(sfx_buf, work, 0, gain=1.0)
    np.nan_to_num(sfx_buf, copy=False, nan=0.0, posinf=0.0, neginf=0.0)
    pk = float(np.max(np.abs(sfx_buf)))
    if pk > 0.96:
        sfx_buf *= 0.96 / pk
    return sfx_buf


def verify_climax_wav_bank() -> dict[str, list[str]]:
    """Verify every WAV mapped across S3-12..S3-21 exists on disk and return per-episode WAV lists."""
    ep_dir = EXTRA_SAMPLES_DIR if EXTRA_SAMPLES_DIR.is_dir() else None
    mapped: dict[str, list[str]] = {}
    for ep_id, cues in EPISODE_CLIMAX_CUES.items():
        uniq = sorted({str(b[0]) for b in cues["beds"]} | {str(it["name"]) for h in cues["hits"] for it in h[6]})
        for fn in uniq:
            resolve_foley_path(fn, episode_samples_dir=ep_dir)
        mapped[ep_id] = uniq
    return mapped
