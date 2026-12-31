"""p24_materials.py — S3-24 Photoreal Shaders: Cool Silvery Cupronickel, Matte Brown $10 Kraft Rolls & Lit Vault Panels (<= 220L)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

if str(_SRC := Path(__file__).resolve().parents[3] / "src") not in sys.path:
    sys.path.insert(0, str(_SRC))

import bpy  # type: ignore[import-not-found]
import numpy as np  # type: ignore[import-not-found]
import studio_wave4_shaders as W4SH  # noqa: E402

# Crisp 5x7 pixel font for authentic US Federal Reserve "$10 QUARTERS" brown kraft coin wrappers
_FONT_5X7: dict[str, tuple[str, ...]] = {
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def _build_kraft_label_image(name: str = "Img_P24_Kraft10Quarters") -> Any:
    """Generate & pack a 1024x512 matte brown kraft paper texture with ABA orange bands & crisp '$10 QUARTERS' print."""
    if (old := bpy.data.images.get(name)) is not None:
        bpy.data.images.remove(old, do_unlink=True)
    w, h = 1024, 512
    rng = np.random.default_rng(24010)
    # Authentic linear matte brown kraft paper centered on (0.20, 0.12, 0.06) with fine paper fiber grain
    buf = np.zeros((h, w, 4), dtype=np.float32)
    grain = (rng.normal(0.0, 0.08, (h, w)) + rng.normal(0.0, 0.05, (h, 1))).astype(np.float32)
    grain = np.clip(1.0 + grain, 0.80, 1.18)
    buf[:, :, 0] = 0.185 * grain
    buf[:, :, 1] = 0.108 * grain
    buf[:, :, 2] = 0.052 * grain
    buf[:, :, 3] = 1.0

    # ABA Federal Reserve Quarter Wrapper burnt-orange stripes at both ends (u = roll length -Y..+Y)
    orange = np.array([0.48, 0.16, 0.022], dtype=np.float32)
    ink = np.array([0.022, 0.016, 0.011], dtype=np.float32)
    for x0, x1 in ((36, 98), (116, 134), (890, 908), (926, 988)):
        buf[:, x0:x1, :3] = orange * grain[:, x0:x1, None]
    for x0, x1 in ((152, 162), (862, 872)):
        buf[:, x0:x1, :3] = ink

    # Stamp crisp '$10 QUARTERS' horizontally (u: -Y->+Y left-to-right) repeating 4x around circumference (v)
    def _stamp_text(text: str, y_mid: int, sx: int, sy: int, x_off: int) -> None:
        cur_x = x_off
        for ch in text:
            gl = _FONT_5X7.get(ch, _FONT_5X7[" "])
            for r_i, row in enumerate(gl):
                py0 = y_mid + (3 - r_i) * sy
                py1 = py0 + sy
                for c_i, bit in enumerate(row):
                    if bit == "1":
                        px0 = max(0, cur_x + c_i * sx)
                        buf[max(0, py0):min(h, py1), px0:min(w, px0 + sx), :3] = ink
            cur_x += 6 * sx

    for rep in range(4):
        yc = int((rep + 0.5) * (h / 4.0))
        _stamp_text("$10 QUARTERS", yc, sx=9, sy=8, x_off=194)
        buf[max(0, yc - 46):max(0, yc - 42), 162:862, :3] = ink
        buf[min(h, yc + 42):min(h, yc + 46), 162:862, :3] = ink

    img = bpy.data.images.new(name, width=w, height=h, alpha=False, float_buffer=False)
    # Convert linear values to sRGB pixel buffer for standard sRGB PNG packing
    srgb = np.where(buf[:, :, :3] <= 0.0031308, buf[:, :, :3] * 12.92, 1.055 * np.power(np.clip(buf[:, :, :3], 0.0, 1.0), 1.0 / 2.4) - 0.055)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(srgb, 0.0, 1.0)
    img.pixels.foreach_set(rgba.reshape(-1))
    img.pack()
    return img


def _make_cupronickel_relief_mat(name: str, rad: float) -> Any:
    """Cool silvery cupronickel (Metallic=0.95, Rough=0.19) with flat-center US Quarter rim/legend/medallion relief."""
    mat = W4SH.build_aniso_metal_mat(name, (0.70, 0.74, 0.80), rough=0.19, aniso=0.18, tangent_mode="RADIAL", radial_axis="Y")
    nt = mat.node_tree
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Metallic"].default_value = 0.95
    if "Specular Tint" in bs.inputs:
        bs.inputs["Specular Tint"].default_value = (0.94, 0.96, 1.0, 1.0)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    x2 = W4SH._math(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"])
    z2 = W4SH._math(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])
    rn = W4SH._math(nt, "DIVIDE", W4SH._math(nt, "SQRT", W4SH._math(nt, "ADD", x2, z2)), max(1e-5, rad), clamp=True)
    # Keep inner pole r<0.16*rad optically smooth so ZERO center pinch artifact appears on sub_frame_0090!
    center_clean = W4SH._mr(nt, rn, 0.14, 0.24, 0.0, 1.0, smooth=True)
    rim = W4SH._mr(nt, rn, 0.88, 0.95, 0.0, 1.0, smooth=True)
    leg_mask = W4SH._math(nt, "MULTIPLY", W4SH._mr(nt, rn, 0.72, 0.76, 0.0, 1.0), W4SH._mr(nt, rn, 0.86, 0.89, 1.0, 0.0), clamp=True)
    med_mask = W4SH._math(nt, "MULTIPLY", center_clean, W4SH._mr(nt, rn, 0.60, 0.67, 1.0, 0.0, smooth=True), clamp=True)
    n_med = W4SH._noise(nt, tc.outputs["Object"], 220.0, detail=5.0, rough=0.52)
    n_leg = W4SH._voronoi(nt, tc.outputs["Object"], 680.0).outputs["Distance"]
    h_med = W4SH._math(nt, "MULTIPLY", med_mask, W4SH._mr(nt, n_med, 0.36, 0.68, 0.0, 0.58, smooth=True))
    h_leg = W4SH._math(nt, "MULTIPLY", leg_mask, W4SH._mr(nt, n_leg, 0.16, 0.54, 0.55, 0.0, smooth=True))
    h_tot = W4SH._math(nt, "MAXIMUM", rim, W4SH._math(nt, "ADD", h_med, h_leg, clamp=True), clamp=True)
    prev_n = bs.inputs["Normal"].links[0].from_socket if bs.inputs["Normal"].is_linked else None
    nt.links.new(W4SH._bump(nt, h_tot, 0.24, 0.00020, normal=prev_n), bs.inputs["Normal"])
    return mat


def _make_kraft_roll_mat(name: str) -> Any:
    """Authentic matte brown kraft paper ((0.20,0.12,0.06), Rough=0.86) with crisp UV '$10 QUARTERS' bank bands."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = _build_kraft_label_image()
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    n_fib = W4SH._noise(nt, tc.outputs["Object"], 320.0, detail=7.0, rough=0.70)
    c_fin, _ = W4SH._ao_mul(nt, tex.outputs["Color"], dist=0.014, ao_lo=0.58)
    nt.links.new(c_fin, bsdf.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, n_fib, 0.15, 0.85, 0.83, 0.90), bsdf.inputs["Roughness"])
    nt.links.new(W4SH._bump(nt, n_fib, 0.28, 0.00050), bsdf.inputs["Normal"])
    W4SH._set(bsdf, **{"Metallic": 0.0, "Specular IOR Level": 0.08, "Diffuse Roughness": 0.86, "Sheen Weight": 0.18, "Sheen Roughness": 0.78})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_vault_panel_mat(name: str) -> Any:
    """Lit architectural Mint Vault painted-steel armor panel (Metallic=0.28 -> catches warm wall wash cleanly, ZERO black void!)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord")
    n0 = W4SH._noise(nt, tc.outputs["Object"], 5.5, detail=5.0, rough=0.58)
    n1 = W4SH._noise(nt, tc.outputs["Object"], 42.0, detail=6.0, rough=0.62)
    base = W4SH._mix_rgb(nt, n0, (0.115, 0.132, 0.162), (0.175, 0.198, 0.238))
    c_fin, _ = W4SH._ao_mul(nt, base, dist=0.24, ao_lo=0.65)
    nt.links.new(c_fin, bsdf.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, n1, 0.20, 0.80, 0.38, 0.50), bsdf.inputs["Roughness"])
    nt.links.new(W4SH._bump(nt, n1, 0.14, 0.0012), bsdf.inputs["Normal"])
    W4SH._set(bsdf, **{"Metallic": 0.28, "Specular IOR Level": 0.45, "Diffuse Roughness": 0.60})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_matte_baize_mat(name: str) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord")
    n0, n1 = W4SH._noise(nt, tc.outputs["Object"], 9.0, 5.0), W4SH._noise(nt, tc.outputs["Object"], 380.0, 7.0)
    nt.links.new(W4SH._mix_rgb(nt, n0, (0.014, 0.062, 0.032), (0.026, 0.098, 0.050)), bsdf.inputs["Base Color"])
    nt.links.new(W4SH._bump(nt, n1, 0.24, 0.0005), bsdf.inputs["Normal"])
    W4SH._set(bsdf, **{"Roughness": 0.86, "Metallic": 0.0, "Diffuse Roughness": 0.84, "Sheen Weight": 0.48, "Sheen Roughness": 0.62, "Sheen Tint": (0.3, 0.5, 0.35, 1.0)})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_quarter_relief_image(name: str = "Img_P24_QuarterRelief") -> Any:
    """Pack crisp 512x512 US Quarter minted bas-relief (smooth Chaikin Washington profile, LIBERTY/2024 & denticles, ZERO blobs!)."""
    import math
    if (old := bpy.data.images.get(name)) is not None: bpy.data.images.remove(old, do_unlink=True)
    n = 512; xs = np.linspace(-1.0, 1.0, n, dtype=np.float32); xx, zz = np.meshgrid(xs, xs)
    rr, ang = np.sqrt(xx * xx + zz * zz), np.arctan2(zz, xx)
    rim = np.clip((rr - 0.898) / 0.014, 0.0, 1.0) * np.clip((0.992 - rr) / 0.010, 0.0, 1.0)
    ist = np.clip((rr - 0.878) / 0.010, 0.0, 1.0) * np.clip((0.902 - rr) / 0.010, 0.0, 1.0) * 0.35
    dc = np.clip(0.5 + 0.5 * np.cos(88.0 * ang), 0.0, 1.0)
    dent = np.clip(1.0 - np.abs(rr - 0.864) / 0.010, 0.0, 1.0) * (dc ** 1.6)
    pts = [
        (0.06, 0.55), (-0.08, 0.53), (-0.19, 0.44), (-0.23, 0.32), (-0.21, 0.24), (-0.23, 0.20),
        (-0.33, 0.08), (-0.31, 0.04), (-0.24, 0.03), (-0.26, -0.02), (-0.23, -0.05), (-0.25, -0.09),
        (-0.21, -0.12), (-0.23, -0.18), (-0.18, -0.23), (-0.08, -0.25), (-0.08, -0.35), (-0.12, -0.45),
        (-0.04, -0.52), (0.14, -0.53), (0.27, -0.44), (0.21, -0.28), (0.31, -0.21), (0.36, -0.31),
        (0.40, -0.26), (0.33, -0.12), (0.38, -0.05), (0.33, 0.01), (0.36, 0.14), (0.32, 0.30), (0.25, 0.44), (0.16, 0.52),
    ]
    for _ in range(3):
        pts = [q for i in range(len(pts)) for a, b in ((pts[i], pts[(i + 1) % len(pts)]),) for q in ((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))]
    ins = np.zeros(xx.shape, dtype=bool)
    for i in range(len(pts)):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
        ins ^= ((y1 > zz) != (y2 > zz)) & (xx < (x2 - x1) * (zz - y1) / ((y2 - y1) + 1e-12) + x1)
    bust = ins.astype(np.float32); bs = bust.copy()
    for _ in range(5): bs = (4.0 * bs + np.roll(bs, 1, 0) + np.roll(bs, -1, 0) + np.roll(bs, 1, 1) + np.roll(bs, -1, 1)) / 8.0
    ww = np.clip(np.clip((xx + 0.14) / 0.14, 0.0, 1.0) * np.clip((zz + 0.26) / 0.12, 0.0, 1.0) + np.clip((zz - 0.22) / 0.10, 0.0, 1.0), 0.0, 1.0) * bs
    hw = 0.075 * np.sin(26.0 * (zz - 0.38 * xx) + 1.4 * np.sin(9.0 * xx)) * ww
    eye = -0.11 * np.exp(-(((xx + 0.17) / 0.036) ** 2 + ((zz - 0.17) / 0.022) ** 2)) * bs
    chk = 0.08 * np.exp(-(((xx + 0.09) / 0.12) ** 2 + ((zz - 0.02) / 0.14) ** 2)) * bs
    jaw = -0.07 * np.exp(-(((zz + 0.20 - 0.35 * (xx + 0.10)) / 0.022) ** 2)) * np.clip((xx + 0.16) / 0.06, 0.0, 1.0) * np.clip((0.18 - xx) / 0.06, 0.0, 1.0) * bs
    bh = np.where(bust > 0.5, np.clip(0.56 + 0.24 * bs + hw + eye + chk + jaw, 0.0, 0.90), 0.0)
    gl_ex = {**_FONT_5X7, "L": ("10000","10000","10000","10000","10000","10000","11111"), "I": ("01110","00100","00100","00100","00100","00100","01110"), "B": ("11110","10001","10001","11110","10001","10001","11110"), "Y": ("10001","10001","01010","00100","00100","00100","00100"), "2": ("01110","10001","00001","00110","01000","10000","11111"), "4": ("00010","00110","01010","10010","11111","00010","00010")}
    txt = np.zeros((n, n), dtype=np.float32)
    for word, rm, ch, ac, sa, bot in (("LIBERTY", 0.750, 0.095, 0.5 * math.pi, 0.165, False), ("2024", 0.750, 0.088, -0.5 * math.pi, 0.145, True)):
        sgn = 1.0 if bot else -1.0; rpx = max(1, int(round(ch * n * 0.036)))
        for ci, c in enumerate(word):
            a0 = ac + sgn * (ci - 0.5 * (len(word) - 1)) * sa
            for ri, row in enumerate(gl_ex.get(c, gl_ex[" "])):
                for ki, bit in enumerate(row):
                    if bit != "1": continue
                    rp, ap = rm + (3.0 - ri) * (ch / 7.0) * (-1.0 if bot else 1.0), a0 + (ki - 2.0) * (sa * 0.125) * sgn
                    px, pz = int(round((rp * math.cos(ap) + 1.0) * 0.5 * (n - 1))), int(round((rp * math.sin(ap) + 1.0) * 0.5 * (n - 1)))
                    txt[max(0, pz - rpx):min(n, pz + rpx + 1), max(0, px - rpx):min(n, px + rpx + 1)] = 0.72
    h = np.maximum.reduce([rim * 0.94, ist, dent * 0.50, txt, bh])
    h = (4.0 * h + np.roll(h, 1, 0) + np.roll(h, -1, 0) + np.roll(h, 1, 1) + np.roll(h, -1, 1)) / 8.0
    h = np.where(rr <= 1.0, np.clip(h + 0.006 * np.sin(160.0 * ang), 0.0, 1.0), 0.0).astype(np.float32)
    img = bpy.data.images.new(name, width=n, height=n, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "Non-Color"
    rgba = np.ones((n, n, 4), dtype=np.float32); rgba[:, :, 0] = rgba[:, :, 1] = rgba[:, :, 2] = h
    img.pixels.foreach_set(rgba.reshape(-1)); img.pack()
    return img


def _make_quarter_minted_mat(name: str, rad: float) -> Any:
    """Gleaming minted silver-nickel quarter (Metallic=0.98, Roughness=0.15, crisp Cubic bas-relief normal map)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, sep, cmb = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(W4SH._mr(nt, sep.outputs["X"], -rad, rad, 0.0, 1.0), cmb.inputs["X"])
    nt.links.new(W4SH._mr(nt, sep.outputs["Z"], -rad, rad, 0.0, 1.0), cmb.inputs["Y"])
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = _build_quarter_relief_image(); tex.extension = "CLIP"; tex.interpolation = "Cubic"
    nt.links.new(cmb.outputs["Vector"], tex.inputs["Vector"])
    rel = tex.outputs["Color"]
    n_mic = W4SH._noise(nt, tc.outputs["Object"], 280.0, detail=6.0, rough=0.52)
    n_pat = W4SH._noise(nt, tc.outputs["Object"], 52.0, detail=4.0, rough=0.50)
    base_c = W4SH._mix_rgb(nt, rel, (0.58, 0.62, 0.68), (0.80, 0.83, 0.88))
    base_c = W4SH._mix_rgb(nt, W4SH._mr(nt, n_pat, 0.25, 0.75, 0.0, 0.16), base_c, (0.50, 0.54, 0.60))
    c_ao, _ = W4SH._ao_mul(nt, base_c, dist=0.006, ao_lo=0.60)
    nt.links.new(c_ao, bs.inputs["Base Color"])
    # Gleaming minted silver-nickel centered on Roughness=0.15 (mirror-satin field 0.132 -> crisp relief 0.168)
    r_rel = W4SH._mr(nt, rel, 0.0, 0.85, 0.132, 0.168, smooth=True)
    nt.links.new(W4SH._math(nt, "ADD", r_rel, W4SH._mr(nt, n_mic, 0.2, 0.8, -0.012, 0.014), clamp=True), bs.inputs["Roughness"])
    nt.links.new(W4SH._bump(nt, rel, 0.52, 0.00038, normal=W4SH._bump(nt, n_mic, 0.04, 0.00006)), bs.inputs["Normal"])
    tan = nt.nodes.new("ShaderNodeTangent"); tan.direction_type, tan.axis = "RADIAL", "Y"
    if "Tangent" in bs.inputs: nt.links.new(tan.outputs["Tangent"], bs.inputs["Tangent"])
    W4SH._set(bs, **{"Metallic": 0.98, "Specular IOR Level": 0.60, "Specular Tint": (0.96, 0.98, 1.0, 1.0), "Anisotropic": 0.30, "Coat Weight": 0.0})
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_spark_fine_mat(name: str = "Mat_P24_ImpactSparkFine") -> Any:
    """Incandescent golden-amber gradient micro-spark material (bright yellow-gold core -> fiery amber tail)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc, sep, mx, em, tr, add, lp, msh = (nt.nodes.new(t) for t in (
        "ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMix",
        "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeLightPath", "ShaderNodeMixShader",
    ))
    mx.data_type, mx.clamp_factor = "RGBA", True
    mx.inputs[6].default_value, mx.inputs[7].default_value = (1.0, 0.36, 0.008, 1.0), (1.0, 0.84, 0.20, 1.0)
    em.inputs["Strength"].default_value = 24.0
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Y"], mx.inputs[0]); nt.links.new(mx.outputs[2], em.inputs["Color"])
    nt.links.new(tr.outputs["BSDF"], add.inputs[0]); nt.links.new(em.outputs["Emission"], add.inputs[1])
    nt.links.new(lp.outputs["Is Shadow Ray"], msh.inputs["Fac"])
    nt.links.new(add.outputs["Shader"], msh.inputs[1]); nt.links.new(tr.outputs["BSDF"], msh.inputs[2])
    nt.links.new(msh.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_p24_materials(coin_rad: float) -> dict[str, Any]:
    """Build all S3-24 materials: metallic cupronickel, minted quarter face, matte $10 kraft rolls & lit vault steel."""
    def _gm(nm: str, rgb: tuple[float, float, float], rough: float, aniso: float = 0.44, ax: str = "Z", met: float = 0.90) -> Any:
        m = W4SH.build_aniso_metal_mat(nm, rgb, rough=rough, aniso=aniso, tangent_mode="RADIAL", radial_axis=ax)
        if (bs := next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            bs.inputs["Metallic"].default_value = met
        return m

    def _em(nm: str, rgba: tuple[float, float, float, float], st: float) -> Any:
        m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgba, st
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"]); return m

    return {
        "silver": _make_cupronickel_relief_mat("Mat_P24_Cupronickel", coin_rad),
        "quarter_face": _make_quarter_minted_mat("Mat_P24_QuarterMinted", coin_rad),
        "copper": W4SH.build_aniso_metal_mat("Mat_P24_CopperCore", (0.74, 0.24, 0.09), rough=0.19, aniso=0.52, tangent_mode="RADIAL", radial_axis="Y"),
        "bullet_cu": W4SH.build_aniso_metal_mat("Mat_P24_PayoffBulletCu", (0.94, 0.56, 0.16), rough=0.14, aniso=0.48, tangent_mode="RADIAL", radial_axis="Y"),
        "steel": _gm("Mat_P24_ViseSteel", (0.032, 0.036, 0.042), rough=0.32, aniso=0.44, ax="Z", met=0.90),
        "vault_steel": _gm("Mat_P24_VaultArmor", (0.115, 0.130, 0.155), rough=0.34, aniso=0.40, ax="Z", met=0.54),
        "vault_panel": _make_vault_panel_mat("Mat_P24_VaultWallPanel"),
        "vault_glow_bay": _em("Mat_P24_VaultGlowBay", (1.0, 0.78, 0.44, 1.0), 2.8),
        "brass": W4SH.build_aniso_metal_mat("Mat_P24_MintBrass", (0.72, 0.48, 0.14), rough=0.22, aniso=0.46, tangent_mode="RADIAL", radial_axis="X"),
        "cnc_cut": _gm("Mat_P24_CNCSteelCut", (0.115, 0.125, 0.140), rough=0.25, aniso=0.55, ax="X", met=0.92),
        "baize": _make_matte_baize_mat("Mat_P24_MintBaize"),
        "kraft": _make_kraft_roll_mat("Mat_P24_KraftRoll"),
        "spark": _em("Mat_P24_ImpactSpark", (1.0, 0.56, 0.06, 1.0), 18.0),
        "spark_fine": _make_spark_fine_mat("Mat_P24_ImpactSparkFine"),
        "sconce": _em("Mat_P24_VaultSconce", (1.0, 0.74, 0.36, 1.0), 5.2),
    }


def soften_rewind_trails(C: Any) -> int:
    """Replace solid cyan/gold rewind sticks with soft Fresnel shimmer ribbons/rings (alpha <= 0.18, ZERO sticks!)."""
    import studio_animation as SA  # noqa: E402
    rw0, rw1, tf = int(C.EV["rewind_start"]), int(C.EV["rewind_end"]), int(C.TOTAL_FRAMES)
    trk = bpy.data.objects.get("VFX_P24_RewindTrack")
    specs = (
        ("Mat_P24_RewGold", (1.0, 0.80, 0.44, 1.0), (1.0, 0.58, 0.16, 1.0), 1.45, 0.15, False),
        ("Mat_P24_RewCyan", (0.62, 0.88, 1.0, 1.0), (0.32, 0.68, 0.96, 1.0), 1.35, 0.14, False),
        ("Mat_P24_RewRing", (1.0, 0.82, 0.48, 1.0), (0.56, 0.86, 1.0, 1.0), 1.65, 0.18, True),
    )
    patched = 0
    for nm, c0, c1, em_s, max_a, is_ring in specs:
        if (m := bpy.data.materials.get(nm)) is None: continue
        m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, tc, sp, lw, ns, mxc, em, tr, mxa, lp, mxs, fd = (n(t) for t in (
            "ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight",
            "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeEmission", "ShaderNodeBsdfTransparent",
            "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeValue",
        ))
        if trk is not None: tc.object = trk
        lw.inputs["Blend"].default_value, ns.inputs["Scale"].default_value, em.inputs["Strength"].default_value = 0.34, 24.0, float(em_s)
        mxc.data_type, mxc.clamp_factor, mxc.inputs[6].default_value, mxc.inputs[7].default_value = "RGBA", True, c0, c1
        for fr, vl in ((1, 0.0), (max(1, rw0 - 1), 0.0), (min(rw1, rw0 + 4), 1.0), (max(rw0, rw1 - 5), 1.0), (min(tf, rw1 + 1), 0.0), (tf, 0.0)):
            fd.outputs[0].default_value = float(vl); fd.outputs[0].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(tc.outputs["UV"], sp.inputs["Vector"])
        fr_pw = W4SH._math(nt, "POWER", W4SH._math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4, clamp=True), 2.5 if is_ring else 1.8, clamp=True)
        if is_ring:
            env = fr_pw; nt.links.new(lw.outputs["Facing"], mxc.inputs[0])
        else:
            v_e = W4SH._math(nt, "SUBTRACT", 1.0, W4SH._math(nt, "MULTIPLY", W4SH._math(nt, "ABSOLUTE", W4SH._math(nt, "SUBTRACT", sp.outputs["Y"], 0.5)), 2.0), clamp=True)
            u_e = W4SH._math(nt, "MULTIPLY", W4SH._math(nt, "SUBTRACT", 1.0, sp.outputs["X"], clamp=True), W4SH._math(nt, "MINIMUM", W4SH._math(nt, "MULTIPLY", sp.outputs["X"], 6.0), 1.0), clamp=True)
            env = W4SH._math(nt, "MULTIPLY", fr_pw, W4SH._math(nt, "MULTIPLY", u_e, W4SH._math(nt, "POWER", W4SH._math(nt, "MAXIMUM", v_e, 1e-4, clamp=True), 1.2, clamp=True), clamp=True), clamp=True)
            nt.links.new(sp.outputs["X"], mxc.inputs[0])
        al = W4SH._math(nt, "MULTIPLY", W4SH._math(nt, "MULTIPLY", env, ns.outputs["Fac"], clamp=True), W4SH._math(nt, "MULTIPLY", fd.outputs[0], float(max_a), clamp=True), clamp=True)
        for a, b in ((mxc.outputs[2], em.inputs["Color"]), (al, mxa.inputs["Fac"]), (tr.outputs["BSDF"], mxa.inputs[1]),
                     (em.outputs["Emission"], mxa.inputs[2]), (lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]),
                     (mxa.outputs["Shader"], mxs.inputs[1]), (tr.outputs["BSDF"], mxs.inputs[2]), (mxs.outputs["Shader"], out.inputs["Surface"])):
            nt.links.new(a, b)
        patched += 1
    for k in (1, 3, 5):
        if (rb := bpy.data.objects.get(f"VFX_P24_RewRibbon_{k}")) is not None:
            rb.hide_render = rb.hide_viewport = True; rb.animation_data_clear()
    return patched
