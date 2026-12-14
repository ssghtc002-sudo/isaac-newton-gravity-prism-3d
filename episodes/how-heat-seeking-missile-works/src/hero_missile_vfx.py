"""hero_missile_vfx.py — Multi-Layer Mach-Diamond Plume, Contrail Ribbon, Cryo Mist & Pulsing Laser Fan (<= 220 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_blast_vfx as BLAST  # noqa: E402
import missile_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _link_bm(name: str, bm: Any, col: Any, parent: Any | None, mats: list[Any]) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            mesh.materials.append(m)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def _make_plume_lathe(length: float, r_noz: float, r_peak: float, r_tip: float, segs: int = 36, rings: int = 28) -> Any:
    """Open-ended nozzle-aligned supersonic exhaust sheath along -X (root tucked 28mm inside throat for 0mm gap)."""
    bm = bmesh.new()
    r_verts: list[list[Any]] = []
    x_root = 0.028
    span = length + x_root
    for ri in range(rings):
        u = ri / float(rings - 1)
        x = x_root - span * (1.0 - u)
        # Flush nozzle exit radius at x=0.0 (u near 0.985), smooth supersonic expansion past the 4 JVC vanes
        exp_t = C.smoothstep(0.0, 0.14, 1.0 - u)
        bell = math.sin(math.pi * min(1.0, (1.0 - u) * 0.95)) * exp_t
        rad = max(r_tip, r_tip + (r_noz - r_tip) * (u ** 0.72) + (r_peak - r_noz) * bell * (0.35 + 0.65 * u))
        r_verts.append([
            bm.verts.new((x, rad * math.cos(2.0 * math.pi * s / segs), rad * math.sin(2.0 * math.pi * s / segs)))
            for s in range(segs)
        ])
    for ri in range(rings - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r_verts[ri][s], r_verts[ri + 1][s], r_verts[ri + 1][sn], r_verts[ri][sn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_mach_diamonds() -> Any:
    """5 slender pointed supersonic Mach-diamond shock nodes strictly inside jet core (r_max<=0.027, h_len=0.095)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs, rings = 28, 13
    centers = (-0.105, -0.295, -0.495, -0.705, -0.925)
    v_dec_list = (1.00, 0.70, 0.45, 0.26, 0.13)
    h_len = 0.095
    for i, xc in enumerate(centers):
        r_max = 0.027 * (1.0 - 0.11 * i)
        v_dec = v_dec_list[i]
        r_verts: list[list[Any]] = []
        for ri in range(rings):
            u = ri / float(rings - 1)
            x = xc + (u * 2.0 - 1.0) * h_len
            # Slender pointed supersonic shock diamond profile (tips nearly kissing along plume centerline)
            cone = max(0.0, 1.0 - abs(2.0 * u - 1.0))
            prof = max(0.0018, cone ** 1.12)
            rad = r_max * prof
            r_verts.append([
                bm.verts.new((x, rad * math.cos(2.0 * math.pi * s / segs), rad * math.sin(2.0 * math.pi * s / segs)))
                for s in range(segs)
            ])
        for ri in range(rings - 1):
            u0, u1 = ri / float(rings - 1), (ri + 1) / float(rings - 1)
            for s in range(segs):
                sn = (s + 1) % segs
                fc = bm.faces.new((r_verts[ri][s], r_verts[ri + 1][s], r_verts[ri + 1][sn], r_verts[ri][sn]))
                for lp, uv in zip(fc.loops, ((u0, v_dec), (u1, v_dec), (u1, v_dec), (u0, v_dec))):
                    lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_expanding_contrail() -> Any:
    """36-ring expanding sinuous supersonic contrail ribbon with UV.X = 0 (behind plume) -> 1 (far aft tail)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs, rings = 24, 36
    r_verts: list[list[Any]] = []
    for ri in range(rings):
        u = ri / float(rings - 1)
        x = -1.35 - 5.20 * u
        swirl_y = 0.14 * math.sin(u * 6.5) * (u ** 1.1)
        swirl_z = 0.10 * math.cos(u * 5.2) * (u ** 1.1)
        billow = 1.0 + 0.16 * math.sin(u * 14.0) * math.sin(math.pi * u)
        rad = (0.046 + 0.34 * (u ** 0.85)) * billow
        r_verts.append([
            bm.verts.new((x, swirl_y + rad * math.cos(2.0 * math.pi * s / segs), swirl_z + rad * math.sin(2.0 * math.pi * s / segs)))
            for s in range(segs)
        ])
    for ri in range(rings - 1):
        u0, u1 = ri / float(rings - 1), (ri + 1) / float(rings - 1)
        for s in range(segs):
            sn = (s + 1) % segs
            fc = bm.faces.new((r_verts[ri][s], r_verts[ri + 1][s], r_verts[ri + 1][sn], r_verts[ri][sn]))
            for lp, uv in zip(fc.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))):
                lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _build_rocket_plume(col: Any, missile_root: Any, mats: dict[str, Any]) -> Any:
    """Nozzle-aligned AgX amber-gold rocket plume + 5 dedicated Mach-diamond shock nodes + subtle contrail."""
    piv = bpy.data.objects.new("AIM9X_Rocket_Plume_Pivot", None)
    piv.parent = missile_root
    piv.location = Vector((C.NOZZLE_EXIT_X, 0.0, 0.0))
    col.objects.link(piv)

    outer = _link_bm("AIM9X_Rocket_Plume_Outer", _make_plume_lathe(1.90, 0.045, 0.060, 0.012, 36, 28),
                     col, piv, [mats["rocket_plume"]])
    core = _link_bm("AIM9X_Rocket_Plume_Core", _make_plume_lathe(1.28, 0.036, 0.044, 0.006, 32, 24),
                    col, piv, [mats["rocket_plume"]])
    diamonds = _link_bm("AIM9X_Mach_Diamonds", _make_mach_diamonds(), col, piv,
                        [mats.get("mach_diamonds", mats["rocket_plume"])])
    trail = _link_bm("AIM9X_Exhaust_Contrail", _make_expanding_contrail(), col, piv,
                     [mats.get("rocket_contrail", mats["flare_smoke"])])

    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=[(1475, 1935)])
    for fi in kfs:
        ff = float(fi)
        vd = C.control_deflections_rad(ff)["vane_deflect_rad"]
        surge = 1.0 + 0.54 * C.smoothstep(1685.0, 1745.0, ff)
        flicker = 1.0 + 0.055 * math.sin(ff * 1.45)
        piv.rotation_euler = Euler((0.0, -0.16 * vd, 0.18 * vd), "XYZ")
        piv.scale = Vector((surge * flicker, 0.96 + 0.14 * (surge - 1.0), 0.96 + 0.14 * (surge - 1.0)))
        piv.keyframe_insert("rotation_euler", frame=fi)
        piv.keyframe_insert("scale", frame=fi)

    for obj in (outer, core, diamonds, trail):
        SA.keyframe_visibility(obj, [(1, C.EV["tail_blast"])], total_frames=C.TOTAL_FRAMES)
    return piv


def _build_cryo_wisps(col: Any, missile_root: Any, mats: dict[str, Any]) -> Any:
    """Delicate curling 77K cold nitrogen ribbon wisps inside open nose cutaway (zero cotton balls)."""
    wisp_root = bpy.data.objects.new("Cryo_Frost_Wisps_Root", None)
    wisp_root.parent = missile_root
    wisp_root.location = Vector((1.330, 0.0, 0.0))
    col.objects.link(wisp_root)

    bm = bmesh.new()
    segs = 10
    for i in range(8):
        a0 = i * (2.0 * math.pi / 8.0) + 0.2
        r_verts: list[list[Any]] = []
        for ri in range(8):
            u = ri / 7.0
            ang = a0 + 0.55 * u
            rx = -0.045 + 0.095 * u + 0.012 * math.sin(i * 1.7)
            rr = 0.025 + 0.012 * math.sin(math.pi * u)
            tube_r = 0.0032 + 0.0045 * math.sin(math.pi * u)
            cy, cz = rr * math.cos(ang), rr * math.sin(ang)
            r_verts.append([
                bm.verts.new((rx + tube_r * math.cos(2 * math.pi * s / segs),
                              cy + tube_r * math.sin(2 * math.pi * s / segs),
                              cz + tube_r * 0.7 * math.cos(2 * math.pi * s / segs)))
                for s in range(segs)
            ])
        for ri in range(7):
            for s in range(segs):
                sn = (s + 1) % segs
                bm.faces.new((r_verts[ri][s], r_verts[ri + 1][s], r_verts[ri + 1][sn], r_verts[ri][sn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    wisps = _link_bm("Cryo_Frost_Vapor_Wisps", bm, col, wisp_root, [mats["cryo_mist"]])

    for fi in range(285, 601, 6):
        ff = float(fi)
        sc = 0.22 + 0.80 * C.cryo_chill_factor(ff)
        wisp_root.scale = Vector((sc, sc, sc))
        wisp_root.rotation_euler = Euler(((ff - 285.0) * 0.026, 0.0, 0.0), "XYZ")
        wisp_root.keyframe_insert("scale", frame=fi)
        wisp_root.keyframe_insert("rotation_euler", frame=fi)
    SA.keyframe_visibility(wisps, [(286, 599)], total_frames=C.TOTAL_FRAMES)
    return wisp_root


def _build_laser_contact_glint(col: Any, drone_root: Any, sun_root: Any, mats: dict[str, Any]) -> Any:
    """Glowing electric-cyan laser-return reflection spot + optical star glint on QF-16 aft fuselage/wing @ f=1892."""
    bpy.context.view_layer.update()
    inv_d = drone_root.matrix_world.inverted()
    probe = Vector((-1.58, -0.52, 0.14))
    best_pt, best_no, best_d = Vector((-1.58, -0.34, 0.12)), Vector((-0.12, -0.88, 0.46)).normalized(), 1e9
    for ch in sun_root.children_recursive:
        if ch.type != "MESH" or "glass" in ch.name.lower():
            continue
        to_ch = ch.matrix_world.inverted() @ drone_root.matrix_world
        ok, loc_l, no_l, _ = ch.closest_point_on_mesh(to_ch @ probe)
        if not ok:
            continue
        p_d = inv_d @ (ch.matrix_world @ loc_l)
        d = (p_d - probe).length
        if d < best_d:
            best_d, best_pt = d, p_d
            n_w = (ch.matrix_world.to_3x3() @ no_l).normalized()
            best_no = (inv_d.to_3x3() @ n_w).normalized()
    if best_no.y > 0.15:
        best_no = -best_no

    glint_root = bpy.data.objects.new("Laser_Return_Glint_Root", None)
    glint_root.parent = drone_root
    glint_root.location = best_pt + best_no * 0.022
    glint_root.rotation_euler = best_no.to_track_quat("Z", "X").to_euler("XYZ")
    col.objects.link(glint_root)

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    # Circular feathered optical return spot + crisp cross-flare glint
    segs = 28
    vc = bm.verts.new((0.0, 0.0, 0.002))
    ring = [bm.verts.new((0.26 * math.cos(2 * math.pi * s / segs), 0.26 * math.sin(2 * math.pi * s / segs), 0.0)) for s in range(segs)]
    for s in range(segs):
        sn = (s + 1) % segs
        fc = bm.faces.new((vc, ring[s], ring[sn]))
        for lp, uv in zip(fc.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0))):
            lp[uv_l].uv = uv
    for ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        rm = Matrix.Rotation(ang, 4, "Z")
        vs = [bm.verts.new(rm @ Vector((x, y, 0.006))) for x, y in ((0.0, -0.012), (0.40, -0.004), (0.40, 0.004), (0.0, 0.012))]
        fc = bm.faces.new(vs)
        for lp, uv in zip(fc.loops, ((0.0, 0.5), (1.0, 0.5), (1.0, 0.5), (0.0, 0.5))):
            lp[uv_l].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    glint = _link_bm("Laser_Return_Contact_Glint", bm, col, glint_root, [mats.get("laser_glint", mats["laser_fuse_fan"])])

    ld_g = bpy.data.lights.new("Laser_Return_Bounce_Light", type="POINT")
    ld_g.color, ld_g.shadow_soft_size, ld_g.energy = (0.04, 0.85, 1.0), 0.14, 0.0
    g_lgt = bpy.data.objects.new("Laser_Return_Bounce_Light", ld_g)
    g_lgt.parent, g_lgt.location = glint_root, Vector((0.0, 0.0, 0.16))
    col.objects.link(g_lgt)

    for fi in range(1872, 1928, 2):
        li = C.laser_and_blast_state(float(fi))["laser_intensity"]
        sc = max(0.05, li * (0.85 + 0.18 * math.sin(fi * 1.4)))
        glint_root.scale = Vector((sc, sc, sc))
        glint_root.keyframe_insert("scale", frame=fi)
        ld_g.energy = 110.0 * li * (0.80 + 0.20 * math.sin(fi * 1.4))
        ld_g.keyframe_insert("energy", frame=fi)
    SA.keyframe_visibility(glint, [(1876, 1924)], total_frames=C.TOTAL_FRAMES)
    return glint_root


def _build_laser_fuse_fan(col: Any, missile_root: Any, mats: dict[str, Any]) -> Any:
    """Sleek narrow 8-beam laser proximity fuse fan (0.022/0.006 half-width) + optical flash light."""
    fan_root = bpy.data.objects.new("Laser_Fuse_Fan_Root", None)
    fan_root.parent = missile_root
    fan_root.location = Vector((C.LASER_FUSE_X, 0.0, 0.0))
    col.objects.link(fan_root)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    r_in, r_out, fwd_shift = 0.064, 2.38, 0.65
    for half_w in (0.022, 0.006):
        for i in range(8):
            ac = i * (math.pi * 0.25)
            a0, a1 = ac - half_w, ac + half_w
            vi0 = bm.verts.new((0.0, r_in * math.cos(a0), r_in * math.sin(a0)))
            vic = bm.verts.new((0.0, r_in * math.cos(ac), r_in * math.sin(ac)))
            vi1 = bm.verts.new((0.0, r_in * math.cos(a1), r_in * math.sin(a1)))
            vo0 = bm.verts.new((fwd_shift, r_out * math.cos(a0), r_out * math.sin(a0)))
            voc = bm.verts.new((fwd_shift, r_out * math.cos(ac), r_out * math.sin(ac)))
            vo1 = bm.verts.new((fwd_shift, r_out * math.cos(a1), r_out * math.sin(a1)))
            for verts, uvs in (((vi0, vic, voc, vo0), ((0.0, 1.0), (0.0, 0.0), (1.0, 0.0), (1.0, 1.0))),
                               ((vic, vi1, vo1, voc), ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)))):
                fc = bm.faces.new(verts)
                for lp, uv in zip(fc.loops, uvs):
                    lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fan = _link_bm("Active_Laser_Proximity_Fan", bm, col, fan_root, [mats["laser_fuse_fan"]])

    ld_l = bpy.data.lights.new("Laser_Fuse_Flash_Light", type="POINT")
    ld_l.color, ld_l.shadow_soft_size, ld_l.energy = (0.06, 0.84, 1.0), 0.12, 0.0
    l_obj = bpy.data.objects.new("Laser_Fuse_Flash_Light", ld_l)
    l_obj.parent = fan_root
    col.objects.link(l_obj)

    for fi in range(1870, 1928, 2):
        li = C.laser_and_blast_state(float(fi))["laser_intensity"]
        sc = max(0.02, li)
        fan_root.scale = Vector((sc, sc, sc))
        fan_root.rotation_euler = Euler(((fi - 1872) * 0.048, 0.0, 0.0), "XYZ")
        fan_root.keyframe_insert("scale", frame=fi)
        fan_root.keyframe_insert("rotation_euler", frame=fi)
        ld_l.energy = 260.0 * li * (0.75 + 0.25 * math.sin(fi * 1.2))
        ld_l.keyframe_insert("energy", frame=fi)
    SA.keyframe_visibility(fan, [(1872, 1926)], total_frames=C.TOTAL_FRAMES)
    return fan_root


def build_vfx(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any], missile_info: dict[str, Any], jet_info: dict[str, Any]
) -> dict[str, Any]:
    """Assemble nozzle-aligned plume, Mach diamonds, contrail, cryo mist, narrow laser fan + glint & tail blast."""
    del local_roots
    plume = _build_rocket_plume(col, missile_info["root"], mats)
    wisps = _build_cryo_wisps(col, missile_info["root"], mats)
    laser = _build_laser_fuse_fan(col, missile_info["root"], mats)
    glint = _build_laser_contact_glint(col, jet_info["root"], jet_info["jet"]["sun_root"], mats)
    blast = BLAST.build_annular_tail_blast(col, jet_info["root"], mats)
    return {"plume": plume, "cryo_wisps": wisps, "laser_fan": laser, "laser_glint": glint, "blast": blast}
