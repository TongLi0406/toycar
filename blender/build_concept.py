"""Build a detailed concept model of the 4-wheel toy car in Blender (headless).
Units: all input helper coordinates are millimetres; scene objects are created in metres.
"""
import bpy
import math
from mathutils import Vector

OUT_DIR = r"d:\models\toycar\renders"
BLEND_PATH = r"d:\models\toycar\blender\toycar_concept.blend"

# ---------- scene reset ----------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for m in list(bpy.data.materials):
    bpy.data.materials.remove(m)

# ---------- palette ----------
C = {
    "chassis": (0.28, 0.30, 0.33, 1),
    "pcb": (0.05, 0.35, 0.18, 1),
    "pcb_edge": (0.10, 0.55, 0.28, 1),
    "pcb_dark": (0.035, 0.045, 0.062, 1),
    "chip": (0.075, 0.080, 0.095, 1),
    "chip_top": (0.15, 0.155, 0.175, 1),
    "copper": (0.82, 0.50, 0.26, 1),
    "silver": (0.80, 0.82, 0.86, 1),
    "battery_3s": (0.05, 0.20, 0.58, 1),
    "conn_white": (0.90, 0.89, 0.84, 1),
    "conn_cream": (0.86, 0.82, 0.66, 1),
    "mesh": (0.15, 0.16, 0.18, 1),
    "silk": (0.90, 0.92, 0.95, 1),
    "ink": (0.10, 0.11, 0.14, 1),
    "tire": (0.07, 0.07, 0.08, 1),
    "rim": (0.90, 0.90, 0.92, 1),
    "hub": (0.95, 0.48, 0.12, 1),
    "steel": (0.72, 0.74, 0.78, 1),
    "servo": (0.12, 0.32, 0.72, 1),
    "servo_top": (0.10, 0.22, 0.50, 1),
    "battery": (0.10, 0.42, 0.85, 1),
    "accent": (0.95, 0.48, 0.12, 1),
    "bracket": (0.95, 0.48, 0.12, 1),
    "black": (0.03, 0.03, 0.04, 1),
    "red": (0.85, 0.10, 0.08, 1),
    "gold": (0.85, 0.66, 0.18, 1),
    "lens": (0.15, 0.55, 0.75, 1),
    "ground": (0.86, 0.87, 0.89, 1),
    "camera": (0.08, 0.08, 0.10, 1),
    "tray": (0.22, 0.24, 0.27, 1),
}

def mat(name, rgba):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.diffuse_color = rgba
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = 0.55
        bsdf.inputs["Metallic"].default_value = 0.0
    return m

def finish(obj, color, bevel=0.0, smooth=False):
    obj.color = color
    obj.data.materials.append(mat("m_" + str(color), color))
    if bevel > 0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = min(bevel, min(obj.dimensions) * 0.22) if min(obj.dimensions) > 0 else bevel
        b.segments = 2
        b.limit_method = 'ANGLE'
        b.angle_limit = math.radians(35)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True

def box(name, center_mm, size_mm, color, rot=(0, 0, 0), bevel=1.2):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(center_mm[0] / 1000.0, center_mm[1] / 1000.0, center_mm[2] / 1000.0))
    obj = bpy.context.active_object
    obj.name = name
    obj.dimensions = (size_mm[0] / 1000.0, size_mm[1] / 1000.0, size_mm[2] / 1000.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.rotation_euler = (math.radians(rot[0]), math.radians(rot[1]), math.radians(rot[2]))
    finish(obj, color, bevel=bevel / 1000.0)
    return obj

def cyl(name, center_mm, radius_mm, depth_mm, color, axis='Z', bevel=0.0, verts=40, smooth=True, rot_extra=None):
    rot = (0, 0, 0)
    if axis == 'Y':
        rot = (math.radians(90), 0, 0)
    elif axis == 'X':
        rot = (0, math.radians(90), 0)
    if rot_extra is not None:
        rot = rot_extra
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius_mm / 1000.0, depth=depth_mm / 1000.0,
                                        location=(center_mm[0] / 1000.0, center_mm[1] / 1000.0, center_mm[2] / 1000.0),
                                        rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    finish(obj, color, bevel=bevel / 1000.0, smooth=smooth)
    return obj

def rod(name, p1_mm, p2_mm, radius_mm, color):
    p1 = Vector((p1_mm[0] / 1000.0, p1_mm[1] / 1000.0, p1_mm[2] / 1000.0))
    p2 = Vector((p2_mm[0] / 1000.0, p2_mm[1] / 1000.0, p2_mm[2] / 1000.0))
    mid = (p1 + p2) / 2.0
    vec = p2 - p1
    length = vec.length
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=radius_mm / 1000.0, depth=length, location=mid)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = vec.to_track_quat('Z', 'Y')
    obj.rotation_mode = 'XYZ'
    finish(obj, color, smooth=True)
    return obj

def bolt(name, center_mm, axis='Z', r=2.2, h=2.0, color=C["steel"]):
    return cyl(name, center_mm, r, h, color, axis=axis, verts=6, smooth=False)

def text3d(name, body, center_mm, size_mm, color, rot_z=0.0, spacing=1.0, extrude_mm=0.0):
    """Flat silkscreen text lying on the XY plane (default font, converted to mesh)."""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size_mm / 1000.0
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.space_character = spacing
    cu.extrude = extrude_mm / 1000.0
    obj = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(obj)
    obj.location = (center_mm[0] / 1000.0, center_mm[1] / 1000.0, center_mm[2] / 1000.0)
    obj.rotation_euler = (0, 0, math.radians(rot_z))
    obj.color = color
    cu.materials.append(mat("m_" + str(color), color))
    return obj

def prism_xy(name, pts_mm, z0_mm, z1_mm, color, bevel=0.0):
    """Extruded prism from a counter-clockwise XY polygon between z0 and z1 (mm)."""
    verts = [(x / 1000.0, y / 1000.0, z0_mm / 1000.0) for x, y in pts_mm] + \
            [(x / 1000.0, y / 1000.0, z1_mm / 1000.0) for x, y in pts_mm]
    n = len(pts_mm)
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    finish(obj, color, bevel=bevel / 1000.0)
    return obj

def ring_prism(name, cx_mm, cy_mm, r_in_mm, r_out_mm, z0_mm, z1_mm, color, a0_deg=0.0, a1_deg=360.0, segs=64, bevel=0.0):
    """Annular ring (or arc segment when a1-a0 < 360) extruded along Z."""
    full = abs(a1_deg - a0_deg) >= 359.9
    steps = segs if full else max(4, int(round(segs * (a1_deg - a0_deg) / 360.0)))
    ang = [math.radians(a0_deg + (a1_deg - a0_deg) * i / steps) for i in range(steps + (0 if full else 1))]
    verts = []
    for a in ang:
        ca, sa = math.cos(a), math.sin(a)
        for r in (r_in_mm, r_out_mm):
            for z in (z0_mm, z1_mm):
                verts.append(((cx_mm + ca * r) / 1000.0, (cy_mm + sa * r) / 1000.0, z / 1000.0))
    # per angle: 0=in/z0, 1=in/z1, 2=out/z0, 3=out/z1
    faces = []
    m = len(ang)
    count = m if full else m - 1
    for i in range(count):
        j = (i + 1) % m
        a = 4 * i
        b = 4 * j
        faces.append((a + 2, b + 2, b + 3, a + 3))   # outer wall
        faces.append((a + 0, a + 1, b + 1, b + 0))   # inner wall
        faces.append((a + 1, a + 3, b + 3, b + 1))   # top
        faces.append((a + 0, b + 0, b + 2, a + 2))   # bottom
    if not full:
        a, b = 0, 4 * (m - 1)
        faces.append((a + 0, a + 2, a + 3, a + 1))
        faces.append((b + 0, b + 1, b + 3, b + 2))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    finish(obj, color, bevel=bevel / 1000.0)
    return obj

# ---------- dimensions (mm) ----------
GROUND = 0.0
# v5: the model is built in layout coordinates relative to a 10 mm base plane,
# then every car part (except ground) is lifted by Z_SHIFT = 12 mm at the end, so
# the final chassis sits at z = 22..26 (22 mm ground clearance), the axle at z = 44
# and all parts keep the same height relative to the chassis top.
CH_Z0, CH_Z1 = 10.0, 14.0
Z_SHIFT = 12.0
AXLE_Z = 32.0
WHEEL_R, WHEEL_W = 44.0, 26.0
TRACK_Y = 82.0
FRONT_X, REAR_X = 80.0, -80.0

# ---------- ground ----------
box("ground", (0, 0, -2.0), (1400, 1000, 4), C["ground"], bevel=0)

# ---------- chassis: two printed pieces (v5 outline, 4 mm thick, final z=22..26) ----------
# rear piece: x=-125..30, half-width 62, chamfered 62->42 over x=18..30
# front piece: v5 polygon x=5..125, half-width 62 -> 42 (x=18..30) -> 48 (x=58..100) -> 42 (x=110..125)
SEAM_X = 5.0
rear_pts = [(-125, -62), (18, -62), (30, -42), (30, 42), (18, 62), (-125, 62)]
prism_xy("chassis_rear", rear_pts, CH_Z0, CH_Z1 - 0.05, C["chassis"], bevel=1.6)
front_pts = [(5, -62), (18, -62), (30, -42), (48, -42), (58, -48), (100, -48), (110, -42), (125, -42),
             (125, 42), (110, 42), (100, 48), (58, 48), (48, 42), (30, 42), (18, 62), (5, 62)]
prism_xy("chassis_front", front_pts, CH_Z0, CH_Z1, C["chassis"], bevel=1.6)
# visible seam line between the two pieces (front piece edge at x=5)
box("chassis_seam", (SEAM_X, 0, (CH_Z0 + CH_Z1) / 2 + 0.01), (1.0, 124.2, CH_Z1 - CH_Z0 + 0.04), C["black"], bevel=0)
# 4 countersunk splice screws in the joint zone (x=+9 / +26, y=+-34)
for sx in (9, 26):
    for sy in (-34, 34):
        cyl(f"chassis_screw_{sx}_{sy}", (sx, sy, CH_Z1 + 0.15), 3.3, 0.7, C["steel"], verts=24, bevel=0.25)
        cyl(f"chassis_screw_socket_{sx}_{sy}", (sx, sy, CH_Z1 + 0.52), 1.5, 0.25, C["black"], verts=6, smooth=False)

# printed chassis ribs / side rails (rear full-width section only, stopping before the seam)
for y in (-58, 58):
    box(f"side_rail_{y}", (-52.5, y, CH_Z1 + 3), (115, 4, 6), C["chassis"], bevel=0.8)

# ---------- wheels ----------
WHEEL_S = WHEEL_R / 32.0   # 44/32 = 1.375 radial scale: rim O46 -> O63.25, tire O88

def wheel(name, x, y, z=AXLE_Z, keyed=False):
    # tire (OD 88, width 26; final centre z=44 so the bottom sits on z=0)
    t = cyl(f"{name}_tire", (x, y, z), WHEEL_R, WHEEL_W, C["tire"], axis='Y', bevel=7 * WHEEL_S, verts=64)
    # rim (OD 63.25)
    cyl(f"{name}_rim", (x, y, z), 23.0 * WHEEL_S, WHEEL_W - 8, C["rim"], axis='Y', bevel=1.5 * WHEEL_S, verts=48)
    # spokes
    for i in range(5):
        a = math.radians(i * 72 + 18)
        r_off = 14.0 * WHEEL_S
        dx = math.cos(a) * r_off
        dz = math.sin(a) * r_off
        box(f"{name}_spoke_{i}", (x + dx, y, z + dz), (16 * WHEEL_S, 5, 4 * WHEEL_S), C["rim"], rot=(0, -math.degrees(a), 0), bevel=0.6)
    # hub
    cyl(f"{name}_hub", (x, y, z), 10.0 * WHEEL_S, WHEEL_W - 2, C["hub"], axis='Y', bevel=1.2, verts=32)
    # hub cap / set screw
    bolt(f"{name}_hub_bolt", (x, y + (WHEEL_W / 2 + 0.5) * (1 if y > 0 else -1), z), axis='Y', r=2.2, h=2.0)
    # bearing ring visible on inner face
    yin = y - (WHEEL_W / 2 - 1) * (1 if y > 0 else -1)
    cyl(f"{name}_bearing", (x, yin, z), 8.0 * WHEEL_S, 4.0, C["steel"], axis='Y', verts=32)

for sx, tag in ((FRONT_X, "F"), (REAR_X, "R")):
    for sy, side in ((-TRACK_Y, "R"), (TRACK_Y, "L")):
        wheel(f"wheel_{tag}{side}", sx, sy)

# ---------- rear axle, bearings, outboard drive on the y=+50 plane ----------
cyl("rear_axle", (REAR_X, 0, AXLE_Z), 2.5, 174, C["steel"], axis='Y', verts=24)
# axle pillow blocks (625 bearing), y=29..39 stay inboard of the pulley flanges (y>=42.5)
for y in (-34, 34):
    box(f"pillow_block_{y}", (REAR_X, y, 24.5), (18, 10, 21), C["bracket"], bevel=1.5)
    cyl(f"pillow_bearing_{y}", (REAR_X, y, AXLE_Z), 8.0, 5.5, C["steel"], axis='Y', verts=32)
    bolt(f"pillow_screw_a_{y}", (REAR_X - 6, y, 35.5), axis='Z', r=1.8, h=2)
    bolt(f"pillow_screw_b_{y}", (REAR_X + 6, y, 35.5), axis='Z', r=1.8, h=2)

# 40T axle pulley and 16T motor pulley share the same plane y=46.5..53.5 (centre y=50)
PULSE_Y = 50.0
cyl("axle_pulley", (REAR_X, PULSE_Y, AXLE_Z), 12.5, 7.0, C["black"], axis='Y', verts=48, bevel=0.8)
# two printed 27x4 flat flanges sandwiching the 40T pulley: y=42.5..46.5 and y=53.5..57.5
for i, fy in enumerate((44.5, 55.5)):
    fl = ring_prism(f"rear_pulley_flange_{i + 1}", 0.0, 0.0, 2.55, 13.5, -2.0, 2.0, C["bracket"], segs=48, bevel=0.4)
    fl.location = (REAR_X / 1000.0, fy / 1000.0, AXLE_Z / 1000.0)
    fl.rotation_euler = (math.radians(90), 0, 0)
# N20 horizontal along Y at (-48, final z=44): 12x10 section, body y=22.5..46.5, 3 mm D shaft y=46.5..56.5
cyl("n20_can", (-48, 28.5, AXLE_Z), 5.0, 12.0, C["steel"], axis='Y', verts=32, bevel=0.8)          # y 22.5..34.5
box("n20_gearbox", (-48, 40.5, AXLE_Z), (12, 12, 10), C["steel"], bevel=1.2)                        # y 34.5..46.5
cyl("motor_shaft", (-48, 51.5, AXLE_Z), 1.5, 10.0, C["steel"], axis='Y', verts=16)                 # y 46.5..56.5
cyl("motor_pulley", (-48, PULSE_Y, AXLE_Z), 4.8, 7.0, C["black"], axis='Y', verts=40, bevel=0.6)   # 16T, y 46.5..53.5
# motor mount: 34x24x4 base (bolts at -61/-35, 31.5/48.5) + U saddle y=24..44, slot bottom z=27
box("motor_mount_base", (-48, 40, 16.0), (34, 24, 4), C["bracket"], bevel=1.2)
for bx in (-61, -35):
    for by in (31.5, 48.5):
        bolt(f"motor_mount_bolt_{bx}_{by}", (bx, by, 18.8), axis='Z', r=1.8, h=1.8)
box("motor_mount_saddle", (-48, 34, 22.5), (21, 20, 9), C["bracket"], bevel=1.0)                    # z 18..27
for sx in (-1, 1):
    box(f"motor_mount_cheek_{sx}", (-48 + 9.0 * sx, 34, 33.5), (3, 20, 13), C["bracket"], bevel=1.0)  # x=-58.5..-55.5 / -40.5..-37.5
# GT2 belt (6 mm wide, y=47..53) in the XZ plane around the 16T (-48) and 40T (-80) pulleys
_belt_a = math.degrees(math.acos((12.732 - 5.093) / 32.0))    # 76.19 deg tangent normal angle
for nm, cx, r_in, r_out, a0, a1 in (("belt_arc_big", REAR_X, 12.3, 13.6, _belt_a, 360.0 - _belt_a),
                                    ("belt_arc_small", -48.0, 4.8, 6.1, -_belt_a, _belt_a)):
    ba = ring_prism(nm, 0.0, 0.0, r_in, r_out, -3.0, 3.0, C["black"], a0_deg=a0, a1_deg=a1, segs=64, bevel=0.2)
    ba.location = (cx / 1000.0, PULSE_Y / 1000.0, AXLE_Z / 1000.0)
    ba.rotation_euler = (math.radians(90), 0, 0)
box("belt_run_top", (-61.87, PULSE_Y, AXLE_Z + 8.65), (31.2, 6.0, 1.35), C["black"], rot=(0, 13.81, 0), bevel=0.2)
box("belt_run_bot", (-61.87, PULSE_Y, AXLE_Z - 8.65), (31.2, 6.0, 1.35), C["black"], rot=(0, -13.81, 0), bevel=0.2)

# ---------- front steering ----------
# C-brackets: printed foot bolted on the narrowed chassis at y=42..48, ears overhang to kingpin y=+-56
for sy in (-1, 1):
    ky = 56.0 * sy
    # mounting foot on the narrowed chassis (half-width 48 here) with 2 bolts
    box(f"khub_mount_{sy}", (FRONT_X, 45.0 * sy, 15.0), (22, 6, 2), C["bracket"], bevel=0.8)
    for bx in (74, 86):
        bolt(f"khub_mount_bolt_{sy}_{bx}", (bx, 45.0 * sy, 16.8), axis='Z', r=1.8, h=1.4)
    # lower and upper ears + upright wall (overhanging the chassis edge)
    box(f"khub_wall_{sy}", (FRONT_X, 44.5 * sy, 30.8), (12, 4, 29.6), C["bracket"], bevel=1.0)
    box(f"khub_lower_{sy}", (FRONT_X, 54.0 * sy, 15.5), (16, 16, 3), C["bracket"], bevel=1.0)
    box(f"khub_upper_{sy}", (FRONT_X, 54.0 * sy, 44.5), (16, 16, 3), C["bracket"], bevel=1.0)
    # kingpin
    cyl(f"kingpin_{sy}", (FRONT_X, ky, 30), 1.6, 32, C["steel"], axis='Z', verts=16)
    bolt(f"kingpin_nut_{sy}", (FRONT_X, ky, 46.5), axis='Z', r=3.0, h=2.2)
    # knuckle body
    box(f"knuckle_{sy}", (FRONT_X, 68.0 * sy, AXLE_Z), (16, 10, 22), C["accent"], bevel=2.0)
    # stub axle
    cyl(f"stub_axle_{sy}", (FRONT_X, 70.0 * sy, AXLE_Z), 2.5, 30, C["steel"], axis='Y', verts=20)
    # steering arm pointing back-inward
    box(f"steer_arm_{sy}", (68, 47.0 * sy, AXLE_Z), (20, 5, 5), C["accent"], rot=(0, 0, 22 * sy), bevel=1.0)
    # ball joint at arm end
    cyl(f"ball_joint_{sy}", (59, 43.0 * sy, AXLE_Z + 1), 2.6, 3, C["steel"], axis='Z', verts=20)

# steering servo: MG90S 180 deg, upright at (102, 0), output shaft up
# printed mount 44x34x3 with a clearance notch around the pan mast collar (axis x=73.5, r=13.4)
_srv_cx, _srv_r = 73.5, 13.4
_a_cut = math.degrees(math.acos((80.0 - _srv_cx) / _srv_r))
mount_pts = [(80, -17), (124, -17), (124, 17), (80, 17)]
for _i in range(13):
    _ang = math.radians(_a_cut - 2 * _a_cut * _i / 12)
    mount_pts.append((_srv_cx + _srv_r * math.cos(_ang), _srv_r * math.sin(_ang)))
prism_xy("servo_mount", mount_pts, 14.0, 17.0, C["bracket"], bevel=1.2)
for yy in (-15, 15):
    for xx in (84, 120):
        bolt(f"servo_mount_bolt_{xx}_{yy}", (xx, yy, 18.0), axis='Z', r=1.8, h=2.0)
box("servo_body", (102, 0, 31.25), (23, 12.5, 28.5), C["servo"], bevel=1.8)
box("servo_ears", (102, 0, 39.0), (33, 12.5, 2.0), C["servo"], bevel=0.6)
box("servo_top", (102, 0, 46.6), (10, 12, 2.2), C["servo_top"], bevel=0.6)
cyl("servo_shaft", (102, 0, 49.0), 2.6, 3.5, C["steel"], axis='Z', verts=24)
# printed servo horn pointing forward (+X)
box("servo_horn", (111.0, 0, 51.8), (24, 5, 2.5), C["black"], bevel=0.8)
cyl("horn_pivot", (123.0, 0, 51.8), 3.8, 3.0, C["black"], axis='Z', verts=28, bevel=0.6)
# tie rods from horn tip to knuckle ball joints (59, +-43, z~33)
for sy in (-1, 1):
    rod(f"tie_rod_{sy}", (122.0, 0, 52.3), (59, 43.0 * sy, AXLE_Z + 1.5), 1.4, C["steel"])

# ---------- carrier PCB (toycar_carrier, 110x80 mm, 6-layer 1.6 mm, 2 oz outer) ----------
# self-designed car-control carrier; the Raspberry Pi 5 and the 2x CSI FPC seats are gone.
# side notches at x=3..32 leave the chassis splice screws (y=+-34) accessible from above
carrier_pts = [(-45, -40), (3, -40), (3, -30), (32, -30), (32, -40), (65, -40),
               (65, 40), (32, 40), (32, 30), (3, 30), (3, 40), (-45, 40)]
prism_xy("carrier_pcb", carrier_pts, 22.0, 23.6, C["pcb"], bevel=0.6)
# carrier -> chassis M3 standoffs at carrier-local (+-51, +-36) => world (-41/61, +-36)
for xx, yy in ((-41, -36), (61, -36), (-41, 36), (61, 36)):
    cyl(f"carrier_standoff_{xx}_{yy}", (xx, yy, 18), 3.0, 8, C["steel"], verts=24)
    bolt(f"carrier_screw_{xx}_{yy}", (xx, yy, 23.8), axis='Z', r=2.2, h=1.8)

# --- left band + rear-left band: power input chain (XT60 -> XT30 switch -> XT30 e-stop), bucks ---
box("xt60_connector", (-40, -35, 26.0), (12, 9, 9), C["gold"], bevel=1.2)        # J_BAT, 3S XT60-M
box("j_pwr_sw_xt30", (-39, -24, 25.6), (10, 8, 9), C["gold"], bevel=1.0)         # J_PWR_SW XT30
box("j_estop_xt30", (-39, -13, 25.6), (10, 8, 9), C["gold"], bevel=1.0)          # J_ESTOP XT30
box("buck_inductor_1", (-38.5, -1, 24.9), (10.4, 10.4, 5.0), C["chip"], bevel=0.8)   # 6.8 uH / 8 A
box("buck_inductor_2", (-38.5, 10, 24.8), (7.3, 7.3, 4.6), C["chip"], bevel=0.6)     # 10 uH / 5 A
box("buck_area", (-36.5, 23.5, 24.6), (17, 14, 4.0), C["chip"], bevel=1.0)       # 2x buck IC + caps
# --- rear-left band: TB6612 motor driver + J_MOTOR ---
box("motor_driver", (-16, -32.5, 24.3), (22, 11, 3.6), C["chip"], bevel=1.0)
box("j_motor_connector", (-1, -35, 25.6), (7, 6, 6), C["conn_white"], bevel=0.6)
# --- right band (x 45..65, clear of the mast flange at x>=61.5 only below z=30): I/O connectors ---
box("j_servo_1", (52, 33, 26.4), (11, 6, 8), C["conn_white"], bevel=0.5)          # 3-pin servo 1
box("j_servo_2", (52, 24, 26.4), (11, 6, 8), C["conn_white"], bevel=0.5)          # 3-pin servo 2
box("j_exp_header", (52, 13, 25.6), (15, 5, 6), C["black"], bevel=0.4)            # 2x5 expansion
box("j_fan_connector", (52, 5, 24.8), (7, 5, 4), C["conn_cream"], bevel=0.4)      # J_FAN
box("j_i2c_connector", (52, -2, 24.8), (9, 5, 4), C["conn_cream"], bevel=0.4)     # J_I2C (MPU6050)
box("j_uart_connector", (52, -9, 24.8), (9, 5, 4), C["conn_cream"], bevel=0.4)    # J_UART (TF-Luna)
box("j_spk_connector", (54.5, 10.0, 24.8), (7, 5, 4), C["conn_cream"], bevel=0.4)    # J_SPK (carrier local 44.5,10)
box("j_mic_connector", (55.0, -7.5, 24.8), (11, 5.5, 4), C["conn_cream"], bevel=0.4) # J_MIC (carrier local 45,-7.5)
box("j_cam_usb_connector", (52, -32, 25.6), (10, 7, 5), C["conn_white"], bevel=0.5)  # J_CAM_USB 4P
# --- 2x30 1.27 mm SMD board-to-board J_CORE: Samtec SFM-130-02-L-D-A (carrier socket) + TFM-130-02-L-D (core header) ---
# mated board spacing 6.30 mm == 6.3 mm core standoff; located at carrier-local (21.95, 0) = world (31.95, 0),
# fully inside the 70x50 compute-board outline (world x -25..45, y +-25). See kicad/design_notes.md.
box("b2b_carrier_conn", (31.95, 0.0, 24.75), (38.5, 3.6, 2.3), C["black"], bevel=0.3)  # SFM-130-02-L-D-A, z 23.6..25.9
box("b2b_carrier_pins", (31.95, 0.0, 26.75), (37.5, 2.0, 1.7), C["gold"], bevel=0.0)
# --- silkscreen markings ---
text3d("carrier_silk_cam", "CAM", (52, -39.0, 23.66), 3.2, C["silk"])
text3d("carrier_silk_audio", "AUDIO", (61.0, 10.0, 23.66), 3.0, C["silk"], rot_z=90)
text3d("carrier_silk_12v", "12V IN", (-43.5, 24.5, 23.66), 3.0, C["silk"], rot_z=90)

# ---------- BM1684X compute board (70x50 mm, dark high-density PCB), stacked 6.3 mm above carrier ----------
# print_notes v6.2 master stack (final z): carrier top 35.6 / core PCB 41.9..43.5 (local 29.9..31.5) /
# heatsink 40x40x15 46.1..61.1 (local 34.1..49.1) / fan bracket 61.1..67.1 (local 49.1..55.1) /
# fan 40x40x10 67.1..77.1 (local 55.1..65.1).  Core board top -> fan top = 33.6 mm.
CMP_Z0, CMP_Z1 = 29.9, 31.5          # local z -> final 41.9..43.5
box("bm1684x_compute_pcb", (10, 0, (CMP_Z0 + CMP_Z1) / 2), (70, 50, 1.6), C["pcb_dark"], bevel=0.8)
# 4x M3 standoffs (6.3 mm) from carrier top (23.6) to compute board bottom (29.9); centre (10,0) +- (31,21)
for xx, yy in ((-21, -21), (41, -21), (-21, 21), (41, 21)):
    cyl(f"compute_standoff_{xx}_{yy}", (xx, yy, 26.75), 2.9, 6.3, C["steel"], verts=24, bevel=0.4)
# 2x30 1.27 mm board-to-board male header (Samtec TFM-130-02-L-D) under the compute board at world (31.95, 0)
box("b2b_compute_conn", (31.95, 0.0, 28.75), (38.5, 3.6, 2.3), C["black"], bevel=0.3)   # z 27.6..29.9, mates with SFM-130
# --- BM1684X BGA package + 40x40x15 heatsink (base 3 + fins 12) + printed clamp + fan bracket + fan ---
BM_X, BM_Y = 10.0, 0.0                # board centre == heatsink/fan centre (print v6)
box("bm1684x_substrate", (BM_X, BM_Y, CMP_Z1 + 0.35), (31, 31, 0.7), C["chip"], bevel=0.4)
box("bm1684x_bga", (BM_X, BM_Y, CMP_Z1 + 1.15), (27, 27, 0.9), C["chip"], bevel=0.5)
HS_Z0 = CMP_Z1 + 2.6                  # heatsink bottom local 33.8 (chip 1.6 + pad 1.0)
box("heatsink_base", (BM_X, BM_Y, HS_Z0 + 1.5), (40, 40, 3.0), C["silver"], bevel=0.5)
for i in range(7):
    box(f"heatsink_fin_{i}", (BM_X - 16.8 + i * 5.6, BM_Y, HS_Z0 + 9.0), (1.8, 40, 12.0), C["silver"], bevel=0.3)
# printed heatsink clamp (PETG, orange): ring 48.8x48.8x6 (window 40.4) + 4 corner ears 11x8 to the M3 holes
HBR_Z0, HBR_Z1 = CMP_Z1, CMP_Z1 + 6.0
for nm, c, s in (
    ("heatsink_bracket_left", (BM_X - 22.3, BM_Y, (HBR_Z0 + HBR_Z1) / 2), (4.2, 48.8, 6.0)),
    ("heatsink_bracket_right", (BM_X + 22.3, BM_Y, (HBR_Z0 + HBR_Z1) / 2), (4.2, 48.8, 6.0)),
    ("heatsink_bracket_front", (BM_X, BM_Y - 22.3, (HBR_Z0 + HBR_Z1) / 2), (40.4, 4.2, 6.0)),
    ("heatsink_bracket_rear", (BM_X, BM_Y + 22.3, (HBR_Z0 + HBR_Z1) / 2), (40.4, 4.2, 6.0)),
):
    box(nm, c, s, C["bracket"], bevel=0.5)
for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
    box(f"heatsink_bracket_ear_{i}", (BM_X + sx * 29.5, BM_Y + sy * 21.0, (HBR_Z0 + HBR_Z1) / 2),
        (11.0, 8.0, 6.0), C["bracket"], bevel=0.5)
    cyl(f"heatsink_bracket_hole_{i}", (BM_X + sx * 31.0, BM_Y + sy * 21.0, (HBR_Z0 + HBR_Z1) / 2 + 0.1),
        1.7, 6.2, C["black"], verts=16)
# printed fan bracket (PETG, orange): 70x50x6 top frame with 36x36 inlet + 4 legs 8x8x11.6
FBR_Z0, FBR_Z1 = CMP_Z1 + 17.6, CMP_Z1 + 23.6   # local 49.1..55.1 -> final 61.1..67.1
for nm, c, s in (
    ("fan_bracket_frame_left", (BM_X - 26.5, BM_Y, (FBR_Z0 + FBR_Z1) / 2), (17.0, 50.0, 6.0)),
    ("fan_bracket_frame_right", (BM_X + 26.5, BM_Y, (FBR_Z0 + FBR_Z1) / 2), (17.0, 50.0, 6.0)),
    ("fan_bracket_frame_front", (BM_X, BM_Y - 21.5, (FBR_Z0 + FBR_Z1) / 2), (36.0, 7.0, 6.0)),
    ("fan_bracket_frame_rear", (BM_X, BM_Y + 21.5, (FBR_Z0 + FBR_Z1) / 2), (36.0, 7.0, 6.0)),
):
    box(nm, c, s, C["bracket"], bevel=0.5)
for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
    lx, ly = BM_X + sx * 31.0, BM_Y + sy * 21.0
    box(f"fan_bracket_leg_{i}", (lx, ly, (HBR_Z1 + FBR_Z0) / 2), (8.0, 8.0, 11.6), C["bracket"], bevel=0.5)
    # M3x30 long screw head on the frame top (corners); shaft hidden inside leg/standoff
    bolt(f"fan_screw_m3_{i}", (lx, ly, FBR_Z1 + 0.55), axis='Z', r=2.5, h=1.1)
# 40x40x10 fan sitting on local z 55.1 (final 67.1..77.1)
FT = FBR_Z1
box("fan_body", (BM_X, BM_Y, FT + 5.0), (40, 40, 10.0), C["black"], bevel=1.8)
for i in range(4):
    box(f"fan_corner_post_{i}", (BM_X + (-17, 17)[i // 2], BM_Y + (-17, 17)[i % 2], FT + 5.0), (6.5, 6.5, 10.4), C["black"], bevel=0.4)
for i in range(4):
    bolt(f"fan_screw_{i}", (BM_X + (-16, 16)[i // 2], BM_Y + (-16, 16)[i % 2], FT + 10.2), axis='Z', r=1.9, h=0.8)
ring_prism("fan_shroud_ring", BM_X, BM_Y, 18.6, 20.0, FT + 9.85, FT + 10.15, C["silver"], segs=48, bevel=0.2)
ring_prism("fan_hub_ring", BM_X, BM_Y, 5.4, 7.2, FT + 9.95, FT + 10.2, C["chip_top"], segs=40)
cyl("fan_hub", (BM_X, BM_Y, FT + 10.0), 5.4, 0.4, C["chip_top"], verts=40)
for i, ang in enumerate((20, 110, 200, 290)):
    a = math.radians(ang)
    box(f"fan_blade_{i}", (BM_X + 11.5 * math.cos(a), BM_Y + 11.5 * math.sin(a), FT + 9.98),
        (14.0, 4.2, 0.4), C["chip_top"], rot=(0, 0, ang + 25), bevel=0.15)
# --- compute-board components (rev 0.2 selection): 2x LPDDR4X 8GB x32 (Micron MT53E2G32D4DE-046, 10.0x14.5x1.14)
#     in the right band (world x 34.4..45), eMMC/NOR/MCU on the BACK side, and 2x 220uF electrolytic +
#     5 Buck + 5 inductors in the left band (world x -25..-14.4), all outside the 40.4 clamp window ---
for i, yy in enumerate((7.6, -7.6)):
    box(f"lpddr4x_{i + 1}", (39.5, yy, CMP_Z1 + 0.57), (10.0, 14.5, 1.14), C["chip"], bevel=0.4)
    box(f"lpddr4x_{i + 1}_lid", (39.5, yy, CMP_Z1 + 1.29), (8.8, 13.3, 0.30), C["chip_top"], bevel=0.2)
# left band: 2x Panasonic EEE-FK1E221P 220uF/25V (O8 x 10.2)
for i, yy in enumerate((11.4, 2.2)):
    cyl(f"bm_cap_bulk_{i + 1}", (-19.3, yy, CMP_Z1 + 5.1), 4.0, 10.2, C["silver"], verts=32, bevel=0.5)
    cyl(f"bm_cap_bulk_{i + 1}_top", (-19.3, yy, CMP_Z1 + 10.25), 3.3, 0.3, C["black"], verts=32)
# left band: 5 Buck inductors (7x7 H7, 2x 5x5 H3, 2x 3x3 H1.8) + small Buck IC row
box("bm_buck_inductor_core", (-19.5, -4.7, CMP_Z1 + 3.5), (7.0, 7.0, 7.0), C["chip"], bevel=0.6)
for i, xx in enumerate((-21.8, -16.8)):
    box(f"bm_buck_inductor_vdd_{i + 1}", (xx, -10.9, CMP_Z1 + 1.5), (4.8, 4.8, 3.0), C["chip"], bevel=0.5)
for i, xx in enumerate((-21.8, -16.9)):
    box(f"bm_buck_inductor_io_{i + 1}", (xx, -15.3, CMP_Z1 + 0.9), (3.0, 3.0, 1.8), C["chip"], bevel=0.4)
box("bm_buck_ic_row", (-19.3, -1.9, CMP_Z1 + 0.4), (9.6, 1.6, 0.8), C["chip"], bevel=0.25)
# back side (under side of compute PCB): eMMC 11.5x13.0x0.9, SPI NOR 5.2x8.0x1.75, STM32G030 TSSOP-20 (keep clear of J_CORE)
box("emmc_chip", (5.0, -8.0, CMP_Z0 - 0.45), (11.5, 13.0, 0.9), C["chip"], bevel=0.35)
box("emmc_lid", (5.0, -8.0, CMP_Z0 - 0.92), (9.8, 11.0, 0.25), C["chip_top"], bevel=0.15)
box("nor_chip", (5.0, 10.0, CMP_Z0 - 0.875), (5.2, 8.0, 1.75), C["chip"], bevel=0.3)
box("pwr_mcu_chip", (-5.0, 19.0, CMP_Z0 - 0.55), (6.5, 4.4, 1.1), C["chip"], bevel=0.3)
# silkscreen markings on the printed fan-bracket front strip (local z 54.83)
text3d("compute_silk_brand", "BM1684X", (10.0, -21.5, FBR_Z1 + 0.03), 3.0, C["silk"])

# ---------- battery tray + 3S LiPo (11.1 V, 72x38x20 mm) ----------
# the whole tray assembly is raised on 4 printed standoffs (+22 mm) so the
# rear axle (x=-80, final z=44, top at z=46.5) clears the tray floor (final z=48..50)
BAT_DZ = 22.0
box("battery_tray_floor", (-82, 0, 15 + BAT_DZ), (82, 48, 2), C["bracket"], bevel=0.8)          # final z 48..50
box("battery_tray_wall_L", (-82, 22.8, 22 + BAT_DZ), (82, 2.4, 16), C["bracket"], bevel=0.8)    # local z 36..52 -> final 48..64
box("battery_tray_wall_R", (-82, -22.8, 22 + BAT_DZ), (82, 2.4, 16), C["bracket"], bevel=0.8)
box("battery_tray_wall_back", (-120.8, 0, 22 + BAT_DZ), (2.4, 48, 16), C["bracket"], bevel=0.8)
box("battery_tray_wall_front", (-43.2, 0, 22 + BAT_DZ), (2.4, 48, 16), C["bracket"], bevel=0.8)
box("battery_pack", (-82, 0, 26.5 + BAT_DZ), (72, 38, 20), C["battery_3s"], bevel=2.2)          # final z 50.5..70.5
box("battery_strap", (-91, 0, 36.75 + BAT_DZ), (7, 49, 1.8), C["black"], bevel=0.4)             # final z 70.85..72.65
box("battery_label", (-76, 0, 36.3 + BAT_DZ), (36, 24, 1.0), C["rim"], bevel=0.2)               # final z 70.8..71.8
text3d("battery_label_3s", "3S 11.1V", (-76, 0, 36.82 + BAT_DZ), 5.2, C["ink"])
# 4 printed support pillars (diameter 8 mm) from chassis top (final z=26) to tray bottom (final z=48),
# placed at x=-116 / -48, y=+-15 so they straddle the rear axle at x=-80
for sx in (-116, -48):
    for sy in (-15, 15):
        cyl(f"battery_standoff_{sx}_{sy}", (sx, sy, 25.0), 4.0, 22.0, C["chassis"], verts=32, bevel=0.8)
        cyl(f"battery_standoff_washer_{sx}_{sy}", (sx, sy, 34.6), 5.5, 0.8, C["steel"], verts=32)
        cyl(f"battery_standoff_nut_{sx}_{sy}", (sx, sy, 35.5), 4.6, 1.0, C["steel"], verts=6, smooth=False)

# ---------- front ToF distance sensor ----------
box("tof_body", (121, 0, 23), (8, 40, 14), C["black"], bevel=1.2)
for yy in (-10, 10):
    cyl(f"tof_lens_{yy}", (125.5, yy, 23), 2.6, 3, C["lens"], axis='X', verts=20, bevel=0.4)
box("tof_mount", (118, 0, 16), (12, 48, 5), C["bracket"], bevel=1.0)

# ---------- MPU6050 ----------
box("mpu6050", (30, -50, 15.6), (20, 16, 3.2), (0.10, 0.25, 0.65, 1), bevel=0.6)
for xx in (-8, 8):
    for yy in (-6, 6):
        bolt(f"mpu_screw_{xx}_{yy}", (30 + xx, -50 + yy, 17.6), axis='Z', r=1.2, h=1.0)

# ---------- audio: microphone on the front deck + speaker pod on the left side wall ----------
# mic module near the front-right of the chassis top (clear of ToF mount y<=24 and front wheels)
cyl("mic_base", (117, -31, 15.0), 5.6, 2.0, C["black"], verts=32, bevel=0.4)          # final z 26..28
cyl("mic_body", (117, -31, 17.6), 4.3, 5.2, C["chip"], verts=32, bevel=0.5)          # final z 27..32.2
cyl("mic_ring", (117, -31, 20.35), 4.6, 0.8, C["accent"], verts=32, bevel=0.2)       # orange trim ring
cyl("mic_mesh", (117, -31, 20.85), 3.8, 0.7, C["mesh"], verts=32, bevel=0.2)         # grille mesh, final top 33.0
# round speaker pod on the y=-62 chassis side wall between the wheels (x=-16, clear of rear wheel x<-36)
box("speaker_mount", (-16, -60.5, 14.5), (26, 3.0, 16), C["chassis"], bevel=1.0)     # printed spacer block
cyl("speaker_bezel", (-16, -62.9, 14.5), 9.8, 5.2, C["black"], axis='Y', verts=48, bevel=0.9)
cyl("speaker_rim", (-16, -65.7, 14.5), 8.4, 1.1, C["accent"], axis='Y', verts=48, bevel=0.3)
cyl("speaker_grille", (-16, -66.35, 14.5), 6.9, 0.9, C["mesh"], axis='Y', verts=48, bevel=0.2)
cyl("speaker_dome", (-16, -66.95, 14.5), 3.3, 1.0, C["black"], axis='Y', verts=32, bevel=0.4)

# ---------- pan mast + belt-driven anti-twist gimbal ----------
MAST_X = 73.5           # pan axis shifted +1.5 mm: tube x 66.5..80.5 clears carrier (x<=65.0) by 1.5
SERVO_X = 55.6          # offset servo axis, 17.9 mm centre distance to the turntable axis (73.5, 0)
cyl("mast_flange", (MAST_X, 0, 16), 12, 4, C["bracket"], verts=36, bevel=1.0)
cyl("mast_tube", (MAST_X, 0, 57), 7, 86, C["chassis"], verts=36, bevel=1.0)            # final z 26..112
for a in range(4):
    ang = math.radians(a * 90 + 45)
    bolt(f"mast_flange_bolt_{a}", (MAST_X + math.cos(ang) * 9, math.sin(ang) * 9, 18.5), axis='Z', r=1.6, h=1.8)
cyl("mast_top_plate", (MAST_X, 0, 97.5), 24.2, 5, C["bracket"], verts=48, bevel=1.0)    # O48.4x5, final top face z=112

# printed offset bracket on the mast top carrying the MG90S 360 servo at (55.6, 0)
box("pan_gimbal_base", (55.5, 0, 101.5), (28, 40, 3), C["bracket"], bevel=1.0)           # x 41.5..69.5, y +-20, final z 112..115
# two elongated tension slots (x 58.3..61.1, y=+-17.0) with M3 button screws locking into the mast top plate
for sy in (-1, 1):
    box(f"pan_tension_slot_{sy}", (59.7, 17.0 * sy, 103.05), (5.8, 3.0, 0.35), C["black"], bevel=0)
    bolt(f"pan_gimbal_slot_bolt_{sy}", (59.7, 17.0 * sy, 104.0), axis='Z', r=1.6, h=1.6)
box("pan_gimbal_cradle_L", (SERVO_X, 8.75, 109.0), (24, 2.5, 12), C["bracket"], bevel=0.8)
box("pan_gimbal_cradle_R", (SERVO_X, -8.75, 109.0), (24, 2.5, 12), C["bracket"], bevel=0.8)
box("pan_gimbal_cradle_front", (42.75, 0, 109.0), (2.5, 20, 12), C["bracket"], bevel=0.8)
box("pan_offset_servo_body", (SERVO_X, 0, 116.25), (23, 12.5, 26.5), C["servo"], bevel=1.8)   # final z 115..141.5
box("pan_offset_servo_ears", (SERVO_X, 0, 126.0), (33, 12.5, 2.0), C["servo"], bevel=0.6)
box("pan_offset_servo_cap", (SERVO_X, 0, 130.75), (10, 12, 2.5), C["servo_top"], bevel=0.6)
cyl("pan_offset_servo_shaft", (SERVO_X, 0, 136.5), 2.4, 10.0, C["steel"], axis='Z', verts=20)  # final z 143.5..153.5

# 16T GT2 pulley on the offset servo
ring_prism("pan_servo_pulley", SERVO_X, 0, 2.62, 4.9, 134.4, 140.6, C["black"], segs=48, bevel=0.3)
ring_prism("pan_servo_flange_bot", SERVO_X, 0, 2.62, 7.2, 133.7, 134.5, C["accent"], segs=48)
ring_prism("pan_servo_flange_top", SERVO_X, 0,2.62, 7.2, 140.5, 141.3, C["accent"], segs=48)

# fixed central post through the turntable (final z 112..154) with 625 bearing (5x16x5) under the turntable
cyl("pan_center_post", (MAST_X, 0, 121.0), 2.5, 42.0, C["steel"], verts=24)
ring_prism("pan_post_collar", MAST_X, 0, 2.56, 5.9, 127.0, 128.5, C["steel"], segs=40, bevel=0.2)
ring_prism("pan_bearing_inner", MAST_X, 0, 2.56, 3.4, 128.5, 133.5, C["steel"], segs=40)
ring_prism("pan_bearing_seal", MAST_X, 0, 3.45, 5.85, 129.6, 132.4, C["black"], segs=40)
ring_prism("pan_bearing_outer", MAST_X, 0, 5.9, 8.0, 128.5, 133.5, C["steel"], segs=40, bevel=0.2)

# 40T GT2 turntable pulley, flanges and turntable plate
ring_prism("pan_turntable_pulley", MAST_X, 0, 4.2, 12.2, 133.9, 140.6, C["black"], segs=64, bevel=0.3)
ring_prism("pan_pulley_flange_bot", MAST_X, 0, 4.2, 15.0, 133.5, 134.3, C["accent"], segs=64)
ring_prism("pan_pulley_flange_top", MAST_X, 0, 4.2, 15.0, 140.5, 141.3, C["accent"], segs=64)
ring_prism("pan_turntable_plate", MAST_X, 0, 4.2, 20.5, 141.3, 143.8, C["accent"], segs=64, bevel=0.4)

# GT2 belt (6 mm wide) between the 16T servo pulley and the 40T turntable pulley
BELT_Z0, BELT_Z1 = 134.5, 140.5
ring_prism("pan_belt_arc_servo", SERVO_X, 0, 4.9, 6.2, BELT_Z0, BELT_Z1, C["black"], a0_deg=65.93, a1_deg=294.07, segs=64, bevel=0.2)
ring_prism("pan_belt_arc_turn", MAST_X, 0, 12.2, 13.5, BELT_Z0, BELT_Z1, C["black"], a0_deg=-65.93, a1_deg=65.93, segs=64, bevel=0.2)
box("pan_belt_run_top", (68.30, 8.40, 137.5), (23.4, 1.35, 6.0), C["black"], rot=(0, 0, 17.70), bevel=0.2)
box("pan_belt_run_bot", (68.30, -8.40, 137.5), (23.4, 1.35, 6.0), C["black"], rot=(0, 0, -17.70), bevel=0.2)

# 6-wire capsule slip ring (D13.6 x 15): fixed body on the post top, rotor facing up
cyl("slipring_body", (MAST_X, 0, 149.5), 6.8, 15.0, C["black"], verts=40, bevel=0.8)     # final z 154..169
for i, sz in enumerate((144.8, 149.3, 153.8)):
    cyl(f"slipring_band_{i + 1}", (MAST_X, 0, sz), 7.15, 1.6, C["gold"], verts=40)
cyl("slipring_rotor", (MAST_X, 0, 158.5), 4.2, 3.0, C["steel"], verts=32, bevel=0.3)     # final z 169..172
cyl("slipring_coupling", (MAST_X, 0, 160.2), 2.8, 1.0, C["steel"], verts=20)             # final z 171.7..172.7
# M2 set screws (through-drilled cup wall) clamping the slip ring body at -Y and -X
cyl("slipring_setscrew_negY", (MAST_X, -7.0, 151.6), 1.0, 0.8, C["steel"], axis='Y', verts=12)
cyl("slipring_setscrew_negX", (MAST_X - 7.0, 0, 151.6), 1.0, 0.8, C["steel"], axis='X', verts=12)

# U camera bracket: base ring/bars on the turntable, short side walls around the camera,
# and a top bridge reaching back over the slip ring rotor (rotor stays visible from the side)
ring_prism("cam_bracket_base_ring", MAST_X, 0, 9.5, 20.5, 143.8, 146.3, C["accent"], segs=64, bevel=0.4)
for sy in (-1, 1):
    box(f"cam_bracket_base_bar_{sy}", (84.0, 18.5 * sy, 145.05), (40, 6, 2.5), C["accent"], bevel=0.8)
    box(f"cam_bracket_wall_{'L' if sy > 0 else 'R'}", (92.75, 19.5 * sy, 159.05), (22.5, 3, 25.5), C["accent"], bevel=1.2)
box("cam_bracket_bridge", (74.25, 0, 161.8), (17.5, 42, 3.0), C["accent"], bevel=1.0)     # x 65.5..83, final z 172.3..175.3

# USB camera module: final centre z=172, facing +X, offset forward of the mast axis
box("usb_camera_body", (89.5, 0, 160), (12, 30, 27), C["camera"], bevel=2.0)
cyl("usb_camera_lens", (100.5, 0, 160), 7.5, 10, C["black"], axis='X', verts=40, bevel=1.0)
cyl("usb_camera_glass", (106.0, 0, 160), 5.6, 1.8, C["lens"], axis='X', verts=40, bevel=0.3)
for sy in (-1, 1):
    cyl(f"cam_pivot_{sy}", (89.5, 19.5 * sy, 160), 2.6, 2.4, C["steel"], axis='Y', verts=20)

# cable routing: camera -> slip ring rotor -> fixed stator -> down beside the center post / mast
rod("cam_cable_head_0", (83.7, 2.5, 151.5), (80.5, 2.2, 158.6), 1.0, C["black"])
rod("cam_cable_head_1", (80.5, 2.2, 158.6), (76.7, 1.5, 158.6), 1.0, C["black"])
# (USB2 4-wire harness from the slip ring down the mast and across to J_CAM_USB on the carrier)
cable_pts = [(79.2, -2.6, 144.6), (93.5, -6.0, 143.2), (93.5, -6.0, 121.0), (83.5, -4.0, 112.0),
             (81.9, -3.0, 101.2), (81.9, -3.0, 30.5), (83.5, -11.5, 25.0), (78.0, -20.5, 24.6),
             (64.0, -24.5, 24.6), (58.0, -28.0, 24.8), (52.0, -32.0, 26.4), (52.0, -32.0, 28.6)]
for i in range(len(cable_pts) - 1):
    rod(f"cam_cable_{i}", cable_pts[i], cable_pts[i + 1], 1.0, C["black"])

# ---------- convert silkscreen text curves to meshes (keeps OBJECT-color shading + clean .blend) ----------
for _o in [o for o in bpy.data.objects if o.type == 'FONT']:
    bpy.ops.object.select_all(action='DESELECT')
    _o.select_set(True)
    bpy.context.view_layer.objects.active = _o
    bpy.ops.object.convert(target='MESH')

# ---------- ride height: lift every car part 12 mm (ground stays at z=0) ----------
for _o in bpy.data.objects:
    if _o.type == 'MESH' and _o.name != "ground":
        _o.location.z += Z_SHIFT / 1000.0

# ---------- render setup ----------
scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x = 1500
scene.render.resolution_y = 1050
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
scene.render.image_settings.file_format = 'PNG'
try:
    sh = scene.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'OBJECT'
    sh.show_shadows = True
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.show_object_outline = True
    sh.object_outline_color = (0.12, 0.12, 0.14)
    sh.background_type = 'VIEWPORT'
    sh.background_color = (0.90, 0.91, 0.93)
except Exception as e:
    print("shading cfg warning", e)
try:
    scene.display.render_aa = '16'
except Exception:
    pass
if scene.world is None:
    scene.world = bpy.data.worlds.new("World")
scene.world.color = (0.9, 0.91, 0.93)

cam_data = bpy.data.cameras.new("ConceptCam")
cam_obj = bpy.data.objects.new("ConceptCam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj
cam_data.lens = 60

def look_from(loc_m, target_m, lens=60):
    cam_data.lens = lens
    cam_obj.location = loc_m
    d = Vector(target_m) - Vector(loc_m)
    cam_obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

views = [
    ("concept_front34", (0.62, -0.56, 0.432), (0.0, 0.0, 0.097), 60),
    ("concept_rear34", (-0.62, 0.56, 0.412), (-0.01, 0.0, 0.097), 60),
    ("concept_side", (0.05, -0.85, 0.252), (0.0, 0.0, 0.102), 70),
    ("concept_top", (0.02, -0.01, 0.812), (-0.015, 0.0, 0.072), 55),
]
for name, loc, target, lens in views:
    look_from(loc, target, lens)
    scene.render.filepath = f"{OUT_DIR}/{name}.png"
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)
print("DONE")
