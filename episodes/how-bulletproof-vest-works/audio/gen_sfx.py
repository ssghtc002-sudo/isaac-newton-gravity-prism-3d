"""
gen_sfx.py — Master Foley Bus Orchestrator for `how-bulletproof-vest-works`
("How a Bulletproof Vest Works", 26.5 s @ 60 fps = 1590 frames).

Generates:
    episodes/how-bulletproof-vest-works/audio/output/sfx_stem.wav
        - 48000 Hz, Stereo (2ch), PCM_16, exact 26.500 s (1,272,000 samples)
        - Hybrid Real CC0/PD WAV samples (`audio/samples/*.wav`) + 3-layer Foley
          (Sub 40-80 Hz, Mid 200 Hz-2 kHz, High 4-12 kHz) synced ±1f to `vest_contract.EV`
          across `sfx_dsp.py`, `sfx_stage1.py`, `sfx_stage2.py`, and `sfx_stage3.py`.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
for _p in (str(AUDIO_DIR), str(SRC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import vest_contract as C  # noqa: E402
from vest_contract import DURATION_S, EV, FPS, ev_s  # noqa: E402

from sfx_dsp import (  # noqa: E402
    CHANNELS,
    OUTPUT_DIR,
    SAMPLES_DIR,
    SFX_STEM_PATH,
    SR,
    TOTAL_SAMPLES,
    _RNG_SEED,
    add_event,
    butter_sos,
    frame_s,
    load_sample_wav,
    make_env,
    pan_dynamic,
    pan_stereo,
    safe_pow,
    soft_sat,
    stereo_widen,
    swept_sine,
    synth_studio_room_tone,
    write_wav_pcm16,
)
from sfx_stage1 import (  # noqa: E402
    synth_brass_shell_eject,
    synth_camera_whip_whoosh,
    synth_hybrid_gunshot_9mm,
    synth_slide_rack,
    synth_steel_sear_click,
    synth_supersonic_bullet_spin_chase,
    synth_vest_chest_hit_hybrid,
)
from sfx_stage2 import (  # noqa: E402
    synth_bullet_dead_stop,
    synth_copper_mushroom_climax,
    synth_foam_air_whoomp,
    synth_hud_label_ticks,
    synth_kevlar_net_stretch,
    synth_layer_tear,
    synth_layers_lock_settle,
    synth_layers_pneumatic_split,
)
from sfx_stage3 import (  # noqa: E402
    synth_bullet_swallow_gulp,
    synth_confused_smile_sting,
    synth_internal_belly_blast,
    synth_leather_glove_reach,
    synth_mouth_smoke_puff,
    synth_ribcage_vest_punch,
    synth_slug_pluck_plink,
    synth_transition_whoosh,
)


def build_sfx_stem(out_path: Path | None = None) -> Path:
    """Synthesize and write exact `DURATION_S` (26.500 s) 48 kHz stereo `sfx_stem.wav` synced ±1f to `EV`."""
    target = Path(out_path) if out_path is not None else SFX_STEM_PATH
    rng = np.random.default_rng(_RNG_SEED)
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    # 0. Continuous clean studio room tone bed (-39 dB RMS)
    bus += synth_studio_room_tone(rng)

    # 1. Beat 1A — Crisp steel sear click (f=30), Hybrid PD 9mm gunshot (f=33), slide rack (38, 46) & brass spin (35..140)
    add_event(bus, synth_steel_sear_click(rng), ev_s("trigger_pull"), gain=0.68)
    add_event(bus, synth_hybrid_gunshot_9mm(rng), ev_s("gunshot"), gain=0.96)
    add_event(bus, synth_slide_rack(rng, is_return=False), ev_s("slide_max_back"), gain=0.62)
    add_event(bus, synth_slide_rack(rng, is_return=True), ev_s("slide_return"), gain=0.48)

    shell_dur = max(0.6, ev_s("shell_eject_end") - ev_s("shell_eject_start"))
    add_event(bus, synth_brass_shell_eject(rng, shell_dur), ev_s("shell_eject_start"), gain=0.58)

    # 2. Beat 1B..2A — Banking camera whip-whoosh (f=55..92) -> Supersonic rifling spin Doppler chase (f=55..254)
    whip_start_s = frame_s(55)
    whip_dur_s = max(0.30, frame_s(92) - whip_start_s)
    add_event(bus, synth_camera_whip_whoosh(rng, whip_dur_s), whip_start_s, gain=0.76)

    chase_end_s = frame_s(EV["vest_chest_hit"] - 1)  # f=254 (4.217s)
    chase_dur_s = max(0.8, chase_end_s - whip_start_s + 0.04)
    add_event(bus, synth_supersonic_bullet_spin_chase(rng, chase_dur_s), whip_start_s, gain=0.68)

    # 3. Beat 2B — Direct POLICE vest chest impact (f=255, 4.233s) with `pd_gunshot_c.wav` + spark + gear rattle
    add_event(bus, synth_vest_chest_hit_hybrid(rng), ev_s("vest_chest_hit"), gain=0.98)

    # 4. Beat 3 — 6-Layer pneumatic servo split (306..392) + 4 HUD label ticks (362) + lock settle (582)
    b3_f0 = C.BEATS["beat3_layers_labels"][0]
    add_event(bus, synth_transition_whoosh(rng, 0.28, 0.28, -0.28), frame_s(b3_f0) - 0.08, gain=0.28)

    split_dur = max(0.4, ev_s("layers_split_full") - ev_s("layers_split_start"))
    add_event(bus, synth_layers_pneumatic_split(rng, split_dur), ev_s("layers_split_start"), gain=0.74)

    n_labels = max(1, len(getattr(C, "LAYER_LABEL_SPECS", (1, 2, 3, 4))))
    add_event(bus, synth_hud_label_ticks(rng, n_labels=n_labels), ev_s("labels_appear"), gain=0.58)

    settle_start_s = frame_s(540)
    settle_slide_dur = max(0.25, ev_s("layers_settle_impact") - settle_start_s)
    add_event(bus, synth_layers_lock_settle(rng, settle_slide_dur), settle_start_s, gain=0.58)

    # 5. Beat 4A/4B — Progressive ballistic aramid fiber ripping (hit_l1=628, hit_l2=706, hit_l3=786)
    d_l1 = max(0.45, ev_s("exit_l1") - ev_s("hit_l1") + 0.12)
    d_l2 = max(0.52, ev_s("exit_l2") - ev_s("hit_l2") + 0.14)
    d_l3 = max(0.60, ev_s("exit_l3") - ev_s("hit_l3") + 0.16)
    add_event(bus, synth_layer_tear(rng, 1, d_l1, pan=-0.22), ev_s("hit_l1"), gain=0.78)
    add_event(bus, synth_layer_tear(rng, 2, d_l2, pan=-0.06), ev_s("hit_l2"), gain=0.86)
    add_event(bus, synth_layer_tear(rng, 3, d_l3, pan=0.08), ev_s("hit_l3"), gain=0.94)

    # 6. Beat 4C — Layer 4 Copper Mushroom Climax (`hit_l4_mushroom_start=858..936`) + `cc0_sub_braam.wav`
    mush_dur = max(0.95, ev_s("mushroom_peak") - ev_s("hit_l4_mushroom_start") + 0.25)
    add_event(bus, synth_copper_mushroom_climax(rng, mush_dur), ev_s("hit_l4_mushroom_start"), gain=1.00)

    # 7. Beat 5 — High-tension Kevlar catch net groan (960..1098) + cellular pad whoomp (1140) + dead stop (1162)
    net_dur = max(1.0, ev_s("net_stretch_peak") - ev_s("hit_l5_net_start") + 0.28)
    add_event(bus, synth_kevlar_net_stretch(rng, net_dur), ev_s("hit_l5_net_start"), gain=0.84)
    add_event(bus, synth_foam_air_whoomp(rng), ev_s("foam_cushion_peak"), gain=0.92)
    add_event(bus, synth_bullet_dead_stop(rng), ev_s("bullet_dead_stop"), gain=0.78)

    # 8. Beat 6 — Punch (1218) -> glove reach (1288) -> pluck (1336) -> bullet swallow gulp (1404)
    #    -> muffled internal belly blast (1434) -> mouth smoke puff (1444) -> confused smile sting (1505)
    b6_f0 = C.BEATS["beat6_hero_throw"][0]
    add_event(bus, synth_transition_whoosh(rng, 0.26, -0.25, 0.25), frame_s(b6_f0) - 0.08, gain=0.28)
    add_event(bus, synth_ribcage_vest_punch(rng), ev_s("defender_punch"), gain=0.96)
    if "slug_reach_start" in EV:
        add_event(bus, synth_leather_glove_reach(rng), ev_s("slug_reach_start"), gain=0.52)
    add_event(bus, synth_slug_pluck_plink(rng), ev_s("slug_pluck"), gain=0.84)
    add_event(bus, synth_bullet_swallow_gulp(rng), ev_s("slug_swallow"), gain=0.92)
    add_event(bus, synth_internal_belly_blast(rng), ev_s("belly_blast"), gain=1.00)
    add_event(bus, synth_mouth_smoke_puff(rng), ev_s("smoke_puff"), gain=0.84)
    add_event(bus, synth_confused_smile_sting(rng), ev_s("confused_smile"), gain=0.74)

    # Safety 26 Hz high-pass rumble guard + clean peak ceiling (0.88) + 12ms clickless micro-edges
    bus = butter_sos(bus, "high", 26.0, order=2)
    peak = float(np.max(np.abs(bus)))
    if peak > 0.88:
        bus *= 0.88 / peak
    edge = int(round(0.012 * SR))
    bus[:edge] *= np.linspace(0.0, 1.0, edge, dtype=np.float32)[:, None]
    bus[-edge:] *= np.linspace(1.0, 0.0, edge, dtype=np.float32)[:, None]

    write_wav_pcm16(target, bus, sr=SR)
    print(
        f"[SFX] Wrote {target} ({TOTAL_SAMPLES} samples, {DURATION_S:.3f}s @ {SR}Hz, "
        f"peak={float(np.max(np.abs(bus))):.3f})"
    )
    return target


build_sfx = build_sfx_stem


def main() -> int:
    build_sfx_stem()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
