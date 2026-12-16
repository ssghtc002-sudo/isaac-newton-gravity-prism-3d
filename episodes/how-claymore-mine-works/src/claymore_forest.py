"""claymore_forest.py — Real Staged Scots Pine GLB Forest, Compact Sandbag Revetment & Torn Crater (<= 260 lines)."""
from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import claymore_contract as C
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def _mesh_obj(name: str, bm: Any, col: Any, mats: list[Any], loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    if smooth and me.polygons:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.update()
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    col.objects.link(obj)
    return obj


def _tune_pine_glb_materials(root: Any) -> None:
    """Lift needle albedo (1.75) + 0.45 translucency + 0.45 shadow-ray transmission, and warm bark albedo (1.80)."""
    seen: set[int] = set()
    for cur in [root, *root.children_recursive]:
        if cur.type != "MESH" or cur.data is None:
            continue
        for slot in cur.material_slots:
            mat = slot.material
            if not (mat and mat.use_nodes and mat.node_tree) or id(mat) in seen:
                continue
            seen.add(id(mat))
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            if bsdf is None:
                continue
            has_alpha = "Alpha" in bsdf.inputs and bsdf.inputs["Alpha"].is_linked
            low_n, low_m = cur.name.lower(), mat.name.lower()
            is_bark = (not has_alpha) and any(k in low_n or k in low_m for k in ("trunk", "bark"))
            is_needle = has_alpha or (
                not is_bark and any(k in low_n or k in low_m for k in ("needle", "leaf", "plant", "foliage", "branch", "pine", "crown"))
            )
            col_sock = None
            if bsdf.inputs["Base Color"].is_linked:
                lk = bsdf.inputs["Base Color"].links[0]
                src = lk.from_socket
                nt.links.remove(lk)
                hsv = nt.nodes.new("ShaderNodeHueSaturation")
                if is_needle:
                    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.498, 1.12, 2.35
                else:
                    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.484, 1.24, 1.52
                nt.links.new(src, hsv.inputs["Color"])
                nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
                col_sock = hsv.outputs["Color"]
            if is_bark and col_sock is not None:
                tc_b, ns_b, bp_b = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
                ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value, ns_b.inputs["Roughness"].default_value = 18.0, 8.0, 0.74
                bp_b.inputs["Strength"].default_value, bp_b.inputs["Distance"].default_value = 0.52, 0.012
                nt.links.new(tc_b.outputs["Object"], ns_b.inputs["Vector"]); nt.links.new(ns_b.outputs["Fac"], bp_b.inputs["Height"])
                if bsdf.inputs["Normal"].is_linked: nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, bp_b.inputs["Normal"])
                nt.links.new(bp_b.outputs["Normal"], bsdf.inputs["Normal"])
            if "Sheen Weight" in bsdf.inputs and not bsdf.inputs["Sheen Weight"].is_linked:
                bsdf.inputs["Sheen Weight"].default_value = 0.02
            if "Specular IOR Level" in bsdf.inputs and not bsdf.inputs["Specular IOR Level"].is_linked:
                bsdf.inputs["Specular IOR Level"].default_value = 0.16
            if is_needle and "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = max(0.60, float(bsdf.inputs["Roughness"].default_value))
            if is_needle and out is not None:
                alpha_sock = bsdf.inputs["Alpha"].links[0].from_socket if has_alpha else None
                if alpha_sock is not None:
                    nt.links.remove(bsdf.inputs["Alpha"].links[0])
                    bsdf.inputs["Alpha"].default_value = 1.0
                trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
                if col_sock is not None:
                    nt.links.new(col_sock, trans.inputs["Color"])
                if bsdf.inputs["Normal"].is_linked:
                    nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, trans.inputs["Normal"])
                mx_t = nt.nodes.new("ShaderNodeMixShader")
                mx_t.inputs["Fac"].default_value = 0.62
                nt.links.new(bsdf.outputs["BSDF"], mx_t.inputs[1])
                nt.links.new(trans.outputs["BSDF"], mx_t.inputs[2])
                tr = nt.nodes.new("ShaderNodeBsdfTransparent")
                surf_sock = mx_t.outputs["Shader"]
                if alpha_sock is not None:
                    mx_a = nt.nodes.new("ShaderNodeMixShader")
                    nt.links.new(alpha_sock, mx_a.inputs["Fac"])
                    nt.links.new(tr.outputs["BSDF"], mx_a.inputs[1])
                    nt.links.new(surf_sock, mx_a.inputs[2])
                    surf_sock = mx_a.outputs["Shader"]
                # Mix 0.88 Transparent BSDF on Shadow Rays to eliminate pitch-black hillside stripe & canopy shadow void
                lp, mul_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMixShader")
                mul_s.operation, mul_s.inputs[1].default_value = "MULTIPLY", 0.88
                nt.links.new(lp.outputs["Is Shadow Ray"], mul_s.inputs[0])
                nt.links.new(mul_s.outputs["Value"], mx_s.inputs["Fac"])
                nt.links.new(surf_sock, mx_s.inputs[1])
                nt.links.new(tr.outputs["BSDF"], mx_s.inputs[2])
                nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])


def _dup_tree(col: Any, src: Any, name: str, loc: Vector, yaw_deg: float, scale: float, z_ratio: float = 0.68) -> Any:
    """Instance imported Scots pine hierarchy with natural sturdy trunk & full lower crown (ZERO skinny poles!)."""
    dup = bpy.data.objects.new(name, None)
    dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.2
    dup.location = loc
    dup.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    dup.scale = (scale * 1.22, scale * 1.22, scale * z_ratio)
    col.objects.link(dup)

    def _clone(p_src: Any, p_dst: Any) -> None:
        for ch in p_src.children:
            cp = ch.copy()
            cp.name, cp.parent = f"{name}_{ch.name}", p_dst
            col.objects.link(cp)
            _clone(ch, cp)

    _clone(src, dup)
    return dup


def build_scots_pine_forest(col: Any, mats: dict[str, Any], terrain_fn: Any) -> list[Any]:
    """Instance real staged alpha-cutout Scots pine GLB (`pine_tree_range.glb`) with sturdy trunks & lush lower crowns."""
    _ = mats
    glb_path = _ASSETS_DIR / "pine_tree_range.glb"
    if not glb_path.is_file():
        glb_path = _ASSETS_DIR / "pine_tree_scots.glb"
    if not glb_path.is_file():
        raise FileNotFoundError(f"Missing real conifer asset: {glb_path}")

    placements: tuple[tuple[str, float, float, float, float], ...] = (
        ("Pine_North_01", -11.4,  7.4,  22.0, 0.88), ("Pine_North_02",  -7.8,  7.4,  84.0, 0.86),
        ("Pine_North_03",  -4.8,  9.6, 148.0, 0.90), ("Pine_North_04",  -1.8, 10.2, 212.0, 0.88),
        ("Pine_North_05",   1.4, 10.6, 276.0, 0.92), ("Pine_North_06",   4.8, 11.0,  42.0, 0.88),
        ("Pine_North_07",   8.2, 10.4, 118.0, 0.94), ("Pine_North_08",  11.6,  8.0, 194.0, 0.90),
        ("Pine_Ridge_01", -14.0, 12.6,  35.0, 1.00), ("Pine_Ridge_02", -10.4, 13.4, 108.0, 0.96),
        ("Pine_Ridge_03",  -7.0, 12.8, 172.0, 1.04), ("Pine_Ridge_04",  -3.6, 13.8, 245.0, 0.98),
        ("Pine_Ridge_05",  -0.2, 13.2,  64.0, 1.04), ("Pine_Ridge_06",   3.2, 14.0, 132.0, 1.00),
        ("Pine_Ridge_07",   6.6, 13.4, 206.0, 1.00), ("Pine_Ridge_08",  10.0, 13.8, 288.0, 1.04),
        ("Pine_Ridge_09",  13.4, 12.4,  50.0, 1.00), ("Pine_Ridge_10",  16.4, 11.0, 165.0, 1.02),
        ("Pine_Crest_01", -11.8, 17.6,  14.0, 1.12), ("Pine_Crest_02",  -7.8, 18.2,  92.0, 1.10),
        ("Pine_Crest_03",  -3.8, 17.8, 180.0, 1.14), ("Pine_Crest_04",   0.2, 18.4, 258.0, 1.08),
        ("Pine_Crest_05",   4.2, 18.0,  76.0, 1.12), ("Pine_Crest_06",   8.4, 17.4, 148.0, 1.10),
        ("Pine_Crest_07",  12.6, 16.6, 224.0, 1.12),
        ("Pine_East_01",   11.2,  5.2,  32.0, 0.92), ("Pine_East_02",   12.0,  1.6, 118.0, 0.96),
        ("Pine_East_03",   11.8, -2.2, 204.0, 0.90), ("Pine_East_04",   11.2, -5.8, 290.0, 0.88),
        ("Pine_East_05",   15.6,  6.4,  58.0, 1.06), ("Pine_East_06",   16.2,  2.6, 142.0, 1.08),
        ("Pine_East_07",   16.0, -1.2, 226.0, 1.04), ("Pine_East_08",   15.2, -5.0, 312.0, 1.00),
        ("Pine_West_01",   -8.8,  4.2,  66.0, 0.90), ("Pine_West_02",   -9.8, -2.8, 158.0, 0.92),
        ("Pine_West_03",   -8.8, -4.4, 244.0, 0.86), ("Pine_West_04",  -12.8,  5.8,  28.0, 1.02),
        ("Pine_West_05",  -13.2,  3.6, 120.0, 1.06), ("Pine_West_06",  -12.6, -3.2, 212.0, 0.98),
        ("Sapling_01",     -9.6, 10.0,  40.0, 0.64), ("Sapling_02",     -6.2, 10.4, 112.0, 0.66),
        ("Sapling_03",     -2.8, 10.8, 188.0, 0.62), ("Sapling_04",      0.8, 11.2, 260.0, 0.66),
        ("Sapling_05",      4.6, 11.4,  72.0, 0.64), ("Sapling_06",      8.4, 10.8, 146.0, 0.66),
        ("Sapling_07",     13.4,  4.2,  18.0, 0.66), ("Sapling_08",     13.8, -0.4,  94.0, 0.62),
        ("Sapling_09",     -7.4,  2.4, 176.0, 0.62), ("Sapling_10",    -10.4, -2.2, 244.0, 0.64),
    )
    # Lush low-crown conifer boughs dressing treeline bases & framing 1005, 1135 & 1460 naturally
    underbrush: tuple[tuple[str, float, float, float, float], ...] = (
        ("Underbrush_01", -6.4, 6.2,  32.0, 0.80), ("Underbrush_02", -3.4, 8.8, 114.0, 0.82),
        ("Underbrush_03", -0.8, 9.4, 205.0, 0.80), ("Underbrush_04",  2.4, 9.6,  68.0, 0.84),
        ("Underbrush_05",  5.6, 9.8, 156.0, 0.82), ("Underbrush_06",  8.8, 8.6, 248.0, 0.80),
        ("Underbrush_07", 10.2, 3.4,  90.0, 0.84), ("Underbrush_08",  9.8, -0.8, 182.0, 0.82),
        ("Underbrush_09", -7.8, 4.4, 128.0, 0.78), ("Underbrush_10", -9.2, 1.4, 214.0, 0.80),
    )

    nm0, x0, y0, yaw0, sc0 = placements[0]
    base = cc0.import_3d_asset(glb_path, root_name=nm0, collection=col, ground_z0=True)
    for ch in list(base.children_recursive):
        if ch.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(ch, do_unlink=True)
    base.location = Vector((x0, y0, terrain_fn(x0, y0) - 2.15))
    base.rotation_euler = Euler((0.0, 0.0, math.radians(yaw0)), "XYZ")
    base.scale = (sc0 * 1.22, sc0 * 1.22, sc0 * 0.68)
    _tune_pine_glb_materials(base)

    placed = [base]
    for nm, px, py, yaw, sc in placements[1:]:
        z_sink = 2.65 if nm.startswith("Sapling_") else 2.15
        placed.append(_dup_tree(col, base, nm, Vector((px, py, terrain_fn(px, py) - z_sink)), yaw, sc))
    for nm, px, py, yaw, sc in underbrush:
        placed.append(_dup_tree(col, base, nm, Vector((px, py, terrain_fn(px, py) - 3.45)), yaw, sc, z_ratio=0.62))
    return placed


def _add_compact_sandbag(
    bm: Any, center: Vector, length_y: float, depth_x: float, height_z: float,
    rot_eul: Euler, seed: float, sag_fac: float = 0.18, subdiv: int = 3,
) -> None:
    """Append one heavy slumped organic burlap sandbag (smooth natural folds, ZERO sharp faceted ridges in 0078)."""
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    rot, hx, hy, hz = rot_eul.to_matrix().to_4x4(), depth_x * 0.5, length_y * 0.5, height_z * 0.5
    for v in ret["verts"]:
        p = v.co
        ax, ay = abs(p.x), abs(p.y)
        sq_xy = 1.0 + 0.24 * (1.0 - min(1.0, abs(ax - ay)))
        belly = 1.0 + 0.22 * max(0.0, -p.z) - 0.12 * max(0.0, p.z)
        ear = 1.0 + 0.16 * (ay * ay) * (ax * ax)
        end_pinch = 1.0 - 0.28 * (ay ** 3.0)
        flat_z = 0.68 if p.z < 0.0 else 0.96
        sag = -sag_fac * (1.0 - ay * ay) * max(0.0, p.z)
        crease = 1.0 + 0.055 * math.sin(p.y * 6.8 + seed) * math.cos(p.x * 5.8 - seed * 0.7) + 0.028 * math.sin(p.z * 8.5 + seed * 1.4)
        v.co = center + (rot @ Vector((p.x * hx * sq_xy * belly * ear * crease, p.y * hy * ear * crease, (p.z * hz * flat_z * end_pinch + sag * hz) * crease)))


def build_sandbag_barricade(col: Any, mats: dict[str, Any]) -> Any:
    """10-course heavily varied organic burlap barricade with silky smooth top-course folds & timber stakes."""
    bm, rng, row_h, bag_len = bmesh.new(), random.Random(709), 0.104, 0.44
    for course in range(10):
        zc, stagger = 0.048 + course * row_h, (bag_len * 0.48) if (course % 2 == 1) else 0.0
        x_layers = (C.BERM_X - 0.09, C.BERM_X + 0.11) if course <= 6 else (C.BERM_X - 0.01,)
        subd = 4 if course >= 7 else 3
        for li, xc in enumerate(x_layers):
            y = -1.04 + stagger * 0.55 + rng.uniform(-0.045, 0.045)
            while y <= 1.26:
                is_notch = (course == 9 and -0.44 <= y <= 0.26)
                bh = (0.112 if is_notch else 0.160) * rng.uniform(0.80, 1.22)
                dz = -0.072 if is_notch else rng.uniform(-0.028, 0.028)
                dx = rng.uniform(-0.052, 0.052) + (0.010 if course >= 8 else 0.0)
                bw = (0.28 if course <= 6 else 0.29) * rng.uniform(0.82, 1.20)
                bl = bag_len * rng.uniform(0.80, 1.22)
                eul = Euler((math.radians(rng.uniform(-10.5, 10.5)), math.radians(rng.uniform(-9.0, 9.0)), math.radians(rng.uniform(-14.5, 14.5))), "XYZ")
                _add_compact_sandbag(bm, Vector((xc + dx, y, zc + dz)), bl, bw, bh, eul, y * 13.0 + course * 5.0 + li, sag_fac=rng.uniform(0.18, 0.34), subdiv=subd)
                y += bag_len * rng.uniform(0.74, 0.88)
        for wy_i in range(2):
            wx, wy = C.BERM_X - 0.24 - wy_i * 0.32, 1.30 + wy_i * 0.17
            eul = Euler((math.radians(rng.uniform(-5.5, 5.5)), math.radians(rng.uniform(-4.5, 4.5)), math.radians(66.0 + rng.uniform(-9.0, 9.0))), "XYZ")
            _add_compact_sandbag(bm, Vector((wx, wy, zc)), 0.44 * rng.uniform(0.88, 1.14), 0.29, 0.158 * rng.uniform(0.86, 1.16), eul, wx * 7.0 + course, sag_fac=rng.uniform(0.14, 0.24), subdiv=3)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bags_obj = _mesh_obj("Env_SandbagBarricade_Hero", bm, col, [mats.get("burlap")], smooth=True)

    # Beat-4-only rear burlap sandbag backing behind single-layer upper courses 6-8 (seals sky slit in 1460; 0078 untouched!)
    bm_bk, rng_bk = bmesh.new(), random.Random(719)
    for course, z_bk in ((6, 0.675), (7, 0.775), (8, 0.855)):
        y = -1.02 + (0.20 if course % 2 == 0 else 0.0)
        while y <= 1.24:
            in_notch = (-0.48 <= y <= 0.30)
            if not (course == 8 and in_notch):
                eul = Euler((math.radians(rng_bk.uniform(-4.0, 4.0)), math.radians(rng_bk.uniform(-3.5, 3.5)), math.radians(rng_bk.uniform(-6.0, 6.0))), "XYZ")
                _add_compact_sandbag(bm_bk, Vector((C.BERM_X - 0.14, y, z_bk + rng_bk.uniform(-0.008, 0.008))), 0.48, 0.28, 0.165, eul, y * 9.0 + course * 3.0, sag_fac=0.14, subdiv=3)
            y += 0.34
    bmesh.ops.recalc_face_normals(bm_bk, faces=bm_bk.faces)
    bk_obj = _mesh_obj("Env_SandbagBarricade_UpperBackLayer", bm_bk, col, [mats.get("burlap")], smooth=True)
    SA.keyframe_visibility(bk_obj, [(1245, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    # Gentle graded earth apron packing base of sandbag fortification smoothly into Z=0 forest floor (SSOT C.berm_earth_z)
    bm_e = bmesh.new()
    bmesh.ops.create_grid(bm_e, x_segments=22, y_segments=28, size=1.0)
    uv_e = bm_e.loops.layers.uv.new("UVMap")
    for v in bm_e.verts:
        ux, uy = v.co.x, v.co.y
        px, py = C.BERM_X + 0.14 + ux * 0.72, 0.16 + uy * 1.65
        h_core = C.berm_earth_z(px, py)
        lump = 0.014 * math.sin(px * 8.5 + py * 6.5) * math.cos(py * 10.2 - px * 5.5) if h_core > 0.02 else 0.0
        v.co = Vector((px, py, max(-0.02, h_core + lump)))
    for f in bm_e.faces:
        for lp in f.loops: lp[uv_e].uv = (lp.vert.co.x * 0.34, lp.vert.co.y * 0.34)
    bmesh.ops.recalc_face_normals(bm_e, faces=bm_e.faces)
    _mesh_obj("Env_Berm_EarthFill", bm_e, col, [mats.get("forest_floor")], smooth=True)

    # Retaining timber stakes positioned cleanly tangent IN FRONT OF sandbag face (+0.345m; ZERO impaling!)
    bm_t = bmesh.new()
    for px, py, ph, pr, rx, ry in (
        (C.BERM_X + 0.348, -1.00, 1.02, 0.044,  2.2, -1.8), (C.BERM_X + 0.352, -0.54, 0.98, 0.045, -1.6,  2.0),
        (C.BERM_X + 0.346,  0.14, 1.06, 0.046,  1.5, -1.5), (C.BERM_X + 0.344,  0.74, 1.04, 0.045, -2.0,  1.6),
        (C.BERM_X + 0.320,  1.28, 0.99, 0.044,  2.2,  2.2), (C.BERM_X - 0.48,   1.62, 0.96, 0.043, -2.2, -1.8),
    ):
        m_p = Matrix.Translation((px, py, ph * 0.5 - 0.04)) @ Euler((math.radians(rx), math.radians(ry), px * 5.0), "XYZ").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=14, radius1=pr * 1.08, radius2=pr * 0.90, depth=ph, matrix=m_p)
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    _mesh_obj("Env_Berm_TimberPosts", bm_t, col, [mats.get("pine_bark")], smooth=True)
    return bags_obj


def build_scorch_crater(col: Any, mats: dict[str, Any]) -> Any:
    """Delegate scorched crater + low-profile debris build to `claymore_terrain_props`."""
    import claymore_terrain_props as CTP
    return CTP.build_scorch_crater(col, mats)


def build_sculpted_moss_boulders(col: Any, mats: dict[str, Any], terrain_fn: Any) -> list[Any]:
    """Delegate high-res smooth mossy boulder cluster build to `claymore_terrain_props`."""
    import claymore_terrain_props as CTP
    return CTP.build_sculpted_moss_boulders(col, mats, terrain_fn)


def build_wire_lane_micro_detail(col: Any, mats: dict[str, Any]) -> Any:
    """Delegate 3D twigs, pebbles & raised leaves near firing cable to `claymore_terrain_props`."""
    import claymore_terrain_props as CTP
    return CTP.build_wire_lane_micro_detail(col, mats)
