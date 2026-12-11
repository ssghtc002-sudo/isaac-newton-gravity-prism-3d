"""cornershot_lcd_tex.py — Pure-NumPy 1024x640 Packed Tactical Live-Cam LCD Texture for `cornershot-hinge-gun` (<= 290 lines).

Zero PIL/font dependencies (100% deterministic on local, Colab, Modal & AWS SageMaker Blender 5.3.0).
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

import cornershot_contract as C
import studio_animation as SA

LCD_W, LCD_H = 1024, 640

# Crisp 5x7 uppercase bitmap glyphs (MSB=left, row 0=top) for razor-sharp MIL-SPEC HUD readouts
_FONT_5X7: dict[str, tuple[int, ...]] = {
    " ": (0, 0, 0, 0, 0, 0, 0),
    "-": (0, 0, 0, 14, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 12, 12),
    ":": (0, 4, 0, 0, 0, 4, 0),
    "[": (14, 8, 8, 8, 8, 8, 14),
    "]": (14, 2, 2, 2, 2, 2, 14),
    "°": (6, 9, 6, 0, 0, 0, 0),
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 6, 8, 16, 31),
    "3": (14, 17, 1, 6, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2),
    "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 2, 12),
    "A": (14, 17, 17, 31, 17, 17, 17),
    "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "G": (14, 17, 16, 23, 17, 17, 15),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "X": (17, 17, 10, 4, 10, 17, 17),
}


def _fill_rect(buf: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[float, float, float], alpha: float = 1.0) -> None:
    xa, xb = max(0, int(x0)), min(buf.shape[1], int(x1))
    ya, yb = max(0, int(y0)), min(buf.shape[0], int(y1))
    if xa >= xb or ya >= yb:
        return
    c = np.array(col, dtype=np.float32)
    buf[ya:yb, xa:xb] = buf[ya:yb, xa:xb] * (1.0 - alpha) + c * alpha


def _draw_text(buf: np.ndarray, x: int, y: int, text: str, scale: int, col: tuple[float, float, float], alpha: float = 0.96) -> None:
    """Draw crisp bitmap HUD string (y in top-down screen coords)."""
    cx = x
    for ch in text.upper():
        rows = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for r_idx, bits in enumerate(rows):
            for c_idx in range(5):
                if bits & (1 << (4 - c_idx)):
                    px, py = cx + c_idx * scale, y + r_idx * scale
                    _fill_rect(buf, px - 1, py - 1, px + scale + 1, py + scale + 1, (0.01, 0.04, 0.03), 0.45 * alpha)
                    _fill_rect(buf, px, py, px + scale, py + scale, col, alpha)
        cx += 6 * scale


def _render_corridor_and_target(w: int, h: int) -> np.ndarray:
    """Synthesize realistic perspective concrete urban corridor, corner pillar & tactical human silhouette target."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / float(w), yy / float(h)
    vx, vy = 0.54, 0.49  # Vanishing point centered on downrange hallway target
    dx, dy = u - vx, v - vy

    # Deterministic multi-frequency concrete grain (pure numpy, zero external textures)
    rng = np.random.default_rng(7063)
    n_lo = rng.normal(0.0, 1.0, (h // 8, w // 8)).astype(np.float32)
    n_lo = np.repeat(np.repeat(n_lo, 8, axis=0), 8, axis=1)
    n_hi = rng.normal(0.0, 1.0, (h, w)).astype(np.float32)
    grain = 0.65 * n_lo + 0.35 * n_hi

    # Perspective corridor planes: left wall, right wall, ceiling, wet asphalt/concrete floor, recessed back doorway
    left_wall = (dx < -0.14) & (np.abs(dy) < np.abs(dx) * 1.18 + 0.02)
    right_wall = (dx > 0.14) & (np.abs(dy) < np.abs(dx) * 1.18 + 0.02)
    floor = (dy >= 0.0) & (~left_wall) & (~right_wall) & (dy > 0.14)
    ceiling = (dy < 0.0) & (~left_wall) & (~right_wall) & (dy < -0.17)
    back_bay = (~left_wall) & (~right_wall) & (~floor) & (~ceiling)

    # Base corridor luminance (night-vision / tactical green-phosphor camera sensor palette)
    lum = np.full((h, w), 0.14, dtype=np.float32)

    # Perspective depth factor (brighter near overhead bulkhead light at hallway center, darker near edges)
    dist_vp = np.sqrt((dx * 1.35) ** 2 + (dy * 1.15) ** 2)
    hall_glow = np.exp(-((dx / 0.24) ** 2 + ((dy + 0.06) / 0.34) ** 2))

    # Ceiling with recessed concrete beams + overhead tactical bulkhead lamp
    ceil_beams = 0.06 * np.sin(np.clip(0.14 / np.maximum(0.04, -dy), 0.0, 12.0) * 6.5)
    lum[ceiling] = 0.11 + 0.16 * hall_glow[ceiling] + ceil_beams[ceiling] + 0.015 * grain[ceiling]

    # Left & right perspective concrete corridor walls with architectural formwork bands + pilasters
    z_l = 0.20 / np.maximum(0.08, -dx)
    z_r = 0.20 / np.maximum(0.08, dx)
    seam_l = np.where((np.abs(np.sin(z_l * 7.5)) > 0.975) | (np.abs(np.sin(dy * 18.0)) > 0.985), -0.055, 0.0)
    seam_r = np.where((np.abs(np.sin(z_r * 7.5)) > 0.975) | (np.abs(np.sin(dy * 18.0)) > 0.985), -0.055, 0.0)
    lum[left_wall] = 0.16 + 0.22 * hall_glow[left_wall] + seam_l[left_wall] + 0.024 * grain[left_wall]
    lum[right_wall] = 0.20 + 0.28 * hall_glow[right_wall] + seam_r[right_wall] + 0.024 * grain[right_wall]

    # Perspective wet concrete floor with soft specular hallway light reflection & expansion joints
    z_f = 0.18 / np.maximum(0.06, dy)
    floor_seam = np.where((np.abs(np.sin(z_f * 6.0)) > 0.98) | (np.abs(dx / np.maximum(0.06, dy)) < 0.025), -0.04, 0.0)
    floor_spec = 0.26 * np.exp(-((dx / 0.17) ** 2)) * np.clip(1.2 - dy * 1.6, 0.15, 1.0)
    lum[floor] = 0.12 + floor_spec[floor] + floor_seam[floor] + 0.020 * grain[floor]

    # Downrange back doorway arch & shadowed corridor depth
    door_open = back_bay & (np.abs(dx) < 0.105) & (dy > -0.145) & (dy < 0.145)
    door_frame = back_bay & (~door_open)
    lum[door_frame] = 0.26 + 0.18 * hall_glow[door_frame] + 0.018 * grain[door_frame]
    lum[door_open] = 0.08 + 0.16 * np.exp(-((dx[door_open] / 0.11) ** 2 + ((dy[door_open] + 0.05) / 0.18) ** 2))

    # Overhead practical hallway lamp fixture (soft bloom above doorway)
    lamp_mask = (np.abs(dx) < 0.055) & (np.abs(dy + 0.195) < 0.015)
    lamp_halo = 0.42 * np.exp(-((dx / 0.11) ** 2 + ((dy + 0.19) / 0.07) ** 2))
    lum = np.clip(lum + lamp_halo, 0.02, 1.0)
    lum[lamp_mask] = 0.96

    # Foreground left concrete corner pillar edge (matches 3D wall right next to barrel camera!)
    edge_x = 0.145 + 0.004 * np.sin(v * 26.0) + 0.002 * np.cos(v * 61.0)
    pillar_body = u < edge_x
    pillar_chamfer = (u >= edge_x) & (u < edge_x + 0.016)
    lum[pillar_body] = 0.055 + 0.025 * (u[pillar_body] / 0.15) + 0.016 * grain[pillar_body]
    lum[pillar_chamfer] = 0.30 + 0.035 * grain[pillar_chamfer]

    # Map monochrome corridor luminance into crisp MIL-SPEC tactical night-green phosphor RGB
    buf = np.zeros((h, w, 3), dtype=np.float32)
    buf[:, :, 0] = np.clip(lum * 0.34, 0.0, 1.0)
    buf[:, :, 1] = np.clip(lum * 0.95 + 0.02, 0.0, 1.0)
    buf[:, :, 2] = np.clip(lum * 0.60 + 0.01, 0.0, 1.0)

    # ── Downrange Tactical Human-Silhouette Target Stand (Centered at vx=0.54, vy=0.49) ──
    tx, ty = u - vx, v - vy
    # Steel A-frame stand base & mast
    stand_post = (np.abs(tx) < 0.007) & (ty > 0.11) & (ty < 0.21)
    stand_base = (np.abs(tx) < 0.058) & (ty > 0.195) & (ty < 0.212)
    buf[stand_post | stand_base] = np.array([0.08, 0.24, 0.18], dtype=np.float32)

    # Cardboard target backer rectangle behind dark tactical silhouette
    backer = (np.abs(tx) < 0.074) & (ty > -0.145) & (ty < 0.135)
    buf[backer] = np.array([0.19, 0.56, 0.38], dtype=np.float32)

    # Human-silhouette shape: head + neck + sloped tactical shoulders + upper torso + waist
    head = ((tx / 0.024) ** 2 + ((ty + 0.098) / 0.032) ** 2) <= 1.0
    neck = (np.abs(tx) < 0.012) & (ty >= -0.072) & (ty <= -0.048)
    shoulders = ((tx / 0.062) ** 2 + ((ty + 0.012) / 0.044) ** 2) <= 1.0
    torso = (np.abs(tx) < (0.056 - 0.08 * np.maximum(0.0, ty))) & (ty >= -0.032) & (ty <= 0.118)
    sil = head | neck | shoulders | torso

    # Thermal/IR highlighted human silhouette (warm amber-gold thermal core inside crisp dark tactical outline!)
    sil_edge = (
        (((tx / 0.028) ** 2 + ((ty + 0.098) / 0.037) ** 2) <= 1.0)
        | (((tx / 0.067) ** 2 + ((ty + 0.012) / 0.049) ** 2) <= 1.0)
        | ((np.abs(tx) < 0.060) & (ty >= -0.035) & (ty <= 0.123))
    ) & (~sil)
    buf[sil_edge] = np.array([0.04, 0.15, 0.11], dtype=np.float32)

    # Warm glowing thermal heat-signature gradient across torso & head (instant readability on phone screen!)
    heat_chest = np.exp(-((tx / 0.038) ** 2 + ((ty - 0.015) / 0.072) ** 2))
    heat_head = 0.92 * np.exp(-((tx / 0.019) ** 2 + ((ty + 0.098) / 0.025) ** 2))
    heat = np.clip(0.32 + 0.68 * np.maximum(heat_chest, heat_head), 0.0, 1.0)
    buf[sil, 0] = np.clip(0.35 + 0.65 * heat[sil], 0.0, 1.0)
    buf[sil, 1] = np.clip(0.55 + 0.42 * heat[sil], 0.0, 1.0)
    buf[sil, 2] = np.clip(0.14 + 0.22 * (heat[sil] ** 2), 0.0, 1.0)

    # Target scoring ring outlines on chest
    r_chest = np.sqrt((tx / 0.032) ** 2 + ((ty - 0.015) / 0.048) ** 2)
    ring_mask = sil & ((np.abs(r_chest - 0.55) < 0.045) | (np.abs(r_chest - 1.05) < 0.045))
    buf[ring_mask] = buf[ring_mask] * 0.55 + np.array([0.05, 0.25, 0.12], dtype=np.float32) * 0.45

    # Crisp emerald laser aiming dot hitting center-mass of target silhouette!
    r_dot = np.sqrt((tx * w) ** 2 + ((ty - 0.012) * h) ** 2)
    dot_halo = np.exp(-(r_dot / 9.5) ** 2)
    dot_core = np.exp(-(r_dot / 3.2) ** 2)
    buf[:, :, 0] = np.clip(buf[:, :, 0] + 0.18 * dot_core, 0.0, 1.0)
    buf[:, :, 1] = np.clip(buf[:, :, 1] + 0.95 * dot_halo + 0.45 * dot_core, 0.0, 1.0)
    buf[:, :, 2] = np.clip(buf[:, :, 2] + 0.42 * dot_halo + 0.35 * dot_core, 0.0, 1.0)
    return buf


def _overlay_tactical_hud(buf: np.ndarray) -> None:
    """Layer razor-sharp MIL-SPEC green-phosphor reticle, lock brackets, readouts, scanlines & vignette."""
    h, w, _ = buf.shape
    cx, cy = int(w * 0.54), int(h * 0.502)
    hud_g = (0.18, 1.00, 0.68)
    hud_hi = (0.62, 1.00, 0.84)
    hud_red = (1.00, 0.24, 0.14)

    # Thin mil-dot crosshair with clean open center window around target torso
    _fill_rect(buf, cx - 220, cy - 1, cx - 44, cy + 2, hud_g, 0.88)
    _fill_rect(buf, cx + 44, cy - 1, cx + 220, cy + 2, hud_g, 0.88)
    _fill_rect(buf, cx - 1, cy - 165, cx + 2, cy - 42, hud_g, 0.88)
    _fill_rect(buf, cx - 1, cy + 42, cx + 2, cy + 165, hud_g, 0.88)
    for step in (-160, -120, -80, 80, 120, 160):
        _fill_rect(buf, cx + step - 1, cy - 8, cx + step + 2, cy + 9, hud_g, 0.80)
    for step in (-120, -80, 80, 120):
        _fill_rect(buf, cx - 8, cy + step - 1, cx + 9, cy + step + 2, hud_g, 0.80)

    # Sharp target lock-on corner brackets framing silhouette (`[  ]`)
    bx0, by0, bx1, by1, blen, bth = cx - 96, cy - 122, cx + 96, cy + 112, 34, 4
    for px, py, sx, sy in ((bx0, by0, 1, 1), (bx1, by0, -1, 1), (bx0, by1, 1, -1), (bx1, by1, -1, -1)):
        _fill_rect(buf, min(px, px + sx * blen), min(py, py + sy * bth), max(px, px + sx * blen), max(py, py + sy * bth), hud_hi, 0.96)
        _fill_rect(buf, min(px, px + sx * bth), min(py, py + sy * blen), max(px, px + sx * bth), max(py, py + sy * blen), hud_hi, 0.96)

    # Outer tactical frame corner ticks & top compass strip
    for x in range(180, w - 179, 28):
        th = 11 if (x - cx) % 112 == 0 else 6
        _fill_rect(buf, x, 24, x + 2, 24 + th, hud_g, 0.72)
    for y in range(140, h - 139, 32):
        tw = 12 if (y - cy) % 96 == 0 else 6
        _fill_rect(buf, w - 34 - tw, y, w - 34, y + 2, hud_g, 0.72)
    _fill_rect(buf, 22, 18, w - 22, 21, hud_g, 0.35)
    _fill_rect(buf, 22, h - 21, w - 22, h - 18, hud_g, 0.35)

    # Crisp HUD telemetry text overlays
    _fill_rect(buf, 34, 40, 50, 56, hud_red, 0.96)  # Live REC indicator dot
    _draw_text(buf, 62, 36, "LIVE CAM CH-01", 3, hud_hi, 0.96)
    _draw_text(buf, w - 268, 36, "HINGE 60.0°", 3, hud_g, 0.94)
    _draw_text(buf, 36, h - 62, "RNG 14.2M  1.8X", 3, hud_g, 0.94)
    _fill_rect(buf, w - 266, h - 72, w - 30, h - 30, (0.04, 0.24, 0.16), 0.78)
    _fill_rect(buf, w - 266, h - 72, w - 30, h - 69, hud_hi, 0.92)
    _fill_rect(buf, w - 266, h - 33, w - 30, h - 30, hud_hi, 0.92)
    _draw_text(buf, w - 252, h - 62, "[ TGT LOCK ]", 3, hud_hi, 0.98)

    # Subtle horizontal LCD scanlines + realistic barrel-camera circular vignette
    scan = (0.93 + 0.07 * np.sin(np.arange(h, dtype=np.float32) * (math.pi * 0.67)))[:, None, None]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rr = np.sqrt(((xx / w - 0.5) * 1.92) ** 2 + ((yy / h - 0.5) * 1.92) ** 2)
    vig = np.clip(1.0 - 0.42 * np.maximum(0.0, rr - 0.58) ** 1.65, 0.42, 1.0)[:, :, None]
    buf[:] = np.clip(buf * scan * vig, 0.0, 1.0)


def build_live_lcd_image(name: str = "CornerShot_LiveLCD_1024x640") -> Any:
    """Generate & pack a 1024x640 crisp tactical live corridor/target LCD feed image into `.blend`."""
    import bpy  # type: ignore[import-not-found]

    existing = bpy.data.images.get(name)
    if existing is not None:
        bpy.data.images.remove(existing)

    rgb_topdown = _render_corridor_and_target(LCD_W, LCD_H)
    _overlay_tactical_hud(rgb_topdown)

    # Blender `Image.pixels` stores bottom-to-top rows (v=0 at bottom, v=1 at top)
    rgb = np.ascontiguousarray(rgb_topdown[::-1, :, :], dtype=np.float32)
    rgba = np.ones((LCD_H, LCD_W, 4), dtype=np.float32)
    rgba[:, :, :3] = rgb

    img = bpy.data.images.new(name, width=LCD_W, height=LCD_H, alpha=True, float_buffer=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return img


def animate_lcd_emission_pulse(mat: Any) -> None:
    """Keyframe LCD emission strength multiplier synced to `camera_lock_on` (f=340) & Beat 2 lock pulse."""
    nt = getattr(mat, "node_tree", None)
    if nt is None:
        return
    val_node = nt.nodes.get("LCD_Emission_Gain")
    if val_node is None:
        return
    out_sock = val_node.outputs[0]
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=12, dense_windows=((216, 246), (326, 366), (450, 520)))
    for f in kfs:
        ff = float(f)
        p = C.video_feed_pulse(ff)
        lock_boost = 0.55 * C.smoothstep(328.0, 344.0, ff)
        # Subtle lock-acquisition flash right at EV["camera_lock_on"] = 340
        flash = 0.45 * math.exp(-((ff - 342.0) / 8.0) ** 2)
        out_sock.default_value = 1.15 + 0.95 * p + lock_boost + flash
        out_sock.keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(nt, interp="LINEAR")
