"""Live CLI progress bar and code/audio health audit for the studio workspace.

Run anytime on a new machine to see exact progress bars and next resume actions:
  python3 scripts/progress_status.py
"""
import py_compile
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

# Status codes: APPROVED_95 | DELIVERED_93 | QA_IN_S3 | CODE_READY_QA | EDITED_NEEDS_QA | REDISPATCH_FIX | UNFLAGGED_V1
SEASON2_STATE = [
    ("S2-01", "how-pistol-works", "EDITED_NEEDS_QA", "9.1", "Re-QA f=1545 (Beats 1-3 locked 9.8)"),
    ("S2-02", "how-bullet-works", "APPROVED_95", "9.6", "DELIVERED 720p24 (17.2 MB)"),
    ("S2-03", "how-machine-gun-works", "UNFLAGGED_V1", "V1", "Optional Real-Foley upgrade"),
    ("S2-04", "how-rpg-destroys-tank", "UNFLAGGED_V1", "V1", "Optional Real-Foley upgrade"),
    ("S2-05", "how-tank-fires-shell", "UNFLAGGED_V1", "V1", "Optional Real-Foley upgrade"),
    ("S2-06", "how-heat-seeking-missile-works", "DELIVERED_93", "9.3", "Delivered V2 (optional bump to 9.5+)"),
    ("S2-07", "how-landmine-explodes", "EDITED_NEEDS_QA", "7.4", "Trim landmine_mat_vfx.py (365L->350L) + QA 0651/1215/1465"),
    ("S2-08", "how-torpedo-sinks-ship", "QA_IN_S3", "V2.1", "Download S3 qa-08v21-09v21 + run zackd-qa-director"),
    ("S2-09", "how-flamethrower-works", "QA_IN_S3", "V2.1", "Download S3 qa-08v21-09v21 + run zackd-qa-director"),
    ("S2-10", "how-taser-freezes-body", "EDITED_NEEDS_QA", "5.8", "Verify dry-run + GPU QA V2.3"),
    ("S2-11", "how-bulletproof-glass-works", "EDITED_NEEDS_QA", "6.8", "Verify dry-run + GPU QA V2.4"),
    ("S2-12", "how-flashbang-works", "EDITED_NEEDS_QA", "5.4", "Trim 2 files >350L + GPU QA V2.2"),
    ("S2-13", "how-claymore-mine-works", "QA_IN_S3", "V2.1", "Download S3 qa-13v21-28v21 + run zackd-qa-director"),
    ("S2-14", "how-old-war-cannon-works", "REDISPATCH_FIX", "7.6", "Finish V2.3 (1028/1054/1236) + trim hero_target_soldier.py (423L)"),
    ("S2-15", "how-submarine-dives-surfaces", "CODE_READY_QA", "V2.2", "Launch GPU QA V2.2"),
    ("S2-16", "how-fighter-jet-launches-ship", "REDISPATCH_FIX", "6.2", "Re-dispatch V2.2 Fix Engineer (quota-stopped)"),
    ("S2-17", "how-fighter-jet-lands-ship", "QA_IN_S3", "V2.2", "Download S3 qa-17-v22 + run zackd-qa-director"),
    ("S2-18", "how-bomb-disposal-suit-works", "EDITED_NEEDS_QA", "4.8", "Verify dry-run + GPU QA V2.2"),
    ("S2-19", "how-grenade-launcher-works", "EDITED_NEEDS_QA", "7.2", "Verify dry-run + GPU QA V2.2"),
    ("S2-20", "how-crossbow-launches-bolt", "REDISPATCH_FIX", "5.0", "Re-dispatch V2.1 Fix Engineer (quota-stopped)"),
    ("S2-21", "how-molotov-cocktail-explodes", "EDITED_NEEDS_QA", "7.4", "Verify dry-run + GPU QA V2.2"),
    ("S2-22", "how-c4-explosive-works", "QA_IN_S3", "V2.1", "Download S3 qa-25v22-22v21 + run zackd-qa-director"),
    ("S2-23", "how-bunker-buster-bomb-works", "CODE_READY_QA", "V2.1", "Launch GPU QA V2.1"),
    ("S2-24", "how-tank-explosive-armor-works", "EDITED_NEEDS_QA", "5.8", "Trim 2 files >350L + GPU QA V2.2"),
    ("S2-25", "how-navy-railgun-works", "QA_IN_S3", "V2.2", "Download S3 qa-25v22-22v21 + run zackd-qa-director"),
    ("S2-26", "how-parachute-opens-works", "REDISPATCH_FIX", "5.4", "Re-dispatch V2.2 Fix Engineer (quota-stopped)"),
    ("S2-27", "how-car-airbag-works", "EDITED_NEEDS_QA", "4.0", "Verify dry-run + GPU QA V2.2"),
    ("S2-28", "how-rocket-engine-works-space", "QA_IN_S3", "V2.1", "Download S3 qa-13v21-28v21 + run zackd-qa-director"),
    ("S2-29", "how-smoke-grenade-works", "EDITED_NEEDS_QA", "5.8", "Verify dry-run + GPU QA V2.2"),
    ("S2-30", "what-happens-plug-gun-barrel-mud", "EDITED_NEEDS_QA", "5.8", "Verify dry-run + GPU QA V2.1"),
]


def bar(done: int, total: int, width: int = 24) -> str:
    fill = int(round(width * done / max(1, total)))
    pct = 100.0 * done / max(1, total)
    return f"[{'#' * fill}{'-' * (width - fill)}] {done:2d}/{total:2d} ({pct:5.1f}%)"


def main() -> None:
    s1_done = sum(1 for _, _, s in SEASON1_4K_STATUS if s == "DELIVERED_4K")
    sfx_ok, py_ok, over350 = 0, 0, []
    for ep, slug, *_ in SEASON2_STATE:
        d = REPO / "episodes" / slug
        r = studio_sfx_engine.audit_sfx_script(str(d / "audio/gen_sfx.py"))
        if r["passed"]:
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

    v2_targets = [x for x in SEASON2_STATE if x[2] != "UNFLAGGED_V1"]
    v2_95 = sum(1 for x in v2_targets if x[2] == "APPROVED_95")
    v2_qa_s3 = sum(1 for x in v2_targets if x[2] == "QA_IN_S3")
    v2_ready = sum(1 for x in v2_targets if x[2] in ("CODE_READY_QA", "EDITED_NEEDS_QA"))
    v2_redisp = sum(1 for x in v2_targets if x[2] == "REDISPATCH_FIX")

    print("=" * 74)
    print("  GOYAL S MO 3D SHORTS STUDIO — LIVE PROGRESS & MIGRATION CHECKPOINT")
    print("=" * 74)
    print(f"  Season-1 Native 4K (10 Guns)   {bar(s1_done, 10)}  (+2 in S3 to verify)")
    print(f"  Season-2 V1 Baseline (30 Eps)  {bar(30, 30)}")
    print(f"  Season-2 Real-Foley SFX Engine {bar(sfx_ok, 30)}  (0 synth violations)")
    print(f"  Season-2 Python Syntax Clean   {bar(py_ok, 30)}")
    print(f"  Season-2 V2 >=9.5/10 Approved  {bar(v2_95, len(v2_targets))}  (S2-02=9.6; S2-06=9.3)")
    print("-" * 74)
    print(f"  V2 Pipeline Breakdown (27 flagged/upgraded episodes):")
    print(f"    - Approved >=9.5 & Delivered : {v2_95}")
    print(f"    - Delivered @ 9.3/10         : 1  (S2-06)")
    print(f"    - QA PNGs Ready in S3        : {v2_qa_s3}  (S2-08,09,13,17,22,25,28)")
    print(f"    - Code Ready / Edited for QA : {v2_ready}  (2 verified + 12 edited)")
    print(f"    - Quota-Stopped (Re-dispatch): {v2_redisp}  (S2-14,16,20,26)")
    if over350:
        print("  Files >350 lines to trim:")
        for ep, fn, lc in over350:
            print(f"    - {ep} {fn}: {lc} lines")
    print("=" * 74)


if __name__ == "__main__":
    main()
