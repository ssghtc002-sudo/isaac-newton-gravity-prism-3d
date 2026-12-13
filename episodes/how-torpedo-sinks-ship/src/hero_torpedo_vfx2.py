"""hero_torpedo_vfx2.py — Keel-Seated Gas Bubble, Vortex Cloud + 8 Cyan Inflow Arrows, Feathered Jet & Breach Foam (<= 345 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import studio_animation as SA
import torpedo_contract as C


def _midships_keel_z(f: float) -> float:
    """Exact world Z of midships destroyer keel bottom (matches hero_warship.py HogArch +3.40 & SagWhip -3.80)."""
    st = C.ship_hull_state(f)
    return C.SHIP_KEEL_Z + float(st["heave_z"]) + 3.40 * float(st["hog_u"]) - 3.80 * float(st["sag_u"])


def _make_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any = None) -> Any:
    mesh = bpy.data.meshes.new(name)
    if mat is not None: mesh.materials.append(mat)
    bm.to_mesh(mesh); bm.free()
    for poly in mesh.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False
    if parent is not None: obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_torus_bm(ring_r: float, tube_r: float, segs: int, t_segs: int, twist: float = 0.0) -> Any:
    bm, loops = bmesh.new(), []
    for s in range(segs):
        th = 2.0 * math.pi * s / segs; ct, st = math.cos(th), math.sin(th)
        asym = 1.0 + 0.16 * math.sin(2.0 * th + 0.7) + 0.11 * math.cos(3.0 * th - 1.2)
        loop = []
        for t in range(t_segs):
            ph = 2.0 * math.pi * t / t_segs
            ridge = asym * (1.0 + 0.24 * math.sin(5.0 * ph + twist * th) * math.cos(3.0 * th - ph))
            rr = ring_r * (1.0 + 0.10 * math.cos(2.0 * th)) + tube_r * ridge * math.cos(ph)
            loop.append(bm.verts.new((rr * ct, rr * st, tube_r * ridge * math.sin(ph))))
        loops.append(loop)
    for s in range(segs):
        s2 = (s + 1) % segs
        for t in range(t_segs):
            t2 = (t + 1) % t_segs
            bm.faces.new((loops[s][t], loops[s2][t], loops[s2][t2], loops[s][t2]))
    return bm


def _build_gas_bubble_and_swarm(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Keel-seated mercury-teal gas bubble (strictly BELOW keel_z - 0.15!) + 14 clustered multi-scale bubble plumes."""
    det_f, end_f = int(C.EV["warhead_detonate"]), 1410
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    bubble = _make_mesh("VFX_Gas_Bubble", bm, mats["gas_bubble"], col, None); bubble.location = Vector(C.DET_POS)
    bubble.shape_key_add(name="Basis", from_mix=False)
    sk_press, sk_tor = bubble.shape_key_add(name="KeelPress", from_mix=False), bubble.shape_key_add(name="ToroidCollapse", from_mix=False)
    for idx, v in enumerate(bubble.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        top_flat = z if z < 0.36 else 0.36 + (z - 0.36) * 0.30
        flank = 1.0 + 0.22 * math.exp(-((z - 0.22) ** 2) / 0.26)
        sk_press.data[idx].co = Vector((x * flank, y * flank, top_flat))
        dimple, flare = math.exp(-(x * x + y * y) / 0.28), 1.0 + 0.40 * math.exp(-((z + 0.05) ** 2) / 0.36)
        sk_tor.data[idx].co = Vector((x * flare, y * flare, (z + 1.35 * dimple * max(0.0, 0.55 - z)) * 0.78))

    turb_drv = bpy.data.objects.new("VFX_Bubble_TurbDriver", None)
    turb_drv.hide_render = turb_drv.hide_viewport = True; col.objects.link(turb_drv)
    tex = bpy.data.textures.new("Tex_GasBubble_Churn", type="CLOUDS"); tex.noise_scale, tex.noise_depth = 0.62, 4
    disp = bubble.modifiers.new("BubbleChurn", "DISPLACE")
    disp.texture, disp.texture_coords, disp.texture_coords_object, disp.strength = tex, "OBJECT", turb_drv, 0.24
    sub = bubble.modifiers.new("SmoothBubble", "SUBSURF"); sub.levels, sub.render_levels = 1, 1

    # Multi-lobe turbulent subsea detonation core strictly clamped beneath keel (f=772..884)
    bm_ml = bmesh.new()
    for ox, oy, oz, rad_l in ((0.0, 0.0, 0.0, 0.78), (0.48, -0.22, 0.08, 0.56), (-0.50, 0.18, -0.14, 0.56), (0.18, 0.42, 0.10, 0.50), (-0.22, -0.38, -0.20, 0.50)):
        bmesh.ops.create_icosphere(bm_ml, subdivisions=4, radius=rad_l, matrix=Matrix.Translation((ox, oy, oz)))
    multi_lobe = _make_mesh("VFX_Blast_MultiLobeCore", bm_ml, mats["subsea_blast"], col, None); multi_lobe.location = Vector(C.DET_POS)
    mdisp = multi_lobe.modifiers.new("LobeChurn", "DISPLACE")
    mdisp.texture, mdisp.texture_coords, mdisp.texture_coords_object, mdisp.strength = tex, "OBJECT", turb_drv, 0.30
    msub = multi_lobe.modifiers.new("SmoothLobe", "SUBSURF"); msub.levels, msub.render_levels = 1, 1

    # 14 clustered multi-scale churning bubble plumes hugging cavity flanks (ZERO sparse polka-dot beads!)
    bm_sw = bmesh.new()
    for p_idx in range(14):
        th_p, r_p = 2.0 * math.pi * (p_idx / 14.0) + 0.22 * math.sin(p_idx * 2.7), 7.8 + 3.8 * ((math.sin(p_idx * 17.3 + 0.9) * 43758.5) % 1.0)
        for j in range(26):
            idx = p_idx * 26 + j; u_h = j / 25.0
            h1, h2 = (math.sin(idx * 12.9898 + 1.1) * 43758.5453) % 1.0, (math.sin(idx * 78.233 + 2.3) * 43758.5453) % 1.0
            h3, h4 = (math.sin(idx * 39.425 + 3.7) * 43758.5453) % 1.0, (math.sin(idx * 93.117 + 5.1) * 43758.5453) % 1.0
            ang, rad = th_p + 0.28 * math.sin(u_h * 5.0 + p_idx) + 0.22 * (h1 - 0.5), r_p + (1.2 + 2.4 * u_h) * (h2 - 0.45)
            px = rad * math.cos(ang)
            py = rad * 0.66 * math.sin(ang) + (1.8 if abs(px) < 9.5 and rad * math.sin(ang) < -3.2 else 0.0)
            pz, rb = C.lerp(-14.5, -5.8, u_h) + 0.85 * (h3 - 0.5), 0.035 + 0.24 * (h4 ** 2.1) * (1.0 - 0.30 * u_h)
            bmesh.ops.create_icosphere(bm_sw, subdivisions=1, radius=rb, matrix=Matrix.Translation((px, py, pz)))
    swarm = _make_mesh("VFX_Bubble_Swarm", bm_sw, mats["cavitation_bubble"], col, None)

    # Keel-contact micro-bubble foam collar wrapping around arched keel-bubble seam
    bm_kf = bmesh.new()
    for i in range(18):
        a = 2.0 * math.pi * (i / 18.0) + 0.18 * math.sin(i * 3.1)
        rr = 0.56 + 0.34 * ((math.sin(i * 19.7 + 0.5) * 43758.5) % 1.0)
        bmesh.ops.create_icosphere(bm_kf, subdivisions=2, radius=0.22 + 0.12 * ((i % 3) / 2.0),
                                   matrix=Matrix.Translation((rr * math.cos(a), rr * 0.62 * math.sin(a), -0.06 - 0.12 * (i % 2))) @ Matrix.Diagonal((1.4, 1.1, 0.55, 1.0)))
    keel_foam = _make_mesh("VFX_Bubble_KeelFoam", bm_kf, mats["spray_breakup"], col, None)
    kf_d = keel_foam.modifiers.new("KeelFoamChurn", "DISPLACE"); kf_d.texture, kf_d.texture_coords, kf_d.texture_coords_object, kf_d.strength = tex, "OBJECT", turb_drv, 0.24

    blast_root = local_roots.get("blast") or local_roots.get("bubble")
    fl_node = mats["subsea_blast"].node_tree.nodes.get("FlashIntensity") if mats.get("subsea_blast") else None
    gl_node = mats["gas_bubble"].node_tree.nodes.get("BubbleGlow") if mats.get("gas_bubble") else None
    raw_kfs = SA.collect_adaptive_keyframes(
        total_frames=end_f, base_step=5,
        dense_windows=((det_f, det_f + 36), (C.EV["bubble_heave_peak"] - 8, C.EV["bubble_heave_peak"] + 16), (C.EV["water_hammer_jet"] - 24, C.EV["water_hammer_jet"] + 20)),
    )
    for fi in sorted({det_f} | {f for f in raw_kfs if f >= det_f}):
        ff = float(fi); st = C.gas_bubble_state(ff)
        r, ob, cu = float(st["radius_m"]), float(st["oblate_z"]), float(st["collapse_u"])
        press_u = C.smoothstep(820.0, 955.0, ff) * (1.0 - cu); top_loc = C.lerp(1.06, 0.64, press_u)
        keel_z = _midships_keel_z(ff)
        cz = (keel_z + 0.55) - top_loc * r * ob
        bubble.location, bubble.scale = Vector((0.0, 0.0, cz)), Vector((r, r, r * ob))
        bubble.keyframe_insert("location", frame=fi); bubble.keyframe_insert("scale", frame=fi)
        sk_press.value, sk_tor.value = press_u, cu
        sk_press.keyframe_insert("value", frame=fi); sk_tor.keyframe_insert("value", frame=fi)
        kf_r = r * (0.45 + 0.52 * press_u) * (1.0 - 0.55 * cu)
        keel_foam.location, keel_foam.scale = Vector((0.0, 0.0, keel_z - 0.25)), Vector((kf_r, kf_r * 0.86, 2.2 + 1.4 * press_u))
        keel_foam.keyframe_insert("location", frame=fi); keel_foam.keyframe_insert("scale", frame=fi)
        u_ml = C.clamp((ff - det_f) / 112.0, 0.0, 1.0)
        r_ml = min(r * 0.86, 2.0 + 9.5 * (u_ml ** 0.44)) * (1.0 - 0.45 * C.smoothstep(0.55, 1.0, u_ml))
        multi_lobe.location, multi_lobe.scale = Vector((0.0, 0.0, min(keel_z - 0.25 - r_ml * 0.86, cz))), Vector((r_ml * 1.12, r_ml * 0.96, r_ml * 0.80))
        multi_lobe.rotation_euler = Euler((0.18 * u_ml, -0.14 * u_ml, u_ml * 1.45), "XYZ")
        multi_lobe.keyframe_insert("location", frame=fi); multi_lobe.keyframe_insert("scale", frame=fi); multi_lobe.keyframe_insert("rotation_euler", frame=fi)
        if fl_node is not None: fl_node.outputs[0].default_value = max(0.16, C.detonation_flash_intensity(ff) * 1.12); fl_node.outputs[0].keyframe_insert("default_value", frame=fi)
        if gl_node is not None: gl_node.outputs[0].default_value = float(st["glow"]); gl_node.outputs[0].keyframe_insert("default_value", frame=fi)
        t_s = (fi - det_f) / float(C.FPS)
        turb_drv.location = Vector((0.35 * math.sin(t_s * 1.1), 0.35 * math.cos(t_s * 0.9), -1.3 * t_s)); turb_drv.keyframe_insert("location", frame=fi)
        swarm.location = Vector((0.0, 0.0, -1.2 + 3.6 * C.smoothstep(det_f, end_f, ff))); swarm.keyframe_insert("location", frame=fi)
        if blast_root is not None: blast_root.location = Vector((0.0, 0.0, cz)); blast_root.keyframe_insert("location", frame=fi)

    SA.keyframe_visibility(bubble, [(det_f + 16, 1175)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(keel_foam, [(det_f + 18, 1175)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(multi_lobe, [(det_f, det_f + 112)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(swarm, [(det_f + 20, 1620)], total_frames=C.TOTAL_FRAMES)
    return {"bubble": bubble, "keel_foam": keel_foam, "multi_lobe": multi_lobe, "swarm": swarm, "turb_driver": turb_drv, "toroid_key": sk_tor}


def _skin_rings_uv(bm: Any, uv_l: Any, rings: list[list[Any]]) -> None:
    nz, nr = len(rings) - 1, len(rings[0])
    for iz in range(nz):
        u0, u1 = iz / float(nz), (iz + 1) / float(nz)
        for ir in range(nr):
            ir2 = (ir + 1) % nr
            f = bm.faces.new((rings[iz][ir], rings[iz][ir2], rings[iz + 1][ir2], rings[iz + 1][ir]))
            for lp, uv in zip(f.loops, ((ir / nr, u0), ((ir + 1) / nr, u0), ((ir + 1) / nr, u1), (ir / nr, u1))):
                lp[uv_l].uv = uv


def _build_collapse_toroid_and_inflow(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """V2.2: Open collapsing vortex toroid exposing dark abyssal implosion void flanked by 12 curved cyan-white hydrostatic inflow ribbons."""
    t0, t1 = 1130, 1465
    torus = _make_mesh("VFX_Collapse_Torus", _build_torus_bm(1.12, 0.38, 64, 32, twist=5.0), mats["toroid_froth"], col, None)
    vdrv = bpy.data.objects.new("VFX_Vortex_TurbDriver", None)
    vdrv.hide_render = vdrv.hide_viewport = True; col.objects.link(vdrv)
    vtex = bpy.data.textures.new("Tex_Vortex_Froth", type="CLOUDS"); vtex.noise_scale, vtex.noise_depth = 0.40, 4
    vdisp = torus.modifiers.new("VortexChurn", "DISPLACE")
    vdisp.texture, vdisp.texture_coords, vdisp.texture_coords_object, vdisp.strength = vtex, "OBJECT", vdrv, 0.38
    sub = torus.modifiers.new("SmoothTorus", "SUBSURF"); sub.levels, sub.render_levels = 1, 1

    # 12 feathered cyan-white hydrostatic inflow ribbons curving violently inward from flanks into dark implosion void
    bm_rib = bmesh.new(); uv_r = bm_rib.loops.layers.uv.new("UVMap")
    for idx in range(12):
        th0 = 2.0 * math.pi * (idx / 12.0) + 0.14 * math.sin(idx * 2.1)
        z0 = -0.35 + 0.70 * ((idx % 3) / 2.0) - 0.15
        swirl = 0.65 if idx % 2 == 0 else -0.65
        n_seg = 16; row_a, row_b = [], []
        for s in range(n_seg + 1):
            u = s / float(n_seg)
            rr = C.lerp(2.15, 0.56, u ** 0.82)
            th = th0 + swirl * (u ** 1.35)
            zz = C.lerp(z0, -0.05, u) + 0.22 * math.sin(u * math.pi) * (1.0 if idx % 2 == 0 else -1.0)
            w = 0.16 * (0.45 + 0.55 * math.sin(u * math.pi)) * (1.0 - 0.55 * (u ** 2.0))
            cx, cy = rr * math.cos(th), rr * 0.72 * math.sin(th)
            row_a.append(bm_rib.verts.new((cx, cy, zz - w)))
            row_b.append(bm_rib.verts.new((cx, cy, zz + w)))
        for s in range(n_seg):
            u0, u1 = s / float(n_seg), (s + 1) / float(n_seg)
            f = bm_rib.faces.new((row_a[s], row_a[s + 1], row_b[s + 1], row_b[s]))
            for lp, uv in zip(f.loops, ((0.0, u0), (0.0, u1), (1.0, u1), (1.0, u0))): lp[uv_r].uv = uv
    inflow_ribbons = _make_mesh("VFX_Collapse_InflowRibbons", bm_rib, mats["spray_breakup"], col, None)
    rdisp = inflow_ribbons.modifiers.new("RibbonChurn", "DISPLACE")
    rdisp.texture, rdisp.texture_coords, rdisp.texture_coords_object, rdisp.strength = vtex, "OBJECT", vdrv, 0.14

    bm_void = bmesh.new(); bmesh.ops.create_icosphere(bm_void, subdivisions=4, radius=1.0)
    void_core = _make_mesh("VFX_Collapse_VoidCore", bm_void, mats["void_core"], col, None)
    vd = void_core.modifiers.new("VoidChurn", "DISPLACE"); vd.texture, vd.texture_coords, vd.texture_coords_object, vd.strength = vtex, "OBJECT", vdrv, 0.28
    vs = void_core.modifiers.new("SmoothVoid", "SUBSURF"); vs.levels, vs.render_levels = 1, 1

    for fi in sorted(set(range(t0, t1 + 1, 5)) | {t0, 1290, C.EV["water_hammer_jet"], 1440, t1}):
        ff = float(fi); keel_z = _midships_keel_z(ff)
        u_grow = C.smoothstep(t0, 1265.0, ff)
        u_diss = 1.0 - C.smoothstep(1370.0, t1, ff)
        rt = C.lerp(6.4, 9.2, u_grow) * (0.48 + 0.52 * u_diss)
        pancake_z = C.lerp(0.80, 0.62, u_grow)
        zt = min(keel_z - 0.50 * rt * pancake_z - 0.30, keel_z - 4.4)
        torus.location, torus.scale = Vector((0.0, 0.4, zt)), Vector((rt, rt * 0.88, rt * pancake_z))
        torus.rotation_euler = Euler((0.06 * math.sin((ff - t0) * 0.04), -0.05, (ff - t0) * 0.036), "XYZ")
        torus.keyframe_insert("location", frame=fi); torus.keyframe_insert("scale", frame=fi); torus.keyframe_insert("rotation_euler", frame=fi)

        in_u = C.smoothstep(t0, 1275.0, ff) * (1.0 - C.smoothstep(1348.0, 1385.0, ff))
        inflow_ribbons.location = Vector((0.0, -0.4, keel_z - 3.6))
        inflow_ribbons.scale = Vector((8.6 * (0.65 + 0.35 * in_u), 7.2 * (0.65 + 0.35 * in_u), 4.6 * (0.55 + 0.45 * in_u)))
        inflow_ribbons.rotation_euler = Euler((0.0, 0.0, -(ff - t0) * 0.042), "XYZ")
        inflow_ribbons.keyframe_insert("location", frame=fi); inflow_ribbons.keyframe_insert("scale", frame=fi); inflow_ribbons.keyframe_insert("rotation_euler", frame=fi)

        v_u = u_grow * (1.0 - C.smoothstep(1342.0, 1372.0, ff))
        void_core.location = Vector((0.0, -1.2, keel_z - 3.2))
        void_core.scale = Vector((6.2 * v_u, 4.4 * v_u, 3.6 * v_u))
        void_core.keyframe_insert("location", frame=fi); void_core.keyframe_insert("scale", frame=fi)
        vdrv.location = Vector((0.0, 0.0, -2.4 * ((ff - t0) / float(C.FPS)))); vdrv.keyframe_insert("location", frame=fi)

    SA.keyframe_visibility(torus, [(t0, t1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(inflow_ribbons, [(t0 + 8, 1385)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(void_core, [(1145, 1372)], total_frames=C.TOTAL_FRAMES)
    return {"torus": torus, "inflow_ribbons": inflow_ribbons, "void_core": void_core}


def _build_water_hammer_and_spray(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """V2.2: 2.2x wide translucent liquid hammer (rad~3.8m) rooted in collapsing toroid + 20m keel splash fan + motion-stretched spray streaks."""
    j0, j1 = int(C.EV["water_hammer_jet"]) - 4, 1640
    bm_jet = bmesh.new(); uv_j = bm_jet.loops.layers.uv.new("UVMap")
    sr, sz = 44, 40; rings = []
    for iz in range(sz + 1):
        uz = iz / float(sz)
        base_r = (0.76 + 0.28 * math.sin(uz * math.pi * 0.82) + 0.74 * (uz ** 3.8)) * (1.0 + 0.08 * math.sin(uz * 18.0))
        rings.append([
            bm_jet.verts.new((base_r * (1.0 + 0.14 * math.sin(7.0 * (2.0 * math.pi * ir / sr) + uz * 3.0)) * math.cos(2.0 * math.pi * ir / sr),
                              base_r * (1.0 + 0.14 * math.sin(7.0 * (2.0 * math.pi * ir / sr) + uz * 3.0)) * 0.84 * math.sin(2.0 * math.pi * ir / sr), uz))
            for ir in range(sr)
        ])
    _skin_rings_uv(bm_jet, uv_j, rings)
    jet = _make_mesh("VFX_WaterHammer_Jet", bm_jet, mats["water_hammer_jet"], col, None)
    jet_drv = bpy.data.objects.new("VFX_Jet_TurbDriver", None)
    jet_drv.hide_render = jet_drv.hide_viewport = True; col.objects.link(jet_drv)
    jtex = bpy.data.textures.new("Tex_WaterHammer_Turbulence", type="CLOUDS"); jtex.noise_scale, jtex.noise_depth = 0.65, 3
    jdisp = jet.modifiers.new("JetChurn", "DISPLACE"); jdisp.texture, jdisp.texture_coords, jdisp.texture_coords_object, jdisp.strength = jtex, "OBJECT", jet_drv, 0.22
    sub_j = jet.modifiers.new("SmoothJet", "SUBSURF"); sub_j.levels, sub_j.render_levels = 1, 1

    bm_sh = bmesh.new(); uv_sh = bm_sh.loops.layers.uv.new("UVMap")
    sh_rings = [
        [bm_sh.verts.new(((0.86 + 0.26 * (iz / 29.0) + 1.10 * ((iz / 29.0) ** 3.4)) * (1.0 + 0.18 * math.sin(6.0 * (2.0 * math.pi * ir / 40))) * math.cos(2.0 * math.pi * ir / 40),
                          (0.86 + 0.26 * (iz / 29.0) + 1.10 * ((iz / 29.0) ** 3.4)) * (1.0 + 0.18 * math.sin(6.0 * (2.0 * math.pi * ir / 40))) * 0.80 * math.sin(2.0 * math.pi * ir / 40), iz / 29.0))
         for ir in range(40)] for iz in range(30)
    ]
    _skin_rings_uv(bm_sh, uv_sh, sh_rings)
    spray_sheath = _make_mesh("VFX_WaterHammer_SpraySheath", bm_sh, mats["spray_breakup"], col, None)
    shdisp = spray_sheath.modifiers.new("SheathChurn", "DISPLACE"); shdisp.texture, shdisp.texture_coords, shdisp.texture_coords_object, shdisp.strength = jtex, "OBJECT", jet_drv, 0.28
    shsub = spray_sheath.modifiers.new("SmoothSheath", "SUBSURF"); shsub.levels, shsub.render_levels = 1, 1

    # 2. MASSIVE 20m horizontal whitewater impact spray fan blasting outward across crimson keel belly
    ftex = bpy.data.textures.new("Tex_Spray_FineCloud", type="CLOUDS"); ftex.noise_scale, ftex.noise_depth = 0.34, 4
    bm_col = bmesh.new(); uv_k = bm_col.loops.layers.uv.new("UVMap")
    cr_n, cz_n = 60, 44
    c_rings = [
        [bm_col.verts.new((
            (2.2 + 19.5 * ((iz / float(cz_n)) ** 0.66)) * (1.0 + 0.22 * math.sin(6.0 * (2.0 * math.pi * ir / cr_n) + 2.0 * (iz / float(cz_n))) + 0.12 * math.cos(10.0 * (2.0 * math.pi * ir / cr_n))) * math.cos(2.0 * math.pi * ir / cr_n),
            (1.8 + 10.2 * ((iz / float(cz_n)) ** 0.70)) * (1.0 + 0.18 * math.sin(6.0 * (2.0 * math.pi * ir / cr_n))) * math.sin(2.0 * math.pi * ir / cr_n),
            -0.08 - 3.0 * ((iz / float(cz_n)) ** 1.32) + 0.48 * math.sin(7.0 * (2.0 * math.pi * ir / cr_n)) * (iz / float(cz_n)),
        )) for ir in range(cr_n)] for iz in range(cz_n + 1)
    ]
    _skin_rings_uv(bm_col, uv_k, c_rings)
    splash_collar = _make_mesh("VFX_Keel_SplashCollar", bm_col, mats["spray_breakup"], col, None)
    sdisp = splash_collar.modifiers.new("SplashChurn", "DISPLACE"); sdisp.texture, sdisp.texture_coords, sdisp.texture_coords_object, sdisp.strength = ftex, "OBJECT", jet_drv, 0.38
    ssub = splash_collar.modifiers.new("SmoothCollar", "SUBSURF"); ssub.levels, ssub.render_levels = 1, 1

    # 3. Motion-stretched ballistic spray streaks + multi-scale irregular foam clusters (ZERO uniform polka-dot spheres!)
    bm_dr = bmesh.new()
    for i in range(220):
        h1, h2 = (math.sin(i * 12.9898 + 4.1) * 43758.5453) % 1.0, (math.sin(i * 78.233 + 7.3) * 43758.5453) % 1.0
        h3, h4 = (math.sin(i * 39.425 + 2.9) * 43758.5453) % 1.0, (math.sin(i * 93.117 + 6.7) * 43758.5453) % 1.0
        ang = h2 * 2.0 * math.pi
        rad = (2.2 + 18.0 * (h1 ** 0.65)) if i < 155 else (1.4 + 5.8 * (h1 ** 0.78))
        pz = (-10.6 + 2.4 * h3) if i < 155 else (-18.5 + 8.5 * h3)
        pos = Vector((rad * math.cos(ang), rad * 0.56 * math.sin(ang), pz))
        vel = Vector((math.cos(ang), 0.56 * math.sin(ang), -0.22 if i < 155 else 1.4)).normalized()
        rot_q = vel.to_track_quat("Z", "Y").to_matrix().to_4x4()
        w_st, l_st = 0.045 + 0.06 * h4, 0.55 + 1.05 * (h4 ** 1.2)
        bmesh.ops.create_icosphere(bm_dr, subdivisions=1, radius=1.0, matrix=Matrix.Translation(pos) @ rot_q @ Matrix.Diagonal((w_st, w_st, l_st, 1.0)))
    for c_i in range(65):
        h1, h2 = (math.sin(c_i * 19.3 + 1.4) * 43758.5453) % 1.0, (math.sin(c_i * 53.7 + 3.8) * 43758.5453) % 1.0
        h3 = (math.sin(c_i * 81.1 + 5.2) * 43758.5453) % 1.0
        ang = h2 * 2.0 * math.pi; rad = 2.4 + 16.8 * (h1 ** 0.68)
        cx, cy, cz_p = rad * math.cos(ang), rad * 0.54 * math.sin(ang), -10.8 + 2.0 * h3
        for k in range(3):
            ox, oy, oz = 0.35 * math.cos(k * 2.1 + c_i), 0.28 * math.sin(k * 2.1 + c_i), 0.16 * (k - 1)
            bmesh.ops.create_icosphere(bm_dr, subdivisions=1, radius=0.14 + 0.28 * ((h1 + k * 0.2) % 1.0), matrix=Matrix.Translation((cx + ox, cy + oy, cz_p + oz)))
    droplets = _make_mesh("VFX_Surface_SprayDroplets", bm_dr, mats["spray_breakup"], col, None)

    # 4. Sea-surface shock foam annulus at Z = WATERLINE_Z + 0.08 expanding on detonation
    bm_sr = bmesh.new(); uv_sr = bm_sr.loops.layers.uv.new("UVMap")
    sr_rings = [[bm_sr.verts.new((C.lerp(0.62, 1.0, iz / 2.0) * math.cos(2.0 * math.pi * ir / 48), C.lerp(0.62, 1.0, iz / 2.0) * math.sin(2.0 * math.pi * ir / 48), 0.0)) for ir in range(48)] for iz in range(3)]
    _skin_rings_uv(bm_sr, uv_sr, sr_rings)
    shock_ring = _make_mesh("VFX_Sea_ShockRing", bm_sr, mats["sea_shock_ring"], col, None)
    shock_ring.location = Vector((0.0, 0.0, C.WATERLINE_Z + 0.08))
    det0 = int(C.EV["warhead_detonate"])
    for fi in sorted(set(range(det0, det0 + 380, 12)) | {det0, 785, 975, det0 + 380}):
        r_sr = C.lerp(4.5, 36.0, C.clamp((fi - det0) / 380.0, 0.0, 1.0) ** 0.72)
        shock_ring.scale = Vector((r_sr, r_sr, 1.0)); shock_ring.keyframe_insert("scale", frame=fi)

    for fi in sorted(set(range(j0, j1 + 1, 4)) | {j0, C.EV["water_hammer_jet"], 1440, C.EV["hull_whip_impact"], j1}):
        ff = float(fi); st, keel_z = C.water_hammer_jet_state(ff), _midships_keel_z(ff)
        base_z, tip_z = keel_z - 10.5, min(float(st["tip_z"]), keel_z - 0.10)
        h, r = max(1.8, tip_z - base_z), max(1.10, float(st["radius_m"]))
        jet.location, jet.scale = Vector((0.0, 0.4, base_z)), Vector((r, r * 0.86, h))
        jet.keyframe_insert("location", frame=fi); jet.keyframe_insert("scale", frame=fi)
        spray_sheath.location, spray_sheath.scale = Vector((0.0, 0.45, base_z + h * 0.10)), Vector((r * 1.22, r * 1.00, h * 0.90))
        spray_sheath.rotation_euler = Euler((0.0, 0.0, (ff - j0) * 0.024), "XYZ")
        spray_sheath.keyframe_insert("location", frame=fi); spray_sheath.keyframe_insert("scale", frame=fi); spray_sheath.keyframe_insert("rotation_euler", frame=fi)
        jet_drv.location = Vector((0.0, 0.0, -7.2 * ((fi - j0) / float(C.FPS)))); jet_drv.keyframe_insert("location", frame=fi)
        sc_u = float(st["intensity"])
        splash_collar.location, splash_collar.scale = Vector((0.0, 0.4, keel_z - 0.16)), Vector((0.55 + 0.78 * sc_u, 0.50 + 0.68 * sc_u, 0.52 + 0.62 * sc_u))
        splash_collar.rotation_euler = Euler((0.0, 0.0, (ff - j0) * 0.015), "XYZ")
        splash_collar.keyframe_insert("location", frame=fi); splash_collar.keyframe_insert("scale", frame=fi); splash_collar.keyframe_insert("rotation_euler", frame=fi)
        u_dr = C.clamp((ff - j0) / 135.0, 0.0, 1.0)
        dr_xy = C.lerp(0.72, 1.36, u_dr ** 0.72)
        droplets.location = Vector((0.0, 0.4, keel_z + 9.4 + C.lerp(-2.2, 1.0, u_dr)))
        droplets.scale = Vector((dr_xy, dr_xy * 0.90, 1.0))
        droplets.keyframe_insert("location", frame=fi); droplets.keyframe_insert("scale", frame=fi)

    SA.keyframe_visibility(jet, [(j0, j1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(spray_sheath, [(j0 + 6, j1 - 12)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(splash_collar, [(j0 + 16, j1 - 24)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(droplets, [(j0, j1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(shock_ring, [(det0, det0 + 380)], total_frames=C.TOTAL_FRAMES)
    return {"jet": jet, "spray_sheath": spray_sheath, "splash_collar": splash_collar, "droplets": droplets, "shock_ring": shock_ring, "jet_driver": jet_drv}


def build_bubble_collapse_and_jet_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    return {
        "gas_bubble": _build_gas_bubble_and_swarm(col, mats, local_roots),
        "collapse_toroid": _build_collapse_toroid_and_inflow(col, mats),
        "water_hammer": _build_water_hammer_and_spray(col, mats),
    }
