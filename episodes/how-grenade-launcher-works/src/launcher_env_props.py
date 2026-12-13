"""launcher_env_props.py — High-Detail Plump Stitched Burlap Sandbags, Ruptured Shreds & 5m Crushed Plywood Target (<= 240 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import grenade_contract as C
import studio_animation as SA


def _mesh_obj(col: Any, name: str, bm: Any, mat: Any = None, parent: Any = None, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _plump_sandbag_bm(length: float = 0.56, width: float = 0.34, height: float = 0.16, seed: int = 1) -> Any:
    """High-res UV-mapped plump military burlap sandbag with cinched tied neck, flared ear & stitched end seam."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    nu, nv = 22, 16
    ph = float(seed) * 1.73
    rings = []
    for iu in range(nu + 1):
        u = iu / float(nu)  # 0=cinched ear end, 1=stitched seam end
        x = (u - 0.5) * length
        if u < 0.10:
            # Flared cloth ear beyond tied choke
            t_ear = 1.0 - u / 0.10
            rw, rh = width * (0.14 + 0.16 * t_ear), height * (0.18 + 0.16 * t_ear)
        elif u < 0.17:
            # Cinched neck rope choke
            t_c = (u - 0.10) / 0.07
            rw = C.lerp(width * 0.13, width * 0.44, t_c * t_c)
            rh = C.lerp(height * 0.17, height * 0.46, t_c * t_c)
        elif u > 0.90:
            # Flat double-stitched end flange
            t_s = (u - 0.90) / 0.10
            rw = width * C.lerp(0.49, 0.47, t_s)
            rh = height * C.lerp(0.36, 0.075, t_s)
        else:
            # Plump bulging sand-filled pillow body with natural mid-sag
            t_b = (u - 0.17) / 0.73
            bulge = pow(max(0.0, math.sin(math.pi * C.clamp(t_b, 0.0, 1.0))), 0.36)
            rw = width * (0.44 + 0.10 * bulge)
            rh = height * (0.44 + 0.12 * bulge) * (1.0 - 0.07 * math.sin(math.pi * t_b) ** 2.0)

        ring = []
        for iv in range(nv):
            v = iv / float(nv)
            ang = 2.0 * math.pi * v
            ca, sa = math.cos(ang), math.sin(ang)
            # Organic fabric crease folds & gravity-flattened bottom contact
            crease = 1.0 + 0.045 * math.sin(3.0 * ang + u * 9.0 + ph) + 0.025 * math.cos(5.0 * ang - u * 13.0 + ph)
            if u < 0.22:
                crease += 0.09 * math.sin(6.0 * ang + ph) * (1.0 - u / 0.22)
            py = rw * ca * crease
            pz = rh * sa * crease
            if sa < 0.0:
                pz *= 0.76  # Weight settles flat onto lower sandbags
            pz += height * 0.46
            ring.append(bm.verts.new((x, py, pz)))
        rings.append((u, ring))

    for iu in range(nu):
        u0, r0 = rings[iu]
        u1, r1 = rings[iu + 1]
        for iv in range(nv):
            niv = (iv + 1) % nv
            f = bm.faces.new((r0[iv], r1[iv], r1[niv], r0[niv]))
            v0, v1 = iv / float(nv), (iv + 1) / float(nv)
            for lp, uv_xy in zip(f.loops, ((u0 * 2.2, v0 * 1.4), (u1 * 2.2, v0 * 1.4), (u1 * 2.2, v1 * 1.4), (u0 * 2.2, v1 * 1.4))):
                lp[uv].uv = uv_xy
    # Close ear & stitched ends cleanly
    c0 = bm.verts.new((-0.5 * length - 0.005, 0.0, height * 0.46))
    c1 = bm.verts.new((0.5 * length + 0.006, 0.0, height * 0.46))
    for iv in range(nv):
        niv = (iv + 1) % nv
        f0 = bm.faces.new((c0, rings[0][1][niv], rings[0][1][iv]))
        f1 = bm.faces.new((c1, rings[-1][1][iv], rings[-1][1][niv]))
        for lp in f0.loops:
            lp[uv].uv = (0.05, 0.5)
        for lp in f1.loops:
            lp[uv].uv = (2.15, 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _burlap_shred_bm(seed: int) -> Any:
    """Torn, curled jagged burlap fabric strip flung from ruptured sandbags."""
    rng, bm = random.Random(seed), bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    ln, wd = rng.uniform(0.16, 0.34), rng.uniform(0.06, 0.14)
    nx, ny = 8, 4
    grid = []
    for ix in range(nx + 1):
        u = ix / float(nx)
        row = []
        curl = 0.045 * math.sin(u * 4.5 + seed)
        taper = 1.0 - 0.55 * abs(u - 0.35)
        for iy in range(ny + 1):
            v = iy / float(ny)
            jag = rng.uniform(-0.012, 0.012) if (ix in (0, nx) or iy in (0, ny)) else 0.0
            row.append(bm.verts.new(((u - 0.5) * ln + jag, (v - 0.5) * wd * taper, curl + 0.018 * math.cos(v * 5.0 + u * 6.0 + seed))))
        grid.append((u, row))
    for ix in range(nx):
        u0, r0 = grid[ix]
        u1, r1 = grid[ix + 1]
        for iy in range(ny):
            f = bm.faces.new((r0[iy], r1[iy], r1[iy + 1], r0[iy + 1]))
            v0, v1 = iy / float(ny), (iy + 1) / float(ny)
            for lp, uv_xy in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv].uv = uv_xy
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def build_sandbag_berm_22m(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build interlocking plump stitched burlap sandbags at 22m + ruptured shreds on detonation (ZERO floating slabs)."""
    bx, f_det, f_end = C.SANDBAG_22M_POS[0], C.EV["distant_sandbag_puff"], C.EV["close_range_dud_cut"] - 1
    burlap_mat = mats.get("sandbag_burlap")
    rng = random.Random(2204)
    bag_objs: list[Any] = []
    # Base wall: 5 staggered interlocking rows of individual plump bags + N/S flank stacks
    # (Y runs across camera view; X is depth downrange; camera sits at (18.1, -6.5) looking +X/+Y)
    bag_idx = 0
    for row in range(5):
        n_bags = 6 if row < 3 else (5 if row == 3 else 4)
        z_row = row * 0.148 - 0.01
        y_span = (n_bags - 1) * 0.52
        for k in range(n_bags):
            y_pos = -0.5 * y_span + k * 0.52 + (0.14 if row % 2 else -0.10) + rng.uniform(-0.02, 0.02)
            x_pos = bx + 0.15 + row * 0.04 + rng.uniform(-0.03, 0.03)
            yaw = 90.0 + rng.uniform(-5.5, 5.5)
            bm = _plump_sandbag_bm(rng.uniform(0.54, 0.60), rng.uniform(0.32, 0.37), rng.uniform(0.15, 0.175), seed=100 + bag_idx)
            obj = _mesh_obj(col, f"Env_Berm_Bag_{bag_idx:02d}", bm, burlap_mat, smooth=True)
            p0 = Vector((x_pos, y_pos, z_row))
            r0 = Euler((math.radians(rng.uniform(-2.0, 2.0)), math.radians(rng.uniform(-2.0, 2.0)), math.radians(yaw)), "XYZ")
            obj.location, obj.rotation_euler = p0, r0
            # Center & upper bags blast outward individually (avoid blocking fireball center; keep right stack intact!)
            is_flung = (row >= 2 and abs(y_pos) < 1.05) or (row >= 3 and y_pos < 0.75)
            if is_flung:
                side_sign = -1.0 if y_pos < 0.0 else 1.0
                dx = rng.uniform(-1.35, -0.35) if side_sign < 0 else rng.uniform(0.55, 1.85)
                dy = side_sign * rng.uniform(1.15, 2.45) + rng.uniform(-0.25, 0.25)
                dz = rng.uniform(0.85, 2.65) + row * 0.25
                erot = Euler((math.radians(rng.uniform(-95, 95)), math.radians(rng.uniform(-85, 85)), math.radians(yaw + rng.uniform(-110, 110))), "XYZ")
                for fk, lk, rk in ((1, p0, r0), (f_det - 1, p0, r0), (f_end, p0 + Vector((dx, dy, dz)), erot)):
                    obj.location, obj.rotation_euler = lk, rk
                    obj.keyframe_insert("location", frame=fk)
                    obj.keyframe_insert("rotation_euler", frame=fk)
            elif row >= 1 and abs(y_pos) < 1.35:
                # Subtle blast heave on surviving foreground/flank bags
                shift = Vector((rng.uniform(-0.08, 0.14), (1.0 if y_pos >= 0 else -1.0) * rng.uniform(0.05, 0.16), rng.uniform(0.01, 0.05)))
                r1 = Euler((r0.x + math.radians(rng.uniform(-8, 8)), r0.y + math.radians(rng.uniform(-8, 8)), r0.z), "XYZ")
                for fk, lk, rk in ((1, p0, r0), (f_det - 1, p0, r0), (f_end, p0 + shift, r1)):
                    obj.location, obj.rotation_euler = lk, rk
                    obj.keyframe_insert("location", frame=fk)
                    obj.keyframe_insert("rotation_euler", frame=fk)
            bag_objs.append(obj)
            bag_idx += 1

    # Add foreground-right intact stacked wing bags clearly visible in frame_1482 showing coarse woven burlap
    for rw in range(3):
        for kw in range(3 - rw // 2):
            bm = _plump_sandbag_bm(0.58, 0.35, 0.165, seed=300 + bag_idx)
            obj = _mesh_obj(col, f"Env_Berm_WingR_{bag_idx:02d}", bm, burlap_mat, smooth=True)
            obj.location = Vector((bx + 0.55 + kw * 0.42 + rw * 0.08, -1.65 - kw * 0.24, rw * 0.150 - 0.01))
            obj.rotation_euler = Euler((0.0, 0.0, math.radians(52.0 + rng.uniform(-6.0, 6.0))), "XYZ")
            bag_objs.append(obj)
            bag_idx += 1

    # 12 Ruptured torn burlap shreds flying outward from breached bags
    det_o = Vector((bx + 0.05, 0.0, 0.78))
    for i in range(12):
        sh = _mesh_obj(col, f"Env_Berm_BurlapShred_{i:02d}", _burlap_shred_bm(700 + i), burlap_mat, smooth=True)
        SA.keyframe_visibility(sh, ((f_det, f_end),), total_frames=C.TOTAL_FRAMES)
        az = rng.uniform(-math.pi, math.pi)
        el = rng.uniform(0.28, 1.18)
        d0 = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el) * 0.75, math.sin(el)))
        spd = rng.uniform(6.5, 11.5)
        sp_v = Vector((rng.uniform(-12, 12), rng.uniform(-12, 12), rng.uniform(-12, 12)))
        for fk in (f_det, (f_det + f_end) // 2, f_end):
            dt = (fk - f_det) / float(C.FPS)
            sh.location = det_o + d0 * 0.55 + d0 * spd * dt + Vector((0.0, 0.0, -4.9 * dt * dt))
            sh.rotation_euler = Euler((sp_v.x * dt, sp_v.y * dt, sp_v.z * dt), "XYZ")
            sh.keyframe_insert("location", frame=fk)
            sh.keyframe_insert("rotation_euler", frame=fk)
        bag_objs.append(sh)
    return bag_objs


def build_plywood_5m_barrier(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any]:
    """5m close-range plywood dud-test barrier: distressed stenciled rings & crushed splintered impact crater (ZERO hole)."""
    root = bpy.data.objects.new("Env_Plywood_5m_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.18
    root.location = Vector((C.PLYWOOD_5M_POS[0], C.PLYWOOD_5M_POS[1], C.RANGE_GROUND_Z))
    col.objects.link(root)
    bm_b = bmesh.new()
    for sy in (-0.48, 0.48):
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((0.0, sy, 0.035)) @ Matrix.Diagonal((0.68, 0.09, 0.07, 1.0)))
    bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.055)) @ Matrix.Diagonal((0.09, 1.06, 0.06, 1.0)))
    bmesh.ops.bevel(bm_b, geom=list(bm_b.edges), offset=0.004, segments=2, affect="EDGES")
    _mesh_obj(col, "Env_Plywood_5m_Base", bm_b, mats.get("wood_post"), parent=root, smooth=False)

    pivot = bpy.data.objects.new("Env_Plywood_5m_Board", None)
    pivot.empty_display_type, pivot.empty_display_size = "PLAIN_AXES", 0.15
    pivot.location, pivot.parent = Vector((0.0, 0.0, 0.06)), root
    col.objects.link(pivot)
    bm_p = bmesh.new()
    for sy in (-0.48, 0.48):
        bmesh.ops.create_cube(bm_p, size=1.0, matrix=Matrix.Translation((0.04, sy, 0.85)) @ Matrix.Diagonal((0.075, 0.075, 1.70, 1.0)))
    bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=0.003, segments=2, affect="EDGES")
    _mesh_obj(col, "Env_Plywood_5m_Posts", bm_p, mats.get("wood_post"), parent=pivot, smooth=False)

    # Plywood sheet with real 12.5mm recessed circular impact pocket at (Y=0, Z=1.26) (covered pre-BONK by IntactPatch)
    bm_s, zc, xf, xb_s, xp = bmesh.new(), 1.26, -0.0095, 0.0095, 0.0030
    corners_ang = (math.atan2(0.50, 0.53), math.atan2(0.50, -0.53), math.atan2(-0.58, -0.53) + 2.0 * math.pi, math.atan2(-0.58, 0.53) + 2.0 * math.pi)
    angs = sorted(set(list(corners_ang) + [2.0 * math.pi * k / 32.0 for k in range(32)]))
    n_a = len(angs)
    o_f, o_b, i_f, i_p = [], [], [], []
    for a in angs:
        dy, dz = math.cos(a), math.sin(a)
        ty = (0.53 / dy) if dy > 1e-6 else (-0.53 / dy if dy < -1e-6 else 1e9)
        tz = (0.50 / dz) if dz > 1e-6 else (-0.58 / dz if dz < -1e-6 else 1e9)
        tr = min(ty, tz)
        yo, zo = tr * dy, zc + tr * dz
        yi, zi = 0.036 * dy, zc + 0.036 * dz
        o_f.append(bm_s.verts.new((xf, yo, zo))); o_b.append(bm_s.verts.new((xb_s, yo, zo)))
        i_f.append(bm_s.verts.new((xf, yi, zi))); i_p.append(bm_s.verts.new((xp, yi, zi)))
    v_bc, v_pc = bm_s.verts.new((xb_s, 0.0, zc)), bm_s.verts.new((xp, 0.0, zc))
    for k in range(n_a):
        nk = (k + 1) % n_a
        bm_s.faces.new((i_f[k], o_f[k], o_f[nk], i_f[nk]))
        bm_s.faces.new((o_f[k], o_b[k], o_b[nk], o_f[nk]))
        bm_s.faces.new((o_b[nk], o_b[k], v_bc))
        bm_s.faces.new((i_f[nk], i_p[nk], i_p[k], i_f[k]))
        bm_s.faces.new((i_p[nk], i_p[k], v_pc))
    bmesh.ops.recalc_face_normals(bm_s, faces=list(bm_s.faces))
    _mesh_obj(col, "Env_Plywood_5m_Sheet", bm_s, mats.get("plywood_target"), parent=pivot, smooth=False)

    # Flush intact patch covering recessed pocket prior to BONK impact (f=1495..1532)
    bm_ip = bmesh.new()
    vc_ip = bm_ip.verts.new((xf - 0.00005, 0.0, zc))
    r_ip = [bm_ip.verts.new((xf - 0.00005, 0.0372 * math.cos(2 * math.pi * k / 32), zc + 0.0372 * math.sin(2 * math.pi * k / 32))) for k in range(32)]
    for k in range(32):
        bm_ip.faces.new((vc_ip, r_ip[(k + 1) % 32], r_ip[k]))
    bmesh.ops.recalc_face_normals(bm_ip, faces=list(bm_ip.faces))
    _mesh_obj(col, "Env_Plywood_5m_IntactPatch", bm_ip, mats.get("plywood_target"), parent=pivot, smooth=False)

    # Distressed open-center stenciled target rings (NO solid black center dot that mimics a pass-through hole!)
    bm_r, xb = bmesh.new(), -0.00968
    for rad_o, rad_i in ((0.30, 0.262), (0.175, 0.142), (0.082, 0.060)):
        for k in range(40):
            a0, a1 = 2.0 * math.pi * k / 40, 2.0 * math.pi * (k + 1) / 40
            bm_r.faces.new([bm_r.verts.new(p) for p in (
                (xb, rad_i * math.cos(a0), zc + rad_i * math.sin(a0)), (xb, rad_i * math.cos(a1), zc + rad_i * math.sin(a1)),
                (xb, rad_o * math.cos(a1), zc + rad_o * math.sin(a1)), (xb, rad_o * math.cos(a0), zc + rad_o * math.sin(a0)),
            )])
    bull = _mesh_obj(col, "Env_Plywood_5m_Bullseye", bm_r, mats.get("plywood_bullseye"), parent=pivot, smooth=False)
    bull.visible_shadow = False

    # Deep concave 11.5mm recessed crushed wood crater + raised torn lip (-15.8mm) + 18 outward-curled splinter flaps
    bm_d, nseg = bmesh.new(), 32
    vc = bm_d.verts.new((0.0018, 0.0, zc))
    r_in = [bm_d.verts.new((-0.0004 + 0.0010 * math.sin(k * 3.7), (0.0135 + 0.0016 * math.cos(k * 2.3)) * math.cos(2 * math.pi * k / nseg), zc + (0.0135 + 0.0016 * math.cos(k * 2.3)) * math.sin(2 * math.pi * k / nseg))) for k in range(nseg)]
    r_mid = [bm_d.verts.new((-0.0068 - 0.0014 * math.sin(k * 3.1), (0.0235 + 0.0024 * math.sin(k * 2.5)) * math.cos(2 * math.pi * k / nseg), zc + (0.0235 + 0.0024 * math.sin(k * 2.5)) * math.sin(2 * math.pi * k / nseg))) for k in range(nseg)]
    r_lip = [bm_d.verts.new((-0.0156 - 0.0022 * abs(math.sin(k * 2.9)), (0.0335 + 0.0040 * math.cos(k * 2.7)) * math.cos(2 * math.pi * k / nseg), zc + (0.0335 + 0.0040 * math.cos(k * 2.7)) * math.sin(2 * math.pi * k / nseg))) for k in range(nseg)]
    r_out = [bm_d.verts.new((-0.0098, (0.048 + 0.0055 * math.sin(k * 3.3 + 0.5)) * math.cos(2 * math.pi * k / nseg), zc + (0.048 + 0.0055 * math.sin(k * 3.3 + 0.5)) * math.sin(2 * math.pi * k / nseg))) for k in range(nseg)]
    for k in range(nseg):
        nk = (k + 1) % nseg
        bm_d.faces.new((vc, r_in[nk], r_in[k])).material_index = 0
        bm_d.faces.new((r_in[k], r_in[nk], r_mid[nk], r_mid[k])).material_index = 0
        bm_d.faces.new((r_mid[k], r_mid[nk], r_lip[nk], r_lip[k])).material_index = 0
        bm_d.faces.new((r_lip[k], r_lip[nk], r_out[nk], r_out[k])).material_index = 1
    # 18 crisp outward-curled 3D layered wood-veneer splinter rim flaps radiating off the crushed crater rim
    for idx_f in range(18):
        deg = idx_f * (360.0 / 18.0) + (6.5 if idx_f % 2 else -4.5)
        ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        r_b, r_m, r_t = 0.028 + 0.003 * (idx_f % 3), 0.044 + 0.007 * (idx_f % 2), 0.062 + 0.022 * ((idx_f * 7) % 5) / 4.0
        hw = 0.0042 + 0.0018 * (idx_f % 2)
        xm, xt = -0.0175 - 0.0028 * (idx_f % 3), -0.0245 - 0.0065 * ((idx_f * 3) % 4) / 3.0
        v0 = bm_d.verts.new((-0.0112, r_b * ca - hw * sa, zc + r_b * sa + hw * ca))
        v1 = bm_d.verts.new((-0.0112, r_b * ca + hw * sa, zc + r_b * sa - hw * ca))
        vm0 = bm_d.verts.new((xm, r_m * ca - 0.62 * hw * sa, zc + r_m * sa + 0.62 * hw * ca))
        vm1 = bm_d.verts.new((xm, r_m * ca + 0.62 * hw * sa, zc + r_m * sa - 0.62 * hw * ca))
        vt = bm_d.verts.new((xt, r_t * ca, zc + r_t * sa))
        bm_d.faces.new((v0, vm0, vm1, v1)).material_index = 1
        bm_d.faces.new((vm0, vt, vm1)).material_index = 1
    bmesh.ops.recalc_face_normals(bm_d, faces=list(bm_d.faces))
    dent = _mesh_obj(col, "Env_Plywood_5m_BonkDent", bm_d, [mats.get("plywood_dent"), mats.get("plywood_splinter")], parent=pivot, smooth=False)
    return root, pivot, dent
