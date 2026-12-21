"""hero_deagle_guns.py — Dual .50 AE Desert Eagle Mark XIX Rigs, Ransom Vises & Ejecting Brass Casings (<= 310 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_ASSETS_DIR = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import tp_contract as C  # noqa: E402

# Verified local gunsmith coords in assets/desert_eagle.blend (+Y muzzle, +Z up, +X right ejection, Z=0 base)
DE_MUZZLE_LOCAL = (0.0, 0.1366, 0.1332)
DE_EJECT_LOCAL = (0.0140, -0.0284, 0.1360)
DE_SLIDE_DELTA_Y = -0.0480
DE_HAMMER_COCKED_DEG = -52.0
DE_TRIGGER_PULL_DEG = 16.0
DE_ROOT_REST_X = C.X_MUZZLE - DE_MUZZLE_LOCAL[1]  # -0.3166 m
DE_ROOT_REST_Z = 0.0000 - DE_MUZZLE_LOCAL[2]      # -0.1332 m
Z_BREECH_BAY = -0.1400  # Exact recessed breech deck in tp_env.py (clears grip baseplate Z=-0.1332m)
Z_APRON_TOP = -0.0850   # Exact front bench apron top in tp_env.py (Y < -0.122m)


def _ensure_col(scene: bpy.types.Scene, name: str) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
    return col


def _mat(mats: dict[str, Any], keys: tuple[str, ...], fb: str, rgba: tuple[float, ...], met: float, rgh: float) -> Any:
    for k in keys:
        if mats.get(k) is not None:
            return mats[k]
    m = bpy.data.materials.get(fb)
    if m is None:
        m = bpy.data.materials.new(fb)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = rgba
            bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = met, rgh
    return m


def _finish(name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any = None) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _box(bm: Any, ctr: tuple[float, float, float], sz: tuple[float, float, float], mi: int = 0, bw: float = 0.002) -> None:
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(ctr) @ Matrix.Diagonal((*sz, 1.0)))
    edges = list({e for v in res["verts"] for e in v.link_edges})
    if bw > 0.0:
        bmesh.ops.bevel(bm, geom=edges, offset=min(bw, 0.28 * min(sz)), segments=2, affect="EDGES", clamp_overlap=True)
    cx, cy, cz = ctr
    hx, hy, hz = 0.5 * sz[0] + 0.001, 0.5 * sz[1] + 0.001, 0.5 * sz[2] + 0.001
    for f in bm.faces:
        c = f.calc_center_median()
        if abs(c.x - cx) <= hx and abs(c.y - cy) <= hy and abs(c.z - cz) <= hz:
            f.material_index, f.smooth = mi, True


def _cyl(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], rad: float, segs: int = 16, mi: int = 0) -> None:
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    if dv.length < 1e-6:
        return
    rot = Vector((0.0, 0.0, 1.0)).rotation_difference(dv.normalized()).to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad,
        depth=dv.length, matrix=Matrix.Translation((v0 + v1) * 0.5) @ rot,
    )
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mi, True


def _load_desert_eagle_pair(col: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """Load pre-rigged assets/desert_eagle.blend once & clone lightweight hierarchy sharing mesh data for Gun 2."""
    blend_path = _ASSETS_DIR / "desert_eagle.blend"
    if not blend_path.is_file():
        raise FileNotFoundError(f"Missing hero Desert Eagle asset: {blend_path}")
    with bpy.data.libraries.load(str(blend_path), link=False) as (src, dst):
        dst.objects = list(src.objects)

    loaded: list[bpy.types.Object] = []
    for o in dst.objects:
        if o is None:
            continue
        if o.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        col.objects.link(o)
        loaded.append(o)

    dup_map: dict[Any, Any] = {}
    gun2_objs: list[bpy.types.Object] = []
    for o1 in loaded:
        o2 = o1.copy()
        o2.animation_data_clear()
        col.objects.link(o2)
        dup_map[o1] = o2
        gun2_objs.append(o2)
    for o1, o2 in dup_map.items():
        if o1.parent is not None and o1.parent in dup_map:
            o2.parent = dup_map[o1.parent]
            o2.matrix_parent_inverse = o1.matrix_parent_inverse.copy()

    def _index(objs: list[Any], prefix: str) -> dict[str, Any]:
        rig: dict[str, Any] = {"all": objs}
        key_map = {"DE_Root": "root", "DE_Slide_Pivot": "slide", "DE_Hammer_Pivot": "hammer", "DE_Trigger_Pivot": "trigger"}
        for o in objs:
            base = o.name.split(".")[0]
            if base in key_map:
                rig[key_map[base]] = o
            o.name = f"{prefix}_{base}"
        for k in ("root", "slide", "hammer", "trigger"):
            if k not in rig:
                raise RuntimeError(f"Desert Eagle rig missing pivot '{k}'")
            rig[f"{k}_rest_loc"], rig[f"{k}_rest_rot"] = rig[k].location.copy(), rig[k].rotation_euler.copy()
        return rig

    return _index(loaded, "DE1"), _index(gun2_objs, "DE2")


def _build_ransom_vise(lane: int, y_lane: float, col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Heavy dark-gunmetal Ransom ballistic test vise + reciprocating sled bolted flush to Z_BREECH_BAY=-0.140m."""
    m_steel = _mat(mats, ("fixture_steel", "gunmetal_bench"), "FB_ViseSteel", (0.05, 0.055, 0.06, 1.0), 0.92, 0.32)
    m_chrome = _mat(mats, ("stainless_rail", "chrome_steel"), "FB_ViseChrome", (0.76, 0.78, 0.80, 1.0), 0.96, 0.16)
    m_pad = _mat(mats, ("polymer_grip",), "FB_GripPad", (0.03, 0.032, 0.036, 1.0), 0.0, 0.65)
    vmats = [m_steel, m_chrome, m_pad]

    # 1. Stationary base plate bolted dead-flush onto tp_env.py Z_BREECH_BAY (-0.140m), bulkheads & twin chrome rods
    bm_b = bmesh.new()
    _box(bm_b, (-0.338, y_lane, Z_BREECH_BAY + 0.0055), (0.244, 0.106, 0.011), 0, 0.0018)  # Bolted sled baseplate
    _box(bm_b, (-0.448, y_lane, -0.094), (0.022, 0.088, 0.082), 0, 0.0020)  # Rear recoil stop bulkhead
    _box(bm_b, (-0.228, y_lane, -0.094), (0.022, 0.088, 0.082), 0, 0.0020)  # Front recoil bulkhead
    for sgn in (-1.0, 1.0):
        _cyl(bm_b, (-0.444, y_lane + sgn * 0.036, -0.104), (-0.232, y_lane + sgn * 0.036, -0.104), 0.0052, 16, 1)
        _cyl(bm_b, (-0.444, y_lane + sgn * 0.036, -0.072), (-0.232, y_lane + sgn * 0.036, -0.072), 0.0046, 16, 1)
        for bx in (-0.432, -0.244):  # 4 M8 hex anchor bolts onto breech deck
            _cyl(bm_b, (bx, y_lane + sgn * 0.044, Z_BREECH_BAY + 0.010), (bx, y_lane + sgn * 0.044, Z_BREECH_BAY + 0.017), 0.0048, 6, 1)
    base_obj = _finish(f"Ransom_Vise_Base_L{lane}", bm_b, vmats, col)

    # 2. Reciprocating grip-clamping carriage sliding smoothly along the chrome recoil rods
    sled_root = bpy.data.objects.new(f"Ransom_Sled_Root_L{lane}", None)
    col.objects.link(sled_root)
    bm_s = bmesh.new()
    _box(bm_s, (-0.348, y_lane, -0.129), (0.108, 0.082, 0.009), 0, 0.0014)  # Under-grip sled bridge
    for sgn in (-1.0, 1.0):
        _box(bm_s, (-0.348, y_lane + sgn * 0.0305, -0.088), (0.104, 0.019, 0.082), 0, 0.0020)  # Clamping jaws
        _box(bm_s, (-0.348, y_lane + sgn * 0.0205, -0.088), (0.092, 0.004, 0.070), 2, 0.0008)  # Polymer pads
    for bx in (-0.382, -0.314):  # Cross-tension hex bolts + knurled thumbwheel on camera-facing -Y jaw
        _cyl(bm_s, (bx, y_lane - 0.046, -0.076), (bx, y_lane + 0.044, -0.076), 0.0042, 6, 1)
    _cyl(bm_s, (-0.348, y_lane - 0.052, -0.108), (-0.348, y_lane - 0.039, -0.108), 0.0115, 20, 1)
    sled_mesh = _finish(f"Ransom_Sled_Carriage_L{lane}", bm_s, vmats, col, parent=sled_root)
    return {"base": base_obj, "sled_root": sled_root, "sled_mesh": sled_mesh}


def _gun_mech_state(lane: int, f: float) -> dict[str, float]:
    """Live .50 AE firing cycle: trigger (+16°), hammer drop, -32mm slide blowback at f=22 & cycling at f=68."""
    f_fire = float(C.EV["shot1_fire"] if lane == 1 else C.EV["shot2_fire"])
    f_ham0 = float(C.EV["shot1_hammer"]) if lane == 1 else (f_fire - 8.0)
    f_ham1, dt = f_fire - 3.0, f - f_fire
    trig_pull = C.smoothstep(f_fire - 14.0, f_fire - 6.0, f) * (1.0 - C.smoothstep(f_fire + 34.0, f_fire + 56.0, f))

    f_recock0 = 72.0 if lane == 1 else (f_fire + 10.0)
    if f < f_ham0:
        hammer_deg = DE_HAMMER_COCKED_DEG
    elif f <= f_ham1:
        hammer_deg = C.lerp(DE_HAMMER_COCKED_DEG, 0.0, C.smoothstep(f_ham0, f_ham1, f))
    elif f < f_recock0:
        hammer_deg = 0.0
    else:
        hammer_deg = C.lerp(0.0, DE_HAMMER_COCKED_DEG, C.smoothstep(f_recock0, f_recock0 + 10.0, f))

    if dt <= 0.0:
        slide_dy = 0.0
    elif lane == 1:
        if dt <= 12.0:  # Fast blowback: -32.5mm at f=22 (dt=4), full -48mm at f=30 before casing eject
            u = C.clamp(dt / 12.0, 0.0, 1.0)
            slide_dy = DE_SLIDE_DELTA_Y * math.sin(0.5 * math.pi * (max(0.0, u) ** 0.68))
        elif dt <= 24.0:
            slide_dy = DE_SLIDE_DELTA_Y * C.lerp(1.0, 0.90, (dt - 12.0) / 12.0)
        elif dt <= 62.0:  # Smooth forward return: ~-10mm completing cycle on f=68, locked in battery at f=80
            u = C.clamp((dt - 24.0) / 38.0, 0.0, 1.0)
            slide_dy = (DE_SLIDE_DELTA_Y * 0.90) * (1.0 - C.smoothstep(0.0, 1.0, u))
        else:
            slide_dy = 0.0
    else:
        if dt <= 10.0:
            u = C.clamp(dt / 10.0, 0.0, 1.0)
            slide_dy = DE_SLIDE_DELTA_Y * math.sin(0.5 * math.pi * (max(0.0, u) ** 0.68))
        elif dt <= 30.0:
            u = C.clamp((dt - 10.0) / 20.0, 0.0, 1.0)
            slide_dy = DE_SLIDE_DELTA_Y * (1.0 - SA.damped_spring_step(u, freq_hz=1.8, decay=4.6))
        else:
            slide_dy = 0.0

    sled_c, _ = C.gun_recoil_x(lane, f)
    imp = SA.recoil_impulse(dt, peak_frame=9.0, settle_frames=46.0, back_overshoot=0.10)
    sled_dx = min(sled_c, -0.022 * imp) if imp > 0.0 else sled_c - 0.022 * imp
    flip_deg = 3.5 * max(0.0, SA.recoil_impulse(dt, peak_frame=10.0, settle_frames=42.0, back_overshoot=0.06))
    return {"trigger_deg": DE_TRIGGER_PULL_DEG * trig_pull, "hammer_deg": hammer_deg, "slide_dy": slide_dy, "sled_dx": sled_dx, "flip_deg": flip_deg}


def _animate_desert_eagle(lane: int, y_lane: float, rig: dict[str, Any], vise: dict[str, Any]) -> None:
    """Align muzzle at (X_MUZZLE, y_lane, 0.0) & keyframe independent live firing mechanism."""
    f_fire = C.EV["shot1_fire"] if lane == 1 else C.EV["shot2_fire"]
    root, slide, hammer, trigger, sled_root = rig["root"], rig["slide"], rig["hammer"], rig["trigger"], vise["sled_root"]
    root.rotation_mode = "XYZ"

    kfs = sorted(set([1, max(1, f_fire - 18), C.TOTAL_FRAMES] + list(range(max(1, f_fire - 15), min(C.TOTAL_FRAMES, f_fire + 68) + 1))))
    for fr in kfs:
        st = _gun_mech_state(lane, float(fr))
        root.location = Vector((DE_ROOT_REST_X + st["sled_dx"], y_lane, DE_ROOT_REST_Z))
        root.rotation_euler = Euler((math.radians(st["flip_deg"]), 0.0, -0.5 * math.pi), "XYZ")
        root.keyframe_insert("location", frame=fr)
        root.keyframe_insert("rotation_euler", frame=fr)

        sled_root.location = Vector((st["sled_dx"], 0.0, 0.0))
        sled_root.keyframe_insert("location", frame=fr)

        sl = rig["slide_rest_loc"].copy()
        sl.y += st["slide_dy"]
        slide.location = sl
        slide.keyframe_insert("location", frame=fr)

        hm = rig["hammer_rest_rot"].copy()
        hm.x += math.radians(st["hammer_deg"])
        hammer.rotation_euler = hm
        hammer.keyframe_insert("rotation_euler", frame=fr)

        tr = rig["trigger_rest_rot"].copy()
        tr.x += math.radians(st["trigger_deg"])
        trigger.rotation_euler = tr
        trigger.keyframe_insert("rotation_euler", frame=fr)

    SA.set_fcurve_interp([root, sled_root, slide, hammer, trigger], interp="BEZIER", handle_type="AUTO_CLAMPED")


def _build_50ae_casing(lane: int, y_lane: float, col: Any, mats: dict[str, Any]) -> bpy.types.Object:
    """Machined 48-seg .50 AE rebated-rim brass casing flying cleanly up-and-out toward -Y with CONSTANT hide."""
    m_brass = _mat(mats, ("brass_casing", "casing_brass"), "FB_50AE_Brass", (0.90, 0.70, 0.28, 1.0), 0.97, 0.16)
    m_primer = _mat(mats, ("stainless_rail", "chrome_steel"), "FB_50AE_Primer", (0.82, 0.80, 0.76, 1.0), 0.96, 0.20)
    m_soot = _mat(mats, ("gunmetal_bench", "fixture_steel"), "FB_CasingSoot", (0.03, 0.028, 0.025, 1.0), 0.45, 0.65)

    n_seg = 48
    prof = (
        (-0.0163, 0.0026, 1), (-0.0161, 0.0028, 1), (-0.0163, 0.0031, 0), (-0.0163, 0.00635, 0),
        (-0.0156, 0.00653, 0), (-0.0148, 0.00653, 0), (-0.0144, 0.00565, 0), (-0.0128, 0.00565, 0),
        (-0.0120, 0.00695, 0), (-0.0020, 0.00692, 0), (0.0156, 0.00686, 0), (0.0163, 0.00678, 0),
        (0.0163, 0.00618, 2), (0.0080, 0.00612, 2), (0.0076, 0.0012, 2),
    )
    bm = bmesh.new()
    rings = [[bm.verts.new((xv, r * math.cos(2.0 * math.pi * i / n_seg), r * math.sin(2.0 * math.pi * i / n_seg))) for i in range(n_seg)] for xv, r, _ in prof]
    for k in range(len(rings) - 1):
        mi = prof[k + 1][2]
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            f = bm.faces.new((rings[k][i], rings[k][ni], rings[k + 1][ni], rings[k + 1][i]))
            f.material_index, f.smooth = mi, True
    c_base, c_in = bm.verts.new((-0.0163, 0.0, 0.0)), bm.verts.new((0.0076, 0.0, 0.0))
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        f0 = bm.faces.new((c_base, rings[0][ni], rings[0][i]))
        f0.material_index, f0.smooth = 1, False
        f1 = bm.faces.new((c_in, rings[-1][i], rings[-1][ni]))
        f1.material_index, f1.smooth = 2, False

    casing = _finish(f"Hero_50AE_BrassCasing_L{lane}", bm, [m_brass, m_primer, m_soot], col)
    f_ej = C.EV["shot1_casing"] if lane == 1 else C.EV["shot2_casing"]
    f_vis_end = 144 if lane == 1 else 1240  # CONSTANT hide at f=145 (L1) & f=1241 (L2) -> zero stray below bench
    st_ej = _gun_mech_state(lane, float(f_ej))
    px = DE_ROOT_REST_X + DE_EJECT_LOCAL[1] + st_ej["sled_dx"]
    py = y_lane - DE_EJECT_LOCAL[0] - 0.004
    pz = DE_ROOT_REST_Z + DE_EJECT_LOCAL[2] + 0.002

    # Clean UP-AND-OUT (-Y, +Z) arc clearing bench apron by >20cm; crisp mid-air framing on f=68
    vx, vy, vz, grav, spin = (0.02, -0.30, 0.48, 0.96, (15.0, 9.8, 18.5)) if lane == 1 else (-0.16, -0.48, 0.96, 4.80, (24.0, 16.0, 29.0))
    rx, ry, rz, dt = 0.15, -0.25, 0.08, 1.0 / float(C.FPS)
    for fr in range(f_ej, f_vis_end + 1):
        if fr > f_ej:
            vz -= grav * dt
            px, py, pz = px + vx * dt, py + vy * dt, pz + vz * dt
            if py > -0.185:  # While still above bench width, never drop below top deck surface
                z_deck = (Z_APRON_TOP + 0.0072) if lane == 1 else (C.Z_BENCH_TOP + 0.0072)
                if pz < z_deck:
                    pz, vz = z_deck, abs(vz) * 0.45
            rx, ry, rz = rx + spin[0] * dt, ry + spin[1] * dt, rz + spin[2] * dt
        if fr == f_ej or fr == f_vis_end or (fr - f_ej) % 2 == 0:
            casing.location, casing.rotation_euler = Vector((px, py, pz)), Euler((rx, ry, rz), "XYZ")
            casing.keyframe_insert("location", frame=fr)
            casing.keyframe_insert("rotation_euler", frame=fr)

    SA.set_fcurve_interp(casing, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(casing, [(f_ej, f_vis_end)], total_frames=C.TOTAL_FRAMES)
    return casing


def build_desert_eagles(scene: bpy.types.Scene, mats: dict[str, Any]) -> dict[str, Any]:
    """Build & animate dual .50 AE Desert Eagle Mark XIXs, Ransom ballistic vises & ejecting brass casings."""
    col = _ensure_col(scene, "Hero_DesertEagles")
    g1, g2 = _load_desert_eagle_pair(col)
    vise1, vise2 = _build_ransom_vise(1, C.Y_LANE1, col, mats), _build_ransom_vise(2, C.Y_LANE2, col, mats)
    _animate_desert_eagle(1, C.Y_LANE1, g1, vise1)
    _animate_desert_eagle(2, C.Y_LANE2, g2, vise2)
    c1, c2 = _build_50ae_casing(1, C.Y_LANE1, col, mats), _build_50ae_casing(2, C.Y_LANE2, col, mats)
    return {"gun1_root": g1["root"], "gun2_root": g2["root"], "gun1": g1, "gun2": g2, "vises": [vise1, vise2], "casings": [c1, c2]}
