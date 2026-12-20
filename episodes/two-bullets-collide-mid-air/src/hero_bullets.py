"""hero_bullets.py — Real 9mm FMJ Bullets (Recessed Base), Sharp Mach Cones & Two-Shell Coaxial Crush (<= 315 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import collide_contract as C  # noqa: E402
import hero_crush as HC  # noqa: E402
import hero_fused_lump as HFL  # noqa: E402
import studio_animation as SA  # noqa: E402


def _fmj_ogive_radius(u: float) -> float:
    """Smooth 9x19mm Parabellum FMJ radial profile (u=0 tail -> u=1 copper nose tip)."""
    u = C.clamp(u, 0.0, 1.0)
    R = C.BULLET_RADIUS
    if u <= 0.44:
        return R * (0.97 + 0.03 * C.smoothstep(0.0, 0.08, u))
    t = (u - 0.44) / 0.56
    return max(0.00035, R * ((1.0 - (t ** 1.75)) ** 0.54))


def _finish(name: str, bm: Any, mats: tuple[Any, ...], col: Any, parent: Any, no_shadow: bool = False) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    if no_shadow:
        obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def _build_lathed_9mm_mesh(name: str, mats: tuple[Any, Any], sign_x: float) -> Any:
    """72-segment CNC-lathed 9x19mm FMJ: 100% copper jacket to nose tip + recessed crimped dark lead base."""
    bm, n_seg, L, R = bmesh.new(), 72, C.BULLET_LEN, C.BULLET_RADIUS
    # Base recessed 1.3mm inward inside rolled copper jacket rim crimp; copper runs ALL THE WAY to nose!
    profile = (
        (-L + 0.0013, 0.0004), (-L + 0.0013, R * 0.48), (-L + 0.0012, R * 0.78),
        (-L, R * 0.82), (-L, R * 0.94), (-L * 0.96, R * 0.99),
        (-L * 0.86, R), (-L * 0.72, R), (-L * 0.56, R), (-L * 0.44, R * 0.99),
        (-L * 0.34, R * 0.93), (-L * 0.24, R * 0.81), (-L * 0.16, R * 0.65),
        (-L * 0.09, R * 0.46), (-L * 0.04, R * 0.27), (-L * 0.014, R * 0.12), (0.0, 0.0004),
    )
    rings = [
        [bm.verts.new((xv * sign_x, math.cos(2.0 * math.pi * s / n_seg) * rad, math.sin(2.0 * math.pi * s / n_seg) * rad)) for s in range(n_seg)]
        for xv, rad in profile
    ]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            verts_f = (r0[s], r0[sn], r1[sn], r1[s]) if sign_x > 0 else (r0[sn], r0[s], r1[s], r1[sn])
            f = bm.faces.new(verts_f)
            # Only recessed inner base disc (indices 0..2) is dark scorched lead; ALL ogive & nose = copper!
            f.material_index = 1 if i < 2 else 0
            f.smooth = (i >= 2)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mats[0])
    mesh.materials.append(mats[1])
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def _load_real_9mm_bullet(name: str, sign_x: float, col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Extract real fired 9mm FMJ projectile from GLB: copper all the way to nose + recessed crimped scorched base."""
    glb = _EP_ASSETS / C.ASSET_IDS["bullet_glb"]
    if glb.is_file():
        pre = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb))
        added = [o for o in bpy.data.objects if o not in pre]
        src = next((o for o in added if o.type == "MESH" and "bullet" in o.name.lower()), None)
        if src is not None:
            bm = bmesh.new()
            bm.from_mesh(src.data)
            pts = [src.matrix_world @ v.co for v in bm.verts]
            z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
            rmax = max(math.hypot(p.x, p.y) for p in pts) or 0.0045
            sx, sr = C.BULLET_LEN / max(1e-5, z1 - z0), C.BULLET_RADIUS / rmax
            for v in bm.verts:
                p = src.matrix_world @ v.co
                xv = ((p.z - z1) * sx) * sign_x
                yv, zv = p.x * sr * sign_x, p.y * sr
                base_u = (xv * sign_x + C.BULLET_LEN) / max(1e-6, C.BULLET_LEN)
                # Recess inner lead core base 1.3mm inside rolled copper jacket crimp rim
                if base_u < 0.045 and math.hypot(yv, zv) < 0.78 * C.BULLET_RADIUS:
                    xv += 0.0013 * sign_x
                v.co = Vector((xv, yv, zv))
            for f in bm.faces:
                c = f.calc_center_median()
                base_u = (c.x * sign_x + C.BULLET_LEN) / max(1e-6, C.BULLET_LEN)
                f.material_index = 1 if (base_u < 0.065 and math.hypot(c.y, c.z) < 0.80 * C.BULLET_RADIUS) else 0
                f.smooth = (f.material_index == 0)
            obj = _finish(name, bm, (mats["copper_fmj"], mats["lead_base"]), col, parent)
            sub = obj.modifiers.new("SmoothSubdiv", "SUBSURF")
            sub.levels, sub.render_levels = 1, 1
            for o in added:
                if o.name in bpy.data.objects:
                    bpy.data.objects.remove(o, do_unlink=True)
            return obj
        for o in added:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
    mesh = _build_lathed_9mm_mesh(f"{name}_Mesh", (mats["copper_fmj"], mats["lead_base"]), sign_x)
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_mach_cone(name: str, sign_x: float, mat: Any, col: Any, parent: Any) -> Any:
    """Sharp supersonic Mach shock cone attached right at bullet nose tip (+0.001*sign_x, ~31.4 deg angle)."""
    bm, n_seg, n_rings = bmesh.new(), 56, 18
    rings = []
    for ir in range(n_rings + 1):
        t = ir / float(n_rings)
        xv = sign_x * (0.0010 - 0.105 * t)
        rad = 0.0004 + 0.064 * (t ** 0.90)  # atan(0.064 / 0.105) = 31.4 deg authentic Mach cone!
        rings.append([bm.verts.new((xv, math.cos(2.0 * math.pi * s / n_seg) * rad, math.sin(2.0 * math.pi * s / n_seg) * rad)) for s in range(n_seg)])
    for ir in range(n_rings):
        r0, r1 = rings[ir], rings[ir + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            verts_f = (r0[s], r0[sn], r1[sn], r1[s]) if sign_x > 0 else (r0[sn], r0[s], r1[s], r1[sn])
            bm.faces.new(verts_f).smooth = True
    return _finish(name, bm, (mat,), col, parent, no_shadow=True)


def build_hero_bullets(col: Any, mats: dict[str, Any], roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble twin flying 9mm FMJ bullets + sharp Mach cones, two-shell coaxial crush & museum fused lump."""
    b_l = _load_real_9mm_bullet("Hero_Bullet_Left", +1.0, col, mats, roots["bullet_l"])
    b_r = _load_real_9mm_bullet("Hero_Bullet_Right", -1.0, col, mats, roots["bullet_r"])
    mc_l = _build_mach_cone("VFX_Mach_Cone_Left", +1.0, mats["mach_cone_l"], col, roots["bullet_l"])
    mc_r = _build_mach_cone("VFX_Mach_Cone_Right", -1.0, mats["mach_cone_r"], col, roots["bullet_r"])

    f_imp = int(C.EV["impact_slam"])
    for obj in (b_l, b_r, mc_l, mc_r):
        SA.keyframe_visibility(obj, [(1, f_imp - 1)], total_frames=C.TOTAL_FRAMES)

    for fi in range(1, f_imp + 1, 2):
        bp = C.bullet_pair_poses(float(fi))
        roots["bullet_l"].location = (bp["left_nose_x"], 0.0, C.COLLISION_AXIS_Z)
        roots["bullet_r"].location = (bp["right_nose_x"], 0.0, C.COLLISION_AXIS_Z)
        roots["bullet_l"].keyframe_insert("location", frame=fi)
        roots["bullet_r"].keyframe_insert("location", frame=fi)
        b_l.rotation_euler, b_r.rotation_euler = (bp["spin_l"], 0.0, 0.0), (bp["spin_r"], 0.0, 0.0)
        b_l.keyframe_insert("rotation_euler", frame=fi)
        b_r.keyframe_insert("rotation_euler", frame=fi)

    # Two-shell coaxial crushing twin bullets (crimped rear base, thin torn copper petals, ZERO nose gap at f=224!)
    crush_objs: list[Any] = []
    f_cut_end = int(C.EV["cutaway_close_end"])
    crush_frames = sorted(set(list(range(f_imp, f_imp + 14, 2)) + list(range(f_imp, f_cut_end + 1, 4)) + [f_cut_end]))
    specs = (
        ("Left", +1.0, 0.38, (0.68, 1.38, 0.62, 1.26, 0.86)),
        ("Right", -1.0, 1.92, (0.76, 1.42, 0.66, 1.22, 0.80)),
    )
    for side, sign_x, phase, weights in specs:
        j_obj, j_sks = HC.build_crush_copper_jacket(
            f"Hero_Crush_Jacket_{side}", sign_x, phase, weights, mats["crush_copper"], col, roots["crush"],
        )
        l_obj, l_sks = HC.build_crush_lead_core(
            f"Hero_Crush_Lead_{side}", sign_x, phase, mats["crush_lead"], mats["crush_lead_base"], col, roots["crush"],
        )
        for cobj, (sk_n, sk_p, sk_m) in ((j_obj, j_sks), (l_obj, l_sks)):
            SA.keyframe_visibility(cobj, [(f_imp, f_cut_end - 3)], total_frames=C.TOTAL_FRAMES)
            for fi in crush_frames:
                cf = C.crush_factors(float(fi))
                cobj.location = (-sign_x * cf["gap_half"], 0.0, 0.0)
                cobj.keyframe_insert("location", frame=fi)
                sk_n.value, sk_p.value, sk_m.value = cf["w_nose"], cf["w_peel"], cf["w_mush"]
                sk_n.keyframe_insert("value", frame=fi)
                sk_p.keyframe_insert("value", frame=fi)
                sk_m.keyframe_insert("value", frame=fi)
            crush_objs.append(cobj)

    # Sculpted hammered dark-lead museum pancake + rolled copper cuffs dropping straight onto brushed-steel tray!
    lump_lead, lump_cuffs = HFL.build_sculpted_fused_lump(col, mats, roots["lump"])
    f_lump0 = f_cut_end - 4
    for obj in (lump_lead, lump_cuffs):
        SA.keyframe_visibility(obj, [(f_lump0, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for fi in range(f_lump0, C.TOTAL_FRAMES + 1, 2):
        lp = C.fused_lump_pose(float(fi))
        roots["lump"].location, roots["lump"].rotation_euler = lp["pos"], lp["rot"]
        roots["lump"].keyframe_insert("location", frame=fi)
        roots["lump"].keyframe_insert("rotation_euler", frame=fi)
    lp_end = C.fused_lump_pose(float(C.TOTAL_FRAMES))
    roots["lump"].location, roots["lump"].rotation_euler = lp_end["pos"], lp_end["rot"]
    roots["lump"].keyframe_insert("location", frame=C.TOTAL_FRAMES)
    roots["lump"].keyframe_insert("rotation_euler", frame=C.TOTAL_FRAMES)

    return {
        "bullet_l": b_l, "bullet_r": b_r, "mach_l": mc_l, "mach_r": mc_r,
        "crush_objs": crush_objs, "lump": lump_lead, "lump_cuffs": lump_cuffs,
    }
