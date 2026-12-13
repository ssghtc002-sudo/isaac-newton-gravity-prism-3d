"""hero_pistol_internals.py — Sculpted Gunsmith Internals, Cutaway Primer+Granules, Curve Zigzag Mag & Highlights (<= 340 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_range_dummy as RD
import pistol_contract as C
import studio_animation as SA
from hero_pistol_body import _add_coil_spring_x, _finish_bmesh, _make_empty, _revolve_x

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
_RIFLING_TWIST_M = 0.250
_DENSE_WINS = ((6, 142), (190, 250), (546, 628), (694, 790), (918, 1062), (1146, 1226), (1302, 1390), (1524, 1625))


def _mat(mats: dict[str, Any], key: str, fallback: str = "steel_internal") -> Any:
    return mats.get(key) or mats.get(fallback)


def _extrude_profile_y(bm: Any, pts_xz: list[tuple[float, float]], y0: float, y1: float, mi: int = 0, bev: float = 0.00022) -> None:
    """Extrude a clean 2D gunsmith silhouette in XZ from y0..y1 with beveled machined edges."""
    v0 = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    v1 = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    n = len(pts_xz)
    bm.faces.new(list(reversed(v0))).material_index = mi
    bm.faces.new(v1).material_index = mi
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i])).material_index = mi
    vset = set(v0) | set(v1)
    edges = [e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset]
    if bev > 0.0 and edges:
        for bf in bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=2, affect="EDGES", clamp_overlap=True).get("faces", ()):
            bf.smooth, bf.material_index = True, mi


def _import_glb_meshes(filename: str) -> tuple[list[Any], list[Any]]:
    path = _ASSETS_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"Missing staged asset: {path}")
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new_objs = [o for o in bpy.data.objects if o not in pre]
    return [o for o in new_objs if o.type == "MESH"], new_objs


def _bake_submeshes_x(src_objs: list[Any], name: str, mats_list: list[Any], z_origin: float) -> Any:
    bm, rot_m, shift_m = bmesh.new(), Matrix.Rotation(math.pi * 0.5, 4, "Y"), Matrix.Translation((0.0, 0.0, -z_origin))
    for mi, src in enumerate(src_objs):
        bm_t = bmesh.new(); bm_t.from_mesh(src.data)
        bmesh.ops.transform(bm_t, matrix=rot_m @ shift_m @ src.matrix_world, verts=bm_t.verts)
        m_idx, vmap = min(mi, max(0, len(mats_list) - 1)), [bm.verts.new(v.co) for v in bm_t.verts]
        for f in bm_t.faces:
            try:
                nf = bm.faces.new([vmap[v.index] for v in f.verts])
                nf.material_index, nf.smooth = m_idx, True
            except ValueError:
                pass
        bm_t.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    for m in mats_list:
        if m is not None: mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bm.to_mesh(mesh); bm.free(); mesh.update()
    return mesh


def _build_cutaway_casing_mesh(mats: dict[str, Any]) -> Any:
    """Clean beveled +Y half-cut 9mm brass casing + exposed primer cup & tripod anvil at X=0.0258."""
    m_brass, m_cut, m_cop = _mat(mats, "brass_case"), _mat(mats, "steel_cutaway"), _mat(mats, "copper_bullet")
    bm, segs = bmesh.new(), 28
    prof = ((-0.0107, 0.00496), (-0.0095, 0.00496), (-0.0092, 0.00422), (-0.0081, 0.00422), (-0.0077, 0.00496), (0.0085, 0.00482))
    rings = [[bm.verts.new((x, r * math.cos(-0.5 * math.pi + math.pi * k / segs), r * math.sin(-0.5 * math.pi + math.pi * k / segs))) for k in range(segs + 1)] for x, r in prof]
    for i in range(len(rings) - 1):
        for k in range(segs):
            f = bm.faces.new((rings[i][k], rings[i][k + 1], rings[i + 1][k + 1], rings[i + 1][k]))
            f.material_index, f.smooth = 0, True
    for rad, x0, x1, mi in ((0.00225, -0.0107, -0.0086, 2), (0.00125, -0.0099, -0.0081, 1)):
        r0 = [bm.verts.new((x0, rad * math.cos(-0.5 * math.pi + math.pi * k / 16), rad * math.sin(-0.5 * math.pi + math.pi * k / 16))) for k in range(17)]
        r1 = [bm.verts.new((x1, rad * math.cos(-0.5 * math.pi + math.pi * k / 16), rad * math.sin(-0.5 * math.pi + math.pi * k / 16))) for k in range(17)]
        for k in range(16):
            f = bm.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))
            f.material_index, f.smooth = mi, True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Mesh_9mm_CasingCut")
    for m in (m_brass, m_cut, m_cop): mesh.materials.append(m)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    return mesh


def _build_powder_granules_mesh(mats: dict[str, Any]) -> Any:
    """158 dark charcoal smokeless powder flakes packed cleanly inside the +Y half-cut 9mm casing."""
    m_pow, bm = _mat(mats, "powder_granules", "polymer_frame"), bmesh.new()
    for i in range(158):
        xl = -0.0074 + 0.0148 * ((i + 0.5) / 158.0)
        ang = -0.48 * math.pi + 0.96 * math.pi * ((i * 0.6180339) % 1.0)
        rad = 0.0040 * math.sqrt((i * 0.381966 + 0.17) % 1.0)
        mat = Matrix.Translation((xl, max(-0.0002, rad * math.cos(ang)), rad * math.sin(ang))) @ Euler(((i * 1.13) % 6.28, (i * 1.71) % 6.28, (i * 2.39) % 6.28), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((0.00125, 0.00115, 0.00048, 1.0))
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.65, radius2=0.60, depth=1.0, matrix=mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Mesh_9mm_PowderGranules")
    mesh.materials.append(m_pow)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    return mesh


def _load_9mm_cartridge_meshes(mats: dict[str, Any]) -> dict[str, Any]:
    meshes, all_new = _import_glb_meshes("cartridge_9mm_parabellum.glb")
    by_key = {o.name.lower().split(".")[0]: o for o in meshes}
    o_bul, o_cas, o_pri = by_key["bullet"], by_key["casing"], by_key["primer"]
    m_brass, m_cop, m_cut = _mat(mats, "brass_case"), _mat(mats, "copper_bullet"), _mat(mats, "steel_cutaway")
    out = {
        "bullet": _bake_submeshes_x([o_bul], "Mesh_9mm_Bullet", [m_cop], z_origin=0.0217),
        "casing_cut": _build_cutaway_casing_mesh(mats),
        "casing_full": _bake_submeshes_x([o_cas, o_pri], "Mesh_9mm_CasingFull", [m_brass, m_cut], z_origin=0.0107),
        "powder": _build_powder_granules_mesh(mats),
        "full_round": _bake_submeshes_x([o_cas, o_pri, o_bul], "Mesh_9mm_FullRound", [m_brass, m_cut, m_cop], z_origin=0.0107),
    }
    for o in all_new:
        if o and o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)
    return out


def _build_firing_group(col: Any, mats: dict[str, Any], hero_root: Any, slide_rig: Any) -> dict[str, Any]:
    """Sculpted gunsmith trigger bar, cruciform sear, non-clipping striker lug + coil spring & hooked extractor."""
    m_trig, m_sear = _mat(mats, "hi_trigger"), _mat(mats, "hi_sear")
    m_str, m_ext = _mat(mats, "hi_striker"), _mat(mats, "hi_extractor")
    m_dark = _mat(mats, "gunmetal_slide")

    # 1. Contoured stamped-steel Trigger Bar linking trigger pivot -> rear cruciform sear (ZERO raw cubes!)
    tbar_rig = _make_empty("Pistol_TriggerBar_Rig", (0.0, 0.0, 0.0), col, parent=hero_root)
    bm_tb = bmesh.new()
    _extrude_profile_y(bm_tb, [
        (0.0325, -0.0245), (0.0278, -0.0245), (0.0248, -0.0168), (-0.0185, -0.0158),
        (-0.0225, -0.0126), (-0.0165, -0.0124), (-0.0145, -0.0142), (0.0265, -0.0142), (0.0315, -0.0195),
    ], -0.0062, -0.0044, mi=0, bev=0.00024)
    # Round stainless trigger-bar pivot pin
    bmesh.ops.create_cone(bm_tb, cap_ends=True, segments=20, radius1=0.0017, radius2=0.0017, depth=0.0042,
                          matrix=Matrix.Translation((0.0302, -0.0052, -0.0222)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    tbar = _finish_bmesh("Pistol_Trigger_Bar", bm_tb, m_trig, col, parent=tbar_rig)

    # 2. Sculpted Cruciform Sear Latch seated cleanly inside recessed frame channel (ZERO wall clipping!)
    sear_rig = _make_empty("Pistol_Sear_Rig", C.SEAR_LATCH_POS, col, parent=hero_root)
    bm_sr = bmesh.new()
    _extrude_profile_y(bm_sr, [
        (-0.0075, -0.0022), (0.0080, -0.0018), (0.0125, 0.0002), (0.0135, 0.0036),
        (0.0088, 0.0036), (0.0072, 0.0012), (-0.0035, 0.0010), (-0.0075, -0.0004),
    ], -0.0022, 0.0024, mi=0, bev=0.00026)
    sear = _finish_bmesh("Pistol_Sear_Latch", bm_sr, m_sear, col, parent=sear_rig)

    # 3. Machined Striker Pin with teardrop sear lug CLEAR FORWARD of coil spring collar (ZERO interpenetration!)
    striker_rig = _make_empty("Pistol_Striker_Rig", (C.STRIKER_COCKED_X, 0.0, C.STRIKER_Z), col, parent=hero_root)
    bm_st = bmesh.new()
    _revolve_x(bm_st, (
        (-0.025, 0.0, 0), (-0.025, 0.0020, 0), (-0.013, 0.0020, 0), (-0.012, 0.0036, 1),
        (-0.0095, 0.0036, 1), (-0.0085, 0.0024, 0), (-0.0035, 0.0014, 0), (0.000, 0.00055, 0), (0.000, 0.0, 0),
    ), segs=32)
    # Contoured lower striker lug at x_local = [-0.0090 .. -0.0040] (100% forward of coil spring end at -0.012!)
    _extrude_profile_y(bm_st, [
        (-0.0090, -0.0018), (-0.0090, -0.0078), (-0.0056, -0.0078), (-0.0040, -0.0038), (-0.0040, -0.0018),
    ], -0.0018, 0.0018, mi=0, bev=0.00026)
    striker = _finish_bmesh("Pistol_Striker_Pin", bm_st, (m_str, m_dark), col, parent=striker_rig)

    # Coil spring terminates cleanly against striker collar (`x_local = -0.012` -> zero clipping with lug!)
    sp_l0, bm_sp = 0.0245, bmesh.new()
    _add_coil_spring_x(bm_sp, sp_l0, coils=13, cr=0.0033, wr=0.00055)
    striker_sp = _finish_bmesh("Pistol_Striker_Spring", bm_sp, m_str, col, parent=slide_rig)
    striker_sp.location = (-0.0365, 0.0, C.STRIKER_Z)

    # 4. Sculpted Hooked Extractor Claw wrapping into 9mm rim + pivot pin (ZERO flat rectangle!)
    ext_rig = _make_empty("Pistol_Extractor_Rig", (0.0185, -0.0064, 0.0020), col, parent=slide_rig)
    bm_ex = bmesh.new()
    _extrude_profile_y(bm_ex, [
        (-0.0055, -0.0014), (0.0102, -0.0014), (0.0108, -0.0002), (0.0086, 0.0018),
        (0.0068, 0.0015), (0.0064, 0.0004), (-0.0055, 0.0014),
    ], -0.0012, 0.0016, mi=0, bev=0.00022)
    # Inward-hooking steel claw nose reaching +Y toward cartridge rim groove
    bmesh.ops.create_cube(bm_ex, size=1.0, matrix=Matrix.Translation((0.0088, 0.0024, 0.0000)) @ Matrix.Diagonal((0.0022, 0.0026, 0.0026, 1.0)))
    bmesh.ops.create_cone(bm_ex, cap_ends=True, segments=18, radius1=0.0011, radius2=0.0011, depth=0.0036,
                          matrix=Matrix.Translation((0.0, 0.0, 0.0)))
    extractor = _finish_bmesh("Pistol_Extractor_Claw", bm_ex, m_ext, col, parent=ext_rig)
    return {"tbar_rig": tbar_rig, "tbar": tbar, "sear_rig": sear_rig, "sear": sear, "striker_rig": striker_rig, "striker": striker, "striker_sp": striker_sp, "striker_sp_l0": sp_l0, "ext_rig": ext_rig, "extractor": extractor}


def _build_curve_zigzag_spring(col: Any, mat: Any, parent: Any) -> Any:
    """Continuous smooth rounded-bend dark spring-steel 3D Curve zigzag wire (100% inside cutaway mag walls)."""
    cd = bpy.data.curves.new("Pistol_Mag_ZigzagCurve", type="CURVE")
    cd.dimensions, cd.bevel_depth, cd.bevel_resolution, cd.resolution_u = "3D", 0.00105, 4, 10
    sp = cd.splines.new("NURBS")
    z_top, n_zig, half_x = 0.0355, 7, 0.0092
    ctrl: list[tuple[float, float, float]] = [(-half_x * 0.7, 0.0006, 0.0)]
    for i in range(n_zig + 1):
        z, sx = (i / float(n_zig)) * z_top, half_x * (1.0 if i % 2 == 0 else -1.0)
        ctrl.extend([(sx * 0.96, 0.0006, z - 0.0012), (sx * 1.04, 0.0006, z), (sx * 0.96, 0.0006, z + 0.0012)] if 0 < i < n_zig else [(sx, 0.0006, z)])
    sp.points.add(len(ctrl) - 1)
    for idx, (x, y, z) in enumerate(ctrl): sp.points[idx].co = (x, y, z, 1.0)
    sp.use_endpoint_u, sp.order_u = True, 3
    if mat is not None: cd.materials.append(mat)
    obj = bpy.data.objects.new("Pistol_Mag_ZigzagSpring", cd)
    obj.parent, obj.location, obj.rotation_mode = parent, (0.0008, 0.0, 0.0022), "XYZ"
    col.objects.link(obj); return obj


def _build_magazine_and_ammo(col: Any, mats: dict[str, Any], hero_root: Any, ammo_meshes: dict[str, Any]) -> dict[str, Any]:
    """Cutaway steel magazine with curved feed lips, smooth Curve zigzag wire, anti-tilt follower & 9mm ammo."""
    m_slide, m_cut, m_mag = _mat(mats, "gunmetal_slide"), _mat(mats, "steel_cutaway"), _mat(mats, "hi_mag_spring")
    dx, dz = C.MAG_AXIS_TOP[0] - C.MAG_AXIS_BOT[0], C.MAG_AXIS_TOP[2] - C.MAG_AXIS_BOT[2]
    mag_len, mag_tilt = math.hypot(dx, dz), math.atan2(dx, dz)
    mag_root = _make_empty("Pistol_Mag_Root", C.MAG_AXIS_BOT, col, parent=hero_root)
    mag_root.rotation_euler = (0.0, mag_tilt, 0.0)

    # Cutaway magazine steel body + curved inward top feed lips + floorplate
    bm_mg = bmesh.new()
    for loc, dims, mi in (
        ((0.0, 0.0068, 0.5 * mag_len), (0.0336, 0.0018, mag_len), 0),
        ((-0.0160, 0.0008, 0.5 * mag_len), (0.0018, 0.0132, mag_len), 1),
        ((0.0160, 0.0008, 0.5 * mag_len), (0.0018, 0.0132, mag_len), 1),
        ((0.0, 0.0, -0.0034), (0.0365, 0.0190, 0.0070), 0),
    ):
        res = bmesh.ops.create_cube(bm_mg, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*dims, 1.0)))
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = mi
    # Curved steel feed lips curling inward over the top round
    _extrude_profile_y(bm_mg, [(-0.0168, mag_len - 0.006), (-0.0146, mag_len - 0.006), (-0.0105, mag_len + 0.0022), (-0.0148, mag_len + 0.0036), (-0.0168, mag_len)], 0.0012, 0.0072, mi=0, bev=0.00025)
    _extrude_profile_y(bm_mg, [(0.0168, mag_len - 0.006), (0.0146, mag_len - 0.006), (0.0110, mag_len + 0.0018), (0.0148, mag_len + 0.0032), (0.0168, mag_len)], 0.0012, 0.0072, mi=0, bev=0.00025)
    mag_body = _finish_bmesh("Pistol_Mag_CutawayBody", bm_mg, (m_slide, m_cut), col, parent=mag_root)

    zz_spring = _build_curve_zigzag_spring(col, m_mag, mag_root)

    # Anti-tilt magazine follower with dual stabilizing legs & angled top cartridge cradle (flush under bottom round!)
    bm_fl = bmesh.new()
    _extrude_profile_y(bm_fl, [
        (-0.0142, -0.0042), (-0.0108, -0.0042), (-0.0100, -0.0010), (0.0100, -0.0010),
        (0.0108, -0.0038), (0.0142, -0.0038), (0.0142, 0.0036), (-0.0142, 0.0018),
    ], -0.0045, 0.0048, mi=0, bev=0.00032)
    follower = _finish_bmesh("Pistol_Mag_Follower", bm_fl, m_mag, col, parent=mag_root)

    stack_rounds = []
    for idx in range(2):
        r_obj = bpy.data.objects.new(f"Ammo_MagStack_{idx}", ammo_meshes["full_round"])
        r_obj.parent, r_obj.rotation_mode = mag_root, "XYZ"; col.objects.link(r_obj); stack_rounds.append(r_obj)

    def _spawn(name: str, mesh: Any, add_sol: bool = False) -> Any:
        o = bpy.data.objects.new(name, mesh)
        o.rotation_mode, o.visible_shadow = "XYZ", True
        if add_sol:
            s = o.modifiers.new("CaseWall", "SOLIDIFY")
            s.thickness, s.offset, s.use_rim, s.material_offset_rim = 0.0005, -1.0, True, 1
        col.objects.link(o); return o

    return {
        "mag_root": mag_root, "mag_tilt": mag_tilt, "mag_body": mag_body, "zz_spring": zz_spring, "follower": follower, "stack_rounds": stack_rounds,
        "next_round": _spawn("Ammo_NextLive_9mm", ammo_meshes["full_round"]),
        "bullet_hero": _spawn("Ammo_HeroBullet_9mm", ammo_meshes["bullet"]),
        "casing_cut": _spawn("Ammo_ChamberCasing_Cut", ammo_meshes["casing_cut"], add_sol=True),
        "casing_eject": _spawn("Ammo_SpentCasing_Eject", ammo_meshes["casing_full"]),
        "powder_charge": _spawn("Ammo_PackedPowder", ammo_meshes["powder"]),
    }


def _animate_internals(fg: dict[str, Any], mag: dict[str, Any], dummy: dict[str, Any], mats: dict[str, Any]) -> None:
    tf, (sx0, sy0, sz0), sp_l0 = C.TOTAL_FRAMES, C.SEAR_LATCH_POS, float(fg["striker_sp_l0"])
    stack_ry = -(float(mag["mag_tilt"]) + math.radians(9.0))
    mag["casing_cut"].location = (C.CHAMBER_X, 0.0, 0.0)
    mag["powder_charge"].location = (C.CHAMBER_X, 0.0, 0.0)
    for f in SA.collect_adaptive_keyframes(tf, base_step=4, dense_windows=_DENSE_WINS):
        ff = float(f)
        sdx, tp, sx = C.slide_x(ff), C.trigger_pull_deg(ff), C.striker_x(ff)
        fg["tbar_rig"].location = (-0.0034 * (tp / 24.0), 0.0, C.sear_drop_m(ff) * 0.55); fg["tbar_rig"].keyframe_insert("location", frame=f)
        fg["sear_rig"].location = (sx0, sy0, sz0 + C.sear_drop_m(ff)); fg["sear_rig"].keyframe_insert("location", frame=f)
        fg["striker_rig"].location = (sx, 0.0, C.STRIKER_Z); fg["striker_rig"].keyframe_insert("location", frame=f)
        fg["striker_sp"].scale = (SA.clamp(max(0.007, (sx - 0.012) - (sdx - 0.0365)) / sp_l0, 0.36, 1.55), 1.0, 1.0); fg["striker_sp"].keyframe_insert("scale", frame=f)
        ext_flick = 16.0 * SA.recoil_impulse(ff - float(C.EV["casing_eject"]) + 4.0, peak_frame=5.0, settle_frames=18.0)
        fg["ext_rig"].rotation_euler = (0.0, 0.0, math.radians(-ext_flick)); fg["ext_rig"].keyframe_insert("rotation_euler", frame=f)

        bx = C.bullet_x(ff)
        mag["bullet_hero"].location = (bx, C.BORE_Y, C.BORE_Z); mag["bullet_hero"].keyframe_insert("location", frame=f)
        mag["bullet_hero"].rotation_euler = (max(0.0, bx - C.BULLET_SEAT_X) * (2.0 * math.pi / _RIFLING_TWIST_M), 0.0, 0.0); mag["bullet_hero"].keyframe_insert("rotation_euler", frame=f)

        _, cloc, crot = C.spent_casing_pose(ff)
        mag["casing_eject"].location = cloc; mag["casing_eject"].keyframe_insert("location", frame=f)
        mag["casing_eject"].rotation_euler = crot; mag["casing_eject"].keyframe_insert("rotation_euler", frame=f)

        u_mag = C.mag_follower_u(ff)
        mag["zz_spring"].scale = (1.0, 1.0, 1.0 + 0.62 * u_mag); mag["zz_spring"].keyframe_insert("scale", frame=f)
        mag["follower"].location = (0.0, 0.0, 0.0415 + 0.022 * u_mag); mag["follower"].keyframe_insert("location", frame=f)
        for idx, r_obj in enumerate(mag["stack_rounds"]):
            r_obj.location, r_obj.rotation_euler = (-0.0028, 0.0, 0.0505 + idx * 0.0118 + 0.022 * u_mag), (0.0, stack_ry, 0.0)
            r_obj.keyframe_insert("location", frame=f)
        nloc, npitch = C.next_round_pose(ff)
        mag["next_round"].location = nloc; mag["next_round"].keyframe_insert("location", frame=f)
        mag["next_round"].rotation_euler = (0.0, -math.radians(npitch), 0.0); mag["next_round"].keyframe_insert("rotation_euler", frame=f)

        hloc, hrot = C.dummy_hat_pose(ff)
        hx, hy, hz, yaw0 = *C.DUMMY_HAT_REST_POS, math.radians(C.DUMMY_YAW_DEG)
        dx, dy, dz = hloc[0] - hx, hloc[1] - hy, hloc[2] - hz
        cy, sy = math.cos(-yaw0), math.sin(-yaw0)
        dummy["cap"].location = (dx * cy - dy * sy, dx * sy + dy * cy, dz); dummy["cap"].keyframe_insert("location", frame=f)
        dummy["cap"].rotation_euler = (hrot[0], hrot[1], hrot[2] - yaw0); dummy["cap"].keyframe_insert("rotation_euler", frame=f)
        dt_bonk = ff - float(C.EV["dummy_hat_bonk"])
        wobble = 0.0 if dt_bonk <= 0.0 else (2.2 * math.exp(-0.036 * dt_bonk) * math.sin(0.18 * dt_bonk))
        dummy["bust_rig"].rotation_euler = (math.radians(wobble), 0.0, 0.0); dummy["bust_rig"].keyframe_insert("rotation_euler", frame=f)

    # Hide bullet cleanly during ejection/magazine beats (f=661..1455) so ZERO stray speck sits behind port at f=945!
    SA.keyframe_visibility(mag["casing_cut"], [(1, 698)], total_frames=tf)
    SA.keyframe_visibility(mag["powder_charge"], [(1, 562)], total_frames=tf)
    SA.keyframe_visibility(mag["casing_eject"], [(699, 1060)], total_frames=tf)
    SA.keyframe_visibility(mag["bullet_hero"], [(1, 660), (1456, 1590)], total_frames=tf)
    for ob in (fg["tbar_rig"], fg["sear_rig"], fg["striker_rig"], fg["striker_sp"], fg["ext_rig"], mag["bullet_hero"], mag["casing_eject"], mag["zz_spring"], mag["follower"], mag["next_round"], dummy["cap"], dummy["bust_rig"], *mag["stack_rounds"]):
        SA.set_fcurve_interp(ob, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))

    # Animate powder granule AgX molten amber-gold ignition wave sweeping +X across f=315..420 (peak bright at f=336!)
    m_pow = mats.get("powder_granules")
    if m_pow and m_pow.use_nodes and (wv := m_pow.node_tree.nodes.get("IgniteWave")) is not None:
        for f, val in ((1, 0.0), (314, 0.0), (324, 0.32), (336, 0.68), (355, 1.05), (420, 1.20), (555, 1.25), (tf, 0.0)):
            wv.outputs[0].default_value = val
            wv.outputs[0].keyframe_insert("default_value", frame=f)

    # Sequential diegetic warm amber-gold Fresnel rim pulses (`peak=1.6..2.5`, `base=0.0`) on each mechanism in order!
    pulse_sched = (
        ("hi_trigger_poly", 8, 36, 125, 1.6), ("hi_trigger", 8, 36, 125, 1.8),
        ("hi_sear", 115, 136, 175, 2.0), ("hi_striker", 185, 236, 255, 1.9),
        ("hi_extractor", 895, 940, 978, 2.5), ("hi_mag_spring", 1140, 1185, 1235, 1.8),
        ("hi_recoil_spring", 1290, 1345, 1390, 1.8),
    )
    for mkey, f0, fp, f1, pk in pulse_sched:
        mat = mats.get(mkey)
        if mat and mat.use_nodes and (pv := mat.node_tree.nodes.get("Pulse_Emit")) is not None:
            SA.animate_highlight_pulse(pv, f0, fp, f1, peak_val=pk, base_val=0.0)


def build_hero_pistol_internals(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], body: dict[str, Any]) -> dict[str, Any]:
    """Assemble sculpted firing group, cutaway primer+granules, Curve zigzag mag, highlights & Beat-4 range dummy."""
    ammo_meshes = _load_9mm_cartridge_meshes(mats)
    fg = _build_firing_group(col, mats, body["root"], body["slide_rig"])
    mag = _build_magazine_and_ammo(col, mats, body["root"], ammo_meshes)
    dummy = RD.build_range_dummy_and_cap(col, mats, local_roots)
    _animate_internals(fg, mag, dummy, mats)
    return {"firing": fg, "magazine": mag, "dummy": dummy}
