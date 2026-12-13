"""hero_hp_lookdev.py — 3D Eyebrows, Ultra-Matte Buzzcut (`IOR=1.01, R=0.96, Spec=0.04`), AgX Skin & Hair Audit (<= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import hollowpoint_contract as C
import hp_r14_polish as PL

_HAIR_KEYS = ("hair", "scalp", "buzz", "eyebrow", "eyelash", "afro", "wig", "brow")


def _clear_links(nt: Any, sock: Any) -> None:
    for lk in list(sock.links):
        nt.links.remove(lk)


def _set_bsdf_vals(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def purge_banana_hair_and_paint_buzzcut(meshes: list[Any], body_obj: Any) -> list[Any]:
    """Delete banana-peel/afro/hair meshes & paint soft feathered `ScalpBuzzMask` on cranium."""
    kept, removed_names = [], []
    for obj in list(meshes):
        if any(k in obj.name.lower() for k in ("afro", "hair", "dread", "wig")):
            removed_names.append(obj.name)
            mesh_data = obj.data if obj.type == "MESH" else None
            obj.hide_render = obj.hide_viewport = True
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh_data is not None and mesh_data.users == 0:
                bpy.data.meshes.remove(mesh_data)
            continue
        kept.append(obj)
    if body_obj is not None and body_obj.type == "MESH":
        me = body_obj.data
        attr = me.attributes.get("ScalpBuzzMask") or me.attributes.new(name="ScalpBuzzMask", type="FLOAT", domain="POINT")
        vals = [0.0] * len(me.vertices)
        for i, v in enumerate(me.vertices):
            x, y, z = v.co.x, v.co.y, v.co.z
            if z >= 1.620 and y >= -0.140:
                u_y = C.clamp((y + 0.118) / 0.148, 0.0, 1.0)
                z_line = 1.744 - 0.096 * u_y + 0.008 * ((abs(x) / 0.085) ** 2)
                vals[i] = C.smoothstep(z_line - 0.007, z_line + 0.007, z) * C.smoothstep(-0.132, -0.112, y)
        attr.data.foreach_set("value", vals)
        me.update()
    print(f"[Lookdev] Purged banana-peel hair meshes {removed_names}; painted crisp ScalpBuzzMask on cranium.", flush=True)
    return kept


def strip_head_from_underclothes_shrink(body_obj: Any) -> int:
    """Remove head/cranium/upper-neck (`Z>=1.56m`, `DEF-spine.005/006`) from `UnderClothes_Shrink` (0mm skull dent!)."""
    if body_obj is None or body_obj.type != "MESH":
        return 0
    vg = body_obj.vertex_groups.get("UnderClothes_Shrink")
    if vg is None:
        return 0
    removed = 0
    for v in body_obj.data.vertices:
        z = v.co.z
        if z < 1.480:
            continue
        try:
            w = vg.weight(v.index)
        except RuntimeError:
            continue
        if z >= 1.560:
            vg.remove([v.index])
            removed += 1
        elif w > 0.0:
            vg.add([v.index], w * (1.0 - C.smoothstep(1.480, 1.560, z)), "REPLACE")
    body_obj.data.update()
    print(f"[Lookdev] Purged {removed} head/neck verts (Z>=1.56m) from UnderClothes_Shrink (0mm cranium dent).", flush=True)
    return removed


def _build_ultra_matte_buzzcut_bsdf(nt: Any, name: str = "Buzzcut_BSDF", alpha_sock: Any = None) -> Any:
    """Ultra-matte espresso buzzcut Principled BSDF: R=0.96, Spec=0.04, IOR=1.01, DiffuseR=1.0, Coat/Metal/Sheen/SSS=0."""
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = bsdf.label = name
    tc, nc, nb = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    nc.inputs["Scale"].default_value, nc.inputs["Detail"].default_value, nc.inputs["Roughness"].default_value = 450.0, 10.0, 0.75
    nb.inputs["Scale"].default_value, nb.inputs["Detail"].default_value, nb.inputs["Roughness"].default_value = 500.0, 10.0, 0.75
    mx, bp = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
    mx.data_type, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", (0.007, 0.005, 0.0035, 1.0), (0.016, 0.011, 0.0080, 1.0)
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.35, 0.002
    for a, b in (
        (tc.outputs["Object"], nc.inputs["Vector"]), (tc.outputs["Object"], nb.inputs["Vector"]),
        (nc.outputs["Fac"], mx.inputs[0]), (mx.outputs[2], bsdf.inputs["Base Color"]),
        (nb.outputs["Fac"], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"]),
    ):
        nt.links.new(a, b)
    _set_bsdf_vals(bsdf, (
        ("Roughness", 0.96), ("Diffuse Roughness", 1.0), ("IOR", 1.01),
        ("Specular IOR Level", 0.04), ("Specular Tint", (0.010, 0.007, 0.005, 1.0)),
        ("Coat Weight", 0.0), ("Metallic", 0.0), ("Sheen Weight", 0.0), ("Subsurface Weight", 0.0),
    ))
    if alpha_sock is not None and "Alpha" in bsdf.inputs:
        nt.links.new(alpha_sock, bsdf.inputs["Alpha"])
    return bsdf


def _build_eyebrow_mat() -> Any:
    """Ultra-matte dark espresso sculpted 3D eyebrow hair PBR (R=0.96, Spec=0.04, IOR=1.01, Coat/Sheen/Metal=0)."""
    mat = bpy.data.materials.new("Mat_Actor_Eyebrows_3D")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(_build_ultra_matte_buzzcut_bsdf(nt, name="Buzzcut_BSDF").outputs["BSDF"], out.inputs["Surface"])
    return mat


def _loft_brow_arch(bm: Any, spine_pts: list[Vector], side_sign: float) -> None:
    """Loft a fitted, flush curved masculine 3D eyebrow arch tapering smoothly at medial & lateral ends."""
    n_p, n_c, rings = len(spine_pts), 10, []
    for i, p in enumerate(spine_pts):
        u = i / float(max(1, n_p - 1))
        taper = (max(0.0, math.sin(math.pi * (0.08 + 0.88 * u))) ** 0.72) * (1.0 - 0.42 * (u ** 1.8))
        h_r, d_r = max(0.00045, 0.0036 * taper), max(0.00035, 0.0011 * taper)
        yaw = side_sign * (0.14 + 0.56 * (u ** 1.25))
        fwd_dir, up_dir = Vector((math.sin(yaw), 0.0, math.cos(yaw))).normalized(), Vector((0.0, 1.0, 0.0))
        rings.append([bm.verts.new(p + fwd_dir * (d_r * math.cos(2.0 * math.pi * k / n_c)) + up_dir * (h_r * math.sin(2.0 * math.pi * k / n_c))) for k in range(n_c)])
    for i in range(n_p - 1):
        for k in range(n_c):
            kn = (k + 1) % n_c
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])).smooth = True
    for pt, ring, flip in ((spine_pts[0], rings[0], True), (spine_pts[-1], rings[-1], False)):
        pole = bm.verts.new(pt)
        for k in range(n_c):
            kn = (k + 1) % n_c
            bm.faces.new((pole, ring[kn], ring[k]) if flip else (ring[k], ring[kn], pole)).smooth = True


def _sample_human_brow_surface_z(brow_pts: list[Vector], x_q: float, y_q: float) -> float:
    near = [p for p in brow_pts if abs(p.x - x_q) <= 0.0075 and abs(p.y - y_q) <= 0.0075] or sorted(brow_pts, key=lambda p: (p.x - x_q) ** 2 + (p.y - y_q) ** 2)[:6]
    if not near:
        return 0.111 - 0.015 * ((abs(x_q) / 0.055) ** 2)
    top_z = sorted((p.z for p in near), reverse=True)[:max(1, min(3, len(near)))]
    return sum(top_z) / float(len(top_z))


def build_sculpted_eyebrows(arm: Any, col: Any, meshes: list[Any]) -> list[Any]:
    """Build TWO distinct curved, tapered 3D eyebrows (`Actor_Eyebrow_L` & `Actor_Eyebrow_R`) flush on `Human` brow ridges."""
    pb = arm.pose.bones.get("DEF-spine.006")
    if pb is None:
        return []
    for o in meshes:
        if "eyebrow" in o.name.lower():
            o.hide_render = o.hide_viewport = True
    human = next((o for o in meshes if o.name.lower() == "human"), None)
    deps, bone_inv, brow_pts = bpy.context.evaluated_depsgraph_get(), (arm.matrix_world @ pb.matrix).inverted(), []
    if human is not None and human.type == "MESH":
        eo = human.evaluated_get(deps)
        me, mw = eo.to_mesh(), eo.matrix_world
        for v in me.vertices:
            bp = bone_inv @ (mw @ v.co)
            if 0.036 <= bp.y <= 0.074 and bp.z >= 0.055 and abs(bp.x) <= 0.072:
                brow_pts.append(bp)
        eo.to_mesh_clear()
    mat_eb, tail_off, created = _build_eyebrow_mat(), Vector((0.0, pb.bone.length, 0.0)), []
    for side_sign, tag in ((1.0, "L"), (-1.0, "R")):
        bm, spine = bmesh.new(), []
        for i in range(11):
            u = i / 10.0
            x = side_sign * C.lerp(0.0140, 0.0505, u)
            y = 0.0468 + 0.0034 * math.sin(math.pi * (u ** 0.78)) - 0.0018 * (u ** 2.0)
            spine.append(Vector((x, y, _sample_human_brow_surface_z(brow_pts, x, y) + 0.00012)) - tail_off)
        _loft_brow_arch(bm, spine, side_sign)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
        mesh = bpy.data.meshes.new(f"Actor_Eyebrow_{tag}_Mesh")
        mesh.materials.append(mat_eb); bm.to_mesh(mesh); bm.free(); mesh.update()
        eb_obj = bpy.data.objects.new(f"Actor_Eyebrow_{tag}", mesh)
        eb_obj.parent, eb_obj.parent_type, eb_obj.parent_bone = arm, "BONE", "DEF-spine.006"
        eb_obj.matrix_parent_inverse, eb_obj.visible_shadow = Matrix.Identity(4), False
        col.objects.link(eb_obj)
        sub = eb_obj.modifiers.new("BrowSmooth", "SUBSURF")
        sub.levels = sub.render_levels = 1
        created.append(eb_obj)
    print(f"[Lookdev] Built 2 fitted 3D eyebrows ({[o.name for o in created]}) flush on Human supraorbital ridges.", flush=True)
    return created


def _wire_skin_and_scalp_buzzcut(nt: Any, bsdf: Any) -> None:
    """Wire matte AgX skin BSDF + isolated ultra-matte `Buzzcut_BSDF` (`IOR=1.01, R=0.96, Spec=0.04`) via MixShader."""
    for k in ("Roughness", "Specular IOR Level", "Specular Tint", "Coat Weight", "Sheen Weight", "Metallic", "Subsurface Weight", "Normal"):
        if k in bsdf.inputs:
            _clear_links(nt, bsdf.inputs[k])
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket; _clear_links(nt, bc)
        gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
        gam.inputs["Gamma"].default_value = 1.12
        hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.498, 1.04, 0.78
        nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
    else:
        bc.default_value = (0.16, 0.085, 0.050, 1.0)
    tc, pn = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise")
    pn.inputs["Scale"].default_value, pn.inputs["Detail"].default_value, pn.inputs["Roughness"].default_value = 90.0, 8.0, 0.68
    nt.links.new(tc.outputs["Object"], pn.inputs["Vector"])
    pore_h = PL.build_skin_pore_height(nt, tc.outputs["Object"])  # R14: Voronoi/Noise ~450 pores -> Bump 0.0003
    r_skin, bp_skin = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeBump")
    r_skin.clamp, r_skin.inputs["From Min"].default_value, r_skin.inputs["From Max"].default_value = True, 0.25, 0.78
    r_skin.inputs["To Min"].default_value, r_skin.inputs["To Max"].default_value = 0.38, 0.52
    bp_skin.inputs["Strength"].default_value, bp_skin.inputs["Distance"].default_value = 0.85, 0.0003
    for a, b in ((pn.outputs["Fac"], r_skin.inputs["Value"]), (r_skin.outputs["Result"], bsdf.inputs["Roughness"]), (pore_h, bp_skin.inputs["Height"]), (bp_skin.outputs["Normal"], bsdf.inputs["Normal"])):
        nt.links.new(a, b)
    _set_bsdf_vals(bsdf, (("Specular IOR Level", 0.28), ("Coat Weight", 0.0), ("Sheen Weight", 0.0), ("Metallic", 0.0), ("Subsurface Weight", 0.31), ("Subsurface Scale", 0.006), ("Subsurface Radius", (1.0, 0.35, 0.20))))
    if hasattr(bsdf, "subsurface_method"):
        try:
            bsdf.subsurface_method = "RANDOM_WALK_SKIN"
        except Exception:
            pass
    # Feathered hairline mask driving MixShader between Skin BSDF and dedicated ultra-matte Buzzcut_BSDF (IOR=1.01!)
    attr, bn_m = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeTexNoise")
    attr.attribute_name = "ScalpBuzzMask"
    bn_m.inputs["Scale"].default_value, bn_m.inputs["Detail"].default_value, bn_m.inputs["Roughness"].default_value = 450.0, 8.0, 0.75
    m_sub, m_mul, m_add = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
    m_sub.operation, m_sub.inputs[1].default_value = "SUBTRACT", 0.50
    m_mul.operation, m_mul.inputs[1].default_value = "MULTIPLY", 0.14
    m_add.operation, m_add.use_clamp = "ADD", True
    mr_mask = nt.nodes.new("ShaderNodeMapRange")
    mr_mask.interpolation_type, mr_mask.clamp, mr_mask.inputs["From Min"].default_value, mr_mask.inputs["From Max"].default_value = "SMOOTHSTEP", True, 0.20, 0.80
    for a, b in (
        (tc.outputs["Object"], bn_m.inputs["Vector"]), (bn_m.outputs["Fac"], m_sub.inputs[0]),
        (m_sub.outputs["Value"], m_mul.inputs[0]), (attr.outputs["Fac"], m_add.inputs[0]),
        (m_mul.outputs["Value"], m_add.inputs[1]), (m_add.outputs["Value"], mr_mask.inputs["Value"]),
    ):
        nt.links.new(a, b)
    alpha_src = bsdf.inputs["Alpha"].links[0].from_socket if bsdf.inputs["Alpha"].is_linked else None
    buzz_bsdf = _build_ultra_matte_buzzcut_bsdf(nt, name="Buzzcut_BSDF", alpha_sock=alpha_src)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is not None:
        _clear_links(nt, out.inputs["Surface"])
        mx_sh = nt.nodes.new("ShaderNodeMixShader"); mx_sh.name = "ScalpBuzzShaderMix"
        for a, b in ((mr_mask.outputs["Result"], mx_sh.inputs["Fac"]), (bsdf.outputs["BSDF"], mx_sh.inputs[1]), (buzz_bsdf.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"])):
            nt.links.new(a, b)


def _force_matte_hair_slot(mat: Any) -> None:
    """Force-rebuild any hair/scalp/buzz/eyebrow/eyelash node tree with ultra-matte Buzzcut_BSDF (preserving Alpha image)."""
    mat.use_nodes = True
    nt, alpha_img = mat.node_tree, None
    for nd in nt.nodes:
        if nd.type == "TEX_IMAGE" and nd.image is not None:
            if any(lk.to_socket.name == "Alpha" for lk in nd.outputs["Alpha"].links) or alpha_img is None:
                alpha_img = nd.image
    nt.nodes.clear()
    out, alpha_sock = nt.nodes.new("ShaderNodeOutputMaterial"), None
    if alpha_img is not None:
        ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = alpha_img; alpha_sock = ti.outputs["Alpha"]
    nt.links.new(_build_ultra_matte_buzzcut_bsdf(nt, name="Buzzcut_BSDF", alpha_sock=alpha_sock).outputs["BSDF"], out.inputs["Surface"])


def grade_character_materials(meshes: list[Any]) -> None:
    """Assign distinct photoreal garment PBRs + ultra-matte espresso scalp/hair/brows (IOR=1.01, R=0.96, Spec=0.04)."""
    import hero_hp_garments as HGARM
    HGARM.assign_distinct_garment_materials(next((o for o in meshes if "suit" in o.name.lower()), None), next((o for o in meshes if "shoe" in o.name.lower()), None))
    rebuilt_slots: list[str] = []
    for obj in meshes:
        low = obj.name.lower()
        if any(k in low for k in ("default simple", "eye", "eyelash")):
            obj.visible_shadow = False
        if any(k in low for k in ("suit", "jacket", "shirt", "shoe")):
            continue
        for idx, slot in enumerate(obj.material_slots):
            mat = slot.material
            if not mat or not mat.use_nodes or not mat.node_tree:
                continue
            nt, mlow = mat.node_tree, mat.name.lower()
            if "tiny sclera" in mlow or "tiny iris" in mlow:
                grp = next((n for n in nt.nodes if n.type == "GROUP"), None)
                if grp is not None:
                    vals = (("Sclera", (0.94, 0.91, 0.88, 1.0)), ("Specular", 0.72), ("Roughness (Cornea)", 0.0), ("Opacity", 0.35)) if "sclera" in mlow else (("Colour", (0.045, 0.020, 0.008, 1.0)), ("Bottom glow", 0.75), ("Top shadow", 0.18), ("Contrast", 1.2))
                    for k, v in vals:
                        if k in grp.inputs:
                            grp.inputs[k].default_value = v
                continue
            if "body" in mlow or low == "human":
                bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if bsdf is not None:
                    _wire_skin_and_scalp_buzzcut(nt, bsdf)
                    rebuilt_slots.append(f"{obj.name}[{idx}]:{mat.name}(Buzzcut_BSDF)")
            elif any(k in low or k in mlow for k in _HAIR_KEYS):
                _force_matte_hair_slot(mat)
                rebuilt_slots.append(f"{obj.name}[{idx}]:{mat.name}")
    print(f"[Lookdev] Rebuilt {len(rebuilt_slots)} hair/scalp/brow slots: " + ", ".join(rebuilt_slots), flush=True)


def audit_hair_scalp_materials(meshes: list[Any]) -> None:
    """Audit ALL hair/scalp/buzz/brow/lash slots: R>=0.95, Spec<=0.05, Coat=0, Metal=0, Sheen=0, HairBSDF=0, HeadShrink=0."""
    rows, hair_bsdf_count = [], 0
    for obj in meshes:
        if obj is None or obj.type != "MESH":
            continue
        low = obj.name.lower()
        if low == "human":
            vg = obj.vertex_groups.get("UnderClothes_Shrink")
            if vg is not None:
                bad_v = sum(1 for v in obj.data.vertices if v.co.z >= 1.560 and any(g.group == vg.index and g.weight > 0.001 for g in v.groups))
                assert bad_v == 0, f"Human has {bad_v} head/neck verts (Z>=1.56) still in UnderClothes_Shrink!"
        for idx, slot in enumerate(obj.material_slots):
            mat = slot.material
            if mat is None or not mat.node_tree:
                continue
            nt, mlow = mat.node_tree, mat.name.lower()
            hair_bsdf_count += sum(1 for n in nt.nodes if n.type in ("BSDF_HAIR_PRINCIPLED", "BSDF_HAIR"))
            if not (low == "human" or any(k in low or k in mlow for k in _HAIR_KEYS)):
                continue
            bsdf = nt.nodes.get("Buzzcut_BSDF") or next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            assert bsdf is not None, f"Hair/scalp slot {obj.name}[{idx}]={mat.name} missing Principled BSDF!"
            for k in ("Roughness", "Specular IOR Level", "Coat Weight", "Sheen Weight", "Metallic", "Subsurface Weight"):
                assert not bsdf.inputs[k].is_linked, f"Unexpected link on {mat.name}.{bsdf.name}.{k}!"
            rough, spec, ior = float(bsdf.inputs["Roughness"].default_value), float(bsdf.inputs["Specular IOR Level"].default_value), float(bsdf.inputs["IOR"].default_value)
            coat, met, sheen, sss = (float(bsdf.inputs[k].default_value) for k in ("Coat Weight", "Metallic", "Sheen Weight", "Subsurface Weight"))
            assert rough >= 0.95 and spec <= 0.05 and ior <= 1.05 and coat == 0.0 and met == 0.0 and sheen == 0.0 and sss == 0.0, f"Glossy leak {obj.name}[{idx}]={mat.name}: R={rough:.2f} S={spec:.2f} IOR={ior:.2f} C={coat:.2f} M={met:.2f} Sh={sheen:.2f} SSS={sss:.2f}"
            rows.append(f"{obj.name}[{idx}]:{mat.name}(R={rough:.2f},S={spec:.2f},IOR={ior:.2f},C={coat:.1f},M={met:.1f},Sh={sheen:.1f},SSS={sss:.1f})")
    assert hair_bsdf_count == 0, f"Found {hair_bsdf_count} Principled Hair BSDF nodes on actor!"
    assert rows, "No hair/scalp/eyebrow slots audited!"
    print(f"  [HAIR R13 PASS] PrincipledHairBSDF=0 | HeadShrinkVerts=0 | Audited {len(rows)} slots: " + " | ".join(rows), flush=True)
