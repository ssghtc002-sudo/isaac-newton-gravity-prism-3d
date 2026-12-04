"""
hero_vessel_trees.py — V4 "Anatomical Atlas" deterministic fractal dermal vessel layout (zero-`bpy`, pure geometry).
Deep horizontal plexus where a red artery and a blue vein INTERTWINE (phase-offset helical sine in Y & Z so they
visibly cross over each other) → 8 alternating arterial / venous fractal trees rising from the plexus (trunk →
4 Murray-law generations, 25–45° branching, quadratic-Bezier curvature + wobble) that fan out into 0.25–0.4 mm
capillary twigs just under the papilla boundary, plus tight hairpin capillary loops on a subset of arterial
terminals. Also emits RBC Follow-Path routes (emerge from / dive behind the cut face so wrap-around is hidden)
and transverse lumen cut-end sites in the gaps between trunks. Shared by `hero_dermal_vessels` (<= 350 lines).
"""
from __future__ import annotations

import math, random
from typing import Any, Callable, Sequence

import tmw_contract as C

CUT_Y, MM = float(C.SKIN_CUT_Y), 0.001
P3 = tuple[float, float, float]          # (x, z, radius_m) anchor in the cut plane
P4 = tuple[float, float, float, float]   # (x, y, z, radius_m) dense local point

# ── Deep plexus (intertwined artery + vein along X) ────────────────────────
PLEX_X0, PLEX_X1, PLEX_STEP = -0.262, 0.262, 0.004
Z_PLEX, PLEX_DZ, PLEX_DY, PLEX_K, PLEX_PH = 0.0150, 0.0034, 0.0025, math.tau / 0.072, 0.40
PLEX_YC = CUT_Y - 0.0006 - PLEX_DY       # rear tube half-embeds in the cut face, front tube stands proud
R_PLEX_ART, R_PLEX_VEN = 1.8 * MM, 2.2 * MM

# ── Fractal trees ──────────────────────────────────────────────────────────
TREE_XS = (-0.236, -0.172, -0.112, -0.056, 0.056, 0.114, 0.174, 0.236)
TREE_KINDS = ("art", "ven", "art", "ven", "art", "ven", "art", "ven")
MAX_GEN, R_MIN, TAPER = 4, 0.25 * MM, 0.88
R_TRUNK = {"art": 1.6 * MM, "ven": 1.8 * MM}
SEG_PTS = (12, 10, 8, 6, 5)
HEIGHT_FRAC = (0.38, 0.34, 0.36, 0.45)          # share of remaining height to the papilla per generation
SEG_MAX_L = (0.062, 0.040, 0.030, 0.024, 0.020)
X_LIMIT = 0.254
ZONE_HALF_X, ZONE_Z0, ZONE_Z1 = 0.032, 0.066, 0.134   # needle / ink cluster keep-clear box (around C.NEEDLE_X)
HAIRPIN_P = 0.32
LUMEN_GAPS = ((1, 2, 0.050), (4, 5, 0.040), (6, 7, 0.034))


def seat_y(r: float, kind: str = "art") -> float:
    """Half-relief seat in front of the cut face; venous trees sit 1 mm further back (no z-fight with arterial)."""
    return CUT_Y - (0.0002 if kind == "ven" else 0.0012) - 0.5 * r


def catmull(anchors: Sequence[P3], sub: int = 7) -> list[P3]:
    """Uniform Catmull-Rom densify (x, z, r)."""
    pts = [anchors[0], *anchors, anchors[-1]]
    out: list[P3] = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for s in range(sub):
            t = s / sub
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in range(3)))  # type: ignore[arg-type]
    out.append(anchors[-1])
    return out


def dense(anchors: Sequence[P3], seed: int, amp: float, kind: str, sub: int = 6) -> list[P4]:
    """Densify + pinned low-frequency wobble, seated at `seat_y(r, kind)`."""
    pts, ph = catmull(anchors, sub), random.Random(seed).uniform(0.0, math.tau)
    n = max(1, len(pts) - 1)
    out: list[P4] = []
    for i, (x, z, r) in enumerate(pts):
        pin = math.sin(math.pi * i / n)
        out.append((x + amp * pin * math.sin(0.7 * i + ph), seat_y(r, kind), z + 0.6 * amp * pin * math.cos(0.5 * i + ph), r))
    return out


def plexus_point(kind: str, x: float) -> P4:
    """Helical intertwine: Z crosses where sin = 0 while Y separation (±PLEX_DY·cos) swaps which tube is in front."""
    a = PLEX_K * x + PLEX_PH
    sgn = 1.0 if kind == "art" else -1.0
    z = Z_PLEX + sgn * PLEX_DZ * math.sin(a) + 0.0007 * math.sin(23.0 * x + 0.8)
    y = PLEX_YC - sgn * PLEX_DY * math.cos(a)
    u = (x - PLEX_X0) / (PLEX_X1 - PLEX_X0)
    r = (R_PLEX_ART * (1.06 - 0.14 * u)) if kind == "art" else (R_PLEX_VEN * (0.92 + 0.14 * (1.0 - u)))   # art flows +X, vein drains −X
    return (x, y, z, r)


def build_plexus() -> dict[str, list[P4]]:
    n = int(round((PLEX_X1 - PLEX_X0) / PLEX_STEP))
    xs = [PLEX_X0 + (PLEX_X1 - PLEX_X0) * i / n for i in range(n + 1)]
    return {"artery": [plexus_point("art", x) for x in xs], "vein": [plexus_point("ven", x) for x in xs]}


def in_needle_zone(x: float, z: float) -> bool:
    return abs(x - C.NEEDLE_X) < ZONE_HALF_X and ZONE_Z0 < z < ZONE_Z1


def _avoid(x: float, z: float) -> float:
    if in_needle_zone(x, z):
        return C.NEEDLE_X + math.copysign(ZONE_HALF_X + 0.001, x - C.NEEDLE_X if abs(x - C.NEEDLE_X) > 1e-6 else 1.0)
    return x


def _segment(rng: random.Random, s: tuple[float, float], e: tuple[float, float], r0: float, r1: float,
             pdir: tuple[float, float], kind: str, n: int, y_from: float | None = None) -> list[P4]:
    """Quadratic Bezier (tangent-continuous with the parent) + pinned wobble; radius tapers r0 → r1."""
    (sx, sz), (ex, ez) = s, e
    L = max(1e-5, math.hypot(ex - sx, ez - sz))
    cx_, cz_ = (ex - sx) / L, (ez - sz) / L
    hx, hz = pdir[0] + cx_, pdir[1] + cz_
    hn = max(1e-6, math.hypot(hx, hz))
    bow = rng.uniform(-0.10, 0.10) * L
    kx, kz = sx + 0.5 * L * hx / hn - cz_ * bow, sz + 0.5 * L * hz / hn + cx_ * bow
    ph, amp = rng.uniform(0.0, math.tau), min(0.0006, 0.018 * L)
    out: list[P4] = []
    for i in range(n + 1):
        t = i / n
        b0, b1, b2 = (1 - t) ** 2, 2 * t * (1 - t), t * t
        pin = math.sin(math.pi * t)
        w = amp * pin * (math.sin(2.3 * math.tau * t + ph) + 0.35 * math.sin(5.1 * math.tau * t - ph))
        x, z = b0 * sx + b1 * kx + b2 * ex - cz_ * w, b0 * sz + b1 * kz + b2 * ez + cx_ * w
        r = r0 + (r1 - r0) * t
        y = seat_y(r, kind)
        if y_from is not None and t < 0.4:
            k = t / 0.4
            y = y_from + (y - y_from) * (k * k * (3 - 2 * k))
        out.append((x, y, z, r))
    return out


def _child_angles(rng: random.Random, ang: float, nk: int, sx: float, sz: float) -> list[float]:
    """25–45° bifurcation spreads, pulled back toward vertical so crowns fan upward; inward branches near the needle straighten."""
    base = 0.55 * ang
    if nk == 2:
        s1, s2 = math.radians(rng.uniform(25.0, 40.0)), math.radians(rng.uniform(25.0, 40.0))
        angs = [base - s1, base + s2] if rng.random() < 0.5 else [base + s2, base - s1]
    else:
        s = math.radians(rng.uniform(28.0, 40.0))
        angs = [base - s, base + math.radians(rng.uniform(-8.0, 8.0)), base + s]
    out = []
    for a in angs:
        a = max(-1.0, min(1.0, a))
        toward = (C.NEEDLE_X - sx) * math.sin(a) > 0.0
        if toward and abs(sx - C.NEEDLE_X) < 0.060 and ZONE_Z0 - 0.03 < sz < ZONE_Z1:
            a *= 0.25
        out.append(a)
    return out


def _grow(rng: random.Random, tree: dict[str, Any], s: tuple[float, float], ang: float, pdir: tuple[float, float],
          r0: float, gen: int, parent: int, ceil_fn: Callable[[float], float], y_from: float | None = None) -> None:
    """Recursive fractal growth; each generation consumes a fraction of the remaining height to the papilla ceiling."""
    kind = tree["kind"]
    sx, sz = s
    dx, dz = math.sin(ang), math.cos(ang)
    hp = gen == MAX_GEN and kind == "art" and rng.random() < HAIRPIN_P
    margin = rng.uniform(0.0065, 0.0095) if hp else (rng.uniform(0.003, 0.008) if gen == MAX_GEN else 0.011)
    remain = max(0.004, ceil_fn(sx) - margin - sz)
    frac = 1.0 if gen == MAX_GEN else HEIGHT_FRAC[gen] * rng.uniform(0.88, 1.12)
    L = min(SEG_MAX_L[gen], max(0.004, remain * frac / max(0.55, dz)))
    ex, ez = sx + L * dx, sz + L * dz
    ceil = ceil_fn(ex) - margin
    if ez > ceil:
        if dz > 1e-3 and (ceil - sz) > 0.3 * L * dz:
            t = (ceil - sz) / dz
            ex, ez = sx + t * dx, ceil
        else:   # crowded under the epidermis → fan out sideways
            ex, ez = sx + L * math.copysign(max(abs(dx), 0.7), dx if abs(dx) > 1e-6 else 1.0), min(ceil, sz + 0.0015)
    ex = max(-X_LIMIT, min(X_LIMIT, _avoid(ex, ez)))
    r1 = max(R_MIN, r0 * TAPER)
    pts = _segment(rng, (sx, sz), (ex, ez), r0, r1, pdir, kind, SEG_PTS[gen], y_from)
    idx = len(tree["segs"])
    tree["segs"].append({"gen": gen, "pts": pts, "children": [], "parent": parent, "hairpin": hp})
    if parent >= 0:
        tree["segs"][parent]["children"].append(idx)
    if gen >= MAX_GEN:
        tree["terms"].append(idx)
        return
    nk = 3 if (gen >= 2 and rng.random() < 0.22) else 2
    ws = sorted((rng.uniform(0.72, 1.0) for _ in range(nk)), reverse=True)
    norm = sum(w ** 3 for w in ws) ** (1.0 / 3.0)   # Murray: r_parent³ = Σ r_child³
    L_ = math.hypot(ex - sx, ez - sz)
    cdir = ((ex - sx) / max(L_, 1e-6), (ez - sz) / max(L_, 1e-6))
    for w, a in zip(ws, _child_angles(rng, ang, nk, ex, ez)):
        _grow(rng, tree, (ex, ez), a, cdir, max(R_MIN, r1 * w / norm), gen + 1, idx, ceil_fn)


def _hairpin(rng: random.Random, seg: dict[str, Any], papilla_fn: Callable[[float, float], float], seed: int) -> dict[str, list[P4]] | None:
    """Tight capillary hairpin loop up into the papilla (arterial limb → apex → venous limb diving into the face)."""
    ex, _, ez, r = seg["pts"][-1]
    sgn, w, lean = rng.choice((-1.0, 1.0)), rng.uniform(0.0022, 0.0032), rng.uniform(-0.0018, 0.0018)
    xa, xd = ex, ex + sgn * w
    xm = 0.5 * (xa + xd)
    zt = papilla_fn(xm, C.NEEDLE_Y) - rng.uniform(0.0022, 0.0038)
    if zt - ez < 0.0035 or in_needle_zone(xm, zt):
        return None
    zm, rc = ez + rng.uniform(0.45, 0.65) * (zt - ez), max(0.26 * MM, 0.92 * r)
    cap_a = dense([(xa, ez, r), (xa + 0.3 * lean, zm, rc), (xa + 0.8 * lean - sgn * 0.0005, zt - 0.0022, 0.95 * rc), (xm + lean, zt, rc)], seed, 0.0003, "art", 5)
    cap_v = dense([(xm + lean, zt, rc), (xd + 0.8 * lean + sgn * 0.0005, zt - 0.0022, 1.05 * rc), (xd + 0.3 * lean, zm, 1.12 * rc),
                   (xd, ez - rng.uniform(0.002, 0.006), 1.2 * rc)], seed + 1, 0.0003, "ven", 5)
    x, y, z, rr = cap_v[-1]
    cap_v[-1] = (x, CUT_Y + 0.0004, z, rr)   # venous limb dives into the tissue (no blunt cap)
    return {"cap_a": cap_a, "cap_v": cap_v}


def build_trees(papilla_fn: Callable[[float, float], float], plexus: dict[str, list[P4]]) -> list[dict[str, Any]]:
    trees: list[dict[str, Any]] = []
    ceil_fn = lambda x: papilla_fn(x, C.NEEDLE_Y)   # noqa: E731
    for i, (x0, kind) in enumerate(zip(TREE_XS, TREE_KINDS)):
        rng = random.Random(51_000 + 97 * i)
        xt = x0 + rng.uniform(-0.005, 0.005)
        px, py, pz, _ = plexus_point(kind, xt)
        tree: dict[str, Any] = {"kind": kind, "x": xt, "segs": [], "terms": [], "hairpins": []}
        lean = math.radians(rng.uniform(-7.0, 7.0))
        if abs(xt - C.NEEDLE_X) < 0.09:
            lean = math.copysign(math.radians(rng.uniform(5.0, 9.0)), xt - C.NEEDLE_X)   # centre trees lean away from the ink
        _grow(rng, tree, (px, pz), lean, (0.0, 1.0), R_TRUNK[kind], 0, -1, ceil_fn, y_from=py)
        if kind == "art":
            for k, ti in enumerate(tree["terms"]):
                if tree["segs"][ti]["hairpin"]:
                    hpn = _hairpin(rng, tree["segs"][ti], papilla_fn, 70_000 + 131 * i + 2 * k)
                    if hpn:
                        tree["hairpins"].append(hpn)
        trees.append(tree)
    return trees


def _hidden(p: P4) -> P4:
    return (p[0], CUT_Y + 0.004, p[2], p[3])


def build_routes(trees: Sequence[dict[str, Any]], plexus: dict[str, list[P4]]) -> list[dict[str, Any]]:
    """2 RBC routes per tree: plexus → trunk → gen-1 branch (arterial) / reverse (venous); ends dive behind the face."""
    routes: list[dict[str, Any]] = []
    for t in trees:
        segs, xt = t["segs"], t["x"]
        for ci in segs[0]["children"][:2]:
            pts = segs[0]["pts"] + segs[ci]["pts"][1:]
            if t["kind"] == "art":
                plex = [p for p in plexus["artery"] if xt - 0.05 <= p[0] < xt - 1e-4]
                pts = plex + pts
            else:
                plex = [p for p in reversed(plexus["vein"]) if xt - 0.05 <= p[0] < xt - 1e-4]
                pts = list(reversed(pts)) + plex
            r_min = min(p[3] for p in pts)
            ride = [(x, y - 0.55 * r, z, r) for x, y, z, r in pts]
            routes.append({"kind": t["kind"], "pts": [_hidden(ride[0]), *ride, _hidden(ride[-1])], "r_min": r_min})
    return routes


def lumen_sites(trees: Sequence[dict[str, Any]]) -> list[tuple[float, float]]:
    """Transverse cut-end ring sites centred in the gaps between neighbouring trunks."""
    return [(0.5 * (trees[a]["x"] + trees[b]["x"]) - 0.0035, z) for a, b, z in LUMEN_GAPS if b < len(trees)]


def build_layout(papilla_fn: Callable[[float, float], float]) -> dict[str, Any]:
    plexus = build_plexus()
    trees = build_trees(papilla_fn, plexus)
    return {"plexus": plexus, "trees": trees, "routes": build_routes(trees, plexus), "lumens": lumen_sites(trees)}


def layout_stats(lay: dict[str, Any]) -> dict[str, int]:
    segs = [s for t in lay["trees"] for s in t["segs"]]
    hp = [h for t in lay["trees"] for h in t["hairpins"]]
    return {"trees": len(lay["trees"]), "art_trees": sum(t["kind"] == "art" for t in lay["trees"]), "segments": len(segs),
            "terminals": sum(len(t["terms"]) for t in lay["trees"]), "hairpins": len(hp), "routes": len(lay["routes"]),
            "points": sum(len(s["pts"]) for s in segs) + sum(len(h["cap_a"]) + len(h["cap_v"]) for h in hp)
            + len(lay["plexus"]["artery"]) + len(lay["plexus"]["vein"]),
            "zone_violations": sum(in_needle_zone(p[0], p[2]) for s in segs for p in s["pts"])}


__all__ = ["build_layout", "build_plexus", "build_trees", "build_routes", "lumen_sites", "layout_stats", "seat_y",
           "dense", "catmull", "in_needle_zone", "TREE_XS", "TREE_KINDS", "MAX_GEN"]
