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


def _make_box_bevel(col: Any, name: str, size: tuple[float, float, float], mat: Any, parent: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), bev: float = 0.012) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    if bev > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, affect="EDGES", clamp_overlap=True)
    obj = _make_mesh_obj(col, name, bm, mat, parent, smooth=True)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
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
    # Heavy carrier nose-gear 0.095m centered barrel, drag brace & open starboard nose-bay door
    _make_cyl(col, "Hero_StrutUpper_Nose", 0.095, 0.105, 1.25, 24, mats["jet_airframe_dark"], jet_root, (4.55, 0.0, 0.095), cap=False)
    _make_cyl(col, "Hero_NoseGear_DragBrace", 0.044, 0.044, 0.95, 16, mats["jet_airframe_dark"], jet_root, (4.84, 0.0, 0.14), (0.0, -34.0, 0.0))
    _make_box_bevel(col, "Hero_NoseGear_BayDoor", (1.28, 0.036, 0.56), mats["jet_airframe_grey"], jet_root, (4.72, -0.38, 0.24), (8.0, 0.0, 0.0), bev=0.008)
    gears: list[dict[str, Any]] = []
    for nm, gx, gy, z_top, z_ext, w_sc, rad, use_tpl in gear_specs:
        is_nose = "Nose" in nm
        if not is_nose:
            _make_cyl(col, f"Hero_StrutUpper_{nm}", 0.075, 0.088, 0.56, 24, mats["jet_airframe_dark"], jet_root, (gx, gy, z_top - 0.28), cap=False)
            _make_cyl(col, f"Hero_StrutBrace_{nm}", 0.045, 0.045, 0.92, 16, mats["jet_airframe_dark"], jet_root, (gx + 0.34, gy * 0.88, z_top - 0.34), (0.0, 42.0, 0.0))
        slider = bpy.data.objects.new(f"Hero_OleoSlider_{nm}", None)
        slider.empty_display_type, slider.empty_display_size, slider.parent, slider.location = "PLAIN_AXES", 0.10, jet_root, Vector((gx, gy, z_ext))
        col.objects.link(slider)
        if not is_nose:
            _make_cyl(col, f"Hero_OleoChrome_{nm}", 0.056, 0.056, 0.86, 24, mats["oleo_chrome"], slider, (0.0, 0.0, 0.43))
            _make_cyl(col, f"Hero_WheelAxle_{nm}", 0.045, 0.045, 0.34, 16, mats["jet_airframe_dark"], slider, (0.0, 0.0, 0.0), (90.0, 0.0, 0.0))
        elif nm == "Nose_L":
            _make_cyl(col, "Hero_OleoChrome_Nose", 0.072, 0.072, 0.96, 24, mats["oleo_chrome"], slider, (0.0, -gy, 0.48))
            _make_cyl(col, "Hero_WheelAxle_Nose", 0.046, 0.046, 0.62, 16, mats["jet_airframe_dark"], slider, (0.0, -gy, 0.0), (90.0, 0.0, 0.0))
            _make_box_bevel(col, "Hero_NoseScissor_Lo", (0.28, 0.052, 0.042), mats["jet_airframe_dark"], slider, (-0.14, -gy, 0.34), (0.0, 38.0, 0.0), bev=0.006)
            _make_box_bevel(col, "Hero_NoseScissor_Hi", (0.28, 0.052, 0.042), mats["jet_airframe_dark"], slider, (-0.14, -gy, 0.50), (0.0, -38.0, 0.0), bev=0.006)
        spin_hub = bpy.data.objects.new(f"Hero_WheelSpin_{nm}", None)
        spin_hub.empty_display_type, spin_hub.empty_display_size, spin_hub.parent = "PLAIN_AXES", 0.10, slider
        col.objects.link(spin_hub)
        if use_tpl:
            w_tpl.parent = spin_hub
            w_tpl.location = Vector((0.0, 0.0, 0.0))
            w_tpl.scale = (w_sc, w_sc, w_sc)
            w_tpl.rotation_euler = Euler((0.0, 0.0, -math.pi * 0.5), "XYZ")
            wheel_obj = w_tpl
        else:
            wheel_obj = _dup_wheel(col, w_tpl, f"Hero_Wheel_{nm}", spin_hub, w_sc)
        gears.append({"name": nm, "x": gx, "y": gy, "z_ext": z_ext, "rad": rad, "slider": slider, "spin": spin_hub, "wheel": wheel_obj})
    return {"airframe": airframe, "air_meshes": air_meshes, "gears": gears}


def _build_forged_tailhook(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build forged alloy-steel A-frame tailhook with US Navy striping & flush `'GOYAL S MO HOOK-3'` stencil."""
    hook_root = bpy.data.objects.new("Hero_Tailhook_Root", None)
    hook_root.empty_display_type, hook_root.empty_display_size = "PLAIN_AXES", 0.18
    col.objects.link(hook_root)

    # 1. Sculpted Forged Alloy-Steel Hook Shoe / C-Jaw (inner wire throat centered at local (0, 0, 0)!)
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
    bm.faces.new(list(reversed(v_l)))
    bm.faces.new(v_r)
    n_p = len(prof)
    for i in range(n_p):
        j = (i + 1) % n_p
        bm.faces.new((v_l[i], v_l[j], v_r[j], v_r[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.009, segments=2, affect="EDGES", clamp_overlap=True)
    jaw = _make_mesh_obj(col, "Hero_Tailhook_ForgedJaw", bm, mats["tailhook_forged_steel"], hook_root, smooth=True)

    # 2. Forged Shank + US Navy Diagonal Hazard Stripe Collar + A-Frame Trunnion Arms + Chrome Damper
    _make_box_bevel(col, "Hero_Tailhook_ShankCore", (1.65, 0.108, 0.132), mats["tailhook_forged_steel"], hook_root, (1.12, 0.0, 0.045), bev=0.014)
    _make_box_bevel(col, "Hero_Tailhook_HazardStripe", (0.58, 0.116, 0.140), mats["tailhook_hazard_stripe"], hook_root, (1.92, 0.0, 0.045), bev=0.010)
    for side, sy in (("Port", 0.21), ("Stbd", -0.21)):
        _make_cyl(col, f"Hero_Tailhook_AFrame_{side}", 0.046, 0.054, 1.18, 20, mats["tailhook_forged_steel"], hook_root, (2.42, sy, 0.045), (0.0, 90.0, 17.5 if sy > 0 else -17.5))
    _make_cyl(col, "Hero_Tailhook_DamperCyl", 0.044, 0.048, 0.85, 20, mats["tailhook_forged_steel"], hook_root, (1.85, 0.0, 0.20), (0.0, 76.0, 0.0))
    _make_cyl(col, "Hero_Tailhook_DamperRod", 0.026, 0.026, 0.65, 20, mats["oleo_chrome"], hook_root, (1.35, 0.0, 0.14), (0.0, 76.0, 0.0))

    # 3. Diegetic Gold Highlight Collar around Hook Neck (copied material for independent pulsing)
    hl_mat = mats["gold_highlight"].copy()
    hl_mat.name = "Mat_Highlight_Tailhook"
    hl_collar = _make_cyl(col, "Hero_Tailhook_HighlightCollar", 0.082, 0.082, 0.16, 28, hl_mat, hook_root, (0.36, 0.0, 0.045), (0.0, 90.0, 0.0))
    hl_node = hl_mat.node_tree.nodes.get("Highlight_Glow")
    if hl_node is not None:
        SA.animate_highlight_pulse(hl_node, 1172, 1208, 1264, peak_val=2.2, base_val=0.0)

    # 4. Crisp Physical Embossed Brand Stencil `"GOYAL S MO HOOK-3"` flush on -Y camera-facing shank face!
    bx, by, bz = C.BRAND_LOCAL_OFFSET
    _make_box_bevel(col, "Hero_Tailhook_BrandPlinth", (1.28, 0.012, 0.118), mats["jet_airframe_dark"], hook_root, (bx, by + 0.007, bz), bev=0.003)
    fcurve = bpy.data.curves.new("Hero_Tailhook_BrandText", type="FONT")
    fcurve.body = C.BRAND_MARK
    fcurve.align_x, fcurve.align_y = "CENTER", "CENTER"
    fcurve.size, fcurve.extrude, fcurve.bevel_depth = 0.084, 0.0035, 0.0010
    fcurve.space_character = 1.04
    fcurve.materials.append(mats["stencil_brand"])
    brand_obj = bpy.data.objects.new("Hero_Tailhook_BrandMark", fcurve)
    brand_obj.parent = hook_root
    brand_obj.location = Vector(C.BRAND_LOCAL_OFFSET)
    brand_obj.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")  # Faces -Y, reads left-to-right!
    col.objects.link(brand_obj)
    return {"root": hook_root, "jaw": jaw, "brand": brand_obj, "highlight": hl_collar}


def _build_afterburners(col: Any, jet_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Twin F414 soft feathered coaxial supersonic plumes (violet-blue sheath + tapering amber-gold shock diamonds)."""
    plumes: list[Any] = []
    cores: list[Any] = []
    for side, sy in (("Port", NOZZLE_Y), ("Stbd", -NOZZLE_Y)):
        for kind, length, r_base, r_tip, pwr, mat_key, store in (
            ("Plume", 4.40, 0.315, 0.055, 0.78, "afterburner_plume", plumes),
            ("Core", 3.50, 0.195, 0.032, 0.72, "afterburner_core", cores),
        ):
            bm = bmesh.new()
            rings, segs = 24, 36
            ring_verts = []
            for ir in range(rings):
                u = ir / (rings - 1)
                x = -u * length
                rad = C.lerp(r_base, r_tip, u ** pwr)
                rv = [bm.verts.new((x, rad * math.cos(2.0 * math.pi * j / segs), rad * math.sin(2.0 * math.pi * j / segs))) for j in range(segs)]
                ring_verts.append(rv)
            for ir in range(rings - 1):
                for j in range(segs):
                    jn = (j + 1) % segs
                    bm.faces.new((ring_verts[ir][j], ring_verts[ir + 1][j], ring_verts[ir + 1][jn], ring_verts[ir][jn]))
            obj = _make_mesh_obj(col, f"VFX_Afterburner_{kind}_{side}", bm, mats[mat_key], jet_root, smooth=True)
            obj.location = Vector((NOZZLE_X, sy, NOZZLE_Z))
            obj.visible_shadow = False
            store.append(obj)
    return {"plumes": plumes, "cores": cores}


def _hinge_world_at(f: float) -> tuple[float, float, float]:
    jp = C.jet_pose(f)
    p = math.radians(jp["pitch_deg"])
    hx_l, hy_l, hz_l = HINGE_LOCAL
    wx = jp["x"] + hx_l * math.cos(p) - hz_l * math.sin(p)
    wz = jp["z"] + hx_l * math.sin(p) + hz_l * math.cos(p)
    return (wx, hy_l, wz)


def _animate_jet_and_hook(jet_root: Any, gears: list[dict[str, Any]], hook: dict[str, Any], ab: dict[str, Any], mats: dict[str, Any]) -> None:
    kfs = _collect_jet_keyframes()
    ab_plume_val = mats["afterburner_plume"].node_tree.nodes.get("Afterburner_Strength")
    ab_core_val = mats["afterburner_core"].node_tree.nodes.get("Afterburner_Core_Strength")

    for fi in kfs:
        ff = float(fi)
        jp = C.jet_pose(ff)
        pitch_rad = math.radians(jp["pitch_deg"])
        jet_root.location = Vector((jp["x"], jp["y"], jp["z"]))
        jet_root.rotation_euler = Euler((0.0, -pitch_rad, 0.0), "XYZ")  # +pitch_deg => nose UP (+Z)!
        jet_root.keyframe_insert("location", frame=fi)
        jet_root.keyframe_insert("rotation_euler", frame=fi)

        # Landing gear oleo compression + deck-locked wheel spin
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

        # Forged tailhook jaw locked with 0.000mm precision to C.tailhook_world_tip(f)
        tx, ty, tz = C.tailhook_world_tip(ff)
        hx, _, hz = _hinge_world_at(ff)
        alpha = math.atan2(hz - tz, hx - tx)
        hook["root"].location = Vector((tx, ty, tz))
        hook["root"].rotation_euler = Euler((0.0, -alpha, 0.0), "XYZ")
        hook["root"].keyframe_insert("location", frame=fi)
        hook["root"].keyframe_insert("rotation_euler", frame=fi)

        # Twin F414 afterburner thrust plumes (bolter safety surge -> idle nozzles before f=1872 dead stop)
        ab_i = C.afterburner_intensity(ff)
        sx = 0.08 + 0.96 * ab_i
        syz = 0.56 + 0.44 * ab_i
        for obj in ab["plumes"] + ab["cores"]:
            obj.scale = (sx, syz, syz)
            obj.keyframe_insert("scale", frame=fi)
        if ab_plume_val is not None:
            ab_plume_val.outputs[0].default_value = 2.6 * ab_i
            ab_plume_val.outputs[0].keyframe_insert("default_value", frame=fi)
        if ab_core_val is not None:
            ab_core_val.outputs[0].default_value = 14.0 * ab_i
            ab_core_val.outputs[0].keyframe_insert("default_value", frame=fi)

    for obj in ab["plumes"] + ab["cores"]:
        SA.keyframe_visibility(obj, [(1, 1890)], total_frames=C.TOTAL_FRAMES)


def build_hero_arrestor_jet(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Hero F/A-18E Super Hornet, telescoping gear, `'GOYAL S MO HOOK-3'` tailhook & twin afterburners."""
    jet_root = local_roots.get("jet") or bpy.data.objects.new("Hero_Jet_Root", None)
    if jet_root.name not in col.objects:
        col.objects.link(jet_root)
    jet_root.hide_render = jet_root.hide_viewport = False

    air = _build_airframe_and_gear(col, jet_root, mats)
    hook = _build_forged_tailhook(col, mats)
    ab = _build_afterburners(col, jet_root, mats)
    _animate_jet_and_hook(jet_root, air["gears"], hook, ab, mats)

    print(
        f"[HeroJet] F/A-18E (+X nose) + 4 telescoping wheels + forged tailhook (`{C.BRAND_MARK}`) + twin F414 afterburners ready.",
        flush=True,
    )
    return {"root": jet_root, "airframe": air["airframe"], "air_meshes": air["air_meshes"], "gears": air["gears"], "tailhook": hook, "afterburners": ab}
