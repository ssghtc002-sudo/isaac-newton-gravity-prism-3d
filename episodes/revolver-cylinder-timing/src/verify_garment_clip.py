"""verify_garment_clip.py — Geometry-only (zero render) polo-vs-jeans/body clip audit at QA frames (<= 120 lines).

Run: blender -b -P src/verify_garment_clip.py -- [--frames 892,902,928] [--tol 0.0]
Measures, on the evaluated (armature-deformed) meshes:
  * hem  : polo verts below the jeans waistband (<= 12mm under it) lying OUTSIDE the jeans surface (skirt poking through hip).
  * neck : polo verts z >= 1.30 lying INSIDE the body skin (collar tip / shoulder slit pinprick).
"""
from __future__ import annotations

import sys
from pathlib import Path

import bpy  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_revolver_scene as B  # noqa: E402


def _bvh(obj, deps):
    eo = obj.evaluated_get(deps)
    me = eo.to_mesh()
    mw = eo.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    tris = [tuple(p.vertices) for p in me.polygons]
    bvh = BVHTree.FromPolygons(verts, tris)
    out = (bvh, verts)
    eo.to_mesh_clear()
    return out


def audit(frames: list[int], tol: float) -> int:
    built = B.build_scene(samples=1, scale_pct=25)
    scene = built["scene"]
    shirt = bpy.data.objects["Target_MHCLO_Shirt"]
    pants = bpy.data.objects["Target_MHCLO_Pants"]
    body = built["target"]["body"]
    print("[GarmentClip] shirt modifiers:", [(m.name, m.type) for m in shirt.modifiers], "| pants:", [(m.name, m.type) for m in pants.modifiers], flush=True)
    fails = 0
    for f in frames:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        p_bvh, p_verts = _bvh(pants, deps)
        p_top = max(v.co.z for v in pants.data.vertices) - 0.045  # rest-pose waistband height (pose-independent)
        b_bvh, b_verts = _bvh(body, deps)
        s_bvh, _ = _bvh(shirt, deps)
        _, s_verts = _bvh(shirt, deps)
        hem_out, hem_n, hz = 0.0, 0, []
        for sv, v in zip(shirt.data.vertices, s_verts):
            if sv.co.z < p_top:
                loc, nrm, _, _ = p_bvh.find_nearest(v)
                if loc is not None and (v - loc).length < 0.06:
                    sd = (v - loc).dot(nrm.normalized())
                    if sd > 0.0:
                        hem_n += 1
                        if sd > 0.004:
                            print(f"   hem_vtx idx={sv.index} rest={tuple(round(c, 3) for c in sv.co)} sd={sd * 1000:.1f}mm", flush=True)
                        hz.append(sv.co.z)
                        hem_out = max(hem_out, sd)
        neck_in, neck_n = 0.0, 0
        for sv, v in zip(shirt.data.vertices, s_verts):
            if sv.co.z >= 1.30:
                loc, nrm, _, _ = b_bvh.find_nearest(v)
                if loc is not None:
                    sd = (v - loc).dot(nrm.normalized())
                    if sd < -tol:
                        neck_n += 1
                        print(f"   neck_vtx idx={sv.index} rest={tuple(round(c, 3) for c in sv.co)} sd={sd * 1000:.1f}mm", flush=True)
                        neck_in = max(neck_in, -sd)
        skin_n, skin_max = 0, 0.0
        for bv0, bv in zip(body.data.vertices, b_verts):
            if 1.30 <= bv0.co.z <= 1.46 and abs(bv0.co.x) > 0.03:
                loc, nrm, _, _ = s_bvh.find_nearest(bv)
                if loc is not None and (bv - loc).length < 0.03:
                    sd = (bv - loc).dot(nrm.normalized())
                    if sd > -0.002:
                        skin_n += 1
                        skin_max = max(skin_max, sd + 0.002)
        print(f"[GarmentClip f={f}] skin_within_2mm_of_polo_surface n={skin_n} max_excess={skin_max * 1000:.2f}mm (collar/shoulder pinprick proxy)", flush=True)
        ok = hem_out <= tol and neck_in <= tol
        fails += 0 if ok else 1
        print(f"[GarmentClip f={f}] hem_outside_jeans={hem_out * 1000:.2f}mm (n={hem_n}, z=[{min(hz, default=0):.3f},{max(hz, default=0):.3f}], p_top={p_top:.3f}) | neck_inside_body={neck_in * 1000:.2f}mm (n={neck_n}) -> {'PASS' if ok else 'FAIL'}", flush=True)
    print(f"=== GARMENT CLIP: {'PASSED' if fails == 0 else 'FAILED'} ===", flush=True)
    return fails


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    frames, tol = [892, 902, 928], 0.0
    for i, a in enumerate(argv):
        if a == "--frames":
            frames = [int(x) for x in argv[i + 1].split(",")]
        if a == "--tol":
            tol = float(argv[i + 1])
    return 1 if audit(frames, tol) else 0


if __name__ == "__main__":
    raise SystemExit(main())
