"""hero_suppressor.py — V5 Full-360 Smoked-Sapphire Cone Baffles & Curved Frosted Glass Suppressor (<= 340 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Callable

import silencer_contract as C
from studio_animation import keyframe_visibility, set_fcurve_interp

_SLEEVE_R_IN = 0.01680    # Crystal-clear thin-wall cobalt glass sleeve inner radius (1.7mm wall)
_BAFFLE_R_OUT = 0.01670   # Snug 0.10mm slip-fit inside sleeve r_in (zero gap, zero z-fighting)
_BAFFLE_WALL_T = 0.00090  # 0.9mm precision smoked-sapphire cone wall thickness
_BAFFLE_CONE_DEG = 42.0   # ~42 deg apex cone pointing toward muzzle (-X)
_BORE_CHAMFER = 0.00022   # Crisp 0.22mm machined chamfered inner bore edge ring


def _find_bold_font() -> str | None:
    for p in (
        Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ):
        if p.is_file():
            return str(p)
    return None


def _sharp_edges(bm: Any, angle_deg: float) -> list[Any]:
    ang = math.radians(angle_deg)
    return [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > ang]


def _finalize_mesh_obj(
    name: str, col: Any, parent: Any, mat: Any, bm: Any,
    bevel_offset: float = 0.00038, bevel_angle_deg: float = 28.0,
    rim_mat: Any = None, rim_max_r: float = 0.0,
    split_angle_deg: float = 0.0, visible_shadow: bool = True,
) -> Any:
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_offset > 0.0:
        sharp = _sharp_edges(bm, bevel_angle_deg)
        if sharp:
            bmesh.ops.bevel(
                bm, geom=sharp, offset=bevel_offset, offset_type="OFFSET",
                segments=2, profile=0.5, affect="EDGES", clamp_overlap=True,
            )
    if split_angle_deg > 0.0:
        sharp = _sharp_edges(bm, split_angle_deg)
        if sharp:
            bmesh.ops.split_edges(bm, edges=sharp)

    use_rim = rim_mat is not None and rim_max_r > 0.0
    for face in bm.faces:
        face.smooth = True
        if use_rim and all(math.hypot(v.co.y, v.co.z) <= rim_max_r for v in face.verts):
            face.material_index = 1

    mesh = bpy.data.meshes.new(name)
    # CRITICAL Blender 5.3 rule: append mesh.materials BEFORE bm.to_mesh(mesh)
    if mat is not None:
        mesh.materials.append(mat)
    if use_rim:
        mesh.materials.append(rim_mat)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.visible_shadow = parent, visible_shadow
    col.objects.link(obj)
    return obj


def _revolve_profile(
    bm: Any, profile: list[tuple[float, float]], segs: int = 64,
    radius_mod: Callable[[float, float, float], float] | None = None,
) -> None:
    """Revolve a closed 2D `(x, r)` cross-section a full 360 deg around the X bore axis."""
    m = len(profile)
    rings: list[list[Any]] = []
    for k in range(segs):
        theta = 2.0 * math.pi * (k / segs)
        ct, st = math.cos(theta), math.sin(theta)
        rings.append([
            bm.verts.new((x, (radius_mod(x, r, theta) if radius_mod else r) * ct,
                          (radius_mod(x, r, theta) if radius_mod else r) * st))
            for x, r in profile
        ])
    bm.verts.ensure_lookup_table()
    for k in range(segs):
        r0, r1 = rings[k], rings[(k + 1) % segs]
        for j in range(m):
            bm.faces.new((r0[j], r1[j], r1[(j + 1) % m], r0[(j + 1) % m]))


def _make_font_curve(
    name: str, body: str, size: float, extrude: float,
    bevel_depth: float, bevel_res: int, space_char: float, mat: Any = None,
) -> Any:
    """Create a centered 3D FontCurve datablock using DejaVuSans-Bold."""
    import bpy  # type: ignore[import-not-found]

    cu = bpy.data.curves.new(name=name, type="FONT")
    cu.body, cu.align_x, cu.align_y = body, "CENTER", "CENTER"
    cu.size, cu.space_character = size, space_char
    cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = extrude, bevel_depth, bevel_res, 10
    font_path = _find_bold_font()
    if font_path:
        cu.font = bpy.data.fonts.load(font_path, check_existing=True)
    if mat is not None:
        cu.materials.append(mat)
    return cu


def _build_rear_collar(col: Any, root: Any, mats: dict[str, Any]) -> Any:
    """Machined dark titanium rear mount & knurled collar (`X = 0.000..0.0224m`)."""
    import bmesh  # type: ignore[import-not-found]

    r_out, r_bore, r_spig = C.SUPP_OUTER_R, C.SUPP_BORE_R, _BAFFLE_R_OUT
    profile: list[tuple[float, float]] = [
        (0.0000, 0.0166), (0.0018, 0.0166), (0.0032, r_out), (0.0040, r_out), (0.0043, r_out - 0.00045),
        (0.0048, r_out - 0.00045), (0.0051, r_out), (0.0185, r_out), (0.0188, r_out - 0.00045),
        (0.0193, r_out - 0.00045), (0.0196, r_out), (0.01995, r_out), (0.01995, r_spig), (0.0224, r_spig),
        (0.0224, 0.0102), (0.0130, 0.0094), (0.0095, 0.0074), (0.0080, 0.0067), (0.0072, 0.0073),
        (0.0064, 0.0067), (0.0056, 0.0073), (0.0048, 0.0067), (0.0040, 0.0073), (0.0032, 0.0067),
        (0.0016, r_bore + 0.0009), (0.0000, r_bore + 0.0015),
    ]

    def _knurl_mod(x: float, r: float, theta: float) -> float:
        if r < r_out - 0.0002 or not (0.0050 <= x <= 0.0186):
            return r
        d_cam = abs((theta - math.pi + math.pi) % (2.0 * math.pi) - math.pi)
        if d_cam < math.radians(28.0):
            return r
        blend = min(1.0, (d_cam - math.radians(28.0)) / math.radians(10.0))
        return r - 0.00042 * blend * 0.5 * (1.0 - math.cos(32.0 * theta))

    bm = bmesh.new()
    _revolve_profile(bm, profile, segs=96, radius_mod=_knurl_mod)
    return _finalize_mesh_obj(
        "Suppressor_Rear_Collar", col, root, mats.get("titanium_collar"),
        bm, bevel_offset=0.00028, bevel_angle_deg=32.0,
    )


def _build_collar_engraving(col: Any, root: Any, mats: dict[str, Any]) -> Any:
    """Physical 3D beveled engraving (`GOYAL S MO · 9MM`) on -Y face of rear collar."""
    import bpy  # type: ignore[import-not-found]

    cu = _make_font_curve(
        "Suppressor_Collar_Engraving_Curve", "GOYAL S MO · 9MM", size=0.00190,
        extrude=0.00016, bevel_depth=0.00004, bevel_res=2, space_char=1.03,
        mat=mats.get("engraving_ink"),
    )
    obj = bpy.data.objects.new("Suppressor_Collar_Engraving", cu)
    obj.parent, obj.visible_shadow = root, True
    obj.location, obj.rotation_mode, obj.rotation_euler = (0.0118, -0.01862, 0.000), "XYZ", (math.pi * 0.5, 0.0, 0.0)
    col.objects.link(obj)
    return obj


def _build_tube_branding(col: Any, root: Any, mats: dict[str, Any]) -> Any:
    """Cylindrically wrapped frosted `GOYAL S MO` mesh hugging outer sapphire glass cylinder."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    cu = _make_font_curve(
        "_Tmp_Tube_Branding_Curve", "GOYAL S MO", size=0.0074, extrude=0.000048,
        bevel_depth=0.000012, bevel_res=1, space_char=1.06,
    )
    tmp_obj = bpy.data.objects.new("_Tmp_Tube_Branding_Font", cu)
    scene_col = bpy.context.scene.collection
    scene_col.objects.link(tmp_obj)
    bpy.context.view_layer.update()
    raw_mesh = bpy.data.meshes.new_from_object(tmp_obj)
    scene_col.objects.unlink(tmp_obj)
    bpy.data.objects.remove(tmp_obj)
    bpy.data.curves.remove(cu)

    bm = bmesh.new()
    bm.from_mesh(raw_mesh)
    bpy.data.meshes.remove(raw_mesh)

    if bm.verts:
        y_lo, y_hi = min(v.co.y for v in bm.verts), max(v.co.y for v in bm.verts)
        if y_hi > y_lo + 1e-6:
            # Slice horizontally across glyph height so straight vertical strokes wrap with <3.5 um sag
            for k in range(1, 7):
                bmesh.ops.bisect_plane(
                    bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                    plane_co=(0.0, y_lo + (y_hi - y_lo) * (k / 7.0), 0.0),
                    plane_no=(0.0, 1.0, 0.0), clear_inner=False, clear_outer=False,
                )
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)

        r_cyl = C.SUPP_OUTER_R + 0.00014  # 0.01864m exact outer glass cylinder offset
        x_center, z_center = 0.142, -0.0045
        z_min = min(v.co.z for v in bm.verts)
        for v in bm.verts:
            vx, vy, vz = x_center + v.co.x, -(v.co.z - z_min), z_center + v.co.y
            theta = vz / r_cyl
            r_v = r_cyl + max(0.0, -vy)  # Preserves crisp 0.12mm outward etched relief
            v.co.x, v.co.y, v.co.z = vx, -r_v * math.cos(theta), r_v * math.sin(theta)

    mat = mats.get("frosted_glass_etch") or mats.get("engraving_ink")
    return _finalize_mesh_obj(
        "Suppressor_Tube_Branding", col, root, mat, bm,
        bevel_offset=0.0, split_angle_deg=38.0, visible_shadow=False,
    )


def _build_baffles(col: Any, root: Any, mats: dict[str, Any]) -> list[Any]:
    """Build 7 full-360 smoked-sapphire cone baffles with crisp 0.22mm machined chamfered bore rings."""
    import bmesh  # type: ignore[import-not-found]

    r_bore, r_outer, cham = C.SUPP_BORE_R, _BAFFLE_R_OUT, _BORE_CHAMFER
    cone_rad = math.radians(_BAFFLE_CONE_DEG)
    tan_c = math.tan(cone_rad)
    dx, dt_x = (r_outer - r_bore) / tan_c, _BAFFLE_WALL_T / math.sin(cone_rad)
    cham_x, sup_r, sup_x = cham / tan_c, 0.00058, 0.00058 / tan_c
    mat_baffle = mats.get("baffle_xray_glass") or mats.get("cobalt_xray_glass")
    mat_rim = mats.get("frosted_glass_etch") or mats.get("cobalt_xray_glass")
    baffle_objs: list[Any] = []

    for i, bx in enumerate(C.BAFFLE_XS):
        # Apex bore hole points toward muzzle (-X); wide outer rim flares toward exit (+X)
        x_a0 = bx - 0.5 * (dx + dt_x)
        x_b0, x_a1, x_b1 = x_a0 + dx, x_a0 + dt_x, x_a0 + dx + dt_x
        profile = [
            (x_a0 + 0.00018, r_bore), (x_a0 + cham_x, r_bore + cham),
            (x_a0 + sup_x, r_bore + sup_r), (x_b0 - sup_x, r_outer - sup_r),
            (x_b0, r_outer), (x_b1, r_outer),
            (x_b1 - sup_x, r_outer - sup_r), (x_a1 + sup_x, r_bore + sup_r),
            (x_a1 + cham_x, r_bore + cham), (x_a1 + 0.00002, r_bore + cham), (x_a1 - 0.00020, r_bore),
        ]
        bm = bmesh.new()
        _revolve_profile(bm, profile, segs=96)
        baffle_objs.append(_finalize_mesh_obj(
            f"Suppressor_Baffle_{i + 1:02d}", col, root, mat_baffle, bm,
            bevel_offset=0.000035, bevel_angle_deg=24.0,
            rim_mat=mat_rim, rim_max_r=r_bore + cham + 0.00003,
        ))
    return baffle_objs


def _build_front_endcap(col: Any, root: Any, mats: dict[str, Any]) -> list[Any]:
    """Machined dark titanium front end-cap (`X = 0.1936..0.205m`) + 4 spanner pin holes."""
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Matrix  # type: ignore[import-not-found]

    r_out, r_bore, r_spig = C.SUPP_OUTER_R, C.SUPP_BORE_R, _BAFFLE_R_OUT
    profile = [
        (0.1936, r_spig), (0.19605, r_spig), (0.19605, r_out), (0.1982, r_out), (0.1985, r_out - 0.00045),
        (0.1991, r_out - 0.00045), (0.1994, r_out), (0.2034, r_out), (0.2050, 0.0168), (0.2050, 0.0154),
        (0.2026, 0.0150), (0.2026, 0.0080), (0.2044, 0.0074), (0.2044, r_bore + 0.0004),
        (0.2036, r_bore), (0.1965, r_bore), (0.1936, 0.0088),
    ]
    bm = bmesh.new()
    _revolve_profile(bm, profile, segs=64)
    cap_obj = _finalize_mesh_obj(
        "Suppressor_Front_EndCap", col, root, mats.get("titanium_collar"),
        bm, bevel_offset=0.00034, bevel_angle_deg=30.0,
    )

    bm_pins, rot_y = bmesh.new(), Matrix.Rotation(math.pi * 0.5, 4, "Y")
    for deg in (45.0, 135.0, 225.0, 315.0):
        th = math.radians(deg)
        xf = Matrix.Translation((0.20265, 0.0115 * math.cos(th), 0.0115 * math.sin(th))) @ rot_y
        bmesh.ops.create_cone(
            bm_pins, cap_ends=True, cap_tris=False, segments=24,
            radius1=0.00145, radius2=0.00145, depth=0.0005, matrix=xf,
        )
    pins_obj = _finalize_mesh_obj(
        "Suppressor_Spanner_Holes", col, root, mats.get("engraving_ink"),
        bm_pins, bevel_offset=0.00012, bevel_angle_deg=35.0,
    )
    return [cap_obj, pins_obj]


def _build_cobalt_sleeve(col: Any, root: Any, mats: dict[str, Any]) -> Any:
    """Crystal-clear 72-seg thin-walled cobalt outer glass sleeve (`X = 0.020..0.196m`)."""
    import bmesh  # type: ignore[import-not-found]

    r_in, r_out = _SLEEVE_R_IN, C.SUPP_OUTER_R
    profile = [
        (0.0200, r_out), (0.0235, r_out), (0.1925, r_out), (0.1960, r_out),
        (0.1960, r_in), (0.1925, r_in), (0.0235, r_in), (0.0200, r_in),
    ]
    bm = bmesh.new()
    _revolve_profile(bm, profile, segs=72)
    return _finalize_mesh_obj(
        "Suppressor_Cobalt_Sleeve", col, root, mats.get("cobalt_xray_glass"),
        bm, bevel_offset=0.00025, bevel_angle_deg=35.0,
    )


def _animate_suppressor(root: Any, children: list[Any]) -> None:
    """V6: Always attached & locked solid onto the barrel from Frame 1 through TOTAL_FRAMES."""
    for obj in children:
        keyframe_visibility(obj, [(1, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    root.rotation_mode = "XYZ"
    root.location, root.rotation_euler = (C.SUPP_START_X, 0.0, 0.0), (0.0, 0.0, 0.0)


def build_hero_suppressor(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build & animate the 7-cone smoked-sapphire suppressor + cobalt X-ray sleeve under `Suppressor_Root`."""
    import bpy  # type: ignore[import-not-found]

    root = bpy.data.objects.new("Suppressor_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.025
    root.location, root.hide_render = (C.SUPP_START_X, 0.0, 0.0), True
    col.objects.link(root)

    if isinstance(local_roots, dict) and local_roots.get("suppressor") is not None:
        lr = local_roots["suppressor"]
        lr.parent, lr.location, lr.rotation_euler = root, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)

    collar, engraving = _build_rear_collar(col, root, mats), _build_collar_engraving(col, root, mats)
    tube_branding, baffles = _build_tube_branding(col, root, mats), _build_baffles(col, root, mats)
    endcap_parts, sleeve = _build_front_endcap(col, root, mats), _build_cobalt_sleeve(col, root, mats)
    children = [collar, engraving, tube_branding, *baffles, *endcap_parts, sleeve]
    _animate_suppressor(root, children)

    return {
        "root": root, "rear_collar": collar, "engraving": engraving, "tube_branding": tube_branding,
        "baffles": baffles, "front_endcap": endcap_parts[0], "spanner_holes": endcap_parts[1],
        "cobalt_sleeve": sleeve, "objects": children,
    }
