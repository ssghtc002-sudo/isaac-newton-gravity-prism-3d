"""railgun_capbay.py — Authentic US Navy 32-MJ Industrial Pulsed-Power Capacitor Cabinets, HV Insulators, Gauges & Cable Troughs (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]


def _link(col: Any, obj: Any, parent: Any) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    obj.parent = parent
    return obj


def _box(col: Any, name: str, b: tuple[float, float, float, float, float, float], mat: Any, parent: Any, *, bw: float = 0.008, uvs: float = 0.45) -> Any:
    x0, x1, y0, y1, z0, z1 = b
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    bm = bmesh.new()
    m = Matrix.Scale(x1 - x0, 4, (1, 0, 0)) @ Matrix.Scale(y1 - y0, 4, (0, 1, 0)) @ Matrix.Scale(z1 - z0, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bw > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bw, segments=2, affect="EDGES")
    uv_l = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        n = face.normal
        for lp in face.loops:
            p = lp.vert.co
            lp[uv_l].uv = ((p.x + cx) * uvs, (p.y + cy) * uvs) if abs(n.z) >= max(abs(n.x), abs(n.y)) else (((p.x + cx) * uvs, (p.z + cz) * uvs) if abs(n.y) >= abs(n.x) else ((p.y + cy) * uvs, (p.z + cz) * uvs))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = (cx, cy, cz)
    obj.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(34.0)
    return _link(col, obj, parent)


def _cyl(col: Any, name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], r: float, mat: Any, parent: Any, *, segs: int = 16) -> Any:
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=max(1e-4, dv.length))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = 0.5 * (v0 + v1)
    obj.rotation_euler = dv.normalized().to_track_quat("Z", "Y").to_euler("XYZ")
    return _link(col, obj, parent)


def _build_kv_gauge(col: Any, prefix: str, loc: tuple[float, float, float], mats: dict[str, Any], parent: Any, needle_deg: float) -> list[Any]:
    """Beveled circular industrial analog kV dial gauge with chrome rim, white dial face & angled red needle."""
    gx, gy, gz = loc
    out = [
        _cyl(col, f"{prefix}_Bezel", (gx, gy + 0.012, gz), (gx, gy - 0.018, gz), 0.062, mats["muzzle_dark_clamp"], parent, segs=24),
        _cyl(col, f"{prefix}_Dial", (gx, gy + 0.002, gz), (gx, gy - 0.012, gz), 0.050, mats["kv_gauge_face"], parent, segs=24),
        _cyl(col, f"{prefix}_Hub", (gx, gy - 0.010, gz), (gx, gy - 0.019, gz), 0.008, mats["muzzle_dark_clamp"], parent, segs=12),
    ]
    ang = math.radians(needle_deg)
    p1 = (gx + 0.038 * math.cos(ang), gy - 0.015, gz + 0.038 * math.sin(ang))
    out.append(_cyl(col, f"{prefix}_Needle", (gx, gy - 0.015, gz), p1, 0.0032, mats["cap_led_red"], parent, segs=8))
    return out


def _build_navy_pulsed_power_cabinet(col: Any, idx: int, cx: float, floor_z: float, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Authentic US Navy ONR 32-MJ pulsed-power capacitor rack (matte naval steel, louvers, hazard stripes, kV gauges, subtle LEDs <= 3.0)."""
    st, fr, gm = mats["cap_bay_steel"], mats["cap_module_frame"], mats["turret_gunmetal"]
    ch, cer, haz = mats["piston_chrome"], mats["ceramic_insulator"], mats["hv_hazard_stripe"]
    bf, br = mats["copper_busbar_feed"], mats["copper_busbar_return"]
    cab_y0, cab_y1, top_z = 0.82, 1.98, -0.44
    objs: list[Any] = [
        # Heavy bolted steel plinth + main matte naval-grey enclosure + dark armored perimeter frame
        _box(col, f"Env_HV_CapCab_{idx}_Plinth", (cx - 0.56, cx + 0.56, cab_y0 - 0.04, cab_y1 + 0.04, floor_z, floor_z + 0.14), fr, parent, bw=0.008),
        _box(col, f"Env_HV_CapCab_{idx}_Body", (cx - 0.54, cx + 0.54, cab_y0, cab_y1, floor_z + 0.14, top_z), st, parent, bw=0.012),
        _box(col, f"Env_HV_CapCab_{idx}_TopCap", (cx - 0.56, cx + 0.56, cab_y0 - 0.02, cab_y1 + 0.02, top_z, top_z + 0.06), fr, parent, bw=0.008),
        # Dual armored switchgear doors with central vertical seam & dark recessed upper instrument hood
        _box(col, f"Env_HV_CapCab_{idx}_DoorL", (cx - 0.49, cx - 0.018, cab_y0 - 0.024, cab_y0 + 0.01, floor_z + 0.24, -1.02), gm, parent, bw=0.006),
        _box(col, f"Env_HV_CapCab_{idx}_DoorR", (cx + 0.018, cx + 0.49, cab_y0 - 0.024, cab_y0 + 0.01, floor_z + 0.24, -1.02), gm, parent, bw=0.006),
        _box(col, f"Env_HV_CapCab_{idx}_InstrPanel", (cx - 0.49, cx + 0.49, cab_y0 - 0.028, cab_y0 + 0.01, -0.96, -0.52), fr, parent, bw=0.006),
        # Authentic yellow/black diagonal HV hazard stripe header & lower kick strip
        _box(col, f"Env_HV_CapCab_{idx}_HazardTop", (cx - 0.47, cx + 0.47, cab_y0 - 0.034, cab_y0 - 0.024, -1.03, -0.955), haz, parent, bw=0.002),
        _box(col, f"Env_HV_CapCab_{idx}_HazardBot", (cx - 0.50, cx + 0.50, cab_y0 - 0.044, cab_y0 - 0.034, floor_z + 0.03, floor_z + 0.11), haz, parent, bw=0.002),
        # Heavy steel rotary disconnect breaker handle + bolted copper bus terminal plate
        _box(col, f"Env_HV_CapCab_{idx}_BreakerBase", (cx + 0.24, cx + 0.36, cab_y0 - 0.048, cab_y0 - 0.024, -1.52, -1.32), fr, parent, bw=0.004),
        _cyl(col, f"Env_HV_CapCab_{idx}_BreakerHandle", (cx + 0.30, cab_y0 - 0.056, -1.42), (cx + 0.39, cab_y0 - 0.072, -1.31), 0.016, ch, parent, segs=10),
        _box(col, f"Env_HV_CapCab_{idx}_TermFeed", (cx - 0.12, cx + 0.12, cab_y0 - 0.055, cab_y0 - 0.020, -1.24, -1.14), bf, parent, bw=0.004),
        _box(col, f"Env_HV_CapCab_{idx}_TermRet", (cx - 0.12, cx + 0.12, cab_y0 - 0.055, cab_y0 - 0.020, -1.78, -1.68), br, parent, bw=0.004),
    ]
    # Louvered industrial cooling vents on lower doors (5 crisp horizontal steel slats per door)
    for li in range(5):
        zl = floor_z + 0.34 + 0.085 * li
        objs.append(_box(col, f"Env_HV_CapCab_{idx}_LouverL_{li}", (cx - 0.42, cx - 0.08, cab_y0 - 0.036, cab_y0 - 0.022, zl, zl + 0.034), fr, parent, bw=0.002))
        objs.append(_box(col, f"Env_HV_CapCab_{idx}_LouverR_{li}", (cx + 0.08, cx + 0.42, cab_y0 - 0.036, cab_y0 - 0.022, zl, zl + 0.034), fr, parent, bw=0.002))
    # Dual circular analog kV dial gauges + 3 subtle recessed status indicator LEDs (emission <= 3.0!)
    objs.extend(_build_kv_gauge(col, f"Env_HV_CapCab_{idx}_GaugeL", (cx - 0.28, cab_y0 - 0.028, -0.72), mats, parent, 38.0 + 14.0 * idx))
    objs.extend(_build_kv_gauge(col, f"Env_HV_CapCab_{idx}_GaugeR", (cx - 0.08, cab_y0 - 0.028, -0.72), mats, parent, 22.0 + 18.0 * idx))
    for li, (lx_off, l_mat) in enumerate(((0.14, mats["capacitor_charge_glow"]), (0.24, mats["cap_led_amber"]), (0.34, mats["cap_led_cyan"]))):
        objs.append(_cyl(col, f"Env_HV_CapCab_{idx}_LED_{li}", (cx + lx_off, cab_y0 - 0.024, -0.72), (cx + lx_off, cab_y0 - 0.036, -0.72), 0.014, l_mat, parent, segs=12))
    # Top-mounted tall ribbed ceramic HV bushing insulators (2 per cabinet)
    for bi, bx_o in enumerate((-0.24, 0.24)):
        objs.append(_cyl(col, f"Env_HV_CapCab_{idx}_TopPost_{bi}", (cx + bx_o, cab_y0 + 0.26, top_z + 0.06), (cx + bx_o, cab_y0 + 0.26, -0.18), 0.032, bf if bi == 0 else br, parent, segs=14))
        for si, zs in enumerate((-0.34, -0.29, -0.24)):
            objs.append(_cyl(col, f"Env_HV_CapCab_{idx}_TopShed_{bi}_{si}", (cx + bx_o, cab_y0 + 0.26, zs - 0.012), (cx + bx_o, cab_y0 + 0.26, zs + 0.012), 0.068, cer, parent, segs=16))
    # Perimeter hex cabinet bolts along front bezel
    for bz in (floor_z + 0.20, -0.58):
        for bx_o in (-0.51, 0.51):
            objs.append(_cyl(col, f"Env_HV_CapCab_{idx}_Bolt_{int(bx_o*10)}_{int(bz*10)}", (cx + bx_o, cab_y0 - 0.020, bz), (cx + bx_o, cab_y0 - 0.036, bz), 0.012, ch, parent, segs=6))
    return objs


def build_capacitor_bay_interior(
    col: Any, mats: dict[str, Any], bay: Any, cap_xs: tuple[float, ...], floor_z: float,
) -> list[Any]:
    """Build 4 authentic US Navy pulsed-power cabinets, ribbed ceramic insulators, copper busbars, deck cable troughs & beveled cutaway."""
    cer, bf, br = mats["ceramic_insulator"], mats["copper_busbar_feed"], mats["copper_busbar_return"]
    ch, gm, fr, st, ins = mats["piston_chrome"], mats["turret_gunmetal"], mats["cap_module_frame"], mats["cap_bay_steel"], mats["busbar_insulator"]
    objs: list[Any] = []

    # 1. Four authentic US Navy industrial pulsed-power capacitor cabinets (ZERO sci-fi cyan neon tubes!)
    for idx, cx in enumerate(cap_xs, start=1):
        objs.extend(_build_navy_pulsed_power_cabinet(col, idx, cx, floor_z, mats, bay))

    # 2. Heavy bolted copper Feed & Return manifold busbars + ribbed ceramic HV shed insulators + braided jumpers
    objs.append(_box(col, "Env_CapBay_BusManifold_Feed", (-5.95, -1.25, 0.36, 0.46, -1.24, -1.14), bf, bay, bw=0.005, uvs=0.60))
    objs.append(_box(col, "Env_CapBay_BusManifold_Ret", (-5.95, -1.25, 0.36, 0.46, -1.78, -1.68), br, bay, bw=0.005, uvs=0.60))
    for idx, cx in enumerate(cap_xs, start=1):
        objs.append(_box(col, f"Env_CapBay_BusTapFeed_{idx}", (cx - 0.045, cx + 0.045, 0.46, 0.78, -1.23, -1.15), bf, bay, bw=0.003, uvs=0.60))
        objs.append(_box(col, f"Env_CapBay_BusTapRet_{idx}", (cx - 0.045, cx + 0.045, 0.46, 0.78, -1.77, -1.69), br, bay, bw=0.003, uvs=0.60))
        objs.append(_box(col, f"Env_CapBay_StandoffPost_{idx}", (cx - 0.05, cx + 0.05, 0.34, 0.48, floor_z, -1.86), fr, bay, bw=0.004, uvs=0.50))
        objs.append(_box(col, f"Env_CapBay_InsulatorLow_{idx}", (cx - 0.062, cx + 0.062, 0.32, 0.50, -1.86, -1.78), ins, bay, bw=0.004, uvs=0.80))
        objs.append(_box(col, f"Env_CapBay_InsulatorMid_{idx}", (cx - 0.062, cx + 0.062, 0.32, 0.50, -1.68, -1.24), ins, bay, bw=0.004, uvs=0.80))
        for tag, zy_list in (("Low", (-1.85, -1.82, -1.79)), ("Mid", (-1.62, -1.52, -1.42, -1.32))):
            for si, zs in enumerate(zy_list):
                objs.append(_cyl(col, f"Env_CapBay_CerShed_{idx}_{tag}_{si}", (cx, 0.41, zs - 0.014), (cx, 0.41, zs + 0.014), 0.090, cer, bay))
        for tag, zt in (("TapF", -1.19), ("TapR", -1.73)):
            for si, ys in enumerate((0.52, 0.60, 0.68)):
                objs.append(_cyl(col, f"Env_CapBay_TapIns_{idx}_{tag}_{si}", (cx, ys - 0.012, zt), (cx, ys + 0.012, zt), 0.058, cer, bay))
        for tag, zc, cm in (("Feed", -1.19, bf), ("Ret", -1.73, br)):
            objs.append(_box(col, f"Env_CapBay_CuClamp_{idx}_{tag}", (cx - 0.072, cx + 0.072, 0.342, 0.478, zc - 0.068, zc + 0.068), cm, bay, bw=0.005, uvs=0.80))
            for bx_o in (-0.048, 0.048):
                objs.append(_cyl(col, f"Env_CapBay_ClampBolt_{idx}_{tag}_{int(bx_o*100)}", (cx + bx_o, 0.326, zc), (cx + bx_o, 0.346, zc), 0.012, ch, bay, segs=6))

    # 3. Recessed steel deck cable troughs on diamond-plate floor + heavy braided HV cables + bolted cross-grates
    for ti, (ty0, ty1) in enumerate(((-0.98, -0.52), (0.04, 0.28))):
        objs.append(_box(col, f"Env_CapBay_TroughRailN_{ti}", (-6.75, 0.15, ty0 - 0.035, ty0, floor_z, floor_z + 0.045), fr, bay, bw=0.004))
        objs.append(_box(col, f"Env_CapBay_TroughRailF_{ti}", (-6.75, 0.15, ty1, ty1 + 0.035, floor_z, floor_z + 0.045), fr, bay, bw=0.004))
        objs.append(_box(col, f"Env_CapBay_TroughBed_{ti}", (-6.75, 0.15, ty0, ty1, floor_z - 0.01, floor_z + 0.012), ins, bay, bw=0.002))
        for ci, cy_c in enumerate((ty0 + 0.08, 0.5 * (ty0 + ty1), ty1 - 0.08)):
            objs.append(_cyl(col, f"Env_CapBay_TroughCable_{ti}_{ci}", (-6.70, cy_c, floor_z + 0.032), (0.10, cy_c, floor_z + 0.032), 0.026, ins if ci != 1 else bf, bay, segs=12))
        for gi in range(9):
            gx = -6.30 + 0.76 * gi
            objs.append(_box(col, f"Env_CapBay_TroughBridge_{ti}_{gi}", (gx - 0.08, gx + 0.08, ty0 - 0.02, ty1 + 0.02, floor_z + 0.042, floor_z + 0.056), gm, bay, bw=0.003))

    # 4. Heavy beveled dark warship steel hull cutaway framing along left/right/bottom cut edges
    for nm, b in (
        ("Env_CapBay_CutFrameBot", (-7.18, 0.50, -1.78, -1.62, floor_z - 0.16, floor_z + 0.04)),
        ("Env_CapBay_CutFrameAft", (-7.20, -6.96, -1.78, -1.60, floor_z - 0.16, -0.10)),
        ("Env_CapBay_CutFrameFwd", (0.28, 0.52, -1.78, -1.60, floor_z - 0.16, -0.10)),
        ("Env_CapBay_CutFrameTop", (-7.20, 0.52, -1.78, -1.60, -0.22, -0.02)),
    ):
        objs.append(_box(col, nm, b, mats["cutaway_bevel_steel"], bay, bw=0.012, uvs=0.40))
    return objs
