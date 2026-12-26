# -*- coding: utf-8 -*-
"""Routing: manual CSI pass-through + 2-layer grid A* router for power/signal nets."""
import math, heapq, time
import pcbnew

F_Cu, B_Cu = pcbnew.F_Cu, pcbnew.B_Cu
PAGE_CX, PAGE_CY = 150.0, 100.0
G = 0.25                       # grid pitch mm
BX0, BX1, BY0, BY1 = 95.0, 205.0, 60.0, 140.0   # board extremes in page mm
X0, Y0 = BX0 + 0.5, BY0 + 0.5
NX = int(round((BX1 - BX0 - 1.0) / G)) + 1
NY = int(round((BY1 - BY0 - 1.0) / G)) + 1
CLR = 0.20                     # clearance mm
VIA_D, VIA_DRILL = 0.6, 0.3

# net routing table: name -> (width_mm, order)
POWER = {
    "5V_AUX": 1.0, "5V_SERVO": 0.8, "VM": 0.8,
    "BAT_P": 1.0, "VIN_SW": 1.0, "VIN_F": 1.0, "SW1": 0.8, "SW2": 0.8,
    "MOT_A": 0.6, "MOT_B": 0.6,
    "12V_IN": 1.2, "BB_12V": 1.0, "BB_SW1": 1.2, "BB_SW2": 1.2, "BB_CS": 1.0,
}
MID = {"3V3_IO": 0.5, "QG": 0.4, "BB_VCC": 0.4, "BB_BIAS": 0.4, "BB_VOSNS": 0.3, "BB_ISNSP": 0.3, "BB_ISNSN": 0.3}
SKIP = {"GND", "VBAT"}


def clamp(v, a, b):
    return a if v < a else (b if v > b else v)


class Router:
    def __init__(self, b):
        self.b = b
        self.board = b.board
        self.netcode = {}
        for name in b.nets:
            self.netcode[name] = len(self.netcode) + 1
        self.items = []       # obstacles: dict(kind, layer(-1 both), geom..., w, netcode)
        self.vias = []        # list of (x, y, netcode)
        self.pads = []        # (netname, x, y, x0,x1,y0,y1, layers(list), netcode)

    # ------------------------------------------------------------ geometry
    def collect_pads(self):
        for fp in self.board.GetFootprints():
            for pad in fp.Pads():
                bb = pad.GetBoundingBox()
                x0, x1 = bb.GetLeft() / 1e6, bb.GetRight() / 1e6
                y0, y1 = bb.GetTop() / 1e6, bb.GetBottom() / 1e6
                net = pad.GetNetname()
                p = pad.GetPosition()
                px, py = p.x / 1e6, p.y / 1e6
                nc = self.netcode.get(net, 0)
                layers = []
                if pad.IsOnLayer(F_Cu):
                    layers.append(0)
                if pad.IsOnLayer(B_Cu):
                    layers.append(1)
                if not layers:
                    continue
                self.pads.append(dict(net=net, nc=nc, x=px, y=py, x0=x0, x1=x1, y0=y0, y1=y1, layers=layers))

    def add_track(self, netname, layer, x1, y1, x2, y2, width):
        t = pcbnew.PCB_TRACK(self.board)
        t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
        t.SetWidth(pcbnew.FromMM(width))
        t.SetLayer(F_Cu if layer == 0 else B_Cu)
        t.SetNet(self.b.net(netname))
        self.board.Add(t)
        nc = self.netcode[netname]
        self.items.append(dict(kind="seg", layer=layer, x1=x1, y1=y1, x2=x2, y2=y2, w=width, nc=nc))

    def add_via(self, netname, x, y):
        for (vx, vy, vnc) in self.vias:
            if vnc == self.netcode[netname] and abs(vx - x) < 1e-6 and abs(vy - y) < 1e-6:
                return
        v = pcbnew.PCB_VIA(self.board)
        v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
        v.SetWidth(pcbnew.FromMM(VIA_D))
        v.SetDrill(pcbnew.FromMM(VIA_DRILL))
        v.SetLayerPair(F_Cu, B_Cu)
        v.SetNet(self.b.net(netname))
        self.board.Add(v)
        self.vias.append((x, y, self.netcode[netname]))

    # ------------------------------------------------------------- grid
    def cell_of(self, x, y):
        return clamp(int(round((x - X0) / G)), 0, NX - 1), clamp(int(round((y - Y0) / G)), 0, NY - 1)

    def cxy(self, i, j):
        return X0 + i * G, Y0 + j * G

    def build_grid(self, netname, width):
        nc = self.netcode[netname]
        block = bytearray(2 * NX * NY)
        vblock = bytearray(NX * NY)
        m = width / 2.0 + CLR + 0.04
        mv = VIA_D / 2.0 + CLR + 0.04
        # board edge
        for li in range(2):
            for i in range(NX):
                x = X0 + i * G
                if x < BX0 + 0.55 + width / 2.0 or x > BX1 - 0.55 - width / 2.0:
                    base = li * NX * NY
                    for j in range(NY):
                        block[base + i * NY + j] = 1
            for j in range(NY):
                y = Y0 + j * G
                if y < BY0 + 0.55 + width / 2.0 or y > BY1 - 0.55 - width / 2.0:
                    base = li * NX * NY
                    for i in range(NX):
                        block[base + i * NY + j] = 1

        def mark_rect(li, x0, x1, y0, y1, arr=None):
            i0 = clamp(int(math.floor((x0 - X0) / G)), 0, NX - 1)
            i1 = clamp(int(math.ceil((x1 - X0) / G)), 0, NX - 1)
            j0 = clamp(int(math.floor((y0 - Y0) / G)), 0, NY - 1)
            j1 = clamp(int(math.ceil((y1 - Y0) / G)), 0, NY - 1)
            base = li * NX * NY
            tgt = block if arr is None else arr
            for i in range(i0, i1 + 1):
                x = X0 + i * G
                if x < x0 or x > x1:
                    continue
                o = base + i * NY
                for j in range(j0, j1 + 1):
                    y = Y0 + j * G
                    if y0 <= y <= y1:
                        tgt[o + j] = 1

        def mark_seg(li, x1, y1, x2, y2, r, arr=None):
            i0 = clamp(int(math.floor((min(x1, x2) - r - X0) / G)), 0, NX - 1)
            i1 = clamp(int(math.ceil((max(x1, x2) + r - X0) / G)), 0, NX - 1)
            j0 = clamp(int(math.floor((min(y1, y2) - r - Y0) / G)), 0, NY - 1)
            j1 = clamp(int(math.ceil((max(y1, y2) + r - Y0) / G)), 0, NY - 1)
            dx, dy = x2 - x1, y2 - y1
            L2 = dx * dx + dy * dy
            base = li * NX * NY
            tgt = block if arr is None else arr
            for i in range(i0, i1 + 1):
                x = X0 + i * G
                o = base + i * NY
                for j in range(j0, j1 + 1):
                    y = Y0 + j * G
                    if L2 < 1e-12:
                        d2 = (x - x1) ** 2 + (y - y1) ** 2
                    else:
                        t = ((x - x1) * dx + (y - y1) * dy) / L2
                        t = 0.0 if t < 0 else (1.0 if t > 1 else t)
                        d2 = (x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2
                    if d2 <= r * r:
                        tgt[o + j] = 1

        def mark_vrect(x0, x1, y0, y1):
            i0 = clamp(int(math.floor((x0 - X0) / G)), 0, NX - 1)
            i1 = clamp(int(math.ceil((x1 - X0) / G)), 0, NX - 1)
            j0 = clamp(int(math.floor((y0 - Y0) / G)), 0, NY - 1)
            j1 = clamp(int(math.ceil((y1 - Y0) / G)), 0, NY - 1)
            for i in range(i0, i1 + 1):
                x = X0 + i * G
                if x < x0 or x > x1:
                    continue
                for j in range(j0, j1 + 1):
                    y = Y0 + j * G
                    if y0 <= y <= y1:
                        vblock[i * NY + j] = 1

        def mark_vseg(x1, y1, x2, y2, r):
            i0 = clamp(int(math.floor((min(x1, x2) - r - X0) / G)), 0, NX - 1)
            i1 = clamp(int(math.ceil((max(x1, x2) + r - X0) / G)), 0, NX - 1)
            j0 = clamp(int(math.floor((min(y1, y2) - r - Y0) / G)), 0, NY - 1)
            j1 = clamp(int(math.ceil((max(y1, y2) + r - Y0) / G)), 0, NY - 1)
            dx, dy = x2 - x1, y2 - y1
            L2 = dx * dx + dy * dy
            for i in range(i0, i1 + 1):
                x = X0 + i * G
                for j in range(j0, j1 + 1):
                    y = Y0 + j * G
                    if L2 < 1e-12:
                        d2 = (x - x1) ** 2 + (y - y1) ** 2
                    else:
                        t = ((x - x1) * dx + (y - y1) * dy) / L2
                        t = 0.0 if t < 0 else (1.0 if t > 1 else t)
                        d2 = (x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2
                    if d2 <= r * r:
                        vblock[i * NY + j] = 1

        dbg = __import__("os").environ.get("RDGRID")
        if dbg and netname == __import__("os").environ.get("RDNET", ""):
            ti, tj = [int(v) for v in dbg.split(",")]
            print("  grid-check cell (%d,%d) net %s width %.2f" % (ti, tj, netname, width))
        # pads
        for p in self.pads:
            if not (p["nc"] == nc and nc != 0):
                for li in p["layers"]:
                    mark_rect(li, p["x0"] - m, p["x1"] + m, p["y0"] - m, p["y1"] + m)
            mark_vrect(p["x0"] - mv, p["x1"] + mv, p["y0"] - mv, p["y1"] + mv)
            if dbg and netname == __import__("os").environ.get("RDNET", ""):
                if p["x0"] - m <= X0 + ti * G <= p["x1"] + m and p["y0"] - m <= Y0 + tj * G <= p["y1"] + m:
                    print("    blocked-by-pad", p["net"], p["layers"])
        # tracks
        for it in self.items:
            if it["nc"] == nc:
                continue
            mark_seg(it["layer"], it["x1"], it["y1"], it["x2"], it["y2"], it["w"] / 2 + m)
            mark_vseg(it["x1"], it["y1"], it["x2"], it["y2"], it["w"] / 2 + mv)
            if dbg and netname == __import__("os").environ.get("RDNET", "") and it["layer"] in (0, 1):
                # crude: endpoint distance check
                tx, ty = X0 + ti * G, Y0 + tj * G
                x1, y1, x2, y2 = it["x1"], it["y1"], it["x2"], it["y2"]
                dx, dy = x2 - x1, y2 - y1
                L2 = dx * dx + dy * dy
                t = 0 if L2 < 1e-12 else max(0, min(1, ((tx - x1) * dx + (ty - y1) * dy) / L2))
                d2 = (tx - x1 - t * dx) ** 2 + (ty - y1 - t * dy) ** 2
                r = it["w"] / 2 + m
                if d2 <= r * r:
                    print("    blocked-by-seg nc=%d w=%.2f layer=%d (%.2f,%.2f)-(%.2f,%.2f) r=%.3f" % (
                        it["nc"], it["w"], it["layer"], x1 - PAGE_CX, PAGE_CY - y1, x2 - PAGE_CX, PAGE_CY - y2, r))
        # vias
        for (x, y, vnc) in self.vias:
            if vnc == nc:
                continue
            rv_t = VIA_D / 2.0 + m            # track centre keep-out around a via
            rv_v = VIA_D + CLR + 0.04         # via-to-via keep-out
            for li in range(2):
                mark_rect(li, x - rv_t, x + rv_t, y - rv_t, y + rv_t)
            mark_vrect(x - rv_v, x + rv_v, y - rv_v, y + rv_v)
        # own-net pads: interior cells usable (neck-down into fine-pitch pads)
        for p in self.pads:
            if p["nc"] != nc:
                continue
            i0 = clamp(int(math.floor((p["x0"] - X0) / G)), 0, NX - 1)
            i1 = clamp(int(math.ceil((p["x1"] - X0) / G)), 0, NX - 1)
            j0 = clamp(int(math.floor((p["y0"] - Y0) / G)), 0, NY - 1)
            j1 = clamp(int(math.ceil((p["y1"] - Y0) / G)), 0, NY - 1)
            for i in range(i0, i1 + 1):
                x = X0 + i * G
                if x < p["x0"] or x > p["x1"]:
                    continue
                for j in range(j0, j1 + 1):
                    y = Y0 + j * G
                    if p["y0"] <= y <= p["y1"]:
                        # only usable if not inside another net's pad clearance zone
                        bad = False
                        for q in self.pads:
                            if q["nc"] == nc and nc != 0:
                                continue
                            if q is p:
                                continue
                            if q["x0"] - m <= x <= q["x1"] + m and q["y0"] - m <= y <= q["y1"] + m and \
                                    any(li in q["layers"] for li in p["layers"]):
                                bad = True
                                break
                        if bad:
                            continue
                        for li in p["layers"]:
                            block[li * NX * NY + i * NY + j] = 0
        return block, vblock

    # ------------------------------------------------------------- A*
    def astar(self, block, vblock, sources, targets, target_xy):
        NXY = NX * NY
        INF = 1 << 30
        g = {}
        came = {}
        tx, ty = target_xy
        h0 = abs(X0 - tx) + abs(Y0 - ty)
        heap = []
        for (i, j, li) in sources:
            idx = (li * NXY) + i * NY + j
            g[idx] = 0.0
            x, y = self.cxy(i, j)
            heapq.heappush(heap, (abs(x - tx) + abs(y - ty), 0.0, idx))
        target_set = set((li * NXY) + i * NY + j for (i, j, li) in targets)
        done = None
        cnt = 0
        while heap:
            f, gc, idx = heapq.heappop(heap)
            if gc > g.get(idx, INF) + 1e-9:
                continue
            if idx in target_set:
                done = idx
                break
            li = idx // NXY
            rem = idx - li * NXY
            i = rem // NY
            j = rem - i * NY
            cnt += 1
            if cnt > 600000:
                self.last_status = "limit"
                break
            x, y = self.cxy(i, j)
            # neighbours on same layer
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ni, nj = i + di, j + dj
                if ni < 0 or nj < 0 or ni >= NX or nj >= NY:
                    continue
                if block[li * NXY + ni * NY + nj]:
                    continue
                nidx = li * NXY + ni * NY + nj
                ng = gc + (1.0)
                if ng < g.get(nidx, INF):
                    g[nidx] = ng
                    came[nidx] = idx
                    nx, ny = self.cxy(ni, nj)
                    heapq.heappush(heap, (ng + abs(nx - tx) + abs(ny - ty), ng, nidx))
            # via to other layer
            if not vblock[i * NY + j] and not block[(1 - li) * NXY + i * NY + j]:
                nidx = (1 - li) * NXY + i * NY + j
                ng = gc + 7.0
                if ng < g.get(nidx, INF):
                    g[nidx] = ng
                    came[nidx] = idx
                    heapq.heappush(heap, (ng + abs(x - tx) + abs(y - ty), ng, nidx))
        if done is None:
            if getattr(self, "last_status", "") != "limit":
                self.last_status = "nopath"
            return None
        self.last_status = "ok"
        path = []
        idx = done
        while idx in came:
            li = idx // NXY
            rem = idx - li * NXY
            i = rem // NY
            j = rem - i * NY
            path.append((i, j, li))
            idx = came[idx]
        li = idx // NXY
        rem = idx - li * NXY
        path.append((rem // NY, rem - rem // NY * NY, li))
        path.reverse()
        return path

    def path_to_copper(self, netname, path, width):
        # split into layer runs
        runs = []
        cur = [path[0]]
        for pt in path[1:]:
            if pt[2] == cur[-1][2]:
                cur.append(pt)
            else:
                runs.append(cur)
                cur = [pt]
        runs.append(cur)
        cells = set()
        for ri, run in enumerate(runs):
            li = run[0][2]
            pts = [self.cxy(i, j) for (i, j, _) in run]
            # collapse collinear runs
            if len(pts) >= 2:
                seg_start = pts[0]
                cur_dir = None
                for k in range(1, len(pts)):
                    d = (round(pts[k][0] - pts[k - 1][0], 3), round(pts[k][1] - pts[k - 1][1], 3))
                    if cur_dir is None:
                        cur_dir = d
                    elif d != cur_dir:
                        if seg_start != pts[k - 1]:
                            self.add_track(netname, li, seg_start[0], seg_start[1], pts[k - 1][0], pts[k - 1][1], width)
                        seg_start = pts[k - 1]
                        cur_dir = d
                if seg_start != pts[-1]:
                    self.add_track(netname, li, seg_start[0], seg_start[1], pts[-1][0], pts[-1][1], width)
            for (i, j, l2) in run:
                cells.add((i, j, l2))
            if ri < len(runs) - 1:
                i, j, _ = run[-1]
                x, y = self.cxy(i, j)
                self.add_via(netname, x, y)
                cells.add((i, j, 0))
                cells.add((i, j, 1))
        return cells

    # ------------------------------------------------------------- nets
    def seed_ok(self, i, j, layer):
        netname, width = self._cur
        nc = self.netcode[netname]
        x, y = X0 + i * G, Y0 + j * G
        m = width / 2.0 + CLR + 0.04
        if x < BX0 + 0.55 + width / 2.0 or x > BX1 - 0.55 - width / 2.0:
            return False
        if y < BY0 + 0.55 + width / 2.0 or y > BY1 - 0.55 - width / 2.0:
            return False
        for p in self.pads:
            if p["nc"] == nc and nc != 0:
                continue
            if layer not in p["layers"]:
                continue
            if p["x0"] - m <= x <= p["x1"] + m and p["y0"] - m <= y <= p["y1"] + m:
                return False
        for it in self.items:
            if it["nc"] == nc or it["layer"] != layer:
                continue
            x1, y1, x2, y2 = it["x1"], it["y1"], it["x2"], it["y2"]
            dx, dy = x2 - x1, y2 - y1
            L2 = dx * dx + dy * dy
            t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L2))
            d2 = (x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2
            r = it["w"] / 2 + m
            if d2 <= r * r:
                return False
        for (vx, vy, vnc) in self.vias:
            if vnc == nc:
                continue
            rv = VIA_D / 2 + m
            if (x - vx) ** 2 + (y - vy) ** 2 <= rv * rv:
                return False
        return True

    def pad_cells(self, p):
        cells = set()
        # shrink slightly so only cells really inside the pad copper are seeded
        m = 0.22
        x0, x1, y0, y1 = p["x0"] + m, p["x1"] - m, p["y0"] + m, p["y1"] - m
        if x0 > x1:
            x0 = x1 = p["x"]
        if y0 > y1:
            y0 = y1 = p["y"]
        cx, cy = p["x"], p["y"]
        hw, hh = (p["x1"] - p["x0"]) / 2.0, (p["y1"] - p["y0"]) / 2.0
        circ = abs(hw - hh) < 0.08
        rx, ry = max(hw - 0.13, 0.05), max(hh - 0.13, 0.05)
        i0, j0 = self.cell_of(x0, y0)
        i1, j1 = self.cell_of(x1, y1)
        i0, i1 = min(i0, i1), max(i0, i1)
        j0, j1 = min(j0, j1), max(j0, j1)
        for i in range(max(0, i0), min(NX - 1, i1) + 1):
            x = X0 + i * G
            for j in range(max(0, j0), min(NY - 1, j1) + 1):
                y = Y0 + j * G
                if circ:
                    dx, dy = (x - cx) / rx, (y - cy) / ry
                    if dx * dx + dy * dy > 1.0:
                        continue
                for li in p["layers"]:
                    cells.add((i, j, li))
        return cells

    def route_net(self, netname, width, existing_copper=None):
        pads = [p for p in self.pads if p["net"] == netname]
        if len(pads) < 2:
            return True
        block, vblock = self.build_grid(netname, width)
        self._cur = (netname, width)
        nc = self.netcode.get(netname, 0)

        def item_cells(it):
            res = set()
            x1_, y1_, x2_, y2_ = it["x1"], it["y1"], it["x2"], it["y2"]
            i0, j0 = self.cell_of(min(x1_, x2_) - 0.1, min(y1_, y2_) - 0.1)
            i1, j1 = self.cell_of(max(x1_, x2_) + 0.1, max(y1_, y2_) + 0.1)
            dx, dy = x2_ - x1_, y2_ - y1_
            L2 = dx * dx + dy * dy
            for i in range(i0, i1 + 1):
                x = X0 + i * G
                for j in range(j0, j1 + 1):
                    y = Y0 + j * G
                    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((x - x1_) * dx + (y - y1_) * dy) / L2))
                    d2 = (x - x1_ - t * dx) ** 2 + (y - y1_ - t * dy) ** 2
                    if d2 <= (it["w"] / 2 + 0.08) ** 2:
                        res.add((i, j, it["layer"]))
            return res

        own_items = [it for it in self.items if it["nc"] == nc]
        own_vias = [(x, y) for (x, y, vnc) in self.vias if vnc == nc]
        item_cell_list = [(it, item_cells(it)) for it in own_items]

        def pad_cluster(pd):
            cl = set(c for c in self.pad_cells(pd) if self.seed_ok(c[0], c[1], c[2]))
            for it, cs in item_cell_list:
                if it["layer"] not in pd["layers"]:
                    continue
                x1_, y1_, x2_, y2_ = it["x1"], it["y1"], it["x2"], it["y2"]
                dx, dy = x2_ - x1_, y2_ - y1_
                L2 = dx * dx + dy * dy
                t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((pd["x"] - x1_) * dx + (pd["y"] - y1_) * dy) / L2))
                px_, py_ = x1_ + t * dx, y1_ + t * dy
                if pd["x0"] - 0.05 <= px_ <= pd["x1"] + 0.05 and pd["y0"] - 0.05 <= py_ <= pd["y1"] + 0.05:
                    cl |= cs
            for (vx, vy) in own_vias:
                if pd["x0"] <= vx <= pd["x1"] and pd["y0"] <= vy <= pd["y1"]:
                    ci, cj = self.cell_of(vx, vy)
                    cl.add((ci, cj, 0))
                    cl.add((ci, cj, 1))
            return cl

        clusters = [pad_cluster(pd) for pd in pads]
        # start from the pad with the largest usable seed cluster (dense power pads can be almost fully blocked)
        if len(pads) > 1:
            NXY0 = NX * NY
            def _use(cl):
                return sum(1 for c in cl if not block[c[2] * NXY0 + c[0] * NY + c[1]])
            best = max(range(len(pads)), key=lambda k: _use(clusters[k]))
            if best != 0:
                pads = [pads[best]] + pads[:best] + pads[best + 1:]
                clusters = [clusters[best]] + clusters[:best] + clusters[best + 1:]
        if existing_copper:
            clusters[0] = set(existing_copper) | clusters[0]
        copper = set(clusters[0])
        if not copper:
            ti, tj = self.cell_of(pads[0]["x"], pads[0]["y"])
            for li in pads[0]["layers"]:
                copper.add((ti, tj, li))
        remaining = list(range(1, len(pads)))
        changed = True
        while changed:
            changed = False
            for k in list(remaining):
                if clusters[k] & copper:
                    copper |= clusters[k]
                    remaining.remove(k)
                    changed = True
        ok = True
        while remaining:
            # choose remaining pad nearest to current copper
            best = None
            sample = list(copper)
            step = max(1, len(sample) // 400)
            sample = sample[::step]
            for k in remaining:
                p = pads[k]
                d = min((self.cxy(i, j)[0] - p["x"]) ** 2 + (self.cxy(i, j)[1] - p["y"]) ** 2 for (i, j, li) in sample)
                if best is None or d < best[0]:
                    best = (d, k)
            k = best[1]
            remaining.remove(k)
            p = pads[k]
            ti, tj = self.cell_of(p["x"], p["y"])
            NXY = NX * NY
            targets = set(c for c in clusters[k] if not block[c[2] * NXY + c[0] * NY + c[1]])
            if not targets:
                for li in p["layers"]:
                    targets.add((ti, tj, li))
            self.last_status = ""
            path = self.astar(block, vblock, list(copper), targets, (p["x"], p["y"]))
            if path is None:
                if __import__("os").environ.get("RDUMP") == netname:
                    ti, tj = self.cell_of(p["x"], p["y"])
                    print("  dump %s target cell (%d,%d)" % (netname, ti, tj))
                    for j in range(tj + 16, tj - 17, -1):
                        row = ""
                        for i in range(ti - 24, ti + 25):
                            if (i, j, 0) in copper:
                                row += "o"
                            elif (i, j, 1) in copper:
                                row += "O"
                            elif block[i * NY + j]:
                                row += "#"
                            elif block[NX * NY + i * NY + j]:
                                row += "."
                            else:
                                row += " "
                        print("  |" + row + "|")
                if __import__("os").environ.get("RDEBUG"):
                    ti, tj = self.cell_of(p["x"], p["y"])
                    NXY = NX * NY
                    print("  FAIL %s pad k=%d at (%.2f,%.2f) reason=%s copper=%d targetblock=%s vblk=%s" % (
                        netname, k, p["x"] - PAGE_CX, PAGE_CY - p["y"], self.last_status, len(copper),
                        [bool(block[li * NXY + ti * NY + tj]) for li in p["layers"]],
                        bool(vblock[ti * NY + tj])))
                ok = False
                continue
            cells = self.path_to_copper(netname, path, width)
            copper |= cells
            copper |= set(c for c in clusters[k] if not block[c[2] * NXY + c[0] * NY + c[1]])
        return ok


def add_stubs(r, b):
    """Manual fan-out stubs for footprints the 0.25mm grid cannot escape."""
    # NOTE: CSI 22-pin 0.5mm FPC pass-through is NOT routed (DNP reserved connectors).
    # 0.5mm pitch cannot be fanned out on 2 layers with 0.2mm rules; see design_notes.md.

    # SSOP-24 fan-out stubs for U3 (0.65mm pitch)
    comps = {c["ref"]: c for c in __import__("project").COMPS}
    c = comps["U3"]
    for pnum, net in c["nets"].items():
        if net in ("GND", "NC"):
            continue
        px, py = b.padpos("U3", pnum)
        x0, y0 = PAGE_CX + px, PAGE_CY - py
        w = 0.5 if net in ("VM", "MOT_A", "MOT_B") else 0.2   # U3 power pins (VM 13/14/24, MOT_A 1/2, MOT_B 5/6): 0.5mm fan-out necks (0.65mm pitch max legal)
        if px < -33:       # left column -> stub to the left
            r.add_track(net, 0, x0, y0, x0 - 2.6, y0, w)
        else:              # right column -> stub to the right
            r.add_track(net, 0, x0, y0, x0 + 2.6, y0, w)
    # VBAT fixed trunks into U1 pin2 / U2 pin2 (keep the EN/RT escape corridors open)
    for (x1, y1, x2, y2, w) in [(-41.0, 13.0, -41.0, 20.0, 0.6), (-41.0, 20.0, -36.0, 20.0, 0.6),
                                (-36.0, 20.0, -36.0, 12.635, 0.6), (-35.5, 12.635, -33.95, 12.635, 1.4)]:
        r.add_track("VBAT", 0, PAGE_CX + x1, PAGE_CY - y1, PAGE_CX + x2, PAGE_CY - y2, w)
    for (x1, y1, x2, y2, w) in [(-6.0, 20.0, -6.0, 16.5, 0.6), (-6.0, 16.5, -5.75, 16.5, 0.6),
                                (-5.75, 16.5, -5.75, 15.14, 1.0), (-5.55, 15.14, -4.2, 15.14, 1.4)]:
        r.add_track("VBAT", 0, PAGE_CX + x1, PAGE_CY - y1, PAGE_CX + x2, PAGE_CY - y2, w)
    # U1 left-column escape stubs (BOOT1 / EN1 / RT1)
    for pnum, xe in (("1", -35.25), ("3", -39.25), ("4", -38.5)):
        px, py = b.padpos("U1", pnum)
        r.add_track(comps["U1"]["nets"][pnum], 0, PAGE_CX + px, PAGE_CY - py, PAGE_CX + xe, PAGE_CY - py, 0.2)
    # SOIC-8 right-column fan-out stubs (pins 5 FB, 6 COMP, 8 SW) to reserve corridors
    for ref, xe_local in (("U1", -26.74), ("U2", 3.3)):
        c = comps[ref]
        for pnum in ("5", "6", "8"):
            px, py = b.padpos(ref, pnum)
            r.add_track(c["nets"][pnum], 0, PAGE_CX + px, PAGE_CY - py, PAGE_CX + xe_local, PAGE_CY - py, 0.2)
    # NOTE: U4 (HTSSOP-28) pads exit directly left/right into free corridors (x~28.5 / x~36.25);
    # adding parallel fan-out stubs here would wall off those corridors on the 0.25mm grid.
    # QFN-20 U5 ES8311 (0.4mm pitch): straight stub + diverging leg (breaks the 0.4mm cage on 0.25 grid)
    c = comps["U5"]
    def u5_leg(pnum, sx, sy, legx, legy):
        px, py = b.padpos("U5", pnum)
        net = c["nets"][pnum]
        x0, y0 = PAGE_CX + px, PAGE_CY - py
        x1, y1 = x0 + sx, y0 - sy          # straight part (local y up = page -y)
        x2, y2 = x1 + legx, y1 - legy
        r.add_track(net, 0, x0, y0, x1, y1, 0.2)
        r.add_track(net, 0, x1, y1, x2, y2, 0.2)
    for pn, lx, ly in [("1", -0.99, 0.99), ("2", -1.29, 0.536), ("3", -1.4, 0.0), ("4", -1.29, -0.536), ("5", -0.99, -0.99)]:
        u5_leg(pn, -0.9, 0.0, lx, ly)
    for pn, lx, ly in [("6", -1.16, -1.38), ("7", -0.62, -1.69), ("8", 0.0, -1.8), ("9", 0.62, -1.69), ("10", 1.16, -1.38)]:
        u5_leg(pn, 0.0, -0.8, lx, ly)
    for pn, lx, ly in [("11", 0.92, -0.92), ("12", 1.2, -0.5), ("13", 1.3, 0.0), ("14", 1.2, 0.5), ("15", 0.92, 0.92)]:
        u5_leg(pn, 0.9, 0.0, lx, ly)
    for pn, lx, ly in [("16", 0.72, 0.83), ("17", 0.38, 1.02), ("18", 0.0, 1.1), ("19", -0.38, 1.02), ("20", -0.72, 0.83)]:
        u5_leg(pn, 0.0, 0.6, lx, ly)
    # JST PH 2.0mm fan-out for J_UART pins 3/4
    for pnum in ("3", "4"):
        px, py = b.padpos("J_UART", pnum)
        r.add_track("UART_TX_C" if pnum == "3" else "UART_RX_C", 0,
                    PAGE_CX + px, PAGE_CY - py, PAGE_CX + px, PAGE_CY - py + 2.4, 0.2)
    # resistor-column escapes (0.775mm gaps between 0805 pads)
    px, py = b.padpos("R_STBY", "2")       # MOT_STBY out to the right through R_STBY/R_STBY_PD gap
    r.add_track("MOT_STBY", 0, PAGE_CX + px, PAGE_CY - py, PAGE_CX + px + 1.1, PAGE_CY - py, 0.2)
    px, py = b.padpos("R_AIN1", "1")       # AIN1_D out to the left
    r.add_track("AIN1_D", 0, PAGE_CX + px, PAGE_CY - py, PAGE_CX + px - 2.0, PAGE_CY - py, 0.2)
    px, py = b.padpos("R_RX", "1")         # UART_RX out to the left through R_TX/R_RX gap
    r.add_track("UART_RX", 0, PAGE_CX + px, PAGE_CY - py, PAGE_CX + px - 1.1, PAGE_CY - py, 0.2)

    # ---- manual copper for AIN1_D (R_AIN1 stub -> U3 pin21 stub, 0.2mm F.Cu)
    def lt(net, x1, y1, x2, y2, w, layer=0):
        r.add_track(net, layer, PAGE_CX + x1, PAGE_CY - y1, PAGE_CX + x2, PAGE_CY - y2, w)

    lt("AIN1_D", -25.9125, -10.5, -25.3, -10.5, 0.2)
    r.add_via("AIN1_D", PAGE_CX - 25.3, PAGE_CY + 10.5)
    lt("AIN1_D", -25.3, -10.5, -25.0, -11.38, 0.2, 1)
    r.add_via("AIN1_D", PAGE_CX - 25.0, PAGE_CY + 11.38)
    lt("AIN1_D", -25.0, -11.38, -26.9, -11.38, 0.2)

    # ---- VBAT feed to J_ESTOP.1 (XT30, (-36.2,-36.0)): pad -> bottom edge -> up left of J_MOTOR
    #      -> via to B.Cu at (-45.6,-33.0) -> B.Cu 0.8mm under C_MOT (avoids the 0.9mm F.Cu pad gap)
    #      -> (-45.6,-28.3) -> (-42.5,-28.3) -> x=-42.5 up to via2 (-42.5,6.0)
    lt("VBAT", -36.2, -36.0, -36.2, -38.0, 1.0)
    lt("VBAT", -36.2, -38.0, -45.6, -38.0, 1.0)
    lt("VBAT", -45.6, -38.0, -45.6, -33.0, 0.6)
    r.add_via("VBAT", PAGE_CX - 45.6, PAGE_CY + 33.0)
    lt("VBAT", -45.6, -33.0, -45.6, -28.3, 0.8, 1)
    lt("VBAT", -45.6, -28.3, -42.5, -28.3, 1.0, 1)
    lt("VBAT", -42.5, -28.3, -42.5, 6.0, 1.0, 1)
    r.add_via("VBAT", PAGE_CX - 42.5, PAGE_CY - 6.0)
    # VBAT to the right (U2 input) cluster and TP_VBAT on B.Cu:
    # via2 (-42.5,6.0) -> y=1.2 -> x=-9.0 -> via3 (-9.0,20.4) in the U2 VBAT fill pocket
    # -> y=20.0 -> x=4.0 -> via4 (4.0,34.4) -> short F.Cu stub to TP_VBAT (4.0,36.0)
    lt("VBAT", -42.3, 6.0, -42.3, 1.4, 0.8, 1)
    lt("VBAT", -42.3, 1.4, -9.0, 1.4, 1.0, 1)
    lt("VBAT", -9.0, 1.4, -9.0, 20.4, 0.8, 1)
    r.add_via("VBAT", PAGE_CX - 9.0, PAGE_CY - 20.4)
    lt("VBAT", -9.0, 20.4, -9.0, 20.0, 0.7, 1)
    lt("VBAT", -9.0, 20.0, 19.0, 20.0, 0.7, 1)
    lt("VBAT", 19.0, 20.0, 19.0, 31.0, 0.7, 1)
    lt("VBAT", 19.0, 31.0, 4.0, 31.0, 0.7, 1)
    lt("VBAT", 4.0, 31.0, 4.0, 34.4, 0.7, 1)
    r.add_via("VBAT", PAGE_CX + 4.0, PAGE_CY - 34.4)
    lt("VBAT", 4.0, 34.4, 4.0, 36.0, 0.5)
    # rev2.0: VBAT branch to buck-boost Q_BB1 drains (B.Cu to top edge, via under Q_BB1 body)
    lt("VBAT", 19.0, 31.0, 19.0, 36.5, 0.9, 1)
    lt("VBAT", 19.0, 36.5, 39.0, 36.5, 0.9, 1)
    lt("VBAT", 39.0, 36.5, 39.0, 35.6, 0.9, 1)
    r.add_via("VBAT", PAGE_CX + 39.0, PAGE_CY - 35.6)
    lt("VBAT", 39.0, 35.6, 39.0, 38.0, 1.2)
    lt("VBAT", 37.2, 38.0, 40.8, 38.0, 1.2)
    # rev2.0: VBAT to buck-boost input decoupling C_BB_IN1/2/3 and BAT_SENSE divider R_BAT1
    lt("VBAT", 19.0, 20.0, 19.0, -18.8, 0.7, 1)
    r.add_via("VBAT", PAGE_CX + 19.0, PAGE_CY + 18.8)
    lt("VBAT", 19.0, -18.8, 13.6, -18.8, 0.3)
    lt("VBAT", 13.6, -18.8, 13.05, -19.35, 0.3)
    lt("VBAT", 13.05, -19.35, 13.05, -20.0, 0.3)
    r.add_via("VBAT", PAGE_CX + 19.0, PAGE_CY - 15.9)
    lt("VBAT", 19.0, 15.9, 35.82, 15.9, 0.4)
    lt("VBAT", 35.82, 15.9, 35.82, 13.6, 0.4)
    lt("VBAT", 30.92, 15.9, 30.92, 13.6, 0.4)
    lt("VBAT", 35.82, 13.6, 34.93, 13.6, 0.4)
    lt("VBAT", 34.93, 13.6, 34.93, 4.5, 0.4)
    lt("VBAT", 34.93, 4.5, 36.35, 4.5, 0.4)
    r.add_via("VBAT", PAGE_CX + 19.0, PAGE_CY + 6.912)
    lt("VBAT", 19.0, -6.912, 30.9, -6.912, 0.3)

    # ---- BOOT1 (C_BOOT1.1 boxed in by 5V bus / COMP1): F.Cu pad -> via -> B.Cu -> via
    r.add_via("BOOT1", PAGE_CX - 35.1, PAGE_CY - 13.905)
    lt("BOOT1", -35.1, 13.905, -35.3, 13.905, 0.25, 1)
    lt("BOOT1", -35.3, 13.905, -35.3, 19.4, 0.25, 1)
    lt("BOOT1", -35.3, 19.4, -28.9, 19.4, 0.25, 1)
    r.add_via("BOOT1", PAGE_CX - 28.9, PAGE_CY - 19.55)

    # ---- manual copper for COMP1: via next to U1.6 stub -> B.Cu -> via on COMP1 F.Cu track
    lt("COMP1", -32.5, 19.5, -32.5, 17.75, 0.25)
    r.add_via("COMP1", PAGE_CX - 27.4, PAGE_CY - 11.36)
    lt("COMP1", -27.4, 11.36, -27.75, 11.36, 0.2, 1)
    lt("COMP1", -27.75, 11.36, -27.75, 18.6, 0.2, 1)
    lt("COMP1", -27.75, 18.6, -32.5, 18.6, 0.2, 1)
    r.add_via("COMP1", PAGE_CX - 32.5, PAGE_CY - 18.6)


def apply(b):
    t0 = time.time()
    r = Router(b)
    r.collect_pads()
    add_stubs(r, b)

    # ---------- routing order
    routed, failed = [], []
    for net, w in sorted(POWER.items(), key=lambda kv: -kv[1]):
        ok = r.route_net(net, w)
        (routed if ok else failed).append(net)
    for net, w in MID.items():
        ok = r.route_net(net, w)
        (routed if ok else failed).append(net)
    # nets with complete hand-placed copper
    MANUAL = {"AIN1_D", "COMP1", "BOOT1"}
    routed.extend(sorted(MANUAL))
    # all remaining nets except GND / CSI, shortest first
    oset = set(p["net"] for p in r.pads if p["net"] and p["net"] not in SKIP
               and p["net"] not in POWER and p["net"] not in MID and p["net"] not in MANUAL
               and not p["net"].startswith("CSI"))
    def span(net):
        ps = [p for p in r.pads if p["net"] == net]
        xs = [p["x"] for p in ps]
        ys = [p["y"] for p in ps]
        return (max(xs) - min(xs)) + (max(ys) - min(ys))
    others = sorted(oset, key=span)
    retry = []
    for net in others:
        ok = r.route_net(net, 0.25)
        if not ok:
            # second chance with a thinner trace (0.2mm) for tight corridors
            ok = r.route_net(net, 0.2)
        if ok:
            routed.append(net)
        else:
            failed.append(net)
    # retry rounds: failures get multiple chances now that other nets are fixed
    for rnd in range(4):
        if not failed:
            break
        still = []
        progress = False
        for net in list(reversed(failed)):
            if r.route_net(net, 0.2) or r.route_net(net, 0.25):
                routed.append(net)
                progress = True
            else:
                still.append(net)
        failed = still
        if not progress:
            break
    # ---------- GND stitching vias (tie F.Cu / B.Cu pour islands together)
    gnc = r.netcode["GND"]
    placed = 0
    for gx in range(-51, 52, 4):
        for gy in range(-36, 37, 4):
            x, y = PAGE_CX + gx, PAGE_CY - gy
            ok = True
            for p in r.pads:
                if p["nc"] != gnc and p["x0"] - 0.55 <= x <= p["x1"] + 0.55 and p["y0"] - 0.55 <= y <= p["y1"] + 0.55:
                    ok = False
                    break
                if p["x0"] - 0.1 <= x <= p["x1"] + 0.1 and p["y0"] - 0.1 <= y <= p["y1"] + 0.1:
                    ok = False
                    break
            if not ok:
                continue
            for it in r.items:
                if it["nc"] == gnc:
                    continue
                x1_, y1_, x2_, y2_ = it["x1"], it["y1"], it["x2"], it["y2"]
                dx, dy = x2_ - x1_, y2_ - y1_
                L2 = dx * dx + dy * dy
                t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((x - x1_) * dx + (y - y1_) * dy) / L2))
                d2 = (x - x1_ - t * dx) ** 2 + (y - y1_ - t * dy) ** 2
                if d2 <= (it["w"] / 2 + 0.55) ** 2:
                    ok = False
                    break
            if not ok:
                continue
            for (vx, vy, vnc) in r.vias:
                if (x - vx) ** 2 + (y - vy) ** 2 < 0.85 ** 2:
                    ok = False
                    break
            if not ok:
                continue
            r.add_via("GND", x, y)
            placed += 1
    print("GND stitching vias:", placed)
    print("ROUTER: routed=%d failed=%d (%.1fs)" % (len(routed), len(failed), time.time() - t0))
    print("ROUTER failed nets:", failed)
    return routed, failed
