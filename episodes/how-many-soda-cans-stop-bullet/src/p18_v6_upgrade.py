"""p18_v6_upgrade.py — S3-18 Soda Cans V6 Cinema Overhaul (0 Lens/Blue, Post-9s Destruction, 1.70x Bullet & Mid-Drink Headshot; <=340L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import studio_animation as SA, studio_v6_cinema as V6C  # noqa: E402


def _ensure_col(scene: Any, name: str) -> Any:
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in scene.collection.children: scene.collection.children.link(col)
    return col


def _clear_keys_from(id_blk: Any, f_min: float, keep_vis: bool = True, dps: set[str] | None = None) -> None:
    ad = getattr(id_blk, "animation_data", None)
    if not (ad and ad.action): return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        dp = getattr(fc, "data_path", "")
        if (keep_vis and dp in ("hide_render", "hide_viewport")) or (dps is not None and dp not in dps): continue
        for i in range(len(fc.keyframe_points) - 1, -1, -1):
            if float(fc.keyframe_points[i].co.x) >= float(f_min) - 0.1: fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
        fc.update()


def _kill_lens_and_blue_vfx(scene: Any) -> dict[str, Any]:
    """Kill circular X-ray lens rings/bezel/glass, purge ALL blue/cyan VFX/lights & unclip cavitation/petal shaders."""
    lens_hid = V6C.kill_circular_xray_lens(scene, extra_keys=("titaniumbezel", "opticrim", "opticalglass"), keep_names=("lensroot",))
    blue_st = V6C.purge_all_blue_effects(scene)
    extra_hid = 0
    for nm in (
        "VFX_P18_RewindTrails", "V42_P18_RewindOpticalWarp", "Light_P18_RewindCyanRim",
        "VFX_P18_RewindRing_0", "VFX_P18_RewindRing_1", "VFX_P18_RewindRing_2", "VFX_P18_RewindRing_3",
        "Hero_P18_XRay_CanWalls", "Hero_P18_XRay_SodaLiquid", "Hero_P18_XRay_CO2Bubbles",
        "VFX_P18_V5Q2_TabSpritzMist", "VFX_P18_V5Q2_TabSpritzDrops",
    ):
        if (ob := bpy.data.objects.get(nm)) is not None: V6C._hide_permanently(ob); extra_hid += 1
    if (mc := bpy.data.materials.get("Mat_P18_MachCone")) is not None and mc.use_nodes and mc.node_tree:
        for nd in mc.node_tree.nodes:
            if nd.type in ("BSDF_GLASS", "EMISSION"): nd.inputs["Color"].default_value = (1.0, 0.97, 0.92, 1.0)
    for lnm, tk, rgb in (
        ("L_P18_BulletCoolRim", 4200.0, (1.0, 0.84, 0.56)), ("V3_CinemaCoolRim", 5500.0, (1.0, 0.96, 0.90)),
        ("L_P18_GunRim", 5500.0, (1.0, 0.96, 0.90)), ("Light_P18_SlideTopRim", 5500.0, (1.0, 0.96, 0.90)),
        ("Light_P18_SlideBevelKick", 5500.0, (1.0, 0.96, 0.90)), ("L_P18_HeroRimFill", 5500.0, (1.0, 0.96, 0.90)),
    ):
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.data:
            lo.data.color = rgb
            if getattr(lo.data, "use_temperature", False): lo.data.temperature = tk
    unclipped = 0
    for mnm in ("Mat_P18_CavCore", "Mat_P18_CavWake", "Mat_P18_BowWave", "Mat_P18_WakeBubbles", "Mat_P18_XRay_Red", "Mat_P18_XRay_Silver"):
        if (m := bpy.data.materials.get(mnm)) is None or not (m.use_nodes and m.node_tree): continue
        hit = False
        for nd in m.node_tree.nodes:
            if nd.type == "MAP_RANGE" and 0.030 <= float(nd.inputs["From Min"].default_value) <= 0.040 and float(nd.inputs["To Min"].default_value) > 0.90 and float(nd.inputs["To Max"].default_value) < 0.10:
                nd.inputs["To Min"].default_value = nd.inputs["To Max"].default_value = 1.0; hit = True
        if hit: unclipped += 1
    if (cav := bpy.data.objects.get("Hero_P18_XRayCavRoot")) is not None and cav.animation_data and cav.animation_data.action:
        for fc in SA.iter_action_fcurves(cav.animation_data.action, getattr(cav.animation_data, "action_slot", None)):
            if fc.data_path == "scale":
                for kp in fc.keyframe_points: kp.co.y *= 1.35
                fc.update()
    return {"lens_hidden": len(lens_hid), "blue": blue_st, "extra_hidden": extra_hid, "unclipped_mats": unclipped}


def _splice_can_xray_mix(base_mat: Any, name: str, xray_keys: list[tuple[int, float]], ruby_shell: bool) -> Any:
    """Copy base can shader & splice warm ruby-glass `(0.88, 0.24, 0.20)` full-shell X-ray (or transparent inner wall)."""
    mat = base_mat.copy(); mat.name = name; nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs["Surface"].is_linked), None)
    if out is None: return mat
    orig_s = out.inputs["Surface"].links[0].from_socket; nt.links.remove(out.inputs["Surface"].links[0])
    gate = nt.nodes.new("ShaderNodeValue"); gate.name = "V6_XRayMix"
    for fr, v in sorted(dict(xray_keys).items()):
        gate.outputs[0].default_value = float(v); gate.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    tr_x = nt.nodes.new("ShaderNodeBsdfTransparent")
    if ruby_shell:
        lw, mp, bs, mx_r = (nt.nodes.new(t) for t in ("ShaderNodeLayerWeight", "ShaderNodeMapRange", "ShaderNodeBsdfPrincipled", "ShaderNodeMixShader"))
        lw.inputs["Blend"].default_value = 0.28; mp.clamp = True
        mp.inputs["To Min"].default_value, mp.inputs["To Max"].default_value = 0.06, 0.26
        bs.inputs["Base Color"].default_value = (0.88, 0.24, 0.20, 1.0)
        bs.inputs["Roughness"].default_value, bs.inputs["Specular IOR Level"].default_value = 0.28, 0.40
        nt.links.new(lw.outputs["Facing"], mp.inputs["Value"]); nt.links.new(mp.outputs["Result"], mx_r.inputs["Fac"])
        nt.links.new(tr_x.outputs["BSDF"], mx_r.inputs[1]); nt.links.new(bs.outputs["BSDF"], mx_r.inputs[2]); xr_s = mx_r.outputs["Shader"]
    else:
        xr_s = tr_x.outputs["BSDF"]
    mx_g, lp, tr_s, mx_s, mul = (nt.nodes.new(t) for t in ("ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMath"))
    mul.operation, mul.use_clamp = "MULTIPLY", True
    nt.links.new(gate.outputs[0], mx_g.inputs["Fac"]); nt.links.new(orig_s, mx_g.inputs[1]); nt.links.new(xr_s, mx_g.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mul.inputs[0]); nt.links.new(gate.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs["Value"], mx_s.inputs["Fac"]); nt.links.new(mx_g.outputs["Shader"], mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2])
    nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"]); return mat


def _make_v6_cola_and_top_meshes(m_red: Any, m_alu: Any, C: Any) -> tuple[Any, Any, Any]:
    """Shared pressurized mahogany-amber cola cylinder, CO2 bubble cluster & torn aluminum top crown meshes."""
    m_cola = bpy.data.materials.get("Mat_V6_PressurizedCola") or bpy.data.materials.new("Mat_V6_PressurizedCola")
    m_cola.use_nodes = True; nt = m_cola.node_tree; nt.nodes.clear()
    out, bs, tr, geo, lp, mxb, mxs, va = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeNewGeometry", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeVolumeAbsorption"))
    for k, v in (("Base Color", (0.84, 0.42, 0.08, 1.0)), ("Metallic", 0.0), ("Roughness", 0.025), ("IOR", 1.06), ("Transmission Weight", 0.96), ("Specular IOR Level", 0.52), ("Coat Weight", 0.35), ("Coat Roughness", 0.02)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    tr.inputs["Color"].default_value = (0.88, 0.52, 0.16, 1.0)
    nt.links.new(geo.outputs["Backfacing"], mxb.inputs["Fac"]); nt.links.new(bs.outputs["BSDF"], mxb.inputs[1]); nt.links.new(tr.outputs["BSDF"], mxb.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]); nt.links.new(mxb.outputs["Shader"], mxs.inputs[1]); nt.links.new(tr.outputs["BSDF"], mxs.inputs[2])
    nt.links.new(mxs.outputs["Shader"], out.inputs["Surface"])
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = (0.56, 0.16, 0.015, 1.0), 34.0
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])

    rc, hc = float(C.CAN_RAD) - 0.0024, float(C.CAN_HEIGHT) - 0.024
    bm_c = bmesh.new(); bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=36, radius1=rc, radius2=rc, depth=hc, matrix=Matrix.Translation((0.0, 0.0, 0.010 + 0.5 * hc)))
    for f in bm_c.faces: f.smooth = True
    bmesh.ops.recalc_face_normals(bm_c, faces=list(bm_c.faces))
    me_c = bpy.data.meshes.new("Mesh_V6_CanColaInterior"); me_c.materials.append(m_cola); bm_c.to_mesh(me_c); bm_c.free()

    bm_b, rng = bmesh.new(), random.Random(31860)
    for _ in range(44):
        ang, rr = rng.uniform(0.0, math.tau), (rc - 0.003) * math.sqrt(rng.uniform(0.06, 0.92))
        bmesh.ops.create_icosphere(bm_b, subdivisions=1, radius=rng.uniform(0.00045, 0.00105), matrix=Matrix.Translation((rr * math.cos(ang), rr * math.sin(ang), rng.uniform(0.016, 0.010 + hc - 0.006))))
    for f in bm_b.faces: f.smooth = True
    me_b = bpy.data.meshes.new("Mesh_V6_CanBubbles"); me_b.materials.append(bpy.data.materials.get("Mat_P18_WakeBubbles") or m_cola); bm_b.to_mesh(me_b); bm_b.free()

    bm_t = bmesh.new(); bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=24, radius1=0.0322, radius2=0.0272, depth=0.028)
    for v in bm_t.verts:
        ang = math.atan2(v.co.y, v.co.x)
        if v.co.z < -0.002: v.co.x *= 1.0 + 0.18 * math.sin(4.0 * ang); v.co.y *= 1.0 + 0.18 * math.cos(3.0 * ang); v.co.z -= 0.0065 * abs(math.sin(5.0 * ang))
    for f in bm_t.faces: f.smooth, f.material_index = True, (1 if f.calc_center_median().z > 0.008 else 0)
    bmesh.ops.recalc_face_normals(bm_t, faces=list(bm_t.faces))
    me_t = bpy.data.meshes.new("Mesh_V6_TornCanTop"); me_t.materials.append(m_red); me_t.materials.append(m_alu); bm_t.to_mesh(me_t); bm_t.free()
    return me_c, me_b, me_t


def _extend_pass2_cola_splashes(col: Any, idx: int, f_mid: int, f_ext: int, C: Any, tf: int) -> None:
    """Re-activate mahogany cola crowns/sprays/mists/cores for Pass-2 sequential destruction behind the bullet."""
    by, f_end_v = float(C.can_center_y(idx)), min(1182, f_ext + 140)
    if idx == 9:
        for base_nm, new_nm in (("VFX_P18_V5Q2_ColaCrown_09", "V6_Can10_ColaCrown"), ("VFX_P18_V5Q2_ColaSpray_09", "V6_Can10_ColaSpray")):
            if (src := bpy.data.objects.get(base_nm)) is None: continue
            ob = src.copy(); ob.name = new_nm; ob.animation_data_clear(); col.objects.link(ob)
            for dt, sc, dz in ((0, 0.14, 0.0), (14, 1.08, 0.022), (32, 0.88, -0.012), (80, 0.42, -0.036), (130, 0.18, -0.048)):
                fr = min(f_end_v, f_mid + dt); ob.scale, ob.location = Vector((sc, sc, sc)), Vector((0.0, by, float(C.Z_LINE) + dz))
                ob.keyframe_insert("scale", frame=fr); ob.keyframe_insert("location", frame=fr)
            SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(f_mid, f_end_v)], total_frames=tf)
        if (co10 := bpy.data.objects.get("VFX_P18_V5Q2_CanCore_10")) is not None: SA.keyframe_visibility(co10, [(f_mid, 1182)], total_frames=tf)
        return
    fh1 = int(round(C.can_hit_frame_pass1(idx)))
    for kind, nm in (("crown", f"VFX_P18_V5Q2_ColaCrown_{idx + 1:02d}"), ("mist", f"VFX_P18_V5Q4_ColaMist_{idx + 1:02d}"), ("spray", f"VFX_P18_V5Q2_ColaSpray_{idx + 1:02d}"), ("core", f"VFX_P18_V5Q2_CanCore_{idx + 1:02d}")):
        if (ob := bpy.data.objects.get(nm)) is None: continue
        SA.keyframe_visibility(ob, [(fh1, 528), (f_mid, f_end_v)], total_frames=tf)
        if kind == "core": continue
        _clear_keys_from(ob, 610, keep_vis=True)
        for dt, sxy, sz, dz in ((0, 0.14, 0.10, 0.0), (14, 1.06, 1.15, 0.024), (28, 1.12, 1.05, 0.016), (64, 0.78, 0.52, -0.020), (120, 0.44, 0.24, -0.042)):
            fr = min(f_end_v, f_mid + dt); ob.scale, ob.location = Vector((sxy, sxy, sz)), Vector((0.0, by, float(C.Z_LINE) + dz))
            ob.keyframe_insert("scale", frame=fr); ob.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale", "location"))


def _upgrade_post9s_can_destruction(col: Any, soda: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Post-9s full-shell warm ruby-glass X-ray on current can + real burst/crumple/torn-tops/cola-splashes on ALL passed cans."""
    cans = list(soda.get("cans") or ()) or [bpy.data.objects.get(f"P18_SodaCan_{i + 1:02d}") for i in range(12)]
    m_body, m_alu, m_in = (bpy.data.materials.get(k) for k in ("P18_Can_Body_Lacquer", "P18_Can_Raw_Aluminum", "P18_Can_Dark_Interior"))
    V6C.make_full_shell_xray_material("Mat_V6_CanRubyXRay", tint_rgb=(0.88, 0.24, 0.20), edge_alpha=0.26, core_alpha=0.06)
    me_cola, me_bub, me_top = _make_v6_cola_and_top_meshes(m_body, m_alu, C)
    if len(cans) >= 11 and cans[10] is not None and m_body and m_alu and m_in:
        for si, bm_i in enumerate((m_body, m_alu, m_in)):
            if si < len(cans[10].data.materials): cans[10].data.materials[si] = bm_i
    upgraded = 0
    for idx in range(10):
        ob = cans[idx] if idx < len(cans) else None
        if ob is None or ob.type != "MESH" or not ob.data: continue
        yc = float(C.can_center_y(idx)); yf, yb = yc - float(C.CAN_RAD), yc + float(C.CAN_RAD)
        f_ent = next((fr for fr in range(540, 1020) if float(C.bullet_pos_at(fr)[1]) >= yf), 624 + idx * 35)
        f_mid = next((fr for fr in range(540, 1020) if float(C.bullet_pos_at(fr)[1]) >= yc), f_ent + 14)
        f_ext = next((fr for fr in range(540, 1020) if float(C.bullet_pos_at(fr)[1]) >= yb), f_mid + 14)
        f_x0, f_x1 = max(637, f_ent - 5), min(1014, f_ext + 2)
        xk = [(1, 0.0), (max(636, f_x0 - 5), 0.0), (f_x0, 1.0), (f_x1, 1.0), (min(1014, f_x1 + 10), 0.0), (1015, 0.0), (tf, 0.0)]
        if m_body and m_alu and m_in:
            ob.data.materials[0] = _splice_can_xray_mix(m_body, f"Mat_V6_CanBody_{idx + 1:02d}", xk, ruby_shell=True)
            ob.data.materials[1] = m_alu
            ob.data.materials[2] = _splice_can_xray_mix(m_in, f"Mat_V6_CanInner_{idx + 1:02d}", xk, ruby_shell=False)
        vis_in = [(max(637, f_ent - 6), min(1014, f_ext + 8))]
        for nm_p, me_p, drop_z in ((f"V6_CanCola_{idx + 1:02d}", me_cola, True), (f"V6_CanBub_{idx + 1:02d}", me_bub, False)):
            io = bpy.data.objects.new(nm_p, me_p); io.location, io.visible_shadow = Vector(C.can_pos(idx)), False
            col.objects.link(io); SA.keyframe_visibility(io, vis_in, total_frames=tf)
            if drop_z:
                for fr, sz in ((vis_in[0][0], 1.0), (f_mid, 1.0), (vis_in[0][1], 0.56)):
                    io.scale = Vector((1.0, 1.0, sz)); io.keyframe_insert("scale", frame=fr)
                SA.set_fcurve_interp(io, "BEZIER", handle_type="AUTO_CLAMPED")
        if ob.data.shape_keys and (sk := ob.data.shape_keys.key_blocks.get("Burst")) is not None:
            _clear_keys_from(ob.data.shape_keys, 620, keep_vis=False, dps={'key_blocks["Burst"].value'})
            for fr, val in ((620, 0.0), (max(622, f_ent - 2), 0.0), (f_mid, 0.30), (f_ext, 0.80), (min(tf, f_ext + 12), 1.0), (tf, 1.0)):
                sk.value = float(val); sk.keyframe_insert("value", frame=fr)
            SA.set_fcurve_interp(ob.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        rng = random.Random(31890 + idx)
        rx, ry, rz = (math.radians(rng.uniform(a, b) * (1 if idx % 2 == 0 else -1)) for a, b in ((8.5, 14.5), (9.5, 15.5), (12.0, 22.0)))
        dx, dz, base_l = rng.uniform(0.007, 0.014) * (-1 if idx % 2 else 1), rng.uniform(0.003, 0.008), Vector(C.can_pos(idx))
        _clear_keys_from(ob, 620, keep_vis=True, dps={"location", "rotation_euler"}); ob.rotation_mode = "XYZ"
        for fr, w in ((620, 0.0), (max(622, f_mid - 2), 0.0), (f_ext, 0.72), (min(tf, f_ext + 12), 1.0), (1182, 0.92), (tf, 0.92)):
            ob.rotation_euler, ob.location = Euler((rx * w, ry * w, rz * w), "XYZ"), base_l + Vector((dx * w, 0.0, dz * (w ** 0.75)))
            ob.keyframe_insert("rotation_euler", frame=fr); ob.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "rotation_euler"))
        top = bpy.data.objects.new(f"V6_TornTop_{idx + 1:02d}", me_top); top.rotation_mode, top.visible_shadow = "XYZ", True; col.objects.link(top)
        f_t0, f_t1 = max(637, f_ext - 2), min(1182, f_ext + 96)
        vx, vy, vz = rng.uniform(0.32, 0.72) * (1 if idx % 2 else -1), rng.uniform(-0.14, 0.10), rng.uniform(1.25, 2.05)
        p0 = Vector((0.0, yc, float(C.Z_TABLE_TOP) + float(C.CAN_HEIGHT) - 0.012))
        for fr in range(f_t0, f_t1 + 1, 4):
            dt = (fr - f_t0) / 60.0
            top.location = Vector((p0.x + vx * dt, p0.y + vy * dt, max(float(C.Z_TABLE_TOP) + 0.016, p0.z + vz * dt - 4.9 * dt * dt)))
            top.rotation_euler = Euler((dt * 12.0 + idx, dt * 9.5, dt * 11.0), "XYZ")
            top.keyframe_insert("location", frame=fr); top.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(top, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(top, [(f_t0, f_t1)], total_frames=tf)
        _extend_pass2_cola_splashes(col, idx, f_mid, f_ext, C, tf); upgraded += 1
    return {"cans_destroyed_pass2": upgraded}


def _upgrade_bullet_scale_rims_and_dof(col: Any, gun: dict[str, Any], cam_obj: Any, C: Any, tf: int) -> dict[str, Any]:
    """Ensure 1.70x heroic bullet + bright warm copper specular rim lights + f/7.1 Bullet-Cam target visibility."""
    b_obj, trk = (gun.get("bullet") or bpy.data.objects.get("Hero_P18_Bullet")), (gun.get("bullet_tracker") or bpy.data.objects.get("VFX_P18_BulletTrackRoot"))
    if b_obj is not None:
        _clear_keys_from(b_obj, 536, keep_vis=True, dps={"scale"})
        for fr in sorted({536, 540, 548, 636, 637, 1014, 1020, 1131, 1182, tf} | set(range(540, 1024, 16))):
            sc = float(C.bullet_hero_scale_at(float(fr))); b_obj.scale = Vector((sc, sc, sc)); b_obj.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(b_obj, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale",))
        if b_obj.animation_data and b_obj.animation_data.action:
            for fc in SA.iter_action_fcurves(b_obj.animation_data.action, getattr(b_obj.animation_data, "action_slot", None)):
                if fc.data_path == "location" and fc.array_index == 2:
                    for kp in fc.keyframe_points:
                        if 1148 <= kp.co.x <= 1185: kp.co.y = max(kp.co.y, float(C.Z_CAN_FLOOR) + 0.006)
                    fc.update()
    rims = 0
    if b_obj is not None and trk is not None:
        ll = bpy.data.collections.get("LL_P18_V6_BulletRims") or bpy.data.collections.new("LL_P18_V6_BulletRims")
        if b_obj.name not in ll.objects: ll.objects.link(b_obj)
        for nm, loc, aim, rgb, pwr, sz in (
            ("L_P18_V6_BulletCopperTopRim", (0.075, 0.015, 0.085), (-0.75, -0.15, -0.85), (1.0, 0.78, 0.42), 18.0, 0.055),
            ("L_P18_V6_BulletCopperSideKey", (0.095, -0.025, -0.030), (-0.95, 0.25, 0.30), (1.0, 0.72, 0.34), 14.0, 0.048),
        ):
            if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
            ld = bpy.data.lights.new(nm, "AREA"); ld.shape, ld.size, ld.color, ld.energy = "DISK", sz, rgb, pwr
            if hasattr(ld, "use_shadow"): ld.use_shadow = False
            lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location = trk, Vector(loc)
            lo.rotation_euler = Vector(aim).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
            lo.visible_camera = lo.visible_transmission = False; lo.visible_glossy = True
            if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll
            col.objects.link(lo); SA.keyframe_visibility(lo, [(540, 1182)], total_frames=tf); rims += 1
    bcam_wins = V6C.enforce_bulletcam_target_visibility(cam_obj, [(22, 84), (558, 636)], fstop=7.1, restore_fstop=2.8)
    if cam_obj and cam_obj.data:
        for fr, fs in ((84, 7.1), (85, 1.2), (86, 1.2), (636, 7.1), (637, 18.0), (638, 18.0), (639, 18.0)):
            cam_obj.data.dof.aperture_fstop = fs; cam_obj.data.dof.keyframe_insert("aperture_fstop", frame=fr)
        SA.set_fcurve_interp(cam_obj.data, "CONSTANT", frames=(84, 636), data_paths=("dof.aperture_fstop",))
    return {"bullet_copper_rims": rims, "bulletcam_f71_windows": bcam_wins}


def _retime_sacred_drink_and_headshot(scene: Any, col: Any, hero: dict[str, Any], cam_obj: Any, C: Any, tf: int) -> dict[str, Any]:
    """Preserve exact V4 sacred Can #12 drink grip into f1255..1265, convert head->XYZ, then fire mid-drink headshot + Can #12 boom."""
    rig, body, held_can, parts = hero.get("rig"), hero.get("body"), hero.get("held_can12"), dict(hero.get("parts") or {})
    f_6b, f_shot = int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0]), int(C.EV["headshot_fire"])
    for ob in [parts.get("babyhair"), parts.get("stubble"), *(parts.get("tear_meniscus") or ()), bpy.data.objects.get("L_P18_V5Q3_HairRim")]:
        if ob is not None: SA.keyframe_visibility(ob, [C.BEATS["1B_TWELVE_CANS_LINEUP"], (f_6b, tf)], total_frames=tf)
    if (fg6 := bpy.data.objects.get("V5_P18_FG_Foliage6B")) is not None: SA.keyframe_visibility(fg6, [(f_6b, tf)], total_frames=tf)
    for id_b in (rig, held_can):
        if id_b is None or not (id_b.animation_data and id_b.animation_data.action): continue
        act, slot = id_b.animation_data.action, getattr(id_b.animation_data, "action_slot", None)
        fcs = [fc for fc in SA.iter_action_fcurves(act, slot) if fc.data_path not in ("hide_render", "hide_viewport")]
        sa_v, sb_v = {(fc.data_path, fc.array_index): float(fc.evaluate(1366.0)) for fc in fcs}, {(fc.data_path, fc.array_index): float(fc.evaluate(1352.0)) for fc in fcs}
        _clear_keys_from(id_b, f_6b, keep_vis=True)
        for fc in fcs:
            k = (fc.data_path, fc.array_index)
            for fr, val in ((f_6b, sa_v[k]), (f_shot, sb_v[k]), (f_shot + 1, sb_v[k])): fc.keyframe_points.insert(float(fr), val, options={"FAST"})
            fc.update()
    if rig is not None and rig.animation_data and rig.animation_data.action and "head" in rig.pose.bones:
        act, slot, dp_hq = rig.animation_data.action, getattr(rig.animation_data, "action_slot", None), 'pose.bones["head"].rotation_quaternion'
        hq_fcs = sorted([fc for fc in SA.iter_action_fcurves(act, slot) if fc.data_path == dp_hq], key=lambda x: x.array_index)
        if len(hq_fcs) == 4:
            xs = sorted({int(round(kp.co.x)) for kp in hq_fcs[0].keyframe_points} | {1, 85, 288, f_6b, f_shot, f_shot + 1})
            e_smp = [(x, Quaternion([float(f.evaluate(float(x))) for f in hq_fcs]).normalized().to_euler("XYZ")) for x in xs if x <= f_shot + 1]
            for bag in [getattr(act, "fcurves", None)] + [cb.fcurves for ly in getattr(act, "layers", ()) for st in getattr(ly, "strips", ()) for cb in getattr(st, "channelbags", ())]:
                if bag is not None: [bag.remove(f) for f in [fc for fc in list(bag) if fc.data_path == dp_hq]]
            pb_h = rig.pose.bones["head"]; pb_h.rotation_mode = "XYZ"
            for x, eu in e_smp: pb_h.rotation_euler = eu; pb_h.keyframe_insert("rotation_euler", frame=int(x))
            SA.set_fcurve_interp(rig, "CONSTANT", frames=(288, 432, f_6b - 1), data_paths=('pose.bones["head"].rotation_euler',))
    if (tab := bpy.data.objects.get("V4_P18_Can12_PullTab")) is not None:
        _clear_keys_from(tab, f_6b, keep_vis=True)
        for fr in (f_6b, f_shot + 1): tab.rotation_euler = Euler((0.0, math.radians(-62.0), 0.0), "XYZ"); tab.keyframe_insert("rotation_euler", frame=fr)
    hs_info = V6C.build_shocking_headshot_twist(scene, col, rig, tuple(C.HERO_HEAD_CENTER), f_shot=f_shot, f_end=tf, cam=cam_obj, extra_can_obj=held_can)
    if held_can is not None:
        SA.set_fcurve_interp(held_can, "CONSTANT", data_paths=("hide_render", "hide_viewport"))
        for ch in list(held_can.children_recursive): SA.keyframe_visibility(ch, [(f_6b, f_shot + 1)], total_frames=tf)
    if body is not None and body.data and body.data.shape_keys:
        sk, kbs = body.data.shape_keys, body.data.shape_keys.key_blocks; _clear_keys_from(sk, f_6b, keep_vis=False)
        for kn, vals in (
            ("FACS_EyeWide_L", ((f_6b, 0.08), (f_shot + 1, 0.08), (f_shot + 6, 0.72), (1296, 0.66), (1308, 0.0), (1320, 0.56), (tf, 0.52))),
            ("FACS_EyeWide_R", ((f_6b, 0.08), (f_shot + 1, 0.08), (f_shot + 6, 0.72), (1296, 0.66), (1308, 0.0), (1320, 0.56), (tf, 0.52))),
            ("FACS_BrowUp_Inner", ((f_6b, 0.02), (f_shot + 1, 0.04), (f_shot + 6, 0.78), (1312, 0.62), (tf, 0.55))),
            ("FACS_BrowUp_Outer", ((f_6b, 0.14), (f_shot + 1, 0.16), (f_shot + 6, 0.65), (1312, 0.52), (tf, 0.46))),
            ("FACS_JawOpen_Gasp", ((f_6b, 0.12), (f_shot + 1, 0.14), (f_shot + 6, 0.68), (1308, 0.48), (tf, 0.42))),
            ("FACS_NostrilFlare", ((f_6b, 0.0), (f_shot + 1, 0.0), (f_shot + 6, 0.45), (tf, 0.30))),
            ("FACS_Blink_Both", ((f_6b, 0.0), (1303, 0.0), (1308, 0.96), (1314, 0.0), (tf, 0.0))),
            ("FACS_CheekSquint_L", ((f_6b, 0.0), (tf, 0.0))), ("FACS_CheekSquint_R", ((f_6b, 0.0), (tf, 0.0))),
        ):
            if (kb := kbs.get(kn)) is not None:
                for fr, val in vals: kb.value = float(val); kb.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(sk, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(sk, "CONSTANT", frames=(288, 432, f_6b - 1))
    if rig is not None:
        scene.frame_set(f_shot + 1); bpy.context.view_layer.update()
        f_rest = [(pb, pb.rotation_euler.copy()) for i_f in range(1, 6) for sg in (1, 2, 3) if (pb := rig.pose.bones.get(f"finger{i_f}-{sg}.R")) is not None]
        for pb, e0 in f_rest:
            pb.rotation_euler = e0; pb.keyframe_insert("rotation_euler", frame=f_shot + 1)
            pb.rotation_euler = Euler((e0.x * 0.45, e0.y, e0.z), "XYZ"); pb.keyframe_insert("rotation_euler", frame=min(tf, f_shot + 12)); pb.keyframe_insert("rotation_euler", frame=tf)
        for bn in ("orbicularis03.L", "orbicularis03.R"):
            if (pb := rig.pose.bones.get(bn)) is not None and (bd := rig.data.bones.get(bn)) is not None:
                mr = bd.matrix_local.to_3x3(); pb.rotation_mode = "QUATERNION"
                for fr, deg in ((f_shot + 1, 1.0), (f_shot + 6, -3.2), (1303, -2.8), (1308, 13.5), (1314, -2.4), (tf, -2.2)):
                    pb.rotation_quaternion = (mr.inverted() @ Euler((math.radians(deg), 0.0, 0.0), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
                    pb.keyframe_insert("rotation_quaternion", frame=fr)
    return hs_info


def apply_p18_v6_upgrade(
    scene: Any, env: dict[str, Any], gun: dict[str, Any], soda: dict[str, Any],
    xray: dict[str, Any], hero: dict[str, Any], cam_obj: Any, C: Any, samples: int = 36,
) -> dict[str, Any]:
    """Master S3-18 V6 overhaul: 0 lens, 0 blue, post-9s real can destruction, 1.70x bullet, f/7.1 & mid-drink headshot."""
    _ = (env, xray, samples); tf = int(C.TOTAL_FRAMES); scene.frame_end = tf
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(32, int(scene.cycles.transparent_max_bounces))
    col_v6 = _ensure_col(scene, "P18_V6_Upgrade")
    st_kill = _kill_lens_and_blue_vfx(scene)
    st_cans = _upgrade_post9s_can_destruction(col_v6, soda, C, tf)
    st_bul = _upgrade_bullet_scale_rims_and_dof(col_v6, gun, cam_obj, C, tf)
    st_hs = _retime_sacred_drink_and_headshot(scene, col_v6, hero, cam_obj, C, tf)
    audit = V6C.audit_v6_scene(scene, f_bulletcam=588, f_xray=740, f_headshot=int(C.EV["headshot_fire"]))
    scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[P18 V6] audit={audit['passed']} lens={len(audit['vis_circular_lens'])} blue={len(audit['vis_blue_vfx'])} bc_f={audit['bulletcam_fstop']} hs_ndc={audit['headshot_bullet_ndc']}", flush=True)
    return {"kill": st_kill, "cans": st_cans, "bullet": st_bul, "headshot": st_hs, "audit": audit}
