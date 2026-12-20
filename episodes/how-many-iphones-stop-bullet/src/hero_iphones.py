"""hero_iphones.py — 7 Sleek Smartphones w/ Seamless GOYAL S MO Rack, Flat OLED, Curved Swelling & Cutaways (<= 175 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_phone_layers as PL  # noqa: E402
import iphones_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _build_cnc_rack(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build precision CNC anodized 7-slot ballistic rack with SEAMLESS laser-etched `GOYAL S MO` (zero decal box!)."""
    bm = bmesh.new()
    rx0, rx1, rcx = C.RACK_X0, C.RACK_X1, C.RACK_CENTER_X
    rack_len = rx1 - rx0
    # One continuous unbroken anodized CNC base block (NO darker rectangular plaque box!)
    PL.add_box(bm, (rcx, 0.0, -0.2030), (rack_len, 0.270, 0.050), bev=0.0030, segs=3, mat_idx=0)
    PL.add_box(bm, (rcx, 0.1120, -0.1560), (rack_len - 0.014, 0.022, 0.044), bev=0.0020, segs=2, mat_idx=0)

    for px in C.PHONE_XS:
        PL.add_box(bm, (px - 0.0205, 0.0, -0.1650), (0.0095, 0.194, 0.028), bev=0.0012, segs=2, mat_idx=0)
        PL.add_box(bm, (px + 0.0205, 0.0, -0.1650), (0.0095, 0.194, 0.028), bev=0.0012, segs=2, mat_idx=0)
        PL.add_box(bm, (px, 0.0970, -0.1200), (0.024, 0.016, 0.118), bev=0.0014, segs=2, mat_idx=0)
        for by in (-0.115, 0.115):
            xf = Matrix.Translation((px, by, -0.1755))
            v1 = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0068, radius2=0.0065, depth=0.0065, matrix=xf)["verts"]
            for f in bm.faces:
                if all(v in v1 for v in f.verts):
                    f.material_index, f.smooth = 1, False
    rack_obj = PL.finish_mesh("Hero_CNC_iPhone_Rack", bm, [mats["rack_anodized"], mats["rack_bolts"]], col, parent)

    # Flush physical 3D laser-etched GOYAL S MO directly onto the continuous anodized rack front surface!
    curve = bpy.data.curves.new("Brand_GOYALSMO_Curve", type="FONT")
    curve.body = C.BRAND_TEXT
    curve.size = 0.0195
    curve.align_x, curve.align_y = "CENTER", "CENTER"
    curve.space_character = 1.06
    curve.extrude = 0.00045
    curve.bevel_depth = 0.00018
    curve.bevel_resolution = 2
    brand_obj = bpy.data.objects.new("Hero_Brand_GOYALSMO", curve)
    brand_obj.location = Vector(C.BRAND_POS)
    brand_obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    brand_obj.data.materials.append(mats["brand_engrave"])
    brand_obj.parent = parent
    col.objects.link(brand_obj)
    return {"rack": rack_obj, "brand": brand_obj}


def _add_cutaway_rear_glass(bm: bmesh.types.BMesh, y0: float, y1: float, notched: bool, mat_bg: int, mat_ti: int, mat_lens: int) -> None:
    """Build cutaway rear frosted glass plate (notched around bullet exit when perforated) + sapphire camera island."""
    hh, hw = C.PHONE_HALF_H, C.PHONE_HALF_W
    bx0, bx1 = C.LAYER_BOUNDS["back_glass"]
    if notched:
        PL.add_box(bm, (0.5 * (bx0 + bx1), 0.5 * (y0 + y1), 0.5 * (PL.HOLE_HALF_Z + hh - 0.004)), (bx1 - bx0, y1 - y0, hh - 0.004 - PL.HOLE_HALF_Z), 0.0005, 2, mat_bg)
        PL.add_box(bm, (0.5 * (bx0 + bx1), 0.5 * (y0 + y1), 0.5 * (-hh + 0.004 - PL.HOLE_HALF_Z)), (bx1 - bx0, y1 - y0, hh - 0.004 - PL.HOLE_HALF_Z), 0.0005, 2, mat_bg)
    else:
        PL.add_rounded_prism_x(bm, bx0, bx1, y0, y1, -hh + 0.0035, hh - 0.0035, 0.020, 6, mat_bg, 0.0008, flat_caps=True)
    PL.add_rounded_prism_x(bm, bx1 - 0.001, bx1 + 0.0065, 0.006, hw - 0.012, hh - 0.092, hh - 0.012, 0.014, 6, mat_bg, 0.0011, flat_caps=True)
    for ly, lz in ((0.026, hh - 0.032), (0.026, hh - 0.070), (0.060, hh - 0.051)):
        PL.add_cyl_x(bm, bx1 + 0.0055, bx1 + 0.0115, ly, lz, 0.0155, 0.0150, 28, mat_ti)
        PL.add_cyl_x(bm, bx1 + 0.0095, bx1 + 0.0124, ly, lz, 0.0115, 0.0115, 24, mat_lens)
    PL.add_cyl_x(bm, bx1 + 0.0058, bx1 + 0.0085, 0.060, hh - 0.076, 0.0062, 0.0062, 20, mat_lens)


def _build_cutaway_c_frame(idx: int, col: Any, mats: dict[str, Any], parent: Any) -> list[bpy.types.Object]:
    """Open-sided titanium C-frame (Y >= Y_CUT) swapping rear glass strictly at backplane breach (`phone_exit_frame`)."""
    hw, hh, ht = C.PHONE_HALF_W, C.PHONE_HALF_H, C.PHONE_HALF_T
    yc, wall = PL.Y_CUT, 0.0060
    f_open, f_end = C.EV["cutaway_open"], C.CUTAWAY_END_FRAME
    f_perf = max(f_open, C.phone_exit_frame(idx)) if idx <= 3 else (f_end + 10)

    out_objs: list[bpy.types.Object] = []
    variants = []
    if f_perf > f_open:
        variants.append(("Intact", False, [(f_open, min(f_end, f_perf - 1))]))
    if f_perf <= f_end:
        variants.append(("Perf", True, [(f_perf, f_end)]))

    for tag, notched, vis in variants:
        bm = bmesh.new()
        PL.add_box(bm, (-0.0015, 0.5 * (yc + hw), hh - 0.5 * wall), (2.0 * ht - 0.0044, hw - yc, wall), 0.0014, 2, 0)
        PL.add_box(bm, (-0.0015, 0.5 * (yc + hw), -hh + 0.5 * wall), (2.0 * ht - 0.0044, hw - yc, wall), 0.0014, 2, 0)
        PL.add_box(bm, (-0.0015, hw - 0.5 * wall, 0.0), (2.0 * ht - 0.0044, wall, 2.0 * hh - 2.0 * wall), 0.0014, 2, 0)
        PL.add_box(bm, (0.0, hw + 0.0022, 0.048), (0.006, 0.0044, 0.042), 0.0008, 2, 0)
        PL.add_box(bm, (0.0, hw + 0.0022, 0.105), (0.006, 0.0044, 0.026), 0.0008, 2, 0)
        _add_cutaway_rear_glass(bm, yc, hw - 0.0035, notched=notched, mat_bg=1, mat_ti=0, mat_lens=2)
        cf = PL.finish_mesh(f"Hero_Phone{idx + 1}_CutawayCFrame_{tag}", bm, [mats["chassis_titanium"], mats["back_glass"], mats["camera_lens"]], col, parent)
        SA.keyframe_visibility(cf, vis, C.TOTAL_FRAMES)
        out_objs.append(cf)
    return out_objs


def _tag_cutaway_rim(obj: bpy.types.Object, x0: float, x1: float, z_bands: list[tuple[float, float]], rim_x: float) -> None:
    """Tag full-height cutaway perimeter vertices (`cut_rim`) so Fresnel highlight rims read crisply on mobile."""
    attr = obj.data.attributes.new("cut_rim", "FLOAT", "POINT")
    for i, v in enumerate(obj.data.vertices):
        val = 0.0
        if v.co.y <= PL.Y_CUT + 0.0042:
            dx = min(abs(v.co.x - x0), abs(v.co.x - x1))
            dz = min(min(abs(v.co.z - za), abs(v.co.z - zb)) for za, zb in z_bands)
            if dx <= rim_x or dz <= 0.0038:
                val = 1.0
            elif dx <= rim_x * 1.9:
                val = 0.25
        attr.data[i].value = val


def _build_cutaway_strip_set(
    idx: int, tag: str, z_bands: list[tuple[float, float]], col: Any, mats: dict[str, Any], parent: Any, vis: list[tuple[int, int]],
    include_keys: tuple[str, ...],
) -> list[bpy.types.Object]:
    """Build cutaway cross-section strips with full-height `cut_rim` attributes for crisp diegetic Fresnel rims."""
    hw, yc = C.PHONE_HALF_W, PL.Y_CUT
    objs: list[bpy.types.Object] = []
    if not vis:
        return objs
    for key, label, lkey, mkey, ymax, bev, rim_x in (
        ("front_glass", "FrontGlass", "front_glass", "front_glass_cut", hw - 0.004, 0.0008, 0.0014),
        ("oled", "OLED", "oled_screen", "oled_dim", hw - 0.006, 0.0002, 0.0),
        ("alum", "AlumMidFrame", "alum_frame", "alum_midframe", hw - 0.006, 0.0010, 0.0016),
    ):
        if key not in include_keys:
            continue
        x0, x1 = C.LAYER_BOUNDS[lkey]
        bm = bmesh.new()
        for za, zb in z_bands:
            PL.add_box(bm, (0.5 * (x0 + x1), 0.5 * (yc + ymax), 0.5 * (za + zb)), (x1 - x0 - 0.0001, ymax - yc, zb - za), bev, 2, 0)
        o = PL.finish_mesh(f"Hero_Phone{idx + 1}_Cut{tag}_{label}", bm, [mats[mkey]], col, parent)
        if rim_x > 0.0:
            _tag_cutaway_rim(o, x0, x1, z_bands, rim_x)
        SA.keyframe_visibility(o, vis, C.TOTAL_FRAMES)
        objs.append(o)

    if "pcb" in include_keys:
        px0, px1 = C.LAYER_BOUNDS["pcb_board"]
        pcx = 0.5 * (px0 + px1)
        bm_pcb = bmesh.new()
        for za, zb in z_bands:
            PL.add_box(bm_pcb, (pcx, 0.5 * (yc + hw - 0.007), 0.5 * (za + zb)), (px1 - px0 - 0.0002, hw - 0.007 - yc, zb - za), 0.0003, 2, 0)
            for cz, ch, m_i in ((0.118, 0.044, 1), (-0.112, 0.046, 1), (0.056, 0.036, 2), (-0.054, 0.036, 2), (0.150, 0.016, 3), (-0.148, 0.016, 3)):
                if za + 0.008 < cz - 0.5 * ch and cz + 0.5 * ch < zb - 0.008:
                    PL.add_box(bm_pcb, (pcx, yc + 0.012, cz), (px1 - px0 + 0.0005, 0.026, ch), 0.0003, 2, m_i)
        pcb = PL.finish_mesh(f"Hero_Phone{idx + 1}_Cut{tag}_PCB", bm_pcb, [mats["pcb_charcoal"], mats["pcb_silver_emi"], mats["pcb_copper"], mats["camera_lens"]], col, parent)
        SA.keyframe_visibility(pcb, vis, C.TOTAL_FRAMES)
        objs.append(pcb)

    if "battery" in include_keys:
        bx0, bx1 = C.LAYER_BOUNDS["lithium_bat"]
        bm_bat = bmesh.new()
        for za, zb in z_bands:
            PL.add_subdiv_slab(bm_bat, bx0, bx1, yc, hw - 0.008, za, zb, 5, 8, 12, 0)
            if zb - za > 0.05:
                PL.add_box(bm_bat, (bx1 + 0.0004, yc + 0.010, 0.5 * (za + zb)), (0.0012, 0.020, min(0.055, 0.55 * (zb - za))), 0.0002, 1, 1)
        bat = PL.finish_mesh(f"Hero_Phone{idx + 1}_Cut{tag}_Battery", bm_bat, [mats["battery_pouch"], mats["pcb_copper"]], col, parent)
        _tag_cutaway_rim(bat, bx0, bx1, z_bands, rim_x=0.0022)
        SA.keyframe_visibility(bat, vis, C.TOTAL_FRAMES)
        objs.append(bat)
    return objs


def _build_cutaway_layers(idx: int, col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Staged cutaway layers: front glass/OLED/PCB notch at impact; battery & aluminum notch strictly as bullet reaches them."""
    hh = C.PHONE_HALF_H
    f_open, f_end = C.EV["cutaway_open"], C.CUTAWAY_END_FRAME
    z_lo, z_hi = -hh + 0.007, hh - 0.007
    z_full, z_perf = [(z_lo, z_hi)], [(z_lo, -PL.HOLE_HALF_Z), (PL.HOLE_HALF_Z, z_hi)]
    f_front = max(f_open, (24, 213, 367, 577, 733)[idx])
    f_mid = max(f_open, (24, 252, 428, 616, 765)[idx])
    f_alum = max(f_open, C.phone_exit_frame(idx) - 4) if idx <= 3 else (f_end + 10)

    pre_objs, perf_objs = [], []
    for keys, f_cut in ((("front_glass", "oled", "pcb"), f_front), (("battery",), f_mid), (("alum",), f_alum)):
        if f_cut > f_open:
            pre_objs.extend(_build_cutaway_strip_set(idx, f"Int_{keys[0]}", z_full, col, mats, parent, [(f_open, min(f_end, f_cut - 1))], keys))
        if f_cut <= f_end:
            perf_objs.extend(_build_cutaway_strip_set(idx, f"Prf_{keys[0]}", z_perf, col, mats, parent, [(f_cut, f_end)], keys))
    return {"pre": pre_objs, "perf": perf_objs}


def _build_single_phone(idx: int, col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build one flagship smartphone with optically flat OLED, curved swelling rear glass & battery, and perforated cutaway."""
    p_root = bpy.data.objects.new(f"Hero_Phone{idx + 1}_Root", None)
    p_root.location = Vector((C.PHONE_XS[idx], 0.0, 0.0))
    p_root.parent = parent
    col.objects.link(p_root)

    hw, hh, ht = C.PHONE_HALF_W, C.PHONE_HALF_H, C.PHONE_HALF_T
    has_cutaway = idx <= 4
    intact_vis = [(1, C.EV["cutaway_open"] - 1), (C.CUTAWAY_END_FRAME + 1, C.TOTAL_FRAMES)] if has_cutaway else [(1, C.TOTAL_FRAMES)]

    # 1. TRUE HOLLOW Perimeter Brushed Titanium Chassis
    bm_ch = bmesh.new()
    PL.add_hollow_frame_x(bm_ch, -ht + 0.0006, ht - 0.0036, hw, hh, wall=0.0060, corner_r=0.024, segs=7, mat_idx=0, bevel_w=0.0016)
    PL.add_box(bm_ch, (0.0, hw + 0.0022, 0.048), (0.006, 0.0044, 0.042), 0.0008, 2, 0)
    PL.add_box(bm_ch, (0.0, hw + 0.0022, 0.105), (0.006, 0.0044, 0.026), 0.0008, 2, 0)
    PL.add_box(bm_ch, (0.0, -hw - 0.0020, 0.062), (0.006, 0.0040, 0.032), 0.0008, 2, 0)
    PL.add_box(bm_ch, (0.0, -hw - 0.0020, 0.018), (0.006, 0.0040, 0.032), 0.0008, 2, 0)
    chassis = PL.finish_mesh(f"Hero_Phone{idx + 1}_Chassis", bm_ch, [mats["chassis_titanium"]], col, p_root)
    SA.keyframe_visibility(chassis, intact_vis, C.TOTAL_FRAMES)

    # 2. Subdivided Rear Frosted Glass (curved pillow swell ONLY on #1-#4, dent ONLY on #5, pristine on #6-#7)
    rear_glass = PL.build_swelling_rear_glass(idx, col, mats, p_root, intact_vis)

    # 3. Optically Flat Glossy OLED Display + Dynamic Island + Separate Intact Cover Glass
    front_info = PL.build_front_display_intact(idx, col, mats, p_root, intact_vis)

    # 4. Li-Ion Battery Pouch (strictly allow_swell ONLY for ruptured Phones #1-#4 -> ZERO bulge on #6-#7!)
    bat_full, sk_swell = PL.build_swelling_battery(
        idx, "LithiumBattery", col, mats["battery_pouch"], p_root, -hw + 0.0065, hw - 0.0065, allow_swell=(idx <= 3),
    )
    SA.keyframe_visibility(bat_full, intact_vis, C.TOTAL_FRAMES)

    # 5. Beat 2 & 3 Perforated Cutaway Cross-Section on Phones #1-#5
    cut_info = None
    if has_cutaway:
        cframes = _build_cutaway_c_frame(idx, col, mats, p_root)
        cut_info = {"cframes": cframes, "layers": _build_cutaway_layers(idx, col, mats, p_root)}

    # Kinetic recoil kick on phone root when bullet strikes it (Phones #1-#5)
    f_imp = C.phone_impact_frame(idx)
    if f_imp < 9000:
        for fr in (1, max(1, f_imp - 1), f_imp + 4, f_imp + 12, f_imp + 24, f_imp + 42):
            dt = max(0.0, (fr - f_imp) / float(C.FPS))
            kick_rad = 0.0 if fr < f_imp else math.radians(2.8) * math.exp(-dt * 9.0) * math.sin(dt * 34.0)
            p_root.rotation_euler = Euler((0.0, kick_rad, 0.0), "XYZ")
            p_root.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(p_root, "BEZIER")

    return {
        "root": p_root, "chassis": chassis, "rear_glass": rear_glass, "front": front_info,
        "battery": bat_full, "swell_sk": sk_swell, "cutaway": cut_info,
    }


def build_hero_iphones(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble seamless CNC test rack (`GOYAL S MO`) and all 7 flagship layered smartphones."""
    rack_info = _build_cnc_rack(col, mats, local_roots["rack"])
    phones = [_build_single_phone(i, col, mats, local_roots["phones"]) for i in range(C.N_PHONES)]
    return {"rack": rack_info, "phones": phones}
