"""Render detail close-ups, exploded view and annotated overview of the toy car concept.

Opens the existing toycar_concept.blend (built by build_concept.py) so the base
model and the four overview renders stay untouched. All new PNGs go to ..\renders.

Usage:
    blender --background --factory-startup --python render_details.py
    blender --background --factory-startup --python render_details.py -- pan steering
Shots: pan, steering, rear, electronics, annotated, exploded
"""
import bpy
import math
import os
import sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

BLEND_PATH = r"d:\models\toycar\blender\toycar_concept.blend"
OUT_DIR = r"d:\models\toycar\renders"
RES_X, RES_Y = 1500, 1050
ASPECT = RES_X / RES_Y
SENSOR = 36.0
FONT_CANDIDATES = [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"]

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene
cam_obj = bpy.data.objects["ConceptCam"]
cam = cam_obj.data
cam.clip_start = 0.005
cam.clip_end = 20.0
cam_obj.rotation_mode = 'XYZ'
scene.render.resolution_x = RES_X
scene.render.resolution_y = RES_Y
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'

argv = sys.argv
SHOTS = argv[argv.index("--") + 1:] if "--" in argv else ["pan", "steering", "rear", "electronics", "annotated", "exploded"]


# ------------------------------------------------------------------ helpers
def frame_camera(loc, target, lens):
    cam.lens = lens
    cam_obj.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()


def place_camera(target, direction, span_v, lens):
    """Put camera at `direction` (from target) so that the vertical frame spans span_v metres."""
    dist = span_v * ASPECT * lens / SENSOR
    u = Vector(direction).normalized()
    loc = Vector(target) + u * dist
    frame_camera(loc, target, lens)
    return loc, dist


def shadows(on):
    scene.display.shading.show_shadows = bool(on)


def render(name):
    scene.render.filepath = os.path.join(OUT_DIR, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)


def get_mat(name, rgba):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.diffuse_color = rgba
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
    return m


# ------------------------------------------------------------------ 1. pan head close-up
if "pan" in SHOTS:
    shadows(True)
    # side-front view: exposes the offset servo, GT2 belt drive, slip ring and camera lens
    place_camera((0.0745, 0.0, 0.154), (0.286, -0.881, 0.375), 0.150, 70)
    render("concept_pan_closeup")


# ------------------------------------------------------------------ 2. front steering close-up
if "steering" in SHOTS:
    shadows(True)
    # camera sits inside the track width so both knuckles stay visible beside the tyres
    place_camera((0.090, 0.0, 0.038), (0.72, -0.12, 0.44), 0.182, 55)
    render("concept_steering_closeup")


# ------------------------------------------------------------------ 3. rear drive close-up
if "rear" in SHOTS:
    shadows(True)
    # front-left elevated view onto the outboard y=+50 drive plane (over the tray, clear of wheels)
    place_camera((-0.060, 0.048, 0.042), (0.78, 0.42, 0.52), 0.182, 55)
    render("concept_rear_drive_closeup")


# ------------------------------------------------------------------ 3b. BM1684X compute stack + carrier electronics close-up
if "electronics" in SHOTS:
    shadows(True)
    # front-right elevated view onto the stacked carrier + BM1684X compute board (fan top at z=67 mm)
    place_camera((0.004, 0.0, 0.050), (0.50, -0.66, 0.56), 0.165, 60)
    render("concept_electronics_closeup")


# ------------------------------------------------------------------ 4. annotated overview
if "annotated" in SHOTS:
    shadows(False)
    cam_loc = (0.56, -0.52, 0.572)
    cam_tgt = (0.010, 0.0, 0.092)
    frame_camera(cam_loc, cam_tgt, 58)

    font = None
    for fp in FONT_CANDIDATES:
        if os.path.exists(fp):
            try:
                font = bpy.data.fonts.load(fp)
                break
            except Exception as e:
                print("font load failed", fp, e)
    if font is None:
        print("SKIP annotated: no CJK font found")
    else:
        cam_rot = cam_obj.rotation_euler.copy()

        # label plane sits in front of all geometry so tags are never occluded
        D = 0.36
        fw = SENSOR * D / cam.lens
        fh = fw / ASPECT

        def to_world(px, py, depth):
            x = (px / RES_X - 0.5) * SENSOR * depth / cam.lens
            y = (0.5 - py / RES_Y) * (SENSOR * depth / cam.lens) / ASPECT
            return cam_obj.matrix_world @ Vector((x, y, -depth))

        tag_objs = []
        white = (0.985, 0.985, 0.99, 1)
        ink = (0.10, 0.11, 0.14, 1)
        rod_col = (0.30, 0.32, 0.37, 1)
        white_m = get_mat("m_label_bg", white)
        ink_m = get_mat("m_label_ink", ink)
        rod_m = get_mat("m_label_leader", rod_col)
        dot_m = get_mat("m_label_dot", ink)

        SIZE_PX = 33          # glyph height in pixels at the label plane
        PAD_X = 15
        COL_L_X, COL_R_X = 58, RES_X - 58
        ELBOW_L_X, ELBOW_R_X = 520, 1130

        def text_width_px(s, size_px):
            return max(sum(size_px * (1.0 if ord(ch) > 0x2E80 else 0.58) for ch in line)
                       for line in s.split("\n"))

        # (text, anchor_world, side, tag_center_y_px)
        # tag y positions are chosen so the bent leaders pass clear of the wheels
        labels = [
            ("3S 锂电池 11.1V", (-0.058, -0.019, 0.0705), 'L', 280),
            ("电池托盘", (-0.0438, -0.024, 0.060), 'L', 340),
            ("BM1684X 散热风扇", (-0.010, -0.020, 0.0718), 'L', 640),
            ("BM1684X 核心板", (-0.022, -0.025, 0.0432), 'L', 706),
            ("自研车控载板", (-0.001, -0.034, 0.0357), 'L', 772),
            ("底盘拼接缝", (0.005, -0.030, 0.0264), 'L', 838),
            ("喇叭（车身侧面）", (-0.016, -0.0672, 0.026), 'L', 904),
            ("同步带云台\n滑环防绞线", (0.0835, -0.0215, 0.1570), 'R', 232),
            ("Orbbec Astra\nMini S 相机", (0.106, 0.0, 0.172), 'R', 350),
            ("偏置云台舵机", (0.066, -0.0058, 0.130), 'R', 410),
            ("立杆", (0.0783, -0.0047, 0.100), 'R', 470),
            ("麦克风", (0.117, -0.031, 0.0328), 'R', 560),
            ("转向拉杆", (0.0905, -0.023, 0.0555), 'R', 740),
            ("转向舵机", (0.113, -0.0055, 0.048), 'R', 810),
        ]

        def rod_between(name, p1, p2, radius, material, color):
            p1, p2 = Vector(p1), Vector(p2)
            mid = (p1 + p2) / 2.0
            vec = p2 - p1
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=vec.length, location=mid)
            o = bpy.context.active_object
            o.name = name
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = vec.to_track_quat('Z', 'Y')
            o.rotation_mode = 'XYZ'
            o.color = color
            o.data.materials.append(material)
            for p in o.data.polygons:
                p.use_smooth = True
            tag_objs.append(o)
            return o

        def little_ball(name, pos, radius, material, color):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=radius, location=pos)
            o = bpy.context.active_object
            o.name = name
            o.color = color
            o.data.materials.append(material)
            for p in o.data.polygons:
                p.use_smooth = True
            tag_objs.append(o)
            return o

        for idx, (t, anchor, side, py) in enumerate(labels):
            anchor = Vector(anchor)
            w_px = text_width_px(t, SIZE_PX)
            box_w = w_px + 2 * PAD_X
            n_lines = t.count("\n") + 1
            box_h = 48 + (n_lines - 1) * 38
            if side == 'L':
                bx0 = COL_L_X
                tx = bx0 + PAD_X
                align = 'LEFT'
                edge_px = bx0 + box_w
                elbow_px = ELBOW_L_X
            else:
                bx0 = COL_R_X - box_w
                tx = COL_R_X - PAD_X
                align = 'RIGHT'
                edge_px = bx0
                elbow_px = ELBOW_R_X
            bcx = bx0 + box_w / 2.0

            # white tag plate, perpendicular to camera, slightly behind the glyphs
            plate_world = box_w / RES_X * fw
            plate_h_world = box_h / RES_Y * fh
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=to_world(bcx, py, D + 0.0004))
            plate = bpy.context.active_object
            plate.name = f"tag_plate_{idx}"
            plate.dimensions = (plate_world, plate_h_world, 0.0002)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            plate.rotation_euler = cam_rot
            plate.color = white
            plate.data.materials.append(white_m)
            tag_objs.append(plate)

            # text glyphs
            cu = bpy.data.curves.new(f"tag_text_{idx}", 'FONT')
            cu.body = t
            cu.size = SIZE_PX / RES_Y * fh
            cu.align_x = align
            cu.align_y = 'CENTER'
            cu.space_line = 1.08
            cu.font = font
            txt = bpy.data.objects.new(f"tag_text_{idx}", cu)
            scene.collection.objects.link(txt)
            txt.location = to_world(tx, py, D - 0.0006)
            txt.rotation_euler = cam_rot
            txt.color = ink
            cu.materials.append(ink_m)
            tag_objs.append(txt)

            # bent leader: tag edge -> elbow (clear of wheels) -> part anchor
            p_edge = to_world(edge_px, py, D + 0.0002)
            p_elbow = to_world(elbow_px, py, D + 0.0002)
            rod_between(f"tag_leader_a_{idx}", p_edge, p_elbow, 0.00042, rod_m, rod_col)
            rod_between(f"tag_leader_b_{idx}", p_elbow, anchor, 0.00042, rod_m, rod_col)
            little_ball(f"tag_elbow_{idx}", p_elbow, 0.0007, rod_m, rod_col)
            little_ball(f"tag_dot_{idx}", anchor, 0.0016, dot_m, ink)

        bpy.context.view_layer.update()
        render("concept_annotated")

        # remove annotation objects again so later shots stay clean
        for o in tag_objs:
            data = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if data and data.users == 0:
                if isinstance(data, bpy.types.Curve):
                    bpy.data.curves.remove(data)
                elif isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)


# ------------------------------------------------------------------ 5. exploded view
if "exploded" in SHOTS:
    shadows(False)

    DZ_CAM, DZ_COMPUTE, DZ_CAR, DZ_BAT = 0.060, 0.075, 0.030, 0.048
    # cam_cable_5..10 are the harness section fixed to the mast / carrier and stay in place
    STAY = {"cam_cable_5", "cam_cable_6", "cam_cable_7", "cam_cable_8", "cam_cable_9", "cam_cable_10"}
    GROUPS = {
        "cam_head": (DZ_CAM, ("pan_", "slipring_", "cam_", "usb_camera_")),
        "compute": (DZ_COMPUTE, ("bm1684x_", "compute_", "b2b_compute_", "lpddr4x_", "emmc_", "pmic_",
                                 "nor_", "pwr_mcu_", "bm_buck_", "bm_cap_", "bm_12v_", "heatsink_", "fan_")),
        "carrier": (DZ_CAR, ("carrier_", "b2b_carrier_", "xt60_connector", "j_pwr_sw_xt30", "j_estop_xt30",
                             "buck_inductor_", "buck_area", "motor_driver", "j_motor_connector", "j_servo_",
                             "j_exp_header", "j_fan_connector", "j_i2c_connector", "j_uart_connector",
                             "j_spk_connector", "j_mic_connector", "j_cam_usb_connector")),
        "battery": (DZ_BAT, ("battery_pack", "battery_strap", "battery_label")),
    }
    for gname, (dz, prefixes) in GROUPS.items():
        moved = []
        for obj in scene.objects:
            if obj.type != 'MESH':
                continue
            n = obj.name
            if any(n == p or n.startswith(p) for p in prefixes) and n not in STAY:
                obj.location.z += dz
                moved.append(n)
        print("EXPLODE", gname, dz, len(moved))

    # thin alignment pins showing where the exploded parts belong
    guide_col = (0.42, 0.45, 0.50, 1)
    guide_m = get_mat("m_explode_guide", guide_col)

    def guide(name, x_mm, y_mm, z1_mm, z2_mm, r=0.00045):
        p1 = Vector((x_mm / 1000.0, y_mm / 1000.0, z1_mm / 1000.0))
        p2 = Vector((x_mm / 1000.0, y_mm / 1000.0, z2_mm / 1000.0))
        vec = p2 - p1
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=r, depth=vec.length, location=(p1 + p2) / 2.0)
        o = bpy.context.active_object
        o.name = name
        o.color = guide_col
        o.data.materials.append(guide_m)
        for p in o.data.polygons:
            p.use_smooth = True
        return o

    z_car_bot = 34.0 + DZ_CAR * 1000.0
    z_car_top = 35.6 + DZ_CAR * 1000.0
    z_compute_bot = 41.9 + DZ_COMPUTE * 1000.0
    # battery sits on the raised tray floor (top at z=50), pack bottom at z=50.5
    z_bat_bot = 50.5 + DZ_BAT * 1000.0
    # gimbal assembly lifts off the mast top (top face z=112)
    z_cam_bot = 112.0 + DZ_CAM * 1000.0

    # carrier -> chassis (chassis top z=26)
    for x in (-41, 61):
        for y in (-36, 36):
            guide(f"guide_carrier_{x}_{y}", x, y, 26.0, z_car_bot)
    # BM1684X compute board -> carrier (10 mm M3 standoffs)
    for x in (-21, 41):
        for y in (-21, 21):
            guide(f"guide_compute_{x}_{y}", x, y, z_car_top, z_compute_bot)
    # battery -> raised tray floor (top at z=50)
    for x in (-114, -50):
        for y in (-14, 14):
            guide(f"guide_battery_{x}_{y}", x, y, 50.0, z_bat_bot)
    # gimbal assembly -> mast top
    for x in (61.5, 75.5):
        for y in (-8, 8):
            guide(f"guide_camhead_{x}_{y}", x, y, 112.0, z_cam_bot)

    place_camera((0.004, 0.0, 0.115), (0.62, -0.60, 0.50), 0.40, 55)
    render("concept_exploded")


print("DONE", SHOTS)
