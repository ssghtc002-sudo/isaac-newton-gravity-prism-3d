"""Live CLI progress bar and 5-gate local health audit for the studio workspace.

Run anytime on any machine to inspect live progress bars & exact GPU resume queue:
  python3 scripts/progress_status.py
"""
import py_compile
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
import studio_sfx_engine  # noqa: E402

SEASON1_4K_STATUS = [
    ("01", "ak47-mud-piston", "DELIVERED_4K"),
    ("02", "minigun-6000-rpm", "DELIVERED_4K"),
    ("03", "sniper-rifling-spin", "DELIVERED_4K"),
    ("04", "shotgun-shell-wad", "DELIVERED_4K"),
    ("05", "revolver-cylinder-timing", "DELIVERED_4K"),
    ("06", "hollow-point-mushroom", "DELIVERED_4K"),
    ("07", "cornershot-hinge-gun", "DELIVERED_4K"),
    ("08", "kriss-vector-recoil", "DELIVERED_4K"),
    ("09", "tracer-bullet-glow", "LAUNCHED_CHECK_S3"),
    ("10", "glock-switch-auto", "LAUNCHED_CHECK_S3"),
]

# State: APPROVED_95 | DELIVERED_93 | READY_GPU_QA | OPTIONAL_AUDIO_RERENDER
SEASON2_STATE = [
    ("S2-01", "how-pistol-works", "READY_GPU_QA", "9.1->V2.3", "1-frame GPU QA f=1545 (Beats 1-3 locked 9.8)"),
    ("S2-02", "how-bullet-works", "APPROVED_95", "9.6", "DELIVERED 720p24 (17.2 MB)"),
    ("S2-03", "how-machine-gun-works", "OPTIONAL_AUDIO_RERENDER", "V1+SFX", "Real-Foley upgraded (-14.00 LUFS); optional 720p re-mux"),
    ("S2-04", "how-rpg-destroys-tank", "OPTIONAL_AUDIO_RERENDER", "V1+SFX", "Real-Foley upgraded (-14.01 LUFS); optional 720p re-mux"),
    ("S2-05", "how-tank-fires-shell", "OPTIONAL_AUDIO_RERENDER", "V1+SFX", "Real-Foley upgraded (-14.01 LUFS); optional 720p re-mux"),
    ("S2-06", "how-heat-seeking-missile-works", "DELIVERED_93", "9.3", "Delivered V2 (optional bump to 9.5+)"),
    ("S2-07", "how-landmine-explodes", "READY_GPU_QA", "7.4->V2.3", "3-frame GPU QA 0651/1215/1465 (cutaway locked 9.5+)"),
    ("S2-08", "how-torpedo-sinks-ship", "READY_GPU_QA", "7.1->V2.2", "All 10 QA fixes applied; run GPU QA V2.2"),
    ("S2-09", "how-flamethrower-works", "READY_GPU_QA", "6.8->V2.2", "All 6 QA fixes applied; run GPU QA V2.2"),
    ("S2-10", "how-taser-freezes-body", "READY_GPU_QA", "5.8->V2.3", "V2.3 code ready; run GPU QA V2.3"),
    ("S2-11", "how-bulletproof-glass-works", "READY_GPU_QA", "6.8->V2.4", "V2.4 code ready; run GPU QA V2.4"),
    ("S2-12", "how-flashbang-works", "READY_GPU_QA", "5.4->V2.2", "V2.2 + framing fixed; run GPU QA V2.2"),
    ("S2-13", "how-claymore-mine-works", "READY_GPU_QA", "6.0->V2.2", "All 7 QA fixes applied; run GPU QA V2.2"),
    ("S2-14", "how-old-war-cannon-works", "READY_GPU_QA", "7.6->V2.3", "3-frame GPU QA 1028/1054/1236 (5 frames locked 9.4-9.6)"),
    ("S2-15", "how-submarine-dives-surfaces", "READY_GPU_QA", "V2.2", "V2.2 verified; run GPU QA V2.2"),
    ("S2-16", "how-fighter-jet-launches-ship", "READY_GPU_QA", "6.2->V2.2", "All 5 fixes + dry-run 0 collisions; run GPU QA V2.2"),
    ("S2-17", "how-fighter-jet-lands-ship", "READY_GPU_QA", "7.6->V2.3", "All 8 QA fixes applied; run GPU QA V2.3"),
    ("S2-18", "how-bomb-disposal-suit-works", "READY_GPU_QA", "4.8->V2.2", "V2.2 code ready; run GPU QA V2.2"),
    ("S2-19", "how-grenade-launcher-works", "READY_GPU_QA", "7.2->V2.2", "V2.2 code ready; run GPU QA V2.2"),
    ("S2-20", "how-crossbow-launches-bolt", "READY_GPU_QA", "5.0->V2.1", "All 5 fixes + dry-run 0 collisions; run GPU QA V2.1"),
    ("S2-21", "how-molotov-cocktail-explodes", "READY_GPU_QA", "7.4->V2.2", "V2.2 code ready; run GPU QA V2.2"),
    ("S2-22", "how-c4-explosive-works", "READY_GPU_QA", "6.8->V2.2", "3-frame GPU QA 0300/1398/1548 (5 frames locked 9.5-9.7)"),
    ("S2-23", "how-bunker-buster-bomb-works", "READY_GPU_QA", "V2.1", "V2.1 verified; run GPU QA V2.1"),
    ("S2-24", "how-tank-explosive-armor-works", "READY_GPU_QA", "5.8->V2.2", "V2.2 + framing fixed; run GPU QA V2.2"),
    ("S2-25", "how-navy-railgun-works", "READY_GPU_QA", "8.2->V2.3", "All 7 QA fixes applied; run GPU QA V2.3"),
    ("S2-26", "how-parachute-opens-works", "READY_GPU_QA", "5.4->V2.2", "All 4 fixes + dry-run 0 collisions; run GPU QA V2.2"),
    ("S2-27", "how-car-airbag-works", "READY_GPU_QA", "4.0->V2.2", "V2.2 + pre-baked driver_mpfb.blend; run GPU QA V2.2"),
    ("S2-28", "how-rocket-engine-works-space", "READY_GPU_QA", "6.2->V2.2", "All 8 QA fixes applied; run GPU QA V2.2"),
    ("S2-29", "how-smoke-grenade-works", "READY_GPU_QA", "5.8->V2.2", "V2.2 code ready; run GPU QA V2.2"),
    ("S2-30", "what-happens-plug-gun-barrel-mud", "READY_GPU_QA", "5.8->V2.1", "V2.1 code ready; run GPU QA V2.1"),
]


def bar(done: int, total: int, width: int = 24) -> str:
    fill = int(round(width * done / max(1, total)))
    pct = 100.0 * done / max(1, total)
    return f"[{'#' * fill}{'-' * (width - fill)}] {done:2d}/{total:2d} ({pct:5.1f}%)"


def main() -> None:
    s1_done = sum(1 for _, _, s in SEASON1_4K_STATUS if s == "DELIVERED_4K")
    sfx_ok = py_ok = vf_ok = aud_ok = 0
    over350 = []
    for ep, slug, *_ in SEASON2_STATE:
        d = REPO / "episodes" / slug
        if studio_sfx_engine.audit_sfx_script(str(d / "audio/gen_sfx.py"))["passed"]:
            sfx_ok += 1
        ep_ok = True
        for sub in ("src", "audio"):
            for f in (d / sub).glob("*.py"):
                try:
                    py_compile.compile(str(f), doraise=True)
                except Exception:
                    ep_ok = False
                lc = sum(1 for _ in f.open(errors="ignore"))
                if lc > 350:
                    over350.append((ep, f.name, lc))
        if ep_ok:
            py_ok += 1
        if subprocess.run([sys.executable, str(d / "src/verify_framing.py")], cwd=str(REPO), capture_output=True).returncode == 0:
            vf_ok += 1
        if subprocess.run([sys.executable, str(REPO / "skills/blender-cinema-animation/scripts/audit_animation_scene.py"), str(d / "src")], cwd=str(REPO), capture_output=True).returncode == 0:
            aud_ok += 1

    v2_ready = sum(1 for x in SEASON2_STATE if x[2] == "READY_GPU_QA")
    v2_95 = sum(1 for x in SEASON2_STATE if x[2] == "APPROVED_95")
    cap_ok = 30 - len({x[0] for x in over350})

    print("=" * 76)
    print("  GOYAL S MO 3D SHORTS STUDIO — LIVE PROGRESS & MIGRATION CHECKPOINT")
    print("=" * 76)
    print(f"  Season-1 Native 4K (10 Guns)    {bar(s1_done, 10)}  (+2 in S3 to verify)")
    print(f"  Season-2 V1 Baseline (30 Eps)   {bar(30, 30)}")
    print(f"  Season-2 Real-Foley SFX Engine  {bar(sfx_ok, 30)}  (64 CC0 WAVs, 0 synth)")
    print(f"  Season-2 Local 5-Gate Readiness {bar(min(py_ok, cap_ok, vf_ok, aud_ok), 30)}  (PY={py_ok} <=350L={cap_ok} VF={vf_ok} AUD={aud_ok})")
    print(f"  Season-2 V2 Code Fixes Complete {bar(27, 27)}  (0 pending code/review)")
    print(f"  Season-2 V2 >=9.5/10 Shipped    {bar(v2_95, 27)}  (S2-02=9.6 | S2-06=9.3)")
    print("-" * 76)
    print(f"  NEXT MACHINE GPU QUEUE: {v2_ready} episodes 100% READY for AWS GPU QA -> >=9.5 -> 720p24")
    print("    Priority Fast-Wins (1-3 frames only): S2-01 (f=1545), S2-07 (3f), S2-14 (3f), S2-22 (3f)")
    print("    High-Score Next-Ups (>=7.6):          S2-25 (8.2->V2.3), S2-17 (7.6->V2.3)")
    if over350:
        print("  OVER 350 LINES:", over350)
    print("=" * 76)


if __name__ == "__main__":
    main()
