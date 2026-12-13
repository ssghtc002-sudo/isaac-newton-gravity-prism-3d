"""hero_vector_arrows.py — Sleek <=2.2mm In-Track Directional Chevrons & Zack D. Films Selective Super-V Highlights (<= 260 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import studio_animation as SA
import vector_contract as C

# Seated strictly INSIDE the vertical V-track cutaway channel (CW front Y=-0.015, Sapphire glass Y=-0.0196)
_ARROW_Y = -0.0174
# Strictly below the pivoting dog-leg linkage arm (Z <= -0.058m -> 100% clear of slider & push-link!)
_Z_TOP, _Z_BOT = -0.058, -0.142
# (f0, f1, direction: -1=DOWN recoil plunge, +1=UP spring rebound)
_ARROW_PHASES: tuple[tuple[int, int, int], ...] = (
    (248, 330, -1),  # Beat 2 recoil plunge DOWN (cyan @ f=298)
    (356, 452, +1),  # Beat 2 spring rebound UP (gold @ f=415)
    (516, 668, -1),  # Beat 3 hero slow-mo counterweight slam DOWN (amber @ f=555, 610)
    (672, 724, +1),  # Beat 3 spring reset rebound UP
)
_ARROW_WINDOWS: tuple[tuple[int, int], ...] = tuple((a, b) for a, b, _ in _ARROW_PHASES)


def _set_interp_node_tree(nt: Any, interp: str = "BEZIER") -> None:
    ad = getattr(nt, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        for kp in fc.keyframe_points:
            kp.interpolation = interp
            if interp == "BEZIER":
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
        if hasattr(fc, "update"):
            fc.update()


def _set_arrow_fcurve_interp(obj: Any, wrap_frames: set[int]) -> None:
    """Use LINEAR along smooth cascades and CONSTANT only on wrap-back pre-frames (zero motion-blur streaks)."""
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        if fc.data_path not in ("location", "rotation_euler", "scale"):
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT" if int(round(kp.co.x)) in wrap_frames else "LINEAR"
        if hasattr(fc, "update"):
            fc.update()


def _build_force_arrow_material() -> bpy.types.Material:
    """Razor-sleek electric-cyan (plunge) <-> molten amber-gold (rebound/slam) Fresnel chevron with shadow bypass."""
    mat = bpy.data.materials.get("Mat_Vector_ForceArrow") or bpy.data.materials.new("Mat_Vector_ForceArrow")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    col_mix_val = nt.nodes.new("ShaderNodeValue")
    col_mix_val.name, col_mix_val.label = "ArrowColorMix", "ArrowColorMix"
    col_mix_val.outputs[0].default_value = 0.0  # 0=electric-cyan (Beat 2 plunge), 1=molten amber-gold (rebound/Beat 3)

    # Blender 5.3 ShaderNodeMix RGBA uses inputs[6], inputs[7] -> outputs[2]
    cmix = nt.nodes.new("ShaderNodeMix")
    cmix.data_type = "RGBA"
    cmix.inputs[6].default_value = (0.10, 0.92, 1.0, 1.0)
    cmix.inputs[7].default_value = (1.0, 0.58, 0.07, 1.0)
    nt.links.new(col_mix_val.outputs[0], cmix.inputs[0])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.32

    mr_op = nt.nodes.new("ShaderNodeMapRange")
    mr_op.interpolation_type, mr_op.clamp = "SMOOTHSTEP", True
    mr_op.inputs["From Min"].default_value, mr_op.inputs["From Max"].default_value = 0.0, 1.0
    mr_op.inputs["To Min"].default_value, mr_op.inputs["To Max"].default_value = 0.45, 0.92
    nt.links.new(lw.outputs["Facing"], mr_op.inputs["Value"])

    mr_em = nt.nodes.new("ShaderNodeMapRange")
    mr_em.interpolation_type, mr_em.clamp = "SMOOTHSTEP", True
    mr_em.inputs["From Min"].default_value, mr_em.inputs["From Max"].default_value = 0.0, 1.0
    mr_em.inputs["To Min"].default_value, mr_em.inputs["To Max"].default_value = 2.6, 5.8
    nt.links.new(lw.outputs["Facing"], mr_em.inputs["Value"])

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(cmix.outputs[2], em.inputs["Color"])
    nt.links.new(mr_em.outputs["Result"], em.inputs["Strength"])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr_op.outputs["Result"], mix_vis.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_vis.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    bypass = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], bypass.inputs[1])
    nt.links.new(tr.outputs["BSDF"], bypass.inputs[2])
    nt.links.new(bypass.outputs["Shader"], out.inputs["Surface"])

    # Electric cyan during Beat 2 plunge (f=248..334), warm gold during Beat 2 rebound (f=356..455) & Beat 3
    for f, val in ((1, 0.0), (332, 0.0), (354, 1.0), (C.TOTAL_FRAMES, 1.0)):
        col_mix_val.outputs[0].default_value = val
        col_mix_val.outputs[0].keyframe_insert("default_value", frame=f)
    _set_interp_node_tree(nt, "BEZIER")
    return mat


def _make_slim_chevron(name: str, mat: Any, col: Any) -> Any:
    """Sculpt a razor-sleek <=2.2mm slim precision V-chevron pointing -Z (15.6mm wide, 1.6mm Y depth)."""
    bm = bmesh.new()
    # 6-point ultra-slim V-chevron (stroke width = 1.8mm <= 2.5mm, span X = +/-7.8mm cleanly inside 26mm V-track!)
    pts_xz = (
        (0.0, -0.0068),
        (0.0078, 0.0010),
        (0.0064, 0.0026),
        (0.0, -0.0040),
        (-0.0064, 0.0026),
        (-0.0078, 0.0010),
    )
    hy = 0.0008  # 1.6mm total Y depth (strictly <= 2.5mm slim profile!)
    front = [bm.verts.new(Vector((x, -hy, z))) for x, z in pts_xz]
    back = [bm.verts.new(Vector((x, hy, z))) for x, z in pts_xz]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], back[i], back[j], front[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00026, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces:
        face.smooth = True
    bm.normal_update()

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = False
    obj.rotation_mode = "XYZ"
    col.objects.link(obj)
    return obj


def _animate_in_track_chevrons(col: Any, arrow_mat: Any) -> list[Any]:
    """Build & animate 3 razor-slim directional chevrons seated strictly inside the vertical V-track channel."""
    tf = C.TOTAL_FRAMES
    arrows: list[Any] = []
    period_f = 36.0

    for idx in range(3):
        obj = _make_slim_chevron(f"VFX_Arrow_Track_{idx + 1}", arrow_mat, col)
        wraps: set[int] = set()
        phase_off = idx / 3.0
        for p_idx, (f0, f1, direction) in enumerate(_ARROW_PHASES):
            if p_idx > 0:
                wraps.add(f0 - 1)
            prev_u: float | None = None
            rot_y = 0.0 if direction < 0 else math.pi
            for f in range(f0, f1 + 1):
                u = ((float(f - f0) / period_f) + phase_off) % 1.0
                if prev_u is not None and u < prev_u:
                    wraps.add(f - 1)
                prev_u = u
                z = C.lerp(_Z_TOP, _Z_BOT, u) if direction < 0 else C.lerp(_Z_BOT, _Z_TOP, u)
                win_env = C.smoothstep(float(f0), float(f0 + 8), float(f)) * (1.0 - C.smoothstep(float(f1 - 10), float(f1), float(f)))
                edge_env = C.smoothstep(0.0, 0.16, u) * (1.0 - C.smoothstep(0.84, 1.0, u))
                sc = max(0.08, (0.45 + 0.55 * edge_env) * max(0.12, win_env))
                obj.location = (C.CW_X, _ARROW_Y, z)
                obj.rotation_euler = (0.0, rot_y, 0.0)
                obj.scale = (sc, sc, sc)
                for dp in ("location", "rotation_euler", "scale"):
                    obj.keyframe_insert(dp, frame=f)
        _set_arrow_fcurve_interp(obj, wraps)
        SA.keyframe_visibility(obj, _ARROW_WINDOWS, total_frames=tf)
        arrows.append(obj)
    return arrows


def _key_color_mix(mats: dict[str, Any], key: str, keys: tuple[tuple[int, float], ...]) -> None:
    mat = mats.get(key)
    if mat is None or not getattr(mat, "use_nodes", False):
        return
    node = mat.node_tree.nodes.get("HighlightColorMix")
    if node is None:
        return
    for f, val in keys:
        node.outputs[0].default_value = float(val)
        node.outputs[0].keyframe_insert("default_value", frame=f)
    _set_interp_node_tree(mat.node_tree, "BEZIER")


def _animate_zackd_highlights(mats: dict[str, Any]) -> None:
    """Strong Zack D. Films selective cyan/golden-amber emission pulses on bolt, V-track, V-cam, CW & 22-coil spring."""
    def _val(key: str) -> tuple[Any, Any]:
        mat = mats.get(key)
        if mat is None or not getattr(mat, "use_nodes", False):
            return None, None
        return mat.node_tree, mat.node_tree.nodes.get("HighlightPulse")

    # Color transition: 0.0 = electric cyan (Beat 2 plunge @ f=298) -> 1.0 = molten amber-gold (rebound @ f=415 & Beat 3)
    cm_keys = ((1, 0.0), (332, 0.0), (358, 1.0), (C.TOTAL_FRAMES, 1.0))
    for k in ("superv_bolt_steel", "superv_cam_gold", "tungsten_counterweight"):
        _key_color_mix(mats, k, cm_keys)

    # 1. Machined Steel Bolt: electric-cyan recoil blowback @ f=298 -> golden cartridge push @ f=415 -> amber slam @ f=555/610
    nt, v = _val("superv_bolt_steel")
    if v is not None:
        SA.animate_highlight_pulse(v, 248, 298, 344, peak_val=3.10, base_val=0.0)
        SA.animate_highlight_pulse(v, 366, 415, 466, peak_val=2.10, base_val=0.0)
        SA.animate_highlight_pulse(v, 508, 565, 720, peak_val=3.20, base_val=0.0)
        SA.animate_highlight_pulse(v, 748, 845, 946, peak_val=1.20, base_val=0.0)
        _set_interp_node_tree(nt, "BEZIER")

    # 2. Slanted Super-V Guide Tracks (strong electric-cyan reveal @ f=298, subtle @ f=415, accent @ Beat 3)
    nt, v = _val("superv_track_rail")
    if v is not None:
        SA.animate_highlight_pulse(v, 244, 298, 352, peak_val=2.85, base_val=0.0)
        SA.animate_highlight_pulse(v, 360, 415, 474, peak_val=0.85, base_val=0.0)
        SA.animate_highlight_pulse(v, 510, 610, 728, peak_val=1.55, base_val=0.0)
        SA.animate_highlight_pulse(v, 748, 845, 946, peak_val=0.95, base_val=0.0)
        _set_interp_node_tree(nt, "BEZIER")

    # 3. Curved V-Cam Linkage Arm & Push-Link (cyan plunge @ f=298 -> gold rebound @ f=415 -> blazing amber @ f=555/610)
    nt, v = _val("superv_cam_gold")
    if v is not None:
        SA.animate_highlight_pulse(v, 248, 298, 346, peak_val=2.40, base_val=0.0)
        SA.animate_highlight_pulse(v, 362, 415, 470, peak_val=1.75, base_val=0.0)
        SA.animate_highlight_pulse(v, 502, 588, 726, peak_val=3.40, base_val=0.0)
        SA.animate_highlight_pulse(v, 748, 845, 946, peak_val=1.35, base_val=0.0)
        _set_interp_node_tree(nt, "BEZIER")

    # 4. Heavy Tungsten Counterweight Block (cyan @ f=298 -> warm gold rebound @ f=415 -> blazing amber slam @ f=610)
    nt, v = _val("tungsten_counterweight")
    if v is not None:
        SA.animate_highlight_pulse(v, 252, 304, 348, peak_val=2.45, base_val=0.0)
        SA.animate_highlight_pulse(v, 362, 415, 472, peak_val=2.25, base_val=0.0)
        SA.animate_highlight_pulse(v, 516, 614, 728, peak_val=3.60, base_val=0.0)
        SA.animate_highlight_pulse(v, 748, 845, 946, peak_val=1.45, base_val=0.0)
        _set_interp_node_tree(nt, "BEZIER")

    # 5. 22-Coil Helical Recoil Spring: golden compression & rebound energy glow
    nt, v = _val("spring_steel")
    if v is not None:
        sock = v.outputs[0]
        kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=2, dense_windows=((244, 472), (500, 735), (744, 948)))
        for f in kfs:
            ff = float(f)
            comp = C.clamp((1.0 - C.spring_scale_z(ff)) / 0.72, 0.0, 1.0)
            if ff <= 240.0:
                val = 0.85 * (max(0.0, comp) ** 1.2)
            elif ff <= 350.0:
                val = 0.20 + 2.45 * (max(0.0, comp) ** 1.1)
            elif ff <= 478.0:
                # Blazing golden rebound energy pulse peaking around f=415 as spring drives CW upward!
                reb = C._pulse(ff, 355.0, 410.0, 422.0, 470.0)
                val = 0.25 + 3.25 * reb + 1.20 * max(0.0, comp)
            elif ff <= 740.0:
                beat_env = C.smoothstep(498.0, 540.0, ff) * (1.0 - C.smoothstep(710.0, 736.0, ff))
                val = 0.35 * beat_env + 3.85 * (max(0.0, comp) ** 1.05)
            else:
                val = 0.22 + 2.30 * max(0.0, comp)
            sock.default_value = float(val)
            sock.keyframe_insert("default_value", frame=f)
        _set_interp_node_tree(nt, "LINEAR")


def build_superv_arrows_and_highlights(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build sleek <=2.2mm in-track chevrons (zero floating L-arrows) & Zack D. Films Super-V highlight pulses."""
    arrow_mat = _build_force_arrow_material()
    arrows = _animate_in_track_chevrons(col, arrow_mat)
    _animate_zackd_highlights(mats)
    return {"force_arrows": arrows, "force_arrow_mat": arrow_mat}
