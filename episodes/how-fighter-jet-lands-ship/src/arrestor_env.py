"""arrestor_env.py — Mode C -> Mode D -> Mode C Starboard-Island Nimitz Carrier Deck & Mk 7 Bay (Ep #17, <= 345 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import arrestor_contract as C
import arrestor_env_props as EP
import arrestor_island as ISL
import arrestor_mat_vfx as MV
import cc0_assets as cc0

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
VEC3 = tuple[float, float, float]


def _setup_world() -> Any:
    """Apply real 4K 32-bit `kloppenheim_06_puresky` late-afternoon open-ocean HDRI."""
    for res in ("4k", "2k"):
        local_exr = cc0.DEFAULT_CACHE_DIR / "hdris" / f"kloppenheim_06_puresky_{res}.exr"
        try:
            return cc0.apply_hdri_world("kloppenheim_06_puresky", res=res, strength=1.18, rot_z_deg=42.0, exr_path_override=local_exr if local_exr.is_file() else None)
        except Exception:  # noqa: BLE001
            continue
    world = bpy.context.scene.world or bpy.data.worlds.new("Carrier_LateAfternoon_Fallback")
    bpy.context.scene.world, world.use_nodes = world, True
    if (bg := next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)) is not None:
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.58, 0.56, 0.52, 1.0), 1.15
    return world


def _make_box(col: Any, name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat: Any, uv_scale: float = 0.25) -> Any:
    bm = bmesh.new()
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0), 1.0)))
    uv_l = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        n = face.normal
        for loop in face.loops:
            co = loop.vert.co
            u, v = (co.x, co.y) if abs(n.z) > 0.6 else ((co.y, co.z) if abs(n.x) > 0.6 else (co.x, co.z))
            loop[uv_l].uv = (u * uv_scale, v * uv_scale)
    me = bpy.data.meshes.new(name)
    if mat is not None: me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); col.objects.link(obj)
    return obj


def _build_flight_deck_and_markings(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build tapered Nimitz flight deck (`Y=-54.5..+14.8`, Starboard=-Y, Port=+Y), markings, catapult tracks & padeyes."""
    deck = EP.make_tapered_flight_deck(col, mats.get("flight_deck_nonskid"), C.STERN_LIP_X, C.DECK_Z)
    z0, z1 = C.DECK_Z + 0.001, C.DECK_Z + 0.004
    w_m, y_m, r_m, st_m = mats.get("deck_paint_white"), mats.get("deck_paint_yellow"), mats.get("deck_paint_red"), mats.get("catwalk_treadplate")
    markings: list[Any] = [
        _make_box(col, "Env_Carrier_SternRamp_Lip", C.STERN_LIP_X - 0.55, C.STERN_LIP_X, -54.5, 14.8, -1.65, -0.04, mats.get("carrier_hull_grey"), 0.22),
        EP.build_deck_padeyes(col, mats),
        *EP.build_carrier_freeboard_and_catwalk(col, mats),
    ]
    for i, x_s in enumerate(range(-26, 224, 9)):
        markings.append(_make_box(col, f"Env_Deck_CenterDash_{i:02d}", float(x_s), float(x_s + 5.4), -0.26, 0.26, z0, z1, w_m, 0.5))
    for side, sy in (("Port", 11.2), ("Stbd", -11.2)):
        markings.append(_make_box(col, f"Env_Deck_EdgeWhite_{side}", C.STERN_LIP_X + 1.0, 228.0, sy - 0.34, sy + 0.34, z0, z1, w_m, 0.4))
        markings.append(_make_box(col, f"Env_Deck_FoulYellow_{side}", C.STERN_LIP_X + 1.0, 228.0, sy + (0.65 if sy > 0 else -1.15), sy + (1.15 if sy > 0 else -0.65), z0, z1, y_m, 0.4))
    # Forward bow catapult tracks & jet blast deflector plates (visible in high f=1320!)
    for idx, cy in enumerate((-29.5, -17.5)):
        markings.append(_make_box(col, f"Env_Deck_CatTrack_{idx}", 228.0, 326.0, cy - 0.14, cy + 0.14, z0, z1 + 0.002, st_m, 0.8))
        markings.append(_make_box(col, f"Env_Deck_CatStripe_{idx}", 228.0, 326.0, cy - 0.55, cy - 0.32, z0, z1, y_m, 0.5))
        markings.append(_make_box(col, f"Env_Deck_JBD_{idx}", 216.0, 223.5, cy - 2.6, cy + 2.6, z0, z1 + 0.015, st_m, 0.6))
    for j, y_c in enumerate((-8.4, -4.2, 0.0, 4.2, 8.4)):
        markings.append(_make_box(col, f"Env_Deck_SternBar_{j:02d}", C.STERN_LIP_X + 0.6, C.STERN_LIP_X + 2.8, y_c - 1.1, y_c + 1.1, z0, z1, y_m, 0.5))
    for w_idx, wx in enumerate(C.WIRE_X, start=1):
        if w_idx == 1:
            for t_i, ty in enumerate((-9.8, -8.8, -7.8, 7.8, 8.8, 9.8)):
                markings.append(_make_box(col, f"Env_Deck_WireTick_W1_{t_i}", wx - 0.06, wx + 0.06, ty - 0.22, ty + 0.22, C.DECK_Z + 0.0005, C.DECK_Z + 0.0014, r_m, 0.6))
        else:
            bmat = y_m if w_idx == 3 else w_m
            markings.append(_make_box(col, f"Env_Deck_WireBand_W{w_idx}_L", wx - 0.32, wx + 0.32, 7.8, 10.4, z0, z1, bmat, 0.5))
            markings.append(_make_box(col, f"Env_Deck_WireBand_W{w_idx}_R", wx - 0.32, wx + 0.32, -10.4, -7.8, z0, z1, bmat, 0.5))
        for s_nm, fy in (("Port", 13.2), ("Stbd", -13.2)):
            markings.append(_make_box(col, f"Env_Deck_FairleadPlate_W{w_idx}_{s_nm}", wx - 0.85, wx + 0.85, fy - 0.55, fy + 0.55, -0.06, 0.002, st_m, 0.8))
    return {"deck": deck, "markings": markings}


def _build_ocean_and_wake(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=96, y_segments=96, size=1.0)
    uv_l = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x, y = 60.0 + v.co.x * 580.0, v.co.y * 580.0
        w = (0.42 * math.sin(x * 0.037 + y * 0.053 + 1.3 * math.sin(y * 0.019))
             + 0.28 * math.cos(x * 0.071 - y * 0.044 + 0.9 * math.cos(x * 0.023))
             + 0.19 * math.sin(x * 0.129 + y * 0.097 - 0.7 * math.sin(x * 0.041 - y * 0.033))
             + 0.13 * math.cos(-x * 0.183 + y * 0.151) + 0.08 * math.sin(x * 0.271 - y * 0.239))
        v.co = Vector((x, y, C.OCEAN_Z + w))
    for face in bm.faces:
        if face.normal.z < 0.0: face.normal_flip()
        for loop in face.loops: loop[uv_l].uv = (loop.vert.co.x * 0.02, loop.vert.co.y * 0.02)
    me = bpy.data.meshes.new("Env_Ocean_Horizon")
    if mats.get("ocean_water") is not None: me.materials.append(mats["ocean_water"])
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    ocean = bpy.data.objects.new("Env_Ocean_Horizon", me); col.objects.link(ocean)
    bm_w = bmesh.new(); bmesh.ops.create_grid(bm_w, x_segments=24, y_segments=12, size=1.0)
    for v in bm_w.verts: v.co = Vector((-146.0 + v.co.x * 114.0, -14.0 + v.co.y * 22.0, C.OCEAN_Z + 0.58))
    me_w = bpy.data.meshes.new("Env_Ocean_SternWake")
    if mats.get("ocean_wake_foam") is not None: me_w.materials.append(mats["ocean_wake_foam"])
    bm_w.to_mesh(me_w); bm_w.free()
    wake = bpy.data.objects.new("Env_Ocean_SternWake", me_w); col.objects.link(wake)
    return {"ocean": ocean, "wake": wake}


def _build_belowdeck_mk7_room(col: Any, mats: dict[str, Any]) -> list[Any]:
    blk, flr, mach = mats.get("bulkhead_steel"), mats.get("catwalk_treadplate"), mats.get("mk7_navy_machinery")
    x0, x1, y0, y1, z0 = 11.5, 39.0, -7.60, 5.80, C.MK7_FLOOR_Z
    parts: list[Any] = [
        _make_box(col, "Env_Mk7Room_Floor", x0, x1, y0, y1, z0 - 0.25, z0, flr, 0.55),
        _make_box(col, "Env_Mk7Room_Wall_BackPosY", x0, x1, y1, y1 + 0.35, z0 - 0.25, C.DECK_Z - 0.40, blk, 0.25),
        _make_box(col, "Env_Mk7Room_Wall_StbdNegY", x0, x1, y0 - 0.35, y0, z0 - 0.25, C.DECK_Z - 0.40, blk, 0.25),
        _make_box(col, "Env_Mk7Room_Wall_AftNegX", x0 - 0.35, x0, y0, y1 + 0.35, z0 - 0.25, C.DECK_Z - 0.40, blk, 0.25),
        _make_box(col, "Env_Mk7Room_Wall_FwdPosX", x1, x1 + 0.35, y0, y1 + 0.35, z0 - 0.25, C.DECK_Z - 0.40, blk, 0.25),
        _make_box(col, "Env_Mk7Room_MachineryPlinth", 16.2, 34.2, -0.95, 0.95, z0, -5.05, mach, 0.45),
        _make_box(col, "Env_Mk7Room_PlinthRail_L", 16.4, 34.0, -1.02, -0.84, -5.08, -4.94, mats.get("mk7_sheave_castiron"), 0.8),
        _make_box(col, "Env_Mk7Room_PlinthRail_R", 16.4, 34.0, 0.84, 1.02, -5.08, -4.94, mats.get("mk7_sheave_castiron"), 0.8),
        *EP.build_mk7_connected_piping(col, mats),
        *EP.build_mk7_floor_and_girders(col, mats),
    ]
    for idx, rx in enumerate(range(13, 39, 4)):
        fx = float(rx)
        parts.append(_make_box(col, f"Env_Mk7Room_Rib_Wall_{idx:02d}", fx - 0.14, fx + 0.14, y1 - 0.34, y1, z0, C.DECK_Z - 0.40, blk, 0.4))
        parts.append(_make_box(col, f"Env_Mk7Room_Rib_Stbd_{idx:02d}", fx - 0.14, fx + 0.14, y0, y0 + 0.34, z0, C.DECK_Z - 0.40, blk, 0.4))
    return parts


def _walk_meshes(root: Any) -> list[Any]:
    out, stack = [], [root]
    while stack:
        cur = stack.pop(); stack.extend(cur.children)
        if cur.type == "MESH" and cur.data is not None: out.append(cur)
    return out


def _assign_mat(obj: Any, mat: Any) -> None:
    if mat is None: return
    if obj.data.materials:
        for i in range(len(obj.data.materials)): obj.data.materials[i] = mat
    else:
        obj.data.materials.append(mat)


def _dup_root(col: Any, src: Any, name: str, loc: VEC3, rot_deg: VEC3, scale: float | VEC3 = 1.0) -> Any:
    dup = bpy.data.objects.new(name, None)
    dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.15
    dup.location, dup.scale = Vector(loc), (scale if isinstance(scale, tuple) else (scale, scale, scale))
    dup.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ"); col.objects.link(dup)
    def _clone(p_src: Any, p_dst: Any) -> None:
        for ch in p_src.children:
            cp = ch.copy(); cp.name, cp.parent, cp.hide_render, cp.hide_viewport = f"{name}_{ch.name}", p_dst, ch.hide_render, ch.hide_viewport
            col.objects.link(cp); _clone(ch, cp)
    _clone(src, dup)
    return dup


def _place_glb_group(col: Any, filename: str, specs: tuple[tuple[str, VEC3, VEC3, float | VEC3], ...], ground_z0: bool = True, override_mat: Any = None) -> list[Any]:
    path = ASSETS_DIR / filename
    if not path.is_file() or not specs: return []
    nm0, loc0, rot0, sc0 = specs[0]
    base = cc0.import_3d_asset(path, root_name=nm0, collection=col, ground_z0=ground_z0)
    base.location, base.scale = Vector(loc0), (sc0 if isinstance(sc0, tuple) else (sc0, sc0, sc0))
    base.rotation_euler = Euler(tuple(math.radians(a) for a in rot0), "XYZ")
    for m in _walk_meshes(base):
        if override_mat is not None: _assign_mat(m, override_mat)
        else:
            for slot in m.material_slots:
                bsdf = next((n for n in slot.material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (slot.material and slot.material.use_nodes and slot.material.node_tree) else None
                if bsdf is not None: MV.set_bsdf(bsdf, ((("Sheen Weight",), 0.02), (("Sheen Tint",), (0.05, 0.05, 0.06, 1.0))))
    return [base] + [_dup_root(col, base, nm, loc, rot, sc) for nm, loc, rot, sc in specs[1:]]


def _stage_exterior_and_belowdeck_glbs(col: Any, mats: dict[str, Any]) -> dict[str, list[Any]]:
    """Stage deep lower hull, STARBOARD (-Y) USS Nimitz CVN-68 island, starboard parked F-14s & Mk 7 GLBs."""
    cvn_list = _place_glb_group(col, "aircraft_carrier_cvn78_ford.glb", (("Env_Carrier_CVN78_Hull", (134.5, -18.0, -30.52), (0.0, 0.0, -90.0), (1.0, 1.0, 1.0)),))
    bpy.context.view_layer.update()
    for root in cvn_list:
        for m in _walk_meshes(root):
            bm_h = bmesh.new(); bm_h.from_mesh(m.data); mw = m.matrix_world
            dead = []
            for f in bm_h.faces:
                wvs = [mw @ v.co for v in f.verts]
                xs, ys, zs = [v.x for v in wvs], [v.y for v in wvs], [v.z for v in wvs]
                ov_bay = (max(xs) >= 8.0 and min(xs) <= 44.0 and max(ys) >= -16.0 and min(ys) <= 8.0 and max(zs) >= -7.0)
                out_hull = (min(ys) < -53.6 or max(ys) > 14.0 or min(xs) < -31.0 or max(xs) > 334.0)
                if max(zs) > -2.50 or ov_bay or out_hull: dead.append(f)
            if dead:
                bmesh.ops.delete(bm_h, geom=dead, context="FACES"); bm_h.to_mesh(m.data)
            bm_h.free()
            for idx, _ in enumerate(m.material_slots): m.data.materials[idx] = mats["carrier_hull_grey"]

    f14_lift = 1.05
    # Parked F-14s stationed on STARBOARD (-Y) parking apron (clear of hero jet exhaust/tails in f=1872 & clean in f=1320!)
    f14_list = _place_glb_group(col, "f14_tomcat_carrier_jet.glb", (
        ("Env_Parked_F14_01", (82.0, -25.5, C.DECK_Z + f14_lift), (0.0, 0.0, -55.0), 1.0),
        ("Env_Parked_F14_02", (104.0, -25.5, C.DECK_Z + f14_lift), (0.0, 0.0, -62.0), 1.0),
        ("Env_Parked_F14_03", (124.0, -27.5, C.DECK_Z + f14_lift), (0.0, 0.0, -52.0), 1.0),
    ))
    for root in f14_list:
        for m in _walk_meshes(root):
            nm_l = m.name.lower()
            if "afterburner" in nm_l:
                m.hide_render = m.hide_viewport = True; continue
            if "canopy" in nm_l: _assign_mat(m, mats["jet_canopy_glass"])
            elif m.material_slots:
                for idx, slot in enumerate(m.material_slots):
                    sn = slot.material.name.lower() if slot.material else ""
                    m.data.materials[idx] = mats["jet_canopy_glass"] if ("canopy" in sn or "glass" in sn) else (mats["jet_nozzle_titanium"] if "nozzle" in sn else mats["jet_airframe_grey"])
            else: _assign_mat(m, mats["jet_airframe_grey"])
    f14_gear, chocks = EP.add_parked_f14_gear_and_chocks(col, f14_list, mats, f14_lift)

    # Caged lamps along back +Y wall AND 2 subtle practicals on forward-starboard (-Y) girder lighting upper-right pit corner!
    lamps = _place_glb_group(col, "belowdeck_caged_lamp.glb", (
        ("Env_Mk7_CagedLamp_01", (17.5, 3.85, -2.55), (0.0, 0.0, 0.0), 1.15),
        ("Env_Mk7_CagedLamp_02", (22.2, 3.85, -2.55), (0.0, 0.0, 0.0), 1.15),
        ("Env_Mk7_CagedLamp_03", (27.0, 3.85, -2.55), (0.0, 0.0, 0.0), 1.15),
        ("Env_Mk7_CagedLamp_04", (32.0, 3.85, -2.55), (0.0, 0.0, 0.0), 1.15),
        ("Env_Mk7_CagedLamp_05", (32.2, -4.45, -2.45), (0.0, 0.0, 180.0), 1.05),
        ("Env_Mk7_CagedLamp_06", (36.2, -4.45, -2.45), (0.0, 0.0, 180.0), 1.05),
    ), ground_z0=False)
    patched_lamp_mats: set[str] = set()
    for root in lamps:
        for m in _walk_meshes(root):
            for idx, slot in enumerate(m.material_slots):
                mat_s = slot.material
                nm = f"{mat_s.name.lower() if mat_s else ''} {m.name.lower()}"
                if any(k in nm for k in ("glass", "bulb", "globe")):
                    m.data.materials[idx] = mats["worklight_tungsten"]; continue
                bsdf = next((n for n in mat_s.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat_s and mat_s.use_nodes and mat_s.node_tree) else None
                em_inp = bsdf.inputs.get("Emission Color") if bsdf is not None else None
                if bsdf is not None and em_inp is not None and em_inp.is_linked:
                    if mat_s.name not in patched_lamp_mats:
                        patched_lamp_mats.add(mat_s.name)
                        nt, em_src = mat_s.node_tree, em_inp.links[0].from_socket
                        nt.links.remove(em_inp.links[0])
                        warm_em = MV.mix_n(nt, "RGBA", 1.0, (0.0, 0.0, 0.0, 1.0), (1.0, 0.64, 0.24, 1.0), a_sock=em_src)
                        warm_em.node.blend_type = "MULTIPLY"; nt.links.new(warm_em, em_inp)
                        if (bc_inp := bsdf.inputs.get("Base Color")) is not None and bc_inp.is_linked:
                            bc_src = bc_inp.links[0].from_socket; nt.links.remove(bc_inp.links[0])
                            dk = MV.mix_n(nt, "RGBA", 1.0, (0.12, 0.13, 0.15, 1.0), (0.26, 0.28, 0.30, 1.0), a_sock=bc_src)
                            dk.node.blend_type = "MULTIPLY"; nt.links.new(dk, bc_inp)
                        MV.set_bsdf(bsdf, ((("Emission Strength",), 16.0), (("Metallic",), 0.78), (("Roughness",), 0.36)))
                else: m.data.materials[idx] = mats["mk7_sheave_castiron"]

    valves = _place_glb_group(col, "mk7_hydraulic_gate_valve.glb", (
        ("Env_Mk7_InlineValve_Aft", (17.58, 1.45, -3.85), (0.0, 0.0, 90.0), 1.35),
        ("Env_Mk7_InlineValve_Fwd", (24.65, 1.35, -5.28), (0.0, 0.0, 90.0), 1.35),
    ), ground_z0=False)
    for root in valves:
        for m in _walk_meshes(root):
            _assign_mat(m, mats["valve_safety_red"] if "handle" in m.name.lower() else mats["mk7_navy_machinery"])

    # USS Nimitz CVN-68 Island grounded firmly on STARBOARD (-Y) side of flight deck!
    isl_loc = (168.0, -37.5, C.DECK_Z - 0.65)
    island = _place_glb_group(col, "carrier_island_cvn68.glb", (("Env_Carrier_Island_CVN68", isl_loc, (0.0, 0.0, -90.0), 1.05),))
    for root in island:
        for m in _walk_meshes(root):
            if any(k in m.name.lower() for k in ("mast", "top")):
                m.hide_render = m.hide_viewport = True  # Replaced by open 3D lattice radar mast & slatted dishes!
            else:
                _assign_mat(m, mats["carrier_island_grey"])
    island.extend(ISL.dress_nimitz_island(col, isl_loc, mats, scale_fac=1.05))

    return {
        "carrier_cvn78": cvn_list, "carrier_island": island, "parked_f14": f14_list + f14_gear, "wheel_chocks": chocks, "belowdeck_lamps": lamps, "belowdeck_valves": valves,
        "belowdeck_pipes": _place_glb_group(col, "belowdeck_industrial_pipes.glb", (
            ("Env_Mk7_Pipes_Back01", (15.8, 5.05, C.MK7_FLOOR_Z), (0.0, 0.0, 0.0), 1.85), ("Env_Mk7_Pipes_Back02", (21.0, 5.05, C.MK7_FLOOR_Z), (0.0, 0.0, 0.0), 1.85),
            ("Env_Mk7_Pipes_Back03", (27.6, 5.05, C.MK7_FLOOR_Z), (0.0, 0.0, 0.0), 1.85), ("Env_Mk7_Pipes_Back04", (32.4, 5.05, C.MK7_FLOOR_Z), (0.0, 0.0, 0.0), 1.85),
            ("Env_Mk7_Pipes_High01", (21.5, 4.55, -3.20), (0.0, 90.0, 0.0), 1.75), ("Env_Mk7_Pipes_High02", (29.8, 4.55, -3.20), (0.0, 90.0, 0.0), 1.75),
        )),
        "belowdeck_gauges": _place_glb_group(col, "mk7_pressure_gauge.glb", (
            ("Env_Mk7_PressureGauge_01", (19.4, 1.95, -3.48), (0.0, 0.0, 180.0), 1.95), ("Env_Mk7_PressureGauge_02", (23.6, 1.95, -3.48), (0.0, 0.0, 180.0), 1.95),
        ), ground_z0=False),
    }


def _create_area(col: Any, name: str, loc: VEC3, tgt: VEC3, energy: float, color: VEC3, size: float, spread_deg: float = 95.0, spec_fac: float = 0.65, vis_glossy: bool = True, size_y: float | None = None) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, ("RECTANGLE" if size_y is not None else "DISK"), float(size)
    if size_y is not None: ld.size_y = float(size_y)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"): obj.visible_camera = False
    if hasattr(obj, "visible_glossy"): obj.visible_glossy = bool(vis_glossy)
    col.objects.link(obj)
    return obj


def _build_lights(col: Any) -> dict[str, Any]:
    """Mode C golden sun + port-side payoff key for stopped jet & starboard CVN-68 island + Mode D Mk 7 pools & pit fill."""
    sun_d = bpy.data.lights.new("Light_Carrier_GoldenSun", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 6.8, (1.0, 0.88, 0.68), math.radians(1.0)
    sun_o = bpy.data.objects.new("Light_Carrier_GoldenSun", sun_d)
    sun_o.rotation_euler = (-Vector((-0.44, -0.72, 0.53))).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    col.objects.link(sun_o)
    return {
        "sun": sun_o,
        "deck_sky_fill": _create_area(col, "Light_Deck_SkyFill", (18.0, -18.0, 22.0), (20.0, 0.0, 1.0), 1750.0, (0.78, 0.89, 1.0), 18.0, 120.0, 0.50, True),
        "deck_up_bounce": _create_area(col, "Light_Deck_UpBounce", (32.5, -9.0, 0.40), (32.5, 0.0, 2.2), 1450.0, (0.86, 0.91, 0.98), 85.0, 135.0, 0.22, False, 2.4),
        "stop_golden_fill": _create_area(col, "Light_Stop_GoldenFill", (120.0, 22.0, 16.0), (130.0, -2.0, 1.5), 1850.0, (1.0, 0.88, 0.70), 16.0, 115.0, 0.50, True),
        "stop_island_key": _create_area(col, "Light_Stop_IslandKey", (142.0, 14.0, 28.0), (168.0, -32.0, 14.0), 4200.0, (1.0, 0.88, 0.72), 24.0, 110.0, 0.35, False),
        "stop_up_bounce": _create_area(col, "Light_Stop_UpBounce", (128.0, 9.0, 0.40), (128.0, 0.0, 2.2), 820.0, (0.88, 0.90, 0.95), 32.0, 135.0, 0.18, False, 2.4),
        "mk7_xray_hero_rim": _create_area(col, "Light_Mk7_XRayHeroRim", (24.5, -2.6, -1.35), (24.5, 0.0, C.MK7_Z), 620.0, (0.62, 0.84, 1.0), 10.5, 92.0, 0.95, True, 2.2),
        "mk7_warm_key_1": _create_area(col, "Light_Mk7_WarmKey_Cyl", (19.5, -2.20, -2.15), (20.5, 0.0, C.MK7_Z), 680.0, (1.0, 0.68, 0.30), 1.45, 68.0, 0.92, True),
        "mk7_warm_key_2": _create_area(col, "Light_Mk7_WarmKey_Mid", (25.2, -2.20, -2.15), (25.4, 0.0, C.MK7_Z), 700.0, (1.0, 0.68, 0.30), 1.45, 68.0, 0.92, True),
        "mk7_warm_key_3": _create_area(col, "Light_Mk7_WarmKey_Sheave", (30.5, -2.20, -2.15), (29.5, 0.0, C.MK7_Z), 640.0, (1.0, 0.68, 0.30), 1.45, 68.0, 0.92, True),
        "mk7_cool_rim_1": _create_area(col, "Light_Mk7_CoolRim_Cyl", (21.5, 3.65, -2.85), (21.5, 0.0, C.MK7_Z), 480.0, (0.42, 0.78, 1.0), 2.20, 82.0, 0.95, True),
        "mk7_cool_rim_2": _create_area(col, "Light_Mk7_CoolRim_Sheave", (29.2, 3.65, -2.85), (28.5, 0.0, C.MK7_Z), 480.0, (0.42, 0.78, 1.0), 2.20, 82.0, 0.95, True),
        "mk7_cutaway_fill": _create_area(col, "Light_Mk7_CutawayFill", (21.2, -3.00, -3.70), (21.2, 0.0, C.MK7_Z), 280.0, (1.0, 0.74, 0.40), 1.70, 76.0, 0.88, True),
        "mk7_pit_corner_fill": _create_area(col, "Light_Mk7_PitCornerFill", (33.5, -3.40, -2.15), (36.8, -0.80, -4.30), 280.0, (1.0, 0.76, 0.46), 3.6, 108.0, 0.35, False),
        "mk7_fwd_pocket_fill": _create_area(col, "Light_Mk7_FwdPocketFill", (34.8, 0.60, -2.05), (37.8, 1.40, -4.10), 35.0, (1.0, 0.74, 0.40), 2.4, 115.0, 0.25, False),
        "mk7_catwalk_bounce": _create_area(col, "Light_Mk7_CatwalkBounce", (24.5, -2.8, -1.85), (24.5, 0.4, -6.1), 155.0, (0.68, 0.82, 1.0), 12.0, 120.0, 0.25, True, 4.4),
        "mk7_backwall_wash": _create_area(col, "Light_Mk7_BackwallWash", (24.0, 1.4, -3.15), (24.0, 5.4, -4.3), 145.0, (0.98, 0.76, 0.48), 12.0, 120.0, 0.30, True, 2.8),
    }


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble Starboard-Island Nimitz Carrier Flight Deck, Rolling Ocean & Open-Top X-Ray Below-Deck Mk 7 Bay."""
    _ = local_roots
    world, deck_d, ocean_d = _setup_world(), _build_flight_deck_and_markings(col, mats or {}), _build_ocean_and_wake(col, mats or {})
    mk7_room, props, lights = _build_belowdeck_mk7_room(col, mats or {}), _stage_exterior_and_belowdeck_glbs(col, mats or {}), _build_lights(col)
    print(f"[Env] Starboard-Island Nimitz Carrier ready: 4K HDRI + 367m tapered deck + {len(mk7_room)} bay parts + {sum(len(v) for v in props.values())} GLBs + {len(lights)} lights", flush=True)
    return {"world": world, "deck": deck_d["deck"], "markings": deck_d["markings"], "ocean": ocean_d["ocean"], "wake": ocean_d["wake"], "mk7_room": mk7_room, "props": props, "lights": lights, "deck_z": C.DECK_Z, "ocean_z": C.OCEAN_Z}
