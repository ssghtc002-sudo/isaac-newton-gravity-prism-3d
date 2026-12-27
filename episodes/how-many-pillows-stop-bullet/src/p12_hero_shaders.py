"""p12_hero_shaders.py — S3-12 V5 Hero Look-Dev Delegate: Hybrid Collar/Waist Fit + studio_v5_character Master (<= 348L)."""
from __future__ import annotations
from collections import deque
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_rig_ik as rig_ik, studio_v5_character as V5CHAR  # noqa: E402

_INDIGO_STITCH = (0.030, 0.036, 0.048)
_ss_f = lambda e0, e1, x: (t := max(0.0, min(1.0, (x - e0) / max(1e-8, e1 - e0)))) * t * (3.0 - 2.0 * t)


def _set_in(nd: Any, nm: str, val: Any) -> None:
    if (s := nd.inputs.get(nm) or next((i for i in nd.inputs if i.name == nm), None)) is not None and not s.is_linked:
        s.default_value = val


def apply_hybrid_collar_and_wardrobe_geo(
    body: Any, shirt: Any, undershirt: Any, jeans: Any, jeans_stitch: Any, rig: Any = None,
) -> dict[str, int]:
    """Clear rear-neck shirt MASK, preserve UnderClothes_Shrink(-0.014), taper collar & tuck jeans waist (keep undershirt peek!)."""
    _ = rig
    st = {"mask_cleared": 0, "collar_verts": 0, "jeans_shrunk": 0, "undershirt_visible": 0}
    if undershirt is not None:
        undershirt.hide_render = undershirt.hide_viewport = False
        st["undershirt_visible"] = 1
    for m_msk in (body.modifiers if body is not None and body.type == "MESH" else ()):
        if m_msk.type == "MASK" and "shirt" in (m_msk.name.lower() + " " + m_msk.vertex_group.lower()):
            if (mvg := body.vertex_groups.get(m_msk.vertex_group)) is not None:
                rm = [v.index for v in body.data.vertices if float(v.co.z) > 1.425 and math.hypot(float(v.co.x), float(v.co.y) + 0.010) < 0.135]
                if rm:
                    mvg.remove(rm)
                    st["mask_cleared"] += len(rm)
    if body is not None and body.type == "MESH":
        mod = body.modifiers.get("UnderClothes_Shrink") or rig_ik.apply_underclothes_shrink(body, strength=-0.014, mod_name="UnderClothes_Shrink")
        if mod is not None:
            mod.strength, mod.show_viewport, mod.show_render = -0.014, True, True
            ai = next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None)
            ci = next((i for i, m in enumerate(body.modifiers) if m == mod), None)
            if ai is not None and ci is not None and ci > ai:
                body.modifiers.move(ci, ai)
            if (vg := body.vertex_groups.get(mod.vertex_group)) is not None and not body.get("_p12_shrink_v5"):
                inc = ("spine", "pelvis", "breast", "clavicle", "shoulder", "upperarm", "lowerarm", "upperleg", "lowerleg", "thigh", "shin", "hip")
                exc = ("wrist", "hand", "finger", "thumb", "neck", "head", "jaw", "eye", "foot", "toe")
                sel = {g.index for g in body.vertex_groups if any(t in g.name.lower() for t in inc) and not any(e in g.name.lower() for e in exc)}
                ex_s = {g.index for g in body.vertex_groups if any(e in g.name.lower() for e in exc)}
                for v in body.data.vertices:
                    w_in = sum(g.weight for g in v.groups if g.group in sel)
                    w_ex = sum(g.weight for g in v.groups if g.group in ex_s)
                    w_fin = min(1.0, w_in) * (1.0 - _ss_f(0.08, 0.35, w_ex)) if (w_in > 0.15 and w_ex < 0.35) else 0.0
                    if w_fin > 0.0 and v.co.z > 1.385 and (r_nk := math.hypot(float(v.co.x), float(v.co.y) + 0.014)) < 0.118:
                        w_fin *= 1.0 - _ss_f(1.385, 1.448, float(v.co.z)) * (1.0 - _ss_f(0.078, 0.118, r_nk))
                    vg.add([v.index], w_fin, "REPLACE")
                body["_p12_shrink_v5"] = True
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_p12_collar_v5"):
        from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
        bvh_body = None
        if body is not None and body.type == "MESH":
            # Exclude MPFB2 HelperGeometry (helper-hair sits at y=+0.065!) via evaluated body mesh
            bm_b, bev = bmesh.new(), body.evaluated_get(bpy.context.evaluated_depsgraph_get())
            try: bm_b.from_mesh(bev.to_mesh())
            finally:
                try: bev.to_mesh_clear()
                except Exception: pass
            bm_b.normal_update(); bvh_body = BVHTree.FromBMesh(bm_b); bm_b.free()
        bm = bmesh.new(); bm.from_mesh(shirt.data); c_cnt = 0
        for v in bm.verts:
            x0, y0, z0, ax0 = float(v.co.x), float(v.co.y), float(v.co.z), abs(float(v.co.x))
            if z0 > 1.415 and ax0 < 0.145 and (w_col := _ss_f(1.415, 1.452, z0) * (1.0 - _ss_f(0.105, 0.145, ax0))) > 1e-4:
                w_bk = _ss_f(-0.015, 0.018, y0); z_cap = 1.484 * (1.0 - w_bk) + 1.482 * w_bk
                if z0 > z_cap: v.co.z = z_cap + (z0 - z_cap) * (0.22 * (1.0 - w_bk) + 0.14 * w_bk)
                if y0 > -0.055:
                    dy, t_z = y0 + 0.018, _ss_f(1.445, 1.492, float(v.co.z))
                    er_in = math.hypot(x0 / (0.072 - 0.008 * t_z), dy / (0.054 - 0.006 * t_z))
                    if 1e-5 < er_in < 1.0: sc = 1.0 + (1.0 / er_in - 1.0) * w_col * _ss_f(-0.055, -0.020, y0); v.co.x, v.co.y = x0 * sc, -0.018 + dy * sc
                if bvh_body is not None and float(v.co.z) > 1.425 and float(v.co.y) > -0.020 and abs(float(v.co.x)) < 0.140:
                    w_hug = _ss_f(1.425, 1.455, float(v.co.z)) * _ss_f(-0.020, 0.012, float(v.co.y)) * (1.0 - _ss_f(0.112, 0.140, abs(float(v.co.x))))
                    loc, nrm, _, _ = bvh_body.find_nearest(v.co)
                    if loc is not None and nrm is not None and w_hug > 1e-4:
                        n_out = nrm.normalized(); sd = (v.co - loc).dot(n_out)
                        if sd > 0.0085: v.co = v.co.lerp(loc + n_out * 0.0062, min(0.94, w_hug * _ss_f(0.0080, 0.0180, sd)))
                        elif sd < 0.0042: v.co = loc + n_out * 0.0052
                c_cnt += 1
            if z0 > 1.412 and y0 < -0.082 and ax0 < 0.082:
                w_lap = _ss_f(1.412, 1.438, z0) * (1.0 - _ss_f(0.055, 0.082, ax0))
                y_fl = -0.094 + 0.007 * _ss_f(1.425, 1.485, z0)
                if y0 < y_fl and w_lap > 1e-4:
                    v.co.y = y0 * (1.0 - w_lap) + y_fl * w_lap; c_cnt += 1
                if ax0 < 0.036 and v.co.z > 1.462:
                    v.co.z = 1.462 + (v.co.z - 1.462) * (1.0 - 0.78 * (1.0 - _ss_f(0.022, 0.036, ax0)) * _ss_f(1.442, 1.472, z0))
        if (cv := [v for v in bm.verts if v.co.z > 1.425 and abs(v.co.x) < 0.125 and math.hypot(v.co.x, v.co.y + 0.012) < 0.130]):
            for _ in range(3):
                bmesh.ops.smooth_vert(bm, verts=cv, factor=0.42, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        if (rb := [v for v in bm.verts if (v.is_boundary or v.co.z > 1.460) and v.co.z > 1.430 and v.co.y > -0.020 and abs(v.co.x) < 0.125]):
            for _ in range(3):
                bmesh.ops.smooth_vert(bm, verts=rb, factor=0.50, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        if bvh_body is not None:
            for v in bm.verts:
                if v.co.z > 1.425 and v.co.y > -0.025 and abs(v.co.x) < 0.135:
                    loc, nrm, _, _ = bvh_body.find_nearest(v.co)
                    if loc is not None and nrm is not None and (v.co - loc).dot(nrm.normalized()) < 0.0042:
                        v.co = loc + nrm.normalized() * 0.0048
        bm.normal_update(); bm.to_mesh(shirt.data); bm.free(); shirt.data.update()
        # Transfer upper-neck/head weights on collar to neck01/spine01 so Beat 1C duck & Beat 5 recoil never shear rear collar!
        vg_n1, vg_sp = shirt.vertex_groups.get("neck01"), shirt.vertex_groups.get("spine01")
        bad_vgs = [vg for nm in ("head", "neck03", "neck02") if (vg := shirt.vertex_groups.get(nm)) is not None]
        if bad_vgs and (vg_n1 is not None or vg_sp is not None):
            bad_ids = {vg.index for vg in bad_vgs}
            for v in shirt.data.vertices:
                if float(v.co.z) <= 1.420: continue
                w_bad = sum(g.weight for g in v.groups if g.group in bad_ids)
                if w_bad <= 1e-4: continue
                for bvg in bad_vgs: bvg.remove([v.index])
                if vg_n1 is not None: vg_n1.add([v.index], w_bad * (0.45 if vg_sp else 1.0), "ADD")
                if vg_sp is not None: vg_sp.add([v.index], w_bad * (0.55 if vg_n1 else 1.0), "ADD")
        shirt["_p12_collar_v5"] = True; st["collar_verts"] = c_cnt
    for ob, keep_main in ((jeans, True), (jeans_stitch, False)):
        if ob is None or ob.type != "MESH" or ob.get("_p12_rad_shrunk"):
            continue
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table(); vis, comps = set(), []
        for v in bm.verts:
            if v.index in vis:
                continue
            q, comp = deque([v]), []; vis.add(v.index)
            while q:
                cur = q.popleft(); comp.append(cur)
                nbs = [ov for e in cur.link_edges if (ov := e.other_vert(cur)).index not in vis]
                vis.update(ov.index for ov in nbs); q.extend(nbs)
            comps.append(comp)
        comps.sort(key=len, reverse=True)
        to_del = [u for c in (comps[1:] if keep_main else comps) if (sum(v.co.z for v in c) / max(1, len(c))) > 0.85 for u in c]
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context="VERTS")
        for v in bm.verts:
            if (z := float(v.co.z)) > 0.925 and (r := math.hypot(dx := float(v.co.x), dy := float(v.co.y) + 0.02)) > 1e-5:
                sc = max(0.02, r - (0.012 * _ss_f(0.925, 0.995, z) + 0.030 * _ss_f(0.995, 1.055, z))) / r
                v.co.x, v.co.y = dx * sc, -0.02 + dy * sc; st["jeans_shrunk"] += 1
        bm.normal_update(); bm.to_mesh(ob.data); bm.free(); ob.data.update(); ob["_p12_rad_shrunk"] = True
    return st


def _harmonize_p12_trim_and_links(hero: dict[str, Any]) -> dict[str, Any]:
    """Match shirt stitch/buttons to sleep-henley navy & wire S3-12 light-link collections (ZERO emission/clear hacks)."""
    shirt, pockets, jeans_stitch, scalp_cap = (hero.get(k) for k in ("shirt", "pockets", "jeans_stitch", "scalp_cap"))
    for ob_s, cn in ((shirt, "LL_P12_ShirtOnly"), (pockets, "LL_P12_ShirtOnly"), (scalp_cap, "LL_P12_HairOnly")):
        if ob_s is not None and cn in bpy.data.collections and bpy.data.collections[cn] not in ob_s.users_collection:
            bpy.data.collections[cn].objects.link(ob_s)
    ds, updated, mats = _INDIGO_STITCH, {}, []
    for ob in (shirt, pockets, jeans_stitch):
        if ob is not None and getattr(ob, "data", None) is not None:
            mats.extend(m for m in ob.data.materials if m is not None and m not in mats)
    palettes = {
        "stitch": ((0.020, 0.034, 0.054, 1.0), (0.034, 0.056, 0.086, 1.0)),
        "button": ((0.012, 0.015, 0.020, 1.0), (0.036, 0.042, 0.052, 1.0)),
        "jeans_stitch": ((ds[0] * 0.75, ds[1] * 0.75, ds[2] * 0.75, 1.0), (ds[0] * 1.25, ds[1] * 1.25, ds[2] * 1.25, 1.0)),
    }
    for mat in mats:
        if not mat.node_tree:
            continue
        low = mat.name.lower()
        role = "stitch" if ("topstitch" in low or "cognac" in low) else ("button" if "horn_button" in low else ("jeans_stitch" if ("goldstitch" in low or "denim_gold" in low) else ""))
        if (cp := palettes.get(role)) is None:
            continue
        for nd in mat.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
                nd.inputs[6].default_value, nd.inputs[7].default_value = cp
            elif role == "stitch" and nd.type == "BSDF_PRINCIPLED":
                for k, v in (("Diffuse Roughness", 0.78), ("Roughness", 0.90), ("Specular IOR Level", 0.06), ("Sheen Weight", 0.35)):
                    _set_in(nd, k, v)
        updated[role] = mat.name
    return updated


def patch_eye_sclera(eyes: Any, tear_meniscus: list[Any] | None = None) -> int:
    """Delegate eye & crescent tear upgrade cleanly to studio_v5_character."""
    res = V5CHAR._apply_v5_eyes(bpy.context.scene, V5CHAR._resolve_hero({"eyes": eyes, "tear_meniscus": list(tear_meniscus or ())}), getattr(bpy.context.scene, "camera", None))
    return int(res.get("eye_mats", 0))


def warm_grade_mpfb_skin(body: Any) -> dict[str, int]:
    """Delegate Random-Walk Skin SSS & single-stack pore/T-zone upgrade cleanly to studio_v5_character."""
    return V5CHAR._apply_v5_skin(body, V5CHAR._ARCHETYPES["rugged_espresso_3day"], wet_tzone=0.22)


def apply_bedroom_wardrobe(hero: dict[str, Any]) -> dict[str, Any]:
    """Delegate loose UV-locked sleep-henley wardrobe upgrade cleanly to studio_v5_character."""
    w = V5CHAR._apply_v5_wardrobe(V5CHAR._resolve_hero(hero), style="sleep_henley", wet_cloth=0.0)
    return {**w, "trim": _harmonize_p12_trim_and_links(hero)}


def polish_goyal_hair_curves(hair: Any, babyhair: Any = None, brows: Any = None, lashes: Any = None) -> dict[str, int]:
    """Delegate HUANG hair & radius normalization (>=1.2e-5 clamp, zero bloat) cleanly to studio_v5_character."""
    return V5CHAR._apply_v5_hair(bpy.context.scene, V5CHAR._resolve_hero({"hair": hair, "babyhair": babyhair, "brows": brows, "lashes": lashes}), V5CHAR._ARCHETYPES["rugged_espresso_3day"])


def apply_all_p12_hero_shaders(hero: dict[str, Any]) -> dict[str, Any]:
    """Apply S3-12 collar/waist fit & delegate full V5 photoreal human look-dev to studio_v5_character."""
    geo = apply_hybrid_collar_and_wardrobe_geo(
        hero.get("body"), hero.get("shirt"), hero.get("undershirt"), hero.get("jeans"), hero.get("jeans_stitch"), rig=hero.get("rig"),
    )
    cam = bpy.context.scene.camera if bpy.context.scene else None
    v5 = V5CHAR.apply_v5_character_master(
        hero, archetype="rugged_espresso_3day", wardrobe_style="sleep_henley", wet_tzone=0.22, wet_cloth=0.0, eye_target_obj=cam,
    )
    trim = _harmonize_p12_trim_and_links(hero)
    return {"wardrobe_geo": geo, "trim": trim, "v5": v5, **v5}
