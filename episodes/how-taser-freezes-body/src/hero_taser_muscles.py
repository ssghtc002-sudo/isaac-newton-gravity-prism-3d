"""hero_taser_muscles.py — Round-5 Sculpted 3D Muscle Bellies, Fibrous Linea Alba & Flush Fractal Motor Nerves."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]

import studio_animation as SA
import taser_contract as C


def torso_y(x: float, z: float = 1.22, y_off: float = 0.0) -> float:
    """Exact contoured MPFB2 anterior torso barrel surface (`pivot_root` local coords)."""
    y_ctr = -0.090 + 0.48 * ((z - 1.22) ** 2) + (0.85 * ((z - 1.32) ** 2) if z > 1.32 else 0.0)
    return y_ctr + 2.65 * (x * x) + y_off


def _sin_pow(x: float, p: float) -> float:
    return max(0.0, math.sin(x)) ** p


def _det_rand(seed: int) -> float:
    x = math.sin(seed * 12.9898 + 78.233) * 43758.5453
    return (x - math.floor(x)) * 2.0 - 1.0


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", False
    col.objects.link(obj)
    return obj


def _build_contoured_belly(
    name: str, nu: int, nv: int,
    eval_fn: Callable[[float, float], tuple[float, float, float, float]],
    mat: Any, col: Any, parent: Any,
) -> Any:
    """Build manifold sculpted 3D anatomical muscle belly hugging `torso_y(x, z)`."""
    bm, gf, gb = bmesh.new(), [], []
    for iv in range(nv + 1):
        v = float(iv) / float(nv)
        rf, rb = [], []
        for iu in range(nu + 1):
            x, z, tf, tb = eval_fn(float(iu) / float(nu), v)
            yb = torso_y(x, z)
            rf.append(bm.verts.new((x, yb - tf, z)))
            rb.append(bm.verts.new((x, yb + tb, z)))
        gf.append(rf)
        gb.append(rb)
    for iv in range(nv):
        for iu in range(nu):
            bm.faces.new((gf[iv][iu], gf[iv][iu + 1], gf[iv + 1][iu + 1], gf[iv + 1][iu]))
            bm.faces.new((gb[iv][iu], gb[iv + 1][iu], gb[iv + 1][iu + 1], gb[iv][iu + 1]))
    for iu in range(nu):
        bm.faces.new((gf[0][iu], gb[0][iu], gb[0][iu + 1], gf[0][iu + 1]))
        bm.faces.new((gf[nv][iu], gf[nv][iu + 1], gb[nv][iu + 1], gb[nv][iu]))
    for iv in range(nv):
        bm.faces.new((gf[iv][0], gf[iv + 1][0], gb[iv + 1][0], gb[iv][0]))
        bm.faces.new((gf[iv][nu], gb[iv][nu], gb[iv + 1][nu], gf[iv + 1][nu]))
    return _finish_mesh(name, bm, mat, col, parent=parent)


def _muscle_relief_at(x: float, z: float) -> float:
    """Exact anterior thickness (m) of the sculpted muscle bellies at `(x, z)` for flush nerve seating."""
    ax = abs(x)
    if z >= 1.238:
        # Pectoralis major relief
        if ax < 0.088 and 1.242 < z < 1.380:
            return 0.0030
        u = C.clamp((ax - 0.085) / 0.090, 0.0, 1.0)
        v = C.clamp((z - 1.245) / 0.175, 0.0, 1.0)
        return 0.0020 + 0.0105 * _sin_pow(math.pi * u, 0.55) * _sin_pow(math.pi * v, 0.55)
    if ax <= 0.078:
        # Paired 3D rectus abdominis bellies + recessed linea alba & tendinous intersections
        belly = 0.0
        for z0, z1 in ((1.168, 1.224), (1.104, 1.160), (1.024, 1.096)):
            if z0 <= z <= z1 and 0.011 <= ax <= 0.075:
                u = (ax - 0.011) / 0.064
                v = (z - z0) / (z1 - z0)
                belly = max(belly, 0.0018 + 0.0098 * _sin_pow(math.pi * u, 0.60) * _sin_pow(math.pi * v, 0.60))
        return max(0.0042, belly)
    # Lateral obliques & serratus digitations
    u = C.clamp((ax - 0.074) / 0.086, 0.0, 1.0)
    v = C.clamp((z - 0.995) / 0.280, 0.0, 1.0)
    return 0.0020 + 0.0076 * _sin_pow(math.pi * u, 0.55) * _sin_pow(math.pi * v, 0.50)


def _animate_tetany_scale(obj: Any) -> None:
    """Apply subtle Y-axis 19 Hz tetany tremor keeping Z=1.0 so muscles & flush nerves stay locked."""
    for f in range(924, 1418, 2):
        ff = float(f)
        tet, p19 = C.muscle_tetany_factor(ff), C.pulse_19hz_wave(ff)
        obj.scale = (1.0 + 0.008 * tet, 1.0 + 0.014 * tet + 0.010 * p19, 1.0)
        obj.keyframe_insert("scale", frame=f)
    SA.keyframe_visibility(obj, [(920, 1418)], total_frames=C.TOTAL_FRAMES)


def build_sculpted_musculature(pivot_root: Any, col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build fan-shaped pecs, 6-pack segmented rectus + pearly linea alba, scalloped serratus & obliques."""
    muscles: list[Any] = []
    mat_pec = mats.get("muscle_pec", mats["muscle_tissue"])
    mat_rec = mats.get("muscle_rectus", mats["muscle_tissue"])
    mat_obl = mats.get("muscle_oblique", mats["muscle_tissue"])
    mat_td = mats["tendon"]

    # 1. Full Fan-Shaped Pectoralis Major converging cleanly into shoulder/humeral tendon
    for side, sgn, wx in (("R", -1.0, 0.082), ("L", 1.0, 0.092)):
        def _pec(u: float, v: float, _sgn: float = sgn, _wx: float = wx) -> tuple[float, float, float, float]:
            win = _sin_pow(math.pi * C.clamp((v - 0.04) / 0.78, 0.0, 1.0), 1.45) if 0.04 < v < 0.82 else 0.0
            x_med = 0.014 + (_wx - 0.014) * win
            x_lat = 0.172 - 0.016 * ((v - 0.58) ** 2)
            x = _sgn * (x_med + (x_lat - x_med) * u)
            z_lo = 1.246 + 0.096 * (u ** 1.35)
            z_hi = 1.434 - 0.034 * (u ** 1.18)
            z = z_lo + (z_hi - z_lo) * v
            edge = _sin_pow(math.pi * u, 0.58) * _sin_pow(math.pi * v, 0.58)
            belly = 0.0016 + 0.0128 * edge * (0.90 + 0.16 * math.sin(math.pi * (0.25 + 0.75 * u)))
            return (x, z, belly, 0.0024 + 0.0022 * edge)
        muscles.append(_build_contoured_belly(f"Muscle_PecMajor_{side}", 24, 24, _pec, mat_pec, col, pivot_root))

    # 2. Narrow Anatomical Warm-Ivory Linea Alba & Tendinous Sheath (organic tapered silhouette, ZERO flat white board!)
    def _aponeurosis(u: float, v: float) -> tuple[float, float, float, float]:
        taper = 0.55 + 0.45 * math.sin(math.pi * v)
        x = (-0.068 + 0.136 * u) * taper
        z = 1.022 + 0.204 * v
        edge = _sin_pow(math.pi * u, 0.55) * _sin_pow(math.pi * v, 0.55)
        return (x, z, 0.0008 + 0.0022 * edge, 0.0020 + 0.0012 * edge)
    muscles.append(_build_contoured_belly("Tendon_LineaAlba_Sheet", 18, 22, _aponeurosis, mat_td, col, pivot_root))

    # 3. Six Organically Sculpted Rounded-Oval 3D Rectus Abdominis Bellies (3 paired anatomical rows)
    rect_rows = ((0, 1.166, 1.224, 0.072), (1, 1.102, 1.160, 0.070), (2, 1.022, 1.096, 0.064))
    for side, sgn in (("R", -1.0), ("L", 1.0)):
        for ridx, z0, z1, x_out in rect_rows:
            def _rect_pod(
                u: float, v: float, _sgn: float = sgn, _z0: float = z0, _z1: float = z1, _xo: float = x_out, _ri: int = ridx,
            ) -> tuple[float, float, float, float]:
                oval = 0.72 + 0.28 * math.sin(math.pi * v)
                taper_lo = (1.0 - (0.24 * (1.0 - v) if _ri == 2 else 0.0)) * oval
                x_in = 0.010 - 0.0015 * _ri
                x = _sgn * (x_in + (_xo * taper_lo - x_in) * u)
                z = _z0 + (_z1 - _z0) * v + 0.005 * math.sin(math.pi * u) * (1.0 - 0.35 * _ri)
                dome = _sin_pow(math.pi * u, 0.72) * _sin_pow(math.pi * v, 0.72)
                return (x, z, 0.0018 + 0.0118 * dome, 0.0022 + 0.0018 * dome)
            muscles.append(_build_contoured_belly(f"Muscle_Rectus_{side}_{ridx}", 16, 16, _rect_pod, mat_rec, col, pivot_root))

    # 4. Scalloped Serratus Anterior Digitations (4 interlocking 3D slips per side wrapping lateral ribs)
    ser_specs = ((0, 1.282, 0.114), (1, 1.252, 0.106), (2, 1.222, 0.098), (3, 1.192, 0.094))
    for side, sgn in (("R", -1.0), ("L", 1.0)):
        for sidx, zc, x_tip in ser_specs:
            def _ser(u: float, v: float, _sgn: float = sgn, _zc: float = zc, _xt: float = x_tip) -> tuple[float, float, float, float]:
                ax = _xt + (0.168 - _xt) * u
                z = _zc + 0.016 * u + (-0.012 + 0.024 * v) * (0.65 + 0.35 * math.sin(math.pi * u))
                dome = _sin_pow(math.pi * u, 0.58) * _sin_pow(math.pi * v, 0.62)
                return (_sgn * ax, z, 0.0014 + 0.0072 * dome, 0.0020 + 0.0015 * dome)
            muscles.append(_build_contoured_belly(f"Muscle_Serratus_{side}_{sidx}", 10, 8, _ser, mat_obl, col, pivot_root))

    # 5. Contoured Wrapping External Obliques (interlocking below serratus digitations)
    for side, sgn in (("R", -1.0), ("L", 1.0)):
        def _obl(u: float, v: float, _sgn: float = sgn) -> tuple[float, float, float, float]:
            ax = 0.075 + 0.082 * u
            z = 0.996 + (0.214 - 0.022 * u) * v + 0.016 * u
            dome = _sin_pow(math.pi * u, 0.52) * _sin_pow(math.pi * v, 0.48)
            return (_sgn * ax, z, 0.0014 + 0.0078 * dome, 0.0022 + 0.0018 * dome)
        muscles.append(_build_contoured_belly(f"Muscle_Oblique_{side}", 14, 18, _obl, mat_obl, col, pivot_root))

    for mobj in muscles:
        _animate_tetany_scale(mobj)
    return muscles


def _make_nerve_tube(
    name: str, pts: list[tuple[float, float, float, float]], bevel_r: float,
    mat: Any, col: Any, parent: Any,
) -> Any:
    cu = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cu.dimensions, cu.resolution_u, cu.use_fill_caps = "3D", 24, True
    cu.bevel_depth, cu.bevel_resolution = float(bevel_r), 6
    cu.materials.append(mat)
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i, (x, y, z, rad) in enumerate(pts):
        bp = sp.bezier_points[i]
        bp.co = (x, y, z)
        bp.radius = float(rad)
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, cu)
    obj.parent, obj.visible_shadow = parent, False
    col.objects.link(obj)
    return obj


def _smooth_flush_nerve(
    ctrl: list[tuple[float, float, float]], proud: float = 0.0011,
) -> list[tuple[float, float, float, float]]:
    """Subdivide and project smooth curved (x, z, rad) motor nerves flush (1.1mm) onto muscle fascia (zero chord float!)."""
    dense: list[tuple[float, float, float]] = []
    for i in range(len(ctrl) - 1):
        x0, z0, r0 = ctrl[i]
        x1, z1, r1 = ctrl[i + 1]
        dense.append((x0, z0, r0))
        dense.append((0.5 * (x0 + x1), 0.5 * (z0 + z1), 0.5 * (r0 + r1)))
    dense.append(ctrl[-1])
    out: list[tuple[float, float, float, float]] = []
    for x, z, rad in dense:
        y = torso_y(x, z) - _muscle_relief_at(x, z) - proud
        out.append((x, y, z, rad))
    return out


def build_flush_motor_nerves(pivot_root: Any, col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build smooth Bezier branching motor nerves tightly seated (1.1mm) on sculpted muscles (zero wireframe triangles!)."""
    # Clean tree-like anatomical branching: every child branch starts directly on parent trunk (ZERO X-crossings!)
    branches: list[tuple[str, list[tuple[float, float, float]]]] = [
        # Right primary thoracic-to-rectus motor trunk hugging pec -> serratus -> rectus fascia
        ("Trunk_RightPecToAb", [(-0.098, 1.384, 0.96), (-0.122, 1.336, 0.88), (-0.126, 1.268, 0.80), (-0.094, 1.210, 0.74), (-0.056, 1.158, 0.66), (-0.044, 1.102, 0.56), (-0.034, 1.046, 0.40)]),
        # Curved anatomical sub-costal motor arc hugging lower costal margin cleanly below heart window (ZERO flat bar!)
        ("Trunk_LeftAbToPec", [(-0.094, 1.210, 0.72), (-0.062, 1.182, 0.68), (-0.022, 1.162, 0.66), (0.024, 1.162, 0.64), (0.068, 1.184, 0.62), (0.106, 1.222, 0.58), (0.136, 1.278, 0.52), (0.156, 1.338, 0.34)]),
        ("Trunk_LeftRectus", [(0.068, 1.184, 0.66), (0.058, 1.148, 0.62), (0.048, 1.100, 0.54), (0.034, 1.044, 0.36)]),
        # Right Pectoralis Major & Serratus curved motor branches
        ("PecR_Upper", [(-0.122, 1.336, 0.66), (-0.146, 1.358, 0.44), (-0.164, 1.370, 0.24)]),
        ("PecR_Mid", [(-0.124, 1.302, 0.62), (-0.148, 1.314, 0.40), (-0.166, 1.308, 0.24)]),
        ("SerratusR_1", [(-0.126, 1.268, 0.58), (-0.146, 1.254, 0.38), (-0.160, 1.234, 0.22)]),
        ("SerratusR_2", [(-0.112, 1.234, 0.52), (-0.136, 1.218, 0.34), (-0.154, 1.198, 0.22)]),
        # Left Pectoralis Major & Serratus curved motor branches
        ("PecL_Upper", [(0.136, 1.278, 0.58), (0.154, 1.310, 0.38), (0.168, 1.338, 0.22)]),
        ("PecL_Mid", [(0.122, 1.248, 0.54), (0.146, 1.268, 0.36), (0.164, 1.274, 0.22)]),
        ("SerratusL_1", [(0.106, 1.222, 0.54), (0.136, 1.204, 0.36), (0.156, 1.184, 0.22)]),
        # Right Rectus & Oblique curved endplates (strict non-crossing tree)
        ("RectusR_Upper", [(-0.062, 1.182, 0.52), (-0.040, 1.196, 0.38), (-0.020, 1.198, 0.22)]),
        ("RectusR_MidOut", [(-0.056, 1.158, 0.52), (-0.088, 1.142, 0.36), (-0.122, 1.118, 0.22)]),
        ("RectusR_MidIn", [(-0.050, 1.132, 0.44), (-0.032, 1.136, 0.30), (-0.018, 1.132, 0.20)]),
        ("RectusR_LowOut", [(-0.044, 1.102, 0.50), (-0.078, 1.084, 0.34), (-0.114, 1.058, 0.22)]),
        # Left Rectus & Oblique curved endplates
        ("RectusL_UpperIn", [(0.058, 1.148, 0.44), (0.036, 1.142, 0.30), (0.018, 1.136, 0.20)]),
        ("RectusL_UpperOut", [(0.058, 1.148, 0.52), (0.092, 1.138, 0.36), (0.126, 1.118, 0.22)]),
        ("RectusL_MidOut", [(0.048, 1.100, 0.48), (0.084, 1.086, 0.34), (0.120, 1.062, 0.22)]),
        ("RectusL_LowOut", [(0.034, 1.044, 0.44), (0.068, 1.036, 0.30), (0.102, 1.024, 0.20)]),
    ]
    nerve_objs: list[Any] = []
    for nname, ctrl in branches:
        pts = _smooth_flush_nerve(ctrl, proud=0.0011)
        nobj = _make_nerve_tube(f"Nerve_{nname}", pts, 0.00085, mats["nerve_pulse_19hz"], col, pivot_root)
        _animate_tetany_scale(nobj)
        nerve_objs.append(nobj)
    return nerve_objs
