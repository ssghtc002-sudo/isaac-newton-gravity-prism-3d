"""p12_v3_lookdev.py — S3-12 V3 Hollywood Photoreal Bedroom Dressing, Woven Fabric AO & Light Guardrails (<= 180L)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets, studio_animation as SA  # noqa: E402

HERO_POS_V3: tuple[float, float, float] = (0.0, 1.18, 1.18)
RIM_OFFSET_V3: tuple[float, float, float] = (1.32, 0.46, 0.96)   # Inside room (1.32, 1.64, 2.14), clear of closet & wall
ACC_OFFSET_V3: tuple[float, float, float] = (-1.12, 0.42, 0.34)  # Inside room (-1.12, 1.60, 1.52), reinforces warm lamp

# ZERO bare floating wall/mid-air bokeh orb spawns (only real practical bedside lamp & window glow)
BOKEH_POINTS: list[tuple[float, float, float, float, tuple[float, float, float], float]] = []

_NON_FABRIC_RESTORE: dict[str, float] = {
    "Mat_P12_FurnitureWalnut": 0.0,
    "Mat_P12_WalnutTrim": 0.0,
    "Mat_P12_HallwayPlaster": 0.0,
    "Mat_P12_StopSmokeCurl": 0.0,
    "Mat_Goyal_CollarRim_Shadow": 0.0,
}


def _find_principled(mat: Any) -> Any | None:
    if not mat or not getattr(mat, "use_nodes", False) or not mat.node_tree:
        return None
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _splice_crevice_ao(mat: Any, tag: str, dist: float, ao_min: float, only_local: bool = False) -> bool:
    """Multiply mapped geometry Ambient Occlusion into Principled Base Color without clobbering maps or scorch."""
    bsdf = _find_principled(mat)
    if bsdf is None or mat.node_tree.nodes.get(tag) is not None:
        return False
    nt, bc = mat.node_tree, bsdf.inputs["Base Color"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.name, ao.samples, ao.only_local, ao.inputs["Distance"].default_value = tag, 8, bool(only_local), float(dist)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.name, mr.clamp = f"{tag}_MR", True
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(ao_min), 1.0
    mx = nt.nodes.new("ShaderNodeMix")
    mx.name, mx.data_type, mx.blend_type, mx.clamp_factor = f"{tag}_Mul", "RGBA", "MULTIPLY", True
    mx.inputs[0].default_value = 1.0
    if bc.is_linked:
        src = bc.links[0].from_socket
        nt.links.remove(bc.links[0])
        nt.links.new(src, mx.inputs[6])
    else:
        mx.inputs[6].default_value = tuple(bc.default_value)
    nt.links.new(ao.outputs["AO"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mx.inputs[7])
    nt.links.new(mx.outputs[2], bc)
    return True


def _splice_fabric_micro_weave(mat: Any, tag: str, local_root: Any, scale_a: float, scale_b: float, b_str: float, b_dist: float, col_mod: tuple[float, float] | None = None) -> bool:
    """Splice local-space cross-thread cotton micro-weave bump (and optional subtle weave albedo micro-contrast)."""
    bsdf = _find_principled(mat)
    if bsdf is None or mat.node_tree.nodes.get(tag) is not None:
        return False
    nt = mat.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    w1, n2 = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexNoise")
    w1.name, w1.wave_type, w1.bands_direction = tag, "BANDS", "DIAGONAL"
    w1.inputs["Scale"].default_value, w1.inputs["Distortion"].default_value, w1.inputs["Detail"].default_value = float(scale_a), 1.6, 4.0
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value, n2.inputs["Roughness"].default_value = float(scale_b), 6.0, 0.64
    nt.links.new(tc.outputs["Object"], w1.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    mf = nt.nodes.new("ShaderNodeMix")
    mf.data_type, mf.inputs[0].default_value = "FLOAT", 0.42
    nt.links.new(w1.outputs["Fac"], mf.inputs[2])
    nt.links.new(n2.outputs["Fac"], mf.inputs[3])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.name, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = f"{tag}_Bump", float(b_str), float(b_dist)
    nt.links.new(mf.outputs[0], bmp.inputs["Height"])
    nrm = bsdf.inputs["Normal"]
    if nrm.is_linked:
        prev = nrm.links[0].from_socket
        nt.links.remove(nrm.links[0])
        nt.links.new(prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], nrm)
    if col_mod is not None:
        bc = bsdf.inputs["Base Color"]
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, float(col_mod[0]), float(col_mod[1])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
        if bc.is_linked:
            src = bc.links[0].from_socket
            nt.links.remove(bc.links[0])
            nt.links.new(src, mx.inputs[6])
        else:
            mx.inputs[6].default_value = tuple(bc.default_value)
        nt.links.new(mf.outputs[0], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], mx.inputs[7])
        nt.links.new(mx.outputs[2], bc)
    return True


def _strip_false_v3_shirt_nodes() -> int:
    """Undo accidental V3_ShirtBump/AO on walnut furniture, plaster & smoke matched via 'top' object-name substring."""
    cleaned = 0
    for mname, sheen_v in _NON_FABRIC_RESTORE.items():
        mat = bpy.data.materials.get(mname)
        bsdf = _find_principled(mat)
        if bsdf is None:
            continue
        nt = mat.node_tree
        if (mx := nt.nodes.get("V3_CreviceAOMix")) is not None and mx.inputs[6].is_linked:
            src = mx.inputs[6].links[0].from_socket
            for lk in list(bsdf.inputs["Base Color"].links):
                nt.links.remove(lk)
            nt.links.new(src, bsdf.inputs["Base Color"])
        for nm in ("V3_CreviceAO", "V3_CreviceAOMix"):
            if (nd := nt.nodes.get(nm)) is not None:
                nt.nodes.remove(nd)
        if (tag_nd := nt.nodes.get("V3_ShirtBump")) is not None:
            if bsdf.inputs["Normal"].is_linked and bsdf.inputs["Normal"].links[0].from_node.type == "BUMP":
                b_nd = bsdf.inputs["Normal"].links[0].from_node
                prev = b_nd.inputs["Normal"].links[0].from_socket if b_nd.inputs["Normal"].is_linked else None
                for lk in list(bsdf.inputs["Normal"].links):
                    nt.links.remove(lk)
                if prev is not None:
                    nt.links.new(prev, bsdf.inputs["Normal"])
                nt.nodes.remove(b_nd)
            nt.nodes.remove(tag_nd)
        if "Sheen Weight" in bsdf.inputs and not bsdf.inputs["Sheen Weight"].is_linked:
            bsdf.inputs["Sheen Weight"].default_value = float(sheen_v)
        cleaned += 1
    return cleaned


def _add_nightstand_hardcover_books(col: Any, parent: Any) -> list[Any]:
    """Load real Poly Haven `book_encyclopedia_set_01` (2k), stack 3 flat hardcovers flush on far nightstand corner."""
    if bpy.data.objects.get("Prop_P12_NightstandBooksRoot") is not None:
        return []
    try:
        imp = cc0_assets.load_polyhaven_model(
            "book_encyclopedia_set_01", res="1k", root_name="_Tmp_P12_BooksImport",
            collection=col, target_max_dim_m=None, ground_z0=True,
        )
    except Exception:
        return []
    bpy.context.view_layer.update()
    meshes = sorted((o for o in imp.children_recursive if o.type == "MESH"), key=lambda o: o.name)
    keep = meshes[:3]
    drop = [o for o in imp.children_recursive if o not in keep]
    root = bpy.data.objects.new("Prop_P12_NightstandBooksRoot", None)
    root.empty_display_type, root.empty_display_size, root.hide_render, root.hide_viewport = "PLAIN_AXES", 0.05, True, True
    root.location, root.parent = Vector((-0.875, 1.585, 0.580)), parent
    col.objects.link(root)

    sc, z_cur, yaws = 0.64, 0.0, (96.0, 85.0, 101.0)
    kept_objs: list[Any] = [root]
    for idx, (bk, yaw) in enumerate(zip(keep, yaws)):
        bk.name, bk.parent = f"Prop_P12_NightstandBook_{idx + 1:02d}", root
        bk.matrix_parent_inverse.identity()
        bk.rotation_mode = "XYZ"
        bk.scale = Vector((sc, sc, sc))
        bk.rotation_euler = Euler((0.0, 0.5 * math.pi, math.radians(yaw)), "XYZ")
        bk.location = Vector((0.0, 0.0, 0.0))
        bpy.context.view_layer.update()
        pts = [bk.matrix_world @ Vector(c) for c in bk.bound_box]
        cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
        cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
        z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
        bk.location += Vector((root.location.x - cx + 0.002 * (idx - 1), root.location.y - cy, (0.580 + z_cur) - z0))
        z_cur += max(0.012, z1 - z0) - 0.0005
        for mat in bk.data.materials:
            if mat is not None:
                _splice_crevice_ao(mat, "V3_BookAO", dist=0.06, ao_min=0.58, only_local=False)
        kept_objs.append(bk)

    for ob in drop:
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.objects.remove(imp, do_unlink=True)
    try: bpy.data.orphans_purge(do_recursive=True)
    except Exception: pass
    return kept_objs


def _enrich_duvet_and_pillows(local_root: Any) -> dict[str, int]:
    """Deepen woven duvet & hotel pillow cotton micro-weave and geometry crevice AO for crisp 720p @ 24 spp folds."""
    st = {"duvet": 0, "pillows": 0}
    for mname in ("Mat_P12_NavyCharcoalDuvet", "Mat_P12_DuvetCuffSlate"):
        if (mat := bpy.data.materials.get(mname)) is None:
            continue
        _splice_crevice_ao(mat, "V3_DuvetCreviceAO", dist=0.16, ao_min=0.42, only_local=False)
        _splice_fabric_micro_weave(mat, "V3_DuvetMicroWeave", local_root, 165.0, 62.0, 0.34, 0.00075, col_mod=(0.92, 1.04))
        st["duvet"] += 1
    if (slp := bpy.data.materials.get("Mat_P12_SleepPillowCotton")) is not None:
        for nd in slp.node_tree.nodes:
            if nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Min"].default_value) - 0.50) < 0.02:
                nd.inputs["To Min"].default_value = 0.42
        _splice_fabric_micro_weave(slp, "V3_SleepWeave", local_root, 240.0, 88.0, 0.24, 0.00055, col_mod=(0.94, 1.03))
        st["pillows"] += 1
    pil_mats = ["Mat_P12_SingleCotton"] + [f"Mat_P12_StackCotton_{i:02d}" for i in range(1, 8)]
    for mname in pil_mats:
        if (mat := bpy.data.materials.get(mname)) is None or not mat.node_tree:
            continue
        is_single = (mname == "Mat_P12_SingleCotton")
        _splice_crevice_ao(mat, "V3_PillowCreviceAO", dist=0.14 if is_single else 0.11, ao_min=0.44 if is_single else 0.50, only_local=False)
        for nd in mat.node_tree.nodes:
            if nd.type == "BUMP":
                sv = float(nd.inputs["Strength"].default_value)
                if abs(sv - 0.36) < 0.02:
                    nd.inputs["Strength"].default_value, nd.inputs["Distance"].default_value = (0.52, 0.00085) if is_single else (0.44, 0.00065)
                elif abs(sv - 0.16) < 0.02:
                    nd.inputs["Strength"].default_value, nd.inputs["Distance"].default_value = (0.46, 0.0036) if is_single else (0.22, 0.0018)
            elif is_single and nd.type == "BSDF_PRINCIPLED":
                for k, v in (("Sheen Weight", 0.68), ("Specular IOR Level", 0.03)):
                    if (s := nd.inputs.get(k)) is not None:
                        if s.is_linked and s.links[0].from_node.type == "MATH":
                            s.links[0].from_node.inputs[0].default_value = v
                        elif not s.is_linked:
                            s.default_value = v
        if is_single:
            _splice_fabric_micro_weave(mat, "V3_SingleCottonWeave", None, 72.0, 14.0, 0.44, 0.0022, col_mod=(0.91, 1.04))
        _splice_fabric_micro_weave(mat, "V3_PillowSlub", None, 310.0, 120.0, 0.22 if is_single else 0.16, 0.00042 if is_single else 0.00035, col_mod=None)
        st["pillows"] += 1
    return st


def _keyframe_v3_lights_and_bokeh(C: Any, v3_info: dict[str, Any]) -> None:
    """Keep V3 lights invisible to camera, dim cleanly for Beat 4B X-Ray & softly dim Beat 6C for warm 5:55 AM contrast."""
    tf = int(getattr(C, "TOTAL_FRAMES", 1440))
    b4b0, b4b1 = tuple(getattr(C, "BEATS", {}).get("4B_XRAY_SNOWBALL", (697, 936)))
    b6b1 = int(getattr(C, "BEATS", {}).get("6B_CLOCK_555", (1213, 1284))[1])
    for key in ("rim", "accent"):
        lo = v3_info.get(key)
        if lo is None or lo.data is None:
            continue
        lo.visible_camera = False
        e0 = float(lo.data.energy)
        for fr, val in ((1, e0), (b4b0 - 1, e0), (b4b0, e0 * 0.12), (b4b1, e0 * 0.12), (b4b1 + 1, e0), (b6b1, e0), (b6b1 + 1, e0 * 0.30), (tf, e0 * 0.30)):
            lo.data.energy = float(val)
            lo.data.keyframe_insert("energy", frame=int(fr))
        SA.set_fcurve_interp(lo.data, "CONSTANT", data_paths=("energy",))
    for ob in list(bpy.data.objects):
        if ob.name.startswith("V3_Bokeh_"):
            bpy.data.objects.remove(ob, do_unlink=True)


def finalize_v3_bedroom(scene: Any, col: Any, C: Any, v3_info: dict[str, Any], props_info: dict[str, Any] | None = None, env_root: Any = None) -> dict[str, Any]:
    """Post-V3LOOK bedroom polish: guardrails, luxury stacked books on far nightstand corner, duvet/pillow AO & weave."""
    _ = scene
    cleaned = _strip_false_v3_shirt_nodes()
    _keyframe_v3_lights_and_bokeh(C, v3_info)
    props_root = (props_info.get("props_root") if isinstance(props_info, dict) else None) or env_root
    books = _add_nightstand_hardcover_books(col, props_root)
    fab = _enrich_duvet_and_pillows(env_root)
    return {"cleaned_non_fabric": cleaned, "books": len(books), "fabric_enriched": fab}
