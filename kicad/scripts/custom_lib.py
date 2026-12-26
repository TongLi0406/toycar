# -*- coding: utf-8 -*-
"""Script-generated KiCad symbols for parts missing from the stock libraries.

All symbols are simple rectangular boxes: left column = pins 1..n, right column
= remaining pins.  Pin names/numbers follow the public datasheets where known
(ES8311 QFN-20, NS4150 SOP-8).  AO4406A is a generic SO-8 N-MOS (S=1,2,3 G=4 D=5..8).
"""


def _fmt(v):
    s = "%.3f" % v
    s = s.rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def box_symbol(lib_id, ref_prefix, value, desc, left, right, width=25.4):
    """left/right: list of (number, name).  Builds a KiCad 9/10 symbol block."""
    n = max(len(left), len(right))
    pitch = 2.54
    top = (n - 1) * pitch / 2.0
    h = top + 2.54
    hw = width / 2.0
    out = []
    out.append('\t(symbol "%s"' % lib_id)
    out.append('\t\t(pin_names (offset 0.508))')
    out.append('\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)')
    out.append('\t\t(duplicate_pin_numbers_are_jumpers no)')
    props = [
        ("Reference", ref_prefix, 0, h + 1.27, False),
        ("Value", value, 0, h + 0.0, False),
        ("Footprint", "", 0, 0, True),
        ("Datasheet", "", 0, 0, True),
        ("Description", desc, 0, 0, True),
    ]
    for name, val, px, py, hide in props:
        hidden = "\n\t\t\t(hide yes)" if hide else ""
        out.append('\t\t(property "%s" "%s"\n\t\t\t(at %s %s 0)\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)%s\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)'
                   % (name, val.replace('"', "'"), _fmt(px), _fmt(py), hidden))
    bare = lib_id.split(":")[-1]
    out.append('\t\t(symbol "%s_0_1"' % bare)
    out.append('\t\t\t(rectangle\n\t\t\t\t(start %s %s)\n\t\t\t\t(end %s %s)\n\t\t\t\t(stroke\n\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n\t\t\t\t(fill\n\t\t\t\t\t(type background)\n\t\t\t\t)\n\t\t\t)'
               % (_fmt(-hw), _fmt(-h), _fmt(hw), _fmt(h), ))
    out.append('\t\t)')
    out.append('\t\t(symbol "%s_1_1"' % bare)

    def pin(num, name, x, y, ang):
        return ('\t\t\t(pin passive line\n\t\t\t\t(at %s %s %s)\n\t\t\t\t(length 2.54)\n'
                '\t\t\t\t(name "%s"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.0 1.0)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n'
                '\t\t\t\t(number "%s"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.0 1.0)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t)'
                % (_fmt(x), _fmt(y), ang, name, num))

    for i, (num, name) in enumerate(left):
        y = top - i * pitch
        out.append(pin(num, name, -(hw + 2.54), y, 0))
    for i, (num, name) in enumerate(right):
        y = top - i * pitch
        out.append(pin(num, name, (hw + 2.54), y, 180))
    out.append('\t\t)')
    out.append('\t\t(embedded_fonts no)')
    out.append('\t)')
    return "\n".join(out)


PKG_ES8311 = "\n".join([
    box_symbol(
        "custom:ES8311", "U", "ES8311",
        "Low power mono audio CODEC, QFN-20 3x3mm + EP; pinout per ES8311 datasheet v1.0",
        [("1", "CCLK"), ("2", "MCLK"), ("3", "PVDD"), ("4", "DVDD"), ("5", "DGND"),
         ("6", "SCLK"), ("7", "ASDOUT"), ("8", "LRCK"), ("9", "DSDIN"), ("10", "AGND")],
        [("11", "AVDD"), ("12", "OUTP"), ("13", "OUTN"), ("14", "DACVREF"), ("15", "ADCVREF"),
         ("16", "VMID"), ("17", "MIC1N"), ("18", "MIC1P"), ("19", "CDATA"), ("20", "CE"), ("21", "EP")],
        width=35.56),
])
PKG_NS4150 = "\n".join([
    box_symbol(
        "custom:NS4150", "U", "NS4150",
        "3W mono Class-D audio amplifier, SOP-8; pinout per NS4150 datasheet V1.0",
        [("1", "CTRL"), ("2", "Bypass"), ("3", "INP"), ("4", "INN")],
        [("5", "VoN"), ("6", "VCC"), ("7", "GND"), ("8", "VoP")],
        width=20.32),
])
PKG_AO4406A = "\n".join([
    box_symbol(
        "custom:AO4406A", "Q", "AO4406A",
        "N-channel MOSFET 30V SO-8 (S=1,2,3 G=4 D=5,6,7,8); generic SO-8 N-MOS pinout",
        [("1", "S"), ("2", "S"), ("3", "S"), ("4", "G")],
        [("5", "D"), ("6", "D"), ("7", "D"), ("8", "D")],
        width=17.78),
])

CUSTOM = {
    "custom:ES8311": PKG_ES8311,
    "custom:NS4150": PKG_NS4150,
    "custom:AO4406A": PKG_AO4406A,
}
