"""chainmail_env.py — Indoor Studio HDRI Mode D Armory, Heavy Forged-Steel Ballistic Clamp Pedestal & Curved Flush `GOYAL S MO` Gorget (<= 315 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import chainmail_contract as C  # noqa: E402

Z_TABLE_TOP = -0.580


def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any = None) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_world() -> Any:
    """Indoor studio `studio_small_09` 4K HDRI (glossy clamp<=0.85, Shot 3 rot_z=218 deg, golden transmission bg 0.20)."""
    try:
        world = cc0.apply_hdri_world(
            C.ASSET_IDS["hdri_armory"], res="4k", strength=0.42, rot_z_deg=148.0,
            camera_bg_linear=(0.004, 0.006, 0.012), camera_bg_strength=0.55,
        )
        nt = world.node_tree
        n_env = next((n for n in nt.nodes if n.type == "TEX_ENVIRONMENT"), None)
        n_bg_ibl = next((n for n in nt.nodes if n.type == "BACKGROUND" and n.inputs["Color"].is_linked), None)
        n_mix_cam = next((n for n in nt.nodes if n.type == "MIX_SHADER"), None)
        n_lp = next((n for n in nt.nodes if n.type == "LIGHT_PATH"), None)
        if n_env and n_bg_ibl and n_mix_cam and n_lp:
            n_c_dif, n_c_gl = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
            n_c_dif.operation, n_c_dif.inputs[1].default_value = "MINIMUM", (1.35, 1.35, 1.35)
            n_c_gl.operation, n_c_gl.inputs[1].default_value = "MINIMUM", (0.85, 0.85, 0.85)
            nt.links.new(n_env.outputs["Color"], n_c_dif.inputs[0])
            nt.links.new(n_env.outputs["Color"], n_c_gl.inputs[0])
            n_mx_c = nt.nodes.new("ShaderNodeMix")
            n_mx_c.data_type, n_mx_c.clamp_factor = "RGBA", True
            nt.links.new(n_lp.outputs["Is Glossy Ray"], n_mx_c.inputs[0])
            nt.links.new(n_c_dif.outputs["Vector"], n_mx_c.inputs[6])
            nt.links.new(n_c_gl.outputs["Vector"], n_mx_c.inputs[7])
            nt.links.new(n_mx_c.outputs[2], n_bg_ibl.inputs["Color"])
            n_map = next((n for n in nt.nodes if n.type == "MAPPING"), None)
            if n_map:
                for f_r, deg in ((1, 148.0), (852, 148.0), (853, 218.0)):
                    n_map.inputs["Rotation"].default_value[2] = math.radians(deg)
                    n_map.inputs["Rotation"].keyframe_insert("default_value", index=2, frame=f_r)
            n_bg_tr = nt.nodes.new("ShaderNodeBackground")
            n_bg_tr.inputs["Color"].default_value, n_bg_tr.inputs["Strength"].default_value = (0.28, 0.18, 0.032, 1.0), 0.20
            n_mix_tr = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(n_lp.outputs["Is Transmission Ray"], n_mix_tr.inputs["Fac"])
            nt.links.new(n_bg_ibl.outputs["Background"], n_mix_tr.inputs[1])
            nt.links.new(n_bg_tr.outputs["Background"], n_mix_tr.inputs[2])
            nt.links.new(n_mix_tr.outputs["Shader"], n_mix_cam.inputs[1])
        return world
    except Exception as exc:  # noqa: BLE001
        print(f"[chainmail_env] HDRI offline fallback ({exc})", flush=True)
    world = bpy.context.scene.world or bpy.data.worlds.new("World_ForgeArmory")
    bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.010, 0.014, 0.024, 1.0), 0.60
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def _add_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, size_y: float | None = None,
) -> Any:
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.energy, ldata.color, ldata.shape, ldata.size = energy, color, ("RECTANGLE" if size_y else "DISK"), size
    if size_y:
        ldata.size_y = size_y
    if hasattr(ldata, "spread"):
        ldata.spread = math.radians(68.0)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location, lobj.rotation_euler = loc, (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lobj.visible_camera = lobj.visible_glossy = lobj.visible_transmission = False
    col.objects.link(lobj)
    return lobj


def _add_point_spec(
    col: Any, name: str, loc: tuple[float, float, float], energy: float,
    color: tuple[float, float, float], radius: float = 0.020, vis_glossy: bool = True,
    tgt: tuple[float, float, float] | None = None, spot_deg: float = 0.0,
) -> Any:
    """Compact point/spot specular accent placed overhead/rear so gel walls & Glock grip stay glare-free."""
    ldata = bpy.data.lights.new(name, type="SPOT" if (tgt and spot_deg > 0.0) else "POINT")
    ldata.energy, ldata.color, ldata.shadow_soft_size = energy, color, radius
    if tgt and spot_deg > 0.0:
        ldata.spot_size, ldata.spot_blend = math.radians(spot_deg), 0.45
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = loc
    if tgt:
        lobj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lobj.visible_camera, lobj.visible_glossy, lobj.visible_transmission = False, vis_glossy, False
    col.objects.link(lobj)
    return lobj


def _keyframe_light_energy(lobj: Any, pairs: tuple[tuple[int, float], ...]) -> None:
    for f, val in pairs:
        lobj.data.energy = float(val)
        lobj.data.keyframe_insert("energy", frame=f)


def _build_lighting(col: Any) -> list[Any]:
    """Mode D Forge Armory lighting: locked f=1..78 (0036), tactical Glock rim, clear golden gel backwash, aimed 0995 spots."""
    key_steel = _add_area_light(col, "Key_Armory_Steel", (-0.64, -0.94, 0.88), (0.04, 0.0, 0.02), 46.0, (0.86, 0.92, 1.00), 0.50, 0.64)
    fill_cool = _add_area_light(col, "Fill_Cool_Macro", (0.24, -1.18, 0.18), (0.06, 0.0, 0.02), 9.0, (0.78, 0.88, 1.00), 0.85, 0.95)
    kick_low = _add_area_light(col, "Kick_Forge_Low", (-0.16, -0.68, -0.44), (0.06, 0.0, -0.02), 10.0, (1.00, 0.48, 0.18), 0.34)
    spec_key = _add_point_spec(col, "Spec_Cool_Steel_Key", (-0.82, -0.78, 0.92), 46.0, (0.88, 0.94, 1.00), radius=0.042)
    spec_mail = _add_point_spec(col, "Spec_Cool_Chainmail_Grazing", (-0.22, -0.46, 0.24), 26.0, (0.90, 0.95, 1.00), radius=0.14)
    spec_bullet = _add_point_spec(col, "Spec_Bullet_Gel_Key", (0.24, -0.52, 0.58), 44.0, (1.00, 0.94, 0.84), radius=0.012)
    glock_rim = _add_area_light(col, "Glock_3200K_RimKicker", (-0.34, 0.36, 0.30), (-0.24, 0.0, -0.01), 0.0, (1.00, 0.72, 0.42), 0.36, 0.28)
    glock_fill = _add_area_light(col, "Glock_Soft_Fill", (-0.52, -0.44, -0.14), (-0.28, -0.01, -0.065), 0.0, (0.86, 0.91, 1.00), 0.38, 0.32)
    glock_fill.data.spread = math.radians(54.0)
    glock_spec = _add_point_spec(col, "Glock_Grip_SpecSpot", (-0.68, -0.14, 0.26), 0.0, (0.90, 0.94, 1.00), radius=0.045, vis_glossy=True, tgt=(-0.25, -0.01, -0.045), spot_deg=44.0)
    glock_spec.visible_diffuse = False
    muzzle_pt = _add_point_spec(col, "Muzzle_Flash_2800K", (C.PISTOL_MUZZLE_X + 0.055, -0.018, 0.004), 0.0, (1.00, 0.36, 0.015), radius=0.016, vis_glossy=False)
    grip_bnc = _add_point_spec(col, "Muzzle_Grip_Bounce_2800K", (-0.14, -0.22, -0.06), 0.0, (1.00, 0.38, 0.03), radius=0.035, vis_glossy=False)
    money_key = _add_point_spec(col, "Spec_MoneyShot_Copper_Key", (0.22, -0.46, 0.42), 0.0, (1.00, 0.86, 0.60), radius=0.008, tgt=(0.155, 0.0, 0.0), spot_deg=34.0)
    money_rim = _add_point_spec(col, "Spec_MoneyShot_Rim", (0.22, 0.30, 0.32), 0.0, (1.00, 0.74, 0.36), radius=0.010, tgt=(0.155, 0.0, 0.0), spot_deg=36.0)

    _keyframe_light_energy(key_steel, ((1, 46.0), (534, 46.0), (535, 8.0), (606, 8.0), (607, 46.0), (C.TOTAL_FRAMES, 46.0)))
    _keyframe_light_energy(fill_cool, ((1, 9.0), (534, 9.0), (535, 1.5), (606, 1.5), (607, 11.0), (852, 11.0), (853, 6.0), (C.TOTAL_FRAMES, 6.0)))
    _keyframe_light_energy(kick_low, ((1, 10.0), (78, 10.0), (79, 2.5), (534, 2.5), (535, 0.90), (606, 0.90), (607, 6.0), (852, 6.0), (853, 2.5), (C.TOTAL_FRAMES, 2.5)))
    _keyframe_light_energy(spec_key, ((1, 46.0), (534, 46.0), (535, 10.0), (606, 10.0), (607, 48.0), (852, 48.0), (853, 32.0), (C.TOTAL_FRAMES, 32.0)))
    _keyframe_light_energy(spec_mail, ((1, 26.0), (78, 26.0), (79, 10.0), (534, 10.0), (535, 3.0), (606, 3.0), (607, 26.0), (852, 26.0), (853, 0.0), (C.TOTAL_FRAMES, 0.0)))
    for f_r, rad_v in ((1, 0.14), (78, 0.14), (79, 0.020), (606, 0.020), (607, 0.14), (852, 0.14), (853, 0.015)):
        spec_mail.data.shadow_soft_size = rad_v
        spec_mail.data.keyframe_insert("shadow_soft_size", frame=f_r)
    _keyframe_light_energy(spec_bullet, ((1, 44.0), (78, 44.0), (79, 12.0), (534, 12.0), (535, 4.0), (606, 4.0), (607, 28.0), (852, 28.0), (853, 14.0), (C.TOTAL_FRAMES, 14.0)))
    _keyframe_light_energy(glock_rim, ((1, 0.0), (534, 0.0), (535, 18.0), (606, 18.0), (607, 0.0), (C.TOTAL_FRAMES, 0.0)))
    _keyframe_light_energy(glock_fill, ((1, 0.0), (534, 0.0), (535, 0.48), (606, 0.48), (607, 0.0), (C.TOTAL_FRAMES, 0.0)))
    _keyframe_light_energy(glock_spec, ((1, 0.0), (534, 0.0), (535, 2.40), (606, 2.40), (607, 0.0), (C.TOTAL_FRAMES, 0.0)))
    _keyframe_light_energy(muzzle_pt, ((1, 0.0), (550, 0.0), (554, 9.5), (570, 8.8), (588, 8.5), (602, 0.0), (C.TOTAL_FRAMES, 0.0)))
    _keyframe_light_energy(grip_bnc, ((1, 0.0), (550, 0.0), (554, 0.85), (588, 0.85), (602, 0.0), (C.TOTAL_FRAMES, 0.0)))
    _keyframe_light_energy(money_key, ((1, 0.0), (852, 0.0), (853, 24.0), (C.TOTAL_FRAMES, 24.0)))
    _keyframe_light_energy(money_rim, ((1, 0.0), (852, 0.0), (853, 24.0), (C.TOTAL_FRAMES, 24.0)))

    return [
        key_steel, fill_cool, kick_low, glock_rim, glock_fill, glock_spec,
        _add_area_light(col, "Rim_Forge_2400K_Right", (-0.42, 0.86, 0.36), (0.01, 0.0, 0.02), 74.0, (1.00, 0.44, 0.14), 0.44, 0.62),
        _add_area_light(col, "Rim_Slate_Top", (0.36, 0.40, 0.96), (0.08, 0.0, 0.06), 54.0, (0.64, 0.80, 1.00), 0.56, 0.72),
        _add_area_light(col, "Back_Gel_Glow", (0.48, 0.44, 0.06), (0.11, 0.0, 0.00), 24.0, (1.00, 0.68, 0.18), 0.44, 0.52),
        _add_area_light(col, "Gel_Rear_Flank_2800K", (0.42, 0.46, -0.04), (0.11, 0.0, 0.00), 20.0, (1.00, 0.66, 0.16), 0.42, 0.48),
        _add_area_light(col, "Wall_Gel_Backwash", (0.26, 0.64, 0.02), (0.55, 1.53, 0.00), 50.0, (1.00, 0.65, 0.18), 0.80, 0.85),
        _add_area_light(col, "Wall_Forge_Sconce", (-0.12, 0.95, -0.05), (-0.12, 1.55, -0.05), 34.0, (1.00, 0.42, 0.12), 0.44),
        spec_key, spec_mail, spec_bullet, muzzle_pt, grip_bnc, money_key, money_rim,
        _add_point_spec(col, "Spec_Forge_2400K_Rim", (-0.36, 0.78, 0.34), 68.0, (1.00, 0.42, 0.12), radius=0.044),
    ]


def _build_armory_architecture(col: Any, mats: dict[str, Any], env_root: Any) -> list[Any]:
    """Heavy beveled stone armory test-bay bench & deep mood-lit gothic masonry rear wall with offset pilasters."""
    objs: list[Any] = []
    bm = bmesh.new()
    res = bmesh.ops.create_cube(bm, size=1.0)
    for v in res["verts"]:
        v.co = Vector((v.co.x * 2.40 + 0.15, v.co.y * 1.45 + 0.15, v.co.z * 0.14 + Z_TABLE_TOP - 0.07))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.012, segments=3, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        f.smooth = True
    objs.append(_finish_mesh("Armory_Stone_Table", bm, [mats["armory_stone"]], col, env_root))

    bm_w = bmesh.new()
    rw = bmesh.ops.create_cube(bm_w, size=1.0)
    for v in rw["verts"]:
        v.co = Vector((v.co.x * 5.2 + 0.2, v.co.y * 0.24 + 1.65, v.co.z * 3.4 + 0.35))
    # Pilasters offset cleanly away from Glock slide (0588) & gorget top center (0995)
    for px in (-1.35, -0.88, 1.12, 1.88):
        rp = bmesh.ops.create_cube(bm_w, size=1.0)
        for v in rp["verts"]:
            v.co = Vector((v.co.x * 0.22 + px, v.co.y * 0.22 + 1.46, v.co.z * 3.2 + 0.35))
    for f in bm_w.faces:
        f.smooth = False
    objs.append(_finish_mesh("Armory_Stone_Wall", bm_w, [mats["armory_stone"]], col, env_root))
    return objs


def _add_box(bm: Any, ctr: tuple[float, float, float], dims: tuple[float, float, float], mat_idx: int, bev: float = 0.0025) -> None:
    res = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(res)
    for v in res:
        v.co = Vector((v.co.x * dims[0] + ctr[0], v.co.y * dims[1] + ctr[1], v.co.z * dims[2] + ctr[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        bres = bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=2, affect="EDGES", clamp_overlap=True)
        vset.update(bres.get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def _add_hex_bolt(bm: Any, ctr: tuple[float, float, float], radius: float, height: float, mat_idx: int) -> None:
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=radius, radius2=radius, depth=height)["verts"]
    vset = set(res)
    for v in res:
        v.co = Vector((v.co.x + ctr[0], v.co.y + ctr[1], v.co.z + ctr[2]))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, False


def _build_ballistic_pedestal(col: Any, mats: dict[str, Any], stand_root: Any) -> list[Any]:
    """Heavy gritty forged-steel & dark timber ballistic test-rig clamp pedestal (replaces smooth wooden barstool!)."""
    bm = bmesh.new()
    cx = 0.5 * (C.GEL_X0 + C.GEL_X1)
    h_post = C.GEL_Z0 - 0.022 - (Z_TABLE_TOP + 0.026)
    z_mid = Z_TABLE_TOP + 0.026 + 0.5 * h_post

    # Heavy bolted forged-steel baseplate + 4 hex anchor bolts on stone bench
    _add_box(bm, (cx, 0.0, Z_TABLE_TOP + 0.013), (0.28, 0.34, 0.026), mat_idx=0, bev=0.003)
    for bx in (cx - 0.105, cx + 0.105):
        for by in (-0.135, 0.135):
            _add_hex_bolt(bm, (bx, by, Z_TABLE_TOP + 0.032), 0.011, 0.014, mat_idx=0)

    # Twin vertical forged-steel I-beam stanchions + cross-brace + dark weathered timber core block
    for sy in (-0.088, 0.088):
        _add_box(bm, (cx, sy, z_mid), (0.044, 0.022, h_post), mat_idx=0, bev=0.002)
        _add_box(bm, (cx - 0.020, sy, z_mid), (0.010, 0.044, h_post), mat_idx=0, bev=0.0015)
        _add_box(bm, (cx + 0.020, sy, z_mid), (0.010, 0.044, h_post), mat_idx=0, bev=0.0015)
    _add_box(bm, (cx, 0.0, z_mid), (0.072, 0.138, h_post - 0.010), mat_idx=1, bev=0.004)
    # Bolted horizontal forged-steel tie plates clamping the dark timber post
    for bz in (z_mid - 0.085, z_mid + 0.085):
        _add_box(bm, (cx, 0.0, bz), (0.088, 0.228, 0.028), mat_idx=0, bev=0.002)
        for by in (-0.088, 0.088):
            _add_hex_bolt(bm, (cx - 0.048, by, bz), 0.008, 0.010, mat_idx=0)

    # Heavy forged-steel ballistic cradle tray + 4 corner clamping L-brackets gripping gel base
    _add_box(bm, (cx, 0.0, C.GEL_Z0 - 0.012), (0.224, 0.304, 0.024), mat_idx=0, bev=0.003)
    for bx in (C.GEL_X0 + 0.012, C.GEL_X1 - 0.012):
        for by in (-C.GEL_HALF_Y - 0.006, C.GEL_HALF_Y + 0.006):
            _add_box(bm, (bx, by, C.GEL_Z0 + 0.016), (0.028, 0.012, 0.042), mat_idx=0, bev=0.0015)
            _add_hex_bolt(bm, (bx, by + (0.008 if by > 0 else -0.008), C.GEL_Z0 + 0.018), 0.006, 0.010, mat_idx=0)

    pedestal = _finish_mesh("Hero_Ballistic_Clamp_Pedestal", bm, [mats["stand_steel"], mats["oak_stand"]], col, stand_root)
    return [pedestal]


def _gorget_outer_y(x: float, z: float) -> float:
    """Exact analytic -Y outer surface coordinate of `Hero_Steel_Gorget` (including +2.25mm solidify offset)."""
    fv = C.clamp((z - C.GORGET_Z0) / max(1e-5, C.GORGET_Z1 - C.GORGET_Z0), 0.0, 1.0)
    x_ctr = C.lerp(0.111, 0.108, fv)
    rx = C.lerp(0.110, 0.090, fv)
    ry = C.lerp(0.144, 0.116, fv)
    ca_pow = C.clamp(abs(x - x_ctr) / max(1e-5, rx), 0.0, 0.96)
    ca = ca_pow ** (1.0 / 0.78)
    sa = math.sqrt(max(1e-6, 1.0 - ca * ca))
    return -ry * (sa ** 0.78) - 0.0023


def _build_steel_gorget_and_brand(col: Any, mats: dict[str, Any], stand_root: Any) -> list[Any]:
    """Curved forged gunmetal gorget seated flush over gel top + curved brushed-silver `GOYAL S MO`."""
    objs: list[Any] = []
    bm = bmesh.new()
    n_u, n_v = 56, 12
    grid: list[list[Any]] = []
    for iv in range(n_v):
        fv = iv / (n_v - 1)
        z = C.lerp(C.GORGET_Z0, C.GORGET_Z1, fv)
        x_ctr, rx, ry = C.lerp(0.111, 0.108, fv), C.lerp(0.110, 0.090, fv), C.lerp(0.144, 0.116, fv)
        row = []
        for iu in range(n_u):
            ang = 2.0 * math.pi * iu / n_u
            ca, sa = math.cos(ang), math.sin(ang)
            x = x_ctr + rx * (max(1e-6, abs(ca)) ** 0.78) * (1.0 if ca >= 0.0 else -1.0)
            y = ry * (max(1e-6, abs(sa)) ** 0.78) * (1.0 if sa >= 0.0 else -1.0)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for iv in range(n_v - 1):
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            bm.faces.new((grid[iv][iu], grid[iv][iun], grid[iv + 1][iun], grid[iv + 1][iu]))
    for f in bm.faces:
        f.smooth = True
    gorget = _finish_mesh("Hero_Steel_Gorget", bm, [mats["gorget_steel"]], col, stand_root)
    sol = gorget.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0045, 0.0
    bev = gorget.modifiers.new("Bevel", "BEVEL")
    bev.width, bev.segments = 0.0014, 2
    objs.append(gorget)

    # Generate 3D font geometry, convert to mesh & analytically conform EVERY vertex flush onto the curved gorget wall!
    fcurve = bpy.data.curves.new("Gorget_Brand_Text_Curve", type="FONT")
    fcurve.body = C.BRAND_TEXT
    fcurve.align_x, fcurve.align_y = "CENTER", "CENTER"
    fcurve.size, fcurve.extrude, fcurve.bevel_depth = 0.0172, 0.00075, 0.00018
    fcurve.space_character, fcurve.resolution_u = 1.05, 8
    font_path = _EP_SRC.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    if font_path.is_file():
        fcurve.font = bpy.data.fonts.load(str(font_path))
    fcurve.materials.append(mats["brand_engrave"])
    tmp_txt = bpy.data.objects.new("_Tmp_Brand_Font", fcurve)
    col.objects.link(tmp_txt)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    eval_mesh = bpy.data.meshes.new_from_object(tmp_txt.evaluated_get(dg))
    bpy.data.objects.remove(tmp_txt, do_unlink=True)
    bpy.data.curves.remove(fcurve)

    # Conform flat font (X=width, Y=height, Z=extrude depth) flush onto curved -Y gorget surface
    x_mid, z_mid = C.BRAND_POS[0], C.BRAND_POS[2]
    for v in eval_mesh.vertices:
        wx = x_mid + v.co.x
        wz = z_mid + v.co.y
        # Extrude outward (-Y) by 0.2..1.7mm strictly flush to gorget super-ellipse contour
        wy = _gorget_outer_y(wx, wz) - (v.co.z + 0.00085)
        v.co = Vector((wx, wy, wz))
    eval_mesh.update()
    brand_obj = bpy.data.objects.new("Hero_Gorget_Brand_GOYAL_S_MO", eval_mesh)
    brand_obj.parent = stand_root
    col.objects.link(brand_obj)
    objs.append(brand_obj)
    return objs


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Indoor-Studio Mode D Forge Armory world, lighting, heavy ballistic clamp pedestal & curved flush gorget."""
    world = _build_world()
    lights = _build_lighting(col)
    arch = _build_armory_architecture(col, mats, local_roots["env"])
    stand = _build_ballistic_pedestal(col, mats, local_roots["stand"])
    gorget = _build_steel_gorget_and_brand(col, mats, local_roots["stand"])
    return {"world": world, "lights": lights, "arch": arch, "stand": stand, "gorget": gorget}
