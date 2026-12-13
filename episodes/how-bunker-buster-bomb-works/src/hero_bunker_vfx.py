"""hero_bunker_vfx.py — Mk-82 Blast, Concrete/Rebar Penetration VFX, Vault Detonation & Collapse (<= 350 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import bunker_contract as C
import studio_animation as SA


def _link_bm(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True) -> Any:
    """Finalize bmesh -> mesh (`materials.append` BEFORE `bm.to_mesh`, Blender 5.3 rule)."""
    me = bpy.data.meshes.new(name)
    if mat is not None: me.materials.append(mat)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me); obj.location = Vector(loc)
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
    disp_amp: float = 0.16, z_floor: float | None = None, y_min: float | None = None,
    z_ceil: float | None = None, x_abs_max: float | None = None, parent: Any = None,
) -> Any:
    """High-subdiv displaced organic fireball/smoke mesh (ZERO Voronoi, optional wall X-flattening)."""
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
                if v.co.x > x_abs_max: v.co.x = x_abs_max
                elif v.co.x < -x_abs_max: v.co.x = -x_abs_max
    return _link_bm(name, bm, mat, col, parent=parent, loc=loc, smooth=True)


def _build_mk82_surface_vfx(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Beat 1A Mk-82 fireball (~58% volcanic soot + rolling dark charcoal smoke plume), dust skirt & roof scorch."""
    f_exp = int(C.EV["normal_roof_explode"])
    cx, cy, cz = C.NORMAL_BOMB_X, 0.0, C.ROOF_SLAB_TOP_Z

    fb = _make_organic_blob(
        "VFX_MK82_Fireball", mats["mk82_surface_fireball"], col, (cx, cy, cz + 0.08), subdiv=4,
        lobes=((0.06, -0.02, 0.44, 0.84), (-0.58, 0.14, 0.34, 0.62), (0.48, -0.12, 0.48, 0.56), (-0.12, 0.10, 1.06, 0.68)),
        disp_amp=0.22, z_floor=0.0,
    )
    for fi, sx, sy, sz in ((f_exp, 0.18, 0.18, 0.18), (f_exp + 10, 1.48, 1.28, 1.44), (f_exp + 28, 1.74, 1.48, 1.70), (210, 1.32, 1.18, 1.54)):
        fb.scale = (sx, sy, sz); fb.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(fb, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(fb, ((f_exp, 210),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["mk82_surface_fireball"], "Fireball_Intensity", ((1, 0.0), (f_exp, 1.15), (f_exp + 10, 1.00), (f_exp + 38, 0.50), (210, 0.16)))

    smoke = _make_organic_blob(
        "VFX_MK82_Smoke_Mantle", mats["mk82_smoke_mantle"], col, (cx, cy + 0.08, cz + 0.14), subdiv=4,
        lobes=((-0.86, 0.14, 0.52, 0.86), (0.72, 0.08, 0.64, 0.78), (-0.18, 0.18, 1.34, 0.98), (0.32, 0.24, 1.78, 0.76), (-0.42, -0.08, 0.92, 0.68)),
        disp_amp=0.25, z_floor=0.0,
    )
    for fi, sc in ((f_exp, 0.24), (f_exp + 10, 1.48), (f_exp + 34, 1.96), (210, 2.18)):
        smoke.scale = (sc, sc * 0.88, sc * 1.08); smoke.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(smoke, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(smoke, ((f_exp, 210),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["mk82_smoke_mantle"], "Smoke_Opacity", ((1, 0.0), (f_exp, 0.55), (f_exp + 10, 0.86), (210, 0.72)))

    dust = _make_organic_blob(
        "VFX_MK82_Dust", mats["mk82_surface_dust"], col, (cx, cy, cz + 0.10), subdiv=3,
        lobes=((-1.12, 0.16, 0.30, 0.82), (0.96, -0.14, 0.34, 0.76), (0.12, 0.32, 0.88, 0.88)),
        disp_amp=0.24, z_floor=0.0,
    )
    for fi, sc in ((f_exp, 0.25), (f_exp + 18, 1.42), (210, 2.08)):
        dust.scale = (sc, sc * 0.85, sc * 0.85); dust.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(dust, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(dust, ((f_exp, 210),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["mk82_surface_dust"], "Dust_Opacity", ((1, 0.0), (f_exp, 0.14), (f_exp + 14, 0.38), (210, 0.24)))

    def _scorch_disc(name: str, y_min: float | None) -> Any:
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=24, y_segments=24, size=1.80)
        for v in bm.verts:
            if y_min is not None and v.co.y < y_min: v.co.y = y_min
        return _link_bm(name, bm, mats["roof_scorch_decal"], col, loc=(cx, cy, cz + 0.008), smooth=True)

    sc_fore, sc_back = _scorch_disc("VFX_Roof_Scorch_Fore", None), _scorch_disc("VFX_Roof_Scorch_Back", 0.06)
    SA.keyframe_visibility(sc_fore, ((f_exp, 210),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(sc_back, ((211, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["roof_scorch_decal"], "Scorch_Opacity", ((1, 0.0), (f_exp, 0.0), (f_exp + 8, 0.94), (210, 0.92)))
    _set_mat_val(mats["roof_scorch_decal"], "Scorch_Heat", ((1, 0.0), (f_exp, 1.8), (f_exp + 30, 0.35), (210, 0.10)))
    return {"fireball": fb, "smoke": smoke, "dust": dust, "scorch_fore": sc_fore, "scorch_back": sc_back}


def _build_penetration_vfx(col: Any, gbu_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Ragged dark-grey crater ejecta skirt + asymmetric fine orange-red rebar sparks (ZERO porcupine fans)."""
    f_imp, f_reb = int(C.EV["concrete_impact"]), int(C.EV["rebar_snap_crunch"])
    contact_sparks = ((f_imp, 916), (1315, 1330), (1373, 1389))
    contact_dust = ((f_imp, 922), (1315, 1330), (1373, 1389))

    # Low ragged dark-grey ground-hugging ejecta skirt (replaces floating symmetrical white cotton puffs)
    crater_dust = _make_organic_blob(
        "VFX_Roof_Crater_Dust", mats["crater_dust_low"], col, (0.0, 0.28, C.ROOF_SLAB_TOP_Z + 0.02),
        subdiv=3, lobes=((-0.68, 0.12, 0.09, 0.34), (0.52, 0.18, 0.07, 0.28), (-0.22, 0.32, 0.12, 0.26), (0.82, 0.26, 0.06, 0.24)),
        disp_amp=0.32, z_floor=0.0, z_ceil=0.25, y_min=-0.12,
    )
    for fi, sx, sy, sz in ((f_imp, 0.25, 0.25, 0.25), (f_imp + 20, 1.15, 0.95, 0.92), (648, 1.28, 1.04, 0.96)):
        crater_dust.scale = (sx, sy, sz); crater_dust.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(crater_dust, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(crater_dust, ((f_imp, 648),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["crater_dust_low"], "Crater_Dust_Opacity", ((1, 0.0), (f_imp, 0.28), (520, 0.42), (648, 0.24)))

    nose_dust = _make_organic_blob(
        "VFX_Penetration_Nose_Dust", mats["penetration_concrete_dust"], col, (0.0, 0.08, 0.22),
        subdiv=3, lobes=((-0.26, 0.07, -0.05, 0.20), (0.19, 0.05, 0.08, 0.17), (-0.12, 0.14, 0.24, 0.22), (0.17, 0.11, 0.16, 0.16), (0.03, 0.10, -0.08, 0.15)),
        disp_amp=0.36, parent=gbu_root,
    )
    for fi, sc in ((f_imp, 0.30), (f_imp + 16, 0.96), (f_reb, 1.06), (916, 0.84), (1315, 0.92), (1330, 0.72), (1373, 0.96), (1389, 0.72)):
        nose_dust.scale = (sc, sc * 0.68, sc * 1.10); nose_dust.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(nose_dust, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(nose_dust, contact_dust, total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["penetration_concrete_dust"], "Dust_Opacity", (
        (1, 0.0), (f_imp, 0.26), (520, 0.32), (f_reb, 0.34), (916, 0.20), (1315, 0.28), (1373, 0.28), (1390, 0.0),
    ))

    # Organic asymmetrical orange-red rebar sparks (len=0.03..0.24m, r=0.0008..0.0020m, clumped upward jets)
    rng = random.Random(23529)
    bm_sp = bmesh.new()
    for i in range(96):
        side = -1.0 if (rng.random() < 0.58) else 1.0
        tilt = math.radians(rng.uniform(18.0, 62.0) if side < 0 else rng.uniform(10.0, 46.0))
        az = rng.uniform(-0.48, 0.62)
        dvec = Vector((side * math.sin(tilt) * math.cos(az), math.sin(az) * 0.34 + rng.uniform(-0.08, 0.12), math.cos(tilt) + rng.uniform(-0.12, 0.35))).normalized()
        r0 = rng.uniform(0.03, 0.17)
        p0 = Vector((side * r0, rng.uniform(-0.03, 0.08), rng.uniform(0.03, 0.28)))
        length = rng.uniform(0.03, 0.24)
        rad1 = rng.uniform(0.0008, 0.0020)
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
        (1, 0.0), (f_imp, 18.0), (520, 21.0), (f_reb, 22.0), (916, 16.0), (1315, 19.0), (1373, 21.0), (1390, 0.0),
    ))
    return {"crater_dust": crater_dust, "nose_dust": nose_dust, "sparks": sparks}


def _build_vault_detonation_vfx(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Beat 4B asymmetrical wall-clamped (|X|<=5.25m) vault inferno, -65% flash light & luminous wall shock arcs."""
    f_det, f_bnc, f_col = int(C.EV["vault_detonation"]), int(C.EV["wall_shock_bounce"]), int(C.EV["bunker_collapse"])
    vx, vy, vz = C.VAULT_DETONATION_POS

    # Organic asymmetrical lobes clamped to |local X| <= 2.70m -> |world X| <= 5.18m < 5.25m at max sx=1.92
    fb = _make_organic_blob(
        "VFX_Vault_Detonation_Fireball", mats["vault_detonation_fireball"], col, (vx, vy + 0.35, vz), subdiv=4,
        lobes=(
            (0.14, 0.02, -0.06, 1.06), (-1.38, 0.16, 0.22, 0.92), (1.05, 0.12, -0.18, 0.84),
            (-2.12, 0.22, -0.32, 0.78), (2.28, 0.18, 0.16, 0.70), (-0.28, 0.26, 1.02, 0.88),
            (-2.45, 0.24, 0.44, 0.62), (1.92, 0.20, 0.88, 0.66), (-0.98, 0.18, -0.84, 0.68),
            (0.76, 0.22, -0.72, 0.60), (-1.45, 0.28, 1.24, 0.70), (1.12, 0.24, 1.38, 0.64),
        ),
        disp_amp=0.23, x_abs_max=2.70, z_floor=-1.25,
    )
    for fi, sx, sy, sz, dz in (
        (f_det, 0.16, 0.16, 0.16, 0.0), (f_det + 14, 1.15, 0.90, 1.10, 0.14),
        (f_bnc, 1.76, 1.20, 1.46, 0.38), (f_col, 1.84, 1.32, 1.86, 0.96), (C.TOTAL_FRAMES, 1.92, 1.40, 2.30, 1.85),
    ):
        fb.location, fb.scale = Vector((vx, vy + 0.35, vz + dz)), (sx, sy, sz)
        fb.keyframe_insert("location", frame=fi); fb.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(fb, interp="BEZIER", data_paths=("location", "scale"))
    SA.keyframe_visibility(fb, ((f_det, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["vault_detonation_fireball"], "Vault_Blast_Intensity", (
        (1, 0.0), (f_det, 1.32), (f_det + 18, 1.18), (f_bnc, 1.12), (f_col, 0.96), (C.TOTAL_FRAMES, 0.64),
    ))

    # Asymmetrical wall-clamped dark charcoal vault smoke (|local X| <= 3.08m -> |world X| <= 5.17m at max sx=1.68)
    smoke = _make_organic_blob(
        "VFX_Vault_Smoke_Mantle", mats["vault_smoke_mantle"], col, (vx, vy + 0.46, vz + 0.22), subdiv=4,
        lobes=((-2.35, 0.22, 0.24, 1.18), (2.10, 0.28, -0.06, 1.08), (-0.28, 0.30, 1.42, 1.36), (-1.58, 0.20, 1.18, 1.02), (1.28, 0.24, 0.96, 1.12)),
        disp_amp=0.25, x_abs_max=3.08, z_floor=-1.45,
    )
    for fi, sx, sz, dz in ((f_det, 0.22, 0.22, 0.0), (f_bnc, 1.24, 1.16, 0.42), (f_col, 1.50, 1.48, 1.18), (C.TOTAL_FRAMES, 1.68, 1.82, 2.25)):
        smoke.location, smoke.scale = Vector((vx, vy + 0.46, vz + dz)), (sx, sx * 0.85, sz)
        smoke.keyframe_insert("location", frame=fi); smoke.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(smoke, interp="BEZIER", data_paths=("location", "scale"))
    SA.keyframe_visibility(smoke, ((f_det, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["vault_smoke_mantle"], "Vault_Smoke_Opacity", ((1, 0.0), (f_det, 0.38), (f_bnc, 0.78), (f_col, 0.82), (C.TOTAL_FRAMES, 0.72)))

    flash = _make_organic_blob("VFX_Vault_Blast_Flash", mats["vault_blast_flash"], col, (vx, vy + 0.25, vz), subdiv=3, disp_amp=0.14)
    for fi, sc in ((f_det, 0.30), (f_det + 8, 2.15), (f_det + 36, 1.35), (f_bnc, 0.40)):
        flash.scale = (sc * 1.25, sc * 0.78, sc * 0.92); flash.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(flash, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(flash, ((f_det, f_bnc),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["vault_blast_flash"], "Vault_Flash_Strength", ((1, 0.0), (f_det, 24.0), (f_det + 12, 16.0), (f_det + 44, 4.5), (f_bnc, 0.0)))

    # Reduced ~65% at f=1850 (9800W vs old 28000W) to preserve deep volcanic-black soot contrast
    ld = bpy.data.lights.new("Light_Vault_Blast_Dynamic", type="POINT")
    ld.color, ld.shadow_soft_size = (1.0, 0.48, 0.10), 0.90
    l_obj = bpy.data.objects.new("Light_Vault_Blast_Dynamic", ld); l_obj.location = Vector((vx, vy + 0.40, vz + 0.35)); col.objects.link(l_obj)
    for fi, en in ((1, 0.0), (f_det - 1, 0.0), (f_det, 62000.0), (f_det + 16, 32000.0), (f_bnc, 18000.0), (f_col, 9800.0), (C.TOTAL_FRAMES, 3800.0)):
        ld.energy = en; ld.keyframe_insert("energy", frame=fi)
    SA.set_fcurve_interp(ld, interp="BEZIER", data_paths=("energy",))

    bm_sh = bmesh.new()
    res_c = bmesh.ops.create_cone(bm_sh, cap_ends=False, cap_tris=False, segments=48, radius1=2.30, radius2=2.10, depth=0.28)
    bmesh.ops.transform(bm_sh, matrix=Matrix.Rotation(math.pi * 0.5, 4, "X"), verts=res_c["verts"])
    shock = _link_bm("VFX_Wall_Shock_Bounce", bm_sh, mats["wall_shock_bounce"], col, loc=(vx, vy + 0.24, vz), smooth=True)
    for fi, sx, sz in (
        (f_det + 2, 0.22, 0.22), (f_det + 24, 1.75, 0.96), (f_bnc - 18, 2.12, 1.06),
        (f_bnc, 2.28, 1.12), (f_bnc + 34, 1.38, 0.98), (1850, 2.18, 1.08), (1920, 1.50, 0.96),
    ):
        shock.scale = (sx, 0.95, sz); shock.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(shock, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(shock, ((f_det + 2, 1930),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["wall_shock_bounce"], "Shock_Bounce_Strength", ((1, 0.0), (f_det + 4, 10.0), (f_bnc, 16.0), (1850, 13.5), (1930, 0.0)))
    return {"fireball": fb, "smoke": smoke, "flash": flash, "blast_light": l_obj, "shock_bounce": shock}


def _animate_inward_bunker_collapse(col: Any, env: dict[str, Any], mats: dict[str, Any], scorch_back: Any = None) -> dict[str, Any]:
    """Inward V-collapse + soot-charred dark concrete chunks tumbling mid-air across Floors 1-3 (Z=-10..-17.5m)."""
    slabs, cols = env["structure"]["floor_slabs"], env["structure"]["vault_columns"]
    rebar = env["structure"].get("rebar_grid") or {}

    def _hinge_keyframes(obj: Any, px: float, pz: float, f0: int, deg_1850: float, drop_1850: float, deg_end: float, drop_end: float) -> None:
        piv, loc0 = Vector((px, 0.0, pz)), obj.location.copy()
        f_mid1 = min(1849, max(f0 + 4, int(round(0.5 * (f0 + 1850)))))
        pts = ((1, 0.0, 0.0), (f0 - 1, 0.0, 0.0), (f0, 0.0, 0.0), (f_mid1, deg_1850 * 0.42, drop_1850 * 0.42), (1850, deg_1850, drop_1850), (1945, 0.5 * (deg_1850 + deg_end), 0.5 * (drop_1850 + drop_end)), (C.TOTAL_FRAMES, deg_end, drop_end))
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
        ("floor2_slab", -5.50, 5.50, -13.60, 1768, 16.0, 1.28, 26.0, 2.45),
        ("floor1_slab", -5.50, 5.50, -9.60, 1795, 10.0, 0.62, 21.0, 2.05),
        ("bedrock_overburden", -6.80, 6.80, -5.15, 1818, 5.2, 0.32, 12.5, 1.40),
        ("roof_slab", -6.80, 6.80, -2.10, 1820, 4.8, 0.28, 11.5, 1.28),
        ("apron_back", -6.80, 6.80, -2.10, 1820, 4.8, 0.28, 11.5, 1.28),
    )
    for key, lx, rx, mz, f0, d18, dr18, dend, drend in slab_plan:
        pair = slabs.get(key)
        if isinstance(pair, dict):
            if pair.get("left") is not None: _hinge_keyframes(pair["left"], lx, mz, f0, +d18, dr18, +dend, drend)
            if pair.get("right") is not None: _hinge_keyframes(pair["right"], rx, mz, f0, -d18, dr18, -dend, drend)
            if pair.get("rear") is not None:
                _drop_vertical(pair["rear"], f0, dr18 + 0.55 * abs(lx) * math.sin(math.radians(d18)), drend + 0.60 * abs(lx) * math.sin(math.radians(dend)))
        r_pair = rebar.get(key) if isinstance(rebar, dict) else None
        if isinstance(r_pair, dict):
            if r_pair.get("left") is not None: _hinge_keyframes(r_pair["left"], lx, mz, f0, +d18, dr18, +dend, drend)
            if r_pair.get("right") is not None: _hinge_keyframes(r_pair["right"], rx, mz, f0, -d18, dr18, -dend, drend)
    if scorch_back is not None:
        _hinge_keyframes(scorch_back, -6.80, -2.10, 1820, +4.8, 0.28, +11.5, 1.28)

    for ci, col_obj in enumerate(cols):
        side = -1.0 if "-3.8" in col_obj.name else 1.0
        _hinge_keyframes(col_obj, side * 3.80, C.VAULT_FLOOR_Z, 1756 + ci * 3, -side * 21.0, 0.34, -side * 30.0, 0.56)

    # Dark charcoal collapse dust along hinge seams & Floor 1-3 breach zones
    r_dust = _make_organic_blob(
        "VFX_Collapse_Rubble_Dust", mats["collapse_rubble_dust"], col, (0.0, 0.85, -13.60), subdiv=3,
        lobes=((-4.6, 0.15, -0.2, 1.25), (4.7, 0.18, 0.1, 1.20), (-0.4, 0.35, 0.25, 1.40), (-4.5, 0.22, 3.8, 1.15), (4.6, 0.20, 3.9, 1.10)),
        disp_amp=0.34, x_abs_max=5.20,
    )
    for fi, sc in ((1768, 0.25), (1850, 1.02), (C.TOTAL_FRAMES, 1.15)):
        r_dust.scale = (sc, sc * 0.78, sc * 0.95); r_dust.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(r_dust, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(r_dust, ((1768, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["collapse_rubble_dust"], "Collapse_Dust_Opacity", ((1, 0.0), (1768, 0.08), (1850, 0.28), (C.TOTAL_FRAMES, 0.30)))

    # 28 soot-charred dark concrete chunks tumbling MID-AIR across Floors 1-3 (Z = -10.0..-17.5m at f=1850!)
    rng_c, chunks = random.Random(23850), []
    for i in range(28):
        sx, sy = rng_c.uniform(-4.65, 4.65), rng_c.uniform(0.32, 2.25)
        if i < 10: sz_start, z_1850, f_st = rng_c.uniform(-9.85, -10.35), rng_c.uniform(-10.6, -12.6), 1796 + (i % 5) * 7
        elif i < 20: sz_start, z_1850, f_st = rng_c.uniform(-13.75, -14.30), rng_c.uniform(-14.6, -16.8), 1772 + (i % 5) * 8
        else: sz_start, z_1850, f_st = rng_c.uniform(-14.20, -15.40), rng_c.uniform(-15.5, -17.4), 1785 + (i % 4) * 9
        bm_ch = bmesh.new(); bmesh.ops.create_icosphere(bm_ch, subdivisions=1, radius=rng_c.uniform(0.18, 0.36))
        for v in bm_ch.verts: v.co.x *= rng_c.uniform(0.9, 1.55); v.co.y *= rng_c.uniform(0.65, 1.15); v.co.z *= rng_c.uniform(0.50, 0.95)
        ch = _link_bm(f"VFX_Collapse_Chunk_{i:02d}", bm_ch, mats["charred_rubble"], col, loc=(sx, sy, sz_start), smooth=False)
        for fi, px, pz, rdeg in ((f_st, sx, sz_start, 0.0), (1850, sx * 0.88, z_1850, 145.0 + i * 11.0), (C.TOTAL_FRAMES, sx * 0.72, max(C.VAULT_FLOOR_Z + 0.22, z_1850 - 3.6), 340.0 + i * 14.0)):
            ch.location = Vector((px, sy, pz)); ch.rotation_euler = Euler((math.radians(rdeg * 0.7), math.radians(rdeg), math.radians(rdeg * 0.5)), "XYZ")
            ch.keyframe_insert("location", frame=fi); ch.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(ch, interp="BEZIER", data_paths=("location", "rotation_euler"))
        SA.keyframe_visibility(ch, ((f_st, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        chunks.append(ch)
    return {"collapse_dust": r_dust, "chunks": chunks}

def build_hero_bunker_vfx(col: Any, hero: dict[str, Any], env: dict[str, Any], mats: dict[str, Any]) -> dict[str, Any]:
    """Build all Beat 1A-4B AgX VFX, shrapnel, MidPen shatter, wall-contained inferno & charred mid-air collapse."""
    import bunker_vfx_bursts as VB
    mk82_vfx, shrap = _build_mk82_surface_vfx(col, mats), VB.build_mk82_shrapnel_and_crater_chunks(col, mats)
    mk82_vfx["shrapnel"] = shrap["mk82_shrapnel"]
    pen_vfx = _build_penetration_vfx(col, hero["gbu_root"], mats)
    pen_vfx["crater_chunks"] = shrap["crater_chunks"]
    pen_vfx.update(VB.build_penetration_bursts(col, hero["gbu_root"], mats))
    vault_vfx = _build_vault_detonation_vfx(col, mats)
    vault_vfx.update(VB.build_vault_blast_extras_and_console_rip(col, env, mats, _make_organic_blob))
    collapse_vfx = _animate_inward_bunker_collapse(col, env, mats, scorch_back=mk82_vfx["scorch_back"])
    collapse_vfx["hinge_chunks"] = VB.build_hinge_fracture_debris(col, mats)
    print("[Hero_VFX] V2.1 volcanic soot fireballs + wall-contained vault inferno + MidPen f=520 shatter + charred mid-air chunks ready.", flush=True)
    return {"mk82": mk82_vfx, "penetration": pen_vfx, "vault": vault_vfx, "collapse": collapse_vfx}
