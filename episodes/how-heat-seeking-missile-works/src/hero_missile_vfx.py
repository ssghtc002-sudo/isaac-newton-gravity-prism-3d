"""hero_missile_vfx.py — Dual-Layer Mach-Diamond Plume, Cryo Mist, Laser Fuse & Localized Tail Blast (<= 300 lines)."""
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


def _make_plume_lathe(length: float, r_noz: float, r_peak: float, r_tip: float, segs: int = 36, rings: int = 24) -> Any:
    """Open-ended feathered supersonic exhaust sheath along -X (Generated.X=1 at nozzle -> 0 at aft tip)."""
    bm = bmesh.new()
    r_verts: list[list[Any]] = []
    for ri in range(rings):
        u = ri / float(rings - 1)  # 0 at aft tip (-length) -> 1 at nozzle (0.0)
        x = -length * (1.0 - u)
        bell = math.sin(math.pi * min(1.0, (1.0 - u) * 0.90))
        rad = max(r_tip, r_tip + (r_noz - r_tip) * (u ** 0.65) + (r_peak - r_noz) * bell * (0.35 + 0.65 * u))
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


def _build_rocket_plume(col: Any, missile_root: Any, mats: dict[str, Any]) -> Any:
    """Dual-layer shader-driven Mach-diamond supersonic exhaust plume (ZERO separate spheres / motion-blur boxes!)."""
    piv = bpy.data.objects.new("AIM9X_Rocket_Plume_Pivot", None)
    piv.parent = missile_root
    piv.location = Vector((C.NOZZLE_EXIT_X, 0.0, 0.0))
    col.objects.link(piv)

    outer = _link_bm("AIM9X_Rocket_Plume_Outer", _make_plume_lathe(2.55, 0.044, 0.148, 0.016, 36, 24),
                     col, piv, [mats["rocket_plume"]])
    core = _link_bm("AIM9X_Rocket_Plume_Core", _make_plume_lathe(1.78, 0.028, 0.064, 0.008, 32, 24),
                    col, piv, [mats["rocket_plume"]])

    bm_sm = bmesh.new()
    bmesh.ops.create_cone(
        bm_sm, cap_ends=False, segments=24, radius1=0.055, radius2=0.34, depth=4.6,
        matrix=Matrix.Translation((2.3, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
    )
    trail = _link_bm("AIM9X_Exhaust_Contrail", bm_sm, col, piv, [mats["flare_smoke"]])
    trail.location = Vector((-1.85, 0.0, 0.0))
    trail.rotation_euler = Euler((0.0, 0.0, math.pi), "XYZ")

    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=[(1475, 1935)])
    for fi in kfs:
        ff = float(fi)
        vd = C.control_deflections_rad(ff)["vane_deflect_rad"]
        surge = 1.0 + 0.52 * C.smoothstep(1685.0, 1745.0, ff)
        flicker = 1.0 + 0.06 * math.sin(ff * 1.45)
        piv.rotation_euler = Euler((0.0, -0.75 * vd, 0.85 * vd), "XYZ")
        piv.scale = Vector((surge * flicker, 0.96 + 0.16 * (surge - 1.0), 0.96 + 0.16 * (surge - 1.0)))
        piv.keyframe_insert("rotation_euler", frame=fi)
        piv.keyframe_insert("scale", frame=fi)

    for obj in (outer, core, trail):
        SA.keyframe_visibility(obj, [(1, C.EV["tail_blast"])], total_frames=C.TOTAL_FRAMES)
    return piv


def _build_cryo_wisps(col: Any, missile_root: Any, mats: dict[str, Any]) -> Any:
    """Pale-cyan cryo-nitrogen vapor wisps curling 4-8mm outward into dark nose cavity (r=30-34mm < 44mm ribs)."""
    wisp_root = bpy.data.objects.new("Cryo_Frost_Wisps_Root", None)
    wisp_root.parent = missile_root
    wisp_root.location = Vector((1.330, 0.0, 0.0))
    col.objects.link(wisp_root)

    bm = bmesh.new()
    for i in range(9):
        ang = i * (2.0 * math.pi / 9.0)
        r_out = 0.030 + 0.004 * (i % 2)
        m = (Matrix.Rotation(ang, 4, "X") @ Matrix.Translation((0.020 * (i % 3 - 1), r_out, 0.0))
             @ Matrix.Diagonal((0.054, 0.010, 0.016, 1.0)))
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=m)
    wisps = _link_bm("Cryo_Frost_Vapor_Wisps", bm, col, wisp_root, [mats["cryo_mist"]])

    for fi in range(285, 601, 6):
        ff = float(fi)
        sc = 0.25 + 0.82 * C.cryo_chill_factor(ff)
        wisp_root.scale = Vector((sc, sc, sc))
        wisp_root.rotation_euler = Euler(((ff - 285.0) * 0.028, 0.0, 0.0), "XYZ")
        wisp_root.keyframe_insert("scale", frame=fi)
        wisp_root.keyframe_insert("rotation_euler", frame=fi)
    SA.keyframe_visibility(wisps, [(286, 599)], total_frames=C.TOTAL_FRAMES)
    return wisp_root


def _build_laser_fuse_fan(col: Any, missile_root: Any, mats: dict[str, Any]) -> Any:
    """Crisp electric-cyan 8-beam active optical laser proximity fuse fan (razor-thin, UV radial+edge falloff)."""
    fan_root = bpy.data.objects.new("Laser_Fuse_Fan_Root", None)
    fan_root.parent = missile_root
    fan_root.location = Vector((C.LASER_FUSE_X, 0.0, 0.0))
    col.objects.link(fan_root)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    r_in, r_out, fwd_shift = 0.064, 2.25, 0.62
    for i in range(8):
        ac = i * (math.pi * 0.25)
        a0, a1 = ac - 0.038, ac + 0.038
        # 2 quads per beam sharing radial center spine (UV.x=radial 0..1, UV.y=0 center -> 1 outer edge)
        vi0 = bm.verts.new((0.0, r_in * math.cos(a0), r_in * math.sin(a0)))
        vic = bm.verts.new((0.0, r_in * math.cos(ac), r_in * math.sin(ac)))
        vi1 = bm.verts.new((0.0, r_in * math.cos(a1), r_in * math.sin(a1)))
        vo0 = bm.verts.new((fwd_shift, r_out * math.cos(a0), r_out * math.sin(a0)))
        voc = bm.verts.new((fwd_shift, r_out * math.cos(ac), r_out * math.sin(ac)))
        vo1 = bm.verts.new((fwd_shift, r_out * math.cos(a1), r_out * math.sin(a1)))
        for verts, uvs in (
            ((vi0, vic, voc, vo0), ((0.0, 1.0), (0.0, 0.0), (1.0, 0.0), (1.0, 1.0))),
            ((vic, vi1, vo1, voc), ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0))),
        ):
            fc = bm.faces.new(verts)
            for lp, uv in zip(fc.loops, uvs):
                lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fan = _link_bm("Active_Laser_Proximity_Fan", bm, col, fan_root, [mats["laser_fuse_fan"]])

    for fi in range(1870, 1928, 2):
        sc = max(0.02, C.laser_and_blast_state(float(fi))["laser_intensity"])
        fan_root.scale = Vector((sc, sc, sc))
        fan_root.rotation_euler = Euler(((fi - 1872) * 0.045, 0.0, 0.0), "XYZ")
        fan_root.keyframe_insert("scale", frame=fi)
        fan_root.keyframe_insert("rotation_euler", frame=fi)
    SA.keyframe_visibility(fan, [(1872, 1926)], total_frames=C.TOTAL_FRAMES)
    return fan_root


def _make_radial_shock_disc(segs: int = 64, rings: int = 8) -> Any:
    """Thin outer translucent Mach condensation ring hugging shrunk aft-tail blast."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    r_verts: list[list[Any]] = []
    for ri in range(rings):
        rv = ri / float(rings - 1)
        rad = 0.86 + 0.24 * rv
        x_bow = -0.05 + 0.10 * rv
        r_verts.append([
            bm.verts.new((x_bow, rad * math.cos(2.0 * math.pi * s / segs), rad * math.sin(2.0 * math.pi * s / segs)))
            for s in range(segs)
        ])
    for ri in range(rings - 1):
        v0, v1 = ri / float(rings - 1), (ri + 1) / float(rings - 1)
        for s in range(segs):
            sn = (s + 1) % segs
            u0, u1 = s / float(segs), (s + 1) / float(segs)
            fc = bm.faces.new((r_verts[ri][s], r_verts[ri + 1][s], r_verts[ri + 1][sn], r_verts[ri][sn]))
            for lp, uv in zip(fc.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _cauliflower_fbm(p: Vector) -> float:
    """Low-frequency rolling cauliflower cloud displacement (kills high-freq knobby marbling)."""
    o1 = 0.15 * math.sin(p.x * 3.4 + p.y * 3.1 - p.z * 2.6) + 0.12 * math.cos(p.y * 3.8 - p.z * 3.3 + p.x * 2.4)
    o2 = 0.07 * math.sin(p.z * 6.4 + p.x * 5.8 + p.y * 3.5) + 0.055 * math.cos(p.x * 7.2 - p.y * 6.1 - p.z * 4.8)
    return max(-0.24, min(0.30, o1 + o2))


def _make_cloud_mesh(lobes: tuple[tuple[float, float, float, float, int], ...], freq: float = 1.0) -> Any:
    bm = bmesh.new()
    for lx, ly, lz, lr, sub in lobes:
        ctr = Vector((lx, ly, lz))
        ret = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=lr, matrix=Matrix.Translation(ctr))
        for v in ret["verts"]:
            p = v.co - ctr
            v.co = ctr + p * (1.0 + _cauliflower_fbm(p * freq + ctr * 0.65))
    return bm


def _make_curling_tail_smoke() -> Any:
    """12-lobe staggered billowing dark charcoal smoke wake pouring 3.9m aft out of ruptured F-16 tail."""
    lobes: list[tuple[float, float, float, float, int]] = []
    for i in range(12):
        u = i / 11.0
        cx = -0.32 - 3.55 * u
        cy = 0.22 * math.sin(u * 4.8 + 0.4) * (0.35 + 0.65 * u) + (0.12 if i % 2 == 0 else -0.12) * (0.4 + 0.6 * u)
        cz = 0.15 * math.cos(u * 4.0) * (0.35 + 0.65 * u) + 0.14 * u + (-0.08 if i % 3 == 0 else 0.06)
        rad = 0.26 + 0.28 * (u ** 0.78)
        lobes.append((cx, cy, cz, rad, 3))
    return _make_cloud_mesh(tuple(lobes), freq=1.15)


def _build_annular_tail_blast(col: Any, drone_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Dead-center F-16 tail-impact detonation anchored at `C.drone_tail_impact_world`: blazing core, soot, 48 sparks."""
    f0 = int(C.EV["tail_blast"])
    dp0 = C.drone_pose(float(f0))
    rot_d0 = Euler(dp0["rot_rad"], "XYZ")
    blast_loc = Vector(C.drone_tail_impact_world(float(f0)))

    blast_root = bpy.data.objects.new("Annular_Tail_Blast_Root", None)
    blast_root.location = blast_loc
    blast_root.rotation_euler = rot_d0
    col.objects.link(blast_root)

    # 10-lobe blazing molten amber-gold fireball engulfing F-16 exhaust nozzle & aft tail section dead-center
    fire_lobes = (
        (0.00, 0.00, 0.00, 0.46, 4), (-0.26, -0.16, 0.12, 0.34, 4), (0.18, 0.16, 0.12, 0.30, 4),
        (-0.20, 0.18, -0.14, 0.31, 4), (0.14, -0.18, -0.12, 0.29, 4), (-0.34, 0.04, -0.08, 0.28, 4),
        (-0.10, -0.24, 0.18, 0.26, 4), (0.24, -0.04, 0.14, 0.25, 4),
        (0.04, 0.06, 0.26, 0.24, 4), (-0.14, -0.04, -0.24, 0.24, 4),
    )
    fireball = _link_bm("Warhead_Molten_Fireball", _make_cloud_mesh(fire_lobes, 1.32), col, blast_root, [mats["tail_blast"]])

    # 9 billowing volcanic charcoal-black smoke lobes wrapping aft & outer flanks (leaves blazing core open!)
    smoke_lobes = (
        (-0.52, 0.18, 0.34, 0.48, 4), (-0.68, 0.04, -0.12, 0.46, 4), (-0.40, -0.40, -0.18, 0.42, 4),
        (-0.14, 0.46, 0.28, 0.44, 4), (-0.28, 0.40, -0.32, 0.40, 4), (-0.60, -0.30, 0.26, 0.40, 4),
        (0.08, -0.38, 0.24, 0.36, 4), (-0.32, 0.12, 0.44, 0.38, 4), (-0.46, -0.10, -0.38, 0.36, 4),
    )
    blast_smoke = _link_bm("Warhead_Blast_Smoke", _make_cloud_mesh(smoke_lobes, 1.18), col, blast_root, [mats["blast_smoke"]])
    shock = _link_bm("Warhead_Shockwave_Ring", _make_radial_shock_disc(64, 8), col, blast_root, [mats["shock_ring"]])

    # 36 staggered jagged dark-steel continuous-rod/tungsten shrapnel fragments
    bm_sh = bmesh.new()
    for i in range(36):
        ang = (i * 2.399963) + 0.28 * math.sin(i * 3.1)
        r_dist = 0.38 + 0.82 * ((i * 0.618034) % 1.0)
        length = 0.11 + 0.18 * ((i * 0.381966) % 1.0)
        w = 0.016 + 0.022 * ((i * 0.73) % 1.0)
        x_off = -0.36 + 0.56 * ((i * 0.47) % 1.0)
        pos = Vector((x_off, r_dist * math.cos(ang), r_dist * math.sin(ang)))
        rot = Euler((ang + 0.4 * math.sin(i), 0.5 * math.cos(i * 1.9), 0.6 * math.sin(i * 2.3)), "XYZ").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_sh, cap_ends=True, segments=5, radius1=w, radius2=w * 0.28, depth=length,
                              matrix=Matrix.Translation(pos) @ rot @ Matrix.Diagonal((1.0, 0.32, 1.0, 1.0)))
    steel_shards = _link_bm("Warhead_Steel_Fragments", bm_sh, col, blast_root, [mats["missile_cut"]])

    # 48 bright motion-blurred molten amber-gold/white spark streaks radiating out from tail blast
    bm_sp = bmesh.new()
    for i in range(48):
        ang = (i * 2.399963 + 0.85) + 0.34 * math.cos(i * 2.7)
        r_dist = 0.52 + 1.05 * ((i * 0.531) % 1.0)
        length = 0.16 + 0.28 * ((i * 0.673) % 1.0)
        r_head = 0.0048 + 0.0048 * ((i * 0.419) % 1.0)
        x_off = -0.48 + 0.76 * ((i * 0.39) % 1.0)
        pos = Vector((x_off, r_dist * math.cos(ang), r_dist * math.sin(ang)))
        r_dir = Vector((x_off * 0.60, math.cos(ang), math.sin(ang))).normalized()
        q = r_dir.to_track_quat("Z", "X").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_sp, cap_ends=True, segments=6, radius1=0.0012, radius2=r_head, depth=length,
                              matrix=Matrix.Translation(pos) @ q)
    sparks = _link_bm("Warhead_Spark_Streaks", bm_sp, col, blast_root, [mats["blast_sparks"]])

    drone_smoke = _link_bm("Damaged_Drone_Smoke_Plume", _make_curling_tail_smoke(), col, drone_root, [mats["charred_smoke"]])
    drone_smoke.location = Vector((C.TAIL_IMPACT_LOCAL_X, 0.0, 0.0))

    ld = bpy.data.lights.new("Tail_Blast_Flash_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.50, 0.08), 0.52, 0.0
    flash = bpy.data.objects.new("Tail_Blast_Flash_Light", ld)
    flash.parent = blast_root
    col.objects.link(flash)

    for fi in range(f0 - 2, C.TOTAL_FRAMES + 1, 2):
        st = C.laser_and_blast_state(float(fi))
        rad = st["blast_radius_m"]
        fb_sc = min(1.24, rad * (0.68 + 0.30 * st["blast_glow"]))
        fireball.scale = Vector((fb_sc * 1.06, fb_sc, fb_sc))
        fireball.rotation_euler = Euler(((fi - f0) * 0.020, (fi - f0) * 0.014, 0.0), "XYZ")
        fireball.keyframe_insert("scale", frame=fi); fireball.keyframe_insert("rotation_euler", frame=fi)

        sm_sc = min(1.20, rad * (0.64 + 0.24 * st["blast_glow"]))
        blast_smoke.scale = Vector((sm_sc * 1.06, sm_sc, sm_sc))
        blast_smoke.rotation_euler = Euler(((fi - f0) * 0.011, (fi - f0) * 0.008, 0.0), "XYZ")
        blast_smoke.keyframe_insert("scale", frame=fi); blast_smoke.keyframe_insert("rotation_euler", frame=fi)

        sh_sc = min(1.18, 0.52 + 0.48 * rad)
        shock.scale = Vector((1.0, sh_sc, sh_sc)); shock.keyframe_insert("scale", frame=fi)

        sh_fr = 0.30 + 0.62 * rad
        steel_shards.scale = Vector((sh_fr, sh_fr, sh_fr)); steel_shards.keyframe_insert("scale", frame=fi)
        sp_fr = 0.38 + 0.78 * rad
        sparks.scale = Vector((sp_fr, sp_fr, sp_fr)); sparks.keyframe_insert("scale", frame=fi)

        wk_sc = 0.38 + 0.68 * C.smoothstep(float(f0), float(f0 + 20), float(fi)) + 0.26 * st["blast_progress"]
        drone_smoke.scale = Vector((wk_sc, 0.82 + 0.26 * st["blast_progress"], 0.82 + 0.26 * st["blast_progress"]))
        drone_smoke.keyframe_insert("scale", frame=fi)

        ld.energy = 4200.0 * st["blast_glow"]; ld.keyframe_insert("energy", frame=fi)

    SA.keyframe_visibility(fireball, [(f0, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(blast_smoke, [(f0, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(shock, [(f0, min(C.TOTAL_FRAMES, f0 + 44))], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(steel_shards, [(f0, min(C.TOTAL_FRAMES, f0 + 48))], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(sparks, [(f0, min(C.TOTAL_FRAMES, f0 + 40))], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(drone_smoke, [(f0 + 2, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"root": blast_root, "fireball": fireball, "blast_smoke": blast_smoke, "shock": shock,
            "steel_shards": steel_shards, "sparks": sparks, "flash": flash, "drone_smoke": drone_smoke}


def build_vfx(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any], missile_info: dict[str, Any], jet_info: dict[str, Any]
) -> dict[str, Any]:
    """Assemble dual-layer Mach-diamond plume, cryo mist, laser proximity fan & localized warhead tail blast."""
    plume = _build_rocket_plume(col, missile_info["root"], mats)
    wisps = _build_cryo_wisps(col, missile_info["root"], mats)
    laser = _build_laser_fuse_fan(col, missile_info["root"], mats)
    blast = _build_annular_tail_blast(col, jet_info["root"], mats)
    return {"plume": plume, "cryo_wisps": wisps, "laser_fan": laser, "blast": blast}
