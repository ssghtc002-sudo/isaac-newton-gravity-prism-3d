"""hero_mudplug_rifle.py — Hero .308 Rifle, Steel Shooting Vise, 1-In Wet Mud Plug, Lanyard & Branding (S2-30, <= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import hero_mudplug_barrel as BARREL
import mudplug_contract as C
import mudplug_env as ENV
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
PIVOT_LOC = (C.VISE_POS[0], C.BORE_Y, C.BORE_Z)  # (-0.080, 0.000, 1.060)


def _force_xyz_and_strip(root: Any) -> list[Any]:
    root.rotation_mode, kept, stack = "XYZ", [], list(root.children)
    while stack:
        o = stack.pop(); stack.extend(list(o.children))
        if o.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"): bpy.data.objects.remove(o, do_unlink=True); continue
        o.rotation_mode = "XYZ"; kept.append(o)
    return kept


def _link_bm(col: Any, name: str, bm: Any, mat_list: list[Any], parent: Any = None, smooth: bool = True, loc: Any = None) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list: me.materials.append(m)  # Blender 5.3 rule: append materials BEFORE bm.to_mesh!
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me); obj.rotation_mode = "XYZ"
    if loc is not None: obj.location = Vector(loc)
    col.objects.link(obj)
    if parent is not None: obj.parent = parent
    return obj


def _build_steel_vise(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Import real `steel_shooting_vise.glb` flush on `VISE_BASE_ANCHOR`, jaws clamping lower M40 forend cleanly."""
    vise_root = cc0.import_3d_asset(ASSETS_DIR / "steel_shooting_vise.glb", root_name="Hero_Steel_Shooting_Vise", collection=col, ground_z0=False)
    children = _force_xyz_and_strip(vise_root)
    vise_root.parent = parent
    vise_root.location = Vector(ENV.VISE_BASE_ANCHOR) + Vector((0.0, 0.0, 0.001))
    vise_root.scale = (0.86, 0.86, 0.855)  # seats jaws firmly on lower M40 forend without blocking f=330 chamber cutaway!

    parts: dict[str, Any] = {}
    for o in children:
        if o.type != "MESH":
            continue
        low = o.name.lower()
        parts[o.name] = o
        o.location = Vector((o.location.x, o.location.y + 0.0953, o.location.z + 0.058))
        if "frame" in low:
            o.location.y += 0.022
            if o.data.materials:
                o.data.materials[0] = mats["vise_od_green"]
            else:
                o.data.materials.append(mats["vise_od_green"])
        elif "clamp" in low:
            base_y = o.location.y
            f_clk = C.EV["vise_lanyard_click"]
            for fi, dy in ((1, -0.052), (112, -0.052), (f_clk, -0.020), (C.TOTAL_FRAMES, -0.020)):
                o.location.y = base_y + dy
                o.keyframe_insert("location", index=1, frame=fi)
            SA.set_fcurve_interp(o, interp="BEZIER", data_paths=("location",))
        elif "bar" in low:
            o.location.z += 0.145
            o.location.y -= 0.022
            o.rotation_euler = Euler((0.0, math.radians(78.0), 0.0), "XYZ")
        elif "dial" in low:
            o.location.y -= 0.022
    return {"root": vise_root, "parts": parts}


def _build_m40_rifle_chassis(col: Any, mats: dict[str, Any], pivot_root: Any) -> dict[str, Any]:
    """Import real `m40_bolt_rifle.glb` with dark VDI-30 stock, uniform anodized scope, true-Z chamber cutaway & crisp engraving."""
    m40_root = cc0.import_3d_asset(ASSETS_DIR / "m40_bolt_rifle.glb", root_name="Hero_M40_Rifle_Root", collection=col, ground_z0=False)
    children = _force_xyz_and_strip(m40_root)
    m40_root.parent = pivot_root
    m40_root.location = Vector((-0.0737, 0.0, -0.024))
    mat_trio = [mats["tactical_stock_polymer"], mats["gunmetal_barrel"], mats["anodized_scope_metal"]]

    chassis_obj = cut_wall_obj = None
    for o in children:
        if o.type != "MESH":
            continue
        if "cartridge" in o.name.lower():
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        o.name, chassis_obj = "Hero_M40_Rifle_Chassis", o
        ox, oy, oz = float(o.location.x), float(o.location.y), float(o.location.z)
        bm, bm_wall = bmesh.new(), bmesh.new()
        bm.from_mesh(o.data)
        to_del, wall_faces = [], []
        for f in bm.faces:
            c = f.calc_center_median()
            xw = c.x + ox - 0.1537
            yw = c.y + oy
            zw = c.z + oz + C.BORE_Z - 0.024
            midx = 2 if zw > 1.090 else (1 if (zw > 1.050 and xw > -0.355) else 0)
            if (xw > -0.145 and zw > 1.042) or xw > -0.066:
                to_del.append(f)
            elif (-0.225 <= xw <= -0.066) and (yw < 0.002) and (1.030 < zw <= 1.090):
                wall_faces.append((f, midx)); to_del.append(f)
            else:
                f.material_index = midx
        vmap: dict[int, Any] = {}
        for f, midx in wall_faces:
            vs = [vmap.setdefault(v.index, bm_wall.verts.new(v.co)) for v in f.verts]
            try:
                nf = bm_wall.faces.new(vs); nf.material_index, nf.smooth = midx, f.smooth
            except ValueError:
                pass
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context="FACES")
        me_ch = bpy.data.meshes.new("Hero_M40_Rifle_Chassis_Mesh")
        for m in mat_trio: me_ch.materials.append(m)
        bm.to_mesh(me_ch); bm.free(); me_ch.update()
        old_me = o.data; o.data = me_ch
        if old_me and old_me.users == 0: bpy.data.meshes.remove(old_me)
        if len(bm_wall.faces) > 0:
            cut_wall_obj = _link_bm(col, "Hero_M40_Forend_CutawayWall", bm_wall, mat_trio, parent=m40_root, smooth=True)
            cut_wall_obj.location = Vector((ox, oy, oz))
            SA.keyframe_visibility(cut_wall_obj, ((1, C.EV["cutaway_open"] - 1), (1090, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
        else:
            bm_wall.free()

    bm_cap = bmesh.new()
    bmesh.ops.create_cube(bm_cap, size=1.0)
    bmesh.ops.scale(bm_cap, vec=Vector((0.016, 0.036, 0.036)), verts=bm_cap.verts)
    bmesh.ops.bevel(bm_cap, geom=list(bm_cap.edges), offset=0.0035, segments=2, affect="EDGES")
    _link_bm(col, "Hero_M40_Forend_Cap", bm_cap, [mats["tactical_stock_polymer"]], parent=pivot_root, smooth=True, loc=(-0.068 - PIVOT_LOC[0], 0.0, 1.018 - PIVOT_LOC[2]))

    fc = bpy.data.curves.new("Hero_Brand_Stencil_Curve", type="FONT")
    fc.body, fc.size, fc.extrude, fc.bevel_depth = C.BRAND_MARK, 0.0148, 0.00030, 0.00005
    fc.space_character, fc.space_word = 1.14, 1.55
    fc.align_x, fc.align_y = "CENTER", "CENTER"
    fc.materials.append(mats["brand_stencil_matte"])
    stencil = bpy.data.objects.new("Hero_Brand_Stencil", fc)
    stencil.rotation_mode = "XYZ"
    stencil.location = Vector((C.BRAND_LOCAL_OFFSET[0] - PIVOT_LOC[0], C.BRAND_LOCAL_OFFSET[1], C.BRAND_LOCAL_OFFSET[2] - PIVOT_LOC[2]))
    stencil.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    col.objects.link(stencil); stencil.parent = pivot_root
    # Hide exterior receiver stencil during Beat 2/3A/3B cutaway macro so ZERO clipped "MO" hangs off left edge (0330)!
    SA.keyframe_visibility(stencil, ((1, C.EV["cutaway_open"] - 1), (1090, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
    return {"m40_root": m40_root, "chassis": chassis_obj, "cut_wall": cut_wall_obj, "stencil": stencil}


def _build_mud_plug_and_trough(col: Any, mats: dict[str, Any], pivot_root: Any, env_root: Any) -> dict[str, Any]:
    """Build jagged wet mud plug inside bore, compact smooth-wet mud dome (0166), bore residue & organic wet mud collar (0054)."""
    bm_p, n_ax, n_rad = bmesh.new(), 24, 32
    x0, x1 = C.MUD_PLUG_X[0] - PIVOT_LOC[0], (C.MUD_PLUG_X[1] + 0.0032) - PIVOT_LOC[0]
    rings = []
    for i in range(n_ax + 1):
        u = i / float(n_ax)
        xi = C.lerp(x0, x1, u)
        r_base = 0.00392 if u < 0.84 else C.lerp(0.00392, 0.00412, (u - 0.84) / 0.16)
        ring = []
        for k in range(n_rad):
            ang = 2.0 * math.pi * k / float(n_rad)
            lump = 1.0 + 0.085 * math.sin(ang * 3.0 + u * 13.0) * math.cos(u * 8.0) + 0.04 * math.sin(ang * 7.0)
            r = min(0.00412, r_base * (lump if (u < 0.22 or u > 0.68) else (0.98 + 0.02 * math.sin(ang * 5.0))))
            x_jag = (0.0024 * math.sin(ang * 3.0 + 0.4) + 0.0012 * math.cos(ang * 5.0)) if i == 0 else ((0.0022 * math.sin(ang * 2.0 + 0.7) - 0.0010) if i == n_ax else 0.0)
            ring.append(bm_p.verts.new((xi + x_jag, r * math.sin(ang), r * math.cos(ang))))
        rings.append(ring)
    for i in range(n_ax):
        for k in range(n_rad):
            kn = (k + 1) % n_rad
            bm_p.faces.new([rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn]]).smooth = True
    c_rear, c_front = bm_p.verts.new((x0 + 0.0012, 0.0, 0.0)), bm_p.verts.new((x1 + 0.0010, 0.0, 0.0))
    for k in range(n_rad):
        kn = (k + 1) % n_rad
        bm_p.faces.new([c_rear, rings[0][kn], rings[0][k]]).smooth = True
        bm_p.faces.new([c_front, rings[-1][k], rings[-1][kn]]).smooth = True
    mud_plug = _link_bm(col, "Hero_Wet_Mud_Plug", bm_p, [mats["wet_mud_plug"]], parent=pivot_root, smooth=True)

    f_pack, f_pel = C.EV["mud_plug_pack"], C.EV["banana_peel_rupture"]
    for fi in sorted(set([1, 28, 38, f_pack, 132, f_pel - 1, f_pel + 4, C.TOTAL_FRAMES])):
        sc = max(0.01, C.smoothstep(28.0, float(f_pack), float(fi)))
        mud_plug.scale = (sc, sc, sc); mud_plug.location = Vector((0.0, 0.0, 0.0))
        mud_plug.keyframe_insert("scale", frame=fi); mud_plug.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(mud_plug, interp="BEZIER")
    SA.keyframe_visibility(mud_plug, ((30, f_pel + 3),), total_frames=C.TOTAL_FRAMES)

    # Compact, smooth-wet, tightly packed hemispherical brown mud plug dome (~11mm protrusion, ZERO pinecone pebbles!)
    bm_ms = bmesh.new()
    ret_d = bmesh.ops.create_icosphere(bm_ms, subdivisions=4, radius=1.0)
    mx_loc = C.MUZZLE_X - PIVOT_LOC[0]
    for v in ret_d["verts"]:
        px, py, pz = v.co.x, v.co.y, v.co.z
        micro = 1.0 + 0.045 * math.sin(px * 9.0 + pz * 11.0) * math.cos(py * 10.0) + 0.025 * math.cos(py * 19.0 - pz * 17.0)
        if px >= 0.0:
            v.co = Vector((mx_loc + px * 0.0115 * micro, py * 0.0106 * micro, pz * 0.0106 * micro))
        else:
            # Smoothly hugs muzzle crown rim 4.5mm back so dome seats seamlessly on steel lip
            taper = C.lerp(0.0106, 0.0108, min(1.0, -px))
            v.co = Vector((mx_loc + px * 0.0045, py * taper * micro, pz * taper * micro))
    muzzle_smear = _link_bm(col, "Hero_Muzzle_Mud_Crown_Smear", bm_ms, [mats["wet_mud_plug"]], parent=pivot_root, smooth=True)
    SA.keyframe_visibility(muzzle_smear, ((64, C.EV["cutaway_open"] - 1),), total_frames=C.TOTAL_FRAMES)

    # Smeared wet bore mud residue streaks inside cutaway bore right ahead of mud plug (`0565, 0775, 0960`)
    bm_br = bmesh.new()
    for si in range(7):
        ang = C.lerp(0.35, math.pi - 0.35, si / 6.0)
        xs = C.MUD_PLUG_X[0] - PIVOT_LOC[0] - 0.005 - 0.012 * ((si * 3) % 5) / 4.0
        ret_s = bmesh.ops.create_icosphere(bm_br, subdivisions=2, radius=0.0008)
        for v in ret_s["verts"]:
            v.co = Vector((v.co.x * 4.5 + xs, v.co.y * 0.45 + 0.00405 * math.sin(ang), v.co.z * 0.45 + 0.00405 * math.cos(ang)))
    bore_smear = _link_bm(col, "Hero_Bore_Mud_Smear", bm_br, [mats["wet_mud_plug"]], parent=pivot_root, smooth=True)
    SA.keyframe_visibility(bore_smear, ((C.EV["cutaway_open"], 1089),), total_frames=C.TOTAL_FRAMES)

    # Dark timber wet-mud trough (>=25mm clearance below dipped barrel)
    tx, ty, tz = ENV.MUD_TROUGH_ANCHOR
    bm_box = bmesh.new()
    for pos, dim in (((-0.155, 0.0, 0.010), (0.016, 0.240, 0.020)), ((0.145, 0.0, 0.022), (0.016, 0.240, 0.044)),
                     ((-0.005, -0.112, 0.011), (0.284, 0.016, 0.022)), ((-0.005, 0.112, 0.022), (0.284, 0.016, 0.044)),
                     ((-0.005, 0.0, 0.0025), (0.284, 0.208, 0.005))):
        bmesh.ops.create_cube(bm_box, size=1.0, matrix=Matrix.Translation(pos) @ Matrix.Diagonal((*dim, 1.0)))
    bmesh.ops.bevel(bm_box, geom=list(bm_box.edges), offset=0.0018, segments=2, affect="EDGES")
    trough_frame = _link_bm(col, "Hero_MudTrough_Frame", bm_box, [mats["bench_wood"]], parent=env_root, smooth=False, loc=(tx, ty, tz + 0.001))

    pitch_rad_54 = math.radians(-C.muzzle_dip_pitch_deg(54.0))
    mud_surf_z = tz + 0.036
    entry_x = PIVOT_LOC[0] + ((PIVOT_LOC[2] - mud_surf_z) / max(1e-5, math.sin(pitch_rad_54))) * math.cos(pitch_rad_54)
    entry_local_x = entry_x - tx

    bm_pool = bmesh.new()
    bmesh.ops.create_grid(bm_pool, x_segments=84, y_segments=68, size=1.0)
    for v in bm_pool.verts:
        px, py = -0.005 + v.co.x * 0.145, v.co.y * 0.106
        edge_taper = C.smoothstep(-0.150, -0.080, px) * C.smoothstep(-0.106, -0.050, py)
        d2 = (px - entry_local_x) ** 2 + py ** 2
        crater = -0.012 * math.exp(-d2 / 0.00085) + 0.0110 * math.exp(-((math.sqrt(d2) - 0.022) ** 2) / 0.00032)
        # Aperiodic rotated multi-octave organic soil relief (ZERO parallel wave stripes!)
        u1, v1 = px * 0.866 + py * 0.500, -px * 0.500 + py * 0.866
        u2, v2 = px * 0.643 - py * 0.766,  px * 0.766 + py * 0.643
        clods = (0.0032 * math.sin(u1 * 33.0 + 0.7) * math.cos(v1 * 27.0 - 0.4)
                 + 0.0020 * math.sin(u2 * 71.0 + v1 * 53.0) + 0.0012 * math.cos(px * 137.0 - py * 119.0))
        v.co = Vector((px, py, max(0.014, C.lerp(0.016, 0.035, edge_taper) + crater + clods * (0.45 + 0.55 * edge_taper))))
    ext = bmesh.ops.extrude_face_region(bm_pool, geom=list(bm_pool.faces))
    for g in ext["geom"]:
        if isinstance(g, bmesh.types.BMVert): g.co.z = 0.0055
    mud_pool = _link_bm(col, "Hero_MudTrough_Pool", bm_pool, [mats["splattered_range_mud"]], parent=env_root, smooth=True, loc=(tx, ty, tz + 0.001))

    # Smooth high-subdiv organically displaced wet mud plunge collar clinging cleanly to -18 deg barrel (ZERO starfish!)
    bm_col, n_a, n_r = bmesh.new(), 72, 18
    c_grid = []
    for i in range(n_a):
        a = 2.0 * math.pi * i / float(n_a)
        ca, sa = math.cos(a), math.sin(a)
        # Subtle organic displaced rim profile around elliptical plunge entry (blends seamlessly flush to pool!)
        org_r = 1.0 + 0.07 * math.sin(a * 3.0 + 0.5) + 0.045 * math.cos(a * 5.0 - 1.1) + 0.025 * math.sin(a * 9.0 + 0.4)
        org_h = 1.0 + 0.16 * math.sin(a * 2.0 - 0.3) + 0.10 * math.cos(a * 5.0 + 0.9) + 0.05 * math.sin(a * 8.0)
        row = []
        for j in range(n_r + 1):
            u = j / float(n_r)  # 0 = inner barrel wall lip, 1 = outer skirt flush into mud pool
            r_in, r_out = 0.0112 * org_r, 0.0315 * org_r
            rad = C.lerp(r_in, r_out, u)
            # Smooth raised wet mud meniscus peaking near barrel (u=0.22), tapering flush to -2mm into mud at u=1.0
            lip_z = 0.0095 * math.sin(math.pi * (u ** 0.65)) * org_h * (1.0 - 0.65 * (u ** 2.2)) - 0.0025 * (u ** 2.0)
            lip_z += 0.0008 * math.sin(a * 11.0 + u * 14.0) * math.sin(math.pi * u)
            row.append(bm_col.verts.new((rad * ca * 1.24, rad * sa, lip_z)))
        c_grid.append(row)
    for i in range(n_a):
        in_ = (i + 1) % n_a
        for j in range(n_r):
            bm_col.faces.new([c_grid[i][j], c_grid[in_][j], c_grid[in_][j + 1], c_grid[i][j + 1]]).smooth = True
    collar = _link_bm(col, "Hero_MudTrough_PlungeCollar", bm_col, [mats["wet_mud_plug"]], parent=env_root, smooth=True, loc=(entry_x, ty, mud_surf_z - 0.0015))
    for fi, sc in ((1, 0.05), (22, 0.15), (42, 1.04), (68, 1.00), (112, 0.55)):
        collar.scale = (sc, sc, sc); collar.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(collar, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(collar, ((1, 1326),), total_frames=C.TOTAL_FRAMES)
    return {"mud_plug": mud_plug, "muzzle_smear": muzzle_smear, "bore_smear": bore_smear, "trough_frame": trough_frame, "mud_pool": mud_pool, "plunge_collar": collar}


def _build_remote_lanyard_and_bench_rounds(col: Any, mats: dict[str, Any], env_root: Any) -> dict[str, Any]:
    """ONE continuous taut braided paracord: M40 trigger -> outer brass pulley fairlead -> two-handed T-handle."""
    curve = bpy.data.curves.new("Hero_Remote_Lanyard_Curve", type="CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", 0.0032, 5
    sp = curve.splines.new("POLY")
    pts = (
        (C.TRIGGER_POS[0], C.TRIGGER_POS[1], C.TRIGGER_POS[2]),
        (-0.720, -0.075, 1.030),
        (-1.280, -0.210, 1.044),
        (-1.8574, -0.3418, 1.056),  # Incoming tangent onto outer grooved brass pulley wheel
        (-1.8753, -0.3420, 1.056),  # Outer pulley groove apex (6.6cm outside steel upright, ZERO clipping!)
        (-1.8862, -0.3278, 1.056),  # Outgoing tangent clear behind shield toward operator
        (-2.040,  -0.140,  1.072),  # Open-air span behind shield (updated dynamically to T-handle!)
        (-2.220,   0.030,  1.088),  # T-handle center stem gripped by both hands (updated dynamically!)
    )
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p[0], p[1], p[2], 1.0)
    curve.materials.append(mats["tactical_paracord"])
    lanyard = bpy.data.objects.new("Hero_Remote_Lanyard", curve)
    lanyard.rotation_mode, lanyard.parent = "XYZ", env_root
    col.objects.link(lanyard)
    SA.keyframe_visibility(lanyard, ((112, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    rounds: list[Any] = []
    for idx, (rx, ry, rz_deg) in enumerate(((-0.44, 0.14, 16.0), (-0.41, 0.16, -24.0), (-0.38, 0.15, 62.0)), start=1):
        r_root = cc0.import_3d_asset(ASSETS_DIR / "cartridge_308_cad.glb", root_name=f"Hero_Bench308_{idx:02d}", collection=col, ground_z0=True)
        for ch in _force_xyz_and_strip(r_root):
            if ch.type == "MESH" and ch.data is not None:
                if ch.data.materials: ch.data.materials[0] = mats["brass_cartridge_308"]
                else: ch.data.materials.append(mats["brass_cartridge_308"])
        r_root.location, r_root.rotation_euler, r_root.parent = Vector((rx, ry, C.BENCH_TOP_Z + 0.001)), Euler((0.0, 0.0, math.radians(rz_deg)), "XYZ"), env_root
        rounds.append(r_root)
    return {"lanyard": lanyard, "pulley_stand": None, "bench_rounds": rounds}


def _animate_rifle_pivot(pivot_root: Any) -> None:
    """Animate Beat 1A mud-dip pitch (-18 deg down into mud trough -> level 0 deg clamped in vise) + firing recoil."""
    f_fire, f_pel = float(C.EV["powder_blast_60k"]), float(C.EV["banana_peel_rupture"])
    kf = sorted(set(list(range(1, 138, 3)) + [int(f_fire) - 1, int(f_fire) + 2, int(f_fire) + 12, int(f_pel) - 1, int(f_pel) + 4, int(f_pel) + 20, C.TOTAL_FRAMES]))
    for fi in kf:
        pitch_deg = C.muzzle_dip_pitch_deg(float(fi))
        kick_f = math.exp(-max(0.0, fi - f_fire) * 0.25) * math.sin(max(0.0, fi - f_fire) * 0.85) if fi >= f_fire else 0.0
        kick_p = math.exp(-max(0.0, fi - f_pel) * 0.14) * math.sin(max(0.0, fi - f_pel) * 0.65) if fi >= f_pel else 0.0
        pivot_root.location = Vector((PIVOT_LOC[0] - 0.0035 * max(0.0, kick_f) - 0.0060 * kick_p, PIVOT_LOC[1], PIVOT_LOC[2]))
        pivot_root.rotation_euler = Euler((0.0, math.radians(-pitch_deg - 0.45 * kick_p), 0.0), "XYZ")
        pivot_root.keyframe_insert("location", frame=fi); pivot_root.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(pivot_root, interp="BEZIER")


def build_hero_rifle_assembly(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble full hero .308 proving rifle, steel shooting vise, CNC cutaway, banana-peel muzzle & wet mud plug."""
    pivot_root, env_root = local_roots["rifle"], local_roots["env"]
    vise, m40 = _build_steel_vise(col, mats, env_root), _build_m40_rifle_chassis(col, mats, pivot_root)
    barrel = BARREL.build_barrel_and_ballistics(col, mats, pivot_root)
    mud = _build_mud_plug_and_trough(col, mats, pivot_root, env_root)
    extras = _build_remote_lanyard_and_bench_rounds(col, mats, env_root)
    _animate_rifle_pivot(pivot_root)
    print("[Hero_MudPlug_Rifle] M40 rifle + steel vise + CNC rifled barrel + 4 banana-peel petals + 1-in wet mud plug ready", flush=True)
    return {"pivot": pivot_root, "vise": vise, "m40": m40, "barrel": barrel, "mud": mud, "extras": extras}
