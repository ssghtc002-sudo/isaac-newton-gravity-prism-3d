"""hero_tracer_tactical.py — Beat 5 Gritty Dark Tactical PBR, Chin-Spike Clean & Fitted Mock-Neck Collar (<= 210 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import hero_tracer_skull as SK
import tracer_mat_vfx as MV


def _set_bsdf_inputs(bsdf: Any, vals: dict[str, Any]) -> None:
    for k, v in vals.items():
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def _woven_bump(nt: Any, vec: Any, wave_sc: float, noise_sc: float, crease_sc: float, strength: float, dist: float) -> Any:
    """Multi-scale 1000D Cordura / ripstop weave (crossed X/Y Wave + fiber Noise + crease Noise) -> Bump Normal."""
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wx.wave_profile = "BANDS", "X", "SIN"
    wy.wave_type, wy.bands_direction, wy.wave_profile = "BANDS", "Y", "SIN"
    for w in (wx, wy):
        w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = wave_sc, 0.45
        w.inputs["Detail"].default_value, w.inputs["Detail Scale"].default_value = 2.0, 2.0
        nt.links.new(vec, w.inputs["Vector"])
    weave = MV._mix(nt, "FLOAT", 0.50, 0.0, 1.0, a_sock=wx.outputs["Fac"], b_sock=wy.outputs["Fac"])
    nfine = MV._noise(nt, vec, noise_sc, detail=7.0, rough=0.68).outputs["Fac"]
    ncrease = MV._noise(nt, vec, crease_sc, detail=5.0, rough=0.58).outputs["Fac"]
    h0 = MV._mix(nt, "FLOAT", 0.42, 0.0, 1.0, a_sock=weave, b_sock=nfine)
    h_all = MV._mix(nt, "FLOAT", 0.34, 0.0, 1.0, a_sock=h0, b_sock=ncrease)
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = strength, dist
    nt.links.new(h_all, bp.inputs["Height"])
    return bp.outputs["Normal"]


def build_tactical_materials(impact_root: Any) -> dict[str, Any]:
    """Gritty dark matte Kevlar helmet, anodized gunmetal rails, Comtac rubber, 1000D Cordura vest & charcoal combat shirt."""
    # 1. Tactical Kevlar Helmet (matte charcoal-OD, pebbled Noise(600)+Voronoi(900), dark Specular Tint, Coat=0)
    m_k, nt_k, out_k = MV._new_mat("Mat_Target_KevlarHelmet")
    vk = MV._obj_vec(nt_k, impact_root)
    nk = MV._noise(nt_k, vk, 600.0, detail=8.0, rough=0.68).outputs["Fac"]
    vor_k = nt_k.nodes.new("ShaderNodeTexVoronoi")
    vor_k.feature, vor_k.inputs["Scale"].default_value = "F1", 900.0
    nt_k.links.new(vk, vor_k.inputs["Vector"])
    peb = MV._mix(nt_k, "FLOAT", 0.45, 0.0, 1.0, a_sock=nk, b_sock=vor_k.outputs["Distance"])
    ao_k = nt_k.nodes.new("ShaderNodeAmbientOcclusion")
    ao_k.samples, ao_k.only_local, ao_k.inputs["Distance"].default_value = 8, True, 0.055
    k_surf = MV._mix(nt_k, "RGBA", MV._map_range(nt_k, nk, 0.25, 0.78, 0.0, 1.0), (0.015, 0.018, 0.015, 1.0), (0.022, 0.026, 0.022, 1.0))
    bk = nt_k.nodes.new("ShaderNodeBsdfPrincipled")
    nt_k.links.new(MV._mix(nt_k, "RGBA", MV._map_range(nt_k, ao_k.outputs["AO"], 0.25, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.007, 0.009, 0.007, 1.0), (0.018, 0.022, 0.018, 1.0), b_sock=k_surf), bk.inputs["Base Color"])
    _set_bsdf_inputs(bk, {
        "Roughness": 0.68, "Metallic": 0.0, "Specular IOR Level": 0.22,
        "Specular Tint": (0.25, 0.28, 0.25, 1.0), "Coat Weight": 0.0,
        "Sheen Weight": 0.0, "Sheen Roughness": 0.70, "Sheen Tint": (0.04, 0.05, 0.04, 1.0),
    })
    bpk = nt_k.nodes.new("ShaderNodeBump")
    bpk.inputs["Strength"].default_value, bpk.inputs["Distance"].default_value = 0.44, 0.0008
    nt_k.links.new(peb, bpk.inputs["Height"]); nt_k.links.new(bpk.outputs["Normal"], bk.inputs["Normal"])
    nt_k.links.new(bk.outputs["BSDF"], out_k.inputs["Surface"])

    # 2. Wilcox NVG Shroud & ARC Rails (dark anodized gunmetal Metallic=0.85, Rough=0.34, dark Specular Tint)
    m_hw, nt_h, out_h = MV._new_mat("Mat_Target_HelmetHardware")
    vh = MV._obj_vec(nt_h, impact_root)
    nh = MV._noise(nt_h, vh, 420.0, detail=6.0, rough=0.62).outputs["Fac"]
    bh = nt_h.nodes.new("ShaderNodeBsdfPrincipled")
    nt_h.links.new(MV._mix(nt_h, "RGBA", nh, (0.021, 0.024, 0.028, 1.0), (0.029, 0.032, 0.037, 1.0)), bh.inputs["Base Color"])
    _set_bsdf_inputs(bh, {
        "Roughness": 0.34, "Metallic": 0.85, "Specular IOR Level": 0.30,
        "Specular Tint": (0.20, 0.22, 0.25, 1.0), "Coat Weight": 0.0,
        "Sheen Weight": 0.0, "Sheen Roughness": 0.65, "Sheen Tint": (0.04, 0.045, 0.05, 1.0),
    })
    bph = nt_h.nodes.new("ShaderNodeBump")
    bph.inputs["Strength"].default_value, bph.inputs["Distance"].default_value = 0.14, 0.0004
    nt_h.links.new(nh, bph.inputs["Height"]); nt_h.links.new(bph.outputs["Normal"], bh.inputs["Normal"])
    nt_h.links.new(bh.outputs["BSDF"], out_h.inputs["Surface"])

    # 3. Comtac Earcups, Boom Mic & Side Straps (matte dark rubber, Rough=0.72)
    m_rb, nt_r, out_r = MV._new_mat("Mat_Target_ComtacRubber")
    vr = MV._obj_vec(nt_r, impact_root)
    nr = MV._noise(nt_r, vr, 540.0, detail=6.0, rough=0.66).outputs["Fac"]
    br = nt_r.nodes.new("ShaderNodeBsdfPrincipled")
    nt_r.links.new(MV._mix(nt_r, "RGBA", nr, (0.012, 0.013, 0.015, 1.0), (0.018, 0.019, 0.022, 1.0)), br.inputs["Base Color"])
    _set_bsdf_inputs(br, {
        "Roughness": 0.72, "Metallic": 0.0, "Specular IOR Level": 0.20,
        "Specular Tint": (0.18, 0.19, 0.21, 1.0), "Coat Weight": 0.0,
        "Sheen Weight": 0.0, "Sheen Roughness": 0.72, "Sheen Tint": (0.04, 0.04, 0.05, 1.0),
    })
    bpr = nt_r.nodes.new("ShaderNodeBump")
    bpr.inputs["Strength"].default_value, bpr.inputs["Distance"].default_value = 0.26, 0.0006
    nt_r.links.new(nr, bpr.inputs["Height"]); nt_r.links.new(bpr.outputs["Normal"], br.inputs["Normal"])
    nt_r.links.new(br.outputs["BSDF"], out_r.inputs["Surface"])

    # 4. Plate Carrier Vest & MOLLE Pouches (dark 1000D woven Cordura nylon + strong AO crevice darkening + dark Sheen Tint!)
    m_v, nt_v, out_v = MV._new_mat("Mat_Target_PlateCarrier")
    vv = MV._obj_vec(nt_v, impact_root)
    nv = MV._noise(nt_v, vv, 260.0, detail=7.0, rough=0.68).outputs["Fac"]
    ao_v = nt_v.nodes.new("ShaderNodeAmbientOcclusion")
    ao_v.samples, ao_v.only_local, ao_v.inputs["Distance"].default_value = 12, True, 0.068
    v_surf = MV._mix(nt_v, "RGBA", MV._map_range(nt_v, nv, 0.22, 0.80, 0.0, 1.0), (0.013, 0.016, 0.011, 1.0), (0.019, 0.024, 0.017, 1.0))
    bv = nt_v.nodes.new("ShaderNodeBsdfPrincipled")
    nt_v.links.new(MV._mix(nt_v, "RGBA", MV._map_range(nt_v, ao_v.outputs["AO"], 0.28, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.005, 0.006, 0.004, 1.0), (0.016, 0.020, 0.014, 1.0), b_sock=v_surf), bv.inputs["Base Color"])
    _set_bsdf_inputs(bv, {
        "Roughness": 0.88, "Metallic": 0.0, "Specular IOR Level": 0.14,
        "Specular Tint": (0.14, 0.16, 0.13, 1.0), "Coat Weight": 0.0,
        "Sheen Weight": 0.18, "Sheen Roughness": 0.74, "Sheen Tint": (0.05, 0.06, 0.05, 1.0),
    })
    nt_v.links.new(_woven_bump(nt_v, vv, 220.0, 420.0, 46.0, 0.56, 0.0014), bv.inputs["Normal"])
    nt_v.links.new(bv.outputs["BSDF"], out_v.inputs["Surface"])

    # 5. Dark Charcoal-Black Ripstop/Knit Combat Shirt & Arms (dark Sheen Tint + weave & sleeve crease bump)
    m_s, nt_s, out_s = MV._new_mat("Mat_Target_CombatShirt")
    vs = MV._obj_vec(nt_s, impact_root)
    ns = MV._noise(nt_s, vs, 300.0, detail=7.0, rough=0.66).outputs["Fac"]
    ao_s = nt_s.nodes.new("ShaderNodeAmbientOcclusion")
    ao_s.samples, ao_s.only_local, ao_s.inputs["Distance"].default_value = 8, True, 0.055
    s_surf = MV._mix(nt_s, "RGBA", MV._map_range(nt_s, ns, 0.24, 0.78, 0.0, 1.0), (0.0065, 0.0075, 0.009, 1.0), (0.010, 0.0115, 0.014, 1.0))
    bs = nt_s.nodes.new("ShaderNodeBsdfPrincipled")
    nt_s.links.new(MV._mix(nt_s, "RGBA", MV._map_range(nt_s, ao_s.outputs["AO"], 0.25, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.003, 0.0035, 0.0045, 1.0), (0.008, 0.009, 0.011, 1.0), b_sock=s_surf), bs.inputs["Base Color"])
    _set_bsdf_inputs(bs, {
        "Roughness": 0.90, "Metallic": 0.0, "Specular IOR Level": 0.10,
        "Specular Tint": (0.10, 0.11, 0.13, 1.0), "Coat Weight": 0.0,
        "Sheen Weight": 0.12, "Sheen Roughness": 0.78, "Sheen Tint": (0.04, 0.045, 0.055, 1.0),
    })
    nt_s.links.new(_woven_bump(nt_s, vs, 260.0, 460.0, 28.0, 0.44, 0.0012), bs.inputs["Normal"])
    nt_s.links.new(bs.outputs["BSDF"], out_s.inputs["Surface"])

    return {"helmet_kevlar": m_k, "helmet_hw": m_hw, "helmet_rubber": m_rb, "plate_carrier": m_v, "combat_shirt": m_s}


def clean_and_shade_helmet_hardware(helmet_hw: Any, tmats: dict[str, Any]) -> int:
    """Remove protruding lower chinstrap spikes below chin (z < -0.118) & split gunmetal rails vs matte Comtac rubber."""
    bm = bmesh.new()
    bm.from_mesh(helmet_hw.data)
    bm.faces.ensure_lookup_table()
    # Delete the two protruding lower chinstrap V-bars (isl 14 & 28: center z < -0.118 or lower front chin bar)
    to_del = [f for f in bm.faces if f.calc_center_median().z < -0.118 or (f.calc_center_median().z < -0.108 and abs(f.calc_center_median().y) < 0.065 and f.calc_center_median().x < -0.048)]
    removed = len(to_del)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")
    bm.faces.ensure_lookup_table()
    # Slot 0 = dark anodized gunmetal (NVG shroud + ARC rails/bolts); Slot 1 = matte dark rubber (Comtac cups, mic, side straps)
    for f in bm.faces:
        c = f.calc_center_median()
        is_metal = (c.x < -0.110) or (c.z > -0.015)
        f.material_index = 0 if is_metal else 1
        f.smooth = True
    SK._assign_mats(helmet_hw, [tmats["helmet_hw"], tmats["helmet_rubber"]])
    bm.to_mesh(helmet_hw.data); bm.free(); helmet_hw.data.update()
    return removed


def build_fitted_mockneck_collar(col: Any, actor_root: Any, combat_shirt_mat: Any) -> Any:
    """Fitted matte dark charcoal tactical mock-neck collar ring sealing neck/vest seam & lower cervical spine base."""
    inv_m = actor_root.matrix_world.inverted()
    # World-space collar profile from chest skirt inside vest (WZ=-0.252) up to rolled mock-neck rim (WZ=-0.168) and inner cuff
    profile = (
        # (wz, cx, cy, rx, ry) — outer chest skirt -> outer mock-neck -> rolled top lip -> inner cuff -> deep inner base
        (-0.252, 3.782, 0.000, 0.088, 0.112),
        (-0.228, 3.779, 0.000, 0.079, 0.094),
        (-0.204, 3.774, 0.001, 0.072, 0.078),
        (-0.184, 3.768, 0.001, 0.069, 0.070),
        (-0.171, 3.765, 0.001, 0.068, 0.068),
        (-0.167, 3.764, 0.001, 0.064, 0.064),
        (-0.170, 3.763, 0.001, 0.056, 0.056),
        (-0.194, 3.764, 0.001, 0.053, 0.054),
        (-0.224, 3.765, 0.001, 0.052, 0.053),
        (-0.246, 3.766, 0.001, 0.036, 0.038),
    )
    nc = 40
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for wz, cx, cy, rx, ry in profile:
        row = []
        for k in range(nc):
            th = k * math.tau / nc
            # Slight subtle front-collar dip for natural athletic mock-neck contour
            z_dip = -0.005 * max(0.0, -math.cos(th)) if wz > -0.190 else 0.0
            rib = 1.0 + (0.006 * math.sin(24.0 * th) if -0.210 <= wz <= -0.167 else 0.0)
            wp = Vector((cx + rx * rib * math.cos(th), cy + ry * rib * math.sin(th), wz + z_dip))
            row.append(bm.verts.new(inv_m @ wp))
        rings.append(row)
    for ir in range(len(rings) - 1):
        for k in range(nc):
            kn = (k + 1) % nc
            bm.faces.new((rings[ir][k], rings[ir][kn], rings[ir + 1][kn], rings[ir + 1][k]))
    # Close solid dark inner collar base floor right below C7 (WZ=-0.246) so ZERO black triangle void can show!
    center_bot = bm.verts.new(inv_m @ Vector((3.766, 0.001, -0.248)))
    for k in range(nc):
        kn = (k + 1) % nc
        bm.faces.new((rings[-1][k], rings[-1][kn], center_bot))
    return SK.finish_mesh("Tactical_MockNeck_Collar", bm, combat_shirt_mat, col, parent=actor_root, cast_shadow=True, subdiv=1)


def polish_actor_eyebrows(eyebrow_obj: Any) -> None:
    """Darken & thicken 3D eyebrows for gritty intense watchpost expression on f=825."""
    if eyebrow_obj is None:
        return
    if eyebrow_obj.material_slots and eyebrow_obj.material_slots[0].material:
        mat = eyebrow_obj.material_slots[0].material.copy()
        eyebrow_obj.material_slots[0].material = mat
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bc = bsdf.inputs["Base Color"]
            if bc.is_linked:
                src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                hsv = nt.nodes.new("ShaderNodeHueSaturation")
                hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.50, 0.72, 0.14
                nt.links.new(src, hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
            else:
                bc.default_value = (0.012, 0.009, 0.007, 1.0)
            al = bsdf.inputs["Alpha"]
            if al.is_linked:
                asrc = al.links[0].from_socket; nt.links.remove(al.links[0])
                nt.links.new(MV._map_range(nt, asrc, 0.06, 0.48, 0.0, 1.0, "SMOOTHSTEP"), al)
            _set_bsdf_inputs(bsdf, {"Roughness": 0.82, "Specular IOR Level": 0.12, "Specular Tint": (0.15, 0.14, 0.13, 1.0)})
    if not any(m.type == "SOLIDIFY" for m in eyebrow_obj.modifiers):
        mod = eyebrow_obj.modifiers.new("BrowThickness", "SOLIDIFY")
        mod.thickness, mod.offset = 0.0014, 1.0
