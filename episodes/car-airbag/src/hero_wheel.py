"""hero_wheel.py — Cinema V2 Steering Wheel, Split Chrome Horn Boss, Tethered Airbag, Beat 5 VFX & Powder."""
from __future__ import annotations
import math, random
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
import car_airbag_contract as C, cc0_assets, studio_animation as SA

WHEEL_TILT_RAD = math.radians(20.0)
AIRBAG_CENTER = (-0.38, -0.05, 1.05)  # Back anchored at Y=-0.17 into steering hub (ZERO floating gap!)
BAG_RADII = (0.206, 0.130, 0.186)
# 2 circular rear vent holes (r=0.032m) on visible outboard-rear (-X/-Y) face facing Beat 5 cam (f=1510)
VENT_SPECS: tuple[tuple[tuple[float, float, float], tuple[float, float, float]], ...] = (
    ((-0.143, -0.074, 0.085), (-0.556, -0.723, 0.406)),
    ((-0.155, -0.070, -0.074), (-0.680, -0.715, -0.160)),
)

def _get_mat(mats: dict[str, Any], key: str, rgba: tuple[float, float, float, float],
             rough: float = 0.42, metal: float = 0.0, emit: float = 0.0, alpha: float = 1.0, spec: float = 0.5) -> Any:
    """Return shared material or build Cycles-safe fallback (shadow-ray bypass if translucent/emissive)."""
    if (m := mats.get(key)) is not None: return m
    mat = bpy.data.materials.new(f"Hero_{key}"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, metal
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = spec
    if emit > 0.0: bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = rgba, emit
    if alpha < 0.999 or emit > 0.0:
        lp, tr = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent")
        m_a, m_s = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader"); m_a.inputs[0].default_value = alpha
        for s, d in ((tr.outputs[0], m_a.inputs[1]), (bsdf.outputs[0], m_a.inputs[2]), (lp.outputs["Is Shadow Ray"], m_s.inputs[0]), (m_a.outputs[0], m_s.inputs[1]), (tr.outputs[0], m_s.inputs[2]), (m_s.outputs[0], out.inputs[0])): nt.links.new(s, d)
    else: nt.links.new(bsdf.outputs[0], out.inputs[0])
    mats[key] = mat; return mat

def _ensure_hub_chrome(mats: dict[str, Any], root: Any) -> Any:
    """Brushed metallic chrome BSDF bound to local `TexCoord(object=root).Object`."""
    if (m := mats.get("Hub_Chrome")) is not None: return m
    mat = bpy.data.materials.new("Hero_Hub_Chrome"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, mp, ns, mx, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
    tc.object, mp.inputs["Scale"].default_value = root, (28.0, 4.0, 28.0)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 32.0, 6.0
    mx.data_type, mx.inputs[2].default_value, mx.inputs[3].default_value = "FLOAT", 0.13, 0.22
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.06, 0.0003
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value = (0.88, 0.90, 0.93, 1.0), 1.0
    for k, v in (("Anisotropic", 0.55), ("Coat Weight", 0.25), ("Coat Roughness", 0.04)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    for s, d in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], mx.inputs[0]), (mx.outputs[0], bsdf.inputs["Roughness"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(s, d)
    mats["Hub_Chrome"] = mat; return mat

def _grid_faces(bm: Any, rows: list[list[Any]], wrap_u: bool = True, wrap_v: bool = False) -> None:
    nv, nu = len(rows), len(rows[0])
    for iv in range(nv if wrap_v else nv - 1):
        r0, r1 = rows[iv], rows[(iv + 1) % nv]
        for iu in range(nu if wrap_u else nu - 1): bm.faces.new((r0[iu], r1[iu], r1[(iu + 1) % nu], r0[(iu + 1) % nu]))

def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any, loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), shadow: bool = True) -> Any:
    """Create smooth-shaded mesh object with material appended BEFORE `bm.to_mesh`."""
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat)
    bm.normal_update(); bm.to_mesh(mesh); bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler, obj.visible_shadow = loc, rot, shadow
    if parent is not None: obj.parent = parent
    col.objects.link(obj); return obj

def _make_torus(name: str, r_maj: float, r_min: float, nu: int, nv: int, mat: Any, col: Any, parent: Any,
                loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), bolster: bool = False, y_scale: float = 1.05, shadow: bool = True) -> Any:
    bm, rings = bmesh.new(), []
    for i in range(nu):
        a = 2.0 * math.pi * i / nu; ca, sa = math.cos(a), math.sin(a)
        bg = (1.0 + 0.18 * math.exp(-((abs(sa - 0.5) + abs(abs(ca) - 0.86)) / 0.35) ** 2)) if bolster else 1.0
        rings.append([bm.verts.new(((r_maj + r_min * bg * math.cos(2 * math.pi * j / nv)) * ca, r_min * y_scale * math.sin(2 * math.pi * j / nv), (r_maj + r_min * bg * math.cos(2 * math.pi * j / nv)) * sa)) for j in range(nv)])
    _grid_faces(bm, rings, True, True)
    return _finish_mesh(name, bm, mat, col, parent, loc=loc, rot=rot, shadow=shadow)

def _key_vec(obj: Any, prop: str, pairs: tuple[tuple[int, tuple[float, float, float]], ...]) -> None:
    for f, val in pairs: setattr(obj, prop, val); obj.keyframe_insert(prop, frame=f)

def _vent_basis(n_vec: tuple[float, float, float]) -> tuple[Vector, Vector, Vector]:
    nz = Vector(n_vec).normalized()
    tx = (Vector((0.0, 0.0, 1.0)) if abs(nz.z) < 0.9 else Vector((1.0, 0.0, 0.0))).cross(nz).normalized()
    return tx, nz.cross(tx).normalized(), nz

def _build_steering_wheel(col: Any, mats: dict[str, Any], stage1_root: Any) -> tuple[Any, Any]:
    """0.38m Blendkit leather & chrome steering wheel at `C.WHEEL_HUB` tilted +20° toward driver (+Y)."""
    wroot = bpy.data.objects.new("Hero_Wheel_Root", None)
    wroot.empty_display_type, wroot.empty_display_size, wroot.location, wroot.rotation_euler = "PLAIN_AXES", 0.05, C.WHEEL_HUB, (WHEEL_TILT_RAD, 0.0, 0.0)
    if stage1_root is not None: wroot.parent = stage1_root
    col.objects.link(wroot)
    bm_c = bmesh.new()
    bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=32, radius1=0.064, radius2=0.068, depth=0.042, matrix=Matrix.Translation((0.0, 0.002, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    _finish_mesh("Hub_Backing_Cup", bm_c, _get_mat(mats, "Lab_Metal", (0.06, 0.065, 0.075, 1.0), rough=0.32, metal=0.88), col, wroot)
    try:
        bk = cc0_assets.load_blendkit_model(C.ASSET_IDS["blendkit_wheel"], root_name="BK_Sports_Wheel", collection=col, target_max_dim_m=0.38, ground_z0=False)
        bpy.context.view_layer.update()
        meshes = [o for o in bk.children_recursive if o.type == "MESH" and not o.hide_render]
        if meshes:
            pts = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
            dx, dy, dz = (max(p[k] for p in pts) - min(p[k] for p in pts) for k in range(3))
            if dz <= dx and dz <= dy: bk.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
            elif dx <= dy and dx <= dz: bk.rotation_euler = (0.0, 0.0, math.pi * 0.5)
        bk.parent, bk.location = wroot, (0.0, -0.010, 0.0); return wroot, bk
    except Exception as exc:
        print(f"[hero_wheel] Blendkit wheel fallback ({exc})", flush=True)
        rim = _make_torus("Wheel_Fallback_Rim", 0.172, 0.018, 52, 18, _get_mat(mats, "Wheel_Leather", (0.025, 0.026, 0.028, 1.0), rough=0.52), col, wroot, bolster=True)
        bm2 = bmesh.new()
        for deg in (0.0, 180.0, -90.0): bmesh.ops.create_cube(bm2, size=1.0, matrix=Matrix.Rotation(math.radians(deg), 4, "Y") @ Matrix.Translation((0.112, -0.012, 0.0)) @ Matrix.Diagonal((0.115, 0.015, 0.030, 1.0)))
        bmesh.ops.create_cone(bm2, cap_ends=True, cap_tris=False, segments=28, radius1=0.044, radius2=0.058, depth=0.14, matrix=Matrix.Translation((0.0, -0.068, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
        _finish_mesh("Wheel_Fallback_Spokes", bm2, _ensure_hub_chrome(mats, wroot), col, rim); return wroot, rim

def _boss_half_w(za: float) -> float:
    az = abs(za)
    return max(0.020, 0.069 * (1.0 - (0.14 * az / 0.064 if za < 0.0 else 0.0)) * (max(0.0, 1.0 - (az / (0.068 if za < 0.0 else 0.067)) ** 2.3) ** 0.46))

def _boss_dome_y(x: float, za: float) -> float:
    eu = max(abs(x) / max(1e-4, _boss_half_w(za)), abs(za) / 0.064)
    return 0.028 + 0.018 * max(0.0, 1.0 - 0.52 * (x / 0.072) ** 2 - 0.58 * (za / 0.066) ** 2) - 0.0055 * C.smoothstep(0.82, 1.0, eu) - 0.0034 * C.smoothstep(0.0048, 0.00125, abs(za))

def _make_flap(name: str, is_up: bool, mat: Any, col: Any, parent: Any) -> Any:
    """Chamfered circular-trapezoid horn boss flap with beveled inner tear lip (2.5mm split gap)."""
    bm, nx, nz, zh, front, back = bmesh.new(), 18, 12, 0.064, [], []
    for iz in range(nz + 1):
        za = C.lerp(zh, 0.00125, iz / nz) if is_up else C.lerp(-zh, -0.00125, iz / nz)
        wh, zl = _boss_half_w(za), za - (zh if is_up else -zh)
        front.append([bm.verts.new(((-1.0 + 2.0 * ix / nx) * wh, _boss_dome_y((-1.0 + 2.0 * ix / nx) * wh, za) - 0.028, zl)) for ix in range(nx + 1)])
        back.append([bm.verts.new(((-1.0 + 2.0 * ix / nx) * wh, -0.008, zl)) for ix in range(nx + 1)])
    _grid_faces(bm, front, False, False); _grid_faces(bm, back, False, False)
    for ix in range(nx):
        bm.faces.new((front[0][ix], back[0][ix], back[0][ix + 1], front[0][ix + 1])); bm.faces.new((front[nz][ix], front[nz][ix + 1], back[nz][ix + 1], back[nz][ix]))
    for iz in range(nz):
        bm.faces.new((front[iz][0], front[iz + 1][0], back[iz + 1][0], back[iz][0])); bm.faces.new((front[iz][nx], back[iz][nx], back[iz + 1][nx], front[iz + 1][nx]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish_mesh(name, bm, mat, col, parent, loc=(0.0, 0.028, zh if is_up else -zh))

def _add_dome_strip(bm: Any, pts: list[tuple[float, float]], hw: float, h_top: float, z_h: float) -> None:
    """Sweep a beveled brushed-chrome bar proud of `_boss_dome_y`, capped cleanly at both split ends."""
    rings = []
    for i, (x, za) in enumerate(pts):
        x0, z0 = pts[max(0, i - 1)]; x1, z1 = pts[min(len(pts) - 1, i + 1)]
        ln = max(1e-6, math.hypot(x1 - x0, z1 - z0)); nx, nz = -(z1 - z0) / ln, (x1 - x0) / ln
        y0, zl = _boss_dome_y(x, za) - 0.028, za - z_h
        rings.append([bm.verts.new((x + nx * s, y0 + dy, zl + nz * s)) for s, dy in ((-hw, -0.0008), (-hw * 0.72, h_top), (hw * 0.72, h_top), (hw, -0.0008))])
    _grid_faces(bm, rings, True, False); bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])

def _build_horn_pad(col: Any, mats: dict[str, Any], wroot: Any, total_frames: int) -> tuple[Any, Any, Any, Any, Any, Any]:
    """2-flap chamfered horn boss + split brushed-chrome emblem + 2.5mm fiery crack + 2400K hub light."""
    m_pad = mats.get("Horn_Pad_Plastic") or mats.get("Dash_Plastic") or _get_mat(mats, "Horn_Pad_Plastic", (0.026, 0.028, 0.032, 1.0), rough=0.42)
    m_ch, m_seam = _ensure_hub_chrome(mats, wroot), _get_mat(mats, "Hub_Seam_Glow", (1.0, 0.34, 0.04, 1.0), rough=0.20, emit=8.5)
    flap_up, flap_lo = _make_flap("HornPad_Flap_Upper", True, m_pad, col, wroot), _make_flap("HornPad_Flap_Lower", False, m_pad, col, wroot)
    f_1ae, f_4a0, f_4b0, f_lp0 = C.SUBSHOTS["1A_hook_macro"][1], C.SUBSHOTS["4A_cover_rupture"][0], C.SUBSHOTS["4B_200mph_blast"][0], C.SUBSHOTS["6B_loop_return"][0]
    for obj, sgn in ((flap_up, 1.0), (flap_lo, -1.0)):
        _key_vec(obj, "rotation_euler", tuple((f, (sgn * a, 0.0, 0.0)) for f, a in ((1, 0.0), (f_4a0 + 20, 0.0), (f_4a0 + 45, 0.28), (f_4a0 + 80, 0.78), (f_4b0 - 1, 1.32), (f_4b0 + 16, 1.98), (f_4b0 + 26, 2.34), (f_4b0 + 40, 2.16), (f_lp0 - 1, 2.16), (f_lp0 + 4, 0.0), (total_frames, 0.0))))
        SA.set_fcurve_interp(obj, interp="CONSTANT", frames=(f_lp0 - 1,), data_paths=("rotation_euler",))

    emblems = []
    for nm, par, is_up in (("HornPad_Emblem_Upper", flap_up, True), ("HornPad_Emblem_Lower", flap_lo, False)):
        bm, zh = bmesh.new(), (0.064 if is_up else -0.064)
        a0, a1 = (math.radians(6.0), math.radians(174.0)) if is_up else (math.radians(186.0), math.radians(354.0))
        _add_dome_strip(bm, [(0.024 * math.cos(C.lerp(a0, a1, i / 22)), 0.024 * math.sin(C.lerp(a0, a1, i / 22))) for i in range(23)], 0.0026, 0.0032, zh)
        _add_dome_strip(bm, [(0.015 * math.cos(C.lerp(a0, a1, i / 16)), 0.015 * math.sin(C.lerp(a0, a1, i / 16))) for i in range(17)], 0.0014, 0.0022, zh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); emblems.append(_finish_mesh(nm, bm, m_ch, col, par))
    # Embossed 3D "SRS AIRBAG" badge right on the lower horn pad face (authentic luxury steering wheel!)
    srs_c = bpy.data.curves.new("HornPad_SRS_TextCurve", "FONT")
    srs_c.body, srs_c.align_x, srs_c.align_y, srs_c.size, srs_c.extrude = "SRS AIRBAG", "CENTER", "CENTER", 0.0105, 0.0011
    for fp in (Path(__file__).resolve().parent.parent / "subtitles/fonts/DejaVuSans-Bold.ttf", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if fp.is_file():
            try: srs_c.font = bpy.data.fonts.load(str(fp), check_existing=True); break
            except Exception: pass
    srs_c.materials.append(m_ch); srs_obj = bpy.data.objects.new("HornPad_SRS_Text", srs_c)
    srs_obj.parent, srs_obj.location, srs_obj.rotation_euler = flap_lo, (0.0, _boss_dome_y(0.0, -0.044) - 0.0265, 0.020), (math.radians(90.0), 0.0, math.pi)
    col.objects.link(srs_obj); emblems.append(srs_obj)

    bm_s, rows_s = bmesh.new(), []  # Razor-thin 2.5mm jagged recessed fiery crack tucked INSIDE split gap
    for i in range(37):
        u = -1.0 + 2.0 * i / 36; x = 0.062 * u
        zc = (0.00028 * math.sin(i * 4.7) + 0.00018 * math.cos(i * 11.3)) * (1.0 - 0.55 * u * u)
        hh, yf = 0.00122 * max(0.22, 1.0 - 0.72 * u * u), _boss_dome_y(x, 0.0) - 0.0026
        rows_s.append([bm_s.verts.new((x, y, z)) for y, z in ((yf, zc - hh), (yf, zc + hh), (yf - 0.0035, zc + hh), (yf - 0.0035, zc - hh))])
    _grid_faces(bm_s, rows_s, True, False); bm_s.faces.new(rows_s[0][::-1]); bm_s.faces.new(rows_s[-1]); bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    seam = _finish_mesh("HornPad_Seam_Crack", bm_s, m_seam, col, wroot, shadow=False)
    SA.keyframe_visibility(seam, [(1, f_1ae), (f_4a0, f_4b0 + 40), (f_lp0, total_frames)], total_frames)
    if m_seam.use_nodes and m_seam.node_tree:
        vn = m_seam.node_tree.nodes.get("HubSeam_Amp")
        sock = vn.outputs[0] if vn is not None else next((n.inputs.get("Emission Strength") for n in m_seam.node_tree.nodes if n.inputs.get("Emission Strength") and not n.inputs["Emission Strength"].is_linked), None)
        if sock is not None:
            for f, v in ((1, 4.5), (C.EV["hook_seam_glow"], 11.5), (f_1ae, 9.0), (f_1ae + 1, 0.0), (f_4a0, 7.5), (f_4a0 + 55, 15.0), (f_4b0 + 12, 16.0), (f_4b0 + 40, 0.0), (f_lp0, 4.5), (total_frames, 4.5)):
                sock.default_value = v; sock.keyframe_insert("default_value", frame=f)

    ld = bpy.data.lights.new("Hub_Crack_Light", type="POINT"); ld.color, ld.shadow_soft_size = (1.0, 0.35, 0.055), 0.009
    if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature = True, 2400.0
    lobj = bpy.data.objects.new("Hub_Crack_Light", ld); lobj.parent, lobj.location = wroot, (0.0, 0.0485, 0.0); col.objects.link(lobj)
    for f, w in ((1, 0.0), (20, 10.0), (50, 21.0), (f_1ae, 28.0), (f_1ae + 1, 0.0), (f_4a0, 16.0), (f_4a0 + 55, 32.0), (f_4b0 + 10, 38.0), (f_4b0 + 40, 35.0), (f_4b0 + 41, 0.0), (total_frames, 0.0)):
        ld.energy = w; ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld, interp="CONSTANT", frames=(f_1ae, f_4b0 + 40), data_paths=("energy",))
    return flap_up, flap_lo, seam, emblems[0], emblems[1], lobj

def _airbag_pt(theta: float, phi: float, wrk: float) -> tuple[float, float, float]:
    """Tethered Nylon-66 pillow (0.42 x 0.38 x 0.24m) with center dimple, creases & 2 rear vent recesses."""
    rx, ry, rz = BAG_RADII; st, ct = math.sin(theta), math.cos(theta)
    tether, stitch, eq = 0.28 * math.exp(-(st / 0.25) ** 2), 0.005 * math.exp(-((st - 0.25) / 0.045) ** 2), 0.003 * math.exp(-((theta - math.pi * 0.5) / 0.065) ** 2)
    rip = (0.0015 + 0.0045 * wrk) * math.sin(10.0 * phi) * (st * st) + (0.0008 + 0.0025 * wrk) * math.sin(18.0 * phi + 0.8) * st
    sag_z = -0.055 * wrk * max(0.0, -math.sin(phi)) * st - 0.025 * wrk * (1.0 - abs(ct))
    x, z = (rx * st + eq + rip) * math.cos(phi), (rz * st + eq + rip) * math.sin(phi) + sag_z
    y = ry * ct * (1.0 - tether) + (stitch if ct >= 0.0 else -stitch) - (0.048 * wrk * math.exp(-(st / 0.48) ** 2) if wrk > 0.01 and ct > 0.25 else 0.0)
    if ct < 0.05:
        for (vx, vy, vz), (nx, ny, nz) in VENT_SPECS:
            d = math.sqrt((x - vx) ** 2 + (y - vy) ** 2 + (z - vz) ** 2)
            if d < 0.044:
                dep = 0.022 * C.smoothstep(0.042, 0.026, d); x, y, z = x - nx * dep, y - ny * dep, z - nz * dep
    return (x, y, z)

def _build_airbag(col: Any, mats: dict[str, Any], stage1: Any, total_frames: int) -> tuple[Any, list[Any], list[Any]]:
    """Cabin-centered Nylon-66 pillow (Z_top=1.23m) + 2 dark rear vent orifices + stitched seam rings."""
    m_bag = _get_mat(mats, "Airbag_Nylon", (0.84, 0.83, 0.79, 1.0), rough=0.76)
    m_st = mats.get("Seatbelt_Webbing") or _get_mat(mats, "Seatbelt_Webbing", (0.04, 0.045, 0.052, 1.0), rough=0.82)
    m_dk = _get_mat(mats, "Vent_Orifice_Dark", (0.003, 0.003, 0.004, 1.0), rough=0.96, spec=0.02)
    nu, nv, bm = 64, 34, bmesh.new()
    grid = [[bm.verts.new(_airbag_pt(max(0.02, min(math.pi - 0.02, math.pi * iv / nv)), 2.0 * math.pi * iu / nu, 0.0)) for iu in range(nu)] for iv in range(nv + 1)]
    _grid_faces(bm, grid, True, False); bm.faces.new(grid[0][::-1]); bm.faces.new(grid[nv])
    bag = _finish_mesh("Hero_Airbag_Nylon66", bm, m_bag, col, stage1, loc=AIRBAG_CENTER, rot=(WHEEL_TILT_RAD, 0.0, 0.0))
    bag.shape_key_add(name="Basis", from_mix=False); sk = bag.shape_key_add(name="Wrinkle_Crease", from_mix=False)
    for iv in range(nv + 1):
        th = max(0.02, min(math.pi - 0.02, math.pi * iv / nv))
        for iu in range(nu): sk.data[iv * nu + iu].co = Vector(_airbag_pt(th, 2.0 * math.pi * iu / nu, 1.0))

    # Pleated Nylon-66 fabric throat anchoring airbag directly into the split steering-wheel hub (ZERO floating!)
    bm_nk, nk_rows = bmesh.new(), []
    for ir in range(8):
        u = ir / 7.0; yk = C.lerp(-0.19, -0.05, u); rk = C.lerp(0.056, 0.135, u ** 0.78)
        nk_rows.append([bm_nk.verts.new(((rk + 0.004 * math.sin(12 * 2 * math.pi * k / 28)) * math.cos(2 * math.pi * k / 28), yk, (rk * 0.90 + 0.004 * math.sin(12 * 2 * math.pi * k / 28)) * math.sin(2 * math.pi * k / 28))) for k in range(28)])
    _grid_faces(bm_nk, nk_rows, True, False)
    neck = _finish_mesh("Airbag_Hub_Throat", bm_nk, m_bag, col, bag)
    vent_objs, seam_objs = [neck], []
    for idx, (pos, nrm) in enumerate(VENT_SPECS):
        tx, ty, nz = _vent_basis(nrm); p0 = Vector(pos)
        bm_g, r_g, bm_b, bt, bb = bmesh.new(), [], bmesh.new(), [], []
        for i in range(30):
            a = 2.0 * math.pi * i / 30; rd = tx * math.cos(a) + ty * math.sin(a)
            r_g.append([bm_g.verts.new(p0 + rd * r + nz * dz) for r, dz in ((0.031, -0.003), (0.033, 0.0045), (0.041, 0.0035), (0.043, -0.0035))])
            bt.append(bm_b.verts.new(p0 + rd * 0.032 + nz * 0.0005)); bb.append(bm_b.verts.new(p0 + rd * 0.030 - nz * 0.026))
        _grid_faces(bm_g, r_g, True, True); vent_objs.append(_finish_mesh(f"Airbag_Vent_Grommet_{idx}", bm_g, m_st, col, bag))
        _grid_faces(bm_b, [bt, bb], True, False); bm_b.faces.new(bb); bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
        vent_objs.append(_finish_mesh(f"Airbag_Vent_Bore_{idx}", bm_b, m_dk, col, bag))

    for nm, rx, rz, yc, rt in (("Airbag_Perimeter_Seam", 0.208, 0.188, 0.0, 0.0035), ("Airbag_Tether_Seam", 0.052, 0.048, 0.105, 0.0030)):
        bm_r, rgs = bmesh.new(), []
        for i in range(60):
            a = 2.0 * math.pi * i / 60; ca, sa, sb = math.cos(a), math.sin(a), 1.0 + 0.14 * math.sin(90.0 * a)
            rgs.append([bm_r.verts.new((rx * ca + rt * sb * math.cos(2 * math.pi * j / 8) * ca, yc + rt * sb * math.sin(2 * math.pi * j / 8), rz * sa + rt * sb * math.cos(2 * math.pi * j / 8) * sa)) for j in range(8)])
        _grid_faces(bm_r, rgs, True, True); seam_objs.append(_finish_mesh(nm, bm_r, m_st, col, bag))

    f_4b0, f_nv, f_rew, f_vo, f_b5e, f_lp0 = C.SUBSHOTS["4B_200mph_blast"][0], C.EV["no_vent_hit"], C.EV["rewind_flash"], C.EV["vent_open"], C.BEATS["B5"][1], C.SUBSHOTS["6B_loop_return"][0]
    for f in SA.collect_adaptive_keyframes(total_frames, C.HARD_CUT_PRE_FRAMES, base_step=5, dense_windows=((f_4b0 - 5, f_4b0 + 65), (f_nv - 5, f_nv + 20), (f_vo - 20, f_vo + 20))):
        infl = C.airbag_inflation_at(f)
        s_xz, s_y, yc = (C.lerp(0.14, 1.0, max(0.0, infl) ** 0.55), C.lerp(0.12, 1.0, infl), C.lerp(-0.18, AIRBAG_CENTER[1], max(0.0, infl) ** 0.75)) if f <= f_4b0 + 65 else (C.lerp(0.76, 1.0, infl), C.lerp(0.38, 1.0, infl), C.lerp(-0.04, AIRBAG_CENTER[1], infl))
        bag.location, bag.scale = (AIRBAG_CENTER[0], yc, AIRBAG_CENTER[2]), (s_xz, s_y, s_xz)
        bag.keyframe_insert("location", frame=f); bag.keyframe_insert("scale", frame=f)
        sk.value = 0.85 if f < f_4b0 + 10 else (C.lerp(0.85, 0.06, C.smoothstep(f_4b0 + 10, f_4b0 + 50, f)) if f <= f_rew - 18 else (0.14 if f <= f_vo else C.lerp(0.14, 0.88, C.smoothstep(f_vo, f_b5e + 20, f))))
        sk.keyframe_insert("value", frame=f)
    for o in (bag, neck, *seam_objs): SA.keyframe_visibility(o, [(925, f_lp0 - 1)], total_frames)
    for o in vent_objs[1:]: SA.keyframe_visibility(o, [(f_vo, f_lp0 - 1)], total_frames)
    return bag, vent_objs, seam_objs

def _build_beat5_vfx(col: Any, mats: dict[str, Any], stage1: Any, bag: Any, total_frames: int) -> tuple[list[Any], Any, list[Any], list[Any]]:
    """Beat 5 Twist: 3 crimson G-force shockwaves at contact, 2 balanced cyan rear-vent N2 plumes & arrows."""
    f_nv, f_rew, f_vo, f_pc, f_b5e = C.EV["no_vent_hit"], C.EV["rewind_flash"], C.EV["vent_open"], C.EV["pillow_cushion"], C.BEATS["B5"][1]
    m_crim = _get_mat(mats, "Shockwave_Crimson", (1.0, 0.08, 0.06, 1.0), rough=0.20, emit=9.0, alpha=0.88)
    m_gas = _get_mat(mats, "Nitrogen_Gas", (0.68, 0.94, 1.0, 1.0), rough=0.35, emit=4.2, alpha=0.40)
    m_arr = _get_mat(mats, "Vent_Arrow_Cyan", (0.20, 0.88, 1.0, 1.0), rough=0.25, emit=4.8, alpha=0.94)
    shocks = []
    for idx, kl in enumerate((((f_nv - 5, 0.25), (f_nv, 0.65), (f_nv + 30, 1.10), (f_rew - 18, 1.28)), ((f_nv - 5, 0.42), (f_nv, 1.05), (f_nv + 30, 1.50), (f_rew - 18, 1.68)), ((f_nv - 5, 0.60), (f_nv, 1.48), (f_nv + 30, 1.92), (f_rew - 18, 2.05)))):
        r = _make_torus(f"Shockwave_Crimson_{idx}", 0.095, 0.0048, 48, 12, m_crim, col, stage1, loc=(-0.38, 0.04, 1.10), rot=(math.radians(12.0), 0.0, math.radians(-18.0)), y_scale=1.35, shadow=False)
        _key_vec(r, "scale", tuple((f, (sc, 1.0, sc)) for f, sc in kl)); SA.keyframe_visibility(r, [(f_nv - 5, f_rew - 18)], total_frames); shocks.append(r)

    flash = None

    plumes, arrows, cam_dir = [], [], Vector((-0.96, -0.25, 0.12)).normalized()
    for idx, (pos, nrm) in enumerate(VENT_SPECS):
        tx, ty, nz = _vent_basis(nrm); p0, sgn = Vector(pos), (1.0 if idx == 0 else -1.0)
        bm_p = bmesh.new()
        for r0, r1, ln in ((0.013, 0.030, 0.20), (0.019, 0.046, 0.25)):
            rows = [[bm_p.verts.new(nz * (ln * ir / 11) + Vector((-0.04, -0.08, 0.022 * sgn)) * ((ir / 11) ** 2) + (tx * math.cos(2 * math.pi * k / 28) + ty * math.sin(2 * math.pi * k / 28)) * (r0 + (r1 - r0) * ((ir / 11) ** 0.85) + 0.008 * (ir / 11) * math.sin(10 * math.pi * k / 28))) for k in range(28)] for ir in range(12)]
            _grid_faces(bm_p, rows, True, False)
        plume = _finish_mesh(f"RearVent_Plume_{idx}", bm_p, m_gas, col, bag, loc=pos, shadow=False)
        _key_vec(plume, "scale", ((f_vo, (0.20, 0.15, 0.20)), (f_vo + 25, (1.05, 1.08, 1.05)), (f_pc, (1.08, 1.12, 1.08)), (f_b5e - 45, (0.85, 0.78, 0.85)), (f_b5e, (0.28, 0.20, 0.28))))
        SA.keyframe_visibility(plume, [(f_vo, f_b5e)], total_frames); plumes.append(plume)

        bm_a, strip = bmesh.new(), []
        cpts = [nz * (0.015 + 0.15 * (i / 14)) + Vector((-0.085, -0.21, 0.04 * sgn)) * ((i / 14) ** 1.35) for i in range(15)]
        for i, pt in enumerate(cpts):
            u = i / 14; side = (cpts[min(14, i + 1)] - cpts[max(0, i - 1)]).normalized().cross(cam_dir).normalized()
            hw = 0.011 if u < 0.72 else 0.029 * max(0.03, 1.0 - (u - 0.72) / 0.28)
            strip.append((bm_a.verts.new(pt - side * hw), bm_a.verts.new(pt + side * hw)))
        for i in range(14): bm_a.faces.new((strip[i][0], strip[i + 1][0], strip[i + 1][1], strip[i][1]))
        bmesh.ops.solidify(bm_a, geom=bm_a.faces[:], thickness=0.0065); bmesh.ops.recalc_face_normals(bm_a, faces=bm_a.faces)
        arr = _finish_mesh(f"RearVent_Arrow_{idx}", bm_a, m_arr, col, bag, loc=pos, shadow=False)
        for f, sc, sh in ((f_vo, 0.22, 0.0), (f_vo + 35, 1.05, 0.015), (f_pc, 1.08, 0.030), (f_b5e - 40, 0.90, 0.045), (f_b5e, 0.30, 0.060)):
            arr.scale, arr.location = (sc, sc, sc), tuple(p0 + nz * sh); arr.keyframe_insert("scale", frame=f); arr.keyframe_insert("location", frame=f)
        SA.keyframe_visibility(arr, [(f_vo, f_b5e)], total_frames); arrows.append(arr)
    return shocks, flash, plumes, arrows

def _build_powder_burst(col: Any, mats: dict[str, Any], wroot: Any, total_frames: int) -> tuple[Any, list[Any]]:
    """Compact hub powder puff (4B ONLY -> zero Beat 5/6 washout) + 45 sunlit dust motes."""
    f_4b0, f_b4e, f_lp0 = C.SUBSHOTS["4B_200mph_blast"][0], C.BEATS["B4"][1], C.SUBSHOTS["6B_loop_return"][0]
    m_pow = _get_mat(mats, "Cornstarch_Powder", (0.94, 0.93, 0.89, 1.0), rough=0.92, emit=0.40, alpha=0.22)
    m_mote = mats.get("Cornstarch_Mote") or _get_mat(mats, "Cornstarch_Mote", (0.96, 0.94, 0.89, 1.0), rough=0.72, emit=0.35, alpha=0.72)
    bm_h = bmesh.new(); bmesh.ops.create_icosphere(bm_h, subdivisions=3, radius=0.14)
    for v in bm_h.verts:
        p = v.co; n = 0.92 + 0.14 * math.sin(p.x * 22.0) * math.cos(p.z * 20.0) + 0.08 * math.sin(p.y * 24.0)
        v.co = Vector((p.x * n, p.y * n * 0.82, p.z * n))
    halo = _finish_mesh("Powder_Halo_Cloud", bm_h, m_pow, col, wroot, loc=(0.0, 0.08, 0.0), shadow=False)
    for f, sc, ly in ((f_4b0, 0.14, 0.05), (f_4b0 + 30, 0.95, 0.10), (f_4b0 + 85, 1.00, 0.12), (f_b4e - 65, 0.88, 0.13), (f_b4e - 10, 0.42, 0.14)):
        halo.scale, halo.location = (sc, sc * 0.85, sc), (0.0, ly, 0.0); halo.keyframe_insert("scale", frame=f); halo.keyframe_insert("location", frame=f)
    SA.keyframe_visibility(halo, [(f_4b0, f_b4e - 10)], total_frames)

    bm_m = bmesh.new(); bmesh.ops.create_icosphere(bm_m, subdivisions=1, radius=0.0028)
    mote_mesh = bpy.data.meshes.new("Powder_Mote_Mesh"); mote_mesh.materials.append(m_mote); bm_m.to_mesh(mote_mesh); bm_m.free()
    rng, motes = random.Random(202611), []
    for i in range(45):
        ang, rad, fwd = i * 2.3999632 + rng.uniform(-0.15, 0.15), rng.uniform(0.11, 0.30), rng.uniform(0.06, 0.28)
        dx, dy, dz, sc = rad * math.cos(ang), fwd, min(0.20, rad * math.sin(ang)), rng.uniform(0.65, 1.55)
        mote = bpy.data.objects.new(f"Powder_Mote_{i:02d}", mote_mesh); mote.parent, mote.visible_shadow, mote.scale = wroot, False, (sc, sc, sc); col.objects.link(mote)
        _key_vec(mote, "location", tuple((f, (dx * u, 0.05 + dy * u, dz * u + dz0)) for f, u, dz0 in ((f_4b0, 0.05, 0.0), (f_4b0 + 35, 0.62, 0.01), (f_4b0 + 170, 0.84, 0.025), (f_lp0 - 250, 0.96, 0.04), (f_lp0 - 1, 1.04, 0.055))))
        SA.keyframe_visibility(mote, [(f_4b0, f_lp0 - 1)], total_frames); motes.append(mote)
    return halo, motes

def build_hero_wheel_and_airbag(col: Any, mats: dict[str, Any], roots: dict[str, Any], total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """Assemble 0.38m wheel, split chrome horn boss, tethered cabin-fit airbag, Beat 5 VFX & dust motes."""
    stage1 = roots.get("stage1")
    wroot, wheel_asset = _build_steering_wheel(col, mats, stage1)
    flap_up, flap_lo, seam, emb_up, emb_lo, hub_light = _build_horn_pad(col, mats, wroot, total_frames)
    airbag, vent_collars, seam_rings = _build_airbag(col, mats, stage1, total_frames)
    shocks, flash, plumes, arrows = _build_beat5_vfx(col, mats, stage1, airbag, total_frames)
    halo, motes = _build_powder_burst(col, mats, wroot, total_frames)
    return {"wheel_root": wroot, "wheel_asset": wheel_asset, "flap_upper": flap_up, "flap_lower": flap_lo,
            "emblem_upper": emb_up, "emblem_lower": emb_lo, "seam_crack": seam, "hub_light": hub_light,
            "airbag": airbag, "vent_collars": vent_collars, "seam_rings": seam_rings, "shockwaves": shocks,
            "rewind_flash": flash, "vent_plumes": plumes, "vent_arrows": arrows, "powder_halo": halo, "powder_motes": motes}
