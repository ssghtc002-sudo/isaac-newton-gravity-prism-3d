"""p14_v4_upgrade.py — S3-14 V4.2 Upgrade: Ransom-Rest, Wake-Synced RB Pages, 2K Decals, Bezel/Plug & Catchlight Guard (<= 300L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ROOT = _EP_SRC.parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p14_v4_choreo as CHOREO, studio_animation as SA, studio_v4_character as V4CHAR  # noqa: E402
import studio_v4_cinema as V4CIN, studio_v4_gun_mount as V4GUN, studio_v4_physics as V4PHYS  # noqa: E402


def _asset_img(filename: str) -> Any | None:
    for base in (_EP_ROOT / "assets", Path("/opt/newton_repo/episodes/how-many-phone-books-stop-bullet/assets")):
        fp = base / filename
        if fp.is_file():
            im = bpy.data.images.load(str(fp), check_existing=True); im.colorspace_settings.name = "sRGB"
            try:
                if im.packed_file is None: im.pack()
            except Exception: pass
            return im
    return None


def _make_decal_mat(name: str, img: Any, rough: float, spec: float, bump_str: float, ao_str: float = 0.0, sat: float = 1.0, val: float = 1.0) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tc, tex, ns, bmp = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexImage", "ShaderNodeTexNoise", "ShaderNodeBump"))
    tex.image = img; nt.links.new(tc.outputs["UV"], tex.inputs["Vector"]); c_sock: Any = tex.outputs["Color"]
    if abs(sat - 1.0) > 1e-3 or abs(val - 1.0) > 1e-3:
        hsv = n("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = float(sat), float(val)
        nt.links.new(c_sock, hsv.inputs["Color"]); c_sock = hsv.outputs["Color"]
    if ao_str > 0.0:
        ao, mx = n("ShaderNodeAmbientOcclusion"), n("ShaderNodeMix")
        ao.samples, ao.inputs["Distance"].default_value = 8, 0.06
        mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value = "RGBA", "MULTIPLY", True, float(ao_str)
        nt.links.new(c_sock, mx.inputs[6]); nt.links.new(ao.outputs["Color"], mx.inputs[7]); c_sock = mx.outputs[2]
    nt.links.new(c_sock, bsdf.inputs["Base Color"])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 210.0, 6.0
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(bump_str), 0.00032
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = float(rough), 0.0
    for k, v in (("Specular IOR Level", spec), ("Sheen Weight", 0.10), ("Coat Weight", 0.02 if rough < 0.75 else 0.0)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat


def _ground_glock_hands(scene: Any, C: Any, gun_info: dict[str, Any]) -> dict[str, Any]:
    """Mount Glock on CNC Ransom-Rest synced to Glock windows & hide legacy vise."""
    tf = int(C.TOTAL_FRAMES)
    if (rest := gun_info.get("ballistic_rest") or bpy.data.objects.get("Prop_P14_BallisticRest")) is not None:
        rest.animation_data_clear(); rest.hide_render = rest.hide_viewport = True
    gun_root = gun_info.get("glock_root") or gun_info.get("gun_root")
    res = V4GUN.auto_ground_episode_gun(scene, gun_root, [int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])], mode="hands", glove_style="tactical_black", hide_after_frame=int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))
    gun_wins = [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]]
    for m in res["meshes"]:
        for dp in ("hide_render", "hide_viewport"):
            try: m.driver_remove(dp)
            except Exception: pass
        m.animation_data_clear(); SA.keyframe_visibility(m, gun_wins, total_frames=tf)
    return res


def _build_cover_decal_mesh(name: str, hx: float, hz: float, y_loc: float, mat: Any, hole_r: float = 0.0) -> Any:
    x0, x1, z0, z1 = -hx + 0.0046, hx - 0.0012, -hz + 0.0012, hz - 0.0012
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
    uv_of = lambda x, z: ((x - x0) / max(1e-6, x1 - x0), (z - z0) / max(1e-6, z1 - z0))
    if hole_r <= 0.0:
        f = bm.faces.new([bm.verts.new((x, y_loc, z)) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]); f.smooth = False
        for lp in f.loops: lp[uvl].uv = uv_of(lp.vert.co.x, lp.vert.co.z)
    else:
        n_s, out_r, in_r = 32, [], []
        for k in range(n_s):
            a = 2.0 * math.pi * k / float(n_s); ca, sa = math.cos(a), math.sin(a)
            t = min(abs(x1 / ca if ca > 1e-6 else (x0 / ca if ca < -1e-6 else 1e9)), abs(z1 / sa if sa > 1e-6 else (z0 / sa if sa < -1e-6 else 1e9)))
            out_r.append(bm.verts.new((ca * t, y_loc, sa * t))); in_r.append(bm.verts.new((ca * hole_r, y_loc, sa * hole_r)))
        for k in range(n_s):
            k1 = (k + 1) % n_s; f = bm.faces.new((out_r[k], out_r[k1], in_r[k1], in_r[k])); f.smooth = False
            for lp in f.loops: lp[uvl].uv = uv_of(lp.vert.co.x, lp.vert.co.z)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in bm.faces:
        if f.normal.y > 0.0: f.normal_flip()
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat)
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); return me


def _apply_2k_phonebook_decals(col: Any, C: Any, books_info: dict[str, Any]) -> dict[str, Any]:
    """Apply crisp 2K Yellow Pages cover & interior directory print decals across all books & torn scraps."""
    img_cov, img_pg = _asset_img("v4_phonebook_cover.png"), _asset_img("v4_yellow_pages.png")
    if img_cov is None or img_pg is None: return {"decals": 0, "m_yellow": None, "m_white": None, "m_cover": None}
    m_cov = _make_decal_mat("Mat_P14_V4_CoverDecal", img_cov, rough=0.62, spec=0.32, bump_str=0.14, ao_str=0.22)
    m_yp = _make_decal_mat("Mat_P14_V4_YellowPage", img_pg, rough=0.90, spec=0.10, bump_str=0.20)
    m_wp = _make_decal_mat("Mat_P14_V4_WhitePage", img_pg, rough=0.92, spec=0.08, bump_str=0.20, sat=0.20, val=1.22)
    hx, hz, thk, tf = float(C.BOOK_HALF_X), float(C.BOOK_HALF_Z), float(C.BOOK_THICK), int(C.TOTAL_FRAMES)
    y_cov = -0.5 * thk - 0.00080
    me_full, me_hole = _build_cover_decal_mesh("P14_V4_CoverQuad", hx, hz, y_cov, m_cov, 0.0), _build_cover_decal_mesh("P14_V4_CoverPierced", hx, hz, y_cov, m_cov, 0.0102)
    f_st0, f_b4b0, f_b51 = int(C.BEATS["3_EIGHT_BOOK_STACK"][0]), int(C.BEATS["4B_XRAY_PAPER_PLUG"][0]), int(C.BEATS["5_BOOK8_DEAD_STOP"][1])
    groups = (
        (list(books_info.get("two_books") or ()), [(1, int(C.BEATS["1B_CHEST_TWO_BOOKS"][1]))], False),
        (list(books_info.get("six_books") or ()), [(int(C.BEATS["1C_SIX_BOOKS_RIP"][0]), int(C.BEATS["2_REWIND_TRACK"][1]))], False),
        (list(books_info.get("stack_books") or ()), [(f_st0, f_b4b0 - 1), (f_b51 + 1, tf)], True),
    )
    cnt = 0
    for bks, wins, is_stk in groups:
        for idx, bk in enumerate(bks):
            for ch in list(bk.children):
                if ch.type == "FONT" and any(t in ch.name for t in ("Title", "Sub", "Cat", "Foot")):
                    ch.animation_data_clear(); ch.hide_render = ch.hide_viewport = True
            if is_stk and idx == 0:
                for tag, me_c, w_c in (("Intact", me_full, [(f_st0, f_b4b0 - 1)]), ("Pierced", me_hole, [(f_b51 + 1, tf)])):
                    o = bpy.data.objects.new(f"{bk.name}_V4Cover{tag}", me_c); o.parent = bk; col.objects.link(o); SA.keyframe_visibility(o, w_c, total_frames=tf); cnt += 1
                if (cr := bpy.data.objects.get("P14_Book1_CharEntry")) is not None: cr.location.y = -0.5 * thk - 0.00095
            else:
                ob = bpy.data.objects.new(f"{bk.name}_V4Cover", me_full); ob.parent = bk; col.objects.link(ob); SA.keyframe_visibility(ob, wins, total_frames=tf); cnt += 1
    if (m_sc := bpy.data.materials.get("Mat_P14_ScrapCream")) and m_sc.use_nodes and (bs := next((x for x in m_sc.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)):
        nt = m_sc.node_tree; tc, mp, tx = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexImage")
        tx.image, tx.projection, tx.projection_blend, mp.inputs["Scale"].default_value = img_pg, "BOX", 0.25, (12.0, 12.0, 12.0)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
        [nt.links.remove(lk) for lk in list(bs.inputs["Base Color"].links)]; nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    return {"decals": cnt, "m_yellow": m_yp, "m_white": m_wp, "m_cover": m_cov}


def _make_curled_page_meshes(prefix: str, mats: list[Any], scale: float = 1.0, count: int = 8) -> list[Any]:
    out: list[Any] = []
    for k in range(count):
        rng = random.Random(1400 + k * 37 + int(scale * 100))
        w, h, thk = rng.uniform(0.044, 0.070) * scale, rng.uniform(0.032, 0.052) * scale, 0.0009 * max(0.5, scale)
        curl, tw = rng.uniform(0.004, 0.009) * scale * (1.0 if k % 2 == 0 else -1.0), rng.uniform(-0.003, 0.003) * scale
        u0, v0, du, dv = rng.uniform(0.02, 0.52), rng.uniform(0.04, 0.52), rng.uniform(0.30, 0.45), rng.uniform(0.28, 0.44)
        bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); nu, nv = 4, 3; top_g, bot_g = [], []
        for iu in range(nu):
            su = -1.0 + 2.0 * iu / float(nu - 1); rt, rb = [], []
            for iv in range(nv):
                sv = -1.0 + 2.0 * iv / float(nv - 1)
                jx, jy = (rng.uniform(-0.10, 0.10) * w if iu in (0, nu - 1) else 0.0), (rng.uniform(-0.10, 0.10) * h if iv in (0, nv - 1) else 0.0)
                cz = curl * (su * su - 0.35) + tw * su * sv
                rt.append(bm.verts.new((0.5 * w * su + jx, 0.5 * h * sv + jy, cz + 0.5 * thk))); rb.append(bm.verts.new((0.5 * w * su + jx, 0.5 * h * sv + jy, cz - 0.5 * thk)))
            top_g.append(rt); bot_g.append(rb)
        for iu in range(nu - 1):
            for iv in range(nv - 1):
                for q in ((top_g[iu][iv], top_g[iu + 1][iv], top_g[iu + 1][iv + 1], top_g[iu][iv + 1]), (bot_g[iu][iv], bot_g[iu][iv + 1], bot_g[iu + 1][iv + 1], bot_g[iu + 1][iv])):
                    f = bm.faces.new(q); f.smooth = True
                    for lp in f.loops: lp[uvl].uv = (u0 + max(0.0, min(1.0, lp.vert.co.x / max(1e-5, w) + 0.5)) * du, v0 + max(0.0, min(1.0, lp.vert.co.y / max(1e-5, h) + 0.5)) * dv)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        me = bpy.data.meshes.new(f"{prefix}_{k:02d}"); me.materials.append(mats[k % len(mats)])
        bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); out.append(me)
    return out


def _polish_book8_bezel_and_plug(xray_info: dict[str, Any]) -> None:
    """Shift Beat 5 right X-ray bezel rail +10mm outward (0 bulge slicing) & tint paper plug warm cream-yellow (0.86,0.78,0.52)."""
    if (fr_o := xray_info.get("book8_cutaway_frame") or bpy.data.objects.get("Hero_P14_Book8_CutawayFrame")) is not None:
        for v in fr_o.data.vertices:
            if v.co.y > 1.145: v.co.y += 0.010
        fr_o.data.update()
    for mnm in ("Mat_P14_XRay_NewsprintStrata", "Mat_P14_XRay_ShearedPaperBore", "Mat_P14_XRay_PaperFiber"):
        if (mt := bpy.data.materials.get(mnm)) and mt.use_nodes:
            for nd in mt.node_tree.nodes:
                if nd.type == "MAP_RANGE" and 1.148 <= float(nd.inputs["From Min"].default_value) <= 1.151:
                    nd.inputs["From Min"].default_value += 0.010; nd.inputs["From Max"].default_value += 0.010
    for mnm in ("Mat_P14_Hero_PaperPlug", "Mat_P14_XRay_PaperFiber"):
        if (mt := bpy.data.materials.get(mnm)) and mt.use_nodes and (bs := next((x for x in mt.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)):
            nt = mt.node_tree
            if nt.nodes.get("V4_CreamPlugTint") is None:
                mx = nt.nodes.new("ShaderNodeMix"); mx.name, mx.data_type, mx.blend_type, mx.clamp_factor = "V4_CreamPlugTint", "RGBA", "MULTIPLY", True
                mx.inputs[0].default_value, mx.inputs[7].default_value = 1.0, (0.86, 0.78, 0.52, 1.0)
                bc = bs.inputs["Base Color"]
                if bc.is_linked: src = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(src, mx.inputs[6])
                else: mx.inputs[6].default_value = tuple(bc.default_value)
                nt.links.new(mx.outputs[2], bc)
            for k, v in (("Sheen Weight", 0.14), ("Sheen Tint", (0.86, 0.78, 0.52, 1.0)), ("Specular IOR Level", 0.12)):
                if k in bs.inputs: bs.inputs[k].default_value = v


def _build_physics_confetti_bulge_smoke(scene: Any, col: Any, C: Any, books_info: dict[str, Any], xray_info: dict[str, Any], decals: dict[str, Any]) -> dict[str, Any]:
    """Attach passive colliders, wake-synced RigidBody pages (0 f0224 off-axis burst, 0 hero clip), Book 8 bulge & smoke."""
    tf, f_b6b0, f1c0, f21, f_b51 = int(C.TOTAL_FRAMES), int(C.BEATS["6B_HEAVY_WALK_PAYOFF"][0]), int(C.BEATS["1C_SIX_BOOKS_RIP"][0]), int(C.BEATS["2_REWIND_TRACK"][1]), int(C.BEATS["5_BOOK8_DEAD_STOP"][1])
    for ob in bpy.data.objects:
        if ob.name.startswith(("Env_P14_Workbench", "Env_P14_Bench")):
            ob.animation_data_clear()
            w = [(f1c0, f21)] if ob.name == "Env_P14_WorkbenchTop1C" else ([(1, f1c0 - 1), (f21 + 1, f_b6b0 - 1)] if ob.name == "Env_P14_WorkbenchTop" else [(1, f_b6b0 - 1)])
            SA.keyframe_visibility(ob, w, total_frames=tf)
    if (fl := bpy.data.objects.get("Env_P14_Floor")) is not None and (rb_f := V4PHYS.ensure_passive_collider(fl, friction=0.68, restitution=0.18, shape="BOX")) is not None: rb_f.collision_margin = 0.008
    for bnm in ("Env_P14_WorkbenchTop", "Env_P14_WorkbenchTop1C"):
        if (bo := bpy.data.objects.get(bnm)) is not None and (rb := V4PHYS.ensure_passive_collider(bo, friction=0.65, restitution=0.22, shape="BOX")) is not None:
            rb.kinematic = True
            for fr, dz in ((1, 0.0), (f_b6b0 - 1, 0.0), (f_b6b0, -5.0), (tf, -5.0)): bo.location.z = dz; bo.keyframe_insert("location", frame=fr)
            SA.set_fcurve_interp(bo, "CONSTANT", data_paths=("location",))
    for old_c in (books_info.get("six_confetti") or ()): old_c.animation_data_clear(); old_c.hide_render = old_c.hide_viewport = True
    bpy.ops.object.effector_add(type="TURBULENCE", location=(0.0, float(C.Y_STACK_BACK), float(C.Z_LINE)))
    tb = bpy.context.active_object; tb.name = "V4_P14_PaperTurb"; tb.field.strength, tb.field.size, tb.field.noise, tb.field.flow = 0.18, 0.55, 0.70, 0.08
    pg_mats = [m for m in (decals.get("m_yellow"), decals.get("m_yellow"), decals.get("m_yellow"), decals.get("m_white"), decals.get("m_cover")) if m is not None] or [books_info["materials"]["scrap_y"], books_info["materials"]["scrap_c"]]
    m_full, m_ent, m_mac = _make_curled_page_meshes("V4_PageSheet", pg_mats, 0.92, 8), _make_curled_page_meshes("V4_EntryChip", pg_mats[:4], 0.42, 6), _make_curled_page_meshes("V4_MacroPage", pg_mats[:4], 0.34, 6)
    f_6e, f_6x, f_stp, f_wk = int(C.EV["six_books_entry"]), int(C.EV["six_books_exit"]), int(C.EV["bullet_stop"]), int(C.EV["walk_attempt"])
    bursts = (
        ("V4_RB_SixEntry", m_ent, (0.0, float(C.Y_SIX_FRONT) - 0.006, float(C.Z_LINE)), (0.0, -0.98, 0.08), f_6e + 3, 14, 1.9, 0.36, 0.04, 14.0, 0.22, 141, (f_6e + 3, int(C.BEATS["1C_SIX_BOOKS_RIP"][1])), 0.46, 0.26),
        ("V4_RB_SixExit", m_full, (0.0, float(C.Y_STACK_BACK) + 0.008, float(C.Z_LINE)), (0.0, 0.98, 0.10), f_6x, 32, 3.2, 0.44, 0.04, 16.0, 0.24, 142, (f_6x, int(C.BEATS["1C_SIX_BOOKS_RIP"][1])), 0.40, 0.24),
        ("V4_RB_StopCloud", m_mac, (-0.036, float(C.Y_STACK_BACK) + 0.026, float(C.Z_LINE) + 0.024), (-0.32, 0.58, 0.74), f_stp, 20, 1.45, 0.85, 0.04, 10.0, 0.18, 143, (f_stp, f_b51), 0.65, 0.35),
        ("V4_RB_TapeSeam", m_ent, (0.0, float(C.Y_STACK_FRONT) - 0.10, float(C.Z_STACK_CENTER) - 0.04), (0.08, -0.97, 0.18), f_wk + 8, 10, 1.65, 0.35, 0.04, 11.0, 0.20, 144, (f_wk + 8, tf), 0.52, 0.26),
    )
    all_pages: list[Any] = []
    with CHOREO.mute_heavy_modifiers():
        for pfx, ms, org, drc, f0, cnt, spd, spr, mass, av, rst, sd, win, ld, ad in bursts:
            items = V4PHYS.spawn_rigidbody_burst_items(lambda i, _r, _m=ms: _m[i % len(_m)], org, drc, f0, count=cnt, speed=spd, spread=spr, mass=mass, angular_vel=av, restitution=rst, hide_before=True, seed=sd, col=col, name_prefix=pfx)
            for it in items:
                if it.rigid_body: it.rigid_body.linear_damping, it.rigid_body.angular_damping = ld, ad
                SA.keyframe_visibility(it, [win], total_frames=tf)
            all_pages.extend(items)
        if (rbw := scene.rigidbody_world) is not None:
            for fr, ts in ((1, 1.0), (f_stp - 1, 1.0), (f_stp, 0.22), (f_b51, 0.22), (f_b51 + 1, 0.42), (tf, 0.42)): rbw.time_scale = ts; rbw.keyframe_insert("time_scale", frame=fr)
            SA.set_fcurve_interp(scene, "CONSTANT", data_paths=("rigidbody_world.time_scale",))
        V4PHYS.bake_v4_physics(scene, frame_start=1, frame_end=tf)
    bulges = 0
    if (cush := xray_info.get("book8_rear_cushion")) is not None:
        scene.frame_set(f_stp)
        if V4PHYS.add_soft_impact_bulge(cush, (0.0, float(C.Y_STACK_BACK), float(C.Z_LINE)), (0.0, 1.0, 0.0), 0.042, 0.0028, 1040, f_stp, 1124, 0.88): bulges += 1
    if (b8_b := books_info.get("book8_bulge_obj")) is not None:
        scene.frame_set(1195)
        c_b8, n_b8 = tuple(b8_b.matrix_world @ Vector((0.0, 0.5 * float(C.BOOK_THICK) + 0.0003, 0.0))), tuple((b8_b.matrix_world.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized())
        if V4PHYS.add_soft_impact_bulge(b8_b, c_b8, n_b8, 0.050, 0.0068, 1040, f_stp, 1124, 0.90): bulges += 1
    _polish_book8_bezel_and_plug(xray_info)
    f_s2 = int(C.EV["shot2_fire"])
    plumes = [
        V4PHYS.spawn_volumetric_smoke_plume("V4_Smoke_Shot1Muzzle", (0.0, float(C.Y_MUZZLE) + 0.030, float(C.Z_LINE)), (0.0, 1.0, 0.16), 2, 6, 20, 0.14, (0.74, 0.72, 0.68), 1.8, 2.2, col),
        V4PHYS.spawn_volumetric_smoke_plume("V4_Smoke_SixBooksCloud", (0.0, float(C.Y_STACK_BACK) + 0.025, float(C.Z_LINE)), (0.0, 1.0, 0.08), f_6x, f_6x + 12, 342, 0.36, (0.94, 0.88, 0.72), 2.1, 0.0, col),
        V4PHYS.spawn_volumetric_smoke_plume("V4_Smoke_Shot2Muzzle", (0.0, float(C.Y_MUZZLE) + 0.030, float(C.Z_LINE)), (0.0, 1.0, 0.16), f_s2, f_s2 + 4, f_s2 + 18, 0.15, (0.76, 0.74, 0.70), 2.0, 2.8, col),
        V4PHYS.spawn_volumetric_smoke_plume("V4_Smoke_Book8Dust", (-0.016, float(C.Y_BULLET_STOP) + 0.015, float(C.Z_LINE) + 0.012), (-0.30, 0.45, 0.85), f_stp - 2, f_stp + 18, f_b51, 0.052, (0.92, 0.88, 0.78), 1.5, 0.0, col),
    ]
    return {"rb_pages": len(all_pages), "bulges": bulges, "smoke_plumes": len(plumes)}


def _track_v4_eye_catchlight(scene: Any, rig: Any, C: Any, remb: dict[str, Any] | None = None) -> str:
    """Guard L_P14_EyeCatchlight: ONLY zero if remb['catchlight']/V4_EyeCatchlight exists; else preserve & re-track Beat 6."""
    v4_nm = (remb or {}).get("catchlight") or "V4_EyeCatchlight"
    l_v4 = bpy.data.objects.get(v4_nm) if v4_nm else bpy.data.objects.get("V4_EyeCatchlight")
    l_old = bpy.data.objects.get("L_P14_EyeCatchlight")
    tf, f_6a0, el, er = int(C.TOTAL_FRAMES), int(C.BEATS["6A_PROUD_REVEAL"][0]), rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    vis_wins = [(1, int(C.BEATS["1C_SIX_BOOKS_RIP"][0]) - 1), (int(C.BEATS["3_EIGHT_BOOK_STACK"][0]), int(C.BEATS["4B_XRAY_PAPER_PLUG"][0]) - 1), (f_6a0, tf)]
    if l_v4 is not None:
        if l_old is not None: l_old.animation_data_clear(); l_old.hide_render = l_old.hide_viewport = True; l_old.data.energy = 0.0
        target, off, frs = l_v4, Vector((-0.24, -0.58, 0.20)), sorted({1, 90, 166, 172, 182, 192, 439, 504, 556, 564, f_6a0, 1230, 1272, *range(1276, tf + 1, 6), tf})
        target.animation_data_clear()
    elif l_old is not None:
        target, off, frs = l_old, Vector((-0.56, -0.44, 0.24)), sorted({f_6a0, 1222, 1230, 1248, 1272, *range(1276, tf + 1, 6), tf})
        CHOREO.prune_fcurves(target, f_6a0, path_tokens=("location", "rotation_euler"))
        if target.data.energy <= 1.0: target.data.energy = 185.0
    else: return ""
    target.rotation_mode = "XYZ"
    with CHOREO.mute_heavy_modifiers():
        for fr in frs:
            scene.frame_set(int(fr)); rig.hide_viewport = False; bpy.context.view_layer.update()
            em = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector(C.HERO_EYES_WORLD)
            target.location, target.rotation_euler = em + off, (-off).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
            target.keyframe_insert("location", frame=fr); target.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(target, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(target, [(1, 192), (439, 650), (f_6a0, tf)], total_frames=tf)
    SA.keyframe_visibility(rig, vis_wins, total_frames=tf); return target.name


def apply_v4_geometry_and_physics(scene: Any, col: Any, C: Any, ctx: dict[str, Any]) -> dict[str, Any]:
    """Run V4 CNC Ransom-Rest, 2K decals, Beat 1A/6A/6B choreography, flush harness conform & wake-synced Bullet physics."""
    hands = _ground_glock_hands(scene, C, ctx["gun"]); decals = _apply_2k_phonebook_decals(col, C, ctx["books"])
    ending = CHOREO.choreograph_v4_climax_and_hold(scene, C, ctx["hero"], ctx["books"])
    phys = _build_physics_confetti_bulge_smoke(scene, col, C, ctx["books"], ctx["xray"], decals)
    return {"hands": len(hands["meshes"]), "decals": decals["decals"], "ending": ending, "physics": phys}


def apply_v4_character_and_cinema(scene: Any, col: Any, C: Any, ctx: dict[str, Any], samples: int = 36) -> dict[str, Any]:
    """Run V4 study_noir cinema polish, photoreal skin/eyes, CUDA-safe espresso hair, rich indigo denim & guarded catchlight."""
    import p14_v3_loft_upgrade as V3LOFT
    tf, f_6a0 = int(C.TOTAL_FRAMES), int(C.BEATS["6A_PROUD_REVEAL"][0])
    v4_pol = V4CIN.apply_v4_cinema_polish(scene, preset="study_noir", samples=int(samples), hero_pos=(0.0, 1.18, 1.38), rim_offset=(-1.55, 1.18, 1.05), acc_offset=(1.25, -0.78, 0.78), rim_scale=0.65, acc_scale=0.36)
    V3LOFT.post_v3_lookdev_fix(v4_pol["v3"], C)
    if (rw_l := bpy.data.objects.get("Light_P14_RewindCyanRim")) is not None and rw_l.type == "LIGHT": rw_l.data.color = (1.00, 0.86, 0.64)
    hero_dict = {"rig": ctx["hero"]["rig"], "body": ctx["hero"]["body"], "eyes": ctx["hero"]["eyes"], **(ctx["hero"].get("parts") or {})}
    skin_st = V4CHAR.upgrade_v4_photoreal_skin_and_eyes(scene, hero_dict, drenched=False)
    hair_st = V4CHAR.lock_v4_cuda_safe_espresso_hair(scene, hero_dict, wet=False)
    ward_st = V4CHAR.apply_v4_wardrobe_variety(scene, hero_dict, style="loft_denim_duct", drenched=False)
    vis_wins = [(1, int(C.BEATS["1C_SIX_BOOKS_RIP"][0]) - 1), (int(C.BEATS["3_EIGHT_BOOK_STACK"][0]), int(C.BEATS["4B_XRAY_PAPER_PLUG"][0]) - 1), (f_6a0, tf)]
    for ob in [hero_dict.get("babyhair"), hero_dict.get("pockets")] + [bpy.data.objects.get(n) for n in ward_st.get("accessories", ())]:
        if ob is not None: SA.keyframe_visibility(ob, vis_wins, total_frames=tf)
    remb = V4CHAR.apply_v4_rembrandt_face_lighting(scene, (0.0, 1.16, 1.54), key_side=1, warm_temp=(1.0, 0.88, 0.74), rim_rgb=(0.45, 0.72, 1.0), char_objs=hero_dict, frame_start=f_6a0, frame_end=tf)
    catch_nm = _track_v4_eye_catchlight(scene, ctx["hero"]["rig"], C, remb=remb)
    motes = V4CIN.add_atmospheric_dust_motes(scene, center=(0.0, 0.85, 1.45), bounds=(2.0, 2.2, 1.2), count=95, seed=14, color=(1.0, 0.92, 0.78), emission=0.62, col=col)
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V4_P14_LoftWindowShaft", location=(-1.15, 0.75, 1.95), scale=(2.40, 1.65, 1.25), rotation=(0.0, math.radians(24.0), math.radians(-10.0)), density=0.007, color=(1.0, 0.86, 0.64), anisotropy=0.64, col=col)
    SA.keyframe_visibility(shaft, [(1, int(C.BEATS["4B_XRAY_PAPER_PLUG"][0]) - 1), (f_6a0, tf)], total_frames=tf)
    if hasattr(scene, "cycles"):
        scene.cycles.transparent_max_bounces, scene.cycles.volume_bounces = max(24, int(scene.cycles.transparent_max_bounces)), max(1, int(scene.cycles.volume_bounces))
    return {"cinema": v4_pol, "skin": skin_st, "hair": hair_st, "wardrobe": ward_st, "rembrandt": remb, "catchlight": catch_nm, "motes": motes["count"], "shaft": shaft.name}
