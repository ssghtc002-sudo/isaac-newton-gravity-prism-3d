"""
hg_labels.py — Beat 3 obsidian plaque layer labels and font loader
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import vest_contract as C
from hg_fallbacks import _fallback_emissive_mat, _fallback_plaque_obsidian
from hg_utils import _set_visibility_window

_THIS_DIR = Path(__file__).resolve().parent
_EPISODE_DIR = _THIS_DIR.parent


def _load_bold_label_font() -> bpy.types.VectorFont | None:
    """Load bundled DejaVuSans-Bold.ttf with safe fallback to system font or Blender built-in font."""
    candidates = (
        _EPISODE_DIR / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        _EPISODE_DIR.parent.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    )
    for p in candidates:
        if p.is_file():
            try:
                return bpy.data.fonts.load(str(p), check_existing=True)
            except Exception as exc:  # noqa: BLE001
                print(f"[Beat 3 Labels Notice] Could not load font {p}: {exc}")
    return None


def _build_beat3_layer_labels(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[dict[str, Any]]:
    """
    Build 4 HUGE, razor-sharp, mobile-readable velvety matte obsidian chamfered pill plaques
    with 1.8mm luminous colored top accent bars above the 6 separated vest layers using
    `C.LAYER_LABEL_SPECS`, bold `DejaVuSans-Bold.ttf` 3D text (`size=0.0155`), and sleek 3D cyan
    leader pins (`r=0.0014m`) dynamically welded `0.000mm` to the top edge of their target layers.
    Visible ONLY on `C.EV["labels_appear"]..C.EV["labels_hide"]` (`355..578`) with crisp pop-in (`f_appear..f_appear+12`).
    """
    ox, oy, oz = C.STAGE2_ORIGIN
    f_appear = int(C.EV["labels_appear"])          # 355
    f_hide = int(C.EV["labels_hide"])              # 578
    f_pop_end = f_appear + 12                      # 367
    f_split_full = int(C.EV["layers_split_full"])  # 385
    f_settle_0 = int(C.EV["layers_settle_impact"]) - 42  # 540
    qa_lbl = {qf for qf in C.QA_KEY_FRAMES if f_appear <= qf <= f_hide}

    plaque_mat = mats.get("plaque_obsidian") or _fallback_plaque_obsidian()
    pin_mat = mats.get("leader_pin_cyan") or _fallback_emissive_mat(
        "Mat_Leader_Pin_Cyan_Fallback", (0.25, 0.85, 1.0, 1.0), 1.45
    )
    accent_fallbacks: dict[str, tuple[float, float, float, float]] = {
        "silver": (0.94, 0.96, 1.0, 1.0),
        "gold": (1.0, 0.78, 0.25, 1.0),
        "cyan": (0.32, 0.88, 1.0, 1.0),
    }

    font_db = _load_bold_label_font()
    # Slight tilt & yaw to face the Beat 3 front-left-elevated camera cleanly (+Z local -> camera)
    plaque_rot = Euler((math.radians(86.0), 0.0, math.radians(-10.0)), "XYZ")

    built_labels: list[dict[str, Any]] = []

    for spec in C.LAYER_LABEL_SPECS:
        lbl_id = str(spec["id"])
        text_str = str(spec["text"])
        accent = str(spec.get("accent", "silver"))
        plaque_dx = float(spec["plaque_dx"])
        plaque_dz = float(spec["plaque_dz"])
        pin_target_dx = float(spec["pin_target_dx"])
        layer_indices = tuple(int(i) for i in spec["layer_indices"])

        # Match target layer spec closest to `pin_target_dx` for exact top-edge tracking
        target_layer_idx = min(
            layer_indices,
            key=lambda i: abs(float(C.LAYER_SPECS[i]["open_dx"]) - pin_target_dx),
        )
        t_layer_spec = C.LAYER_SPECS[target_layer_idx]
        layer_top_dz = 0.5 * float(t_layer_spec["height_z"])
        layer_closed_dx = float(t_layer_spec["closed_dx"])
        layer_open_dx = float(t_layer_spec["open_dx"])

        # All 4 plaques sit cleanly on the Y=0 plane (`row_y = 0.0`) with generous 140mm max text width
        row_y = 0.0
        max_text_w = 0.125

        text_mat = mats.get(f"plaque_text_{accent}") or _fallback_emissive_mat(
            f"Mat_Plaque_Text_{accent}_Fallback",
            accent_fallbacks.get(accent, (0.94, 0.96, 1.0, 1.0)),
            1.70,
        )

        # Parent anchor for plaque + luminous top accent bar + bold 3D text
        plaque_root = bpy.data.objects.new(f"{lbl_id}_Root", None)
        plaque_root.empty_display_type = "PLAIN_AXES"
        plaque_root.empty_display_size = 0.02
        col.objects.link(plaque_root)
        plaque_root.location = Vector((ox + plaque_dx, oy + row_y, oz + plaque_dz))
        plaque_root.rotation_mode = "XYZ"
        plaque_root.rotation_euler = plaque_rot

        # 1. HUGE Bold 3D Typography (`DejaVuSans-Bold.ttf`, 2.0x mobile-readable size!)
        txt_data = bpy.data.curves.new(name=f"{lbl_id}_Text", type="FONT")
        txt_data.body = text_str
        if font_db is not None:
            txt_data.font = font_db
        txt_data.align_x = "CENTER"
        txt_data.align_y = "CENTER"
        txt_data.size = 0.0155
        txt_data.space_character = 0.96
        txt_data.extrude = 0.0009
        txt_data.bevel_depth = 0.00022
        txt_data.bevel_resolution = 2
        txt_data.materials.append(text_mat)

        txt_obj = bpy.data.objects.new(f"{lbl_id}_Text", txt_data)
        col.objects.link(txt_obj)
        txt_obj.visible_shadow = False
        bpy.context.view_layer.update()

        measured_w = max(float(txt_obj.dimensions.x), len(text_str) * txt_data.size * 0.62)
        if measured_w > max_text_w:
            txt_data.size *= (max_text_w / measured_w)
            bpy.context.view_layer.update()
            measured_w = max(float(txt_obj.dimensions.x), max_text_w)
        measured_h = max(float(txt_obj.dimensions.y), txt_data.size * 0.78)

        txt_obj.parent = plaque_root
        # Slight -0.7mm optical vertical offset to balance neatly beneath the 1.8mm luminous top bar
        txt_obj.location = Vector((0.0, -0.0007, 0.0006))

        # 2. Sleek Wider Chamfered Matte Obsidian Backing Pill
        plaque_w = measured_w + 0.020
        plaque_h = max(measured_h + 0.014, 0.028)
        plaque_d = 0.0042
        bm_pl = bmesh.new()
        bmesh.ops.create_cube(
            bm_pl,
            size=1.0,
            matrix=Matrix.Diagonal((plaque_w, plaque_h, plaque_d, 1.0)),
        )
        bmesh.ops.bevel(bm_pl, geom=list(bm_pl.edges), offset=0.0015, segments=2, affect="EDGES")
        bmesh.ops.recalc_face_normals(bm_pl, faces=bm_pl.faces)
        pl_mesh = bpy.data.meshes.new(f"{lbl_id}_Plaque")
        pl_mesh.materials.append(plaque_mat)
        bm_pl.to_mesh(pl_mesh)
        bm_pl.free()
        for p in pl_mesh.polygons:
            p.use_smooth = True

        pl_obj = bpy.data.objects.new(f"{lbl_id}_Plaque", pl_mesh)
        col.objects.link(pl_obj)
        pl_obj.parent = plaque_root
        pl_obj.location = Vector((0.0, 0.0, -0.0022))
        pl_obj.visible_shadow = False

        # 2b. Thin Luminous 1.8mm Colored Top Accent Bar along the top edge of the obsidian pill
        bar_w = max(0.024, plaque_w - 0.0044)
        bar_h = 0.0018
        bar_d = 0.0026
        bm_bar = bmesh.new()
        bmesh.ops.create_cube(
            bm_bar,
            size=1.0,
            matrix=Matrix.Diagonal((bar_w, bar_h, bar_d, 1.0)),
        )
        bmesh.ops.bevel(bm_bar, geom=list(bm_bar.edges), offset=0.0004, segments=2, affect="EDGES")
        bmesh.ops.recalc_face_normals(bm_bar, faces=bm_bar.faces)
        bar_mesh = bpy.data.meshes.new(f"{lbl_id}_AccentBar")
        bar_mesh.materials.append(text_mat)
        bm_bar.to_mesh(bar_mesh)
        bm_bar.free()
        for p in bar_mesh.polygons:
            p.use_smooth = True

        bar_obj = bpy.data.objects.new(f"{lbl_id}_AccentBar", bar_mesh)
        col.objects.link(bar_obj)
        bar_obj.parent = plaque_root
        bar_obj.location = Vector((0.0, 0.5 * plaque_h - 0.5 * bar_h, -0.0004))
        bar_obj.visible_shadow = False

        # 3. Sleek 3D Cyan Leader Pin (`r=0.0014m`) connecting plaque bottom -> target layer top edge!
        pin_origin_w = Vector((ox + plaque_dx, oy + row_y, oz + plaque_dz - 0.5 * plaque_h))
        # Local endpoints relative to pin_origin_w for Closed (ef=0) and Open (ef=1) states
        bot_closed_loc = Vector((layer_closed_dx - plaque_dx, 0.0, layer_top_dz - (plaque_dz - 0.5 * plaque_h)))
        bot_open_loc = Vector((layer_open_dx - plaque_dx, 0.0, layer_top_dz - (plaque_dz - 0.5 * plaque_h)))

        bm_pin = bmesh.new()
        pin_r = 0.0014
        n_pin_seg = 10
        top_ring = []
        bot_ring = []
        for k in range(n_pin_seg):
            ang = 2.0 * math.pi * k / n_pin_seg
            rx, ry = pin_r * math.cos(ang), pin_r * math.sin(ang)
            top_ring.append(bm_pin.verts.new((rx, ry, 0.0)))
            bot_ring.append(bm_pin.verts.new((bot_closed_loc.x + rx, bot_closed_loc.y + ry, bot_closed_loc.z)))
        for k in range(n_pin_seg):
            nk = (k + 1) % n_pin_seg
            bm_pin.faces.new((top_ring[k], bot_ring[k], bot_ring[nk], top_ring[nk]))
        bm_pin.faces.new(top_ring)
        bm_pin.faces.new(list(reversed(bot_ring)))

        # Crisp glowing anchor dot right on the target layer's top edge
        bmesh.ops.create_icosphere(
            bm_pin,
            subdivisions=2,
            radius=0.0026,
            matrix=Matrix.Translation(bot_closed_loc),
        )
        bmesh.ops.recalc_face_normals(bm_pin, faces=bm_pin.faces)

        pin_mesh = bpy.data.meshes.new(f"{lbl_id}_LeaderPin")
        pin_mesh.materials.append(pin_mat)
        bm_pin.to_mesh(pin_mesh)
        bm_pin.free()
        for p in pin_mesh.polygons:
            p.use_smooth = True

        pin_obj = bpy.data.objects.new(f"{lbl_id}_LeaderPin", pin_mesh)
        col.objects.link(pin_obj)
        pin_obj.location = pin_origin_w
        pin_obj.visible_shadow = False

        # Shape key keeps leader pin 0.000mm welded: top ring stays at plaque bottom (z=0),
        # while ONLY bottom vertices + anchor dot (z < -0.010) track moving vest layer across f_appear..f_hide!
        sk_p_basis = pin_obj.shape_key_add(name="Basis", from_mix=False)
        sk_p_open = pin_obj.shape_key_add(name="Open", from_mix=False)
        delta_open = bot_open_loc - bot_closed_loc
        for v_idx, v in enumerate(pin_mesh.vertices):
            if v.co.z < -0.010:
                sk_p_open.data[v_idx].co = v.co + delta_open
            else:
                sk_p_open.data[v_idx].co = v.co.copy()
        sk_p_basis.value = 1.0
        sk_p_open.value = 0.0

        pin_sync_frames = sorted(
            set(range(f_appear, f_hide + 1, 4))
            | {f_appear, f_split_full, 460, f_settle_0, f_hide}
            | qa_lbl
        )
        for f in pin_sync_frames:
            sk_p_open.value = C.explode_factor_at(float(f))
            sk_p_open.keyframe_insert("value", frame=f)

        # Crisp pop-in scale (`f_appear..f_appear+12`), hold (`..f_hide-8`), quick tuck-out (`f_hide-8..f_hide`)
        scale_keys = [
            (f_appear, 0.01),
            (f_appear + 8, 1.06),
            (f_pop_end, 1.00),
            (f_hide - 8, 1.00),
            (f_hide, 0.01),
        ]
        for f, sc in scale_keys:
            plaque_root.scale = Vector((sc, sc, sc))
            plaque_root.keyframe_insert("scale", frame=f)
            pin_sc = min(1.0, sc)
            pin_obj.scale = Vector((1.0, 1.0, max(0.01, pin_sc)))
            pin_obj.keyframe_insert("scale", frame=f)

        # Visibility strictly `f_appear..f_hide` (100% hidden before Beat 4 impact!)
        for obj in (plaque_root, pl_obj, bar_obj, txt_obj, pin_obj):
            _set_visibility_window(obj, f_appear, f_hide)

        built_labels.append({
            "id": lbl_id,
            "root": plaque_root,
            "plaque": pl_obj,
            "accent_bar": bar_obj,
            "text": txt_obj,
            "pin": pin_obj,
        })

    print(
        f"[Beat 3 Labels] Built {len(built_labels)} large mobile-readable obsidian 3D plaques + "
        f"1.8mm colored top accent bars + welded cyan leader pins (visible f={f_appear}..{f_hide})."
    )
    return built_labels


# ─────────────────────────────────────────────────────────────────────────────
# 4. 6-Layer 3D Exploding SAPI Bulletproof Vest Stack (Zero-Occlusion Beat 4C & Beat 5!)
# ─────────────────────────────────────────────────────────────────────────────

