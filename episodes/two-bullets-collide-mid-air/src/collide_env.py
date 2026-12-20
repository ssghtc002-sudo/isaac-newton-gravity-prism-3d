"""collide_env.py — Mode A/D Deep Charcoal-Indigo Ballistics Chronography Tunnel, Ransom Barrels & Rail (<= 295 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import collide_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish(name: str, bm: Any, mats: tuple[Any, ...], col: Any, parent: Any = None) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _add_box(bm: Any, ctr: tuple[float, float, float], dim: tuple[float, float, float], bev: float = 0.003, mat_idx: int = 0) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = Vector((v.co.x * dim[0] + ctr[0], v.co.y * dim[1] + ctr[1], v.co.z * dim[2] + ctr[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            res = bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
            vset.update(res.get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, (bev > 0.0)


def _add_cyl(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, segs: int = 40, mat_idx: int = 0) -> None:
    a, b = Vector(p0), Vector(p1)
    ax = b - a
    if ax.length < 1e-6:
        return
    xf = Matrix.Translation(0.5 * (a + b)) @ ax.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    verts = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=ax.length)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = xf @ v.co
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def _kf_energy(light_d: Any, samples: list[tuple[int, float]]) -> None:
    for f, e in samples:
        light_d.energy = float(e)
        light_d.keyframe_insert("energy", frame=int(f))
    if light_d.animation_data and light_d.animation_data.action:
        for fc in SA.iter_action_fcurves(light_d.animation_data.action, getattr(light_d.animation_data, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def _add_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    size_xy: tuple[float, float], energy: float, color: tuple[float, float, float],
) -> tuple[Any, Any]:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape, ld.size, ld.size_y = "RECTANGLE", float(size_xy[0]), float(size_xy[1])
    ld.energy, ld.color = float(energy), color
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()
    # Day-1 Guardrail: ZERO mirror-bar reflections or floating light boxes!
    lo.visible_camera = lo.visible_glossy = lo.visible_transmission = False
    col.objects.link(lo)
    return lo, ld


def _build_world_and_lights(col: Any) -> dict[str, Any]:
    """Mode A/D Hybrid: 4K `studio_small_09.exr` IBL (1.30) gated via `Is Camera Ray` to deep charcoal-indigo."""
    try:
        world = cc0.apply_hdri_world(C.ASSET_IDS["hdri_studio"], res="4k", strength=1.30, rot_z_deg=44.0)
        nt = world.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
        env_sock = out.inputs["Surface"].links[0].from_socket
        nt.links.remove(out.inputs["Surface"].links[0])
        lp = nt.nodes.new("ShaderNodeLightPath")
        bg_cam = nt.nodes.new("ShaderNodeBackground")
        bg_cam.inputs["Color"].default_value = (0.016, 0.024, 0.040, 1.0)
        bg_cam.inputs["Strength"].default_value = 1.0
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"])
        nt.links.new(env_sock, mx.inputs[1])
        nt.links.new(bg_cam.outputs["Background"], mx.inputs[2])
        nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    except Exception as exc:  # noqa: BLE001
        print(f"[collide_env] HDRI fallback ({exc})", flush=True)
        world = bpy.context.scene.world or bpy.data.worlds.new("World_ChronoBay")
        bpy.context.scene.world, world.use_nodes = world, True
        nt = world.node_tree
        nt.nodes.clear()
        out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.016, 0.024, 0.040, 1.0), 1.0
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm overhead-front key bringing out lustrous copper FMJ rifling & dark hammered lead
    _, key_d = _add_area_light(col, "Key_WarmCopper", (-0.52, -0.78, 1.42), C.COLLISION_POS, (0.90, 0.55), 52.0, (1.0, 0.90, 0.78))
    # Cool-slate back-right & back-left rims carving razor-sharp metallic edges against architectural bay
    _, rim_r = _add_area_light(col, "Rim_CoolSlate_R", (0.75, 0.62, 1.38), C.COLLISION_POS, (1.10, 0.45), 60.0, (0.58, 0.78, 1.0))
    _, rim_l = _add_area_light(col, "Rim_CoolSlate_L", (-0.75, 0.58, 1.28), C.COLLISION_POS, (0.95, 0.42), 46.0, (0.64, 0.80, 1.0))
    # Soft front-low fill reading anodized chronograph rail, brushed steel tray & GOYAL S MO laser etch
    _, fill_d = _add_area_light(col, "Fill_RailAndTray", (0.28, -0.92, 0.96), (0.0, 0.0, 0.67), (1.15, 0.55), 32.0, (0.86, 0.91, 0.98))

    # Subtle architectural bay wall & bench wash so rear baffles & bench read at gritty sRGB 14-28 (ZERO black void!)
    _, arch_w = _add_area_light(col, "Arch_RearWall_Wash", (0.0, 2.20, 2.35), (0.0, 4.90, 1.15), (3.40, 0.95), 95.0, (0.48, 0.64, 0.92))
    _, arch_b = _add_area_light(col, "Arch_Bench_Rim", (0.0, 1.35, 1.65), (0.0, 0.45, 0.56), (2.20, 0.60), 38.0, (0.56, 0.72, 0.96))

    # P2 Finale low grazing rim highlight catching brushed-steel tray grain right under the settled fused pancake!
    _, tray_rim = _add_area_light(col, "Tray_Grain_Rim", (-0.38, 0.48, 0.742), (0.0, 0.0, C.Z_TRAY_TOP), (0.76, 0.12), 8.0, (0.88, 0.93, 1.0))
    _kf_energy(tray_rim, [
        (1, 6.0), (C.EV["drop_release"] - 20, 6.0), (C.EV["tray_impact"], 26.0), (C.TOTAL_FRAMES, 30.0),
    ])

    # Beat 2 macro cutaway grazing directional raking light (<= 1.1W) so dark gunmetal lead stays rich & high-contrast!
    _, cut_d = _add_area_light(col, "Cutaway_Macro_Fill", (-0.46, -0.24, 1.18), C.COLLISION_POS, (0.30, 0.22), 0.0, (1.0, 0.94, 0.86))
    _kf_energy(cut_d, [
        (1, 0.0), (C.EV["cutaway_open_start"], 0.0), (C.EV["cutaway_open_end"], 1.05),
        (C.EV["cutaway_close_start"], 1.05), (C.EV["cutaway_close_end"], 0.0), (C.TOTAL_FRAMES, 0.0),
    ])

    # Transient molten-amber impact & cold-weld bounce POINT light (ALL visibility flags False!)
    sp_d = bpy.data.lights.new("Impact_Weld_Bounce", type="POINT")
    sp_d.shadow_soft_size, sp_d.color, sp_d.energy = 0.022, (1.0, 0.44, 0.05), 0.0
    sp_o = bpy.data.objects.new("Impact_Weld_Bounce", sp_d)
    sp_o.location = (0.0, -0.055, C.COLLISION_AXIS_Z + 0.015)
    sp_o.visible_camera = sp_o.visible_glossy = sp_o.visible_transmission = False
    col.objects.link(sp_o)
    f_imp, f_w = C.EV["impact_slam"], C.EV["weld_lock"]
    _kf_energy(sp_d, [
        (1, 0.0), (f_imp - 1, 0.0), (f_imp, 10.5), (f_imp + 6, 7.0), (f_imp + 22, 0.0),
        (f_w - 6, 0.0), (f_w, 0.0), (f_w + 18, 0.0), (C.TOTAL_FRAMES, 0.0),
    ])
    return {
        "world": world, "key": key_d, "rim_r": rim_r, "rim_l": rim_l,
        "fill": fill_d, "arch_w": arch_w, "arch_b": arch_b, "tray_rim": tray_rim, "cut": cut_d, "spark": sp_d,
    }


def _build_tunnel_and_bokeh_gates(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """Dark charcoal-indigo architectural ballistics bay + anchored rear pilasters & wall-braced crossbeams."""
    bm = bmesh.new()
    # Enclosed dark bay floor, back wall, side walls, ceiling & heavy optical range bench
    _add_box(bm, (0.0, 1.5, -0.05), (5.8, 8.8, 0.10), bev=0.0, mat_idx=0)      # Floor (top at Z=0.0)
    _add_box(bm, (0.0, 5.2, 1.40), (5.8, 0.14, 3.0), bev=0.0, mat_idx=0)      # Rear range baffle wall
    _add_box(bm, (-2.75, 1.5, 1.40), (0.14, 8.8, 3.0), bev=0.0, mat_idx=0)    # Left wall
    _add_box(bm, (2.75, 1.5, 1.40), (0.14, 8.8, 3.0), bev=0.0, mat_idx=0)     # Right wall
    _add_box(bm, (0.0, 1.5, 2.75), (5.8, 8.8, 0.14), bev=0.0, mat_idx=0)      # Ceiling
    for ry in (0.95, 2.05, 3.25, 4.45):
        _add_box(bm, (0.0, ry, 2.58), (5.4, 0.14, 0.16), bev=0.004, mat_idx=1)
    # Optical range bench supporting rail & barrels
    _add_box(bm, (0.0, 0.28, C.Z_BENCH_TOP * 0.5), (2.40, 1.05, C.Z_BENCH_TOP), bev=0.005, mat_idx=1)
    # Wall-to-wall overhead gate crossbeams & subtle high top strips (anchored cleanly into +/-2.75m side walls)
    for gy in (0.95, 1.85, 2.85, 3.95):
        _add_box(bm, (0.0, gy, 1.98), (5.42, 0.095, 0.075), bev=0.004, mat_idx=1)
        _add_box(bm, (0.0, gy, 1.935), (3.90, 0.020, 0.012), bev=0.001, mat_idx=2)

    tunnel = _finish("Env_Chrono_Tunnel", bm, (mats["tunnel_wall"], mats["anodized_rail"], mats["chrono_gate_glow"]), col, parent)
    # P0 HDRI Unblock: camera sees dark architectural bay while glossy/shadow rays pass through to 4K studio HDRI!
    tunnel.visible_glossy = False
    tunnel.visible_shadow = False

    # Rear-wall pilasters tucked strictly along Y >= 4.95m with grounded dark base plinths at Z=0.0..0.06m (ZERO floating rods!)
    bm_p = bmesh.new()
    _add_box(bm_p, (0.0, 5.04, 0.030), (5.40, 0.24, 0.060), bev=0.004, mat_idx=0)  # Full-width rear floor plinth
    for bx in (-2.0, -1.35, -0.70, 0.0, 0.70, 1.35, 2.0):
        _add_box(bm_p, (bx, 5.05, 1.38), (0.12, 0.14, 2.76), bev=0.004, mat_idx=0)
        _add_box(bm_p, (bx, 5.02, 0.032), (0.24, 0.24, 0.064), bev=0.004, mat_idx=0)

    posts = _finish("Env_Chrono_Bay_Posts", bm_p, (mats["anodized_rail"], mats["chrono_gate_glow"]), col, parent)
    posts.visible_glossy = False
    posts.visible_shadow = False
    return tunnel, posts


def _build_chrono_rail_and_brand(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Machined dark anodized chronograph rail + brushed-steel landing tray + laser-etched matte GOYAL S MO."""
    bm = bmesh.new()
    rh = C.Z_TRAY_TOP - C.Z_BENCH_TOP  # 0.120 m total rail height
    rz_mid = C.Z_BENCH_TOP + rh * 0.5
    # Main dark anodized extruded measurement rail body
    _add_box(bm, (0.0, 0.0, rz_mid - 0.004), (C.RAIL_HALF_X * 2.0, abs(C.RAIL_FRONT_Y) * 2.0, rh - 0.008), bev=0.004, mat_idx=0)
    # Recessed lower mounting flange & 6 precision stainless bolts along front edge
    _add_box(bm, (0.0, 0.0, C.Z_BENCH_TOP + 0.012), (C.RAIL_HALF_X * 2.04, abs(C.RAIL_FRONT_Y) * 2.18, 0.024), bev=0.002, mat_idx=0)
    for bx in (-0.38, -0.22, -0.09, 0.09, 0.22, 0.38):
        _add_cyl(bm, (bx, -0.088, C.Z_BENCH_TOP + 0.024), (bx, -0.088, C.Z_BENCH_TOP + 0.031), 0.0055, 0.0055, 20, mat_idx=2)

    # Dark brushed-steel landing tray inset cleanly on top at Z = C.Z_TRAY_TOP (0.680 m)
    _add_box(bm, (0.0, 0.0, C.Z_TRAY_TOP - 0.006), (0.500, 0.148, 0.012), bev=0.002, mat_idx=1)
    # Precision side calibration scale ticks along upper front bezel (subtle matte silver)
    for k in range(-12, 13):
        tx = k * 0.018
        th = 0.0055 if (k % 5 == 0) else 0.0032
        _add_box(bm, (tx, C.RAIL_FRONT_Y - 0.0008, C.Z_TRAY_TOP - 0.010), (0.0012, 0.0012, th), bev=0.0, mat_idx=3)

    rail_obj = _finish(
        "Env_Chronograph_Rail", bm,
        (mats["anodized_rail"], mats["steel_tray"], mats["chrome_bolt"], mats["scale_tick"]), col, parent,
    )

    # In-world 3D laser-etched `GOYAL S MO` dead-center on anodized rail front face (ZERO 2D overlay, Emission=0!)
    curve = bpy.data.curves.new("Brand_GoyalSMo_Curve", type="FONT")
    curve.body = C.BRAND_TEXT
    curve.align_x, curve.align_y = "CENTER", "CENTER"
    curve.size = 0.0148  # ~90 mm total width -> fits cleanly inside |NDC X| <= 0.62 in Beat 3!
    curve.space_character = 1.08
    curve.extrude = 0.00055
    curve.bevel_depth = 0.00018
    font_p = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    if font_p.is_file():
        curve.font = bpy.data.fonts.load(str(font_p))
    brand_obj = bpy.data.objects.new("Env_Brand_GoyalSMo", curve)
    brand_obj.location = C.BRAND_POS
    brand_obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    brand_obj.data.materials.append(mats["brand_silver"])
    brand_obj.parent = parent
    col.objects.link(brand_obj)
    return {"rail": rail_obj, "brand": brand_obj}


def _build_opposing_ransom_barrels(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Twin opposing coaxial machined Ransom test-barrel fixtures visibly framing Beat 1B edges at Z = COLLISION_AXIS_Z."""
    bm = bmesh.new()
    z_ax = C.COLLISION_AXIS_Z
    for sign in (-1.0, 1.0):
        mx = sign * C.BARREL_MUZZLE_X
        bx_far = sign * (C.BARREL_MUZZLE_X + 0.42)
        # Machined heavy fluted bull-barrel tube with recessed dark bore & crowned stainless-edge muzzle chamfer
        _add_cyl(bm, (mx + sign * 0.005, 0.0, z_ax), (bx_far, 0.0, z_ax), 0.0205, 0.0235, 48, mat_idx=0)
        _add_cyl(bm, (mx, 0.0, z_ax), (mx + sign * 0.006, 0.0, z_ax), 0.0158, 0.0205, 48, mat_idx=2)
        _add_cyl(bm, (mx - sign * 0.0004, 0.0, z_ax), (mx + sign * 0.016, 0.0, z_ax), 0.0102, 0.0102, 32, mat_idx=3)
        # Stepped muzzle reinforcement collar + knurled thread protector + receiver sleeve
        _add_cyl(bm, (mx + sign * 0.016, 0.0, z_ax), (mx + sign * 0.036, 0.0, z_ax), 0.0245, 0.0245, 48, mat_idx=0)
        _add_cyl(bm, (mx + sign * 0.095, 0.0, z_ax), (mx + sign * 0.235, 0.0, z_ax), 0.0285, 0.0285, 48, mat_idx=1)
        # Heavy beveled Ransom clamping V-block & vertical stanchion bolted cleanly outside steel tray (+/-0.250m)
        cx = mx + sign * 0.172
        _add_box(bm, (cx, 0.0, z_ax - 0.012), (0.096, 0.088, 0.082), bev=0.004, mat_idx=1)
        st_h = (z_ax - 0.052) - C.Z_TRAY_TOP
        _add_box(bm, (cx, 0.0, C.Z_TRAY_TOP + st_h * 0.5), (0.068, 0.072, st_h), bev=0.004, mat_idx=1)
        _add_box(bm, (cx, 0.0, C.Z_TRAY_TOP + 0.012), (0.118, 0.125, 0.024), bev=0.003, mat_idx=1)
        # Stainless socket-head clamp bolts
        for dy in (-0.030, 0.030):
            _add_cyl(bm, (cx - 0.026, dy, z_ax + 0.028), (cx - 0.026, dy, z_ax + 0.036), 0.0045, 0.0045, 20, mat_idx=2)
            _add_cyl(bm, (cx + 0.026, dy, z_ax + 0.028), (cx + 0.026, dy, z_ax + 0.036), 0.0045, 0.0045, 20, mat_idx=2)

    return _finish(
        "Env_Ransom_Barrels", bm,
        (mats["barrel_blued"], mats["anodized_rail"], mats["chrome_bolt"], mats["bore_black"]), col, parent,
    )


def build_environment(col: Any, mats: dict[str, Any], roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble full Mode A/D ballistics chronography bay, Ransom barrels, chronograph rail & studio lights."""
    lights = _build_world_and_lights(col)
    tunnel, bay_posts = _build_tunnel_and_bokeh_gates(col, mats, roots["env"])
    rail_info = _build_chrono_rail_and_brand(col, mats, roots["env"])
    barrels = _build_opposing_ransom_barrels(col, mats, roots["env"])
    return {"lights": lights, "tunnel": tunnel, "bay_posts": bay_posts, "barrels": barrels, **rail_info}
