"""build_goyal_hero_master.py — Master Pre-Baker & Loader for Goyal S Mo Signature Hero Rig (Blender 5.3.0).

CLI usage:
    blender -b --factory-startup --python src/build_goyal_hero_master.py

Library usage:
    from build_goyal_hero_master import load_goyal_hero_master
    hero = load_goyal_hero_master(col, pos=(0.46, 0.0, -1.655), yaw_rad=-math.pi * 0.5)
"""
from __future__ import annotations
import json, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]

_SRC_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SRC_DIR.parent
for _p in (_SRC_DIR, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

SOURCE_BLEND = _REPO_ROOT / "episodes" / "how-many-dollar-bills-stop-bullet" / "assets" / "shooter_mpfb.blend"
OUTPUT_BLENDS = (
    _REPO_ROOT / "assets" / "goyal_hero_master.blend",
    _REPO_ROOT / "episodes" / "how-many-dollar-bills-stop-bullet" / "assets" / "goyal_hero_master.blend",
)
_SEARCH_PATHS = (
    OUTPUT_BLENDS[1],
    OUTPUT_BLENDS[0],
    Path("/opt/newton_repo/episodes/how-many-dollar-bills-stop-bullet/assets/goyal_hero_master.blend"),
    Path("/opt/newton_repo/assets/goyal_hero_master.blend"),
)


def _reset_rig_origin_rest(rig: Any, pose_mode: str = "POSE") -> None:
    """Place master rig cleanly at world origin (0,0,0) with identity scale/rotation & zeroed rest pose bones."""
    rig.location = Vector((0.0, 0.0, 0.0))
    rig.rotation_mode = "XYZ"
    rig.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    rig.scale = Vector((1.0, 1.0, 1.0))
    if rig.animation_data is not None:
        rig.animation_data_clear()
    for pb in rig.pose.bones:
        pb.location = Vector((0.0, 0.0, 0.0))
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        pb.scale = Vector((1.0, 1.0, 1.0))
    rig.data.pose_position = pose_mode
    bpy.context.view_layer.update()


def _classify_hero_objects(objs: list[Any]) -> dict[str, Any]:
    """Map loaded/scene hero objects into a clean canonical handle dictionary."""
    out: dict[str, Any] = {
        "rig": None, "body": None, "eyes": None, "teeth": None,
        "hair": None, "babyhair": None, "brows": None, "lashes": None, "stubble": None,
        "shirt": None, "jeans": None, "boots": None, "pockets": None,
        "undershirt": None, "jeans_stitch": None, "scalp_cap": None,
        "tongue": None, "tear_meniscus": [], "objects": list(objs),
    }
    mesh_candidates: list[Any] = []
    for o in objs:
        if o is None: continue
        low = o.name.lower()
        if o.type == "ARMATURE":
            if out["rig"] is None or "driver_rig" in low: out["rig"] = o
            continue
        if o.type == "CURVES":
            if "brow" in low: out["brows"] = o
            elif "lash" in low: out["lashes"] = o
            elif "stubble" in low or "beard" in low: out["stubble"] = o
            elif "babyhair" in low or "baby_hair" in low: out["babyhair"] = o
            elif "hair" in low or out["hair"] is None: out["hair"] = o
            continue
        if o.type != "MESH": continue
        mesh_candidates.append(o)
        if "driver_body" in low and "." not in o.name: out["body"] = o
        elif "high-poly" in low or ("eye" in low and "brow" not in low and "lash" not in low): out["eyes"] = o
        elif "teeth" in low: out["teeth"] = o
        elif "tongue" in low: out["tongue"] = o
        elif "tearmeniscus" in low or "tear_meniscus" in low: out["tear_meniscus"].append(o)
        elif "scalpcap" in low or "scalp_cap" in low: out["scalp_cap"] = o
        elif "pocket" in low: out["pockets"] = o
        elif "undershirt" in low or "whitetee" in low: out["undershirt"] = o
        elif "jeansstitch" in low or "jeans_stitch" in low: out["jeans_stitch"] = o
        elif "shirt" in low: out["shirt"] = o
        elif "jeans" in low: out["jeans"] = o
        elif "boots" in low: out["boots"] = o
        elif ("stubble" in low or "beard" in low) and out["stubble"] is None: out["stubble"] = o
        elif "brow" in low and out["brows"] is None and not o.hide_render: out["brows"] = o
        elif "lash" in low and out["lashes"] is None and not o.hide_render: out["lashes"] = o
        elif ("short04" in low or "hair" in low) and out["hair"] is None and not o.hide_render: out["hair"] = o
    if out["body"] is None and mesh_candidates:
        out["body"] = max(mesh_candidates, key=lambda m: len(m.data.vertices))
    return out


def _resolve_master_blend(blend_path: Path | str | None = None) -> Path:
    if blend_path is not None:
        p = Path(blend_path).expanduser().resolve()
        if p.is_file(): return p
        raise FileNotFoundError(f"Requested goyal_hero_master.blend not found: {p}")
    for cand in _SEARCH_PATHS:
        if cand.is_file(): return cand
    raise FileNotFoundError(f"goyal_hero_master.blend not found in any default path: {_SEARCH_PATHS}")


def load_goyal_hero_master(
    col: Any,
    pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_rad: float = 0.0,
    name_prefix: str = "",
    blend_path: Path | str | None = None,
) -> dict[str, Any]:
    """Load pre-baked Goyal S Mo Hero Rig from goyal_hero_master.blend, link to col & position/rotate."""
    src = _resolve_master_blend(blend_path)
    with bpy.data.libraries.load(str(src), link=False) as (df, dt):
        dt.objects = list(df.objects)
    loaded: list[Any] = []
    for obj in dt.objects:
        if obj is None: continue
        if obj.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        if name_prefix:
            obj.name = f"{name_prefix}{obj.name}"
        if col not in obj.users_collection:
            col.objects.link(obj)
        loaded.append(obj)
    handles = _classify_hero_objects(loaded)
    rig = handles["rig"]
    if rig is None or handles["body"] is None:
        raise RuntimeError(f"Invalid goyal_hero_master.blend ({src}): missing rig or body mesh")
    rig.location = Vector((float(pos[0]), float(pos[1]), float(pos[2])))
    rig.rotation_mode = "XYZ"
    rig.rotation_euler = Euler((0.0, 0.0, float(yaw_rad)), "XYZ")
    rig.scale = Vector((1.0, 1.0, 1.0))
    rig.data.pose_position = "POSE"
    bpy.context.view_layer.update()
    return {
        "rig": handles["rig"], "body": handles["body"], "eyes": handles["eyes"], "teeth": handles["teeth"],
        "hair": handles["hair"], "babyhair": handles["babyhair"], "brows": handles["brows"], "lashes": handles["lashes"], "stubble": handles["stubble"],
        "shirt": handles["shirt"], "jeans": handles["jeans"], "boots": handles["boots"], "pockets": handles["pockets"],
        "undershirt": handles["undershirt"], "jeans_stitch": handles["jeans_stitch"],
        "scalp_cap": handles["scalp_cap"], "tongue": handles["tongue"],
        "tear_meniscus": handles["tear_meniscus"], "objects": loaded,
    }


def _verify_master_rig(handles: dict[str, Any], wardrobe_qa: dict[str, Any]) -> dict[str, Any]:
    """Assert every permanent studio quality gate on the baked master rig before saving."""
    rig, body = handles["rig"], handles["body"]
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    ev_b = body.evaluated_get(deps); me_b = ev_b.to_mesh()
    eval_verts = len(me_b.vertices); ev_b.to_mesh_clear()
    base_verts = len(body.data.vertices)
    verts_checked = max(base_verts, eval_verts)
    bones_n = len(rig.data.bones)
    sk = body.data.shape_keys
    facs_keys = (len(sk.key_blocks) - 1) if (sk is not None and len(sk.key_blocks) > 0) else 0
    curve_objs = [o for o in bpy.data.objects if o.type == "CURVES"]
    total_curves = sum(len(o.data.curves) for o in curve_objs)
    baby_obj = handles.get("babyhair") or bpy.data.objects.get("Hero_Goyal_BabyHair")
    baby_curves = len(baby_obj.data.curves) if (baby_obj is not None and baby_obj.type == "CURVES") else 0
    baby_tbn = any(
        m.type == "NODES" and getattr(m, "node_group", None) is not None and m.node_group.name.startswith("GN_Goyal_SurfaceTBN_")
        for m in (baby_obj.modifiers if baby_obj is not None else ())
    )
    has_root_shadow = "goyal_root_shadow" in body.data.attributes
    poke_rays = int(wardrobe_qa.get("undershirt_poke_rays", -1))
    max_stitch_mm = float(wardrobe_qa.get("max_stitch_gap_mm", 99.0))
    rig_origin_err = float(rig.location.length + Vector(rig.rotation_euler).length)
    report = {
        "base_verts": base_verts, "eval_verts": eval_verts, "bones": bones_n,
        "facs_keys": facs_keys, "hair_curve_objects": [o.name for o in curve_objs],
        "total_hair_curves": total_curves, "babyhair_curves": baby_curves,
        "babyhair_surface_tbn": baby_tbn, "has_root_scalp_shadow": has_root_shadow,
        "undershirt_poke_rays": poke_rays, "max_stitch_gap_mm": round(max_stitch_mm, 4),
        "rig_origin_err": round(rig_origin_err, 6),
        "packed_images": sum(1 for im in bpy.data.images if im.packed_file is not None),
    }
    print("[GoyalMaster] VERIFY:", json.dumps(report, indent=2))
    assert verts_checked >= 70000, f"Expected body verts >= 70000, got base={base_verts} eval={eval_verts}"
    assert bones_n >= 195, f"Expected rig bones >= 195, got {bones_n}"
    assert facs_keys >= 20, f"Expected FACS shape keys >= 20, got {facs_keys}"
    assert len(curve_objs) >= 1 and total_curves > 0, f"Expected hair CURVES objects present, got {curve_objs}"
    assert baby_obj is not None and baby_curves >= 1400, f"Expected Hero_Goyal_BabyHair >= 1400 curves, got {baby_curves}"
    assert baby_tbn, "Expected Hero_Goyal_BabyHair bound to GN_Goyal_SurfaceTBN_*"
    assert has_root_shadow, "Expected goyal_root_shadow attribute on Hero_Driver_Body"
    assert poke_rays == 0, f"Expected 0 undershirt poke rays, got {poke_rays}"
    assert max_stitch_mm < 0.5, f"Expected pocket max_stitch_gap_mm < 0.5, got {max_stitch_mm:.3f}"
    assert rig_origin_err < 1e-4, f"Expected rig at origin (0,0,0), err={rig_origin_err}"
    return report


def build_goyal_hero_master(source_blend: Path = SOURCE_BLEND, output_blends: tuple[Path, ...] = OUTPUT_BLENDS) -> dict[str, Any]:
    """Open shooter_mpfb.blend, run all studio hero builders, pack PBR maps, verify & save master .blends."""
    if not source_blend.is_file():
        raise FileNotFoundError(f"Source MPFB blend missing: {source_blend}")
    bpy.ops.wm.open_mainfile(filepath=str(source_blend))
    for ob in list(bpy.data.objects):
        if ob.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(ob, do_unlink=True)
    col = bpy.context.scene.collection
    handles = _classify_hero_objects(list(bpy.data.objects))
    rig, body, eye_obj, teeth_obj = handles["rig"], handles["body"], handles["eyes"], handles["teeth"]
    if rig is None or body is None:
        raise RuntimeError(f"Missing Hero_MPFB_Driver_Rig or Hero_Driver_Body in {source_blend}")
    _reset_rig_origin_rest(rig, pose_mode="REST")
    local_root = rig

    import goyal_hero_babyhair, goyal_hero_hair, goyal_hero_rig_facs, goyal_hero_sculpt, goyal_hero_skin_eyes, goyal_hero_wardrobe  # noqa: E402

    print("[GoyalMaster] 1/6 Sculpting hero face & skull topology...")
    sculpt_res = goyal_hero_sculpt.sculpt_goyal_hero_mesh(body, rig, eye_obj, teeth_obj)
    print("[GoyalMaster] 2/6 Upgrading hero rig bones & IK/FACS controls...")
    rig_res = goyal_hero_rig_facs.upgrade_goyal_hero_rig(rig, body)
    print("[GoyalMaster] 3/6 Building 20+ anatomical FACS shape keys...")
    facs_res = goyal_hero_rig_facs.build_goyal_facs_shapekeys(body, rig)
    print("[GoyalMaster] 4/6 Building AgX skin, pores, eyes & tear meniscus...")
    skin_res = goyal_hero_skin_eyes.build_goyal_hero_skin_and_eyes(body, rig, col, local_root, eye_obj)
    print("[GoyalMaster] 5/6 Building 3D hair, brows, lashes & stubble curves...")
    hair_res = goyal_hero_hair.build_goyal_hero_hair(body, rig, col, local_root, skull_exit_hole=None)
    print("[GoyalMaster] 5b/6 Building soft forehead baby-hair feathering & root scalp shadow...")
    baby_res = goyal_hero_babyhair.build_goyal_hero_babyhair(
        body, rig, col, local_root=local_root, mat_hair=hair_res.get("material_hair"),
    )
    print("[GoyalMaster] 5b/6 BabyHair stats:", json.dumps({k: v for k, v in baby_res.items() if k != "babyhair"}))
    print("[GoyalMaster] 6/6 Building draped Fabric030 overshirt, pockets, crew tee, denim & boots...")
    ward_res = goyal_hero_wardrobe.build_goyal_hero_wardrobe(body, rig, col, local_root)

    _reset_rig_origin_rest(rig, pose_mode="POSE")
    bpy.ops.file.pack_all()
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    final_handles = _classify_hero_objects(list(bpy.data.objects))
    ward_qa = ward_res.get("qa") or (
        goyal_hero_wardrobe.audit_wardrobe_quality(final_handles["shirt"], final_handles["pockets"], final_handles["undershirt"])
        if (final_handles["shirt"] and final_handles["pockets"] and final_handles["undershirt"]) else {}
    )
    report = _verify_master_rig(final_handles, ward_qa)
    for out_p in output_blends:
        out_p.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(out_p), compress=True)
        print(f"[GoyalMaster] Saved {out_p} ({out_p.stat().st_size / (1024 * 1024):.2f} MB)")
    return {
        "sculpt": sculpt_res, "rig": rig_res, "facs_count": len(facs_res) if isinstance(facs_res, (list, tuple, dict)) else 0,
        "skin": skin_res, "hair": hair_res, "babyhair": baby_res, "wardrobe": ward_res, "verify": report,
    }


if __name__ == "__main__":
    build_goyal_hero_master()
