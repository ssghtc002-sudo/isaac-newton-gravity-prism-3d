"""p19_r4_props.py — S3-19 QA-R4 Props, Wardrobe & PBR Polish: Mushroom Flare, Shirt Hem/Belt/Elbows, Hairline Granite Cracks & Box Steel (<=220L)."""
from __future__ import annotations
import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import cc0_assets, p19_r3_polish as R3P, p19_vault_env as VENV, studio_animation as SA  # noqa: E402


def enhance_bullet_mushroom_flare(gun: dict[str, Any]) -> dict[str, float]:
    """Dramatically flare 9mm copper jacket Mushroom shape key (r_max ~ 7.5mm) for crisp unveiled X-ray silhouette."""
    bul = gun.get("bullet") if isinstance(gun, dict) else bpy.data.objects.get("Hero_P19_Bullet")
    if bul is None or not getattr(bul.data, "shape_keys", None): return {"r_max_mm": 0.0}
    kb0, kbm = bul.data.shape_keys.key_blocks.get("Basis"), bul.data.shape_keys.key_blocks.get("Mushroom")
    if kb0 is None or kbm is None: return {"r_max_mm": 0.0}
    r_mx = 0.0
    for vb, vm in zip(kb0.data, kbm.data):
        x, y, z = float(vb.co.x), float(vb.co.y), float(vb.co.z); r = math.hypot(x, z)
        if y > -0.0095 and r > 1e-5:
            u = max(0.0, min(1.0, (y + 0.0095) / 0.0095)); ang = math.atan2(z, x)
            flute = 1.0 + 0.075 * math.cos(5.0 * ang + 0.35) * (u ** 1.1)
            r_new = (r * (1.0 + 0.40 * (u ** 1.1)) + 0.00205 * (math.sin(math.pi * min(1.0, u * 1.05)) ** 0.72)) * flute
            sc = r_new / r
            y_new = y - 0.0040 * (u ** 1.35) - 0.0014 * max(0.0, u - 0.45) * (r / 0.00453)
            vm.co = Vector((x * sc, y_new, z * sc))
            r_mx = max(r_mx, math.hypot(vm.co.x, vm.co.z))
    bul.data.update()
    return {"r_max_mm": round(r_mx * 1000.0, 2)}


def fix_shirt_hem_belt_contrast_and_elbows(scene: Any, col: Any, hero: dict[str, Any], C: Any) -> dict[str, Any]:
    """Strip hidden Basis V-dip shape key, level horizontal shirt hem above visible 3D brass-buckle belt, lift navy contrast & smooth elbows."""
    _ = scene
    parts, rig = hero.get("parts") or {}, hero.get("rig"); shirt, jeans = parts.get("shirt"), parts.get("jeans")
    z_hem, z_belt = 1.004, 0.954
    if shirt is not None and shirt.type == "MESH":
        if shirt.data.shape_keys:
            shirt.data.shape_keys.animation_data_clear()
            for kb in list(shirt.data.shape_keys.key_blocks)[::-1]: shirt.shape_key_remove(kb)
        me = shirt.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
        torso_m = np.abs(co[:, 0]) < 0.21
        low_m = torso_m & (co[:, 2] < z_hem + 0.065)
        if np.any(low_m):
            z_cur = co[low_m, 2]; t_h = np.clip((z_hem + 0.065 - z_cur) / 0.14, 0.0, 1.0)
            co[low_m, 2] = np.maximum(z_cur, z_hem + 0.002 * (1.0 - t_h))
            rad_xy = np.hypot(co[low_m, 0], co[low_m, 1] - 0.01) + 1e-6
            ease = 0.0055 * np.clip((z_hem + 0.060 - co[low_m, 2]) / 0.060, 0.0, 1.0)
            co[low_m, 0] += (co[low_m, 0] / rad_xy) * ease; co[low_m, 1] += ((co[low_m, 1] - 0.01) / rad_xy) * ease
        me.vertices.foreach_set("co", co.reshape(-1)); me.update()
        # Strip thigh/pelvis weight pull from lower torso hem (z < 1.055) so bending knees NEVER pull a V-dip!
        leg_gids = {g.index for g in shirt.vertex_groups if any(t in g.name.lower() for t in ("upperleg", "thigh", "pelvis"))}
        sp5 = shirt.vertex_groups.get("spine05") or shirt.vertex_groups.get("spine04")
        if sp5 is not None and leg_gids:
            for vi in np.flatnonzero(torso_m & (co[:, 2] < 1.055)):
                v = me.vertices[int(vi)]; moved_w = 0.0
                for g in list(v.groups):
                    if g.group in leg_gids and g.weight > 1e-4: moved_w += g.weight; shirt.vertex_groups[g.group].remove([int(vi)])
                if moved_w > 1e-4: sp5.add([int(vi)], moved_w, "ADD")
        # Smooth elbow sleeve weight transition along exact rest-pose lowerarm bone axis + CorrectiveSmooth
        for s, sgn in (("L", 1.0), ("R", -1.0)):
            b_el = rig.data.bones.get(f"lowerarm01.{s}") if (rig and rig.type == "ARMATURE") else None
            vg_u, vg_l = shirt.vertex_groups.get(f"upperarm02.{s}"), shirt.vertex_groups.get(f"lowerarm01.{s}")
            if b_el is None or vg_u is None or vg_l is None: continue
            p_el = np.array(b_el.head_local, np.float32)
            ax = np.array((b_el.tail_local - b_el.head_local).normalized(), np.float32)
            d_el = np.linalg.norm(co - p_el, axis=1)
            for vi in np.flatnonzero((co[:, 0] * sgn > 0.20) & (d_el < 0.062)):
                v = me.vertices[int(vi)]
                wu = next((g.weight for g in v.groups if g.group == vg_u.index), 0.0)
                wl = next((g.weight for g in v.groups if g.group == vg_l.index), 0.0)
                if wu + wl > 0.15:
                    proj = float(np.dot(co[vi] - p_el, ax))
                    t_e = max(0.0, min(1.0, (proj + 0.050) / 0.100)); t_s = t_e * t_e * (3.0 - 2.0 * t_e)
                    tot = wu + wl; vg_u.add([int(vi)], tot * (1.0 - t_s), "REPLACE"); vg_l.add([int(vi)], tot * t_s, "REPLACE")
        cs = shirt.modifiers.get("V5_CorrectiveSmooth") or shirt.modifiers.new("V5_CorrectiveSmooth", "CORRECTIVE_SMOOTH")
        cs.smooth_type, cs.factor, cs.iterations, cs.use_only_smooth = "LENGTH_WEIGHTED", 0.62, 10, True
        # Lift actual MIX(MULTIPLY) tint on slate-navy shirt vs dark charcoal trousers!
        if shirt.data.materials and (sm := shirt.data.materials[0]) and sm.use_nodes:
            for nd in sm.node_tree.nodes:
                if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and getattr(nd, "blend_type", "") == "MULTIPLY" and nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
                    nd.inputs[7].default_value = (0.026, 0.058, 0.115, 1.0)
                elif nd.type == "HUE_SAT" and nd.inputs["Color"].is_linked: nd.inputs["Saturation"].default_value, nd.inputs["Value"].default_value = 0.92, 1.42
    if jeans is not None and jeans.data and jeans.data.materials and (jm := jeans.data.materials[0]) and jm.use_nodes:
        for nd in jm.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and getattr(nd, "blend_type", "") == "MULTIPLY" and nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
                nd.inputs[7].default_value = (0.012, 0.013, 0.016, 1.0)
    # Rebuild 3D espresso leather belt + warm brushed-brass buckle at z_belt=0.960 (clearly visible right below z_hem=0.980!)
    belt = R3P._build_tailored_hero_belt(hero, col, z_belt, C)
    if belt is not None and len(belt.data.materials) >= 2:
        m_br = bpy.data.materials.get("Mat_P19_BeltBrass") or bpy.data.materials.new("Mat_P19_BeltBrass")
        m_br.use_nodes = True; nt = m_br.node_tree; nt.nodes.clear()
        o_b, bs_b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        bs_b.inputs["Base Color"].default_value, bs_b.inputs["Metallic"].default_value, bs_b.inputs["Roughness"].default_value = (0.86, 0.64, 0.22, 1.0), 1.0, 0.22
        if "Anisotropic" in bs_b.inputs: bs_b.inputs["Anisotropic"].default_value = 0.0
        nt.links.new(bs_b.outputs["BSDF"], o_b.inputs["Surface"]); belt.data.materials[1] = m_br
    return {"z_hem": z_hem, "z_belt": z_belt, "belt": belt.name if belt else None}


def rebuild_recessed_granite_cracks_under_bar(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Center recessed hairline granite cracks + specular beveled stone chip edges directly UNDERNEATH settled 12.4kg gold bar."""
    tf, drop_bar = int(C.TOTAL_FRAMES), bpy.data.objects.get("V4_P19_DroppedGoldBar")
    f_hit, rx, ry = int(getattr(C, "BAR_FLOOR_HIT_FRAME", 1309)), -0.198, 0.222
    if drop_bar is not None and drop_bar.type == "MESH":
        sv = [(o, o.hide_viewport) for o in bpy.data.objects if o != drop_bar and o.type in ("MESH", "CURVES", "VOLUME", "ARMATURE") and not o.hide_viewport]
        try:
            [setattr(o, "hide_viewport", True) for o, _ in sv]
            for fr in range(1296, 1326):
                scene.frame_set(fr); bpy.context.view_layer.update(); ev = drop_bar.evaluated_get(bpy.context.evaluated_depsgraph_get())
                me = ev.to_mesh(); pts = [ev.matrix_world @ v.co for v in me.vertices]; ev.to_mesh_clear()
                if pts and min(p.z for p in pts) <= 0.014: f_hit = fr; break
            scene.frame_set(1335); bpy.context.view_layer.update(); ev = drop_bar.evaluated_get(bpy.context.evaluated_depsgraph_get())
            me = ev.to_mesh(); pts = [ev.matrix_world @ v.co for v in me.vertices]; ev.to_mesh_clear()
            if pts: rx, ry = sum(p.x for p in pts) / len(pts), sum(p.y for p in pts) / len(pts)
        finally:
            [setattr(o, "hide_viewport", hv) for o, hv in sv]
    if (old := bpy.data.objects.get("V5_P19_FloorImpactCracks")) is not None: bpy.data.objects.remove(old, do_unlink=True)
    bm, rng = bmesh.new(), random.Random(19124)
    def _vcrack(pts: list[tuple[float, float]], wc0: float, wb0: float) -> None:
        rows = []
        for idx, (x, y) in enumerate(pts):
            u = idx / float(max(1, len(pts) - 1)); sc = (1.0 - 0.82 * (u ** 1.15))
            hwc, hwb = 0.5 * wc0 * sc, (0.5 * wc0 + wb0) * sc
            p0, p1 = pts[max(0, idx - 1)], pts[min(len(pts) - 1, idx + 1)]
            tx, ty = p1[0] - p0[0], p1[1] - p0[1]; ln = max(1e-6, math.hypot(tx, ty)); nx, ny = -ty / ln, tx / ln
            rows.append((bm.verts.new((x - nx * hwb, y - ny * hwb, 0.00025)), bm.verts.new((x - nx * hwc, y - ny * hwc, 0.00105 * sc + 0.0002)),
                         bm.verts.new((x + nx * hwc, y + ny * hwc, 0.00105 * sc + 0.0002)), bm.verts.new((x + nx * hwb, y + ny * hwb, 0.00025))))
        for i in range(len(rows) - 1):
            for k, mi in ((0, 1), (1, 0), (2, 1)):
                f = bm.faces.new((rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k])); f.material_index, f.smooth = mi, False
    for k, (ang_d, ln_m) in enumerate(((12.0, 0.175), (68.0, 0.145), (126.0, 0.165), (195.0, 0.135), (248.0, 0.160), (308.0, 0.185), (344.0, 0.125))):
        ang = math.radians(ang_d); px, py = rx + 0.015 * math.cos(ang), ry + 0.015 * math.sin(ang); pts = [(px, py)]
        for s in range(1, 8):
            a_s = ang + rng.uniform(-0.28, 0.28); ds = (ln_m / 7.0) * rng.uniform(0.78, 1.22)
            px += ds * math.cos(a_s); py += ds * math.sin(a_s); pts.append((px, py))
        _vcrack(pts, 0.0013, 0.0018)
        if k in (0, 2, 4, 5):
            bx, by = pts[3]; ba = ang + (0.62 if k % 2 == 0 else -0.58); bpts = [(bx, by)]
            for s in range(1, 5): bx += 0.022 * math.cos(ba + rng.uniform(-0.25, 0.25)); by += 0.022 * math.sin(ba + rng.uniform(-0.25, 0.25)); bpts.append((bx, by))
            _vcrack(bpts, 0.0008, 0.0012)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    def _mk_s(nm: str, col_v: tuple[float, ...], rgh: float, sp: float, dr: float) -> Any:
        m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        o, b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = col_v, rgh, 0.0
        for k, v in (("Specular IOR Level", sp), ("Diffuse Roughness", dr)):
            if k in b.inputs: b.inputs[k].default_value = v
        nt.links.new(b.outputs["BSDF"], o.inputs["Surface"]); return m
    m_core = _mk_s("Mat_P19_FloorCrackFissure", (0.012, 0.014, 0.018, 1.0), 0.86, 0.08, 0.78)
    m_chip = _mk_s("Mat_P19_FloorCrackChip", (0.14, 0.155, 0.18, 1.0), 0.30, 0.58, 0.55)
    me = bpy.data.meshes.new("Mesh_V5_P19_FloorImpactCracks"); me.materials.append(m_core); me.materials.append(m_chip)
    bm.to_mesh(me); bm.free(); me.update()
    cr_ob = bpy.data.objects.new("V5_P19_FloorImpactCracks", me); cr_ob.visible_shadow = False; col.objects.link(cr_ob)
    SA.keyframe_visibility(cr_ob, [(f_hit, tf)], total_frames=tf)
    if (dust := bpy.data.objects.get("V4_P19_FloorSlamDustSmoke") or bpy.data.objects.get("V4_P19_FloorSlamDust")) is not None: dust.location = Vector((rx, ry, 0.045))
    return {"f_hit": f_hit, "bar_rest_xy": (round(rx, 3), round(ry, 3))}


def unify_steel_bar_box_pbr(bar: dict[str, Any]) -> dict[str, Any]:
    """Unify front & side faces of P19_Steel_Ref_Block with box-projected 2K brushed steel PBR (zero vertical seam/blotch!)."""
    sref, mat = bar.get("steel_ref") or bpy.data.objects.get("P19_Steel_Ref_Block"), bpy.data.materials.get("P19_MildSteel_Ref")
    if sref is None or mat is None: return {"steel_unified": False}
    maps = VENV.resolve_pbr_maps(("Metal032", "Metal049A", "Metal038"), source="acg", res="2K-JPG", drop_metallic=True) or VENV.resolve_pbr_maps(("metal_plate_02",), source="ph", res="2k", drop_metallic=True)
    if maps:
        tmp = cc0_assets.build_pbr_material("_tmp_steel_box", maps, scale=2.4, box_projection=True, box_blend=0.25, normal_strength=0.28, roughness_mult=0.88, tint_rgba=(0.66, 0.70, 0.76, 1.0), coord_object=sref)
        if tmp and tmp.use_nodes and (bs := next((n for n in tmp.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)):
            bs.inputs["Metallic"].default_value = 1.0
            for k, v in (("Anisotropic", 0.0), ("Specular IOR Level", 0.54), ("Coat Weight", 0.0)):
                if k in bs.inputs: bs.inputs[k].default_value = v
            if not bs.inputs["Roughness"].is_linked: bs.inputs["Roughness"].default_value = 0.26
        sref.data.materials[0] = tmp; tmp.name = "P19_MildSteel_Ref_Box"
        return {"steel_unified": True, "mode": "2k_box_pbr"}
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, n1, n2, mx, mc, mr, bmp = (n(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeBump"))
    tc.object = sref; n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 120.0, 6.0, 32.0, 4.0
    mx.data_type, mx.inputs[0].default_value, mc.data_type, mc.inputs[6].default_value, mc.inputs[7].default_value = "FLOAT", 0.35, "RGBA", (0.44, 0.47, 0.52, 1.0), (0.54, 0.57, 0.62, 1.0)
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.25, 0.75, 0.22, 0.32
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.045, 0.00018
    for a, b in ((tc.outputs["Object"], n1.inputs["Vector"]), (tc.outputs["Object"], n2.inputs["Vector"]), (n1.outputs["Fac"], mx.inputs[2]), (n2.outputs["Fac"], mx.inputs[3]), (mx.outputs[0], mc.inputs[0]), (mc.outputs[2], bs.inputs["Base Color"]), (mx.outputs[0], mr.inputs["Value"]), (mr.outputs["Result"], bs.inputs["Roughness"]), (mx.outputs[0], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(a, b)
    bs.inputs["Metallic"].default_value, bs.inputs["Anisotropic"].default_value, bs.inputs["Coat Weight"].default_value = 1.0, 0.0, 0.0
    return {"steel_unified": True, "mode": "iso_procedural"}
