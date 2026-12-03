#!/usr/bin/env python3
"""
audit_animation_scene.py — Zero-bpy Pre-Render Blender 5.3 & Animation Hygiene Auditor.

Usage:
    python3 skills/blender-cinema-animation/scripts/audit_animation_scene.py <episode_src_dir>
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

MAX_LINES = 350
RNA_MESH_COLS = ("vertices", "edges", "polygons", "loops")
_OIDN_GPU_ON_RE = re.compile(r"""["']OIDN_GPU["']\s*(?:\]\s*=|[:,=])\s*["']1["']""")
BLOCKED_DOMAINS = (
    "ihdri.com",
    "freepbr.com",
    "rigmodels.com",
    "readyplayer.me",
    "sharetextures.com",
)


def _const_str(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _const_num(node: ast.AST) -> float | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        inner = _const_num(node.operand)
        return -inner if inner is not None else None
    return None


def _call_name(node: ast.Call) -> str:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return ""


def _has_unclamped_trig(expr: ast.AST) -> bool:
    if isinstance(expr, ast.Call):
        cname = _call_name(expr)
        if cname in ("max", "abs", "clamp", "safe_pow"):
            return False
        if cname in ("sin", "cos"):
            return True
    return any(_has_unclamped_trig(c) for c in ast.iter_child_nodes(expr))


def _expr_refs_faces(expr: ast.AST) -> bool:
    return any(isinstance(n, ast.Attribute) and n.attr == "faces" for n in ast.walk(expr))


def _is_bmesh_bevel(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "bevel"
        and isinstance(node.func.value, ast.Attribute)
        and node.func.value.attr == "ops"
    )


def _uses_bpy(tree: ast.AST, src: str) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(a.name == "bpy" for a in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and node.module and node.module.split(".")[0] == "bpy":
            return True
    return "bpy." in src


def _check_blender53_traps(tree: ast.AST, src: str) -> list[tuple[str, str]]:
    """Detect Blender 5.3 breaking API traps and blocked asset domains via AST."""
    findings: list[tuple[str, str]] = []
    has_mix = "ShaderNodeMix" in src
    has_new_geom = False
    has_pos_literal = False
    has_bevel = False
    saved_face_vars: set[str] = {"orig_faces"}
    saved_face_loops: list[tuple[int, str]] = []

    # Track function-scoped AST nodes so fallback inside iter_action_fcurves is allowed
    def _walk(node: ast.AST, in_fcurve_helper: bool = False) -> None:
        nonlocal has_new_geom, has_pos_literal, has_bevel
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            is_helper = "iter_action_fcurves" in node.name
            to_mesh_lines: dict[str, int] = {}
            mat_append_lines: dict[str, int] = {}
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute) and sub.func.attr == "to_mesh" and sub.args:
                    if isinstance(sub.args[0], ast.Name):
                        mname = sub.args[0].id
                        to_mesh_lines[mname] = min(to_mesh_lines.get(mname, sub.lineno), sub.lineno)
                if (
                    isinstance(sub, ast.Attribute)
                    and sub.attr == "append"
                    and isinstance(sub.value, ast.Attribute)
                    and sub.value.attr == "materials"
                    and isinstance(sub.value.value, ast.Name)
                ):
                    mname = sub.value.value.id
                    mat_append_lines[mname] = max(mat_append_lines.get(mname, 0), sub.lineno)
            for mname, tm_line in to_mesh_lines.items():
                ap_line = mat_append_lines.get(mname)
                if ap_line is not None and tm_line < ap_line:
                    findings.append(("WARN", f"L{tm_line}: to_mesh({mname}) before {mname}.materials.append() (L{ap_line})"))
            for child in ast.iter_child_nodes(node):
                _walk(child, in_fcurve_helper or is_helper)
            return

        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Slice):
            if isinstance(node.value, ast.Attribute) and node.value.attr in RNA_MESH_COLS:
                seg = ast.get_source_segment(src, node.slice) or ""
                if node.slice.step is not None or "::" in seg:
                    findings.append(("FAIL", f"L{node.lineno}: stepped slice .{node.value.attr}[::] crashes Blender 5.3 RNA (4f48192)"))

        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            exp = _const_num(node.right)
            if exp is not None and not float(exp).is_integer() and _has_unclamped_trig(node.left):
                findings.append(("WARN", f"L{node.lineno}: unclamped sin/cos ** {exp:g} may produce NaN (use max(0.0, ...)/abs()/safe_pow)"))

        if _is_bmesh_bevel(node):
            has_bevel = True

        if isinstance(node, ast.Assign) and _expr_refs_faces(node.value):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    saved_face_vars.add(tgt.id)

        if isinstance(node, ast.For):
            if isinstance(node.iter, ast.Name) and node.iter.id in saved_face_vars:
                saved_face_loops.append((node.lineno, node.iter.id))
            elif _expr_refs_faces(node.iter) and any(_is_bmesh_bevel(sub) for sub in ast.walk(node)):
                saved_face_loops.append((node.lineno, "bm.faces"))

        if isinstance(node, ast.Attribute):
            # 1. scene.node_tree (removed in Blender 5.3; use scene.compositing_node_group)
            if node.attr == "node_tree" and isinstance(node.value, ast.Name) and "scene" in node.value.id.lower():
                findings.append(("FAIL", f"L{node.lineno}: scene.node_tree removed in Blender 5.3 (use scene.compositing_node_group)"))
            # 2. .glare_type (removed in Blender 5.3)
            if node.attr == "glare_type":
                findings.append(("FAIL", f"L{node.lineno}: .glare_type removed in Blender 5.3"))
            # 3. Direct .action.fcurves outside iter_action_fcurves()
            if node.attr == "fcurves" and not in_fcurve_helper:
                is_action_val = (
                    (isinstance(node.value, ast.Attribute) and node.value.attr == "action")
                    or (isinstance(node.value, ast.Name) and "action" in node.value.id.lower())
                )
                if is_action_val:
                    findings.append(("FAIL", f"L{node.lineno}: direct .action.fcurves bypasses Blender 5.3 Slotted Actions"))
            # 4. mesh.materials.clear()
            if node.attr == "clear" and isinstance(node.value, ast.Attribute) and node.value.attr == "materials":
                findings.append(("FAIL", f"L{node.lineno}: materials.clear() strips face slots after to_mesh"))

        if isinstance(node, ast.Compare) and has_mix:
            if isinstance(node.left, ast.Attribute) and node.left.attr == "type":
                if any(_const_str(c) == "VALUE" for c in node.comparators):
                    findings.append(("FAIL", f"L{node.lineno}: ShaderNodeMix filtered by .type == 'VALUE' (use [2]/[3] or [6]/[7])"))

        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            val = node.value
            if val == "ShaderNodeNewGeometry":
                has_new_geom = True
            elif val == "Position":
                has_pos_literal = True
            low = val.lower()
            for dom in BLOCKED_DOMAINS:
                if dom in low:
                    findings.append(("FAIL", f"L{node.lineno}: blocked asset domain '{dom}'"))

        for child in ast.iter_child_nodes(node):
            _walk(child, in_fcurve_helper)

    _walk(tree, False)
    if has_bevel:
        for ln, vname in saved_face_loops:
            findings.append(("WARN", f"L{ln}: bmesh.ops.bevel() with saved face list '{vname}' — re-query bm.faces after bevel (3c6c2ff)"))
    if has_new_geom and has_pos_literal:
        findings.append(("WARN", "ShaderNodeNewGeometry 'Position' detected (prefer local TexCoord.Object)"))
    return findings


def _check_animation_hygiene(path: Path, tree: ast.AST, src: str) -> list[tuple[str, str]]:
    """Run camera, build-script, Modal worker, and character animation hygiene checks."""
    findings: list[tuple[str, str]] = []
    name = path.name.lower()
    uses_bpy = _uses_bpy(tree, src)

    # Modal worker OPTIX / OIDN_GPU override check
    if name == "render_on_modal.py":
        has_helper = "get_optix_worker_env" in src
        if not (has_helper or ("OPTIX" in src and bool(_OIDN_GPU_ON_RE.search(src)))):
            findings.append(("WARN", "render_on_modal.py missing OPTIX / OIDN_GPU='1' env override (CPU OIDN / CUDA fallback risk)"))

    # Camera module checks
    if "camera" in name and uses_bpy:
        if "CONSTANT" not in src:
            findings.append(("FAIL", "camera file missing 'CONSTANT' hard-cut interpolation"))
        if "iter_action_fcurves" not in src:
            findings.append(("FAIL", "camera file missing Slotted-Action-safe iter_action_fcurves"))

    # Scene builder motion-blur check
    if name.startswith("build_") and name.endswith("_scene.py"):
        if "use_motion_blur" not in src and "configure_16bit_agx_render" not in src:
            findings.append(("FAIL", "build_*_scene.py missing use_motion_blur / configure_16bit_agx_render"))

    # Character module checks
    if ("character" in name or "actor" in name) and uses_bpy:
        if "iter_action_fcurves" not in src:
            findings.append(("WARN", "character file missing iter_action_fcurves (Slotted Actions)"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name) and "jaw" in tgt.id.lower() and "rad" not in tgt.id.lower():
                        val = _const_num(node.value)
                        if val is not None and 15.0 < abs(val) <= 90.0:
                            findings.append(("FAIL", f"L{node.lineno}: jaw angle {val:g}° exceeds 15° cap"))
            elif isinstance(node, ast.Call):
                for kw in node.keywords:
                    if kw.arg and "jaw" in kw.arg.lower() and "rad" not in kw.arg.lower():
                        val = _const_num(kw.value)
                        if val is not None and 15.0 < abs(val) <= 90.0:
                            findings.append(("FAIL", f"L{node.lineno}: {kw.arg}={val:g}° exceeds 15° cap"))
    return findings


def audit_file(path: Path) -> tuple[str, int, list[tuple[str, str]]]:
    """Audit a single Python file; returns `(status, line_count, findings)`."""
    src = path.read_text(encoding="utf-8")
    lines = src.splitlines()
    nlines = len(lines)
    findings: list[tuple[str, str]] = []

    if nlines > MAX_LINES:
        findings.append(("FAIL", f"{nlines} lines exceeds {MAX_LINES}-line cap"))

    try:
        tree = ast.parse(src, filename=str(path))
    except SyntaxError as exc:
        findings.append(("FAIL", f"SyntaxError L{exc.lineno}: {exc.msg}"))
        return ("FAIL", nlines, findings)

    findings.extend(_check_blender53_traps(tree, src))
    findings.extend(_check_animation_hygiene(path, tree, src))

    has_fail = any(sev == "FAIL" for sev, _ in findings)
    has_warn = any(sev == "WARN" for sev, _ in findings)
    status = "FAIL" if has_fail else ("WARN" if has_warn else "PASS")
    return (status, nlines, findings)


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print("Usage: python3 audit_animation_scene.py <episode_src_dir|file.py>")
        return 2
    target = Path(argv[1]).resolve()
    if target.is_file() and target.suffix == ".py":
        py_files = [target]
    elif target.is_dir():
        py_files = sorted(target.glob("*.py"))
    else:
        print(f"ERROR: path not found: {target}", file=sys.stderr)
        return 2
    if not py_files:
        print(f"ERROR: no *.py files found in {target}", file=sys.stderr)
        return 2

    counts = {"PASS": 0, "WARN": 0, "FAIL": 0}
    print(f"Animation & Blender 5.3 Audit: {target}")
    print(f"{'STATUS':<6} {'LINES':>5}  {'FILE':<28}  NOTES")
    print("-" * 82)
    for pf in py_files:
        status, nlines, findings = audit_file(pf)
        counts[status] += 1
        note = "ok" if not findings else "; ".join(f"[{sev}] {msg}" for sev, msg in findings)
        print(f"{status:<6} {nlines:>5}  {pf.name:<28}  {note}")

    print("-" * 82)
    print(f"Summary: {counts['PASS']} PASS | {counts['WARN']} WARN | {counts['FAIL']} FAIL (total {len(py_files)} files)")
    return 1 if counts["FAIL"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
