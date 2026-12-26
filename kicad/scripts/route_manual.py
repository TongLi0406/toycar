# -*- coding: utf-8 -*-
"""Manual patch router (4 leftover signal nets + GND isolated pads) for toycar_carrier.
4-layer grid A* (F.Cu / In2.Cu / In3.Cu / B.Cu) with vias, 0.1 mm grid, 0.15 mm tracks.
"""
import sys, math, heapq, time
import pcbnew
from pcbnew import FromMM

PCB = r'd:\models\toycar\kicad\toycar_carrier.kicad_pcb'
PAGE_CX, PAGE_CY = 150.0, 100.0
F_Cu, In2_Cu, In3_Cu, B_Cu = pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.B_Cu
LAYERS = [F_Cu, In2_Cu, In3_Cu, B_Cu]
LNAME = {F_Cu: 'F.Cu', In2_Cu: 'In2.Cu', In3_Cu: 'In3.Cu', B_Cu: 'B.Cu'}
G = 0.1
XMIN, XMAX, YMIN, YMAX = -54.0, 54.0, -39.0, 39.0
NX = int(round((XMAX - XMIN) / G)) + 1
NY = int(round((YMAX - YMIN) / G)) + 1
ROUTE_W = 0.15
VIA_D, VIA_DRILL = 0.6, 0.3
CLR = 0.2
M = CLR + ROUTE_W / 2 + 0.045      # obstacle inflation for trace center
MV = CLR + VIA_D / 2 + 0.05        # obstacle inflation for via center
MH = 0.25 + VIA_DRILL / 2 + 0.05   # hole clearance for via center

def grid_xy(i, j):
    return XMIN + i * G, YMIN + j * G

def cell_of(x, y):
    return int(round((x - XMIN) / G)), int(round((y - YMIN) / G))

def inside(i, j):
    return 0 <= i < NX and 0 <= j < NY

def seg_dist2(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    if L2 < 1e-12:
        return (px - x1) ** 2 + (py - y1) ** 2
    t = ((px - x1) * dx + (py - y1) * dy) / L2
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    qx, qy = x1 + t * dx, y1 + t * dy
    return (px - qx) ** 2 + (py - qy) ** 2

def collect(board, netname):
    """Return pads/tracks/vias of board with local mm coords (x right, y up)."""
    pads = []; tracks = []; vias = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            pos = p.GetPosition(); bb = p.GetBoundingBox()
            x = pos.x / 1e6 - PAGE_CX; y = PAGE_CY - pos.y / 1e6
            x0 = bb.GetLeft() / 1e6 - PAGE_CX; x1 = bb.GetRight() / 1e6 - PAGE_CX
            ytop = PAGE_CY - bb.GetTop() / 1e6; ybot = PAGE_CY - bb.GetBottom() / 1e6
            y0, y1 = min(ytop, ybot), max(ytop, ybot)
            dx, dy = p.GetDrillSize().x / 1e6, p.GetDrillSize().y / 1e6
            drilled = dx > 0 or dy > 0
            layers = []
            if drilled:
                layers = LAYERS[:]
            elif p.IsOnLayer(F_Cu):
                layers = [F_Cu]
            pads.append(dict(ref=fp.GetReference(), num=p.GetNumber(), net=p.GetNetname(), x=x, y=y,
                             x0=x0, x1=x1, y0=y0, y1=y1, layers=layers, drilled=drilled, dr=max(dx, dy)))
    for t in board.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            p = t.GetPosition()
            x = p.x / 1e6 - PAGE_CX; y = PAGE_CY - p.y / 1e6
            vias.append(dict(net=t.GetNetname(), x=x, y=y, r=t.GetWidth(F_Cu) / 2e6, dr=t.GetDrill() / 1e6))
        else:
            s, e = t.GetStart(), t.GetEnd()
            tracks.append(dict(net=t.GetNetname(), layer=t.GetLayer(), w=t.GetWidth() / 1e6,
                               x1=s.x / 1e6 - PAGE_CX, y1=PAGE_CY - s.y / 1e6,
                               x2=e.x / 1e6 - PAGE_CX, y2=PAGE_CY - e.y / 1e6))
    return pads, tracks, vias

def mark_rect(arr, x0, x1, y0, y1, layers=4):
    i0 = max(0, int(math.floor((x0 - XMIN) / G))); i1 = min(NX - 1, int(math.ceil((x1 - XMIN) / G)))
    j0 = max(0, int(math.floor((y0 - YMIN) / G))); j1 = min(NY - 1, int(math.ceil((y1 - YMIN) / G)))
    if i0 > i1 or j0 > j1:
        return
    row = b'\x01' * (i1 - i0 + 1)
    for j in range(j0, j1 + 1):
        y = YMIN + j * G
        if y < y0 or y > y1:
            continue
        base = j * NX
        arr[base + i0: base + i1 + 1] = row

def mark_circle(arr, cx, cy, r):
    i0 = max(0, int(math.floor((cx - r - XMIN) / G))); i1 = min(NX - 1, int(math.ceil((cx + r - XMIN) / G)))
    j0 = max(0, int(math.floor((cy - r - YMIN) / G))); j1 = min(NY - 1, int(math.ceil((cy + r - YMIN) / G)))
    r2 = r * r
    for j in range(j0, j1 + 1):
        y = YMIN + j * G; base = j * NX
        dy = y - cy
        for i in range(i0, i1 + 1):
            x = XMIN + i * G
            if (x - cx) ** 2 + dy * dy <= r2:
                arr[base + i] = 1

def mark_seg(arr, x1, y1, x2, y2, r):
    i0 = max(0, int(math.floor((min(x1, x2) - r - XMIN) / G))); i1 = min(NX - 1, int(math.ceil((max(x1, x2) + r - XMIN) / G)))
    j0 = max(0, int(math.floor((min(y1, y2) - r - YMIN) / G))); j1 = min(NY - 1, int(math.ceil((max(y1, y2) + r - YMIN) / G)))
    r2 = r * r
    for j in range(j0, j1 + 1):
        y = YMIN + j * G; base = j * NX
        for i in range(i0, i1 + 1):
            if arr[base + i]:
                continue
            x = XMIN + i * G
            if seg_dist2(x, y, x1, y1, x2, y2) <= r2:
                arr[base + i] = 1

def build_masks(board, netname, ground_route=False):
    """blocked[layer_idx] = bytearray(NX*NY); viaok = bytearray(NX*NY)"""
    pads, tracks, vias = collect(board, netname)
    blocked = [bytearray(NX * NY) for _ in LAYERS]
    viaok = bytearray(NX * NY)
    # board edge
    ex = 0.5 + ROUTE_W / 2 + 0.05
    x0b, x1b, y0b, y1b = -54.6 + ex, 54.6 - ex, -39.6 + ex, 39.6 - ex
    for l in range(4):
        mark_rect(blocked[l], XMIN, x0b, YMIN, YMAX)
        mark_rect(blocked[l], x1b, XMAX, YMIN, YMAX)
        mark_rect(blocked[l], XMIN, XMAX, YMIN, y0b)
        mark_rect(blocked[l], XMIN, XMAX, y1b, YMAX)
    mark_rect(viaok, XMIN, XMIN + 0.85, YMIN, YMAX)
    mark_rect(viaok, XMAX - 0.85, XMAX, YMIN, YMAX)
    mark_rect(viaok, XMIN, XMAX, YMIN, YMIN + 0.85)
    mark_rect(viaok, XMIN, XMAX, YMAX - 0.85, YMAX)
    for p in pads:
        is_gnd = p['net'] == 'GND'
        same = (p['net'] == netname)
        if p['drilled']:
            m = max(MH + p['dr'] / 2, MV if not same else 0.05)
            mark_rect(viaok, p['x0'] - m, p['x1'] + m, p['y0'] - m, p['y1'] + m)
        else:
            m = 0.05 if same else MV
            mark_rect(viaok, p['x0'] - m, p['x1'] + m, p['y0'] - m, p['y1'] + m)
        for l in p['layers']:
            li = LAYERS.index(l)
            if same or (ground_route and is_gnd):
                continue
            mark_rect(blocked[li], p['x0'] - M, p['x1'] + M, p['y0'] - M, p['y1'] + M)
    for t in tracks:
        is_gnd = t['net'] == 'GND'
        same = (t['net'] == netname)
        if not same and not (ground_route and is_gnd):
            mark_seg(blocked[LAYERS.index(t['layer'])], t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2 + M)
        if not same and not (ground_route and is_gnd):
            mark_seg(viaok, t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2 + MV)
    for v in vias:
        is_gnd = v['net'] == 'GND'
        same = (v['net'] == netname)
        if not same and not (ground_route and is_gnd):
            for l in range(4):
                mark_circle(blocked[l], v['x'], v['y'], v['r'] + M)
            mark_circle(viaok, v['x'], v['y'], v['r'] + MV)
        else:
            # same-net / GND via: only hole-to-hole for via placement
            mark_circle(viaok, v['x'], v['y'], v['dr'] / 2 + VIA_DRILL / 2 + 0.25 + 0.05)
    return blocked, viaok, pads

def free_node(pads, netname, pad):
    """find nearest free grid node inside pad bbox (pads of netname excluded from blocks)."""
    # caller checks blocked via arriving masks; here just list candidate nodes sorted by dist to pad center
    cands = []
    for i in range(max(0, int(math.floor((pad['x0'] - XMIN) / G))), min(NX - 1, int(math.ceil((pad['x1'] - XMIN) / G))) + 1):
        for j in range(max(0, int(math.floor((pad['y0'] - YMIN) / G))), min(NY - 1, int(math.ceil((pad['y1'] - YMIN) / G))) + 1):
            x, y = grid_xy(i, j)
            if pad['x0'] - 0.01 <= x <= pad['x1'] + 0.01 and pad['y0'] - 0.01 <= y <= pad['y1'] + 0.01:
                cands.append(((x - pad['x']) ** 2 + (y - pad['y']) ** 2, i, j))
    cands.sort()
    return [(i, j) for _, i, j in cands]

def astar(blocked, viaok, start_ij, goal_ij, layer_costs=(1.0, 1.0, 1.0, 2.5),
          start_layers=(0,), goal_layers=(0,)):
    sx, sy = start_ij; gx, gy = goal_ij
    def h(i, j):
        dx = abs(i - gx); dy = abs(j - gy)
        return max(dx, dy) + 0.4142 * min(dx, dy)
    start_states = {(sx, sy, l) for l in start_layers}
    # goals: only on allowed goal layers (default F.Cu)
    goals = {(gx, gy, l) for l in goal_layers}
    best = {s: 0.0 for s in start_states}
    prev = {}
    pq = [(h(sx, sy), 0.0, s) for s in start_states]
    heapq.heapify(pq)
    dirs = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
            (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
    goal_hit = None
    while pq:
        f, g, state = heapq.heappop(pq)
        if g > best.get(state, 1e18) + 1e-9:
            continue
        i, j, l = state
        if state in goals:
            goal_hit = state
            break
        base = j * NX + i
        for di, dj, dc in dirs:
            ni, nj = i + di, j + dj
            if not inside(ni, nj):
                continue
            # corner cutting check for diagonal
            if di and dj:
                if blocked[l][j * NX + ni] or blocked[l][nj * NX + i]:
                    continue
            if blocked[l][nj * NX + ni]:
                continue
            ng = g + dc * layer_costs[l]
            ns = (ni, nj, l)
            if ng < best.get(ns, 1e18):
                best[ns] = ng; prev[ns] = state
                heapq.heappush(pq, (ng + h(ni, nj), ng, ns))
        if not viaok[base]:
            for nl in range(4):
                if nl == l:
                    continue
                if blocked[nl][base]:
                    continue
                ng = g + 16.0
                ns = (i, j, nl)
                if ng < best.get(ns, 1e18):
                    best[ns] = ng; prev[ns] = state
                    heapq.heappush(pq, (ng + h(i, j), ng, ns))
    if goal_hit is None:
        return None
    path = [goal_hit]
    while path[-1] not in start_states:
        path.append(prev[path[-1]])
    path.reverse()
    return path

def add_path(board, netname, path, start_pad, goal_pad, width=ROUTE_W,
             via_pad_start=False, via_pad_goal=False, pad_via_d=0.4, pad_via_drill=0.2):
    net = board.FindNet(netname)
    b = board
    def mk_track(x1, y1, x2, y2, layer):
        if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
            return
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(FromMM(PAGE_CX + x1), FromMM(PAGE_CY - y1)))
        t.SetEnd(pcbnew.VECTOR2I(FromMM(PAGE_CX + x2), FromMM(PAGE_CY - y2)))
        t.SetWidth(FromMM(width)); t.SetLayer(layer); t.SetNet(net)
        b.Add(t)
    def mk_via(x, y, d=VIA_D, dr=VIA_DRILL):
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pcbnew.VECTOR2I(FromMM(PAGE_CX + x), FromMM(PAGE_CY - y)))
        v.SetWidth(FromMM(d)); v.SetDrill(FromMM(dr))
        v.SetLayerPair(F_Cu, B_Cu); v.SetNet(net)
        b.Add(v)
    # build polyline pieces: stub start -> grid path runs (same layer) -> stub end
    pts = []
    for (i, j, l) in path:
        x, y = grid_xy(i, j)
        pts.append((round(x, 4), round(y, 4), l))
    # start connection to pad
    if via_pad_start and pts:
        mk_via(pts[0][0], pts[0][1], pad_via_d, pad_via_drill)
    elif start_pad is not None:
        mk_track(start_pad['x'], start_pad['y'], pts[0][0], pts[0][1], LAYERS[pts[0][2]])
    # walk & compress collinear same-layer runs
    idx = 0
    n = len(pts)
    while idx < n - 1:
        x0, y0, l0 = pts[idx]
        j = idx + 1
        # if next has different layer: via at current point
        if pts[j][2] != l0:
            mk_via(x0, y0)
            idx += 1
            continue
        # extend while same layer and same direction
        dx1 = round((pts[j][0] - x0) / G); dy1 = round((pts[j][1] - y0) / G)
        k = j
        while k + 1 < n and pts[k + 1][2] == l0:
            dx2 = round((pts[k + 1][0] - pts[k][0]) / G); dy2 = round((pts[k + 1][1] - pts[k][1]) / G)
            if dx2 != dx1 or dy2 != dy1:
                break
            k += 1
        mk_track(x0, y0, pts[k][0], pts[k][1], LAYERS[l0])
        idx = k
    if goal_pad is not None and pts:
        if via_pad_goal:
            mk_via(pts[-1][0], pts[-1][1], pad_via_d, pad_via_drill)
        else:
            mk_track(pts[-1][0], pts[-1][1], goal_pad['x'], goal_pad['y'], LAYERS[pts[-1][2]])

def route_pair_inner(board, netname, refA, numA, start_xy, refB, numB, goal_xy):
    """Route two SMD pads on inner layers using 0.4/0.2 via-in-pad at both ends."""
    pads, tracks, vias = collect(board, netname)
    def getpad(ref, num):
        for p in pads:
            if p['ref'] == ref and p['num'] == num and p['net'] == netname:
                return p
        raise RuntimeError('pad not found %s.%s %s' % (ref, num, netname))
    pa = getpad(refA, numA); pb = getpad(refB, numB)
    t0 = time.time()
    blocked, viaok, pads2 = build_masks(board, netname, ground_route=False)
    si, sj = cell_of(start_xy[0], start_xy[1]); gi, gj = cell_of(goal_xy[0], goal_xy[1])
    # verify chosen cells are inside pads
    for tag, p, (x, y) in (('start', pa, grid_xy(si, sj)), ('goal', pb, grid_xy(gi, gj))):
        if not (p['x0'] <= x <= p['x1'] and p['y0'] <= y <= p['y1']):
            print('via-in-pad cell outside pad', netname, tag, x, y); return False
    path = astar(blocked, viaok, (si, sj), (gi, gj), start_layers=(1, 2), goal_layers=(1, 2))
    print(netname, 'INNER A* path', len(path) if path else None, 'time %.1fs' % (time.time() - t0), flush=True)
    if not path:
        return False
    add_path(board, netname, path, pa, pb, via_pad_start=True, via_pad_goal=True)
    return True

def add_via_at(board, netname, x, y, d=0.4, dr=0.2):
    net = board.FindNet(netname)
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(FromMM(PAGE_CX + x), FromMM(PAGE_CY - y)))
    v.SetWidth(FromMM(d)); v.SetDrill(FromMM(dr))
    v.SetLayerPair(F_Cu, B_Cu); v.SetNet(net)
    board.Add(v)

def add_f_poly(board, netname, pts, width=ROUTE_W):
    net = board.FindNet(netname)
    for k in range(len(pts) - 1):
        x1, y1 = pts[k]; x2, y2 = pts[k+1]
        if abs(x1-x2) < 1e-6 and abs(y1-y2) < 1e-6:
            continue
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(FromMM(PAGE_CX + x1), FromMM(PAGE_CY - y1)))
        t.SetEnd(pcbnew.VECTOR2I(FromMM(PAGE_CX + x2), FromMM(PAGE_CY - y2)))
        t.SetWidth(FromMM(width)); t.SetLayer(F_Cu); t.SetNet(net)
        board.Add(t)

def route_via_bridge(board, netname, refA, numA, viaA_xy, padA_inpad,
                     refB, numB, viaB_xy, padB_inpad, wayA=(), wayB=()):
    """Connect two pads by 0.4/0.2 vias + inner-layer A* route.
    via*_xy: grid-aligned via location; *_inpad True means via is inside the pad (no F stub)."""
    pads, tracks, vias = collect(board, netname)
    def getpad(ref, num):
        for p in pads:
            if p['ref'] == ref and p['num'] == num and p['net'] == netname:
                return p
        raise RuntimeError('pad not found %s.%s %s' % (ref, num, netname))
    pa = getpad(refA, numA); pb = getpad(refB, numB)
    t0 = time.time()
    blocked, viaok, pads2 = build_masks(board, netname, ground_route=False)
    ai, aj = cell_of(viaA_xy[0], viaA_xy[1]); bi, bj = cell_of(viaB_xy[0], viaB_xy[1])
    ax, ay = grid_xy(ai, aj); bx, by = grid_xy(bi, bj)
    for tag, p, x, y, inp in (('A', pa, ax, ay, padA_inpad), ('B', pb, bx, by, padB_inpad)):
        if inp and not (p['x0'] <= x <= p['x1'] and p['y0'] <= y <= p['y1']):
            print('via-in-pad cell outside pad', netname, tag, x, y); return False
    sl = [l for l in (1, 2, 3) if not blocked[l][aj * NX + ai]]
    gl = [l for l in (1, 2, 3) if not blocked[l][bj * NX + bi]]
    if not sl or not gl:
        print('no free inner layer at via', netname, sl, gl); return False
    path = astar(blocked, viaok, (ai, aj), (bi, bj), start_layers=tuple(sl), goal_layers=tuple(gl))
    print(netname, 'BRIDGE A* path', len(path) if path else None, 'time %.1fs' % (time.time() - t0),
          'sl', sl, 'gl', gl, flush=True)
    if not path:
        return False
    # vias
    add_via_at(board, netname, ax, ay)
    add_via_at(board, netname, bx, by)
    # F stubs where via is not in pad
    if not padA_inpad:
        add_f_poly(board, netname, [(pa['x'], pa['y'])] + list(wayA) + [(ax, ay)])
    if not padB_inpad:
        add_f_poly(board, netname, [(pb['x'], pb['y'])] + list(wayB) + [(bx, by)])
    # inner tracks
    add_path(board, netname, path, None, None)
    return True

def route_pair(board, netname, refA, numA, refB, numB, via_prefer_inner=True):
    pads, tracks, vias = collect(board, netname)
    def getpad(ref, num):
        for p in pads:
            if p['ref'] == ref and p['num'] == num and p['net'] == netname:
                return p
        raise RuntimeError('pad not found %s.%s %s' % (ref, num, netname))
    pa = getpad(refA, numA); pb = getpad(refB, numB)
    t0 = time.time()
    blocked, viaok, pads2 = build_masks(board, netname, ground_route=False)
    ca = free_node(pads2, netname, pa); cb = free_node(pads2, netname, pb)
    start = goal = None
    for i, j in ca:
        if not blocked[0][j * NX + i]:
            start = (i, j); break
    for i, j in cb:
        if not blocked[0][j * NX + i]:
            goal = (i, j); break
    if start is None or goal is None:
        print('no start/goal cell', netname, len(ca), len(cb)); return False
    path = astar(blocked, viaok, start, goal)
    print(netname, 'A* states', 'path', len(path) if path else None, 'time %.1fs' % (time.time() - t0), flush=True)
    if not path:
        return False
    add_path(board, netname, path, pa, pb)
    return True

def via_safe_mask(board, netname, via_d=0.4, via_drill=0.2):
    """cells where a via of given size clears all other-net copper and all holes."""
    pads, tracks, vias = collect(board, netname)
    arr = bytearray(NX * NY)
    R = via_d / 2 + CLR + 0.03
    e = 0.5 + via_d / 2 + 0.05
    mark_rect(arr, XMIN, -54.6 + e, YMIN, YMAX)
    mark_rect(arr, 54.6 - e, XMAX, YMIN, YMAX)
    mark_rect(arr, XMIN, XMAX, YMIN, -39.6 + e)
    mark_rect(arr, XMIN, XMAX, 39.6 - e, YMAX)
    for p in pads:
        if p['net'] == netname:
            continue
        mark_rect(arr, p['x0'] - R, p['x1'] + R, p['y0'] - R, p['y1'] + R)
    for t in tracks:
        if t['net'] == netname:
            continue
        mark_seg(arr, t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2 + R)
    for v in vias:
        if v['net'] == netname:
            continue
        mark_circle(arr, v['x'], v['y'], v['r'] + R)
    # hole-to-hole all holes (including same-net)
    for v in vias:
        mark_circle(arr, v['x'], v['y'], v['dr'] / 2 + via_drill / 2 + 0.25 + 0.02)
    for p in pads:
        if p['drilled']:
            mark_circle(arr, p['x'], p['y'], p['dr'] / 2 + via_drill / 2 + 0.25 + 0.02)
    return arr

def mark_rect_precise(arr, x0, x1, y0, y1, r):
    i0 = max(0, int(math.floor((x0 - r - XMIN) / G))); i1 = min(NX - 1, int(math.ceil((x1 + r - XMIN) / G)))
    j0 = max(0, int(math.floor((y0 - r - YMIN) / G))); j1 = min(NY - 1, int(math.ceil((y1 + r - YMIN) / G)))
    r2 = r * r
    for j in range(j0, j1 + 1):
        y = YMIN + j * G; base = j * NX
        for i in range(i0, i1 + 1):
            x = XMIN + i * G
            dx = max(x0 - x, 0.0, x - x1); dy = max(y0 - y, 0.0, y - y1)
            if dx * dx + dy * dy < r2:
                arr[base + i] = 1

def build_f_mask_exact(board, netname, width=ROUTE_W, slack=0.005):
    """Precise F.Cu trace-center blocked mask (exact distances, small margin) for tight QFN escape."""
    pads, tracks, vias = collect(board, netname)
    arr = bytearray(NX * NY)
    Mx = CLR + width / 2 + slack
    ex = 0.5 + width / 2 + slack
    mark_rect(arr, XMIN, -54.6 + ex, YMIN, YMAX)
    mark_rect(arr, 54.6 - ex, XMAX, YMIN, YMAX)
    mark_rect(arr, XMIN, XMAX, YMIN, -39.6 + ex)
    mark_rect(arr, XMIN, XMAX, 39.6 - ex, YMAX)
    for p in pads:
        if p['net'] == netname:
            continue
        if F_Cu in p['layers']:
            mark_rect_precise(arr, p['x0'], p['x1'], p['y0'], p['y1'], Mx)
    for t in tracks:
        if t['net'] == netname or t['layer'] != F_Cu:
            continue
        mark_seg(arr, t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2 + Mx)
    for v in vias:
        if v['net'] == netname:
            continue
        mark_circle(arr, v['x'], v['y'], v['r'] + Mx)
    return arr

def route_gnd_pads(board, targets=(('U5', '5'), ('U5', '10'), ('U5', '20'))):
    """Route isolated GND SMD pads on F.Cu to nearest via-safe cell with a 0.4/0.2 via."""
    pads, tracks, vias = collect(board, 'GND')
    blocked = [build_f_mask_exact(board, 'GND'), None, None, None]
    vs = via_safe_mask(board, 'GND')
    added = []
    for ref, num in targets:
        pad = next((p for p in pads if p['ref'] == ref and p['num'] == num and p['net'] == 'GND'), None)
        if pad is None:
            print('GND pad not found', ref, num); continue
        ca = free_node(pads, 'GND', pad)
        start = next(((i, j) for i, j in ca if not blocked[0][j * NX + i]), None)
        if start is None:
            print('no F cell for GND pad', ref, num); continue
        # BFS on F.Cu to nearest via-safe cell outside any pad
        from collections import deque
        q = deque([start]); par = {start: None}; hit = None
        while q:
            i, j = q.popleft()
            if not vs[j * NX + i]:
                x, y = grid_xy(i, j)
                inpad = any(p['x0'] - 0.02 <= x <= p['x1'] + 0.02 and p['y0'] - 0.02 <= y <= p['y1'] + 0.02 for p in pads)
                if not inpad:
                    hit = (i, j); break
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ni, nj = i + di, j + dj
                if inside(ni, nj) and not blocked[0][nj * NX + ni] and (ni, nj) not in par:
                    par[(ni, nj)] = (i, j); q.append((ni, nj))
        if hit is None:
            print('no GND via target reachable', ref, num); continue
        # reconstruct path
        cells = []; cur = hit
        while cur is not None:
            cells.append(cur); cur = par[cur]
        cells.reverse()
        pts = [grid_xy(i, j) for i, j in cells]
        # collapse collinear
        poly = [pts[0]]
        for k in range(1, len(pts) - 1):
            dx1 = round((pts[k][0] - pts[k-1][0]) / G); dy1 = round((pts[k][1] - pts[k-1][1]) / G)
            dx2 = round((pts[k+1][0] - pts[k][0]) / G); dy2 = round((pts[k+1][1] - pts[k][1]) / G)
            if dx1 != dx2 or dy1 != dy2:
                poly.append(pts[k])
        if len(pts) > 1:
            poly.append(pts[-1])
        add_f_poly(board, 'GND', [(pad['x'], pad['y'])] + poly)
        add_via_at(board, 'GND', pts[-1][0], pts[-1][1], 0.4, 0.2)
        added.append((ref, num, round(pad['x'], 2), round(pad['y'], 2), round(pts[-1][0], 2), round(pts[-1][1], 2), len(cells)))
    print('GND pad fanout:', added)

def route_u5_gnd_to_ep(board):
    """U5 QFN pins 5/10/20 are trapped; tie each to GND exposed pad 21 with 0.1 mm F.Cu traces."""
    add_f_poly(board, 'GND', [(36.15, -22.3), (36.56, -22.26), (36.84, -22.26)], width=0.1)
    add_f_poly(board, 'GND', [(38.4, -22.95), (38.36, -22.5), (38.36, -22.15)], width=0.1)
    add_f_poly(board, 'GND', [(36.8, -20.05), (36.83, -20.45), (36.83, -20.85)], width=0.1)
    print('U5 GND pins 5/10/20 tied to EP pad 21')

def hide_fp_text(board):
    n = 0
    for fp in board.GetFootprints():
        try:
            fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
        except Exception:
            pass
        for it in fp.GraphicalItems():
            try:
                if it.GetClass() in ('PCB_TEXT', 'PCB_TEXTBOX'):
                    lay = it.GetLayer()
                    if lay == pcbnew.F_SilkS:
                        it.SetLayer(pcbnew.F_Fab)
                    elif lay == pcbnew.B_SilkS:
                        it.SetLayer(pcbnew.B_Fab)
                    it.SetVisible(False); n += 1
            except Exception:
                pass
    print('hidden footprint texts', n)

def stitch_gnd_islands(board, margin=0.55, ring=0.10, via_d=0.6, via_drill=0.3):
    """Add one GND via to every F.Cu GND pour island that has no GND via / PTH."""
    gnd = board.FindNet('GND')
    rects = []; segs = []; circs = []; soft = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            bb = pad.GetBoundingBox(); net = pad.GetNetname()
            dx, dy = pad.GetDrillSize().x, pad.GetDrillSize().y
            drilled = dx > 0 or dy > 0
            if net == 'GND':
                if not drilled:
                    soft.append((bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
                else:
                    m = max(margin, max(dx, dy) / 2e6 + via_drill / 2 + 0.25 + 0.03)
                    rects.append((bb.GetLeft() - FromMM(m), bb.GetTop() - FromMM(m),
                                  bb.GetRight() + FromMM(m), bb.GetBottom() + FromMM(m)))
                continue
            m = margin
            if drilled:
                m = max(m, max(dx, dy) / 2e6 + via_drill / 2 + 0.25 + 0.03)
            rects.append((bb.GetLeft() - FromMM(m), bb.GetTop() - FromMM(m),
                          bb.GetRight() + FromMM(m), bb.GetBottom() + FromMM(m)))
    for t in board.GetTracks():
        if t.GetNetname() == 'GND':
            if t.GetClass() == 'PCB_VIA':
                p = t.GetPosition(); circs.append((p.x, p.y, FromMM(margin)))
            continue
        if t.GetClass() == 'PCB_VIA':
            p = t.GetPosition()
            r = FromMM(t.GetWidth(F_Cu) / 2e6 + margin)
            circs.append((p.x, p.y, r))
        else:
            s0, e0 = t.GetStart(), t.GetEnd()
            r = FromMM(t.GetWidth() / 2e6 + margin)
            segs.append((s0.x, s0.y, e0.x, e0.y, r, min(s0.x, e0.x) - r, min(s0.y, e0.y) - r,
                         max(s0.x, e0.x) + r, max(s0.y, e0.y) + r))
    def is_blocked(px, py):
        for l, t, r, bo in rects:
            if l <= px <= r and t <= py <= bo:
                return True
        for cx, cy, r in circs:
            if (px - cx) ** 2 + (py - cy) ** 2 <= r * r:
                return True
        for x1, y1, x2, y2, r, l, t, rr, bo in segs:
            if l <= px <= rr and t <= py <= bo:
                if seg_dist2(px, py, x1, y1, x2, y2) <= r * r:
                    return True
        return False
    gnd_vias = [t.GetPosition() for t in board.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() == 'GND']
    pth_gnd = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() == 'GND' and (pad.GetDrillSize().x > 0 or pad.GetDrillSize().y > 0):
                pth_gnd.append(pad.GetPosition())
    zfcu = [z for z in board.Zones() if board.GetLayerName(z.GetLayer()) == 'F.Cu' and z.GetNetname() == 'GND'][0]
    ps = zfcu.GetFilledPolysList(F_Cu)
    step = FromMM(0.15)
    added = 0
    for i in range(ps.OutlineCount()):
        o = ps.COutline(i)
        if any(o.PointInside(vp) for vp in gnd_vias):
            continue
        if any(o.PointInside(pp) for pp in pth_gnd):
            continue
        bb = o.BBox(); x0, x1 = bb.GetLeft(), bb.GetRight(); y0, y1 = bb.GetTop(), bb.GetBottom()
        nx = max(1, int((x1 - x0) / step)); ny = max(1, int((y1 - y0) / step))
        best = None; best_score = -10**18
        for ix in range(nx + 1):
            px = x0 + int((x1 - x0) * ix / nx)
            for iy in range(ny + 1):
                py = y0 + int((y1 - y0) * iy / ny)
                pt = pcbnew.VECTOR2I(px, py)
                if not ps.Contains(pt, i, 0):
                    continue
                r = FromMM(ring)
                if not (ps.Contains(pcbnew.VECTOR2I(px + r, py), i, 0) and ps.Contains(pcbnew.VECTOR2I(px - r, py), i, 0)
                        and ps.Contains(pcbnew.VECTOR2I(px, py + r), i, 0) and ps.Contains(pcbnew.VECTOR2I(px, py - r), i, 0)):
                    continue
                if is_blocked(px, py):
                    continue
                lim_x = FromMM(54.6 - 0.5 - via_d / 2 - 0.05); lim_y = FromMM(39.6 - 0.5 - via_d / 2 - 0.05)
                if abs(px - FromMM(PAGE_CX)) > lim_x or abs(py - FromMM(PAGE_CY)) > lim_y:
                    continue
                sd = min((max(abs(px - (s[0] + s[2]) / 2) - (s[2] - s[0]) / 2,
                              abs(py - (s[1] + s[3]) / 2) - (s[3] - s[1]) / 2) for s in soft), default=FromMM(1.0))
                score = min(sd, FromMM(0.6)) + 0.001 * (ix % 3 + iy % 3)
                if score > best_score:
                    best_score = score; best = (px, py)
        if best is None:
            print('GND island SKIP(d=%.1f)' % via_d, i, round(x0 / 1e6 - PAGE_CX, 1), round(PAGE_CY - y0 / 1e6, 1),
                  'area', round(o.Area() / 1e12, 2))
        else:
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(best[0], best[1]))
            v.SetWidth(FromMM(via_d)); v.SetDrill(FromMM(via_drill))
            v.SetLayerPair(F_Cu, B_Cu); v.SetNet(gnd)
            board.Add(v); added += 1
            print('GND island via(d=%.1f)' % via_d, i, round(best[0] / 1e6 - PAGE_CX, 2), round(PAGE_CY - best[1] / 1e6, 2))
    print('GND island vias added (d=%.1f)' % via_d, added)

def find_gnd_fanout(board):
    """For isolated GND SMD pads (no F.Cu pour/via), route a 0.15 mm F.Cu stub to a valid GND via."""
    pads, tracks, vias = collect(board, 'GND')
    targets = [('U5', '5'), ('U5', '10'), ('U5', '20'), ('U6', '7'), ('C_SPK1', '2')]
    # build GND masks once (exclude GND copper from blocking, other nets block)
    blocked, viaok, pads2 = build_masks(board, 'GND', ground_route=True)
    # build obstacle list for direct line checks (other-net copper, all layers; GND copper allowed)
    obst = []  # (kind, data)
    for p in pads:
        if p['net'] == 'GND':
            continue
        obst.append(('r', (p['x0'], p['x1'], p['y0'], p['y1'], p['layers'], p['drilled'], p['dr'])))
    for t in tracks:
        if t['net'] == 'GND':
            continue
        obst.append(('s', (t['x1'], t['y1'], t['x2'], t['y2'], t['layer'], t['w'])))
    for v in vias:
        if v['net'] == 'GND':
            continue
        obst.append(('c', (v['x'], v['y'], v['r'])))
    holes = []
    for p in pads:
        if p['drilled']:
            holes.append((p['x0'], p['x1'], p['y0'], p['y1'], p['dr']))
    for v in vias:
        holes.append((v['x'] - v['dr'] / 2, v['x'] + v['dr'] / 2, v['y'] - v['dr'] / 2, v['y'] + v['dr'] / 2, v['dr']))

    def seg_clear(x1, y1, x2, y2):
        # trace 0.15 on F.Cu: clearance 0.2 to other-net copper; check other-net pads on F/all and tracks on F, vias all
        rr = ROUTE_W / 2 + CLR + 0.01
        for kind, d in obst:
            if kind == 'r':
                x0, x1r, y0, y1r, layers, drilled, dr = d
                if F_Cu not in layers:
                    continue
                # distance from segment to rect: sample min distance via closest point? use bbox expanded then check line along sampled pts
                # conservative: check distance from segment endpoints/samples to rect edges
                for k in range(0, 101):
                    t = k / 100.0; px = x1 + (x2 - x1) * t; py = y1 + (y2 - y1) * t
                    dx = max(x0 - px, 0, px - x1r); dy = max(y0 - py, 0, py - y1r)
                    if dx * dx + dy * dy < rr * rr:
                        return False
            elif kind == 's':
                sx1, sy1, sx2, sy2, sl, sw = d
                if sl != F_Cu:
                    continue
                if seg_dist2((x1 + x2) / 2, (y1 + y2) / 2, sx1, sy1, sx2, sy2) < 1e6:
                    pass
                # exact segment-segment clearance: sample 40 points on stub against track segment
                rad = sw / 2 + rr
                for k in range(0, 41):
                    t = k / 40.0; px = x1 + (x2 - x1) * t; py = y1 + (y2 - y1) * t
                    if seg_dist2(px, py, sx1, sy1, sx2, sy2) < rad * rad:
                        return False
            else:
                cx, cy, r = d
                if seg_dist2(cx, cy, x1, y1, x2, y2) < (r + rr) ** 2:
                    return False
        return True

    def via_clear(x, y):
        i, j = cell_of(x, y)
        if not inside(i, j):
            return False
        # via copper/clearance to other-net copper all layers
        for kind, d in obst:
            if kind == 'r':
                x0, x1r, y0, y1r, layers, drilled, dr = d
                dx = max(x0 - x, 0, x - x1r); dy = max(y0 - y, 0, y - y1r)
                if dx * dx + dy * dy < (VIA_D / 2 + CLR + 0.02) ** 2:
                    return False
                if drilled:
                    # hole clearance via drill radius 0.15 to hole edge >= 0.25; conservative: distance to pad center hole
                    # pad enlarged bbox already big enough; use extra hole vs pad bbox
                    dx = max(x0 - x, 0, x - x1r); dy = max(y0 - y, 0, y - y1r)
                    if dx * dx + dy * dy < (VIA_DRILL / 2 + CLR + 0.02) ** 2:
                        return False
            elif kind == 's':
                sx1, sy1, sx2, sy2, sl, sw = d
                if seg_dist2(x, y, sx1, sy1, sx2, sy2) < (sw / 2 + VIA_D / 2 + CLR + 0.02) ** 2:
                    return False
            else:
                cx, cy, r = d
                if (x - cx) ** 2 + (y - cy) ** 2 < (r + VIA_D / 2 + CLR + 0.02) ** 2:
                    return False
        for x0, x1r, y0, y1r, dr in holes:
            # approximate hole circle at bbox center? pad bbox may be big; use center of drill approx pad center not stored; use bbox shrink? skip extra, pad bbox check already above for other-net; for GND holes:
            pass
        for v in vias:
            if (x - v['x']) ** 2 + (y - v['y']) ** 2 < (v['dr'] / 2 + VIA_DRILL / 2 + 0.25 + 0.03) ** 2:
                return False
        # GND plated pads holes
        for p in pads:
            if p['drilled']:
                dx = max(p['x0'] - x, 0, x - p['x1']); dy = max(p['y0'] - y, 0, y - p['y1'])
                if dx * dx + dy * dy < (p['dr'] / 2 + VIA_DRILL / 2 + 0.25 + 0.03) ** 2:
                    return False
        if abs(x) > 54.0 - 0.85 or abs(y) > 39.0 - 0.85:
            return False
        return True

    added = []
    for ref, num in targets:
        pad = None
        for p in pads:
            if p['ref'] == ref and p['num'] == num:
                pad = p; break
        if pad is None:
            print('GND pad not found', ref, num); continue
        # skip if pad already in a pour island that contains a GND via or PTH (check via KiCad connectivity later)
        best = None
        # search candidate via positions in radial / grid rings up to 4.0 mm
        for rad in (0.8, 1.0, 1.2, 1.5, 1.8, 2.2, 2.6, 3.0, 3.6, 4.2):
            k = 24 if rad < 2.0 else 48
            for a in range(k):
                ang = 2 * math.pi * a / k
                vx = round(pad['x'] + rad * math.cos(ang), 3); vy = round(pad['y'] + rad * math.sin(ang), 3)
                if not via_clear(vx, vy):
                    continue
                if not seg_clear(pad['x'], pad['y'], vx, vy):
                    continue
                best = (vx, vy); break
            if best:
                break
        if not best:
            print('no GND via found near', ref, num, pad['x'], pad['y'])
            continue
        net = board.FindNet('GND')
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(FromMM(PAGE_CX + pad['x']), FromMM(PAGE_CY - pad['y'])))
        t.SetEnd(pcbnew.VECTOR2I(FromMM(PAGE_CX + best[0]), FromMM(PAGE_CY - best[1])))
        t.SetWidth(FromMM(0.15)); t.SetLayer(F_Cu); t.SetNet(net)
        board.Add(t)
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(FromMM(PAGE_CX + best[0]), FromMM(PAGE_CY - best[1])))
        v.SetWidth(FromMM(VIA_D)); v.SetDrill(FromMM(VIA_DRILL))
        v.SetLayerPair(F_Cu, B_Cu); v.SetNet(net)
        board.Add(v)
        added.append((ref, num, round(pad['x'], 2), round(pad['y'], 2), round(best[0], 2), round(best[1], 2)))
    print('GND fanout stubs added:', added)

def main():
    board = pcbnew.LoadBoard(PCB)
    board.BuildListOfNets()
    jobs = [
        ('12V_IN', 'C_FB_BB', '1', 'R_FB_BB1', '1'),
        ('BB_VCC', 'U4', '23', 'C_VCC_BB', '1'),
        ('AMP_INP_M', 'R_INP', '1', 'C_INP', '2'),
        ('BB_BIAS', 'U4', '24', 'C_BIAS_BB', '1'),
    ]
    for net, ra, na, rb, nb in jobs:
        if net == 'BB_VCC':
            ok = route_via_bridge(board, net, 'U4', '23', (35.0, 30.5), True,
                                  'C_VCC_BB', '1', (37.8, -14.0), True)
        elif net == 'BB_BIAS':
            ok = route_via_bridge(board, net, 'U4', '24', (36.3, 30.5), False,
                                  'C_BIAS_BB', '1', (34.1, -29.0), True,
                                  wayA=[(36.3, 31.12)])
        elif net == 'AMP_INP_M':
            ok = route_via_bridge(board, net, 'R_INP', '1', (2.4, 30.9), True,
                                  'C_INP', '2', (10.2, 29.0), False)
        else:
            ok = route_pair(board, net, ra, na, rb, nb)
        print('route', net, 'ok' if ok else 'FAILED', flush=True)
        pcbnew.SaveBoard(PCB, board)
    route_u5_gnd_to_ep(board)
    add_via_at(board, 'GND', 11.3, 30.6, 0.4, 0.2)  # via-in-pad C_SPK1.2 (isolated GND island 28)
    hide_fp_text(board)
    board.BuildListOfNets()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    stitch_gnd_islands(board, 0.55, 0.10, 0.6, 0.3)
    board.BuildListOfNets()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    stitch_gnd_islands(board, 0.45, 0.22, 0.4, 0.2)
    board.BuildListOfNets()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    stitch_gnd_islands(board, 0.41, 0.03, 0.4, 0.2)
    board.BuildListOfNets()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    b2 = pcbnew.LoadBoard(PCB); b2.BuildListOfNets(); pcbnew.ZONE_FILLER(b2).Fill(b2.Zones()); pcbnew.SaveBoard(PCB, b2)
    print('saved')

if __name__ == '__main__':
    main()
