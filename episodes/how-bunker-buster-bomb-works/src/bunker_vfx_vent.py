"""bunker_vfx_vent.py — True Cycles Principled Volume Fireballs (0148, 1850), Asymmetric Dust Clouds (0960-1605) & Mach Wisps (<= 335 lines)."""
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


def _cauliflower_disp(p: Vector, ph: float, amp: float) -> float:
    """Multi-octave 3D billowing cumulus/cauliflower displacement (ZERO discrete balls or smooth eggs!)."""
    n1 = math.sin(p.x * 2.9 + p.z * 2.4 + ph) * math.cos(p.y * 2.7 - ph * 0.6)
    n2 = math.sin(p.y * 5.8 - p.x * 4.9 + p.z * 4.3 + ph * 1.4) * math.cos(p.z * 5.2 + p.x * 3.8)
    n3 = math.cos(p.x * 9.8 + p.y * 9.2 - p.z * 10.4 + ph * 2.1)
    # Billow abs-ridge shaping produces authentic rolling cauliflower cloud lobes
    billow = 0.58 * (abs(n1) * 1.45 - 0.52) + 0.30 * n2 + 0.14 * n3
    return 1.0 + amp * billow


def _make_vol_ellipsoid(
    name: str, mat: Any, col: Any, loc: tuple[float, float, float],
    rx: float, ry: float, rz: float, *, parent: Any = None, rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    shells: tuple[float, ...] = (1.00, 0.78, 0.56), subdiv: int = 4, disp_amp: float = 0.28,
    z_floor_local: float | None = None,
) -> Any:
    """Nested multi-shell high-subdivision 3D displaced billowing cauliflower cloud (ZERO Voronoi ball-pit!)."""
    bm = bmesh.new()
    seed_h = sum(ord(ch) for ch in name) * 0.17
    for si, sc in enumerate(shells):
        ph = seed_h + si * 2.37
        res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv if si == 0 else max(3, subdiv - 1), radius=1.0)
        for v in res["verts"]:
            p = v.co.copy()
            d = _cauliflower_disp(p, ph, disp_amp * (1.0 - 0.12 * si))
            vx, vy, vz = p.x * rx * sc * d, p.y * ry * sc * d, p.z * rz * sc * d
            if z_floor_local is not None and vz < z_floor_local:
                vz = z_floor_local
            v.co = Vector((vx, vy, vz))
    obj = _link_bm(name, bm, mat, col, parent=parent, loc=loc, smooth=True)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    return obj


def _make_vol_column(
    name: str, mat: Any, col: Any, loc: tuple[float, float, float],
    profile_zr: tuple[tuple[float, float], ...], *, segs: int = 36, y_scale: float = 0.85,
    shells: tuple[float, ...] = (1.00, 0.72), disp_amp: float = 0.26,
) -> Any:
    """Nested multi-shell 3D displaced billowing fire/smoke column (continuous roaring jet, ZERO ball-pit!)."""
    bm = bmesh.new()
    seed_h = sum(ord(ch) for ch in name) * 0.23
    # Upsample vertical profile rings for smooth high-res cauliflower ridges along full height
    dense_zr: list[tuple[float, float]] = []
    for (za, ra), (zb, rb) in zip(profile_zr[:-1], profile_zr[1:]):
        for k in range(3):
            u = k / 3.0
            dense_zr.append((za + (zb - za) * u, ra + (rb - ra) * u))
    dense_zr.append(profile_zr[-1])
    z_min, z_max = dense_zr[0][0], dense_zr[-1][0]
    z_span = max(0.5, z_max - z_min)
    for si, sc in enumerate(shells):
        ph = seed_h + si * 2.61
        rings = []
        for z, r in dense_zr:
            uz = (z - z_min) / z_span
            row = []
            for iu in range(segs):
                ang = 2.0 * math.pi * iu / segs
                uvec = Vector((math.cos(ang), math.sin(ang), (uz - 0.5) * 4.5))
                d = _cauliflower_disp(uvec, ph, disp_amp * (1.0 - 0.15 * si))
                row.append(bm.verts.new((r * sc * d * math.cos(ang), r * sc * y_scale * d * math.sin(ang), z)))
            rings.append(row)
        for iz in range(len(rings) - 1):
            for iu in range(segs):
                iu2 = (iu + 1) % segs
                bm.faces.new((rings[iz][iu], rings[iz][iu2], rings[iz + 1][iu2], rings[iz + 1][iu])).smooth = True
        vb = bm.verts.new((0.0, 0.0, z_min - 0.12))
        vt = bm.verts.new((0.0, 0.0, z_max + 0.12))
        for iu in range(segs):
            iu2 = (iu + 1) % segs
            bm.faces.new((vb, rings[0][iu2], rings[0][iu])).smooth = True
            bm.faces.new((vt, rings[-1][iu], rings[-1][iu2])).smooth = True
    return _link_bm(name, bm, mat, col, loc=loc, smooth=True)


def _add_uv_sleeve(bm: Any, prof: tuple[tuple[float, float], ...], segs: int = 36) -> None:
    """Build open conical aerodynamic slipstream sleeve with explicit [0..1] UVs so Mach vapor streaks render crisply."""
    uv = bm.loops.layers.uv.verify()
    rings = [[bm.verts.new((r * math.cos(2.0 * math.pi * i / segs), r * math.sin(2.0 * math.pi * i / segs), z)) for i in range(segs)] for z, r in prof]
    n_r = len(rings) - 1
    for j in range(n_r):
        v0, v1 = j / float(n_r), (j + 1) / float(n_r)
        for i in range(segs):
            i2, u0, u1 = (i + 1) % segs, i / float(segs), (i + 1) / float(segs)
            f = bm.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
            f.smooth = True
            for lp, coord in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv].uv = coord


def build_dive_mach_vfx(col: Any, gbu_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Beat 1B (f=211..454, hero f=318): keep flank slipstream sleeves hidden so ZERO translucent vertical ghost lines frame GBU-28."""
    mach_m = mats["mach_wisps"]
    bm = bmesh.new()
    _add_uv_sleeve(bm, ((0.12, 0.068), (0.34, 0.158), (0.64, 0.215), (0.98, 0.242), (1.32, 0.262)), segs=36)
    mach_obj = _link_bm("VFX_GBU28_Mach_Wisps", bm, mach_m, col, parent=gbu_root, smooth=True)
    SA.keyframe_visibility(mach_obj, (), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mach_m, "Mach_Opacity", ((1, 0.0), (C.TOTAL_FRAMES, 0.0)))
    return {"mach_wisps": mach_obj}


def build_ceiling_dust_plumes(col: Any, mats: dict[str, Any], make_blob: Any = None) -> list[Any]:
    """Cohesive feathered dust plumes (0960, 1360) + localized low dust in 1605 (ZERO Voronoi spots!)."""
    dust_m = mats["ceiling_dust_curtain"]
    shaft_m = mats["vault_light_shaft"]
    lobe_specs = (
        ("VFX_CeilingDust_F1_A", (-0.52, 1.15, -7.25), 918, 1649, 1.25, 0.88, 1.55, (0.0, 0.0, 12.0)),
        ("VFX_CeilingDust_F1_B", (0.64, 1.45, -8.10), 922, 1649, 1.65, 0.98, 1.35, (0.0, 0.0, -18.0)),
        ("VFX_CeilingDust_F2_A", (-0.75, 1.25, -11.35), 1316, 1649, 1.38, 0.88, 1.35, (0.0, 0.0, 15.0)),
        ("VFX_CeilingDust_F2_B", (0.55, 1.50, -12.05), 1320, 1649, 1.72, 0.98, 1.25, (0.0, 0.0, -14.0)),
        ("VFX_CeilingDust_F3_A", (-0.42, 1.35, -14.75), 1376, 1649, 1.12, 0.82, 0.78, (0.0, 0.0, 10.0)),
        ("VFX_CeilingDust_F3_B", (0.38, 1.45, -18.02), 1380, 1649, 1.40, 0.88, 0.54, (0.0, 0.0, -16.0)),
    )
    plumes: list[Any] = []
    for nm, loc, f0, f1, rx, ry, rz, rdeg in lobe_specs:
        obj = _make_vol_ellipsoid(nm, dust_m, col, loc, rx, ry, rz, rot_deg=rdeg, shells=(1.0, 0.68), subdiv=3, disp_amp=0.22)
        for fi, sx, sy, sz, dz in (
            (f0, 0.35, 0.35, 0.30, 0.42),
            (f0 + 36, 0.92, 0.88, 0.94, 0.04),
            (min(f1, f0 + 160), 1.05, 1.00, 1.00, -0.06),
            (f1, 1.10, 1.04, 1.02, -0.10),
        ):
            obj.location = Vector((loc[0], loc[1], loc[2] + dz))
            obj.scale = (sx, sy, sz)
            obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(obj, interp="BEZIER", data_paths=("location", "scale"))
        SA.keyframe_visibility(obj, ((f0, f1),), total_frames=C.TOTAL_FRAMES)
        plumes.append(obj)
    _set_mat_val(dust_m, "Ceiling_Dust_Opacity", ((1, 0.0), (918, 0.36), (960, 0.62), (1360, 0.52), (1560, 0.22), (1605, 0.16), (1650, 0.0)))

    for snm, sloc, rot_y in (("VFX_Vault_DustShaft_L", (-0.65, 1.95, -15.35), 14.0), ("VFX_Vault_DustShaft_R", (0.72, 2.05, -15.40), -12.0)):
        sh = _make_vol_column(snm, shaft_m, col, sloc, ((-1.35, 0.95), (0.0, 0.68), (1.35, 0.40)), segs=24, y_scale=0.75, shells=(1.0,), disp_amp=0.06)
        sh.rotation_euler = Euler((0.0, math.radians(rot_y), 0.0), "XYZ")
        SA.keyframe_visibility(sh, ((1380, 1649),), total_frames=C.TOTAL_FRAMES)
        plumes.append(sh)
    _set_mat_val(shaft_m, "Vault_Shaft_Opacity", ((1, 0.0), (1380, 0.18), (1605, 0.14), (1650, 0.0)))
    return plumes


def build_shaft_vent_eruption(col: Any, mats: dict[str, Any], make_blob: Any) -> dict[str, Any]:
    """Beat 4B roaring continuous molten amber-gold blast column & dense dark charcoal mushroom smoke out of roof chimney (1850)."""
    import bunker_rubble as BR
    f_bnc = int(C.EV["wall_shock_bounce"])
    f_vent = f_bnc - 12

    fire_prof = (
        (-11.4, 3.05), (-9.2, 2.55), (-7.0, 2.25), (-4.5, 2.05), (-2.0, 1.98),
        (0.5, 2.12), (3.0, 2.45), (5.2, 2.85), (7.5, 3.15), (9.8, 2.75), (11.8, 1.95), (13.4, 1.05),
    )
    fire_jet = _make_vol_column("VFX_Shaft_Fire_Jet", mats["shaft_fire_jet"], col, (0.0, 1.25, -4.6), fire_prof, segs=36, y_scale=0.78, shells=(1.00, 0.74, 0.50), disp_amp=0.28)
    for fi, sx, sy, sz, dz in (
        (f_vent, 0.42, 0.42, 0.28, -5.5),
        (f_vent + 38, 0.86, 0.82, 0.78, -2.0),
        (1850, 1.04, 0.94, 1.06, 0.25),
        (C.TOTAL_FRAMES, 1.16, 1.04, 1.16, 1.15),
    ):
        fire_jet.location = Vector((0.0, 1.25, -4.6 + dz))
        fire_jet.scale = (sx, sy, sz)
        fire_jet.keyframe_insert("location", frame=fi); fire_jet.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(fire_jet, interp="BEZIER", data_paths=("location", "scale"))
    SA.keyframe_visibility(fire_jet, ((f_vent, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["shaft_fire_jet"], "Shaft_Jet_Intensity", ((1, 0.0), (f_vent, 0.55), (1815, 0.88), (1850, 0.94), (C.TOTAL_FRAMES, 0.72)))

    roof_smoke = _make_vol_ellipsoid("VFX_Roof_Vent_Smoke", mats["vault_smoke_mantle"], col, (0.20, 1.25, 4.4), 4.8, 3.4, 5.0, shells=(1.00, 0.78, 0.55), subdiv=4, disp_amp=0.30)
    for fi, sc, dz in ((f_vent + 14, 0.32, -1.6), (1815, 0.82, -0.3), (1850, 1.14, 0.45), (C.TOTAL_FRAMES, 1.42, 1.65)):
        roof_smoke.location = Vector((0.20, 1.25, 4.4 + dz))
        roof_smoke.scale = (sc, sc * 0.88, sc * 1.05)
        roof_smoke.keyframe_insert("location", frame=fi); roof_smoke.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(roof_smoke, interp="BEZIER", data_paths=("location", "scale"))
    SA.keyframe_visibility(roof_smoke, ((f_vent + 14, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    rng = random.Random(231899)
    ejecta: list[Any] = []
    for i in range(36):
        is_spark = i >= 12
        bm = bmesh.new()
        if is_spark:
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.014, radius2=0.003, depth=rng.uniform(0.18, 0.45))
            obj = _link_bm(f"VFX_RoofVent_Spark_{i:02d}", bm, mats["rebar_shear_sparks"], col, smooth=True)
        else:
            BR.add_displaced_rubble(bm, rng.uniform(0.15, 0.30), rng, subdiv=3, mat_idx=0)
            mat_e = mats["charred_rubble"] if (i % 2 == 0) else mats["cracked_concrete"]
            obj = BR.finalize_rubble_obj(col, f"VFX_RoofVent_Chunk_{i:02d}", bm, mat_e, weighted_normal=True)
        f0 = 1796 + (i % 8) * 5
        p0 = Vector((rng.uniform(-0.95, 0.95), rng.uniform(0.25, 1.15), C.ROOF_SLAB_TOP_Z + 0.25))
        vel = Vector((rng.uniform(-1.45, 1.45) if not is_spark else rng.uniform(-3.2, 3.2), rng.uniform(-0.3, 1.0), rng.uniform(4.6, 9.6) if not is_spark else rng.uniform(6.5, 13.5)))
        dur = max(0.2, (C.TOTAL_FRAMES - f0) / float(C.FPS))
        for u in (0.0, 0.25, 0.50, 0.75, 1.0):
            fi = int(round(f0 + (C.TOTAL_FRAMES - f0) * u))
            t = dur * u
            obj.location = Vector((p0.x + vel.x * t, p0.y + vel.y * t, max(C.ROOF_SLAB_TOP_Z + 0.1, p0.z + vel.z * t - 4.905 * t * t)))
            obj.rotation_euler = Euler((t * rng.uniform(-8, 8), t * rng.uniform(-9, 9), t * rng.uniform(-7, 7)), "XYZ")
            obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(obj, interp="BEZIER", data_paths=("location", "rotation_euler"))
        SA.keyframe_visibility(obj, ((f0, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        ejecta.append(obj)
    return {"shaft_fire_jet": fire_jet, "roof_vent_smoke": roof_smoke, "roof_ejecta": ejecta}


def build_mk82_surface_vfx(col: Any, mats: dict[str, Any], make_blob: Any) -> dict[str, Any]:
    """Beat 1A kinetic surface impact (0148): deep AgX molten amber-gold fireball framed by thick dark charcoal smoke + scorch ring."""
    f_exp = int(C.EV["normal_roof_explode"])
    cx, cy, cz = C.NORMAL_BOMB_X, 0.0, C.ROOF_SLAB_TOP_Z

    fb_specs = (
        ("VFX_MK82_Fireball", (cx, cy, cz + 0.92), 1.56, 1.32, 1.28, -0.95),
        ("VFX_MK82_FireCore_Top", (cx + 0.20, cy + 0.14, cz + 1.84), 1.12, 1.00, 1.12, -1.80),
    )
    fbs = []
    for nm, loc0, rx, ry, rz, zfl in fb_specs:
        fb = _make_vol_ellipsoid(nm, mats["mk82_surface_fireball"], col, loc0, rx, ry, rz, shells=(1.00, 0.78, 0.54), subdiv=4, disp_amp=0.30, z_floor_local=zfl)
        for fi, sx, sy, sz, dz in (
            (f_exp, 0.30, 0.30, 0.30, -0.55),
            (148, 1.04, 0.95, 1.02, 0.0),
            (f_exp + 28, 1.22, 1.10, 1.22, 0.40),
            (210, 0.98, 0.90, 1.12, 0.82),
        ):
            fb.location = Vector((loc0[0], loc0[1], loc0[2] + dz))
            fb.scale = (sx, sy, sz)
            fb.keyframe_insert("location", frame=fi); fb.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(fb, interp="BEZIER", data_paths=("location", "scale"))
        SA.keyframe_visibility(fb, ((f_exp, 210),), total_frames=C.TOTAL_FRAMES)
        fbs.append(fb)
    _set_mat_val(mats["mk82_surface_fireball"], "Fireball_Intensity", ((1, 0.0), (f_exp, 1.06), (148, 0.98), (f_exp + 38, 0.58), (210, 0.22)))

    smoke_specs = (
        ("VFX_MK82_Smoke_Crown", (cx - 0.10, cy + 0.22, cz + 2.48), 2.08, 1.62, 1.72),
        ("VFX_MK82_Smoke_LobeL", (cx - 1.28, cy + 0.16, cz + 1.48), 1.48, 1.22, 1.26),
        ("VFX_MK82_Smoke_LobeR", (cx + 1.22, cy + 0.18, cz + 1.62), 1.44, 1.20, 1.28),
    )
    smokes = []
    for nm, loc0, rx, ry, rz in smoke_specs:
        sm = _make_vol_ellipsoid(nm, mats["mk82_smoke_mantle"], col, loc0, rx, ry, rz, shells=(1.00, 0.76, 0.54), subdiv=4, disp_amp=0.30)
        for fi, sc, dz in ((f_exp, 0.32, -0.80), (148, 1.06, 0.0), (f_exp + 34, 1.38, 0.72), (210, 1.60, 1.40)):
            sm.location = Vector((loc0[0], loc0[1], loc0[2] + dz))
            sm.scale = (sc, sc * 0.88, sc * 1.05)
            sm.keyframe_insert("location", frame=fi); sm.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(sm, interp="BEZIER", data_paths=("location", "scale"))
        SA.keyframe_visibility(sm, ((f_exp, 210),), total_frames=C.TOTAL_FRAMES)
        smokes.append(sm)
    _set_mat_val(mats["mk82_smoke_mantle"], "Smoke_Opacity", ((1, 0.0), (f_exp, 0.74), (148, 0.94), (210, 0.78)))

    dust = _make_vol_ellipsoid("VFX_MK82_Dust", mats["mk82_surface_dust"], col, (cx, cy + 0.10, cz + 0.34), 2.65, 2.25, 0.54, shells=(1.00, 0.74), subdiv=4, disp_amp=0.24, z_floor_local=-0.38)
    for fi, sx, sy, sz in ((f_exp, 0.35, 0.35, 0.40), (148, 1.08, 1.02, 0.88), (210, 1.42, 1.32, 0.96)):
        dust.scale = (sx, sy, sz); dust.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(dust, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(dust, ((f_exp, 210),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["mk82_surface_dust"], "Dust_Opacity", ((1, 0.0), (f_exp, 0.32), (148, 0.42), (210, 0.24)))

    bm_sk = bmesh.new()
    bmesh.ops.create_cone(bm_sk, cap_ends=False, segments=48, radius1=1.72, radius2=1.32, depth=0.44)
    shock_skirt = _link_bm("VFX_MK82_Shock_Skirt", bm_sk, mats["mk82_shock_skirt"], col, loc=(cx, cy, cz + 0.22), smooth=True)
    for fi, sc, sz in ((f_exp, 0.28, 0.7), (148, 1.88, 1.0), (f_exp + 24, 2.75, 0.85), (210, 3.20, 0.6)):
        shock_skirt.scale = (sc, sc, sz); shock_skirt.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(shock_skirt, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(shock_skirt, ((f_exp, f_exp + 34),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["mk82_shock_skirt"], "MK82_Shock_Opacity", ((1, 0.0), (f_exp, 0.15), (148, 0.14), (f_exp + 34, 0.0)))

    def _scorch_disc(name: str, y_min: float | None) -> Any:
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=24, y_segments=24, size=3.30)
        for v in bm.verts:
            if y_min is not None and v.co.y < y_min: v.co.y = y_min
        return _link_bm(name, bm, mats["roof_scorch_decal"], col, loc=(cx, cy, cz + 0.008), smooth=True)

    sc_fore, sc_back = _scorch_disc("VFX_Roof_Scorch_Fore", None), _scorch_disc("VFX_Roof_Scorch_Back", 0.06)
    SA.keyframe_visibility(sc_fore, ((f_exp, 210),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(sc_back, ((211, 1799),), total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["roof_scorch_decal"], "Scorch_Opacity", ((1, 0.0), (f_exp, 0.0), (f_exp + 8, 0.98), (210, 0.96)))
    _set_mat_val(mats["roof_scorch_decal"], "Scorch_Heat", ((1, 0.0), (f_exp, 1.6), (148, 0.8), (210, 0.10)))
    return {"fireball": fbs[0], "smoke": smokes[0], "dust": dust, "shock_skirt": shock_skirt, "scorch_fore": sc_fore, "scorch_back": sc_back}
