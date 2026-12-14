"""hero_tank_shell.py — 64-Seg M829A1 Shell, Cutaway Primer Stub, Propellant Sleeve, Razor Dart & 3 Sabot Petals (<= 348 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import tank_contract as C  # noqa: E402

SABOT_COM_X = 0.305


def _set_smooth(mesh: Any) -> None: mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def _add_bevel(obj: Any, width: float = 0.0014, segments: int = 2) -> None:
    mod = obj.modifiers.new("CNC_Bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method = float(width), int(segments), "ANGLE"
    mod.angle_limit, mod.harden_normals = math.radians(34.0), False


def _build_revolve_x(name: str, profile: list[tuple[float, float]], mat: Any, col: Any, parent: Any, segs: int = 64) -> Any:
    mesh, bm = bpy.data.meshes.new(name), bmesh.new()
    mesh.materials.append(mat)
    rings = [[bm.verts.new((x, 0.0, 0.0))] if r <= 1e-5 else [bm.verts.new((x, r * math.cos(2.0 * math.pi * j / segs), r * math.sin(2.0 * math.pi * j / segs))) for j in range(segs)] for x, r in profile]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(segs):
            jn = (j + 1) % segs
            if len(r0) == 1 and len(r1) > 1: bm.faces.new((r0[0], r1[jn], r1[j]))
            elif len(r0) > 1 and len(r1) == 1: bm.faces.new((r0[j], r0[jn], r1[0]))
            elif len(r0) > 1 and len(r1) > 1: bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_arc_shell(name: str, stations: list[tuple[float, float, float]], a0_deg: float, a1_deg: float, n_arc: int, mats_list: list[Any], col: Any, parent: Any, bevel_w: float = 0.0) -> Any:
    mesh, bm = bpy.data.meshes.new(name), bmesh.new()
    for m in mats_list: mesh.materials.append(m)
    rin_l, rout_l = [], []
    for x, r_in, r_out in stations:
        ri, ro = [], []
        for j in range(n_arc + 1):
            a = math.radians(a0_deg + (a1_deg - a0_deg) * (j / float(n_arc)))
            ca, sa = math.cos(a), math.sin(a)
            ri.append(bm.verts.new((x, r_in * ca, r_in * sa)))
            ro.append(bm.verts.new((x, r_out * ca, r_out * sa)))
        rin_l.append(ri); rout_l.append(ro)
    c_idx = 1 if len(mats_list) > 1 else 0
    for i in range(len(stations) - 1):
        for j in range(n_arc):
            bm.faces.new((rout_l[i][j], rout_l[i + 1][j], rout_l[i + 1][j + 1], rout_l[i][j + 1])).material_index = 0
            bm.faces.new((rin_l[i][j + 1], rin_l[i + 1][j + 1], rin_l[i + 1][j], rin_l[i][j])).material_index = 0
        bm.faces.new((rin_l[i][n_arc], rout_l[i][n_arc], rout_l[i + 1][n_arc], rin_l[i + 1][n_arc])).material_index = c_idx
        bm.faces.new((rout_l[i][0], rin_l[i][0], rin_l[i + 1][0], rout_l[i + 1][0])).material_index = c_idx
    for j in range(n_arc):
        bm.faces.new((rout_l[0][j], rout_l[0][j + 1], rin_l[0][j + 1], rin_l[0][j])).material_index = c_idx
        bm.faces.new((rin_l[-1][j], rin_l[-1][j + 1], rout_l[-1][j + 1], rout_l[-1][j])).material_index = c_idx
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent; col.objects.link(obj)
    if bevel_w > 0.0: _add_bevel(obj, bevel_w, 2)
    return obj


def _add_shell_stencil(name: str, text: str, loc: tuple[float, float, float], size: float, mat: Any, col: Any, parent: Any) -> Any:
    curve = bpy.data.curves.new(name, "FONT")
    curve.body, curve.align_x, curve.align_y = text, "CENTER", "CENTER"
    curve.size, curve.extrude, curve.bevel_depth = float(size), 0.0005, 0.0001
    curve.materials.append(mat)
    obj = bpy.data.objects.new(name, curve)
    obj.location, obj.rotation_euler, obj.parent = loc, (math.pi * 0.5, 0.0, 0.0), parent
    col.objects.link(obj)
    return obj


def _build_hero_m829a1_full_round(prefix: str, col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Build smooth 64-seg M829A1 round with unobstructed '120MM M829A1' stencil positioned cleanly inside breech window."""
    root = bpy.data.objects.new(f"{prefix}_Root", None)
    root.parent = parent
    col.objects.link(root)
    stub_p = [
        (0.000, 0.000), (0.000, 0.0775), (0.004, 0.0798), (0.013, 0.0798), (0.015, 0.0752),
        (0.022, 0.0772), (0.036, 0.0772), (0.040, 0.0748), (0.138, 0.0738), (0.145, 0.0725), (0.145, 0.000),
    ]
    _build_revolve_x(f"{prefix}_BrassStub", stub_p, mats["stub_brass"], col, root, 64)
    _build_revolve_x(f"{prefix}_Obturator", [(0.021, 0.0768), (0.022, 0.0786), (0.035, 0.0786), (0.036, 0.0768)], mats["gunmetal_dark"], col, root, 64)
    _build_revolve_x(f"{prefix}_PrimerCap", [(-0.002, 0.0), (-0.002, 0.017), (0.008, 0.017), (0.008, 0.0)], mats["gold_highlight"], col, root, 36)
    _build_revolve_x(f"{prefix}_PrimerRing", [(-0.001, 0.0175), (-0.001, 0.026), (0.006, 0.026), (0.006, 0.0175)], mats["gunmetal_dark"], col, root, 36)

    case_p = [
        (0.144, 0.0710), (0.148, 0.0736), (0.440, 0.0724), (0.470, 0.0710),
        (0.518, 0.0622), (0.578, 0.0605), (0.580, 0.0565), (0.580, 0.000),
    ]
    _build_revolve_x(f"{prefix}_OliveCase", case_p, mats["combustible_case"], col, root, 64)
    _build_revolve_x(f"{prefix}_OrdnanceBand", [(0.162, 0.0738), (0.163, 0.0744), (0.184, 0.0744), (0.185, 0.0738)], mats["stencil_black"], col, root, 64)
    # Centered at X=0.395, Z=0.000 in crisp matte military yellow-tan (NO duplicate GOYAL S MO on shell!)
    _add_shell_stencil(f"{prefix}_Stencil_Type", "120MM M829A1", (0.395, -0.0732, 0.000), 0.020, mats["stencil_ordnance"], col, root)

    nose_sabot = [(0.575, 0.0585), (0.618, 0.0585), (0.635, 0.044), (0.665, 0.028), (0.675, 0.012), (0.675, 0.0)]
    _build_revolve_x(f"{prefix}_SabotNose", nose_sabot, mats["sabot_alu"], col, root, 64)
    _build_revolve_x(f"{prefix}_SabotBand", [(0.586, 0.0585), (0.587, 0.0602), (0.605, 0.0602), (0.606, 0.0585)], mats["gunmetal_dark"], col, root, 64)
    dart_tip = [(0.660, 0.0112), (0.815, 0.0112), (0.900, 0.0076), (0.955, 0.0030), (C.SHELL_LEN_M, 0.000)]
    _build_revolve_x(f"{prefix}_DartTip", dart_tip, mats["tungsten_dart"], col, root, 64)
    return root


def _build_base_stub(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build full solid 145mm brass stub (crisp 5mm lip for f=1740) + precision cutaway primer flash-tube stub (for f=565)."""
    root = bpy.data.objects.new("Shell_Base_Stub_Root", None)
    col.objects.link(root)
    ox = 0.5 * C.STUB_LEN_M
    prof = [
        (0.000 - ox, 0.000), (0.000 - ox, 0.0775), (0.004 - ox, 0.0798), (0.013 - ox, 0.0798), (0.015 - ox, 0.0752),
        (0.022 - ox, 0.0772), (0.036 - ox, 0.0772), (0.042 - ox, 0.0746), (0.135 - ox, 0.0734),
        (0.145 - ox, 0.0695), (0.145 - ox, 0.0645), (0.044 - ox, 0.0648), (0.036 - ox, 0.000),
    ]
    solid_parts = [
        _build_revolve_x("Shell_Base_Stub_Body", prof, mats["stub_brass"], col, root, 64),
        _build_revolve_x("Shell_Stub_Obturator", [(0.021 - ox, 0.0768), (0.022 - ox, 0.0788), (0.035 - ox, 0.0788), (0.036 - ox, 0.0768)], mats["gunmetal_dark"], col, root, 64),
    ]
    # Precision cutaway brass stub open toward -Y showing central electric primer & flash tube into propellant (f=450..918)
    cut_st = [
        (0.000 - ox, 0.018, 0.0785), (0.014 - ox, 0.018, 0.0798), (0.038 - ox, 0.020, 0.0765),
        (0.044 - ox, 0.061, 0.0745), (0.138 - ox, 0.062, 0.0734), (0.145 - ox, 0.061, 0.0695),
    ]
    flash_st = [(0.004 - ox, 0.010, 0.018), (0.060 - ox, 0.010, 0.017), (0.145 - ox, 0.011, 0.016)]
    cut_parts = [
        _build_arc_shell("Shell_Base_Stub_Cutaway", cut_st, -82.0, 82.0, 40, [mats["stub_brass"], mats["chrome_piston"]], col, root, 0.0012),
        _build_arc_shell("Shell_Stub_Obturator_Cut", [(0.021 - ox, 0.0765, 0.0788), (0.036 - ox, 0.0765, 0.0788)], -82.0, 82.0, 32, [mats["gunmetal_dark"]], col, root),
        _build_arc_shell("Shell_Primer_FlashTube", flash_st, -78.0, 78.0, 28, [mats["gunmetal_dark"], mats["gold_highlight"]], col, root, 0.0008),
    ]
    shared_parts = [
        _build_revolve_x("Shell_Electric_Primer", [(-0.003 - ox, 0.0), (-0.003 - ox, 0.014), (0.010 - ox, 0.014), (0.010 - ox, 0.0)], mats["gold_highlight"], col, root, 32),
        _build_revolve_x("Shell_Primer_Collar", [(-0.001 - ox, 0.0145), (-0.001 - ox, 0.023), (0.008 - ox, 0.023), (0.008 - ox, 0.0145)], mats["gunmetal_dark"], col, root, 32),
    ]
    return {"root": root, "solid": solid_parts, "cutaway": cut_parts, "shared": shared_parts}


def _build_combustible_and_propellant(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build Beat-1 shell + matte cutaway combustible rings + chamfered graphite JA-2 propellant stick sleeve."""
    case_root = bpy.data.objects.new("Shell_Combustible_Root", None)
    col.objects.link(case_root)
    load_full = _build_hero_m829a1_full_round("Shell_M829A1_Full", col, mats, case_root)

    ring_specs = ((0.142, 0.305, 0.0720, 0.0712), (0.306, 0.455, 0.0708, 0.0665), (0.456, 0.568, 0.0660, 0.0585))
    case_rings = []
    for i, (x0, x1, r0, r1) in enumerate(ring_specs):
        xm, hl = 0.5 * (x0 + x1), 0.5 * (x1 - x0)
        ring = _build_arc_shell(
            f"Combustible_Case_Seg{i}", [(-hl, r0 - 0.007, r0), (hl, r1 - 0.007, r1)],
            -78.0, 78.0, 36, [mats["combustible_case"], mats["combustible_case"]], col, case_root,
        )
        ring.location = (xm, 0.0, 0.0)
        case_rings.append(ring)

    prop_mesh = bpy.data.meshes.new("Shell_Propellant_Sticks")
    prop_mesh.materials.append(mats["propellant_stick"])
    bm = bmesh.new()
    px0, px1 = 0.144, 0.425
    px_mid, p_len = 0.5 * (px0 + px1), (px1 - px0)
    for r_ring, n_st, stick_r in ((0.058, 24, 0.0052), (0.043, 16, 0.0048), (0.026, 8, 0.0044)):
        for k in range(n_st):
            ang = math.radians(-112.0 + 224.0 * (k / max(1.0, float(n_st - 1))))
            stagger = 0.012 * ((k % 3) - 1)
            xf = Matrix.Translation((stagger, r_ring * math.cos(ang), r_ring * math.sin(ang))) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=stick_r, radius2=stick_r, depth=p_len - abs(stagger), matrix=xf)
    cap_edges = [e for e in bm.edges if e.calc_face_angle(0.0) > 0.7]
    if cap_edges: bmesh.ops.bevel(bm, geom=cap_edges, offset=0.0011, segments=1, affect="EDGES")
    bm.to_mesh(prop_mesh); bm.free(); _set_smooth(prop_mesh)
    prop_obj = bpy.data.objects.new("Shell_Propellant_Sticks", prop_mesh)
    prop_obj.parent, prop_obj.location = case_root, (px_mid, 0.0, 0.0)
    col.objects.link(prop_obj)
    return {"case_root": case_root, "load_full": load_full, "case_rings": case_rings, "propellant": prop_obj}


def _build_tungsten_dart(col: Any, mats: dict[str, Any]) -> Any:
    dart_root = bpy.data.objects.new("Shell_Tungsten_Dart_Root", None)
    col.objects.link(dart_root)
    # Authentic M829A1 tungsten penetrator with machined buttress sabot-interlock grooves (X=0.22..0.42m)
    prof = [(0.000, 0.000), (0.000, 0.0112), (0.205, 0.0112)]
    for gx in (0.220, 0.252, 0.284, 0.316, 0.348, 0.380, 0.412):
        prof.extend([(gx - 0.006, 0.0112), (gx - 0.004, 0.0098), (gx + 0.004, 0.0098), (gx + 0.006, 0.0112)])
    prof.extend([(0.505, 0.0112), (0.555, 0.0102), (0.605, 0.0076), (0.648, 0.0038), (0.675, 0.0012), (C.DART_LEN_M, 0.000)])
    _build_revolve_x("Dart_Tungsten_Rod", prof, mats["tungsten_dart"], col, dart_root, 64)
    _build_revolve_x("Dart_Tracer_Base", [(-0.007, 0.0), (-0.007, 0.0085), (0.004, 0.0085), (0.004, 0.0)], mats["spark_amber"], col, dart_root, 28)
    fin_mesh = bpy.data.meshes.new("Dart_Tail_Fins")
    fin_mesh.materials.append(mats["tungsten_dart"])
    bm = bmesh.new()
    base_pts = (
        Vector((0.004, 0.0105, -0.0014)), Vector((0.118, 0.0105, -0.0014)), Vector((0.068, 0.0565, -0.0007)), Vector((0.006, 0.0565, -0.0007)),
        Vector((0.004, 0.0105,  0.0014)), Vector((0.118, 0.0105,  0.0014)), Vector((0.068, 0.0565,  0.0007)), Vector((0.006, 0.0565,  0.0007)),
    )
    for k in range(6):
        rot_x = Matrix.Rotation(math.radians(k * 60.0), 4, "X")
        vs = [bm.verts.new(rot_x @ p) for p in base_pts]
        bm.faces.new((vs[0], vs[1], vs[2], vs[3]))
        bm.faces.new((vs[7], vs[6], vs[5], vs[4]))
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
            bm.faces.new((vs[a], vs[b], vs[b + 4], vs[a + 4]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(fin_mesh); bm.free()
    fin_obj = bpy.data.objects.new("Dart_Tail_Fins", fin_mesh)
    fin_obj.parent = dart_root; col.objects.link(fin_obj)
    _add_bevel(fin_obj, 0.0004, 1)
    return dart_root


def _build_sabot_petals(col: Any, mats: dict[str, Any]) -> list[Any]:
    """3 CNC anodized aluminum sabot petals with machined buttress bore grooves, driving bands & drag scoop."""
    stations = [
        (-0.145, 0.0118, 0.0575), (-0.108, 0.0118, 0.0575), (-0.098, 0.0118, 0.0440), (-0.082, 0.0118, 0.0315),
        (-0.048, 0.0118, 0.0282), (-0.042, 0.0118, 0.0325), (-0.018, 0.0118, 0.0325), (-0.012, 0.0118, 0.0282),
        ( 0.012, 0.0118, 0.0282), ( 0.018, 0.0118, 0.0325), ( 0.042, 0.0118, 0.0325), ( 0.048, 0.0118, 0.0282),
        ( 0.082, 0.0118, 0.0315), ( 0.098, 0.0118, 0.0440), ( 0.108, 0.0118, 0.0575), ( 0.138, 0.0118, 0.0575),
        ( 0.148, 0.0240, 0.0535),
    ]
    petals = []
    for k in range(3):
        p_root = bpy.data.objects.new(f"Sabot_Petal_{k}_Root", None)
        col.objects.link(p_root)
        _build_arc_shell(f"Sabot_Petal_{k}_Body", stations, -57.5, 57.5, 28, [mats["sabot_alu"], mats["bore_steel"]], col, p_root, bevel_w=0.0012)
        _build_arc_shell(f"Sabot_Petal_{k}_Obturator", [(-0.134, 0.0566, 0.0600), (-0.114, 0.0566, 0.0600)], -57.5, 57.5, 24, [mats["gunmetal_dark"]], col, p_root)
        _build_arc_shell(f"Sabot_Petal_{k}_FrontRing", [(0.114, 0.0566, 0.0596), (0.132, 0.0566, 0.0596)], -57.5, 57.5, 24, [mats["gunmetal_dark"]], col, p_root)
        _build_arc_shell(f"Sabot_Petal_{k}_GoldDrive", [(-0.112, 0.0568, 0.0588), (-0.106, 0.0568, 0.0588)], -57.5, 57.5, 24, [mats["gold_highlight"]], col, p_root)
        petals.append(p_root)
    return petals


def _animate_shells(stub_info: dict[str, Any], comb: dict[str, Any], dart_root: Any, petals: list[Any], next_root: Any, mats: dict[str, Any]) -> None:
    dense = ((16, 206), (680, 922), (922, 1185), (1658, 1855), (1805, 1930))
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=dense)
    stub_root = stub_info["root"]
    case_root, case_rings, prop_obj, load_full = comb["case_root"], comb["case_rings"], comb["propellant"], comb["load_full"]
    burn_node = mats["combustible_case"].node_tree.nodes.get("BurnProgress")
    scorch_node = mats["stub_brass"].node_tree.nodes.get("ScorchFactor")
    rim_heat_node = mats["stub_brass"].node_tree.nodes.get("StubRimHeat")
    tip_heat_node = mats["tungsten_dart"].node_tree.nodes.get("DartTipHeat")
    prev_stub_rot: tuple[float, float, float] | None = None
    prev_petal_rots: list[tuple[float, float, float] | None] = [None, None, None]

    for fi in kfs:
        f = float(fi)
        stub_loc, stub_rot = ((C.shell_load_x(f) + 0.5 * C.STUB_LEN_M, 0.0, 0.0), (0.0, 0.0, 0.0)) if f < 186.0 else C.stub_eject_pose(f)[1:]
        prev_stub_rot = SA.unwrap_euler_xyz(stub_rot, prev_stub_rot)
        stub_root.location, stub_root.rotation_mode, stub_root.rotation_euler = stub_loc, "XYZ", Euler(prev_stub_rot, "XYZ")
        stub_root.keyframe_insert("location", frame=fi); stub_root.keyframe_insert("rotation_euler", frame=fi)

        if scorch_node is not None:
            scorch_node.outputs[0].default_value = C.smoothstep(684.0, 880.0, f)
            scorch_node.outputs[0].keyframe_insert("default_value", frame=fi)
        if rim_heat_node is not None:
            rim_heat_node.outputs[0].default_value = 0.22 * C.smoothstep(1614.0, 1668.0, f) * (1.0 - C.smoothstep(1780.0, 1960.0, f))
            rim_heat_node.outputs[0].keyframe_insert("default_value", frame=fi)
        if tip_heat_node is not None:
            tip_heat_node.outputs[0].default_value = 6.5 * C.smoothstep(996.0, 1068.0, f) * (1.0 - C.smoothstep(1174.0, 1185.0, f))
            tip_heat_node.outputs[0].keyframe_insert("default_value", frame=fi)

        case_root.location = (C.shell_load_x(f) + C.breech_recoil_x(f), 0.0, 0.0)
        case_root.keyframe_insert("location", frame=fi)
        bp = C.casing_burn_progress(f)
        if burn_node is not None:
            burn_node.outputs[0].default_value = bp; burn_node.outputs[0].keyframe_insert("default_value", frame=fi)
        for idx, ring in enumerate(case_rings):
            seg_u = C.clamp((bp - idx * 0.22) / 0.55, 0.0, 1.0)
            ring.scale = (max(0.001, 1.0 - seg_u), 1.0 - 0.14 * seg_u, 1.0 - 0.14 * seg_u)
            ring.keyframe_insert("scale", frame=fi)
        p_sc = max(0.001, 1.0 - C.clamp(bp * 1.25, 0.0, 1.0))
        prop_obj.scale = (p_sc, p_sc, p_sc); prop_obj.keyframe_insert("scale", frame=fi)

        _, dx = C.dart_pose(f)
        dart_root.location, dart_root.rotation_mode = (dx, 0.0, 0.0), "XYZ"
        dart_root.rotation_euler = (14.0 * max(0.0, (f - 996.0) / 60.0), 0.0, 0.0)
        dart_root.keyframe_insert("location", frame=fi); dart_root.keyframe_insert("rotation_euler", frame=fi)

        for k, pd in enumerate(C.sabot_petal_poses(f)):
            p_obj, ang, peel, loc = petals[k], float(pd["angle_rad"]), float(pd["peel_pitch_rad"]), pd["loc"]
            p_obj.location = (loc[0] + SABOT_COM_X, loc[1], loc[2])
            eul = (Quaternion((1.0, 0.0, 0.0), ang) @ Quaternion((0.0, 0.0, 1.0), peel)).to_euler("XYZ")
            prev_petal_rots[k] = SA.unwrap_euler_xyz((eul.x, eul.y, eul.z), prev_petal_rots[k])
            p_obj.rotation_mode, p_obj.rotation_euler = "XYZ", Euler(prev_petal_rots[k], "XYZ")
            p_obj.keyframe_insert("location", frame=fi); p_obj.keyframe_insert("rotation_euler", frame=fi)

        _, nloc, nrot = C.next_shell_pose(f)
        next_root.location, next_root.rotation_mode, next_root.rotation_euler = nloc, "XYZ", nrot
        next_root.keyframe_insert("location", frame=fi); next_root.keyframe_insert("rotation_euler", frame=fi)

    for obj in [load_full] + list(load_full.children_recursive):
        SA.keyframe_visibility(obj, [(1, 354)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(stub_root, [(355, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for obj in stub_info["shared"]:
        SA.keyframe_visibility(obj, [(355, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for obj in stub_info["cutaway"]:
        SA.keyframe_visibility(obj, [(450, 918)], total_frames=C.TOTAL_FRAMES)
    for obj in stub_info["solid"]:
        SA.keyframe_visibility(obj, [(355, 449), (919, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    # Keep Combustible_Case_Seg1/2 visible through f=835 so glowing disintegrating edge is clear at f=810!
    for ring, end_f in zip(case_rings, (760, 835, 835)):
        SA.keyframe_visibility(ring, [(355, end_f)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(prop_obj, [(355, 865)], total_frames=C.TOTAL_FRAMES)
    for obj in [dart_root] + list(dart_root.children_recursive):
        SA.keyframe_visibility(obj, [(355, 1185)], total_frames=C.TOTAL_FRAMES)
    for p_obj in petals:
        for obj in [p_obj] + list(p_obj.children_recursive):
            SA.keyframe_visibility(obj, [(355, 1180)], total_frames=C.TOTAL_FRAMES)
    for obj in [next_root] + list(next_root.children_recursive):
        SA.keyframe_visibility(obj, [(1805, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)


def build_hero_tank_shell(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    _ = local_roots
    stub_info = _build_base_stub(col, mats)
    comb = _build_combustible_and_propellant(col, mats)
    dart_root = _build_tungsten_dart(col, mats)
    petals = _build_sabot_petals(col, mats)
    next_root = bpy.data.objects.new("Next_Ready_Shell_Root", None)
    col.objects.link(next_root)
    _build_hero_m829a1_full_round("Next_M829A1", col, mats, next_root)
    _animate_shells(stub_info, comb, dart_root, petals, next_root, mats)
    print("[Hero_Tank_Shell] Built M829A1 shell, cutaway flash-tube stub, dense propellant sleeve, dart & petals.", flush=True)
    return {
        "stub_root": stub_info["root"], "case_root": comb["case_root"], "dart_root": dart_root,
        "sabot_petals": petals, "next_shell_root": next_root,
    }
