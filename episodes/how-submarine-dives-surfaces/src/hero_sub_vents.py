"""hero_sub_vents.py — Machined Metallic Top Vent Valves, Recessed Deck Vent Grates & Escaping Air Wisps (<= 200 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import hero_sub_breach as BR
import sub_contract as C

VENT_POS_XS: tuple[float, ...] = (-13.5, -9.2, -5.0, -0.8, 3.4, 7.6)


def _link_mesh(name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    obj.parent = parent
    return obj


def _deck_surface_z(hull_bvh: Any, vx: float, vy: float = -2.35) -> float:
    """Raycast downward onto the real submarine dorsal hull casing to seat recessed deck vent ports flush."""
    if hull_bvh is not None:
        hit, _, _, _ = hull_bvh.ray_cast(Vector((vx, vy, 8.5)), Vector((0.0, 0.0, -1.0)), 6.0)
        if hit is not None and 4.4 <= float(hit.z) <= 5.85:
            return float(hit.z)
    return 5.18


def _set_faces_mat(geom: dict[str, Any], mat_idx: int) -> None:
    for v in geom.get("verts", ()):
        for lf in v.link_faces:
            lf.material_index = mat_idx


def build_machined_top_vents(
    hull_bvh: Any, mats: dict[str, Any], col: Any, bay_root: Any, sub_root: Any,
) -> dict[str, Any]:
    """Build anodized steel/brass top vent valves with hex bolts, recessed deck grates & subtle air-mist wisps."""
    m_metal = mats.get("vent_valve_metal", mats["ballast_ribs_welded"])
    m_brass = mats["air_flask_brass"]
    m_chrome = mats["hydraulic_chrome"]
    m_rim = mats.get("hl_vent_rim", mats["hl_rim_amber"])
    m_steel = mats["ballast_tank_steel"]
    m_grate = mats.get("deck_vent_grate", mats["ballast_tank_steel"])
    m_cav = mats.get("deck_vent_cavity", mats["hull_anechoic"])
    m_wisp = mats.get("vent_air_wisp", mats["air_bubble_foam"])

    # 1. Machined cylindrical vent throats + flanged collar rings + 8 hex flange bolts each
    bm_th = bmesh.new()
    for vx in VENT_POS_XS:
        _set_faces_mat(
            bmesh.ops.create_cone(
                bm_th, cap_ends=False, segments=32, radius1=0.66, radius2=0.62, depth=0.54,
                matrix=Matrix.Translation((vx, -2.45, 4.18)),
            ),
            0,
        )
        # Flanged machined mounting collar ring around throat base/top
        _set_faces_mat(
            bmesh.ops.create_cone(
                bm_th, cap_ends=True, segments=32, radius1=0.84, radius2=0.82, depth=0.10,
                matrix=Matrix.Translation((vx, -2.45, 4.38)),
            ),
            1,
        )
        # Inner dark throat bore recession
        _set_faces_mat(
            bmesh.ops.create_cone(
                bm_th, cap_ends=True, segments=24, radius1=0.54, radius2=0.54, depth=0.06,
                matrix=Matrix.Translation((vx, -2.45, 4.34)),
            ),
            2,
        )
        for kb in range(8):
            ang = 2.0 * math.pi * (kb / 8.0) + 0.39
            bx, by = vx + 0.74 * math.cos(ang), -2.45 + 0.74 * math.sin(ang)
            _set_faces_mat(
                bmesh.ops.create_cone(
                    bm_th, cap_ends=True, segments=6, radius1=0.048, radius2=0.044, depth=0.09,
                    matrix=Matrix.Translation((bx, by, 4.33)),
                ),
                1,
            )
    throats = _link_mesh("Sub_TopVent_Throats", bm_th, [m_steel, m_metal, m_cav], col, bay_root)

    # 2. Machined metallic anodized steel/brass hinged valve lids + corner hex bolts + subtle rim-only Fresnel collar
    vent_lids: list[Any] = []
    vent_lid_hls: list[Any] = []
    for i, vx in enumerate(VENT_POS_XS):
        bm_l = bmesh.new()
        # Perimeter machined beveled valve frame (anodized steel/brass PBR)
        for mx in (
            Matrix.Translation((0.0, -0.08, 0.0)) @ Matrix.Diagonal((1.48, 0.16, 0.15, 1.0)),
            Matrix.Translation((0.0, -1.24, 0.0)) @ Matrix.Diagonal((1.48, 0.16, 0.15, 1.0)),
            Matrix.Translation((-0.66, -0.66, 0.0)) @ Matrix.Diagonal((0.16, 1.16, 0.15, 1.0)),
            Matrix.Translation((0.66, -0.66, 0.0)) @ Matrix.Diagonal((0.16, 1.16, 0.15, 1.0)),
            # Cross-reinforcing machined valve ribs
            Matrix.Translation((0.0, -0.66, 0.03)) @ Matrix.Diagonal((1.24, 0.10, 0.10, 1.0)),
            Matrix.Translation((0.0, -0.66, 0.03)) @ Matrix.Diagonal((0.10, 1.08, 0.10, 1.0)),
        ):
            _set_faces_mat(bmesh.ops.create_cube(bm_l, size=1.0, matrix=mx), 0)
        # Angled steel louver blades inside valve frame
        for ly in (-0.30, -0.54, -0.78, -1.02):
            _set_faces_mat(
                bmesh.ops.create_cube(
                    bm_l, size=1.0,
                    matrix=Matrix.Translation((0.0, ly, -0.01)) @ Matrix.Rotation(math.radians(22.0), 4, "X") @ Matrix.Diagonal((1.16, 0.17, 0.045, 1.0)),
                ),
                1,
            )
        # Machined brass seal plate underside + 4 corner hex bolts + hinge knuckles
        _set_faces_mat(
            bmesh.ops.create_cube(
                bm_l, size=1.0,
                matrix=Matrix.Translation((0.0, -0.66, -0.06)) @ Matrix.Diagonal((1.24, 1.10, 0.035, 1.0)),
            ),
            2,
        )
        for bx_o in (-0.64, 0.64):
            for by_o in (-0.10, -1.22):
                _set_faces_mat(
                    bmesh.ops.create_cone(
                        bm_l, cap_ends=True, segments=6, radius1=0.052, radius2=0.048, depth=0.08,
                        matrix=Matrix.Translation((bx_o, by_o, -0.09)),
                    ),
                    3,
                )
        # Chrome hydraulic actuator rods
        for px in (-0.52, 0.52):
            pm = Matrix.Translation((px, -0.18, -0.22)) @ Matrix.Rotation(math.radians(-26.0), 4, "X")
            _set_faces_mat(bmesh.ops.create_cone(bm_l, cap_ends=True, segments=14, radius1=0.048, radius2=0.048, depth=0.46, matrix=pm), 3)
        lid = _link_mesh(f"Sub_TopVent_Lid_{i}", bm_l, [m_metal, m_steel, m_brass, m_chrome], col, bay_root, smooth=False)
        bev = lid.modifiers.new("Lid_Bevel", "BEVEL")
        bev.width, bev.segments = 0.016, 2
        lid.location = Vector((vx, -1.78, 4.48))
        vent_lids.append(lid)

        # Razor-thin Fresnel collar rim highlight ONLY around outer lid perimeter (ZERO opaque yellow cover slab!)
        bm_hl = bmesh.new()
        for mx in (
            Matrix.Translation((0.0, -0.02, -0.04)) @ Matrix.Diagonal((1.54, 0.045, 0.055, 1.0)),
            Matrix.Translation((0.0, -1.30, -0.04)) @ Matrix.Diagonal((1.54, 0.045, 0.055, 1.0)),
            Matrix.Translation((-0.74, -0.66, -0.04)) @ Matrix.Diagonal((0.045, 1.32, 0.055, 1.0)),
            Matrix.Translation((0.74, -0.66, -0.04)) @ Matrix.Diagonal((0.045, 1.32, 0.055, 1.0)),
        ):
            bmesh.ops.create_cube(bm_hl, size=1.0, matrix=mx)
        lid_hl = _link_mesh(f"VFX_HL_VentLid_{i}", bm_hl, [m_rim], col, lid, smooth=False)
        lid_hl.visible_shadow = lid_hl.visible_glossy = False
        vent_lid_hls.append(lid_hl)

    # 3. Recessed dark slotted deck vent grates/ports flush on top hull casing directly over each valve
    bm_dp = bmesh.new()
    deck_zs: list[float] = []
    for vx in VENT_POS_XS:
        zd = _deck_surface_z(hull_bvh, vx, -2.35)
        deck_zs.append(zd)
        # Beveled dark-steel perimeter bezel frame sitting flush on dorsal casing
        for mx in (
            Matrix.Translation((vx, -1.76, zd + 0.02)) @ Matrix.Diagonal((1.84, 0.14, 0.09, 1.0)),
            Matrix.Translation((vx, -2.94, zd + 0.02)) @ Matrix.Diagonal((1.84, 0.14, 0.09, 1.0)),
            Matrix.Translation((vx - 0.85, -2.35, zd + 0.02)) @ Matrix.Diagonal((0.14, 1.24, 0.09, 1.0)),
            Matrix.Translation((vx + 0.85, -2.35, zd + 0.02)) @ Matrix.Diagonal((0.14, 1.24, 0.09, 1.0)),
        ):
            _set_faces_mat(bmesh.ops.create_cube(bm_dp, size=1.0, matrix=mx), 0)
        # Pitch-black recessed vent throat cavity inside the bezel so grates read with deep physical depth
        _set_faces_mat(
            bmesh.ops.create_cube(
                bm_dp, size=1.0,
                matrix=Matrix.Translation((vx, -2.35, zd - 0.015)) @ Matrix.Diagonal((1.58, 1.06, 0.04, 1.0)),
            ),
            1,
        )
        # 7 crisp slotted grate bars across the recessed dark opening
        for k_bar in range(7):
            bx = vx + C.lerp(-0.66, 0.66, k_bar / 6.0)
            _set_faces_mat(
                bmesh.ops.create_cube(
                    bm_dp, size=1.0,
                    matrix=Matrix.Translation((bx, -2.35, zd + 0.032)) @ Matrix.Rotation(math.radians(18.0), 4, "Y") @ Matrix.Diagonal((0.065, 1.04, 0.055, 1.0)),
                ),
                0,
            )
    deck_ports = _link_mesh("Sub_TopDeck_VentPorts", bm_dp, [m_grate, m_cav], col, sub_root, smooth=False)
    bev_dp = deck_ports.modifiers.new("DeckPort_Bevel", "BEVEL")
    bev_dp.width, bev_dp.segments = 0.012, 2

    # 4. Subtle translucent escaping air-mist wisps emerging right out of the slotted deck vent ports (f=488..625)
    bm_wp = bmesh.new()
    uv_wp = bm_wp.loops.layers.uv.new("UVMap")
    for idx, (vx, zd) in enumerate(zip(VENT_POS_XS, deck_zs)):
        for kr in range(3):
            ang0 = idx * 1.7 + kr * 2.094
            h_w = 1.65 + 0.35 * ((idx + kr) % 3)
            rows: list[tuple[Any, Any]] = []
            for ir in range(13):
                v = ir / 12.0
                z = zd + 0.03 + h_w * v
                rad = C.lerp(0.18, 0.48, v ** 0.75)
                ang = ang0 + 1.4 * v * (1.0 if kr % 2 == 0 else -1.0)
                cx = vx + rad * math.cos(ang) - 0.14 * (v ** 1.2)
                cy = -2.35 + rad * 0.72 * math.sin(ang)
                hw = C.lerp(0.16, 0.36, v ** 0.65)
                tx, ty = -math.sin(ang) * hw, math.cos(ang) * hw
                rows.append((bm_wp.verts.new(Vector((cx - tx, cy - ty, z))), bm_wp.verts.new(Vector((cx + tx, cy + ty, z)))))
            for ir in range(12):
                v0, v1 = ir / 12.0, (ir + 1) / 12.0
                f = bm_wp.faces.new((rows[ir][0], rows[ir][1], rows[ir + 1][1], rows[ir + 1][0]))
                for loop, uv in zip(f.loops, ((0.15, v0), (0.85, v0), (0.85, v1), (0.15, v1))):
                    loop[uv_wp].uv = uv
    air_wisps = BR.make_vfx_obj("VFX_VentAirWisps", bm_wp, m_wisp, col, sub_root)
    air_wisps.visible_glossy = air_wisps.visible_transmission = False

    return {
        "throats": throats,
        "vent_lids": vent_lids,
        "vent_lid_hls": vent_lid_hls,
        "deck_ports": deck_ports,
        "air_wisps": air_wisps,
    }


def add_sleek_3d_arrow(
    bm: Any, uv_l: Any, base: tuple[float, float, float], length: float = 2.45,
    r_base: float = 0.032, r_neck: float = 0.088, r_cone: float = 0.245, cone_len: float = 0.62,
    curve_x: float = 0.14, segs: int = 20, rings: int = 16, mat_idx: int = 0,
) -> None:
    """Unified smooth-tapered 3D curved shaft seamlessly joined into a sleek 3D cone arrowhead (ZERO forked prongs!)."""
    p0 = Vector(base)
    shaft_len = max(0.4, length - cone_len)
    stations: list[tuple[float, float, float]] = [
        (shaft_len * (i / float(rings)), C.lerp(r_base, r_neck, (i / float(rings)) ** 0.72), 0.72 * (i / float(rings)))
        for i in range(rings + 1)
    ]
    for dz_f, r_f, vf in ((0.02, 0.56, 0.74), (0.06, 1.00, 0.77), (0.14, 0.96, 0.80), (0.42, 0.62, 0.87), (0.72, 0.28, 0.94), (0.94, 0.055, 0.985), (1.00, 0.008, 1.00)):
        stations.append((shaft_len + cone_len * dz_f, r_cone * r_f, vf))
    grid: list[list[Any]] = []
    for z, rad, _ in stations:
        u_z = C.clamp(z / max(1e-4, length), 0.0, 1.0)
        cx = p0.x + curve_x * math.sin(math.pi * 0.88 * u_z) - 0.10 * u_z
        row = [bm.verts.new(Vector((cx + rad * math.cos(2.0 * math.pi * s / segs), p0.y + rad * 0.88 * math.sin(2.0 * math.pi * s / segs), p0.z + z))) for s in range(segs)]
        grid.append(row)
    for ir in range(len(stations) - 1):
        v0, v1 = stations[ir][2], stations[ir + 1][2]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((grid[ir][s], grid[ir][sn], grid[ir + 1][sn], grid[ir + 1][s]))
            f.material_index = mat_idx
            for loop, uv in zip(f.loops, ((0.50, v0), (0.50, v0), (0.50, v1), (0.50, v1))):
                loop[uv_l].uv = uv
