"""hero_katana.py — V2 Museum-Grade Curved Katana (Micro-Beveled Shinogi Ridge, Slim Beveled Brass Habaki, Ornate Tsuba & Exposed 10.2cm Silk Tsuka, <= 310 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import katana_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish_mesh(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_shinogi_zukuri_blade(col: Any, mats: dict[str, Any], katana_root: Any) -> Any:
    """Curved `shinogi-zukuri` diamond katana blade (`ha` edge at -X=0, micro-beveled `shinogi` specular ridge, swept `kissaki`)."""
    bm = bmesh.new()
    n_z = 68
    rings: list[list[Any]] = []
    z0, z1 = C.BLADE_Z_HABAKI_TOP, C.BLADE_Z_TIP

    for i in range(n_z):
        u = i / float(n_z - 1)
        z = C.lerp(z0, z1, u)
        x_curve = C.blade_sori_x(z)

        if u <= 0.84:
            p = u / 0.84
            w = C.lerp(C.BLADE_WIDTH_BASE, C.BLADE_WIDTH_TIP, p)
            ht = C.lerp(C.BLADE_HALF_THICK, C.BLADE_HALF_THICK * 0.76, p)
            x_ha = x_curve
            x_mune = x_curve + w
            x_sh = x_ha + C.BLADE_SHINOGI_U * w
            x_ms = x_ha + 0.92 * w
        else:
            q = (u - 0.84) / 0.16
            x_mune = x_curve + C.BLADE_WIDTH_TIP * C.lerp(1.0, 0.98, q)
            x_ha = C.lerp(x_curve, x_mune - 0.0005, q ** 1.65)
            w = max(0.0005, x_mune - x_ha)
            ht = max(0.00022, C.BLADE_HALF_THICK * 0.76 * (1.0 - q * 0.96))
            x_sh = x_ha + C.lerp(C.BLADE_SHINOGI_U, 0.62, q) * w
            x_ms = x_ha + 0.92 * w

        # 17-point `shinogi-zukuri` cross-section: smooth curved `shinogi-ji`/`mune` along Z with crisp supporting micro-bevels at `shinogi` & `mune`!
        x_j1 = C.lerp(x_ha, x_sh, 0.34)
        x_j2 = C.lerp(x_ha, x_sh, 0.68)
        sh_b = min(0.00050, w * 0.011)
        ms_b = min(0.00048, w * 0.010)
        y_ha = min(0.00016, ht * 0.12)
        y_j1, y_j2 = ht * 0.48, ht * 0.84
        y_sh_a, y_sh_b = ht * 0.990, ht
        y_ms_a, y_ms_b = ht * 0.790, ht * 0.768
        x_mn_s = x_mune - min(0.00038, w * 0.009)
        y_mn_s = ht * 0.06
        pts = (
            (x_ha, -y_ha), (x_j1, -y_j1), (x_j2, -y_j2),
            (x_sh - sh_b, -y_sh_a), (x_sh + sh_b, -y_sh_b),
            (x_ms - ms_b, -y_ms_a), (x_ms + ms_b, -y_ms_b),
            (x_mn_s, -y_mn_s), (x_mune, 0.0), (x_mn_s, y_mn_s),
            (x_ms + ms_b, y_ms_b), (x_ms - ms_b, y_ms_a),
            (x_sh + sh_b, y_sh_b), (x_sh - sh_b, y_sh_a),
            (x_j2, y_j2), (x_j1, y_j1), (x_ha, y_ha),
        )
        rings.append([bm.verts.new((px, py, z)) for px, py in pts])

    # Mat 0 = `katana_steel_hamon` (ha + convex ji + shinogi crest); Mat 1 = `katana_spine_mirror` (smooth curved shinogi-ji + mune)
    spine_segs = {4, 5, 6, 7, 8, 9, 10, 11}
    for i in range(n_z - 1):
        r0, r1 = rings[i], rings[i + 1]
        n_p = len(r0)
        for s in range(n_p):
            sn = (s + 1) % n_p
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = 1 if (s in spine_segs) else 0
            f.smooth = True

    bm.faces.new(list(reversed(rings[0]))).material_index = 1
    bm.faces.new(rings[-1]).material_index = 0
    return _finish_mesh("Hero_Katana_Blade", bm, [mats["katana_steel_hamon"], mats["katana_spine_mirror"]], col, katana_root)


def _build_brass_habaki(col: Any, mats: dict[str, Any], katana_root: Any) -> Any:
    """Slim snug-fitting Japanese brass `habaki` collar with crisp beveled upper shoulder + twin oval brass `seppa` spacers."""
    bm = bmesh.new()
    z0, z1 = C.HABAKI_Z0, C.BLADE_Z_HABAKI_TOP + 0.0025
    # Profile stations with crisp beveled top shoulder (u=0.90..1.00 tapers tightly onto blade flats)
    u_stops = (0.0, 0.15, 0.45, 0.78, 0.90, 0.96, 1.0)
    rings: list[list[Any]] = []
    for u in u_stops:
        z = C.lerp(z0, z1, u)
        x_c = C.blade_sori_x(z)
        shoulder = C.smoothstep(0.88, 1.0, u)
        w = C.lerp(C.BLADE_WIDTH_BASE + 0.0046, C.BLADE_WIDTH_BASE + 0.0020, u) - 0.0014 * shoulder
        ht = C.lerp(C.BLADE_HALF_THICK + 0.0028, C.BLADE_HALF_THICK + 0.0012, u) - 0.0009 * shoulder
        x0 = x_c - C.lerp(0.0024, 0.0010, u) + 0.0006 * shoulder
        x1 = x0 + w
        xm = x0 + 0.68 * w
        pts = (
            (x0, -ht * 0.22), (x0 + 0.0025, -ht * 0.74), (xm, -ht), (x1 - 0.003, -ht * 0.88), (x1, -ht * 0.30),
            (x1, ht * 0.30), (x1 - 0.003, ht * 0.88), (xm, ht), (x0 + 0.0025, ht * 0.74), (x0, ht * 0.22),
        )
        rings.append([bm.verts.new((px, py, z)) for px, py in pts])

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(len(r0)):
            sn = (s + 1) % len(r0)
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index, f.smooth = 0, True
    bm.faces.new(list(reversed(rings[0]))).material_index = 0
    bm.faces.new(rings[-1]).material_index = 0

    # Twin oval brass `seppa` spacers above & below tsuba guard
    xc_ts = C.blade_sori_x(C.TSUBA_Z) + 0.5 * C.BLADE_WIDTH_BASE
    for z_sep in (C.TSUBA_Z + 0.0054, C.TSUBA_Z - 0.0054):
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=32, radius1=1.0, radius2=1.0, depth=0.0024)["verts"]
        vset = set(res)
        for v in res:
            v.co = Vector((xc_ts + v.co.x * 0.046, v.co.y * 0.023, z_sep + v.co.z))
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index, f.smooth = 0, True
    return _finish_mesh("Hero_Katana_Habaki", bm, [mats["brass_habaki"]], col, katana_root)


def _build_ornate_tsuba(col: Any, mats: dict[str, Any], katana_root: Any) -> Any:
    """Ornate beveled hammered dark iron `tsuba` oval guard with raised `mimi` rim & brass inlaid accent ring."""
    bm = bmesh.new()
    xc = C.blade_sori_x(C.TSUBA_Z) + 0.5 * C.BLADE_WIDTH_BASE
    rx, ry = 0.068, 0.056
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=1.0, radius2=1.0, depth=0.0086)["verts"]
    vset = set(res)
    for v in res:
        v.co = Vector((xc + v.co.x * rx, v.co.y * ry, C.TSUBA_Z + v.co.z))
    edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
    bev = bmesh.ops.bevel(bm, geom=edges, offset=0.0020, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    vset.update(bev.get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = 0, True

    for scale_r, tube_r, mat_i in ((0.955, 0.0048, 0), (0.815, 0.0020, 1)):
        n_seg, n_tube = 48, 12
        t_rings = []
        for i in range(n_seg):
            ang = 2.0 * math.pi * i / float(n_seg)
            cx_p, cy_p = xc + rx * scale_r * math.cos(ang), ry * scale_r * math.sin(ang)
            nr = Vector((math.cos(ang), math.sin(ang), 0.0)).normalized()
            row = []
            for j in range(n_tube):
                phi = 2.0 * math.pi * j / float(n_tube)
                p = Vector((cx_p, cy_p, C.TSUBA_Z)) + nr * (tube_r * math.cos(phi)) + Vector((0.0, 0.0, tube_r * math.sin(phi)))
                row.append(bm.verts.new(p))
            t_rings.append(row)
        for i in range(n_seg):
            r0, r1 = t_rings[i], t_rings[(i + 1) % n_seg]
            for j in range(n_tube):
                jn = (j + 1) % n_tube
                f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                f.material_index, f.smooth = mat_i, True

    for sy in (-1.0, 1.0):
        res_r = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.014, radius2=0.011, depth=0.0102)["verts"]
        rvset = set(res_r)
        for v in res_r:
            v.co = Vector((xc + v.co.x * 1.45, sy * 0.032 + v.co.y * 0.55, C.TSUBA_Z + v.co.z))
        for f in bm.faces:
            if all(v in rvset for v in f.verts):
                f.material_index, f.smooth = 0, True

    return _finish_mesh("Hero_Katana_Tsuba", bm, [mats["iron_tsuba"], mats["brass_habaki"]], col, katana_root)


def _build_silk_tsuka_handle(col: Any, mats: dict[str, Any], katana_root: Any) -> Any:
    """Exposed 10.2cm authentic silk-wrapped `tsuka` handle: pebbled `samegawa` diamonds, braided `tsuka-ito`, `fuchi` & brass `menuki`."""
    bm = bmesh.new()
    z_top, z_bot = C.TSUKA_EXPOSED_TOP_Z, C.TSUKA_Z0
    xc_base = C.blade_sori_x(z_top) + 0.5 * C.BLADE_WIDTH_BASE

    # 1. Oval pebbled ivory `samegawa` rayskin core (`mat_idx = 1`)
    n_z, n_s = 28, 32
    core_rings = []
    for i in range(n_z):
        u = i / float(n_z - 1)
        z = C.lerp(z_top, z_bot, u)
        waist = 1.0 - 0.07 * math.sin(u * math.pi)
        xc = xc_base + 0.008 * (u ** 1.6)
        rx, ry = 0.0295 * waist, 0.0180 * waist
        core_rings.append([bm.verts.new((xc + rx * math.cos(2 * math.pi * s / n_s), ry * math.sin(2 * math.pi * s / n_s), z)) for s in range(n_s)])
    for i in range(n_z - 1):
        r0, r1 = core_rings[i], core_rings[i + 1]
        for s in range(n_s):
            sn = (s + 1) % n_s
            f = bm.faces.new((r0[s], r1[s], r1[sn], r0[sn]))
            f.material_index, f.smooth = 1, True
    bm.faces.new(list(reversed(core_rings[0]))).material_index = 1
    bm.faces.new(core_rings[-1]).material_index = 1

    # 2. Hammered dark iron `fuchi` collar at top (`Z=-0.193..-0.209`) & `kashira` pommel cap at bottom (`mat_idx = 2`)
    for z_c, h_c in ((z_top - 0.0075, 0.016), (z_bot + 0.007, 0.015)):
        u_c = (z_top - z_c) / max(1e-4, z_top - z_bot)
        xc = xc_base + 0.008 * (u_c ** 1.6)
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=32, radius1=1.0, radius2=1.0, depth=h_c)["verts"]
        vset = set(res)
        for v in res:
            v.co = Vector((xc + v.co.x * 0.0322, v.co.y * 0.0210, z_c + v.co.z))
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index, f.smooth = 2, True

    # 3. 10 crisp alternating diamond-braided `tsuka-ito` silk wraps (`mat_idx = 0`), clearly showcasing rayskin diamonds!
    n_bands = 10
    for k in range(n_bands):
        z_mid = C.lerp(z_top - 0.023, z_bot + 0.020, k / float(n_bands - 1))
        for slope in (-0.0082, 0.0082):
            b_rings = []
            for s in range(32):
                ang = 2.0 * math.pi * s / 32.0
                # Opens crisp diamond windows along +/-Y revealing pebbled ivory samegawa rayskin!
                z_band = z_mid + slope * math.cos(ang)
                u_b = C.clamp((z_top - z_band) / max(1e-4, z_top - z_bot), 0.0, 1.0)
                xc = xc_base + 0.008 * (u_b ** 1.6)
                waist = 1.0 - 0.07 * math.sin(u_b * math.pi)
                rx, ry = 0.0324 * waist, 0.0208 * waist
                p_c = Vector((xc + rx * math.cos(ang), ry * math.sin(ang), z_band))
                n_out = Vector((math.cos(ang), math.sin(ang), 0.0)).normalized()
                row = [
                    bm.verts.new(p_c + n_out * 0.0024 + Vector((0.0, 0.0, -0.0040))),
                    bm.verts.new(p_c + n_out * 0.0030 + Vector((0.0, 0.0, 0.0040))),
                    bm.verts.new(p_c - n_out * 0.0012 + Vector((0.0, 0.0, 0.0040))),
                    bm.verts.new(p_c - n_out * 0.0012 + Vector((0.0, 0.0, -0.0040))),
                ]
                b_rings.append(row)
            for s in range(32):
                r0, r1 = b_rings[s], b_rings[(s + 1) % 32]
                for j in range(4):
                    jn = (j + 1) % 4
                    f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                    f.material_index, f.smooth = 0, True

    # 4. Slim low-profile sculpted curved brass `menuki` medallion nestled flush under central diamond silk crossover (`mat_idx = 3`)
    z_m = -0.2442
    u_m = C.clamp((z_top - z_m) / max(1e-4, z_top - z_bot), 0.0, 1.0)
    waist_m = 1.0 - 0.07 * math.sin(u_m * math.pi)
    xc_m = xc_base + 0.008 * (u_m ** 1.6)
    rx_c, ry_c = 0.0295 * waist_m, 0.0180 * waist_m
    n_seg = 24
    def _m_pt(dx: float, dz: float, lift: float) -> Any:
        ang_x = C.clamp(dx / max(1e-4, rx_c), -0.85, 0.85)
        px = xc_m + rx_c * math.sin(ang_x)
        py = -(ry_c + lift) * math.cos(ang_x)
        return bm.verts.new((px, py, z_m + dz))
    # 3 concentric stepped low-profile rings conforming tightly to oval rayskin (`lift = 0.0..1.7mm`, strictly inside silk wrap!)
    m_rings = []
    for rad_s, lift_m in ((1.00, 0.0001), (0.88, 0.0011), (0.52, 0.0017)):
        row = []
        for s in range(n_seg):
            a = 2.0 * math.pi * s / float(n_seg)
            # Subtle traditional diamond-oval mon relief silhouette (10.4mm x 16.4mm)
            pinch = 1.0 + 0.08 * math.cos(2.0 * a)
            row.append(_m_pt(0.0052 * rad_s * pinch * math.cos(a), 0.0082 * rad_s * math.sin(a), lift_m))
        m_rings.append(row)
    m_ctr = _m_pt(0.0, 0.0, 0.0019)
    for ri in range(len(m_rings) - 1):
        r0, r1 = m_rings[ri], m_rings[ri + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index, f.smooth = 3, True
    for s in range(n_seg):
        sn = (s + 1) % n_seg
        f = bm.faces.new((m_rings[-1][s], m_rings[-1][sn], m_ctr))
        f.material_index, f.smooth = 3, True

    return _finish_mesh(
        "Hero_Katana_Tsuka", bm,
        [mats["silk_tsuka_ito"], mats["samegawa_rayskin"], mats["iron_tsuba"], mats["brass_habaki"]],
        col, katana_root,
    )


def build_hero_katana(col: Any, mats: dict[str, Any], katana_root: Any) -> dict[str, Any]:
    """Assemble V2 museum-grade curved katana + micro-harmonic vibration response on supersonic contact."""
    blade = _build_shinogi_zukuri_blade(col, mats, katana_root)
    habaki = _build_brass_habaki(col, mats, katana_root)
    tsuba = _build_ornate_tsuba(col, mats, katana_root)
    tsuka = _build_silk_tsuka_handle(col, mats, katana_root)

    kf = sorted(set([1, 470, 536, 792, 798, C.TOTAL_FRAMES] + list(range(471, 520, 2)) + list(range(799, 880, 2))))
    for fi in kf:
        katana_root.location = Vector((0.0, C.blade_vibration_y(float(fi)), 0.0))
        katana_root.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(katana_root, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location",))
    return {"blade": blade, "habaki": habaki, "tsuba": tsuba, "tsuka": tsuka}
