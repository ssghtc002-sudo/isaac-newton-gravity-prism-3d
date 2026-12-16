"""crossbow_hair_vfx.py — Exact-Transform AAA Strand Hair Mounter, Chestnut Strand Shader, Natural Eyes & Soft Brows (<= 265 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import crossbow_mat_vfx as MV


def _find_packed_images(hair_objs: list[Any]) -> dict[str, Any]:
    """Collect packed opacity/alpha, normal, AO, and RGB diffuse images already referenced by loaded hair materials."""
    found: dict[str, Any] = {}
    visited: set[int] = set()

    def _scan(nt: Any) -> None:
        if nt is None or id(nt) in visited:
            return
        visited.add(id(nt))
        for n in nt.nodes:
            if n.type == "GROUP" and getattr(n, "node_tree", None) is not None:
                _scan(n.node_tree)
            elif n.type == "TEX_IMAGE" and n.image is not None:
                nm = n.image.name.lower()
                if any(k in nm for k in ("opacity", "alpha", "mask")) and "opacity" not in found:
                    found["opacity"] = n.image
                elif any(k in nm for k in ("normal", "_n_", "tex_n_1")) and "normal" not in found:
                    found["normal"] = n.image
                elif any(k in nm for k in ("ao", "depth")) and "ao" not in found:
                    found["ao"] = n.image
                elif any(k in nm for k in ("rgb", "diffuse", "albedo", "color", "id")) and "rgb" not in found:
                    found["rgb"] = n.image

    for o in hair_objs:
        for slot in o.material_slots:
            if slot.material and slot.material.use_nodes:
                _scan(slot.material.node_tree)
    return found


def _apply_clean_brown_hair_shader(hair_objs: list[Any], is_girl: bool) -> None:
    """Replace opaque/white-blonde HairTool groups with clean Cycles chestnut-brown strand BSDF preserving packed opacity & normal maps."""
    imgs = _find_packed_images(hair_objs)
    c_root = (0.032, 0.012, 0.005, 1.0) if is_girl else (0.022, 0.012, 0.006, 1.0)
    c_mid = (0.092, 0.036, 0.014, 1.0) if is_girl else (0.052, 0.030, 0.016, 1.0)
    c_tip = (0.148, 0.064, 0.025, 1.0) if is_girl else (0.092, 0.055, 0.030, 1.0)

    for idx, o in enumerate(hair_objs):
        o.visible_shadow = False
        is_cap = "cap" in o.name.lower()
        mat, nt, out = MV.new_mat(f"Mat_AAAHair_{'Girl' if is_girl else 'Shooter'}_{idx}")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord")

        # 1. Color: rich warm chestnut-auburn (girl) / natural medium-dark walnut (shooter) modulated by packed AO/RGB + strand noise
        n_str = MV.noise(nt, MV.obj_vec(nt, None, (160.0, 160.0, 24.0)), 1.0, detail=7.0, rough=0.62).outputs["Fac"]
        col_sock = MV.mix_n(nt, "RGBA", MV.map_range(nt, n_str, 0.20, 0.80, 0.0, 1.0, "SMOOTHSTEP"), c_mid, c_tip)
        if "ao" in imgs and not is_cap:
            t_ao = nt.nodes.new("ShaderNodeTexImage")
            t_ao.image = imgs["ao"]
            try: t_ao.image.colorspace_settings.name = "Non-Color"
            except Exception: pass
            nt.links.new(tc.outputs["UV"], t_ao.inputs["Vector"])
            ao_f = MV.map_range(nt, t_ao.outputs["Color"], 0.12, 0.88, 0.0, 1.0, "SMOOTHSTEP")
            col_sock = MV.mix_n(nt, "RGBA", ao_f, c_root, c_mid, b_sock=col_sock)
        elif "rgb" in imgs and not is_cap:
            t_rgb = nt.nodes.new("ShaderNodeTexImage")
            t_rgb.image = imgs["rgb"]
            nt.links.new(tc.outputs["UV"], t_rgb.inputs["Vector"])
            bw = nt.nodes.new("ShaderNodeRGBToBW")
            nt.links.new(t_rgb.outputs["Color"], bw.inputs["Color"])
            rgb_f = MV.map_range(nt, bw.outputs["Val"], 0.08, 0.85, 0.0, 1.0, "SMOOTHSTEP")
            col_sock = MV.mix_n(nt, "RGBA", rgb_f, c_root, c_mid, b_sock=col_sock)
        else:
            col_sock = MV.mix_n(nt, "RGBA", 0.35, c_root, c_mid)

        ao_loc = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao_loc.samples, ao_loc.only_local, ao_loc.inputs["Distance"].default_value = 8, True, 0.035
        ao_m = MV.map_range(nt, ao_loc.outputs["AO"], 0.15, 0.90, 0.42, 1.0, "SMOOTHSTEP")
        nt.links.new(MV.mix_n(nt, "RGBA", 1.0, c_root, (1.0, 1.0, 1.0, 1.0), a_sock=col_sock, b_sock=ao_m, blend="MULTIPLY"), bsdf.inputs["Base Color"])

        # 2. Strand Opacity: wire packed opacity/alpha map cleanly (solid matte cap if `Caps` scalp under-mesh)
        if not is_cap:
            if "opacity" in imgs:
                t_op = nt.nodes.new("ShaderNodeTexImage")
                t_op.image = imgs["opacity"]
                try: t_op.image.colorspace_settings.name = "Non-Color"
                except Exception: pass
                nt.links.new(tc.outputs["UV"], t_op.inputs["Vector"])
                nt.links.new(MV.map_range(nt, t_op.outputs["Color"], 0.12, 0.55, 0.0, 1.0, "SMOOTHSTEP"), bsdf.inputs["Alpha"])
            elif "rgb" in imgs:
                t_op = nt.nodes.new("ShaderNodeTexImage")
                t_op.image = imgs["rgb"]
                nt.links.new(tc.outputs["UV"], t_op.inputs["Vector"])
                # Short hair card JPG uses bright strands on black background -> RGB luminance drives crisp strand alpha!
                bw_a = nt.nodes.new("ShaderNodeRGBToBW")
                nt.links.new(t_op.outputs["Color"], bw_a.inputs["Color"])
                nt.links.new(MV.map_range(nt, bw_a.outputs["Val"], 0.04, 0.24, 0.0, 1.0, "SMOOTHSTEP"), bsdf.inputs["Alpha"])

        # 3. Packed Tangent Normal Map + natural silky-matte hair roughness (ZERO plastic helmet specular!)
        if "normal" in imgs and not is_cap:
            t_nm = nt.nodes.new("ShaderNodeTexImage")
            t_nm.image = imgs["normal"]
            try: t_nm.image.colorspace_settings.name = "Non-Color"
            except Exception: pass
            nt.links.new(tc.outputs["UV"], t_nm.inputs["Vector"])
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 0.85
            nt.links.new(t_nm.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            MV.add_bump(nt, n_str, bsdf, 0.24, 0.0010)

        MV.set_bsdf(bsdf, (
            (("Roughness",), 0.92 if is_cap else (0.50 if is_girl else 0.58)),
            (("Metallic",), 0.0),
            (("Anisotropic",), 0.0 if is_cap else (0.34 if is_girl else 0.20)),
            (("IOR",), 1.50),
            (("Specular IOR Level", "Specular"), 0.04 if is_cap else (0.18 if is_girl else 0.14)),
            (("Specular Tint",), (0.85, 0.55, 0.35, 1.0) if is_girl else (0.65, 0.50, 0.38, 1.0)),
            (("Coat Weight",), 0.0), (("Sheen Weight",), 0.14 if not is_cap else 0.0),
            (("Emission Strength",), 0.0),
        ))
        MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
        if len(o.data.materials) == 0:
            o.data.materials.append(mat)
        else:
            for si in range(len(o.data.materials)):
                o.data.materials[si] = mat


def mount_aaa_hair(
    blend_path: Path, col: Any, arm: Any, body_obj: Any, old_hair_obj: Any,
    head_bone_cands: tuple[str, ...], *, style: str = "girl_ponytail",
    width_mult: float = 1.02, top_loft_m: float = 0.008, y_nudge_m: float = 0.0,
) -> list[Any]:
    """Load AAA hair cards `.blend` PRESERVING parent `char_grp` transforms, align 1:1 to MakeHuman `old_hair_obj`, & bind to head bone."""
    is_girl = (style == "girl_ponytail")
    head_bn = next((b for b in head_bone_cands if b in arm.pose.bones), None)
    if not blend_path.is_file() or head_bn is None:
        return []

    # Measure exact reference skull cap from `old_hair_obj` (already fitted 1:1 to MakeHuman head!) BEFORE hiding it!
    ref_obj = old_hair_obj if (old_hair_obj is not None and old_hair_obj.type == "MESH" and len(old_hair_obj.data.vertices) > 32) else body_obj
    rvs = [v.co for v in ref_obj.data.vertices]
    r_max_z = max(p.z for p in rvs)
    r_crown = [p for p in rvs if p.z >= r_max_z - 0.135]
    sk_min_x, sk_max_x = min(p.x for p in r_crown), max(p.x for p in r_crown)
    sk_min_y, sk_max_y = min(p.y for p in r_crown), max(p.y for p in r_crown)
    sk_w = max(0.125, sk_max_x - sk_min_x)
    sk_cx, sk_cy = 0.5 * (sk_min_x + sk_max_x), 0.5 * (sk_min_y + sk_max_y)
    # Hide old MakeHuman hair completely so zero temple tiger-stripes or bald spots poke through!
    if old_hair_obj is not None:
        old_hair_obj.hide_render = old_hair_obj.hide_viewport = True

    with bpy.data.libraries.load(str(blend_path), link=False) as (df, dt):
        dt.objects = list(df.objects)
    # Link ALL imported objects (including parent empties like `char_grp`!) and update view_layer FIRST so matrix_world is 100% real!
    imported = [o for o in dt.objects if o is not None]
    for o in imported:
        if col not in o.users_collection:
            col.objects.link(o)
    bpy.context.view_layer.update()

    hair_meshes: list[Any] = []
    junk: list[Any] = []
    world_mats: dict[int, Matrix] = {}
    for o in imported:
        low = o.name.lower()
        if o.type == "MESH" and not low.startswith(("cs_", "wgt", "camera", "light")) and len(o.data.vertices) >= 16:
            world_mats[id(o)] = o.matrix_world.copy()
            hair_meshes.append(o)
        else:
            junk.append(o)

    for o in hair_meshes:
        m = world_mats[id(o)]
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
        o.data.transform(m)
        o.data.update()
    for o in junk:
        bpy.data.objects.remove(o, do_unlink=True)
    if not hair_meshes:
        return []

    all_pts = [v.co.copy() for o in hair_meshes for v in o.data.vertices]
    # Check if hair was authored Y-up (e.g. tallest extent is along Y rather than Z) -> rotate +90deg X automatically!
    dx0 = max(p.x for p in all_pts) - min(p.x for p in all_pts)
    dy0 = max(p.y for p in all_pts) - min(p.y for p in all_pts)
    dz0 = max(p.z for p in all_pts) - min(p.z for p in all_pts)
    print(f"[Hair] Raw {blend_path.name} dims=({dx0:.3f},{dy0:.3f},{dz0:.3f}) | ref_skull_w={sk_w:.3f}, topZ={r_max_z:.3f}", flush=True)

    # Auto-orient back/ponytail/nape toward +Y (MakeHuman faces -Y, back of head is +Y!)
    z_lo, z_hi = min(p.z for p in all_pts), max(p.z for p in all_pts)
    top_pts = [p for p in all_pts if p.z >= z_lo + 0.58 * (z_hi - z_lo)] or all_pts
    bot_pts = [p for p in all_pts if p.z <= z_lo + 0.38 * (z_hi - z_lo)] or all_pts
    tc = Vector((sum(p.x for p in top_pts) / len(top_pts), sum(p.y for p in top_pts) / len(top_pts), 0.0))
    bc = Vector((sum(p.x for p in bot_pts) / len(bot_pts), sum(p.y for p in bot_pts) / len(bot_pts), 0.0))
    back_v = bc - tc
    rot_z = 0.0
    if back_v.length > 0.01:
        ang = math.atan2(back_v.y, back_v.x)
        rot_z = round(((math.pi * 0.5) - ang) / (math.pi * 0.5)) * (math.pi * 0.5)
    if abs(rot_z) > 1e-4:
        rm = Euler((0.0, 0.0, rot_z), "XYZ").to_matrix().to_4x4()
        for o in hair_meshes:
            o.data.transform(rm)
        all_pts = [rm @ p for p in all_pts]
        top_pts = [rm @ p for p in top_pts]

    # Scale uniformly using FULL horizontal width across upper 55% of hair (accurate temple-to-temple width!)
    hw_x = max(0.08, max(p.x for p in top_pts) - min(p.x for p in top_pts))
    sc = (sk_w * width_mult) / hw_x
    h_cx = 0.5 * (min(p.x for p in top_pts) + max(p.x for p in top_pts))
    h_cy = 0.5 * (min(p.y for p in top_pts) + max(p.y for p in top_pts))
    h_top_z = max(p.z for p in all_pts)
    shift = Vector((sk_cx - h_cx * sc, sk_cy - h_cy * sc + y_nudge_m, (r_max_z + top_loft_m) - h_top_z * sc))
    xform = Matrix.Translation(shift) @ Matrix.Scale(sc, 4)

    for o in hair_meshes:
        o.data.transform(xform)
        o.data.update()
        o.parent = arm
        o.matrix_parent_inverse = body_obj.matrix_parent_inverse.copy()
        o.matrix_local = body_obj.matrix_local.copy()
        o.vertex_groups.clear()
        vg = o.vertex_groups.new(name=head_bn)
        vg.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
        for m in list(o.modifiers):
            if m.type == "ARMATURE":
                o.modifiers.remove(m)
        o.modifiers.new("Armature", "ARMATURE").object = arm

    _apply_clean_brown_hair_shader(hair_meshes, is_girl=is_girl)
    print(f"[Hair] Mounted {blend_path.name} ({len(hair_meshes)} meshes, sc={sc:.3f}, rotZ={math.degrees(rot_z):.0f}deg) -> `{head_bn}`", flush=True)
    return hair_meshes


def polish_makehuman_eyes(eye_obj: Any, *, sat: float = 1.16, val: float = 0.88, emit: float = 0.010) -> None:
    """Photoreal glossy wet-cornea eyes preserving MakeHuman `brown_eye.png` with natural ivory sclera."""
    eye_obj.visible_shadow = False
    for m in eye_obj.modifiers:
        if m.type == "MASK": m.show_render = m.show_viewport = False
    for slot in eye_obj.material_slots:
        if slot.material is None or not slot.material.use_nodes: continue
        mat = slot.material = slot.material.copy(); nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if bsdf is None: continue
        bc = bsdf.inputs["Base Color"]
        if bc.is_linked:
            src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.503, sat, val
            nt.links.new(src, hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
            if "Emission Color" in bsdf.inputs: nt.links.new(hsv.outputs["Color"], bsdf.inputs["Emission Color"])
        MV.set_bsdf(bsdf, ((("Roughness",), 0.06), (("Specular IOR Level", "Specular"), 0.45), (("IOR",), 1.38), (("Coat Weight",), 0.85), (("Coat Roughness",), 0.018), (("Coat IOR",), 1.40), (("Emission Strength",), emit)))
        if out is not None: MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)


def polish_soft_brows_lashes(obj: Any, *, is_girl: bool = True) -> None:
    """Natural soft chestnut eyebrows & delicate lashes."""
    obj.visible_shadow = False
    is_lash = "lash" in obj.name.lower()
    col = (0.010, 0.006, 0.004, 1.0) if is_lash else ((0.036, 0.019, 0.010, 1.0) if is_girl else (0.022, 0.014, 0.008, 1.0))
    for slot in obj.material_slots:
        if slot.material is None or not slot.material.use_nodes: continue
        mat = slot.material = slot.material.copy(); nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if bsdf is None: continue
        for lk in list(bsdf.inputs["Base Color"].links): nt.links.remove(lk)
        bsdf.inputs["Base Color"].default_value = col
        if "Alpha" in bsdf.inputs and bsdf.inputs["Alpha"].is_linked:
            a_src = bsdf.inputs["Alpha"].links[0].from_socket; nt.links.remove(bsdf.inputs["Alpha"].links[0])
            nt.links.new(MV.map_range(nt, a_src, 0.05, 0.56 if not is_lash else 0.44, 0.0, 1.0, "SMOOTHSTEP"), bsdf.inputs["Alpha"])
        MV.set_bsdf(bsdf, ((("Roughness",), 0.90), (("IOR",), 1.15), (("Specular IOR Level", "Specular"), 0.02), (("Coat Weight",), 0.0), (("Sheen Weight",), 0.0), (("Emission Strength",), 0.0), (("Metallic",), 0.0)))
        if out is not None: MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)


def polish_shooter_natural_hair(hair_obj: Any) -> None:
    """Inflate MakeHuman `short04` +4.8mm outside scalp (zero bald pink spots!) with matte-silky dark walnut strand shader."""
    if hair_obj is None or hair_obj.type != "MESH":
        return
    hair_obj.hide_render = hair_obj.hide_viewport = False
    hair_obj.visible_shadow = False
    for v in hair_obj.data.vertices:
        v.co = v.co + v.normal * 0.0048
    hair_obj.data.update()
    if not any(m.type == "SUBSURF" for m in hair_obj.modifiers):
        sub = hair_obj.modifiers.new("SmoothHair", "SUBSURF"); sub.levels = sub.render_levels = 1
        ai = next((i for i, m in enumerate(hair_obj.modifiers) if m.type == "ARMATURE"), 0)
        si = next((i for i, m in enumerate(hair_obj.modifiers) if m == sub), 0)
        if si > ai: hair_obj.modifiers.move(si, ai)
    for slot in hair_obj.material_slots:
        if slot.material is None or not slot.material.use_nodes:
            continue
        mat = slot.material = slot.material.copy(); nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if bsdf is None: continue
        if "Alpha" in bsdf.inputs and bsdf.inputs["Alpha"].is_linked:
            a_src = bsdf.inputs["Alpha"].links[0].from_socket; nt.links.remove(bsdf.inputs["Alpha"].links[0])
            nt.links.new(MV.map_range(nt, a_src, 0.04, 0.28, 0.0, 1.0, "SMOOTHSTEP"), bsdf.inputs["Alpha"])
        n_str = MV.noise(nt, MV.obj_vec(nt, None, (220.0, 220.0, 28.0)), 1.0, detail=7.0, rough=0.65).outputs["Fac"]
        bc = bsdf.inputs["Base Color"]
        for lk in list(bc.links): nt.links.remove(lk)
        col_h = MV.mix_n(nt, "RGBA", MV.map_range(nt, n_str, 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.016, 0.009, 0.005, 1.0), (0.056, 0.032, 0.017, 1.0))
        nt.links.new(col_h, bc)
        for lk in list(bsdf.inputs["Roughness"].links): nt.links.remove(lk)
        nt.links.new(MV.map_range(nt, n_str, 0.15, 0.85, 0.74, 0.88), bsdf.inputs["Roughness"])
        MV.add_bump(nt, n_str, bsdf, 0.36, 0.0016)
        MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Anisotropic",), 0.15), (("IOR",), 1.35), (("Specular IOR Level", "Specular"), 0.07), (("Coat Weight",), 0.0), (("Sheen Weight",), 0.04), (("Emission Strength",), 0.0)))
        if out is not None: MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)


def tailor_shooter_garment_fit(body_obj: Any, shirt: Any, jeans: Any) -> None:
    """Keep torso/arm mask active (zero shoulder poke), recess trapezius base inside raised shirt collar & seal waist cleanly."""
    if body_obj is not None:
        # Recess bottom trapezius fringe of DEF-neck_01 (z=1.40..1.47) slightly inward so shirt collar wraps cleanly outside neck!
        for v in body_obj.data.vertices:
            if 1.38 <= v.co.z <= 1.475:
                t_c = 1.0 - max(0.0, (v.co.z - 1.42) / 0.055)
                v.co = v.co - v.normal * (0.014 * min(1.0, t_c))
        body_obj.data.update()
        h_vgs = {g.index for g in body_obj.vertex_groups if any(k in g.name.lower() for k in ("hand", "finger", "thumb", "index", "middle", "ring", "pinky"))}
        h_idx = [v.index for v in body_obj.data.vertices if any(g.group in h_vgs and g.weight > 0.25 for g in v.groups)]
        if h_idx:
            mvg = body_obj.vertex_groups.new(name="HideGlovedHands"); mvg.add(h_idx, 1.0, "REPLACE")
            mm = body_obj.modifiers.new("MaskGlovedHands", "MASK"); mm.vertex_group, mm.invert_vertex_group = mvg.name, True
    if shirt is not None:
        sz_min, sz_max = min(v.co.z for v in shirt.data.vertices), max(v.co.z for v in shirt.data.vertices)
        for v in shirt.data.vertices:
            if v.co.z >= sz_max - 0.06:
                t_top = (v.co.z - (sz_max - 0.06)) / 0.06
                v.co.z += 0.018 * t_top; v.co = v.co + v.normal * (0.008 * t_top)
            elif v.co.z <= sz_min + 0.07:
                v.co = v.co + v.normal * (0.005 * (1.0 - (v.co.z - sz_min) / 0.07))
        shirt.data.update()
        if jeans is not None:
            hi_v = [v.index for v in jeans.data.vertices if v.co.z >= sz_min + 0.048]
            if hi_v:
                jvg = jeans.vertex_groups.new(name="HideWaistUnderShirt"); jvg.add(hi_v, 1.0, "REPLACE")
                jm = jeans.modifiers.new("MaskWaistUnderShirt", "MASK"); jm.vertex_group, jm.invert_vertex_group = jvg.name, True


