"""hero_hydro_vfx.py — V5 Feathered Mach Bow-Wave, Clamped Causal 5.56/9mm Cavitation & Bold UV Swept Bow-Pressure Ribbons (<= 340 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_hydro_jets  # noqa: E402
import studio_animation as SA  # noqa: E402
import waterjugs_contract as C  # noqa: E402


def _finish(name: str, bm: Any, mat: Any, col: Any, parent: Any) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _add_tube_path(bm: Any, pts: list[Vector], radii: list[float], n_seg: int = 8) -> None:
    v_rings = []
    for k, p in enumerate(pts):
        tang = (pts[min(len(pts) - 1, k + 1)] - pts[max(0, k - 1)]).normalized()
        rot = tang.to_track_quat("Z", "Y").to_matrix()
        r = radii[k]
        v_rings.append([bm.verts.new(p + rot @ Vector((r * math.cos(2 * math.pi * i / n_seg), r * math.sin(2 * math.pi * i / n_seg), 0.0))) for i in range(n_seg)])
    for k in range(len(v_rings) - 1):
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((v_rings[k][i], v_rings[k][ni], v_rings[k + 1][ni], v_rings[k + 1][i])).smooth = True


def _build_mach_bowwave_and_streaks(col: Any, mats: dict[str, Any], root_556: Any, root_9mm: Any) -> list[Any]:
    """Soft feathered Mach bow-wave cone + sunlit slipstream streaks behind both bullets (unchanged on locked Beat 1A!)."""
    objs = []
    bm = bmesh.new()
    n_seg, n_rings = 40, 14
    v_rings = []
    for k in range(n_rings):
        u = k / float(n_rings - 1)
        x, r = -0.002 - u * 0.185, 0.008 + (u ** 0.74) * 0.072
        v_rings.append([bm.verts.new((x, r * math.cos(2 * math.pi * i / n_seg), r * math.sin(2 * math.pi * i / n_seg))) for i in range(n_seg)])
    for k in range(n_rings - 1):
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((v_rings[k][i], v_rings[k][ni], v_rings[k + 1][ni], v_rings[k + 1][i])).smooth = True
    bow = _finish("Hero_VFX_MachBowWave", bm, mats["mach_bowwave"], col, root_556)
    SA.keyframe_visibility(bow, [(1, C.EV["rifle_jug1_hit"] + 5)], total_frames=C.TOTAL_FRAMES)
    objs.append(bow)

    for lbl, parent, f_hide, n_st, length, r_off in (
        ("556", root_556, C.EV["rifle_jug1_hit"], 5, 0.22, 0.022),
        ("9mm", root_9mm, C.EV["pistol_jug1_hit"], 3, 0.14, 0.018),
    ):
        bm_s = bmesh.new()
        for s_i in range(n_st):
            ang = s_i * (2.0 * math.pi / n_st) + 0.4
            ro = r_off * (0.7 + 0.65 * (s_i % 3) / 2.0)
            pts = [Vector((-0.025 - u * length, ro * math.cos(ang) * (1.0 + 0.35 * u), ro * math.sin(ang) * (1.0 + 0.35 * u))) for u in (0.0, 0.25, 0.55, 0.80, 1.0)]
            _add_tube_path(bm_s, pts, [0.0005, 0.0014, 0.0015, 0.0010, 0.0003], n_seg=6)
        st = _finish(f"Hero_VFX_AirStreaks_{lbl}", bm_s, mats["air_streak"], col, parent)
        SA.keyframe_visibility(st, [(1, f_hide)], total_frames=C.TOTAL_FRAMES)
        objs.append(st)
    return objs


def _build_tube_cav(bm: Any, n_seg: int, n_len: int, x_fn: Any, r_fn: Any, cap: bool = False) -> None:
    v_rings = []
    for k in range(n_len):
        u = k / float(n_len - 1)
        lx = x_fn(u)
        v_rings.append([bm.verts.new((lx, r_fn(u, 2.0 * math.pi * i / n_seg) * math.cos(2 * math.pi * i / n_seg), r_fn(u, 2.0 * math.pi * i / n_seg) * math.sin(2 * math.pi * i / n_seg))) for i in range(n_seg)])
    for k in range(n_len - 1):
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((v_rings[k][i], v_rings[k][ni], v_rings[k + 1][ni], v_rings[k + 1][i])).smooth = True
    if cap:
        c0, c1 = bm.verts.new((x_fn(0.0), 0.0, 0.0)), bm.verts.new((x_fn(1.0), 0.0, 0.0))
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((c0, v_rings[0][ni], v_rings[0][i])).smooth = True
            bm.faces.new((c1, v_rings[-1][i], v_rings[-1][ni])).smooth = True


def _build_556_cavitation_pockets(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Clamped J1/J2 (|x|,|y| <= 0.064 at peak, J1 bit-identical f<=350!) + causal behind-nose J3 clearing by f=1035!"""
    objs = []
    for idx, f0, f1, x_ctr, r_max, f_peak, f_mid, sc_mid in (
        (0, C.EV["rifle_jug1_hit"] + 2, 588, C.JUG_XS[0], 0.058, 575, 320, (0.85, 0.72, 0.72)),
        (1, C.EV["rifle_jug2_hit"] + 2, 606, C.JUG_XS[1], 0.050, 586, 490, (0.84, 0.78, 0.78)),
    ):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=22, radius=1.0)
        for v in bm.verts:
            p = v.co
            wob = 1.0 + 0.24 * math.sin(p.x * 9.0 + idx * 1.4) * math.cos(p.y * 8.0 - idx) + 0.14 * math.sin(p.z * 11.0)
            vx, vy, vz = p.x * r_max * 1.24 * wob, p.y * r_max * 0.92 * wob, p.z * r_max * 0.92 * wob
            v.co = Vector((C.clamp(vx, -0.054, 0.054), C.clamp(vy, -0.054, 0.054), vz)) if idx == 1 else Vector((vx, vy, vz))
        for f_bm in bm.faces: f_bm.smooth = True
        obj = _finish(f"Hero_VFX_Cav556_J{idx + 1}", bm, mats["cavitation_bubble"], col, parent)
        obj.location = Vector((x_ctr, 0.0, C.Z_TOP_LINE))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
        if idx == 0:
            obj.shape_key_add(name="Basis", from_mix=False)
            sk_c = obj.shape_key_add(name="ClampWall", from_mix=False)
            for i, v in enumerate(obj.data.vertices):
                sk_c.data[i].co = Vector((C.clamp(v.co.x, -0.054, 0.054), C.clamp(v.co.y, -0.054, 0.054), C.clamp(v.co.z, -0.056, 0.056)))
            for fi, val in ((1, 0.0), (350, 0.0), (420, 1.0), (C.TOTAL_FRAMES, 1.0)):
                sk_c.value = val; sk_c.keyframe_insert("value", frame=fi)
            SA.set_fcurve_interp(obj.data.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")
        keys = [(f0, (0.14, 0.14, 0.14)), (f_mid, sc_mid), (f_peak, (1.16, 1.16, 1.16)), (f1, (0.28, 0.22, 0.22))]
        if idx == 0: keys.insert(2, (490, (1.06, 1.02, 1.02)))
        for fi, sc in sorted(set(keys)):
            obj.scale = sc; obj.keyframe_insert("scale", frame=min(C.TOTAL_FRAMES, fi))
        SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
        objs.append(obj)

        bm_mb = bmesh.new()
        for b_k in range(16):
            th, bx, rr = b_k * 2.3999632 + idx, C.lerp(-0.050, +0.046, b_k / 15.0), 0.012 + 0.032 * ((b_k % 5) / 4.0)
            ctr = Vector((bx, rr * math.cos(th), rr * math.sin(th) + 0.008 * (b_k % 3)))
            for v in bmesh.ops.create_icosphere(bm_mb, subdivisions=1, radius=0.0024 + 0.0032 * ((b_k % 4) / 3.0))["verts"]: v.co += ctr
        for f_bm in bm_mb.faces: f_bm.smooth = True
        mb_obj = _finish(f"Hero_VFX_Top556WakeBub_J{idx + 1}", bm_mb, mats["micro_bubble"], col, parent)
        mb_obj.location = Vector((x_ctr, 0.0, C.Z_TOP_LINE))
        SA.keyframe_visibility(mb_obj, [(f0 + 4, f1)], total_frames=C.TOTAL_FRAMES)
        for fi, sc in ((f0 + 4, 0.15), (f_mid, 0.95), (f_peak, 1.14), (f1, 0.40)):
            mb_obj.scale = (sc, sc, sc); mb_obj.keyframe_insert("scale", frame=min(C.TOTAL_FRAMES, fi))
        SA.set_fcurve_interp(mb_obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
        objs.append(mb_obj)

        rng, bm_v = random.Random(55601 + idx * 71), bmesh.new()
        for _ in range(32):
            th, bx, rr = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(-0.050, 0.050), rng.uniform(0.012, 0.046)
            ctr = Vector((bx, rr * math.cos(th), rr * math.sin(th)))
            for v in bmesh.ops.create_icosphere(bm_v, subdivisions=1, radius=rng.uniform(0.0018, 0.0046))["verts"]: v.co += ctr
        for f_bm in bm_v.faces: f_bm.smooth = True
        v_obj = _finish(f"Hero_VFX_Top556VortexBub_J{idx + 1}", bm_v, mats["micro_bubble"], col, parent)
        v_obj.location = Vector((x_ctr, 0.0, C.Z_TOP_LINE))
        f_v0 = max(410, f0 + 6)
        SA.keyframe_visibility(v_obj, [(f_v0, f1)], total_frames=C.TOTAL_FRAMES)
        for fi, sc in ((f_v0, 0.25), (max(f_v0 + 20, f_mid), 0.96), (f_peak, 1.12), (f1, 0.42)):
            v_obj.scale = (sc, sc, sc); v_obj.keyframe_insert("scale", frame=min(C.TOTAL_FRAMES, fi))
        SA.set_fcurve_interp(v_obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
        objs.append(v_obj)

    # Top Jug #3: CAUSAL unit-length wake anchored at entry wall, ALWAYS behind 5.56 nose & clears by f=1035!
    x_j3_in = C.JUG_XS[2] - 0.5 * C.JUG_W + 0.003
    bm3 = bmesh.new()
    _build_tube_cav(bm3, 32, 18, lambda u: u, lambda u, th: min(0.052, (0.044 * max(0.08, max(0.0, math.sin(math.pi * u)) ** 0.52)) * (1.0 + 0.16 * math.sin(u * 13.0 + th * 3.0) + 0.09 * math.cos(th * 5.0 - u * 9.0))), cap=True)
    cav3 = _finish("Hero_VFX_Cav556_J3", bm3, mats["cavitation_bubble"], col, parent)
    cav3.location = Vector((x_j3_in, 0.0, C.Z_TOP_LINE))
    SA.keyframe_visibility(cav3, [(688, 1055)], total_frames=C.TOTAL_FRAMES)
    for fi, sr in ((688, 0.14), (725, 0.42), (760, 0.64), (835, 0.84), (910, 0.96), (965, 1.04), (996, 1.08)):
        cav3.scale = (max(0.002, min(0.118, (C.rifle_bullet_pose(float(fi))["x"] - 0.0135) - x_j3_in)), sr, sr)
        cav3.keyframe_insert("scale", frame=fi)
    for fi, sc in ((1012, (0.042, 0.56, 0.56)), (1035, (0.016, 0.18, 0.18)), (1055, (0.004, 0.04, 0.04))):
        cav3.scale = sc; cav3.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(cav3, interp="BEZIER", handle_type="AUTO_CLAMPED")
    objs.append(cav3)

    rng3, bm_v3 = random.Random(55603), bmesh.new()
    for _ in range(28):
        th, u_b, rr = rng3.uniform(0.0, 2.0 * math.pi), rng3.uniform(0.08, 0.94), rng3.uniform(0.010, 0.042)
        ctr = Vector((u_b, rr * math.cos(th), rr * math.sin(th)))
        for v in bmesh.ops.create_icosphere(bm_v3, subdivisions=1, radius=rng3.uniform(0.0016, 0.0038))["verts"]: v.co += ctr
    for f_bm in bm_v3.faces: f_bm.smooth = True
    v3_obj = _finish("Hero_VFX_Top556VortexBub_J3", bm_v3, mats["micro_bubble"], col, parent)
    v3_obj.location = Vector((x_j3_in, 0.0, C.Z_TOP_LINE))
    SA.keyframe_visibility(v3_obj, [(695, 1024)], total_frames=C.TOTAL_FRAMES)
    for fi, sr in ((695, 0.18), (760, 0.65), (910, 0.96), (996, 1.04), (1024, 0.18)):
        v3_obj.scale = (max(0.003, min(0.062, (C.rifle_bullet_pose(float(fi))["x"] - 0.015) - x_j3_in)), sr, sr)
        v3_obj.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(v3_obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
    objs.append(v3_obj)
    return objs


def _build_swept_bow_pressure_ribbons(col: Any, mats: dict[str, Any], root_556: Any) -> list[Any]:
    """6 compact ballistic-scale bow-shock ribbons (r_end<=31mm, len<=46mm) causally clamped INSIDE Top Jug #3 water."""
    objs = []
    f0, f1 = C.EV["rifle_jug3_hit"] + 2, C.EV["rifle_shatter"] + 2
    j3_water_in_x = C.JUG_XS[2] - 0.5 * C.JUG_W + 0.006
    specs = (
        (+1.18, 0.0085, 0.0255, -0.002, -0.042, 0.0068), (+1.48, 0.0095, 0.0305, -0.003, -0.046, 0.0082), (+0.82, 0.0085, 0.0265, -0.002, -0.044, 0.0062),
        (-1.18, 0.0085, 0.0255, -0.002, -0.042, 0.0068), (-1.48, 0.0095, 0.0305, -0.003, -0.046, 0.0082), (-0.82, 0.0085, 0.0265, -0.002, -0.044, 0.0062),
    )
    for r_i, (ang_yz, r_start, r_end, x_start, x_end, w_max) in enumerate(specs):
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        n_u, n_w = 20, 6
        dir_y, dir_z = math.cos(ang_yz), math.sin(ang_yz)
        tan_y, tan_z = -dir_z, dir_y
        grid = []
        for iu in range(n_u + 1):
            u = iu / float(n_u)
            x_c, r_c = C.lerp(x_start, x_end, u), C.lerp(r_start, r_end, u ** 0.78) + 0.002 * math.sin(u * math.pi)
            w_c = w_max * (max(0.0, math.sin(math.pi * u)) ** 0.58)
            grid.append([bm.verts.new((x_c - 0.002 * (((iw / n_w) - 0.5) ** 2), r_c * dir_y + ((iw / n_w) - 0.5) * w_c * tan_y * 1.15, r_c * dir_z + ((iw / n_w) - 0.5) * w_c * tan_z * 1.15)) for iw in range(n_w + 1)])
        for iu in range(n_u):
            for iw in range(n_w):
                f_bm = bm.faces.new((grid[iu][iw], grid[iu][iw + 1], grid[iu + 1][iw + 1], grid[iu + 1][iw]))
                f_bm.smooth = True
                for lp, uv in zip(f_bm.loops, ((iu / n_u, iw / n_w), (iu / n_u, (iw + 1) / n_w), ((iu + 1) / n_u, (iw + 1) / n_w), ((iu + 1) / n_u, iw / n_w))):
                    lp[uv_layer].uv = uv
        rib = _finish(f"Hero_VFX_SweptBowRibbon_{r_i}", bm, mats["drag_contour"], col, root_556)
        SA.keyframe_visibility(rib, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
        key_fs = sorted(set(list(range(f0, f1 + 1, 10)) + [760, 910, f1]))
        for fi in key_fs:
            phase = ((fi - f0) * 0.038 + (r_i % 3) * 0.33) % 1.0
            avail_x = max(0.004, (C.rifle_bullet_pose(float(fi))["x"] - 0.005) - j3_water_in_x)
            sx = C.clamp(avail_x / 0.052, 0.08, 1.00)
            sr = C.lerp(0.55, 0.90 + 0.14 * phase, sx)
            rib.location, rib.scale = Vector((-0.001 - phase * 0.004 * sx, 0.0, 0.0)), (sx, sr, sr)
            rib.keyframe_insert("location", frame=fi); rib.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(rib, interp="BEZIER", handle_type="AUTO_CLAMPED")
        objs.append(rib)
    return objs


def _build_9mm_per_jug_cavitation_and_bubbles(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """J1 bit-identical for f=320; J4-J6 causal behind-nose cavitation & J6 collapses cleanly out before f=1410 (ZERO MushroomPocket!)."""
    objs = []
    for idx in range(C.N_JUGS):
        f_in, f_out, x_ctr = C.bottom_jug_pierced_frame(idx) + 2, C.bottom_jug_exit_frame(idx), C.JUG_XS[idx]
        bm = bmesh.new()
        if idx < 3:
            _build_tube_cav(bm, 24, 16, lambda u: C.lerp(-0.064, 0.064, u), lambda u, _t, ii=idx: (0.017 + 0.004 * math.sin(u * 14.0 + ii * 1.4)) * max(0.10, max(0.0, math.sin(math.pi * u)) ** 0.58))
            cav = _finish(f"Hero_VFX_9mmCav_J{idx + 1}", bm, mats["cavitation_9mm"], col, parent)
            cav.location = Vector((x_ctr, 0.0, C.Z_BOT_LINE))
            SA.keyframe_visibility(cav, [(f_in, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
            f_peak = min(C.TOTAL_FRAMES, (f_in + f_out) // 2 + 12)
            for fi, sc in ((f_in, (0.10, 0.24, 0.24)), (f_peak, (1.0, 1.05, 1.05)), (min(C.TOTAL_FRAMES, f_out + 45), (0.94, 0.56, 0.56)), (C.TOTAL_FRAMES, (0.88, 0.36, 0.36))):
                cav.scale = sc; cav.keyframe_insert("scale", frame=min(C.TOTAL_FRAMES, fi))
        else:
            x_in = x_ctr - 0.5 * C.JUG_W + 0.004
            _build_tube_cav(bm, 24, 16, lambda u: u, lambda u, _t, ii=idx: (0.016 + 0.003 * math.sin(u * 12.0 + ii)) * max(0.10, max(0.0, math.sin(math.pi * u)) ** 0.55))
            cav = _finish(f"Hero_VFX_9mmCav_J{idx + 1}", bm, mats["cavitation_9mm"], col, parent)
            cav.location = Vector((x_in, 0.0, C.Z_BOT_LINE))
            SA.keyframe_visibility(cav, [(f_in, 1404 if idx == 5 else C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
            samples = [(1322, 0.25), (1355, 0.78), (1378, 0.64), (1395, 0.20), (1404, 0.02)] if idx == 5 else [(f_in, 0.25), ((f_in + f_out) // 2, 0.96), (f_out, 0.88), (min(C.TOTAL_FRAMES, f_out + 50), 0.50), (C.TOTAL_FRAMES, 0.34)]
            for fi, sr in samples:
                lx = max(0.002, min(0.124, (C.pistol_bullet_pose(float(fi))["x"] - 0.020) - x_in))
                if idx == 5 and fi >= 1395: lx = min(lx, 0.018 if fi == 1395 else 0.004)
                cav.scale = (lx, sr, sr); cav.keyframe_insert("scale", frame=min(C.TOTAL_FRAMES, fi))
        SA.set_fcurve_interp(cav, interp="BEZIER", handle_type="AUTO_CLAMPED")
        objs.append(cav)

        n_bub, rng = (14 if idx == 0 else (18 if idx < 5 else 14)), random.Random(9001 + idx * 53)
        for b_k in range(n_bub):
            bm_b = bmesh.new()
            bmesh.ops.create_icosphere(bm_b, subdivisions=1, radius=rng.uniform(0.0020, 0.0042))
            for f_bm in bm_b.faces: f_bm.smooth = True
            bub = _finish(f"Hero_VFX_9mmBub_J{idx + 1}_{b_k:02d}", bm_b, mats["micro_bubble"], col, parent)
            if idx < 3:
                fb = min(C.TOTAL_FRAMES - 2, f_in + 4 + int((b_k / float(n_bub)) * 96))
                bx = x_ctr + C.lerp(-0.058, +0.056, (b_k + 0.5) / float(n_bub))
            else:
                frac = (b_k + 0.5) / float(n_bub)
                fb = min(C.TOTAL_FRAMES - 2, f_in + 8 + int(frac * max(20, ((f_out - f_in) if idx < 5 else 54) - 10)))
                bx = min(C.pistol_bullet_pose(float(fb))["x"] - 0.024, x_ctr + C.lerp(-0.058, (+0.044 if idx < 5 else -0.014), frac))
            SA.keyframe_visibility(bub, [(fb, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
            by = rng.uniform(-0.015, +0.015)
            for df in (0, 35, 110, 260, 520, 900):
                fi, u = min(C.TOTAL_FRAMES, fb + df), min(1.0, df / 620.0)
                bub.location = Vector((bx + 0.004 * math.sin(u * 7.0 + b_k), by, min(C.Z_BOT_SHELF + 0.194, C.Z_BOT_LINE + u * (0.068 + 0.028 * (b_k % 3)))))
                bub.keyframe_insert("location", frame=fi)
            SA.set_fcurve_interp(bub, interp="BEZIER", handle_type="AUTO_CLAMPED")
            objs.append(bub)
    return objs


def build_hero_hydro_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build hydrodynamic VFX: Mach bow-wave, clamped causal cavitation, bold UV bow ribbons & causal refractive jets."""
    bow = _build_mach_bowwave_and_streaks(col, mats, local_roots["bullet_556"], local_roots["bullet_9mm"])
    cav = _build_556_cavitation_pockets(col, mats, local_roots["vfx"])
    drag = _build_swept_bow_pressure_ribbons(col, mats, local_roots["bullet_556"])
    c9 = _build_9mm_per_jug_cavitation_and_bubbles(col, mats, local_roots["vfx"])
    jets = hero_hydro_jets.build_causal_exit_water_jets(col, mats, local_roots["vfx"])
    return {"bowwave": bow, "cavitation": cav, "drag_contours": drag, "cav9_bubbles": c9, "jets": jets}
