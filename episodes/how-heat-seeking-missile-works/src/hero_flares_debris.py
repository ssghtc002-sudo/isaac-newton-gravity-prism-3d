"""hero_flares_debris.py — Multi-Shell Blinding MTV Decoy Flares & Molten-Rim Shattered QF-16 Tail Debris (<= 195 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cinema_camera as CAM  # noqa: E402
import missile_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

_SENSOR_H_MM = 36.0
_SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))


def _link_bm(
    name: str, bm: Any, col: Any, parent: Any | None, mats: list[Any], shadow: bool = False, smooth: bool | None = True
) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            mesh.materials.append(m)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth is not None:
        for p in mesh.polygons:
            p.use_smooth = smooth
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    obj.visible_shadow = shadow
    col.objects.link(obj)
    return obj


def _build_curved_smoke_mesh(side: float, seed: int) -> Any:
    """Billowing organic undulating smoke trail arching aft/upward from each MTV flare core."""
    bm = bmesh.new()
    segs, rings = 16, 22
    r_verts: list[list[Any]] = []
    for ri in range(rings):
        u = ri / float(rings - 1)
        cx = 2.85 * u
        cy = -side * 0.48 * (u ** 1.25) + 0.18 * math.sin(u * 5.2 + seed * 1.1) * (0.25 + 0.75 * u)
        cz = 1.72 * (u ** 1.22) + 0.12 * math.cos(u * 4.4 + seed * 0.8) * u
        billow = 1.0 + 0.24 * math.sin(u * 13.0 + seed * 1.7) * math.sin(math.pi * u)
        rad = (0.058 + 0.27 * (u ** 0.82)) * billow
        r_verts.append([
            bm.verts.new((cx, cy + rad * math.cos(2.0 * math.pi * s / segs), cz + rad * math.sin(2.0 * math.pi * s / segs)))
            for s in range(segs)
        ])
    for ri in range(rings - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r_verts[ri][s], r_verts[ri + 1][s], r_verts[ri + 1][sn], r_verts[ri][sn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _rej_visible_windows(fid: int, tag_f: int, rej_end: int) -> list[tuple[int, int]]:
    """Compute frame spans where the flare's crimson [X] box stays strictly unclipped (NDC Y >= -0.82)."""
    wins: list[tuple[int, int]] = []
    start: int | None = None
    for fi in range(tag_f, rej_end + 1):
        fl = C.flare_poses(float(fi))[fid]
        if not fl["visible"]:
            ok = False
        else:
            p = CAM.effective_camera_pose_at(float(fi))
            loc = fl["loc"]
            nx, ny, nd = QA.project_world_to_ndc(loc, p["loc"], p["tgt"], p["lens"], p["roll_deg"], _SENSOR_H_MM, _SENSOR_W_MM)
            _, ny_bot, _ = QA.project_world_to_ndc(
                (loc[0], loc[1], loc[2] - 0.42), p["loc"], p["tgt"], p["lens"], p["roll_deg"], _SENSOR_H_MM, _SENSOR_W_MM
            )
            ok = (nd > 0.5) and (abs(nx) <= 0.88) and (ny_bot >= -0.82) and (ny <= 0.88)
        if ok and start is None:
            start = fi
        elif not ok and start is not None:
            wins.append((start, fi - 1))
            start = None
    if start is not None:
        wins.append((start, rej_end))
    return wins


def build_8_decoy_flares(col: Any, mats: dict[str, Any]) -> list[dict[str, Any]]:
    """8 smooth blinding MTV flares (incandescent core + smooth halo + magnesium flecks + LWIR smoke + unclipped X)."""
    pop_frames = (C.EV["flare_pop_1"], C.EV["flare_pop_2"] + 4, C.EV["flare_pop_3"] + 8, C.EV["flare_pop_4"] + 12,
                  1158, 1192, 1224, 1252)
    flares: list[dict[str, Any]] = []
    for fid, f0 in enumerate(pop_frames):
        f1 = min(1428, f0 + 300)
        side = -1.0 if fid % 2 == 0 else 1.0

        bm_c = bmesh.new()
        bmesh.ops.create_icosphere(bm_c, subdivisions=4, radius=0.112)
        core = _link_bm(f"Decoy_Flare_Core_{fid:02d}", bm_c, col, None, [mats["decoy_flare"]], shadow=False)

        # Smooth subdiv=4 optical halo sphere (ZERO low-freq vertex lumpiness / popcorn blobs!)
        bm_o = bmesh.new()
        bmesh.ops.create_icosphere(bm_o, subdivisions=4, radius=0.32)
        corona = _link_bm(f"Decoy_Flare_Corona_{fid:02d}", bm_o, col, core, [mats["decoy_flare_corona"]], shadow=False)

        # Tiny incandescent magnesium spark flecks radiating around each MTV decoy flare
        bm_sp = bmesh.new()
        for k in range(14):
            a = k * 2.399963 + fid * 0.9
            el = -0.65 + 1.30 * ((k * 0.618 + fid * 0.17) % 1.0)
            rr = 0.17 + 0.25 * ((k * 0.381 + fid * 0.29) % 1.0)
            pos = Vector((rr * math.cos(el) * math.cos(a), rr * math.cos(el) * math.sin(a), rr * math.sin(el)))
            r_fl = 0.0085 + 0.0075 * ((k * 0.53) % 1.0)
            bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=r_fl, matrix=Matrix.Translation(pos))
        flecks = _link_bm(f"Decoy_Flare_Sparks_{fid:02d}", bm_sp, col, core, [mats["decoy_flare"]], shadow=False)

        smoke = _link_bm(f"Decoy_Flare_Smoke_{fid:02d}", _build_curved_smoke_mesh(side, fid), col, core, [mats["flare_smoke"]], shadow=False)

        bm_r = bmesh.new()
        s, t = 0.34, 0.020
        for a, b, dx, dy in ((0, s, s * 2, t), (0, -s, s * 2, t), (s, 0, t, s * 2), (-s, 0, t, s * 2)):
            bmesh.ops.create_cube(bm_r, size=1.0, matrix=Matrix.Translation((a, b, 0.0)) @ Matrix.Diagonal((dx, dy, t, 1.0)))
        for ang in (45.0, -45.0):
            bmesh.ops.create_cube(bm_r, size=1.0, matrix=Matrix.Rotation(math.radians(ang), 4, "Z") @ Matrix.Diagonal((s * 2.55, t, t, 1.0)))
        rej = _link_bm(f"Decoy_Reject_Box_{fid:02d}", bm_r, col, None, [mats["decoy_reject_reticle"]], shadow=False)

        tag_f = max(f0 + 14, C.EV["fake_dots_tagged"] + (fid % 4) * 10)
        kfs = sorted(set(list(range(f0, f1 + 1, 6)) + [f0, f0 + 3, tag_f, tag_f + 4, tag_f + 10, 1080, 1300, f1]))
        prev_e: tuple[float, float, float] | None = None
        for fi in kfs:
            if fi < f0 or fi > f1:
                continue
            fl = C.flare_poses(float(fi))[fid]
            loc = Vector(fl["loc"])
            sc = 0.32 + 0.90 * float(fl["intensity"])
            core.location, core.scale = loc, Vector((sc, sc, sc))
            core.keyframe_insert("location", frame=fi)
            core.keyframe_insert("scale", frame=fi)
            corona.rotation_euler = Euler(((fi - f0) * 0.04, (fi - f0) * 0.03, 0.0), "XYZ")
            corona.keyframe_insert("rotation_euler", frame=fi)
            flecks.rotation_euler = Euler(((fi - f0) * 0.09, -(fi - f0) * 0.07, (fi - f0) * 0.05), "XYZ")
            flecks.keyframe_insert("rotation_euler", frame=fi)

            cp = Vector(CAM.effective_camera_pose_at(float(fi))["loc"])
            eu = (cp - loc).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
            prev_e = SA.unwrap_euler_xyz((eu.x, eu.y, eu.z), prev_e)
            r_sc = 1.0 + 0.58 * (1.0 - C.smoothstep(float(tag_f), float(tag_f + 10), float(fi)))
            rej.location, rej.rotation_euler, rej.scale = loc, Euler(prev_e, "XYZ"), Vector((r_sc, r_sc, r_sc))
            for prop in ("location", "rotation_euler", "scale"):
                rej.keyframe_insert(prop, frame=fi)

        rej_end = min(f1, 1428)
        for obj in (core, corona, flecks, smoke):
            SA.keyframe_visibility(obj, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
        rej_wins = _rej_visible_windows(fid, tag_f, rej_end)
        SA.keyframe_visibility(rej, rej_wins if rej_wins else [(tag_f, tag_f)], total_frames=C.TOTAL_FRAMES)
        flares.append({"core": core, "corona": corona, "flecks": flecks, "smoke": smoke, "reject_box": rej, "f0": f0})
    return flares


def _make_torn_skin_shred(idx: int, rx: float, ry: float, half_thk: float, n_verts: int, bend: float, twist: float) -> Any:
    """Build a twisted, jagged, thin (2-4mm) warped aircraft skin shred with smooth curved sheets & crisp sheared rim."""
    bm = bmesh.new()
    # Irregular 7-11 vertex jagged contour (zero rectangular dominoes or regular hexagons!)
    pts: list[tuple[float, float, float]] = []
    for k in range(n_verts):
        a = k * (2.0 * math.pi / n_verts) + 0.24 * math.sin(idx * 2.9 + k * 2.1)
        jag = 0.42 + 0.72 * (((idx * 0.43 + k * 0.618) % 1.0) ** 0.85)
        if k % 3 == 1:
            jag *= 0.68
        px = rx * jag * math.cos(a)
        py = ry * jag * math.sin(a)
        # 3D aerodynamic buckle + helical twist across torn sheet metal
        pz = bend * (px * px - 0.35 * rx * rx) + twist * px * py + 0.014 * math.sin(a * 3.0 + idx * 1.7) * rx
        pts.append((px, py, pz))
    cx = sum(p[0] for p in pts) / n_verts
    cy = sum(p[1] for p in pts) / n_verts
    cz = bend * (cx * cx - 0.35 * rx * rx) + twist * cx * cy + 0.012 * rx * math.sin(idx * 1.3)

    ct = bm.verts.new((cx, cy, cz + half_thk))
    cb = bm.verts.new((cx, cy, cz - half_thk))
    vt = [bm.verts.new((px, py, pz + half_thk)) for px, py, pz in pts]
    vb = [bm.verts.new((px, py, pz - half_thk)) for px, py, pz in pts]
    for k in range(n_verts):
        j = (k + 1) % n_verts
        ft = bm.faces.new((ct, vt[k], vt[j]))
        fb = bm.faces.new((cb, vb[j], vb[k]))
        ft.material_index = fb.material_index = 0
        ft.smooth = fb.smooth = True
        fr = bm.faces.new((vt[k], vb[k], vb[j], vt[j]))
        fr.material_index = 1
        fr.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_tail_debris(col: Any, mats: dict[str, Any]) -> list[Any]:
    """32 twisted thin (2-4mm) jagged torn QF-16 skin shreds & fine shrapnel splinters with thin molten rims."""
    f0 = int(C.EV["tail_blast"])
    blast_origin = Vector(C.drone_tail_impact_world(float(f0)))
    rim_mat = mats.get("tail_debris_rim", mats["tail_debris"])
    debris: list[Any] = []
    for i in range(32):
        if i == 0:
            # Torn vertical tail skin section (warped jagged 11-vert sheet, 3.6mm thin)
            rx, ry, h_thk, nv, bend, twist = 0.34, 0.20, 0.0018, 11, 1.35, 2.2
            outer_mat = mats["tail_debris"]
        elif i in (1, 2):
            # Ripped horizontal stabilator skin panels (warped jagged 9-vert sheets, 3.2mm thin)
            rx, ry, h_thk, nv, bend, twist = 0.27, 0.14, 0.0016, 9, -1.65 if i == 1 else 1.50, 2.6
            outer_mat = mats["tail_debris"]
        elif i <= 7:
            # Torn aft cowling & nozzle titanium strips (8-9 verts, 2.6mm thin)
            rx = 0.13 + 0.05 * (i % 3)
            ry = 0.055 + 0.025 * ((i * 2) % 3)
            h_thk, nv, bend, twist = 0.0013, 8 + (i % 2), 2.4 * (1 if i % 2 == 0 else -1), 3.4
            outer_mat = mats["tungsten_vane"] if i <= 5 else mats["tail_debris"]
        elif i <= 21:
            # Varied jagged torn gunship-grey aircraft skin shreds (7-10 verts, 2.2-3.0mm thin)
            sc = 0.055 + 0.088 * ((i * 0.618) % 1.0)
            asp = 1.35 + 1.15 * ((i * 0.37) % 1.0)
            rx, ry = sc * asp, sc
            h_thk, nv = 0.0011 + 0.0004 * (i % 3), 7 + (i % 4)
            bend, twist = (2.8 if i % 2 == 0 else -2.5), 3.8 * math.sin(i * 1.7)
            outer_mat = mats["tail_debris"] if (i % 4 != 0) else mats["missile_cut"]
        else:
            # Fine high-velocity torn shrapnel splinters (7 verts, 2.0mm thin)
            rx = 0.042 + 0.040 * ((i * 0.53) % 1.0)
            ry = 0.015 + 0.016 * ((i * 0.71) % 1.0)
            h_thk, nv, bend, twist = 0.0010, 7, 3.2, -4.0
            outer_mat = mats["missile_cut"] if i % 2 == 0 else mats["tail_debris"]

        bm = _make_torn_skin_shred(i, rx, ry, h_thk, nv, bend, twist)
        obj = _link_bm(f"Drone_Tail_Debris_{i:02d}", bm, col, None, [outer_mat, rim_mat], shadow=False, smooth=None)

        if i == 0:
            vx, vy, vz, r0, w = -1.6, 2.3, 6.4, (0.24, 0.20, -0.31), (2.6, -2.9, 2.1)
        elif i in (1, 2):
            s = -1.0 if i == 1 else 1.0
            vx, vy, vz, r0, w = -3.8, s * 2.6, 1.4 - 1.8 * s, (1.8 * s, -1.6, 0.6), (-3.2 * s, 2.8, -2.4)
        elif i <= 7:
            s = -1.0 if i % 2 == 0 else 1.0
            vx, vy, vz, r0, w = -3.0 - 0.4 * (i - 3), s * (2.8 + 0.5 * (i % 3)), 2.2 + s * 1.3, (0.4 * s, 0.7, -0.5), (6.5 * s, -5.2, 4.8)
        else:
            ang, spd = i * 2.399963 + 0.38, 4.4 + 3.2 * ((i * 0.618) % 1.0)
            vx, vy, vz = -2.2 + 2.8 * math.cos(ang), spd * math.sin(ang), 2.0 + 3.2 * math.cos(ang * 1.3)
            r0, w = (0.3 * i, -0.2 * i, 0.5 * i), (6.2 + i * 0.4, -7.0 + i * 0.3, 5.8 - i * 0.3)
        for fi in range(f0, C.TOTAL_FRAMES + 1, 4):
            dt = (fi - f0) / float(C.FPS)
            obj.location = Vector((blast_origin.x + vx * dt, blast_origin.y + vy * dt, blast_origin.z + vz * dt - 4.9 * dt * dt))
            obj.rotation_euler = Euler((r0[0] + w[0] * dt, r0[1] + w[1] * dt, r0[2] + w[2] * dt), "XYZ")
            obj.keyframe_insert("location", frame=fi)
            obj.keyframe_insert("rotation_euler", frame=fi)
        SA.keyframe_visibility(obj, [(f0, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        debris.append(obj)
    return debris
