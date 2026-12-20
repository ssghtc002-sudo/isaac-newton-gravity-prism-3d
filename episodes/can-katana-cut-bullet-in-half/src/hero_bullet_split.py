"""hero_bullet_split.py — V2 Real 9mm GLB Bullet, True 2-Layer Concentric Beat 2 Cutaway (with V-Notch) & 2-Material Split Halves (<= 270 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_ASSETS_DIR = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import hero_split_vfx  # noqa: E402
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


def analytical_9mm_ogive_r(x: float) -> float:
    """Strictly monotonic analytical 9mm Parabellum FMJ RN ogive: tiny rear heel chamfer -> straight cylinder -> tangent elliptical nose."""
    x_min = -C.BULLET_LEN
    x_heel = -0.955 * C.BULLET_LEN
    x_ogive = -0.540 * C.BULLET_LEN
    if x <= x_min:
        return C.BULLET_RADIUS * 0.940
    if x < x_heel:
        u_h = (x - x_min) / max(1e-7, x_heel - x_min)
        return C.lerp(C.BULLET_RADIUS * 0.940, C.BULLET_RADIUS, C.smoothstep(0.0, 1.0, u_h))
    if x <= x_ogive:
        return C.BULLET_RADIUS
    if x >= 0.0:
        return 0.0
    u_og = C.clamp((x - x_ogive) / max(1e-7, -x_ogive), 0.0, 1.0)
    return C.BULLET_RADIUS * math.sqrt(max(0.0, 1.0 - u_og * u_og))


def build_9mm_ogive_profile() -> list[tuple[float, float]]:
    """Generate 44 arc-length-smooth `(x, r)` stations along the analytical 9mm FMJ curve (strictly monotonic on cylinder + ogive)."""
    x_min, x_heel, x_ogive = -C.BULLET_LEN, -0.955 * C.BULLET_LEN, -0.540 * C.BULLET_LEN
    pts: list[tuple[float, float]] = []
    for i in range(4):
        x = C.lerp(x_min, x_heel, i / 3.0)
        pts.append((x, analytical_9mm_ogive_r(x)))
    for i in range(1, 13):
        x = C.lerp(x_heel, x_ogive, i / 12.0)
        pts.append((x, C.BULLET_RADIUS))
    l_og = -x_ogive
    n_og = 28
    for i in range(1, n_og + 1):
        theta = 0.5 * math.pi * (i / float(n_og))
        x = x_ogive + l_og * math.sin(theta)
        r = C.BULLET_RADIUS * math.cos(theta)
        pts.append((x, max(0.0, r)))
    return pts


def _notch_dx(x: float, _z: float = 0.0) -> float:
    """Strictly x-monotonic nose blade-bite compression (`x > -0.0055`, `d(px)/dx >= 0.60 > 0` everywhere -> ZERO inverted nose faces)."""
    if x <= -0.0055:
        return 0.0
    u_n = C.clamp((x + 0.0055) / 0.0055, 0.0, 1.0)
    return 0.0016 * (u_n ** 1.35)


def _load_real_bullet_bmesh() -> tuple[Any, list[tuple[float, float]]]:
    """Import real `bullet_9mm_parabellum.glb` for intact projectile + return smooth analytical 9mm FMJ ogive profile."""
    glb = _ASSETS_DIR / C.ASSET_IDS["bullet_glb"]
    if not glb.is_file():
        raise FileNotFoundError(f"Missing real 9mm bullet GLB: {glb}")
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    added = [o for o in bpy.data.objects if o not in pre]
    src = next((o for o in added if o.type == "MESH" and "bullet" in o.name.lower()), None)
    if src is None:
        raise RuntimeError("No 'bullet' sub-mesh found in bullet_9mm_parabellum.glb")

    bm = bmesh.new()
    bm.from_mesh(src.data)
    pts = [src.matrix_world @ v.co for v in bm.verts]
    z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
    rmax = max(math.hypot(p.x, p.y) for p in pts) or 0.0045
    sx = C.BULLET_LEN / max(1e-5, z1 - z0)
    sr = C.BULLET_RADIUS / rmax
    for v in bm.verts:
        p = src.matrix_world @ v.co
        v.co = Vector(((p.z - z1) * sx, p.x * sr, p.y * sr))
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)

    # Inset rear oxidized lead base slightly inside copper jacket crimp (zero z-fighting)
    for v in bm.verts:
        if v.co.x < -C.BULLET_LEN * 0.960 and math.hypot(v.co.y, v.co.z) < 0.80 * C.BULLET_RADIUS:
            v.co.x += 0.0006
    for f in bm.faces:
        c = f.calc_center_median()
        f.material_index = 1 if (c.x < -C.BULLET_LEN * 0.935 and math.hypot(c.y, c.z) < 0.80 * C.BULLET_RADIUS) else 0
        f.smooth = (f.material_index != 1)
    for o in added:
        if o and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    return bm, build_9mm_ogive_profile()


def _build_concentric_half_bmesh(
    profile: list[tuple[float, float]], side: int, y_plane: float = 0.0,
    wall_t: float = C.BULLET_JACKET_T, add_bite_notch: bool = False,
) -> Any:
    """Build true 2-material concentric half-bullet: smooth analytical ogive copper shell + ~0.9mm rim + pure-quad lead core."""
    bm = bmesh.new()
    s = -1.0 if side < 0 else 1.0
    n_x, n_phi, n_z_core = len(profile) - 1, 28, 6
    x_lead_tip = -wall_t * 1.90  # Copper jacket wraps continuously around nose tip!

    # 1. Smooth curved outer copper half-shell (`mat 0`) using strictly monotonic analytical 9mm FMJ ogive
    shell_rings: list[list[Any]] = []
    for i, (x, r_raw) in enumerate(profile):
        r = 0.00010 if i == n_x else r_raw
        notch_flare = 0.0
        if add_bite_notch and x > -0.0055:
            u_n = C.clamp((x + 0.0055) / 0.0055, 0.0, 1.0)
            notch_flare = 0.00050 * (u_n ** 1.2)
        ring = []
        for j in range(n_phi + 1):
            phi = C.lerp(-0.5 * math.pi, 0.5 * math.pi, j / float(n_phi))
            py = y_plane + s * r * math.cos(phi)
            pz = r * math.sin(phi)
            px = x
            if add_bite_notch and x > -0.0055:
                px -= _notch_dx(x, pz)
                pz += (1.0 if pz >= 0.0 else -1.0) * notch_flare * (abs(math.sin(phi)) ** 0.75)
            ring.append(bm.verts.new((px, py, pz)))
        shell_rings.append(ring)

    for i in range(n_x):
        r0, r1 = shell_rings[i], shell_rings[i + 1]
        for j in range(n_phi):
            f = bm.faces.new((r0[j], r1[j], r1[j + 1], r0[j + 1])) if s > 0 else bm.faces.new((r0[j], r0[j + 1], r1[j + 1], r1[j]))
            f.material_index, f.smooth = 0, True

    # 2. Rear concentric half-cap: copper rim (r -> r - wall_t, mat 0) + recessed oxidized lead base (mat 1)
    rear_r = profile[0][1]
    r_inner_rear = rear_r - wall_t
    rear_in = [
        bm.verts.new((
            -C.BULLET_LEN + 0.0004,
            y_plane + s * r_inner_rear * math.cos(C.lerp(-0.5 * math.pi, 0.5 * math.pi, j / float(n_phi))),
            r_inner_rear * math.sin(C.lerp(-0.5 * math.pi, 0.5 * math.pi, j / float(n_phi))),
        ))
        for j in range(n_phi + 1)
    ]
    rear_ctr = bm.verts.new((-C.BULLET_LEN + 0.0004, y_plane, 0.0))
    for j in range(n_phi):
        f_lip = bm.faces.new((shell_rings[0][j], shell_rings[0][j + 1], rear_in[j + 1], rear_in[j])) if s > 0 else bm.faces.new((shell_rings[0][j], rear_in[j], rear_in[j + 1], shell_rings[0][j + 1]))
        f_lip.material_index, f_lip.smooth = 0, False
        f_bs = bm.faces.new((rear_in[j], rear_in[j + 1], rear_ctr)) if s > 0 else bm.faces.new((rear_in[j], rear_ctr, rear_in[j + 1]))
        f_bs.material_index, f_bs.smooth = 1, False

    # 3. Cut-plane pure-quad 2-material concentric face at Y = y_plane (ZERO inversion/crossing!)
    lead_stations: list[tuple[float, float, Any, Any]] = []
    core_cols: list[list[Any]] = []
    for i, (x, _r_raw) in enumerate(profile):
        v_bot_out = shell_rings[i][0]
        v_top_out = shell_rings[i][-1]
        r_out = abs(v_top_out.co.z)
        r_in = max(0.0, r_out - wall_t)
        if x <= x_lead_tip and r_in > 0.00045:
            col_v: list[Any] = []
            for k in range(n_z_core + 1):
                kz = C.lerp(-r_in, r_in, k / float(n_z_core))
                kx = x - (_notch_dx(x, kz) if add_bite_notch else 0.0)
                col_v.append(bm.verts.new((kx, y_plane, kz)))
            core_cols.append(col_v)
            lead_stations.append((x, r_in, v_bot_out, v_top_out))
        else:
            lead_stations.append((x, 0.0, v_bot_out, v_top_out))

    for ci in range(len(core_cols) - 1):
        c0, c1 = core_cols[ci], core_cols[ci + 1]
        for k in range(n_z_core):
            f = bm.faces.new((c0[k], c0[k + 1], c1[k + 1], c1[k])) if s > 0 else bm.faces.new((c0[k], c1[k], c1[k + 1], c0[k + 1]))
            f.material_index, f.smooth = 2, False

    n_core = len(core_cols)
    for ci in range(n_core - 1):
        _, _, bo0, to0 = lead_stations[ci]
        _, _, bo1, to1 = lead_stations[ci + 1]
        bi0, ti0 = core_cols[ci][0], core_cols[ci][-1]
        bi1, ti1 = core_cols[ci + 1][0], core_cols[ci + 1][-1]
        ft = bm.faces.new((ti0, to0, to1, ti1)) if s > 0 else bm.faces.new((ti0, ti1, to1, to0))
        ft.material_index, ft.smooth = 0, False
        fb = bm.faces.new((bo0, bi0, bi1, bo1)) if s > 0 else bm.faces.new((bo0, bo1, bi1, bi0))
        fb.material_index, fb.smooth = 0, False

    if n_core >= 1 and n_core < len(lead_stations):
        last_col = core_cols[-1]
        _, _, bo_last, to_last = lead_stations[n_core - 1]
        _, _, bo_next, to_next = lead_stations[n_core]
        mid_k = n_z_core // 2
        for k in range(n_z_core):
            if k == 0:
                f = bm.faces.new((bo_last, last_col[0], bo_next)) if s > 0 else bm.faces.new((bo_last, bo_next, last_col[0]))
                f.material_index, f.smooth = 0, False
            if k == n_z_core - 1:
                f = bm.faces.new((last_col[-1], to_last, to_next)) if s > 0 else bm.faces.new((last_col[-1], to_next, to_last))
                f.material_index, f.smooth = 0, False
            if k == mid_k:
                f_m = bm.faces.new((last_col[k], last_col[k + 1], to_next, bo_next)) if s > 0 else bm.faces.new((last_col[k], bo_next, to_next, last_col[k + 1]))
            else:
                dst_a = bo_next if k < mid_k else to_next
                f_m = bm.faces.new((last_col[k], last_col[k + 1], dst_a)) if s > 0 else bm.faces.new((last_col[k], dst_a, last_col[k + 1]))
            f_m.material_index, f_m.smooth = 0, False
        for si in range(n_core, len(lead_stations) - 1):
            _, _, bo0, to0 = lead_stations[si]
            _, _, bo1, to1 = lead_stations[si + 1]
            fn = bm.faces.new((bo0, to0, to1, bo1)) if s > 0 else bm.faces.new((bo0, bo1, to1, to0))
            fn.material_index, fn.smooth = 0, False

    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
    return bm


def _build_whole_bullet_and_wake(col: Any, mats: dict[str, Any], bullet_root: Any) -> tuple[Any, Any, list[tuple[float, float]]]:
    """Whole spinning real 9mm copper FMJ bullet (`f=1..536`) + feathered Schlieren Mach slipstream filaments (`f=1..472`)."""
    bm, profile = _load_real_bullet_bmesh()
    whole = _finish_mesh("Hero_Bullet_Whole", bm, [mats["copper_jacket"], mats["lead_base_oxidized"]], col, bullet_root)
    sub = whole.modifiers.new("SmoothSubdiv", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1
    SA.keyframe_visibility(whole, [(1, 536)], total_frames=C.TOTAL_FRAMES)

    # 2 feathered hyperbolic Mach wake cones strictly outside/behind bullet (r >= 1.22*R, ZERO Shot 1A sightline crossing!)
    bm_w = bmesh.new()
    for r0, r1, x0, x1, pw in (
        (0.0132, 0.0365, -0.008, -0.088, 0.60),
        (0.0156, 0.0440, -0.014, -0.102, 0.62),
    ):
        n_u, n_v = 20, 36
        rings = []
        for iu in range(n_u + 1):
            u = iu / float(n_u)
            x = C.lerp(x0, x1, u)
            rad = C.lerp(r0, r1, u ** pw)
            rings.append([bm_w.verts.new((x, rad * math.cos(2 * math.pi * iv / n_v), rad * math.sin(2 * math.pi * iv / n_v))) for iv in range(n_v)])
        for iu in range(n_u):
            ra, rb = rings[iu], rings[iu + 1]
            for iv in range(n_v):
                vn = (iv + 1) % n_v
                f = bm_w.faces.new((ra[iv], rb[iv], rb[vn], ra[vn]))
                f.material_index, f.smooth = 0, True
    w_mesh = bpy.data.meshes.new("Hero_Bullet_Slipstream_Mesh")
    w_mesh.materials.append(mats["supersonic_slipstream"])
    bm_w.normal_update()
    bm_w.to_mesh(w_mesh)
    bm_w.free()
    w_mesh.update()
    wake = bpy.data.objects.new("Hero_Bullet_Slipstream", w_mesh)
    wake.parent = bullet_root
    col.objects.link(wake)
    SA.keyframe_visibility(wake, [(1, 472)], total_frames=C.TOTAL_FRAMES)

    kf = sorted(set(list(range(1, 540, 4)) + list(range(464, 537, 2)) + [84, 246, 472, 536]))
    for fi in kf:
        bx, spin = C.bullet_pose(float(fi))
        bullet_root.location = Vector((bx, 0.0, 0.0))
        bullet_root.rotation_euler = Euler((spin, 0.0, 0.0), "XYZ")
        bullet_root.keyframe_insert("location", frame=fi)
        bullet_root.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(bullet_root, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "rotation_euler"))
    return whole, wake, profile


def _build_beat2_cutaway_bullet(col: Any, mats: dict[str, Any], cut_root: Any, profile: list[tuple[float, float]]) -> Any:
    """True 2-layer concentric Beat 2 cutaway (`f=537..792`): ~1.0mm copper rim + pure-quad lead core + nose V-bite notch."""
    bm = _build_concentric_half_bmesh(profile, side=+1, y_plane=-0.0014, wall_t=0.00100, add_bite_notch=True)
    cut_obj = _finish_mesh(
        "Hero_Bullet_Cutaway", bm,
        [mats["copper_jacket"], mats["lead_base_oxidized"], mats["lead_fresh_cut"]],
        col, cut_root,
    )
    SA.keyframe_visibility(cut_obj, [(537, 792)], total_frames=C.TOTAL_FRAMES)

    for fi in sorted(set(list(range(537, 793, 6)) + [537, 605, 664, 725, 792])):
        bx, _ = C.bullet_pose(float(fi))
        cut_root.location = Vector((bx, 0.0, 0.0))
        cut_root.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(cut_root, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location",))
    return cut_obj


def _build_split_half(name: str, side: int, col: Any, mats: dict[str, Any], parent: Any, profile: list[tuple[float, float]]) -> Any:
    """True 2-material concentric split half (`side=-1` near -Y, `side=+1` far +Y): ~1.42mm copper rim + quad sheared lead face!"""
    bm = _build_concentric_half_bmesh(profile, side=side, y_plane=0.0, wall_t=0.00142, add_bite_notch=False)
    half_obj = _finish_mesh(name, bm, [mats["copper_jacket"], mats["lead_base_oxidized"], mats["lead_fresh_cut"]], col, parent)
    SA.keyframe_visibility(half_obj, [(793, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    kf = sorted(set(list(range(793, C.TOTAL_FRAMES + 1, 4)) + [793, 798, 800, 835, 900, 975, 1068, 1140, C.TOTAL_FRAMES]))
    for fi in kf:
        pose = C.split_half_pose(float(fi), side)
        half_obj.location = Vector(pose["loc"])
        half_obj.rotation_euler = Euler(tuple(math.radians(a) for a in pose["rot_deg"]), "XYZ")
        half_obj.keyframe_insert("location", frame=fi)
        half_obj.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(half_obj, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "rotation_euler"))
    return half_obj


def build_hero_bullet_and_split(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble V2 whole 9mm bullet, Mach wake, Shot 1A airflow streaks, Beat 2 cutaway, split halves & VFX."""
    whole, wake, profile = _build_whole_bullet_and_wake(col, mats, local_roots["bullet"])
    wake_streaks = hero_split_vfx.build_shot1a_wake_streaks(col, mats, local_roots["vfx"])
    cutaway = _build_beat2_cutaway_bullet(col, mats, local_roots["cutaway"], profile)
    half_near = _build_split_half("Hero_Bullet_Half_Near", -1, col, mats, local_roots["vfx"], profile)
    half_far = _build_split_half("Hero_Bullet_Half_Far", +1, col, mats, local_roots["vfx"], profile)
    vfx = hero_split_vfx.build_sparks_spall_and_glint(col, mats, local_roots["vfx"])
    return {
        "whole": whole, "wake": wake, "wake_streaks_1a": wake_streaks, "cutaway": cutaway,
        "half_near": half_near, "half_far": half_far, "vfx": vfx,
    }
