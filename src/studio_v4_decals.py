"""studio_v4_decals.py — Deterministic 2048x2048 UV Decal & V5 PBR Mask Generator (PIL + NumPy, <=348L)."""
from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

SZ, _FD, V5_CACHE_DIR = 2048, "/usr/share/fonts/truetype", "assets/v4_decals"
_FN = {"b": f"{_FD}/dejavu/DejaVuSans-Bold.ttf", "r": f"{_FD}/dejavu/DejaVuSans.ttf", "m": f"{_FD}/dejavu/DejaVuSansMono-Bold.ttf", "s": f"{_FD}/dejavu/DejaVuSerif-Bold.ttf", "bi": f"{_FD}/liberation/LiberationSans-BoldItalic.ttf"}
_FC: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}
_f = lambda k, sz: _FC.setdefault((k, sz), ImageFont.truetype(_FN[k], sz))
_ct = lambda d, xy, t, fnt, col: d.text(xy, t, font=fnt, fill=col, anchor="mm")
_KBD_ROWS = [
    [("ESC", 1.3), *[(f"F{i}", 1) for i in range(1, 13)], ("PWR", 1.2)],
    [("`", 1), *[(c, 1) for c in "1234567890-="], ("DEL", 1.5)],
    [("TAB", 1.5), *[(c, 1) for c in "QWERTYUIOP[]\\"]],
    [("CAPS", 1.8), *[(c, 1) for c in "ASDFGHJKL;'"], ("RETURN", 1.7)],
    [("SHIFT", 2.3), *[(c, 1) for c in "ZXCVBNM,./"], ("SHIFT", 2.2)],
    [("FN", 1.1), ("CTRL", 1.2), ("OPT", 1.2), ("CMD", 1.4), ("", 5.2), ("CMD", 1.4), ("OPT", 1.1), ("◀", 0.9), ("▲▼", 0.9), ("▶", 0.9)],
]

def _vg(c0: tuple[int, int, int], c1: tuple[int, int, int]) -> Image.Image:
    t = np.linspace(0.0, 1.0, SZ, dtype=np.float32)[:, None]
    arr = np.round(np.array(c0, dtype=np.float32) * (1.0 - t) + np.array(c1, dtype=np.float32) * t).astype(np.uint8)
    return Image.fromarray(np.broadcast_to(arr[:, None, :], (SZ, SZ, 3)).copy(), mode="RGB")

def _save(im: Image.Image, root: Path, rel: str, mode: str = "RGB") -> Path:
    p = root / rel; p.parent.mkdir(parents=True, exist_ok=True)
    im.convert(mode).save(p, format="PNG", optimize=True, compress_level=9); return p

def _save_v5(im: Image.Image, root: Path, name: str, ep_dir: str | None = None, mode: str = "RGB") -> Path:
    out = _save(im, root, f"{V5_CACHE_DIR}/{name}", mode=mode)
    if ep_dir: _save(im, root, f"{ep_dir}/{name}", mode=mode)
    return out

def _seg7(d: ImageDraw.ImageDraw, ch: str, x: int, y: int, w: int, h: int, th: int, on: tuple, off: tuple) -> None:
    lit = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgcde", "7": "abc", "8": "abcdefg", "9": "abcfgd"}[ch]
    g, mh = th // 2 + 4, h // 2
    ps = {"a": [(x + g, y), (x + w - g, y), (x + w - g - th, y + th), (x + g + th, y + th)], "b": [(x + w, y + g), (x + w, y + mh - g), (x + w - th, y + mh - g - th // 2), (x + w - th, y + g + th)], "c": [(x + w, y + mh + g), (x + w, y + h - g), (x + w - th, y + h - g - th), (x + w - th, y + mh + g + th // 2)], "d": [(x + g + th, y + h - th), (x + w - g - th, y + h - th), (x + w - g, y + h), (x + g, y + h)], "e": [(x, y + mh + g), (x + th, y + mh + g + th // 2), (x + th, y + h - g - th), (x, y + h - g)], "f": [(x, y + g), (x + th, y + g + th), (x + th, y + mh - g - th // 2), (x, y + mh - g)], "g": [(x + g, y + mh), (x + g + th, y + mh - th // 2), (x + w - g - th, y + mh - th // 2), (x + w - g, y + mh), (x + w - g - th, y + mh + th // 2), (x + g + th, y + mh + th // 2)]}
    for k, pts in ps.items(): d.polygon(pts, fill=on if k in lit else off)

def gen_clock_314am(root: Path) -> Path:
    im, gl = Image.new("RGB", (SZ, SZ), (8, 8, 10)), Image.new("RGB", (SZ, SZ), (0, 0, 0))
    d, gd = ImageDraw.Draw(im), ImageDraw.Draw(gl)
    d.rounded_rectangle((36, 36, SZ - 36, SZ - 36), radius=72, fill=(14, 14, 18), outline=(48, 48, 56), width=14)
    d.rounded_rectangle((96, 140, SZ - 96, SZ - 140), radius=40, fill=(6, 4, 6), outline=(34, 20, 22), width=6)
    for dr, on, off in ((d, (255, 38, 28), (30, 8, 8)), (gd, (255, 45, 25), (0, 0, 0))):
        for ch, dx, dw in (("3", 215, 350), ("1", 795, 310), ("4", 1205, 350)): _seg7(dr, ch, dx, 620, dw, 760, 68, on, off)
        for cy in (840, 1160): dr.ellipse((640, cy - 36, 712, cy + 36), fill=on)
        dr.ellipse((1622, 682, 1678, 738), fill=on); _ct(dr, (1802, 710), "AM", _f("b", 100), on)
        dr.ellipse((1625, 825, 1675, 875), fill=(255, 110, 30)); _ct(dr, (1802, 850), "ALM", _f("b", 62), (255, 110, 30))
    im = ImageChops.screen(ImageChops.screen(im, gl.filter(ImageFilter.GaussianBlur(28))), gl.filter(ImageFilter.GaussianBlur(8)))
    d2 = ImageDraw.Draw(im); _ct(d2, (SZ // 2, 230), "GOYAL QUARTZ   •   SNOOZE / SLEEP", _f("b", 52), (110, 110, 122)); _ct(d2, (SZ // 2, SZ - 210), "PM  ○     ALARM 1  ●     AUTO DIM", _f("r", 42), (82, 82, 92))
    return _save(im, root, "episodes/how-many-pillows-stop-bullet/assets/v4_clock_314am.png")

def _draw_laptop_screen_img() -> Image.Image:
    im = _vg((12, 20, 38), (22, 46, 78)); d = ImageDraw.Draw(im)
    for r, col in ((900, (24, 72, 118)), (620, (30, 102, 148)), (360, (42, 138, 178))): d.ellipse((SZ - r - 180, -r // 3, SZ + r // 2, r + 260), fill=col)
    im = im.filter(ImageFilter.GaussianBlur(42)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, SZ, 76), fill=(10, 14, 24)); d.text((38, 18), "GOYAL OS 14.2   File   Edit   View   Terminal   Help", font=_f("b", 34), fill=(225, 236, 248)); d.text((1580, 18), "Wi-Fi  98%   3:14 PM", font=_f("b", 34), fill=(215, 232, 248))
    for x0, x1, ttl in ((70, 1020, "ballistics_sim.py — zsh"), (1065, 1978, "VELOCITY DECAY CURVE — LIVE")):
        d.rounded_rectangle((x0, 140, x1, 1710), radius=26, fill=(14, 18, 28), outline=(72, 108, 148), width=4); d.rounded_rectangle((x0, 140, x1, 210), radius=26, fill=(24, 30, 44)); d.text((x0 + (190 if x0 < 500 else 45), 158), ttl, font=_f("m" if x0 < 500 else "b", 32), fill=(150, 215, 250))
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))): d.ellipse((106 + i * 44, 162, 134 + i * 44, 190), fill=c)
    lines = [
        ("$ ./run_test --caliber 9mm --target laptop", (90, 235, 175)), ("LOAD: 9x19mm Luger 115gr FMJ", (220, 232, 245)),
        ("MUZZLE_VEL : 360.0 m/s (1181 fps)", (125, 210, 255)), ("KINETIC_E  : 480.2 Joules", (255, 205, 90)),
        ("CHASSIS    : 6061-T6 Aluminum 2.2mm", (215, 226, 240)), ("BATTERY    : Li-Po 6-Cell Pack [HAZARD]", (255, 115, 105)),
        ("----------------------------------------", (88, 105, 130)), ("[01] LAPTOP #1 : PENETRATED (v=268 m/s)", (255, 128, 112)),
        ("[02] LAPTOP #2 : PENETRATED (v=154 m/s)", (255, 165, 95)), ("[02] BATTERY   : THERMAL RUNAWAY FIRE!", (255, 95, 86)),
        ("[03] LAPTOP #3 : STOPPED IN ALU SHELL", (90, 245, 160)), ("SLUG DIAM  : 9.0mm -> 17.4mm FLATTENED", (140, 225, 255)),
        ("STOP COUNT: 3 UNITS  [THREAT STOPPED]", (90, 245, 160)),
    ]
    for i, (txt, col) in enumerate(lines): d.text((104, 258 + i * 104), txt, font=_f("m", 32), fill=col)
    for gx in range(1140, 1920, 110): d.line((gx, 280, gx, 1120), fill=(32, 48, 72), width=2)
    for gy in range(280, 1130, 120): d.line((1140, gy, 1920, gy), fill=(32, 48, 72), width=2)
    pts = [(1155, 320), (1400, 515), (1650, 775), (1895, 1095)]; d.line(pts, fill=(56, 225, 255), width=12)
    for px, py in pts: d.ellipse((px - 16, py - 16, px + 16, py + 16), fill=(255, 215, 85), outline=(255, 255, 255), width=4)
    for k, (lbl, val, col) in enumerate((("IMPACT KE", "480 J", (255, 195, 70)), ("STOP COUNT", "3 UNITS", (85, 240, 155)), ("CORE TEMP", "118 °C", (255, 105, 95)))):
        bx = 1110 + k * 280; d.rounded_rectangle((bx, 1210, bx + 255, 1610), radius=20, fill=(22, 30, 46), outline=col, width=4); _ct(d, (bx + 127, 1310), lbl, _f("b", 32), (170, 190, 212)); _ct(d, (bx + 127, 1465), val, _f("b", 52), col)
    d.rounded_rectangle((420, 1785, 1628, 1985), radius=48, fill=(18, 26, 40), outline=(92, 130, 170), width=4)
    for i, col in enumerate(((52, 152, 255), (255, 96, 84), (62, 212, 136), (255, 190, 56), (174, 108, 255), (56, 214, 232), (242, 114, 172))): d.rounded_rectangle((490 + i * 158, 1825, 608 + i * 158, 1945), radius=28, fill=col)
    return im

def _draw_laptop_keyboards() -> tuple[Image.Image, Image.Image]:
    kb, em = Image.new("RGB", (SZ, SZ), (18, 20, 24)), Image.new("RGB", (SZ, SZ), (0, 0, 0))
    kd, ed = ImageDraw.Draw(kb), ImageDraw.Draw(em)
    kd.rounded_rectangle((40, 220, SZ - 40, SZ - 220), radius=44, fill=(12, 14, 17), outline=(44, 48, 56), width=8)
    y = 285
    for ri, row in enumerate(_KBD_ROWS):
        kh, tot, x, avail = (165 if ri == 0 else 230), sum(w for _, w in row), 90.0, SZ - 180 - (len(row) - 1) * 14
        for lbl, wu in row:
            kw = avail * (wu / tot); kd.rounded_rectangle((x, y, x + kw, y + kh), radius=18, fill=(20, 22, 26), outline=(40, 44, 52), width=3)
            if lbl:
                fnt = _f("b", 38 if len(lbl) > 2 else (58 if ri else 42))
                _ct(kd, (x + kw / 2, y + kh / 2), lbl, fnt, (226, 234, 242)); _ct(ed, (x + kw / 2, y + kh / 2), lbl, fnt, (255, 248, 232))
            x += kw + 14
        y += kh + 26
    return kb, em

def gen_laptop_decals(root: Path) -> list[Path]:
    ep = "episodes/how-many-laptops-stop-bullet/assets"
    scr, (kb, em) = _draw_laptop_screen_img(), _draw_laptop_keyboards()
    return [_save_v5(scr, root, "v4_laptop_screen.png", ep_dir=ep), _save(kb, root, f"{ep}/v4_laptop_keyboard.png"), _save_v5(em, root, "v5_laptop_keyboard_emit.png", ep_dir=ep)]

def gen_phonebook_decals(root: Path) -> list[Path]:
    ep, im = "episodes/how-many-phone-books-stop-bullet/assets", _vg((244, 198, 34), (228, 174, 22)); d = ImageDraw.Draw(im)
    d.rectangle((64, 64, SZ - 64, SZ - 64), outline=(18, 18, 18), width=22); d.rectangle((106, 106, SZ - 106, SZ - 106), outline=(18, 18, 18), width=8); d.rectangle((106, 106, SZ - 106, 260), fill=(18, 18, 18))
    _ct(d, (SZ // 2, 184), "OFFICIAL CONSUMER & BUSINESS EDITION", _f("b", 56), (244, 198, 34)); _ct(d, (SZ // 2, 450), "YELLOW", _f("b", 270), (18, 18, 18)); _ct(d, (SZ // 2, 720), "PAGES", _f("b", 270), (18, 18, 18))
    d.rectangle((180, 885, SZ - 180, 995), fill=(18, 18, 18)); _ct(d, (SZ // 2, 940), "METRO DIRECTORY", _f("b", 82), (244, 198, 34))
    cx, cy = SZ // 2, 1340
    for r, col in ((210, (18, 18, 18)), (172, (242, 194, 32)), (110, (18, 18, 18))): d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    for k in range(10): a = math.radians(-50 + k * 28); px, py = cx + math.cos(a) * 140, cy + math.sin(a) * 140; d.ellipse((px - 22, py - 22, px + 22, py + 22), fill=(18, 18, 18))
    _ct(d, (cx, cy), "A–Z", _f("b", 86), (244, 198, 34)); d.line((180, 1625, SZ - 180, 1625), fill=(18, 18, 18), width=10)
    _ct(d, (SZ // 2, 1715), "OVER 1,400 PAGES • 98,000 LOCAL LISTINGS", _f("b", 54), (18, 18, 18)); _ct(d, (SZ // 2, 1835), "GOYAL METRO PUBLISHING CO.  •  EST. 1964", _f("s", 46), (28, 24, 16))
    yp = Image.new("RGB", (SZ, SZ), (238, 214, 114)); yd = ImageDraw.Draw(yp)
    yd.text((80, 56), "PLUMBING — TOWING", font=_f("b", 58), fill=(20, 20, 18)); yd.text((1680, 56), "PAGE 614", font=_f("b", 58), fill=(20, 20, 18)); yd.line((80, 134, SZ - 80, 134), fill=(20, 20, 18), width=8)
    cats = [("AUTO REPAIR", ["Apex Motors   142 Oak St .. 555-0142", "Bay Garage    88 Pine Av .. 555-0198", "City Brakes   401 Elm Rd .. 555-0117", "Delta Tune    29 Cedar .. 555-0164"]), ("HARDWARE", ["Acme Bolts    19 Mill St .. 555-0244", "Crown Tools   77 West Av .. 555-0281", "Forge Supply  310 Main .. 555-0239", "Metro Lumber  504 Dock .. 555-0295"]), ("LOCKSMITHS", ["All-Safe Key  65 Park Rd .. 555-0311", "Bolt & Latch  120 4th St .. 555-0376", "Fast Unlock   908 Bay Av .. 555-0392", "Vault Tech    18 King St .. 555-0350"]), ("PLUMBING", ["Clear Drain   52 Lake Dr .. 555-0418", "Copper Pipe   814 2nd Av .. 555-0466", "Flow Masters  209 Oak Av .. 555-0423", "Rapid Rooter  74 Hill Rd .. 555-0488"]), ("RESTAURANTS", ["Bistro 44     44 Grand .. 555-0519", "Golden Wok    301 5th St .. 555-0572", "Harbor Grill  92 Pier Rd .. 555-0534", "Tony's Pizza  118 Main .. 555-0580"]), ("TOWING 24HR", ["A-1 Wrecker   900 Hwy 9 .. 555-0612", "Atlas Tow     63 Yard Ln .. 555-0648", "Metro Hook    412 8th Av .. 555-0691", "Quick Lift    15 Depot .. 555-0677"])]
    for col in range(4):
        x0, y = 80 + col * 480, 165
        if col: yd.line((x0 - 16, 155, x0 - 16, SZ - 80), fill=(40, 36, 24), width=3)
        for blk in range(3 if col >= 2 else 4):
            ttl, ent = cats[(col * 3 + blk) % len(cats)]; yd.rectangle((x0, y, x0 + 460, y + 52), fill=(22, 22, 20)); _ct(yd, (x0 + 230, y + 26), ttl, _f("b", 32), (240, 216, 114)); y += 66
            for row in ent * 2: yd.text((x0 + 6, y), row, font=_f("m", 21), fill=(28, 26, 22)); y += 38
            y += 32
    for y0, h1, h2 in ((1440, "GOYAL HARDWARE & TOOLS", "OPEN 24 HRS • 555-0199"), (1720, "METRO TOWING & AUTO", "FAST 15-MIN DISPATCH • 555-0600")):
        yd.rectangle((1040, y0, SZ - 80, y0 + 235), fill=(246, 224, 128), outline=(18, 18, 18), width=12); yd.rectangle((1060, y0 + 20, SZ - 100, y0 + 215), outline=(18, 18, 18), width=4); _ct(yd, (1504, y0 + 86), h1, _f("b", 54), (18, 18, 18)); _ct(yd, (1504, y0 + 162), h2, _f("b", 38), (38, 34, 24))
    return [_save(im, root, f"{ep}/v4_phonebook_cover.png"), _save(yp, root, f"{ep}/v4_yellow_pages.png")]

def gen_alley_scoreboard(root: Path) -> Path:
    im, gl = _vg((8, 12, 32), (16, 10, 44)), Image.new("RGB", (SZ, SZ), (0, 0, 0)); d, gd = ImageDraw.Draw(im), ImageDraw.Draw(gl)
    d.rounded_rectangle((36, 36, SZ - 36, SZ - 36), radius=36, outline=(0, 232, 255), width=10); d.rounded_rectangle((62, 62, SZ - 62, 210), radius=20, fill=(18, 24, 62), outline=(255, 56, 178), width=5); _ct(d, (SZ // 2, 136), "LANE 07   •   GOYAL BOWL   •   PRO SERIES", _f("b", 64), (255, 228, 72))
    fw = (SZ - 160) // 10
    for i, (r1, r2, tot) in enumerate((("X", "", "30"), ("X", "", "59"), ("9", "/", "79"), ("X", "", "106"), ("8", "/", "126"), ("X", "", "156"), ("X", "", "184"), ("9", "/", "202"), ("8", "/", "222"), ("7-10", "/", "242"))):
        x0, hi = 80 + i * fw, (i == 9)
        d.rectangle((x0, 250, x0 + fw, 520), fill=(36, 18, 68) if hi else (14, 22, 52), outline=(255, 215, 64) if hi else (0, 210, 255), width=4); d.rectangle((x0, 250, x0 + fw, 310), fill=(255, 56, 178) if hi else (24, 44, 96)); _ct(d, (x0 + fw // 2, 280), str(i + 1), _f("b", 36), (255, 255, 255))
        d.rectangle((x0 + fw // 2, 310, x0 + fw, 390), outline=(0, 210, 255), width=3); _ct(d, (x0 + fw // 4 + 4, 350), r1, _f("b", 32 if len(r1) > 1 else 44), (255, 230, 80) if hi else (235, 248, 255)); _ct(d, (x0 + 3 * fw // 4, 350), r2, _f("b", 44), (80, 255, 165)); _ct(d, (x0 + fw // 2, 456), tot, _f("b", 54), (255, 255, 255))
    for dr in (d, gd):
        dr.rounded_rectangle((110, 610, SZ - 110, 1270), radius=42, fill=(14, 18, 48) if dr is d else (0, 0, 0), outline=(255, 56, 178), width=12); _ct(dr, (SZ // 2, 800), "7-10 SPLIT", _f("b", 220), (255, 64, 172)); _ct(dr, (SZ // 2, 1080), "→ SPARE!", _f("b", 230), (60, 255, 185))
    im = ImageChops.screen(im, gl.filter(ImageFilter.GaussianBlur(24))); d, idx = ImageDraw.Draw(im), 1
    for ry, xs in ((1830, (1024,)), (1695, (924, 1124)), (1560, (824, 1024, 1224)), (1425, (724, 924, 1124, 1324))):
        for px in xs:
            lit = idx in (7, 10); d.ellipse((px - 44, ry - 44, px + 44, ry + 44), fill=(255, 215, 52) if lit else (28, 38, 72), outline=(255, 255, 255) if lit else (72, 110, 160), width=5); _ct(d, (px, ry), str(idx), _f("b", 40), (18, 16, 28) if lit else (110, 142, 186)); idx += 1
    _ct(d, (SZ // 2, 1940), "BALL SPEED: 17.8 MPH   •   PIN CARRY: 100%", _f("b", 46), (110, 232, 255))
    return _save(im, root, "episodes/can-bowling-ball-stop-bullet/assets/v4_alley_scoreboard.png")

def gen_goyal_cola(root: Path) -> Path:
    im = _vg((176, 10, 22), (222, 18, 34)); d = ImageDraw.Draw(im)
    for y0, y1 in ((0, 150), (SZ - 150, SZ)): d.rectangle((0, y0, SZ, y1), fill=(214, 218, 224)); d.line((0, y1 if y0 == 0 else y0, SZ, y1 if y0 == 0 else y0), fill=(248, 248, 252), width=14)
    top = [(x, int(920 + 135 * math.sin(x / SZ * 2 * math.pi))) for x in range(0, SZ + 16, 16)]; bot = [(x, int(1120 + 135 * math.sin(x / SZ * 2 * math.pi + 0.35))) for x in range(SZ, -16, -16)]
    d.polygon(top + bot, fill=(236, 240, 246)); d.line(top, fill=(255, 255, 255), width=12); cx = 1060
    d.rounded_rectangle((cx - 475, 420, cx + 475, 1340), radius=64, fill=(186, 12, 24), outline=(240, 242, 248), width=10)
    for ox, oy, col in ((8, 8, (92, 6, 14)), (0, 0, (255, 255, 255))): _ct(d, (cx + ox, 642 + oy), "GOYAL", _f("bi", 230), col); _ct(d, (cx + ox, 880 + oy), "COLA", _f("bi", 240), col)
    d.rounded_rectangle((cx - 340, 1045, cx + 340, 1145), radius=50, fill=(236, 240, 246)); _ct(d, (cx, 1095), "ORIGINAL TASTE", _f("b", 60), (176, 10, 22)); _ct(d, (cx, 1245), "ICE COLD  •  355mL (12 FL OZ)", _f("b", 40), (248, 232, 200))
    d.rounded_rectangle((62, 340, 535, 1680), radius=18, fill=(250, 250, 252), outline=(20, 20, 24), width=8); d.text((88, 368), "Nutrition Facts", font=_f("b", 48), fill=(16, 16, 18)); d.line((88, 434, 510, 434), fill=(16, 16, 18), width=12)
    for i, (k, v) in enumerate((("Serving", "1 Can 355mL"), ("Calories", "140"), ("Total Fat", "0g  0%"), ("Sodium", "45mg  2%"), ("Total Carb", "39g 14%"), ("Sugars", "39g"), ("Protein", "0g"), ("Caffeine", "34mg"))):
        yy = 474 + i * 116; d.text((88, yy), k, font=_f("b", 32), fill=(18, 18, 22)); d.text((510, yy), v, font=_f("r", 30), fill=(18, 18, 22), anchor="ra"); d.line((88, yy + 76, 510, yy + 76), fill=(160, 164, 170), width=3)
    d.text((88, 1455), "CARBONATED WATER, SUGAR,\nCARAMEL COLOR, NATURAL\nFLAVORS, CAFFEINE.", font=_f("r", 24), fill=(36, 36, 40)); d.rounded_rectangle((1585, 420, 1980, 1260), radius=18, fill=(252, 252, 254), outline=(24, 24, 28), width=6)
    for i, b in enumerate("101001101100101101001101010110011010010110110100110101"):
        if b == "1": d.rectangle((1622 + i * 6, 470, 1628 + i * 6, 1120), fill=(12, 12, 14))
    _ct(d, (1782, 1185), "0 49000 03551 7", _f("m", 34), (16, 16, 18)); d.rounded_rectangle((1605, 1360, 1960, 1620), radius=24, fill=(238, 242, 248)); _ct(d, (1782, 1445), "355 mL", _f("b", 76), (176, 10, 22)); _ct(d, (1782, 1545), "PLEASE RECYCLE", _f("b", 34), (24, 24, 28))
    return _save(im, root, "episodes/how-many-soda-cans-stop-bullet/assets/v4_goyal_cola_2k.png")

def gen_goyal_cola_v5_masks(root: Path) -> list[Path]:
    """Paired V5 Non-Color metallic & coat masks for Goyal Cola (0=opaque matte ink, 255=metallic lacquer)."""
    ep, cx = "episodes/how-many-soda-cans-stop-bullet/assets", 1060
    met, coat = Image.new("L", (SZ, SZ), 255), Image.new("L", (SZ, SZ), 255)
    dm, dc = ImageDraw.Draw(met), ImageDraw.Draw(coat)
    for y0, y1 in ((0, 150), (SZ - 150, SZ)): dc.rectangle((0, y0, SZ, y1), fill=0)
    for box, rad in (((62, 340, 535, 1680), 18), ((1585, 420, 1980, 1260), 18)):
        dm.rounded_rectangle(box, radius=rad, fill=0); dc.rounded_rectangle(box, radius=rad, fill=0)
    dm.rounded_rectangle((1605, 1360, 1960, 1620), radius=24, fill=0); dc.rounded_rectangle((1605, 1360, 1960, 1620), radius=24, fill=36)
    dm.rounded_rectangle((cx - 340, 1045, cx + 340, 1145), radius=50, fill=0); dc.rounded_rectangle((cx - 340, 1045, cx + 340, 1145), radius=50, fill=64)
    _ct(dm, (cx, 642), "GOYAL", _f("bi", 230), 0); _ct(dm, (cx, 880), "COLA", _f("bi", 240), 0)
    _ct(dc, (cx, 642), "GOYAL", _f("bi", 230), 185); _ct(dc, (cx, 880), "COLA", _f("bi", 240), 185)
    return [_save_v5(met, root, "v5_goyal_cola_metallic_2k.png", ep_dir=ep, mode="L"), _save_v5(coat, root, "v5_goyal_cola_coat_2k.png", ep_dir=ep, mode="L")]

def gen_gold_stamp(root: Path) -> Path:
    im = _vg((226, 178, 56), (196, 146, 36)); d = ImageDraw.Draw(im)
    for y in range(0, SZ, 4): c = 212 + ((y * 37) % 19) - 9; d.line((0, y, SZ, y), fill=(c, int(c * 0.78), int(c * 0.23)), width=1)
    d.rounded_rectangle((140, 140, SZ - 140, SZ - 140), radius=96, outline=(120, 82, 14), width=26); d.rounded_rectangle((154, 154, SZ - 126, SZ - 126), radius=92, outline=(255, 228, 126), width=10); d.rounded_rectangle((220, 220, SZ - 220, SZ - 220), radius=64, outline=(138, 96, 18), width=10)
    st = lambda xy, t, fn, sh=6: (_ct(d, (xy[0] - sh, xy[1] - sh), t, fn, (96, 62, 10)), _ct(d, (xy[0] + sh, xy[1] + sh), t, fn, (255, 232, 134)), _ct(d, xy, t, fn, (152, 108, 22)))
    cx, cy = SZ // 2, 470
    for dx, dy, col in ((-5, -5, (96, 62, 10)), (5, 5, (255, 232, 134)), (0, 0, (152, 108, 22))): d.polygon([(cx + dx, cy - 130 + dy), (cx + 150 + dx, cy + dy), (cx + dx, cy + 130 + dy), (cx - 150 + dx, cy + dy)], outline=col, width=16)
    st((cx, cy), "GM", _f("s", 112)); st((cx, 770), "GOYAL MINT", _f("s", 164)); st((cx, 1065), "999.9", _f("b", 240)); st((cx, 1315), "FINE GOLD", _f("s", 142))
    d.line((380, 1445, SZ - 380, 1445), fill=(116, 78, 14), width=10); st((cx, 1595), "400 OZ", _f("b", 156)); st((cx, 1785), "ASSAYER CERTIFIED  •  GM 009482", _f("m", 48), 2)
    return _save(im, root, "episodes/can-gold-bar-stop-bullet/assets/v4_gold_stamp_2k.png")

def gen_gold_stamp_v5_height(root: Path) -> Path:
    """Clean Non-Color grayscale heightmap (255=flat face, 0=debossed stamp, ZERO RGB drop-shadows)."""
    ep, cx, cy = "episodes/can-gold-bar-stop-bullet/assets", SZ // 2, 390
    hm = Image.new("L", (SZ, SZ), 255); d = ImageDraw.Draw(hm)
    d.rounded_rectangle((120, 120, SZ - 120, SZ - 120), radius=90, outline=0, width=28); d.rounded_rectangle((196, 196, SZ - 196, SZ - 196), radius=60, outline=0, width=12)
    d.polygon([(cx, cy - 132), (cx + 190, cy), (cx, cy + 132), (cx - 190, cy)], outline=0, width=18); _ct(d, (cx, cy), "GM", _f("s", 104), 0)
    _ct(d, (cx, 655), "GOYAL S MO", _f("s", 164), 0); d.line((340, 795, SZ - 340, 795), fill=0, width=12)
    _ct(d, (cx, 1005), "999.9", _f("b", 285), 0); _ct(d, (cx, 1255), "FINE GOLD", _f("s", 156), 0); d.line((340, 1390, SZ - 340, 1390), fill=0, width=12)
    _ct(d, (cx, 1575), "1000g", _f("b", 215), 0); _ct(d, (cx, 1790), "ASSAYER CERTIFIED  •  GM 009482", _f("m", 52), 0)
    return _save_v5(hm.filter(ImageFilter.GaussianBlur(2.6)), root, "v5_gold_stamp_height_2k.png", ep_dir=ep, mode="L")

def _pip(d: ImageDraw.ImageDraw, kd: str, cx: float, cy: float, r: float, col: tuple | int, flip: bool = False) -> None:
    if kd == "D":
        d.polygon([(cx, cy - 1.25 * r), (cx + 0.44 * r, cy - 0.44 * r), (cx + 0.95 * r, cy), (cx + 0.44 * r, cy + 0.44 * r), (cx, cy + 1.25 * r), (cx - 0.44 * r, cy + 0.44 * r), (cx - 0.95 * r, cy), (cx - 0.44 * r, cy - 0.44 * r)], fill=col); return
    s = -1.0 if flip else 1.0
    d.polygon([(cx, cy - 1.15 * r * s), (cx + 0.88 * r, cy - 0.08 * r * s), (cx + 0.36 * r, cy + 0.35 * r * s), (cx + 0.34 * r, cy + 1.06 * r * s), (cx - 0.34 * r, cy + 1.06 * r * s), (cx - 0.36 * r, cy + 0.35 * r * s), (cx - 0.88 * r, cy - 0.08 * r * s)], fill=col)
    for ox in (-0.43 * r, 0.43 * r): d.ellipse((cx + ox - 0.46 * r, cy + (0.18 * s - 0.46) * r, cx + ox + 0.46 * r, cy + (0.18 * s + 0.46) * r), fill=col)

def gen_playing_cards_v5(root: Path) -> list[Path]:
    """Clean unscorched ornate crimson-gold casino card back + pixel-registered gold foil metallic mask."""
    ep, rng = "episodes/how-many-playing-cards-stop-bullet/assets", np.random.default_rng(202605)
    base = np.full((SZ, SZ, 3), (246, 243, 235), dtype=np.int16)
    weave = ((np.arange(SZ)[:, None] % 8 == 0).astype(np.int16) + (np.arange(SZ)[None, :] % 8 == 0).astype(np.int16)) * -3
    im = Image.fromarray(np.clip(base + weave[:, :, None] + rng.integers(-2, 3, size=(SZ, SZ, 1), dtype=np.int16), 0, 255).astype(np.uint8), mode="RGB")
    fm = Image.new("L", (SZ, SZ), 0); d, df = ImageDraw.Draw(im), ImageDraw.Draw(fm)
    gold, gold_hi, crim, crim_dk, iv = (224, 178, 72), (246, 218, 128), (150, 12, 26), (116, 8, 20), (246, 241, 228)
    d.rounded_rectangle((108, 108, SZ - 108, SZ - 108), radius=54, fill=crim, outline=gold, width=16); df.rounded_rectangle((108, 108, SZ - 108, SZ - 108), radius=54, outline=255, width=16)
    d.rounded_rectangle((146, 146, SZ - 146, SZ - 146), radius=38, outline=iv, width=5)
    d.rounded_rectangle((168, 168, SZ - 168, SZ - 168), radius=28, outline=gold_hi, width=7); df.rounded_rectangle((168, 168, SZ - 168, SZ - 168), radius=28, outline=255, width=7)
    for gx in range(224, SZ - 200, 88):
        for gy in range(224, SZ - 200, 88):
            pts = [(gx, gy - 40), (gx + 40, gy), (gx, gy + 40), (gx - 40, gy)]
            d.polygon(pts, outline=gold, width=3); df.polygon(pts, outline=255, width=3)
            d.ellipse((gx - 9, gy - 9, gx + 9, gy + 9), fill=gold_hi); df.ellipse((gx - 9, gy - 9, gx + 9, gy + 9), fill=255)
    for rx, ry in ((255, 255), (SZ - 255, 255), (255, SZ - 255), (SZ - 255, SZ - 255)):
        d.ellipse((rx - 68, ry - 68, rx + 68, ry + 68), fill=crim_dk, outline=gold, width=8); df.ellipse((rx - 68, ry - 68, rx + 68, ry + 68), fill=0, outline=255, width=8)
        for k in range(12): a = k * math.tau / 12.0; d.line((rx, ry, rx + 56 * math.cos(a), ry + 56 * math.sin(a)), fill=gold_hi, width=4); df.line((rx, ry, rx + 56 * math.cos(a), ry + 56 * math.sin(a)), fill=255, width=4)
        d.ellipse((rx - 20, ry - 20, rx + 20, ry + 20), fill=gold_hi); df.ellipse((rx - 20, ry - 20, rx + 20, ry + 20), fill=255)
    cx = SZ // 2
    d.ellipse((620, 620, 1428, 1428), fill=crim_dk, outline=gold, width=18); df.ellipse((620, 620, 1428, 1428), fill=0, outline=255, width=18)
    for k in range(36):
        a = k * math.tau / 36.0; p0, p1 = (cx + 356 * math.cos(a), cx + 356 * math.sin(a)), (cx + 394 * math.cos(a), cx + 394 * math.sin(a))
        d.line((p0, p1), fill=gold_hi, width=5); df.line((p0, p1), fill=255, width=5)
    d.ellipse((678, 678, 1370, 1370), fill=crim_dk, outline=iv, width=6); d.ellipse((700, 700, 1348, 1348), outline=gold_hi, width=8); df.ellipse((700, 700, 1348, 1348), outline=255, width=8)
    _ct(d, (cx, 945), "GOYAL", _f("s", 128), gold_hi); _ct(df, (cx, 945), "GOYAL", _f("s", 128), 255); _ct(d, (cx, 1110), "CASINO", _f("s", 104), iv)
    for oy, flp in ((790, False), (1258, True)): _pip(d, "D", cx, oy, 34, gold_hi, flip=flp); _pip(df, "D", cx, oy, 34, 255, flip=flp)
    return [_save_v5(im, root, "v5_card_back_2k.png", ep_dir=ep), _save_v5(fm, root, "v5_card_foil_mask_2k.png", ep_dir=ep, mode="L")]

def gen_playing_cards(root: Path) -> list[Path]:
    ep, outs = "episodes/how-many-playing-cards-stop-bullet/assets", []
    for fn, rk, col, kd, pips in (("v4_card_7spades.png", "7", (16, 18, 22), "S", [(640, 480, False), (1408, 480, False), (1024, 745, False), (640, 1024, False), (1408, 1024, False), (640, 1568, True), (1408, 1568, True)]), ("v4_card_2diamonds.png", "2", (202, 18, 30), "D", [(1024, 560, False), (1024, 1488, True)])):
        im = Image.new("RGB", (SZ, SZ), (248, 245, 236)); d = ImageDraw.Draw(im)
        for k in range(0, SZ, 16): d.line((k, 0, k, SZ), fill=(242, 239, 230), width=1)
        _ct(d, (215, 230), rk, _f("b", 220), col); _pip(d, kd, 215, 420, 74, col)
        cim = Image.new("RGB", (310, 480), (248, 245, 236)); cd = ImageDraw.Draw(cim); _ct(cd, (155, 145), rk, _f("b", 220), col); _pip(cd, kd, 155, 335, 74, col); im.paste(cim.rotate(180), (SZ - 375, SZ - 555))
        d.rounded_rectangle((46, 46, SZ - 46, SZ - 46), radius=96, outline=(218, 212, 198), width=10)
        for px, py, flp in pips: _pip(d, kd, px, py, 148 if kd == "S" else 175, col, flip=flp)
        outs.append(_save(im, root, f"{ep}/{fn}"))
    return [*outs, *gen_playing_cards_v5(root)]

def gen_nokia_decals(root: Path) -> list[Path]:
    ep, W, H, ink, bg = "episodes/can-nokia-3310-stop-bullet/assets", 84, 48, (26, 42, 14), (155, 188, 48)
    lcd = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(lcd)
    d.line((3, 5, 7, 5), fill=ink); d.line((5, 5, 5, 12), fill=ink); d.point((4, 6), fill=ink); d.point((6, 6), fill=ink); d.rectangle((78, 4, 80, 6), fill=ink); d.rectangle((76, 7, 82, 11), fill=ink)
    for i, bw in enumerate((5, 4, 3, 2)): yy = 14 + i * 6; d.rectangle((2, yy, 2 + bw, yy + 3), fill=ink); d.rectangle((81 - bw, yy, 81, yy + 3), fill=ink)
    gl = {"N": ["10001", "11001", "10101", "10011", "10001"], "O": ["01110", "10001", "10001", "10001", "01110"], "K": ["10001", "10010", "11100", "10010", "10001"], "I": ["111", "010", "010", "010", "111"], "A": ["01110", "10001", "11111", "10001", "10001"], "M": ["10001", "11011", "10101", "10001", "10001"], "E": ["1111", "1000", "1110", "1000", "1111"], "U": ["1001", "1001", "1001", "1001", "0110"]}
    for txt, x0, y0, fg, gp in (("NOKIA", 23, 10, ink, 4), ("MENU", 30, 39, bg, 2)):
        if txt == "MENU": d.rectangle((26, 38, 57, 45), fill=ink)
        cx = x0
        for ch in txt:
            for ry, r in enumerate(gl[ch]):
                for rx, b in enumerate(r):
                    if b == "1": d.point((cx + rx, y0 + ry), fill=fg)
            cx += len(gl[ch][0]) + gp
    for sx, sy in ((22, 24), (24, 24), (26, 24), (28, 24), (30, 24), (32, 24), (34, 24), (36, 24), (36, 26), (36, 28), (38, 28), (40, 28), (42, 28), (44, 28), (46, 28), (48, 28), (50, 28)): d.rectangle((sx, sy, sx + 1, sy + 1), fill=ink)
    d.rectangle((58, 26, 60, 28), fill=ink); big = lcd.resize((SZ, SZ), Image.Resampling.NEAREST); bd = ImageDraw.Draw(big)
    for gx in range(0, SZ, SZ // W): bd.line((gx, 0, gx, SZ), fill=(138, 170, 42), width=2)
    for gy in range(0, SZ, SZ // H): bd.line((0, gy, SZ, gy), fill=(138, 170, 42), width=2)
    kp = _vg((42, 52, 74), (28, 36, 54)); kd = ImageDraw.Draw(kp)
    kd.rounded_rectangle((80, 60, SZ - 80, SZ - 60), radius=120, fill=(58, 70, 96), outline=(145, 160, 184), width=12)
    kd.rounded_rectangle((700, 140, 1348, 310), radius=70, fill=(216, 224, 236), outline=(112, 126, 148), width=8); kd.rounded_rectangle((900, 206, 1148, 244), radius=18, fill=(28, 86, 168))
    kd.rounded_rectangle((260, 290, 560, 455), radius=65, fill=(216, 224, 236), outline=(112, 126, 148), width=8); _ct(kd, (410, 372), "C", _f("b", 104), (22, 34, 58))
    kd.rounded_rectangle((1460, 240, 1788, 480), radius=85, fill=(216, 224, 236), outline=(112, 126, 148), width=8); _ct(kd, (1624, 315), "▲", _f("b", 72), (22, 34, 58)); _ct(kd, (1624, 412), "▼", _f("b", 72), (22, 34, 58))
    for r, row in enumerate([[("1", "o_o"), ("2", "abc"), ("3", "def")], [("4", "ghi"), ("5", "jkl"), ("6", "mno")], [("7", "pqrs"), ("8", "tuv"), ("9", "wxyz")], [("*", "+"), ("0", "␣"), ("#", "⇧")]]):
        for c, (num, sub) in enumerate(row):
            x0, y0, dy = 210 + c * 570, 575 + r * 345, (26 if c == 1 else 0)
            kd.rounded_rectangle((x0, y0 + dy, x0 + 485, y0 + 265 + dy), radius=96, fill=(228, 234, 242), outline=(124, 138, 160), width=10); _ct(kd, (x0 + 150, y0 + 132 + dy), num, _f("b", 142), (18, 28, 52)); _ct(kd, (x0 + 335, y0 + 140 + dy), sub, _f("b", 58), (54, 72, 108))
    return [_save(big, root, f"{ep}/v4_nokia_lcd_boot.png"), _save(kp, root, f"{ep}/v4_nokia_keypad.png")]

def generate_v5_decals(root: Path | None = None, force: bool = False) -> dict[str, Path]:
    """Generate & cache all 7 V5 2K decals/masks in `assets/v4_decals/` (and sync episode asset copies)."""
    base = Path(root) if root else Path(__file__).resolve().parents[1]; cache = base / V5_CACHE_DIR
    names = ("v4_laptop_screen.png", "v5_laptop_keyboard_emit.png", "v5_goyal_cola_metallic_2k.png", "v5_goyal_cola_coat_2k.png", "v5_gold_stamp_height_2k.png", "v5_card_back_2k.png", "v5_card_foil_mask_2k.png")
    if not force and all((cache / n).is_file() for n in names): return {n: cache / n for n in names}
    p_scr, _, p_em = gen_laptop_decals(base); p_cm, p_cc = gen_goyal_cola_v5_masks(base); p_gh = gen_gold_stamp_v5_height(base); p_cb, p_cf = gen_playing_cards_v5(base)
    return {p.name: p for p in (p_scr, p_em, p_cm, p_cc, p_gh, p_cb, p_cf)}

def get_v5_decal_path(filename: str, root: Path | None = None) -> Path:
    base = Path(root) if root else Path(__file__).resolve().parents[1]; p = base / V5_CACHE_DIR / filename
    return p if p.is_file() else generate_v5_decals(base, force=True)[filename]

def generate_all(root: Path | None = None) -> list[Path]:
    base = Path(root) if root else Path(__file__).resolve().parents[1]
    out = [gen_clock_314am(base), *gen_laptop_decals(base), *gen_phonebook_decals(base), gen_alley_scoreboard(base), gen_goyal_cola(base), *gen_goyal_cola_v5_masks(base), gen_gold_stamp(base), gen_gold_stamp_v5_height(base), *gen_playing_cards(base), *gen_nokia_decals(base)]
    for p in out: print(f"OK {p.relative_to(base)} ({p.stat().st_size / 1024:.1f} KB)")
    return out

if __name__ == "__main__": generate_all()
