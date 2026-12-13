"""hero_bunker_vfx.py — True Cycles Volumetric Fireballs, Asymmetric Dust, Multi-Piece Slab Collapse & Vent VFX (<= 335 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import bunker_contract as C
import studio_animation as SA


def _link_bm(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    if mat is not None: me.materials.append(mat)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    if parent is not None: obj.parent = parent
    col.objects.link(obj)
    return obj


def _set_mat_val(mat: Any, node_name: str, keys: tuple[tuple[int, float], ...], interp: str = "BEZIER") -> None:
    if mat is None or not mat.use_nodes or mat.node_tree is None: return
    node = mat.node_tree.nodes.get(node_name)
    if node is None: return
    sock = node.outputs[0]
    for f, val in keys:
        sock.default_value = float(val); sock.keyframe_insert("default_value", frame=int(f))
    SA.set_fcurve_interp(mat.node_tree, interp=interp)


def _make_organic_blob(
    name: str, mat: Any, col: Any, loc: tuple[float, float, float], *,
    subdiv: int = 4, lobes: tuple[tuple[float, float, float, float], ...] = ((0.0, 0.0, 0.0, 1.0),),
    disp_amp: float = 0.18, z_floor: float | None = None, y_min: float | None = None,
    z_ceil: float | None = None, x_abs_max: float | None = None, parent: Any = None,
) -> Any:
    bm = bmesh.new()
    for lx, ly, lz, rad in lobes:
        res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=rad)
        for v in res["verts"]:
            p = v.co
            d = (
                0.55 * math.sin(p.x * 3.8 + p.z * 2.9) * math.cos(p.y * 3.4)
                + 0.30 * math.sin(p.y * 7.1 - p.x * 5.2 + p.z * 4.6)
                + 0.15 * math.cos(p.z * 10.3 + p.x * 8.7)
            )
            v.co = p * (1.0 + disp_amp * d) + Vector((lx, ly, lz))
            if z_floor is not None and v.co.z < z_floor: v.co.z = z_floor
            if z_ceil is not None and v.co.z > z_ceil: v.co.z = z_ceil
            if y_min is not None and v.co.y < y_min: v.co.y = y_min
            if x_abs_max is not None:
                v.co.x = max(-x_abs_max, min(x_abs_max, v.co.x))
    return _link_bm(name, bm, mat, col, parent=parent, loc=loc, smooth=True)


def _build_penetration_vfx(col: Any, gbu_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Volumetric concrete impact dust + crisp molten rebar shear sparks."""
    import bunker_vfx_vent as VV
    f_imp, f_reb = int(C.EV["concrete_impact"]), int(C.EV["rebar_snap_crunch"])
    contact_sparks = ((f_imp, 916), (1315, 1330), (1373, 1389))
    contact_dust = ((f_imp, 922), (1315, 1330), (1373, 1389))

    crater_dust = VV._make_vol_ellipsoid("VFX_Roof_Crater_Dust", mats["crater_dust_low"], col, (0.0, 0.38, C.ROOF_SLAB_TOP_Z + 0.36), 1.15, 0.65, 0.48)
    for fi, sx, sy, sz in ((f_imp, 0.35, 0.35, 0.35), (f_imp + 20, 1.08, 0.92, 0.94), (648, 1.18, 0.98, 0.98)):
        crater_dust.scale = (sx, sy, sz); crater_dust.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(crater_dust, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(crater_dust, ((f_imp, 648),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["crater_dust_low"], "Crater_Dust_Opacity", ((1, 0.0), (f_imp, 0.35), (520, 0.52), (648, 0.28)))

    # Keep nose dust strictly behind Y=0 forged-steel nose cutaway face (Y_min >= +0.123m -> ZERO pale-grey nose patch!)
    nose_dust = VV._make_vol_ellipsoid("VFX_Penetration_Nose_Dust", mats["penetration_concrete_dust"], col, (0.0, 0.30, 0.24), 0.36, 0.20, 0.44, parent=gbu_root)
    for fi, sc in ((f_imp, 0.38), (f_imp + 16, 0.94), (f_reb, 1.05), (916, 0.80), (1315, 0.92), (1330, 0.68), (1373, 0.94), (1389, 0.68)):
        nose_dust.scale = (sc, sc * 0.78, sc * 1.05); nose_dust.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(nose_dust, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(nose_dust, contact_dust, total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["penetration_concrete_dust"], "Dust_Opacity", (
        (1, 0.0), (f_imp, 0.32), (520, 0.48), (f_reb, 0.52), (916, 0.26), (1315, 0.44), (1373, 0.46), (1390, 0.0),
    ))

    rng = random.Random(23529)
    bm_sp = bmesh.new()
    for _ in range(96):
        side = -1.0 if (rng.random() < 0.58) else 1.0
        tilt = math.radians(rng.uniform(18.0, 62.0) if side < 0 else rng.uniform(10.0, 46.0))
        az = rng.uniform(-0.48, 0.62)
        dvec = Vector((side * math.sin(tilt) * math.cos(az), math.sin(az) * 0.34 + rng.uniform(-0.08, 0.12), math.cos(tilt) + rng.uniform(-0.12, 0.35))).normalized()
        p0 = Vector((side * rng.uniform(0.03, 0.17), rng.uniform(-0.03, 0.08), rng.uniform(0.03, 0.28)))
        length, rad1 = rng.uniform(0.03, 0.22), rng.uniform(0.0008, 0.0020)
        res = bmesh.ops.create_cone(bm_sp, cap_ends=True, cap_tris=False, segments=5, radius1=rad1, radius2=rad1 * 0.22, depth=length)
        rot, mid = dvec.to_track_quat("Z", "Y").to_matrix().to_4x4(), p0 + dvec * (0.5 * length)
        for v in res["verts"]: v.co = (rot @ v.co) + mid
    sparks = _link_bm("VFX_Rebar_Shear_Sparks", bm_sp, mats["rebar_shear_sparks"], col, parent=gbu_root, smooth=True)
    for w0, w1 in contact_sparks:
        for fi in range(w0, w1 + 1, 4):
            phase = ((fi - w0) % 12) / 12.0
            s_rad = 0.84 + 0.46 * phase
            sparks.scale = (s_rad, s_rad * 0.80, 0.88 + 0.42 * phase)
            sparks.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(sparks, interp="LINEAR", data_paths=("scale",))
    SA.keyframe_visibility(sparks, contact_sparks, total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["rebar_shear_sparks"], "Spark_Strength", (
        (1, 0.0), (f_imp, 15.0), (520, 17.5), (f_reb, 19.0), (916, 13.0), (1315, 16.0), (1373, 17.5), (1390, 0.0),
    ))

    # Shot 2A jagged V-shaped concrete fracture pocket + continuous V-rim spall rubble + apex-rooted branching cracks
    import bunker_rubble as BR
    vpocket = BR.build_shot2a_breach_vpocket(col, gbu_root, mats)
    SA.keyframe_visibility(vpocket, ((496, 648),), total_frames=C.TOTAL_FRAMES)
    bm_cr = bmesh.new()
    rng_cr = random.Random(230520)
    for k in range(34):
        cx_c = -0.35 + (0.69 * k / 33.0) + rng_cr.uniform(-0.014, 0.014)
        cy_c = rng_cr.uniform(0.068, 0.215) if (k % 3 != 0) else rng_cr.uniform(0.058, 0.145)
        rad_c = rng_cr.uniform(0.018, 0.036) if (k % 2 == 0) else rng_cr.uniform(0.032, 0.058)
        z_surf = BR.shot2a_vpocket_dz(cx_c, cy_c)
        r_min = max(0.068, 0.048 + max(0.0, z_surf + rad_c) * 0.46) + rad_c * 1.15
        if math.hypot(cx_c, cy_c) < r_min:
            cy_c = max(cy_c, math.sqrt(max(0.0, r_min * r_min - cx_c * cx_c)) + 0.010)
            z_surf = BR.shot2a_vpocket_dz(cx_c, cy_c)
        BR.add_displaced_rubble(
            bm_cr, rad_c, rng_cr, center=(cx_c, cy_c, z_surf + rad_c * 0.35),
            scale=(1.18, 0.84, 0.66), subdiv=2, mat_idx=0 if (k % 3 != 0) else 1, y_min=0.048,
        )
    def _add_crack_vein(pts: list[tuple[float, float]], w0: float, mat_i: int) -> None:
        n_pts = len(pts)
        prev_pair: tuple[Any, Any] | None = None
        for idx_p, (px, pz) in enumerate(pts):
            u = idx_p / max(1, n_pts - 1)
            hw = max(0.0007, w0 * (1.0 - 0.86 * u))
            tx = pts[min(n_pts - 1, idx_p + 1)][0] - pts[max(0, idx_p - 1)][0]
            tz = pts[min(n_pts - 1, idx_p + 1)][1] - pts[max(0, idx_p - 1)][1]
            ln = max(1e-5, math.hypot(tx, tz))
            nx_p, nz_p = -tz / ln, tx / ln
            va = bm_cr.verts.new((px + nx_p * hw, 0.0385, pz + nz_p * hw))
            vb = bm_cr.verts.new((px - nx_p * hw, 0.0385, pz - nz_p * hw))
            if prev_pair is not None:
                f = bm_cr.faces.new((prev_pair[0], prev_pair[1], vb, va))
                f.material_index, f.smooth = mat_i, False
            prev_pair = (va, vb)

    for ang_deg, length_m, seed_k in ((-156.0, 0.62, 0.7), (-132.0, 0.78, 1.4), (-106.0, 0.84, 2.5), (-72.0, 0.80, 3.7), (-40.0, 0.66, 4.9)):
        rad_a = math.radians(ang_deg)
        pts_m = []
        for s in range(12):
            u = s / 11.0
            r_d = 0.008 + length_m * u
            j = 0.022 * math.sin(u * 13.5 + seed_k) * math.sin(u * math.pi)
            px = r_d * math.cos(rad_a) + j
            pz = min(BR.shot2a_vpocket_dz(px, 0.0403) - 0.006, -0.020 + r_d * math.sin(rad_a))
            pts_m.append((px, pz))
        _add_crack_vein(pts_m, 0.0052, 1)
        fork_p = pts_m[4]
        fa = rad_a + (0.32 if seed_k % 2.0 > 1.0 else -0.32)
        pts_f = []
        for k in range(6):
            fx = fork_p[0] + 0.28 * (k / 5.0) * math.cos(fa) + 0.01 * math.sin(k * 2.1)
            fz = min(BR.shot2a_vpocket_dz(fx, 0.0403) - 0.006, fork_p[1] + 0.28 * (k / 5.0) * math.sin(fa))
            pts_f.append((fx, fz))
        _add_crack_vein(pts_f, 0.0030, 1)

    crush_collar = BR.finalize_rubble_obj(col, "VFX_Nose_Crush_Cavity", bm_cr, [mats["crushed_bore_rubble"], mats["charred_rubble"]], parent=gbu_root, weighted_normal=True)
    SA.keyframe_visibility(crush_collar, contact_sparks, total_frames=C.TOTAL_FRAMES)
    return {"crater_dust": crater_dust, "nose_dust": nose_dust, "sparks": sparks, "crush_collar": crush_collar, "vpocket": vpocket}


def _build_vault_detonation_vfx(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Beat 4B continuous multi-shell molten fireball expanding LATERALLY through Floor 3, 2 & 1 chambers + up shaft (1850)."""
    import bunker_vfx_vent as VV
    f_det, f_bnc = int(C.EV["vault_detonation"]), int(C.EV["wall_shock_bounce"])
    vx, vy, vz = C.VAULT_DETONATION_POS

    fb_specs = (
        ("VFX_Vault_Detonation_Fireball", (vx, vy + 1.45, vz + 0.45), 4.65, 2.25, 2.95, f_det),
        ("VFX_Vault_LateralFire_L", (-3.10, vy + 1.50, -16.45), 2.75, 1.85, 1.75, f_det + 10),
        ("VFX_Vault_LateralFire_R", (+3.10, vy + 1.50, -16.45), 2.75, 1.85, 1.75, f_det + 10),
        ("VFX_Floor2_LateralFire_L", (-2.70, vy + 1.45, -11.95), 2.55, 1.72, 1.45, f_bnc - 18),
        ("VFX_Floor2_LateralFire_R", (+2.70, vy + 1.45, -11.95), 2.55, 1.72, 1.45, f_bnc - 18),
        ("VFX_Floor1_LateralFire_L", (-2.10, vy + 1.45, -7.85), 1.95, 1.55, 1.25, f_bnc + 10),
        ("VFX_Floor1_LateralFire_R", (+2.10, vy + 1.45, -7.85), 1.95, 1.55, 1.25, f_bnc + 10),
    )
    fbs = []
    for nm, loc0, rx, ry, rz, f0_l in fb_specs:
        fb = VV._make_vol_ellipsoid(nm, mats["vault_detonation_fireball"], col, loc0, rx, ry, rz, shells=(1.00, 0.76, 0.52), subdiv=4, disp_amp=0.28)
        for fi, sx, sy, sz, dz in (
            (f0_l, 0.22, 0.22, 0.22, 0.0), (f0_l + 18, 0.90, 0.85, 0.88, 0.12),
            (f_bnc + 16, 1.06, 0.96, 1.02, 0.28), (1850, 1.12, 1.00, 1.12, 0.45), (C.TOTAL_FRAMES, 1.18, 1.05, 1.24, 0.85),
        ):
            fb.location, fb.scale = Vector((loc0[0], loc0[1], loc0[2] + dz)), (sx, sy, sz)
            fb.keyframe_insert("location", frame=fi); fb.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(fb, interp="BEZIER", data_paths=("location", "scale"))
        SA.keyframe_visibility(fb, ((f0_l, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        fbs.append(fb)
    _set_mat_val(mats["vault_detonation_fireball"], "Vault_Blast_Intensity", (
        (1, 0.0), (f_det, 1.05), (f_det + 18, 0.98), (f_bnc, 0.95), (1850, 0.94), (C.TOTAL_FRAMES, 0.68),
    ))

    smoke = VV._make_vol_ellipsoid("VFX_Vault_Smoke_Mantle", mats["vault_smoke_mantle"], col, (vx, vy + 1.65, vz + 1.35), 5.35, 2.45, 3.85, shells=(1.00, 0.76, 0.54), subdiv=4, disp_amp=0.28)
    for fi, sx, sz, dz in ((f_det, 0.26, 0.26, 0.0), (f_bnc, 1.02, 1.02, 0.45), (1850, 1.14, 1.24, 1.25), (C.TOTAL_FRAMES, 1.24, 1.42, 2.25)):
        smoke.location, smoke.scale = Vector((vx, vy + 1.65, vz + 1.35 + dz)), (sx, sx * 0.92, sz)
        smoke.keyframe_insert("location", frame=fi); smoke.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(smoke, interp="BEZIER", data_paths=("location", "scale"))
    SA.keyframe_visibility(smoke, ((f_det, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["vault_smoke_mantle"], "Vault_Smoke_Opacity", ((1, 0.0), (f_det, 0.58), (f_bnc, 0.88), (1850, 0.95), (C.TOTAL_FRAMES, 0.88)))

    flash = _make_organic_blob("VFX_Vault_Blast_Flash", mats["vault_blast_flash"], col, (vx, vy + 0.55, vz), subdiv=3, disp_amp=0.14)
    for fi, sc in ((f_det, 0.30), (f_det + 8, 1.95), (f_det + 36, 1.22), (f_bnc, 0.38)):
        flash.scale = (sc * 1.20, sc * 0.75, sc * 0.88); flash.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(flash, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(flash, ((f_det, f_bnc),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["vault_blast_flash"], "Vault_Flash_Strength", ((1, 0.0), (f_det, 11.0), (f_det + 12, 8.5), (f_det + 44, 2.5), (f_bnc, 0.0)))

    ld = bpy.data.lights.new("Light_Vault_Blast_Dynamic", type="POINT")
    ld.color, ld.shadow_soft_size = (1.0, 0.34, 0.022), 1.35
    l_obj = bpy.data.objects.new("Light_Vault_Blast_Dynamic", ld)
    l_obj.location = Vector((vx, vy + 0.85, vz + 0.45))
    col.objects.link(l_obj)
    for fi, en in ((1, 0.0), (f_det - 1, 0.0), (f_det, 12000.0), (f_det + 16, 10000.0), (f_bnc, 9200.0), (1850, 9000.0), (C.TOTAL_FRAMES, 4200.0)):
        ld.energy = en; ld.keyframe_insert("energy", frame=fi)
    SA.set_fcurve_interp(ld, interp="BEZIER", data_paths=("energy",))

    bm_sh = bmesh.new()
    bmesh.ops.create_uvsphere(bm_sh, u_segments=48, v_segments=24, radius=1.0)
    for v in bm_sh.verts:
        v.co = Vector((v.co.x * 2.34, v.co.y * 1.38, max(-0.82, min(0.88, v.co.z * 0.90))))
    shock = _link_bm("VFX_Wall_Shock_Bounce", bm_sh, mats["wall_shock_bounce"], col, loc=(vx, vy + 0.85, vz + 0.08), smooth=True)
    for fi, sx, sz in (
        (f_det + 2, 0.22, 0.25), (f_det + 24, 1.52, 1.52), (f_bnc - 18, 1.90, 1.82),
        (f_bnc, 2.00, 1.92), (f_bnc + 34, 1.42, 1.62), (1850, 1.96, 1.88), (1920, 1.48, 1.52),
    ):
        shock.scale = (sx, 0.92, sz); shock.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(shock, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(shock, ((f_det + 2, 1930),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["wall_shock_bounce"], "Shock_Bounce_Opacity", ((1, 0.0), (f_det + 4, 0.13), (f_bnc, 0.16), (1850, 0.14), (1930, 0.0)))
    _set_mat_val(mats["wall_shock_bounce"], "Shock_Bounce_Strength", ((1, 0.0), (f_det + 4, 3.0), (f_bnc, 3.6), (1850, 3.2), (1930, 0.0)))
    return {"fireball": fbs[0], "smoke": smoke, "flash": flash, "blast_light": l_obj, "shock_bounce": shock}


def _animate_inward_bunker_collapse(col: Any, env: dict[str, Any], mats: dict[str, Any], scorch_back: Any = None) -> dict[str, Any]:
    """Thick 3D fractured Floor 1/2 slab collapse + carved roof chimney + high-res smooth-weighted concrete rubble (1850)."""
    import bunker_fracture as BF
    import bunker_rubble as BR
    import bunker_vfx_vent as VV
    slabs, cols = env["structure"]["floor_slabs"], env["structure"]["vault_columns"]
    rebar = env["structure"].get("rebar_grid") or {}

    def _hinge_keyframes(obj: Any, px: float, pz: float, f0: int, deg_1850: float, drop_1850: float, deg_end: float, drop_end: float) -> None:
        piv, loc0 = Vector((px, 0.0, pz)), obj.location.copy()
        f_mid1 = min(1849, max(f0 + 4, int(round(0.5 * (f0 + 1850)))))
        pts = ((1, 0.0, 0.0), (f0 - 1, 0.0, 0.0), (f0, 0.0, 0.0), (f_mid1, deg_1850 * 0.44, drop_1850 * 0.44), (1850, deg_1850, drop_1850), (1945, 0.5 * (deg_1850 + deg_end), 0.5 * (drop_1850 + drop_end)), (C.TOTAL_FRAMES, deg_end, drop_end))
        for fi, deg, drp in pts:
            ang = math.radians(deg)
            rot_m = Euler((0.0, ang, 0.0), "XYZ").to_matrix()
            obj.location = piv + (rot_m @ (loc0 - piv)) + Vector((0.0, 0.0, -drp))
            obj.rotation_euler = Euler((0.0, ang, 0.0), "XYZ")
            obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(obj, interp="BEZIER", data_paths=("location", "rotation_euler"))

    def _drop_vertical(obj: Any, f0: int, drop_1850: float, drop_end: float) -> None:
        loc0 = obj.location.copy()
        for fi, drp in ((1, 0.0), (f0 - 1, 0.0), (f0, 0.0), (1850, drop_1850), (C.TOTAL_FRAMES, drop_end)):
            obj.location = loc0 + Vector((0.0, 0.0, -drp)); obj.keyframe_insert("location", frame=fi)
        SA.set_fcurve_interp(obj, interp="BEZIER", data_paths=("location",))

    slab_plan = (
        ("floor2_slab", -5.48, 5.48, C.FLOOR2_SLAB_Z[1], 1768, 12.5, 1.18, 22.0, 2.35),
        ("floor1_slab", -5.48, 5.48, C.FLOOR1_SLAB_Z[1], 1795, 7.5, 0.50, 16.5, 1.85),
        ("bedrock_overburden", -6.80, 6.80, C.BEDROCK_BOT_Z, 1818, 1.8, 0.14, 5.5, 0.70),
        ("roof_slab", -6.80, 6.80, C.ROOF_CONCRETE_BOT_Z, 1820, 1.6, 0.12, 5.0, 0.65),
        ("apron_back", -6.80, 6.80, C.ROOF_CONCRETE_BOT_Z, 1820, 1.6, 0.12, 5.0, 0.65),
    )
    for key, lx, rx, mz, f0, d18, dr18, dend, drend in slab_plan:
        pair = slabs.get(key)
        if isinstance(pair, dict):
            if pair.get("left") is not None: _hinge_keyframes(pair["left"], lx, mz, f0, +d18, dr18, +dend, drend)
            if pair.get("right") is not None: _hinge_keyframes(pair["right"], rx, mz, f0, -d18, dr18, -dend, drend)
            if pair.get("rear") is not None: _drop_vertical(pair["rear"], f0, dr18 + 0.55 * abs(lx) * math.sin(math.radians(d18)), drend + 0.60 * abs(lx) * math.sin(math.radians(dend)))
        r_pair = rebar.get(key) if isinstance(rebar, dict) else None
        if isinstance(r_pair, dict):
            if r_pair.get("left") is not None: _hinge_keyframes(r_pair["left"], lx, mz, f0, +d18, dr18, +dend, drend)
            if r_pair.get("right") is not None: _hinge_keyframes(r_pair["right"], rx, mz, f0, -d18, dr18, -dend, drend)
    if scorch_back is not None:
        _hinge_keyframes(scorch_back, -6.80, C.ROOF_CONCRETE_BOT_Z, 1820, +1.6, 0.12, +5.0, 0.65)

    for ci, col_obj in enumerate(cols):
        side = -1.0 if "-3.8" in col_obj.name else 1.0
        _hinge_keyframes(col_obj, side * 3.80, C.VAULT_FLOOR_Z, 1756 + ci * 3, -side * 20.0, 0.30, -side * 28.0, 0.52)
    for ucol in env["structure"].get("upper_columns") or []:
        f_brk = 1793 if "F1" in ucol.name else 1767
        SA.keyframe_visibility(ucol, ((1, f_brk),), total_frames=C.TOTAL_FRAMES)

    r_dust = VV._make_vol_ellipsoid("VFX_Collapse_Rubble_Dust", mats["collapse_rubble_dust"], col, (0.0, 2.25, -12.20), 5.35, 2.05, 5.65)
    for fi, sc in ((1768, 0.35), (1850, 1.02), (C.TOTAL_FRAMES, 1.12)):
        r_dust.scale = (sc, sc * 0.90, sc); r_dust.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(r_dust, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(r_dust, ((1768, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["collapse_rubble_dust"], "Collapse_Dust_Opacity", ((1, 0.0), (1768, 0.28), (1850, 0.68), (C.TOTAL_FRAMES, 0.74)))

    fracture_slabs = BF.build_collapse_fracture_slabs_and_rebar(col, mats, cutaway_y=env["anchors"]["cutaway_y"])
    roof_breach = BF.build_roof_breach_blowout(col, mats, cutaway_y=env["anchors"]["cutaway_y"])

    rng_c, chunks = random.Random(23850), []
    for i in range(32):
        sx, sy = rng_c.uniform(-4.55, 4.55), rng_c.uniform(0.45, 2.35)
        if i < 11: sz_start, z_1850, f_st = rng_c.uniform(-9.85, -10.35), rng_c.uniform(-10.6, -12.6), 1796 + (i % 5) * 7
        elif i < 22: sz_start, z_1850, f_st = rng_c.uniform(-13.75, -14.30), rng_c.uniform(-14.6, -16.8), 1772 + (i % 5) * 8
        else: sz_start, z_1850, f_st = rng_c.uniform(-14.20, -15.40), rng_c.uniform(-15.5, -17.4), 1785 + (i % 4) * 9
        bm_ch = bmesh.new()
        BR.add_displaced_rubble(bm_ch, rng_c.uniform(0.16, 0.34), rng_c, subdiv=3, mat_idx=0)
        ch = BR.finalize_rubble_obj(col, f"VFX_Collapse_Chunk_{i:02d}", bm_ch, mats["cracked_concrete"] if i % 2 == 0 else mats["charred_rubble"], loc=(sx, sy, sz_start), weighted_normal=True)
        for fi, px, pz, rdeg in ((f_st, sx, sz_start, 0.0), (1850, sx * 0.88, z_1850, 145.0 + i * 11.0), (C.TOTAL_FRAMES, sx * 0.72, max(C.VAULT_FLOOR_Z + 0.22, z_1850 - 3.6), 340.0 + i * 14.0)):
            ch.location = Vector((px, sy, pz))
            ch.rotation_euler = Euler((math.radians(rdeg * 0.7), math.radians(rdeg), math.radians(rdeg * 0.5)), "XYZ")
            ch.keyframe_insert("location", frame=fi); ch.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(ch, interp="BEZIER", data_paths=("location", "rotation_euler"))
        SA.keyframe_visibility(ch, ((f_st, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        chunks.append(ch)
    return {"collapse_dust": r_dust, "fracture_slabs": fracture_slabs, "roof_breach": roof_breach, "chunks": chunks}


def build_hero_bunker_vfx(col: Any, hero: dict[str, Any], env: dict[str, Any], mats: dict[str, Any]) -> dict[str, Any]:
    import bunker_vfx_bursts as VB
    import bunker_vfx_vent as VV
    mk82_vfx = VV.build_mk82_surface_vfx(col, mats, _make_organic_blob)
    shrap = VB.build_mk82_shrapnel_and_crater_chunks(col, mats)
    mk82_vfx["shrapnel"] = shrap["mk82_shrapnel"]
    dive_vfx = VV.build_dive_mach_vfx(col, hero["gbu_root"], mats)
    pen_vfx = _build_penetration_vfx(col, hero["gbu_root"], mats)
    pen_vfx["crater_chunks"] = shrap["crater_chunks"]
    pen_vfx.update(VB.build_penetration_bursts(col, hero["gbu_root"], mats))
    pen_vfx["ceiling_dust"] = VV.build_ceiling_dust_plumes(col, mats, _make_organic_blob)
    vault_vfx = _build_vault_detonation_vfx(col, mats)
    vault_vfx.update(VB.build_vault_blast_extras_and_console_rip(col, env, mats, _make_organic_blob))
    vault_vfx.update(VV.build_shaft_vent_eruption(col, mats, _make_organic_blob))
    collapse_vfx = _animate_inward_bunker_collapse(col, env, mats, scorch_back=mk82_vfx["scorch_back"])
    collapse_vfx["hinge_chunks"] = VB.build_hinge_fracture_debris(col, mats)
    print("[Hero_VFX] V2.5 Cycles volumetric lateral blast + conical nose spall + high-res smooth rubble ready.", flush=True)
    return {"mk82": mk82_vfx, "dive": dive_vfx, "penetration": pen_vfx, "vault": vault_vfx, "collapse": collapse_vfx}
