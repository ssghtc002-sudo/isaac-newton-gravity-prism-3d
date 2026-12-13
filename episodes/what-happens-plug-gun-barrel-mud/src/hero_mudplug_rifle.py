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
    root.rotation_mode = "XYZ"
    kept: list[Any] = []
    stack = list(root.children)
    while stack:
        o = stack.pop()
        stack.extend(list(o.children))
        if o.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        o.rotation_mode = "XYZ"
        kept.append(o)
    return kept


def _link_bm(col: Any, name: str, bm: Any, mat_list: list[Any], parent: Any = None, smooth: bool = True, loc: Any = None) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        me.materials.append(m)  # Blender 5.3 rule: append materials BEFORE bm.to_mesh!
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.rotation_mode = "XYZ"
    if loc is not None:
        obj.location = Vector(loc)
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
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
    """Import real `m40_bolt_rifle.glb` with dark tactical VDI-30 polymer stock, sealable chamber cutaway & crisp stencil."""
    m40_root = cc0.import_3d_asset(ASSETS_DIR / "m40_bolt_rifle.glb", root_name="Hero_M40_Rifle_Root", collection=col, ground_z0=False)
    children = _force_xyz_and_strip(m40_root)
    m40_root.parent = pivot_root
    m40_root.location = Vector((-0.0737, 0.0, -0.024))

    chassis_obj = cut_wall_obj = None
    for o in children:
        if o.type != "MESH":
            continue
        if "cartridge" in o.name.lower():
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        o.name, chassis_obj = "Hero_M40_Rifle_Chassis", o
        bm, bm_wall = bmesh.new(), bmesh.new()
        bm.from_mesh(o.data)
        to_del, wall_faces = [], []
        for f in bm.faces:
            c = f.calc_center_median()
            xw, zw = c.x - 0.1537, c.z + C.BORE_Z - 0.024
            if (xw > -0.142 and zw > 1.044) or xw > -0.066:
                to_del.append(f)
            elif (-0.160 <= xw <= -0.066) and (c.y < -0.001) and (zw > 1.028):
                wall_faces.append(f); to_del.append(f)
            else:
                f.material_index = 1 if (zw > 1.044 and xw > -0.275) else 0
        vmap: dict[int, Any] = {}
        for f in wall_faces:
            vs = [vmap.setdefault(v.index, bm_wall.verts.new(v.co)) for v in f.verts]
            try:
                nf = bm_wall.faces.new(vs)
                nf.material_index = 1 if (f.calc_center_median().z + C.BORE_Z - 0.024) > 1.044 else 0
                nf.smooth = f.smooth
            except ValueError:
                pass
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context="FACES")
        # Blender 5.3 safe: append materials to fresh mesh BEFORE bm.to_mesh!
        me_ch = bpy.data.meshes.new("Hero_M40_Rifle_Chassis_Mesh")
        me_ch.materials.append(mats["tactical_stock_polymer"]); me_ch.materials.append(mats["gunmetal_barrel"])
        bm.to_mesh(me_ch); bm.free(); me_ch.update()
        old_me = o.data; o.data = me_ch
        if old_me and old_me.users == 0: bpy.data.meshes.remove(old_me)
        if len(bm_wall.faces) > 0:
            cut_wall_obj = _link_bm(col, "Hero_M40_Forend_CutawayWall", bm_wall, [mats["tactical_stock_polymer"], mats["gunmetal_barrel"]], parent=m40_root, smooth=True)
            SA.keyframe_visibility(cut_wall_obj, ((1, C.EV["cutaway_open"] - 1), (C.EV["cutaway_close"], C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
        else:
            bm_wall.free()

    # Beveled tactical forend end-cap cleanly finishing stock nose inside vise jaws (zero guillotine chop!)
    bm_cap = bmesh.new()
    bmesh.ops.create_cube(bm_cap, size=1.0)
    bmesh.ops.scale(bm_cap, vec=Vector((0.016, 0.036, 0.040)), verts=bm_cap.verts)
    bmesh.ops.bevel(bm_cap, geom=list(bm_cap.edges), offset=0.0035, segments=2, affect="EDGES")
    _link_bm(col, "Hero_M40_Forend_Cap", bm_cap, [mats["tactical_stock_polymer"]], parent=pivot_root, smooth=True, loc=(-0.068 - PIVOT_LOC[0], 0.0, 1.020 - PIVOT_LOC[2]))

    fc = bpy.data.curves.new("Hero_Brand_Stencil_Curve", type="FONT")
    fc.body, fc.size, fc.extrude, fc.bevel_depth = C.BRAND_MARK, 0.0094, 0.00025, 0.00005
    fc.align_x, fc.align_y = "CENTER", "CENTER"
    fc.materials.append(mats["brand_stencil_matte"])
    stencil = bpy.data.objects.new("Hero_Brand_Stencil", fc)
    stencil.rotation_mode = "XYZ"
    stencil.location = Vector((C.BRAND_LOCAL_OFFSET[0] - PIVOT_LOC[0], C.BRAND_LOCAL_OFFSET[1], C.BRAND_LOCAL_OFFSET[2] - PIVOT_LOC[2]))
    stencil.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    col.objects.link(stencil); stencil.parent = pivot_root
    return {"m40_root": m40_root, "chassis": chassis_obj, "cut_wall": cut_wall_obj, "stencil": stencil}


def _build_mud_plug_and_trough(col: Any, mats: dict[str, Any], pivot_root: Any, env_root: Any) -> dict[str, Any]:
    """Build ONE organic dark wet displaced mud plug packed INSIDE bore + low-rail benchtop mud trough (ZERO clip!)."""
    bm_p = bmesh.new()
    n_ax, n_rad = 22, 32
    x0, x1 = C.MUD_PLUG_X[0] - PIVOT_LOC[0], (C.MUD_PLUG_X[1] + 0.0018) - PIVOT_LOC[0]
    rings = []
    for i in range(n_ax + 1):
        u = i / float(n_ax)
        xi = C.lerp(x0, x1, u)
        r_base = 0.00388 if u < 0.86 else C.lerp(0.00388, 0.00408, (u - 0.86) / 0.14)
        ring = []
        for k in range(n_rad):
            ang = 2.0 * math.pi * k / float(n_rad)
            lump = 1.0 + 0.052 * math.sin(ang * 3.0 + u * 11.0) * math.cos(u * 7.0)
            r = min(0.00410, r_base * (lump if u > 0.72 else 1.0))
            x_bump = (0.0014 * math.sin(ang * 2.0 + 0.5) - 0.0012) if i == n_ax else 0.0
            ring.append(bm_p.verts.new((xi + x_bump, r * math.sin(ang), r * math.cos(ang))))
        rings.append(ring)
    for i in range(n_ax):
        for k in range(n_rad):
            kn = (k + 1) % n_rad
            bm_p.faces.new([rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn]]).smooth = True
    c_rear, c_front = bm_p.verts.new((x0, 0.0, 0.0)), bm_p.verts.new((x1 - 0.0018, 0.0, 0.0))
    for k in range(n_rad):
        kn = (k + 1) % n_rad
        bm_p.faces.new([c_rear, rings[0][kn], rings[0][k]]).smooth = True
        bm_p.faces.new([c_front, rings[-1][k], rings[-1][kn]]).smooth = True
    mud_plug = _link_bm(col, "Hero_Wet_Mud_Plug", bm_p, [mats["wet_mud_plug"]], parent=pivot_root, smooth=True)

    f_pack, f_pel = C.EV["mud_plug_pack"], C.EV["banana_peel_rupture"]
    for fi in sorted(set([1, 28, 38, f_pack, 132, f_pel - 2, f_pel, f_pel + 18, f_pel + 40, f_pel + 64, C.TOTAL_FRAMES])):
        pack_u = C.smoothstep(28.0, float(f_pack), float(fi))
        ej = C.ballistic_state(float(fi))["mud_eject"]
        sc = max(0.01, pack_u * (1.0 - 0.55 * ej))
        mud_plug.scale = (sc, sc, sc)
        mud_plug.location = Vector((0.26 * ej, -0.018 * ej, 0.014 * ej - 0.04 * (ej ** 2)))
        mud_plug.keyframe_insert("scale", frame=fi); mud_plug.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(mud_plug, interp="BEZIER")
    SA.keyframe_visibility(mud_plug, ((30, f_pel + 48),), total_frames=C.TOTAL_FRAMES)

    # Dark timber wet-mud trough: widened -X rail & lowered front/-X rims give >=25mm clearance below dipped barrel!
    tx, ty, tz = ENV.MUD_TROUGH_ANCHOR
    bm_box = bmesh.new()
    rails = (
        ((-0.155, 0.0, 0.010), (0.016, 0.240, 0.020)),      # low -X rail @ xw=0.270 (36mm clear below dipped barrel!)
        (( 0.145, 0.0, 0.022), (0.016, 0.240, 0.044)),      # +X backstop rail
        (( -0.005, -0.112, 0.011), (0.284, 0.016, 0.022)),  # low -Y front rail for unobstructed Beat 1A view
        (( -0.005,  0.112, 0.022), (0.284, 0.016, 0.044)),  # +Y rear rail
        (( -0.005,  0.0,   0.0025), (0.284, 0.208, 0.005)), # 5mm floor -> 10.7mm mud cushion under dipped muzzle!
    )
    for pos, dim in rails:
        bmesh.ops.create_cube(bm_box, size=1.0, matrix=Matrix.Translation(pos) @ Matrix.Diagonal((*dim, 1.0)))
    bmesh.ops.bevel(bm_box, geom=list(bm_box.edges), offset=0.0018, segments=2, affect="EDGES")
    trough_frame = _link_bm(col, "Hero_MudTrough_Frame", bm_box, [mats["bench_wood"]], parent=env_root, smooth=False, loc=(tx, ty, tz + 0.001))

    # Exact world X where the dipped barrel pierces the raised lumpy dark mud surface (z = tz + 0.036) at f=54
    pitch_rad_54 = math.radians(-C.muzzle_dip_pitch_deg(54.0))
    mud_surf_z = tz + 0.036
    dx_entry = (PIVOT_LOC[2] - mud_surf_z) / max(1e-5, math.sin(pitch_rad_54))
    entry_x = PIVOT_LOC[0] + dx_entry * math.cos(pitch_rad_54)
    entry_local_x = entry_x - tx

    bm_pool = bmesh.new()
    bmesh.ops.create_grid(bm_pool, x_segments=36, y_segments=32, size=1.0)
    for v in bm_pool.verts:
        px, py = -0.005 + v.co.x * 0.145, v.co.y * 0.106
        edge_taper = C.smoothstep(-0.150, -0.080, px) * C.smoothstep(-0.106, -0.050, py)
        d2 = (px - entry_local_x) ** 2 + py ** 2
        crater = -0.010 * math.exp(-d2 / 0.0010) + 0.008 * math.exp(-((math.sqrt(d2) - 0.026) ** 2) / 0.00045)
        clods = 0.0044 * math.sin(px * 44.0 + 0.5) * math.cos(py * 38.0) + 0.0025 * math.sin(px * 92.0 - py * 78.0)
        base_h = C.lerp(0.016, 0.035, edge_taper)
        v.co = Vector((px, py, max(0.014, base_h + crater + clods * (0.4 + 0.6 * edge_taper))))
    ext = bmesh.ops.extrude_face_region(bm_pool, geom=list(bm_pool.faces))
    for g in ext["geom"]:
        if isinstance(g, bmesh.types.BMVert):
            g.co.z = 0.0055
    mud_pool = _link_bm(col, "Hero_MudTrough_Pool", bm_pool, [mats["wet_mud_plug"]], parent=env_root, smooth=True, loc=(tx, ty, tz + 0.001))

    # Seamless dark wet displaced mud splash collar (same chocolate-brown earth shader, ZERO silver mirror!)
    bm_col = bmesh.new()
    for i in range(28):
        a = 2.0 * math.pi * i / 28.0
        for j in range(10):
            b = 2.0 * math.pi * j / 10.0
            rm = 0.0125 + 0.0032 * math.sin(a * 5.0 + 0.8) + 0.0016 * math.cos(a * 9.0)
            rr = rm + 0.0056 * math.cos(b)
            bm_col.verts.new((rr * math.cos(a), rr * math.sin(a), 0.0052 * math.sin(b)))
    bm_col.verts.ensure_lookup_table()
    for i in range(28):
        in_ = (i + 1) % 28
        for j in range(10):
            jn = (j + 1) % 10
            bm_col.faces.new([bm_col.verts[i * 10 + j], bm_col.verts[in_ * 10 + j], bm_col.verts[in_ * 10 + jn], bm_col.verts[i * 10 + jn]]).smooth = True
    collar = _link_bm(col, "Hero_MudTrough_PlungeCollar", bm_col, [mats["wet_mud_plug"]], parent=env_root, smooth=True, loc=(entry_x, ty, mud_surf_z - 0.001))
    for fi, sc in ((1, 0.05), (22, 0.15), (42, 1.05), (68, 1.00), (112, 0.50)):
        collar.scale = (sc, sc, sc)
        collar.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(collar, interp="BEZIER", data_paths=("scale",))
    return {"mud_plug": mud_plug, "trough_frame": trough_frame, "mud_pool": mud_pool, "plunge_collar": collar}


def _build_remote_lanyard_and_bench_rounds(col: Any, mats: dict[str, Any], env_root: Any) -> dict[str, Any]:
    """Thin dark braided paracord lanyard anchored directly onto M40 trigger blade + 3 bench `.308` CAD cartridges."""
    curve = bpy.data.curves.new("Hero_Remote_Lanyard_Curve", type="CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", 0.0014, 5
    sp = curve.splines.new("NURBS")
    # Anchors directly onto trigger blade inside guard -> natural slack loop -> routes strictly outside (-Y) blast shield
    pts = (
        (C.TRIGGER_POS[0], C.TRIGGER_POS[1], C.TRIGGER_POS[2]),
        (C.TRIGGER_POS[0] - 0.025, -0.012, 0.968),
        (-0.420, -0.048, 0.918),
        (-0.820, -0.140, 0.912),
        (-1.250, -0.340, 0.945),
        (-1.520, -0.440, 0.978),
        (-1.790, -0.440, 1.005),
        (-1.980, -0.180, 1.040),
        (C.OPERATOR_POS[0] + 0.10, C.OPERATOR_POS[1] - 0.16, 1.070),
    )
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    sp.use_endpoint_u = True
    curve.materials.append(mats["tactical_paracord"])
    lanyard = bpy.data.objects.new("Hero_Remote_Lanyard", curve)
    lanyard.rotation_mode = "XYZ"
    col.objects.link(lanyard)
    lanyard.parent = env_root
    SA.keyframe_visibility(lanyard, ((112, 1430),), total_frames=C.TOTAL_FRAMES)

    # 2. Stage 3 real SAAMI `cartridge_308_cad.glb` rounds on the benchtop beside ammo can
    rounds: list[Any] = []
    for idx, (rx, ry, rz_deg) in enumerate(((-0.44, 0.14, 16.0), (-0.41, 0.16, -24.0), (-0.38, 0.15, 62.0)), start=1):
        r_root = cc0.import_3d_asset(ASSETS_DIR / "cartridge_308_cad.glb", root_name=f"Hero_Bench308_{idx:02d}", collection=col, ground_z0=True)
        for ch in _force_xyz_and_strip(r_root):
            if ch.type == "MESH" and ch.data is not None:
                if ch.data.materials:
                    ch.data.materials[0] = mats["brass_cartridge_308"]
                else:
                    ch.data.materials.append(mats["brass_cartridge_308"])
        r_root.location = Vector((rx, ry, C.BENCH_TOP_Z + 0.001))
        r_root.rotation_euler = Euler((0.0, 0.0, math.radians(rz_deg)), "XYZ")
        r_root.parent = env_root
        rounds.append(r_root)
    return {"lanyard": lanyard, "bench_rounds": rounds}


def _animate_rifle_pivot(pivot_root: Any) -> None:
    """Animate Beat 1A mud-dip pitch (-18 deg down into mud trough -> level 0 deg clamped in vise) + firing recoil."""
    kf = sorted(set(
        list(range(1, 138, 3))
        + [C.EV["powder_blast_60k"] - 1, C.EV["powder_blast_60k"] + 2, C.EV["powder_blast_60k"] + 12]
        + [C.EV["banana_peel_rupture"] - 1, C.EV["banana_peel_rupture"] + 4, C.EV["banana_peel_rupture"] + 20, C.TOTAL_FRAMES]
    ))
    f_fire, f_pel = float(C.EV["powder_blast_60k"]), float(C.EV["banana_peel_rupture"])
    for fi in kf:
        pitch_deg = C.muzzle_dip_pitch_deg(float(fi))
        # Subtle physical recoil kick inside vise jaws on blast & catastrophic barrel rupture
        kick_f = math.exp(-max(0.0, fi - f_fire) * 0.25) * math.sin(max(0.0, fi - f_fire) * 0.85) if fi >= f_fire else 0.0
        kick_p = math.exp(-max(0.0, fi - f_pel) * 0.14) * math.sin(max(0.0, fi - f_pel) * 0.65) if fi >= f_pel else 0.0
        dx = -0.0035 * max(0.0, kick_f) - 0.0060 * kick_p
        # Right-hand Y rotation: positive Y angle dips +X muzzle downward!
        pivot_root.location = Vector((PIVOT_LOC[0] + dx, PIVOT_LOC[1], PIVOT_LOC[2]))
        pivot_root.rotation_euler = Euler((0.0, math.radians(-pitch_deg - 0.45 * kick_p), 0.0), "XYZ")
        pivot_root.keyframe_insert("location", frame=fi)
        pivot_root.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(pivot_root, interp="BEZIER")


def build_hero_rifle_assembly(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble full hero .308 proving rifle, steel shooting vise, CNC cutaway, banana-peel muzzle & wet mud plug."""
    pivot_root = local_roots["rifle"]
    env_root = local_roots["env"]
    vise = _build_steel_vise(col, mats, env_root)
    m40 = _build_m40_rifle_chassis(col, mats, pivot_root)
    barrel = BARREL.build_barrel_and_ballistics(col, mats, pivot_root)
    mud = _build_mud_plug_and_trough(col, mats, pivot_root, env_root)
    extras = _build_remote_lanyard_and_bench_rounds(col, mats, env_root)
    _animate_rifle_pivot(pivot_root)
    print("[Hero_MudPlug_Rifle] M40 rifle + steel vise + CNC rifled barrel + 4 banana-peel petals + 1-in wet mud plug ready", flush=True)
    return {"pivot": pivot_root, "vise": vise, "m40": m40, "barrel": barrel, "mud": mud, "extras": extras}
