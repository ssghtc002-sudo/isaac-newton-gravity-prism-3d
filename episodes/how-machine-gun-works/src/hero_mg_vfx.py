"""hero_mg_vfx.py — Primer/Propellant Flash, Gas-Port Jet, Eject Smoke, Blazing 4-Pt Muzzle Star-Flash & Sparks (<= 310 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import mg_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _set_smooth(mesh: Any) -> None:
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def _make_tapered_jet(
    name: str, length: float, r_base: float, r_tip: float, axis: str,
    mat: Any, col: Any, seed: float = 0.0, parent: Any | None = None, spike_amp: float = 0.22,
) -> Any:
    """Create a subdivided organically spiked tapered directional flame/gas jet (ZERO rectangular blobs)."""
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    rings, segs = 18, 16
    grid: list[list[Any]] = []
    for ri in range(rings + 1):
        u = ri / float(rings)
        # Tapered supersonic teardrop envelope (pinched at ends, organic flame ridges)
        env = math.sin(math.pi * (u ** 0.72))
        r_u = (r_base * (1.0 - u) + r_tip * u) * (0.18 + 0.92 * env)
        row = []
        for si in range(segs):
            a = math.tau * (si / float(segs))
            sp = 1.0 + spike_amp * math.sin(u * 11.0 + a * 3.0 + seed) * math.cos(u * 7.0 - a * 2.0)
            rr = r_u * sp
            if axis == "X":
                pt = (u * length, rr * math.cos(a), rr * math.sin(a))
            else:
                pt = (rr * math.cos(a), rr * math.sin(a), -u * length)
            row.append(bm.verts.new(pt))
        grid.append(row)
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = False
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_organic_blob(
    name: str, scale_xyz: tuple[float, float, float], mat: Any, col: Any,
    subdiv: int = 3, amp: float = 0.18, seed: float = 0.0, parent: Any | None = None,
) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        p = v.co
        n = math.sin(p.x * 5.2 + seed) * math.cos(p.y * 4.7 - seed) + 0.55 * math.sin(p.z * 7.1 + p.x * 3.3 + seed * 1.7)
        d = 1.0 + amp * n
        v.co = Vector((p.x * scale_xyz[0] * d, p.y * scale_xyz[1] * d, p.z * scale_xyz[2] * d))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = False
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_muzzle_star_flash(name: str, mat: Any, col: Any, parent: Any) -> Any:
    """Build 4 diagonal flash-hider petals (45/135/225/315 deg, <=52mm) + jagged 160mm supersonic flame diamond."""
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    # Core ignition bulb + 4 diagonal petals matching M240B 4-prong flash hider slots
    petals: list[tuple[Any, float]] = [
        (Matrix.Translation((0.020, 0.0, 0.0)) @ Matrix.Diagonal((0.028, 0.019, 0.019, 1.0)), 0.7),
    ]
    for idx, deg in enumerate((45.0, 135.0, 225.0, 315.0)):
        xf = (Matrix.Rotation(math.radians(deg), 4, "X")
              @ Matrix.Translation((0.022, 0.0, 0.027))
              @ Matrix.Diagonal((0.015, 0.009, 0.025, 1.0)))
        petals.append((xf, 1.9 + idx * 1.1))
    for xf, sd in petals:
        res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        for v in res["verts"]:
            p = v.co
            w = 1.0 + 0.26 * math.sin(p.x * 7.5 + sd) * math.cos(p.z * 6.5 - sd)
            v.co = xf @ (p * w)
    # Jagged turbulent feathered forward supersonic Mach flame diamond (length 0.16m)
    rings, segs, length = 18, 16, 0.16
    grid: list[list[Any]] = []
    for ri in range(rings + 1):
        u = ri / float(rings)
        env = math.sin(math.pi * (u ** 0.65)) * (1.0 - 0.35 * u)
        r_u = 0.028 * (0.14 + 0.96 * env)
        row = []
        for si in range(segs):
            a = math.tau * (si / float(segs))
            jag = 1.0 + 0.30 * math.sin(u * 15.0 + a * 4.0) * math.cos(u * 9.0 - a * 3.0)
            rr = r_u * jag
            row.append(bm.verts.new((0.010 + u * length, rr * math.cos(a), rr * math.sin(a))))
        grid.append(row)
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = C.MUZZLE_FIRE_POS
    obj.visible_shadow = False
    col.objects.link(obj)
    obj.parent = parent
    return obj


def _make_wisp_ribbon(name: str, length: float, radius: float, twist: float, mat: Any, col: Any, seed: float, horiz_y: bool = False) -> Any:
    """Create delicate open twisted heat-shimmer / cordite smoke ribbon."""
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    rings, segs = 22, 14
    grid: list[list[Any]] = []
    for ri in range(rings + 1):
        u = ri / float(rings)
        r = radius * (0.30 + 1.35 * math.sin(math.pi * min(1.0, u * 0.92)))
        row = []
        for si in range(segs):
            a = math.tau * (si / float(segs)) + twist * u
            if horiz_y:
                row.append(bm.verts.new((0.055 * u + r * math.cos(a), -u * length, 0.018 * u * math.sin(u * 3.5 + seed) + r * math.sin(a))))
            else:
                dx = (0.022 * u * u + 0.014 * u * math.sin(u * 6.2 + seed)) * (1.0 if (int(seed * 10) % 2 == 0) else -0.85)
                dy = 0.015 * u * math.cos(u * 4.8 - seed * 1.3)
                row.append(bm.verts.new((dx + r * math.cos(a), dy + r * math.sin(a), u * length)))
        grid.append(row)
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def _make_point_light(name: str, loc: tuple[float, float, float], rgb: tuple[float, float, float], radius: float, col: Any) -> Any:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color, ld.energy, ld.shadow_soft_size = rgb, 0.0, radius
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    col.objects.link(lo)
    return lo


def build_mg_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build & animate primer/propellant jet, gas-port jet, eject smoke, diagonal 4-prong flash, razor sparks & wisps."""
    root = local_roots.get("hero")

    # 1. Crisp Primer-to-Propellant Ignition Jet (f=538 — deep AgX amber, crisp metallic chamber walls!)
    prim_obj = _make_organic_blob("VFX_PrimerCore", (0.009, 0.005, 0.005), mats["spark_amber"], col, subdiv=2, amp=0.14, seed=0.6, parent=root)
    prim_obj.location = (0.068, 0.0, 0.0)
    cham_obj = _make_tapered_jet("VFX_ChamberBlast", 0.062, 0.0068, 0.0042, "X", mats["chamber_blast"], col, seed=1.3, parent=root)
    cham_obj.location = (0.072, 0.0, 0.0)
    cham_light = _make_point_light("VFX_ChamberLight", (0.095, -0.024, 0.0), (1.0, 0.34, 0.03), 0.018, col)

    cham_wins: list[tuple[int, int]] = [(536, 558)]
    for sf in C.BURST_SHOT_FRAMES:
        cham_wins.append((int(sf), min(C.TOTAL_FRAMES, int(sf) + 2)))
    SA.keyframe_visibility(prim_obj, cham_wins, total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(cham_obj, cham_wins, total_frames=C.TOTAL_FRAMES)
    for fi in sorted(set(range(534, 562)) | {sf + d for sf in C.BURST_SHOT_FRAMES for d in (-1, 0, 1, 2, 3)} | {1, C.TOTAL_FRAMES}):
        if not (1 <= fi <= C.TOTAL_FRAMES):
            continue
        inten = math.exp(-(fi - 536) / 6.0) if (536 <= fi <= 558) else max((1.0 - 0.30 * (fi - sf) for sf in C.BURST_SHOT_FRAMES if sf <= fi <= sf + 2), default=0.0)
        s = max(0.05, 0.45 + 0.65 * inten)
        prim_obj.scale, cham_obj.scale = (s, s, s), (max(0.05, 0.65 + 0.55 * inten), s, s)
        prim_obj.keyframe_insert("scale", frame=fi)
        cham_obj.keyframe_insert("scale", frame=fi)
        cham_light.data.energy = 5.5 * inten
        cham_light.data.keyframe_insert("energy", frame=fi)

    # 2. Incandescent Supersonic Vertical & Cylinder Gas-Port Bleed Jets (f=750, 895 — smooth 0.10 ripples, flow-aligned +X streaks!)
    jet_vert = _make_tapered_jet("VFX_GasPort_VertJet", abs(C.GAS_TUBE_Z) + 0.006, 0.0046, 0.0076, "X", mats["gas_port_jet"], col, seed=2.7, parent=root, spike_amp=0.10)
    jet_vert.location = (C.GAS_PORT_X, -0.0015, 0.003)
    jet_vert.rotation_euler = (0.0, math.pi * 0.5, 0.0)
    jet_horiz = _make_tapered_jet("VFX_GasPort_CylJet", 0.085, 0.0086, 0.0058, "X", mats["gas_port_jet"], col, seed=4.1, parent=root, spike_amp=0.10)
    jet_horiz.rotation_euler = (0.0, 0.0, math.pi)
    jet_light = _make_point_light("VFX_GasPortLight", (C.GAS_PORT_X, -0.008, C.GAS_TUBE_Z * 0.5), (1.0, 0.34, 0.02), 0.012, col)

    gas_wins = [(739, 932), (1376, 1564)]
    SA.keyframe_visibility(jet_vert, gas_wins, total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(jet_horiz, gas_wins, total_frames=C.TOTAL_FRAMES)
    for fi in sorted(set(range(738, 936, 2)) | set(range(1375, 1566, 2)) | {1, C.TOTAL_FRAMES}):
        g_i = C.gas_port_jet_01(float(fi))
        px = C.piston_x(float(fi))
        span = max(0.018, (C.GAS_PORT_X + 0.004) - px)
        jet_vert.scale = (max(0.05, g_i), max(0.05, g_i), max(0.05, g_i))
        jet_vert.keyframe_insert("scale", frame=fi)
        jet_horiz.location = (C.GAS_PORT_X + 0.002, -0.001, C.GAS_TUBE_Z)
        jet_horiz.scale = (max(0.05, (span / 0.085) * max(0.25, g_i)), max(0.05, g_i), max(0.05, g_i))
        jet_horiz.keyframe_insert("location", frame=fi)
        jet_horiz.keyframe_insert("scale", frame=fi)
        jet_light.data.energy = 3.4 * g_i
        jet_light.data.keyframe_insert("energy", frame=fi)

    # 3. Visible Cordite Smoke Trail on Slow-Mo Ejecting Brass (ACTIVE at f=876..1020, peak at f=895!)
    ej_smoke = _make_wisp_ribbon("VFX_EjectSmoke_S1", 0.13, 0.011, 2.4, mats["smoke_wisp"], col, seed=3.1, horiz_y=True)
    ej_smoke.location = (C.EJECT_PORT_POS[0] + 0.006, C.EJECT_PORT_POS[1] + 0.004, C.EJECT_PORT_POS[2] + 0.002)
    SA.keyframe_visibility(ej_smoke, [(876, 1020)], total_frames=C.TOTAL_FRAMES)
    for fi in range(876, 1022, 4):
        u = (fi - 876.0) / 144.0
        g = C.smoothstep(876.0, 888.0, float(fi)) * (1.0 - C.smoothstep(970.0, 1020.0, float(fi)))
        ej_smoke.scale = (max(0.05, g), max(0.05, g * (0.75 + 0.65 * u)), max(0.05, g))
        ej_smoke.keyframe_insert("scale", frame=fi)

    # 4. Diagonal 4-Prong AgX Amber Muzzle Flash + 16 Razor-Thin Ember Streaks (<= MUZZLE_X + 0.24m!)
    muz_obj = _make_muzzle_star_flash("VFX_MuzzleStarFlash", mats["muzzle_flame"], col, root)
    muz_light = _make_point_light("VFX_MuzzleLight", (C.MUZZLE_X + 0.14, -0.06, 0.02), (1.0, 0.44, 0.05), 0.10, col)
    muz_shots = (C.EV["muzzle_exit_1"],) + C.BURST_SHOT_FRAMES
    SA.keyframe_visibility(muz_obj, [(int(sf), min(C.TOTAL_FRAMES, int(sf) + 3)) for sf in muz_shots], total_frames=C.TOTAL_FRAMES)
    for fi in sorted({sf + d for sf in muz_shots for d in (-1, 0, 1, 2, 3, 4) if 1 <= sf + d <= C.TOTAL_FRAMES} | {1, C.TOTAL_FRAMES}):
        amp, rot_x = 0.0, 0.0
        for idx, sf in enumerate(muz_shots):
            if sf <= fi <= sf + 3:
                dt = fi - sf
                amp = max(amp, (0.92, 1.00, 0.94, 0.35)[dt])
                rot_x = 0.06 * math.sin(idx * 2.1 + dt * 0.7)
        s = max(0.05, 1.02 * amp)
        muz_obj.scale, muz_obj.rotation_euler = (s, s, s), (rot_x, 0.0, 0.0)
        muz_obj.keyframe_insert("scale", frame=fi)
        muz_obj.keyframe_insert("rotation_euler", frame=fi)
        muz_light.data.energy = 95.0 * amp
        muz_light.data.keyframe_insert("energy", frame=fi)

    sparks: list[Any] = []
    for si in range(16):
        sp = _make_organic_blob(f"VFX_MuzzleSpark_{si:02d}", (0.0045, 0.0007, 0.0007), mats["spark_amber"], col, subdiv=1, amp=0.0, seed=float(si))
        sparks.append(sp)
        ang = (math.tau * si / 16.0) + 0.24
        sy, sz = math.cos(ang), math.sin(ang)
        vis_sp, cut_sp = [], set()
        for idx, sf in enumerate(muz_shots):
            f0, f1 = int(sf), min(C.TOTAL_FRAMES, int(sf) + 6)
            vis_sp.append((f0, f1))
            cut_sp.add(f0 - 1)
            spd = 0.10 + 0.035 * ((si * 3 + idx) % 4)
            for fi in range(f0, f1 + 1, 2):
                u = (fi - f0) / 6.0
                sp.location = (C.MUZZLE_X + 0.025 + spd * u, sy * 0.092 * u, sz * 0.092 * u - 0.022 * u * u)
                sp.rotation_euler = (0.0, -0.35 * sz, 0.35 * sy)
                sp.keyframe_insert("location", frame=fi)
                sp.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(sp, interp="CONSTANT", frames=cut_sp)
        SA.keyframe_visibility(sp, vis_sp, total_frames=C.TOTAL_FRAMES)

    # 5. Beat-4 Open-Bolt Cooling Heat Shimmer & Delicate Asymmetric Cordite Wisps (f=1550..1800)
    wisps: list[Any] = []
    wisp_specs = (
        ("VFX_CoolWisp_0", (0.084, -0.008, 0.012), 0.22, 0.009, 3.1, 0.14, 0.22, mats["smoke_wisp"]),
        ("VFX_CoolWisp_1", (0.126, 0.005, 0.015), 0.17, 0.008, -2.8, -0.10, -0.26, mats["smoke_wisp"]),
        ("VFX_CoolWisp_2", (0.066, -0.012, 0.010), 0.26, 0.011, 3.6, 0.08, 0.32, mats["smoke_wisp"]),
        ("VFX_CoolWisp_3", (0.165, -0.002, 0.014), 0.19, 0.011, -2.5, -0.06, 0.14, mats["heat_shimmer"]),
        ("VFX_CoolWisp_Muzzle", (C.MUZZLE_X + 0.015, 0.0, 0.010), 0.23, 0.010, 2.2, 0.09, 0.20, mats["smoke_wisp"]),
    )
    for wi, (wname, base_pos, h, r, tw, tilt_x, tilt_y, wmat) in enumerate(wisp_specs):
        wo = _make_wisp_ribbon(wname, h, r, tw, wmat, col, seed=0.7 + wi * 1.9)
        wisps.append(wo)
        SA.keyframe_visibility(wo, [(1550, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        for fi in range(1550, C.TOTAL_FRAMES + 1, 10):
            u = (fi - 1550.0) / float(C.TOTAL_FRAMES - 1550)
            grow = C.smoothstep(1550.0, 1615.0, float(fi))
            wo.location = (base_pos[0] + 0.022 * u + 0.012 * math.sin(u * 4.5 + wi * 1.7), base_pos[1] + 0.008 * math.cos(u * 3.8 + wi), base_pos[2] + 0.032 * u)
            wo.rotation_euler = (tilt_x + 0.08 * math.sin(u * 4.0 + wi), tilt_y + 0.12 * u, 1.8 * u + wi * 1.3)
            wo.scale = (grow * (0.85 + 0.30 * u), grow * (0.85 + 0.30 * u), max(0.05, grow * (0.78 + 0.42 * u)))
            wo.keyframe_insert("location", frame=fi)
            wo.keyframe_insert("rotation_euler", frame=fi)
            wo.keyframe_insert("scale", frame=fi)

    print(f"[hero_mg_vfx] Built amber primer/gas-port jets, eject smoke, diagonal 4-prong flash, {len(sparks)} razor sparks & {len(wisps)} wisps.", flush=True)
    return {"chamber_blast": cham_obj, "gas_jets": (jet_vert, jet_horiz), "eject_smoke": ej_smoke,
            "muzzle_flash": muz_obj, "sparks": sparks, "cooling_wisps": wisps}
