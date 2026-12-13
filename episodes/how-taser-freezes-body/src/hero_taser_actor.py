"""hero_taser_actor.py — V3 Solid Head/Hands (Zero Invisible-Man), Anterior Chest-Only X-Ray (|X|<=0.172), Alert Stance & Welded Probes."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import hero_taser_actor_look as ALOOK
import studio_animation as SA
import studio_rig_ik as RIK
import taser_contract as C

ACTOR_BLENDKIT_ID = "a748124d-1a85-41f8-859f-77b2f457ac05"
_MHCLO_DIR = Path(__file__).resolve().parents[1] / "assets" / "mhclo"


def _purge_widgets_and_fk_legs(arm: Any) -> int:
    removed = 0
    for obj in list(bpy.data.objects):
        up = obj.name.upper()
        if up.startswith(("WGT-", "WGT_", "CS_", "WGTS_")) or "WIDGET" in up:
            bpy.data.objects.remove(obj, do_unlink=True); removed += 1
    ad = getattr(arm, "animation_data", None)
    if ad is not None and getattr(ad, "drivers", None):
        for drv in list(ad.drivers):
            dp = getattr(drv, "data_path", "").lower()
            if "constraints[" in dp and any(t in dp for t in ("thigh", "shin", "foot", "toe")):
                try: ad.drivers.remove(drv)
                except Exception: pass
    for pb in arm.pose.bones:
        if any(t in pb.name.lower() for t in ("thigh", "shin", "foot", "leg", "toe")):
            if "IK_FK" in pb.keys(): pb["IK_FK"] = 1.0
            if "IK_Stretch" in pb.keys(): pb["IK_Stretch"] = 0.0
            for con in pb.constraints:
                sub, cn = getattr(con, "subtarget", "").lower(), con.name.lower()
                if "_ik" in sub or "ik_" in sub or con.type == "IK" or ("ik" in cn and "fk" not in cn): con.influence, con.mute = 0.0, True
                elif "_fk" in sub or "fk_" in sub or ("fk" in cn and "ik" not in cn): con.influence, con.mute = 1.0, False
    return removed


def _load_mhclo_garment(
    mhclo_path: Path, body_obj: Any, arm: Any, col: Any, name: str, mat: Any,
    normal_inflate_m: float = 0.0, shadow: bool = True,
) -> Any:
    obj_file, scales, mappings, in_v = "", {}, [], False
    for raw in mhclo_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s or s.startswith("#"): continue
        toks = s.split()
        if not in_v:
            if toks[0] == "obj_file" and len(toks) >= 2: obj_file = toks[1]
            elif toks[0] in ("x_scale", "y_scale", "z_scale") and len(toks) >= 4: scales[toks[0]] = (int(toks[1]), int(toks[2]), float(toks[3]))
            elif toks[0] == "verts": in_v = True
        elif s.startswith("delete_verts"): break
        elif len(toks) == 1: mappings.append((int(toks[0]),))
        elif len(toks) >= 9: mappings.append((int(toks[0]), int(toks[1]), int(toks[2]), float(toks[3]), float(toks[4]), float(toks[5]), float(toks[6]), float(toks[7]), float(toks[8])))

    raw_verts, uvs, faces = [], [], []
    for raw in (mhclo_path.parent / obj_file).read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if s.startswith("v "): p = s.split(); raw_verts.append((float(p[1]), float(p[2]), float(p[3])))
        elif s.startswith("vt "): p = s.split(); uvs.append((float(p[1]), float(p[2])))
        elif s.startswith("f "):
            face = [(int(t[0]) - 1, int(t[1]) - 1 if (len(t) > 1 and t[1]) else -1) for t in (tok.split("/") for tok in s.split()[1:])]
            if len(face) >= 3: faces.append(face)

    base_vs, n_base = body_obj.data.vertices, len(body_obj.data.vertices)
    def _sc(key: str, ax: int) -> float:
        if key in scales:
            va, vb, ref = scales[key]
            if va < n_base and vb < n_base and abs(ref) > 1e-6: return abs(base_vs[vb].co[ax] - base_vs[va].co[ax]) / abs(ref)
        return 0.104

    sx, sy, sz = _sc("x_scale", 0), _sc("y_scale", 2), _sc("z_scale", 1)
    fitted: list[Vector] = []
    for i, rv in enumerate(raw_verts):
        m = mappings[i] if i < len(mappings) else ()
        if len(m) == 1 and m[0] < n_base: p = base_vs[m[0]].co.copy()
        elif len(m) == 9 and max(m[0], m[1], m[2]) < n_base: p = base_vs[m[0]].co * m[3] + base_vs[m[1]].co * m[4] + base_vs[m[2]].co * m[5] + Vector((m[6] * sx, -m[8] * sz, m[7] * sy))
        else: p = Vector((rv[0] * sx, -rv[2] * sz, rv[1] * sy))
        fitted.append(p)

    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat)
    me.from_pydata([tuple(p) for p in fitted], [], [[vi for vi, _ in f] for f in faces])
    if uvs:
        uv_l, li = me.uv_layers.new(name="UVMap"), 0
        for f in faces:
            for _, ti in f:
                if li < len(uv_l.data) and 0 <= ti < len(uvs): uv_l.data[li].uv = uvs[ti]
                li += 1
    for poly in me.polygons: poly.use_smooth = True
    me.update()
    if normal_inflate_m != 0.0:
        for v in me.vertices: v.co = v.co + v.normal * normal_inflate_m
        me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.matrix_parent_inverse, obj.matrix_local, obj.visible_shadow = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy(), bool(shadow)
    col.objects.link(obj)
    base_vgs, dst_vgs = {vg.index: vg.name for vg in body_obj.vertex_groups}, {}
    for i in range(min(len(me.vertices), len(mappings))):
        m = mappings[i]
        refs = ((m[0], 1.0),) if len(m) == 1 else ((m[0], max(0.0, m[3])), (m[1], max(0.0, m[4])), (m[2], max(0.0, m[5])))
        wsum = sum(w for _, w in refs) or 1.0; acc: dict[str, float] = {}
        for bvi, bw in refs:
            if bvi < n_base and bw > 0.0:
                for ge in base_vs[bvi].groups:
                    gn = base_vgs.get(ge.group)
                    if gn and not gn.startswith(("UnderClothes", "Delete")): acc[gn] = acc.get(gn, 0.0) + ge.weight * (bw / wsum)
        for gn, wt in acc.items():
            if wt > 0.004: dvg = dst_vgs.get(gn) or obj.vertex_groups.new(name=gn); dst_vgs[gn] = dvg; dvg.add([i], min(1.0, wt), "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    return obj


def _inject_cutaway_xray(
    obj: Any, pivot_root: Any, xc: float, zc: float, rx: float, rz: float, y_cut: float,
    backface_z_min: float = 0.985, pow_n: float = 3.2, attr_name: str = "", slot_indices: tuple[int, ...] | None = None,
) -> list[Any]:
    """Anatomical super-ellipse oval cutaway X-ray gated by per-vertex attribute & slot index (ZERO sleeve/hem leak!)."""
    patched: list[Any] = []
    for si, slot in enumerate(obj.material_slots):
        if slot_indices is not None and si not in slot_indices: continue
        mat = slot.material
        if not mat or not mat.use_nodes: continue
        if mat.users > 1: mat = slot.material = mat.copy()
        nt = mat.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs["Surface"].is_linked), None)
        if out is None: continue
        orig_sock = out.inputs["Surface"].links[0].from_socket; nt.links.remove(out.inputs["Surface"].links[0])

        tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = pivot_root
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        von = nt.nodes.new("ShaderNodeValue"); von.name = "XRayEnable"; von.outputs[0].default_value = 0.0
        geom = nt.nodes.new("ShaderNodeNewGeometry")

        def _mr(src: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
            n = nt.nodes.new("ShaderNodeMapRange"); n.clamp, n.interpolation_type = True, "SMOOTHSTEP"
            n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = f0, f1
            n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = t0, t1
            nt.links.new(src, n.inputs["Value"]); return n.outputs["Result"]

        def _op(op: str, a: Any, b: Any = None, bv: float | None = None, cl: bool = True) -> Any:
            m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, cl
            nt.links.new(a, m.inputs[0])
            if b is not None: nt.links.new(b, m.inputs[1])
            elif bv is not None: m.inputs[1].default_value = bv
            return m.outputs[0]

        nx = _op("DIVIDE", _op("ABSOLUTE", _op("SUBTRACT", sep.outputs["X"], bv=xc, cl=False), cl=False), bv=max(1e-4, rx), cl=False)
        nz = _op("DIVIDE", _op("ABSOLUTE", _op("SUBTRACT", sep.outputs["Z"], bv=zc, cl=False), cl=False), bv=max(1e-4, rz), cl=False)
        oval_m = _mr(_op("ADD", _op("POWER", nx, bv=pow_n, cl=False), _op("POWER", nz, bv=pow_n, cl=False), cl=False), 0.72, 1.00, 1.0, 0.0)
        mx_y = _mr(sep.outputs["Y"], y_cut - 0.016, y_cut, 1.0, 0.0)
        front_m = _op("MULTIPLY", oval_m, mx_y)
        bf_m = _op("MULTIPLY", geom.outputs["Backfacing"], _mr(sep.outputs["Z"], backface_z_min - 0.008, backface_z_min + 0.004, 0.0, 1.0))
        raw_m = _op("MAXIMUM", front_m, bf_m)
        if attr_name:
            at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = attr_name
            raw_m = _op("MULTIPLY", raw_m, at.outputs["Fac"])
        mask = _op("MULTIPLY", raw_m, von.outputs[0])

        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        mix_x = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(mask, mix_x.inputs["Fac"]); nt.links.new(orig_sock, mix_x.inputs[1]); nt.links.new(tr.outputs["BSDF"], mix_x.inputs[2])
        lp = nt.nodes.new("ShaderNodeLightPath"); mix_s = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(_op("MULTIPLY", mask, lp.outputs["Is Shadow Ray"]), mix_s.inputs["Fac"])
        nt.links.new(mix_x.outputs["Shader"], mix_s.inputs[1]); nt.links.new(tr.outputs["BSDF"], mix_s.inputs[2])
        nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
        patched.append(mat)
    return patched


def _rot(arm: Any, bname: str, rx: float, ry: float, rz: float, f: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None: return
    eul = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
    if pb.rotation_mode == "QUATERNION": pb.rotation_quaternion = eul.to_quaternion(); pb.keyframe_insert("rotation_quaternion", frame=f)
    else: pb.rotation_euler = eul; pb.keyframe_insert("rotation_euler", frame=f)


def _curl_fingers_rigify(arm: Any, tet: float, rel: float, f: int) -> None:
    """Natural relaxed hand curve (0315) -> clenched 19Hz tetany fists (0495..1595) -> relaxed release."""
    f_sy = C.clamp(0.88 - 0.32 * tet + 0.09 * rel, 0.54, 0.96)
    t_sy = C.clamp(0.93 - 0.17 * tet + 0.05 * rel, 0.72, 0.98)
    base_rx, thumb_rx = 6.0 + 22.0 * tet - 5.0 * rel, 5.0 + 17.0 * tet - 4.0 * rel
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        pb_t = arm.pose.bones.get(f"thumb.01_master.{s}")
        if pb_t is not None:
            pb_t.scale = (1.0, t_sy, 1.0); pb_t.keyframe_insert("scale", frame=f)
            _rot(arm, pb_t.name, thumb_rx, 0.0, -10.0 * sgn * (0.4 + 0.6 * tet), f)
        for gi, grp in enumerate(("f_index", "f_middle", "f_ring", "f_pinky")):
            pb_f = arm.pose.bones.get(f"{grp}.01_master.{s}")
            if pb_f is not None:
                pb_f.scale = (1.0, max(0.52, f_sy - 0.022 * gi), 1.0); pb_f.keyframe_insert("scale", frame=f)
                _rot(arm, pb_f.name, base_rx + 2.2 * gi, 0.0, 0.0, f)


def _animate_actor_pose_and_fall(arm: Any, pivot_root: Any) -> None:
    """Natural open-elbow alert ready stance (0315) -> 19Hz lock-up -> supine fall with visible pain-squint irises (1595)."""
    RIK.force_rigify_fk_arms(arm)
    for f in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=12, dense_windows=((1484, 1624),)):
        ff = float(f); ox, oy, oz = C.dummy_pivot_offset(ff)
        pivot_root.location, pivot_root.rotation_euler = (ox, C.DUMMY_STAND_Y + oy, C.LAB_FLOOR_Z + oz), Euler((-math.radians(C.dummy_tip_angle_deg(ff)), 0.0, 0.0), "XYZ")
        pivot_root.keyframe_insert("location", frame=f); pivot_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(pivot_root, interp="LINEAR", data_paths=("location", "rotation_euler"))
    pose_frames = sorted({1, 210, 255, 290, 315, 365, 418, 426, 450, 740, 836, 924, 1062, 1214, 1624, 1668, 1710, 1764, C.TOTAL_FRAMES} | set(range(476, 921, 3)) | set(range(1402, 1609, 3)))
    for f in pose_frames:
        ff = float(f); jolt = C.smoothstep(420.0, 444.0, ff) * (1.0 - C.smoothstep(1608.0, 1664.0, ff))
        anticip = C.smoothstep(255.0, 308.0, ff) * (1.0 - C.smoothstep(418.0, 426.0, ff))
        pre, tet, rel, sup = 1.0 - C.smoothstep(418.0, 440.0, ff), C.muscle_tetany_factor(ff), C.dummy_relax_factor(ff), C.smoothstep(1520.0, 1566.0, ff)
        sup_lock, dissect = sup * tet * (1.0 - rel), C.smoothstep(916.0, 944.0, ff) * (1.0 - C.smoothstep(1168.0, 1188.0, ff))
        shud = (math.sin(ff * 2.02) * max(C.arc_50kv_intensity(ff), 0.45 + 0.55 * C.pulse_19hz_wave(ff)) * jolt) if (476 <= f <= 1608) else 0.0
        # Open-elbow athletic alert ready stance in 0315 (relaxed shoulders, asymmetric alert forearms, hands clear above subtitles)
        u_rx_l = 5.0 * pre + 9.0 * tet + 7.5 * sup_lock - 8.5 * sup * rel
        u_rx_r = 9.0 * pre + 9.0 * tet + 7.5 * sup_lock - 8.5 * sup * rel
        u_ry_l = -20.0 * pre + 10.0 * tet - 5.0 * sup * rel
        u_ry_r = 18.0 * pre - 10.0 * tet + 5.0 * sup * rel
        u_rz_l = 25.0 * pre + 33.0 * (1.0 - pre) + 7.0 * tet - 9.0 * dissect + 4.5 * sup_lock - 7.0 * rel
        u_rz_r = 27.0 * pre + 33.0 * (1.0 - pre) + 7.0 * tet + 4.5 * sup_lock - 7.0 * rel
        f_rx_l = 28.0 * pre - 42.0 * tet - 10.0 * sup_lock + 24.0 * rel
        f_rx_r = 22.0 * pre - 42.0 * tet - 10.0 * sup_lock + 24.0 * rel
        for bn, rx, ry, rz in (
            ("shoulder.L", -3.0 * pre + 4.5 * tet + 1.4 * shud - 2.5 * rel, 0.0, -3.0 * pre - 3.0 * tet + 3.5 * dissect + 2.5 * rel),
            ("shoulder.R", -2.5 * pre + 4.5 * tet - 1.4 * shud - 2.5 * rel, 0.0, 3.0 * pre + 3.0 * tet - 2.5 * rel),
            ("upper_arm_fk.L", u_rx_l + 2.0 * shud, u_ry_l + 1.2 * shud, -u_rz_l),
            ("upper_arm_fk.R", u_rx_r - 2.0 * shud, u_ry_r - 1.2 * shud, u_rz_r),
            ("forearm_fk.L", f_rx_l + 1.8 * shud, -6.0 * tet, 0.0),
            ("forearm_fk.R", f_rx_r - 1.8 * shud, 6.0 * tet, 0.0),
            ("hand_fk.L", 2.0 * pre + 9.0 * tet - 5.0 * rel, -8.0 * pre, -6.0 * pre),
            ("hand_fk.R", 2.0 * pre + 9.0 * tet - 5.0 * rel, 8.0 * pre, 6.0 * pre),
            ("chest", 1.8 * pre - 1.4 * jolt - 1.2 * tet + 1.0 * shud + 1.2 * rel, 0.5 * shud, 6.0 * pre),
            ("neck", 2.5 * anticip - 1.8 * jolt * (1.0 - sup_lock) + 6.0 * sup_lock + 1.2 * shud + 1.5 * rel, -5.0 * anticip - 2.0 * sup_lock + 0.8 * shud, 0.0),
            ("head", 4.0 * anticip - 2.0 * jolt * (1.0 - sup_lock) + 8.0 * sup_lock + 1.4 * shud + 2.0 * rel, -8.5 * anticip - 2.5 * sup_lock + 1.0 * shud, -2.0 * rel),
            ("thigh_fk.L", -5.5 * pre - 1.0 * tet + 4.0 * sup - 2.0 * rel, -4.0 * rel, -4.5 * pre - 4.0 * rel),
            ("thigh_fk.R", 2.5 * pre - 1.0 * tet + 4.0 * sup - 2.0 * rel, 4.0 * rel, 4.0 * pre + 4.0 * rel),
            ("shin_fk.L", 6.5 * pre + 1.2 - 1.0 * sup + 3.5 * rel, 0.0, 0.0),
            ("shin_fk.R", 3.0 * pre + 1.2 - 1.0 * sup + 3.0 * rel, 0.0, 0.0),
            ("foot_fk.L", -1.5 * pre + 4.0 * sup + 4.0 * rel, 0.0, 0.0),
            ("foot_fk.R", -1.0 * pre + 4.0 * sup + 4.0 * rel, 0.0, 0.0),
        ): _rot(arm, bn, rx, ry, rz, f)
        if jolt > 0.25:
            RIK.apply_calibrated_face_preset(arm, "pain_wince", intensity=0.82 * jolt, frame=f, rig_type="rigify")
            jaw_d = (7.8 * sup_lock + 3.0 * (1.0 - sup_lock) + 0.5 * abs(shud)) if (476 <= f <= 1608) else (2.4 * jolt)
            if "jaw_master" in arm.pose.bones:
                pb_j = arm.pose.bones["jaw_master"]; pb_j.rotation_mode, pb_j.rotation_euler = "XYZ", (math.radians(jaw_d), 0.0, 0.0); pb_j.keyframe_insert("rotation_euler", frame=f)
            lt_dz, lb_dz = (0.0046 * sup_lock - 0.0012 * (1.0 - sup_lock)) * jolt, (-0.0042 * sup_lock + 0.0018 * (1.0 - sup_lock)) * jolt
            c_dx, c_dz = (0.0038 + 0.0038 * sup_lock) * jolt, (-0.0022 - 0.0012 * sup_lock) * jolt
            bf_z, bf_x = (-0.0052 - 0.0020 * sup_lock) * jolt, (0.0034 + 0.0014 * sup_lock) * jolt
            f_locs: list[tuple[str, float, float, float]] = [("lip.T", 0.0, 0.0, (0.0014 + 0.0044 * sup_lock) * jolt), ("lip.B", 0.0, 0.0, (-0.0020 - 0.0048 * sup_lock) * jolt), ("eye_common", -0.001 * sup_lock, 0.0, -0.040 * sup_lock)]
            for s, sg in (("L", 1.0), ("R", -1.0)):
                f_locs.extend(((f"lid.T.{s}.001", 0.0, 0.0, lt_dz * 0.85), (f"lid.T.{s}.002", 0.0, 0.0, lt_dz), (f"lid.T.{s}.003", 0.0, 0.0, lt_dz * 0.85), (f"lid.B.{s}.001", 0.0, 0.0, lb_dz * 0.85), (f"lid.B.{s}.002", 0.0, 0.0, lb_dz), (f"lid.B.{s}.003", 0.0, 0.0, lb_dz * 0.85), (f"brow.T.{s}.003", -sg * bf_x, 0.0, bf_z), (f"brow.T.{s}.002", -sg * bf_x * 0.4, 0.0, bf_z * 0.35), (f"brow.B.{s}.003", -sg * bf_x, 0.0, bf_z * 0.9), (f"brow.B.{s}.004", -sg * bf_x * 0.9, 0.0, bf_z), (f"cheek.T.{s}.001", 0.0, 0.0, 0.0005 * jolt), (f"nose.{s}.001", 0.0, 0.0, 0.0024 * jolt), (f"lip_end.{s}.001", sg * c_dx, 0.0, c_dz), (f"lip.{s}", sg * c_dx * 0.7, 0.0, c_dz * 0.6), (f"lip.T.{s}.001", 0.0, 0.0, 0.0050 * sup_lock), (f"lip.B.{s}.001", 0.0, 0.0, (-0.0020 - 0.0040 * sup_lock) * jolt)))
            for b, dx, dy, dz in f_locs: RIK._set_char_loc(arm, b, dx, dy, dz, f)
        else:
            RIK.apply_calibrated_face_preset(arm, "shock_gasp", intensity=0.45 * anticip, frame=f, rig_type="rigify")
            for b, dx, dy, dz in (("eye_common", -0.008 * anticip, 0.0, 0.010 * anticip), ("brow.T.L.001", 0.0, 0.0, 0.0042 * anticip), ("brow.T.R.001", 0.0, 0.0, 0.0042 * anticip), ("lid.T.L.002", 0.0, 0.0, 0.0016 * anticip), ("lid.T.R.002", 0.0, 0.0, 0.0016 * anticip), ("lip_end.L.001", 0.0022 * anticip, 0.0008 * anticip, 0.0), ("lip_end.R.001", -0.0022 * anticip, 0.0008 * anticip, 0.0)):
                RIK._set_char_loc(arm, b, dx, dy, dz, f)
        _curl_fingers_rigify(arm, tet, rel, f)
    ad = getattr(arm, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points: kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"


def _eval_min_z(obj: Any) -> float:
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); me, mw = ev.to_mesh(), ev.matrix_world
    mz = min((mw @ v.co).z for v in me.vertices) if me.vertices else 0.0; ev.to_mesh_clear(); return mz


def build_hero_taser_actor(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble V6 actor: sleeve-immune oval X-ray cutaway, flush welded jeans crotch (zero gusset box) & pain grimace."""
    pivot_root = local_roots.get("dummy") or bpy.data.objects.new("Dummy_Pivot_Root", None)
    if pivot_root.name not in col.objects: col.objects.link(pivot_root)
    pivot_root.location, pivot_root.rotation_mode = (0.0, C.DUMMY_STAND_Y, C.LAB_FLOOR_Z), "XYZ"
    local_roots["dummy"] = local_roots["actor"] = pivot_root
    actor_root = cc0.load_blendkit_model(ACTOR_BLENDKIT_ID, root_name="Dummy_Actor_Root", collection=col, target_max_dim_m=None, ground_z0=True)
    actor_root.parent, actor_root.location, actor_root.rotation_euler = pivot_root, (0.0, 0.0, 0.0), Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()
    arm = next((o for o in actor_root.children_recursive if o.type == "ARMATURE"), None)
    meshes = [o for o in actor_root.children_recursive if o.type == "MESH"]
    if arm is None: raise RuntimeError("Blendkit Rigify actor import produced no armature!")
    purged, body_obj = _purge_widgets_and_fk_legs(arm), next((o for o in meshes if o.name.lower() == "human"), None)
    meshes = ALOOK.grade_skin_eyes_and_shrink(meshes, body_obj, arm, col)

    shirt = _load_mhclo_garment(_MHCLO_DIR / "shirt_fitted" / "shirt_fitted.mhclo", body_obj, arm, col, "Dummy_MHCLO_FittedShirt", mats["denim_jacket"], normal_inflate_m=0.0028)
    for v in shirt.data.vertices:
        if v.co.z < 1.065 and abs(v.co.x) < 0.24:
            fl = C.smoothstep(1.065, 0.965, v.co.z)
            v.co.x += (0.0022 * fl if v.co.x >= 0.0 else -0.0022 * fl)
            if v.co.y < 0.02: v.co.y -= 0.0018 * fl
    shirt.data.update()
    ALOOK.setup_shirt_xray_slots(shirt)
    wld_s = shirt.modifiers.new("WeldChestSlit", "WELD"); wld_s.merge_threshold = 0.0028
    sub_s = shirt.modifiers.new("SmoothShirt", "SUBSURF"); sub_s.levels, sub_s.render_levels = 1, 1
    sol_s = shirt.modifiers.new("ClothThick", "SOLIDIFY"); sol_s.thickness, sol_s.offset = 0.0022, 1.0

    jeans = _load_mhclo_garment(_MHCLO_DIR / "pants_jeans" / "punkduck_male_classic_jeans.mhclo", body_obj, arm, col, "Dummy_MHCLO_DenimJeans", mats["denim_jeans"], normal_inflate_m=0.0014)
    ALOOK.weld_jeans_crotch_flush(jeans)
    vg_jw, vg_jc, vg_cw = jeans.vertex_groups.new(name="Jeans_WaistShrink"), jeans.vertex_groups.new(name="Jeans_CrotchSmooth"), jeans.vertex_groups.new(name="Jeans_CrotchWeld")
    for v in jeans.data.vertices:
        if v.co.z > 0.945:
            wt = C.smoothstep(0.945, 1.005, v.co.z); vg_jw.add([v.index], wt, "REPLACE")
            v.co.x *= (1.0 - 0.04 * wt)
            if v.co.y < 0.02: v.co.y += 0.005 * wt
        if abs(v.co.x) < 0.075 and 0.720 < v.co.z < 0.935:
            vg_cw.add([v.index], 1.0, "REPLACE")
        if abs(v.co.x) < 0.068 and 0.760 < v.co.z < 0.955 and v.co.y < 0.085:
            cw = math.exp(-((v.co.x / 0.038) ** 2)) * C.smoothstep(0.760, 0.835, v.co.z) * C.smoothstep(0.955, 0.885, v.co.z)
            if v.co.y < -0.090: v.co.y += (-0.090 - v.co.y) * 0.45 * cw
            vg_jc.add([v.index], min(1.0, cw * 1.4), "REPLACE")
    jeans.data.update()
    m_cw = jeans.modifiers.new("Jeans_CrotchWeld", "WELD"); m_cw.vertex_group, m_cw.merge_threshold = vg_cw.name, 0.018
    m_jw = jeans.modifiers.new("Jeans_WaistShrink", "DISPLACE"); m_jw.vertex_group, m_jw.strength, m_jw.mid_level = vg_jw.name, -0.004, 0.0
    arm_ji = next((i for i, m in enumerate(jeans.modifiers) if m.type == "ARMATURE"), None)
    if arm_ji is not None:
        jeans.modifiers.move(len(jeans.modifiers) - 2, arm_ji); jeans.modifiers.move(len(jeans.modifiers) - 1, arm_ji + 1)
    m_jc = jeans.modifiers.new("Jeans_CrotchSmooth", "SMOOTH"); m_jc.vertex_group, m_jc.factor, m_jc.iterations = vg_jc.name, 0.72, 6

    boots = _load_mhclo_garment(_MHCLO_DIR / "boots_ankle" / "toigo_ankle_boots_male.mhclo", body_obj, arm, col, "Dummy_MHCLO_Boots", mats["boot_leather"], normal_inflate_m=0.0018)
    hair = _load_mhclo_garment(_MHCLO_DIR / "hair_short04" / "short04.mhclo", body_obj, arm, col, "Dummy_MHCLO_ShortHair", ALOOK.build_short_hair_mat(), shadow=True)
    garments = [shirt, jeans, boots, hair]; meshes.extend(garments)

    _animate_actor_pose_and_fall(arm, pivot_root)
    bpy.context.scene.frame_set(C.EV["dart_contact"]); bpy.context.view_layer.update()
    ej = shirt.evaluated_get(bpy.context.evaluated_depsgraph_get()); mj, mwj = ej.to_mesh(), ej.matrix_world
    chest_ys = [(mwj @ v.co).y for v in mj.vertices if abs((mwj @ v.co).x) <= 0.045 and 1.30 <= (mwj @ v.co).z <= 1.36]; ej.to_mesh_clear()
    if chest_ys: actor_root.location.y += (C.DUMMY_CHEST_Y - min(chest_ys)); bpy.context.view_layer.update()
    bpy.context.scene.frame_set(C.EV["mat_thud"]); bpy.context.view_layer.update()
    dz_jkt, dz_bt = _eval_min_z(shirt) - C.MAT_TOP_Z, _eval_min_z(boots) - C.MAT_TOP_Z

    cl_d = bpy.data.lights.new("Light_Actor_EyeCatch", "AREA"); cl_d.shape, cl_d.size, cl_d.energy, cl_d.diffuse_factor, cl_d.specular_factor = "DISK", 0.14, 10.0, 0.03, 0.72
    if hasattr(cl_d, "spread"): cl_d.spread = math.radians(28.0)
    cl_o = bpy.data.objects.new("Light_Actor_EyeCatch", cl_d); cl_o.parent, cl_o.location, cl_o.rotation_euler = pivot_root, (0.42, -0.82, 1.98), Euler((math.radians(70.0), 0.0, math.radians(26.0)), "XYZ")
    cl_o.visible_camera = cl_o.visible_transmission = False; col.objects.link(cl_o)
    for f, e in ((1, 10.0), (738, 10.0), (748, 0.0), (1402, 0.0), (1414, 9.0), (C.TOTAL_FRAMES, 9.0)): cl_d.energy = e; cl_d.keyframe_insert("energy", frame=f)

    xray_empty = bpy.data.objects.new("XRay_Torso_Mask", None); xray_empty.parent, xray_empty.location = pivot_root, (0.0, -0.05, 1.22); xray_empty.hide_render = xray_empty.hide_viewport = True; col.objects.link(xray_empty)
    xr_mats = _inject_cutaway_xray(shirt, pivot_root, 0.0, 1.204, 0.180, 0.215, 0.048, backface_z_min=0.988, pow_n=3.2, attr_name="torso_xray_mask", slot_indices=(1,))
    xr_mats.extend(_inject_cutaway_xray(jeans, pivot_root, 0.0, 1.080, 0.174, 0.100, 0.036, backface_z_min=0.988, pow_n=3.0))
    for mat in xr_mats:
        if (node := mat.node_tree.nodes.get("XRayEnable")) is not None:
            for f in (1, 740, 748, 780, 812, 836, 924, 1076, 1180, 1380, 1396, 1414, 1420, C.TOTAL_FRAMES): node.outputs[0].default_value = float(C.xray_opacity(float(f))); node.outputs[0].keyframe_insert("default_value", frame=f)
    for h_obj in (shirt, jeans, body_obj, hair):
        if h_obj is not None: SA.keyframe_visibility(h_obj, [(1, 1184), (1371, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    print(f"[Actor] Built V7 solid-body actor ({len(meshes)} meshes, purged {purged} WGTs, mat_dz_shirt={dz_jkt:+.3f}m, mat_dz_boots={dz_bt:+.3f}m).", flush=True)
    return {"pivot_root": pivot_root, "actor_root": actor_root, "armature": arm, "body": body_obj, "jacket": shirt, "jeans": jeans, "boots": boots, "hair": hair, "garments": garments, "meshes": meshes, "xray_empty": xray_empty}
