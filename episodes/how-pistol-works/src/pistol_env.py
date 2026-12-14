"""pistol_env.py — Mode C Sunlit Tactical Bench, Downrange Shooting Lane & Bokeh Props (ZERO Cross Posts, <= 340 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ROOT = _EP_SRC.parent
_ASSETS_DIR = _EP_ROOT / "assets"
_REPO_SRC = _EP_ROOT.parent.parent / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import pistol_contract as C  # noqa: E402


def _world_bbox(root_obj: Any) -> tuple[Vector, Vector]:
    bpy.context.view_layer.update()
    mn, mx = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    found = False
    for obj in (root_obj, *getattr(root_obj, "children_recursive", ())):
        if obj.type == "MESH" and not obj.hide_render:
            for corner in obj.bound_box:
                w = obj.matrix_world @ Vector(corner)
                mn.x, mn.y, mn.z = min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)
                mx.x, mx.y, mx.z = max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)
                found = True
    if not found:
        p = root_obj.matrix_world.translation
        return p - Vector((0.02, 0.02, 0.02)), p + Vector((0.02, 0.02, 0.02))
    return mn, mx


def _assign_mat_recursive(root_obj: Any, mat: Any) -> None:
    if mat is None: return
    for obj in (root_obj, *getattr(root_obj, "children_recursive", ())):
        if obj.type != "MESH" or obj.data is None: continue
        me = obj.data
        if len(me.materials) == 0: me.materials.append(mat)
        else:
            for idx in range(len(me.materials)): me.materials[idx] = mat


def _build_world_hdri() -> Any:
    hdri_id = C.ASSET_IDS.get("hdri_sky", "kloofendal_48d_partly_cloudy_puresky")
    cached_exr = cc0.DEFAULT_CACHE_DIR / "hdris" / f"{hdri_id}_4k.exr"
    override = cached_exr if cached_exr.is_file() and cached_exr.stat().st_size > 0 else None
    try:
        return cc0.apply_hdri_world(asset_id=hdri_id, res="4k", strength=1.15, rot_z_deg=32.0, camera_bg_linear=None, exr_path_override=override)
    except Exception:  # noqa: BLE001
        return cc0.apply_hdri_world(asset_id=hdri_id, res="2k", strength=1.15, rot_z_deg=32.0)


def _scan_ph_maps(asset_id: str, res: str = "2k") -> dict[str, Path]:
    local_dir, maps = cc0.DEFAULT_CACHE_DIR / "textures_ph" / f"{asset_id}_{res}", {}
    if local_dir.is_dir():
        for fp in sorted(local_dir.iterdir()):
            if fp.suffix.lower() not in (".jpg", ".jpeg", ".png"): continue
            low = fp.name.lower()
            for key, toks in (("albedo", ("_diff",)), ("displacement", ("_disp", "_height")), ("roughness", ("_rough",)), ("ao", ("_ao_", "_ao."))):
                if any(t in low for t in toks): maps[key] = fp; break
    if "albedo" in maps: return maps
    try: return cc0.fetch_polyhaven_pbr(asset_id, res=res)
    except Exception: return maps  # noqa: BLE001


def _build_env_materials(coord_obj: Any) -> dict[str, Any]:
    """2K worn concrete pad + matte olive painted steel ammo can (ZERO diamond-plate metal_plate!) + target paper."""
    maps = _scan_ph_maps(C.ASSET_IDS.get("pbr_concrete", "concrete_floor_worn_001"), "2k")
    if maps:
        safe = {k: v for k, v in maps.items() if k != "normal"}
        m_conc = cc0.build_pbr_material("Mat_Env_RangeConcrete", safe, scale=0.85, box_projection=True, box_blend=0.25, normal_strength=0.0, roughness_mult=1.02, tint_rgba=(0.76, 0.74, 0.70, 1.0), coord_object=coord_obj)
    else:
        m_conc = bpy.data.materials.new("Mat_Env_RangeConcrete"); m_conc.use_nodes = True
        b = m_conc.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.28, 0.27, 0.25, 1.0), 0.86

    m_olive = bpy.data.materials.new("Mat_Env_AmmoCanOlive"); m_olive.use_nodes = True
    nt_o, bo = m_olive.node_tree, m_olive.node_tree.nodes["Principled BSDF"]
    bo.inputs["Base Color"].default_value = (0.095, 0.125, 0.068, 1.0)
    bo.inputs["Metallic"].default_value, bo.inputs["Roughness"].default_value = 0.42, 0.56
    tc, ns, bp = nt_o.nodes.new("ShaderNodeTexCoord"), nt_o.nodes.new("ShaderNodeTexNoise"), nt_o.nodes.new("ShaderNodeBump")
    if coord_obj is not None:
        tc.object = coord_obj
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 260.0, 6.0
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.10, 0.0005
    nt_o.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt_o.links.new(ns.outputs["Fac"], bp.inputs["Height"]); nt_o.links.new(bp.outputs["Normal"], bo.inputs["Normal"])

    # Procedural B-27 concentric black/tan bullseye silhouette target rings (zero blank white rectangles!)
    m_tgt = bpy.data.materials.new("Mat_Env_TargetPaper"); m_tgt.use_nodes = True
    nt_t, bt = m_tgt.node_tree, m_tgt.node_tree.nodes["Principled BSDF"]
    tc_t = nt_t.nodes.new("ShaderNodeTexCoord")
    vsub, vmul, vlen = nt_t.nodes.new("ShaderNodeVectorMath"), nt_t.nodes.new("ShaderNodeVectorMath"), nt_t.nodes.new("ShaderNodeVectorMath")
    vsub.operation, vmul.operation, vlen.operation = "SUBTRACT", "MULTIPLY", "LENGTH"
    vsub.inputs[1].default_value, vmul.inputs[1].default_value = (0.50, 0.0, 0.56), (0.68, 0.0, 1.0)
    nt_t.links.new(tc_t.outputs["Generated"], vsub.inputs[0]); nt_t.links.new(vsub.outputs["Vector"], vmul.inputs[0]); nt_t.links.new(vmul.outputs["Vector"], vlen.inputs[0])
    cr = nt_t.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"
    stops = (
        (0.000, (0.58, 0.08, 0.03, 1.0)), (0.022, (0.028, 0.028, 0.032, 1.0)), (0.066, (0.72, 0.64, 0.48, 1.0)),
        (0.075, (0.038, 0.038, 0.042, 1.0)), (0.128, (0.72, 0.64, 0.48, 1.0)), (0.137, (0.052, 0.052, 0.056, 1.0)),
        (0.198, (0.72, 0.64, 0.48, 1.0)), (0.207, (0.085, 0.085, 0.090, 1.0)), (0.275, (0.56, 0.46, 0.34, 1.0)),
    )
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = stops[0]
    cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = stops[-1]
    for pos, col in stops[1:-1]:
        el = cr.color_ramp.elements.new(pos); el.color = col
    nt_t.links.new(vlen.outputs["Value"], cr.inputs["Fac"]); nt_t.links.new(cr.outputs["Color"], bt.inputs["Base Color"])
    bt.inputs["Roughness"].default_value = 0.90

    m_sb = bpy.data.materials.new("Mat_Env_SandbagOlive"); m_sb.use_nodes = True
    nt_s, bs = m_sb.node_tree, m_sb.node_tree.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = 0.94
    if "Sheen Weight" in bs.inputs: bs.inputs["Sheen Weight"].default_value = 0.28
    tc_s, ns_s, bp_s = nt_s.nodes.new("ShaderNodeTexCoord"), nt_s.nodes.new("ShaderNodeTexNoise"), nt_s.nodes.new("ShaderNodeBump")
    if coord_obj is not None: tc_s.object = coord_obj
    wx, wy = nt_s.nodes.new("ShaderNodeTexWave"), nt_s.nodes.new("ShaderNodeTexWave")
    for w, d in ((wx, "X"), (wy, "Y")):
        w.wave_type, w.bands_direction, w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = "BANDS", d, 58.0, 1.6
        nt_s.links.new(tc_s.outputs["Object"], w.inputs["Vector"])
    ns_s.inputs["Scale"].default_value, ns_s.inputs["Detail"].default_value, ns_s.inputs["Roughness"].default_value = 26.0, 8.0, 0.72
    nt_s.links.new(tc_s.outputs["Object"], ns_s.inputs["Vector"])
    mx_w, mx_h, mx_c = nt_s.nodes.new("ShaderNodeMix"), nt_s.nodes.new("ShaderNodeMix"), nt_s.nodes.new("ShaderNodeMix")
    mx_w.data_type, mx_h.data_type, mx_c.data_type = "FLOAT", "FLOAT", "RGBA"
    mx_w.inputs[0].default_value, mx_h.inputs[0].default_value = 0.50, 0.48
    nt_s.links.new(wx.outputs["Fac"], mx_w.inputs[2]); nt_s.links.new(wy.outputs["Fac"], mx_w.inputs[3])
    nt_s.links.new(mx_w.outputs[0], mx_h.inputs[2]); nt_s.links.new(ns_s.outputs["Fac"], mx_h.inputs[3])
    mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = (0.15, 0.125, 0.078, 1.0), (0.22, 0.185, 0.118, 1.0)
    nt_s.links.new(mx_h.outputs[0], mx_c.inputs[0]); nt_s.links.new(mx_c.outputs[2], bs.inputs["Base Color"])
    bp_s.inputs["Strength"].default_value, bp_s.inputs["Distance"].default_value = 0.45, 0.0040
    nt_s.links.new(mx_h.outputs[0], bp_s.inputs["Height"]); nt_s.links.new(bp_s.outputs["Normal"], bs.inputs["Normal"])
    return {"concrete_pad": m_conc, "ammo_can_olive": m_olive, "target_paper": m_tgt, "sandbag_olive": m_sb}


def _link_bmesh(col: Any, name: str, bm: Any, mat: Any, smooth: bool = True, cast_shadow: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None: me.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); me.update()
    if smooth:
        for poly in me.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new(name, me); obj.visible_shadow = cast_shadow
    col.objects.link(obj); return obj


def _build_pad_terrain_and_bay(col: Any, mats: dict[str, Any], env_mats: dict[str, Any]) -> dict[str, Any]:
    """Stepped concrete firing pad (`Z=-0.32`) + downrange lane deck (`Z=-1.67`) + earthen berm + low baffles (ZERO `+` posts!)."""
    # 1. Firing-line raised concrete bench pad (X in [-2.6, +0.72], Y in [-2.4, +1.8], top Z = FLOOR_Z = -0.320)
    pad_h = 0.16
    bm_p = bmesh.new()
    bmesh.ops.create_cube(bm_p, size=1.0)
    bmesh.ops.scale(bm_p, vec=Vector((3.32, 4.20, pad_h)), verts=bm_p.verts)
    bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=0.008, segments=2, affect="EDGES")
    pad = _link_bmesh(col, "Env_ConcreteRangePad", bm_p, env_mats["concrete_pad"], smooth=False)
    pad.location = Vector((-0.94, -0.30, C.FLOOR_Z - 0.5 * pad_h))

    # 2. Downrange concrete target lane floor (X in [+0.60, +4.40], Y in [-2.6, +2.6], top Z = DUMMY_FLOOR_Z = -1.670)
    bm_dn = bmesh.new()
    bmesh.ops.create_cube(bm_dn, size=1.0)
    bmesh.ops.scale(bm_dn, vec=Vector((3.80, 5.20, 0.22)), verts=bm_dn.verts)
    bmesh.ops.bevel(bm_dn, geom=list(bm_dn.edges), offset=0.010, segments=2, affect="EDGES")
    lane_pad = _link_bmesh(col, "Env_DownrangeLanePad", bm_dn, env_mats["concrete_pad"], smooth=False)
    lane_pad.location = Vector((2.50, 0.0, C.DUMMY_FLOOR_Z - 0.11))

    # 3. Sculpted 96x96 outdoor range earth & sunlit bullet-trap berm (sits cleanly below pads, rises behind Y>4.0m)
    bm_t = bmesh.new()
    bmesh.ops.create_grid(bm_t, x_segments=96, y_segments=96, size=1.0)
    for v in bm_t.verts:
        x, y = 5.5 + v.co.x * 22.0, 8.5 + v.co.y * 20.0
        crest_var = 1.0 + 0.14 * math.sin(x * 0.42 + 0.7) + 0.08 * math.cos(x * 0.95 - 0.4)
        berm_back = 3.25 * crest_var * C.smoothstep(3.8, 13.5, y) * (1.0 - 0.14 * C.smoothstep(18.0, 26.0, y))
        berm_right = 3.45 * C.smoothstep(4.8, 15.0, x) * C.smoothstep(-3.0, 4.0, y)
        berm = max(berm_back, berm_right)
        pad_clear = max(C.smoothstep(2.7, 4.6, y), C.smoothstep(4.4, 6.2, x), C.smoothstep(2.8, 5.0, -x), C.smoothstep(2.8, 5.0, -y))
        rill = 0.085 * math.sin(x * 1.85 + 0.35 * y) * math.cos(x * 0.72 - 0.22 * y) * C.smoothstep(4.2, 8.5, y)
        ripple = (0.14 * math.sin(x * 0.48 + y * 0.36) + 0.075 * math.cos(x * 1.15 - y * 0.85) + 0.035 * math.sin(x * 2.6 + y * 2.1) + rill) * pad_clear
        v.co = Vector((x, y, (C.DUMMY_FLOOR_Z - 0.04) + berm + ripple))
    terrain = _link_bmesh(col, "Env_RangeTerrainBerm", bm_t, mats["range_dirt"], smooth=True)

    # 4. Staggered LOW wooden berm retaining baffles & distant side target stands (100% clear of pistol & dummy center!)
    bay_props: list[Any] = []
    # Low ground-level horizontal berm retaining sleeper wall along base of far earthen berm (no vertical cross!)
    for idx, (bx, by, bw, bh) in enumerate(((-1.95, 4.10, 2.10, 0.42), (0.85, 4.35, 2.20, 0.36), (3.45, 4.05, 2.10, 0.44)), start=1):
        bm_b = bmesh.new()
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Diagonal((bw, 0.22, bh, 1.0)))
        bmesh.ops.bevel(bm_b, geom=list(bm_b.edges), offset=0.012, segments=2, affect="EDGES")
        b = _link_bmesh(col, f"Env_LowBermBaffle_{idx:02d}", bm_b, mats["bench_wood"], smooth=False)
        b.location = Vector((bx, by, C.DUMMY_FLOOR_Z + 0.5 * bh + 0.10))
        bay_props.append(b)

    # Distant background silhouette target stands off to the sides (clear of dummy jawline/neck at f=1545!)
    for idx, (tx, ty, yaw) in enumerate(((-1.45, 3.10, 12.0), (3.38, 2.32, -24.0), (3.95, 1.35, -38.0)), start=1):
        bm_st = bmesh.new()
        for loc, dims in (
            ((0.0, 0.0, 0.03), (0.58, 0.44, 0.06)), ((-0.22, 0.0, 0.65), (0.045, 0.045, 1.24)), ((0.22, 0.0, 0.65), (0.045, 0.045, 1.24)),
        ):
            bmesh.ops.create_cube(bm_st, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*dims, 1.0)))
        st_obj = _link_bmesh(col, f"Env_TargetFrame_{idx:02d}", bm_st, mats["bench_wood"], smooth=False)
        st_obj.location = Vector((tx, ty, C.DUMMY_FLOOR_Z))
        st_obj.rotation_euler = (0.0, 0.0, math.radians(yaw))
        bm_card = bmesh.new()
        bmesh.ops.create_cube(bm_card, size=1.0, matrix=Matrix.Translation((0.0, -0.025, 0.92)) @ Matrix.Diagonal((0.46, 0.008, 0.68, 1.0)))
        card = _link_bmesh(col, f"Env_TargetCard_{idx:02d}", bm_card, env_mats["target_paper"], smooth=False)
        card.parent = st_obj
        bay_props.extend([st_obj, card])

    # Stacked weathered burlap sandbag walls with tapered/sagged corners (ZERO smooth potato icospheres!)
    bm_sb = bmesh.new()
    for cx, cy, yaw in ((0.35, 3.92, 6.0), (2.05, 3.78, -10.0), (-0.80, 4.05, 11.0)):
        rot_z = Matrix.Rotation(math.radians(yaw), 4, "Z")
        for row, count in ((0, 3), (1, 2)):
            for k in range(count):
                lx = (k - 0.5 * (count - 1)) * 0.43
                loc = Vector((cx, cy, C.DUMMY_FLOOR_Z + 0.064 + row * 0.118)) + (rot_z @ Vector((lx, 0.0, 0.0)))
                bm_one = bmesh.new()
                bmesh.ops.create_cube(bm_one, size=1.0, matrix=Matrix.Diagonal((0.42, 0.24, 0.128, 1.0)))
                bmesh.ops.bevel(bm_one, geom=list(bm_one.edges), offset=0.040, segments=3, affect="EDGES", clamp_overlap=True)
                for v in bm_one.verts:
                    ux, uy = min(1.0, abs(v.co.x) / 0.21), min(1.0, abs(v.co.y) / 0.12)
                    v.co.y *= 1.0 - 0.18 * (ux * ux)
                    v.co.z = v.co.z * (1.0 - 0.26 * (ux * ux)) - 0.015 * (ux * ux) - 0.006 * (uy * uy)
                    if v.co.z > 0.0: v.co.z += 0.010 * (1.0 - 0.7 * ux * ux)
                bmesh.ops.transform(bm_one, matrix=Matrix.Translation(loc) @ rot_z, verts=bm_one.verts)
                me_tmp = bpy.data.meshes.new("_sb_tmp"); bm_one.to_mesh(me_tmp); bm_one.free()
                bm_sb.from_mesh(me_tmp); bpy.data.meshes.remove(me_tmp)
    bay_props.append(_link_bmesh(col, "Env_BermSandbags", bm_sb, env_mats["sandbag_olive"], smooth=True))
    return {"concrete_pad": pad, "lane_pad": lane_pad, "terrain": terrain, "bay_props": bay_props}


def _place_prop_on_surface(
    root_obj: Any, center_xy: tuple[float, float], z_surface: float,
    align_top: bool = False, yaw_deg: float = 0.0, scale_mul: float = 1.0,
) -> tuple[Vector, Vector]:
    if abs(scale_mul - 1.0) > 1e-5: root_obj.scale = tuple(s * scale_mul for s in root_obj.scale)
    root_obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    mn, mx = _world_bbox(root_obj)
    root_obj.location.x += center_xy[0] - 0.5 * (mn.x + mx.x)
    root_obj.location.y += center_xy[1] - 0.5 * (mn.y + mx.y)
    root_obj.location.z += (z_surface - mx.z) if align_top else (z_surface - mn.z)
    return _world_bbox(root_obj)


def _scatter_bench_brass(col: Any, mats: dict[str, Any]) -> Any:
    """Scatter 14 realistic spent 9mm brass casings across the bokeh oak shooting bench behind the pistol."""
    bm = bmesh.new()
    spots = (
        (-0.14, 0.17, 22.0), (-0.09, 0.22, -48.0), (-0.02, 0.16, 68.0), (0.04, 0.21, -15.0),
        (0.09, 0.17, 112.0), (0.14, 0.23, 38.0), (0.19, 0.18, -74.0), (0.25, 0.29, 14.0),
        (-0.16, 0.29, -32.0), (-0.06, 0.31, 82.0), (0.02, 0.28, -56.0), (0.11, 0.32, 44.0),
        (0.18, 0.33, -18.0), (0.27, 0.19, 95.0),
    )
    for cx, cy, yaw in spots:
        xf = Matrix.Translation((cx, cy, C.BENCH_TOP_Z + 0.0050)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=18, radius1=0.00495, radius2=0.00485, depth=0.0191, matrix=xf)
    return _link_bmesh(col, "Env_ScatteredBenchBrass", bm, mats["brass_case"], smooth=True)


def _stage_real_bench_and_props(col: Any, mats: dict[str, Any], env_mats: dict[str, Any]) -> dict[str, Any]:
    """Import & ground shooting bench + pull ammo can, ear muffs, 9mm tray & spent brass closer for rich bokeh."""
    staged: dict[str, Any] = {}
    if (bench_p := _ASSETS_DIR / "shooting_bench.glb").is_file():
        bench = cc0.import_3d_asset(bench_p, root_name="Env_ShootingBench", collection=col, ground_z0=True)
        _place_prop_on_surface(bench, (0.02, 0.12), C.BENCH_TOP_Z, align_top=True, yaw_deg=0.0, scale_mul=0.90)
        _assign_mat_recursive(bench, mats["bench_wood"]); staged["shooting_bench"] = bench
    if (ammo_p := _ASSETS_DIR / "ammo_box_steel.glb").is_file():
        ammo_box = cc0.import_3d_asset(ammo_p, root_name="Env_AmmoBoxSteel", collection=col, target_max_dim_m=0.245, ground_z0=True)
        _place_prop_on_surface(ammo_box, (-0.18, 0.30), C.BENCH_TOP_Z, align_top=False, yaw_deg=24.0)
        _assign_mat_recursive(ammo_box, env_mats["ammo_can_olive"]); staged["ammo_box_steel"] = ammo_box
    if (muffs_p := _ASSETS_DIR / "ear_muffs.glb").is_file():
        muffs = cc0.import_3d_asset(muffs_p, root_name="Env_EarMuffs", collection=col, target_max_dim_m=0.225, ground_z0=True)
        _place_prop_on_surface(muffs, (0.24, 0.25), C.BENCH_TOP_Z, align_top=False, yaw_deg=-28.0)
        for obj in (muffs, *getattr(muffs, "children_recursive", ())):
            if obj.type == "MESH" and obj.data is not None:
                for idx, slot in enumerate(obj.material_slots):
                    obj.data.materials[idx] = mats["dummy_cloth"] if "almohadilla" in (slot.name or "").lower() else mats["polymer_frame"]
        staged["ear_muffs"] = muffs
    if (tray_p := _ASSETS_DIR / "ammo_tray_9mm.stl").is_file():
        tray = cc0.import_3d_asset(tray_p, root_name="Env_AmmoTray9mm", collection=col, target_max_dim_m=0.078, ground_z0=True)
        _place_prop_on_surface(tray, (-0.04, 0.20), C.BENCH_TOP_Z, align_top=False, yaw_deg=18.0)
        _assign_mat_recursive(tray, mats["polymer_frame"]); staged["ammo_tray_9mm"] = tray
    staged["scattered_brass"] = _scatter_bench_brass(col, mats)
    return staged


def _create_sun(col: Any, name: str, rot_deg: tuple[float, float, float], energy: float, angle_deg: float, color: tuple[float, float, float]) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld); obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj); return obj


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 96.0, specular_factor: float = 0.32, no_glossy: bool = False,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(specular_factor)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"): obj.visible_camera = False
    if no_glossy:
        if hasattr(obj, "visible_glossy"): obj.visible_glossy = False
        if hasattr(obj, "visible_transmission"): obj.visible_transmission = False
    col.objects.link(obj); return obj


def _key_energy(light_obj: Any, keys: tuple[tuple[int, float], ...]) -> None:
    import studio_animation as SA
    ld = light_obj.data
    for f, val in keys: ld.energy = float(val); ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble Mode C Sunlit Tactical Bench, downrange shooting lane, bokeh range props & 4K PureSky HDRI."""
    world = _build_world_hdri()
    coord_obj = (local_roots.get("env") or local_roots.get("stage1") or next(iter(local_roots.values()), None)) if local_roots else None
    env_mats = _build_env_materials(coord_obj)
    ground = _build_pad_terrain_and_bay(col, mats, env_mats)
    props = _stage_real_bench_and_props(col, mats, env_mats)
    sun_main = _create_sun(col, "Light_Range_Sun", (52.0, -18.0, -34.0), energy=4.6, angle_deg=0.8, color=(1.0, 0.93, 0.82))
    sun_b4 = _create_sun(col, "Light_Beat4_SunKey", (47.5, 0.0, 13.5), energy=0.0, angle_deg=0.9, color=(1.0, 0.94, 0.84))
    rim_b4 = _create_area_light(col, "Light_Beat4_SunRim", (0.76, 0.68, 0.70), (1.45, 0.00, -0.015), 0.0, (1.0, 0.85, 0.65), 0.42, 42.0, 0.55, no_glossy=True)
    fill_b4 = _create_area_light(col, "Light_Dummy_SunFill", (2.05, -1.15, 0.61), (1.45, 0.02, -0.055), 3.2, (0.76, 0.88, 1.0), 1.15, 88.0, 0.15, no_glossy=True)
    _key_energy(sun_main, ((1, 4.6), (1445, 4.6), (1447, 0.25), (C.TOTAL_FRAMES, 0.25)))
    _key_energy(sun_b4, ((1, 0.0), (1445, 0.0), (1447, 4.3), (C.TOTAL_FRAMES, 4.3)))
    _key_energy(rim_b4, ((1, 0.0), (1445, 0.0), (1447, 88.0), (C.TOTAL_FRAMES, 88.0)))
    _key_energy(fill_b4, ((1, 3.2), (1445, 3.2), (1447, 1.8), (C.TOTAL_FRAMES, 1.8)))
    lights: dict[str, Any] = {
        "sun": sun_main, "beat4_sun_key": sun_b4, "beat4_sun_rim": rim_b4, "dummy_fill": fill_b4,
        "cutaway_fill": _create_area_light(col, "Light_Cutaway_Fill", (-0.28, -0.58, 0.34), (0.04, 0.0, -0.02), 11.0, (1.0, 0.94, 0.86), 0.72, 86.0, 0.28),
        "sky_rim": _create_area_light(col, "Light_Sky_TopRim", (0.08, 0.65, 0.92), (0.04, 0.0, 0.0), 16.0, (0.68, 0.84, 1.0), 1.25, 102.0, 0.42),
        "bench_bounce": _create_area_light(col, "Light_Bench_Bounce", (0.02, -0.45, -0.42), (0.03, 0.0, -0.04), 4.8, (1.0, 0.84, 0.64), 0.95, 110.0, 0.18),
        "dummy_eye_catch": _create_area_light(col, "Light_Dummy_EyeCatch", (1.04, -0.88, 0.44), (1.45, -0.055, 0.105), 1.2, (0.98, 0.96, 0.94), 0.22, 60.0, 0.30, no_glossy=True),
    }
    print(f"[Env] Mode C Tactical Bench & Downrange Lane ready: 4K HDRI + {len(props)} close props + Beat4 38deg sun/4600K rim", flush=True)
    return {"world": world, "lights": lights, "env_mats": env_mats, "ground": ground, "props": props}


build_environment_and_lighting = build_environment
