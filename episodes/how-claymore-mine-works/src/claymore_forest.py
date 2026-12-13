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
                    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.496, 1.18, 2.15
                else:
                    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.488, 1.24, 2.35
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
                mx_t.inputs["Fac"].default_value = 0.58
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
                # Mix 0.82 Transparent BSDF on Shadow Rays to eliminate pitch-black hillside stripe & canopy void
                lp, mul_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMixShader")
                mul_s.operation, mul_s.inputs[1].default_value = "MULTIPLY", 0.82
                nt.links.new(lp.outputs["Is Shadow Ray"], mul_s.inputs[0])
                nt.links.new(mul_s.outputs["Value"], mx_s.inputs["Fac"])
                nt.links.new(surf_sock, mx_s.inputs[1])
                nt.links.new(tr.outputs["BSDF"], mx_s.inputs[2])
                nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])


def _dup_tree(col: Any, src: Any, name: str, loc: Vector, yaw_deg: float, scale: float) -> Any:
    """Instance imported Scots pine hierarchy sharing mesh datablocks cleanly."""
    dup = bpy.data.objects.new(name, None)
    dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.2
    dup.location = loc
    dup.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    dup.scale = (scale, scale, scale)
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
    """Instance real staged alpha-cutout Scots pine GLB (`pine_tree_range.glb`) across woodland hills."""
    _ = mats
    glb_path = _ASSETS_DIR / "pine_tree_range.glb"
    if not glb_path.is_file():
        glb_path = _ASSETS_DIR / "pine_tree_scots.glb"
    if not glb_path.is_file():
        raise FileNotFoundError(f"Missing real conifer asset: {glb_path}")

    # Real Blendkit Scots pine instances: lush layered woodland canopy across north/east/west hills,
    # keeping an open golden sun-corridor onto the 5 birch plywood silhouettes (X=3..7, Y=-3..+5)
    placements: tuple[tuple[str, float, float, float, float], ...] = (
        # Mid-range northern woodland edge behind clearing (Pine_North_03..07 pulled +1.8m in +Y for sunlit corridor)
        ("Pine_North_01", -11.4,  7.4,  22.0, 0.86), ("Pine_North_02",  -7.8,  7.2,  84.0, 0.82),
        ("Pine_North_03",  -4.8,  9.6, 148.0, 0.88), ("Pine_North_04",  -1.8, 10.2, 212.0, 0.84),
        ("Pine_North_05",   1.4, 10.6, 276.0, 0.90), ("Pine_North_06",   4.8, 11.0,  42.0, 0.85),
        ("Pine_North_07",   8.2, 10.4, 118.0, 0.92), ("Pine_North_08",  11.6,  8.0, 194.0, 0.88),
        # Dense ridge-crest & upper hill treeline (Y=12.0..18.8)
        ("Pine_Ridge_01", -14.0, 12.6,  35.0, 0.98), ("Pine_Ridge_02", -10.4, 13.4, 108.0, 0.95),
        ("Pine_Ridge_03",  -7.0, 12.8, 172.0, 1.02), ("Pine_Ridge_04",  -3.6, 13.8, 245.0, 0.96),
        ("Pine_Ridge_05",  -0.2, 13.2,  64.0, 1.04), ("Pine_Ridge_06",   3.2, 14.0, 132.0, 1.00),
        ("Pine_Ridge_07",   6.6, 13.4, 206.0, 0.98), ("Pine_Ridge_08",  10.0, 13.8, 288.0, 1.04),
        ("Pine_Ridge_09",  13.4, 12.4,  50.0, 0.98), ("Pine_Ridge_10",  16.4, 11.0, 165.0, 1.02),
        ("Pine_Crest_01", -11.8, 17.6,  14.0, 1.12), ("Pine_Crest_02",  -7.8, 18.2,  92.0, 1.10),
        ("Pine_Crest_03",  -3.8, 17.8, 180.0, 1.14), ("Pine_Crest_04",   0.2, 18.4, 258.0, 1.08),
        ("Pine_Crest_05",   4.2, 18.0,  76.0, 1.12), ("Pine_Crest_06",   8.4, 17.4, 148.0, 1.10),
        ("Pine_Crest_07",  12.6, 16.6, 224.0, 1.12),
        # Downrange eastern (+X) woodland backdrop behind the 5 birch silhouettes
        ("Pine_East_01",   11.2,  5.2,  32.0, 0.92), ("Pine_East_02",   12.0,  1.6, 118.0, 0.96),
        ("Pine_East_03",   11.8, -2.2, 204.0, 0.90), ("Pine_East_04",   11.2, -5.8, 290.0, 0.88),
        ("Pine_East_05",   15.6,  6.4,  58.0, 1.06), ("Pine_East_06",   16.2,  2.6, 142.0, 1.08),
        ("Pine_East_07",   16.0, -1.2, 226.0, 1.04), ("Pine_East_08",   15.2, -5.0, 312.0, 1.00),
        # Western (-X) pine backdrop behind soldier & sandbag berm (West_02/05 shifted clear of f=1460 left edge!)
        ("Pine_West_01",   -8.6,  3.8,  66.0, 0.88), ("Pine_West_02",   -9.8, -2.8, 158.0, 0.92),
        ("Pine_West_03",   -8.8, -4.4, 244.0, 0.86), ("Pine_West_04",  -12.8,  5.8,  28.0, 1.02),
        ("Pine_West_05",  -13.2,  3.6, 120.0, 1.06), ("Pine_West_06",  -12.6, -3.2, 212.0, 0.98),
        # Scaled understory conifer saplings (0.48..0.60x) filling lower slope foliage naturally
        ("Sapling_01",     -9.6, 10.0,  40.0, 0.54), ("Sapling_02",     -6.2, 10.4, 112.0, 0.58),
        ("Sapling_03",     -2.8, 10.8, 188.0, 0.52), ("Sapling_04",      0.8, 11.2, 260.0, 0.58),
        ("Sapling_05",      4.6, 11.4,  72.0, 0.55), ("Sapling_06",      8.4, 10.8, 146.0, 0.56),
        ("Sapling_07",     13.4,  4.2,  18.0, 0.58), ("Sapling_08",     13.8, -0.4,  94.0, 0.54),
        ("Sapling_09",     -7.2,  1.8, 176.0, 0.52), ("Sapling_10",    -10.4, -2.2, 244.0, 0.56),
    )

    nm0, x0, y0, yaw0, sc0 = placements[0]
    base = cc0.import_3d_asset(glb_path, root_name=nm0, collection=col, ground_z0=True)
    for ch in list(base.children_recursive):
        if ch.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(ch, do_unlink=True)
    base.location = Vector((x0, y0, terrain_fn(x0, y0) - 0.85))
    base.rotation_euler = Euler((0.0, 0.0, math.radians(yaw0)), "XYZ")
    base.scale = (sc0, sc0, sc0)
    _tune_pine_glb_materials(base)

    placed = [base]
    for nm, px, py, yaw, sc in placements[1:]:
        placed.append(_dup_tree(col, base, nm, Vector((px, py, terrain_fn(px, py) - 0.85)), yaw, sc))
    return placed


def _add_compact_sandbag(bm: Any, center: Vector, length_y: float, depth_x: float, height_z: float, rot_eul: Euler, seed: float) -> None:
    """Append one heavy slumped organic burlap sandbag (flat base, wide belly, pinched corner ears & sag)."""
    ret = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    rot, hx, hy, hz = rot_eul.to_matrix().to_4x4(), depth_x * 0.5, length_y * 0.5, height_z * 0.5
    for v in ret["verts"]:
        p = v.co
        ax, ay = abs(p.x), abs(p.y)
        sq_xy = 1.0 + 0.28 * (1.0 - min(1.0, abs(ax - ay)))
        belly = 1.0 + 0.20 * max(0.0, -p.z) - 0.12 * max(0.0, p.z)
        ear = 1.0 + 0.15 * (ay * ay) * (ax * ax)
        end_pinch = 1.0 - 0.26 * (ay ** 3.0)
        flat_z = 0.70 if p.z < 0.0 else 0.94
        sag = -0.12 * (1.0 - ay * ay) * max(0.0, p.z)
        crease = 1.0 + 0.075 * math.sin(p.y * 9.0 + seed) * math.cos(p.x * 7.5 - seed * 0.7) + 0.036 * math.sin(p.z * 11.0 + seed * 1.4)
        v.co = center + (rot @ Vector((p.x * hx * sq_xy * belly * ear * crease, p.y * hy * ear * crease, (p.z * hz * flat_z * end_pinch + sag * hz) * crease)))


def build_sandbag_barricade(col: Any, mats: dict[str, Any]) -> Any:
    """10-course slumped organic burlap barricade with lowered Frame-1 M57 foreground notch & gentle earth apron."""
    bm, rng, row_h, bag_len = bmesh.new(), random.Random(709), 0.104, 0.44
    for course in range(10):
        zc, stagger = 0.048 + course * row_h, (bag_len * 0.48) if (course % 2 == 1) else 0.0
        x_layers = (C.BERM_X - 0.07, C.BERM_X + 0.13) if course <= 6 else (C.BERM_X,)
        for li, xc in enumerate(x_layers):
            y = -1.04 + stagger * 0.55
            while y <= 1.26:
                is_notch = (course == 9 and -0.56 <= y <= -0.04)
                bh = (0.112 if is_notch else 0.160) * rng.uniform(0.94, 1.06)
                dz = -0.068 if is_notch else rng.uniform(-0.009, 0.009)
                dx = rng.uniform(-0.018, 0.018) + (0.010 if course >= 8 else 0.0)
                bw = (0.30 if course <= 6 else 0.31) * rng.uniform(0.94, 1.07)
                eul = Euler((math.radians(rng.uniform(-3.0, 3.0)), math.radians(rng.uniform(-3.2, 3.2)), math.radians(rng.uniform(-5.5, 5.5))), "XYZ")
                _add_compact_sandbag(bm, Vector((xc + dx, y, zc + dz)), bag_len * rng.uniform(0.94, 1.06), bw, bh, eul, y * 13.0 + course * 5.0 + li)
                y += bag_len * 0.82
        for wy_i in range(2):
            wx, wy = C.BERM_X - 0.24 - wy_i * 0.32, 1.30 + wy_i * 0.17
            eul = Euler((math.radians(rng.uniform(-2.5, 2.5)), math.radians(rng.uniform(-2.5, 2.5)), math.radians(66.0 + rng.uniform(-4.5, 4.5))), "XYZ")
            _add_compact_sandbag(bm, Vector((wx, wy, zc)), 0.44, 0.29, 0.158, eul, wx * 7.0 + course)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bags_obj = _mesh_obj("Env_SandbagBarricade_Hero", bm, col, [mats.get("burlap")], smooth=True)

    # Wide gentle graded earth apron packing the base of the sandbag fortification smoothly into Z=0 forest floor
    bm_e = bmesh.new()
    bmesh.ops.create_grid(bm_e, x_segments=22, y_segments=28, size=1.0)
    uv_e = bm_e.loops.layers.uv.new("UVMap")
    for v in bm_e.verts:
        ux, uy = v.co.x, v.co.y
        px, py = C.BERM_X + 0.16 + ux * 0.96, 0.16 + uy * 1.82
        ex, ey = max(0.0, 1.0 - (ux * 1.02) ** 2), max(0.0, 1.0 - (uy * 1.01) ** 2)
        h_core = 0.44 * (ex ** 1.75) * (ey ** 0.95)
        lump = 0.028 * math.sin(px * 8.5 + py * 6.5) * math.cos(py * 10.2 - px * 5.5)
        v.co = Vector((px, py, max(-0.02, h_core + lump * ex * ey - 0.014)))
    for f in bm_e.faces:
        for lp in f.loops: lp[uv_e].uv = (lp.vert.co.x * 0.34, lp.vert.co.y * 0.34)
    bmesh.ops.recalc_face_normals(bm_e, faces=bm_e.faces)
    _mesh_obj("Env_Berm_EarthFill", bm_e, col, [mats.get("forest_floor")], smooth=True)

    bm_t = bmesh.new()
    for px, py, ph, pr, rx, ry in (
        (C.BERM_X + 0.24, -1.02, 1.00, 0.045,  2.5, -2.0), (C.BERM_X + 0.25, -0.58, 0.96, 0.046, -1.8,  2.2),
        (C.BERM_X + 0.24,  0.14, 1.06, 0.048,  1.6, -1.5), (C.BERM_X + 0.23,  0.74, 1.03, 0.046, -2.2,  1.8),
        (C.BERM_X + 0.18,  1.28, 0.98, 0.045,  2.4,  2.5), (C.BERM_X - 0.48,  1.56, 0.96, 0.043, -2.5, -1.8),
    ):
        m_p = Matrix.Translation((px, py, ph * 0.5 - 0.04)) @ Euler((math.radians(rx), math.radians(ry), px * 5.0), "XYZ").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=12, radius1=pr * 1.08, radius2=pr * 0.90, depth=ph, matrix=m_p)
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    _mesh_obj("Env_Berm_TimberPosts", bm_t, col, [mats.get("pine_bark")], smooth=True)
    return bags_obj


def _make_opaque_soil_mat() -> Any:
    """Organic moist dirt-tinted forest loam material for smooth crater soil clods (NO black coal chunks)."""
    mat = bpy.data.materials.get("Mat_Claymore_Crater_Clods") or bpy.data.materials.new("Mat_Claymore_Crater_Clods")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, ns, ns2, mx, bp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeBump"))
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 24.0, 8.0, 0.74
    ns2.inputs["Scale"].default_value, ns2.inputs["Detail"].default_value = 110.0, 6.0
    mx.data_type, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", (0.032, 0.021, 0.013, 1.0), (0.098, 0.068, 0.040, 1.0)
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.72, 0.008
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.92, 0.06
    for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (tc.outputs["Object"], ns2.inputs["Vector"]), (ns.outputs["Fac"], mx.inputs[0]), (mx.outputs[2], bsdf.inputs["Base Color"]), (ns2.outputs["Fac"], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mat


def _make_torn_grass_mat() -> Any:
    mat = bpy.data.materials.get("Mat_Claymore_TornGrass") or bpy.data.materials.new("Mat_Claymore_TornGrass")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, ns, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMix"))
    ns.inputs["Scale"].default_value = 18.0
    mx.data_type, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", (0.042, 0.056, 0.022, 1.0), (0.115, 0.092, 0.038, 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.78, 0.14
    for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mx.inputs[0]), (mx.outputs[2], bsdf.inputs["Base Color"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mat


def build_scorch_crater(col: Any, mats: dict[str, Any]) -> Any:
    """Recessed scorched-earth blast pit + 36 smooth organic dirt-tinted soil clods (`subdiv=3`) & torn rim grass."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=48, y_segments=48, size=1.04)
    for v in bm.verts:
        r, ang = math.hypot(v.co.x, v.co.y), math.atan2(v.co.y, v.co.x)
        jag = 1.0 + 0.22 * math.sin(ang * 2.0 + 0.9) + 0.16 * math.cos(ang * 3.0 - 1.4) + 0.11 * math.sin(ang * 7.0 + r * 6.5 + 0.5)
        r_eff = r / max(0.62, jag)
        pit = -0.082 * math.exp(-((r_eff / 0.24) ** 2))
        rim_n = 0.56 + 0.27 * math.sin(ang * 2.0 - 0.6) + 0.17 * math.cos(ang * 3.0 + 1.9)
        rim = 0.020 * math.exp(-(((r_eff - 0.35) / 0.14) ** 2)) * max(0.20, min(1.0, rim_n))
        micro = 0.008 * math.sin(v.co.x * 19.0 + v.co.y * 13.0) * math.cos(v.co.y * 23.0 - v.co.x * 15.0) * math.exp(-((r - 0.32) / 0.28) ** 2)
        fade = max(0.0, 1.0 - C.smoothstep(0.54, 0.98, r))
        v.co.z = 0.002 + (pit + rim + micro) * fade
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _mesh_obj("Env_Claymore_ScorchCrater", bm, col, [mats.get("scorch_crater")], loc=(0.0, 0.0, 0.0), smooth=True)
    obj.visible_shadow = False
    SA.keyframe_visibility(obj, [(985, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    # 36 organic smooth dirt-tinted soil clods (subdivisions=3, smooth=True) embedded around crater rim
    bm_c, rng = bmesh.new(), random.Random(919)
    for i in range(36):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.22, 0.78) if i >= 8 else rng.uniform(0.14, 0.34)
        sz = rng.uniform(0.014, 0.028) if i < 16 else rng.uniform(0.026, 0.052)
        cx, cy = math.cos(ang) * rad, math.sin(ang) * rad
        sx, sy, sz_h = rng.uniform(0.80, 1.35), rng.uniform(0.75, 1.25), rng.uniform(0.32, 0.60)
        rot = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)), "XYZ").to_matrix()
        ret = bmesh.ops.create_icosphere(bm_c, subdivisions=3, radius=1.0)
        for v in ret["verts"]:
            p = rot @ v.co
            n = 1.0 + 0.26 * math.sin(p.x * 4.5 + i * 1.7) * math.cos(p.y * 5.2 - rad * 7.0) + 0.12 * math.sin(p.z * 9.5 + i)
            v.co = Vector((cx + p.x * sz * sx * n, cy + p.y * sz * sy * n, max(-0.004, sz * 0.16 + p.z * sz * sz_h * n)))
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    clods = _mesh_obj("Env_Claymore_CraterClods", bm_c, col, [_make_opaque_soil_mat()], loc=(0.0, 0.0, 0.0), smooth=True)
    SA.keyframe_visibility(clods, [(985, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    # Torn/singed grass & pine-tuft blades splayed radially outward along the blasted earth rim
    bm_g, rng_g = bmesh.new(), random.Random(1460)
    for _ in range(72):
        ang = rng_g.uniform(0.0, 2.0 * math.pi)
        rad = rng_g.uniform(0.34, 0.84)
        bx, by = math.cos(ang) * rad, math.sin(ang) * rad
        dx, dy = math.cos(ang + rng_g.uniform(-0.35, 0.35)), math.sin(ang + rng_g.uniform(-0.35, 0.35))
        tx, ty, bl, bw, bh = -dy, dx, rng_g.uniform(0.045, 0.110), rng_g.uniform(0.004, 0.008), rng_g.uniform(0.018, 0.052)
        v0 = bm_g.verts.new((bx - tx * bw, by - ty * bw, 0.002)); v1 = bm_g.verts.new((bx + tx * bw, by + ty * bw, 0.002))
        v2 = bm_g.verts.new((bx + dx * bl * 0.55 + tx * bw * 0.5, by + dy * bl * 0.55 + ty * bw * 0.5, bh * 0.82))
        v3 = bm_g.verts.new((bx + dx * bl * 0.55 - tx * bw * 0.5, by + dy * bl * 0.55 - ty * bw * 0.5, bh * 0.82))
        v4 = bm_g.verts.new((bx + dx * bl, by + dy * bl, bh * 0.45))
        bm_g.faces.new((v0, v1, v2, v3)); bm_g.faces.new((v3, v2, v4))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    grass = _mesh_obj("Env_Claymore_CraterGrass", bm_g, col, [_make_torn_grass_mat()], loc=(0.0, 0.0, 0.0), smooth=True)
    grass.visible_shadow = False
    SA.keyframe_visibility(grass, [(985, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return obj
