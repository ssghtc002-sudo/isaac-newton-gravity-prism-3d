"""hero_smoke_grenade.py — Hero AN-M18 Colored Smoke Grenade CNC Cutaway, Stencil & Internal Dye/Oxidizer Cake (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import hero_smoke_fuze as FUZE
import smoke_contract as C
import smoke_env
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
FONT_BOLD = Path(__file__).resolve().parent.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
VEC3 = tuple[float, float, float]


def _key_val(mat: Any, node_name: str, pairs: list[tuple[int, float]]) -> None:
    if mat and mat.use_nodes and mat.node_tree:
        n = mat.node_tree.nodes.get(node_name)
        if n is not None:
            sock = n.outputs[0]
            for f, v in pairs:
                sock.default_value = float(v)
                sock.keyframe_insert("default_value", frame=int(f))


def _mesh_from_bm(col: Any, name: str, bm: Any, mats_l: list[Any], smooth: bool = True, parent: Any = None, loc: VEC3 = (0.0, 0.0, 0.0)) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats_l:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.rotation_mode = "XYZ"
    obj.location = Vector(loc)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_arc_shell_bm(
    a_start_deg: float, a_end_deg: float, segs: int,
    r_out: float, r_in: float, z_profile: tuple[tuple[float, float], ...],
    green_band_z: float = 0.088, cap_ends: bool = True,
) -> Any:
    """Build smooth thick-walled CNC cylindrical arc shell with rolled crimp beads and distinct inner/outer/bevel slots."""
    bm = bmesh.new()
    nz = len(z_profile)
    # Rings[ang_idx][z_idx] = (outer_vert, inner_vert)
    rings: list[list[tuple[Any, Any]]] = []
    for i in range(segs + 1):
        a = math.radians(C.lerp(a_start_deg, a_end_deg, i / float(segs)))
        ca, sa = math.cos(a), math.sin(a)
        col_v: list[tuple[Any, Any]] = []
        for z, dr in z_profile:
            ro, ri = r_out + dr, r_in
            col_v.append((bm.verts.new((ro * ca, ro * sa, z)), bm.verts.new((ri * ca, ri * sa, z))))
        rings.append(col_v)

    for i in range(segs):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(nz - 1):
            z_mid = 0.5 * (z_profile[j][0] + z_profile[j + 1][0])
            fo = bm.faces.new((r0[j][0], r1[j][0], r1[j + 1][0], r0[j + 1][0]))
            fo.material_index = 1 if z_mid >= green_band_z else 0
            fi = bm.faces.new((r1[j][1], r0[j][1], r0[j + 1][1], r1[j + 1][1]))
            fi.material_index = 2
        # Top & bottom wall rims
        ft = bm.faces.new((r0[-1][0], r1[-1][0], r1[-1][1], r0[-1][1]))
        ft.material_index = 1
        fb = bm.faces.new((r1[0][0], r0[0][0], r0[0][1], r1[0][1]))
        fb.material_index = 0

    if cap_ends:
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            for j in range(nz - 1):
                quad = (ring[j][1], ring[j][0], ring[j + 1][0], ring[j + 1][1])
                fc = bm.faces.new(tuple(reversed(quad)) if rev else quad)
                fc.material_index = 3
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _add_canister_endcaps(bm: Any, r_disc: float) -> None:
    """Append bottom disc, top green lid, threaded neck collar & 4 circular top vent ports to canister bmesh."""
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=r_disc, radius2=r_disc, depth=0.0030, matrix=Matrix.Translation((0.0, 0.0, 0.0022)))
    for rad1, rad2, dep, loc, m_idx, segs in (
        (r_disc, r_disc, 0.0026, (0.0, 0.0, 0.1125), 1, 48),
        (0.0114, 0.0108, 0.0026, (0.0, 0.0, 0.1149), 3, 36),
        *[(C.VENT_HOLE_R + 0.0013, C.VENT_HOLE_R + 0.0009, 0.0014, (vx, vy, vz + 0.0004), 3, 28) for vx, vy, vz in C.VENT_PORTS],
        *[(C.VENT_HOLE_R, C.VENT_HOLE_R, 0.0016, (vx, vy, vz + 0.00055), 4, 28) for vx, vy, vz in C.VENT_PORTS],
    ):
        vset = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad1, radius2=rad2, depth=dep, matrix=Matrix.Translation(loc))["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = m_idx


def _build_canister_shells(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Build seamless 360-deg intact M18 shell (Beats 1 & 4) + CNC cutaway BackHalf & FrontDoor (Beats 2 & 3)."""
    z_prof = (
        (0.0005, 0.0006), (0.0028, 0.0008), (0.0046, 0.0000),
        (0.0875, 0.0000), (0.0882, 0.0001), (0.1105, 0.0000),
        (0.1124, 0.0008), (C.CAN_H, 0.0006),
    )
    mat_slots = [
        mats.get("canister_olive"), mats.get("canister_green_band"),
        mats.get("inner_steel_liner"), mats.get("cutaway_steel_bevel"),
        mats.get("cutaway_chamber_obsidian"),
    ]
    r_disc = C.CAN_R - C.CAN_WALL_T - 0.0005

    # 1. Seamless 360-deg intact canister exterior (f=1..399 & f=1264..1545 => ZERO vertical seam slit!)
    bm_full = _build_arc_shell_bm(0.0, 360.0, 64, C.CAN_R, C.CAN_R - C.CAN_WALL_T, z_prof, green_band_z=0.088, cap_ends=False)
    bmesh.ops.remove_doubles(bm_full, verts=list(bm_full.verts), dist=1e-5)
    _add_canister_endcaps(bm_full, r_disc)
    can_intact = _mesh_from_bm(col, "Hero_Smoke_Canister_Intact", bm_full, mat_slots, True, root)
    SA.keyframe_visibility(can_intact, [(1, 399), (1264, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)

    # 2. Cutaway rear 216-deg shell (f=400..1263) + Front 142-deg sliding CNC Door (f=400..415 & f=1248..1263)
    bm_back = _build_arc_shell_bm(-18.0, 198.0, 44, C.CAN_R, C.CAN_R - C.CAN_WALL_T, z_prof, green_band_z=0.088)
    _add_canister_endcaps(bm_back, r_disc)
    can_back = _mesh_from_bm(col, "Hero_Smoke_Canister_BackHalf", bm_back, mat_slots, True, root)
    SA.keyframe_visibility(can_back, [(400, 1263)], C.TOTAL_FRAMES)

    bm_front = _build_arc_shell_bm(-161.0, -19.0, 32, C.CAN_R, C.CAN_R - C.CAN_WALL_T, z_prof, green_band_z=0.088)
    can_front = _mesh_from_bm(col, "Hero_Smoke_Canister_FrontDoor", bm_front, mat_slots[:4], True, root)
    for f in sorted(set([1, 398, 399, 400, 408, 416, 424, 1240, 1248, 1256, 1263, 1264, 1266, C.TOTAL_FRAMES])):
        can_front.location = Vector((0.0, -0.068 * C.cutaway_state(float(f)), 0.0))
        can_front.keyframe_insert("location", frame=f)
    SA.keyframe_visibility(can_front, [(400, 415), (1248, 1263)], C.TOTAL_FRAMES)
    return {"canister_intact": can_intact, "canister_back": can_back, "canister_front": can_front}


def _build_curved_stencil(col: Any, mats: dict[str, Any], front_door: Any) -> Any:
    """Physical matte non-emissive stencil `'M18 // GOYAL S MO'` curved onto `-Y` exterior wall (`Emission = 0.0`)."""
    fc = bpy.data.curves.new("Hero_Smoke_Stencil_Curve", type="FONT")
    fc.body, fc.align_x, fc.align_y = C.BRAND_MARK, "CENTER", "CENTER"
    fc.size, fc.extrude, fc.bevel_depth = 0.0056, 0.00014, 0.00003
    if FONT_BOLD.is_file():
        fc.font = bpy.data.fonts.load(str(FONT_BOLD), check_existing=True)
    tmp = bpy.data.objects.new("_Tmp_Stencil_Font", fc)
    col.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.curves.remove(fc, do_unlink=True)
    bm_st = bmesh.new()
    bm_st.from_mesh(me)
    bmesh.ops.subdivide_edges(bm_st, edges=list(bm_st.edges), cuts=2, use_grid_fill=False)
    r_wrap, z_ctr = C.CAN_R + 0.00065, C.BRAND_LOCAL_OFFSET[2]
    for v in bm_st.verts:
        theta, r_v = v.co.x / r_wrap, r_wrap + v.co.z
        v.co = Vector((r_v * math.sin(theta), -r_v * math.cos(theta), z_ctr + v.co.y))
    if mats.get("canister_stencil") is not None:
        me.materials.append(mats["canister_stencil"])
    bm_st.to_mesh(me); bm_st.free()
    stencil = bpy.data.objects.new("Hero_Smoke_Stencil", me)
    stencil.rotation_mode, stencil.parent = "XYZ", front_door
    col.objects.link(stencil)
    SA.keyframe_visibility(stencil, [(1, 415), (1248, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    return stencil


def _build_baffle_plates(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Build 3 machined CNC cutaway steel baffle plates (lower retainer, upper plenum baffle, vent deflector)."""
    bm = bmesh.new()
    for z0, z1, r_in, r_out, notch in ((0.0866, 0.0882, 0.0076, 0.0282, 0.0), (0.0978, 0.0994, 0.0076, 0.0282, 0.0022), (0.1054, 0.1068, 0.0114, 0.0282, 0.0016)):
        segs, rings = 36, []
        for k in range(segs + 1):
            a = math.radians(C.lerp(-10.0, 190.0, k / float(segs)))
            ca, sa = math.cos(a), math.sin(a)
            ri = r_in + (notch * max(0.0, math.sin(a * 6.0)) if notch > 0.0 else 0.0)
            rings.append([bm.verts.new((r_out * ca, r_out * sa, z0)), bm.verts.new((r_out * ca, r_out * sa, z1)), bm.verts.new((ri * ca, ri * sa, z1)), bm.verts.new((ri * ca, ri * sa, z0))])
        for k in range(segs):
            r0, r1 = rings[k], rings[k + 1]
            for j in range(4):
                bm.faces.new((r0[j], r1[j], r1[(j + 1) % 4], r0[(j + 1) % 4])).material_index = 1 if j in (1, 2) else 0
        for r_end, rev in ((rings[0], True), (rings[-1], False)):
            bm.faces.new(tuple(reversed(r_end)) if rev else tuple(r_end)).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    baffles = _mesh_from_bm(col, "Hero_Smoke_Baffle_Plates", bm, [mats.get("inner_steel_liner"), mats.get("cutaway_steel_bevel")], True, root)
    SA.keyframe_visibility(baffles, [(398, 1263)], C.TOTAL_FRAMES)
    return baffles


def _build_vent_foil_seals(col: Any, mats: dict[str, Any], root: Any) -> list[Any]:
    """4 metallic foil burst-tape vent port seals on top cap that visibly bulge (f=835..911) & pop open at f=912!"""
    r_outer, n_rad, n_ang, seals = C.VENT_HOLE_R + 0.0007, 5, 4, []
    for idx, (vx, vy, vz) in enumerate(C.VENT_PORTS):
        bm, meta = bmesh.new(), []
        for p in range(4):
            a0, a1 = p * (math.pi * 0.5) + 0.03, (p + 1) * (math.pi * 0.5) - 0.03
            amid, grid = 0.5 * (a0 + a1), []
            for ir in range(n_rad + 1):
                rf = ir / float(n_rad)
                r = 0.00018 + (r_outer - 0.00018) * rf
                row = []
                for ia in range(n_ang + 1):
                    ang = C.lerp(a0, a1, ia / float(n_ang))
                    row.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), 0.0)))
                    meta.append((rf, ang, amid))
                grid.append(row)
            for ir in range(n_rad):
                for ia in range(n_ang):
                    bm.faces.new((grid[ir][ia], grid[ir + 1][ia], grid[ir + 1][ia + 1], grid[ir][ia + 1]))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        seal = _mesh_from_bm(col, f"Hero_Smoke_Vent_Foil_{idx}", bm, [mats.get("vent_foil_tape")], True, root, (vx, vy, vz + 0.00155))
        seal.shape_key_add(name="Basis", from_mix=False)
        sk_bulge, sk_burst = seal.shape_key_add(name="Bulge", from_mix=False), seal.shape_key_add(name="Burst", from_mix=False)
        for vi, (rf, ang, amid) in enumerate(meta):
            r = 0.00018 + (r_outer - 0.00018) * rf
            sk_bulge.data[vi].co = Vector((r * math.cos(ang), r * math.sin(ang), 0.0021 * (1.0 - rf * rf)))
            d_hinge, curl_ang = r_outer - r, math.radians(102.0) * (1.0 - rf * 0.35)
            r_new = r_outer - d_hinge * math.cos(curl_ang) + 0.0007 * (1.0 - rf)
            z_new = d_hinge * math.sin(curl_ang) + 0.0004 * (1.0 - rf)
            ang_sp = C.lerp(amid, ang, 0.72 + 0.28 * rf)
            sk_burst.data[vi].co = Vector((r_new * math.cos(ang_sp), r_new * math.sin(ang_sp), z_new))
        for f in sorted(set(list(range(835, 932, 2)) + [1, 830, 894, 910, 911, 912, 915, 922, 948, 1146, C.TOTAL_FRAMES])):
            u_bulge = C.smoothstep(835.0, 910.0, float(f)) * (1.0 - C.smoothstep(911.0, 914.0, float(f)))
            u_burst = C.smoothstep(911.0, 919.0, float(f))
            flut = 0.04 * math.sin(f * 0.85 + idx * 1.4) * u_burst if 918 <= f <= 1260 else 0.0
            sk_bulge.value, sk_burst.value = C.clamp(u_bulge, 0.0, 1.0), C.clamp(u_burst + flut, 0.0, 1.0)
            sk_bulge.keyframe_insert("value", frame=f); sk_burst.keyframe_insert("value", frame=f)
        seals.append(seal)
    return seals


def _build_internal_pyrotechnic_core(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Build Beat 2–3 cutaway internals: obsidian liner, baffle plates, starter cup, layered oxidizer/dye cake & central flue."""
    bm_ob = _build_arc_shell_bm(-14.0, 194.0, 36, 0.0296, 0.0290, ((0.0050, 0.0), (0.1105, 0.0)), green_band_z=9.0, cap_ends=False)
    for f in bm_ob.faces:
        f.material_index = 0
    obsidian = _mesh_from_bm(col, "Hero_Smoke_Obsidian_Liner", bm_ob, [mats.get("cutaway_chamber_obsidian")], True, root)
    SA.keyframe_visibility(obsidian, [(398, 1263)], C.TOTAL_FRAMES)

    baffles = _build_baffle_plates(col, mats, root)

    # Starter-Mix Ignition Cup seated cleanly between lower (0.0882) & upper (0.0978) baffle plates
    bm_sc = bmesh.new()
    bmesh.ops.create_cone(bm_sc, cap_ends=True, cap_tris=False, segments=36, radius1=0.0195, radius2=0.0210, depth=0.0076, matrix=Matrix.Translation((0.0, 0.0025, 0.0929)))
    for v in bm_sc.verts:
        if v.co.y < -0.0025:
            v.co.y = -0.0025
    bmesh.ops.bevel(bm_sc, geom=list(bm_sc.edges), offset=0.00045, segments=2, affect="EDGES", clamp_overlap=True)
    starter = _mesh_from_bm(col, "Hero_Smoke_Starter_Cup", bm_sc, [mats.get("starter_mix_cup")], True, root)
    SA.keyframe_visibility(starter, [(398, 1263)], C.TOTAL_FRAMES)

    # Layered Pressed KClO3/Sugar vs Emerald Organic-Dye Strata Cake (Z = 0.006..0.0858m, central flue r_in=0.0086m)
    z_ck = tuple((C.lerp(C.DYE_CAKE_Z[0], 0.0858, iz / 16.0), 0.00028 * math.sin(iz * math.pi * 0.75)) for iz in range(17))
    bm_ck = _build_arc_shell_bm(-6.0, 186.0, 44, 0.0276, 0.0086, z_ck, green_band_z=9.0, cap_ends=True)
    for v in bm_ck.verts:
        if v.co.y < 0.002 and 0.008 < v.co.z < 0.084:
            v.co.y += 0.00042 * (math.sin(v.co.x * 420.0 + v.co.z * 380.0) * math.cos(v.co.z * 510.0 - v.co.x * 290.0))
    bmesh.ops.recalc_face_normals(bm_ck, faces=list(bm_ck.faces))
    for f in bm_ck.faces:
        f.material_index = 0
    chem_cake = _mesh_from_bm(col, "Hero_Smoke_Chem_Cake", bm_ck, [mats.get("chem_cake_oxidizer")], True, root)
    SA.keyframe_visibility(chem_cake, [(398, 1263)], C.TOTAL_FRAMES)

    bf_pairs, bi_pairs = [(1, 0.086), (470, 0.086)], [(1, 0.0), (470, 0.0)]
    for f in sorted(set(list(range(475, 1260, 12)) + [C.EV["chem_burn_start"], 510, 688, 738, 948, 1146, 1256])):
        u_burn = C.smoothstep(float(C.EV["chem_burn_start"]), 1235.0, float(f))
        bf_pairs.append((f, C.lerp(0.086, 0.022, u_burn)))
        bi_pairs.append((f, C.smoke_mechanism_state(float(f))["chem_ember_glow"]))
    _key_val(mats.get("chem_cake_oxidizer"), "Burn_Front_Z", bf_pairs)
    _key_val(mats.get("chem_cake_oxidizer"), "Burn_Ember_Intensity", bi_pairs)

    # Central Perforated Starter/Flue Liner Sleeve (r = 0.0066..0.0080m, cleanly framing central vapor flue!)
    bm_dp = _build_arc_shell_bm(-6.0, 186.0, 28, 0.0080, 0.0066, ((0.008, 0.0), (0.047, 0.0), (0.0856, 0.0)), green_band_z=9.0, cap_ends=True)
    for f in bm_dp.faces:
        f.material_index = 0
    dye_matrix = _mesh_from_bm(col, "Hero_Smoke_Dye_Pellet_Matrix", bm_dp, [mats.get("dye_pellet_matrix")], True, root)
    SA.keyframe_visibility(dye_matrix, [(398, 1263)], C.TOTAL_FRAMES)

    sf_pairs, si_pairs = [(1, 0.085), (675, 0.085)], [(1, 0.0), (675, 0.0)]
    for f in sorted(set(list(range(680, 1260, 12)) + [C.EV["dye_sublimate"], 738, 912, 948, 1146, 1256])):
        u_subl = C.smoothstep(float(C.EV["dye_sublimate"]), 1235.0, float(f))
        sf_pairs.append((f, C.lerp(0.085, 0.024, u_subl)))
        si_pairs.append((f, C.smoke_mechanism_state(float(f))["dye_sublimation"]))
    _key_val(mats.get("dye_pellet_matrix"), "Subl_Front_Z", sf_pairs)
    _key_val(mats.get("dye_pellet_matrix"), "Subl_Glow_Intensity", si_pairs)

    return {"obsidian": obsidian, "baffles": baffles, "starter_cup": starter, "chem_cake": chem_cake, "dye_matrix": dye_matrix}


def _place_secondary_crate_canister(col: Any, mats: dict[str, Any]) -> Any:
    """Place secondary intact `tactical_canister_grenade.glb` prop on the proving-yard ordnance crate."""
    path = ASSETS_DIR / "tactical_canister_grenade.glb"
    if not path.is_file():
        return None
    sec = cc0.import_3d_asset(path, root_name="Hero_Smoke_Secondary_Canister", collection=col, ground_z0=True)
    for o in (sec, *sec.children_recursive):
        FUZE._force_xyz(o)
        if o.type == "MESH" and "base" in o.name.lower():
            FUZE._set_mat(o, mats.get("canister_olive"))
    cx, cy, cz = smoke_env.PROVING_YARD_ANCHORS["crate_left_top"]
    sec.location = Vector((cx + 0.24, cy - 0.08, cz + 0.001))
    sec.rotation_euler = Euler((0.0, 0.0, math.radians(-38.0)), "XYZ")
    return sec


def build_hero_smoke_grenade(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble full hero AN-M18 Colored Smoke Grenade, GLB M201A1 fuze, 4 vent foil seals, baffle plates & strata core."""
    can_root = local_roots["canister"]
    can_root.rotation_mode = "XYZ"
    shells = _build_canister_shells(col, mats, can_root)
    vent_seals = _build_vent_foil_seals(col, mats, can_root)
    stencil = _build_curved_stencil(col, mats, shells["canister_front"])
    internals = _build_internal_pyrotechnic_core(col, mats, can_root)
    fuze_hw = FUZE.build_fuze_and_glove(col, mats, can_root)
    secondary = _place_secondary_crate_canister(col, mats)
    print("[Hero_M18] Built AN-M18 CNC cutaway + 4 bursting vent foil seals + 3 baffle plates + layered oxidizer/dye strata + 180-deg torsion striker.", flush=True)
    return {**shells, "vent_seals": vent_seals, "stencil": stencil, **internals, **fuze_hw, "secondary": secondary}
