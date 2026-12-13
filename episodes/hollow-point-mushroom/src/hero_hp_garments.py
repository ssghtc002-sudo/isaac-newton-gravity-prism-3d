"""hero_hp_garments.py — Distinct Photoreal 2K Garment PBRs, Weight Smoothing & CorrectiveSmooth (<= 250 lines)."""
from __future__ import annotations

from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import cc0_assets
import hollowpoint_contract as C
import hollowpoint_mat_vfx as MV
import hp_r14_polish as PL
import studio_animation as SA


def _build_fabric_pbr(
    name: str, tint: tuple[float, float, float, float], r_min: float, r_max: float,
    sheen_w: float, sheen_tint: tuple[float, float, float, float], scale: float = 16.0,
    twill_scale: float = 450.0, bump_str: float = 0.26, bump_dist: float = 0.0015, spec_lvl: float = 0.14,
    tex_id: str = "poly_wool_herringbone",
) -> Any:
    """Real 2K Poly Haven `poly_wool_herringbone` wool-suiting PBR (27 cm tile, box-projected) + fine diagonal twill bump (denim fallback)."""
    try:
        try:
            maps = cc0_assets.fetch_polyhaven_pbr(tex_id, res="2k")
        except Exception:
            maps = cc0_assets.fetch_polyhaven_pbr("denim_fabric_06", res="2k")
            tint = (tint[0] * 0.38, tint[1] * 0.38, tint[2] * 0.38, 1.0)
        mat = cc0_assets.build_pbr_material(
            name=name, maps=maps, scale=scale, box_projection=True, box_blend=0.20,
            normal_strength=1.3, roughness_mult=1.0, tint_rgba=tint,
        )
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    except Exception:
        mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
        n = MV.noise(nt, nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], 520.0, detail=8.0, rough=0.72).outputs["Fac"]
        nt.links.new(MV.mix_n(nt, "RGBA", n, (tint[0] * 0.78, tint[1] * 0.78, tint[2] * 0.78, 1.0), tint), bsdf.inputs["Base Color"])
    if bsdf is None:
        return mat
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tw = nt.nodes.new("ShaderNodeTexWave")
    tw.wave_type, tw.bands_direction = "BANDS", "DIAGONAL"
    tw.inputs["Scale"].default_value, tw.inputs["Distortion"].default_value = twill_scale, 0.25
    nt.links.new(tc.outputs["Object"], tw.inputs["Vector"])
    ns = MV.noise(nt, tc.outputs["Object"], 680.0, detail=7.0, rough=0.75).outputs["Fac"]
    weave = MV.mix_n(nt, "FLOAT", ns, 0.0, 1.0, a_sock=tw.outputs["Fac"], b_sock=ns)
    # Remap roughness strictly into matte cloth [r_min, r_max] + dark cavity AO
    if bsdf.inputs["Roughness"].is_linked:
        r_src = bsdf.inputs["Roughness"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Roughness"].links[0])
        nt.links.new(MV.map_range(nt, r_src, 0.15, 0.85, r_min, r_max, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    else:
        nt.links.new(MV.map_range(nt, weave, 0.15, 0.85, r_min, r_max), bsdf.inputs["Roughness"])
    if bsdf.inputs["Base Color"].is_linked:
        bc_src = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Base Color"].links[0])
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.055
        nt.links.new(MV.mix_n(nt, "RGBA", ao.outputs["AO"], (tint[0] * 0.30, tint[1] * 0.30, tint[2] * 0.35, 1.0), tint, b_sock=bc_src), bsdf.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump_str, bump_dist
    nt.links.new(weave, bp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        n_src = bsdf.inputs["Normal"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Normal"].links[0])
        nt.links.new(n_src, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    MV.set_bsdf(bsdf, (
        (("Specular IOR Level",), spec_lvl), (("Specular Tint",), (0.16, 0.19, 0.24, 1.0)),
        (("Sheen Weight",), sheen_w), (("Sheen Roughness",), 0.78), (("Sheen Tint",), sheen_tint),
        (("Coat Weight",), 0.0), (("Metallic",), 0.0),
    ))
    return mat


def _build_shirt_cotton_mat() -> Any:
    """Crisp off-white/pale-blue cotton undershirt collar & wrist cuffs (`(0.62, 0.65, 0.70)`, Roughness 0.88)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Actor_Shirt_Cotton", principled=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w1, w2 = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type, w1.bands_direction, w1.inputs["Scale"].default_value = "BANDS", "X", 620.0
    w2.wave_type, w2.bands_direction, w2.inputs["Scale"].default_value = "BANDS", "Y", 620.0
    nt.links.new(tc.outputs["Object"], w1.inputs["Vector"]); nt.links.new(tc.outputs["Object"], w2.inputs["Vector"])
    weave = MV.mix_n(nt, "FLOAT", MV.noise(nt, tc.outputs["Object"], 380.0, detail=5.0).outputs["Fac"], 0.0, 1.0, a_sock=w1.outputs["Fac"], b_sock=w2.outputs["Fac"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.040
    base = MV.mix_n(nt, "RGBA", weave, (0.50, 0.54, 0.60, 1.0), (0.58, 0.61, 0.66, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", ao.outputs["AO"], (0.30, 0.33, 0.37, 1.0), (0.55, 0.58, 0.63, 1.0), b_sock=base), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, weave, 0.15, 0.85, 0.85, 0.91), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level",), 0.08), (("Sheen Weight",), 0.26), (("Sheen Roughness",), 0.76), (("Sheen Tint",), (0.55, 0.58, 0.64, 1.0)), (("Coat Weight",), 0.0)))
    MV.add_bump(nt, weave, bsdf, 0.16, 0.00018)
    return mat


def _build_leather_mat(
    name: str, col_a: tuple[float, float, float, float], col_b: tuple[float, float, float, float],
    r_lo: float, r_hi: float, coat: float = 0.0, spec: float = 0.25,
) -> Any:
    """Matte dark grained leather with `Voronoi F1(450)` pebble bump & zero plastic sheen."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "F1", 450.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    ns = MV.noise(nt, tc.outputs["Object"], 140.0, detail=7.0, rough=0.62).outputs["Fac"]
    grain = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", vor.outputs["Distance"], v1=0.65), MV.math_n(nt, "MULTIPLY", ns, v1=0.35), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", grain, col_a, col_b), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, grain, 0.18, 0.82, r_lo, r_hi, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Specular IOR Level",), spec), (("Specular Tint",), (0.28, 0.24, 0.22, 1.0)),
        (("Coat Weight",), coat), (("Coat Roughness",), 0.34), (("Sheen Weight",), 0.0),
    ))
    MV.add_bump(nt, grain, bsdf, 0.46, 0.00055)
    return mat


def _build_matte_mat(name: str, rgba: tuple[float, float, float, float], rough: float, spec: float = 0.08) -> Any:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    ns = MV.noise(nt, nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], 420.0, detail=6.0, rough=0.70).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", ns, (rgba[0] * 0.85, rgba[1] * 0.85, rgba[2] * 0.85, 1.0), rgba), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), rough), (("Specular IOR Level",), spec), (("Coat Weight",), 0.0)))
    MV.add_bump(nt, ns, bsdf, 0.20, 0.0003)
    return mat


def _mesh_components(mesh_data: Any) -> list[set[int]]:
    bm = bmesh.new(); bm.from_mesh(mesh_data); bm.verts.ensure_lookup_table()
    vis: set[int] = set()
    comps: list[set[int]] = []
    for v in bm.verts:
        if v.index in vis:
            continue
        st, comp = [v], set()
        while st:
            cur = st.pop()
            if cur.index in vis:
                continue
            vis.add(cur.index); comp.add(cur.index)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in vis:
                    st.append(ov)
        comps.append(comp)
    bm.free()
    comps.sort(key=len, reverse=True)
    return comps


def _set_mesh_materials(me: Any, mats: tuple[Any, ...]) -> None:
    while len(me.materials) > len(mats):
        me.materials.pop()
    for idx, m in enumerate(mats):
        if idx < len(me.materials):
            me.materials[idx] = m
        else:
            me.materials.append(m)


def assign_distinct_garment_materials(suit_obj: Any, shoe_obj: Any) -> None:
    """Assign 4 distinct PBR materials on `suit_obj` (jacket/trousers/cotton-collar/belt) & 3 on `shoe_obj` (leather/sole/sock)."""
    # R14 wool: albedo ~(0.018,0.028,0.055) = tint x herringbone mean 0.19; real 27 cm tile (scale 4.6 ~ 1.2 mm threads), Sheen 0.42-0.50, Rough 0.78-0.92
    m_jacket = _build_fabric_pbr("Mat_Actor_Suit_Jacket", (0.095, 0.147, 0.290, 1.0), 0.80, 0.92, 0.48, (0.050, 0.064, 0.095, 1.0), scale=4.6, twill_scale=720.0, bump_str=0.34, bump_dist=0.0010, spec_lvl=0.16)
    m_trouser = _build_fabric_pbr("Mat_Actor_Suit_Trousers", (0.085, 0.131, 0.260, 1.0), 0.80, 0.92, 0.42, (0.042, 0.054, 0.082, 1.0), scale=4.0, twill_scale=720.0, bump_str=0.32, bump_dist=0.0009, spec_lvl=0.16)
    PL.add_fold_creases(m_jacket, scale=6.5, strength=0.55, dist=0.0050)
    PL.add_fold_creases(m_trouser, scale=8.0, strength=0.60, dist=0.0045)
    m_shirt = _build_shirt_cotton_mat()
    m_belt = _build_leather_mat("Mat_Actor_Belt_Burgundy", (0.11, 0.016, 0.020, 1.0), (0.16, 0.024, 0.030, 1.0), 0.44, 0.54, coat=0.02, spec=0.25)
    m_shoe = _build_leather_mat("Mat_Actor_Shoe_Leather", (0.021, 0.017, 0.015, 1.0), (0.029, 0.023, 0.021, 1.0), 0.43, 0.47, coat=0.0, spec=0.25)
    m_sole = _build_matte_mat("Mat_Actor_Shoe_Sole", (0.010, 0.010, 0.012, 1.0), rough=0.88, spec=0.10)
    m_sock = _build_matte_mat("Mat_Actor_Sock_Dark", (0.012, 0.013, 0.016, 1.0), rough=0.94, spec=0.04)

    if suit_obj is not None and suit_obj.type == "MESH":
        me = suit_obj.data
        _set_mesh_materials(me, (m_jacket, m_trouser, m_shirt, m_belt))
        comps = _mesh_components(me)
        vert_slot: dict[int, int] = {}
        for comp in comps:
            zs = [me.vertices[i].co.z for i in comp]
            xs = [me.vertices[i].co.x for i in comp]
            n, z_min, z_max, x_abs = len(comp), min(zs), max(zs), max(abs(min(xs)), abs(max(xs)))
            if n >= 3000:
                sl = 0  # Jacket
            elif n >= 1400 and z_min < 0.30:
                sl = 1  # Trousers
            elif (400 <= n <= 1200 and z_max > 1.50) or (75 <= n <= 140 and x_abs > 0.38):
                sl = 2  # Undershirt collar & wrist shirt cuffs
            else:
                sl = 3  # Sleeve buttons / accent trim
            for i in comp:
                vert_slot[i] = sl
        for poly in me.polygons:
            sl = vert_slot.get(poly.vertices[0], 0)
            if sl == 1:
                mz = sum(me.vertices[vi].co.z for vi in poly.vertices) / float(len(poly.vertices))
                if 0.972 <= mz <= 1.025:
                    sl = 3  # Distinct burgundy-leather waistband belt separating jacket & trousers!
            poly.material_index = sl
        me.update()

    if shoe_obj is not None and shoe_obj.type == "MESH":
        me = shoe_obj.data
        _set_mesh_materials(me, (m_shoe, m_sole, m_sock))
        comps = _mesh_components(me)
        sock_verts: set[int] = set()
        for comp in comps:
            if len(comp) < 350:
                sock_verts.update(comp)
        for poly in me.polygons:
            if poly.vertices[0] in sock_verts:
                poly.material_index = 2
            else:
                mz = sum(me.vertices[vi].co.z for vi in poly.vertices) / float(len(poly.vertices))
                poly.material_index = 1 if mz <= 0.022 else 0
        me.update()
    print("[Garments] Assigned distinct 2K PBRs: Jacket/Trousers(charcoal-navy) + Shirt(cotton) + Belt(burgundy) + Shoes(espresso leather/rubber sole).", flush=True)


def _set_vweights(obj: Any, vid: int, pairs: list[tuple[str, float]]) -> None:
    v = obj.data.vertices[vid]
    for g in list(v.groups):
        obj.vertex_groups[g.group].remove([vid])
    tot = sum(w for _, w in pairs if w > 1e-5) or 1.0
    for name, w in pairs:
        vg = obj.vertex_groups.get(name)
        if vg is not None and w > 1e-5:
            vg.add([vid], w / tot, "REPLACE")


def _normalize_all_weights(obj: Any) -> None:
    for v in obj.data.vertices:
        pairs = [(g.group, float(g.weight)) for g in v.groups if g.weight > 1e-5]
        tot = sum(w for _, w in pairs)
        if pairs and abs(tot - 1.0) > 0.005:
            for gid, w in pairs:
                obj.vertex_groups[gid].add([v.index], w / tot, "REPLACE")


def _add_corrective_smooth(obj: Any) -> None:
    """Enable `use_deform_preserve_volume=True` on ARMATURE + insert `CorrectiveSmooth(0.6, 4)` right after it (active Beat-4)."""
    arm_idx = -1
    for i, md in enumerate(obj.modifiers):
        if md.type == "ARMATURE":
            md.use_deform_preserve_volume = True
            arm_idx = i
    if arm_idx < 0:
        return
    cs = obj.modifiers.get("Beat4_CorrectiveSmooth") or obj.modifiers.new("Beat4_CorrectiveSmooth", "CORRECTIVE_SMOOTH")
    cs.factor, cs.iterations, cs.smooth_type, cs.rest_source = 0.6, 4, "LENGTH_WEIGHTED", "ORCO"
    # Place immediately after ARMATURE and before SUBSURF
    while obj.modifiers.find(cs.name) > arm_idx + 1:
        obj.modifiers.move(obj.modifiers.find(cs.name), arm_idx + 1)
    for f, on in ((1, False), (794, False), (795, True), (C.TOTAL_FRAMES, True)):
        cs.show_viewport, cs.show_render = on, on
        cs.keyframe_insert("show_viewport", frame=f); cs.keyframe_insert("show_render", frame=f)
    SA.set_fcurve_interp(obj, interp="CONSTANT", data_paths=(f'modifiers["{cs.name}"].show_viewport', f'modifiers["{cs.name}"].show_render'))


def fix_garment_weights_and_smooth(suit_obj: Any, shoe_obj: Any) -> None:
    """Kill ankle/shoe cuff spikes (`f=945`), jacket crotch hem folds (`f=895`) & shoulder pinching (`f=830`)."""
    if suit_obj is not None and suit_obj.type == "MESH":
        me = suit_obj.data
        comps = _mesh_components(me)
        jacket_vs = comps[0] if comps else set()
        # 1. Trouser cuff weight smoothing (Z < 0.16): hang smoothly off DEF-shin.001 instead of 85% DEF-foot spike!
        for v in me.vertices:
            if v.index not in jacket_vs and v.co.z < 0.165:
                sd = "L" if v.co.x >= 0.0 else "R"
                w_sh = C.lerp(0.84, 1.0, C.smoothstep(0.064, 0.145, v.co.z))
                _set_vweights(suit_obj, v.index, [(f"DEF-shin.{sd}.001", w_sh), (f"DEF-foot.{sd}", 1.0 - w_sh)])
        # 2. Lower jacket tail crotch-hem smoothing (Z < 0.98): keep center hem on pelvis/spine instead of stretching across thighs!
        svg = [vg.name for vg in suit_obj.vertex_groups]
        for vid in jacket_vs:
            v = me.vertices[vid]
            if v.co.z < 0.980 and abs(v.co.x) < 0.14:
                c_fac = 1.0 - C.smoothstep(0.045, 0.135, abs(v.co.x))
                if c_fac <= 0.01:
                    continue
                cur = {svg[g.group]: float(g.weight) for g in v.groups if g.weight > 1e-4}
                t_sum = cur.pop("DEF-thigh.L", 0.0) + cur.pop("DEF-thigh.R", 0.0)
                if t_sum > 0.01:
                    keep_t = t_sum * (1.0 - 0.85 * c_fac)
                    move_p = t_sum - keep_t
                    if v.co.x >= 0.0:
                        cur["DEF-thigh.L"] = keep_t; cur["DEF-pelvis.L"] = cur.get("DEF-pelvis.L", 0.0) + 0.45 * move_p
                    else:
                        cur["DEF-thigh.R"] = keep_t; cur["DEF-pelvis.R"] = cur.get("DEF-pelvis.R", 0.0) + 0.45 * move_p
                    cur["DEF-spine"] = cur.get("DEF-spine", 0.0) + 0.55 * move_p
                    _set_vweights(suit_obj, vid, list(cur.items()))
        _normalize_all_weights(suit_obj)
        _add_corrective_smooth(suit_obj)
        me.update()

    if shoe_obj is not None and shoe_obj.type == "MESH":
        me = shoe_obj.data
        comps = _mesh_components(me)
        sock_vs: set[int] = set()
        for comp in comps:
            if len(comp) < 350:
                sock_vs.update(comp)
        # Tuck inner socks 3.5mm radially inward & smooth ankle weights monotonically so ZERO grey tongue/sock pokes out!
        for v in me.vertices:
            sd = "L" if v.co.x >= 0.0 else "R"
            if v.index in sock_vs:
                cx = 0.212 if sd == "L" else -0.212
                dv = Vector((v.co.x - cx, v.co.y + 0.030, 0.0))
                if dv.length > 1e-4:
                    v.co.x -= dv.normalized().x * 0.0038
                    v.co.y -= dv.normalized().y * 0.0038
                w_sh = C.smoothstep(0.055, 0.115, v.co.z)
                _set_vweights(shoe_obj, v.index, [(f"DEF-shin.{sd}.001", w_sh), (f"DEF-foot.{sd}", 1.0 - w_sh)])
            elif v.co.z > 0.062:
                w_sh = 0.38 * C.smoothstep(0.064, 0.115, v.co.z)
                _set_vweights(shoe_obj, v.index, [(f"DEF-shin.{sd}.001", w_sh), (f"DEF-foot.{sd}", 1.0 - w_sh)])
        _normalize_all_weights(shoe_obj)
        _add_corrective_smooth(shoe_obj)
        me.update()
    print("[Garments] Smoothed ankle/cuff/sock & crotch-hem weights, normalized sums, enabled PreserveVolume + CorrectiveSmooth(0.6, 4).", flush=True)
