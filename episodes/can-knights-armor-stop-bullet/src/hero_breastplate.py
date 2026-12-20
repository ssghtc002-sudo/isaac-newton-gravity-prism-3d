"""hero_breastplate.py — V4 Smooth Fluted Gothic Breastplate (WEIGHTED_NORMAL + SUBSURF Cutaway), Layered Gambeson & Pure Surface Shockwave (<= 270 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import armor_contract as C  # noqa: E402
import hero_armor_rigging as RIG  # noqa: E402
import studio_animation as SA  # noqa: E402


def _orient_shell_normals_neg_x(bm: Any) -> None:
    """Explicitly orient every face normal of front shell strictly toward -X so Solidify(-1.0) extrudes +X inward."""
    bm.normal_update()
    for f in bm.faces:
        if f.normal.x > 0.0:
            f.normal_flip()
    bm.normal_update()


def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    _orient_shell_normals_neg_x(bm)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _breastplate_surface_pt(u_y: float, v_z: float, x_bias: float = 0.0, include_flutes: bool = True) -> tuple[float, float, float]:
    """Parametric sculpted Gothic/Maximilian steel breastplate (`z_origin=-0.265` below waist -> ZERO lower-abdomen kinks!)."""
    z_base = C.lerp(C.PLATE_Z0, C.PLATE_Z1, v_z)
    y = u_y * RIG.plate_half_width(v_z)

    neck_dip = -0.044 * (1.0 - min(1.0, abs(u_y) * 1.50) ** 2) * C.smoothstep(0.80, 1.0, v_z)
    waist_v = -0.026 * (1.0 - min(1.0, abs(u_y) * 1.38) ** 2) * (1.0 - C.smoothstep(0.0, 0.24, v_z))
    z = z_base + neck_dip + waist_v
    x = C.plate_outer_x(y, z) + x_bias

    if include_flutes:
        ay = abs(y)
        flute_env = (
            C.smoothstep(0.022, 0.052, ay)
            * (1.0 - C.smoothstep(0.84, 0.96, abs(u_y)))
            * C.smoothstep(0.08, 0.24, v_z)
            * (1.0 - C.smoothstep(0.80, 0.94, v_z))
        )
        # Pole placed cleanly below waist hem (z + 0.265 >= +0.095 everywhere) for silky smooth diverging Gothic V-flutes!
        ang_fan = math.atan2(ay, max(0.06, z + 0.265))
        x += -0.0028 * flute_env * math.sin(ang_fan * 26.0)

        e_arm = C.smoothstep(0.88, 1.0, abs(u_y))
        e_neck = C.smoothstep(0.91, 1.0, v_z)
        e_waist = 1.0 - C.smoothstep(0.0, 0.07, v_z)
        x -= 0.0064 * (max(e_arm, e_neck, e_waist) ** 1.45)
    return (x, y, z)


def _add_dent_shapekeys(obj: Any, include_flex: bool) -> None:
    obj.shape_key_add(name="Basis", from_mix=False)
    sk_dent = obj.shape_key_add(name="ProofDent", from_mix=False)
    sk_flex = obj.shape_key_add(name="DentFlexPulse", from_mix=False) if include_flex else None
    for idx, v in enumerate(sk_dent.data):
        r = math.hypot(v.co.y, v.co.z)
        v.co.x += C.dent_displacement_x(r, 1.0, 0.0)
        if sk_flex is not None:
            sk_flex.data[idx].co.x += C.dent_displacement_x(r, 0.0, 1.0)
    kfs = sorted(set(
        list(range(1, C.TOTAL_FRAMES + 1, 6))
        + [1, 191, 192, 220, 265, 325, 336, 840, 841, 872, 892, 916, 946, 995, 1055, 1061, C.TOTAL_FRAMES]
    ))
    for f in kfs:
        sk_dent.value = C.steel_dent_factor(f)
        sk_dent.keyframe_insert("value", frame=f)
        if sk_flex is not None:
            sk_flex.value = C.steel_dent_flex_pulse(f)
            sk_flex.keyframe_insert("value", frame=f)


def _cluster_param(i: int, n: int, center: float = 0.467, strength: float = 0.42) -> float:
    """Smooth monotone parameter clustering denser near dent apex while keeping lower V-flutes dense."""
    v = i / float(n - 1)
    lin = 1.0 - strength
    if v < center:
        s = (center - v) / max(1e-6, center)
        return center - center * (lin * s + strength * s * s)
    s = (v - center) / max(1e-6, 1.0 - center)
    return center + (1.0 - center) * (lin * s + strength * s * s)


def _build_breastplate_shell(name: str, mats: list[Any], col: Any, plate_root: Any, cutaway: bool) -> Any:
    """High-density smooth Gothic breastplate (`SUBSURF` parabolic cutaway + `Solidify 3mm` + `Bevel` + `WEIGHTED_NORMAL`)."""
    bm = bmesh.new()
    ny, nz = (76, 96) if cutaway else (88, 96)
    u_min = -0.04 if cutaway else -1.0
    grid = []
    for iz in range(nz):
        vz = _cluster_param(iz, nz, center=0.467, strength=0.44 if cutaway else 0.30)
        row = []
        for iy in range(ny):
            u_raw = _cluster_param(iy, ny, center=0.04 if cutaway else 0.50, strength=0.38 if cutaway else 0.22)
            uy = C.lerp(u_min, 1.0, u_raw)
            row.append(bm.verts.new(_breastplate_surface_pt(uy, vz)))
        grid.append(row)
    for iz in range(nz - 1):
        for iy in range(ny - 1):
            f = bm.faces.new((grid[iz][iy], grid[iz][iy + 1], grid[iz + 1][iy + 1], grid[iz + 1][iy]))
            f.material_index, f.smooth = 0, True

    obj = _finish_mesh(name, bm, mats, col, plate_root)
    if cutaway:
        # Catmull-Clark SUBSURF BEFORE Solidify guarantees a silky continuous parabolic forged dent curve (ZERO V-kink!)
        sub = obj.modifiers.new("ParabolicSmooth", "SUBSURF")
        sub.levels, sub.render_levels = 1, 1
        sub.boundary_smooth = "PRESERVE_CORNERS"
    sol = obj.modifiers.new("WallThickness3mm", "SOLIDIFY")
    sol.thickness, sol.offset, sol.use_rim = C.PLATE_WALL_T, -1.0, True
    if cutaway and len(mats) > 1:
        sol.material_offset_rim = 1
    bev = obj.modifiers.new("MachinedBevel", "BEVEL")
    bev.width, bev.segments, bev.limit_method, bev.angle_limit = 0.0007, 2, "ANGLE", math.radians(38.0)
    wn = obj.modifiers.new("SmoothFluteNormals", "WEIGHTED_NORMAL")
    wn.keep_sharp = False
    _add_dent_shapekeys(obj, include_flex=cutaway)
    return obj


def _build_fauld_and_rivets(col: Any, mats: dict[str, Any], plate_root: Any, cutaway: bool) -> Any:
    """Articulated Gothic waist fauld lames + domed antique-brass perimeter rivets along neck, armscyes & fauld."""
    bm = bmesh.new()
    u_min = -0.04 if cutaway else -1.0
    for lame_i, (z0, z1, x_off) in enumerate(((-0.178, -0.148, -0.0030), (-0.204, -0.173, -0.0056))):
        ny, nz = 40, 6
        grid = []
        for iz in range(nz):
            z = C.lerp(z0, z1, iz / float(nz - 1))
            row = []
            for iy in range(ny):
                uy = C.lerp(u_min, 1.0, iy / float(ny - 1))
                y = uy * (0.140 + 0.008 * lame_i)
                wv = -0.014 * (1.0 - min(1.0, abs(uy) * 1.4) ** 2)
                row.append(bm.verts.new((C.plate_outer_x(y, z + wv) + x_off, y, z + wv)))
            grid.append(row)
        for iz in range(nz - 1):
            for iy in range(ny - 1):
                f = bm.faces.new((grid[iz][iy], grid[iz][iy + 1], grid[iz + 1][iy + 1], grid[iz + 1][iy]))
                f.material_index, f.smooth = 0, True

    rivet_pts: list[tuple[float, float, float]] = []
    for vz in (0.12, 0.28, 0.44, 0.62, 0.78, 0.90):
        for sgn in (-1.0, 1.0):
            if cutaway and sgn < 0.0:
                continue
            rivet_pts.append(_breastplate_surface_pt(sgn * 0.91, vz, x_bias=-0.0022))
    for uy in (-0.70, -0.38, 0.0, 0.38, 0.70):
        if cutaway and uy < -0.02:
            continue
        rivet_pts.append(_breastplate_surface_pt(uy, 0.93, x_bias=-0.0022))
        rx2, ry2, rz2 = _breastplate_surface_pt(uy, 0.04, x_bias=-0.0045)
        rivet_pts.append((rx2, ry2, rz2 - 0.016))
    for rx, ry, rz in rivet_pts:
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.0036)["verts"]
        rset = set(res)
        for v in res:
            v.co = Vector((v.co.x * 0.55 + rx, v.co.y + ry, v.co.z + rz))
        for f in bm.faces:
            if all(v in rset for v in f.verts):
                f.material_index, f.smooth = 2, True

    name = "Hero_Fauld_Cutaway" if cutaway else "Hero_Fauld_Intact"
    obj = _finish_mesh(name, bm, [mats["plate_cut" if cutaway else "plate_intact"], mats["plate_edge"], mats["buckle_brass"]], col, plate_root)
    sol = obj.modifiers.new("FauldThick", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0024, -1.0
    if cutaway:
        sol.material_offset_rim = 1
    return obj


def _build_gambeson_padding(col: Any, mats: dict[str, Any], torso_root: Any, cutaway: bool) -> Any:
    """Cylindrical diamond-quilted dark gambeson with 3-layer UV cross-section & matching steel dent/flex compression."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    ny, nz = (56, 72) if cutaway else (48, 56)
    u_min = -0.04 if cutaway else -1.0
    thick = C.GAMBESON_X1 - C.GAMBESON_X0
    g_out: list[list[Any]] = []
    g_in: list[list[Any]] = []
    is_inner: list[bool] = []

    for iz in range(nz):
        vz = C.lerp(0.03, 0.95, _cluster_param(iz, nz, center=0.467, strength=0.35))
        r_out, r_in = [], []
        for iy in range(ny):
            uy = C.lerp(u_min, 1.0, iy / float(ny - 1))
            px, py, pz = _breastplate_surface_pt(uy * 0.94, vz, x_bias=0.0, include_flutes=False)
            s_arc = math.atan2(py, 0.13 - px) * 0.145
            q_raw = abs(math.sin((s_arc + pz) * 68.9655) * math.sin((s_arc - pz) * 68.9655))
            quilt = 0.0018 * (q_raw ** 0.45)
            r_out.append(bm.verts.new((px + C.GAMBESON_X0 + quilt, py, pz)))
            is_inner.append(False)
            if cutaway:
                r_in.append(bm.verts.new((px + C.GAMBESON_X0 + thick, py, pz)))
                is_inner.append(True)
        g_out.append(r_out)
        if cutaway:
            g_in.append(r_in)

    for iz in range(nz - 1):
        for iy in range(ny - 1):
            f = bm.faces.new((g_out[iz][iy], g_out[iz][iy + 1], g_out[iz + 1][iy + 1], g_out[iz + 1][iy]))
            f.material_index, f.smooth = 0, True
            if cutaway:
                fi = bm.faces.new((g_in[iz][iy], g_in[iz + 1][iy], g_in[iz + 1][iy + 1], g_in[iz][iy + 1]))
                fi.material_index, fi.smooth = 0, True

    if cutaway:
        # Stitch 4 watertight cutaway rims with exact UV.x: 0.0=outer linen -> 0.5=wool batting -> 1.0=inner lining
        rim_strips = [
            [(g_out[iz][0], g_in[iz][0], iz / float(nz - 1)) for iz in range(nz)],
            [(g_out[iz][-1], g_in[iz][-1], iz / float(nz - 1)) for iz in reversed(range(nz))],
            [(g_out[0][iy], g_in[0][iy], iy / float(ny - 1)) for iy in reversed(range(ny))],
            [(g_out[-1][iy], g_in[-1][iy], iy / float(ny - 1)) for iy in range(ny)],
        ]
        for strip in rim_strips:
            for k in range(len(strip) - 1):
                o0, i0, v0 = strip[k]
                o1, i1, v1 = strip[k + 1]
                fr = bm.faces.new((o0, i0, i1, o1))
                fr.material_index, fr.smooth = 1, True
                for lp, uvc in zip(fr.loops, ((0.0, v0), (1.0, v0), (1.0, v1), (0.0, v1))):
                    lp[uv_l].uv = uvc

    name = "Hero_Gambeson_Cutaway" if cutaway else "Hero_Gambeson_Intact"
    g_mats = [mats["gambeson"], mats["gambeson_core"]] if cutaway else [mats["gambeson"]]
    if cutaway:
        mesh = bpy.data.meshes.new(f"{name}_Mesh")
        for m in g_mats:
            mesh.materials.append(m)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        obj.parent = torso_root
        col.objects.link(obj)
    else:
        obj = _finish_mesh(name, bm, g_mats, col, torso_root)
        sol = obj.modifiers.new("GambesonThick", "SOLIDIFY")
        sol.thickness, sol.offset, sol.use_rim = thick, -1.0, True

    obj.shape_key_add(name="Basis", from_mix=False)
    sk_dent = obj.shape_key_add(name="PadDent", from_mix=False)
    sk_flex = obj.shape_key_add(name="DentFlexSlam", from_mix=False)
    for idx, v in enumerate(sk_dent.data):
        r = math.hypot(v.co.y, v.co.z)
        comp = 0.78 if (cutaway and idx < len(is_inner) and is_inner[idx]) else 1.0
        v.co.x += 0.0134 * comp * math.exp(-((r / 0.032) ** 2.0))
        sk_flex.data[idx].co.x += 0.0072 * comp * math.exp(-((r / 0.048) ** 2.0))
    kfs = sorted(set(
        list(range(1, C.TOTAL_FRAMES + 1, 6))
        + [1, 191, 192, 265, 325, 336, 840, 841, 855, 872, 892, 916, 946, 986, 1055, 1061, C.TOTAL_FRAMES]
    ))
    for f in kfs:
        sk_dent.value = C.steel_dent_factor(f)
        sk_dent.keyframe_insert("value", frame=f)
        sk_flex.value = C.steel_dent_flex_pulse(f)
        sk_flex.keyframe_insert("value", frame=f)
    return obj


def build_hero_breastplate(col: Any, mats: dict[str, Any], roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble V4 Gothic breastplate (pure surface-conformal shockwave, ZERO protruding noodle shell!), faulds, gambeson & rigging."""
    p_intact = _build_breastplate_shell("Hero_Breastplate_Intact", [mats["plate_intact"]], col, roots["plate"], cutaway=False)
    p_cut = _build_breastplate_shell("Hero_Breastplate_Cutaway", [mats["plate_cut"], mats["plate_edge"]], col, roots["plate"], cutaway=True)
    f_intact = _build_fauld_and_rivets(col, mats, roots["plate"], cutaway=False)
    f_cut = _build_fauld_and_rivets(col, mats, roots["plate"], cutaway=True)
    g_intact = _build_gambeson_padding(col, mats, roots["torso"], cutaway=False)
    g_cut = _build_gambeson_padding(col, mats, roots["torso"], cutaway=True)
    tunic, backp = RIG.build_clothed_torso_and_backplate(col, mats, roots["plate"], roots["torso"])
    straps = RIG.build_contoured_straps_and_buckles(col, mats, roots["plate"])

    intact_wins, cut_wins = [(1, 840), (1061, C.TOTAL_FRAMES)], [(841, 1060)]
    for obj in (p_intact, f_intact, g_intact):
        SA.keyframe_visibility(obj, intact_wins, total_frames=C.TOTAL_FRAMES)
    for obj in (p_cut, f_cut, g_cut):
        SA.keyframe_visibility(obj, cut_wins, total_frames=C.TOTAL_FRAMES)

    vn = mats["val_nodes"]
    kfs = sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 6)) + [1, 192, 199, 200, 238, 318, 325, 444, 456, 534, 840, 841, 1060, 1061, 1084, C.TOTAL_FRAMES]))
    for f in kfs:
        sp, si, xr, dm = C.shockwave_progress(f), C.shockwave_intensity(f), C.xray_window_factor(f), C.steel_dent_factor(f)
        vn["ripple_prog"].outputs[0].default_value = sp
        vn["ripple_prog"].outputs[0].keyframe_insert("default_value", frame=f)
        vn["ripple_int"].outputs[0].default_value = si
        vn["ripple_int"].outputs[0].keyframe_insert("default_value", frame=f)
        for kd in ("plate_dent_smear", "cut_dent_smear"):
            vn[kd].outputs[0].default_value = dm
            vn[kd].outputs[0].keyframe_insert("default_value", frame=f)
        for kx in ("plate_xray_win", "gambeson_xray_win"):
            vn[kx].outputs[0].default_value = xr
            vn[kx].outputs[0].keyframe_insert("default_value", frame=f)

    return {
        "plate_intact": p_intact, "plate_cutaway": p_cut,
        "fauld_intact": f_intact, "fauld_cutaway": f_cut, "backplate": backp,
        "gambeson_intact": g_intact, "gambeson_cutaway": g_cut, "tunic": tunic, "straps": straps,
    }
