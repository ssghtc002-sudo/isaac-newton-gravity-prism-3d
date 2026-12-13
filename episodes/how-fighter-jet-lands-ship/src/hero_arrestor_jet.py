"""hero_arrestor_jet.py — Hero F/A-18E Super Hornet, Oleo Gear, Forged Tailhook (`GOYAL S MO HOOK-3`) & Afterburners (Ep #17, <= 340 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import arrestor_contract as C
import cc0_assets as cc0
import hero_arrestor_canopy as CANOPY
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
AIRFRAME_Z_OFF = -0.22  # Belly Z offset in Jet_Root so uncompressed belly sits ~1.50m above deck
NOZZLE_X, NOZZLE_Y, NOZZLE_Z = -8.84, 0.555, 0.48
HINGE_LOCAL = (-5.25, 0.0, 0.08)


def _walk_meshes(root: Any) -> list[Any]:
    out, stack = [], [root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type == "MESH" and cur.data is not None:
            out.append(cur)
    return out


def _make_mesh_obj(col: Any, name: str, bm: Any, mat: Any | None, parent: Any = None, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_cyl(col: Any, name: str, r0: float, r1: float, length: float, segs: int, mat: Any, parent: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), cap: bool = True) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length)
    obj = _make_mesh_obj(col, name, bm, mat, parent, smooth=True)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    return obj


def _make_box_bevel(col: Any, name: str, size: tuple[float, float, float], mat: Any, parent: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), bev: float = 0.012, edge_split_deg: float = 0.0) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    if bev > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, affect="EDGES", clamp_overlap=True)
    obj = _make_mesh_obj(col, name, bm, mat, parent, smooth=True)
    obj.location, obj.rotation_euler = Vector(loc), Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if edge_split_deg > 0.0:
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.use_edge_angle, mod.split_angle = True, math.radians(edge_split_deg)
    return obj


def _collect_jet_keyframes() -> list[int]:
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=4,
        dense_windows=(
            (190, 224), (328, 352), (424, 444), (540, 646),
            (1020, 1070), (1116, 1130), (1182, 1240), (1728, 1896),
        ),
    )


def _dup_wheel(col: Any, src_root: Any, name: str, parent: Any, scale: float) -> Any:
    dup = bpy.data.objects.new(name, None)
    dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.12
    dup.parent = parent
    dup.scale = (scale, scale, scale)
    dup.rotation_euler = Euler((0.0, 0.0, -math.pi * 0.5), "XYZ")  # Axle along +Y, rolls along +X
    col.objects.link(dup)
    for ch in src_root.children:
        cp = ch.copy()
        cp.name, cp.parent = f"{name}_{ch.name}", dup
        col.objects.link(cp)
    return dup


def _build_airframe_and_gear(col: Any, jet_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Import real `fa18_super_hornet.glb` (+X nose) + F414 turkey-feather nozzles + 4x telescoping landing wheels."""
    airframe = cc0.import_3d_asset(ASSETS_DIR / "fa18_super_hornet.glb", root_name="Hero_FA18E_Airframe", collection=col, ground_z0=True)
    airframe.parent = jet_root
    airframe.location = Vector((0.0, 0.0, AIRFRAME_Z_OFF))
    airframe.rotation_euler = Euler((0.0, 0.0, -math.pi * 0.5), "XYZ")  # Native +Y nose -> World +X forward!
    air_meshes = _walk_meshes(airframe)
    CANOPY.clean_fa18_airframe_and_canopy(col, jet_root, airframe, air_meshes, mats, AIRFRAME_Z_OFF)

    # Real sculpted 3-part aircraft wheel template (`R=0.38m`, tire + inner/outer bolted aluminum hubs)
    w_tpl = cc0.import_3d_asset(ASSETS_DIR / "aircraft_landing_wheel.glb", root_name="Hero_Wheel_Main_L", collection=col, ground_z0=False)
    for wm in _walk_meshes(w_tpl):
        for p in wm.data.polygons:
            p.use_smooth = True
        mat_w = mats["jet_tire_rubber"] if "tire" in wm.name.lower() else mats["jet_wheel_hub"]
        if wm.data.materials:
            for i in range(len(wm.data.materials)):
                wm.data.materials[i] = mat_w
        else:
            wm.data.materials.append(mat_w)

    gear_specs = (
        ("Main_L", -1.35, 1.62, 0.04, -1.16, 1.00, 0.380, True),
        ("Main_R", -1.35, -1.62, 0.04, -1.16, 1.00, 0.380, False),
        ("Nose_L", 4.55, 0.24, 0.72, -1.36, 0.68, 0.258, False),
        ("Nose_R", 4.55, -0.24, 0.72, -1.36, 0.68, 0.258, False),
    )
    # Heavy carrier nose-gear barrel, drag brace, twin open nose-bay doors, catapult bar & warm approach landing light!
    _make_cyl(col, "Hero_StrutUpper_Nose", 0.095, 0.105, 1.25, 24, mats["jet_airframe_dark"], jet_root, (4.55, 0.0, 0.095), cap=False)
    _make_cyl(col, "Hero_NoseGear_GlandCollar", 0.118, 0.118, 0.14, 24, mats["mk7_sheave_castiron"], jet_root, (4.55, 0.0, -0.50))
    _make_cyl(col, "Hero_NoseGear_DragBrace", 0.044, 0.044, 0.95, 16, mats["jet_airframe_dark"], jet_root, (4.84, 0.0, 0.14), (0.0, -34.0, 0.0))
    for s_tag, sy_d, rx_d in (("Stbd", -0.40, 8.0), ("Port", 0.40, -8.0)):
        _make_box_bevel(col, f"Hero_NoseGear_BayDoor_{s_tag}", (1.32, 0.036, 0.58), mats["jet_airframe_grey"], jet_root, (4.72, sy_d, 0.24), (rx_d, 0.0, 0.0), bev=0.008)
    _make_cyl(col, "Hero_NoseLight_Housing", 0.088, 0.078, 0.14, 20, mats["jet_airframe_dark"], jet_root, (4.65, 0.0, -0.26), (0.0, 90.0, 0.0))
    _make_cyl(col, "Hero_NoseLight_Lens", 0.072, 0.072, 0.025, 20, mats.get("landing_light", mats["worklight_tungsten"]), jet_root, (4.72, 0.0, -0.26), (0.0, 90.0, 0.0))
    ld_nl = bpy.data.lights.new("Light_Jet_NoseLanding", type="SPOT")
    ld_nl.color, ld_nl.energy, ld_nl.spot_size, ld_nl.spot_blend = (1.0, 0.88, 0.62), 620.0, math.radians(52.0), 0.45
    nl_obj = bpy.data.objects.new("Light_Jet_NoseLanding", ld_nl)
    nl_obj.parent, nl_obj.location, nl_obj.rotation_euler = jet_root, Vector((4.78, 0.0, -0.26)), Euler((0.0, math.radians(82.0), 0.0), "XYZ")
    col.objects.link(nl_obj)

    gears: list[dict[str, Any]] = []
    for nm, gx, gy, z_top, z_ext, w_sc, rad, use_tpl in gear_specs:
        is_nose = "Nose" in nm
        if not is_nose:
            sgn = 1.0 if gy > 0 else -1.0
            _make_cyl(col, f"Hero_StrutUpper_{nm}", 0.082, 0.094, 0.64, 24, mats["jet_airframe_dark"], jet_root, (gx, gy, z_top - 0.30), cap=False)
            _make_cyl(col, f"Hero_StrutCollar_{nm}", 0.108, 0.108, 0.12, 24, mats["mk7_sheave_castiron"], jet_root, (gx, gy, z_top - 0.58))
            _make_cyl(col, f"Hero_StrutBrace_{nm}", 0.048, 0.048, 0.98, 16, mats["jet_airframe_dark"], jet_root, (gx + 0.34, gy * 0.84, z_top - 0.36), (0.0, 42.0, 0.0))
            _make_cyl(col, f"Hero_StrutSideStay_{nm}", 0.042, 0.042, 0.82, 14, mats["jet_airframe_dark"], jet_root, (gx - 0.12, gy * 0.72, z_top - 0.24), (sgn * 34.0, 0.0, 0.0))
            _make_box_bevel(col, f"Hero_MainBayDoor_{nm}", (1.16, 0.052, 0.54), mats["jet_airframe_grey"], jet_root, (gx + 0.06, gy + sgn * 0.32, z_top - 0.18), (sgn * -14.0, 0.0, 0.0), bev=0.010, edge_split_deg=36.0)
            _make_box_bevel(col, f"Hero_MainBayDoorFrame_{nm}", (1.06, 0.018, 0.44), mats["jet_airframe_dark"], jet_root, (gx + 0.06, gy + sgn * 0.285, z_top - 0.18), (sgn * -14.0, 0.0, 0.0), bev=0.004, edge_split_deg=36.0)
            for hx_d in (-0.34, 0.42):
                _make_cyl(col, f"Hero_MainBayHinge_{nm}_{hx_d:+.1f}", 0.030, 0.030, 0.14, 14, mats["mk7_sheave_castiron"], jet_root, (gx + hx_d, gy + sgn * 0.35, z_top + 0.07), (0.0, 90.0, 0.0))
                _make_box_bevel(col, f"Hero_MainBayRib_{nm}_{hx_d:+.1f}", (0.055, 0.022, 0.46), mats["jet_airframe_dark"], jet_root, (gx + hx_d, gy + sgn * 0.348, z_top - 0.18), (sgn * -14.0, 0.0, 0.0), bev=0.003, edge_split_deg=36.0)
            _make_cyl(col, f"Hero_MainBayActuator_{nm}", 0.022, 0.022, 0.44, 12, mats["oleo_chrome"], jet_root, (gx - 0.28, gy + sgn * 0.16, z_top - 0.14), (sgn * 48.0, 0.0, 0.0))
        slider = bpy.data.objects.new(f"Hero_OleoSlider_{nm}", None)
        slider.empty_display_type, slider.empty_display_size, slider.parent, slider.location = "PLAIN_AXES", 0.10, jet_root, Vector((gx, gy, z_ext))
        col.objects.link(slider)
        if not is_nose:
            _make_cyl(col, f"Hero_OleoChrome_{nm}", 0.060, 0.060, 0.88, 24, mats["oleo_chrome"], slider, (0.0, 0.0, 0.44))
            _make_cyl(col, f"Hero_WheelAxle_{nm}", 0.048, 0.048, 0.38, 16, mats["jet_airframe_dark"], slider, (0.0, 0.0, 0.0), (90.0, 0.0, 0.0))
            _make_box_bevel(col, f"Hero_MainScissor_Lo_{nm}", (0.30, 0.048, 0.044), mats["jet_airframe_dark"], slider, (-0.16, 0.0, 0.24), (0.0, 34.0, 0.0), bev=0.006)
            _make_box_bevel(col, f"Hero_MainScissor_Hi_{nm}", (0.30, 0.048, 0.044), mats["jet_airframe_dark"], slider, (-0.16, 0.0, 0.42), (0.0, -34.0, 0.0), bev=0.006)
        elif nm == "Nose_L":
            _make_cyl(col, "Hero_OleoChrome_Nose", 0.072, 0.072, 0.96, 24, mats["oleo_chrome"], slider, (0.0, -gy, 0.48))
            _make_cyl(col, "Hero_WheelAxle_Nose", 0.046, 0.046, 0.62, 16, mats["jet_airframe_dark"], slider, (0.0, -gy, 0.0), (90.0, 0.0, 0.0))
            _make_box_bevel(col, "Hero_NoseScissor_Lo", (0.28, 0.052, 0.042), mats["jet_airframe_dark"], slider, (-0.14, -gy, 0.34), (0.0, 38.0, 0.0), bev=0.006)
            _make_box_bevel(col, "Hero_NoseScissor_Hi", (0.28, 0.052, 0.042), mats["jet_airframe_dark"], slider, (-0.14, -gy, 0.50), (0.0, -38.0, 0.0), bev=0.006)
            _make_box_bevel(col, "Hero_NoseCatBar", (0.42, 0.045, 0.036), mats["tailhook_forged_steel"], slider, (0.24, -gy, 0.16), (0.0, 18.0, 0.0), bev=0.005)
        spin_hub = bpy.data.objects.new(f"Hero_WheelSpin_{nm}", None)
        spin_hub.empty_display_type, spin_hub.empty_display_size, spin_hub.parent = "PLAIN_AXES", 0.10, slider
        col.objects.link(spin_hub)
        if use_tpl:
            w_tpl.parent, w_tpl.location, w_tpl.scale = spin_hub, Vector((0.0, 0.0, 0.0)), (w_sc, w_sc, w_sc)
            w_tpl.rotation_euler = Euler((0.0, 0.0, -math.pi * 0.5), "XYZ")
            wheel_obj = w_tpl
        else:
            wheel_obj = _dup_wheel(col, w_tpl, f"Hero_Wheel_{nm}", spin_hub, w_sc)
        gears.append({"name": nm, "x": gx, "y": gy, "z_ext": z_ext, "rad": rad, "slider": slider, "spin": spin_hub, "wheel": wheel_obj})
    return {"airframe": airframe, "air_meshes": air_meshes, "gears": gears, "nose_light": nl_obj}


def _build_forged_tailhook(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build forged alloy-steel A-frame tailhook with US Navy striping & flush `'GOYAL S MO HOOK-3'` stencil (ZERO collar glitch!)."""
    hook_root = bpy.data.objects.new("Hero_Tailhook_Root", None)
    hook_root.empty_display_type, hook_root.empty_display_size = "PLAIN_AXES", 0.18
    col.objects.link(hook_root)

    bm = bmesh.new()
    prof = (
        (-0.18, 0.01), (-0.16, 0.13), (0.04, 0.18), (0.30, 0.14), (0.36, 0.02),
        (0.28, -0.07), (0.08, -0.055), (0.045, 0.00), (0.030, 0.036),
        (-0.035, 0.038), (-0.065, -0.015), (-0.030, -0.062), (0.11, -0.092),
        (0.10, -0.155), (-0.08, -0.135), (-0.17, -0.075),
    )
    hw = 0.056
    v_l = [bm.verts.new((px, -hw, pz)) for px, pz in prof]
    v_r = [bm.verts.new((px, hw, pz)) for px, pz in prof]
    bm.faces.new(list(reversed(v_l))); bm.faces.new(v_r)
    n_p = len(prof)
    for i in range(n_p):
        j = (i + 1) % n_p
        bm.faces.new((v_l[i], v_l[j], v_r[j], v_r[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.009, segments=2, affect="EDGES", clamp_overlap=True)
    jaw = _make_mesh_obj(col, "Hero_Tailhook_ForgedJaw", bm, mats["tailhook_forged_steel"], hook_root, smooth=True)

    _make_box_bevel(col, "Hero_Tailhook_ShankCore", (1.65, 0.108, 0.132), mats["tailhook_forged_steel"], hook_root, (1.12, 0.0, 0.045), bev=0.014)
    _make_box_bevel(col, "Hero_Tailhook_HazardStripe", (0.58, 0.116, 0.140), mats["tailhook_hazard_stripe"], hook_root, (1.92, 0.0, 0.045), bev=0.010)
    for side, sy in (("Port", 0.21), ("Stbd", -0.21)):
        _make_cyl(col, f"Hero_Tailhook_AFrame_{side}", 0.046, 0.054, 1.66, 20, mats["tailhook_forged_steel"], hook_root, (2.66, sy, 0.045), (0.0, 90.0, 14.5 if sy > 0 else -14.5))
    _make_cyl(col, "Hero_Tailhook_DamperCyl", 0.044, 0.048, 0.85, 20, mats["tailhook_forged_steel"], hook_root, (1.85, 0.0, 0.20), (0.0, 76.0, 0.0))
    _make_cyl(col, "Hero_Tailhook_DamperRod", 0.026, 0.026, 0.65, 20, mats["oleo_chrome"], hook_root, (1.35, 0.0, 0.14), (0.0, 76.0, 0.0))

    # Crisp Physical Embossed Brand Stencil `"GOYAL S MO HOOK-3"` flush on -Y camera-facing shank face (PRESERVED!)
    bx, by, bz = C.BRAND_LOCAL_OFFSET
    _make_box_bevel(col, "Hero_Tailhook_BrandPlinth", (1.28, 0.012, 0.118), mats["jet_airframe_dark"], hook_root, (bx, by + 0.007, bz), bev=0.003)
    fcurve = bpy.data.curves.new("Hero_Tailhook_BrandText", type="FONT")
    fcurve.body = C.BRAND_MARK
    fcurve.align_x, fcurve.align_y = "CENTER", "CENTER"
    fcurve.size, fcurve.extrude, fcurve.bevel_depth, fcurve.space_character = 0.084, 0.0035, 0.0010, 1.04
    fcurve.materials.append(mats["stencil_brand"])
    brand_obj = bpy.data.objects.new("Hero_Tailhook_BrandMark", fcurve)
    brand_obj.parent, brand_obj.location = hook_root, Vector(C.BRAND_LOCAL_OFFSET)
    brand_obj.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    col.objects.link(brand_obj)
    return {"root": hook_root, "jaw": jaw, "brand": brand_obj}


def _make_diamond_pod(col: Any, name: str, x_ctr: float, length: float, r_max: float, mat: Any, parent: Any) -> Any:
    """Create a smooth rounded biconic 3D Mach shock-diamond pod (feathered via `abs(dot(N,I))^2.35`, zero hard edge)."""
    bm = bmesh.new()
    rings, segs = 17, 28
    rv_all = []
    for ir in range(rings):
        u = ir / (rings - 1)
        x = x_ctr + (0.5 - u) * length
        prof = max(0.0, math.sin(math.pi * u)) ** 0.72
        rad = max(0.004, r_max * prof)
        rv_all.append([bm.verts.new((x, rad * math.cos(2.0 * math.pi * j / segs), rad * math.sin(2.0 * math.pi * j / segs))) for j in range(segs)])
    for ir in range(rings - 1):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((rv_all[ir][j], rv_all[ir + 1][j], rv_all[ir + 1][jn], rv_all[ir][jn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _make_mesh_obj(col, name, bm, mat, parent, smooth=True)
    obj.visible_shadow = False
    return obj


def _build_afterburners(col: Any, jet_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Multi-shell AgX feathered supersonic afterburners + 4 soft overlapping 3D Mach shock diamonds per F414 engine."""
    roots: list[Any] = []
    for side, sy in (("Port", NOZZLE_Y), ("Stbd", -NOZZLE_Y)):
        ab_r = bpy.data.objects.new(f"VFX_Afterburner_Root_{side}", None)
        ab_r.empty_display_type, ab_r.empty_display_size = "PLAIN_AXES", 0.12
        ab_r.parent, ab_r.location = jet_root, Vector((NOZZLE_X, sy, NOZZLE_Z))
        col.objects.link(ab_r); roots.append(ab_r)
        for kind, length, r_base, r_tip, pwr, mat_key in (("Plume", 3.90, 0.305, 0.052, 0.78, "afterburner_plume"), ("Core", 2.85, 0.175, 0.026, 0.72, "afterburner_core")):
            bm, rings, segs, ring_verts = bmesh.new(), 24, 36, []
            for ir in range(rings):
                u = ir / (rings - 1)
                x, rad = -u * length, C.lerp(r_base, r_tip, u ** pwr)
                ring_verts.append([bm.verts.new((x, rad * math.cos(2.0 * math.pi * j / segs), rad * math.sin(2.0 * math.pi * j / segs))) for j in range(segs)])
            for ir in range(rings - 1):
                for j in range(segs):
                    jn = (j + 1) % segs
                    bm.faces.new((ring_verts[ir][j], ring_verts[ir + 1][j], ring_verts[ir + 1][jn], ring_verts[ir][jn]))
            _make_mesh_obj(col, f"VFX_Afterburner_{kind}_{side}", bm, mats[mat_key], ab_r, smooth=True).visible_shadow = False
        for idx, (xc, d_len, d_rad) in enumerate(((-0.46, 0.62, 0.165), (-1.12, 0.56, 0.140), (-1.78, 0.48, 0.112), (-2.38, 0.40, 0.082)), start=1):
            _make_diamond_pod(col, f"VFX_Afterburner_MachDiamond{idx}_{side}", xc, d_len, d_rad, mats["afterburner_diamond"], ab_r)
    return {"roots": roots}


def _hinge_world_at(f: float) -> tuple[float, float, float]:
    jp = C.jet_pose(f)
    p = math.radians(jp["pitch_deg"])
    hx_l, hy_l, hz_l = HINGE_LOCAL
    wx = jp["x"] + hx_l * math.cos(p) - hz_l * math.sin(p)
    wz = jp["z"] + hx_l * math.sin(p) + hz_l * math.cos(p)
    return (wx, hy_l, wz)


def _animate_jet_and_hook(jet_root: Any, gears: list[dict[str, Any]], nose_light: Any, hook: dict[str, Any], ab: dict[str, Any], mats: dict[str, Any]) -> None:
    kfs = _collect_jet_keyframes()
    ab_plume_val = mats["afterburner_plume"].node_tree.nodes.get("Afterburner_Strength")
    ab_core_val = mats["afterburner_core"].node_tree.nodes.get("Afterburner_Core_Strength")
    ab_diam_val = mats["afterburner_diamond"].node_tree.nodes.get("Afterburner_Diamond_Strength")
    fh_val = mats["flameholder_glow"].node_tree.nodes.get("Flameholder_Glow")
    ll_val = mats["landing_light"].node_tree.nodes.get("LandingLight_Strength")

    for fi in kfs:
        ff = float(fi)
        jp = C.jet_pose(ff)
        pitch_rad = math.radians(jp["pitch_deg"])
        jet_root.location = Vector((jp["x"], jp["y"], jp["z"]))
        jet_root.rotation_euler = Euler((0.0, -pitch_rad, 0.0), "XYZ")
        jet_root.keyframe_insert("location", frame=fi); jet_root.keyframe_insert("rotation_euler", frame=fi)

        comp = C.strut_compression(ff)
        cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
        for g in gears:
            z_w_ext = jp["z"] + g["x"] * sp + g["z_ext"] * cp
            z_w_target = g["rad"] - 0.018 * comp
            z_l = (z_w_target - jp["z"] - g["x"] * sp) / max(0.2, cp) if z_w_ext < z_w_target else g["z_ext"]
            g["slider"].location = Vector((g["x"], g["y"], z_l))
            g["slider"].keyframe_insert("location", frame=fi)
            roll_rad = max(0.0, (jp["x"] + 4.0) / g["rad"]) if ff >= 196.0 else 0.0
            g["spin"].rotation_euler = Euler((0.0, roll_rad, 0.0), "XYZ")
            g["spin"].keyframe_insert("rotation_euler", frame=fi)

        tx, ty, tz = C.tailhook_world_tip(ff)
        hx, _, hz = _hinge_world_at(ff)
        alpha = math.atan2(hz - tz, hx - tx)
        hook["root"].location = Vector((tx, ty, tz))
        hook["root"].rotation_euler = Euler((0.0, -alpha, 0.0), "XYZ")
        hook["root"].keyframe_insert("location", frame=fi); hook["root"].keyframe_insert("rotation_euler", frame=fi)

        ab_i = C.afterburner_intensity(ff)
        sx, syz = 0.08 + 0.96 * ab_i, 0.56 + 0.44 * ab_i
        for r_obj in ab["roots"]:
            r_obj.scale = (sx, syz, syz); r_obj.keyframe_insert("scale", frame=fi)
        if ab_plume_val is not None: ab_plume_val.outputs[0].default_value = 2.1 * ab_i; ab_plume_val.outputs[0].keyframe_insert("default_value", frame=fi)
        if ab_core_val is not None: ab_core_val.outputs[0].default_value = 4.8 * ab_i; ab_core_val.outputs[0].keyframe_insert("default_value", frame=fi)
        if ab_diam_val is not None: ab_diam_val.outputs[0].default_value = 10.5 * ab_i; ab_diam_val.outputs[0].keyframe_insert("default_value", frame=fi)
        if fh_val is not None: fh_val.outputs[0].default_value = 9.0 * ab_i; fh_val.outputs[0].keyframe_insert("default_value", frame=fi)
        ll_f = 1.0 - 0.82 * C.smoothstep(1729.0, 1860.0, ff)
        if ll_val is not None: ll_val.outputs[0].default_value = 28.0 * ll_f; ll_val.outputs[0].keyframe_insert("default_value", frame=fi)
        nose_light.data.energy = 620.0 * ll_f; nose_light.data.keyframe_insert("energy", frame=fi)

    for r_obj in ab["roots"]:
        for ch in r_obj.children:
            SA.keyframe_visibility(ch, [(1, 1890)], total_frames=C.TOTAL_FRAMES)


def build_hero_arrestor_jet(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Hero F/A-18E Super Hornet, detailed landing gear, `'GOYAL S MO HOOK-3'` tailhook & multi-shell afterburners."""
    jet_root = local_roots.get("jet") or bpy.data.objects.new("Hero_Jet_Root", None)
    if jet_root.name not in col.objects:
        col.objects.link(jet_root)
    jet_root.hide_render = jet_root.hide_viewport = False

    air = _build_airframe_and_gear(col, jet_root, mats)
    hook = _build_forged_tailhook(col, mats)
    ab = _build_afterburners(col, jet_root, mats)
    _animate_jet_and_hook(jet_root, air["gears"], air["nose_light"], hook, ab, mats)

    print(
        f"[HeroJet] F/A-18E (+X nose) + detailed oleo gear/bay doors/landing light + `{C.BRAND_MARK}` + multi-shell Mach diamonds ready.",
        flush=True,
    )
    return {"root": jet_root, "airframe": air["airframe"], "air_meshes": air["air_meshes"], "gears": air["gears"], "tailhook": hook, "afterburners": ab}

