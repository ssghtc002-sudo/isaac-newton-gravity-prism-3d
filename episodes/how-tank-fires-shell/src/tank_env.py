"""tank_env.py — Episode #05 Mode D Warm-Tungsten Riveted Abrams Turret -> Mode C Desert Proving Ground (<= 330 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parent.parent.parent / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import studio_animation as SA  # noqa: E402
import tank_contract as C  # noqa: E402

INT_WINS: tuple[tuple[int, int], ...] = ((1, 918), (1176, C.TOTAL_FRAMES))
EXT_WINS: tuple[tuple[int, int], ...] = ((919, 1175),)
DESERT_GROUND_Z = -1.970


def _keyframe_tree_visibility(root: Any, windows: tuple[tuple[int, int], ...]) -> None:
    SA.keyframe_visibility(root, windows, total_frames=C.TOTAL_FRAMES)
    for child in root.children_recursive:
        if not child.hide_render: SA.keyframe_visibility(child, windows, total_frames=C.TOTAL_FRAMES)


def _keyframe_light_windows(light_obj: Any, on_energy: float, windows: tuple[tuple[int, int], ...]) -> None:
    ld, marks = light_obj.data, {1, C.TOTAL_FRAMES}
    for a, b in windows: marks.update(x for x in (a - 1, a, b, b + 1) if 1 <= x <= C.TOTAL_FRAMES)
    for f in sorted(marks):
        ld.energy = float(on_energy) if any(a <= f <= b for a, b in windows) else 0.0
        ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld, interp="CONSTANT", data_paths=("energy",))


def _load_exr(asset_id: str) -> Any:
    for res in ("4k", "2k"):
        try: return bpy.data.images.load(str(cc0.fetch_polyhaven_hdri(asset_id, res=res, fmt="exr")), check_existing=True)
        except Exception: continue  # noqa: BLE001
    return None


def _build_dual_world() -> Any:
    """Mode D gritty warm-tungsten turret IBL -> Mode C 4K sunlit desert sky."""
    world = bpy.data.worlds.get("Tank_DualModeWorld") or bpy.data.worlds.new("Tank_DualModeWorld")
    bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree; nt.nodes.clear()
    out, lp = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeLightPath")

    def _hdri_bg(img: Any, strength: float, rot_z_deg: float, tint: tuple[float, float, float, float], fallback: tuple[float, float, float, float]) -> Any:
        bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = float(strength)
        if img is None:
            bg.inputs["Color"].default_value = fallback
            return bg
        tc, mp, env, mul = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment"), nt.nodes.new("ShaderNodeMix")
        mp.inputs["Rotation"].default_value, env.image = (0.0, 0.0, math.radians(rot_z_deg)), img
        mul.data_type, mul.blend_type, mul.inputs[0].default_value, mul.inputs[7].default_value = "RGBA", "MULTIPLY", 1.0, tint
        for a, b in ((tc.outputs["Generated"], mp.inputs["Vector"]), (mp.outputs["Vector"], env.inputs["Vector"]), (env.outputs["Color"], mul.inputs[6]), (mul.outputs[2], bg.inputs["Color"])):
            nt.links.new(a, b)
        return bg

    img_turret, img_desert = _load_exr(C.ASSET_IDS["hdri_turret"]), _load_exr(C.ASSET_IDS["hdri_exterior"])
    bg_d_ibl = _hdri_bg(img_turret, 0.24, 24.0, (1.14, 0.72, 0.36, 1.0), (0.04, 0.025, 0.012, 1.0))
    bg_d_cam = nt.nodes.new("ShaderNodeBackground")
    bg_d_cam.inputs["Color"].default_value, bg_d_cam.inputs["Strength"].default_value = (0.006, 0.006, 0.005, 1.0), 0.22
    mix_d, mix_c, mix_w = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    bg_c_ibl = _hdri_bg(img_desert, 0.92, -32.0, (1.04, 0.96, 0.86, 1.0), (0.45, 0.60, 0.85, 1.0))
    bg_c_cam = _hdri_bg(img_desert, 0.92, -32.0, (1.02, 0.95, 0.86, 1.0), (0.42, 0.58, 0.84, 1.0))
    mode_val = nt.nodes.new("ShaderNodeValue"); mode_val.name = mode_val.label = "WorldModeC"
    for a, b in (
        (lp.outputs["Is Camera Ray"], mix_d.inputs["Fac"]), (bg_d_ibl.outputs["Background"], mix_d.inputs[1]), (bg_d_cam.outputs["Background"], mix_d.inputs[2]),
        (lp.outputs["Is Camera Ray"], mix_c.inputs["Fac"]), (bg_c_ibl.outputs["Background"], mix_c.inputs[1]), (bg_c_cam.outputs["Background"], mix_c.inputs[2]),
        (mode_val.outputs[0], mix_w.inputs["Fac"]), (mix_d.outputs["Shader"], mix_w.inputs[1]), (mix_c.outputs["Shader"], mix_w.inputs[2]),
        (mix_w.outputs["Shader"], out.inputs["Surface"]),
    ): nt.links.new(a, b)
    for f, v in ((1, 0.0), (918, 0.0), (919, 1.0), (1175, 1.0), (1176, 0.0), (C.TOTAL_FRAMES, 0.0)):
        mode_val.outputs[0].default_value = v; mode_val.outputs[0].keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(nt, interp="CONSTANT")
    return world


def _box_plate(col: Any, name: str, dims: tuple[float, float, float], loc: tuple[float, float, float], mat: Any, bevel: float = 0.008, parent: Any = None) -> Any:
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
    if bevel > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")
    me = bpy.data.meshes.new(name); me.materials.append(mat); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.location = Vector(loc)
    if parent is not None: obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_riveted_bulkhead_and_conduits(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Build riveted M1 Abrams turret bustle bulkhead & 100% anchored steel hydraulic conduits (ZERO floating pipes)."""
    m_dark, m_steel, m_int, fz = mats["gunmetal_dark"], mats["breech_steel"], mats["turret_interior"], C.TURRET_FLOOR_Z
    objs: list[Any] = [
        _box_plate(col, f"Env_Turret_WallRib_{i:02d}", (0.068, 0.082, 1.60), (rx, 0.79, 0.08), m_dark, 0.004, parent)
        for i, rx in enumerate((-1.26, -0.78, -0.30, 0.24, 0.82, 1.32), start=1)
    ] + [
        _box_plate(col, f"Env_Turret_Stringer_{i:02d}", (3.26, 0.058, 0.056), (0.05, 0.79, rz), m_dark, 0.004, parent)
        for i, rz in enumerate((-0.44, 0.36, 0.72), start=1)
    ] + [
        _box_plate(col, "Env_Bustle_ArmorPanel_L", (0.74, 0.045, 0.68), (-0.86, 0.78, -0.06), m_int, 0.006, parent),
        _box_plate(col, "Env_Bustle_ArmorPanel_R", (0.82, 0.045, 0.68), (0.56, 0.78, -0.06), m_int, 0.006, parent),
        _box_plate(col, "Env_Bustle_DoorSeam", (0.025, 0.056, 1.24), (-1.18, 0.78, -0.04), m_steel, 0.003, parent),
    ]
    riv_me = bpy.data.meshes.new("Env_Turret_BulkheadRivets"); riv_me.materials.append(m_steel); bm = bmesh.new()
    for rx in (-1.26, -0.78, -0.30, 0.24, 0.82, 1.32):
        for rz in (-0.58, -0.30, -0.02, 0.26, 0.54, 0.74):
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.011, radius2=0.011, depth=0.014, matrix=Matrix.Translation((rx, 0.744, rz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    for rx in (-1.14, -0.96, -0.76, -0.56, -0.36, 0.04, 0.44, 0.84, 1.18):
        for rz in (-0.44, 0.36):
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.010, radius2=0.010, depth=0.012, matrix=Matrix.Translation((rx, 0.754, rz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    bm.to_mesh(riv_me); bm.free()
    riv_obj = bpy.data.objects.new("Env_Turret_BulkheadRivets", riv_me); riv_obj.parent = parent; col.objects.link(riv_obj); objs.append(riv_obj)

    cond_me = bpy.data.meshes.new("Env_Turret_AnchoredConduits"); cond_me.materials.append(m_dark); bm = bmesh.new()
    for cz, rad in ((0.46, 0.016), (0.52, 0.012), (-0.52, 0.018), (-0.58, 0.013)):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=rad, radius2=rad, depth=3.26, matrix=Matrix.Translation((0.05, 0.735, cz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
        for cx in (-1.10, -0.54, 0.02, 0.58, 1.14):
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, 0.742, cz)) @ Matrix.Diagonal((0.028, 0.044, rad * 2.8, 1.0)))
    for vx in (-1.40, -0.56, 1.16):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.015, radius2=0.015, depth=(0.88 - fz), matrix=Matrix.Translation((vx, 0.735, 0.5 * (fz + 0.88))))
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.032, radius2=0.032, depth=0.026, matrix=Matrix.Translation((vx, 0.735, fz + 0.013)))
    bm.to_mesh(cond_me); bm.free(); cond_me.polygons.foreach_set("use_smooth", [True] * len(cond_me.polygons))
    cond_obj = bpy.data.objects.new("Env_Turret_AnchoredConduits", cond_me); cond_obj.parent = parent; col.objects.link(cond_obj); objs.append(cond_obj)
    return objs


def _build_turret_shell(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """M1 Abrams armored fighting compartment keeping Y=[-2.00..+0.30] 100% clear for camera-to-hero rays."""
    m_int, m_dark, fz, cz = mats["turret_interior"], mats["gunmetal_dark"], C.TURRET_FLOOR_Z, 0.880
    plate_specs = (
        ("Env_Turret_Floor", (3.50, 3.40, 0.06), (0.05, -0.60, fz - 0.03), m_dark, 0.006),
        ("Env_Turret_Ceiling", (3.50, 3.40, 0.06), (0.05, -0.60, cz + 0.03), m_int, 0.006),
        ("Env_Turret_FarWall", (3.50, 0.08, 1.66), (0.05, 0.86, 0.08), m_int, 0.008),
        ("Env_Turret_RearBulkhead", (0.08, 3.30, 1.66), (-1.58, -0.60, 0.08), m_int, 0.008),
        ("Env_Turret_BehindCamWall", (3.50, 0.08, 1.66), (0.05, -2.36, 0.08), m_int, 0.006),
        ("Env_Turret_MantletTop", (0.10, 3.30, 0.62), (1.72, -0.60, 0.59), m_int, 0.008),
        ("Env_Turret_MantletBot", (0.10, 3.30, 0.46), (1.72, -0.60, -0.51), m_int, 0.008),
        ("Env_Turret_MantletFar", (0.10, 0.72, 0.60), (1.72, 0.62, 0.00), m_int, 0.008),
        ("Env_Turret_MantletNear", (0.10, 2.08, 0.60), (1.72, -1.32, 0.00), m_int, 0.008),
        ("Env_Turret_BlastDoorFrame", (0.05, 0.88, 0.96), (-1.52, 0.14, 0.06), m_dark, 0.005),
        ("Env_Turret_RadioShelf", (0.56, 0.28, 0.028), (-1.02, 0.68, -0.02), m_dark, 0.003),
    )
    objs = [_box_plate(col, nm, dm, lc, mt, bv, parent) for nm, dm, lc, mt, bv in plate_specs]
    objs.extend(_build_riveted_bulkhead_and_conduits(col, mats, parent))
    for idx, ry in enumerate((0.44, 0.62, 0.76), start=1):
        objs.append(_box_plate(col, f"Env_Turret_FloorRib_{idx:02d}", (3.10, 0.045, 0.014), (0.05, ry, fz + 0.007), m_dark, 0.002, parent))
    return objs


def _stage_glb(col: Any, filename: str, root_name: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], dim: float | None, gz0: bool, parent: Any) -> Any | None:
    fp = _EP_ASSETS / filename
    if not fp.is_file(): return None
    obj = cc0.import_3d_asset(fp, root_name=root_name, collection=col, target_max_dim_m=dim, ground_z0=gz0)
    obj.location, obj.rotation_euler, obj.parent = Vector(loc), tuple(math.radians(a) for a in rot_deg), parent
    return obj


def _make_warm_bulb_mat() -> Any:
    mat = bpy.data.materials.get("Mat_Turret_TungstenBulb") or bpy.data.materials.new("Mat_Turret_TungstenBulb")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.56, 0.18, 1.0), 16.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _build_turret_props(col: Any, parent: Any) -> dict[str, Any]:
    """Mount anchored real `.glb` turret props (ZERO floating pipes, ZERO duplicate pressure gauge)."""
    props: dict[str, Any] = {}
    specs = (
        ("lamp_l", "turret_caged_lamp.glb", "Prop_TurretLamp_L", (-0.64, 0.68, 0.68), (0.0, 0.0, 180.0), 0.34, False),
        ("lamp_r", "turret_caged_lamp.glb", "Prop_TurretLamp_R", (0.76, 0.68, 0.68), (0.0, 0.0, 180.0), 0.34, False),
        ("hatch", "armored_hatch.glb", "Prop_TurretHatch", (-0.46, 0.24, 0.85), (0.0, 0.0, 22.0), 0.68, False),
        ("control_panel", "control_panel.glb", "Prop_ControlPanel", (0.86, 0.72, 0.04), (90.0, 0.0, 0.0), 0.48, False),
        ("military_radio", "military_radio.glb", "Prop_MilitaryRadio", (-1.02, 0.66, 0.17), (0.0, 0.0, 8.0), 0.42, False),
        ("ammo_box_a", "ammo_box.glb", "Prop_AmmoBox_A", (-0.16, 0.58, C.TURRET_FLOOR_Z), (0.0, 0.0, 12.0), None, True),
        ("ammo_box_b", "ammo_box.glb", "Prop_AmmoBox_B", (0.14, 0.62, C.TURRET_FLOOR_Z), (0.0, 0.0, -8.0), None, True),
    )
    for key, fn, nm, loc, rot, dim, gz0 in specs:
        if (obj := _stage_glb(col, fn, nm, loc, rot, dim, gz0, parent)) is not None: props[key] = obj
    bulb_mat = _make_warm_bulb_mat()
    for lk in ("lamp_l", "lamp_r"):
        for ch in props[lk].children_recursive if lk in props else ():
            if ch.type != "MESH": continue
            low = ch.name.lower()
            if not any(k in low for k in ("_light", "_mount", "sconce_a")): ch.hide_render = ch.hide_viewport = True
            elif "_light" in low:
                mats_c = ch.data.materials
                if len(mats_c) == 0: mats_c.append(bulb_mat)
                else:
                    for si in range(len(mats_c)): mats_c[si] = bulb_mat
    return props


def _desert_z(x: float, y: float) -> float:
    pad = C.smoothstep(2.8, 9.5, math.hypot((x - 0.5) * 0.55, y))
    ridge = 3.20 * C.smoothstep(10.0, 44.0, y) * (0.76 + 0.24 * math.sin(x * 0.14 + 0.8))
    dunes = (0.28 * math.sin(x * 0.26 + y * 0.20) + 0.14 * math.cos(x * 0.64 - y * 0.52)) * pad
    return DESERT_GROUND_Z + ridge + dunes + 0.025 * math.sin(x * 2.2 + y * 1.7)


def _build_desert_exterior(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Mode C desert proving ground: 128x128 aerial_rocks_04 terrain + 44 scattered rocks/berms + CARC M1A2 Abrams."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    for v in bm.verts:
        x, y = 12.0 + v.co.x * 56.0, 18.0 + v.co.y * 56.0
        v.co = Vector((x, y, _desert_z(x, y)))
    uv_lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops:
            lp[uv_lay].uv = ((lp.vert.co.x - 12.0) / 112.0 + 0.5, (lp.vert.co.y - 18.0) / 112.0 + 0.5)
    me = bpy.data.meshes.new("Env_Desert_ProvingGround_128")
    me.materials.append(mats["desert_sand"])
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    terrain = bpy.data.objects.new("Env_Desert_ProvingGround_128", me)
    terrain.parent = parent; col.objects.link(terrain)

    # Scatter 44 low-profile angular desert rocks & sandy gravel berms across Y=6..32m (seeded cleanly into terrain)
    rock_me = bpy.data.meshes.new("Env_Desert_Rocks_Berms")
    rock_me.materials.append(mats.get("desert_rock", mats["desert_sand"]))
    bm_rk = bmesh.new()
    for k in range(44):
        u1, u2, u3 = ((k * 37 + 11) % 97) / 97.0, ((k * 53 + 7) % 89) / 89.0, ((k * 29 + 19) % 83) / 83.0
        rx, ry = -2.0 + 28.0 * u1, 6.0 + 26.0 * u2
        is_berm = (k % 5 == 0)
        sx = (1.6 + 1.8 * u3) if is_berm else (0.34 + 0.56 * u3)
        sy = (0.9 + 1.0 * ((k * 17) % 10) / 10.0) if is_berm else (0.28 + 0.42 * ((k * 17) % 10) / 10.0)
        sz = (0.24 + 0.22 * u3) if is_berm else (0.14 + 0.22 * u3)
        res = bmesh.ops.create_icosphere(bm_rk, subdivisions=2, radius=1.0)
        yaw = Matrix.Rotation(u1 * 6.283, 4, "Z")
        base_z = _desert_z(rx, ry) + sz * 0.28
        for v in res["verts"]:
            n = 1.0 + 0.22 * math.sin(v.co.x * 4.2 + k) * math.cos(v.co.y * 3.7 - k)
            p = yaw @ Vector((v.co.x * sx * n, v.co.y * sy * n, v.co.z * sz * (0.90 if v.co.z > 0 else 0.55)))
            v.co = Vector((rx + p.x, ry + p.y, base_z + p.z))
    bmesh.ops.recalc_face_normals(bm_rk, faces=bm_rk.faces)
    bm_rk.to_mesh(rock_me); bm_rk.free()
    rock_me.polygons.foreach_set("use_smooth", [True] * len(rock_me.polygons))
    rocks = bpy.data.objects.new("Env_Desert_Rocks_Berms", rock_me)
    rocks.parent = parent; col.objects.link(rocks)

    # Exact millimeter alignment: `1Tower` muzzle tip at local (+4.695, +0.084, +1.970) -> World (MUZZLE_X, 0, 0)
    base_x, base_y = C.MUZZLE_X - 4.695, -0.084
    abrams = _stage_glb(col, "m1a2_abrams.glb", "Env_M1A2_Abrams_Exterior", (base_x, base_y, DESERT_GROUND_Z), (0.0, 0.0, 90.0), None, True, parent)
    if abrams is not None:
        bpy.context.view_layer.update()
        for ch in abrams.children_recursive:
            if ch.type != "MESH": continue
            low, pts = ch.name.lower(), [ch.matrix_world @ Vector(c) for c in ch.bound_box]
            dx, dy, dz = max(p.x for p in pts) - min(p.x for p in pts), max(p.y for p in pts) - min(p.y for p in pts), max(p.z for p in pts) - min(p.z for p in pts)
            if any(k in low for k in ("plane", "shadow", "ground", "floor", "base")) or (dz < 0.08 and max(dx, dy) > 2.0 and min(p.z for p in pts) < DESERT_GROUND_Z + 0.15):
                ch.hide_render = ch.hide_viewport = True; continue
            for m in ch.data.materials:
                if not (m and m.use_nodes): continue
                for nd in m.node_tree.nodes:
                    if nd.type != "BSDF_PRINCIPLED": continue
                    if nd.inputs["Roughness"].is_linked: m.node_tree.links.remove(nd.inputs["Roughness"].links[0])
                    nd.inputs["Roughness"].default_value = 0.78
                    if "Specular IOR Level" in nd.inputs: nd.inputs["Specular IOR Level"].default_value = 0.22
                    if not nd.inputs["Base Color"].is_linked: nd.inputs["Base Color"].default_value = (0.24, 0.19, 0.12, 1.0)
                    elif not m.node_tree.nodes.get("CARC_Tint"):
                        src = nd.inputs["Base Color"].links[0].from_socket
                        m.node_tree.links.remove(nd.inputs["Base Color"].links[0])
                        mx = m.node_tree.nodes.new("ShaderNodeMix")
                        mx.name, mx.data_type, mx.blend_type = "CARC_Tint", "RGBA", "MULTIPLY"
                        mx.inputs[0].default_value, mx.inputs[7].default_value = 1.0, (0.34, 0.28, 0.18, 1.0)
                        m.node_tree.links.new(src, mx.inputs[6]); m.node_tree.links.new(mx.outputs[2], nd.inputs["Base Color"])
        for f in (918, 919, 926, 944, 978, 1020, 1175):
            kick = SA.recoil_impulse(max(0.0, float(f - C.EV["cannon_fire"])), peak_frame=7.0, settle_frames=62.0, back_overshoot=0.10)
            abrams.location, abrams.rotation_euler = Vector((base_x - 0.075 * kick, base_y, DESERT_GROUND_Z)), Euler((0.0, math.radians(-1.1 * kick), math.radians(90.0)), "XYZ")
            abrams.keyframe_insert("location", frame=f); abrams.keyframe_insert("rotation_euler", frame=f)
    return {"terrain": terrain, "rocks": rocks, "abrams": abrams}


def _create_area_light(col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 72.0, spec: float = 0.62) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"): obj.visible_camera = False
    col.objects.link(obj)
    return obj


def _build_lighting(col: Any) -> dict[str, Any]:
    """Gritty Mode D warm-tungsten (2700-3100K) tactical turret rig -> Mode C balanced desert sun rig."""
    sun_d = bpy.data.lights.new("Light_Desert_Sun", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 0.0, (1.0, 0.91, 0.76), math.radians(0.75)
    sun = bpy.data.objects.new("Light_Desert_Sun", sun_d)
    sun.rotation_euler = tuple(math.radians(a) for a in (52.0, -18.0, -34.0))
    col.objects.link(sun)
    lights: dict[str, Any] = {
        "desert_sun": sun,
        "desert_sky_fill": _create_area_light(col, "Light_Desert_SkyFill", (7.4, -3.6, 4.2), (7.6, 0.0, 0.0), 130.0, (0.64, 0.80, 1.0), 3.6, 110.0, 0.36),
        "turret_key_l": _create_area_light(col, "Light_Turret_TungstenL", (-0.56, -0.78, 0.62), (-0.20, 0.0, 0.01), 115.0, (1.0, 0.56, 0.22), 0.34, 66.0, 0.68),
        "turret_key_r": _create_area_light(col, "Light_Turret_TungstenR", (0.54, -0.72, 0.58), (0.44, 0.0, 0.00), 98.0, (1.0, 0.64, 0.28), 0.38, 70.0, 0.66),
        "turret_rim": _create_area_light(col, "Light_Turret_WarmRim", (0.14, 0.46, 0.66), (0.14, 0.0, 0.02), 78.0, (1.0, 0.70, 0.34), 0.52, 62.0, 0.92),
        "turret_cool_fill": _create_area_light(col, "Light_Turret_ShadowFill", (-0.95, -1.28, -0.14), (0.05, 0.0, 0.00), 10.0, (0.40, 0.52, 0.70), 0.82, 108.0, 0.16),
        "turret_basket_key": _create_area_light(col, "Light_Turret_BasketWarm", (-0.72, -0.82, -0.18), (-0.76, 0.0, -0.62), 54.0, (1.0, 0.58, 0.24), 0.44, 68.0, 0.48),
    }
    _keyframe_light_windows(sun, 3.8, EXT_WINS)
    _keyframe_light_windows(lights["desert_sky_fill"], 130.0, EXT_WINS)
    for key, w in (("turret_key_l", 115.0), ("turret_key_r", 98.0), ("turret_rim", 78.0), ("turret_cool_fill", 10.0), ("turret_basket_key", 54.0)):
        _keyframe_light_windows(lights[key], w, INT_WINS)
    return lights


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build Mode D warm-tungsten riveted Abrams turret -> Mode C desert proving ground."""
    world = _build_dual_world()
    env_root = local_roots.get("env") or bpy.data.objects.new("Env_Root", None)
    if env_root.name not in col.objects:
        col.objects.link(env_root)
    local_roots["env"] = env_root
    int_root, ext_root = bpy.data.objects.new("Env_TurretInterior_Root", None), bpy.data.objects.new("Env_DesertExterior_Root", None)
    for r in (int_root, ext_root):
        r.parent = env_root
        col.objects.link(r)

    turret_shell = _build_turret_shell(col, mats, int_root)
    turret_props = _build_turret_props(col, int_root)
    desert_ext = _build_desert_exterior(col, mats, ext_root)
    _keyframe_tree_visibility(int_root, INT_WINS)
    _keyframe_tree_visibility(ext_root, EXT_WINS)
    lights = _build_lighting(col)
    print(f"[TankEnv] Mode D tungsten riveted turret ({len(turret_shell)} structs, {len(turret_props)} GLBs) -> Mode C Abrams desert", flush=True)
    return {
        "world": world, "env_root": env_root, "int_root": int_root, "ext_root": ext_root,
        "turret_shell": turret_shell, "turret_props": turret_props, "desert_ext": desert_ext, "lights": lights,
    }
