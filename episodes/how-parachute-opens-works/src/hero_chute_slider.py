"""hero_chute_slider.py — Upward-Billowing Pillowed Slider, Non-Z-Fighting X-Tapes, Machined Grommets & Aero Streamlines (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import parachute_contract as C

EP_DIR = Path(__file__).resolve().parent.parent


def _mesh_obj(col: Any, name: str, bm: Any, mats: list[Any], parent: Any, *, smooth: bool = True, shadow: bool = False) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = shadow
    if col not in obj.users_collection:
        col.objects.link(obj)
    obj.parent = parent
    return obj


def _load_bold_font() -> Any | None:
    for p in (EP_DIR / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if p.is_file():
            try:
                return bpy.data.fonts.load(str(p), check_existing=True)
            except Exception:
                continue
    return None


def slider_dome_z(x: float, y: float, sx: float, sy: float) -> float:
    """Upward-billowing ripstop nylon pillow dome with flattened 48mm reinforced grommet corner seats (ZERO grommet clip!)."""
    ux = min(1.0, abs(x) / max(1e-4, sx))
    uy = min(1.0, abs(y) / max(1e-4, sy))
    # Pressurized upward pillow loft (~10.8cm peak) + subtle diagonal corner tension creases
    raw_cup = 0.108 * (max(0.0, 1.0 - ux * ux) ** 0.88) * (max(0.0, 1.0 - uy * uy) ** 0.88)
    ripple = 0.0042 * math.sin(ux * math.pi * 3.0) * math.cos(uy * math.pi * 2.0) * max(0.0, 1.0 - 0.72 * ux * uy)
    # Smoothly level each 48mm grommet corner seat toward z=0.008 so rolled stainless flanges sit 100% flush with zero BVH overlap!
    seat_blend = 1.0
    for _, gx, gy in C.GROMMET_OFFSETS:
        d = math.hypot(x - gx, y - gy)
        seat_blend *= C.smoothstep(0.044, 0.088, d)
    return 0.008 + (raw_cup + ripple) * seat_blend


def add_curved_ribbon(
    bm: Any, pts: list[Vector], max_r: float, segs: int = 8, taper_pow: float = 1.15,
) -> None:
    """Extrude a smooth tapered aerodynamic streamline tube along an explicit 3D curve `pts`."""
    rings: list[list[Any]] = []
    n = len(pts)
    for k, p in enumerate(pts):
        u = k / float(max(1, n - 1))
        taper = max(0.0, math.sin(math.pi * u)) ** taper_pow
        r = max(0.0008, max_r * taper)
        tang = (pts[min(n - 1, k + 1)] - pts[max(0, k - 1)]).normalized()
        up = Vector((1.0, 0.0, 0.0)) if abs(tang.z) > 0.92 else Vector((0.0, 0.0, 1.0))
        u_ax = tang.cross(up).normalized()
        v_ax = tang.cross(u_ax).normalized()
        rings.append([bm.verts.new(p + r * (math.cos(2.0 * math.pi * s / segs) * u_ax + math.sin(2.0 * math.pi * s / segs) * v_ax)) for s in range(segs)])
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))


def build_machined_grommet(col: Any, name: str, mat: Any, parent: Any, loc: Vector) -> tuple[Any, Any]:
    """Precision-machined brushed stainless-steel #8 slider grommet (48x20 rolled-flange eyelet clearing +-2.3mm cloth)."""
    g_root = bpy.data.objects.new(name, None)
    g_root.empty_display_type, g_root.empty_display_size, g_root.location = "PLAIN_AXES", 0.025, loc
    col.objects.link(g_root)
    g_root.parent = parent

    bm = bmesh.new()
    n_rad, n_prof = 48, 20
    # Inner bore r=0.0225m, waist r=0.0348m (<0.0365m cloth hole), flange z=+-0.0036..0.0074m clearing +-0.0023m cloth cleanly!
    prof: list[tuple[float, float]] = [
        (0.0225, -0.0048), (0.0234, -0.0064), (0.0262, -0.0074), (0.0328, -0.0074),
        (0.0388, -0.0064), (0.0414, -0.0048), (0.0405, -0.0036), (0.0368, -0.0035),
        (0.0348, -0.0022), (0.0348,  0.0022), (0.0368,  0.0035), (0.0405,  0.0036),
        (0.0414,  0.0048), (0.0388,  0.0064), (0.0328,  0.0074), (0.0262,  0.0074),
        (0.0234,  0.0064), (0.0225,  0.0048), (0.0222,  0.0016), (0.0222, -0.0016),
    ]
    rings: list[list[Any]] = []
    for k in range(n_rad):
        ang = 2.0 * math.pi * k / float(n_rad)
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([bm.verts.new((r * ca, r * sa, z)) for r, z in prof])
    for k in range(n_rad):
        nk = (k + 1) % n_rad
        for p in range(n_prof):
            np = (p + 1) % n_prof
            bm.faces.new((rings[k][p], rings[nk][p], rings[nk][np], rings[k][np]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = _mesh_obj(col, f"{name}_Eyelet", bm, [mat], g_root, smooth=True, shadow=True)
    return g_root, obj


def build_slider_webbing_and_brand(col: Any, mats: dict[str, Any], s_root: Any, sx: float, sy: float) -> tuple[Any, Any]:
    """Clean stitched Cordura perimeter binding + non-Z-fighting diagonal X-tapes + locked centered matte `GOYAL S MO` stencil."""
    bm_w = bmesh.new()

    def _near_grommet(px: float, py: float, rad: float = 0.041) -> bool:
        return any(math.hypot(px - gx, py - gy) < rad for _, gx, gy in C.GROMMET_OFFSETS)

    def _add_tape(p0: tuple[float, float], p1: tuple[float, float], w: float, z_lift: float, segs: int = 64, cross_bump: float = 0.0, skip_grom: bool = True) -> None:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        ln = max(1e-5, math.hypot(dx, dy))
        nx_v, ny_v = -dy / ln * (0.5 * w), dx / ln * (0.5 * w)
        prev = None
        for k in range(segs + 1):
            u = k / float(segs)
            px, py = p0[0] + dx * u, p0[1] + dy * u
            if skip_grom and _near_grommet(px, py, 0.043):
                prev = None
                continue
            over = cross_bump * math.exp(-((u - 0.5) / 0.16) ** 2) if cross_bump > 0.0 else 0.0
            zd = slider_dome_z(px, py, sx, sy) + z_lift + over
            v0 = bm_w.verts.new((px - nx_v, py - ny_v, zd))
            v1 = bm_w.verts.new((px + nx_v, py + ny_v, zd))
            if prev is not None:
                f = bm_w.faces.new((prev[0], prev[1], v1, v0))
                if f.normal.z < 0.0:
                    f.normal_flip()
            prev = (v0, v1)

    # Clean 4-side stitched perimeter Cordura binding + smooth continuous diagonal X-tapes terminating cleanly at grommet collar rings!
    gx_m, gy_m = 0.29, 0.21
    d_diag = math.hypot(2.0 * gx_m, 2.0 * gy_m)
    ux_d, uy_d = (2.0 * gx_m) / d_diag, (2.0 * gy_m) / d_diag
    inset = 0.046  # exact outer collar radius -> ZERO corner kinks or abrupt truncation!
    for p0, p1, w, zl, cb, sg in (
        ((-sx + 0.015, -sy), (-sx + 0.015, sy), 0.028, 0.0046, 0.0, True),
        (( sx - 0.015, -sy), ( sx - 0.015, sy), 0.028, 0.0046, 0.0, True),
        ((-sx, -sy + 0.015), ( sx, -sy + 0.015), 0.028, 0.0046, 0.0, True),
        ((-sx,  sy - 0.015), ( sx,  sy - 0.015), 0.028, 0.0046, 0.0, True),
        ((-gx_m + ux_d * inset, -gy_m + uy_d * inset), ( gx_m - ux_d * inset,  gy_m - uy_d * inset), 0.028, 0.0052, 0.0, False),
        ((-gx_m + ux_d * inset,  gy_m - uy_d * inset), ( gx_m - ux_d * inset, -gy_m + uy_d * inset), 0.028, 0.0052, 0.0042, False),
    ):
        _add_tape(p0, p1, w, z_lift=zl, segs=64, cross_bump=cb, skip_grom=sg)

    # Reinforced stitched webbing collars cleanly framing each brushed stainless grommet (ZERO bore block!)
    r_in, r_out, r_segs = 0.0405, 0.0525, 32
    for _, gx, gy in C.GROMMET_OFFSETS:
        gz = slider_dome_z(gx, gy, sx, sy)
        vi = [bm_w.verts.new((gx + r_in * math.cos(2 * math.pi * k / r_segs), gy + r_in * math.sin(2 * math.pi * k / r_segs), gz + 0.0048)) for k in range(r_segs)]
        vo = [bm_w.verts.new((gx + r_out * math.cos(2 * math.pi * k / r_segs), gy + r_out * math.sin(2 * math.pi * k / r_segs), gz + 0.0046)) for k in range(r_segs)]
        for k in range(r_segs):
            nk = (k + 1) % r_segs
            f = bm_w.faces.new((vi[k], vo[k], vo[nk], vi[nk]))
            if f.normal.z < 0.0:
                f.normal_flip()

    tapes = _mesh_obj(col, "Hero_Slider_WebbingTapes", bm_w, [mats.get("slider_webbing_dark") or mats.get("harness_webbing")], s_root, smooth=True, shadow=True)
    tsub = tapes.modifiers.new("StrapSmooth", "SUBSURF")
    tsub.levels, tsub.render_levels = 1, 1
    tsol = tapes.modifiers.new("Solidify", "SOLIDIFY")
    tsol.thickness, tsol.offset = 0.0032, -0.35
    tapes.shape_key_add(name="Basis", from_mix=False)
    sk_col = tapes.shape_key_add(name="Collapsed", from_mix=False)
    for idx, v in enumerate(tapes.data.vertices):
        fold = 0.010 * math.sin(v.co.x * 16.0) * math.cos(v.co.y * 14.0)
        sk_col.data[idx].co = Vector((v.co.x, v.co.y, v.co.z * 0.22 + fold))
    sk_col.value = 0.0

    # LOCKED razor-sharp matte charcoal `GOYAL S MO` stencil centered cleanly on front triangle of pillowed slider!
    cv = bpy.data.curves.new("Hero_SliderBrand_TxtCurve", type="FONT")
    bf = _load_bold_font()
    if bf is not None:
        cv.font = bf
    cv.body, cv.align_x, cv.align_y, cv.size, cv.extrude, cv.bevel_depth = C.BRAND_MARK, "CENTER", "CENTER", 0.044, 0.0008, 0.0002
    if mats.get("stencil_brand_dark") is not None:
        cv.materials.append(mats["stencil_brand_dark"])
    brand_s = bpy.data.objects.new("Hero_SliderBrandPrint", cv)
    y_br = -0.156
    z_br = slider_dome_z(0.0, y_br, sx, sy) + 0.0046
    dz_dy = (slider_dome_z(0.0, y_br + 0.02, sx, sy) - slider_dome_z(0.0, y_br - 0.02, sx, sy)) / 0.04
    brand_s.location = Vector((0.0, y_br, z_br))
    brand_s.rotation_euler = Euler((math.atan(dz_dy), 0.0, 0.0), "XYZ")
    brand_s.visible_shadow = False
    col.objects.link(brand_s)
    brand_s.parent = s_root
    return tapes, brand_s


def build_slider_macro_vfx(col: Any, mats: dict[str, Any], s_root: Any, sx: float, sy: float) -> dict[str, Any]:
    """Beat 2B upward airflow streamlines pressing into billowing slider belly + subtle amber friction glow at 4 grommets."""
    # 1. 10 upward aerodynamic airflow streamlines rising from below, pressing against pillowed slider belly & spilling around edges
    bm_sf = bmesh.new()
    for i in range(10):
        ang = 2.0 * math.pi * (i / 10.0) + 0.18
        ex, ey = (sx + 0.075) * math.cos(ang), (sy + 0.065) * math.sin(ang)
        ix, iy = 0.28 * sx * math.cos(ang), 0.28 * sy * math.sin(ang)
        pts: list[Vector] = []
        for k in range(24):
            u = k / 23.0
            if u < 0.52:
                uu = u / 0.52
                px, py = C.lerp(ix * 0.65, ex * 0.85, uu ** 1.35), C.lerp(iy * 0.65, ey * 0.85, uu ** 1.35)
                pz = C.lerp(-0.48, -0.025, uu ** 0.72)
            else:
                uu = (u - 0.52) / 0.48
                px, py = C.lerp(ex * 0.85, ex * 1.28, uu), C.lerp(ey * 0.85, ey * 1.28, uu)
                pz = C.lerp(-0.025, 0.44, uu ** 1.15)
            pts.append(Vector((px, py, pz)))
        add_curved_ribbon(bm_sf, pts, max_r=0.0055, segs=8, taper_pow=1.2)
    slider_air = _mesh_obj(col, "Hero_VFX_SliderAirflow", bm_sf, [mats.get("airflow_streamline")], s_root, smooth=True, shadow=False)

    # 2. Subtle warm-amber friction glow collars hugging the inner bore / line-contact zones of the 4 stainless grommets
    bm_fg = bmesh.new()
    n_seg = 24
    for _, gx, gy in C.GROMMET_OFFSETS:
        gz = slider_dome_z(gx, gy, sx, sy)
        r_maj, r_min = 0.0215, 0.0072
        rings: list[list[Any]] = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            ca, sa = math.cos(a), math.sin(a)
            row = []
            for p in range(10):
                b = 2.0 * math.pi * p / 10.0
                rr = r_maj + r_min * math.cos(b)
                row.append(bm_fg.verts.new((gx + rr * ca, gy + rr * sa, gz + r_min * math.sin(b))))
            rings.append(row)
        for k in range(n_seg):
            nk = (k + 1) % n_seg
            for p in range(10):
                np = (p + 1) % 10
                bm_fg.faces.new((rings[k][p], rings[nk][p], rings[nk][np], rings[k][np]))
    bmesh.ops.recalc_face_normals(bm_fg, faces=list(bm_fg.faces))
    grom_glow = _mesh_obj(col, "Hero_VFX_GrommetFrictionGlow", bm_fg, [mats.get("grommet_friction_glow")], s_root, smooth=True, shadow=False)
    return {"slider_airflow": slider_air, "grommet_glow": grom_glow}


def build_ramair_and_pilot_streamlines(col: Any, mats: dict[str, Any], canopy_root: Any, pilot_root: Any) -> dict[str, Any]:
    """Beat 3B (`1344`) outward ram-air streamlines pushing slider down + Beat 1B (`366`) pilot-chute drag streamlines."""
    # Beat 3B: sleek outward-pressure streamlines sweeping from open curved canopy mouths downward along spreading lines
    bm_ra = bmesh.new()
    for sx_s in (-1.0, 1.0):
        for idx, (x_top, y_top, x_bot) in enumerate(((0.55, -1.05, 0.26), (1.35, -0.95, 0.42), (2.15, -0.82, 0.56), (1.05, 0.45, 0.36))):
            pts = []
            for k in range(22):
                u = k / 21.0
                px = sx_s * C.lerp(x_top, x_bot, u ** 1.10) + sx_s * 0.22 * math.sin(math.pi * u)
                py = C.lerp(y_top - 0.35, y_top * 0.25, u)
                pz = C.lerp(0.18, -2.05, u)
                pts.append(Vector((px, py, pz)))
            add_curved_ribbon(bm_ra, pts, max_r=0.018, segs=8, taper_pow=1.15)
    ramair_flow = _mesh_obj(col, "Hero_VFX_RamAirDescent", bm_ra, [mats.get("airflow_streamline")], canopy_root, smooth=True, shadow=False)

    # Beat 1B (`366`): ultra-soft feathered drag streamlines curling gently around billowing 8-gore pilot chute crown
    bm_pf = bmesh.new()
    for i in range(6):
        ang = 2.0 * math.pi * (i / 6.0) + 0.3
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [
            Vector((ca * (0.20 + 0.34 * math.sin(math.pi * (k / 19.0)) + 0.14 * (k / 19.0)),
                    sa * (0.20 + 0.34 * math.sin(math.pi * (k / 19.0)) + 0.14 * (k / 19.0)),
                    C.lerp(-0.52, 0.65, k / 19.0)))
            for k in range(20)
        ]
        add_curved_ribbon(bm_pf, pts, max_r=0.0042, segs=8, taper_pow=2.2)
    pilot_flow = _mesh_obj(col, "Hero_VFX_PilotDragFlow", bm_pf, [mats.get("airflow_streamline")], pilot_root, smooth=True, shadow=False)
    return {"ramair_airflow": ramair_flow, "pilot_airflow": pilot_flow}
