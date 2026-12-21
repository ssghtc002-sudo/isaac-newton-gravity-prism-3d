"""hero_tp_cutaways.py — Smooth Curved 1-Ply & Quilted 2-Ply Cutaways + White Wall-Clamped Deflecting Sheets (<= 340 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_tp_rolls as R  # noqa: E402
import studio_animation as SA  # noqa: E402
import tp_contract as C  # noqa: E402

N_ARC, N_RINGS_1PLY, N_RINGS_2PLY = 36, 18, 8  # 72 full-circle radial segs (>= 48), 18 tight 1-ply rings, 8 wavy 2-ply rings
Z_LEVELS: list[float] = (
    [C.lerp(-C.ROLL_HALF_H, -0.024, i / 6.0) for i in range(6)]
    + [C.lerp(-0.024, 0.024, i / 22.0) for i in range(22)]
    + [C.lerp(0.024, C.ROLL_HALF_H, i / 6.0) for i in range(7)]
)
N_Z = len(Z_LEVELS) - 1  # 34 clustered Z segments (~2.1mm across bore zone)
L2_PAPER_R_MIN = C.ROLL_CORE_R + 0.0032  # 0.0242m: strict +3.2mm clearance outside 0.0210m core (ZERO core poke-through!)


def _keyframe_shader_val(mat: bpy.types.Material, node_name: str, keys: list[tuple[int, float]]) -> None:
    nt = mat.node_tree
    nd = nt.nodes.get(node_name)
    if nd is None:
        return
    ad = getattr(nt, "animation_data", None)
    if ad is not None and ad.action is not None:
        tok = f'nodes["{node_name}"].outputs[0].default_value'
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if fc.data_path == tok:
                for kp in reversed(list(fc.keyframe_points)):
                    fc.keyframe_points.remove(kp, fast=True)
                fc.update()
    for fr, val in keys:
        nd.outputs[0].default_value = float(val)
        nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    ad = getattr(nt, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"


def _ensure_hl_1ply_mat(mats: dict[str, Any]) -> bpy.types.Material:
    """Use `tp_1ply_cutaway` (2K Paper001 PBR + HL_1Ply): preserve locked f=510 (0.34), warm amber 0.92-1.0 across f=900..1130."""
    mat = mats.get("tp_1ply_cutaway") or mats.get("HL_1Ply")
    if mat is None:
        mat = bpy.data.materials.new("Mat_Cutaway_HL_1Ply")
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf, hl, mul = nt.nodes["Principled BSDF"], nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeMath")
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.95, 0.94, 0.91, 1.0), 0.82
        bsdf.inputs["Emission Color"].default_value = (1.00, 0.56, 0.08, 1.0)
        hl.name, hl.outputs[0].default_value, mul.operation, mul.inputs[1].default_value = "HL_1Ply", 0.0, "MULTIPLY", 1.35
        nt.links.new(hl.outputs[0], mul.inputs[0])
        nt.links.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
    frames = sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 6)) + [420, 510, 622, 894, 900, 920, 1050, 1120, 1130, 1142, C.TOTAL_FRAMES]))
    keys: list[tuple[int, float]] = []
    for f in frames:
        hw = C.highlight_weights_at(float(f))
        w = 0.0 if f < 420 else (max(hw["single_ply"], 0.34) if f <= 894 else (0.16 if f > 1138 else (C.lerp(0.34, 0.92, (f - 894.0) / 6.0) if f < 900 else 0.92 + 0.08 * C.smoothstep(900.0, 920.0, float(f)) * (1.0 - C.smoothstep(1120.0, 1134.0, float(f))))))
        keys.append((f, w))
    _keyframe_shader_val(mat, "HL_1Ply", keys)
    return mat


def _ensure_air_pocket_mat(mats: dict[str, Any]) -> bpy.types.Material:
    """Bold translucent shadow-bypass ice-cyan 2-ply air-pocket glow unmistakably legible in 1050 & 1296."""
    mat = mats.get("air_pocket_glow")
    if mat is None:
        mat = bpy.data.materials.new("Mat_TP_AirPocketGlow_FB")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out, lp = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeLightPath")
        tr, em, hl, mul = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeMath")
        hl.name, em.inputs["Color"].default_value, em.inputs["Strength"].default_value = "HL_2Ply_Air", (0.08, 0.84, 1.0, 1.0), 4.2
        mul.operation, mul.inputs[1].default_value = "MULTIPLY", 0.72
        mx1, mx2 = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
        for a, b in ((hl.outputs[0], mul.inputs[0]), (mul.outputs[0], mx1.inputs["Fac"]), (tr.outputs["BSDF"], mx1.inputs[1]), (em.outputs["Emission"], mx1.inputs[2]),
                     (lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]), (mx1.outputs["Shader"], mx2.inputs[1]), (tr.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], out.inputs["Surface"])):
            nt.links.new(a, b)
    else:
        for nd in mat.node_tree.nodes:
            if nd.type == "EMISSION":
                nd.inputs["Color"].default_value, nd.inputs["Strength"].default_value = (0.08, 0.84, 1.0, 1.0), 4.2
    keys = [(f, max(C.highlight_weights_at(float(f))["two_ply_air"], 0.62 if f <= 1138 else 0.52) if f >= R.LANE2_CUT_START else 0.0) for f in range(1, C.TOTAL_FRAMES + 1, 6)]
    keys.append((C.TOTAL_FRAMES, 0.45))
    _keyframe_shader_val(mat, "HL_2Ply_Air", keys)
    return mat


def _add_half_ring_shell(
    bm: bmesh.types.BMesh, r_in: float, r_out: float, ring_i: int, mat_body: int, mat_cut: int,
    wavy_amp: float = 0.0, r_floor: float | None = None,
) -> None:
    """Watertight 180-deg half-cylinder ring (`Y >= 0`) with 36 arc x 34 clustered Z subdivisions & strict inner radius floor."""
    hh, outer, inner = C.ROLL_HALF_H, [], []
    min_r = r_in if r_floor is None else r_floor
    for z in Z_LEVELS:
        tz = (z + hh) / (2.0 * hh)
        ro_row, ri_row = [], []
        for ia in range(N_ARC + 1):
            th = math.pi * (ia / float(N_ARC))
            ct, st = math.cos(th), math.sin(th)
            wave = wavy_amp * math.sin(tz * 5.0 * math.pi + ring_i * 1.35) * math.cos(th * 6.0 + ring_i * 0.9) if wavy_amp > 0.0 else 0.0
            ri = max(min_r, r_in + wave)
            ro = max(ri + 0.0005, r_out + wave)
            ro_row.append(bm.verts.new((ro * ct, ro * st, z)))
            ri_row.append(bm.verts.new((ri * ct, ri * st, z)))
        outer.append(ro_row)
        inner.append(ri_row)
    for iz in range(N_Z):
        for ia in range(N_ARC):
            fo = bm.faces.new((outer[iz][ia], outer[iz][ia + 1], outer[iz + 1][ia + 1], outer[iz + 1][ia]))
            fi = bm.faces.new((inner[iz][ia + 1], inner[iz][ia], inner[iz + 1][ia], inner[iz + 1][ia + 1]))
            fo.material_index = fi.material_index = mat_body
            fo.smooth = fi.smooth = True
        fc_r = bm.faces.new((inner[iz][0], outer[iz][0], outer[iz + 1][0], inner[iz + 1][0]))
        fc_l = bm.faces.new((outer[iz][N_ARC], inner[iz][N_ARC], inner[iz + 1][N_ARC], outer[iz + 1][N_ARC]))
        fc_r.material_index = fc_l.material_index = mat_cut
        fc_r.smooth = fc_l.smooth = True
    for ia in range(N_ARC):
        ft = bm.faces.new((inner[N_Z][ia], outer[N_Z][ia], outer[N_Z][ia + 1], inner[N_Z][ia + 1]))
        fb = bm.faces.new((outer[0][ia], inner[0][ia], inner[0][ia + 1], outer[0][ia + 1]))
        ft.material_index, fb.material_index, ft.smooth, fb.smooth = mat_cut, mat_body, False, False


def _add_kraft_core(bm: bmesh.types.BMesh, mat_core: int) -> None:
    """Identical clean 1.2mm-wall spiral-wound kraft cardboard half-core (`0.0208..0.0220m`) shared by Lane 1 & Lane 2."""
    _add_half_ring_shell(bm, R.CORE_INNER_R, R.CORE_OUTER_R, 0, mat_core, mat_core, 0.0, R.CORE_INNER_R)


def _add_air_pocket_strips(bm: bmesh.types.BMesh, r0: float, r1: float, mat_idx: int) -> None:
    """Luminous cyan 2-ply cavity ribbons strictly at `r >= L2_PAPER_R_MIN` on BOTH front cut face AND top spiral cap."""
    r0_c = max(L2_PAPER_R_MIN, r0)
    r1_c = max(r0_c + 0.0004, r1)
    hh, zt, n_t = C.ROLL_HALF_H - 0.0012, C.ROLL_HALF_H - 0.0004, 24
    for sx in (-1.0, 1.0):
        xa, xb = (sx * r0_c, sx * r1_c) if (sx * r0_c < sx * r1_c) else (sx * r1_c, sx * r0_c)
        f = bm.faces.new([bm.verts.new((xa, 0.0008, -hh)), bm.verts.new((xb, 0.0008, -hh)), bm.verts.new((xb, 0.0008, hh)), bm.verts.new((xa, 0.0008, hh))])
        f.material_index, f.smooth = mat_idx, False
    v_in = [bm.verts.new((r0_c * math.cos(math.pi * i / n_t), r0_c * math.sin(math.pi * i / n_t), zt)) for i in range(n_t + 1)]
    v_out = [bm.verts.new((r1_c * math.cos(math.pi * i / n_t), r1_c * math.sin(math.pi * i / n_t), zt)) for i in range(n_t + 1)]
    for i in range(n_t):
        ft = bm.faces.new((v_in[i], v_out[i], v_out[i + 1], v_in[i + 1]))
        ft.material_index, ft.smooth = mat_idx, True


def _apply_bore_side(obj: bpy.types.Object, sk: Any, side: int, lane: int, r_out: float, stop_lx: float | None = None) -> None:
    """Smooth semicircular curved bore tunnel with ragged fiber rim (ZERO core clipping on Lane 2)."""
    bore_r = 0.0168
    for i, v in enumerate(obj.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        az = abs(z)
        if not ((x <= 0.001) if side < 0 else (x >= -0.001)):
            sk.data[i].co = Vector((x, y, z))
            continue
        is_paper = math.hypot(x, y) >= (L2_PAPER_R_MIN - 0.0003 if lane == 2 else R.CORE_OUTER_R - 0.0004)
        if side > 0 and stop_lx is not None:
            if x <= stop_lx + 0.026 and az < bore_r * 1.15 and y < 0.020:
                uz = min(1.0, az / (bore_r * 1.15))
                w = math.sqrt(max(0.0, 1.0 - uz * uz)) * C.smoothstep(stop_lx + 0.026, R.CORE_OUTER_R, x) * C.smoothstep(0.020, 0.0, y)
                rag = 0.0011 * math.sin(x * 240.0 + z * 310.0) + 0.0007 * math.cos(x * 410.0 - z * 220.0)
                sk.data[i].co = Vector((x + (0.0045 * w if is_paper else 0.0), y + (0.0135 + rag) * w, z * (1.0 + 0.10 * w)))
            elif x > stop_lx + 0.010 and az < 0.036:
                sk.data[i].co = Vector((x + 0.0115 * C.smoothstep(0.036, 0.0, az) * C.smoothstep(stop_lx + 0.010, r_out, x), y, z))
            else:
                sk.data[i].co = Vector((x, y, z))
        elif az < bore_r and y < 0.020:
            uz = min(1.0, az / bore_r)
            uy = C.smoothstep(0.020, 0.0, y)
            w, rim_band = math.sqrt(max(0.0, 1.0 - uz * uz)) * uy, 4.0 * uz * (1.0 - uz)
            rag = (0.0015 * math.sin(x * 230.0 + z * 340.0) + 0.0009 * math.cos(x * 460.0 - z * 210.0)) * (0.35 + 0.65 * rim_band)
            dx = 0.0038 * w if (is_paper and abs(x) > R.CORE_OUTER_R + (0.0060 if lane == 2 else 0.0040)) else 0.0
            nx = min(x + dx, -L2_PAPER_R_MIN) if (lane == 2 and is_paper and side < 0) else (x + dx)
            sk.data[i].co = Vector((nx, y + (0.0155 + rag) * w, z + math.copysign(0.0020 * rim_band * uy, z)))
        else:
            sk.data[i].co = Vector((x, y, z))


def _build_cutaway_roll(
    name: str, lane: int, cx: float, yl: float, mats_list: list[Any], col: Any, parent: Any, stop_lx: float | None = None,
) -> tuple[bpy.types.Object, bpy.types.Object | None]:
    bm, bm_air = bmesh.new(), (bmesh.new() if lane == 2 else None)
    r_out = C.LANE1_OUTER_R if lane == 1 else C.LANE2_OUTER_R
    _add_kraft_core(bm, 2)
    if lane == 1:
        dr = (r_out - R.CORE_OUTER_R) / float(N_RINGS_1PLY)
        for ri in range(N_RINGS_1PLY):
            r_a = R.CORE_OUTER_R + ri * dr + 0.00008
            _add_half_ring_shell(bm, r_a, R.CORE_OUTER_R + (ri + 1) * dr - 0.00008, ri, 0, 1 if ri % 2 == 0 else 0, 0.0, r_a)
    else:
        wavy_amp = 0.0010
        r_start = L2_PAPER_R_MIN + wavy_amp  # 0.0252m so even negative wave peaks stay >= 0.0242m (3.2mm outside core!)
        dr = (r_out - r_start) / float(N_RINGS_2PLY)
        for ri in range(N_RINGS_2PLY):
            ra, rb = r_start + ri * dr, r_start + ri * dr + 0.30 * dr
            _add_half_ring_shell(bm, ra, rb, ri, 0, 1, wavy_amp, L2_PAPER_R_MIN)
            if bm_air is not None and ri < N_RINGS_2PLY - 1:
                _add_air_pocket_strips(bm_air, rb + 0.00015, ra + dr - 0.00015, 0)

    obj = R.finish_mesh(name, bm, mats_list[:3], col, parent)
    obj.location = Vector((cx, yl, 0.0))
    obj.shape_key_add(name="Basis", from_mix=False)
    _apply_bore_side(obj, obj.shape_key_add(name="BoreCarve_L", from_mix=False), -1, lane, r_out, None)
    _apply_bore_side(obj, obj.shape_key_add(name="BoreCarve_R", from_mix=False), +1, lane, r_out, stop_lx)

    air_obj = None
    if bm_air is not None:
        air_obj = R.finish_mesh(f"{name}_AirPockets", bm_air, [mats_list[3]], col, parent)
        air_obj.location, air_obj.visible_shadow = Vector((cx, yl, 0.0)), False
    return obj, air_obj


def _first_reach_frame(lane: int, x_target: float, f_lo: int) -> int:
    fn = C.bullet1_state_at if lane == 1 else C.bullet2_state_at
    for f in range(max(1, f_lo), C.TOTAL_FRAMES + 1):
        st = fn(float(f))
        if st["visible"] and st["nose_x"] >= x_target:
            return f
    return C.TOTAL_FRAMES


def _animate_bore_carve(obj: bpy.types.Object, lane: int, cx: float, f_hit: int | None, is_stop: bool) -> None:
    if f_hit is None or obj.data.shape_keys is None:
        return
    if lane == 2:
        f_hit = max(int(C.EV["shot2_impact"]), f_hit)
    r_out = C.LANE1_OUTER_R if lane == 1 else C.LANE2_OUTER_R
    f_stop = int(C.EV["lane1_stop_16"] if lane == 1 else C.EV["lane2_stop_26"])
    sk_l, sk_r = obj.data.shape_keys.key_blocks.get("BoreCarve_L"), obj.data.shape_keys.key_blocks.get("BoreCarve_R")
    f_mid = _first_reach_frame(lane, cx - R.CORE_OUTER_R + 0.002, f_hit)
    f_r0 = max(f_hit, _first_reach_frame(lane, cx + (R.CORE_OUTER_R - 0.018 if (lane == 1 or is_stop) else -0.010), f_mid))
    f_r1 = f_stop if is_stop else _first_reach_frame(lane, cx + r_out + (0.004 if lane == 1 else -0.022), f_r0)
    for sk, fa, fb in ((sk_l, max(1, f_hit - 1), max(f_hit + 1, f_mid)), (sk_r, max(1, f_r0 - 1), max(f_r0 + (2 if (lane == 1 or is_stop) else 1), f_r1))):
        if sk is not None:
            sk.value = 0.0
            sk.keyframe_insert("value", frame=1); sk.keyframe_insert("value", frame=fa)
            sk.value = 1.0; sk.keyframe_insert("value", frame=fb)
    ad = getattr(obj.data.shape_keys, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"


def _add_solid_deflect_lamina(bm: bmesh.types.BMesh, x0: float, bow: float, h_span: float, thick: float, mat_face: int, mat_rim: int) -> None:
    """Watertight solidified bright-white curved paper sheet (`thickness = 1.0mm`) with crisp `-Y` front cut edge."""
    ny, nz, front, back = 7, 15, [], []
    for iz in range(nz):
        u = (iz / float(nz - 1)) * 2.0 - 1.0
        z, bx_u = u * h_span, bow * math.exp(-3.6 * u * u)
        rf, rb = [], []
        for iy in range(ny):
            ty = iy / float(ny - 1)
            y, dx = 0.0145 * math.sin(0.5 * math.pi * ty), bx_u * math.cos(0.45 * math.pi * ty)
            rf.append(bm.verts.new((x0 + dx, y, z)))
            rb.append(bm.verts.new((x0 + dx + thick, y, z)))
        front.append(rf)
        back.append(rb)
    for iz in range(nz - 1):
        for iy in range(ny - 1):
            ff = bm.faces.new((front[iz][iy], front[iz][iy + 1], front[iz + 1][iy + 1], front[iz + 1][iy]))
            fb = bm.faces.new((back[iz][iy + 1], back[iz][iy], back[iz + 1][iy], back[iz + 1][iy + 1]))
            ff.material_index = fb.material_index = mat_face
            ff.smooth = fb.smooth = True
        frim = bm.faces.new((front[iz][0], back[iz][0], back[iz + 1][0], front[iz + 1][0]))
        frim.material_index, frim.smooth = mat_rim, True


def _wall_clamped_sheet_x(lane: int, nose_x: float) -> tuple[float, float]:
    """Clamp deflecting sheets strictly inside outer paper wall (`r = 0.024..0.054m`, NEVER inside hollow core!)."""
    diam, r_out, max_idx = (C.LANE1_DIAM, C.LANE1_OUTER_R, 15) if lane == 1 else (C.LANE2_DIAM, C.LANE2_OUTER_R, 25)
    x_plug = nose_x + 0.020
    cx = C.roll_center_x(lane, max(0, min(max_idx, int(x_plug // diam))))
    lx, stack_w = x_plug - cx, 0.0155
    if lx < -0.022:
        return cx + C.clamp(lx, -(r_out - 0.002), -0.024 - stack_w), max(0.28, C.smoothstep(-0.022, -0.036, lx))
    return cx + C.clamp(lx, 0.0242, r_out - stack_w - 0.001), max(0.28, C.smoothstep(-0.006, 0.026, lx))


def _build_deflecting_sheets(name: str, lane: int, mat_white: Any, mat_rim: Any, col: Any, parent: Any, f_start: int) -> bpy.types.Object:
    bm, yl = bmesh.new(), (C.Y_LANE1 if lane == 1 else C.Y_LANE2)
    n_sh, pitch = (6, 0.0026) if lane == 1 else (4, 0.0040)
    for si in range(n_sh):
        bow = (0.0092 if lane == 1 else 0.0072) * (1.0 - 0.65 * (si / float(max(1, n_sh - 1))))
        _add_solid_deflect_lamina(bm, si * pitch, bow, 0.020 + 0.0015 * si, 0.00095, 0, 1)
    obj = R.finish_mesh(name, bm, [mat_white, mat_rim], col, parent)
    fn = C.bullet1_state_at if lane == 1 else C.bullet2_state_at
    f_stop, x_stop = (int(C.EV["lane1_stop_16"]), C.LANE1_STOP_X) if lane == 1 else (int(C.EV["lane2_stop_26"]), C.LANE2_STOP_X)
    kfs = sorted(set(list(range(f_start, C.TOTAL_FRAMES + 1, 3)) + [f_start, f_stop - 2, f_stop, f_stop + 4, C.TOTAL_FRAMES] + [int(f) for f in C.QA_HERO_FRAMES if f >= f_start]))
    for fr in kfs:
        st = fn(float(fr))
        x_anc, prox = _wall_clamped_sheet_x(lane, x_stop if fr >= f_stop else max(0.01, st["nose_x"]))
        obj.location, obj.scale = Vector((x_anc, yl, 0.0)), Vector((prox * (0.72 + 0.36 * st["mushroom"]), 1.0, 0.92 + 0.16 * st["mushroom"]))
        obj.keyframe_insert("location", frame=fr)
        obj.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(obj, "BEZIER")
    SA.keyframe_visibility(obj, [(f_start, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    return obj


def build_roll_cutaways(scene: bpy.types.Scene, mats: dict[str, Any]) -> dict[str, Any]:
    """Build smooth 1-Ply dense cutaway (Rolls 1..16) & 2-Ply quilted cyan air-pocket cutaway (Rolls 1..26)."""
    col = R.get_or_create_collection(scene, "Hero_TP_Cutaways")
    root, l1_root, l2_root = bpy.data.objects.new("Hero_Cutaways_Root", None), bpy.data.objects.new("Hero_Cutaway_Lane1_1Ply", None), bpy.data.objects.new("Hero_Cutaway_Lane2_2Ply", None)
    l1_root.parent = l2_root.parent = root
    for o in (root, l1_root, l2_root):
        col.objects.link(o)

    m_1o = R.get_mat(mats, ("tp_1ply_outer", "paper_1ply"), "Mat_TP_1Ply_FB", (0.95, 0.94, 0.91, 1.0), 0.84)
    m_1c = _ensure_hl_1ply_mat(mats)
    m_2o = R.get_mat(mats, ("tp_2ply_outer", "paper_2ply"), "Mat_TP_2Ply_FB", (0.98, 0.975, 0.96, 1.0), 0.90)
    m_2c = R.get_mat(mats, ("tp_2ply_cutaway", "tp_2ply_outer", "paper_2ply"), "Mat_TP_2PlyCut_FB", (0.98, 0.975, 0.96, 1.0), 0.88)
    m_core = R.get_mat(mats, ("kraft_cardboard", "cardboard"), "Mat_KraftCore_FB", (0.42, 0.29, 0.17, 1.0), 0.88)
    m_air = _ensure_air_pocket_mat(mats)
    mats["HL_1Ply"], mats["air_pocket_glow"] = m_1c, m_air

    l1_objs, l2_objs, air_objs = [], [], []
    for idx in R.LANE1_CUTAWAY_IDXS:
        cx = C.roll_center_x(1, idx)
        obj, _ = _build_cutaway_roll(f"Cutaway_L1_R{idx + 1:02d}", 1, cx, C.Y_LANE1, [m_1o, m_1c, m_core], col, l1_root, (C.LANE1_STOP_X - cx) if idx == 15 else None)
        _animate_bore_carve(obj, 1, cx, R.find_hit_frame(1, idx), idx == 15)
        SA.keyframe_visibility(obj, [(R.LANE1_CUT_START, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
        l1_objs.append(obj)
    for idx in R.LANE2_CUTAWAY_IDXS:
        cx = C.roll_center_x(2, idx)
        obj, air = _build_cutaway_roll(f"Cutaway_L2_R{idx + 1:02d}", 2, cx, C.Y_LANE2, [m_2o, m_2c, m_core, m_air], col, l2_root, (C.LANE2_STOP_X - cx) if idx == 25 else None)
        _animate_bore_carve(obj, 2, cx, R.find_hit_frame(2, idx), idx == 25)
        SA.keyframe_visibility(obj, [(R.LANE2_CUT_START, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
        l2_objs.append(obj)
        if air is not None:
            SA.keyframe_visibility(air, [(R.LANE2_CUT_START, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
            air_objs.append(air)

    deflect_l1 = _build_deflecting_sheets("Hero_L1_DeflectSheets", 1, m_1o, m_1c, col, l1_root, R.LANE1_CUT_START)
    deflect_l2 = _build_deflecting_sheets("Hero_L2_DeflectSheets", 2, m_2o, m_2c, col, l2_root, int(C.EV["shot2_impact"]) + 4)
    return {"collection": col, "root": root, "lane1_cutaway_root": l1_root, "lane2_cutaway_root": l2_root, "lane1_rings": l1_objs, "lane2_rings": l2_objs, "air_pockets_l2": air_objs, "deflect_l1": deflect_l1, "deflect_l2": deflect_l2}
