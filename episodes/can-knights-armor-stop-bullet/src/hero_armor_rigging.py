"""hero_armor_rigging.py — V4 Clothed Quilted Tunic, Snug Forged Backplate & Flush Saddle-Brown Straps + Antique Buckles (<= 240 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import armor_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _orient_x(bm: Any, want_neg_x: bool) -> None:
    bm.normal_update()
    for f in bm.faces:
        if (want_neg_x and f.normal.x > 0.0) or ((not want_neg_x) and f.normal.x < 0.0):
            f.normal_flip()
    bm.normal_update()


def _finish(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, orient_x: int = 0) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if orient_x == -1:
        _orient_x(bm, True)
    elif orient_x == 1:
        _orient_x(bm, False)
    else:
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def plate_half_width(v_z: float) -> float:
    """Classic 15th/16th-century Gothic breastplate silhouette: hourglass waist -> broad chest -> deep armscye cutouts."""
    waist_pinch = 0.036 * (1.0 - C.smoothstep(0.0, 0.34, v_z))
    chest_flare = 0.012 * math.exp(-(((v_z - 0.56) / 0.22) ** 2))
    armscye_cut = 0.056 * (C.smoothstep(0.56, 0.96, v_z) ** 1.10)
    return C.PLATE_HALF_Y - waist_pinch + chest_flare - armscye_cut


def tunic_ellipse_at_z(z: float) -> tuple[float, float, float]:
    """Return (xc, rx, ry) of clothed medieval quilted gambeson tunic at height `z` (shared with rib containment QA)."""
    vz = C.clamp((z - C.TORSO_Z0) / (C.TORSO_Z1 - 0.014 - C.TORSO_Z0), 0.0, 1.0)
    wf = 0.84 + 0.16 * C.smoothstep(0.0, 0.48, vz) - 0.16 * C.smoothstep(0.76, 1.0, vz)
    return 0.135, 0.102 * wf, 0.146 * wf


def _backplate_pt(uy: float, z: float) -> tuple[float, float, float]:
    """Snug forged-steel backplate hugging quilted tunic & upper collar closely (ZERO upper hollow air gap!)."""
    xc, rx, ry = tunic_ellipse_at_z(z)
    vz = C.clamp((z - C.PLATE_Z0) / (C.PLATE_Z1 - C.PLATE_Z0), 0.0, 1.0)
    top_snug = C.lerp(0.0075, 0.0038, C.smoothstep(0.55, 1.0, vz))
    y = uy * (ry + C.lerp(0.005, 0.003, C.smoothstep(0.60, 1.0, vz)))
    x = xc + (rx + top_snug) * math.sqrt(max(0.05, 1.0 - (0.94 * uy) ** 2))
    return (x, y, z)


def _add_bar(bm: Any, ctr: Vector, ax: Vector, ay: Vector, az: Vector, sx: float, sy: float, sz: float) -> None:
    res = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    for v in res:
        v.co = ctr + ax * (v.co.x * sx) + ay * (v.co.y * sy) + az * (v.co.z * sz)


def _add_framed_buckle(bm: Any, ctr: Vector, tang: Vector, nrm: Vector, width: float, length: float) -> None:
    """Authentic open rectangular medieval antique-brass buckle (2 side rails + front/back bars + center tongue pin)."""
    t = tang.normalized()
    n = nrm.normalized()
    b = t.cross(n).normalized()
    bar_t, thick = 0.0026, 0.0030
    hw, hl = 0.5 * width, 0.5 * length
    _add_bar(bm, ctr - t * hl, t, n, b, bar_t, thick, width)
    _add_bar(bm, ctr + t * hl, t, n, b, bar_t, thick, width)
    _add_bar(bm, ctr - b * hw, t, n, b, length + bar_t, thick, bar_t)
    _add_bar(bm, ctr + b * hw, t, n, b, length + bar_t, thick, bar_t)
    _add_bar(bm, ctr + n * (0.35 * thick), t, n, b, length * 0.92, bar_t * 0.72, bar_t * 0.78)


def build_clothed_torso_and_backplate(col: Any, mats: dict[str, Any], plate_root: Any, torso_root: Any) -> tuple[Any, Any]:
    """Cylindrical diamond-quilted gambeson tunic with rounded padded neck collar hem + snug forged backplate."""
    bm_t = bmesh.new()
    n_u, n_z = 48, 42
    rings = []
    z_top = C.TORSO_Z1 - 0.014
    for iz in range(n_z):
        vz = iz / float(n_z - 1)
        z = C.lerp(C.TORSO_Z0, z_top, vz)
        xc, rx, ry = tunic_ellipse_at_z(z)
        # Taper/round top into subtle padded dark linen neck collar hem (ZERO flat cylinder stump!)
        collar_roll = 0.0028 * math.exp(-(((vz - 0.92) / 0.045) ** 2))
        neck_in = 1.0 - 0.34 * (C.smoothstep(0.92, 1.0, vz) ** 1.35)
        rx_c, ry_c = (rx + collar_roll) * neck_in, (ry + collar_roll) * neck_in
        z_c = z - 0.008 * C.smoothstep(0.95, 1.0, vz)
        row = []
        for iu in range(n_u):
            ang = 2.0 * math.pi * iu / float(n_u)
            ca, sa = math.cos(ang), math.sin(ang)
            x_base, y_v = xc + rx_c * ca, ry_c * sa
            s_arc = math.atan2(y_v, 0.13 - x_base) * 0.145
            q_env = 1.0 - C.smoothstep(0.88, 0.98, vz)
            q = 0.0012 * q_env * (abs(math.sin((s_arc + z_c) * 68.9655) * math.sin((s_arc - z_c) * 68.9655)) ** 0.5)
            x_v = max(C.plate_outer_x(y_v, z_c) + C.GAMBESON_X0 + 0.014, x_base + q * ca)
            row.append(bm_t.verts.new((x_v, y_v + q * sa, z_c)))
        rings.append(row)
    for iz in range(n_z - 1):
        for iu in range(n_u):
            un = (iu + 1) % n_u
            f = bm_t.faces.new((rings[iz][iu], rings[iz][un], rings[iz + 1][un], rings[iz + 1][iu]))
            f.material_index, f.smooth = 0, True
    bm_t.faces.new(list(reversed(rings[0]))).smooth = True
    bm_t.faces.new(rings[-1]).smooth = True
    tunic = _finish("Hero_Knight_Torso_Clothed", bm_t, [mats["gambeson"]], col, torso_root)
    SA.keyframe_visibility(tunic, [(1, 840), (1061, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    bm_b = bmesh.new()
    ny, nz = 36, 32
    bgrid = []
    for iz in range(nz):
        vz = iz / float(nz - 1)
        z = C.lerp(C.PLATE_Z0 + 0.005, C.PLATE_Z1 - 0.012, vz)
        row = [bm_b.verts.new(_backplate_pt(C.lerp(-1.0, 1.0, iy / float(ny - 1)), z)) for iy in range(ny)]
        bgrid.append(row)
    for iz in range(nz - 1):
        for iy in range(ny - 1):
            f = bm_b.faces.new((bgrid[iz][iy], bgrid[iz][iy + 1], bgrid[iz + 1][iy + 1], bgrid[iz + 1][iy]))
            f.material_index, f.smooth = 0, True
    backp = _finish("Hero_Backplate_Intact", bm_b, [mats["plate_cut"]], col, plate_root, orient_x=1)
    sol = backp.modifiers.new("BackThick", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0028, -1.0
    SA.keyframe_visibility(backp, [(1, 840), (1061, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return tunic, backp


def build_contoured_straps_and_buckles(col: Any, mats: dict[str, Any], plate_root: Any) -> list[Any]:
    """Dark espresso-brown leather straps wrapped strictly FLUSH around quilted tunic & anchored cleanly into snug backplate."""
    bm_l, bm_b = bmesh.new(), bmesh.new()

    # 2 shoulder straps seated flush on front collar -> curving snugly over tunic collar -> anchored onto backplate top
    for side in (-1.0, 1.0):
        yc = side * 0.078
        z0, z1 = 0.160, 0.162
        x0 = C.plate_outer_x(yc, z0) + 0.002
        _, _, ry1 = tunic_ellipse_at_z(z1)
        uy_b = C.clamp(abs(yc) / max(1e-4, ry1 + 0.004), 0.0, 0.92)
        x1, _, _ = _backplate_pt(uy_b, z1)
        x1 -= 0.004
        n_s = 20
        pts = [
            Vector((C.lerp(x0, x1, i / float(n_s - 1)), yc, C.lerp(z0, z1, i / float(n_s - 1)) + 0.025 * math.sin(math.pi * i / float(n_s - 1))))
            for i in range(n_s)
        ]
        hw = 0.0135
        rings = []
        for i, p in enumerate(pts):
            t_v = (pts[min(n_s - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
            n_v = Vector((-t_v.z, 0.0, t_v.x)).normalized()
            if n_v.z < 0.0:
                n_v = -n_v
            rings.append([bm_l.verts.new(p + Vector((0, dy, 0)) + sn * n_v * 0.0022) for dy, sn in ((-hw, 1), (hw, 1), (hw, -1), (-hw, -1))])
        for i in range(n_s - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm_l.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])).smooth = True
        bm_l.faces.new(list(reversed(rings[0]))).smooth = True
        bm_l.faces.new(rings[-1]).smooth = True
        bk_i = 4
        bk_t = (pts[bk_i + 1] - pts[bk_i - 1]).normalized()
        bk_n = Vector((-bk_t.z, 0.0, bk_t.x)).normalized()
        if bk_n.z < 0.0:
            bk_n = -bk_n
        _add_framed_buckle(bm_b, pts[bk_i] + bk_n * 0.0022, bk_t, bk_n, width=0.031, length=0.017)

    # 3 lateral side straps (upper chest + 2 waist) tightly conforming FLUSH to tunic ellipse into snug backplate!
    for z_st in (0.018, -0.068, -0.118):
        vz_p = C.clamp((z_st - C.PLATE_Z0) / (C.PLATE_Z1 - C.PLATE_Z0), 0.0, 1.0)
        xc, rx, ry = tunic_ellipse_at_z(z_st)
        y_f_edge = plate_half_width(vz_p) * 0.90
        x_f_edge = C.plate_outer_x(y_f_edge, z_st) + 0.001
        x_b_edge, y_b_edge, _ = _backplate_pt(0.88, z_st)
        x_b_edge -= 0.004

        for side in (-1.0, 1.0):
            n_s = 22
            pts: list[Vector] = []
            for i in range(n_s):
                u = i / float(n_s - 1)
                x = C.lerp(x_f_edge, x_b_edge, u)
                dx_n = C.clamp((x - xc) / max(1e-4, rx), -0.985, 0.985)
                y_tun = ry * math.sqrt(max(0.0, 1.0 - dx_n * dx_n)) + 0.0018
                y_lin = C.lerp(y_f_edge - 0.001, y_b_edge - 0.001, u)
                end_blend = max(0.0, math.sin(math.pi * u)) ** 0.55
                y_abs = C.lerp(y_lin, max(y_tun, y_lin * 0.96), end_blend)
                pts.append(Vector((x, side * y_abs, z_st)))

            hw = 0.0092
            rings = []
            for i, p in enumerate(pts):
                t_v = (pts[min(n_s - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
                n_v = Vector((-t_v.y, t_v.x, 0.0)).normalized()
                if n_v.y * side < 0.0:
                    n_v = -n_v
                rings.append([bm_l.verts.new(p + n_v * dn + Vector((0, 0, dz))) for dn, dz in ((0.0022, -hw), (0.0022, hw), (-0.0016, hw), (-0.0016, -hw))])
            for i in range(n_s - 1):
                for k in range(4):
                    kn = (k + 1) % 4
                    bm_l.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])).smooth = True
            bm_l.faces.new(list(reversed(rings[0]))).smooth = True
            bm_l.faces.new(rings[-1]).smooth = True

            bk_i = 9
            bk_t = (pts[bk_i + 1] - pts[bk_i - 1]).normalized()
            bk_n = Vector((-bk_t.y, bk_t.x, 0.0)).normalized()
            if bk_n.y * side < 0.0:
                bk_n = -bk_n
            _add_framed_buckle(bm_b, pts[bk_i] + bk_n * 0.0020, bk_t, bk_n, width=0.025, length=0.017)

    straps = _finish("Hero_Leather_Straps", bm_l, [mats["leather_strap"]], col, plate_root)
    buckles = _finish("Hero_Strap_Buckles", bm_b, [mats["buckle_brass"]], col, plate_root)
    for o in (straps, buckles):
        bev = o.modifiers.new("Bevel", "BEVEL")
        bev.width, bev.segments = 0.0007, 2
        SA.keyframe_visibility(o, [(1, 840), (1061, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return [straps, buckles]
