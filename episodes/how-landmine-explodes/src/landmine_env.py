"""landmine_env.py — Mode C Gritty Proving Ground Dirt Trench Environment (Ep #07 R2, <= 345 lines).

Builds 4K HDRI + crisp Sun + cavity fills, `128x128` muted dirt/gravel terrain (`aerial_rocks_04` PBR, ZERO green
leaves), soil-trench cross-section blended with 32 angular rim clumps, plump 3-course staggered burlap sandbag berm,
galvanized blast fence pushed back `Y+2.5m`, and physical steel stakes for ALL explosive warning signs.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import landmine_contract as C
import landmine_env_aftermath as ENVA
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
TRENCH_PIT_Z = -0.265


def _base_terrain_z(x: float, y: float) -> float:
    berm_y = 3.40 * C.smoothstep(9.2, 23.0, y)
    ridge = (0.42 * math.sin(x * 0.22 + 0.5) + 0.24 * math.cos(x * 0.48 - y * 0.16)) * C.smoothstep(9.5, 19.0, y)
    berm_l, berm_r = 2.10 * C.smoothstep(-6.8, -16.0, x), 2.30 * C.smoothstep(9.2, 20.0, x)
    undul = 0.018 * math.sin(x * 0.55 + y * 0.44) + 0.010 * math.cos(x * 1.35 - y * 1.05)
    lane_damp = max(C.smoothstep(1.2, 4.5, abs(y - 0.15)), C.smoothstep(2.2, 5.2, abs(x - 1.35)))
    return C.GROUND_Z + berm_y + ridge + berm_l + berm_r + undul * lane_damp


def terrain_height(x: float, y: float) -> float:
    pit_x = C.smoothstep(-0.98, -0.70, x) * (1.0 - C.smoothstep(0.32, 0.50, x))
    pit_y = C.smoothstep(-1.60, -1.10, y) * (1.0 - C.smoothstep(0.28, 0.48, y))
    return _base_terrain_z(x, y) + TRENCH_PIT_Z * (pit_x * pit_y)


def terrain_height_sealed(x: float, y: float) -> float:
    """Continuous terrain (ZERO rectangular trench pit) with circular launch crater at (0,0) + shallow blast scuff."""
    bz, r = _base_terrain_z(x, y), math.hypot(x, y)
    dz = 0.0
    if r < 0.48:
        ang = math.atan2(y, x)
        dz += -0.135 * math.exp(-((r / 0.125) ** 2)) + 0.036 * math.exp(-(((r - 0.22) / 0.060) ** 2)) * (1.0 + 0.22 * math.sin(5.0 * ang + 0.8))
    r2 = math.hypot(x - ENVA.CRATER_X, y - ENVA.CRATER_Y)
    if r2 < 0.85:
        dz += -0.240 * math.exp(-((r2 / 0.44) ** 2))
    return bz + dz


def _setup_world() -> Any:
    for res in ("4k", "2k"):
        try: return cc0.apply_hdri_world("kloofendal_48d_partly_cloudy_puresky", res=res, strength=1.18, rot_z_deg=26.0)
        except Exception: continue
    world = bpy.context.scene.world or bpy.data.worlds.new("Mine_ProvingGround_Fallback")
    bpy.context.scene.world, world.use_nodes = world, True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None: bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.48, 0.56, 0.66, 1.0), 1.18
    return world


def _ensure_soil_mat(mats: dict[str, Any], key: str, ph_id: str, env_root: Any, box: bool) -> Any:
    if mats and mats.get(key) is not None: return mats[key]
    try:
        pbr = cc0.fetch_polyhaven_pbr(ph_id, res="2k")
        return cc0.build_pbr_material(f"Mat_Mine_{key}_Env", pbr, scale=2.0 if box else 1.0, box_projection=box,
                                      normal_strength=0.90, roughness_mult=1.05, tint_rgba=(0.56, 0.46, 0.35, 1.0), coord_object=env_root)
    except Exception:
        m = bpy.data.materials.new(f"Mat_Mine_{key}_Fallback"); m.use_nodes = True
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.16, 0.12, 0.08, 1.0), 0.90
        return m


def _build_terrain_mesh(col: Any, soil_surf: Any, sealed: bool = False) -> Any:
    segs = 160 if sealed else 128
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=segs, y_segments=segs, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    h_fn = terrain_height_sealed if sealed else terrain_height
    for v in bm.verts:
        x, y = 2.0 + v.co.x * 20.0, 6.0 + v.co.y * 20.0; v.co = Vector((x, y, h_fn(x, y)))
    if not sealed:
        cut_faces = [f for f in bm.faces if -0.78 <= f.calc_center_median().x <= 0.44 and -0.02 <= f.calc_center_median().y <= 0.44]
        if cut_faces: bmesh.ops.delete(bm, geom=cut_faces, context="FACES")
    for f in bm.faces:
        if f.normal.z < 0.0: f.normal_flip()
        for loop in f.loops: loop[uv_layer].uv = (loop.vert.co.x * 0.32, loop.vert.co.y * 0.32)
    name = "Env_Terrain_Sealed" if sealed else "Env_ProvingGround_Terrain"
    me = bpy.data.meshes.new(name); me.materials.append(soil_surf)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new(name, me); col.objects.link(obj); return obj


def _add_box_section(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> None:
    v = [bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)), bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
         bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)), bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1))]
    for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)):
        bm.faces.new((v[q[0]], v[q[1]], v[q[2]], v[q[3]]))


def _build_soil_cutaway_block(col: Any, soil_surf: Any, soil_cut: Any) -> Any:
    bm, y_cut, y_back, z_bot, z_top = bmesh.new(), 0.002, 0.52, TRENCH_PIT_Z - 0.015, C.GROUND_Z
    r_cav, z_pot_bot = C.POT_OUTER_R_M + 0.003, C.POT_BOTTOM_Z - 0.004
    _add_box_section(bm, -0.92, -r_cav, y_cut, y_back, z_bot, z_top)
    _add_box_section(bm, r_cav, 0.50, y_cut, y_back, z_bot, z_top)
    _add_box_section(bm, -r_cav, r_cav, y_cut, y_back, z_bot, z_pot_bot)
    _add_box_section(bm, -0.92, 0.50, -0.05, y_cut + 0.01, z_bot - 0.03, TRENCH_PIT_Z - 0.014)
    segs, in_b, in_t, out_b, out_t = 32, [], [], [], []
    for i in range(segs + 1):
        ang = math.pi * (i / segs); ix, iy = r_cav * math.cos(ang), y_cut + r_cav * math.sin(ang)
        in_b.append(bm.verts.new((ix, iy, z_pot_bot))); in_t.append(bm.verts.new((ix, iy, z_top)))
        out_b.append(bm.verts.new((ix, y_back, z_pot_bot))); out_t.append(bm.verts.new((ix, y_back, z_top)))
    for i in range(segs):
        bm.faces.new((in_b[i], in_t[i], in_t[i + 1], in_b[i + 1])); bm.faces.new((in_t[i], out_t[i], out_t[i + 1], in_t[i + 1]))
        bm.faces.new((out_b[i], out_b[i + 1], out_t[i + 1], out_t[i])); bm.faces.new((in_b[i], in_b[i + 1], out_b[i + 1], out_b[i]))
    bm.faces.new((in_b[0], out_b[0], out_t[0], in_t[0])); bm.faces.new((in_b[-1], in_t[-1], out_t[-1], out_b[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        is_top = f.normal.z > 0.72 and f.calc_center_median().z > -0.02
        f.material_index = 0 if is_top else 1
        for loop in f.loops:
            co = loop.vert.co; loop[uv_layer].uv = (co.x * 0.32, co.y * 0.32) if is_top else (co.x * 1.4, co.z * 1.4)
    me = bpy.data.meshes.new("Env_Trench_Cutaway_Block"); me.materials.append(soil_surf); me.materials.append(soil_cut); bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = poly.material_index == 1 and poly.normal.y < -0.15 and abs(poly.normal.x) > 0.05
    obj = bpy.data.objects.new("Env_Trench_Cutaway_Block", me); col.objects.link(obj)
    return obj


def _build_trench_rim_clumps(col: Any, soil_cut: Any, clod_dark: Any) -> Any:
    """32 matte dark-earth clods deeply embedded into trench rim dirt with varied organic radial scatter."""
    bm = bmesh.new()
    for i in range(32):
        h1, h2 = (math.sin(i * 12.9898 + 4.1) * 43758.5453) % 1.0, (math.sin(i * 78.233 + 1.7) * 43758.5453) % 1.0
        ang = math.radians(12.0 + 156.0 * h1) if i < 20 else math.radians(10.0 + 160.0 * ((i - 20) / 12.0))
        rad_d = C.lerp(0.095, 0.38, h2) if i < 20 else C.lerp(0.32, 0.78, h1)
        x = (-rad_d * math.cos(ang)) if i < 20 else (-0.80 + 1.24 * h2)
        if abs(x) < 0.088 and rad_d < 0.14: x = -0.105 if x < 0 else 0.105
        y, r = 0.018 + 0.16 * abs(math.sin(ang)) * (0.55 + 0.65 * h2), 0.012 + 0.014 * ((i * 5) % 7) / 6.0
        tmp = bmesh.new(); bmesh.ops.create_icosphere(tmp, subdivisions=3, radius=r)
        sx, sy, sz = 1.24 + 0.40 * (i % 3), 0.94 + 0.34 * ((i + 1) % 3), 0.44 + 0.18 * (i % 2)
        for v in tmp.verts:
            p = v.co.normalized()
            n1 = math.sin(p.x * 4.2 + i * 1.7) * math.cos(p.y * 3.8 - i * 1.1) * math.sin(p.z * 4.5 + i * 0.9)
            n2 = math.sin(p.x * 9.4 - i * 2.3) * math.cos(p.y * 8.6 + p.z * 7.8 + i)
            disp = 1.0 + 0.25 * n1 + 0.11 * n2
            v.co = Vector((x + v.co.x * sx * disp, y + v.co.y * sy * disp, C.GROUND_Z - r * 0.34 + v.co.z * sz * disp))
        vmap = [bm.verts.new(v.co) for v in tmp.verts]
        for f in tmp.faces: bm.faces.new([vmap[v.index] for v in f.verts]).material_index = 1 if i % 2 == 0 else 0
        tmp.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Env_Trench_RimClumps"); me.materials.append(soil_cut); me.materials.append(clod_dark); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new("Env_Trench_RimClumps", me); col.objects.link(obj)
    return obj


def _tune_chainlink_wire_mat(mat: Any) -> None:
    """Wire guaranteed procedural 45-deg diamond chainlink alpha mask (~14% wire / ~86% alpha=0) + shadow bypass."""
    if not (mat and mat.use_nodes and mat.node_tree): return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf is None or out is None: return
    for s in ("Base Color", "Alpha", "Normal", "Metallic", "Roughness", "Specular IOR Level", "Sheen Weight"):
        if s in bsdf.inputs:
            for lk in list(bsdf.inputs[s].links): nt.links.remove(lk)
    bsdf.inputs["Base Color"].default_value = (0.48, 0.50, 0.53, 1.0)
    for s, val in (("Metallic", 0.84), ("Roughness", 0.34), ("Specular IOR Level", 0.48), ("Sheen Weight", 0.0)):
        if s in bsdf.inputs: bsdf.inputs[s].default_value = val
    tc, bands = nt.nodes.new("ShaderNodeTexCoord"), []
    for deg in (45.0, -45.0):
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0.0, math.radians(deg), 0.0)
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "X", "TRI"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 5.2, 0.0
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp = True
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.918, 0.938
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, 1.0
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
        nt.links.new(wv.outputs["Fac"], mr.inputs["Value"]); bands.append(mr.outputs["Result"])
    mx_w = nt.nodes.new("ShaderNodeMath"); mx_w.operation, mx_w.use_clamp = "MAXIMUM", True
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.28, 0.002
    for a, b in ((bands[0], mx_w.inputs[0]), (bands[1], mx_w.inputs[1]), (mx_w.outputs["Value"], bsdf.inputs["Alpha"]), (mx_w.outputs["Value"], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"])):
        nt.links.new(a, b)
    for lk in list(out.inputs["Surface"].links): nt.links.remove(lk)
    lp, tr, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    for a, b in ((lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]), (bsdf.outputs["BSDF"], mx_s.inputs[1]), (tr.outputs["BSDF"], mx_s.inputs[2]), (mx_s.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)


def _tune_glb_materials(root: Any, override_mat: Any = None, slot_overrides: dict[str, Any] | None = None) -> None:
    stack, tuned_wire = [root], set()
    while stack:
        cur = stack.pop(); stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None: continue
        if override_mat is not None:
            if cur.data.materials:
                for idx in range(len(cur.data.materials)): cur.data.materials[idx] = override_mat
            else: cur.data.materials.append(override_mat)
            continue
        for idx, slot in enumerate(cur.material_slots):
            mat = slot.material
            if slot_overrides and mat and mat.name in slot_overrides:
                cur.data.materials[idx] = slot_overrides[mat.name]; continue
            low = mat.name.lower() if mat else ""
            if mat and "post" not in low and any(k in low for k in ("wire", "chain", "fence", "mesh")):
                if mat.name not in tuned_wire: _tune_chainlink_wire_mat(mat); tuned_wire.add(mat.name)
                continue
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None
            if bsdf is None: continue
            if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.02
            if "Sheen Tint" in bsdf.inputs and hasattr(bsdf.inputs["Sheen Tint"].default_value, "__len__"): bsdf.inputs["Sheen Tint"].default_value = (0.08, 0.08, 0.07, 1.0)
            if "Specular Tint" in bsdf.inputs and hasattr(bsdf.inputs["Specular Tint"].default_value, "__len__"): bsdf.inputs["Specular Tint"].default_value = (0.28, 0.28, 0.26, 1.0)


def _dup_root(col: Any, src: Any, name: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], scale: float = 1.0) -> Any:
    dup = bpy.data.objects.new(name, None); dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.15
    dup.location, dup.scale, dup.rotation_euler = Vector(loc), (scale, scale, scale), Euler(tuple(math.radians(a) for a in rot_deg), "XYZ"); col.objects.link(dup)
    def _clone(p_src: Any, p_dst: Any) -> None:
        for ch in p_src.children: cp = ch.copy(); cp.name, cp.parent = f"{name}_{ch.name}", p_dst; col.objects.link(cp); _clone(ch, cp)
    _clone(src, dup); return dup


def _place_glb_group(col: Any, filename: str, specs: tuple[tuple[str, float, float, float, tuple[float, float, float], float], ...], override_mat: Any = None, slot_overrides: dict[str, Any] | None = None) -> list[Any]:
    path = ASSETS_DIR / filename
    if not path.is_file() or not specs: return []
    nm0, x0, y0, dz0, rot0, sc0 = specs[0]; base = cc0.import_3d_asset(path, root_name=nm0, collection=col, ground_z0=True)
    base.location, base.scale, base.rotation_euler = Vector((x0, y0, terrain_height(x0, y0) + dz0)), (sc0, sc0, sc0), Euler(tuple(math.radians(a) for a in rot0), "XYZ")
    _tune_glb_materials(base, override_mat=override_mat, slot_overrides=slot_overrides)
    return [base] + [_dup_root(col, base, nm, (px, py, terrain_height(px, py) + dz), rot, sc) for nm, px, py, dz, rot, sc in specs[1:]]


def _build_sign_stake(col: Any, name: str, x: float, y: float, height_m: float, steel_mat: Any) -> Any:
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.024, radius2=0.020, depth=height_m)
    me = bpy.data.meshes.new(name)
    if steel_mat is not None: me.materials.append(steel_mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me); obj.location = Vector((x, y, terrain_height(x, y) + height_m * 0.48)); col.objects.link(obj); return obj


def _add_plump_sandbag(bm: Any, uv_l: Any, center: Vector, yaw: float, roll: float, pitch: float, seed: float) -> None:
    """Sculpt heavy gravity-slumped woven burlap sandbag with stitched end-seam flaps, side welt & clean UVs."""
    hl, hw, hh, nu, nv, rot_m, rings = 0.260, 0.140, 0.0675, 18, 22, Euler((roll, pitch, yaw), "XYZ").to_matrix(), []
    for iu in range(1, nu):
        u = -1.0 + 2.0 * (iu / float(nu)); au = abs(u)
        pinch = max(0.18, (1.0 - (au ** 3.6)) ** 0.50)
        flap_z = 0.24 if au > 0.86 else (0.86 + 0.14 * math.cos(math.pi * C.clamp((au - 0.70) / 0.28, 0.0, 1.0)))
        sag, ring = -0.011 * (u * u) + 0.004 * math.sin(u * 4.2 + seed), []
        for iv in range(nv):
            th = 2.0 * math.pi * iv / float(nv); ct, st = math.cos(th), math.sin(th)
            slump_y, slump_z = 1.0 + (0.14 if st < 0.0 else -0.04) * abs(st), 0.78 if st < 0.0 else 1.06
            seam_welt = 1.0 + 0.055 * math.exp(-((st / 0.14) ** 2)) * (0.65 + 0.35 * math.sin(u * 38.0 + seed))
            pleat = 1.0 + (0.09 * math.sin(4.0 * th + seed) * (au ** 2.2)) + 0.035 * math.sin(u * 7.5 + th * 2.0 + seed)
            ring.append(bm.verts.new(center + rot_m @ Vector((u * hl, hw * ct * pinch * slump_y * pleat * seam_welt, hh * st * (pinch ** 1.12) * flap_z * slump_z * pleat + sag))))
        rings.append(ring)
    v_lo, v_hi = bm.verts.new(center + rot_m @ Vector((-hl * 1.03, 0.0, -0.004))), bm.verts.new(center + rot_m @ Vector((hl * 1.03, 0.0, -0.004)))
    for iv in range(nv):
        ivn = (iv + 1) % nv; t0, t1 = iv / float(nv), (iv + 1) / float(nv)
        f0 = bm.faces.new((v_lo, rings[0][ivn], rings[0][iv])); f1 = bm.faces.new((v_hi, rings[-1][iv], rings[-1][ivn]))
        for lp, uv in zip(f0.loops, ((0.0, t0), (0.08, t1), (0.08, t0))): lp[uv_l].uv = uv
        for lp, uv in zip(f1.loops, ((1.0, t0), (0.92, t0), (0.92, t1))): lp[uv_l].uv = uv
    for ir, (r0, r1) in enumerate(zip(rings, rings[1:])):
        u0, u1 = (ir + 1) / float(nu), (ir + 2) / float(nu)
        for iv in range(nv):
            ivn = (iv + 1) % nv; t0, t1 = iv / float(nv), (iv + 1) / float(nv)
            fc = bm.faces.new((r0[iv], r0[ivn], r1[ivn], r1[iv]))
            for lp, uv in zip(fc.loops, ((u0, t0), (u0, t1), (u1, t1), (u1, t0))): lp[uv_l].uv = uv


def _build_sculpted_sandbag_berm(col: Any, burlap_mat: Any) -> list[Any]:
    """3-course staggered interlocking wall of 14 woven burlap sandbags at y=2.38 (>= 2.0m clear of fallen soldier!)."""
    bm, bx, by, ang, bid = bmesh.new(), C.SANDBAG_BERM_X + 0.04, 2.38, math.radians(82.0), 0
    uv_l = bm.loops.layers.uv.new("UVMap")
    d_len, d_wid = Vector((math.cos(ang), math.sin(ang), 0.0)), Vector((-math.sin(ang), math.cos(ang), 0.0))
    for zc, w_offs, s_offs in ((0.050, (-0.122, 0.122), (-0.47, 0.00, 0.47)), (0.162, (-0.108, 0.108), (-0.45, 0.02, 0.48)), (0.268, (0.000,), (-0.23, 0.24))):
        for wo in w_offs:
            for so in s_offs:
                bid += 1
                pos = Vector((bx, by, 0.0)) + d_len * (so + 0.010 * math.sin(bid * 4.1)) + d_wid * (wo + 0.008 * math.cos(bid * 3.1))
                pos.z = terrain_height(pos.x, pos.y) + zc + 0.004 * math.sin(bid * 5.2)
                _add_plump_sandbag(bm, uv_l, pos, ang + math.radians(3.2 * math.sin(bid * 2.7)), math.radians(4.2 * math.cos(bid * 1.9)), math.radians(2.2 * math.sin(bid * 3.3)), bid * 1.73)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Env_SandbagBerm_Wall")
    if burlap_mat is not None: me.materials.append(burlap_mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new("Env_SandbagBerm_Wall", me); col.objects.link(obj); return [obj]


def _stage_proving_ground_props(col: Any, mats: dict[str, Any]) -> dict[str, list[Any]]:
    burlap, burlap_berm, conc_w = mats.get("burlap"), mats.get("burlap_berm") or mats.get("burlap"), mats.get("concrete_weathered")
    concs = _place_glb_group(col, "concrete_barrier.glb", (("Env_ConcreteBarrier_Left", -1.95, 5.90, -0.02, (0.0, 0.0, 14.0), 1.00),))
    concs.append(ENVA.build_clean_concrete_slab(col, "Env_ConcreteBarrier_Right", (3.15, 6.20, terrain_height(3.15, 6.20) - 0.02), (0.0, 0.0, -12.0), conc_w))
    props: dict[str, list[Any]] = {
        "sandbag_barricade_berm": _build_sculpted_sandbag_berm(col, burlap_berm),
        "sandbag_wall_bunker": _place_glb_group(col, "sandbag_wall_bunker.glb", (("Env_SandbagBunker_Center", 0.35, 4.95, -0.02, (0.0, 0.0, -8.0), 1.15), ("Env_SandbagBunker_Right", 7.40, 6.80, -0.02, (0.0, 0.0, -18.0), 1.12)), override_mat=burlap),
        "concrete_barrier": concs,
        "blast_cage_fence": _place_glb_group(col, "blast_cage_fence.glb", (("Env_BlastCage_01", -2.50, 8.30, -0.02, (0.0, 0.0, 5.0), 1.12), ("Env_BlastCage_02", -0.15, 8.15, -0.02, (0.0, 0.0, 0.0), 1.12), ("Env_BlastCage_03", 2.20, 8.25, -0.02, (0.0, 0.0, -4.0), 1.12), ("Env_BlastCage_04", 4.55, 8.45, -0.02, (0.0, 0.0, -8.0), 1.12), ("Env_BlastCage_05", 6.90, 8.68, -0.02, (0.0, 0.0, -10.0), 1.12), ("Env_BlastCage_06", 9.25, 8.95, -0.02, (0.0, 0.0, -14.0), 1.12), ("Env_BlastCage_07", 11.60, 9.35, -0.02, (0.0, 0.0, -18.0), 1.12))),
        "military_crate": _place_glb_group(col, "military_crate.glb", (("Env_MilitaryCrate_Left", -1.35, 3.25, -0.01, (0.0, 0.0, 22.0), 1.00), ("Env_MilitaryCrate_Right", 3.85, 3.10, -0.01, (0.0, 0.0, -28.0), 1.00))),
        "ammo_box_military": _place_glb_group(col, "ammo_box_military.glb", (("Env_AmmoBox_OnCrate", -1.28, 3.22, 0.295, (0.0, 0.0, -34.0), 1.05), ("Env_AmmoBox_Parapet", 0.92, 3.15, -0.01, (0.0, 0.0, 41.0), 1.05))),
        "warning_sign_explosive": _place_glb_group(col, "warning_sign_explosive.glb", (("Env_WarningSign_Range", -0.68, 4.92, 1.02, (90.0, 0.0, 6.0), 0.95), ("Env_WarningSign_Post", -1.42, 2.55, 0.94, (90.0, 0.0, 18.0), 0.92))),
    }
    props["sign_stakes"] = [_build_sign_stake(col, "Env_WarningSign_StakeMain", -0.68, 4.96, 1.38, mats.get("steel_internal")), _build_sign_stake(col, "Env_WarningSign_StakeLeft", -1.42, 2.59, 1.24, mats.get("steel_internal"))]
    return props


def _create_sun(col: Any, name: str, rot_deg: tuple[float, float, float], energy: float, angle_deg: float) -> Any:
    ld = bpy.data.lights.new(name, type="SUN"); ld.energy, ld.color, ld.angle = float(energy), (1.0, 0.95, 0.87), math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld); obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ"); col.objects.link(obj); return obj


def _create_area(col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 105.0, spec_fac: float = 0.45) -> Any:
    ld = bpy.data.lights.new(name, type="AREA"); ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc); d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"): obj.visible_camera = False
    col.objects.link(obj); return obj


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    world, env_root = _setup_world(), (local_roots or {}).get("env") or (local_roots or {}).get("hero")
    soil_surf, soil_sealed = _ensure_soil_mat(mats, "soil_surface", "aerial_rocks_04", env_root, box=False), (mats or {}).get("soil_surface_sealed") or _ensure_soil_mat(mats, "soil_surface", "aerial_rocks_04", env_root, box=False)
    soil_cut = _ensure_soil_mat(mats, "soil_cut", "brown_mud_02", env_root, box=True)
    terrain, terrain_sealed = _build_terrain_mesh(col, soil_surf), _build_terrain_mesh(col, soil_sealed, sealed=True)
    cutaway_block, rim_clumps = _build_soil_cutaway_block(col, soil_surf, soil_cut), _build_trench_rim_clumps(col, soil_cut, mats.get("soil_clod_dark") or soil_cut)
    for obj in (terrain, cutaway_block, rim_clumps): SA.keyframe_visibility(obj, [(1, 1187)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(terrain_sealed, [(1188, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    props = _stage_proving_ground_props(col, mats or {})
    props["blast_crater"] = ENVA.build_charred_blast_crater(col, env_root, _base_terrain_z, mats.get("soil_clod_dark") or soil_cut)
    lights = {
        "sun": _create_sun(col, "Light_ProvingGround_Sun", (52.0, -14.0, -28.0), energy=4.6, angle_deg=1.1),
        "cutaway_fill": _create_area(col, "Light_Cutaway_CavityFill", (-0.22, -0.78, 0.18), (0.0, 0.0, -0.07), 5.0, (1.0, 0.95, 0.88), 0.72, 92.0, 0.45),
        "apex_fill": _create_area(col, "Light_Apex_CavityFill", (-0.28, -0.88, 1.04), (0.0, 0.0, 0.90), 5.5, (0.98, 0.96, 0.92), 0.75, 95.0, 0.45),
        "sky_rim": _create_area(col, "Light_Overcast_SkyRim", (0.18, 0.95, 1.35), (0.0, 0.0, 0.45), 22.0, (0.72, 0.86, 1.0), 1.45, 105.0, 0.48),
        "clay_bounce": _create_area(col, "Light_Trench_ClayBounce", (0.05, -0.55, -0.22), (0.0, 0.0, -0.05), 4.5, (0.86, 0.68, 0.48), 0.85, 118.0, 0.24),
        "dummy_key": _create_area(col, "Light_Dummy_OvercastFill", (1.55, -1.80, 1.65), (2.10, 0.12, 0.55), 24.0, (0.96, 0.97, 1.0), 1.80, 112.0, 0.34),
    }
    print(f"[Env] Mode C Proving Ground ready: charred crater + clean slab + 4x burlap berm + {sum(len(v) for v in props.values())} props", flush=True)
    return {"world": world, "terrain": terrain, "terrain_sealed": terrain_sealed, "cutaway_block": cutaway_block, "rim_clumps": rim_clumps, "props": props, "lights": lights, "ground_z": C.GROUND_Z}
