"""dollars_bill_tex.py — 2K Museum-Grade US $1 Intaglio Bill Face, 700-Sheet Edges & ABA $100 Strap (<= 290 lines)."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def _load_font(size: int, serif: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    order = (
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"),
        Path(__file__).resolve().parent.parent / "subtitles/fonts/DejaVuSans-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ) if serif else (
        Path(__file__).resolve().parent.parent / "subtitles/fonts/DejaVuSans-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    )
    for p in order:
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _cotton_rag_substrate(rng: np.random.Generator, h: int, w: int) -> np.ndarray:
    """Authentic warm muted sage-ivory cotton-linen rag paper (#c8ceb4 base, subtle woven fiber texture)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    weave = (
        0.5
        + 0.22 * np.sin(xx * 1.45) * np.cos(yy * 1.45)
        + 0.14 * np.sin((xx - yy) * 0.92)
        + 0.08 * np.cos((xx + yy) * 0.65)
    )
    mottle = (
        0.5
        + 0.26 * np.sin(xx * 0.0075 + 0.4) * np.cos(yy * 0.0115 - 0.3)
        + 0.20 * np.sin(xx * 0.019 - yy * 0.016)
        + 0.12 * np.cos(xx * 0.042 + yy * 0.034)
    )
    grain = rng.normal(0.0, 0.022, (h, w)).astype(np.float32)
    # Warm muted sage-ivory #c8ceb4 -> (0.784, 0.808, 0.706) modulated slightly by mottle & grain
    r = np.clip(0.790 - 0.055 * mottle + 0.018 * weave + grain, 0.10, 0.88)
    g = np.clip(0.812 - 0.050 * mottle + 0.020 * weave + grain, 0.11, 0.90)
    b = np.clip(0.708 - 0.062 * mottle + 0.015 * weave + grain, 0.08, 0.80)
    return np.stack([r, g, b], axis=-1)


def _paint_stippled_intaglio_portrait(rgb: np.ndarray, cx: int, cy: int, rx: int = 204, ry: int = 248) -> None:
    """Render high-contrast copperplate intaglio & cross-hatched Georgian bust portrait inside central oval."""
    h, w, _ = rgb.shape
    y0, y1 = max(0, cy - ry - 4), min(h, cy + ry + 4)
    x0, x1 = max(0, cx - rx - 4), min(w, cx + rx + 4)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    u = (xx - float(cx)) / float(rx)
    v = (yy - float(cy)) / float(ry)
    oval = (u * u + v * v) <= 1.0

    face_d = ((u + 0.04) / 0.36) ** 2 + ((v + 0.24) / 0.42) ** 2
    face_m = np.clip(1.0 - face_d, 0.0, 1.0)
    jaw_m = np.clip(1.0 - (((u + 0.03) / 0.28) ** 2 + ((v - 0.06) / 0.24) ** 2), 0.0, 1.0)
    head_m = np.maximum(face_m, 0.88 * jaw_m)

    wig_l = np.exp(-(((u + 0.42) / 0.23) ** 2 + ((v + 0.19) / 0.37) ** 2))
    wig_r = np.exp(-(((u - 0.36) / 0.22) ** 2 + ((v + 0.15) / 0.35) ** 2))
    wig_top = np.exp(-(((u + 0.02) / 0.45) ** 2 + ((v + 0.62) / 0.20) ** 2))
    wig_wave = 0.50 + 0.50 * np.sin(v * 28.0 + u * 9.0) * np.cos(u * 15.0)
    wig_m = np.clip((wig_l + wig_r + 0.92 * wig_top) * (1.0 - 0.88 * np.clip(face_m * 2.3, 0.0, 1.0)), 0.0, 1.0)

    brow = np.exp(-(((u + 0.04) / 0.25) ** 2 + ((v + 0.35) / 0.050) ** 2))
    eye_l = np.exp(-(((u + 0.15) / 0.078) ** 2 + ((v + 0.26) / 0.042) ** 2))
    eye_r = np.exp(-(((u - 0.08) / 0.078) ** 2 + ((v + 0.26) / 0.042) ** 2))
    nose = np.exp(-(((u + 0.05) / 0.052) ** 2 + ((v + 0.16) / 0.14) ** 2))
    cheek_l = np.exp(-(((u + 0.19) / 0.11) ** 2 + ((v + 0.12) / 0.10) ** 2))
    cheek_r = np.exp(-(((u - 0.13) / 0.11) ** 2 + ((v + 0.13) / 0.10) ** 2))
    mouth = np.exp(-(((u + 0.03) / 0.12) ** 2 + ((v + 0.01) / 0.022) ** 2))
    chin = np.exp(-(((u + 0.03) / 0.11) ** 2 + ((v - 0.10) / 0.075) ** 2))

    coat_m = ((v > 0.19 + 0.32 * (u * u)) & (np.abs(u) < 0.94)).astype(np.float32)
    cravat_m = np.clip(1.0 - (((u + 0.01) / (0.18 * (1.0 + 0.5 * np.clip(v - 0.20, 0.0, 0.6)))) ** 2 + ((v - 0.44) / 0.30) ** 2), 0.0, 1.0) * coat_m
    lapel_l = np.exp(-(((u + 0.24 + 0.12 * (v - 0.30)) / 0.065) ** 2)) * coat_m
    lapel_r = np.exp(-(((u - 0.22 - 0.12 * (v - 0.30)) / 0.065) ** 2)) * coat_m

    # High-contrast intaglio studio portrait values [0=deep charcoal-green ink, 1=bright sage-ivory paper]
    side_shade = np.clip(0.76 - 0.68 * u - 0.16 * v, 0.05, 0.98)
    bg_tone = 0.20 + 0.14 * np.exp(-(((u + 0.08) / 0.48) ** 2 + ((v + 0.14) / 0.48) ** 2))
    nose_shad = np.exp(-(((u - 0.015) / 0.048) ** 2 + ((v + 0.15) / 0.13) ** 2))
    jaw_edge = np.exp(-(((np.sqrt(np.clip(face_d, 0.0, 4.0)) - 0.93) / 0.085) ** 2))
    face_tone = np.clip(
        side_shade * (0.72 + 0.34 * np.sqrt(np.clip(head_m, 0.0, 1.0)))
        + 0.32 * nose + 0.18 * cheek_l + 0.08 * cheek_r + 0.18 * chin + 0.08 * brow
        - 0.78 * (eye_l + eye_r) - 0.62 * mouth - 0.40 * nose_shad - 0.42 * jaw_edge,
        0.03, 0.98,
    )
    wig_tone = np.clip(0.38 + 0.54 * wig_wave * (0.82 - 0.38 * u), 0.06, 0.94)
    coat_tone = np.clip(0.04 + 0.12 * (lapel_l + lapel_r) + 0.04 * np.sin((u * 18.0 + v * 10.0)), 0.01, 0.22)
    cravat_tone = np.clip(0.86 + 0.14 * np.sin(u * 42.0 + v * 12.0) - 0.18 * v, 0.35, 0.98)

    tone = bg_tone.copy()
    tone = np.where(coat_m > 0.5, coat_tone, tone)
    tone = np.where(cravat_m > 0.18, cravat_tone, tone)
    tone = np.where(wig_m > 0.20, wig_tone * np.clip(wig_m * 1.45, 0.0, 1.0) + tone * (1.0 - np.clip(wig_m * 1.45, 0.0, 1.0)), tone)
    f_alpha = np.clip(head_m * 2.8, 0.0, 1.0)
    tone = f_alpha * face_tone + (1.0 - f_alpha) * tone

    curve_warp = 0.12 * np.sin(u * 3.14159) * f_alpha + 0.06 * np.cos(u * 6.0) * wig_m
    h_lines = 0.5 + 0.5 * np.sin((yy * 1.08 + curve_warp * 18.0) * 1.05)
    d1_lines = 0.5 + 0.5 * np.sin((xx * 0.74 + yy * 0.74) * 1.12)
    d2_lines = 0.5 + 0.5 * np.sin((xx * 0.74 - yy * 0.74) * 1.12)
    stipple = 0.5 + 0.5 * np.sin(xx * 1.55) * np.sin(yy * 1.55)

    ink_cov = (
        0.58 * (h_lines > np.clip(tone * 1.02, 0.02, 0.98)).astype(np.float32)
        + 0.34 * (d1_lines > np.clip(tone * 1.32, 0.02, 0.99)).astype(np.float32)
        + 0.26 * (d2_lines > np.clip(tone * 1.65, 0.02, 0.99)).astype(np.float32)
        + 0.18 * (stipple > np.clip(tone * 1.12, 0.03, 0.98)).astype(np.float32)
    )
    ink_cov = np.clip(ink_cov, 0.0, 0.98)

    # Deep charcoal-green #182419 Bureau intaglio ink over warm sage-ivory cotton-rag paper
    patch = rgb[y0:y1, x0:x1].astype(np.float32)
    ink_col = np.array([18.0, 30.0, 20.0], dtype=np.float32)
    m3 = (oval.astype(np.float32) * ink_cov)[..., None]
    rgb[y0:y1, x0:x1] = np.clip(patch * (1.0 - m3) + ink_col * m3, 0.0, 255.0).astype(np.uint8)


def _draw_guilloche_face(w: int = 2048, h: int = 1024) -> Image.Image:
    """Render high-contrast 2K US $1 intaglio bill face: deep #182419 cross-hatch bust, crisp filigree & seals."""
    rng = np.random.default_rng(177603)
    rgb = (_cotton_rag_substrate(rng, h, w) * 255.0).astype(np.uint8)
    cx0, cy0 = w // 2, h // 2
    _paint_stippled_intaglio_portrait(rgb, cx0, cy0, rx=204, ry=248)

    img = Image.fromarray(rgb, mode="RGB")
    dr = ImageDraw.Draw(img, "RGBA")

    ink_blk = (18, 28, 19, 255)     # Deep charcoal-green #182419 Bureau intaglio ink
    ink_mid = (24, 38, 25, 248)     # Crisp dark guilloche lathe linework
    ink_soft = (42, 62, 42, 205)    # Rich engraved filigree fill
    ink_grn = (10, 82, 30, 255)     # Bold crisp dark Treasury green seal & serial numbers
    paper_hi = (196, 202, 174, 248)

    px, py = 54, 44
    dr.rectangle([px, py, w - px, h - py], outline=ink_blk, width=18)
    dr.rectangle([px + 22, py + 18, w - px - 22, h - py - 18], outline=ink_blk, width=8)
    dr.rectangle([px + 76, py + 62, w - px - 76, h - py - 62], outline=ink_blk, width=7)

    # True cycloidal counter-scrolling guilloche lathe ribbons along all 4 sides
    for phase in (0.0, 1.57, 3.14):
        pts_t, pts_b = [], []
        for x in range(px + 24, w - px - 24, 4):
            y_off = 18.0 * math.sin(x * 0.058 + phase) + 6.5 * math.cos(x * 0.174 - phase)
            pts_t.append((x, py + 40 + y_off))
            pts_b.append((x, h - py - 40 - y_off))
        dr.line(pts_t, fill=ink_blk if phase == 0.0 else ink_mid, width=4)
        dr.line(pts_b, fill=ink_blk if phase == 0.0 else ink_mid, width=4)
        pts_l, pts_r = [], []
        for y in range(py + 22, h - py - 22, 4):
            x_off = 21.0 * math.sin(y * 0.062 + phase) + 7.5 * math.cos(y * 0.186 - phase)
            pts_l.append((px + 49 + x_off, y))
            pts_r.append((w - px - 49 - x_off, y))
        dr.line(pts_l, fill=ink_blk if phase == 0.0 else ink_mid, width=4)
        dr.line(pts_r, fill=ink_blk if phase == 0.0 else ink_mid, width=4)

    # Fine engraved background lathe cross-hatching (outside central portrait oval)
    for x in range(px + 80, w - px - 80, 13):
        dr.line([(x, py + 66), (x, h - py - 66)], fill=(26, 40, 26, 52), width=1)
    for y in range(py + 68, h - py - 68, 11):
        dr.line([(px + 80, y), (w - px - 80, y)], fill=(26, 40, 26, 48), width=1)

    # Ornate high-contrast radiating portrait oval bezel
    dr.ellipse([cx0 - 254, cy0 - 298, cx0 + 254, cy0 + 298], outline=ink_blk, width=16)
    dr.ellipse([cx0 - 234, cy0 - 278, cx0 + 234, cy0 + 278], outline=ink_mid, width=9)
    for k in range(72):
        a = 2.0 * math.pi * k / 72.0
        dr.line(
            [(cx0 + 206 * math.cos(a), cy0 + 250 * math.sin(a)), (cx0 + 250 * math.cos(a), cy0 + 294 * math.sin(a))],
            fill=ink_blk, width=4,
        )
    dr.ellipse([cx0 - 206, cy0 - 250, cx0 + 206, cy0 + 250], outline=ink_blk, width=9)

    f_hdr, f_sub, f_bot = _load_font(48, True), _load_font(30, True), _load_font(62, True)
    f_one, f_ser, f_seal = _load_font(108, True), _load_font(44, False), _load_font(36, True)
    f_tiny = _load_font(22, True)

    dr.text((cx0, py + 100), "FEDERAL RESERVE NOTE", fill=ink_blk, font=f_hdr, anchor="mm")
    dr.text((cx0, py + 146), "THE UNITED STATES OF AMERICA", fill=ink_blk, font=f_sub, anchor="mm")
    dr.text((cx0, h - py - 94), "ONE DOLLAR", fill=ink_blk, font=f_bot, anchor="mm")
    dr.text((cx0 - 495, h - py - 156), "THIS NOTE IS LEGAL TENDER", fill=ink_blk, font=f_tiny, anchor="mm")
    dr.text((cx0 + 495, h - py - 156), "SERIES 2021", fill=ink_blk, font=f_tiny, anchor="mm")

    # Four bold ornate lathe-rosette corner "1" medallions
    for cx, cy in (
        (px + 142, py + 116), (w - px - 142, py + 116),
        (px + 142, h - py - 116), (w - px - 142, h - py - 116),
    ):
        dr.ellipse([cx - 106, cy - 80, cx + 106, cy + 80], fill=ink_soft, outline=ink_blk, width=11)
        for k in range(32):
            a = 2.0 * math.pi * k / 32.0
            dr.line([(cx + 76 * math.cos(a), cy + 56 * math.sin(a)), (cx + 102 * math.cos(a), cy + 76 * math.sin(a))], fill=ink_blk, width=4)
        dr.ellipse([cx - 76, cy - 56, cx + 76, cy + 56], fill=paper_hi, outline=ink_blk, width=7)
        dr.text((cx, cy - 4), "1", fill=ink_blk, font=f_one, anchor="mm")

    # Left Federal Reserve black seal & right starburst Treasury green seal w/ inner shield + bold serials
    sx_l, sx_r = cx0 - 495, cx0 + 495
    for k in range(44):
        a = 2.0 * math.pi * k / 44.0
        dr.line([(sx_l + 92 * math.cos(a), cy0 + 92 * math.sin(a)), (sx_l + 120 * math.cos(a), cy0 + 120 * math.sin(a))], fill=ink_blk, width=5)
        dr.line([(sx_r + 86 * math.cos(a), cy0 + 86 * math.sin(a)), (sx_r + 120 * math.cos(a), cy0 + 120 * math.sin(a))], fill=ink_grn, width=5)
    dr.ellipse([sx_l - 96, cy0 - 96, sx_l + 96, cy0 + 96], fill=paper_hi, outline=ink_blk, width=11)
    dr.ellipse([sx_l - 76, cy0 - 76, sx_l + 76, cy0 + 76], outline=ink_blk, width=5)
    dr.text((sx_l, cy0 - 4), "B", fill=ink_blk, font=f_one, anchor="mm")

    dr.ellipse([sx_r - 94, cy0 - 94, sx_r + 94, cy0 + 94], fill=(28, 96, 38, 210), outline=ink_grn, width=11)
    dr.ellipse([sx_r - 70, cy0 - 70, sx_r + 70, cy0 + 70], outline=paper_hi, width=4)
    dr.polygon([(sx_r - 36, cy0 - 34), (sx_r + 36, cy0 - 34), (sx_r + 32, cy0 + 18), (sx_r, cy0 + 46), (sx_r - 32, cy0 + 18)], outline=paper_hi, width=4)
    dr.text((sx_r, cy0 - 2), "ONE", fill=ink_blk, font=f_seal, anchor="mm")
    dr.text((sx_l, cy0 + 182), "B 48201960 A", fill=ink_grn, font=f_ser, anchor="mm")
    dr.text((sx_r, cy0 - 186), "B 48201960 A", fill=ink_grn, font=f_ser, anchor="mm")

    # Authentic red & blue embedded cotton-linen security micro-fibers
    for _ in range(360):
        fx, fy = int(rng.integers(52, w - 52)), int(rng.integers(52, h - 52))
        ang, ln = float(rng.uniform(0.0, 2.0 * math.pi)), float(rng.uniform(12.0, 26.0))
        col = (146, 34, 40, 155) if rng.random() < 0.5 else (30, 54, 130, 155)
        dr.line([(fx, fy), (int(fx + ln * math.cos(ang)), int(fy + ln * math.sin(ang)))], fill=col, width=2)

    return img.filter(ImageFilter.UnsharpMask(radius=1.0, percent=110, threshold=2))


def _draw_stack_edge_striations(w: int = 2048, h: int = 1024) -> Image.Image:
    """Ultra-dense 700-sheet irregular sage-ivory/pale-green paper edge striations with dark micro-gaps & bundle seams."""
    rng = np.random.default_rng(177602)
    x = np.linspace(0.0, 1.0, w, dtype=np.float32)
    y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]

    sheet_f = x * 700.0
    sheet_idx = np.clip(sheet_f.astype(np.int32), 0, 699)
    frac = sheet_f - np.floor(sheet_f)
    per_lum = rng.normal(0.0, 0.088, 700).astype(np.float32)
    per_grn = rng.normal(0.0, 0.042, 700).astype(np.float32)
    micro_gap = -0.23 * np.exp(-((frac - 0.08) / 0.14) ** 2)
    deep_gap_mask = (rng.random(700) < 0.095).astype(np.float32)[sheet_idx]
    deep_gap = -0.19 * deep_gap_mask * np.exp(-((frac - 0.10) / 0.22) ** 2)
    bundle_seam = -0.28 * np.exp(-(((x * 7.0) - np.round(x * 7.0)) / 0.0085) ** 2)
    col_var = per_lum[sheet_idx] + micro_gap + deep_gap + bundle_seam

    wobble = 0.022 * np.sin(y * 16.0 + sheet_idx[None, :] * 0.7)
    edge_soft = np.clip((np.abs(y - 0.5) - 0.24) / 0.26, 0.0, 1.0)
    ink_band = 0.080 * (edge_soft ** 1.6) + 0.024 * (np.sin(y * 28.0) ** 2)
    noise = rng.normal(0.0, 0.026, (h, w)).astype(np.float32)

    r = np.clip(0.595 + col_var[None, :] + wobble - ink_band * 0.72 + noise, 0.05, 0.84)
    g = np.clip(0.620 + col_var[None, :] + per_grn[sheet_idx][None, :] + wobble - ink_band * 0.22 + noise, 0.06, 0.86)
    b = np.clip(0.510 + col_var[None, :] + wobble - ink_band * 0.82 + noise, 0.04, 0.76)
    return Image.fromarray((np.stack([r, g, b], axis=-1) * 255.0).astype(np.uint8), mode="RGB")


def _draw_currency_strap_100(w: int = 1024, h: int = 256) -> Image.Image:
    """Authentic ABA $100 kraft-ivory & bold navy-blue/brown printed paper currency strap (right-reading)."""
    rng = np.random.default_rng(100100)
    grain = rng.normal(0.0, 0.024, (h, w)).astype(np.float32)
    r = np.clip(0.73 + grain, 0.0, 1.0)
    g = np.clip(0.68 + grain, 0.0, 1.0)
    b = np.clip(0.52 + grain, 0.0, 1.0)
    img = Image.fromarray((np.stack([r, g, b], axis=-1) * 255.0).astype(np.uint8), mode="RGB")
    dr = ImageDraw.Draw(img, "RGBA")

    aba_blue = (20, 56, 122, 246)
    kraft_brn = (98, 60, 32, 232)
    dr.rectangle([0, 0, w, 34], fill=aba_blue)
    dr.rectangle([0, h - 34, w, h], fill=aba_blue)
    dr.rectangle([0, 38, w, 48], fill=kraft_brn)
    dr.rectangle([0, h - 48, w, h - 38], fill=kraft_brn)

    f_big, f_sm = _load_font(86, False), _load_font(17, False)
    for cx in (256, 768):
        dr.text((cx, h // 2 - 12), "$100", fill=aba_blue, font=f_big, anchor="mm")
        dr.text((cx, h - 68), "ONE HUNDRED DOLLARS", fill=kraft_brn, font=f_sm, anchor="mm")
    return img.filter(ImageFilter.GaussianBlur(radius=0.25))


def ensure_bill_textures(assets_dir: Path, force: bool = False) -> tuple[Path, Path, Path]:
    """Generate 2K US $1 bill face, 700-sheet edge striations & ABA $100 strap PNGs into `assets_dir`."""
    assets_dir.mkdir(parents=True, exist_ok=True)
    front_p = assets_dir / "dollar_bill_front.png"
    edge_p = assets_dir / "dollar_bill_edge.png"
    strap_p = assets_dir / "dollar_strap_100.png"
    if force or not front_p.is_file():
        _draw_guilloche_face().save(front_p, optimize=True)
        print(f"[BillTex] Wrote {front_p.name} ({front_p.stat().st_size // 1024} KB)", flush=True)
    if force or not edge_p.is_file():
        _draw_stack_edge_striations().save(edge_p, optimize=True)
        print(f"[BillTex] Wrote {edge_p.name} ({edge_p.stat().st_size // 1024} KB)", flush=True)
    if force or not strap_p.is_file():
        _draw_currency_strap_100().save(strap_p, optimize=True)
        print(f"[BillTex] Wrote {strap_p.name} ({strap_p.stat().st_size // 1024} KB)", flush=True)
    return front_p, edge_p, strap_p


if __name__ == "__main__":
    ensure_bill_textures(Path(__file__).resolve().parent.parent / "assets", force=True)
