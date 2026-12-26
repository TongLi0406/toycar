"""Toy car 3D-printable parts generator (FreeCAD 26.3 headless, FreeCADCmd).

All dimensions in mm.  Global vehicle coordinates used for the assembly layout:
  ground z=0, chassis plate z=22..26 (22 mm ground clearance, +6 mm again),
  wheel dia 88 (radius 44, +6 mm radius to keep axle local height 18 mm),
  tyre width 26, wheel centres y=+/-82, axles x=+/-80, axle height z=44.
Parts are exported in the local coordinates noted in each section; the assembly
placement used for the interference checks is listed in print_notes.md.

Run:  D:\\FreeCAD\\bin\\freecadcmd.exe d:\\models\\toycar\\freecad\\build_parts.py
"""
import os
import math
import FreeCAD as App
import Part
import MeshPart
import Mesh
from FreeCAD import Vector

OUT = r"d:\models\toycar\freecad\stl"
FCSTD = r"d:\models\toycar\freecad\toycar_parts.FCStd"
os.makedirs(OUT, exist_ok=True)

# remove obsolete exports from earlier revisions
for old in ("chassis_plate.stl", "pan_servo_mount.stl", "camera_turntable.stl"):
    p = os.path.join(OUT, old)
    if os.path.exists(p):
        os.remove(p)

doc = App.newDocument("ToyCarParts")
parts = {}
report = []


def add_part(name, shape):
    parts[name] = shape
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.15, AngularDeflection=0.30, Relative=False)
    path = os.path.join(OUT, name + ".stl")
    mesh.write(path)
    brep_ok = shape.isValid() and shape.isClosed() and len(shape.Solids) == 1 and shape.Volume > 1.0
    m = Mesh.Mesh(path)
    mesh_ok = m.isSolid() and (not m.hasNonManifolds()) and m.Volume > 1.0 and (not m.hasSelfIntersections())
    bb = shape.BoundBox
    print("STL %-24s %6d KB  bbox %5.1f x %5.1f x %5.1f  vol %8.1f  BRep:%s Mesh:%s (facets %d)"
          % (name, os.path.getsize(path) // 1024, bb.XLength, bb.YLength, bb.ZLength,
             shape.Volume, "OK" if brep_ok else "BAD", "OK" if mesh_ok else "BAD", m.CountFacets))
    report.append((name, brep_ok, mesh_ok, shape.Volume))


def cyl(r, h, x, y, z, axis="Z"):
    d = {"Z": Vector(0, 0, 1), "Y": Vector(0, 1, 0), "X": Vector(1, 0, 0)}[axis]
    return Part.makeCylinder(r, h, Vector(x, y, z), d)


def box(l, w, h, x, y, z):
    return Part.makeBox(l, w, h, Vector(x, y, z))


def slot_x(length, width, xc, yc, z0, h):
    """Rounded-end (stadium) slot along X, used for chassis ventilation."""
    r = width / 2.0
    half = (length - width) / 2.0
    s = box(length - width, width, h, xc - half, yc - r, z0)
    s = s.fuse(cyl(r, h, xc - half, yc, z0))
    s = s.fuse(cyl(r, h, xc + half, yc, z0))
    return s


def cone(r1, r2, h, x, y, z, axis="Z"):
    d = {"Z": Vector(0, 0, 1), "Y": Vector(0, 1, 0), "X": Vector(1, 0, 0)}[axis]
    return Part.makeCone(r1, r2, h, Vector(x, y, z), d)


def prism_x(pts_yz, x0, x1):
    pts = [Vector(x0, p[0], p[1]) for p in pts_yz]
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(Vector(x1 - x0, 0, 0))


def prism_xy(pts_xy, z0, z1):
    pts = [Vector(p[0], p[1], z0) for p in pts_xy]
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(Vector(0, 0, z1 - z0))


def prism_y(pts_xz, y0, y1):
    pts = [Vector(p[0], y0, p[1]) for p in pts_xz]
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(Vector(0, y1 - y0, 0))


# ============================================================
# 0. constants
# ============================================================
RIM_R, RIM_W = 31.6, 18.0     # scaled radially by 44/32 for the O88 wheel (rim ~O63.2)
WHEEL_R, TIRE_W = 44.0, 26.0  # O88 tire: +6 mm radius restores 22 mm chassis clearance at same axle_local_z
TIRE_SCALE = WHEEL_R / 32.0   # radial scale of tire features vs the earlier O64 tire
AXLE_LOCAL_Z = 18.0           # above chassis top z=26 -> global z=44 (wheel centre)
KINGPIN_Y = 56.0
MAST_X = 73.5                 # pan rotation axis (moved forward 1.5 mm from 72.0)
BATT_X = -82.0
BATT_TRAY_Z = 50.0            # 3S tray bottom (raised 2 mm vs old 48 to clear N20 top at z=49)
SPK_X, SPK_Y, SPK_Z = -8.0, 62.0, 46.0   # round speaker centre on chassis side plane (y=62)
MIC_X, MIC_Y = 116.0, 33.5    # MEMS mic bracket centre on front chassis top
# BM1684X compute board (70 x 50, 4 x M3 at +-31/+-21) + heatsink / fan stack
CORE_X = 10.0                 # core board centre x, y=0 -> board x -25..45, y +-25
CORE_BOTTOM_Z = 41.9          # carrier top 35.6 + 6.3 core standoff (Samtec SFM/TFM-130-02 mated height 6.30 mm)
CORE_TOP_Z = 43.5             # + 1.6 PCB
HS_TOP_Z = 61.1               # heatsink top (base 3 + fins 12 above chip+pad 2.6)
FAN_FRAME_Z = 61.1            # fan bracket frame bottom (frame 6 mm -> top 67.1)
FAN_TOP_Z = 77.1              # 40x40x10 fan on frame top
PAN_SERVO_X = MAST_X - 17.9   # 55.6, center distance fixed at 17.9
PAN_OFFSET = MAST_X - PAN_SERVO_X   # 17.9
HORN_BETA = 70.0              # horn arm angle at neutral (deg, mirrored)
HORN_R = 24.0
TIE_ROD_L = 57.41             # 3D hole-to-hole: sqrt(56.44^2 + 10.5^2)

# ============================================================
# 1. chassis split: rear x=-125..+30, front x=+5..+125 (2 mm lap at x=5..30)
#    both modelled in global coordinates, z=22..26 (22 mm ground clearance)
# ============================================================
# ---- rear (front corners chamfered x=18..30, 62->42 for the O88 tire sweep) ----
rear = prism_xy([(-125, -62), (18, -62), (30, -42), (30, 42), (18, 62), (-125, 62)], 22, 26)
rear = rear.cut(box(25, 130, 2, 5, -65, 24))              # lap: remove upper 2 mm at x 5..30
# ---- front (wheel-sweep pockets: half width 62->42 at x=18..30, stays 42 for x=30..48,
#      returns to 48 by x=58; nose also narrowed 48->42 at x=100..110..125 so the O88 tire
#      clears both +28deg (rear-inner corner) and -28deg (front-inner corner) sweeps) ----
front = prism_xy([(5, -62), (18, -62), (30, -42), (48, -42), (58, -48), (100, -48),
                  (110, -42), (125, -42), (125, 42), (110, 42), (100, 48), (58, 48),
                  (48, 42), (30, 42), (18, 62), (5, 62)], 22, 26)
front = front.cut(box(25, 130, 2, 5, -65, 22))            # lap: remove lower 2 mm at x 5..30

# ---- holes (all O3.4 = r1.7) ----
rear_holes = []
rear_holes += [(-41, -36), (-41, 36)]                     # PCB standoff (rear pair)
rear_holes += [(-116, -16), (-116, 16), (-48, -16), (-48, 16)]   # battery tray legs
rear_holes += [(-86, -34), (-86, 34), (-74, -34), (-74, 34)]     # rear axle pillow blocks (x=-80+-6)
rear_holes += [(-61, 31.5), (-61, 48.5), (-35, 31.5), (-35, 48.5)]   # N20 motor mount (-48,40), widened for Y-axis cradle
rear_holes += [(12, -34), (12, 34), (24, -34), (24, 34)]  # chassis lap screws
rear_holes += [(-24, 57.5), (-4, 57.5)]                   # speaker_mount foot (right side)
for (x, y) in rear_holes:
    rear = rear.cut(cyl(1.7, 8, x, y, 21))
rear = rear.cut(box(40, 8, 4, -20, 44, 21))               # lightening slots
rear = rear.cut(box(40, 8, 4, -20, -52, 21))
# cooling vent slots (12 x 14x3 stadium) in the free bay under the battery tray,
# clear of tray legs (-116/-48, +-16), pillow blocks (+-34) and motor mount
for xc in (-102.0, -84.0, -66.0):
    for yc in (-21.0, -7.0, 7.0, 21.0):
        rear = rear.cut(slot_x(14.0, 3.0, xc, yc, 21.0, 6.0))

front_holes = []
front_holes += [(61, -36), (61, 36)]                      # PCB standoff (front pair)
front_holes += [(84, -15), (84, 15), (120, -15), (120, 15)]   # steering servo mount
for i in range(4):                                        # pan mast flange r=9, 45 deg start
    a = math.radians(45 + i * 90)
    front_holes.append((MAST_X + 9.0 * math.cos(a), 9.0 * math.sin(a)))
front_holes += [(76, -44), (76, 44), (84, -44), (84, 44)] # front C brackets (narrowed edge y=48)
front_holes += [(12, -34), (12, 34), (24, -34), (24, 34)] # chassis lap screws
front_holes += [(119, -22), (119, 22)]                    # ToF bracket (x~120)
front_holes += [(110.5, 29.5), (110.5, 37.5)]             # mic_mount (right-front deck)
for (x, y) in front_holes:
    front = front.cut(cyl(1.7, 8, x, y, 21))
# countersunk heads for the 4 lap screws (M3 CSK, flush in front top face z=26)
for (x, y) in [(12, -34), (12, 34), (24, -34), (24, 34)]:
    front = front.cut(cone(1.7, 3.0, 1.3, x, y, 24.7))
front = front.cut(box(16, 40, 4, 96, -20, 21))            # front lightening/wire slot
# cooling vent slots under the carrier (8 x 10x3 stadium), clear of lap/PCB/mast holes
for xc in (36.0, 50.0):
    for yc in (-36.0, -30.0, 30.0, 36.0):
        front = front.cut(slot_x(10.0, 3.0, xc, yc, 21.0, 6.0))
add_part("chassis_rear", rear)
add_part("chassis_front", front)

# ============================================================
# 2. wheel rim (5 spokes, 625 bearing seat O16.1 x 5.2, axle O5.2, M3 set screw)
# ============================================================
rim = cyl(RIM_R, RIM_W, 0, 0, -RIM_W / 2.0)
for i in range(5):
    a = math.radians(i * 72.0)
    rim = rim.cut(cyl(5.8 * TIRE_SCALE, 20.0, 15.0 * TIRE_SCALE * math.cos(a), 15.0 * TIRE_SCALE * math.sin(a), -10.0))
rim = rim.cut(cyl(8.05, 5.2, 0, 0, -9.0))                # 625 pocket z -9..-3.8
rim = rim.cut(cone(8.45, 8.05, 0.6, 0, 0, -9.05))
rim = rim.cut(cyl(2.6, 22.0, 0, 0, -11.0))               # O5.2 axle bore
rim = rim.cut(cyl(4.25, 3.2, 0, 0, 6.0))                 # M4 head recess
rim = rim.cut(cyl(1.5, 26.0, 0, -25.0, 4.0, "Y"))        # M3 radial set screw
rim.rotate(Vector(0, 0, 0), Vector(1, 0, 0), -90.0)      # axis Y, pocket on -Y (inboard)
add_part("wheel_rim", rim)

# ============================================================
# 3. TPU tire O88 x 26, bore O63.0 (0.2 mm diametral interference on rim O63.2)
#    radial features scaled by TIRE_SCALE = 44/32 vs the earlier O64 tire
# ============================================================
tire = cyl(WHEEL_R, TIRE_W, 0, 0, -TIRE_W / 2.0)
tire = tire.cut(cyl(22.9 * TIRE_SCALE, 28.0, 0, 0, -14.0))
tire = tire.cut(cone(24.2 * TIRE_SCALE, 22.9 * TIRE_SCALE, 2.6, 0, 0, -13.1))
tire = tire.cut(cone(22.9 * TIRE_SCALE, 24.2 * TIRE_SCALE, 2.6, 0, 0, 10.5))
for i in range(24):
    g = box(1.8, 14.0, 18.0, -0.9, 30.8 * TIRE_SCALE, -9.0)
    g.rotate(Vector(0, 0, 0), Vector(0, 0, 1), i * 15.0)
    tire = tire.cut(g)
tire = tire.cut(cyl(40.0 * TIRE_SCALE, 3.2, 0, 0, 11.0).cut(cone(34.4 * TIRE_SCALE, 28.0 * TIRE_SCALE, 3.2, 0, 0, 11.0)))
tire = tire.cut(cyl(40.0 * TIRE_SCALE, 3.2, 0, 0, -14.2).cut(cone(28.0 * TIRE_SCALE, 34.4 * TIRE_SCALE, 3.2, 0, 0, -14.2)))
tire.rotate(Vector(0, 0, 0), Vector(1, 0, 0), 90.0)
add_part("tire_tpu", tire)

# ============================================================
# 4. steering knuckle (origin = kingpin axis, z=0 = chassis top, +Y outboard)
# ============================================================
k = cyl(5.5, 23.0, 0, 0, 4.5)
k = k.fuse(box(12.0, 8.0, 14.0, -6.0, 4.0, 11.0))
k = k.fuse(box(12.0, 7.0, 14.0, -6.0, 8.0, 11.0))
arm = box(30.0, 7.0, 7.0, -15.0, -3.5, AXLE_LOCAL_Z - 3.5)
arm.rotate(Vector(0, 0, 0), Vector(0, 0, 1), math.degrees(math.atan2(-12.0, -22.0)))
arm.translate(Vector(-10.5, -5.5, 0))
k = k.fuse(arm)
k = k.cut(cyl(1.65, 30.0, 0, 0, 1.5))                    # kingpin O3.3
k = k.cut(cyl(2.15, 10.5, 0, 5.5, AXLE_LOCAL_Z, "Y"))    # M4 axle O4.3
k = k.cut(cyl(1.2, 12.0, -22.0, -12.0, 12.0))            # ball joint O2.4 -> global (58,+-44,32)
add_part("steering_knuckle", k)

# ============================================================
# 5. rear axle pillow block (origin = axle centre at chassis top; axle axis Y z=18)
# ============================================================
blk = box(26, 14, 4, -13, -7, 0)
blk = blk.fuse(box(18, 12, 24.5, -9, -6, 4.0))
blk = blk.cut(cyl(8.05, 5.3, 0, -6.1, AXLE_LOCAL_Z, "Y"))
blk = blk.cut(cone(8.45, 8.05, 0.6, 0, -6.05, AXLE_LOCAL_Z, "Y"))
blk = blk.cut(cyl(2.6, 14.0, 0, -7.0, AXLE_LOCAL_Z, "Y"))
for x in (-6.0, 6.0):
    blk = blk.cut(cyl(1.7, 10.0, x, 0, -1.0))
    blk = blk.cut(cyl(3.1, 3.4, x, 0, 4.4))
add_part("pillow_block", blk)

# ============================================================
# 6. 3S battery tray: 78.4 x 44.4 x 24.1, bottom local z=0 -> global 50.
#    cavity 73.6 x 40.0 x 21.5 (battery 72 x 38 x 20: 0.8/1.0/1.5 mm margins).
#    4 legs O9 x 24 (z -24..0.5) at local (+-34,+-16) = chassis (-116/-48,+-16);
#    floor 2.6, walls x 2.4 / y 2.2; hex M3 nut recess opens to cavity floor.
#    Side strap slots 2 pairs at x=+-16; +X top wire notch 16 x 7 for XT60 leads.
# ============================================================
tray = box(78.4, 44.4, 24.1, -39.2, -22.2, 0)
for sx in (-1, 1):
    for sy in (-1, 1):
        tray = tray.fuse(cyl(4.5, 24.5, sx * 34.0, sy * 16.0, -24.0))
tray = tray.cut(box(73.6, 40.0, 21.5, -36.8, -20.0, 2.6))
for sx in (-16.0, 16.0):                                  # zip-tie strap slots through y walls
    for sy in (-1, 1):
        tray = tray.cut(box(5.0, 4.0, 5.0, sx - 2.5, sy * 21.1 - 2.0, 7.0))
tray = tray.cut(box(5.4, 16.0, 7.2, 34.0, -8.0, 17.0))    # +X battery lead notch (top open)
for sx in (-1, 1):
    for sy in (-1, 1):
        lx, ly = sx * 34.0, sy * 16.0
        tray = tray.cut(cyl(1.7, 28.0, lx, ly, -25.0))
        hpts = [Vector(lx + 3.35 * math.cos(math.radians(60 * i)),
                       ly + 3.35 * math.sin(math.radians(60 * i)), -1.0) for i in range(6)]
        hpts.append(hpts[0])
        tray = tray.cut(Part.Face(Part.makePolygon(hpts)).extrude(Vector(0, 0, 3.6)))
for sy in (-1, 1):                                        # carrier rear-edge relief on front legs (x>=-45)
    tray = tray.cut(box(4.0, 12.0, 7.5, 36.2, sy * 16.0 - 6.0, -19.0))
add_part("battery_tray", tray)

# ============================================================
# 7. pan mast: local z=0 at chassis top (26), total 86 -> global top z=112
#    flange O28x5, tube O16, 45deg gusset, top plate O48x5
# ============================================================
mast = cyl(14.0, 5.0, 0, 0, 0)                            # base flange O28 z0..5
mast = mast.fuse(cyl(7.0, 58.8, 0, 0, 5.0))               # tube O14 (r7 -> outer edge x=66.5), z 5..63.8
mast = mast.fuse(cone(7.0, 24.2, 17.2, 0, 0, 63.8))       # 45deg gusset z 63.8..81
mast = mast.fuse(cyl(24.2, 5.0, 0, 0, 81.0))              # top plate O48.4, z 81..86
mast = mast.cut(cyl(5.2, 90.0, 0, 0, -1.0))               # central cable bore O10.4
for i in range(4):                                        # base O3.4 on r=9, 45deg start
    a = math.radians(45 + i * 90)
    mast = mast.cut(cyl(1.7, 6.0, 9.0 * math.cos(a), 9.0 * math.sin(a), -1.0))
for y in (-17.0, 17.0):                                   # pan_servo_bracket tension-slot pilots (global 59.0, +-17.0)
    mast = mast.cut(cyl(1.4, 12.0, 59.0 - MAST_X, y, 79.0))
for ang in (90.0, 210.0, 330.0):                          # pan_central_post pilots r=6.4 (O2.8)
    a = math.radians(ang)
    mast = mast.cut(cyl(1.4, 12.0, 6.4 * math.cos(a), 6.4 * math.sin(a), 79.0))
add_part("pan_mast", mast)

# ============================================================
# 8. steering servo mount (SG90/MG90S 180deg), local origin = servo axis (102,0),
#    z=0 at chassis top. plate 0..4, collar 4..28, ears rest at z=28.
# ============================================================
sm = box(44, 38, 4, -22, -19, 0)
sm = sm.fuse(box(20, 32, 21, -10, -16, 4))                # collar x +-10, y +-16, z 4..25 (SG90 ear seat 21 mm above body bottom)
sm = sm.cut(box(12.8, 23.4, 25.0, -6.4, -11.7, 3.8))      # body cavity (body 12.2 x 22.8, long axis Y)
for sx in (-1, 1):
    for sy in (-1, 1):
        sm = sm.cut(cyl(1.7, 8.0, sx * 18.0, sy * 15.0, -1.0))   # to chassis (84/120, +-15)
for sy in (-1, 1):
    sm = sm.cut(cyl(0.9, 8.0, 0.0, sy * 13.75, 19.0))            # SG90 ear pilots O1.8
# two side limit ribs (guide/stop for servo lead & body) on plate
sm = sm.fuse(box(2.0, 8.0, 6.0, -12.0, -10.0, 4.0))
sm = sm.fuse(box(2.0, 8.0, 6.0, -12.0, 2.0, 4.0))
# notch left edge for pan mast base flange (r14 at global x=73.5) -> 0.8 mm clearance
sm = sm.cut(cyl(14.8, 8.0, MAST_X - 102.0, 0.0, -1.0))
add_part("steering_servo_mount", sm)

# ============================================================
# 9. servo horn arm (bolts on top of SG90 horn): origin = shaft axis,
#    arms at +/-70deg (HORN_BETA), ball radius 24, thickness 5 (z 0..5)
#    Neutral => inner 28.0deg / outer 22.8deg at servo +/-21deg (PWM ~1265..1735us)
# ============================================================
horn = cyl(6.5, 5.0, 0, 0, 0)
horn = horn.cut(cyl(1.5, 7.0, 0, 0, -1.0))                # O3.0 horn screw
for s in (-1, 1):
    ang = s * HORN_BETA
    ar = box(HORN_R, 8.0, 5.0, 0, -4.0, 0).fuse(cyl(4.5, 5.0, HORN_R, 0, 0))
    ar.rotate(Vector(0, 0, 0), Vector(0, 0, 1), ang)
    horn = horn.fuse(ar)
    c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    horn = horn.cut(cyl(1.2, 7.0, HORN_R * c, HORN_R * sn, -1.0))   # O2.4 ball stud
    horn = horn.cut(cyl(1.1, 7.0, 5.0 * c, 5.0 * sn, -1.0))         # O2.2 fixing to original horn
add_part("servo_horn_arm", horn)

# ============================================================
# 10. steering tie rod: hole-to-hole 57.41 (3D; 56.44 horizontal + 10.5 z),
#     flat bar 8 x 6, holes O2.4.  STL hole spacing == printed length.
# ============================================================
rod = box(TIE_ROD_L, 8.0, 6.0, 0, -4.0, 0).fuse(cyl(5.5, 6.0, 0, 0, 0)).fuse(cyl(5.5, 6.0, TIE_ROD_L, 0, 0))
rod = rod.cut(cyl(1.2, 8.0, 0.0, 0.0, -1.0))
rod = rod.cut(cyl(1.2, 8.0, TIE_ROD_L, 0.0, -1.0))
add_part("steering_tie_rod", rod)

# ============================================================
# 11. pan servo bracket (MG90S 360deg), local origin = servo axis, z=0 = mast top (100)
#     plate z0..4, collar z4..28 (ears at 28), 2 x M3 CSK to mast (local (4.9,+-16.9))
# ============================================================
psb = box(20.25, 43.0, 4.0, -12.0, -21.5, 0)              # plate x -12..+8.25, y +-21.5, z 0..4
psb = psb.fuse(box(16.0, 30.4, 21.0, -8.0, -15.2, 4.0))   # collar x +-8.0, y +-15.2, z 4..25 (ear seat)
# thickened bosses around the two servo ear pilots (outer wall 2.15 mm; clears hex-key path)
for sy in (-1, 1):
    yb = 15.2 if sy > 0 else -16.8
    psb = psb.fuse(box(3.95, 1.6, 21.0, -3.0, yb, 4.0))
psb = psb.cut(box(13.2, 24.0, 25.0, -6.6, -12.0, 3.8))    # cavity for 12.2 x 22.8 body
psb = psb.cut(box(6.0, 50.0, 30.0, 6.2, -25.0, 4.0))      # open collar +X side only (plate stays intact)
# driver-clearance notches in the collar above the tension slots (hex key clears boss)
for y0 in (14.3, -17.0):
    psb = psb.cut(box(5.2, 2.7, 22.0, 1.0, y0, 3.9))
# belt-tension slots: through stadium (O3.4, travel +-1.15 along X) with smooth oval
# countersink (M3 flat head flush at plate top z=4); centre local x=3.85, y=+-17.0.
# C = 17.2..19.5 mm (s = C - 14.5 -> 2.7..5.0; slot 2.7..5.0)
for sy in (-1, 1):
    yc = sy * 17.0
    xc = 3.85
    h = 1.15
    psb = psb.cut(box(2.0 * h, 3.4, 8.0, xc - h, yc - 1.7, -1.0))
    for sx in (-h, h):
        psb = psb.cut(cyl(1.7, 8.0, xc + sx, yc, -1.0))
    for k in range(-5, 6):
        psb = psb.cut(cone(1.7, 3.0, 1.3, xc + k * 0.23, yc, 2.7))
for sy in (-1, 1):
    psb = psb.cut(cyl(0.9, 8.0, 0.0, sy * 13.75, 19.0))   # ear pilots O1.8
add_part("pan_servo_bracket", psb)

# ============================================================
# 12. pan turntable: local z=0 = bottom (global 139.5); print upside-down
#     (top disc face on bed). 40T GT2 ring r12.7 z0..7.4 (teeth z0..6.9, root r11.2);
#     top disc O44 z7.4..14.7 (global 140.9..148.2) with 608 pocket O22.1 x 7.2.
#     NO bottom flange (belt guidance by 16T pulley geometry / GT2 teeth).
# ============================================================
tt = cyl(12.25, 7.4, 0, 0, 0)                             # gear hub r12.25 z 0..7.4 (OD O24.5)
tt = tt.fuse(cyl(22.0, 7.3, 0, 0, 7.4))                   # top disc O44 z 7.4..14.7
for i in range(40):                                       # 40T GT2 tooth grooves z 0..6.9 (root r10.9)
    g = box(1.35, 4.0, 6.9, -0.675, 10.9, 0.0)
    g.rotate(Vector(0, 0, 0), Vector(0, 0, 1), i * 9.0)
    tt = tt.cut(g)
tt = tt.cut(cyl(11.05, 7.25, 0, 0, 7.45))                 # 608 bearing pocket O22.1 x 7.2 from top
tt = tt.cut(cone(11.05, 11.45, 0.7, 0, 0, 14.0))          # entry chamfer
tt = tt.cut(cyl(5.5, 9.0, 0, 0, -1.0))                    # O11 centre clearance for O10 post
for i in range(4):                                        # 4 x O2.6 M3 self-tap pilots at r=15, 45deg
    a = math.radians(45 + i * 90)
    tt = tt.cut(cyl(1.3, 8.0, 15.0 * math.cos(a), 15.0 * math.sin(a), 7.0))
add_part("pan_turntable", tt)

# ============================================================
# 13. pan central post: local z=0 = mast top (global 100)
#     flange O18.4 z0..4 (3 x M3 CSK r=6.8), tube O10 z4..35.2, 608 journal O8 z35.2..42.2
#     (global 141.2..148.2), tube O10 z42.2..78, slip-ring cup O17.2 (wall 1.65, floor z=79 -> global 185,
#     wall to 83), 2 x M2 radial set screws, cable bore O4.5 through.
# ============================================================
post = cyl(8.6, 4.0, 0, 0, 0)                             # flange O17.2 z0..4
post = post.fuse(cyl(5.0, 31.2, 0, 0, 4.0))               # O10 z 4..35.2
post = post.fuse(cyl(4.0, 7.0, 0, 0, 35.2))               # O8 608 journal z 35.2..42.2
post = post.fuse(cyl(5.0, 35.8, 0, 0, 42.2))              # O10 z 42.2..78
post = post.fuse(cyl(8.9, 5.0, 0, 0, 78.0))               # cup O17.8 z 78..83 (wall 1.95)
post = post.cut(cyl(6.95, 5.0, 0, 0, 79.0))               # cup recess O13.9, floor z=79 (global 179)
post = post.cut(cyl(2.25, 86.0, 0, 0, -1.0))              # cable bore O4.5 through
for ang in (90.0, 210.0, 330.0):                          # 3 x O3.4 flange holes r=6.4
    a = math.radians(ang)
    post = post.cut(cyl(1.7, 5.0, 6.4 * math.cos(a), 6.4 * math.sin(a), -1.0))
# 4 glue grooves (0.3 mm deep into inner wall r6.95->7.25, wall behind 1.65 mm)
for ang in (45.0, 135.0, 225.0, 315.0):
    g = box(0.45, 1.4, 3.8, 6.8, -0.7, 79.2)
    g.rotate(Vector(0, 0, 0), Vector(0, 0, 1), ang)
    post = post.cut(g)
# M2 set-screw holes drilled THROUGH the cup wall (end radius 5.8 < 6.4) for O13.6 slip ring
post = post.cut(cyl(0.8, 4.2, 0, -10.0, 81.5, "Y"))       # y -10.0..-5.8 (M2 x 4)
post = post.cut(cyl(0.8, 4.2, -10.0, 0, 81.5, "X"))       # x -10.0..-5.8 (M2 x 4)
add_part("pan_central_post", post)

# ============================================================
# 13b. printed 16T GT2 pulley with SG90/MG90S spline socket (low profile)
#      local z=0 = hub bottom (global 138.5, rests on servo case top at z=112).
#      body r4.65 z0.9..7.3 (global 127.4..133.8), hub r4.0, root r3.95;
#      bore O4.7 + 4 axial anti-rotation ribs (press/interference fit on MG90S
#      O4.8 spline), depth 6.0 + O2.6 horn-screw hole. Min radial wall 1.6 mm.
# ============================================================
gp = cyl(4.0, 7.3, 0, 0, 0)                               # hub r4.0 z0..7.3
gp = gp.fuse(cyl(4.60, 6.4, 0, 0, 0.9))                   # 16T body r4.60 (OD O9.2) z0.9..7.3; >=1.0 gap to 40T
for i in range(16):                                       # 16 GT2 tooth grooves (root r3.95, shallow)
    g = box(1.05, 2.8, 6.6, -0.525, 3.95, 0.8)
    g.rotate(Vector(0, 0, 0), Vector(0, 0, 1), i * 22.5)
    gp = gp.cut(g)
gp = gp.cut(cyl(2.35, 6.0, 0, 0, -0.1))                   # O4.7 spline socket z0..5.9 (wall 1.6)
for i in range(4):                                        # 4 axial ribs O0.65 x 0.25 (anti-slip)
    rb = box(0.45, 0.65, 5.8, 2.15, -0.325, 0.05)
    rb.rotate(Vector(0, 0, 0), Vector(0, 0, 1), i * 90.0)
    gp = gp.fuse(rb)
gp = gp.cut(cyl(1.3, 9.0, 0, 0, -0.5))                    # O2.6 horn screw clearance
gp = gp.cut(cone(1.3, 2.6, 1.0, 0, 0, 6.3))               # M2.5 countersink at top face
add_part("gt2_16t_servo_pulley", gp)

# ============================================================
# 13c. rear-drive 40T GT2 belt guide flanges (2 pcs, flat rings y=42.5..46.5 and
#      53.5..57.5 at rear axle, straddling bought 40T 5 mm-bore pulley at y=50).
#      O27 x 4, bore O5.1, M3 radial set screw (through flange, 0.5 wall each side).
# ============================================================
rp = cyl(13.5, 4.0, 0, 0, 0)                              # flat ring O27 x 4
rp = rp.cut(cyl(2.55, 6.0, 0, 0, -1.0))                   # O5.1 axle bore
rp = rp.cut(cyl(1.5, 12.0, -6.0, 0, 2.0, "X"))            # M3 radial set screw
add_part("rear_pulley_flange", rp)

# ============================================================
# 14. camera bracket for Orbbec Astra Mini S RGB-D (84.9 x 20 x 19.6 mm)
#     local origin = pan rotation axis, z=0 = base bottom (global 154.2).
#     Base / side towers / top bridge keep the original slip-ring interface:
#     base x -18..24, y +-22, z 0..3; towers y +-19..22, x -16..24, z 3..57.8;
#     top bridge x +-4, y +-19, z 52.0..57.8 (global 206.2..212.0), O6 cable
#     passage + 2xO2.2 rotor screws + 4xO3.4 base holes (r=15, 45deg).
#     NEW tilted camera cradle (pitch down 0.10 rad about camera centre):
#       camera bay  x 26.0..46.0 (centre x=36.0 -> global 110.0, +21 mm),
#                   y +-42.45 (84.9), z 10.1..29.9 (19.8),
#                   centre (36.0, 0, 20.0) -> global (110.0, 0, 174.2);
#       shelf x 22.5..47.5, y +-45.5, z 7.1..10.1 (camera rests on z=10.1);
#       end walls y +-42.95..45.45, z 7.1..32.5 (0.5 mm foam clearance / side);
#       top clamp strap x 30..44, y +-44.25, z 30.4..32.4 (0.5 mm foam gap);
#       rear corner stops x 23.5..25.9, y +-28..43.5, z 9.5..16 (DF13 centre open);
#       front low lip x 46..47.5, y +-35, z 9.5..11.7 (1.6 mm above shelf);
#       pedestal x 22..32, y +-14, z 2..8.8 joins base to tilted shelf.
#     The 3D-printed cradle clamps the module by its body (84.9 x 20 x 19.6)
#     with foam tape; no camera screws are required. Old pitch pivot holes are
#     removed (fixed 0.10 rad down pitch, matching MuJoCo cam_pitch).
# ============================================================
cb = box(42.0, 44.0, 3.0, -18.0, -22.0, 0)
cb = cb.fuse(box(40.0, 3.0, 54.8, -16.0, 19.0, 3.0))      # +Y tower x -16..24, z 3..57.8
cb = cb.fuse(box(40.0, 3.0, 54.8, -16.0, -22.0, 3.0))     # -Y tower
cb = cb.fuse(box(8.0, 38.0, 5.8, -4.0, -19.0, 52.0))      # top bridge x +-4, y +-19, z 52.0..57.8
for x0 in (-3.0, 1.0):                                    # 45deg gussets under the top bridge
    cb = cb.fuse(prism_x([(-19.0, 45.0), (-12.0, 52.0), (-19.0, 52.0)], x0, x0 + 2.0))
    cb = cb.fuse(prism_x([(19.0, 45.0), (12.0, 52.0), (19.0, 52.0)], x0, x0 + 2.0))
cb = cb.cut(cyl(7.0, 5.0, 0, 0, -1.0))                    # O14 centre clearance for central post
for i in range(4):                                        # base holes O3.4 at r=15, 45deg
    a = math.radians(45 + i * 90)
    cb = cb.cut(cyl(1.7, 6.0, 15.0 * math.cos(a), 15.0 * math.sin(a), -1.0))
cb = cb.cut(cyl(3.0, 12.0, 0, 0, 50.0))                   # O6 rotor lead passage through top bridge
for sx in (-1, 1):                                        # 2 x O2.2 screws to slip-ring rotor
    cb = cb.cut(cyl(1.1, 12.0, sx * 2.2, 0.0, 50.0))

# --- Astra Mini S cradle, modelled flat then pitched down 0.10 rad (5.73 deg) ---
cradle = box(25.0, 91.0, 3.0, 22.5, -45.5, 7.1)           # shelf x 22.5..47.5, top z=10.1
cradle = cradle.fuse(box(25.0, 2.5, 25.4, 22.5, 42.95, 7.1))    # +Y end wall z 7.1..32.5
cradle = cradle.fuse(box(25.0, 2.5, 25.4, 22.5, -45.45, 7.1))   # -Y end wall
cradle = cradle.fuse(box(14.0, 88.5, 2.0, 30.0, -44.25, 30.4))  # top clamp strap z 30.4..32.4
for sy in (-1, 1):                                        # rear corner stops (centre open for DF13)
    y0 = 28.0 if sy > 0 else -43.5
    cradle = cradle.fuse(box(2.4, 15.5, 6.5, 23.5, y0, 9.5))
cradle = cradle.fuse(box(1.5, 70.0, 2.2, 46.0, -35.0, 9.5))      # front low lip z 9.5..11.7
CAM_CENTRE = Vector(36.0, 0.0, 20.0)
cradle.rotate(CAM_CENTRE, Vector(0, 1, 0), math.degrees(0.10))   # optical axis pitches down 5.73 deg
cb = cb.fuse(cradle)
cb = cb.fuse(box(10.0, 28.0, 6.8, 22.0, -14.0, 2.0))      # pedestal x 22..32, z 2..8.8 (base <-> shelf)
add_part("camera_bracket", cb)

# ============================================================
# 15. N20 motor mount (origin = mount centre (-48,40), z=0 = chassis top)
#     Y-axis open-top cradle: motor (12 x 10) sits on z=13 (axis z=18 -> global 32),
#     tunnel x +-7.5, y global 24..44; pulley plane y=45..52 (centre 48.5) is
#     completely outside the saddle front face (y=44) so belt runs free.
#     base 34 x 24 (holes local +-13, +-8.5 -> chassis -61/-35, 31.5/48.5).
# ============================================================
mm = box(34, 24, 4, -17, -12, 0)
mm = mm.fuse(box(21, 20, 22, -10.5, -16, 4))               # saddle y local -16..4 (global 24..44)
mm = mm.cut(box(15.0, 24.0, 13.0, -7.5, -18.0, 13.0))      # open-top / open-end tunnel z 13..26
for x in (-13.0, 13.0):
    for y in (-8.5, 8.5):
        mm = mm.cut(cyl(1.7, 6.0, x, y, -1.0))
mm = mm.cut(box(34, 3.2, 1.2, -17, -1.6, -0.2))            # zip-tie strap slot
add_part("motor_mount", mm)

# ============================================================
# 16. front steering C-bracket (right side; mirror for left)
#     origin = kingpin axis at chassis top z=26, +Y outboard, +X forward.
#     ears y -16..+6 (global y 40..62), column y -16..-11, z local 4..32 (global 18..46)
# ============================================================
fb = box(22, 22, 4, -11, -16, 0)                          # lower ear z 0..4
fb = fb.fuse(box(4, 14, 28, 7, -16, 4))                  # column front-inboard x 7..11, y -16..-2, z 4..32 (clear of knuckle sweep)
fb = fb.fuse(box(22, 22, 4, -11, -16, 28))                # upper ear z 28..32 (global 42..46)
fb = fb.cut(box(18.0, 11.2, 6.0, -11.2, -16.2, 26.0))     # trim inboard-rear upper ear (tie-rod clearance)
fb = fb.fuse(prism_y([(7.0, 4.0), (3.0, 4.0), (7.0, 8.0)], -16.0, -7.0))
fb = fb.fuse(prism_y([(7.0, 28.0), (3.0, 28.0), (7.0, 24.0)], -16.0, -7.0))
fb = fb.cut(cyl(1.65, 40.0, 0, 0, -2.0))                  # kingpin O3.3
for sx in (-1, 1):                                        # 2 x M3 CSK at (+-4,-12) -> chassis (76/84,+-44)
    hx, hy = sx * 4.0, -12.0
    fb = fb.cut(cyl(1.7, 8.0, hx, hy, -1.0))
    fb = fb.cut(cone(3.0, 1.7, 1.3, hx, hy, 2.7))
add_part("front_steering_bracket", fb)

# ============================================================
# 17. optional PCB standoff O6 x 8
# ============================================================
so = cyl(3.0, 8.0, 0, 0, 0)
so = so.cut(cyl(1.35, 10.0, 0, 0, -1.0))
add_part("pcb_standoff", so)

# ============================================================
# 17b. BM1684X core board standoff O6 x 6.3 (4 pcs)
#      carrier top 35.6 -> core PCB bottom 41.9; core PCB z 41.9..43.5.
#      placed at core centre (10,0) + (+-31,+-21) -> (-21/41, +-21, 35.6)
#      6.3 mm matches Samtec TFM-130-02-L-D + SFM-130-02-L-D-A mated height (6.30 mm).
# ============================================================
cs = cyl(3.0, 6.3, 0, 0, 0)
cs = cs.cut(cyl(1.35, 8.3, 0, 0, -1.0))
add_part("core_standoff", cs)

# ============================================================
# 17c. BM1684X heatsink locator / clamp ring: ring 48.8 x 48.8 x 6 with 40.4 x 40.4
#      window (heatsink 40 x 40, 0.2 clearance per side) + 4 corner ears (11 x 8 x 6)
#      reaching the 4 x O3.4 M3 holes at (+-31,+-21); no full-board plate, so
#      front-side LPDDR4X / PMIC / Buck parts outside the 40.4 window stay clear.
#      local z=0 = bottom -> assembly (10,0,43.5) (global 43.5..49.5; wraps
#      heatsink base 46.1..49.1 + fin root).  Ears are 8 mm wide (y 17..25) to seat
#      the fan_bracket 8 x 8 legs.  Keep-out: components must stay outside the
#      ring band (x/y +-20.2..+-24.4 around centre) and the 4 corner ears.
# ============================================================
hb = box(48.8, 48.8, 6.0, -24.4, -24.4, 0.0)
hb = hb.cut(box(40.4, 40.4, 8.0, -20.2, -20.2, -1.0))
for sx in (-31.0, 31.0):
    for sy in (-21.0, 21.0):
        x0 = min(-24.0 if sx < 0 else 24.0, -35.0 if sx < 0 else 35.0)
        hb = hb.fuse(box(11.0, 8.0, 6.0, x0, sy - 4.0, 0.0))
        hb = hb.cut(cyl(1.7, 8.0, sx, sy, -1.0))
add_part("bm1684x_heatsink_bracket", hb)

# ============================================================
# 17d. 40x40 fan bracket: 70 x 50 x 6 top frame (local z 0..6 -> global 61.1..67.1)
#      + 4 legs 8 x 8 (local z -11.6..0 -> global 49.5..61.1, sitting on the
#      heatsink bracket top z=49.5), O36 top inlet, 4 x O3.4 through holes at
#      (+-31,+-21) for M3x30 (bracket+heatsink plate+core+standoff = 31.5),
#      4 x O2.7 x 5.0 blind pilots at (+-16,+-16) for 40 mm fan self-tap screws.
#      Print upside-down: flip so the fan seat face (local z=6) is on the bed;
#      legs then point up (no supports).  Fan 40x40x10 sits on z=6 -> top 77.1.
# ============================================================
fb2 = box(70.0, 50.0, 6.0, -35.0, -25.0, 0.0)
for sx in (-31.0, 31.0):
    for sy in (-21.0, 21.0):
        fb2 = fb2.fuse(box(8.0, 8.0, 11.6, sx - 4.0, sy - 4.0, -11.6))
fb2 = fb2.cut(cyl(18.0, 10.0, 0.0, 0.0, -2.0))            # O36 fan inlet through frame
for sx in (-31.0, 31.0):
    for sy in (-21.0, 21.0):
        fb2 = fb2.cut(cyl(1.7, 22.0, sx, sy, -11.7))
for sx in (-16.0, 16.0):
    for sy in (-16.0, 16.0):
        fb2 = fb2.cut(cyl(1.35, 5.0, sx, sy, 1.0))        # blind fan screw pilots z 1..6
add_part("fan_bracket", fb2)

# ============================================================
# 18. round speaker mount (right side, chassis y=62 plane; speaker axis Y).
#     local origin = speaker centre on inner face (global (-8, 62, 46)):
#       local x = global x + 8, local y = global y - 62, local z = global z - 46.
#     side plate 48 x 48 x 4 (global y 62..66, z 22..70), O36.6 centre hole;
#     foot 48 x 9 x 4 (local y -9..0 -> global y 53..62, z local -20..-16 ->
#     global z 26..30) on chassis top with 2 x O3.4 at local (-16, -4.5) and
#     (4, -4.5) -> global (-24, 57.5)/(-4, 57.5); 4 corner O3.4 at (+-20,+-20)
#     for M3 grille screws (nuts on inner face).  Speaker (O36 x ~6-8) sits on
#     y=66 face; speaker_grille clamps it from outside.
# ============================================================
sp = box(48.0, 4.0, 48.0, -24.0, 0.0, -24.0)
sp = sp.fuse(box(48.0, 9.0, 4.0, -24.0, -9.0, -20.0))
sp = sp.cut(cyl(18.3, 6.0, 0.0, -1.0, 0.0, "Y"))          # O36.6 sound/rear opening
for hx in (-16.0, 4.0):                                   # foot -> chassis holes (vertical Z)
    sp = sp.cut(cyl(1.7, 10.0, hx, -4.5, -25.0))
for sx in (-20.0, 20.0):                                  # grille screw holes
    for sz in (-20.0, 20.0):
        sp = sp.cut(cyl(1.7, 6.0, sx, -1.0, sz, "Y"))
add_part("speaker_mount", sp)

# ============================================================
# 19. speaker grille / sound-hole guard: 48 x 48 x 3 flat plate, modelled
#     print-ready in XY (z 0..3, z=3 outer face).  Assembly: rotate -90 deg
#     about X (local +Z -> global +Y, local +Y -> global -Z), origin at
#     global (-8, 72, 46) -> global y 72..75 for a 6 mm deep speaker.
#     4 x countersunk O3.4 at (+-20,+-20); acoustic pattern 1 x O4 + 6 x O3
#     (r=8) + 12 x O3 (r=15).
# ============================================================
sg = box(48.0, 48.0, 3.0, -24.0, -24.0, 0.0)
for sx in (-20.0, 20.0):
    for sy in (-20.0, 20.0):
        sg = sg.cut(cyl(1.7, 5.0, sx, sy, -1.0))
        sg = sg.cut(cone(1.7, 3.0, 1.3, sx, sy, 1.7))
sg = sg.cut(cyl(2.0, 5.0, 0.0, 0.0, -1.0))
for i in range(6):
    a = math.radians(i * 60.0)
    sg = sg.cut(cyl(1.5, 5.0, 8.0 * math.cos(a), 8.0 * math.sin(a), -1.0))
for i in range(12):
    a = math.radians(i * 30.0 + 15.0)
    sg = sg.cut(cyl(1.5, 5.0, 15.0 * math.cos(a), 15.0 * math.sin(a), -1.0))
add_part("speaker_grille", sg)

# ============================================================
# 20. MEMS microphone bracket + acoustic port grille (right-front deck).
#     local origin = base centre on chassis top; assembly (116, 33.5, 26):
#       base 17.8 x 14.6 x 3 with 2 x O3.4 at (-5.5, +-4.0) -> chassis
#       (110.5, 29.5/37.5); vertical card slot for a 10 x 12 x 1.6 mm MEMS
#       breakout (facing +X), inner slot 2.2 x 10.6, front wall 2.0 with
#       3 x O1.4 acoustic-port grille holes at z local 9.2 (global 35.2).
#       Side walls 2.0, rear wall 1.8 (lower, wires exit over it). Print as
#       modelled: base on bed, walls up, no supports.
# ============================================================
mic = box(17.8, 14.6, 3.0, -9.0, -7.3, 0.0)
for sy in (-1, 1):
    y0 = 5.3 if sy > 0 else -7.3
    mic = mic.fuse(box(6.0, 2.0, 12.5, 1.2, y0, 3.0))
mic = mic.fuse(box(2.0, 14.6, 12.5, 5.2, -7.3, 3.0))     # front acoustic wall x 5.2..7.2
mic = mic.fuse(box(1.8, 14.6, 7.0, 1.2, -7.3, 3.0))      # rear retainer wall z 3..10
for hx, hy in [(-5.5, -4.0), (-5.5, 4.0)]:
    mic = mic.cut(cyl(1.7, 6.0, hx, hy, -1.0))
for hy in (-3.0, 0.0, 3.0):                               # 3 x O1.4 acoustic grille
    mic = mic.cut(cyl(0.7, 4.0, 4.2, hy, 9.2, "X"))
add_part("mic_mount", mic)

# ============================================================
# save + summary
# ============================================================
doc.recompute()
doc.saveAs(FCSTD)
bad = [r[0] for r in report if not (r[1] and r[2])]
print("-" * 100)
print("FREECAD DONE  parts=%d  ok=%d  bad=%s" % (len(report), len(report) - len(bad), bad))
print("FCStd saved:", FCSTD)





