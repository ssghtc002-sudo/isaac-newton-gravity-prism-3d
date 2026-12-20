"""crossbow_shooter.py — Photoreal White-American Caucasian Marksman Rigify Shooter (<= 340 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import crossbow_contract as C
import crossbow_hair_vfx as HV
import crossbow_shooter_mats as SM
import crossbow_shooter_pose as SP
import studio_rig_ik as RIK

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
SHOOTER_BLEND = ASSETS_DIR / "shooter_caucasian.blend"
_MHCLO_DIR = ASSETS_DIR / "mhclo"


def _bn(arm: Any, *cands: str) -> str | None:
    """Resolve Rigify bone across both `.L/.R` and `_l/_r` naming conventions."""
    for c in cands:
        if c in arm.pose.bones:
            return c
    return None


def _purge_widgets_and_fk_all(arm: Any) -> int:
    """Purge Rigify WGT widgets and force BOTH arms & legs to pure FK (`IK_FK=1.0`, zero A-pose)."""
    removed = 0
    for obj in list(bpy.data.objects):
        up = obj.name.upper()
        if up.startswith(("WGT-", "WGT_", "CS_", "WGTS_")) or "WIDGET" in up:
            bpy.data.objects.remove(obj, do_unlink=True)
            removed += 1
    RIK.force_rigify_fk_arms(arm)
    leg_toks, ad = ("thigh", "shin", "calf", "foot", "leg", "toe", "arm", "hand"), getattr(arm, "animation_data", None)
    if ad is not None and getattr(ad, "drivers", None):
        for drv in list(ad.drivers):
            dp = getattr(drv, "data_path", "").lower()
            if "constraints[" in dp and any(t in dp for t in leg_toks):
                try:
                    ad.drivers.remove(drv)
                except Exception:  # noqa: BLE001
                    pass
    for pb in arm.pose.bones:
        if not any(t in pb.name.lower() for t in leg_toks):
            continue
        for k, val in (("IK_FK", 1.0), ("FK_limb_follow", 0.0), ("IK_Stretch", 0.0)):
            if k in pb.keys():
                pb[k] = val
        for con in pb.constraints:
            sub, cn = getattr(con, "subtarget", "").lower(), con.name.lower()
            if "_ik" in sub or "ik_" in sub or con.type == "IK" or ("ik" in cn and "fk" not in cn):
                con.influence, con.mute = 0.0, True
            elif "_fk" in sub or "fk_" in sub or ("fk" in cn and "ik" not in cn):
                con.influence, con.mute = 1.0, False
    return removed


def _load_mhclo_garment(
    mhclo_path: Path, body_obj: Any, arm: Any, col: Any, name: str, mat: Any,
    normal_inflate_m: float = 0.0, shadow: bool = True, largest_component_only: bool = False,
) -> Any:
    """Pure-Python `.mhclo` garment fitter with exact Rigify vertex-weight transfer."""
    obj_file, scales, mappings, in_v = "", {}, [], False
    for raw in mhclo_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        toks = s.split()
        if not in_v:
            if toks[0] == "obj_file" and len(toks) >= 2: obj_file = toks[1]
            elif toks[0] in ("x_scale", "y_scale", "z_scale") and len(toks) >= 4:
                scales[toks[0]] = (int(toks[1]), int(toks[2]), float(toks[3]))
            elif toks[0] == "verts": in_v = True
        elif s.startswith("delete_verts"): break
        elif len(toks) == 1: mappings.append((int(toks[0]),))
        elif len(toks) >= 9:
            mappings.append((int(toks[0]), int(toks[1]), int(toks[2]), float(toks[3]), float(toks[4]), float(toks[5]), float(toks[6]), float(toks[7]), float(toks[8])))

    raw_verts, uvs, faces = [], [], []
    for raw in (mhclo_path.parent / obj_file).read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if s.startswith("v "):
            p = s.split(); raw_verts.append((float(p[1]), float(p[2]), float(p[3])))
        elif s.startswith("vt "):
            p = s.split(); uvs.append((float(p[1]), float(p[2])))
        elif s.startswith("f "):
            face = [(int(t[0]) - 1, int(t[1]) - 1 if (len(t) > 1 and t[1]) else -1) for t in (tok.split("/") for tok in s.split()[1:])]
            if len(face) >= 3: faces.append(face)

    if largest_component_only and faces:
        adj: dict[int, set[int]] = {i: set() for i in range(len(raw_verts))}
        for f in faces:
            for vi, _ in f: adj[vi].update(vj for vj, _ in f if vj != vi)
        seen_v, best_c = set(), set()
        for i in range(len(raw_verts)):
            if i in seen_v: continue
            st, cur = [i], {i}; seen_v.add(i)
            while st:
                u = st.pop()
                for nb in adj[u]:
                    if nb not in seen_v: seen_v.add(nb); cur.add(nb); st.append(nb)
            if len(cur) > len(best_c): best_c = cur
        faces = [f for f in faces if all(vi in best_c for vi, _ in f)]

    base_vs, n_base, sk = body_obj.data.vertices, len(body_obj.data.vertices), getattr(body_obj.data, "shape_keys", None)
    base_cos = [v.co.copy() for v in (sk.key_blocks[0].data if (sk and len(sk.key_blocks) > 1) else base_vs)]
    if sk is not None and len(sk.key_blocks) > 1:
        b0 = sk.key_blocks[0].data
        for kb in sk.key_blocks[1:]:
            if not kb.mute and abs(kb.value) > 1e-6 and len(kb.data) == n_base:
                for i in range(n_base): base_cos[i] += (kb.data[i].co - b0[i].co) * float(kb.value)
    def _sc(k: str, ax: int) -> float:
        if k in scales:
            va, vb, ref = scales[k]
            if va < n_base and vb < n_base and abs(ref) > 1e-6: return abs(base_cos[vb][ax] - base_cos[va][ax]) / abs(ref)
        return 0.104
    sx, sy, sz, fitted = _sc("x_scale", 0), _sc("y_scale", 2), _sc("z_scale", 1), []
    for i, rv in enumerate(raw_verts):
        m = mappings[i] if i < len(mappings) else ()
        if len(m) == 1 and m[0] < n_base: p = base_cos[m[0]].copy()
        elif len(m) == 9 and max(m[0], m[1], m[2]) < n_base:
            p = base_cos[m[0]] * m[3] + base_cos[m[1]] * m[4] + base_cos[m[2]] * m[5] + Vector((m[6] * sx, -m[8] * sz, m[7] * sy))
        else: p = Vector((rv[0] * sx, -rv[2] * sz, rv[1] * sy))
        fitted.append(p)

    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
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
        wsum, acc = (sum(w for _, w in refs) or 1.0), {}
        for bvi, bw in refs:
            if bvi < n_base and bw > 0.0:
                for ge in base_vs[bvi].groups:
                    gn = base_vgs.get(ge.group)
                    if gn and not gn.startswith(("UnderClothes", "Delete")):
                        acc[gn] = acc.get(gn, 0.0) + ge.weight * (bw / wsum)
        for gn, wt in acc.items():
            if wt > 0.004:
                dvg = dst_vgs.get(gn) or obj.vertex_groups.new(name=gn)
                dst_vgs[gn] = dvg
                dvg.add([i], min(1.0, wt), "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    return obj


def _find_body_mesh(meshes: list[Any]) -> Any:
    """Locate MakeHuman `Human` base body mesh cleanly even when Blender suffixes it `Human.001`."""
    import re
    for o in meshes:
        if re.fullmatch(r"human(\.\d+)?", o.name.lower()):
            return o
    skip = ("hair", "ponytail", "short0", "eye", "brow", "lash", "teeth", "tongue", "bikini", "swim", "high-poly")
    cands = [o for o in meshes if not any(k in o.name.lower() for k in skip)]
    return max(cands, key=lambda o: len(o.data.vertices), default=None)


def _load_local_blend_rig(blend_path: Path, col: Any, root_name: str) -> tuple[Any, Any, list[Any]]:
    """Load local `.blend` rig cleanly without stray cameras/lights/WGT widgets and parent top-level objects under `root`."""
    if not blend_path.is_file():
        raise FileNotFoundError(f"Missing pre-staged character blend: {blend_path}")
    with bpy.data.libraries.load(str(blend_path), link=False) as (df, dt):
        dt.objects = list(df.objects)
    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.12
    col.objects.link(root)
    loaded = []
    for o in dt.objects:
        if o is None: continue
        up = o.name.upper()
        if o.type in ("CAMERA", "LIGHT") or up.startswith(("WGT-", "WGT_", "CS_", "WGTS_")) or "WIDGET" in up:
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if col not in o.users_collection: col.objects.link(o)
        loaded.append(o)
    for o in loaded:
        if o.parent is None:
            o.parent = root
    arm = next((o for o in loaded if o.type == "ARMATURE"), None)
    meshes = [o for o in loaded if o.type == "MESH"]
    return root, arm, meshes


def _grow_shooter_strands(hair_obj: Any, arm: Any) -> Any:
    """V40: ~22k groomed Cycles strands over the short04 shell (kills the helmet look; card stays as scalp base)."""
    import crossbow_strand_hair as SH
    if hair_obj is None: return None
    bpy.context.scene.frame_set(780); bpy.context.view_layer.update()
    ev = hair_obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
    pts = [ev.matrix_world @ v.co for v in me.vertices]; ev.to_mesh_clear()
    if not pts: return None
    z_lo, z_hi = min(p.z for p in pts), max(p.z for p in pts)
    fwd = Vector((math.sin(math.radians(62.0)), -math.cos(math.radians(62.0)), 0.0))
    top = max(pts, key=lambda p: p.z)
    crown = top - fwd * 0.045 + Vector((0.0, 0.0, -0.01))
    SH.configure_cycles_curves()
    mat = SH.hair_material("Mat_Shooter_StrandHair", melanin=0.86, redness=0.32, rough=0.38)
    return SH.grow_strands([hair_obj], arm, "Shooter_StrandHair", mat, SH.radial_crown_flow(crown, fwd, sweep=0.55),
                           n_strands=22000, len_range=(0.016, 0.034), k_pts=6, lift=(0.0005, 0.0026), seed=20,
                           length_fn=lambda p: 0.42 + 0.58 * C.smoothstep(z_lo + 0.02, z_hi - 0.01, p.z))


def build_crossbow_shooter(col: Any, mats: dict[str, Any], crossbow_info: dict[str, Any]) -> dict[str, Any]:
    """Assemble brand-new photoreal Caucasian White-American marksman with rugged jacket & 3D Cycles strand hair."""
    import studio_animation as SA
    shooter_root = bpy.data.objects.new("Crossbow_Shooter_Root", None)
    shooter_root.empty_display_type, shooter_root.empty_display_size = "PLAIN_AXES", 0.16
    shooter_root.location = Vector((-0.512, 0.072, C.GROUND_Z))
    shooter_root.rotation_euler = Euler((0.0, 0.0, math.radians(62.0)), "XYZ")
    col.objects.link(shooter_root)

    actor_root, arm, meshes = _load_local_blend_rig(SHOOTER_BLEND, col, "Crossbow_Shooter_Actor")
    actor_root.parent, actor_root.location, actor_root.scale = shooter_root, Vector((0.0, 0.0, 0.0)), Vector((0.955, 0.955, 0.955))
    bpy.context.view_layer.update()
    if arm is None:
        raise RuntimeError("Caucasian shooter Rigify actor import produced no armature!")
    purged = _purge_widgets_and_fk_all(arm)
    body_obj = _find_body_mesh(meshes)
    hair_obj = next((o for o in meshes if "short04" in o.name.lower() or "hair" in o.name.lower()), None)

    p_top = _MHCLO_DIR / "jacket_denim" / "elvs_emt_uniform_jacket_male.mhclo"
    p_jns = _MHCLO_DIR / "pants_jeans" / "punkduck_male_classic_jeans.mhclo"
    p_bts, p_glv = _MHCLO_DIR / "boots_ankle" / "toigo_ankle_boots_male.mhclo", _MHCLO_DIR / "gloves_short" / "toigo_gloves_short.mhclo"
    if body_obj is not None:
        SM.grade_photoreal_skin(body_obj, is_male=True)
        SM.mask_and_shrink_covered_body(body_obj, (p_top, p_jns, p_bts, p_glv))
        HV.tailor_shooter_garment_fit(body_obj, None, None)
    for o in meshes:
        low = o.name.lower()
        if "eyebrow" in low or "eyelash" in low: HV.polish_soft_brows_lashes(o, is_girl=False)
        elif "high-poly" in low or "eye" in low: HV.polish_makehuman_eyes(o, sat=1.08, val=0.52, emit=0.0, coat=0.10, spec=0.14, rough=0.16)  # V45: rich brown iris, zero mirror-ball pupil glare
    HV.polish_shooter_natural_hair(hair_obj, crown_loft=0.0115)
    gmats = SM.build_garment_mats()
    jacket = _load_mhclo_garment(p_top, body_obj, arm, col, "Shooter_FieldJacket", gmats["jacket"], normal_inflate_m=0.0028)
    SM.tailor_jacket_and_cutaway_mask(jacket, C.TOTAL_FRAMES)
    SA.keyframe_visibility(jacket, ((1, 445), (676, 890), (1084, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
    jeans = _load_mhclo_garment(p_jns, body_obj, arm, col, "Shooter_TacticalJeans", gmats["jeans"], normal_inflate_m=0.0018, largest_component_only=True)
    SM.tailor_jeans_under_jacket(jeans); SM.enforce_jacket_over_jeans_clearance(jacket, jeans)
    import crossbow_shooter_boots as SB
    boots = SB.build_real_combat_boots(body_obj, arm, col, _load_mhclo_garment(p_bts, body_obj, arm, col, "Shooter_Boots_Ref", gmats["gloves"], normal_inflate_m=0.0))
    gloves = _load_mhclo_garment(p_glv, body_obj, arm, col, "Shooter_TacticalGloves", gmats["gloves"], normal_inflate_m=0.0024)
    sub = gloves.modifiers.new("SmoothSubsurf", "SUBSURF"); sub.levels = sub.render_levels = 1
    ai, si = next((i for i, m in enumerate(gloves.modifiers) if m.type == "ARMATURE"), 0), next((i for i, m in enumerate(gloves.modifiers) if m == sub), 0)
    if si > ai: gloves.modifiers.move(si, ai)
    for h_obj in meshes: SA.keyframe_visibility(h_obj, ((1, 445), (676, 890), (1084, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
    meshes.extend([jacket, jeans, boots, gloves])
    ld = bpy.data.lights.new("Light_Shooter_EyeCatchlight", type="AREA"); ld.energy, ld.color, ld.size = 1.2, (1.0, 0.98, 0.95), 0.12
    if hasattr(ld, "spread"): ld.spread = math.radians(32.0)
    cl_obj = bpy.data.objects.new("Light_Shooter_EyeCatchlight", ld); cl_obj.location = Vector((0.22, -0.78, 1.54))
    cl_obj.rotation_euler = (Vector((-0.38, 0.02, 1.56)) - cl_obj.location).to_track_quat("-Z", "Y").to_euler()
    for attr, val in (("visible_camera", False), ("visible_diffuse", False), ("visible_glossy", True), ("visible_transmission", False)):
        if hasattr(cl_obj, attr): setattr(cl_obj, attr, val)
    col.objects.link(cl_obj); SA.keyframe_visibility(cl_obj, ((79, 444),), total_frames=C.TOTAL_FRAMES)

    shooter_root.location.z = C.GROUND_Z + 0.0204; bpy.context.scene.frame_set(780); bpy.context.view_layer.update()
    ev_b = boots.evaluated_get(bpy.context.evaluated_depsgraph_get()); mb = ev_b.to_mesh()
    min_z = min((ev_b.matrix_world @ v.co).z for v in mb.vertices) if mb.vertices else 0.0; ev_b.to_mesh_clear()
    if abs(min_z - C.GROUND_Z) > 1e-4:
        for v in boots.data.vertices: v.co.z -= (min_z - C.GROUND_Z) / 0.955
        boots.data.update()
    SB.enforce_jeans_over_boots_clearance(jeans, boots, offset_m=0.010); bpy.context.view_layer.update()
    SP.animate_shooter_pose(arm, shooter_root)
    strands = _grow_shooter_strands(hair_obj, arm)
    if strands is not None:
        SA.keyframe_visibility(strands, ((1, 445), (676, 890), (1084, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES); meshes.append(strands)
    print(f"[Shooter] Built White-American Caucasian marksman ({len(meshes)} meshes, {purged} WGTs purged, matte dark-walnut hair)", flush=True)
    return {"shooter_root": shooter_root, "actor_root": actor_root, "armature": arm, "body": body_obj, "jacket": jacket, "jeans": jeans, "boots": boots, "gloves": gloves, "hair": hair_obj, "catchlight": cl_obj, "meshes": meshes}
