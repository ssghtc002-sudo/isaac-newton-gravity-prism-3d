"""hero_ballistic_damage.py — Oxidized-Lead/Curled-Copper 9mm Bullet, Open Jagged Cavities, Bent Exit Petals & Clamped Sparks (<= 340 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_phone_layers as PL  # noqa: E402
import iphones_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def build_fmj_splitting_bullet(col: Any, mats: dict[str, Any], b_root: Any) -> dict[str, Any]:
    """2-part 9x19mm FMJ: crimped copper rim framing recessed oxidized metallic lead base -> flattened gnarled lead + curled split petals."""
    L, R = C.BULLET_LEN, C.BULLET_RADIUS

    # 1. Inner Oxidized Metallic Lead Core (recessed at -0.945*L inside crimped copper base; flattens & gnarls progressively!)
    bm_l = bmesh.new()
    n_seg = 36
    lead_prof = (
        (-L * 0.945, 0.0005), (-L * 0.945, R * 0.64), (-L * 0.91, R * 0.84), (-L * 0.50, R * 0.86),
        (-L * 0.28, R * 0.78), (-L * 0.14, R * 0.54), (-L * 0.05, R * 0.24), (-L * 0.025, 0.0005),
    )
    l_rings = [
        [bm_l.verts.new((xv, math.cos(2.0 * math.pi * s / n_seg) * rad, math.sin(2.0 * math.pi * s / n_seg) * rad)) for s in range(n_seg)]
        for xv, rad in lead_prof
    ]
    for i in range(len(l_rings) - 1):
        r0, r1 = l_rings[i], l_rings[i + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm_l.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.smooth = (i > 0)
    lead_obj = PL.finish_mesh("Hero_9mm_LeadCore", bm_l, [mats["bullet_lead"]], col, b_root)
    lead_obj.shape_key_add(name="Basis", from_mix=False)
    sk_lead = lead_obj.shape_key_add(name="Mushroom", from_mix=False)
    for i, v in enumerate(lead_obj.data.vertices):
        u = C.clamp((v.co.x + L * 0.945) / max(1e-6, L * 0.92), 0.0, 1.0)
        ang = math.atan2(v.co.z, v.co.y)
        # Flattened, craggy hammered lead nose (NEVER a smooth protruding white egg!)
        gnarl = 1.0 + 0.22 * math.sin(5.0 * ang + 0.7) + 0.15 * math.cos(7.0 * ang - 0.4) + 0.10 * math.sin(11.0 * ang)
        rad_m = C.lerp(1.00, 1.56 * gnarl, C.smoothstep(0.28, 0.92, u))
        # Pancaked flat-crushed front impact face with irregular crater ripples
        pancake = -0.0065 * (C.smoothstep(0.55, 1.0, u) ** 1.4) + 0.0014 * math.sin(6.0 * ang + u * 5.0) * u
        x_m = -L * 0.58 * (1.0 - u) + pancake
        sk_lead.data[i].co = Vector((x_m, v.co.y * rad_m, v.co.z * rad_m))

    # 2. Outer 6-Petal Splitting Copper Jacket (crimped rear base to -L*1.00 -> jagged curled-back peeled petals!)
    bm_c = bmesh.new()
    n_petals, sub_a = 6, 6
    j_prof = (
        (-L * 0.96, R * 0.63), (-L * 1.00, R * 0.78), (-L * 0.96, R * 0.97), (-L * 0.72, R),
        (-L * 0.48, R * 0.98), (-L * 0.30, R * 0.88), (-L * 0.16, R * 0.66), (-L * 0.06, R * 0.36), (0.0, 0.0005),
    )
    thick = 0.0015
    vert_meta: list[tuple[int, float, float, int]] = []
    for p in range(n_petals):
        a0 = 2.0 * math.pi * p / n_petals
        a1 = 2.0 * math.pi * (p + 1) / n_petals
        out_grid, in_grid = [], []
        for xv, rad in j_prof:
            u = C.clamp((xv + L) / max(1e-6, L), 0.0, 1.0)
            row_o, row_i = [], []
            for s in range(sub_a + 1):
                ang = C.lerp(a0 + 0.006, a1 - 0.006, s / float(sub_a))
                ro = max(0.0004, rad)
                ri = max(0.0003, rad - thick * (1.0 - 0.55 * u))
                row_o.append(bm_c.verts.new((xv, math.cos(ang) * ro, math.sin(ang) * ro)))
                row_i.append(bm_c.verts.new((xv, math.cos(ang) * ri, math.sin(ang) * ri)))
                vert_meta.extend([(p, u, ang, s), (p, u, ang, s)])
            out_grid.append(row_o)
            in_grid.append(row_i)
        for ri in range(len(j_prof) - 1):
            for s in range(sub_a):
                fo = bm_c.faces.new((out_grid[ri][s], out_grid[ri][s + 1], out_grid[ri + 1][s + 1], out_grid[ri + 1][s]))
                fi = bm_c.faces.new((in_grid[ri][s + 1], in_grid[ri][s], in_grid[ri + 1][s], in_grid[ri + 1][s + 1]))
                fo.smooth = fi.smooth = True
            bm_c.faces.new((out_grid[ri][0], out_grid[ri + 1][0], in_grid[ri + 1][0], in_grid[ri][0]))
            bm_c.faces.new((out_grid[ri][sub_a], in_grid[ri][sub_a], in_grid[ri + 1][sub_a], out_grid[ri + 1][sub_a]))

    jacket_obj = PL.finish_mesh("Hero_9mm_CopperJacket", bm_c, [mats["bullet_copper"]], col, b_root)
    jacket_obj.shape_key_add(name="Basis", from_mix=False)
    sk_jack = jacket_obj.shape_key_add(name="Mushroom", from_mix=False)
    rng_p = random.Random(9019)
    p_curl = [rng_p.uniform(0.95, 1.48) for _ in range(n_petals)]
    p_twist = [rng_p.uniform(-0.22, 0.22) for _ in range(n_petals)]
    for i, v in enumerate(jacket_obj.data.vertices):
        p, u, ang, s = vert_meta[i]
        peel = C.smoothstep(0.30, 0.98, u)
        # Jagged torn copper petal taper & sharp curl-back revealing the dark gnarled oxidized lead core!
        jag = 1.0 + 0.16 * math.sin(s * 1.9 + p * 2.3) * peel
        ang_j = ang + p_twist[p] * (peel ** 1.4)
        base_r = math.hypot(v.co.y, v.co.z)
        peel_rad = base_r + R * 1.42 * (peel ** 1.05) * p_curl[p] * jag
        x_base = -L * 0.60 * (1.0 - u)
        x_peel = x_base - L * 0.62 * (peel ** 1.65) * p_curl[p]
        sk_jack.data[i].co = Vector((x_peel, math.cos(ang_j) * peel_rad, math.sin(ang_j) * peel_rad))

    frames = sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 4)) + list(range(1, 36)) + list(range(740, 840)) + [C.TOTAL_FRAMES]))
    for fr in frames:
        bx, _rs, _ls, spin = C.bullet_pose(float(fr))
        mf = C.mushroom_factor(float(fr))
        b_root.location = Vector((bx, 0.0, 0.0))
        b_root.rotation_euler = Euler((spin, 0.0, 0.0), "XYZ")
        b_root.keyframe_insert("location", frame=fr)
        b_root.keyframe_insert("rotation_euler", frame=fr)
        sk_lead.value = mf
        sk_jack.value = mf
        sk_lead.keyframe_insert("value", frame=fr)
        sk_jack.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(b_root, "BEZIER")
    SA.set_fcurve_interp(lead_obj.data.shape_keys, "BEZIER")
    SA.set_fcurve_interp(jacket_obj.data.shape_keys, "BEZIER")
    return {"bullet": jacket_obj, "lead": lead_obj, "mushroom_sk": sk_jack}


def _add_bent_exit_petal(
    bm: bmesh.types.BMesh, root: Vector, radial_dir: Vector, flare_deg: float,
    length: float, width: float, thick: float, mat_idx: int, x_sign: float = 1.0,
) -> None:
    """Build a broad 2-segment curved triangular metallic exit petal oriented tangent to the bore (NO thin edge-on whiskers!)."""
    r_hat = radial_dir.normalized()
    x_hat = Vector((x_sign, 0.0, 0.0))
    tan_hat = x_hat.cross(r_hat).normalized()
    a1 = math.radians(flare_deg * 0.45)
    a2 = math.radians(flare_deg)
    d1 = (x_hat * math.cos(a1) + r_hat * math.sin(a1)).normalized()
    d2 = (x_hat * math.cos(a2) + r_hat * math.sin(a2)).normalized()
    mid = root + d1 * (0.48 * length)
    tip = mid + d2 * (0.56 * length)
    n1 = d1.cross(tan_hat).normalized() * (0.5 * thick)
    n2 = d2.cross(tan_hat).normalized() * (0.35 * thick)
    w0, w1 = 0.5 * width, 0.34 * width
    f_pts = (root - tan_hat * w0 + n1, root + tan_hat * w0 + n1, mid + tan_hat * w1 + n2, tip + n2 * 0.5, mid - tan_hat * w1 + n2)
    b_pts = (root - tan_hat * w0 - n1, root + tan_hat * w0 - n1, mid + tan_hat * w1 - n2, tip - n2 * 0.5, mid - tan_hat * w1 - n2)
    vf = [bm.verts.new(p) for p in f_pts]
    vb = [bm.verts.new(p) for p in b_pts]
    f0, f1 = bm.faces.new(vf), bm.faces.new(list(reversed(vb)))
    f0.material_index = f1.material_index = mat_idx
    f0.smooth = f1.smooth = False
    for k in range(len(f_pts)):
        kn = (k + 1) % len(f_pts)
        fs = bm.faces.new((vf[k], vf[kn], vb[kn], vb[k]))
        fs.material_index = mat_idx


def build_cutaway_perforation_tunnels(col: Any, mats: dict[str, Any], parent: Any) -> list[bpy.types.Object]:
    """Open jagged hollow ballistic cavities (NO solid corrugated plugs!) + separately timed flared metallic exit petals."""
    objs: list[bpy.types.Object] = []
    f_open, f_end = C.EV["cutaway_open"], C.CUTAWAY_END_FRAME
    yc = PL.Y_CUT
    f_entries = (24, 213, 367, 577, 733)

    for idx in range(5):
        rng = random.Random(5200 + idx * 131)
        f_entry = max(f_open, f_entries[idx])
        if f_entry > f_end:
            continue
        px = C.PHONE_XS[idx]
        x_end = 0.0150 if idx <= 3 else 0.0055

        # 1. OPEN HOLLOW JAGGED BALLISTIC CAVITY (deeply recessed curved charred trough at Y=+0.044, torn rims & foil!)
        bm = bmesh.new()
        n_steps, n_arc = 8, 9
        bore_rings = []
        for k in range(n_steps + 1):
            xv = C.lerp(-0.0148, x_end, k / float(n_steps))
            ring = []
            for a_i in range(n_arc):
                ang = C.lerp(-0.5 * math.pi, 0.5 * math.pi, a_i / float(n_arc - 1))
                jag_r = PL.HOLE_HALF_Z + rng.uniform(-0.0022, 0.0030)
                # Deep hollow concave trough receding to Y = +0.046 (ZERO flat opaque plug near Y_CUT!)
                yv = yc + 0.002 + 0.044 * (max(0.0, math.cos(ang)) ** 0.72)
                zv = jag_r * math.sin(ang)
                ring.append(bm.verts.new((xv, yv, zv)))
            bore_rings.append(ring)
        for k in range(n_steps):
            for a_i in range(n_arc - 1):
                f = bm.faces.new((bore_rings[k][a_i], bore_rings[k + 1][a_i], bore_rings[k + 1][a_i + 1], bore_rings[k][a_i + 1]))
                f.material_index, f.smooth = 0, False

        # Torn aluminum, copper PCB & shredded dark battery foil fragments projecting irregularly into the hollow cavity
        for s_k in range(10):
            sz_sign = 1.0 if s_k % 2 == 0 else -1.0
            sx0 = rng.uniform(-0.011, min(0.007, x_end - 0.002))
            sy0 = yc + rng.uniform(0.001, 0.018)
            sz0 = sz_sign * (PL.HOLE_HALF_Z - rng.uniform(0.0005, 0.0030))
            rdir = Vector((0.0, rng.uniform(-0.35, 0.25), -sz_sign)).normalized()
            mat_i = 2 if s_k < 3 else (1 if s_k < 6 else 3)
            _add_bent_exit_petal(bm, Vector((sx0, sy0, sz0)), rdir, rng.uniform(22.0, 58.0), rng.uniform(0.005, 0.011), rng.uniform(0.0032, 0.0068), 0.0008, mat_i)

        t_obj = PL.finish_mesh(
            f"Hero_Phone{idx + 1}_Cut_PerfCavity", bm,
            [mats["scorched_vent"], mats["alum_midframe"], mats["pcb_copper"], mats["battery_pouch"]], col, parent,
        )
        t_obj.location = Vector((px, 0.0, 0.0))
        SA.keyframe_visibility(t_obj, [(f_entry, f_end)], C.TOTAL_FRAMES)
        objs.append(t_obj)

        # 2. IRREGULAR BENT FLARED TRIANGULAR METALLIC EXIT PETALS — open STRICTLY when bullet breaches backplane!
        f_exit = max(f_open, C.phone_exit_frame(idx))
        if idx <= 3 and f_exit <= f_end:
            bm_p = bmesh.new()
            for p_k in range(7):
                ang = -0.46 * math.pi + (0.92 * math.pi) * (p_k / 6.0) + rng.uniform(-0.14, 0.14)
                rad0 = rng.uniform(0.010, 0.0145)
                root = Vector((0.0142, max(yc + 0.0015, rad0 * math.cos(ang)), rad0 * math.sin(ang)))
                rdir = Vector((0.0, max(0.10, math.cos(ang)), math.sin(ang))).normalized()
                _add_bent_exit_petal(
                    bm_p, root, rdir,
                    flare_deg=rng.uniform(16.0, 54.0),
                    length=rng.uniform(0.009, 0.018),
                    width=rng.uniform(0.0062, 0.0128),
                    thick=0.0014,
                    mat_idx=1 if p_k % 3 != 2 else 0,
                )
            p_obj = PL.finish_mesh(f"Hero_Phone{idx + 1}_Cut_ExitPetals", bm_p, [mats["scorched_vent"], mats["alum_midframe"]], col, parent)
            p_obj.location = Vector((px, 0.0, 0.0))
            SA.keyframe_visibility(p_obj, [(f_exit, f_end)], C.TOTAL_FRAMES)
            objs.append(p_obj)
    return objs


def build_interphone_debris_jets(col: Any, mats: dict[str, Any], parent: Any) -> list[bpy.types.Object]:
    """Clamped inter-phone angled incandescent spark streaks & micro-shavings (strictly f >= phone_exit, ZERO clipping ahead!)."""
    objs: list[bpy.types.Object] = []
    rng = random.Random(67213)
    # Trigger strictly AFTER backplane breach for Phones 1-4 (and backward spray at Phone 5 impact)
    burst_specs = (
        (0, C.EV["cutaway_open"] + 2, 24),
        (1, max(C.EV["cutaway_open"], C.phone_exit_frame(1)), 28),
        (2, C.phone_exit_frame(2), 34),
        (3, C.phone_exit_frame(3), 34),
        (4, C.EV["phone5_impact"] + 12, 36),
    )
    for b_i, (idx, f_base, life_max) in enumerate(burst_specs):
        is_back = (idx == 4)
        px_start = C.PHONE_XS[idx] + (-C.PHONE_HALF_T - 0.003 if is_back else C.PHONE_HALF_T + 0.002)
        x_min_gap = C.PHONE_XS[idx - 1] + C.PHONE_HALF_T + 0.004 if is_back else px_start
        x_max_gap = px_start if is_back else (C.PHONE_XS[idx + 1] - C.PHONE_HALF_T - 0.004)

        for k in range(14):
            is_spark = (k < 10)
            bm = bmesh.new()
            if is_spark:
                # Ultra-thin glowing spark streak (NOT thick flat horizontal paper darts!)
                bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.00046, radius2=0.00010, depth=rng.uniform(0.010, 0.020))
                mat_use = mats["bullet_spark"]
            else:
                sz = rng.uniform(0.0018, 0.0042)
                PL.add_box(bm, (0.0, 0.0, 0.0), (sz * 1.2, sz * 0.32, sz * 0.85), 0.00015, 1, 0)
                mat_use = mats["alum_midframe"] if (k % 2 == 0) else mats["pcb_copper"]
            sh = PL.finish_mesh(f"Hero_GapJet_B{b_i}_{k:02d}", bm, [mat_use], col, parent)
            f0 = max(C.EV["cutaway_open"], f_base + rng.randint(0, 12))
            # Natural 3D ballistic exit cone (+/-18 deg elevation & azimuth)
            elev = math.radians(rng.uniform(-18.0, 18.0))
            azim = math.radians(rng.uniform(-18.0, 18.0))
            spd = rng.uniform(0.14, 0.30)
            x_dir = -1.0 if is_back else 1.0
            vx = x_dir * spd * math.cos(elev) * math.cos(azim)
            vy = spd * math.cos(elev) * math.sin(azim)
            vz = spd * math.sin(elev)
            p0 = Vector((px_start, rng.uniform(-0.005, 0.009), rng.uniform(-0.009, 0.009)))
            # Stop lifetime strictly BEFORE crossing into the next intact phone!
            dist_avail = max(0.008, (p0.x - x_min_gap) if is_back else (x_max_gap - p0.x))
            max_f_gap = int(max(6, min(life_max, (dist_avail / max(0.05, abs(vx))) * float(C.FPS) - 1)))
            spin = Vector((rng.uniform(-18.0, 18.0), rng.uniform(-20.0, 20.0), rng.uniform(-18.0, 18.0)))

            for df in range(0, max_f_gap + 1, 3):
                t = df / float(C.FPS)
                nx = C.clamp(p0.x + vx * t, x_min_gap, x_max_gap)
                ny = p0.y + vy * t
                nz = max(C.Z_BENCH_TOP + 0.006, p0.z + vz * t - 0.55 * t * t)
                sh.location = Vector((nx, ny, nz))
                if is_spark:
                    vel = Vector((vx, vy, vz - 1.10 * t))
                    sh.rotation_euler = vel.normalized().to_track_quat("Z", "Y").to_euler("XYZ")
                else:
                    sh.rotation_euler = Euler((spin.x * t, spin.y * t, spin.z * t), "XYZ")
                sh.keyframe_insert("location", frame=f0 + df)
                sh.keyframe_insert("rotation_euler", frame=f0 + df)
            SA.set_fcurve_interp(sh, "BEZIER")
            SA.keyframe_visibility(sh, [(f0, min(C.CUTAWAY_END_FRAME, f0 + max_f_gap))], C.TOTAL_FRAMES)
            objs.append(sh)
    return objs


def build_persistent_exterior_destruction(col: Any, mats: dict[str, Any], parent: Any) -> list[bpy.types.Object]:
    """Persistent Beat 4 charred exterior craters & broad flared metallic exit petals on Phones 1-5 (ZERO on #6-#7!)."""
    objs: list[bpy.types.Object] = []
    f_b4 = C.CUTAWAY_END_FRAME + 1
    for idx in range(5):
        rng = random.Random(7910 + idx * 89)
        px = C.PHONE_XS[idx]

        # 1. Front (-X) jagged charred bullet entry crater on Phones 1-5
        bm_f = bmesh.new()
        PL.add_cyl_x(bm_f, -0.0160, -0.0144, 0.0, 0.0, 0.0145, 0.0165, 22, 0)
        PL.add_cyl_x(bm_f, -0.0156, -0.0151, 0.0, 0.0, 0.028, 0.030, 24, 0)
        for k in range(8):
            ang = 2.0 * math.pi * k / 8.0 + rng.uniform(-0.20, 0.20)
            r0 = rng.uniform(0.012, 0.0155)
            root = Vector((-0.0150, r0 * math.cos(ang), r0 * math.sin(ang)))
            _add_bent_exit_petal(bm_f, root, Vector((0.0, math.cos(ang), math.sin(ang))), rng.uniform(25.0, 52.0), rng.uniform(0.0055, 0.0095), rng.uniform(0.0045, 0.0075), 0.0009, 1, x_sign=-1.0)
        f_crater = PL.finish_mesh(f"Hero_Phone{idx + 1}_ExtEntryCrater", bm_f, [mats["scorched_vent"], mats["alum_midframe"]], col, parent)
        f_crater.location = Vector((px, 0.0, 0.0))
        SA.keyframe_visibility(f_crater, [(f_b4, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
        objs.append(f_crater)

        # 2. Rear (+X) charred exit wound + broad bent metallic petals riding flush on curved swelling rear glass!
        bm_r = bmesh.new()
        if idx <= 3:
            PL.add_cyl_x(bm_r, 0.0140, 0.0175, 0.0, 0.0, 0.0175, 0.0210, 24, 0)
            PL.add_cyl_x(bm_r, 0.0148, 0.0158, 0.0, 0.0, 0.036, 0.038, 24, 0)
            for k in range(8):
                ang = 2.0 * math.pi * k / 8.0 + rng.uniform(-0.18, 0.18)
                r0 = rng.uniform(0.013, 0.017)
                root = Vector((0.0152, r0 * math.cos(ang), r0 * math.sin(ang)))
                _add_bent_exit_petal(bm_r, root, Vector((0.0, math.cos(ang), math.sin(ang))), rng.uniform(20.0, 54.0), rng.uniform(0.0095, 0.0165), rng.uniform(0.0065, 0.0115), 0.0013, 1 if k % 2 == 0 else 0)
        else:
            PL.add_cyl_x(bm_r, 0.0205, 0.0222, 0.0, 0.0, 0.019, 0.022, 22, 0)
        r_crater = PL.finish_mesh(f"Hero_Phone{idx + 1}_ExtExitCrater", bm_r, [mats["scorched_vent"], mats["alum_midframe"]], col, parent)
        max_b = 0.0220 - 0.0012 * idx
        if idx <= 3:
            for fr in range(f_b4, C.TOTAL_FRAMES + 1, 6):
                sw = C.battery_swell_factor(idx, float(fr))
                r_crater.location = Vector((px + max_b * sw, 0.0, 0.0))
                r_crater.keyframe_insert("location", frame=fr)
            SA.set_fcurve_interp(r_crater, "BEZIER")
        else:
            r_crater.location = Vector((px, 0.0, 0.0))
        SA.keyframe_visibility(r_crater, [(f_b4, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
        objs.append(r_crater)
    return objs
