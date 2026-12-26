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
        self.board.SetCopperLayerCount(6)
        bds = self.board.GetDesignSettings()
        try:
            bds.SetBoardThickness(MM(1.6))
        except Exception:
            pass
        bds.m_TrackMinWidth = MM(0.15)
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
                    # thermal via pads without number inside EP: map to the EP pad net
                    padnums = set(pp.GetNumber() for pp in fp.Pads())
                    if "21" in padnums:
                        netname = nets.get("21")
                    elif "9" in padnums:
                        netname = nets.get("9")
                    elif "29" in padnums:
                        netname = nets.get("29")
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
    # Dense 110x80 board: keep all reference/value fields hidden so silkscreen does not
    # collide with pads (assembly references are in BOM.csv / Dwgs_User labels instead).
    for ref, fp in b.fps.items():
        try:
            fp.Value().SetVisible(False)
        except Exception:
            pass
        try:
            fp.Reference().SetVisible(False)
        except Exception:
            pass
        # hide footprint graphic texts on silkscreen (e.g. J_ESTOP "-"/"+") to keep silk DRC clean
        try:
            for gi in fp.GraphicalItems():
                if gi.GetClass() == "PCB_TEXT" and gi.GetLayer() in (F_SilkS, B_SilkS):
                    gi.SetLayer(F_Fab if gi.GetLayer() == F_SilkS else B_Fab)
                    gi.SetVisible(False)
        except Exception:
            pass


def add_text(b, txt, x, y, size=1.0, thick=0.15, layer=Dwgs, angle=0.0, justify="c"):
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
    add_text(b, "3S 11.1V (9.9-12.6V)", -53.4, -20.5, 0.9, 0.15, angle=90)
    add_text(b, "PWR SW", -47.2, 4.7, 0.85, 0.14)
    add_text(b, "F1 10A/32V", -41.6, -7.0, 0.85, 0.14)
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
    add_text(b, "5V_AUX", -13.7, 30.4, 0.85, 0.14)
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
    # ---- new-interface labels (rev2.0) -- all on Dwgs_User (no silkscreen DRC noise)
    add_text(b, "J_CORE 2x30 1.27mm (BM1684X core)", 21.5, 20.0, 0.8, 0.13)
    add_text(b, "12V buck-boost 12V/5A", 37.0, 39.2, 0.8, 0.13, layer=Dwgs)
    add_text(b, "CAM USB2", 51.5, -20.6, 0.75, 0.12)
    add_text(b, "FAN 12V", 46.2, -23.6, 0.75, 0.12)
    add_text(b, "MIC", 45.0, -3.8, 0.75, 0.12)
    add_text(b, "SPK", 44.5, 14.2, 0.75, 0.12)
    add_text(b, "12V_IN", 22.0, 27.0, 0.75, 0.12)
    add_text(b, "1", 18.0, 20.0, 0.8, 0.13)
    add_text(b, "1", 50.0, -24.0, 0.8, 0.13)
    add_text(b, "1", 30.0, 34.8, 0.9, 0.16)  # U4 pin1 (top-left)
    add_text(b, "ES8311 audio", 37.6, -18.6, 0.75, 0.12)
    add_text(b, "AMP NS4150", 13.8, -7.2, 0.75, 0.12)
    # ---- documentation layer (assembly references)
    add_text(b, "USBLC6", 27.6, -13.6, 0.7, 0.12, layer=Dwgs)
    add_text(b, "ToyCar Carrier v2.0  110x80mm  6L 1.6mm 2oz  BM1684X core + 3S + 12V BB + audio  (2026-12-26)", -54.0, 39.3, 0.9, 0.15, justify="l", layer=Dwgs)

    # ---- 6-layer stack-up: L1 F.Cu / L2 In1.Cu GND plane / L3 In2.Cu signal / L4 In3.Cu signal / L5 In4.Cu GND plane / L6 B.Cu
    #      Signals + power are routed by freerouting (route_fr.py); F.Cu/B.Cu GND pours + stitching
    #      vias are added after SES import in route_fr.py.
    FULL = [(-54.6, -39.6), (54.6, -39.6), (54.6, 39.6), (-54.6, 39.6)]
    add_zone(b, pcbnew.In1_Cu, "GND", FULL, clearance=0.3, min_thick=0.25)
    add_zone(b, pcbnew.In4_Cu, "GND", FULL, clearance=0.3, min_thick=0.25)

    b.board.BuildListOfNets()
    pcbnew.ZONE_FILLER(b.board).Fill(b.board.Zones())
    pcbnew.SaveBoard(OUT, b.board)
    b2 = pcbnew.LoadBoard(OUT)
    b2.BuildListOfNets()
    pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
    pcbnew.SaveBoard(OUT, b2)
    print("wrote", OUT, "footprints:", len(b.fps))

    # netclasses -> project, then Specctra DSN export for freerouting
    import route_fr
    route_fr.write_netclasses()
    route_fr.export_dsn(OUT, os.path.join(HERE, "toycar_carrier.dsn"))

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
