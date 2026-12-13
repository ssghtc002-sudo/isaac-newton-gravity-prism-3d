"""hero_vector.py — Master KRISS Vector Gen-2 Assembler & Blistering 1,200 RPM Super-V Animator (<= 130 lines)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]

import hero_vector_body as HB
import hero_vector_hardware as HH
import studio_animation as SA
import vector_contract as C


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size = "PLAIN_AXES", 0.02
    emp.location, emp.parent, emp.rotation_mode = loc, parent, "XYZ"
    col.objects.link(emp)
    return emp


def _animate_sapphire_cutaway(mats: dict[str, Any]) -> None:
    """Animate `CutawayOpen` shader Value: Beat 1 smoked showcase -> Beats 2-4 crystal-clear OPEN cutaway."""
    mat = mats.get("sapphire_side_cover")
    if mat is None or not getattr(mat, "use_nodes", False):
        return
    val_node = mat.node_tree.nodes.get("CutawayOpen")
    if val_node is None:
        return
    out_sock = val_node.outputs[0]
    kfs = sorted({1, 234, 240, 248, 258, 268, 276, 284, 480, 740, C.TOTAL_FRAMES})
    for f in kfs:
        out_sock.default_value = float(C.cutaway_open(float(f)))
        out_sock.keyframe_insert("default_value", frame=f)
    ad = getattr(mat.node_tree, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def _animate_superv_and_selector(recoil_rig: Any, selector: Any, mech: dict[str, Any]) -> None:
    """Bake dense keyframes across Beat 1 (4 shots), Beat 2 demo cycles, Beat 3 slow-mo & Beat 4 1,200 RPM burst."""
    kfs = SA.collect_adaptive_keyframes(
        C.TOTAL_FRAMES,
        base_step=2,
        dense_windows=((14, 240), (488, 738), (744, 948)),
    )
    bolt, slider, link = mech["bolt"], mech["slider"], mech["push_link"]
    cw, spring = mech["counterweight"], mech["spring"]
    px, _, pz = C.SLIDER_PIVOT_POS
    lx, _, lz = HH.SLIDER_LOWER_LOCAL

    for f in kfs:
        ff = float(f)
        recoil_rig.rotation_euler = (0.0, -math.radians(C.recoil_pitch_deg(ff)), 0.0)
        recoil_rig.keyframe_insert("rotation_euler", frame=f)

        bolt.location = (C.bolt_x(ff), 0.0, 0.0)
        bolt.keyframe_insert("location", frame=f)

        ang = math.radians(C.slider_angle_deg(ff))
        slider.rotation_euler = (0.0, ang, 0.0)
        slider.keyframe_insert("rotation_euler", frame=f)

        cw_z = C.counterweight_z(ff)
        cw.location = (C.CW_X, 0.0, cw_z)
        cw.keyframe_insert("location", frame=f)

        spring.scale = (1.0, 1.0, C.spring_scale_z(ff))
        spring.keyframe_insert("scale", frame=f)

        ax = px + lx * math.cos(ang) + lz * math.sin(ang)
        az = pz - lx * math.sin(ang) + lz * math.cos(ang)
        dx, dz = C.CW_X - ax, (cw_z + 0.011) - az
        link.location = (ax, 0.0, az)
        link.rotation_euler = (0.0, -math.atan2(dz, dx), 0.0)
        link.scale = (max(0.008, math.hypot(dx, dz)), 1.0, 1.0)
        for dp in ("location", "rotation_euler", "scale"):
            link.keyframe_insert(dp, frame=f)

    # Fire-mode selector lever clicks smoothly to FULL AUTO at f=736..742 (12.30s audio click)
    for f in (1, 734, 736, 738, 740, 742, C.TOTAL_FRAMES):
        selector.rotation_euler = (0.0, -math.radians(C.selector_auto_deg(float(f))), 0.0)
        selector.keyframe_insert("rotation_euler", frame=f)

    SA.set_fcurve_interp((recoil_rig, slider, link, selector), interp="LINEAR", data_paths=("rotation_euler",))
    SA.set_fcurve_interp((bolt, cw, link), interp="LINEAR", data_paths=("location",))
    SA.set_fcurve_interp((spring, link), interp="LINEAR", data_paths=("scale",))


def build_hero_vector(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble sculpted KRISS Vector Gen-2, EOTech EXPS3, sapphire cutaway & 1,200 RPM Super-V mechanism."""
    vec_root = _make_empty("Hero_Vector_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    recoil_rig = _make_empty("Vector_Recoil_Rig", C.GRIP_PIVOT_POS, col, parent=vec_root)
    gx, gy, gz = C.GRIP_PIVOT_POS
    gun_frame = _make_empty("Vector_Gun_Frame", (-gx, -gy, -gz), col, parent=recoil_rig)

    body_parts = HB.build_receiver_stock_grip(col, mats, gun_frame)
    hw_parts = HH.build_optics_barrel_mag(col, mats, gun_frame)
    mech = HH.build_superv_internals(col, mats, gun_frame)

    _animate_sapphire_cutaway(mats)
    _animate_superv_and_selector(recoil_rig, body_parts["selector"], mech)
    return {
        "root": vec_root, "recoil_rig": recoil_rig, "gun_frame": gun_frame,
        **body_parts, **hw_parts, **mech,
    }
