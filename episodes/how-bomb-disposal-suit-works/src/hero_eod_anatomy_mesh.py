"""hero_eod_anatomy_mesh.py — Single Optical Mach Front, Billowing Dust Puffs, Real X-Ray Skull & Razor-Thin Ripples (<= 220 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import eod_contract as C
import hero_eod_blast_vfx as BV
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def build_hemispherical_shock_dome_bm(u_segs: int = 96, v_segs: int = 40) -> Any:
    """Single ultra-smooth hemispherical optical Mach shockfront (unit radius=1.0, Z>=0, feathered limb only)."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for iv in range(v_segs):
        phi = (0.5 * math.pi) * (iv / float(v_segs))
        r_ring, z_ring = math.cos(phi), math.sin(phi)
        row = [bm.verts.new((r_ring * math.cos(2.0 * math.pi * iu / u_segs), r_ring * math.sin(2.0 * math.pi * iu / u_segs), z_ring)) for iu in range(u_segs)]
        rings.append(row)
    apex = bm.verts.new((0.0, 0.0, 1.0))
    for iv in range(v_segs - 1):
        for iu in range(u_segs):
            niu = (iu + 1) % u_segs
            bm.faces.new((rings[iv][iu], rings[iv][niu], rings[iv + 1][niu], rings[iv + 1][iu]))
    for iu in range(u_segs):
        bm.faces.new((rings[-1][iu], rings[-1][(iu + 1) % u_segs], apex))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def build_mach_dust_puffs(col: Any, parent: Any, mats: dict[str, Any]) -> tuple[list[Any], list[Any]]:
    """Multi-shell ground-feathered billowing rooster-tail dust plumes + Mach-stem condensation collar (ZERO tarmac clip lines!)."""
    dust_puffs: list[Any] = []
    cond_puffs: list[Any] = []
    # Unit-space multi-lobe billowing cloud puff (fades strictly to alpha=0 inside r=0.86 -> IMPOSSIBLE straight edge!)
    dust_lobes = ((0.0, 0.0, 0.14, 0.56), (-0.34, 0.14, 0.22, 0.42), (0.32, -0.14, 0.20, 0.40), (0.04, 0.18, 0.42, 0.44))
    cond_lobes = ((0.0, 0.0, 0.20, 0.50), (-0.28, -0.14, 0.34, 0.38), (0.26, 0.16, 0.44, 0.36))
    # 14 billowing dust puffs along the advancing west-facing (-X) shockfront foot arc (110°..250°)
    for i in range(14):
        ang = math.radians(108.0 + 144.0 * i / 13.0 + 3.5 * math.sin(i * 2.1))
        r_u = 0.96 + 0.08 * math.sin(i * 1.7)
        bm = BV._build_billowing_cloud_bm(dust_lobes, subdiv=3, sink_floor_z=-0.12)
        sc_xy = 0.34 + 0.08 * ((i * 3) % 4) / 3.0
        sc_z = 0.44 + 0.16 * ((i * 5) % 4) / 3.0
        o = BV.mesh_from_bm(col, f"VFX_Mach_DustPuff_{i:02d}", bm, [mats["mach_ground_dust"]], parent, loc=(r_u * math.cos(ang), r_u * math.sin(ang), 0.02), rot_deg=(0.0, 0.0, math.degrees(ang)), shadow=False)
        o.scale = (sc_xy, sc_xy * 1.15, sc_z)
        dust_puffs.append(o)
    # 8 swirling turbulent Mach-stem condensation vapor puffs hugging the lower shockfront base
    for i in range(8):
        ang = math.radians(122.0 + 116.0 * i / 7.0)
        r_u = 1.00 + 0.03 * math.cos(i * 2.3)
        bm_c = BV._build_billowing_cloud_bm(cond_lobes, subdiv=3, sink_floor_z=-0.05)
        oc = BV.mesh_from_bm(col, f"VFX_Mach_CondCollar_{i:02d}", bm_c, [mats["mach_dust_veil"]], parent, loc=(r_u * math.cos(ang), r_u * math.sin(ang), 0.10), rot_deg=(0.0, 0.0, math.degrees(ang)), shadow=False)
        oc.scale = (0.30, 0.38, 0.46 + 0.12 * (i % 3))
        cond_puffs.append(oc)
    return dust_puffs, cond_puffs


def build_mach_gravel_chips(col: Any, mats: dict[str, Any]) -> list[Any]:
    """72 dense angular dark asphalt & gravel chips whipped violently at supersonic shockfront foot."""
    chips: list[Any] = []
    mat_dark = mats.get("boron_ceramic") or mats.get("scorch_char")
    mat_lite = mats.get("concrete_barrier") or mat_dark
    for i in range(72):
        bm = bmesh.new()
        r = 0.008 + (i % 5) * 0.0044
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        for v in ret["verts"]:
            v.co = Vector((v.co.x * (1.30 + 0.25 * (i % 3)), v.co.y * 0.80, v.co.z * 0.58))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        ch = BV.mesh_from_bm(col, f"VFX_Mach_Gravel_{i:02d}", bm, [mat_dark if (i % 3 != 0) else mat_lite], smooth=False, shadow=False)
        y0 = -1.75 + (i * 0.137) % 3.40
        x_start = 2.85 - (i % 11) * 0.15
        z_peak = 0.05 + (i % 8) * 0.085
        spd = 2.15 + (i % 7) * 0.40
        for f in (1040, 1090, 1140, 1190, 1240, 1300, 1346):
            u = C.clamp((f - 1040.0) / 306.0, 0.0, 1.0)
            arc = math.sin(math.pi * min(1.0, u * 1.15))
            ch.location = Vector((x_start - spd * u, y0 + 0.22 * math.sin(u * 3.0 + i), max(0.012, 0.02 + z_peak * arc)))
            ch.rotation_euler = Euler((u * 14.0 + i, u * 11.0 + i * 0.6, u * 9.0), "XYZ")
            ch.keyframe_insert("location", frame=f)
            ch.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(ch, [(1040, 1346)], total_frames=C.TOTAL_FRAMES)
        chips.append(ch)
    return chips


def load_xray_anatomical_skull(col: Any, suit_root: Any, mat: Any) -> list[Any]:
    """Load real sculpted translucent anatomical X-ray human skull + C1-C6 cervical spine (`skull_real.glb`)."""
    skull_path = ASSETS_DIR / "skull_real.glb"
    if skull_path.is_file():
        root = cc0.import_3d_asset(skull_path, root_name="Hero_XRay_AnatomicalSkull", collection=col, ground_z0=False)
        root.parent = suit_root
        # skull_real.glb faces -X natively -> rotZ=180° faces +X; centered at Z=1.608 puts cranium top at 1.758 & jaw at 1.546!
        root.location = Vector((0.012, 0.0, 1.608))
        root.rotation_euler = Euler((0.0, 0.0, math.radians(180.0)), "XYZ")
        root.scale = (1.04, 1.04, 1.04)
        meshes: list[Any] = []
        stack = [root]
        while stack:
            cur = stack.pop()
            stack.extend(cur.children)
            if cur.type == "MESH":
                cur.visible_shadow = False
                BV.set_mat(cur, mat)
                for p in cur.data.polygons:
                    p.use_smooth = True
                meshes.append(cur)
        return meshes
    # Fallback sculpted cranium if GLB missing
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=22, radius=0.095)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return [BV.mesh_from_bm(col, "EOD_XRay_Cranium_Outline", bm, [mat], suit_root, loc=(0.014, 0.0, 1.648), shadow=False)]


def _make_sweeping_shock_arc_bm(
    ry: float, rz: float, half_w: float = 0.022, bow_x: float = -0.038, u_segs: int = 56, v_segs: int = 12,
) -> Any:
    """Curved translucent 3D Fresnel barotrauma pressure-wave crescent shell sweeping across thorax/ear (ZERO opaque slabs!)."""
    bm = bmesh.new()
    grid: list[list[Any]] = []
    for iv in range(v_segs + 1):
        v = iv / float(v_segs)  # 0..1 across wave depth
        s = 2.0 * v - 1.0       # -1..+1
        x_slice = s * half_w
        rad_sc = 1.0 - 0.14 * (s * s) - 0.06 * s
        row: list[Any] = []
        for iu in range(u_segs):
            a = 2.0 * math.pi * iu / float(u_segs)
            ca, sa = math.cos(a), math.sin(a)
            x_curve = x_slice + bow_x * (0.45 + 0.55 * (1.0 - ca * ca * 0.45))
            row.append(bm.verts.new((x_curve, ry * rad_sc * ca, rz * rad_sc * sa)))
        grid.append(row)
    for iv in range(v_segs):
        for iu in range(u_segs):
            niu = (iu + 1) % u_segs
            bm.faces.new((grid[iv][iu], grid[iv][niu], grid[iv + 1][niu], grid[iv + 1][iu]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _make_thin_ripple_arc_bm(ry: float, rz: float, r_tube: float, bow_x: float = -0.012, u_segs: int = 44, v_segs: int = 10) -> Any:
    """Crisp glowing 3D acoustic ripple ring for ear-canal shock pulse."""
    bm = bmesh.new()
    grid: list[list[Any]] = []
    for i in range(u_segs):
        a = 2.0 * math.pi * i / float(u_segs)
        ca, sa = math.cos(a), math.sin(a)
        row: list[Any] = []
        for j in range(v_segs):
            b = 2.0 * math.pi * j / float(v_segs)
            cb, sb = math.cos(b), math.sin(b)
            x_bow = bow_x * (1.0 - ca * ca * 0.5)
            row.append(bm.verts.new((x_bow + r_tube * sb, (ry + r_tube * cb) * ca, (rz + r_tube * cb) * sa)))
        grid.append(row)
    for i in range(u_segs):
        ni = (i + 1) % u_segs
        for j in range(v_segs):
            nj = (j + 1) % v_segs
            bm.faces.new((grid[i][j], grid[ni][j], grid[ni][nj], grid[i][nj]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def build_xray_trachea_stem(col: Any, suit_root: Any, mat: Any) -> Any:
    """Subtle translucent white vertical cartilaginous trachea stem connecting bronchial tree up into the neck/throat."""
    bm, segs, rings = bmesh.new(), 28, 36
    p0 = Vector((0.014, -0.005, 1.404))
    p1 = Vector((0.021, 0.000, 1.542))
    grid: list[list[Any]] = []
    for k in range(rings):
        u = k / float(rings - 1)
        # Local origin at p0 so Z_local runs 0.0..0.138 for smooth shader top-fade & C-ring banding!
        cx = C.lerp(0.0, p1.x - p0.x, u) + 0.0025 * math.sin(u * math.pi)
        cy = C.lerp(0.0, p1.y - p0.y, u)
        cz = C.lerp(0.0, p1.z - p0.z, u)
        ring_wave = 1.0 + 0.055 * math.sin(u * math.pi * 30.0)
        flare_bot = 1.0 + 0.22 * ((1.0 - min(1.0, u / 0.18)) ** 2.0)
        taper_top = 1.0 - 0.10 * (max(0.0, (u - 0.78) / 0.22) ** 1.6)
        rx = 0.0084 * ring_wave * flare_bot * taper_top
        ry = 0.0098 * ring_wave * flare_bot * taper_top
        grid.append([bm.verts.new((cx + rx * math.cos(2.0 * math.pi * s / segs), cy + ry * math.sin(2.0 * math.pi * s / segs), cz)) for s in range(segs)])
    for k in range(rings - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((grid[k][s], grid[k][ns], grid[k + 1][ns], grid[k + 1][s]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return BV.mesh_from_bm(col, "EOD_XRay_Trachea_Stem", bm, [mat], suit_root, loc=tuple(p0), shadow=False)


def build_barotrauma_pressure_waves(col: Any, suit_root: Any, mats: dict[str, Any]) -> list[Any]:
    """4 sleek feathered concentric amber-crimson pressure-wavefront arcs strictly inside anterior-mid ribcage + 2 ear arcs."""
    waves: list[Any] = []
    chest_specs = (
        ("VFX_Barotrauma_ChestWave_0", (0.090, 0.0, 1.320), 0.114, 0.130, 0.015, -0.018),
        ("VFX_Barotrauma_ChestWave_1", (0.055, 0.0, 1.320), 0.112, 0.128, 0.015, -0.016),
        ("VFX_Barotrauma_ChestWave_2", (0.020, 0.0, 1.320), 0.110, 0.126, 0.014, -0.014),
        ("VFX_Barotrauma_ChestWave_3", (-0.015, 0.0, 1.320), 0.106, 0.122, 0.014, -0.012),
    )
    for nm, ctr, ry, rz, hw, bx in chest_specs:
        waves.append(BV.mesh_from_bm(col, nm, _make_sweeping_shock_arc_bm(ry, rz, half_w=hw, bow_x=bx), [mats["barotrauma_wave"]], suit_root, loc=ctr, shadow=False))
    ear_specs = (
        ("VFX_Barotrauma_EarWave_0", (0.05, -0.072, 1.648), 0.048, 0.052, 0.011, -0.014, "ear_stress_glow"),
        ("VFX_Barotrauma_EarWave_1", (0.01, -0.072, 1.648), 0.036, 0.040, 0.010, -0.011, "ear_stress_glow"),
    )
    for nm, ctr, ry, rz, hw, bx, mk in ear_specs:
        waves.append(BV.mesh_from_bm(col, nm, _make_sweeping_shock_arc_bm(ry, rz, half_w=hw, bow_x=bx), [mats[mk]], suit_root, loc=ctr, shadow=False))
    return waves


def build_anatomical_ear_canal_and_waves(col: Any, ear_root: Any, mats: dict[str, Any]) -> tuple[Any, list[Any]]:
    """Delicate ear canal outline + 3 crisp glowing amber-crimson acoustic ripples pulsing directly into eardrum & cochlea."""
    bm_c, segs, rings = bmesh.new(), 24, 12
    grid: list[list[Any]] = []
    for k in range(rings):
        u = k / float(rings - 1)
        cx = C.lerp(0.009, 0.036, u)
        cy = 0.0012 * math.sin(u * math.pi)
        cz = 0.001 + 0.0012 * math.sin(u * math.pi * 0.85)
        flare = 1.0 + 0.55 * (max(0.0, (u - 0.62) / 0.38) ** 1.8)
        r_y = C.lerp(0.0054, 0.0074, u) * flare
        r_z = C.lerp(0.0062, 0.0084, u) * flare
        grid.append([bm_c.verts.new((cx, cy + r_y * math.cos(2.0 * math.pi * s / segs), cz + r_z * math.sin(2.0 * math.pi * s / segs))) for s in range(segs)])
    for k in range(rings - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm_c.faces.new((grid[k][s], grid[k][ns], grid[k + 1][ns], grid[k + 1][s]))
    bmesh.ops.recalc_face_normals(bm_c, faces=list(bm_c.faces))
    canal_obj = BV.mesh_from_bm(col, "EOD_XRay_Ear_Canal", bm_c, [mats["ear_canal_xray"]], ear_root, shadow=False)

    ear_waves: list[Any] = []
    for idx in range(3):
        bm_r = _make_thin_ripple_arc_bm(0.0072, 0.0082, 0.0017, bow_x=-0.002, u_segs=32, v_segs=10)
        ear_waves.append(BV.mesh_from_bm(col, f"VFX_Ear_AcousticWave_{idx}", bm_r, [mats["ear_stress_glow"]], ear_root, shadow=False))
    return canal_obj, ear_waves
