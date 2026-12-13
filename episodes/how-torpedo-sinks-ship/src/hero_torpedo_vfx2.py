"""hero_torpedo_vfx2.py — V2.4 Multi-Octave Gas Dome + Halo, Asymmetric Toroidal Collapse Vortex, Liquid Hammer Jet + Mushroom Skirt & Clamped UV16x12 Bubbles (<= 335 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_vfx_bubbles as BUB
import studio_animation as SA
import torpedo_contract as C


def _midships_keel_z(f: float) -> float:
    return BUB.keel_z_at(0.0, f)


def _skin_rings_uv(bm: Any, uv_l: Any, rings: list[list[Any]]) -> None:
    nz, nr = len(rings) - 1, len(rings[0])
    for iz in range(nz):
        u0, u1 = iz / float(nz), (iz + 1) / float(nz)
        for ir in range(nr):
            ir2 = (ir + 1) % nr
            f = bm.faces.new((rings[iz][ir], rings[iz][ir2], rings[iz + 1][ir2], rings[iz + 1][ir]))
            for lp, uv in zip(f.loops, ((ir / nr, u0), ((ir + 1) / nr, u0), ((ir + 1) / nr, u1), (ir / nr, u1))):
                lp[uv_l].uv = uv


def _build_gas_bubble_and_swarm(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """V2.4 (0975): Multi-octave billowing white-cyan gas globe + feathered halo + smooth UV16x12 clamped micro-bubble clusters (ZERO styrofoam, ZERO top brown smudge!)."""
    det_f, end_f = int(C.EV["warhead_detonate"]), 1185
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    bubble = BUB.make_smooth_vfx_mesh("VFX_Gas_Bubble", bm, mats["gas_bubble"], col, None); bubble.location = Vector(C.DET_POS)
    bubble.shape_key_add(name="Basis", from_mix=False)
    sk_press = bubble.shape_key_add(name="KeelPress", from_mix=False)
    sk_tor = bubble.shape_key_add(name="ToroidCollapse", from_mix=False)
    for idx, v in enumerate(bubble.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        # Flatten top cleanly against curved hogged keel + billowing asymmetric flanks
        top_flat = z if z < 0.34 else 0.34 + (z - 0.34) * 0.22
        flank = 1.0 + 0.22 * math.exp(-((z - 0.18) ** 2) / 0.28)
        sk_press.data[idx].co = Vector((x * flank, y * flank * 0.90, top_flat))
        dimple = math.exp(-(x * x + y * y) / 0.32)
        flare = 1.0 + 0.34 * math.exp(-((z + 0.05) ** 2) / 0.36)
        sk_tor.data[idx].co = Vector((x * flare, y * flare * 0.90, (z + 1.25 * dimple * max(0.0, 0.55 - z)) * 0.78))

    turb_drv = bpy.data.objects.new("VFX_Bubble_TurbDriver", None)
    turb_drv.hide_render = turb_drv.hide_viewport = True; col.objects.link(turb_drv)
    # Multi-scale rolling gas plumes (coarse billowing 0.88 + medium eddies 0.34 -> ZERO uniform cauliflower!)
    tex_c = bpy.data.textures.new("Tex_GasBubble_Churn", type="CLOUDS"); tex_c.noise_scale, tex_c.noise_depth = 0.88, 4
    tex_f = bpy.data.textures.new("Tex_GasBubble_Boil", type="CLOUDS"); tex_f.noise_scale, tex_f.noise_depth = 0.34, 5
    d1 = bubble.modifiers.new("BubbleChurnCoarse", "DISPLACE")
    d1.texture, d1.texture_coords, d1.texture_coords_object, d1.strength = tex_c, "OBJECT", turb_drv, 0.30
    d2 = bubble.modifiers.new("BubbleBoilFine", "DISPLACE")
    d2.texture, d2.texture_coords, d2.texture_coords_object, d2.strength = tex_f, "OBJECT", turb_drv, 0.10
    sub = bubble.modifiers.new("SmoothBubble", "SUBSURF"); sub.levels, sub.render_levels = 1, 1

    # Inner clean pressurized steam-white core seated strictly deep inside dome (z=-0.20, ZERO brown top leak!)
    bm_in = bmesh.new(); bmesh.ops.create_icosphere(bm_in, subdivisions=4, radius=0.62, matrix=Matrix.Translation((0.0, 0.0, -0.22)) @ Matrix.Diagonal((1.0, 0.88, 0.76, 1.0)))
    bubble_core = BUB.make_smooth_vfx_mesh("VFX_Gas_Bubble_Core", bm_in, mats.get("gas_bubble_core", mats["gas_bubble"]), col, bubble)
    dc = bubble_core.modifiers.new("CoreChurn", "DISPLACE")
    dc.texture, dc.texture_coords, dc.texture_coords_object, dc.strength = tex_c, "OBJECT", turb_drv, 0.16

    # V2.5 (0975): Soft outer cavitation mist halo STRICTLY clamped below curved keel (geom KeelPress + shader HaloKeelMaxZ clip!)
    bm_hl = bmesh.new(); bmesh.ops.create_icosphere(bm_hl, subdivisions=4, radius=1.12, matrix=Matrix.Translation((0.0, 0.0, -0.14)) @ Matrix.Diagonal((1.06, 0.92, 0.86, 1.0)))
    for v in bm_hl.verts:
        if v.co.z > 0.36:
            v.co.z = 0.36 + (v.co.z - 0.36) * 0.12 - 0.08 * (v.co.x * v.co.x)
    bubble_halo = BUB.make_smooth_vfx_mesh("VFX_Gas_Bubble_Halo", bm_hl, mats.get("gas_bubble_halo", mats["gas_bubble"]), col, bubble)
    dh = bubble_halo.modifiers.new("HaloChurn", "DISPLACE")
    dh.texture, dh.texture_coords, dh.texture_coords_object, dh.strength = tex_c, "OBJECT", turb_drv, 0.22

    # 280 smooth UV 16x12 micro-bubbles in organic side-peeling clusters strictly clamped below hogged keel!
    bm_sw = bmesh.new()
    sw_centers: list[tuple[float, float, float, float]] = []
    for ci in range(28):
        h1, h2, h3 = BUB.hash01(ci * 1.43 + 0.5), BUB.hash01(ci * 3.19 + 1.7), BUB.hash01(ci * 5.71 + 2.3)
        ang = 2.0 * math.pi * h1
        rad = 10.2 + 5.4 * (h3 ** 0.75)
        cx = rad * math.cos(ang)
        cy = max(-1.2, rad * 0.55 * math.sin(ang) + 0.6)
        cz = C.lerp(-14.5, -2.4, h2 ** 0.85)
        sw_centers.append((cx, cy, cz, 0.95 + 1.10 * BUB.hash01(ci * 8.27)))
    BUB.add_micro_bubble_clusters(
        bm_sw, sw_centers, per_cluster=10, r_min=0.018, r_max=0.068, seed_base=975.0,
        z_max_fn=lambda x: -1.45 - 0.18 * max(0.0, abs(x) - 8.0),
        y_min_near_top=-0.4, top_band_m=2.5,
    )
    swarm = BUB.make_smooth_vfx_mesh("VFX_Bubble_Swarm", bm_sw, mats["subsea_micro_bubble"], col, None)

    # Clean white-cyan boiling keel-contact foam collar seated strictly beneath keel (ZERO orange/brown top smudge!)
    bm_kf = bmesh.new()
    for i in range(18):
        a = 2.0 * math.pi * (i / 18.0) + 0.22 * math.sin(i * 3.1)
        rr = 0.48 + 0.36 * BUB.hash01(i * 19.7 + 0.5)
        bmesh.ops.create_icosphere(
            bm_kf, subdivisions=2, radius=0.18 + 0.10 * ((i % 3) / 2.0),
            matrix=Matrix.Translation((rr * math.cos(a), rr * 0.54 * math.sin(a) + 0.1, -0.22 - 0.10 * (i % 2))) @ Matrix.Diagonal((1.45, 0.95, 0.44, 1.0)),
        )
    keel_foam = BUB.make_smooth_vfx_mesh("VFX_Bubble_KeelFoam", bm_kf, mats["gas_bubble_halo"], col, None)
    kf_d = keel_foam.modifiers.new("KeelFoamChurn", "DISPLACE")
    kf_d.texture, kf_d.texture_coords, kf_d.texture_coords_object, kf_d.strength = tex_c, "OBJECT", turb_drv, 0.26

    blast_root = local_roots.get("blast") or local_roots.get("bubble")
    gl_nodes = [m.node_tree.nodes.get("BubbleGlow") for m in (mats.get("gas_bubble"), mats.get("gas_bubble_core")) if m and m.node_tree]
    halo_mat = mats.get("gas_bubble_halo")
    hl_z_nd = halo_mat.node_tree.nodes.get("HaloKeelMaxZ") if halo_mat and halo_mat.node_tree else None
    hl_h_nd = halo_mat.node_tree.nodes.get("HaloHogDrop") if halo_mat and halo_mat.node_tree else None
    raw_kfs = SA.collect_adaptive_keyframes(
        total_frames=end_f, base_step=5,
        dense_windows=((det_f, det_f + 36), (C.EV["bubble_heave_peak"] - 8, C.EV["bubble_heave_peak"] + 16)),
    )
    for fi in sorted({det_f} | {f for f in raw_kfs if f >= det_f}):
        ff = float(fi); st = C.gas_bubble_state(ff)
        r, ob, cu = float(st["radius_m"]), float(st["oblate_z"]), float(st["collapse_u"])
        press_u = C.smoothstep(820.0, 955.0, ff) * (1.0 - cu); top_loc = C.lerp(1.06, 0.66, press_u)
        keel_z = _midships_keel_z(ff)
        cz = (keel_z - 0.22) - top_loc * r * ob
        bubble.location, bubble.scale = Vector((0.0, 0.3, cz)), Vector((r, r * 0.92, r * ob))
        bubble.keyframe_insert("location", frame=fi); bubble.keyframe_insert("scale", frame=fi)
        sk_press.value, sk_tor.value = press_u, cu
        sk_press.keyframe_insert("value", frame=fi); sk_tor.keyframe_insert("value", frame=fi)
        kf_r = r * (0.44 + 0.48 * press_u) * (1.0 - 0.55 * cu)
        keel_foam.location, keel_foam.scale = Vector((0.0, 0.3, keel_z - 0.55)), Vector((kf_r, kf_r * 0.76, 1.6 + 0.9 * press_u))
        keel_foam.keyframe_insert("location", frame=fi); keel_foam.keyframe_insert("scale", frame=fi)
        for gn in gl_nodes:
            if gn is not None:
                gn.outputs[0].default_value = float(st["glow"]) * (1.0 - C.smoothstep(850.0, 945.0, ff))
                gn.outputs[0].keyframe_insert("default_value", frame=fi)
        if hl_z_nd is not None:
            hl_z_nd.outputs[0].default_value = keel_z - 0.22
            hl_z_nd.outputs[0].keyframe_insert("default_value", frame=fi)
        if hl_h_nd is not None:
            hl_h_nd.outputs[0].default_value = 0.0049 * float(C.ship_hull_state(ff)["hog_u"])
            hl_h_nd.outputs[0].keyframe_insert("default_value", frame=fi)
        t_s = (fi - det_f) / float(C.FPS)
        turb_drv.location = Vector((0.35 * math.sin(t_s * 1.1), 0.35 * math.cos(t_s * 0.9), -1.3 * t_s))
        turb_drv.keyframe_insert("location", frame=fi)
        swarm.location = Vector((0.0, 0.4, keel_z - 0.35))
        swarm.keyframe_insert("location", frame=fi)
        if blast_root is not None:
            blast_root.location = Vector((0.0, 0.0, cz)); blast_root.keyframe_insert("location", frame=fi)

    for o in (bubble, bubble_core, bubble_halo, keel_foam, swarm):
        SA.keyframe_visibility(o, [(det_f + 22, 1175)], total_frames=C.TOTAL_FRAMES)
    return {"bubble": bubble, "bubble_core": bubble_core, "bubble_halo": bubble_halo, "keel_foam": keel_foam, "swarm": swarm, "turb_driver": turb_drv, "toroid_key": sk_tor}


def _build_collapse_toroid_and_inflow(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """V2.4 (1290 LOCKED — 100% untouched <=f1358!): Torus cleanly finishes fade at f=1414 before 1440 water hammer."""
    t0, t1 = 1130, 1414
    bm_tor = BUB.build_imploding_vortex_bm(64, 36)
    torus = BUB.make_smooth_vfx_mesh("VFX_Collapse_Torus", bm_tor, mats["toroid_froth"], col, None)
    vdrv = bpy.data.objects.new("VFX_Vortex_TurbDriver", None)
    vdrv.hide_render = vdrv.hide_viewport = True; col.objects.link(vdrv)
    vtex = bpy.data.textures.new("Tex_Vortex_Froth", type="CLOUDS"); vtex.noise_scale, vtex.noise_depth = 0.52, 4
    vdisp = torus.modifiers.new("VortexChurn", "DISPLACE")
    vdisp.texture, vdisp.texture_coords, vdisp.texture_coords_object, vdisp.strength = vtex, "OBJECT", vdrv, 0.36
    sub = torus.modifiers.new("SmoothTorus", "SUBSURF"); sub.levels, sub.render_levels = 1, 1

    bm_bud = bmesh.new(); uv_b = bm_bud.loops.layers.uv.new("UVMap")
    b_rings = []
    for iz in range(18):
        uz = iz / 17.0
        rb = C.lerp(0.14, 0.42, math.sin(uz * math.pi * 0.72)) * (1.0 - 0.35 * (uz ** 2.2))
        b_rings.append([bm_bud.verts.new((rb * math.cos(2.0 * math.pi * ir / 24), rb * 0.85 * math.sin(2.0 * math.pi * ir / 24), -1.15 + 1.35 * uz)) for ir in range(24)])
    _skin_rings_uv(bm_bud, uv_b, b_rings)
    jet_bud = BUB.make_smooth_vfx_mesh("VFX_Collapse_JetBud", bm_bud, mats["water_hammer_jet"], col, torus)

    bm_st = bmesh.new()
    st_centers: list[tuple[float, float, float, float]] = []
    for ci in range(28):
        h1, h2, h3 = BUB.hash01(ci * 1.618 + 0.3), BUB.hash01(ci * 2.718 + 1.1), BUB.hash01(ci * 3.141 + 2.7)
        th = 2.0 * math.pi * h1
        rr = 0.55 + 1.15 * (h2 ** 0.78)
        cx = rr * math.cos(th)
        cy = max(-0.15, rr * 0.65 * math.sin(th) + 0.25)
        cz = C.lerp(-1.25, -0.15, h3)
        st_centers.append((cx, cy, cz, 0.20 + 0.16 * BUB.hash01(ci * 5.77)))
    BUB.add_micro_bubble_clusters(
        bm_st, st_centers, per_cluster=10, r_min=0.0032, r_max=0.0115, seed_base=1290.0,
        z_max_fn=lambda _x: 0.08, y_min_near_top=-0.05, top_band_m=0.45,
    )
    bubble_streams = BUB.make_smooth_vfx_mesh("VFX_Collapse_BubbleStreams", bm_st, mats["subsea_micro_bubble"], col, None)

    for fi in sorted(set(range(t0, t1 + 1, 5)) | {t0, 1290, C.EV["water_hammer_jet"], t1}):
        ff = float(fi); keel_z = _midships_keel_z(ff)
        u_grow = C.smoothstep(t0, 1285.0, ff)
        u_diss = 1.0 - C.smoothstep(1358.0, float(t1), ff)
        rt = C.lerp(7.6, 8.8, u_grow) * (0.42 + 0.58 * u_diss)
        pz = C.lerp(0.76, 0.64, u_grow)
        zt = min(keel_z - 0.68 * rt * pz - 0.85, keel_z - 4.8)
        torus.location, torus.scale = Vector((0.0, 0.5, zt)), Vector((rt, rt * 0.84, rt * pz))
        torus.rotation_euler = Euler((0.18 + 0.08 * math.sin((ff - t0) * 0.04), -0.07, (ff - t0) * 0.032), "XYZ")
        torus.keyframe_insert("location", frame=fi); torus.keyframe_insert("scale", frame=fi); torus.keyframe_insert("rotation_euler", frame=fi)

        in_u = C.smoothstep(t0, 1290.0, ff) * (1.0 - C.smoothstep(1355.0, 1410.0, ff))
        s_xy = 6.2 + 2.2 * in_u
        bubble_streams.location = Vector((0.0, 0.6, keel_z - 1.65))
        bubble_streams.scale = Vector((s_xy, s_xy * 0.78, 4.4 + 1.4 * in_u))
        bubble_streams.rotation_euler = Euler((0.0, 0.0, -(ff - t0) * 0.040), "XYZ")
        bubble_streams.keyframe_insert("location", frame=fi); bubble_streams.keyframe_insert("scale", frame=fi); bubble_streams.keyframe_insert("rotation_euler", frame=fi)
        vdrv.location = Vector((0.0, 0.0, -2.4 * ((ff - t0) / float(C.FPS)))); vdrv.keyframe_insert("location", frame=fi)

    SA.keyframe_visibility(torus, [(t0, t1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(jet_bud, [(1215, 1368)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(bubble_streams, [(t0 + 6, 1410)], total_frames=C.TOTAL_FRAMES)
    return {"torus": torus, "jet_bud": jet_bud, "bubble_streams": bubble_streams}


def _build_water_hammer_and_spray(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """V2.5 (1440): Wide soft collapsing vortex base -> flared vertical water-hammer jet -> dense boiling keel-hugging mushroom splash crown!"""
    j0, j1 = int(C.EV["water_hammer_jet"]) - 4, 1620
    # 1. Flared vertical water-hammer column rising smoothly out of wide collapsing vortex base (ZERO icicle point & ZERO un-flared pipe!)
    bm_jet = bmesh.new(); uv_j = bm_jet.loops.layers.uv.new("UVMap")
    sr, sz = 40, 40; rings = []
    for iz in range(sz + 1):
        uz = iz / float(sz)
        base_flare = 0.56 * ((1.0 - C.smoothstep(0.0, 0.34, uz)) ** 1.45)
        top_flare = 0.94 * (C.smoothstep(0.70, 1.0, uz) ** 1.65)
        base_r = (0.46 + base_flare + top_flare) * (1.0 + 0.08 * math.sin(uz * 16.0))
        row = []
        for ir in range(sr):
            ang = 2.0 * math.pi * ir / float(sr)
            flute = 1.0 + 0.16 * math.sin(6.0 * ang + uz * 4.0) + 0.09 * math.cos(10.0 * ang - uz * 2.6)
            z_off = (1.0 - C.smoothstep(0.0, 0.25, uz)) * (0.04 * math.sin(5.0 * ang))
            row.append(bm_jet.verts.new((base_r * flute * math.cos(ang), base_r * flute * 0.84 * math.sin(ang), uz + z_off)))
        rings.append(row)
    _skin_rings_uv(bm_jet, uv_j, rings)
    jet = BUB.make_smooth_vfx_mesh("VFX_WaterHammer_Jet", bm_jet, mats.get("water_hammer_column", mats["water_hammer_jet"]), col, None)
    jet_drv = bpy.data.objects.new("VFX_Jet_TurbDriver", None)
    jet_drv.hide_render = jet_drv.hide_viewport = True; col.objects.link(jet_drv)
    jtex = bpy.data.textures.new("Tex_WaterHammer_Turbulence", type="CLOUDS"); jtex.noise_scale, jtex.noise_depth = 0.56, 4
    jdisp = jet.modifiers.new("JetChurn", "DISPLACE"); jdisp.texture, jdisp.texture_coords, jdisp.texture_coords_object, jdisp.strength = jtex, "OBJECT", jet_drv, 0.24
    sub_j = jet.modifiers.new("SmoothJet", "SUBSURF"); sub_j.levels, sub_j.render_levels = 1, 1

    # 2. Dense boiling curved mushrooming radial splash skirt RIGHT UP AGAINST sagging keel underside (z = keel_bottom(x))!
    bm_sh = bmesh.new(); uv_sh = bm_sh.loops.layers.uv.new("UVMap")
    sh_rings = []
    v_tan = math.tan(math.radians(9.5))
    for irad in range(30):
        ur = irad / 29.0  # 0 at impact core right against keel -> 1 at outer curling mushroom tips
        rad = C.lerp(0.65, 17.8, ur ** 0.86)
        row = []
        for ia in range(44):
            ang = 2.0 * math.pi * ia / 44.0
            flute = 1.0 + 0.17 * math.sin(5.0 * ang + ur * 2.5) + 0.10 * math.cos(9.0 * ang - ur * 1.9)
            px = rad * flute * math.cos(ang)
            py = rad * flute * 0.54 * math.sin(ang)
            # Hug sagging V-keel underside tightly across inner crown (ur=0..0.52), then billow & curl downward at outer tips!
            keel_slope = (math.hypot(px, 5.5) - 5.5) * v_tan * 0.82
            hug_billow = -0.10 - 0.52 * (ur ** 1.3) - 2.65 * (max(0.0, ur - 0.34) ** 1.75)
            curl_wave = -0.68 * math.sin(ur * math.pi) * (0.65 + 0.35 * math.sin(6.0 * ang + 0.4))
            row.append(bm_sh.verts.new((px, py, keel_slope + hug_billow + curl_wave)))
        sh_rings.append(row)
    _skin_rings_uv(bm_sh, uv_sh, sh_rings)
    spray_sheath = BUB.make_smooth_vfx_mesh("VFX_WaterHammer_SpraySheath", bm_sh, mats["spray_breakup"], col, None)
    shdisp = spray_sheath.modifiers.new("SheathChurn", "DISPLACE"); shdisp.texture, shdisp.texture_coords, shdisp.texture_coords_object, shdisp.strength = jtex, "OBJECT", jet_drv, 0.58
    shsub = spray_sheath.modifiers.new("SmoothSheath", "SUBSURF"); shsub.levels, shsub.render_levels = 1, 1

    # 3. Wide, soft collapsing vortex base collar around jet root (eliminates sharp downward icicle point!)
    base_collar = BUB.make_smooth_vfx_mesh("VFX_WaterHammer_BaseCollar", BUB.build_vortex_collar_bm(), mats.get("presnap_churn", mats["toroid_froth"]), col, None)
    bc_d = base_collar.modifiers.new("CollarChurn", "DISPLACE"); bc_d.texture, bc_d.texture_coords, bc_d.texture_coords_object, bc_d.strength = jtex, "OBJECT", jet_drv, 0.72
    bc_s = base_collar.modifiers.new("SmoothCollar", "SUBSURF"); bc_s.levels, bc_s.render_levels = 1, 1

    # 4. 260 smooth UV 16x12 micro-bubbles in radial under-keel splash clusters & lower jet vortex wake
    bm_dr = bmesh.new()
    dr_centers: list[tuple[float, float, float, float]] = []
    for ci in range(26):
        h1, h2, h3 = BUB.hash01(ci * 1.37 + 4.1), BUB.hash01(ci * 3.11 + 7.3), BUB.hash01(ci * 5.29 + 2.9)
        ang = h2 * 2.0 * math.pi
        if ci < 16:
            rad = 2.6 + 13.0 * (h1 ** 0.78)
            cx = rad * math.cos(ang)
            cy = max(-0.8, rad * 0.48 * math.sin(ang) + 0.8)
            cz = (math.hypot(cx, 5.5) - 5.5) * v_tan * 0.75 - 1.4 - 2.6 * (h1 ** 1.15)
        else:
            rad = 1.4 + 4.2 * h1
            cx, cy = rad * math.cos(ang), rad * 0.55 * math.sin(ang) + 0.4
            cz = C.lerp(-14.2, -3.4, h3)
        dr_centers.append((cx, cy, cz, 0.75 + 0.85 * BUB.hash01(ci * 8.43)))
    BUB.add_micro_bubble_clusters(
        bm_dr, dr_centers, per_cluster=10, r_min=0.016, r_max=0.058, seed_base=1440.0,
        z_max_fn=lambda x: (math.hypot(x, 5.5) - 5.5) * v_tan * 0.75 - 0.65,
        y_min_near_top=-0.2, top_band_m=2.2,
    )
    droplets = BUB.make_smooth_vfx_mesh("VFX_Surface_SprayDroplets", bm_dr, mats["subsea_micro_bubble"], col, None)

    for fi in sorted(set(range(j0, j1 + 1, 4)) | {j0, C.EV["water_hammer_jet"], 1440, C.EV["hull_whip_impact"], j1}):
        ff = float(fi); st, keel_z = C.water_hammer_jet_state(ff), _midships_keel_z(ff)
        base_z, tip_z = keel_z - 13.6, min(float(st["tip_z"]), keel_z + 0.08)
        h, r = max(2.8, tip_z - base_z), max(1.15, float(st["radius_m"]))
        jet.location, jet.scale = Vector((0.0, 0.5, base_z)), Vector((r * 0.94, r * 0.80, h))
        jet.keyframe_insert("location", frame=fi); jet.keyframe_insert("scale", frame=fi)

        u_sk = C.smoothstep(j0 + 20.0, j0 + 92.0, ff) * (1.0 - 0.35 * C.smoothstep(1510.0, float(j1), ff))
        spray_sheath.location = Vector((0.0, 0.5, keel_z + 0.14))
        spray_sheath.scale = Vector((0.52 + 0.64 * u_sk, 0.52 + 0.54 * u_sk, 0.62 + 0.44 * u_sk))
        spray_sheath.rotation_euler = Euler((0.0, 0.0, (ff - j0) * 0.010), "XYZ")
        spray_sheath.keyframe_insert("location", frame=fi); spray_sheath.keyframe_insert("scale", frame=fi); spray_sheath.keyframe_insert("rotation_euler", frame=fi)

        u_bc = C.smoothstep(float(j0), float(j0 + 48), ff) * (1.0 - C.smoothstep(1475.0, 1555.0, ff))
        base_collar.location = Vector((0.0, 0.6, base_z + 1.4))
        base_collar.scale = Vector((0.88 + 0.32 * u_bc, 0.82 + 0.26 * u_bc, 0.78 + 0.28 * u_bc))
        base_collar.rotation_euler = Euler((0.0, 0.0, -(ff - j0) * 0.016), "XYZ")
        base_collar.keyframe_insert("location", frame=fi); base_collar.keyframe_insert("scale", frame=fi); base_collar.keyframe_insert("rotation_euler", frame=fi)
        jet_drv.location = Vector((0.0, 0.0, -7.2 * ((fi - j0) / float(C.FPS)))); jet_drv.keyframe_insert("location", frame=fi)

        u_dr = C.clamp((ff - j0) / 135.0, 0.0, 1.0)
        dr_xy = C.lerp(0.65, 1.14, u_dr ** 0.72)
        droplets.location = Vector((0.0, 0.6, keel_z - 0.35))
        droplets.scale = Vector((dr_xy, dr_xy * 0.85, 0.78 + 0.25 * u_dr))
        droplets.keyframe_insert("location", frame=fi); droplets.keyframe_insert("scale", frame=fi)

    SA.keyframe_visibility(jet, [(j0, j1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(spray_sheath, [(j0 + 18, j1 - 10)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(base_collar, [(j0, 1555)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(droplets, [(j0, j1)], total_frames=C.TOTAL_FRAMES)
    return {"jet": jet, "spray_sheath": spray_sheath, "base_collar": base_collar, "droplets": droplets, "jet_driver": jet_drv}


def build_bubble_collapse_and_jet_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    return {
        "gas_bubble": _build_gas_bubble_and_swarm(col, mats, local_roots),
        "collapse_toroid": _build_collapse_toroid_and_inflow(col, mats),
        "water_hammer": _build_water_hammer_and_spray(col, mats),
        "presnap_churn": BUB.build_presnap_churn_vfx(col, mats),
    }
