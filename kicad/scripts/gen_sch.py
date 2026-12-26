# -*- coding: utf-8 -*-
"""Generate toycar_carrier.kicad_sch (label-based connectivity, grouped layout)."""
import os, re, sys, uuid, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from project import PROJECT, COMPS, GROUPS, SYM, NO_CONNECT_NETS

KICAD_SYM = r"D:\KiCad\share\kicad\symbols"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), PROJECT + ".kicad_sch")

_uuid_ns = uuid.UUID("6b2bb0e1-5798-4a81-e3db-ff2000000001")
_cnt = [0]


def uid(tag=""):
    _cnt[0] += 1
    return str(uuid.uuid5(_uuid_ns, "%s-%d" % (tag, _cnt[0])))


def bracket_block(txt, start):
    d = 0
    j = start
    while True:
        c = txt[j]
        if c == "(":
            d += 1
        elif c == ")":
            d -= 1
            if d == 0:
                return txt[start:j + 1]
        j += 1


_symcache = {}


def _lib_block(lib, name):
    txt = open(os.path.join(KICAD_SYM, lib + ".kicad_sym"), encoding="utf-8").read()
    i = txt.find('\n\t(symbol "%s"' % name)
    assert i >= 0, "symbol not found %s:%s" % (lib, name)
    return txt, bracket_block(txt, txt.index("(", i))


def load_symbol(lib_id):
    if lib_id in _symcache:
        return _symcache[lib_id]
    if lib_id.startswith("custom:"):
        from custom_lib import CUSTOM
        blk = CUSTOM[lib_id]
        name = lib_id
        bare = lib_id.split(":")[-1]
        pins = []
        for m in re.finditer(r'\(pin\s+(\S+)\s+(\S+)\s+\(at\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)(.*?)\(name\s+"([^"]*)".*?\(number\s+"([^"]*)"', blk, re.S):
            pins.append(dict(etype=m.group(1), x=float(m.group(3)), y=float(m.group(4)),
                             ang=float(m.group(5)), name=m.group(7), num=m.group(8)))
        xs = [p["x"] for p in pins]
        ys = [p["y"] for p in pins]
        for m in re.finditer(r'\(rectangle\s+\(start\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\)', blk):
            xs += [float(m.group(1)), float(m.group(3))]
            ys += [float(m.group(2)), float(m.group(4))]
        res = dict(blk=blk, pins=pins, minx=min(xs), maxx=max(xs), miny=min(ys), maxy=max(ys))
        _symcache[lib_id] = res
        return res
    lib, name = lib_id.split(":")
    txt, blk = _lib_block(lib, name)
    # follow "(extends "BASE")" by merging the derived block into the base drawing
    ext = re.search(r'\(extends\s+"([^"]+)"\)', blk)
    if ext:
        _, base = _lib_block(lib, ext.group(1))
        blk = base.replace('(symbol "%s"' % ext.group(1), '(symbol "%s"' % name, 1)
        blk = blk.replace('"%s_' % ext.group(1), '"%s_' % name)
    # rename top-level symbol name to lib:name
    blk2 = blk.replace('(symbol "%s"' % name, '(symbol "%s"' % lib_id, 1)
    pins = []
    for m in re.finditer(r'\(pin\s+(\S+)\s+(\S+)\s+\(at\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)(.*?)\(name\s+"([^"]*)".*?\(number\s+"([^"]*)"', blk, re.S):
        pins.append(dict(etype=m.group(1), x=float(m.group(3)), y=float(m.group(4)),
                         ang=float(m.group(5)), name=m.group(7), num=m.group(8)))
    xs = [p["x"] for p in pins]
    ys = [p["y"] for p in pins]
    for m in re.finditer(r'\(rectangle\s+\(start\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\)', blk):
        xs += [float(m.group(1)), float(m.group(3))]
        ys += [float(m.group(2)), float(m.group(4))]
    for m in re.finditer(r'\(polyline\s+\(pts((?:\s*\(xy\s+[-\d.]+\s+[-\d.]+\))+)', blk):
        for xy in re.finditer(r'\(xy\s+([-\d.]+)\s+([-\d.]+)\)', m.group(1)):
            xs.append(float(xy.group(1)))
            ys.append(float(xy.group(2)))
    for m in re.finditer(r'\(circle\s+\(center\s+([-\d.]+)\s+([-\d.]+)\)\s+\(radius\s+([-\d.]+)\)', blk):
        cx, cy, r = float(m.group(1)), float(m.group(2)), float(m.group(3))
        xs += [cx - r, cx + r]
        ys += [cy - r, cy + r]
    for m in re.finditer(r'\(arc\s+\(start\s+([-\d.]+)\s+([-\d.]+)\)\s+\(mid\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\)', blk):
        xs += [float(m.group(1)), float(m.group(3)), float(m.group(5))]
        ys += [float(m.group(2)), float(m.group(4)), float(m.group(6))]
    if not xs:
        xs, ys = [-2.54, 2.54], [-2.54, 2.54]
    res = dict(blk=blk2, pins=pins, minx=min(xs), maxx=max(xs), miny=min(ys), maxy=max(ys))
    _symcache[lib_id] = res
    return res


def fmt(v):
    s = "%.4f" % v
    s = s.rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def main():
    comps = list(COMPS)
    # ---------------- layout (shelf packing, one or more rows per group) ----
    PAGE_W, PAGE_H = 1189.0, 841.0   # A0
    MX, MY = 18.0, 26.0
    MAXW = PAGE_W - 2 * MX

    placed = []
    cur_y = MY
    for gid, gtitle, show in GROUPS:
        gitems = [c for c in COMPS if c["grp"] == gid]
        if not gitems:
            continue
        row_h = 0.0
        cur_x = MX
        gminx = gminy = 1e9
        gmaxx = gmaxy = -1e9
        row_top = cur_y
        for c in gitems:
            if gid == "G9":
                w, h = 26.0, 16.0
            else:
                s = load_symbol(c["sym"])
                bw = s["maxx"] - s["minx"]
                bh = s["maxy"] - s["miny"]
                w = max(30.0, bw + 30.0)
                h = max(18.0, bh + 13.0)
            if cur_x + w > MX + MAXW and cur_x > MX + 0.1:
                cur_x = MX
                cur_y += row_h + 5.0
                row_h = 0.0
                row_top = cur_y
            placed.append(dict(c=c, cx=cur_x, cy=cur_y, w=w, h=h))
            gminx, gminy = min(gminx, cur_x), min(gminy, cur_y)
            gmaxx, gmaxy = max(gmaxx, cur_x + w), max(gmaxy, cur_y + h)
            cur_x += w + 2.0
            row_h = max(row_h, h)
        cur_y += row_h + 7.0
        placed_group = dict(gid=gid, title=gtitle, show=show, x0=gminx - 2, y0=gminy - 7.5,
                            x1=gmaxx + 2, y1=gmaxy + 2)

        # assign placement info for the items of this group
        for p in placed:
            if p["c"]["grp"] == gid and "grpbox" not in p:
                p["grpbox"] = placed_group
        if placed_group["y1"] > PAGE_H - 10:
            print("WARNING: page overflow y=%.1f" % placed_group["y1"])

    out = []
    out.append('(kicad_sch\n\t(version 20250610)\n\t(generator "eeschema")\n\t(generator_version "9.99")')
    root_uuid = str(uuid.uuid5(_uuid_ns, "root"))
    out.append('\t(uuid "%s")' % root_uuid)
    out.append('\t(paper "A0")')
    out.append('\t(title_block\n\t\t(title "ToyCar Carrier Board (BM1684X core + TB6612 + 12V buck-boost + audio)")'
               '\n\t\t(date "2026-12-26")\n\t\t(rev "2.0")\n\t\t(company "toycar")'
               '\n\t\t(comment 1 "110x80mm 2-layer 1.6mm 2oz; carrier for BM1684X compute board (bm1684x_compute)")'
               '\n\t\t(comment 2 "3S 9.9-12.6V -> F1 10A -> VBAT; 5V_AUX/5V_SERVO bucks; 12V/5A buck-boost -> J_CORE; audio ES8311+NS4150")\n\t)')

    # lib_symbols
    out.append('\t(lib_symbols')
    seen = set()
    for c in comps:
        if c["sym"] in seen:
            continue
        seen.add(c["sym"])
        out.append(load_symbol(c["sym"])["blk"])
    out.append('\t)')

    # graphical group boxes + titles
    for p in placed:
        if "grpbox" in p:
            gb = p.pop("grpbox")
            if gb["show"]:
                out.append('\t(rectangle (start %s %s) (end %s %s)\n\t\t(stroke (width 0.4) (type default))\n\t\t(fill (type none))\n\t\t(uuid "%s")\n\t)'
                           % (fmt(gb["x0"]), fmt(gb["y0"]), fmt(gb["x1"]), fmt(gb["y1"]), uid("gbox")))
                out.append('\t(text "%s" (exclude_from_sim no) (at %s %s 0)\n\t\t(effects (font (size 3 3) (thickness 0.6) bold) (justify left bottom))\n\t\t(uuid "%s")\n\t)'
                           % (esc(gb["title"]), fmt(gb["x0"] + 1), fmt(gb["y0"] + 5.0), uid("gtxt")))

    # symbols
    for p in placed:
        c = p["c"]
        s = load_symbol(c["sym"])
        if c["grp"] == "G9":
            # small power flag cell
            sx = p["cx"] + 8.0
            sy = p["cy"] + 8.0
        else:
            sx = p["cx"] + 12.0 - s["minx"]
            sy = p["cy"] + 8.0 + s["maxy"]
        sx = round(sx / 1.27) * 1.27
        sy = round(sy / 1.27) * 1.27
        c["_sch"] = (sx, sy)
        ref = c["ref"]
        on_board = "no" if c["grp"] == "G9" else "yes"
        in_bom = "no" if c["grp"] == "G9" else "yes"
        dnp = "yes" if c["dnp"] else "no"
        out.append('\t(symbol\n\t\t(lib_id "%s")\n\t\t(at %s %s 0)\n\t\t(unit 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom %s)\n\t\t(on_board %s)\n\t\t(dnp %s)\n\t\t(uuid "%s")'
                   % (c["sym"], fmt(sx), fmt(sy), in_bom, on_board, dnp, uid("sym" + ref)))
        refx, refy = p["cx"] + 2.0, p["cy"] + (2.0 if c["grp"] == "G9" else 1.5)
        valx, valy = p["cx"] + 2.0, p["cy"] + (p["h"] - (3.5 if c["grp"] == "G9" else 2.5))
        out.append('\t\t(property "Reference" "%s" (at %s %s 0)\n\t\t\t(effects (font (size 1.5 1.5) (thickness 0.25) bold) (justify left bottom))\n\t\t)' % (esc(ref), fmt(refx), fmt(refy)))
        out.append('\t\t(property "Value" "%s" (at %s %s 0)\n\t\t\t(effects (font (size 1.27 1.27)) (justify left top))\n\t\t)' % (esc(c["value"]), fmt(valx), fmt(valy)))
        out.append('\t\t(property "Footprint" "%s" (at %s %s 0)\n\t\t\t(hide yes)\n\t\t\t(effects (font (size 1.27 1.27)) (justify left))\n\t\t)' % (esc(c["fp"]), fmt(sx), fmt(sy)))
        out.append('\t\t(property "Datasheet" "" (at %s %s 0)\n\t\t\t(hide yes)\n\t\t\t(effects (font (size 1.27 1.27)) (justify left))\n\t\t)' % (fmt(sx), fmt(sy)))
        out.append('\t\t(property "Description" "%s" (at %s %s 0)\n\t\t\t(hide yes)\n\t\t\t(effects (font (size 1.27 1.27)) (justify left))\n\t\t)' % (esc(c.get("desc", "")), fmt(sx), fmt(sy)))
        seen_pin = set()
        for pin in s["pins"]:
            if pin["num"] in seen_pin:
                continue
            seen_pin.add(pin["num"])
            out.append('\t\t(pin "%s" (uuid "%s"))' % (pin["num"], uid("pin" + ref + pin["num"])))
        out.append('\t\t(instances\n\t\t\t(project "%s"\n\t\t\t\t(path "/%s"\n\t\t\t\t\t(reference "%s")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)' % (PROJECT, root_uuid, esc(ref)))
        out.append('\t)')

    # wires, labels, no-connects
    for p in placed:
        c = p["c"]
        s = load_symbol(c["sym"])
        sx, sy = c["_sch"]
        seen_pin = set()
        for pin in s["pins"]:
            key = (pin["x"], pin["y"])
            if key in seen_pin:
                continue
            seen_pin.add(key)
            px = sx + pin["x"]
            py = sy - pin["y"]
            # outward direction in schematic coords
            a = math.radians(pin["ang"])
            dx, dy = -math.cos(a), math.sin(a)
            net = c["nets"].get(pin["num"])
            if net is None or net in NO_CONNECT_NETS:
                out.append('\t(no_connect (at %s %s) (uuid "%s"))' % (fmt(px), fmt(py), uid("nc")))
                continue
            L = 2.54
            ex, ey = px + dx * L, py + dy * L
            out.append('\t(wire (pts (xy %s %s) (xy %s %s))\n\t\t(stroke (width 0) (type default))\n\t\t(uuid "%s")\n\t)'
                       % (fmt(px), fmt(py), fmt(ex), fmt(ey), uid("w")))
            if abs(dx) > 0.5:
                if dx > 0:
                    ang, just = 0, "left bottom"
                else:
                    ang, just = 180, "right bottom"
            else:
                if dy < 0:
                    ang, just = 90, "left bottom"
                else:
                    ang, just = 270, "left top"
            out.append('\t(label "%s"\n\t\t(at %s %s %d)\n\t\t(effects (font (size 1.27 1.27)) (justify %s))\n\t\t(uuid "%s")\n\t)'
                       % (esc(net), fmt(ex), fmt(ey), ang, just, uid("l")))

    out.append('\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)')
    out.append('\t(embedded_fonts no)')
    out.append(')')
    open(OUT, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("wrote", OUT, "symbols:", len(placed))


if __name__ == "__main__":
    main()
