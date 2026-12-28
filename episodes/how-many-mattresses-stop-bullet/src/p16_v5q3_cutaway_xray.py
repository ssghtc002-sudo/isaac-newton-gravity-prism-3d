"""p16_v5q3_cutaway_xray.py — S3-16 QA-R3 Beat 1C Filled Cutaway+Bullet & Beat 4B-5 X-Ray Coils/Wisps/Sparks/Progression (<= 330L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p16_v5q2_polish as Q2P, p16_xray_coils as XRAY, studio_animation as SA  # noqa: E402


def _clear_keys(id_block: Any) -> None:
    if id_block is not None and getattr(id_block, "animation_data", None):
        id_block.animation_data_clear()


def _patch_radial_clip(mat: Any, new_r0: float, new_r1: float) -> bool:
    """Expand X-ray radial MapRange clip radius so interior foam/backing seals the 10:30..1:30 bezel parallax arc."""
    if mat is None or not mat.use_nodes or not mat.node_tree: return False
    hit = False
    for nd in mat.node_tree.nodes:
        if nd.type == "MAP_RANGE" and 0.040 <= float(nd.inputs["From Min"].default_value) <= 0.048 and abs(float(nd.inputs["To Min"].default_value) - 1.0) < 0.05 and abs(float(nd.inputs["To Max"].default_value)) < 0.05:
            nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = float(new_r0), float(new_r1)
            hit = True
    return hit


def _make_backlit_wisp_mat(name: str, ref_obj: Any, base_lo: tuple[float, float, float, float], base_hi: tuple[float, float, float, float], alpha_lo: float, alpha_hi: float, lens_root: Any = None, ap_keys: list[tuple[int, float]] | None = None, clip_r: float = 0.0) -> bpy.types.Material:
    """Soft shaded translucent cotton fiber wisps (feathered Fresnel + noise alpha, shadow bypass, ZERO stark #FFFFFF!)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out, bs, tl, tr, lw, ns, mx_tl, mx_a = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTranslucent", "ShaderNodeBsdfTransparent", "ShaderNodeLayerWeight", "ShaderNodeTexNoise", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, lw.inputs["Blend"].default_value = 95.0, 5.0, 0.45
    nt.links.new(XRAY._tex_vec(nt, ref_obj, (8.0, 8.0, 8.0)), ns.inputs["Vector"])
    col_s = XRAY._mix_c(nt, ns.outputs["Fac"], base_lo, base_hi)
    nt.links.new(col_s, bs.inputs["Base Color"]); nt.links.new(col_s, tl.inputs["Color"])
    XRAY._set_bsdf(bs, Metallic=0.0, Roughness=0.94, **{"Diffuse Roughness": 0.90, "Sheen Weight": 0.28, "Specular IOR Level": 0.04, "Subsurface Weight": 0.14, "Emission Strength": 0.0})
    mx_tl.inputs["Fac"].default_value = 0.34
    nt.links.new(bs.outputs["BSDF"], mx_tl.inputs[1]); nt.links.new(tl.outputs["BSDF"], mx_tl.inputs[2])
    soft = XRAY._mn(nt, "ADD", alpha_lo, XRAY._mn(nt, "MULTIPLY", XRAY._mn(nt, "POWER", XRAY._mn(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], True), 1.5, True), alpha_hi - alpha_lo, True), True)
    op = XRAY._mn(nt, "MULTIPLY", soft, XRAY._mr(nt, ns.outputs["Fac"], 0.18, 0.85, 0.55, 1.0), True)
    nt.links.new(op, mx_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(mx_tl.outputs["Shader"], mx_a.inputs[2])
    fac = XRAY._mr(nt, XRAY._radial_yz(nt, lens_root, ap_keys), clip_r, clip_r + 0.0020, 1.0, 0.0) if (lens_root is not None and ap_keys is not None and clip_r > 0.0) else None
    XRAY._wire_fade(nt, mx_a.outputs["Shader"], out, fac=fac, cull_bf=False, shadow_bypass=True)
    return m


def _polish_beat1c_cutaway(col: Any, gun: dict[str, Any], xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Beat 1C (f163..336): Dense cream foam+cotton+non-woven sleeves (0 hollow orange box) + prominent front bullet + bending coil."""
    root = xray.get("single_cutaway_root") or bpy.data.objects.get("Hero_P16_SingleCutawayRoot")
    if root is None: return {"b1c_q3": False}
    hx, ht, f0, f1 = float(C.MATTRESS_HALF_X), 0.5 * float(C.MATTRESS_THICK), int(C.BEATS["1C_HOLLOW_SPRINGS"][0]), int(C.BEATS["1C_HOLLOW_SPRINGS"][1])

    # 1. Retone ComfortFoam to warm creamy memory foam (NOT neon orange!) & DarkFelt to soft charcoal-taupe quilted felt
    Q2P._patch_mix_colors("Mat_P16_SingleCutaway_ComfortFoam", (0.56, 0.46, 0.32, 1.0), (0.76, 0.66, 0.50, 1.0))
    Q2P._patch_mix_colors("Mat_P16_SingleCutaway_DarkFelt", (0.14, 0.12, 0.10, 1.0), (0.25, 0.22, 0.18, 1.0))
    Q2P._patch_mix_colors("Mat_P16_SingleCutaway_Cotton", (0.72, 0.68, 0.62, 1.0), (0.88, 0.85, 0.79, 1.0))
    m_cot = bpy.data.materials.get("Mat_P16_SingleCutaway_Cotton")
    m_cfm = bpy.data.materials.get("Mat_P16_SingleCutaway_ComfortFoam")

    # 2. Replace empty hollow cavity with dense multi-layered cream memory foam + thick white cotton batting fill + carved bullet furrow
    if (bf_o := bpy.data.objects.get("Hero_P16_Cutaway_BackFill")) is not None and bf_o.type == "MESH":
        bm_f, nx, nz = bmesh.new(), 36, 24
        x_a, x_b, z_a, z_b = -0.395, hx - 0.018, 0.355, 1.115
        fg = []
        for iz in range(nz + 1):
            row, z = [], SA.lerp(z_a, z_b, iz / nz)
            for ix in range(nx + 1):
                x = SA.lerp(x_a, x_b, ix / nx)
                z_ch = 0.822 - 0.036 * SA.smoothstep(-0.24, 0.44, x)
                furrow = math.exp(-((z - z_ch) / 0.052) ** 2) * SA.smoothstep(-0.34, -0.18, x)
                edge_pad = SA.smoothstep(0.95, 1.09, z) + SA.smoothstep(0.50, 0.37, z) + SA.smoothstep(-0.22, -0.38, x)
                y_val = -0.022 - 0.048 * min(1.0, edge_pad) + 0.042 * furrow + 0.008 * math.sin(14.0 * x + 11.0 * z) + 0.004 * math.cos(25.0 * z - 19.0 * x)
                row.append(bm_f.verts.new((x, max(-ht + 0.022, min(0.068, y_val)), z)))
            fg.append(row)
        for iz in range(nz):
            for ix in range(nx):
                fc = bm_f.faces.new((fg[iz][ix], fg[iz][ix + 1], fg[iz + 1][ix + 1], fg[iz + 1][ix]))
                fc.smooth = True
                fc.material_index = 0 if (iz < 5 or iz > nz - 6 or ix < 4 or (iz % 5 == 0)) else 1
        # Sculpt dense fibrous white cotton batting bolsters tucked between coil rows & along cutaway perimeter
        def _puff(cx: float, cy: float, cz: float, rx: float, ry: float, rz: float, ph: float, mi: int = 0) -> None:
            res = bmesh.ops.create_icosphere(bm_f, subdivisions=2, radius=1.0)
            for v in res["verts"]:
                w = 0.62 + 0.38 * abs(math.sin(3.4 * v.co.x + 2.5 * v.co.y + ph) * math.cos(3.0 * v.co.z - 2.3 * v.co.x - ph))
                v.co = Vector((cx + rx * v.co.x * w, cy + ry * v.co.y * w, cz + rz * v.co.z * w))
            for f in {fc for v in res["verts"] for fc in v.link_faces}: f.smooth, f.material_index = True, mi
        for k in range(16):
            tx = SA.lerp(-0.34, 0.86, k / 15.0)
            _puff(tx, -0.072, 1.068, 0.056, 0.052, 0.032, k * 1.9, 0)
            _puff(tx, -0.068, 0.395, 0.056, 0.050, 0.030, k * 2.3 + 0.7, 0)
            _puff(tx, -0.048, 0.560, 0.052, 0.036, 0.024, k * 1.7 + 1.1, 1 if k % 2 else 0)
            _puff(tx, -0.048, 0.918, 0.052, 0.036, 0.024, k * 2.1 + 0.3, 1 if k % 3 else 0)
        for k in range(8):
            tz = SA.lerp(0.44, 1.02, k / 7.0)
            _puff(-0.355, -0.064, tz, 0.038, 0.054, 0.044, k * 2.7, 0)
        Q2P._replace_mesh_from_bm(bf_o, bm_f, [m_cot, m_cfm])
        SA.keyframe_visibility(bf_o, [(f0, f1)], total_frames=tf)

    # 3. Rebuild pocket sleeves as REAL matte non-woven white fabric pockets (cut open cleanly on front half, ZERO glass bottles!)
    if (m_slv := bpy.data.materials.get("Mat_P16_Cutaway_PocketSleeve")) is not None:
        m_slv.use_nodes = True; nt_s = m_slv.node_tree; nt_s.nodes.clear()
        out_s, bs_s, tr_s, ns_s, vor_s, bmp_s, mx_s = (nt_s.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeTexNoise", "ShaderNodeTexVoronoi", "ShaderNodeBump", "ShaderNodeMixShader"))
        tv = XRAY._tex_vec(nt_s, root, (12.0, 12.0, 12.0))
        ns_s.inputs["Scale"].default_value, ns_s.inputs["Detail"].default_value, vor_s.feature, vor_s.inputs["Scale"].default_value = 64.0, 6.0, "F1", 160.0
        nt_s.links.new(tv, ns_s.inputs["Vector"]); nt_s.links.new(tv, vor_s.inputs["Vector"])
        web = XRAY._mn(nt_s, "ADD", XRAY._mn(nt_s, "MULTIPLY", ns_s.outputs["Fac"], 0.65), XRAY._mn(nt_s, "MULTIPLY", vor_s.outputs["Distance"], 0.35), True)
        nt_s.links.new(XRAY._mix_c(nt_s, web, (0.72, 0.69, 0.64, 1.0), (0.86, 0.84, 0.80, 1.0)), bs_s.inputs["Base Color"])
        bmp_s.inputs["Strength"].default_value, bmp_s.inputs["Distance"].default_value = 0.24, 0.0005
        nt_s.links.new(web, bmp_s.inputs["Height"]); nt_s.links.new(bmp_s.outputs["Normal"], bs_s.inputs["Normal"])
        XRAY._set_bsdf(bs_s, Metallic=0.0, Roughness=0.94, **{"Diffuse Roughness": 0.88, "Sheen Weight": 0.50, "Specular IOR Level": 0.04, "Subsurface Weight": 0.16, "Emission Strength": 0.0})
        mx_s.inputs["Fac"].default_value = 0.84
        nt_s.links.new(tr_s.outputs["BSDF"], mx_s.inputs[1]); nt_s.links.new(bs_s.outputs["BSDF"], mx_s.inputs[2])
        XRAY._wire_fade(nt_s, mx_s.outputs["Shader"], out_s, cull_bf=False, shadow_bypass=True)
    if (slv_o := bpy.data.objects.get("Hero_P16_Cutaway_CoilSleeves")) is not None and slv_o.type == "MESH":
        bm_s, xs, zs = bmesh.new(), [-0.28, -0.09, 0.10, 0.29, 0.48, 0.67, 0.84], [0.47, 0.65, 0.83, 1.00]
        for cx in xs:
            for cz in zs:
                y_fr = -0.032 if abs(cz - 0.83) < 0.04 else -0.056  # Recess sleeves cleanly behind front coil faces + open along bullet path
                rgs = [[bm_s.verts.new((cx + r * math.cos(a), SA.lerp(y_fr, 0.064, i / 8.0), cz + r * math.sin(a))) for k in range(18) for a in (2.0 * math.pi * k / 18.0,) for r in (0.044 * (0.95 + 0.05 * math.sin(3.0 * math.pi * i / 8.0)),)] for i in range(9)]
                for i in range(8): [setattr(bm_s.faces.new((rgs[i][k], rgs[i + 1][k], rgs[i + 1][(k + 1) % 18], rgs[i][(k + 1) % 18])), "smooth", True) for k in range(18)]
        Q2P._replace_mesh_from_bm(slv_o, bm_s)
        SA.keyframe_visibility(slv_o, [(f0, f1)], total_frames=tf)

    # 4. Prominent gleaming Hero_P16_CutawayBullet IN FRONT of front coils (f163..336 INCLUSIVE!) + backlit cotton wisps + bending coil
    trk, b_c = bpy.data.objects.get("Hero_P16_CutawayBulletTrk"), bpy.data.objects.get("Hero_P16_CutawayBullet")
    if trk is not None and b_c is not None:
        _clear_keys(trk); _clear_keys(b_c)
        p0, p1 = Vector((-0.26, -0.144, 0.840)), Vector((0.48, -0.138, 0.785))
        dir_v = (p1 - p0).normalized(); q_al = dir_v.to_track_quat("Y", "Z")
        b_c.scale = Vector((3.35, 3.35, 3.35)); b_c.rotation_mode = "XYZ"
        for fr in sorted(set(list(range(f0, f1 + 1, 4)) + [f0, 168, 240, f1])):
            u = (fr - f0) / float(max(1, f1 - f0))
            trk.location, trk.rotation_mode, trk.rotation_quaternion = p0.lerp(p1, u), "QUATERNION", q_al
            trk.keyframe_insert("location", frame=fr); trk.keyframe_insert("rotation_quaternion", frame=fr)
            b_c.rotation_euler = Euler((0.0, u * 18.0 * math.pi, 0.0), "XYZ"); b_c.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(trk, "LINEAR"); SA.set_fcurve_interp(b_c, "LINEAR")
        SA.keyframe_visibility(b_c, [(f0, f1)], total_frames=tf)
        if (src_b := gun.get("bullet") or bpy.data.objects.get("Hero_P16_Bullet")) is not None:
            SA.keyframe_visibility(src_b, [(int(C.EV["shot1_fire"]), f0 - 1), (f1 + 1, int(C.EV["rewind_end"])), (int(C.EV["shot2_fire"]), int(C.BEATS["5_XRAY_FOAM_STOP"][1]))], total_frames=tf)
        # Light-linked copper rim glint directly on CutawayBullet so it gleams unmistakably across f168/240/336
        if (lo_b := bpy.data.objects.get("L_P16_CutawayBulletRim")) is not None and lo_b.data:
            lo_b.location, lo_b.data.energy, lo_b.data.shadow_soft_size = Vector((0.07, -0.05, 0.06)), 14.0, 0.025
            ll_cb = bpy.data.collections.get("LL_P16_CutawayBulletOnly") or bpy.data.collections.new("LL_P16_CutawayBulletOnly")
            if b_c.name not in ll_cb.objects: ll_cb.objects.link(b_c)
            if hasattr(lo_b, "light_linking"): lo_b.light_linking.receiver_collection = ll_cb
            SA.keyframe_visibility(lo_b, [(f0, f1)], total_frames=tf)
        # Replace lumpy wake balls with backlit translucent torn cotton fiber wisps streaming cleanly behind the bullet
        if (wk_o := bpy.data.objects.get("Hero_P16_CutawayBulletWake")) is not None and wk_o.type == "MESH":
            m_wsp = _make_backlit_wisp_mat("Mat_P16_Cutaway_BacklitWisps", trk, (0.64, 0.59, 0.52, 1.0), (0.86, 0.82, 0.75, 1.0), 0.16, 0.58)
            bm_w = bmesh.new()
            for k in range(36):
                ang = 2.0 * math.pi * k / 36.0 + 0.25 * math.sin(k * 1.9)
                ln = 0.055 + 0.145 * ((k * 13) % 11) / 10.0
                r0, r1 = 0.008 + 0.010 * ((k * 5) % 4) / 3.0, 0.024 + 0.036 * ((k * 7) % 5) / 4.0
                pts = [Vector((SA.lerp(r0, r1, u ** 0.85) * math.cos(ang + 0.45 * u) + 0.004 * math.sin(5.5 * u + k), -0.018 - ln * u, SA.lerp(r0, r1, u ** 0.85) * math.sin(ang + 0.45 * u) + 0.005 * math.cos(4.8 * u - k))) for i in range(13) for u in (i / 12.0,)]
                rgs = [[bm_w.verts.new(p + (0.0018 * (1.0 - 0.72 * (i / 12.0))) * (math.cos(2.0 * math.pi * j / 6.0) * nm + math.sin(2.0 * math.pi * j / 6.0) * bn)) for j in range(6)]
                       for i, p in enumerate(pts) for tan in ((pts[min(12, i + 1)] - pts[max(0, i - 1)]).normalized(),) for bn in (tan.cross(Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized(),) for nm in (bn.cross(tan).normalized(),)]
                for i in range(12): [setattr(bm_w.faces.new((rgs[i][j], rgs[i + 1][j], rgs[i + 1][(j + 1) % 6], rgs[i][(j + 1) % 6])), "smooth", True) for j in range(6)]
            Q2P._replace_mesh_from_bm(wk_o, bm_w, [m_wsp]); wk_o.visible_shadow = False
            SA.keyframe_visibility(wk_o, [(f0, f1)], total_frames=tf)

    # 5. Animate visible bending/vibrating front coil springs right as the bullet sweeps past them (f168 -> f240 -> f336)
    if (coils_o := bpy.data.objects.get("Hero_P16_SingleCutaway_Coils")) is not None and coils_o.type == "MESH":
        if not coils_o.data.shape_keys: coils_o.shape_key_add(name="Basis", from_mix=False)
        for sk_nm, x_hit, z_hit, f_hit in (("BulletFlexMid", 0.10, 0.83, 224), ("BulletFlexRight", 0.42, 0.80, 290)):
            sk = coils_o.data.shape_keys.key_blocks.get(sk_nm) or coils_o.shape_key_add(name=sk_nm, from_mix=False)
            for idx, v in enumerate(coils_o.data.vertices):
                w = math.exp(-(((v.co.x - x_hit) / 0.095) ** 2 + ((v.co.z - z_hit) / 0.085) ** 2)) * SA.smoothstep(-0.02, -0.10, v.co.y)
                dz_s = 1.0 if v.co.z >= z_hit else -1.0
                sk.data[idx].co = Vector((v.co.x + 0.022 * w, v.co.y + 0.018 * w, v.co.z + 0.020 * dz_s * w))
            for fr in sorted(set([f0, f_hit - 4, f_hit, f_hit + 12, f_hit + 26, f_hit + 42, f1])):
                if fr < f0 or fr > f1: continue
                dt = float(fr - f_hit)
                sk.value = 0.0 if dt < 0.0 else max(-0.25, min(1.0, 0.65 * math.exp(-dt * 0.04) * math.sin(dt * 0.42) + 0.82 * SA.smoothstep(0.0, 8.0, dt)))
                sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(coils_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    return {"b1c_q3": True}


def _polish_xray_beats4b5(col: Any, gun: dict[str, Any], xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Beats 4B-5 (f743..1176): Continuous coils (0 severed ends), sealed top bezel arc, soft cotton wisps, molten sparks & f1080->1158 progression."""
    _ = col; f0, f1, zl = int(C.BEATS["4B_XRAY_COIL_TUMBLE"][0]), int(C.BEATS["5_XRAY_FOAM_STOP"][1]), float(C.Z_LINE)
    yf, yb, lens_root, stack_root = float(C.Y_STACK_FRONT), float(C.Y_STACK_BACK), xray.get("lens_root"), xray.get("stack_root")
    f_cc, f_stp = int(C.EV["coil_clip"]), int(C.EV["bullet_stop"])

    # 1. Rebuild all 3 HeroClipCoils continuously across the ENTIRE coil zone Y=0.244..0.735 -> ZERO severed ends at f786/f864!
    clip_specs = (("Hero_P16_XRay_HeroClipCoil_F786", float(C.bullet_pos_at(float(f_cc))[1]), f_cc - 2, 0.0145, -0.0045),
                  ("Hero_P16_XRay_HeroClipCoil_Y455", float(C.Y_COIL_CLIP), f_cc + 19, 0.0290, -0.0115),
                  ("Hero_P16_XRay_HeroClipCoil_F864", float(C.bullet_pos_at(float(C.EV["tumble_90"]))[1]) - 0.005, int(C.EV["tumble_90"]) - 4, 0.0135, -0.0052))
    for nm, y_ctr, f_hit, z_off, x_sh in clip_specs:
        if (co := bpy.data.objects.get(nm)) is None or co.type != "MESH": continue
        bm_h = bmesh.new()
        XRAY._sweep_helix(bm_h, x_sh, zl + z_off, yf + 0.004, 0.736, lambda u: 0.0102, 0.00155, 21.5, n_st=420, n_rg=12, ph0=0.4 + z_off * 18.0)
        Q2P._replace_mesh_from_bm(co, bm_h)
        co.shape_key_add(name="Basis", from_mix=False); sk = co.shape_key_add(name="ImpactFlex", from_mix=False)
        for idx, v in enumerate(co.data.vertices):
            w = math.exp(-((v.co.y - y_ctr) / 0.018) ** 2) * SA.smoothstep(zl + z_off + 0.014, zl + z_off - 0.012, v.co.z)
            sk.data[idx].co = Vector((v.co.x - 0.0024 * w, v.co.y + 0.0085 * w, v.co.z + 0.0065 * w))
        for fr in sorted(set([f0, f_hit - 2, f_hit - 1] + list(range(f_hit, min(908, f_hit + 72) + 1, 2)) + [908])):
            dt = float(fr - f_hit); sk.value = 0.0 if dt < 0.0 else max(-0.20, min(1.0, 0.72 * math.exp(-dt * 0.055) * math.sin(dt * 0.55) + 0.78 * SA.smoothstep(0.0, 3.0, dt))); sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(co.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(co, [(f0, 908)], total_frames=tf)

    # 2. Seal top bezel arc (10:30..1:30) blue exterior leak: expand radial clip past parallax margin & enlarge FoamWrap/FilledInterior!
    for mnm in ("Mat_P16_XRay_DarkQuiltBacking", "Mat_P16_XRay_MemoryFoam", "Mat_V5_P16_SpunbondSleeve", "Mat_P16_XRay_PocketCoilSteel", "Mat_P16_XRay_HeroClipCoilSteel"):
        _patch_radial_clip(bpy.data.materials.get(mnm), 0.054, 0.056)
    if (fi := bpy.data.objects.get("Hero_P16_XRay_FilledInterior")) is not None and fi.type == "MESH":
        bm_in = bmesh.new(); XRAY._add_box(bm_in, -0.044, -0.025, yf - 0.02, yb + 0.02, zl - 0.135, zl + 0.135, mi=0)
        Q2P._replace_mesh_from_bm(fi, bm_in)

    # 3. Rebuild FoamWrap wider (lim=0.064 seals top bezel!) + dramatic f1080->f1158 wrap collar progression!
    if (fw := bpy.data.objects.get("Hero_P16_XRay_FoamWrap")) is not None and fw.type == "MESH":
        f_wrap, ny, nz, lim, x_back = int(C.EV["foam_wrap_start"]), 64, 64, 0.064, -0.025
        ax = lambda n: [lim * math.copysign(0.34 * abs(s) + 0.66 * (abs(s) ** 1.55), s) for i in range(n + 1) for s in (-1.0 + 2.0 * i / float(n),)]
        ys, zs = ax(ny), ax(nz)
        def _fco(y: float, z: float, wrapped: bool) -> Vector:
            d = XRAY._slug_2d_sdf(y, z); org = 0.00018 * math.sin(95.0 * y + 75.0 * z) * math.cos(85.0 * z - 65.0 * y)
            lip = SA.smoothstep(-0.0010, 0.0055, d)
            in_wake = SA.smoothstep(-0.0010, -0.0150, y) * math.exp(-(((z - 0.0004) / 0.0092) ** 2.0))
            fw_b = SA.smoothstep(-0.0040, 0.0140, y) * math.exp(-((max(0.0, d) / 0.032) ** 2.0))
            collar = math.exp(-(((d - 0.0048) / 0.0052) ** 2.0)) * (0.0038 + 0.0014 * math.sin(14.0 * math.atan2(z, y + 0.002))) if wrapped else 0.0
            x_base = 0.0020 + (0.0028 if wrapped else 0.0006) * fw_b + collar + org
            x_surf = SA.lerp(-0.0038 + 0.12 * org, SA.lerp(x_base, -0.0014 if wrapped else -0.0032, in_wake * (0.55 if wrapped else 0.78)), lip)
            return Vector((x_surf, y, z))
        bm = bmesh.new(); fg = [[bm.verts.new(_fco(ys[iy], zs[iz], False)) for iy in range(ny + 1)] for iz in range(nz + 1)]; bg = [[bm.verts.new((x_back, ys[iy], zs[iz])) for iy in range(ny + 1)] for iz in range(nz + 1)]
        for iz in range(nz): [setattr(bm.faces.new(q), "smooth", True) for iy in range(ny) for q in ((fg[iz][iy], fg[iz][iy + 1], fg[iz + 1][iy + 1], fg[iz + 1][iy]), (bg[iz][iy], bg[iz + 1][iy], bg[iz + 1][iy + 1], bg[iz][iy + 1]))]
        for iy in range(ny): bm.faces.new((bg[0][iy], bg[0][iy + 1], fg[0][iy + 1], fg[0][iy])).smooth = False; bm.faces.new((fg[nz][iy], fg[nz][iy + 1], bg[nz][iy + 1], bg[nz][iy])).smooth = False
        for iz in range(nz): bm.faces.new((fg[iz][0], fg[iz + 1][0], bg[iz + 1][0], bg[iz][0])).smooth = False; bm.faces.new((bg[iz][ny], bg[iz + 1][ny], fg[iz + 1][ny], fg[iz][ny])).smooth = False
        Q2P._replace_mesh_from_bm(fw, bm)
        fw.shape_key_add(name="Basis", from_mix=False); sk_w = fw.shape_key_add(name="FoamWrapStop", from_mix=False)
        for iz in range(nz + 1): [setattr(sk_w.data[iz * (ny + 1) + iy], "co", _fco(ys[iy], zs[iz], True)) for iy in range(ny + 1)]
        for k in range((ny + 1) * (nz + 1), len(fw.data.vertices)): sk_w.data[k].co = fw.data.vertices[k].co.copy()
        for fr, vl in ((f0, 0.0), (f_wrap, 0.0), (960, 0.10), (1020, 0.20), (1080, 0.32), (1120, 0.68), (f_stp, 1.0), (1158, 0.96), (1174, 0.96)):
            sk_w.value = vl; sk_w.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(fw.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")

    # 4. Replace flat #FFFFFF zigzag TornFibers & cream polygon confetti ShredBatting with soft translucent cotton wisps + billow progression!
    ap_frs = sorted(set([1, f0 - 1] + list(range(f0, f0 + 8)) + [f_cc, int(C.EV["foam_wrap_start"]), f_stp] + list(range(1165, f1 + 1)) + [min(tf, f1 + 1), tf]))
    ap_keys = [(fr, XRAY._ap_scale(C, float(fr))) for fr in ap_frs]
    if lens_root is not None and stack_root is not None:
        m_fb = _make_backlit_wisp_mat("Mat_P16_XRay_TornFibers", stack_root, (0.48, 0.42, 0.34, 1.0), (0.68, 0.61, 0.51, 1.0), 0.14, 0.54, lens_root=lens_root, ap_keys=ap_keys, clip_r=float(C.XRAY_LENS_RAD) + 0.002)
        if (fb_o := bpy.data.objects.get("Hero_P16_XRay_TornFibers")) is not None and fb_o.type == "MESH":
            bm_f, billow_pts = bmesh.new(), []
            for k in range(44):
                ang = -1.05 + 2.10 * (k / 43.0)
                x0 = 0.0008 + 0.0024 * math.cos(k * 1.7)
                ln = 0.012 + 0.022 * ((k * 29) % 13) / 12.0
                z0, dz = 0.0052 * math.sin(ang), 0.0115 * math.sin(ang * 1.25) + 0.0022 * math.cos(k * 2.1)
                c_amp = 0.0014 * math.sin(k * 1.3)
                pts0 = [Vector((x0 - 0.0014 * u, -0.0050 - ln * u, z0 + dz * (u ** 1.15) + c_amp * math.sin(3.4 * u + k))) for i in range(17) for u in (i / 16.0,)]
                pts1 = [Vector((x0 + 0.0010 * u, -0.0044 - ln * (0.62 * u + 0.12 * math.sin(2.5 * u)), z0 + dz * 1.38 * (u ** 0.85) + 0.0045 * math.sin(4.2 * u + k * 0.9) * u)) for i in range(17) for u in (i / 16.0,)]
                rgs = []
                for i, p in enumerate(pts0):
                    u = i / 16.0; tan = (pts0[min(16, i + 1)] - pts0[max(0, i - 1)]).normalized()
                    bn = tan.cross(Vector((1.0, 0.0, 0.0))).normalized(); nm = bn.cross(tan).normalized()
                    rr = (0.00024 if k % 3 else 0.00016) * (1.0 - 0.72 * u)
                    rg = []
                    for j in range(6):
                        off = rr * (math.cos(2.0 * math.pi * j / 6.0) * nm + math.sin(2.0 * math.pi * j / 6.0) * bn)
                        rg.append(bm_f.verts.new(p + off)); billow_pts.append(pts1[i] + off)
                    rgs.append(rg)
                for i in range(16): [setattr(bm_f.faces.new((rgs[i][j], rgs[i + 1][j], rgs[i + 1][(j + 1) % 6], rgs[i][(j + 1) % 6])), "smooth", True) for j in range(6)]
            Q2P._replace_mesh_from_bm(fb_o, bm_f, [m_fb])
            fb_o.shape_key_add(name="Basis", from_mix=False); sk_b = fb_o.shape_key_add(name="StopBillow", from_mix=False)
            for idx, co in enumerate(billow_pts[: len(fb_o.data.vertices)]): sk_b.data[idx].co = co
            for fr, vl in ((765, 0.0), (1080, 0.10), (1124, 0.58), (f_stp, 0.96), (1158, 1.0), (1174, 1.0)): sk_b.value = vl; sk_b.keyframe_insert("value", frame=fr)
            SA.set_fcurve_interp(fb_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
            _clear_keys(fb_o)
            for fr, sc in ((760, 0.18), (786, 0.58), (864, 1.00), (924, 1.02), (1080, 1.12), (f_stp, 0.96), (1158, 0.92), (1174, 0.90)):
                fb_o.scale = Vector((sc, sc, sc)); fb_o.keyframe_insert("scale", frame=fr)
            SA.set_fcurve_interp(fb_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(fb_o, [(765, 1174)], total_frames=tf)

        # Replace flat cream polygon confetti chips in ShredBatting with tiny deep-honey foam crumbs + wispy micro-cotton strands
        if (sh := bpy.data.objects.get("V4_P16_XRayShredBatting")) is not None and sh.type == "MESH":
            m_fm = bpy.data.materials.get("Mat_P16_XRay_MemoryFoam") or m_fb
            bm_s = bmesh.new()
            for k in range(22):
                y_b, z_b = -0.006 - 0.024 * ((k * 7) % 11) / 10.0, -0.011 + 0.022 * ((k * 5) % 9) / 8.0
                x_b = 0.0018 + 0.0012 * math.cos(k * 2.1)
                if k % 3 == 0:
                    sz = 0.00065 + 0.00045 * ((k * 3) % 4) / 3.0; res = bmesh.ops.create_icosphere(bm_s, subdivisions=2, radius=1.0)
                    for v in res["verts"]:
                        w = 0.45 + 0.55 * abs(math.sin(4.1 * v.co.x + 3.0 * v.co.y + k) * math.cos(3.7 * v.co.z - 2.8 * v.co.x + k))
                        v.co = Vector((x_b + v.co.x * sz * 0.55 * w, y_b + v.co.y * sz * 1.25 * w, z_b + v.co.z * sz * 0.85 * w))
                    for f in {fc for v in res["verts"] for fc in v.link_faces}: f.smooth, f.material_index = True, 0
                else:
                    ln, ang = 0.005 + 0.008 * ((k * 11) % 7) / 6.0, -0.60 + 1.20 * ((k * 13) % 9) / 8.0
                    pts = [Vector((x_b - 0.0005 * u, y_b - ln * u * math.cos(ang), z_b + ln * u * math.sin(ang) + 0.0008 * math.sin(5.0 * u + k))) for i in range(9) for u in (i / 8.0,)]
                    rgs = [[bm_s.verts.new(p + (0.00018 * (1.0 - 0.72 * (i / 8.0))) * (math.cos(2.0 * math.pi * j / 6.0) * nm + math.sin(2.0 * math.pi * j / 6.0) * bn)) for j in range(6)]
                           for i, p in enumerate(pts) for tan in ((pts[min(8, i + 1)] - pts[max(0, i - 1)]).normalized(),) for bn in (tan.cross(Vector((1.0, 0.0, 0.0))).normalized(),) for nm in (bn.cross(tan).normalized(),)]
                    for i in range(8):
                        for j in range(6):
                            fc = bm_s.faces.new((rgs[i][j], rgs[i + 1][j], rgs[i + 1][(j + 1) % 6], rgs[i][(j + 1) % 6]))
                            fc.smooth, fc.material_index = True, 1
            Q2P._replace_mesh_from_bm(sh, bm_s, [m_fm, m_fb])
            _clear_keys(sh)
            for fr, dy, sc in ((885, 0.0, 0.55), (924, 0.0, 0.95), (1080, -0.003, 1.08), (f_stp, 0.004, 0.84), (1158, 0.005, 0.80), (1174, 0.005, 0.80)):
                sh.location, sh.scale = Vector((0.0, dy, 0.0)), Vector((sc, sc, sc)); sh.keyframe_insert("location", frame=fr); sh.keyframe_insert("scale", frame=fr)
            SA.set_fcurve_interp(sh, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sh, [(885, 1174)], total_frames=tf)

    # 5. Fine molten orange-gold streak sparks (f786) — rich saturated amber-orange under AgX Punchy (NOT pale cream/white dashes!)
    if (m_cs := bpy.data.materials.get("Mat_P16_CoilSpark")) is not None and m_cs.use_nodes:
        for nd in m_cs.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[6].is_linked:
                nd.inputs[6].default_value, nd.inputs[7].default_value = (1.0, 0.14, 0.001, 1.0), (1.0, 0.44, 0.010, 1.0)
            elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Max"].default_value) - 14.5) < 2.0:
                nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 3.8, 7.6
    for k in range(24):
        if (sp := bpy.data.objects.get(f"VFX_P16_CoilSpark_{k:02d}")) is not None and sp.type == "MESH":
            for v in sp.data.vertices: v.co = Vector((v.co.x * 0.52, v.co.y * 1.55, v.co.z * 0.52))
            sp.data.update()

    # 6. Distinct bullet cant & catch-recoil progression between f1080 -> f1152 -> f1158
    if (bul := gun.get("bullet") or bpy.data.objects.get("Hero_P16_Bullet")) is not None:
        bul.rotation_mode = "QUATERNION"; prev_q, spin, py0 = None, 0.0, float(C.bullet_pos_at(float(f_cc))[1])
        for fr in range(f_cc, 1177, 2):
            py = float(C.bullet_pos_at(float(fr))[1]); spin += (py - py0) * (2.0 * math.pi / 0.14) * (1.0 - 0.90 * SA.smoothstep(924.0, float(f_stp), float(fr))); py0 = py
            ut, us = SA.smoothstep(float(f_cc), 864.0, float(fr)), SA.smoothstep(1065.0, float(f_stp), float(fr))
            yaw_z = math.radians(-36.0 * ut - 22.0 * us - 4.0 * math.sin((fr - 864.0) * 0.045) * (1.0 - us))
            pitch_x = math.radians(-22.0 * ut + 13.0 * us + 3.0 * math.cos((fr - 864.0) * 0.038) * (1.0 - us))
            q = (Matrix.Rotation(yaw_z, 3, "Z") @ Matrix.Rotation(pitch_x, 3, "X") @ Matrix.Rotation(spin, 3, "Y")).to_quaternion()
            if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
            prev_q, bul.rotation_quaternion = q.copy(), q; bul.keyframe_insert("rotation_quaternion", frame=fr)
            if fr >= 1080:
                recoil_y = -0.0022 * SA.smoothstep(float(f_stp), 1158.0, float(fr))
                bul.location = Vector((0.0, py + recoil_y, zl)); bul.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(bul, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("rotation_quaternion", "location"))
    return {"xray_q3": True}


def apply_p16_v5q3_cutaway_xray(scene: Any, col: Any, gun: dict[str, Any], xray: dict[str, Any], C: Any) -> dict[str, Any]:
    """Master QA-R3 pass for Beat 1C cutaway+bullet and Beat 4B-5 X-ray coils, bezel seal, wisps, sparks & progression."""
    _ = scene; tf = int(C.TOTAL_FRAMES)
    return {**_polish_beat1c_cutaway(col, gun, xray, C, tf), **_polish_xray_beats4b5(col, gun, xray, C, tf)}
