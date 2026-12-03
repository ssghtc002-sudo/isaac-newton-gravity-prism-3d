"""
hg_labels.py — V7 Apple-Keynote / @zackdfilms Modern Rounded-Capsule 3D Callout Pills
for Beat 3 of `how-bulletproof-vest-works`:
  - Smooth rounded-corner frosted-slate pill backings (8-seg arcs + micro-bevel)
  - Subtle 0.6mm machined metallic accent outline rings (zero chunky neon bars)
  - Colored circular index badges (`1`..`4`) + Title-Case two-line typography
  - Ultra-sleek 45-deg elbow leader stems (`r=0.00075m`) + concentric target rings
  - 3-layer Kevlar horizontal grouping bracket with 3 downward ticks (shape-key welded)
  - Voice-synced staggered pop-in `(358, 392, 424, 448)` -> 100% visible by QA `f=460`
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import vest_contract as C
from hg_utils import _set_visibility_window
from mat_vfx_labels import build_callout_label_materials

_EPISODE_DIR = Path(__file__).resolve().parent.parent
# Exact Beat 3 VO-synced staggered reveal frames (5.97s, 6.53s, 7.07s, 7.47s -> all 4 at 100% by Q6=460)
_VOICE_STAGGER_FRAMES: dict[str, int] = {"LBL_Nylon": 358, "LBL_Kevlar": 392, "LBL_Net": 424, "LBL_Foam": 448}


def _load_bold_label_font() -> bpy.types.VectorFont | None:
    """Load bundled DejaVuSans-Bold.ttf with safe fallback to system or Blender built-in font."""
    for p in (
        _EPISODE_DIR / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        _EPISODE_DIR.parent.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ):
        if p.is_file():
            try:
                return bpy.data.fonts.load(str(p), check_existing=True)
            except Exception as exc:  # noqa: BLE001
                print(f"[Beat 3 Labels Notice] Could not load font {p}: {exc}")
    return None


def _finish_mesh(bm: bmesh.types.BMesh, name: str, mat: bpy.types.Material, flat_caps: bool = True) -> bpy.types.Mesh:
    """Finalize bmesh into a Cycles mesh (append material BEFORE `to_mesh` per Blender 5.3 rule)."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = (abs(p.normal.z) < 0.98) if flat_caps else True
    return mesh


def _rounded_rect_pts(w: float, h: float, radius: float, segs: int = 8) -> list[tuple[float, float]]:
    """Return CCW 2D perimeter points of a smooth rounded-corner capsule with `segs`-segment arcs."""
    r = min(radius, 0.48 * h, 0.48 * w)
    hx, hy, hp = 0.5 * w - r, 0.5 * h - r, 0.5 * math.pi
    corners = ((hx, hy, 0.0, hp), (-hx, hy, hp, math.pi), (-hx, -hy, math.pi, 3 * hp), (hx, -hy, 3 * hp, 4 * hp))
    return [
        (cx + r * math.cos(a0 + (a1 - a0) * k / segs), cy + r * math.sin(a0 + (a1 - a0) * k / segs))
        for cx, cy, a0, a1 in corners for k in range(segs + 1)
    ]


def _extrude_bevel_poly(
    name: str, pts: list[tuple[float, float]], zf: float, zb: float,
    bevel_off: float, mat: bpy.types.Material, bevel_back: bool = True,
) -> bpy.types.Mesh:
    """Extrude a 2D CCW contour from `zb` to `zf` with smooth 2-segment rim micro-bevel."""
    n, bm = len(pts), bmesh.new()
    vf = [bm.verts.new((x, y, zf)) for x, y in pts]
    vb = [bm.verts.new((x, y, zb)) for x, y in pts]
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((vf[i], vb[i], vb[ni], vf[ni]))
    bm.faces.new(vf)
    bm.faces.new(list(reversed(vb)))
    rim = [
        e for e in bm.edges
        if (abs(e.verts[0].co.z - zf) < 1e-6 and abs(e.verts[1].co.z - zf) < 1e-6)
        or (bevel_back and abs(e.verts[0].co.z - zb) < 1e-6 and abs(e.verts[1].co.z - zb) < 1e-6)
    ]
    bmesh.ops.bevel(bm, geom=rim, offset=bevel_off, segments=2, affect="EDGES", clamp_overlap=True)
    return _finish_mesh(bm, name, mat, flat_caps=True)


def _build_pill_outline_ring(
    name: str, w: float, h: float, corner_r: float, mat: bpy.types.Material,
    thick: float = 0.0006, depth: float = 0.0014,
) -> bpy.types.Mesh:
    """Build a razor-thin 0.6mm machined metallic accent outline ring hugging the pill front edge."""
    po = _rounded_rect_pts(w + 0.0004, h + 0.0004, corner_r + 0.0002, segs=8)
    pi = _rounded_rect_pts(
        w + 0.0004 - 2.0 * thick, h + 0.0004 - 2.0 * thick, max(0.001, corner_r + 0.0002 - thick), segs=8
    )
    n, zf, zb, bm = len(po), 0.00045, 0.00045 - depth, bmesh.new()
    of = [bm.verts.new((x, y, zf)) for x, y in po]
    ob = [bm.verts.new((x, y, zb)) for x, y in po]
    inf = [bm.verts.new((x, y, zf)) for x, y in pi]
    inb = [bm.verts.new((x, y, zb)) for x, y in pi]
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((of[i], of[ni], inf[ni], inf[i]))
        bm.faces.new((ob[ni], ob[i], inb[i], inb[ni]))
        bm.faces.new((of[i], ob[i], ob[ni], of[ni]))
        bm.faces.new((inf[ni], inb[ni], inb[i], inf[i]))
    return _finish_mesh(bm, name, mat, flat_caps=True)


def _make_3d_text(
    name: str, body: str, font_db: bpy.types.VectorFont | None, size: float,
    extrude: float, bevel: float, align_x: str, mat: bpy.types.Material, col: bpy.types.Collection,
) -> bpy.types.Object:
    """Create crisp non-shadow-casting 3D Font object with DejaVuSans-Bold.ttf."""
    cd = bpy.data.curves.new(name=name, type="FONT")
    cd.body = body
    if font_db is not None:
        cd.font = font_db
    cd.align_x, cd.align_y, cd.size, cd.space_character = align_x, "CENTER", size, 0.98
    cd.extrude, cd.bevel_depth, cd.bevel_resolution = extrude, bevel, 2
    cd.materials.append(mat)
    obj = bpy.data.objects.new(name, cd)
    col.objects.link(obj)
    obj.visible_shadow = False
    return obj


def _add_tube(
    bm: bmesh.types.BMesh, open_layer: Any,
    p0_c: Vector, p1_c: Vector, p0_o: Vector, p1_o: Vector, radius: float = 0.00075, n_seg: int = 10,
) -> None:
    """Append an oriented circular tube segment recording exact Closed & Open shape-key coords."""
    d_ref = p1_o - p0_o
    axis = d_ref.normalized() if d_ref.length > 1e-6 else Vector((0.0, 0.0, -1.0))
    u = axis.cross(Vector((0.0, 1.0, 0.0)) if abs(axis.y) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized()
    v = axis.cross(u).normalized()
    r0, r1 = [], []
    for k in range(n_seg):
        ang = 2.0 * math.pi * k / n_seg
        off = u * (radius * math.cos(ang)) + v * (radius * math.sin(ang))
        v0, v1 = bm.verts.new(p0_c + off), bm.verts.new(p1_c + off)
        v0[open_layer], v1[open_layer] = p0_o + off, p1_o + off
        r0.append(v0)
        r1.append(v1)
    for k in range(n_seg):
        nk = (k + 1) % n_seg
        bm.faces.new((r0[k], r1[k], r1[nk], r0[nk]))
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r1)


def _add_sphere(
    bm: bmesh.types.BMesh, open_layer: Any,
    c_c: Vector, c_o: Vector, radius: float, subdiv: int = 2,
) -> None:
    """Append a smooth icosphere joint or anchor dot with exact Open shape-key tracking."""
    delta = c_o - c_c
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius, matrix=Matrix.Translation(c_c))
    for v in res["verts"]:
        v[open_layer] = v.co + delta


def _add_target_ring(
    bm: bmesh.types.BMesh, open_layer: Any,
    c_c: Vector, c_o: Vector, major_r: float = 0.0038, minor_r: float = 0.00052,
    u_seg: int = 18, v_seg: int = 6,
) -> None:
    """Append a delicate concentric XZ-plane target ring facing the Beat 3 camera."""
    rings: list[list[bmesh.types.BMVert]] = []
    for iu in range(u_seg):
        a = 2.0 * math.pi * iu / u_seg
        rad = Vector((math.cos(a), 0.0, math.sin(a)))
        ring = []
        for iv in range(v_seg):
            b = 2.0 * math.pi * iv / v_seg
            off = rad * (major_r + minor_r * math.cos(b)) + Vector((0.0, minor_r * math.sin(b), 0.0))
            vt = bm.verts.new(c_c + off)
            vt[open_layer] = c_o + off
            ring.append(vt)
        rings.append(ring)
    for iu in range(u_seg):
        nu = (iu + 1) % u_seg
        for iv in range(v_seg):
            nv = (iv + 1) % v_seg
            bm.faces.new((rings[iu][iv], rings[nu][iv], rings[nu][nv], rings[iu][nv]))


def _build_leader_object(
    lbl_id: str, layer_indices: tuple[int, ...], plaque_dx: float, plaque_dz: float,
    plaque_h: float, pin_mat: bpy.types.Material, col: bpy.types.Collection,
) -> tuple[bpy.types.Object, bpy.types.ShapeKey]:
    """Build ultra-sleek 45-deg elbow leader stem (+ 3-layer Kevlar bracket when multi-layer) + Open shape key."""
    ox, oy, oz = C.STAGE2_ORIGIN
    pz_bot, stem_r = plaque_dz - 0.5 * plaque_h, 0.00075
    bm = bmesh.new()
    open_layer = bm.verts.layers.float_vector.new("open_co")
    p_top = Vector((0.0, 0.0, 0.0))

    if len(layer_indices) > 1:
        specs = [C.LAYER_SPECS[i] for i in layer_indices]
        z_tip = 0.5 * float(specs[0]["height_z"]) - pz_bot
        z_bar = z_tip + 0.012
        bc_pts = [Vector((float(s["closed_dx"]) - plaque_dx, 0.0, z_bar)) for s in specs]
        bo_pts = [Vector((float(s["open_dx"]) - plaque_dx, 0.0, z_bar)) for s in specs]
        mid_i, p_elbow = len(specs) // 2, Vector((0.0, 0.0, min(-0.014, z_bar + 0.018)))
        _add_tube(bm, open_layer, p_top, p_elbow, p_top, p_elbow, stem_r)
        _add_sphere(bm, open_layer, p_elbow, p_elbow, stem_r * 1.15, subdiv=1)
        _add_tube(bm, open_layer, p_elbow, bc_pts[mid_i], p_elbow, bo_pts[mid_i], stem_r)
        _add_tube(bm, open_layer, bc_pts[0], bc_pts[-1], bo_pts[0], bo_pts[-1], stem_r)
        for bc, bo in zip(bc_pts, bo_pts):
            tc, to = Vector((bc.x, 0.0, z_tip)), Vector((bo.x, 0.0, z_tip))
            _add_sphere(bm, open_layer, bc, bo, stem_r * 1.15, subdiv=1)
            _add_tube(bm, open_layer, bc, tc, bo, to, stem_r)
            _add_sphere(bm, open_layer, tc, to, 0.0018, subdiv=2)
            _add_target_ring(bm, open_layer, tc, to, 0.0033, 0.00048)
    else:
        sp = C.LAYER_SPECS[layer_indices[0]]
        z_tip = 0.5 * float(sp["height_z"]) - pz_bot
        p_bot_c = Vector((float(sp["closed_dx"]) - plaque_dx, 0.0, z_tip))
        p_bot_o = Vector((float(sp["open_dx"]) - plaque_dx, 0.0, z_tip))
        drop_h = max(0.024, -z_tip)
        elbow_drop = min(drop_h - 0.010, max(0.014, drop_h - max(abs(p_bot_o.x), 0.016)))
        p_elbow = Vector((0.0, 0.0, -elbow_drop))
        _add_tube(bm, open_layer, p_top, p_elbow, p_top, p_elbow, stem_r)
        _add_sphere(bm, open_layer, p_elbow, p_elbow, stem_r * 1.15, subdiv=1)
        _add_tube(bm, open_layer, p_elbow, p_bot_c, p_elbow, p_bot_o, stem_r)
        _add_sphere(bm, open_layer, p_bot_c, p_bot_o, 0.0020, subdiv=2)
        _add_target_ring(bm, open_layer, p_bot_c, p_bot_o, 0.0038, 0.00052)

    bm.verts.index_update()
    open_cos = [Vector(v[open_layer]) for v in bm.verts]
    mesh = _finish_mesh(bm, f"{lbl_id}_LeaderPin", pin_mat, flat_caps=False)
    pin_obj = bpy.data.objects.new(f"{lbl_id}_LeaderPin", mesh)
    col.objects.link(pin_obj)
    pin_obj.location, pin_obj.visible_shadow = Vector((ox + plaque_dx, oy, oz + pz_bot)), False
    sk_basis = pin_obj.shape_key_add(name="Basis", from_mix=False)
    sk_open = pin_obj.shape_key_add(name="Open", from_mix=False)
    for v_idx, co_o in enumerate(open_cos):
        sk_open.data[v_idx].co = co_o
    sk_basis.value, sk_open.value = 1.0, 0.0
    return pin_obj, sk_open


def _build_beat3_layer_labels(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[dict[str, Any]]:
    """Build 4 sleek Apple-Keynote rounded-capsule 3D callout pills with voice-synced staggered pop-in."""
    ox, oy, oz = C.STAGE2_ORIGIN
    f_hide, f_split_full = int(C.EV["labels_hide"]), int(C.EV["layers_split_full"])
    f_settle_0 = int(C.EV["layers_settle_impact"]) - 42
    lmats, font_db = build_callout_label_materials(mats), _load_bold_label_font()

    # Angled cleanly toward the Beat 3 orbit camera (-Y, -12 deg X) while dodging overhead softbox glare
    plaque_rot = Euler((math.radians(91.5), 0.0, math.radians(-12.0)), "XYZ")
    plaque_h, plaque_d, badge_r, max_text_w = 0.0310, 0.0044, 0.0085, 0.092
    disc_pts = [(badge_r * math.cos(2.0 * math.pi * k / 32), badge_r * math.sin(2.0 * math.pi * k / 32)) for k in range(32)]
    built_labels: list[dict[str, Any]] = []

    for idx, spec in enumerate(C.LAYER_LABEL_SPECS):
        lbl_id, num_str = str(spec["id"]), str(spec.get("num", idx + 1))
        title_str, sub_str = str(spec["text"]), str(spec.get("sub", ""))
        accent = str(spec.get("accent", "silver"))
        plaque_dx, plaque_dz = float(spec["plaque_dx"]), float(spec["plaque_dz"])
        layer_indices = tuple(int(i) for i in spec["layer_indices"])
        f_appear = _VOICE_STAGGER_FRAMES.get(lbl_id, int(spec.get("appear_frame", C.EV["labels_appear"])))

        plaque_root = bpy.data.objects.new(f"{lbl_id}_Root", None)
        plaque_root.empty_display_type, plaque_root.empty_display_size = "PLAIN_AXES", 0.02
        col.objects.link(plaque_root)
        plaque_root.location = Vector((ox + plaque_dx, oy, oz + plaque_dz))
        plaque_root.rotation_mode, plaque_root.rotation_euler = "XYZ", plaque_rot

        title_obj = _make_3d_text(f"{lbl_id}_Text", title_str, font_db, 0.0135, 0.00050, 0.00010, "LEFT", lmats["plaque_title_white"], col)
        sub_obj = _make_3d_text(f"{lbl_id}_SubText", sub_str, font_db, 0.0076, 0.00035, 0.00007, "LEFT", lmats["plaque_sub_grey"], col)
        bpy.context.view_layer.update()

        tw = max(float(title_obj.dimensions.x), len(title_str) * 0.0135 * 0.56)
        sw = max(float(sub_obj.dimensions.x), len(sub_str) * 0.0076 * 0.54) if sub_str else 0.0
        if tw > max_text_w:
            title_obj.data.size *= max_text_w / tw
            tw = max_text_w
        if sw > max_text_w:
            sub_obj.data.size *= max_text_w / sw
            sw = max_text_w
        plaque_w = 0.5 * plaque_h + badge_r + 0.0062 + max(tw, sw) + 0.0125
        x_badge, x_text = -0.5 * plaque_w + 0.5 * plaque_h, -0.5 * plaque_w + 0.5 * plaque_h + badge_r + 0.0062

        pill_pts = _rounded_rect_pts(plaque_w, plaque_h, 0.5 * plaque_h, segs=8)
        badge_mat = lmats.get(f"plaque_badge_{accent}", lmats["plaque_badge_silver"])
        rim_mat = lmats.get(f"plaque_rim_{accent}", lmats["plaque_rim_silver"])
        pl_obj = bpy.data.objects.new(f"{lbl_id}_Plaque", _extrude_bevel_poly(f"{lbl_id}_Plaque", pill_pts, 0.0, -plaque_d, 0.00075, lmats["plaque_obsidian"]))
        rim_obj = bpy.data.objects.new(f"{lbl_id}_Rim", _build_pill_outline_ring(f"{lbl_id}_Rim", plaque_w, plaque_h, 0.5 * plaque_h, rim_mat))
        badge_obj = bpy.data.objects.new(f"{lbl_id}_Badge", _extrude_bevel_poly(f"{lbl_id}_Badge", disc_pts, 0.00125, -0.00025, 0.00032, badge_mat, bevel_back=False))
        num_obj = _make_3d_text(f"{lbl_id}_Num", num_str, font_db, 0.0112, 0.00032, 0.00008, "CENTER", lmats["plaque_badge_num_dark"], col)
        for obj in (pl_obj, rim_obj, badge_obj):
            col.objects.link(obj)
            obj.visible_shadow = False

        for child, loc in (
            (pl_obj, Vector((0.0, 0.0, 0.0))), (rim_obj, Vector((0.0, 0.0, 0.0))),
            (badge_obj, Vector((x_badge, 0.0, 0.0))), (num_obj, Vector((x_badge, -0.0003, 0.00155))),
            (title_obj, Vector((x_text, 0.0046 if sub_str else 0.0, 0.00050))),
            (sub_obj, Vector((x_text, -0.0056, 0.00045))),
        ):
            child.parent, child.location = plaque_root, loc

        pin_obj, sk_open = _build_leader_object(lbl_id, layer_indices, plaque_dx, plaque_dz, plaque_h, lmats["leader_pin_clean"], col)
        qa_lbl = {qf for qf in C.QA_KEY_FRAMES if f_appear <= qf <= f_hide}
        for f in sorted(set(range(f_appear, f_hide + 1, 4)) | {f_appear, f_appear + 10, f_split_full, 460, f_settle_0, f_hide} | qa_lbl):
            sk_open.value = C.explode_factor_at(float(f))
            sk_open.keyframe_insert("value", frame=f)

        for f, sc in ((f_appear, 0.01), (f_appear + 3, 0.72), (f_appear + 7, 1.04), (f_appear + 10, 1.00), (f_hide - 8, 1.00), (f_hide, 0.01)):
            plaque_root.scale = Vector((sc, sc, sc))
            plaque_root.keyframe_insert("scale", frame=f)
            pin_obj.scale = Vector((1.0, 1.0, max(0.01, min(1.0, sc))))
            pin_obj.keyframe_insert("scale", frame=f)

        for obj in (plaque_root, pl_obj, rim_obj, badge_obj, num_obj, title_obj, sub_obj, pin_obj):
            _set_visibility_window(obj, f_appear, f_hide)

        built_labels.append({
            "id": lbl_id, "root": plaque_root, "plaque": pl_obj, "rim": rim_obj, "accent_bar": rim_obj,
            "badge": badge_obj, "badge_num": num_obj, "text": title_obj, "sub_text": sub_obj, "pin": pin_obj,
        })

    print(
        f"[Beat 3 Labels V7] Built {len(built_labels)} rounded-capsule frosted-slate pills + 0.6mm rims + "
        f"badges + 45-deg elbow stems & Kevlar bracket (pop-in {tuple(_VOICE_STAGGER_FRAMES.values())} -> hide f={f_hide})."
    )
    return built_labels
