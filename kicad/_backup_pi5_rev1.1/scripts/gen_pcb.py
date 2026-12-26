# -*- coding: utf-8 -*-
"""Generate toycar_carrier.kicad_pcb with pcbnew (placement + routing + zones)."""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from project import PROJECT, COMPS, HOLES, PAGE_CX, PAGE_CY
import placement

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, PROJECT + ".kicad_pcb")
FPDIR = r"D:\KiCad\share\kicad\footprints"

F_Cu, B_Cu = pcbnew.F_Cu, pcbnew.B_Cu
F_SilkS, B_SilkS = pcbnew.F_SilkS, pcbnew.B_SilkS
F_Mask, B_Mask = pcbnew.F_Mask, pcbnew.B_Mask
Edge_Cuts = pcbnew.Edge_Cuts
Dwgs = pcbnew.Dwgs_User


def kx(x):
    return PAGE_CX + x


def ky(y):
    return PAGE_CY - y


def V(x_l, y_l):
    return pcbnew.VECTOR2I(pcbnew.FromMM(kx(x_l)), pcbnew.FromMM(ky(y_l)))


def MM(v):
    return pcbnew.FromMM(v)


class Builder:
    def __init__(self):
        self.board = pcbnew.CreateEmptyBoard()
        self.board.SetCopperLayerCount(2)
        bds = self.board.GetDesignSettings()
        try:
            bds.SetBoardThickness(MM(1.6))
        except Exception:
            pass
        bds.m_TrackMinWidth = MM(0.2)
        bds.m_MinClearance = MM(0.2)
        bds.m_ViasMinSize = MM(0.6)
        bds.m_ViasMinDrill = MM(0.3)
        bds.m_MinThroughDrill = MM(0.3)
        bds.m_CopperEdgeClearance = MM(0.3)
        bds.m_HoleClearance = MM(0.25)
        bds.m_HoleToHoleMin = MM(0.25)
        bds.m_SilkClearance = MM(0.0)
        bds.m_MinSilkTextHeight = MM(0.8)
        bds.m_MinSilkTextThickness = MM(0.12)
        self.nets = {}
        self.fps = {}

    def net(self, name):
        if name in self.nets:
            return self.nets[name]
        ni = pcbnew.NETINFO_ITEM(self.board, name)
        self.board.Add(ni)
        self.nets[name] = ni
        return ni

    def add_fp(self, ref, value, fp_full, x, y, rot, nets=None, dnp=False):
        nick, name = fp_full.split(":")
        fp = pcbnew.FootprintLoad(os.path.join(FPDIR, nick + ".pretty"), name)
        assert fp is not None, fp_full
        fp.SetFPID(pcbnew.LIB_ID(nick, name))
        fp.SetReference(ref)
        fp.SetValue(value)
        if dnp:
            fp.SetDNP(True)
        self.board.Add(fp)
        fp.SetPosition(V(x, y))
        fp.SetOrientationDegrees(rot)
        if nets:
            for pad in fp.Pads():
                num = pad.GetNumber()
                # footprint-embedded thermal vias use 0.2 mm drill -> bump to 0.3 mm (JLC standard)
                if pad.GetDrillSize().x > 0 and pad.GetDrillSize().x < MM(0.3):
                    pad.SetDrillSize(pcbnew.VECTOR2I(MM(0.3), MM(0.3)))
                netname = nets.get(num)
                if netname is None and num == "MP":
                    netname = "GND"
                if netname is None and num == "":
                    # thermal via pads without number inside EP: use pad 9 net if any
                    netname = nets.get("9")
                if netname and netname != "NC":
                    pad.SetNet(self.net(netname))
        self.fps[ref] = fp
        return fp

    def padpos(self, ref, num):
        fp = self.fps[ref]
        for pad in fp.Pads():
            if pad.GetNumber() == str(num):
                p = pad.GetPosition()
                return (p.x / 1e6 - PAGE_CX, PAGE_CY - p.y / 1e6)
        raise KeyError("%s.%s" % (ref, num))

    def courtyard_bbox(self, fp):
        try:
            cy = fp.GetCourtyard(pcbnew.F_CrtYd)
            bb = cy.BBox()
            if bb.GetWidth() > 0 and bb.GetHeight() > 0:
                return bb
        except Exception:
            pass
        return fp.GetBoundingBox(False)


def setup_reference_texts(b, refs_skip=()):
    for ref, fp in b.fps.items():
        try:
            fp.Value().SetVisible(False)
        except Exception:
            pass
        if ref[0] == "H" and ref[1:].isdigit():
            fp.Reference().SetVisible(False)
            continue
        r = fp.Reference()
        bb = b.courtyard_bbox(fp)
        cx = (bb.GetLeft() + bb.GetRight()) / 2.0
        top = bb.GetTop()
        r.SetPosition(pcbnew.VECTOR2I(int(cx), int(top) - int(MM(0.35))))
        r.SetLayer(F_SilkS)
        r.SetTextSize(pcbnew.VECTOR2I(MM(0.85), MM(0.85)))
        r.SetTextThickness(MM(0.14))
        r.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        r.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_BOTTOM)
        r.SetKeepUpright(True)
        r.SetVisible(True)


def add_text(b, txt, x, y, size=1.0, thick=0.15, layer=F_SilkS, angle=0.0, justify="c"):
    t = pcbnew.PCB_TEXT(b.board)
    t.SetText(txt)
    t.SetLayer(layer)
    t.SetPosition(V(x, y))
    t.SetTextAngleDegrees(angle)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(thick))
    if justify == "c":
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    elif justify == "l":
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    else:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    b.board.Add(t)
    return t


def add_line(b, p1, p2, layer=F_SilkS, width=0.15):
    s = pcbnew.PCB_SHAPE(b.board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(*p1))
    s.SetEnd(V(*p2))
    s.SetLayer(layer)
    s.SetWidth(MM(width))
    b.board.Add(s)
    return s


def add_rect(b, x0, y0, x1, y1, layer=F_SilkS, width=0.15):
    for a, c in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        add_line(b, a, c, layer, width)


def build_outline(b):
    x0, x1, y0, y1 = -55.0, 55.0, -40.0, 40.0
    r = 3.0
    # straight edges (with rounded corners r=3)
    add_line(b, (-55 + r, y1), (55 - r, y1), Edge_Cuts, 0.1)
    add_line(b, (-55 + r, y0), (55 - r, y0), Edge_Cuts, 0.1)
    add_line(b, (x1, -40 + r), (x1, 40 - r), Edge_Cuts, 0.1)
    add_line(b, (x0, -40 + r), (x0, 40 - r), Edge_Cuts, 0.1)
    # arcs as polylines
    for cx, cy, a0 in [(x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)]:
        pts = []
        for i in range(9):
            a = math.radians(a0 + i * 90.0 / 8)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        for i in range(8):
            add_line(b, pts[i], pts[i + 1], Edge_Cuts, 0.1)


def add_zone(b, layer, netname, outline, clearance=0.3, min_thick=0.25, thermal=True, priority=0):
    z = pcbnew.ZONE(b.board)
    z.SetLayer(layer)
    z.SetNet(b.net(netname))
    z.SetLocalClearance(MM(clearance))
    z.SetMinThickness(MM(min_thick))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetThermalReliefGap(MM(0.25))
    z.SetThermalReliefSpokeWidth(MM(0.3))
    z.SetAssignedPriority(priority)
    try:
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    except Exception:
        pass
    z.SetIsFilled(False)
    pts = [V(x, y) for x, y in outline]
    try:
        z.AddPolygon(pts)
    except Exception:
        poly = z.Outline()
        poly.NewOutline()
        for x, y in outline:
            poly.Append(MM(kx(x)), MM(ky(y)))
    b.board.Add(z)
    return z



def main():
    b = Builder()
    # ---- components
    for c in COMPS:
        if c["grp"] == "G9" or not c["fp"]:
            continue
        x, y, rot = placement.POS.get(c["ref"], c["pcb"])
        c["_xy"] = (x, y, rot)
        b.add_fp(c["ref"], c["value"], c["fp"], x, y, rot, c["nets"], c["dnp"])
    for ref, x, y, fp, val, note in HOLES:
        fpobj = b.add_fp(ref, val, fp, x, y, 0, None, False)
        for pad in fpobj.Pads():
            pass
        fpobj.Reference().SetVisible(False)
        fpobj.Value().SetVisible(False)
    build_outline(b)
    setup_reference_texts(b)

    # ---- silkscreen labels / polarity (functional markings)
    add_text(b, "+", -49.5, -12.2, 1.5, 0.3)
    add_text(b, "2S 7.4V", -53.4, -20.5, 0.9, 0.15, angle=90)
    add_text(b, "PWR SW", -47.2, 4.7, 0.85, 0.14)
    add_text(b, "F1 7.5A", -41.6, -7.0, 0.85, 0.14)
    add_text(b, "MOTOR AO1/AO2", -42.3, -28.7, 0.8, 0.13)
    add_text(b, "E-STOP", -33.4, -28.7, 0.8, 0.13)
    add_text(b, "I2C 3V3/G/SDA/SCL", -16.0, -30.4, 0.8, 0.13)
    add_text(b, "UART 5V/G/TX/RX", -4.5, -30.4, 0.8, 0.13)
    add_text(b, "EXP1 3V3/G/SDA/SCL", 7.0, -30.4, 0.8, 0.13)
    add_text(b, "EXP2 5V/G/GP17/GP27", 18.5, -30.4, 0.8, 0.13)
    add_text(b, "SVO1 G/5V/G18", 29.2, -32.3, 0.8, 0.13)
    add_text(b, "SVO2 G/5V/G19", 38.2, -32.3, 0.8, 0.13)
    add_text(b, "+", -42.0, 37.2, 1.3, 0.25)
    add_text(b, "VBAT", -40.2, 30.4, 0.85, 0.14)
    add_text(b, "+", -15.5, 37.2, 1.3, 0.25)
    add_text(b, "5V_PI", -13.7, 30.4, 0.85, 0.14)
    add_text(b, "+", -5.0, 37.2, 1.3, 0.25)
    add_text(b, "5V_SERVO", -3.2, 30.4, 0.85, 0.14)
    # test point names
    for nm, tx in [("VBAT", 4.0), ("VM", 6.8), ("SDA", 9.6), ("SCL", 12.4), ("TX", 15.2),
                   ("RX", 18.0), ("PWMA", 20.8), ("GND", 23.6)]:
        add_text(b, nm, tx, 33.9, 0.8, 0.13)
    for nm, tx in [("5VS", 36.5), ("5V", 39.5), ("3V3", 42.5)]:
        add_text(b, nm, tx, -29.5, 0.8, 0.13)
    add_text(b, "1", -36.3, 26.6, 0.95, 0.16)
    add_text(b, "1", -1.9, -32.4, 0.8, 0.13)
    add_text(b, "-2.0", -14.9, -32.4, 0.8, 0.13)
    add_text(b, "1", 3.0, -32.4, 0.8, 0.13)
    add_text(b, "1", 14.5, -32.4, 0.8, 0.13)
    add_text(b, "1", 24.4, -33.6, 0.8, 0.13)
    add_text(b, "1", 33.4, -33.6, 0.8, 0.13)
    # ---- documentation layer (assembly references)
    add_text(b, "CSI0 PASS-THROUGH (DNP) 22P 0.5mm", 52.6, 12.5, 0.8, 0.14, angle=90, layer=Dwgs)
    add_text(b, "CSI1 (DNP) 22P 0.5mm", 52.6, -4.0, 0.8, 0.14, angle=90, layer=Dwgs)
    add_text(b, "CSI1->CAM (DNP)", 35.0, 38.8, 0.8, 0.14, layer=Dwgs)
    # Pi 5 outline reference (Dwgs.User)
    add_rect(b, -42.5, -28.0, 42.5, 28.0, Dwgs, 0.2)
    add_text(b, "Pi 5 (85x56) ABOVE - keep-out for tall parts (H>6mm)", 0.0, -1.5, 1.6, 0.25, layer=Dwgs)
    add_text(b, "ToyCar Carrier v1.1  110x80mm  2L 1.6mm 2oz  (2026-12)", -54.0, 39.3, 0.9, 0.15, justify="l", layer=Dwgs)

    # ---- routing
    try:
        import routes

        routes.apply(b)
    except ImportError:
        print("no routes.py yet")

    # ---- wide power trunk pours (F.Cu zones, priority resolves overlaps)
    PZ = [
        # net, priority, outline (logical mm)
        # input chain order: J_BAT -> F1 -> J_PWR_SW -> Q1/Q2 reverse PMOS -> VBAT (+TVS1)
        # VIN_F: switch pin2 -> Q1/Q2 source pins
        ("VIN_F", 2, [(-47.85, -2.0), (-42.95, -2.0), (-42.95, 2.8), (-44.8, 2.8), (-44.8, 5.9), (-47.9, 5.9), (-47.9, 17.2), (-52.1, 17.2), (-52.1, 5.5), (-48.45, 5.5), (-48.45, 2.5), (-47.85, 2.5)]),
        # VIN_SW: F1 pin2 -> switch pin1
        ("VIN_SW", 3, [(-47.35, -9.9), (-44.75, -9.9), (-44.75, -2.0), (-48.2, -2.0), (-48.2, 2.8), (-53.1, 2.8), (-53.1, -2.2), (-50.0, -2.2), (-50.0, -4.6), (-47.35, -4.6)]),
        # BAT_P: J_BAT pin1 -> F1 pin1
        ("BAT_P", 2, [(-54.3, -18.1), (-46.3, -18.1), (-46.3, -11.7), (-51.85, -11.7), (-51.85, -4.1), (-54.3, -4.1)]),
        # VBAT left input zone (Q1/Q2 drains, TVS1, C_BAT1, U1 input, D_Z1)
        ("VBAT", 4, [(-46.5, 4.5), (-35.7, 4.5), (-35.7, 27.5), (-28.7, 27.5), (-28.7, 36.6), (-48.5, 36.6), (-48.5, 20.5), (-46.5, 20.5)]),
        # VBAT right (U2 input) local zone around U2.2/C_IN2/C_IN2B/R_EN2A; linked to the main net
        # by the B.Cu VBAT bus (via3 -9.0,20.4) and TP_VBAT (via4 4.0,34.4)
        ("VBAT", 4, [(-12.0, 12.0), (6.5, 12.0), (6.5, 22.0), (-12.0, 22.0)]),
        ("5V_PI", 3, [(-35.6, 21.0), (-35.6, 24.8), (-28.5, 24.8), (-28.5, 36.6), (-14.0, 36.6), (-14.0, 24.8), (-5.5, 24.8), (-5.5, 4.0), (-18.3, 4.0), (-18.3, 21.0)]),
    ]
    for zn, pri, pts in PZ:
        add_zone(b, F_Cu, zn, pts, clearance=0.25, min_thick=0.25, priority=pri)
    # ---- zones (GND pour both layers)
    add_zone(b, B_Cu, "GND", [(-54.6, -39.6), (54.6, -39.6), (54.6, 39.6), (-54.6, 39.6)], clearance=0.3, min_thick=0.25)
    add_zone(b, F_Cu, "GND", [(-54.6, -39.6), (54.6, -39.6), (54.6, 39.6), (-54.6, 39.6)], clearance=0.35, min_thick=0.25)

    b.board.BuildListOfNets()
    filler = pcbnew.ZONE_FILLER(b.board)
    filler.Fill(b.board.Zones())

    pcbnew.SaveBoard(OUT, b.board)
    # reload + refill so the saved file carries real filled polygons
    b2 = pcbnew.LoadBoard(OUT)
    b2.BuildListOfNets()
    pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
    pcbnew.SaveBoard(OUT, b2)
    print("wrote", OUT, "footprints:", len(b.fps))

    # dump pad coordinates for routing reference
    dump = {}
    for ref, fp in b.fps.items():
        for pad in fp.Pads():
            p = pad.GetPosition()
            dump.setdefault(ref, {}).setdefault(pad.GetNumber(), []).append(
                (round(p.x / 1e6 - PAGE_CX, 3), round(PAGE_CY - p.y / 1e6, 3)))
    json.dump(dump, open(os.path.join(HERE, "scripts", "pads.json"), "w"), indent=0)


if __name__ == "__main__":
    main()
