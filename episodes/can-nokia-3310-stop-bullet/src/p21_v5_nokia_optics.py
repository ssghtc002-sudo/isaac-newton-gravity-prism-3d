"""p21_v5_nokia_optics.py — S3-21 V5 f1268-Synced Transflective 84x48 STN LCD, 1.2mm Fresnel AcrylicLens & Binary Metals (<= 260L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import studio_animation as SA, studio_v5_episode_kit as V5KIT, studio_v5_hard_surface as V5HS  # noqa: E402

_GLYPHS = {
    "0": ("111", "101", "101", "101", "111"), "1": ("010", "110", "010", "010", "111"), "2": ("111", "001", "111", "100", "111"),
    "4": ("101", "101", "111", "001", "001"), "5": ("111", "100", "111", "001", "111"), "6": ("111", "100", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"), "%": ("101", "001", "010", "100", "101"), "N": ("1001", "1101", "1011", "1001", "1001"),
    "O": ("0110", "1001", "1001", "1001", "0110"), "K": ("1001", "1010", "1100", "1010", "1001"), "I": ("111", "010", "010", "010", "111"),
    "A": ("0110", "1001", "1111", "1001", "1001"),
}
_FIND_BSDF = lambda m: next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (m and m.use_nodes and m.node_tree) else None


def rekey_energy(lo: Any, keys: tuple[tuple[int, float], ...], interp: str = "CONSTANT") -> None:
    if lo is None or lo.data is None: return
    V5KIT._clear_fc(lo.data, ("energy",), SA)
    for fr, en in keys: lo.data.energy = float(en); lo.data.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(lo.data, interp, data_paths=("energy",))


def _make_snake84x48_atlas() -> bpy.types.Image:
    """Generate packed 10-tile 84x48 Nokia 3310 STN pixel-art atlas (Tile 0: NOKIA 100%, Tiles 1..9: Snake-II + 4-bar 100%)."""
    name, n_tiles, w, h = "V5_Nokia_Snake84x48", 10, 84, 48
    if (ex := bpy.data.images.get(name)) is not None: bpy.data.images.remove(ex)
    arr = np.zeros((h, w * n_tiles), dtype=np.float32)

    def _rect(ti: int, x0: int, y0: int, x1: int, y1: int, v: float = 1.0) -> None:
        ox = ti * w; arr[max(0, y0):min(h, y1 + 1), ox + max(0, x0):ox + min(w, x1 + 1)] = v

    def _txt(ti: int, x: int, y: int, s: str, sc: int = 1) -> None:
        cx = x
        for ch in s:
            if (g := _GLYPHS.get(ch)) is None: cx += 3 * sc; continue
            for r, row in enumerate(g):
                for c, bit in enumerate(row):
                    if bit == "1": _rect(ti, cx + c * sc, y + r * sc, cx + (c + 1) * sc - 1, y + (r + 1) * sc - 1)
            cx += (len(g[0]) + 1) * sc

    def _hud(ti: int) -> None:
        _rect(ti, 2, 4, 6, 5); _rect(ti, 4, 5, 4, 10)  # Signal antenna + 4 bars
        for k, bw in enumerate((5, 4, 3, 2)): _rect(ti, 2, 13 + k * 7, 2 + bw, 17 + k * 7)
        _rect(ti, 77, 4, 81, 9); _rect(ti, 78, 5, 80, 8, 0.0); _rect(ti, 78, 3, 80, 3)  # Battery + 4 full bars
        for k, bw in enumerate((5, 4, 3, 2)): _rect(ti, 81 - bw, 13 + k * 7, 81, 17 + k * 7)

    _hud(0); _txt(0, 14, 5, "NOKIA", sc=2)  # Tile 0: Boot flash (f1268..1281)
    _rect(0, 22, 19, 60, 31); _rect(0, 24, 21, 58, 29, 0.0); _rect(0, 61, 22, 64, 28)
    for b in range(4): _rect(0, 26 + b * 8, 22, 31 + b * 8, 28)
    _txt(0, 27, 35, "100%", sc=2)
    path = [(17, 38), (22, 38), (27, 38), (32, 38), (37, 38), (42, 38), (47, 38), (47, 33), (47, 28), (47, 23), (52, 23), (57, 23), (62, 23), (62, 18), (57, 18), (52, 18), (47, 18)]
    for ti in range(1, n_tiles):  # Tiles 1..9: Bold 3x-thicker Snake-II gameplay + sc=2 score header (f1305..1440)
        _hud(ti); _txt(ti, 24, 1, "0042" if ti < 5 else ("0049" if ti < 8 else "0056"), sc=2)
        _rect(ti, 10, 12, 73, 46); _rect(ti, 12, 14, 71, 44, 0.0)  # Bold 2px dark-charcoal arena border
        hd = min(len(path) - 1, 6 + ti); slen = 6 + (1 if ti >= 5 else 0) + (1 if ti >= 8 else 0)
        s0 = max(0, hd - slen)
        for seg in range(s0, hd + 1):
            px, py = path[seg]; _rect(ti, px - 2, py - 2, px + 2, py + 2)
            if seg > s0:
                qx, qy = path[seg - 1]; _rect(ti, min(px, qx) - 2, min(py, qy) - 2, max(px, qx) + 2, max(py, qy) + 2)
            if seg == hd: _rect(ti, px - 1, py - 1, px, py, 0.0)  # Crisp snake head eye cutout
        fx, fy = (62, 23) if ti < 5 else ((24, 22) if ti < 8 else (26, 20))
        _rect(ti, fx - 2, fy - 2, fx + 2, fy + 2); _rect(ti, fx, fy, fx, fy, 0.0)
    import struct, zlib  # noqa: PLC0415
    raw_u8 = np.clip(arr * 255.0, 0.0, 255.0).astype(np.uint8)
    raw_scan = b"".join(b"\x00" + raw_u8[r].tobytes() for r in range(h))
    _chk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png_bytes = b"\x89PNG\r\n\x1a\n" + _chk(b"IHDR", struct.pack(">IIBBBBB", w * n_tiles, h, 8, 0, 0, 0, 0)) + _chk(b"IDAT", zlib.compress(raw_scan, 9)) + _chk(b"IEND", b"")
    png_path = _EP_SRC.parent / "assets" / "v5_nokia_snake84x48.png"
    try:
        png_path.parent.mkdir(parents=True, exist_ok=True); png_path.write_bytes(png_bytes)
    except Exception:
        png_path = Path("/tmp/v5_nokia_snake84x48.png"); png_path.write_bytes(png_bytes)
    img = bpy.data.images.load(str(png_path), check_existing=False)
    img.name = name; img.colorspace_settings.name = "Non-Color"
    try: img.pack()
    except Exception: pass
    return img


def _build_transflective_stn_mat(mat: Any, atlas: Any) -> None:
    """True transflective 84x48 green STN LCD: dark charcoal ink emits strict 0.0; ONLY un-inked green backlight emits."""
    mat.use_nodes = True; nt = mat.node_tree; nt.animation_data_clear(); nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, sep, cmb1, cmb2 = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeCombineXYZ"))
    v_tile, v_pwr, v_on = n("ShaderNodeValue"), n("ShaderNodeValue"), n("ShaderNodeValue")
    v_tile.name, v_pwr.name, v_on.name = "V5_SnakeTileIdx", "V5_LCD_Power", "V5_LCD_On"
    v_tile.outputs[0].default_value = v_pwr.outputs[0].default_value = v_on.outputs[0].default_value = 0.0
    m_add, m_div, m_shu, m_shv = (n("ShaderNodeMath") for _ in range(4))
    m_add.operation, m_div.operation, m_div.inputs[1].default_value = "ADD", "DIVIDE", 10.0
    m_shu.operation, m_shu.inputs[1].default_value, m_shv.operation, m_shv.inputs[1].default_value = "SUBTRACT", 0.00058, "ADD", 0.015
    tx1, tx2 = n("ShaderNodeTexImage"), n("ShaderNodeTexImage")
    for tx in (tx1, tx2): tx.image, tx.interpolation, tx.extension = atlas, "Closest", "CLIP"
    gx, gy, fx, fy, mx_g = (n("ShaderNodeMath") for _ in range(5)); mr_g = n("ShaderNodeMapRange")
    gx.operation, gx.inputs[1].default_value, gy.operation, gy.inputs[1].default_value = "MULTIPLY", 84.0, "MULTIPLY", 48.0
    fx.operation = fy.operation = "FRACT"; mx_g.operation = "MULTIPLY"
    mr_g.clamp, mr_g.inputs["From Min"].default_value, mr_g.inputs["From Max"].default_value, mr_g.inputs["To Min"].default_value, mr_g.inputs["To Max"].default_value = True, 0.0, 0.12, 0.94, 1.0
    # Gate LCD pixel ink & recessed drop-shadow strictly by V5_LCD_On (blank dark olive OFF when 0!)
    m_ink0, m_ink, m_inv, m_sh0, m_shmul, m_shad = (n("ShaderNodeMath") for _ in range(6))
    for mm in (m_ink0, m_ink, m_sh0, m_shmul): mm.operation, mm.use_clamp = "MULTIPLY", True
    m_inv.operation, m_inv.use_clamp, m_inv.inputs[0].default_value = "SUBTRACT", True, 1.0
    m_shmul.inputs[1].default_value, m_shad.operation, m_shad.use_clamp, m_shad.inputs[0].default_value = 0.24, "SUBTRACT", True, 1.0
    mc_pol, mc_fin, mr_rgh = n("ShaderNodeMix"), n("ShaderNodeMix"), n("ShaderNodeMapRange")
    mc_pol.data_type, mc_pol.blend_type, mc_pol.clamp_factor, mc_pol.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
    mc_pol.inputs[6].default_value = (0.26, 0.44, 0.14, 1.0)
    mc_fin.data_type, mc_fin.clamp_factor, mc_fin.inputs[7].default_value = "RGBA", True, (0.010, 0.020, 0.010, 1.0)
    mr_rgh.clamp, mr_rgh.inputs["To Min"].default_value, mr_rgh.inputs["To Max"].default_value = True, 0.34, 0.52
    m_em1, m_em2, m_em3, m_ems = (n("ShaderNodeMath") for _ in range(4))
    m_em1.name, m_em1.operation, m_em1.use_clamp = "R4_InkEmitMask", "MULTIPLY", True
    m_em2.operation, m_em2.use_clamp, m_em2.inputs[0].default_value = "SUBTRACT", True, 1.0
    m_em3.operation, m_ems.operation = "MULTIPLY", "MULTIPLY"
    tan = n("ShaderNodeTangent"); tan.direction_type = "UV_MAP"
    for a, b in (
        (tc.outputs["UV"], sep.inputs["Vector"]), (sep.outputs["X"], m_add.inputs[0]), (v_tile.outputs[0], m_add.inputs[1]),
        (m_add.outputs["Value"], m_div.inputs[0]), (m_div.outputs["Value"], cmb1.inputs["X"]), (sep.outputs["Y"], cmb1.inputs["Y"]),
        (m_div.outputs["Value"], m_shu.inputs[0]), (sep.outputs["Y"], m_shv.inputs[0]), (m_shu.outputs["Value"], cmb2.inputs["X"]), (m_shv.outputs["Value"], cmb2.inputs["Y"]),
        (cmb1.outputs["Vector"], tx1.inputs["Vector"]), (cmb2.outputs["Vector"], tx2.inputs["Vector"]),
        (sep.outputs["X"], gx.inputs[0]), (sep.outputs["Y"], gy.inputs[0]), (gx.outputs["Value"], fx.inputs[0]), (gy.outputs["Value"], fy.inputs[0]),
        (fx.outputs["Value"], mx_g.inputs[0]), (fy.outputs["Value"], mx_g.inputs[1]), (mx_g.outputs["Value"], mr_g.inputs["Value"]),
        (tx1.outputs["Color"], m_ink0.inputs[0]), (mr_g.outputs["Result"], m_ink0.inputs[1]),
        (m_ink0.outputs["Value"], m_ink.inputs[0]), (v_on.outputs[0], m_ink.inputs[1]),
        (tx2.outputs["Color"], m_sh0.inputs[0]), (v_on.outputs[0], m_sh0.inputs[1]),
        (m_sh0.outputs["Value"], m_shmul.inputs[0]), (m_shmul.outputs["Value"], m_shad.inputs[1]),
        (m_shad.outputs["Value"], mc_pol.inputs[7]), (m_ink.outputs["Value"], mc_fin.inputs[0]), (mc_pol.outputs[2], mc_fin.inputs[6]),
        (mc_fin.outputs[2], bs.inputs["Base Color"]), (m_ink.outputs["Value"], m_inv.inputs[1]), (m_inv.outputs["Value"], bs.inputs["Metallic"]),
        (m_ink.outputs["Value"], mr_rgh.inputs["Value"]), (mr_rgh.outputs["Result"], bs.inputs["Roughness"]), (tan.outputs["Tangent"], bs.inputs["Tangent"]),
        (tx1.outputs["Color"], m_em1.inputs[0]), (v_on.outputs[0], m_em1.inputs[1]), (m_em1.outputs["Value"], m_em2.inputs[1]), (m_em2.outputs["Value"], m_em3.inputs[0]),
        (m_shad.outputs["Value"], m_em3.inputs[1]), (m_em3.outputs["Value"], m_ems.inputs[0]), (v_pwr.outputs[0], m_ems.inputs[1]),
        (m_ems.outputs["Value"], bs.inputs["Emission Strength"]), (bs.outputs["BSDF"], out.inputs["Surface"]),
    ): nt.links.new(a, b)
    for k, v in (("Anisotropic", 0.0), ("Specular IOR Level", 0.24), ("Coat Weight", 0.10), ("Coat Roughness", 0.10), ("Emission Color", (0.26, 0.44, 0.14, 1.0))):
        if k in bs.inputs: bs.inputs[k].default_value = v


def _key_hero_lcd_anim(nt: Any, tf: int) -> None:
    if (vo := nt.nodes.get("V5_LCD_On")) is not None:
        for fr, on in ((1, 0.0), (1267, 0.0), (1268, 1.0), (tf, 1.0)):
            vo.outputs[0].default_value = float(on); vo.outputs[0].keyframe_insert("default_value", frame=int(fr))
    if (vp := nt.nodes.get("V5_LCD_Power")) is not None:
        for fr, pw in ((1, 0.0), (1267, 0.0), (1268, 1.15), (1271, 1.65), (tf, 1.65)):
            vp.outputs[0].default_value = float(pw); vp.outputs[0].keyframe_insert("default_value", frame=int(fr))
    if (vt := nt.nodes.get("V5_SnakeTileIdx")) is not None:
        for fr, ti in ((1, 0.0), (1267, 0.0), (1268, 0.0), (1282, 1.0), (1300, 2.0), (1318, 3.0), (1336, 4.0), (1354, 5.0), (1372, 6.0), (1390, 7.0), (1408, 8.0), (1426, 9.0), (tf, 9.0)):
            vt.outputs[0].default_value = float(ti); vt.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "CONSTANT")


def _recess_keypad_pocket_and_smooth_decal(nokia: dict[str, Any]) -> int:
    """Recess Blendkit inner keypad buttons +1.2mm into +Y behind V4_Keypad2K & smooth decal Y (kills f1320 z-fight & f616 smear)."""
    recessed, done_me = 0, set()
    units = [nokia.get("single_nokia")] + list(nokia.get("stack_nokias") or ())
    for u in units:
        if not u or not (sh := u.get("shell")) or not sh.data or sh.data.name in done_me: continue
        done_me.add(sh.data.name)
        for v in sh.data.vertices:
            if abs(v.co.x) <= 0.0184 and -0.0492 <= v.co.z <= 0.0034 and v.co.y < -0.0052:
                v.co.y += 0.00125; recessed += 1
        if sh.data.shape_keys:
            for kb in sh.data.shape_keys.key_blocks:
                for i, v in enumerate(sh.data.vertices):
                    if abs(v.co.x) <= 0.0184 and -0.0492 <= v.co.z <= 0.0034 and kb.data[i].co.y < -0.0052:
                        kb.data[i].co.y += 0.00125
        sh.data.update()
    for m_nm in ("Mesh_P21_V4_Keypad2K", "Mesh_P21_V4_Keypad2K_Blown"):
        if (me := bpy.data.meshes.get(m_nm)) is None or len(me.vertices) < 16: continue
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        for _ in range(3):
            ny = [float(v.co.y) for v in bm.verts]
            for v in bm.verts:
                if v.is_boundary or not v.link_edges: continue
                ny[v.index] = 0.5 * v.co.y + 0.5 * sum(e.other_vert(v).co.y for e in v.link_edges) / float(len(v.link_edges))
            for v in bm.verts: v.co.y = ny[v.index]
        for v in bm.verts: v.co.y -= 0.00025
        bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    return recessed


def _deepen_nokia_shell_navy(mat: Any) -> bool:
    """Deepen pale lavender Blendkit Nokia 3310 shell to authentic midnight-navy while preserving bright white NOKIA lettering."""
    if mat is None or not mat.use_nodes or not mat.node_tree: return False
    nt, bs = mat.node_tree, _FIND_BSDF(mat)
    if bs is None or nt.nodes.get("V5Q2_NavySatMask") is not None: return False
    ao_m = nt.nodes.get("V3_CreviceAOMix")
    tgt_sock = ao_m.inputs[6] if (ao_m is not None and ao_m.inputs[6].is_linked) else bs.inputs["Base Color"]
    if not tgt_sock.is_linked: return False
    src_sock = tgt_sock.links[0].from_socket; nt.links.remove(tgt_sock.links[0]); n = nt.nodes.new
    sep_hsv = n("ShaderNodeSeparateColor"); sep_hsv.mode = "HSV"; sep_hsv.name = "V5Q2_NavySatMask"
    mr_s = n("ShaderNodeMapRange"); mr_s.clamp, mr_s.interpolation_type = True, "SMOOTHSTEP"
    for k, v in (("From Min", 0.08), ("From Max", 0.20), ("To Min", 0.0), ("To Max", 1.0)): mr_s.inputs[k].default_value = v
    hs = n("ShaderNodeHueSaturation")
    hs.inputs["Hue"].default_value, hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 0.505, 1.32, 0.22
    gam = n("ShaderNodeGamma"); gam.inputs["Gamma"].default_value = 1.22
    mx = n("ShaderNodeMix"); mx.data_type, mx.clamp_factor = "RGBA", True
    for a, b in (
        (src_sock, sep_hsv.inputs["Color"]), (sep_hsv.outputs[1], mr_s.inputs["Value"]),
        (src_sock, hs.inputs["Color"]), (hs.outputs["Color"], gam.inputs["Color"]),
        (mr_s.outputs["Result"], mx.inputs[0]), (src_sock, mx.inputs[6]), (gam.outputs["Color"], mx.inputs[7]),
        (mx.outputs[2], tgt_sock),
    ): nt.links.new(a, b)
    for k, v in (("Roughness", 0.34), ("Specular IOR Level", 0.48), ("Coat Weight", 0.18), ("Coat Roughness", 0.07)):
        if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
    return True


def upgrade_nokia_optics_and_sync_v5(col: Any, nokia: dict[str, Any], xray: dict[str, Any], C: Any) -> dict[str, Any]:
    """Lock f1268-synced 2K Snake-II/MENU LCD (OFF f1..1267, ON f1268..1440, -25% f1339..1440) + crisp IOR 1.49 AcrylicLens."""
    tf, f_st0 = int(C.TOTAL_FRAMES), int(C.BEATS["3B_FOUR_NOKIA_STACK"][0])
    # Strictly enforce f1..1267 OFF (Emission=0, unlit olive-grey glass) and f1268..1440 ON on ALL HeroBoot LCDs (incl _P21XRayCut!)
    lcd_em = ((1, 0.0), (1267, 0.0), (1268, 1.22), (1338, 1.22), (1339, 0.92), (tf, 0.92))
    lcd_mx = ((1, 0.0), (1267, 0.0), (1268, 1.0), (tf, 1.0))
    hero_synced = 0
    for m in bpy.data.materials:
        if not (m and m.use_nodes and m.node_tree): continue
        ml = m.name.lower()
        if "nokia_lcd_heroboot" in ml:
            nt, bs = m.node_tree, _FIND_BSDF(m)
            mx = next((nd for nd in nt.nodes if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA"), None)
            if bs is None or mx is None: continue
            mx.inputs[6].default_value = (0.032, 0.040, 0.028, 1.0)
            if (gam := nt.nodes.get("V4_LCD_InkGamma")) is not None: gam.inputs["Gamma"].default_value = 1.35
            if (ad := getattr(nt, "animation_data", None)) and ad.action:
                for fc in list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))):
                    if f'nodes["{mx.name}"]' in fc.data_path or f'nodes["{bs.name}"]' in fc.data_path:
                        for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
            for fr, v in lcd_mx: mx.inputs[0].default_value = float(v); mx.inputs[0].keyframe_insert("default_value", frame=int(fr))
            for fr, v in lcd_em: bs.inputs["Emission Strength"].default_value = float(v); bs.inputs["Emission Strength"].keyframe_insert("default_value", frame=int(fr))
            SA.set_fcurve_interp(nt, "CONSTANT"); hero_synced += 1
        elif "nokia_lcd_stackidle" in ml:
            if (bs := _FIND_BSDF(m)) is not None:
                V5HS._unlink(m.node_tree, bs, ("Emission Strength",))
                bs.inputs["Emission Strength"].default_value = 0.0
                if not bs.inputs["Base Color"].is_linked: bs.inputs["Base Color"].default_value = (0.032, 0.040, 0.028, 1.0)
    # Remove stale V4 spill lights & install exact f1268-synced emerald LCD spill lights
    for old_l in ("L_P21_V4_NokiaGreenHandGlow", "L_P21_V4_NokiaGreenChinSpill", "L_P21_V5_NokiaLCD_LED_Green_Hand", "L_P21_V5_NokiaLCD_LED_Green_Chin"):
        V5KIT._remove_light(bpy, old_l)
    p4_root, spills = nokia["phone4"]["root"], []
    for lnm, lt, loc, rot, emax, sz in (("L_P21_V5_NokiaLCD_LED_Green_Hand", "AREA", (0.0, -0.018, 0.015), (0.5 * math.pi, 0.0, 0.0), 0.36, 0.032), ("L_P21_V5_NokiaLCD_LED_Green_Chin", "POINT", (-0.018, -0.055, 0.036), (0.0, 0.0, 0.0), 0.54, 0.065)):
        ld = bpy.data.lights.new(lnm, type=lt); ld.color, ld.energy = (0.44, 1.00, 0.16), 0.0
        if lt == "AREA": ld.shape, ld.size, ld.size_y = "RECTANGLE", sz, sz * 0.72; (setattr(ld, "spread", math.radians(102.0)) if hasattr(ld, "spread") else None)
        else: ld.shadow_soft_size = sz
        if hasattr(ld, "specular_factor"): ld.specular_factor = 0.0
        lo = bpy.data.objects.new(lnm, ld); lo.parent, lo.location, lo.rotation_euler = p4_root, Vector(loc), Euler(rot, "XYZ")
        lo.visible_camera = lo.visible_glossy = False; (setattr(lo, "visible_transmission", False) if hasattr(lo, "visible_transmission") else None)
        col.objects.link(lo); rekey_energy(lo, ((1, 0.0), (1267, 0.0), (1268, emax), (1338, emax), (1339, emax * 0.75), (tf, emax * 0.75)), "CONSTANT")
        SA.keyframe_visibility(lo, [(1268, tf)], total_frames=tf); spills.append(lo.name)
    # Build crisp TIR-proof IOR 1.49 Fresnel AcrylicLens material with subtle specular highlight & thumb-smudge roughness
    m_lens = bpy.data.materials.get("Mat_P21_Nokia_AcrylicLens") or bpy.data.materials.new("Mat_P21_Nokia_AcrylicLens")
    m_lens.use_nodes = True; ntl = m_lens.node_tree; ntl.nodes.clear(); nl = ntl.nodes.new
    ol, tr, gl, fr_n, mr_f, tc, ns, mr_sm, gm, lp, m1, m2, m3 = (nl(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeFresnel", "ShaderNodeMapRange", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeNewGeometry", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    tr.inputs["Color"].default_value, gl.inputs["Color"].default_value, fr_n.inputs["IOR"].default_value = (0.988, 0.994, 0.988, 1.0), (0.98, 0.99, 1.0, 1.0), 1.49
    mr_f.clamp, mr_f.inputs["From Min"].default_value, mr_f.inputs["From Max"].default_value, mr_f.inputs["To Min"].default_value, mr_f.inputs["To Max"].default_value = True, 0.03, 0.85, 0.02, 0.22
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 28.0, 5.0, 0.54
    mr_sm.clamp, mr_sm.inputs["From Min"].default_value, mr_sm.inputs["From Max"].default_value, mr_sm.inputs["To Min"].default_value, mr_sm.inputs["To Max"].default_value = True, 0.28, 0.76, 0.012, 0.048
    for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr_sm.inputs["Value"]), (mr_sm.outputs["Result"], gl.inputs["Roughness"]), (fr_n.outputs["Fac"], mr_f.inputs["Value"]), (mr_f.outputs["Result"], m1.inputs[0]), (tr.outputs["BSDF"], m1.inputs[1]), (gl.outputs["BSDF"], m1.inputs[2]), (gm.outputs["Backfacing"], m2.inputs[0]), (m1.outputs["Shader"], m2.inputs[1]), (tr.outputs["BSDF"], m2.inputs[2]), (lp.outputs["Is Shadow Ray"], m3.inputs[0]), (m2.outputs["Shader"], m3.inputs[1]), (tr.outputs["BSDF"], m3.inputs[2]), (m3.outputs["Shader"], ol.inputs["Surface"])): ntl.links.new(a, b)
    # Spawn separate floating 1.2mm AcrylicLens mesh on ALL Nokia units & recess Blendkit inner keypad pocket -1.25mm
    bm_a = bmesh.new()
    vs = [bm_a.verts.new(p) for p in ((-0.0154, -0.01032, 0.0044), (0.0154, -0.01032, 0.0044), (0.0154, -0.00992, 0.0262), (-0.0154, -0.00992, 0.0262))]
    bm_a.faces.new(vs).smooth = True; bmesh.ops.solidify(bm_a, geom=list(bm_a.faces), thickness=0.0005)
    bmesh.ops.bevel(bm_a, geom=list(bm_a.edges), offset=0.00018, segments=2, affect="EDGES", clamp_overlap=True)
    me_a = bpy.data.meshes.new("Mesh_P21_V5_AcrylicLens"); me_a.materials.append(m_lens)
    bmesh.ops.recalc_face_normals(bm_a, faces=list(bm_a.faces)); bm_a.normal_update(); bm_a.to_mesh(me_a); bm_a.free(); me_a.update()
    stack_lenses = []
    for unit, nm, wins, is_st in [(nokia["single_nokia"], "P21_Single_Nokia_V5_AcrylicLens", [(1, 542)], False)] + [(ph, f"P21_Stack_Nokia_{i}_V5_AcrylicLens", [(f_st0, tf)], True) for i, ph in enumerate(nokia["stack_nokias"], start=1)]:
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        lo = bpy.data.objects.new(nm, me_a); lo.parent, lo.visible_shadow = unit["root"], False; col.objects.link(lo)
        SA.keyframe_visibility(lo, wins, total_frames=tf); unit["lens"] = lo
        if is_st: stack_lenses.append(lo)
    if callable(xray.get("apply_nokia_cutout")): xray["apply_nokia_cutout"](stack_lenses)
    recessed = _recess_keypad_pocket_and_smooth_decal(nokia)
    return {"lcd_sync_frame": 1268, "hero_synced": hero_synced, "spills": spills, "acrylic_lenses": 1 + len(stack_lenses), "keypad_recessed": recessed}


def upgrade_nokia_vise_and_xray_shaders_v5(env_root: Any) -> dict[str, int]:
    """Deep Nokia navy shell, bright brushed silver bezel, silicone keypads, Bevel iron vise, cool milled jaw steel & X-ray Emission=0."""
    st = {"silicone": 0, "bezel": 0, "navy_shell": 0, "vise_iron": 0, "metals": 0, "xray_zero_emit": 0}
    for m in bpy.data.materials:
        ml, bs = m.name.lower(), _FIND_BSDF(m)
        if bs is None: continue
        nt = m.node_tree
        if "nokiakeypad2k" in ml or "keypadpill" in ml:
            V5HS._unlink(nt, bs, ("Metallic", "IOR", "Subsurface Weight", "Subsurface Scale", "Subsurface Radius", "Coat Weight", "Coat Roughness", "Diffuse Roughness", "Emission Strength"))
            for k, v in (("Metallic", 0.0), ("IOR", 1.46), ("Subsurface Weight", 0.06), ("Subsurface Scale", 0.003), ("Subsurface Radius", (0.85, 0.90, 0.96)), ("Coat Weight", 0.14), ("Coat Roughness", 0.10), ("Diffuse Roughness", 0.32), ("Emission Strength", 0.0)):
                if k in bs.inputs: bs.inputs[k].default_value = v
            if not bs.inputs["Roughness"].is_linked: bs.inputs["Roughness"].default_value = 0.38
            st["silicone"] += 1
        elif "nokia_silverbezel" in ml:
            V5HS.upgrade_metal_pbr_v5(m, "chrome", "UV_MAP", "Z", bevel_r=0.0005, oil_coat=0.0, f0_override=(0.78, 0.80, 0.85), f82_override=(0.95, 0.96, 0.98), r_range=(0.14, 0.24), aniso=0.42)
            if (bs2 := _FIND_BSDF(m)) is not None:
                bs2.inputs["Metallic"].default_value = 0.96
                for k, v in (("Coat Weight", 0.48), ("Coat Roughness", 0.05), ("Coat IOR", 1.50), ("Emission Strength", 0.0)):
                    if k in bs2.inputs: bs2.inputs[k].default_value = v
            st["bezel"] += 1
        elif any(t in ml for t in ("bench_vice_01", "viceriseriron", "vicecastironfallback")):
            nor_img = next((nd.image for nd in nt.nodes if nd.type == "TEX_IMAGE" and nd.image and "nor" in nd.image.name.lower()), None)
            nt.nodes.clear(); n = nt.nodes.new
            out, bsv, tc, vor, nsf, nsm, bev, gm, vdot, m_sub, mr_c, m_w, mx_col, mx_rgh, bmp = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeBevel", "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeBump"))
            if env_root is not None: tc.object = env_root
            vor.feature, vor.inputs["Scale"].default_value, nsf.inputs["Scale"].default_value, nsf.inputs["Detail"].default_value = "F1", 650.0, 620.0, 9.0
            nsm.inputs["Scale"].default_value, nsm.inputs["Detail"].default_value, bev.samples, bev.inputs["Radius"].default_value = 32.0, 6.0, 4, 0.0022
            vdot.operation, m_sub.operation, m_sub.use_clamp, m_sub.inputs[0].default_value = "DOT_PRODUCT", "SUBTRACT", True, 1.0
            mr_c.clamp, mr_c.inputs["From Min"].default_value, mr_c.inputs["From Max"].default_value, m_w.operation, m_w.use_clamp = True, 0.015, 0.16, "MULTIPLY", True
            mx_col.data_type, mx_col.clamp_factor, mx_col.inputs[6].default_value, mx_col.inputs[7].default_value = "RGBA", True, (0.015, 0.018, 0.023, 1.0), (0.36, 0.38, 0.42, 1.0)
            mx_rgh.data_type, mx_rgh.clamp_factor, mx_rgh.inputs[2].default_value, mx_rgh.inputs[3].default_value = "FLOAT", True, 0.64, 0.24
            bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.34, 0.0008
            for a, b in ((tc.outputs["Object"], vor.inputs["Vector"]), (tc.outputs["Object"], nsf.inputs["Vector"]), (tc.outputs["Object"], nsm.inputs["Vector"]), (bev.outputs["Normal"], vdot.inputs[0]), (gm.outputs["Normal"], vdot.inputs[1]), (vdot.outputs["Value"], m_sub.inputs[1]), (m_sub.outputs["Value"], mr_c.inputs["Value"]), (mr_c.outputs["Result"], m_w.inputs[0]), (nsm.outputs["Fac"], m_w.inputs[1]), (m_w.outputs["Value"], bsv.inputs["Metallic"]), (m_w.outputs["Value"], mx_col.inputs[0]), (mx_col.outputs[2], bsv.inputs["Base Color"]), (m_w.outputs["Value"], mx_rgh.inputs[0]), (mx_rgh.outputs[0], bsv.inputs["Roughness"]), (vor.outputs["Distance"], bmp.inputs["Height"]), (bev.outputs["Normal"], bmp.inputs["Normal"]), (bmp.outputs["Normal"], bsv.inputs["Normal"]), (bsv.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(a, b)
            if nor_img is not None:
                txi, nmn = n("ShaderNodeTexImage"), n("ShaderNodeNormalMap"); txi.image, nmn.inputs["Strength"].default_value = nor_img, 0.42
                nt.links.new(tc.outputs["UV"], txi.inputs["Vector"]); nt.links.new(txi.outputs["Color"], nmn.inputs["Color"]); nt.links.new(nmn.outputs["Normal"], bev.inputs["Normal"])
            for k, v in (("Diffuse Roughness", 0.64), ("Specular IOR Level", 0.32), ("Coat Weight", 0.0), ("Emission Strength", 0.0)):
                if k in bsv.inputs: bsv.inputs[k].default_value = v
            st["vise_iron"] += 1
        elif any(t in ml for t in ("xray_polycarb", "xray_steelmidframe", "xray_greenpcb", "xray_smdchip", "xray_nimhbattery", "xray_batterycuterm", "xray_backplate")):
            V5HS._unlink(nt, bs, ("Emission Strength",)); bs.inputs["Emission Strength"].default_value = 0.0
            if "backplate" in ml: bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = 0.0, 0.72
            if "Diffuse Roughness" in bs.inputs and not bs.inputs["Metallic"].is_linked and float(bs.inputs["Metallic"].default_value) < 0.2: bs.inputs["Diffuse Roughness"].default_value = 0.62
            st["xray_zero_emit"] += 1
        elif "lampenamel" in ml:
            V5HS._unlink(nt, bs, ("Metallic", "Roughness", "Coat Weight")); bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = 0.0, 0.22
            for k, v in (("Base Color", (0.024, 0.028, 0.034, 1.0)), ("Coat Weight", 0.85), ("Coat Roughness", 0.05), ("Diffuse Roughness", 0.42)):
                if k in bs.inputs: bs.inputs[k].default_value = v
        elif "workshoppegboard" in ml or "nokia3310_bk" in ml:
            if not bs.inputs["Metallic"].is_linked: bs.inputs["Metallic"].default_value = 0.0
            if "Emission Strength" in bs.inputs and not bs.inputs["Emission Strength"].is_linked: bs.inputs["Emission Strength"].default_value = 0.0
            if "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = 0.72 if "pegboard" in ml else 0.42
            if "nokia3310_bk" in ml and _deepen_nokia_shell_navy(m): st["navy_shell"] += 1
    for mnm, pr, tm, ax, rng, an, f0 in (
        ("Mat_P21_ViceJawSteel", "steel", "UV_MAP", "Z", (0.18, 0.30), 0.22, (0.56, 0.59, 0.64)), ("Mat_P21_ViceMachinedSteel", "steel", "UV_MAP", "Z", (0.18, 0.30), 0.22, (0.56, 0.59, 0.64)),
        ("Mat_P21_Nokia_SteelFrame", "steel", "UV_MAP", "Z", (0.18, 0.28), 0.55, None), ("Mat_P21_Nokia_BMC3_Battery", "aluminum_6061", "UV_MAP", "Z", (0.20, 0.32), 0.48, (0.36, 0.40, 0.46)),
        ("Mat_P21_Nokia_CopperSlug", "copper", "RADIAL", "Y", (0.12, 0.24), 0.48, None), ("Mat_P21_Nokia_LeadCore", "steel", "RADIAL", "Y", (0.30, 0.44), 0.28, (0.24, 0.25, 0.28)),
        ("Mat_P21_DebrisSteel", "steel", "UV_MAP", "Z", (0.20, 0.34), 0.42, None), ("Mat_P21_XRay_SteelBezel", "steel", "RADIAL", "X", (0.16, 0.26), 0.55, (0.18, 0.20, 0.24)),
        ("Mat_P21_RestSteel", "dlc_gunmetal", "UV_MAP", "Z", (0.24, 0.36), 0.38, None), ("Mat_P21_RestSS", "steel", "RADIAL", "Z", (0.14, 0.24), 0.48, None),
    ):
        for m in bpy.data.materials:
            if m.name == mnm or m.name.startswith(f"{mnm}_P21XRayCut"):
                V5HS.upgrade_metal_pbr_v5(m, pr, tm, ax, bevel_r=0.0005, oil_coat=0.05, r_range=rng, aniso=an, f0_override=f0); st["metals"] += 1
    return st
