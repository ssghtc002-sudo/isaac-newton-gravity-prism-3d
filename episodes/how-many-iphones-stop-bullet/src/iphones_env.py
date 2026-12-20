"""iphones_env.py — Mode B Ballistics Tech Lab: 4K HDRI, Architectural Acoustic Baffles, Studio Softbox Rigging & Moody Beat 4 Shift (<= 310 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_ASSETS_DIR = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import iphones_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402

Z_BENCH_TOP = C.Z_BENCH_TOP
Z_BENCH_THICK = 0.062
Z_LAB_FLOOR = -1.350


def _link(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def _finish_mesh(name: str, bm: bmesh.types.BMesh, mats_list: list[bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return _link(bpy.data.objects.new(name, mesh), col)


def _add_box(bm: bmesh.types.BMesh, center: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.0, segs: int = 2, mat_idx: int = 0) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = Vector((v.co.x * dims[0] + center[0], v.co.y * dims[1] + center[1], v.co.z * dims[2] + center[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            res = bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=segs, affect="EDGES", clamp_overlap=True)
            vset.update(res.get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, (bev > 0.0)


def _add_cyl(bm: bmesh.types.BMesh, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, segs: int = 24, mat_idx: int = 0) -> None:
    a, b = Vector(p0), Vector(p1)
    axis = b - a
    if axis.length < 1e-6:
        return
    xf = Matrix.Translation(0.5 * (a + b)) @ axis.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    verts = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=axis.length)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = xf @ v.co
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def _keyframe_val_node(nt: Any, node_name: str, keys: list[tuple[int, float]]) -> None:
    nd = nt.nodes.get(node_name)
    if nd is None:
        return
    for fr, val in keys:
        nd.outputs[0].default_value = float(val)
        nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    ad = getattr(nt, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
            if hasattr(fc, "update"):
                fc.update()


def _build_world() -> bpy.types.World:
    """Mode B Bright Clinical Ballistic Tech Lab: 4K `hospital_room_2.exr` IBL + subtle slate lab horizon."""
    try:
        world = cc0.apply_hdri_world(
            C.ASSET_IDS["hdri_lab"], res="4k", strength=1.15, rot_z_deg=22.0,
            camera_bg_linear=(0.34, 0.40, 0.48), camera_bg_strength=0.95,
        )
        nt = world.node_tree
        lp = next((n for n in nt.nodes if n.type == "LIGHT_PATH"), None)
        mx = next((n for n in nt.nodes if n.type == "MIX_SHADER"), None)
        if lp is not None and mx is not None and mx.inputs[2].is_linked:
            bg_cam = mx.inputs[2].links[0].from_node
            tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.30, 0.55
            nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
            grad = nt.nodes.new("ShaderNodeMix")
            grad.data_type, grad.clamp_factor = "RGBA", True
            grad.inputs[6].default_value = (0.28, 0.34, 0.42, 1.0)
            grad.inputs[7].default_value = (0.48, 0.55, 0.62, 1.0)
            nt.links.new(mr.outputs["Result"], grad.inputs[0])
            nt.links.new(grad.outputs[2], bg_cam.inputs["Color"])
        return world
    except Exception as exc:  # noqa: BLE001
        print(f"[iphones_env] HDRI fallback ({exc})", flush=True)
    world = bpy.context.scene.world or bpy.data.worlds.new("ClinicalLabFallback")
    bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (*C.CLINICAL_BG_LINEAR, 1.0), 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def _make_lab_wall_mats(stage_root: Any) -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    """Build grounded clinical wall, acoustic baffles, truss steel, warm LED bezel & bright emissive studio LED diffusers."""
    # 1. Clinical backdrop wall w/ softly grounded under-table shadow gradient (Z < -0.22) + Beat 4 dark-slate mood shift
    m_wall = bpy.data.materials.new("Mat_Clinical_LabBackdrop")
    m_wall.use_nodes = True
    nt = m_wall.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if stage_root is not None:
        tc.object = stage_root
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Upper architectural gradient + soft lower under-table grounding shadow (fixes bright flat pale bottom in 0818!)
    cr_z = nt.nodes.new("ShaderNodeValToRGB")
    mr_z = nt.nodes.new("ShaderNodeMapRange")
    mr_z.interpolation_type, mr_z.clamp = "SMOOTHSTEP", True
    mr_z.inputs["From Min"].default_value, mr_z.inputs["From Max"].default_value = -1.25, 1.45
    nt.links.new(sep.outputs["Z"], mr_z.inputs["Value"])
    el = cr_z.color_ramp.elements
    el[0].position, el[0].color = 0.00, (0.11, 0.14, 0.18, 1.0)   # Grounded deep cool-slate floor shadow under bench
    el[1].position, el[1].color = 0.36, (0.28, 0.33, 0.40, 1.0)   # Soft shadow falloff right beneath bench apron
    e2 = el.new(0.46)
    e2.color = (0.46, 0.52, 0.59, 1.0)                             # Bright clinical lab mid-wall behind phones
    e3 = el.new(1.00)
    e3.color = (0.28, 0.33, 0.40, 1.0)                             # Upper architectural depth vignette
    nt.links.new(mr_z.outputs["Result"], cr_z.inputs["Fac"])

    b4_mix = nt.nodes.new("ShaderNodeMix")
    b4_mix.data_type, b4_mix.clamp_factor = "RGBA", True
    b4_mix.inputs[7].default_value = (0.065, 0.082, 0.112, 1.0)
    v_mood = nt.nodes.new("ShaderNodeValue")
    v_mood.name = v_mood.label = "Beat4_Mood"
    nt.links.new(v_mood.outputs[0], b4_mix.inputs[0])
    nt.links.new(cr_z.outputs["Color"], b4_mix.inputs[6])
    nt.links.new(b4_mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.90, 0.10
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _keyframe_val_node(nt, "Beat4_Mood", [(1, 0.0), (864, 0.0), (878, 0.85), (1200, 0.92)])

    # 2. Dark matte acoustic ballistic-range baffle slats
    m_baf = bpy.data.materials.new("Mat_Lab_AcousticBaffle")
    m_baf.use_nodes = True
    bsdf_b = m_baf.node_tree.nodes["Principled BSDF"]
    bsdf_b.inputs["Base Color"].default_value = (0.11, 0.135, 0.175, 1.0)
    bsdf_b.inputs["Roughness"].default_value, bsdf_b.inputs["Metallic"].default_value = 0.82, 0.18

    # 3. Dark anodized aluminum overhead studio gantry truss
    m_truss = bpy.data.materials.new("Mat_Lab_GantryTruss")
    m_truss.use_nodes = True
    bsdf_t = m_truss.node_tree.nodes["Principled BSDF"]
    bsdf_t.inputs["Base Color"].default_value = (0.08, 0.095, 0.115, 1.0)
    bsdf_t.inputs["Metallic"].default_value, bsdf_t.inputs["Roughness"].default_value = 0.88, 0.34

    # 4. Emissive cool-white overhead studio LED diffuser panels (Strength 3.2 -> live glowing fixtures, NOT grey boards!)
    m_soft = bpy.data.materials.new("Mat_Lab_SoftboxDiffuser")
    m_soft.use_nodes = True
    nt_s = m_soft.node_tree
    nt_s.nodes.clear()
    out_s, em_s = nt_s.nodes.new("ShaderNodeOutputMaterial"), nt_s.nodes.new("ShaderNodeEmission")
    em_s.inputs["Color"].default_value = (0.90, 0.96, 1.00, 1.0)
    v_sb = nt_s.nodes.new("ShaderNodeValue")
    v_sb.name = v_sb.label = "Softbox_Vis"
    nt_s.links.new(v_sb.outputs[0], em_s.inputs["Strength"])
    nt_s.links.new(em_s.outputs["Emission"], out_s.inputs["Surface"])
    _keyframe_val_node(nt_s, "Softbox_Vis", [(1, 3.20), (864, 3.20), (878, 2.75), (1200, 2.65)])

    # 5. Warm brushed champagne-bronze inner bezel frame around overhead LED fixtures
    m_bez = bpy.data.materials.new("Mat_Lab_WarmBezel")
    m_bez.use_nodes = True
    bsdf_z = m_bez.node_tree.nodes["Principled BSDF"]
    bsdf_z.inputs["Base Color"].default_value = (0.64, 0.50, 0.34, 1.0)
    bsdf_z.inputs["Metallic"].default_value, bsdf_z.inputs["Roughness"].default_value = 0.86, 0.28
    return m_wall, m_baf, m_truss, m_soft, m_bez


def _build_clinical_bench_and_lab(col: bpy.types.Collection, mats: dict[str, Any], stage_root: Any) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Build optical breadboard bench + acoustic baffle wall & emissive overhead studio LED fixtures w/ warm bezel."""
    bm = bmesh.new()
    _add_box(bm, (0.20, 0.56, Z_BENCH_TOP - 0.5 * Z_BENCH_THICK), (2.20, 1.64, Z_BENCH_THICK), bev=0.004, segs=3, mat_idx=0)
    _add_box(bm, (0.20, -0.225, Z_BENCH_TOP + 0.0022), (2.06, 0.044, 0.0042), bev=0.0008, segs=2, mat_idx=1)
    for i in range(-8, 22):
        maj = (i % 5 == 0)
        _add_box(bm, (i * 0.050, -0.232, Z_BENCH_TOP + 0.0048), (0.0016 if maj else 0.0010, 0.014 if maj else 0.008, 0.0008), 0.0, 1, 2)
    _add_box(bm, (0.20, 0.56, Z_BENCH_TOP - Z_BENCH_THICK - 0.042), (1.92, 1.24, 0.084), bev=0.003, segs=2, mat_idx=1)
    # Recessed lower cross-brace grounding the under-table space softly in 0818
    _add_box(bm, (0.20, 0.52, Z_LAB_FLOOR + 0.38), (1.68, 0.055, 0.055), bev=0.003, segs=2, mat_idx=1)
    for lx in (-0.64, 1.04):
        for ly in (0.02, 1.08):
            _add_cyl(bm, (lx, ly, Z_LAB_FLOOR + 0.02), (lx, ly, Z_BENCH_TOP - Z_BENCH_THICK - 0.02), 0.040, 0.040, 24, 1)
            _add_cyl(bm, (lx, ly, Z_LAB_FLOOR), (lx, ly, Z_LAB_FLOOR + 0.028), 0.054, 0.046, 24, 2)
    bench = _finish_mesh("Env_ClinicalOpticalBench", bm, [mats["bench_mat"], mats["rack_anodized"], mats["rack_bolts"]], col)

    m_wall, m_baf, m_truss, m_soft, m_bez = _make_lab_wall_mats(stage_root)
    bm_bg = bmesh.new()
    _add_box(bm_bg, (0.20, 1.20, Z_LAB_FLOOR - 0.012), (9.0, 7.0, 0.024), 0.0, 1, 0)
    _add_box(bm_bg, (0.20, 2.85, 0.90), (9.0, 0.04, 4.60), 0.0, 1, 0)
    for ix in range(-9, 13):
        _add_box(bm_bg, (0.22 + ix * 0.22, 2.76, 0.72), (0.145, 0.065, 1.95), bev=0.004, segs=2, mat_idx=1)
    for rz in (0.34, 1.12):
        _add_box(bm_bg, (0.22, 2.71, rz), (5.40, 0.045, 0.028), bev=0.003, segs=2, mat_idx=2)

    # Suspended ballistics-lab overhead studio LED light-banks w/ warm brushed bezel & glowing cool-white diffusers
    _add_box(bm_bg, (0.22, 2.05, 1.22), (4.60, 0.055, 0.055), bev=0.004, segs=2, mat_idx=2)
    for tx in (-0.85, 0.25, 1.35):
        _add_cyl(bm_bg, (tx, 2.05, 1.24), (tx, 2.05, 2.40), 0.016, 0.016, 16, 2)
    for sx in (-0.42, 0.92):
        _add_box(bm_bg, (sx, 1.98, 0.92), (0.88, 0.22, 0.145), bev=0.006, segs=2, mat_idx=2)
        _add_box(bm_bg, (sx, 1.878, 0.912), (0.82, 0.022, 0.118), bev=0.003, segs=2, mat_idx=4)  # Warm bronze inner bezel
        _add_box(bm_bg, (sx, 1.864, 0.912), (0.77, 0.018, 0.094), bev=0.002, segs=1, mat_idx=3)  # Emissive LED diffuser
        _add_cyl(bm_bg, (sx - 0.30, 2.02, 0.99), (sx - 0.30, 2.05, 1.22), 0.012, 0.012, 14, 2)
        _add_cyl(bm_bg, (sx + 0.30, 2.02, 0.99), (sx + 0.30, 2.05, 1.22), 0.012, 0.012, 14, 2)

    backdrop = _finish_mesh("Env_ClinicalLabBackdrop", bm_bg, [m_wall, m_baf, m_truss, m_soft, m_bez], col)
    return bench, backdrop


def _stage_lab_props(col: bpy.types.Collection, mats: dict[str, Any]) -> dict[str, Any]:
    """Import coaxial 9mm test pistol rig far left (`X = -0.66m`). Zero bulky turret prop behind Phone 7!"""
    staged: dict[str, Any] = {}
    fp = _ASSETS_DIR / C.ASSET_IDS["pistol_glb"]
    if fp.is_file():
        try:
            pistol = cc0.import_3d_asset(fp, root_name="Env_BallisticPistol9mm", collection=col, target_max_dim_m=0.42, ground_z0=False)
            pistol.location = Vector((-0.66, 0.0, -0.025))
            pistol.rotation_euler = Euler((math.radians(90.0), 0.0, math.radians(-90.0)), "XYZ")
            staged["pistol_glock"] = pistol
        except Exception as exc:  # noqa: BLE001
            print(f"[iphones_env] Pistol GLB skipped: {exc}", flush=True)

    bm_pm = bmesh.new()
    _add_box(bm_pm, (-0.70, 0.0, Z_BENCH_TOP + 0.028), (0.14, 0.12, 0.056), bev=0.003, segs=2, mat_idx=0)
    _add_cyl(bm_pm, (-0.70, 0.0, Z_BENCH_TOP + 0.056), (-0.70, 0.0, -0.105), 0.022, 0.020, 24, 1)
    staged["pistol_mount"] = _finish_mesh("Env_PistolMount", bm_pm, [mats["rack_anodized"], mats["rack_bolts"]], col)
    return staged


def _create_area_light(
    col: bpy.types.Collection, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size_x: float, size_y: float | None = None,
    spread_deg: float = 72.0, visible_glossy: bool = False, visible_transmission: bool = False,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color = float(energy), color
    if size_y is not None:
        ld.shape, ld.size, ld.size_y = "RECTANGLE", float(size_x), float(size_y)
    else:
        ld.shape, ld.size = "SQUARE", float(size_x)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    d = Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    for attr, val in (("visible_camera", False), ("visible_glossy", bool(visible_glossy)), ("visible_transmission", bool(visible_transmission))):
        if hasattr(obj, attr):
            setattr(obj, attr, val)
    return _link(obj, col)


def _animate_light_energy(light_obj: bpy.types.Object, keys: list[tuple[int, float]]) -> None:
    ld = light_obj.data
    for fr, val in keys:
        ld.energy = float(val)
        ld.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(ld, "BEZIER")


def _build_lights(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """Mode B Clinical Lab light rig + Beat 4 warm orange firelight point lights uplighting dark charcoal soot smoke."""
    cx = C.RACK_CENTER_X
    lights = {
        "overhead_softbox_6000k": _create_area_light(
            col, "Env_Overhead_Softbox_6000K", (cx, -0.18, 1.38), (cx, 0.02, 0.0),
            66.0, (0.98, 0.99, 1.00), 1.65, 0.78, 84.0, visible_glossy=False, visible_transmission=False,
        ),
        "powder_blue_bounce": _create_area_light(
            col, "Env_PowderBlue_Bounce", (cx - 0.10, -1.25, -0.08), (cx, 0.0, -0.04),
            26.0, (0.84, 0.92, 1.00), 1.40, 0.55, 90.0, visible_glossy=False, visible_transmission=False,
        ),
        "rim_fill_8000k": _create_area_light(
            col, "Env_Rim_8000K", (cx + 0.15, 0.95, 0.92), (cx, 0.0, 0.06),
            48.0, (0.78, 0.90, 1.00), 1.45, 0.24, 66.0, visible_glossy=True, visible_transmission=False,
        ),
        "macro_front_key": _create_area_light(
            col, "Env_MacroFront_Key_5800K", (-0.82, -0.78, 0.58), (0.04, 0.0, 0.0),
            30.0, (0.98, 0.99, 1.00), 0.75, 0.45, 70.0, visible_glossy=False, visible_transmission=False,
        ),
        "right_sculpt_rim": _create_area_light(
            col, "Env_RightSculpt_Rim", (1.28, 0.55, 0.48), (0.32, 0.0, 0.0),
            32.0, (1.00, 0.96, 0.90), 0.55, 0.35, 65.0, visible_glossy=True, visible_transmission=False,
        ),
    }
    _animate_light_energy(lights["overhead_softbox_6000k"], [(1, 66.0), (864, 66.0), (882, 32.0), (1200, 30.0)])
    _animate_light_energy(lights["powder_blue_bounce"], [(1, 26.0), (864, 26.0), (882, 16.0), (1200, 16.0)])
    _animate_light_energy(lights["rim_fill_8000k"], [(1, 48.0), (864, 48.0), (882, 58.0), (1200, 62.0)])

    # Warm orange firelight point lights nestled above Phones #1-#4 vents to uplight dark charcoal soot smoke!
    for f_i, fx_x in enumerate((C.PHONE_XS[0] + 0.04, C.PHONE_XS[2] + 0.02, C.PHONE_XS[3] + 0.02)):
        pl = bpy.data.lights.new(f"Env_ThermalFire_Pt{f_i}", type="POINT")
        pl.color, pl.shadow_soft_size = (1.00, 0.34, 0.02), 0.045
        po = _link(bpy.data.objects.new(f"Env_ThermalFire_Pt{f_i}", pl), col)
        po.location = Vector((fx_x, -0.025, 0.14 + 0.02 * (f_i % 2)))
        keys = [(1, 0.0), (964, 0.0), (1000, 16.0), (1020, 22.0), (1080, 20.0), (1130, 26.0), (1200, 24.0)]
        _animate_light_energy(po, keys)
        lights[f"thermal_fire_{f_i}"] = po
    return lights


def build_environment(col: bpy.types.Collection, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble Mode B Ballistics Tech Lab HDRI, acoustic baffle wall, emissive LED rigging, bench & lights."""
    stage_root = (local_roots or {}).get("stage")
    world = _build_world()
    bench, backdrop = _build_clinical_bench_and_lab(col, mats, stage_root)
    props = _stage_lab_props(col, mats)
    lights = _build_lights(col)
    return {"world": world, "bench": bench, "backdrop": backdrop, "props": props, "lights": lights}
