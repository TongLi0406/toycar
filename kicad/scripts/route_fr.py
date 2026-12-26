# -*- coding: utf-8 -*-
"""6-layer routing helpers: netclasses, Specctra DSN export, freerouting 1.9, SES import, GND pours/stitching."""
import os, sys, json, subprocess, time, shutil
import pcbnew

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRO = os.path.join(HERE, "toycar_carrier.kicad_pro")
PCB = os.path.join(HERE, "toycar_carrier.kicad_pcb")
DSN = os.path.join(HERE, "toycar_carrier.dsn")
SES = os.path.join(HERE, "toycar_carrier.ses")
JAR = os.path.join(os.path.dirname(HERE), "tools", "freerouting-1.9.0.jar")
F_Cu, B_Cu = pcbnew.F_Cu, pcbnew.B_Cu
In1_Cu, In4_Cu = pcbnew.In1_Cu, pcbnew.In4_Cu
PAGE_CX, PAGE_CY = 150.0, 100.0

NETCLASSES = {
    # name: {track_width, clearance, nets}
    "PWR1A": {"w": 1.0, "c": 0.2, "nets": ["BAT_P", "VIN_F", "VIN_SW", "12V_IN"]},
    "PWR06": {"w": 0.6, "c": 0.2, "nets": ["5V_AUX", "5V_SERVO", "SW1", "SW2"]},
    "PWR04": {"w": 0.4, "c": 0.2, "nets": ["VBAT", "BB_12V", "BB_SW1", "BB_SW2", "BB_CS", "VM",
                                            "MOT_A", "MOT_B", "QG", "BB_VCC", "BB_BIAS",
                                            "BB_VOSNS", "BB_ISNSP", "BB_ISNSN"]},
}


def write_netclasses():
    p = json.load(open(PRO, encoding="utf-8"))
    ns = p.setdefault("net_settings", {})
    classes = ns.setdefault("classes", [])
    base = next((c for c in classes if c.get("name") == "Default"), None)
    if base is None:
        base = {"name": "Default", "clearance": 0.2, "track_width": 0.15, "via_diameter": 0.6,
                "via_drill": 0.3, "bus_width": 12, "wire_width": 6, "line_style": 0,
                "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                "microvia_diameter": 0.3, "microvia_drill": 0.1, "priority": 2147483647,
                "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
                "tuning_profile": ""}
        classes.append(base)
    # Default signals 0.15 mm so 0.4 mm-pitch U5 QFN-20 (pad 0.20, gap 0.20) can escape with 0.2 mm clearance
    base["track_width"] = 0.15
    base["clearance"] = 0.2
    base["via_diameter"] = 0.6
    base["via_drill"] = 0.3
    keep = [c for c in classes if c.get("name") not in NETCLASSES]
    rules = []
    for i, (name, cfg) in enumerate(NETCLASSES.items()):
        c = dict(base)
        c.update({"name": name, "track_width": cfg["w"], "clearance": cfg["c"],
                  "priority": i, "pcb_color": "rgba(0, 0, 0, 0.000)",
                  "schematic_color": "rgba(0, 0, 0, 0.000)"})
        keep.append(c)
        rules.append((name, cfg["nets"]))
    ns["classes"] = keep
    ns["netclass_assignments"] = {}
    # patterns: KiCad matches hierarchical net paths; root-sheet nets are "/NAME"
    pats = []
    for name, nets in rules:
        for n in nets:
            pats.append({"netclass": name, "pattern": "/*" + n})
    ns["netclass_patterns"] = pats
    # ignore footprint-library version mismatch warning (U1 footprint enlarged thermal vias)
    ds = p.setdefault("board", {}).setdefault("design_settings", {})
    sev = ds.setdefault("rule_severities", {})
    sev["lib_footprint_mismatch"] = "ignore"
    sev["lib_footprint_issues"] = "ignore"
    with open(PRO, "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    print("netclasses written:", [c["name"] + ":" + str(c["track_width"]) for c in keep])


def export_dsn(pcb_path=PCB, dsn_path=DSN):
    b = pcbnew.LoadBoard(pcb_path)
    ok = pcbnew.ExportSpecctraDSN(b, dsn_path)
    assert ok, "DSN export failed"
    # Make the two inner GND plane layers non-routable ("power" type in Specctra).
    txt = open(dsn_path, encoding="utf-8", errors="ignore").read()
    for lname in ("In1.Cu", "In4.Cu"):
        old1 = "(layer %s\n      (type signal)" % lname
        old2 = "(layer %s\r\n      (type signal)" % lname
        new1 = "(layer %s\n      (type power)" % lname
        new2 = "(layer %s\r\n      (type power)" % lname
        if old1 in txt:
            txt = txt.replace(old1, new1)
        elif old2 in txt:
            txt = txt.replace(old2, new2)
        else:
            # generic whitespace-tolerant replacement
            import re
            txt = re.sub(r"(\(layer\s+%s\s+\(type\s+)signal\)" % lname.replace(".", r"\."), r"\1power)", txt)
    open(dsn_path, "w", encoding="utf-8").write(txt)
    print("DSN exported:", dsn_path)
    # show class widths for sanity
    for line in txt.splitlines():
        if "(class " in line:
            print(" ", line.strip()[:120])


def run_freerouting(passes=20, jar=JAR, dsn=DSN, ses=SES, mt=1):
    if os.path.exists(ses):
        os.remove(ses)
    cmd = ["java", "-jar", jar, "-de", dsn, "-do", ses, "-mp", str(passes), "-mt", str(mt), "-l", "en"]
    print("running:", " ".join(cmd), flush=True)
    t0 = time.time()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace")
    for line in p.stdout:
        if any(k in line for k in ("Auto-routing", "optimization", "Saving", "ERROR", "Pass", "unrouted")):
            print(line.rstrip(), flush=True)
    rc = p.wait()
    print("freerouting exit", rc, "elapsed %.0fs" % (time.time() - t0), flush=True)
    assert os.path.exists(ses), "SES not produced"


def add_gnd_zones_and_stitch(pcb_path=PCB):
    b = pcbnew.LoadBoard(pcb_path)
    b.BuildListOfNets()
    gnd = b.FindNet("GND")
    # outer GND pours (solid) -> connect SMD GND pads to inner planes via stitching vias/THT pads
    for layer, clr in ((F_Cu, 0.35), (B_Cu, 0.3)):
        z = pcbnew.ZONE(b)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetLocalClearance(pcbnew.FromMM(clr))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetThermalReliefGap(pcbnew.FromMM(0.25))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.3))
        z.SetAssignedPriority(0)
        try:
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        except Exception:
            pass
        z.SetIsFilled(False)
        pts = [pcbnew.VECTOR2I(pcbnew.FromMM(PAGE_CX + x), pcbnew.FromMM(PAGE_CY - y))
               for x, y in [(-54.6, -39.6), (54.6, -39.6), (54.6, 39.6), (-54.6, 39.6)]]
        try:
            z.AddPolygon(pts)
        except Exception:
            poly = z.Outline()
            poly.NewOutline()
            for p in pts:
                poly.Append(p)
        b.Add(z)
    # obstacle boxes from pads / tracks / existing vias / holes
    obs = []
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            obs.append((bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition(); r = t.GetWidth(F_Cu) / 2.0
            obs.append((p.x - r, p.y - r, p.x + r, p.y + r))
        else:
            s, e = t.GetStart(), t.GetEnd(); w = t.GetWidth() / 2.0
            obs.append((min(s.x, e.x) - w, min(s.y, e.y) - w, max(s.x, e.x) + w, max(s.y, e.y) + w))
    from pcbnew import FromMM
    margin = FromMM(0.30 + 0.20 + 0.05)   # via radius + clearance + grid margin
    placed = []
    # 6.5 mm offset grid, keep only points well inside board and away from any copper
    yy = -35.5
    while yy <= 35.5:
        xx = -50.5
        while xx <= 50.5:
            px, py = FromMM(PAGE_CX + xx), FromMM(PAGE_CY - yy)
            ok = True
            for (l, t, r, bo) in obs:
                if l - margin <= px <= r + margin and t - margin <= py <= bo + margin:
                    ok = False
                    break
            if ok and len(placed) < 48:
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(pcbnew.VECTOR2I(px, py))
                v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3))
                v.SetLayerPair(F_Cu, B_Cu)
                v.SetNet(gnd)
                b.Add(v)
                placed.append((round(xx, 1), round(yy, 1)))
            xx += 6.5
        yy += 6.5
    print("stitching vias added:", len(placed), placed[:8], "...")
    b.BuildListOfNets()
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(pcb_path, b)
    b2 = pcbnew.LoadBoard(pcb_path)
    b2.BuildListOfNets()
    pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
    pcbnew.SaveBoard(pcb_path, b2)


def import_ses(pcb_path=PCB, ses_path=SES):
    b = pcbnew.LoadBoard(pcb_path)
    ok = pcbnew.ImportSpecctraSES(b, ses_path)
    assert ok, "SES import failed"
    pcbnew.SaveBoard(pcb_path, b)
    print("SES imported into", pcb_path)


def rebuild_gnd_vias(pcb_path=PCB):
    """Safe island-stitch pass (no deletion): add a GND via to every F.Cu GND pour island
    lacking a GND via/PTH, using 0.6/0.3 then 0.4/0.2 fallbacks. Refills zones at the end."""
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import route_manual as rm
    b = pcbnew.LoadBoard(pcb_path)
    b.BuildListOfNets()
    rm.stitch_gnd_islands(b, 0.55, 0.10, 0.6, 0.3)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    rm.stitch_gnd_islands(b, 0.45, 0.22, 0.4, 0.2)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    rm.stitch_gnd_islands(b, 0.41, 0.03, 0.4, 0.2)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(pcb_path, b)
    b2 = pcbnew.LoadBoard(pcb_path)
    b2.BuildListOfNets()
    pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
    pcbnew.SaveBoard(pcb_path, b2)
    print("GND island stitching done")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "net":
        write_netclasses()
    elif cmd == "dsn":
        write_netclasses()
        export_dsn()
    elif cmd == "route":
        run_freerouting(int(sys.argv[2]) if len(sys.argv) > 2 else 20)
    elif cmd == "finish":
        if os.environ.get("SKIP_SES") != "1":
            import_ses()
        add_gnd_zones_and_stitch()
        rebuild_gnd_vias()
    elif cmd == "stitch":
        rebuild_gnd_vias()
    elif cmd == "all":
        write_netclasses(); export_dsn(); run_freerouting(); import_ses(); add_gnd_zones_and_stitch()
