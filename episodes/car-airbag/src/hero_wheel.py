"""hero_wheel.py — Blendkit Steering Wheel, 2-Flap Horn Pad, Tethered Nylon-66 Airbag, Beat 5 VFX & Powder."""
from __future__ import annotations

import math, random
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
import car_airbag_contract as C, cc0_assets, studio_animation as SA

WHEEL_TILT_RAD = math.radians(20.0)
VENT_PORTS_LOCAL = ((-0.135, 0.115, 0.072), (0.135, 0.115, 0.072))


def _get_mat(mats: dict[str, Any], key: str, rgba: tuple[float, float, float, float],
             rough: float = 0.42, metal: float = 0.0, emit: float = 0.0, alpha: float = 1.0) -> Any:
    """Return shared material from `mats` or build Cycles-safe fallback (shadow-ray bypass if translucent)."""
    if (m := mats.get(key)) is not None: return m
    mat = bpy.data.materials.new(f"Fallback_{key}")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, metal
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = rgba, emit
    if alpha < 0.999 or emit > 0.0:
        lp, tr = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent")
        m_a, m_s = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
        m_a.inputs[0].default_value = alpha
        for src, dst in ((tr.outputs[0], m_a.inputs[1]), (bsdf.outputs[0], m_a.inputs[2]),
                         (lp.outputs["Is Shadow Ray"], m_s.inputs[0]), (m_a.outputs[0], m_s.inputs[1]),
                         (tr.outputs[0], m_s.inputs[2]), (m_s.outputs[0], out.inputs[0])):
            nt.links.new(src, dst)
    else:
        nt.links.new(bsdf.outputs[0], out.inputs[0])
    mats[key] = mat
    return mat


def _grid_faces(bm: Any, rows: list[list[Any]], wrap_u: bool = True, wrap_v: bool = False) -> None:
    nv, nu = len(rows), len(rows[0])
    for iv in range(nv if wrap_v else nv - 1):
        r0, r1 = rows[iv], rows[(iv + 1) % nv]
        for iu in range(nu if wrap_u else nu - 1):
            iu1 = (iu + 1) % nu
            bm.faces.new((r0[iu], r1[iu], r1[iu1], r0[iu1]))


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any,
                 loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), shadow: bool = True) -> Any:
    """Create smooth-shaded mesh object with material appended BEFORE `bm.to_mesh`."""
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.normal_update(); bm.to_mesh(mesh); bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.rotation_euler, obj.visible_shadow = loc, rot, shadow
    if parent is not None: obj.parent = parent
    col.objects.link(obj); return obj


def _make_torus(name: str, r_maj: float, r_min: float, nu: int, nv: int, mat: Any, col: Any, parent: Any,
                loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), bolster: bool = False, shadow: bool = True) -> Any:
    bm, rings = bmesh.new(), []
    for i in range(nu):
        a = 2.0 * math.pi * i / nu
        bulge = (1.0 + 0.18 * math.exp(-((abs(math.sin(a) - 0.5) + abs(abs(math.cos(a)) - 0.86)) / 0.35) ** 2)) if bolster else 1.0
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new(((r_maj + r_min * bulge * math.cos(2 * math.pi * j / nv)) * ca,
                                    r_min * 1.05 * math.sin(2 * math.pi * j / nv),
                                    (r_maj + r_min * bulge * math.cos(2 * math.pi * j / nv)) * sa)) for j in range(nv)])
    _grid_faces(bm, rings, wrap_u=True, wrap_v=True)
    return _finish_mesh(name, bm, mat, col, parent, loc=loc, rot=rot, shadow=shadow)


def _key_vec(obj: Any, prop: str, pairs: tuple[tuple[int, tuple[float, float, float]], ...]) -> None:
    for f, val in pairs:
        setattr(obj, prop, val)
        obj.keyframe_insert(prop, frame=f)


def _build_steering_wheel(col: Any, mats: dict[str, Any], stage1_root: Any) -> tuple[Any, Any]:
    """Steering wheel at `C.WHEEL_HUB` tilted +20° toward driver (+Y); Blendkit model + sculpted fallback."""
    wroot = bpy.data.objects.new("Hero_Wheel_Root", None)
    wroot.empty_display_type, wroot.empty_display_size = "PLAIN_AXES", 0.05
    wroot.location, wroot.rotation_euler = C.WHEEL_HUB, (WHEEL_TILT_RAD, 0.0, 0.0)
    if stage1_root is not None: wroot.parent = stage1_root
    col.objects.link(wroot)
    try:
        bk = cc0_assets.load_blendkit_model(C.ASSET_IDS["blendkit_wheel"], root_name="BK_Sports_Wheel",
                                            collection=col, target_max_dim_m=0.36, ground_z0=False)
        bpy.context.view_layer.update()
        meshes = [o for o in bk.children_recursive if o.type == "MESH" and not o.hide_render]
        if meshes:
            pts = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
            dx, dy, dz = (max(p[k] for p in pts) - min(p[k] for p in pts) for k in range(3))
            if dz <= dx and dz <= dy: bk.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
            elif dx <= dy and dx <= dz: bk.rotation_euler = (0.0, 0.0, math.pi * 0.5)
        bk.parent, bk.location = wroot, (0.0, 0.0, 0.0); return wroot, bk
    except Exception as exc:
        print(f"[hero_wheel] Blendkit wheel fallback ({exc})", flush=True)
        m_l = _get_mat(mats, "Wheel_Leather", (0.04, 0.042, 0.046, 1.0), rough=0.52)
        m_m = _get_mat(mats, "Wheel_Metal", (0.24, 0.26, 0.30, 1.0), rough=0.28, metal=0.92)
        rim = _make_torus("Wheel_Fallback_Rim", 0.162, 0.0175, 48, 18, m_l, col, wroot, bolster=True)
        bm2 = bmesh.new()
        for deg in (0.0, 180.0, -90.0):
            bmesh.ops.create_cube(bm2, size=1.0, matrix=Matrix.Rotation(math.radians(deg), 4, "Y") @ Matrix.Translation((0.105, -0.012, 0.0)) @ Matrix.Diagonal((0.11, 0.016, 0.032, 1.0)))
        bmesh.ops.create_cone(bm2, cap_ends=True, cap_tris=False, segments=28, radius1=0.044, radius2=0.056, depth=0.14,
                              matrix=Matrix.Translation((0.0, -0.065, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
        _finish_mesh("Wheel_Fallback_Spokes", bm2, m_m, col, rim)
        return wroot, rim


def _make_flap(name: str, is_upper: bool, mat: Any, col: Any, parent: Any) -> Any:
    """Domed scored horn-pad flap hinged at top (+0.069) or bottom (-0.069)."""
    bm, nx, nz, z_span = bmesh.new(), 12, 8, 0.068
    front, back = [], []
    for iz in range(nz + 1):
        z = -(iz / nz) * z_span if is_upper else (iz / nz) * z_span
        za = (z_span + z) if is_upper else (-z_span + z)
        wh = 0.076 * (1.0 - 0.22 * (za / z_span) ** 2)
        f_row, b_row = [], []
        for ix in range(nx + 1):
            u = -1.0 + 2.0 * ix / nx
            dome = 0.017 * max(0.0, 1.0 - 0.45 * u * u - 0.55 * (za / z_span) ** 2)
            f_row.append(bm.verts.new((u * wh, 0.010 + dome, z)))
            b_row.append(bm.verts.new((u * wh, -0.004, z)))
        front.append(f_row); back.append(b_row)
    _grid_faces(bm, front, False, False); _grid_faces(bm, back, False, False)
    for ix in range(nx):
        bm.faces.new((front[0][ix], back[0][ix], back[0][ix + 1], front[0][ix + 1]))
        bm.faces.new((front[nz][ix], front[nz][ix + 1], back[nz][ix + 1], back[nz][ix]))
    for iz in range(nz):
        bm.faces.new((front[iz][0], front[iz + 1][0], back[iz + 1][0], back[iz][0]))
        bm.faces.new((front[iz][nx], back[iz][nx], back[iz + 1][nx], front[iz + 1][nx]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish_mesh(name, bm, mat, col, parent, loc=(0.0, 0.04, (z_span + 0.0008) if is_upper else -(z_span + 0.0008)))


def _build_horn_pad(col: Any, mats: dict[str, Any], wroot: Any, total_frames: int) -> tuple[Any, Any, Any]:
    """2-flap scored horn cover + glowing orange crack seam (Beat 1A glow, 4B violent hinge, 6B loop reset)."""
    m_pad = mats.get("Horn_Pad_Plastic") or mats.get("Dashboard_Plastic") or _get_mat(mats, "Horn_Pad_Plastic", (0.045, 0.047, 0.052, 1.0), rough=0.44)
    m_seam = _get_mat(mats, "Hub_Seam_Glow", (1.0, 0.34, 0.04, 1.0), rough=0.20, emit=6.5)
    flap_up, flap_lo = _make_flap("HornPad_Flap_Upper", True, m_pad, col, wroot), _make_flap("HornPad_Flap_Lower", False, m_pad, col, wroot)
    for obj, sgn in ((flap_up, 1.0), (flap_lo, -1.0)):
        _key_vec(obj, "rotation_euler", tuple((f, (sgn * a, 0.0, 0.0)) for f, a in ((1, 0.0), (975, 0.0), (982, 0.55), (992, 1.85), (1002, 2.34), (1015, 2.16), (1735, 2.16), (1740, 0.0), (total_frames, 0.0))))
        SA.set_fcurve_interp(obj, interp="CONSTANT", frames=(1735,), data_paths=("rotation_euler",))

    bm = bmesh.new()
    pts = [(-0.070 + 0.140 * i / 18, 0.0022 * math.sin(i * 1.9)) for i in range(19)]
    for (x0, z0), (x1, z1) in zip(pts[:-1], pts[1:]):
        y0 = 0.0518 + 0.017 * max(0.0, 1.0 - 0.45 * (x0 / 0.076) ** 2)
        y1 = 0.0518 + 0.017 * max(0.0, 1.0 - 0.45 * (x1 / 0.076) ** 2)
        w = 0.0026 * (1.0 - 0.35 * abs(x0) / 0.072)
        bm.faces.new((bm.verts.new((x0, y0, z0 - w)), bm.verts.new((x1, y1, z1 - w)),
                      bm.verts.new((x1, y1, z1 + w)), bm.verts.new((x0, y0, z0 + w))))
    seam = _finish_mesh("HornPad_Seam_Crack", bm, m_seam, col, wroot, shadow=False)
    SA.keyframe_visibility(seam, [(1, 78), (972, 992), (1736, total_frames)], total_frames)
    if m_seam.use_nodes and m_seam.node_tree:
        for node in m_seam.node_tree.nodes:
            sock = node.inputs.get("Emission Strength") or (node.inputs.get("Strength") if node.type == "EMISSION" else None)
            if sock is not None and not sock.is_linked:
                for f, v in ((1, 3.8), (C.EV["hook_seam_glow"], 9.5), (78, 6.2), (79, 0.0), (972, 0.0), (980, 10.5), (994, 0.0), (1736, 3.8), (total_frames, 3.8)):
                    sock.default_value = v; sock.keyframe_insert("default_value", frame=f)
                break
    return flap_up, flap_lo, seam


def _airbag_pt(theta: float, phi: float, wrk: float) -> tuple[float, float, float]:
    """Tethered Nylon-66 pillow with center dimple, radial fold ripples & 2 recessed rear vent holes."""
    st, ct = math.sin(theta), math.cos(theta)
    tether = 0.32 * math.exp(-(st / 0.24) ** 2)
    stitch = 0.007 * math.exp(-((st - 0.23) / 0.045) ** 2)
    eq = 0.006 * math.exp(-((theta - math.pi * 0.5) / 0.065) ** 2)
    rip = (0.007 + 0.020 * wrk) * math.sin(16.0 * phi) * (st * st) + (0.003 + 0.011 * wrk) * math.sin(28.0 * phi + 0.8) * st
    rad = 0.295 * st + eq + rip
    x, z = rad * math.cos(phi), rad * math.sin(phi)
    y = 0.165 * ct * (1.0 - tether) + (stitch if ct >= 0.0 else -stitch)
    if wrk > 0.01 and ct > 0.25:
        y -= 0.055 * wrk * math.exp(-(st / 0.42) ** 2)
    if ct < -0.15:
        for vx, _, vz in VENT_PORTS_LOCAL:
            d = math.hypot(x - vx, z - vz)
            y += 0.036 * (1.0 - (d / 0.030) ** 2) if d < 0.030 else (-0.005 * math.exp(-((d - 0.035) / 0.005) ** 2) if d < 0.044 else 0.0)
    return (x, y, z)


def _build_airbag(col: Any, mats: dict[str, Any], wroot: Any, total_frames: int) -> Any:
    """High-res tethered Nylon-66 airbag with crease shape key animated by `C.airbag_inflation_at(f)`."""
    m_bag = _get_mat(mats, "Airbag_Nylon", (0.86, 0.85, 0.81, 1.0), rough=0.74)
    nu, nv, bm = 64, 34, bmesh.new()
    grid = [[bm.verts.new(_airbag_pt(max(0.02, min(math.pi - 0.02, math.pi * iv / nv)), 2.0 * math.pi * iu / nu, 0.0))
             for iu in range(nu)] for iv in range(nv + 1)]
    _grid_faces(bm, grid, True, False); bm.faces.new(grid[0][::-1]); bm.faces.new(grid[nv])
    bag = _finish_mesh("Hero_Airbag_Nylon66", bm, m_bag, col, wroot, loc=(0.0, 0.04, 0.0))
    bag.shape_key_add(name="Basis", from_mix=False)
    sk = bag.shape_key_add(name="Wrinkle_Crease", from_mix=False)
    for iv in range(nv + 1):
        th = max(0.02, min(math.pi - 0.02, math.pi * iv / nv))
        for iu in range(nu):
            sk.data[iv * nu + iu].co = Vector(_airbag_pt(th, 2.0 * math.pi * iu / nu, 1.0))

    for f in SA.collect_adaptive_keyframes(total_frames, C.HARD_CUT_PRE_FRAMES, base_step=5, dense_windows=((975, 1040), (1295, 1320), (1395, 1435))):
        infl = C.airbag_inflation_at(f)
        s_xz, s_y = C.lerp(0.14, 1.0, max(0.0, infl) ** 0.58), C.lerp(0.14, 1.0, infl)
        bag.location, bag.scale = (0.0, C.lerp(0.04, 0.24, infl), 0.0), (s_xz, s_y, s_xz)
        bag.keyframe_insert("location", frame=f); bag.keyframe_insert("scale", frame=f)
        sk.value = 0.85 if f < 985 else (C.lerp(0.85, 0.08, C.smoothstep(985.0, 1025.0, f)) if f <= 1365 else (0.14 if f <= 1415 else C.lerp(0.14, 0.88, C.smoothstep(1415.0, 1650.0, f))))
        sk.keyframe_insert("value", frame=f)
    SA.keyframe_visibility(bag, [(871, 1735)], total_frames)
    return bag


def _build_beat5_vfx(col: Any, mats: dict[str, Any], stage1: Any, wroot: Any, total_frames: int) -> tuple[list[Any], Any, list[Any], list[Any]]:
    """Beat 5 Twist: Crimson no-vent shockwave rings, Rewind flash ring, Rear-vent N2 plumes & curved arrows."""
    m_crim = _get_mat(mats, "Shockwave_Crimson", (1.0, 0.08, 0.06, 1.0), rough=0.20, emit=7.5, alpha=0.85)
    m_flash = _get_mat(mats, "Rewind_Flash", (0.72, 0.96, 1.0, 1.0), rough=0.10, emit=12.0, alpha=0.90)
    m_gas = _get_mat(mats, "Nitrogen_Gas", (0.78, 0.94, 1.0, 1.0), rough=0.35, emit=2.6, alpha=0.42)
    m_arr = _get_mat(mats, "Vent_Arrow_Cyan", (0.20, 0.88, 1.0, 1.0), rough=0.25, emit=4.8, alpha=0.92)

    shocks = []
    for idx in range(3):
        r = _make_torus(f"Shockwave_Crimson_{idx}", 0.11, 0.0055, 40, 10, m_crim, col, stage1, loc=(C.WHEEL_HUB[0], 0.16, 1.15), rot=(WHEEL_TILT_RAD, 0.0, 0.0), shadow=False)
        f0 = C.EV["no_vent_hit"] + idx * 8
        _key_vec(r, "scale", tuple((min(1365, f), (sc, 1.0, sc)) for f, sc in ((1295, 0.05), (f0, 0.20), (f0 + 18, 1.65), (f0 + 36, 2.75), (1365, 2.90))))
        SA.keyframe_visibility(r, [(1295, 1365)], total_frames); shocks.append(r)

    flash = _make_torus("Rewind_Flash_Ring", 0.14, 0.009, 40, 10, m_flash, col, stage1, loc=(C.WHEEL_HUB[0], 0.06, 1.10), rot=(WHEEL_TILT_RAD, 0.0, 0.0), shadow=False)
    _key_vec(flash, "scale", ((1375, (0.15, 1.0, 0.15)), (C.EV["rewind_flash"], (2.2, 1.0, 2.2)), (1390, (3.6, 1.0, 3.6))))
    SA.keyframe_visibility(flash, [(1375, 1390)], total_frames)

    plumes, arrows = [], []
    for side, (vx, vy, vz) in zip(("L", "R"), VENT_PORTS_LOCAL):
        sgn, bm = (-1.0 if side == "L" else 1.0), bmesh.new()  # Open-ended fluted exhaust cone (end_fill_type="NOTHING")
        rows = [[bm.verts.new((((0.022 + 0.088 * (max(0.0, ir / 10) ** 0.85)) + 0.006 * (ir / 10) * math.sin(12 * math.pi * k / 28)) * math.cos(2 * math.pi * k / 28),
                               -0.28 * (ir / 10),
                               ((0.022 + 0.088 * (max(0.0, ir / 10) ** 0.85)) + 0.006 * (ir / 10) * math.sin(12 * math.pi * k / 28)) * math.sin(2 * math.pi * k / 28)))
                 for k in range(28)] for ir in range(11)]
        _grid_faces(bm, rows, True, False)
        plume = _finish_mesh(f"RearVent_Plume_{side}", bm, m_gas, col, wroot, loc=(vx, vy, vz), rot=(0.0, 0.0, sgn * math.radians(-18.0)), shadow=False)
        _key_vec(plume, "scale", ((1415, (0.40, 0.05, 0.40)), (1440, (1.05, 1.12, 1.05)), (1515, (1.00, 1.00, 1.00)), (1580, (0.80, 0.65, 0.80)), (1620, (0.45, 0.12, 0.45))))
        SA.keyframe_visibility(plume, [(1415, 1620)], total_frames); plumes.append(plume)

        bm_a, strip = bmesh.new(), []
        for i in range(13):
            u = i / 12
            px, py, pz = sgn * (0.02 + 0.11 * u * u), -0.24 * u, 0.025 * math.sin(math.pi * u)
            hw = 0.0065 if u < 0.78 else 0.017 * (1.0 - (u - 0.78) / 0.22)
            strip.append((bm_a.verts.new((px, py, pz - hw)), bm_a.verts.new((px, py, pz + hw))))
        for i in range(12):
            bm_a.faces.new((strip[i][0], strip[i + 1][0], strip[i + 1][1], strip[i][1]))
        bmesh.ops.solidify(bm_a, geom=bm_a.faces[:], thickness=0.0022)
        arr = _finish_mesh(f"RearVent_Arrow_{side}", bm_a, m_arr, col, wroot, loc=(vx, vy, vz), shadow=False)
        for f, sc, dy in ((1415, 0.25, 0.0), (1450, 1.05, -0.02), (1530, 1.0, -0.05), (1620, 0.40, -0.09)):
            arr.scale, arr.location = (sc, sc, sc), (vx, vy + dy, vz)
            arr.keyframe_insert("scale", frame=f); arr.keyframe_insert("location", frame=f)
        SA.keyframe_visibility(arr, [(1415, 1620)], total_frames); arrows.append(arr)
    return shocks, flash, plumes, arrows


def _build_powder_burst(col: Any, mats: dict[str, Any], wroot: Any, total_frames: int) -> tuple[Any, list[Any]]:
    """10,000 FPS backlit cornstarch/talcum powder halo + 45 radially expanding dust motes."""
    m_pow = _get_mat(mats, "Cornstarch_Powder", (0.94, 0.93, 0.89, 1.0), rough=0.92, emit=0.55, alpha=0.26)
    bm_h = bmesh.new()
    bmesh.ops.create_icosphere(bm_h, subdivisions=3, radius=0.26)
    for v in bm_h.verts:
        p = v.co
        n = 1.0 + 0.22 * math.sin(p.x * 16.0) * math.cos(p.z * 14.0) + 0.14 * math.sin(p.y * 18.0)
        v.co = Vector((p.x * n * 1.25, p.y * n * 0.85, p.z * n * 1.20))
    halo = _finish_mesh("Powder_Halo_Cloud", bm_h, m_pow, col, wroot, loc=(0.0, 0.14, 0.0), shadow=False)
    for f, sc, ly in ((976, 0.08, 0.06), (1015, 1.15, 0.18), (1120, 1.38, 0.22), (1420, 1.52, 0.24), (1735, 1.70, 0.26)):
        halo.scale, halo.location = (sc, sc * 0.85, sc), (0.0, ly, 0.0)
        halo.keyframe_insert("scale", frame=f); halo.keyframe_insert("location", frame=f)
    SA.keyframe_visibility(halo, [(976, 1735)], total_frames)

    bm_m = bmesh.new()
    bmesh.ops.create_icosphere(bm_m, subdivisions=1, radius=0.0042)
    mote_mesh = bpy.data.meshes.new("Powder_Mote_Mesh")
    mote_mesh.materials.append(m_pow)
    bm_m.to_mesh(mote_mesh); bm_m.free()

    rng, motes = random.Random(202611), []
    for i in range(45):
        ang, rad, fwd = i * 2.3999632 + rng.uniform(-0.15, 0.15), rng.uniform(0.18, 0.44), rng.uniform(0.08, 0.34)
        dx, dy, dz, sc, zf = rad * math.cos(ang), fwd, rad * math.sin(ang), rng.uniform(0.65, 1.75), rng.uniform(0.4, 1.2)
        mote = bpy.data.objects.new(f"Powder_Mote_{i:02d}", mote_mesh)
        mote.parent, mote.visible_shadow, mote.scale = wroot, False, (sc, sc, sc)
        col.objects.link(mote)
        _key_vec(mote, "location", tuple((f, (dx * u, 0.05 + dy * u, dz * u + dz0 * zf)) for f, u, dz0 in ((976, 0.04, 0.0), (1010, 0.62, 0.01), (1120, 0.84, 0.03), (1450, 0.96, 0.06), (1735, 1.05, 0.09))))
        SA.keyframe_visibility(mote, [(976, 1735)], total_frames); motes.append(mote)
    return halo, motes


def build_hero_wheel_and_airbag(
    col: Any, mats: dict[str, Any], roots: dict[str, Any], total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """Assemble steering wheel, 2-flap hub cover, tethered Nylon-66 airbag, Beat 5 VFX & cornstarch burst."""
    stage1 = roots.get("stage1")
    wroot, wheel_asset = _build_steering_wheel(col, mats, stage1)
    flap_up, flap_lo, seam = _build_horn_pad(col, mats, wroot, total_frames)
    airbag = _build_airbag(col, mats, wroot, total_frames)
    shocks, flash, plumes, arrows = _build_beat5_vfx(col, mats, stage1, wroot, total_frames)
    halo, motes = _build_powder_burst(col, mats, wroot, total_frames)
    return {
        "wheel_root": wroot, "wheel_asset": wheel_asset, "flap_upper": flap_up, "flap_lower": flap_lo,
        "seam_crack": seam, "airbag": airbag, "shockwaves": shocks, "rewind_flash": flash,
        "vent_plumes": plumes, "vent_arrows": arrows, "powder_halo": halo, "powder_motes": motes,
    }
