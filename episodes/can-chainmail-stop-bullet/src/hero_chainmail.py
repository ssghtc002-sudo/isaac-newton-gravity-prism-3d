"""hero_chainmail.py — European 4-in-1 Riveted Chainmail, Inward Tenting/Breach Crater & Refractive Gel Fissure Cavity (<= 260 lines)."""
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

import chainmail_contract as C  # noqa: E402
import hero_chainmail_breach as HCB  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _append_torus_ring(
    bm: Any, center: Vector, tilt_y: float, surf_yaw: float,
    n_maj: int, n_min: int, add_rivet_lug: bool = False,
    ring_id_layer: Any = None, ring_id: int = 0,
) -> None:
    """Append a clean smooth forged European 4-in-1 steel ring with distinct flattened lap-joint rivet boss."""
    R, r = C.RING_MAJ_R, C.RING_WIRE_R
    rot = Matrix.Rotation(surf_yaw, 4, "Z") @ Matrix.Rotation(tilt_y, 4, "Y")
    xf = Matrix.Translation(center) @ rot

    rings: list[list[Any]] = []
    for i in range(n_maj):
        th = 2.0 * math.pi * i / n_maj
        ang_d = min(abs(th), abs(th - 2.0 * math.pi))
        lug = math.exp(-((ang_d / 0.34) ** 2)) if add_rivet_lug else 0.0
        cy, cz = R * math.cos(th), R * math.sin(th)
        ny, nz = math.cos(th), math.sin(th)
        loop = []
        for j in range(n_min):
            ph = 2.0 * math.pi * j / n_min
            rx = r * (1.0 - 0.18 * lug) * math.sin(ph)
            rr = r * (1.0 + 0.40 * lug) * math.cos(ph)
            v = bm.verts.new(xf @ Vector((rx, cy + rr * ny, cz + rr * nz)))
            if ring_id_layer is not None:
                v[ring_id_layer] = ring_id
            loop.append(v)
        rings.append(loop)
    for i in range(n_maj):
        r0, r1 = rings[i], rings[(i + 1) % n_maj]
        for j in range(n_min):
            jn = (j + 1) % n_min
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.smooth = True

    if add_rivet_lug:
        pin_c = xf @ Vector((0.0, R, 0.0))
        pin_x = (rot @ Vector((1.0, 0.0, 0.0))).normalized()
        pin_xf = Matrix.Translation(pin_c) @ pin_x.to_track_quat("Z", "Y").to_matrix().to_4x4()
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=12,
            radius1=r * 0.72, radius2=r * 0.72, depth=r * 2.75,
        )
        vset = set(res["verts"])
        for v in res["verts"]:
            v.co = pin_xf @ v.co
            if ring_id_layer is not None:
                v[ring_id_layer] = ring_id
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.smooth = True


def _build_chainmail_shirt(col: Any, mats: dict[str, Any], mail_root: Any) -> tuple[Any, Any, Any]:
    """Build rigid 4-in-1 shirt + macro patch + BreachCore (opens f>=740) & BreachLip (opens f>=853 for 0995 hole)."""
    bm_shirt, bm_patch, bm_core, bm_lip = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    ly_shirt = bm_shirt.verts.layers.int.new("ring_id")
    ly_patch = bm_patch.verts.layers.int.new("ring_id")
    ly_core = bm_core.verts.layers.int.new("ring_id")
    ly_lip = bm_lip.verts.layers.int.new("ring_id")
    ctrs_shirt, ctrs_patch, ctrs_core, ctrs_lip = [], [], [], []
    hero_two_coords = {(0, 0), (1, 0)}

    for row in range(-29, 27):
        for col_i in range(-10, 11):
            if (row, col_i) in hero_two_coords:
                continue
            ctr, tilt_y, surf_yaw = HCB.ring_center_and_tilt(row, col_i)
            if abs(ctr.y) > C.GEL_HALF_Y + 0.002 or ctr.z < C.GEL_Z0 + 0.008 or ctr.z > C.GEL_Z1 - 0.006:
                continue
            d_impact = math.hypot(ctr.y, ctr.z)
            if d_impact < 0.0172:
                ctrs_core.append(ctr.copy())
                _append_torus_ring(bm_core, ctr, tilt_y, surf_yaw, 28, 14, True, ly_core, len(ctrs_core) - 1)
            elif d_impact < 0.0242:
                ctrs_lip.append(ctr.copy())
                _append_torus_ring(bm_lip, ctr, tilt_y, surf_yaw, 26, 14, True, ly_lip, len(ctrs_lip) - 1)
            elif (-5 <= row <= 5) and (-3 <= col_i <= 3):
                ctrs_patch.append(ctr.copy())
                _append_torus_ring(bm_patch, ctr, tilt_y, surf_yaw, 26, 14, True, ly_patch, len(ctrs_patch) - 1)
            else:
                ctrs_shirt.append(ctr.copy())
                _append_torus_ring(bm_shirt, ctr, tilt_y, surf_yaw, 14, 8, False, ly_shirt, len(ctrs_shirt) - 1)

    shirt_obj = _finish_mesh("Hero_Chainmail_Shirt", bm_shirt, mats["mail_shirt"], col, mail_root)
    patch_obj = _finish_mesh("Hero_Chainmail_MacroPatch", bm_patch, mats["mail_shirt"], col, mail_root)
    core_obj = _finish_mesh("Hero_Chainmail_BreachCore", bm_core, mats["mail_shirt"], col, mail_root)
    lip_obj = _finish_mesh("Hero_Chainmail_BreachLip", bm_lip, mats["mail_shirt"], col, mail_root)
    SA.keyframe_visibility(core_obj, windows=[(1, 739)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(lip_obj, windows=[(1, 852)], total_frames=C.TOTAL_FRAMES)

    # Pure RIGID per-ring translation + hinge tilt (<=5.6mm bow) indexed by exact ring_id: ZERO rubber stretching!
    kfs = sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 4)) + [224, 228, 258, 330, 410, 420, 584, 695, 736, 740, 772, 853, 995, C.TOTAL_FRAMES]))
    for obj, ctrs in ((shirt_obj, ctrs_shirt), (patch_obj, ctrs_patch), (core_obj, ctrs_core), (lip_obj, ctrs_lip)):
        obj.shape_key_add(name="Basis")
        sk_b = obj.shape_key_add(name="BladeDent")
        sk_t = obj.shape_key_add(name="BulletTent")
        xforms = []
        for ctr in ctrs:
            d_c = math.hypot(ctr.y, ctr.z)
            shift_b = Vector((0.0085 * math.exp(-((d_c / 0.085) ** 2)), 0.0, 0.0))
            wt_in = math.exp(-((d_c / 0.032) ** 2))
            uy, uz = ((ctr.y / d_c, ctr.z / d_c) if d_c > 1e-5 else (0.0, 0.0))
            edge_w = C.smoothstep(0.008, 0.022, d_c)
            c_new = ctr + Vector((0.0056 * wt_in, 0.0014 * wt_in * edge_w * uy, 0.0014 * wt_in * edge_w * uz))
            rot_m = Matrix.Rotation(math.radians(14.0) * wt_in * edge_w, 3, Vector((0.0, -uz, uy))) if d_c > 1e-5 else Matrix.Identity(3)
            xforms.append((shift_b, ctr, c_new, rot_m))
        r_attr = obj.data.attributes["ring_id"].data
        for vi, v in enumerate(obj.data.vertices):
            shift_b, ctr, c_new, rot_m = xforms[r_attr[vi].value]
            sk_b.data[vi].co = v.co + shift_b
            sk_t.data[vi].co = c_new + (rot_m @ (v.co - ctr))

        for f in kfs:
            sk_b.value = C.mail_blade_dent(f)
            sk_b.keyframe_insert("value", frame=f)
            sk_t.value = C.bullet_tent_progress(f)
            sk_t.keyframe_insert("value", frame=f)
        SA.set_fcurve_interp(obj.data.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")

    return shirt_obj, patch_obj, core_obj


def _append_radial_fissure_fin(bm: Any, ang: float, length: float, max_h: float, seed: float) -> None:
    """Append one violently jagged double-sided star tear-plane blade radiating longitudinally from the wound channel."""
    n_x = 34
    ca, sa = math.cos(ang), math.sin(ang)
    ty, tz = -sa, ca  # Tangential half-thickness normal to the radial tear plane
    spine_l, spine_r, edge_v = [], [], []
    for ix in range(n_x):
        u = ix / (n_x - 1)
        x = u * length
        # Sharp multi-lobe ballistic tear envelope peaking behind entry and mid-track with crisp serrated teeth
        env = (max(0.0, math.sin(u * math.pi)) ** 0.55) * (0.45 + 0.55 * abs(math.sin(u * 2.8 * math.pi + seed)))
        serr = 0.72 + 0.36 * math.sin(u * 21.0 + seed * 2.1) + 0.22 * math.cos(u * 37.0 - seed)
        r_tip = max(0.0042, 0.0038 + max_h * env * max(0.25, serr))
        if ix == 0:
            r_tip = 0.0115  # Jagged star tear starting cleanly at front chainmail entry face
        elif ix == n_x - 1:
            r_tip = 0.0045
        wob = 0.0014 * math.sin(u * 15.0 + seed)
        half_t = 0.00075 * (1.0 - 0.55 * u)
        r_base = 0.0028
        spine_l.append(bm.verts.new((x, r_base * ca + half_t * ty, r_base * sa + half_t * tz)))
        spine_r.append(bm.verts.new((x, r_base * ca - half_t * ty, r_base * sa - half_t * tz)))
        edge_v.append(bm.verts.new((x, r_tip * ca + wob * ty, r_tip * sa + wob * tz)))
    for ix in range(n_x - 1):
        # Sharp flat-faceted fracture shards catch brilliant crystalline silver-white & amber Fresnel reflections!
        f1 = bm.faces.new((spine_l[ix], spine_l[ix + 1], edge_v[ix + 1], edge_v[ix]))
        f2 = bm.faces.new((spine_r[ix + 1], spine_r[ix], edge_v[ix], edge_v[ix + 1]))
        f1.smooth = False
        f2.smooth = False


def _build_gel_cavitation_mesh(col: Any, mats: dict[str, Any], gel_root: Any) -> Any:
    """Violently torn jagged 7-fin radial-fissure air cavity + 60 entrapped refractive micro-bubbles (ZERO smooth gourd!)."""
    bm_c = bmesh.new()
    length = 0.156
    # 1. Slim jagged faceted central wound bore starting cleanly at front gel entry face (x=0 -> 0.156m)
    n_len, n_rad = 42, 24
    c_rings: list[list[Any]] = []
    for ix in range(n_len):
        u = ix / (n_len - 1)
        x = u * length
        base_r = 0.0036 + 0.0044 * (max(0.0, math.sin(u * math.pi)) ** 0.65)
        if ix == 0:
            base_r = 0.0085  # Wide torn entry funnel directly behind front 3x3 chainmail breach hole
        elif ix == n_len - 1:
            base_r = 0.0042
        loop = []
        for ir in range(n_rad):
            ang = 2.0 * math.pi * ir / n_rad
            jag = 1.0 + 0.24 * math.sin(7.0 * ang + u * 18.0) + 0.14 * math.cos(13.0 * ang - u * 26.0)
            rr = base_r * jag
            loop.append(bm_c.verts.new((x, rr * math.cos(ang), rr * math.sin(ang))))
        c_rings.append(loop)
    for ix in range(n_len - 1):
        for ir in range(n_rad):
            irn = (ir + 1) % n_rad
            f = bm_c.faces.new((c_rings[ix][ir], c_rings[ix + 1][ir], c_rings[ix + 1][irn], c_rings[ix][irn]))
            f.smooth = True  # Smooth curved hollow Fresnel air-in-gel interface

    # 2. 7 violent star-shaped radial fissure blades radiating sharply from the wound track
    fin_specs = (
        (0.18, 0.025, 1.1), (0.94, 0.022, 2.4), (1.82, 0.027, 3.7), (2.71, 0.020, 4.9),
        (3.58, 0.026, 6.2), (4.52, 0.023, 7.5), (5.46, 0.021, 8.8),
    )
    for ang, mh, sd in fin_specs:
        _append_radial_fissure_fin(bm_c, ang, length, mh, sd)

    cav_obj = _finish_mesh("Hero_Gel_Cavitation_Tunnel", bm_c, mats["gel_cavity"], col, gel_root)
    cav_obj.location = (C.GEL_X0, 0.0, 0.0)
    SA.keyframe_visibility(cav_obj, windows=[(874, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for f in sorted(set(list(range(874, C.TOTAL_FRAMES + 1, 4)) + [874, 890, 960, 995, 1038, C.TOTAL_FRAMES])):
        p = C.gel_tunnel_progress(f)
        sx = max(0.01, (C.bullet_nose_x(f) - 0.006 - C.GEL_X0) / length)
        s_rad = max(0.12, 0.32 + 0.80 * math.sin(min(1.0, p * 1.12) * math.pi * 0.72))
        cav_obj.scale = (sx, s_rad, s_rad)
        cav_obj.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(cav_obj, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale",))

    # 3. 28 organic micro-bubbles (23 crisp pinpoints r=0.78..1.32mm + 5 hero beads r=1.65..2.25mm; dx/dz=0.73..0.77
    #    vertical pre-compensation counters the ~1.35x vertical-cylinder gel lensing so every bubble renders ROUND!)
    hero_bead_r = {4: 0.00170, 10: 0.00215, 16: 0.00190, 21: 0.00225, 25: 0.00165}
    for bi in range(28):
        if bi < 20:
            bu = bi / 19.0
            bx = C.lerp(C.GEL_X0 + 0.008, 0.118, bu ** 0.94)
            r_cav = 0.0036 + 0.0044 * (max(0.0, math.sin(max(0.10, bu) * math.pi)) ** 0.65)
            brad = r_cav * C.lerp(0.58, 1.24, ((bi * 5 + 2) % 7) / 6.0)
            bang = bi * 2.399963 + 0.45
        else:
            wu = (bi - 20) / 7.0
            bx = C.lerp(0.106, 0.126, wu)
            brad = C.lerp(0.0022, 0.0072, ((bi * 3 + 1) % 5) / 4.0)
            bang = bi * 2.399963 + 1.15
        br = hero_bead_r.get(bi, C.lerp(0.00078, 0.00132, ((bi * 5 + 3) % 7) / 6.0))
        ax = C.lerp(0.73, 0.77, ((bi * 3) % 5) / 4.0)
        bm_b = bmesh.new()
        bmesh.ops.create_uvsphere(bm_b, u_segments=24, v_segments=14, radius=br)
        for v_b in bm_b.verts:
            v_b.co.x *= ax
            v_b.co.y *= ax + 0.03
        for f_b in bm_b.faces:
            f_b.smooth = True
        b_obj = _finish_mesh(f"Hero_Gel_Bubble_{bi:02d}", bm_b, mats["gel_bubble"], col, gel_root)
        b_obj.location = (bx, brad * math.cos(bang) - 0.002, brad * math.sin(bang))
        f_app = next((f for f in range(878, 990) if C.bullet_nose_x(f) - 0.010 >= bx), 986)
        SA.keyframe_visibility(b_obj, windows=[(f_app, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        for f_s, sv in ((f_app, 0.25), (min(C.TOTAL_FRAMES, f_app + 4), 1.0)):
            b_obj.scale = (sv, sv, sv)
            b_obj.keyframe_insert("scale", frame=f_s)
        SA.set_fcurve_interp(b_obj, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale",))
    return cav_obj


def _build_ballistic_gel_torso(col: Any, mats: dict[str, Any], gel_root: Any) -> tuple[Any, Any]:
    """Single smooth continuous super-ellipse golden honey gel torso (ZERO corner bevel facets / vertical streaks!)."""
    bm = bmesh.new()
    n_u, n_z = 96, 26
    x_mid = 0.5 * (C.GEL_X0 + C.GEL_X1)
    rx0 = 0.5 * (C.GEL_X1 - C.GEL_X0)
    z_span = C.GEL_Z1 - C.GEL_Z0
    r_fil = 0.011  # Smooth analytical top/bottom fillet radius
    rings: list[list[Any]] = []
    for iz in range(n_z):
        vz = iz / (n_z - 1)
        z = C.lerp(C.GEL_Z0 + 0.001, C.GEL_Z1 - 0.001, vz)
        # Smooth top/bottom analytical fillet shrink so top & bottom edges round gently without sharp seams
        dz_bot = max(0.0, (C.GEL_Z0 + r_fil) - z) / r_fil
        dz_top = max(0.0, z - (C.GEL_Z1 - r_fil)) / r_fil
        fil_in = r_fil * (1.0 - math.sqrt(max(0.02, 1.0 - max(dz_bot, dz_top) ** 2)))
        top_t = C.smoothstep(0.84, 1.0, vz)
        w_mul = (0.89 + 0.11 * math.sin(vz * math.pi * 0.85)) * (1.0 - 0.05 * top_t)
        rx = max(0.02, rx0 - fil_in - 0.005 * top_t)
        ry = max(0.02, C.GEL_HALF_Y * w_mul - fil_in)
        loop = []
        for iu in range(n_u):
            ang = 2.0 * math.pi * iu / n_u
            ca, sa = math.cos(ang), math.sin(ang)
            # Continuous C2 super-ellipse (exponent 0.72) -> rounded rectangular gel block with ZERO hard vertical creases!
            sx = (max(1e-6, abs(ca)) ** 0.72) * (1.0 if ca >= 0.0 else -1.0)
            sy = (max(1e-6, abs(sa)) ** 0.72) * (1.0 if sa >= 0.0 else -1.0)
            y = ry * sy
            x = x_mid + rx * sx
            # Gently conform front chest arc to curve cleanly behind chainmail with +12mm clearance
            if sx < 0.0:
                chest_x = C.torso_surface_x(y) + C.GEL_X0 + fil_in * 0.6
                blend = min(1.0, abs(sx) ** 1.4)
                x = C.lerp(x, max(x, chest_x), blend)
            loop.append(bm.verts.new((x, y, z)))
        rings.append(loop)

    for iz in range(n_z - 1):
        r0, r1 = rings[iz], rings[iz + 1]
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            f = bm.faces.new((r0[iu], r0[iun], r1[iun], r1[iu]))
            f.smooth = True
    # Smooth closed top & bottom caps via center pole vertices
    vb = bm.verts.new((x_mid, 0.0, C.GEL_Z0))
    vt = bm.verts.new((x_mid, 0.0, C.GEL_Z1))
    for iu in range(n_u):
        iun = (iu + 1) % n_u
        bm.faces.new((rings[0][iun], rings[0][iu], vb)).smooth = True
        bm.faces.new((rings[-1][iu], rings[-1][iun], vt)).smooth = True

    gel_obj = _finish_mesh("Hero_Ballistic_Gel_Torso", bm, mats["ballistic_gel"], col, gel_root)
    return gel_obj, _build_gel_cavitation_mesh(col, mats, gel_root)


def build_hero_chainmail_and_gel(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble European 4-in-1 chainmail shirt, 3x3 breach core, snapping C-rings & golden honey gel with dark cavity."""
    shirt, patch, breach_core = _build_chainmail_shirt(col, mats, local_roots["mail"])
    hero_rings, hero_rivets = HCB.build_splitting_hero_rings(col, mats, local_roots["mail"])
    gel_obj, cav_obj = _build_ballistic_gel_torso(col, mats, local_roots["gel"])
    return {
        "shirt": shirt, "macro_patch": patch, "breach_core": breach_core,
        "hero_rings": hero_rings, "hero_rivets": hero_rivets,
        "gel_torso": gel_obj, "gel_cavity": cav_obj,
    }
