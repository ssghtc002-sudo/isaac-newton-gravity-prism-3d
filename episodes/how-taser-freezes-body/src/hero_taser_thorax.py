"""hero_taser_thorax.py — V2.2 Dark Anatomical Parietal-Pleura Thoracic Cavity Enclosure (ZERO Lego Spine/Ribbon Ribs)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]

import studio_animation as SA
import taser_contract as C


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, smooth: bool = True) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = smooth
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", False
    col.objects.link(obj)
    return obj


def build_thoracic_cavity_enclosure(pivot_root: Any, col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build contoured dark organic parietal-pleura cavity liner seated behind real Z-Anatomy spine, ribs & lungs."""
    parts: list[Any] = []

    # 1. Smooth high-density posterior thoracic & supraclavicular fascia liner (Z=0.975..1.54, SUBSURF=2 -> ZERO flat facets!)
    bm, nz, nu, rows = bmesh.new(), 48, 64, []
    for iz in range(nz + 1):
        vz = float(iz) / float(nz)
        z = 0.975 + 0.565 * vz
        top_taper = C.smoothstep(1.545, 1.370, z)
        dome_close = 1.0 - 0.55 * (C.smoothstep(1.470, 1.542, z) ** 1.4)
        bot_taper = 0.80 + 0.20 * C.smoothstep(0.975, 1.080, z)
        mid_bell = max(0.0, math.sin(math.pi * C.clamp((z - 0.98) / 0.48, 0.0, 1.0))) ** 0.55
        rx = max(0.028, (0.152 + 0.024 * mid_bell) * bot_taper * (0.48 + 0.52 * top_taper) * dome_close)
        y_back = 0.088 + 0.012 * mid_bell - 0.018 * (1.0 - top_taper) - 0.016 * (1.0 - dome_close)
        y_front = 0.008 + 0.030 * (1.0 - top_taper) + 0.020 * (1.0 - dome_close)
        rib_und = 0.0032 * math.sin(z * 168.0) * top_taper
        row = []
        for iu in range(nu + 1):
            u = float(iu) / float(nu)
            th = 0.03 * math.pi + 0.94 * math.pi * u
            x = -rx * math.cos(th)
            s_th = math.sin(th)
            y = y_front + (y_back - y_front) * (max(0.0, s_th) ** 0.82) + rib_und * max(0.0, s_th)
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    for iz in range(nz):
        for iu in range(nu):
            bm.faces.new((rows[iz][iu], rows[iz][iu + 1], rows[iz + 1][iu + 1], rows[iz + 1][iu]))
    liner = _finish_mesh("Thorax_Cavity_Liner", bm, mats["cavity_liner"], col, parent=pivot_root)
    sub_l = liner.modifiers.new("Smooth_Fascia", "SUBSURF"); sub_l.levels, sub_l.render_levels = 2, 2
    SA.keyframe_visibility(liner, [(740, 1174), (1381, 1418)], total_frames=C.TOTAL_FRAMES)
    parts.append(liner)

    # 2. Seamless Deep Posterior Mediastinal Wall for 1265 cardiac close-up (48x64 + SUBSURF=2 -> ZERO diagonal seam!)
    bm_up, nz_u, nu_u, rows_u = bmesh.new(), 48, 64, []
    for iz in range(nz_u + 1):
        vz = float(iz) / float(nz_u)
        z = 0.980 + 0.700 * vz  # Z = 0.980..1.680 -> seamless coverage behind entire 1265 cardiac view
        rib_g = 0.0042 * math.sin(z * 145.0)
        row_u = []
        for iu in range(nu_u + 1):
            u = float(iu) / float(nu_u)
            th = 0.02 * math.pi + 0.96 * math.pi * u
            x = 0.01 - 0.36 * math.cos(th)
            s_th = max(0.0, math.sin(th))
            y = 0.068 + 0.118 * (s_th ** 0.76) + 0.010 * math.sin(vz * math.pi) + rib_g * s_th
            row_u.append(bm_up.verts.new((x, y, z)))
        rows_u.append(row_u)
    for iz in range(nz_u):
        for iu in range(nu_u):
            bm_up.faces.new((rows_u[iz][iu], rows_u[iz][iu + 1], rows_u[iz + 1][iu + 1], rows_u[iz + 1][iu]))
    cardiac_back = _finish_mesh("Thorax_Cardiac_PosteriorBackdrop", bm_up, mats["cavity_liner"], col, parent=pivot_root)
    sub_cb = cardiac_back.modifiers.new("Smooth_CardiacWall", "SUBSURF"); sub_cb.levels, sub_cb.render_levels = 2, 2
    SA.keyframe_visibility(cardiac_back, [(1170, 1386)], total_frames=C.TOTAL_FRAMES)
    parts.append(cardiac_back)

    # 3. Left Lung Apex & Lateral Hemithorax Pleural Fill behind clavicle/rib-1..6 (`1076`: ZERO maroon void or blue armpit!)
    bm_la = bmesh.new()
    bmesh.ops.create_uvsphere(bm_la, u_segments=28, v_segments=22, radius=1.0)
    for v in bm_la.verts:
        lx, ly, lz = v.co.x, v.co.y, v.co.z
        top_t = 1.0 - 0.28 * max(0.0, lz)
        v.co.x = 0.098 + 0.056 * lx * top_t
        v.co.y = -0.004 + 0.054 * ly * top_t + 0.010 * max(0.0, lx)
        v.co.z = 1.318 + 0.130 * lz
    la_obj = _finish_mesh("Thorax_LeftLungApex_Fill", bm_la, mats["lung_tissue"], col, parent=pivot_root)
    sub_la = la_obj.modifiers.new("Smooth_LungApex", "SUBSURF"); sub_la.levels, sub_la.render_levels = 1, 1
    SA.keyframe_visibility(la_obj, [(740, 1174), (1381, 1418)], total_frames=C.TOTAL_FRAMES)
    parts.append(la_obj)

    # 4. Contoured Dark Muscular Lateral Abdominal-Wall Backing (`0836` & `1076`: ZERO lower-right black trench!)
    bm_ab, nz_a, nu_a, rows_a = bmesh.new(), 24, 24, []
    for iz in range(nz_a + 1):
        vz = float(iz) / float(nz_a)
        z = 0.976 + 0.245 * vz
        row_a = []
        for iu in range(nu_a + 1):
            u = float(iu) / float(nu_a)
            x = 0.036 + 0.142 * u
            y = -0.092 + 0.092 * (u ** 1.45) + 0.004 * math.sin(z * 110.0)
            row_a.append(bm_ab.verts.new((x, y, z)))
        rows_a.append(row_a)
    for iz in range(nz_a):
        for iu in range(nu_a):
            bm_ab.faces.new((rows_a[iz][iu], rows_a[iz][iu + 1], rows_a[iz + 1][iu + 1], rows_a[iz + 1][iu]))
    ab_wall = _finish_mesh("Thorax_LateralAbWall_Fill", bm_ab, mats["diaphragm"], col, parent=pivot_root)
    sub_ab = ab_wall.modifiers.new("Smooth_AbWall", "SUBSURF"); sub_ab.levels, sub_ab.render_levels = 1, 1
    SA.keyframe_visibility(ab_wall, [(740, 1174), (1381, 1418)], total_frames=C.TOTAL_FRAMES)
    parts.append(ab_wall)
    return parts


def keep_clean_oblique_islands(oblique_obj: Any) -> int:
    """Keep ONLY the 2 large intact External Oblique sheets (`verts>=900`); drop floating intercostal/serratus ribbons."""
    bm = bmesh.new(); bm.from_mesh(oblique_obj.data); bm.verts.ensure_lookup_table()
    visited: set[int] = set(); to_del, dropped = [], 0
    for v in bm.verts:
        if v.index in visited: continue
        stack, comp = [v], []; visited.add(v.index)
        while stack:
            cur = stack.pop(); comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited: visited.add(ov.index); stack.append(ov)
        if len(comp) < 900: to_del.extend(comp); dropped += 1
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="VERTS")
        bm.to_mesh(oblique_obj.data); oblique_obj.data.update()
    bm.free()
    return dropped


def polish_anatomy_meshes(by_name: dict[str, Any], zanat_loc: tuple[float, float, float], zanat_scale: tuple[float, float, float]) -> None:
    """V7 surgical anatomy polish: zero oblique pinholes + 10mm plump margin, tucked rib specks, extended trachea & beveled cartilage."""
    from mathutils import Vector  # type: ignore[import-not-found]

    def _to_piv(o: Any, co: Vector) -> Vector:
        v = o.matrix_basis @ co
        return Vector((v.x * zanat_scale[0] + zanat_loc[0], v.y * zanat_scale[1] + zanat_loc[1], v.z * zanat_scale[2] + zanat_loc[2]))

    def _from_piv(o: Any, pv: Vector) -> Vector:
        v = Vector(((pv.x - zanat_loc[0]) / zanat_scale[0], (pv.y - zanat_loc[1]) / zanat_scale[1], (pv.z - zanat_loc[2]) / zanat_scale[2]))
        return o.matrix_basis.inverted() @ v

    # 0. Clip & taper lower abdominal muscles / linea alba strictly ABOVE trouser waistband (Z>=0.982 -> ZERO crotch poke!)
    for ak in ("ZAnat_Tendon", "ZAnat_MuscleRectus", "ZAnat_MuscleOblique"):
        if (ao := by_name.get(ak)) is None: continue
        bm = bmesh.new(); bm.from_mesh(ao.data)
        del_f = [f for f in bm.faces if all(_to_piv(ao, v.co).z < 0.978 for v in f.verts)]
        if del_f:
            bmesh.ops.delete(bm, geom=del_f, context="FACES")
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        for v in bm.verts:
            p = _to_piv(ao, v.co)
            if p.z < 1.005:
                tw = C.smoothstep(1.005, 0.982, p.z)
                p.z = max(0.982, p.z); p.y += 0.018 * tw; v.co = _from_piv(ao, p)
        bm.to_mesh(ao.data); bm.free(); ao.data.update()

    # 1. ZAnat_MuscleOblique: ZERO pinhole stapling! Separate front/back walls >= 11mm + plump rounded 3D muscle-belly cut margin
    if (obl := by_name.get("ZAnat_MuscleOblique")) is not None:
        vg_rim, vg_thk = obl.vertex_groups.new(name="Smooth_UpperRim"), obl.vertex_groups.new(name="Thicken_CutMargin")
        for v in obl.data.vertices:
            p = _to_piv(obl, v.co)
            # Round sharp medial/upper corner tips smoothly into an anatomical curved arch (Y: 1280..1430 on 1265)
            if p.z > 1.168:
                w = C.smoothstep(1.168, 1.212, p.z)
                z_arch = 1.210 - 0.020 * min(1.0, (abs(p.x) / 0.082) ** 1.45) + 0.022 * C.smoothstep(0.082, 0.130, abs(p.x))
                if p.z > z_arch: p.z = z_arch + 0.10 * (p.z - z_arch)
                vg_rim.add([v.index], max(0.45, w), "REPLACE"); vg_thk.add([v.index], max(0.55, w), "REPLACE")
            elif p.z > 1.135:
                vg_thk.add([v.index], C.smoothstep(1.135, 1.168, p.z) * 0.55, "REPLACE")
            # Eliminate BOTH medial dimples/pinholes (X=+-0.017, Z=1.203): keep front/back separated >=11mm with smooth outward curvature!
            if 0.004 < abs(p.x) < 0.054 and 1.148 < p.z < 1.232 and p.y < -0.068:
                dw = C.smoothstep(0.054, 0.022, abs(p.x)) * C.smoothstep(1.148, 1.182, p.z) * C.smoothstep(1.232, 1.198, p.z)
                if p.y < -0.0992:
                    p.y = C.lerp(p.y, -0.1065, 0.85 * dw)
                else:
                    p.y = C.lerp(p.y, -0.0940, 0.85 * dw)
                vg_rim.add([v.index], 1.0, "REPLACE"); vg_thk.add([v.index], 1.0, "REPLACE")
            v.co = _from_piv(obl, p)
        obl.data.update()
        sm_o = obl.modifiers.new("Smooth_CutEdge", "SMOOTH"); sm_o.vertex_group, sm_o.factor, sm_o.iterations = vg_rim.name, 0.72, 14
        dp_o = obl.modifiers.new("Plump_CutEdge", "DISPLACE"); dp_o.vertex_group, dp_o.strength, dp_o.mid_level = vg_thk.name, 0.0048, 0.0
        sub_o = obl.modifiers.new("Subsurf_Oblique", "SUBSURF"); sub_o.levels, sub_o.render_levels = 2, 2

    # 2. ZAnat_Bone: tuck 0836 right-flank bone speck (-0.125, -0.050, 1.191) & 1076 lower-left rib sliver (+0.05..0.13, Z<1.13)
    if (bn := by_name.get("ZAnat_Bone")) is not None:
        for v in bn.data.vertices:
            p = _to_piv(bn, v.co)
            if -0.150 < p.x < -0.102 and 1.162 < p.z < 1.214 and p.y < -0.030:
                bw = C.smoothstep(-0.150, -0.132, p.x) * C.smoothstep(-0.102, -0.118, p.x) * C.smoothstep(1.162, 1.182, p.z) * C.smoothstep(1.214, 1.196, p.z)
                p.y += 0.018 * bw; v.co = _from_piv(bn, p)
            elif p.x > 0.052 and p.z < 1.132 and p.y < 0.015:
                bw2 = C.smoothstep(0.052, 0.075, p.x) * C.smoothstep(1.132, 1.105, p.z)
                p.y += 0.024 * bw2; v.co = _from_piv(bn, p)
        bn.data.update()

    # 2a. ZAnat_MuscleRectus: tuck costal-insertion flap tabs below Z=1.202
    if (rec := by_name.get("ZAnat_MuscleRectus")) is not None:
        for v in rec.data.vertices:
            p = _to_piv(rec, v.co)
            if p.z > 1.198: p.z = 1.198 + 0.08 * (p.z - 1.198); v.co = _from_piv(rec, p)
        rec.data.update()

    # 2b. ZAnat_Vena: tuck abrupt flat-cut inferior vena cava stub smoothly behind diaphragm (ZERO mid-air razor cut in 1265!)
    if (vn := by_name.get("ZAnat_Vena")) is not None:
        for v in vn.data.vertices:
            p = _to_piv(vn, v.co)
            if p.z < 1.240:
                vw = C.smoothstep(1.240, 1.175, p.z)
                p.y += 0.052 * vw; p.x = C.lerp(p.x, 0.002, 0.55 * vw); p.z = max(1.198, p.z + 0.024 * vw)
                v.co = _from_piv(vn, p)
        vn.data.update()
        sub_v = vn.modifiers.new("Subsurf_Vena", "SUBSURF"); sub_v.levels, sub_v.render_levels = 1, 1

    # 3. ZAnat_Lung: soften right shelf + expand left apex (1076) + extend top trachea cleanly past top frame edge (1265)!
    if (lng := by_name.get("ZAnat_Lung")) is not None:
        vg_lg = lng.vertex_groups.new(name="Smooth_RightShelf")
        for v in lng.data.vertices:
            p = _to_piv(lng, v.co)
            if p.x < -0.004 and p.y < 0.025 and 1.272 < p.z < 1.326:
                sw = C.smoothstep(1.326, 1.292, p.z) * C.smoothstep(0.025, -0.020, p.y)
                p.y += 0.012 * sw; p.z -= 0.008 * sw
                vg_lg.add([v.index], max(0.4, sw), "REPLACE")
            if p.x > 0.042 and p.z > 1.245:
                lw = C.smoothstep(0.042, 0.095, p.x) * C.smoothstep(1.245, 1.335, p.z)
                p.x += 0.022 * lw; p.y -= 0.012 * lw; p.z += 0.014 * lw
            if abs(p.x) < 0.036 and p.z > 1.418:
                tw = C.smoothstep(1.418, 1.448, p.z)
                p.z += 0.115 * tw
                p.x *= (1.0 - 0.12 * tw)
            v.co = _from_piv(lng, p)
        lng.data.update()
        sm_l = lng.modifiers.new("Smooth_LungShelf", "SMOOTH"); sm_l.vertex_group, sm_l.factor, sm_l.iterations = vg_lg.name, 0.70, 10
        sub_l = lng.modifiers.new("Subsurf_Lung", "SUBSURF"); sub_l.levels, sub_l.render_levels = 1, 1

    # 4. ZAnat_Cartilage: taper/bevel blunt upturned cut ends (1265) + recess lower-right sliver (1076) + Subsurf 2
    if (crt := by_name.get("ZAnat_Cartilage")) is not None:
        vg_ce = crt.vertex_groups.new(name="Smooth_CartEnds")
        for v in crt.data.vertices:
            p = _to_piv(crt, v.co)
            if abs(p.x) < 0.038 and 1.220 < p.z < 1.272 and p.y < -0.075:
                cw = C.smoothstep(0.038, 0.018, abs(p.x)) * C.smoothstep(1.220, 1.248, p.z) * C.smoothstep(1.272, 1.252, p.z)
                p.y += 0.0085 * cw; p.z -= 0.0055 * cw
                vg_ce.add([v.index], max(0.5, cw), "REPLACE")
            elif p.x > 0.056 and p.z < 1.126:
                cw2 = C.smoothstep(0.056, 0.074, p.x) * C.smoothstep(1.126, 1.098, p.z)
                p.y += 0.016 * cw2
            v.co = _from_piv(crt, p)
        crt.data.update()
        sm_c = crt.modifiers.new("Smooth_CartEnds", "SMOOTH"); sm_c.vertex_group, sm_c.factor, sm_c.iterations = vg_ce.name, 0.65, 8
        sub_c = crt.modifiers.new("Subsurf_Cartilage", "SUBSURF"); sub_c.levels, sub_c.render_levels = 2, 2

    # 5. ZAnat_MusclePec: smooth ShapeKey parting medial sternal edge during 1076 (925..1174) to reveal golden heart!
    if (pec := by_name.get("ZAnat_MusclePec")) is not None:
        pec.shape_key_add(name="Basis", from_mix=False); sk = pec.shape_key_add(name="PartMedial1076", from_mix=False)
        for i, v in enumerate(pec.data.vertices):
            p = _to_piv(pec, v.co)
            if p.x > -0.088 and p.z > 1.205:
                pw = C.smoothstep(-0.088, -0.018, p.x) * C.smoothstep(1.205, 1.255, p.z)
                p.x -= 0.036 * pw; p.y += 0.016 * pw; sk.data[i].co = _from_piv(pec, p)
        for f, val in ((1, 0.0), (916, 0.0), (944, 1.0), (1168, 1.0), (1184, 0.0), (C.TOTAL_FRAMES, 0.0)):
            sk.value = val; sk.keyframe_insert("value", frame=f)


def polish_oblique_1265(obl: Any, zanat_loc: tuple[float, float, float], zanat_scale: tuple[float, float, float]) -> None:
    """V8 1265-only watertight genus-0 oblique flaps: seals BOTH symmetric tunnels, convex upper-medial rim & tucks far-right rib sliver."""
    from mathutils import Vector  # type: ignore[import-not-found]

    def _to_piv(co: Vector) -> Vector:
        v = obl.matrix_basis @ co
        return Vector((v.x * zanat_scale[0] + zanat_loc[0], v.y * zanat_scale[1] + zanat_loc[1], v.z * zanat_scale[2] + zanat_loc[2]))

    def _from_piv(pv: Vector) -> Vector:
        v = Vector(((pv.x - zanat_loc[0]) / zanat_scale[0], (pv.y - zanat_loc[1]) / zanat_scale[1], (pv.z - zanat_loc[2]) / zanat_scale[2]))
        return obl.matrix_basis.inverted() @ v

    # 1. Clip below waistband + seal BOTH genus-1 through-tunnels at (+-0.017, 1.203) into solid watertight genus-0 sheets!
    bm = bmesh.new(); bm.from_mesh(obl.data); bm.verts.ensure_lookup_table()
    del_f = [f for f in bm.faces if all(_to_piv(v.co).z < 0.978 for v in f.verts)]
    if del_f:
        bmesh.ops.delete(bm, geom=del_f, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    tunnel_v = [v for v in bm.verts if ((abs(_to_piv(v.co).x) - 0.017) ** 2 + (_to_piv(v.co).z - 1.203) ** 2) < (0.0046 ** 2)]
    if tunnel_v:
        bmesh.ops.delete(bm, geom=tunnel_v, context="VERTS")
        b_edges = [e for e in bm.edges if e.is_boundary]
        if b_edges:
            res = bmesh.ops.holes_fill(bm, edges=b_edges, sides=0)
            if res.get("faces"): bmesh.ops.triangulate(bm, faces=res["faces"])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = True
    bm.to_mesh(obl.data); bm.free(); obl.data.update()

    # 2. Smooth plump convex upper-medial contour + cleanly tuck far-right rib-overlapping red sliver (+X > 0.086) behind costal arch
    vg_rim, vg_thk = obl.vertex_groups.new(name="Smooth_UpperRim1265"), obl.vertex_groups.new(name="Thicken_CutMargin1265")
    for v in obl.data.vertices:
        p = _to_piv(v.co)
        if p.z < 1.005:
            tw = C.smoothstep(1.005, 0.982, p.z); p.z = max(0.982, p.z); p.y += 0.018 * tw
        if p.x > 0.086:
            z_arch = 1.186 - 0.032 * C.smoothstep(0.086, 0.124, p.x)
            if p.z > z_arch: p.z = z_arch + 0.06 * (p.z - z_arch)
            if p.z > 1.156:
                p.y += 0.034 * C.smoothstep(0.088, 0.116, p.x) * C.smoothstep(1.156, 1.188, p.z)
        elif p.z > 1.164:
            z_arch = 1.208 - 0.020 * min(1.0, (abs(p.x) / 0.086) ** 1.45) + (0.018 * C.smoothstep(0.086, 0.130, -p.x) if p.x < -0.086 else 0.0)
            if p.z > z_arch: p.z = z_arch + 0.10 * (p.z - z_arch)
        if p.z > 1.152:
            w = C.smoothstep(1.152, 1.206, p.z)
            vg_rim.add([v.index], max(0.45, w), "REPLACE"); vg_thk.add([v.index], max(0.50, w), "REPLACE")
        if 0.004 < abs(p.x) < 0.056 and 1.154 < p.z < 1.226 and p.y < -0.068:
            dw = C.smoothstep(0.056, 0.020, abs(p.x)) * C.smoothstep(1.154, 1.184, p.z) * C.smoothstep(1.226, 1.196, p.z)
            if p.y < -0.0992: p.y = C.lerp(p.y, -0.1062, 0.72 * dw)
            else: p.y = C.lerp(p.y, -0.0928, 0.72 * dw)
            vg_rim.add([v.index], 1.0, "REPLACE"); vg_thk.add([v.index], 0.90, "REPLACE")
        v.co = _from_piv(p)
    obl.data.update()
    sm = obl.modifiers.new("Smooth_CutEdge1265", "SMOOTH"); sm.vertex_group, sm.factor, sm.iterations = vg_rim.name, 0.68, 12
    dp = obl.modifiers.new("Plump_CutEdge1265", "DISPLACE"); dp.vertex_group, dp.strength, dp.mid_level = vg_thk.name, 0.0040, 0.0
    sub = obl.modifiers.new("Subsurf_Oblique1265", "SUBSURF"); sub.levels, sub.render_levels = 2, 2

