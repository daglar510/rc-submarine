"""Route the cables of cable_spec.py so that no two connections touch each other or any part.

usage: python route_cables.py parts_mesh.json      (mesh exported from Fusion)
writes cable_routes.json next to this file."""
import heapq, json, math, os, sys, time
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
S = {'__file__': os.path.join(HERE, 'cable_spec.py')}
exec(open(os.path.join(HERE, 'cable_spec.py')).read(), S)
WIRES = {w[0]: w for w in S['WIRES']}

STEP = 0.7
LO = np.array([-21.7, -410.0, -17.0])
HI = np.array([21.7, -9.5, 21.7])
N = ((HI - LO) / STEP).astype(int) + 1
GAP_PART, GAP_WIRE, BORE = 0.2, 0.45, 22.0


def sample_tri(a, b, c, h=0.3):
    n = max(1, int(math.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / h)))
    i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
    k = i + j <= n
    u, v = i[k] / n, j[k] / n
    return a + np.outer(u, b - a) + np.outer(v, c - a)


def part_points(path):
    pts = []
    for m in json.load(open(path)):
        v = np.array(m['v']).reshape(-1, 3) * 10.0
        t = np.array(m['t']).reshape(-1, 3)
        p = np.vstack([sample_tri(v[a], v[b], v[c]) for a, b, c in t])
        p = p[(p[:, 1] < HI[1] + 3) & (p[:, 1] > LO[1] - 3)]
        if not len(p):
            continue
        pts.append(p)
        if m['name'].startswith(('Nut carrier', 'Syringe plunger', 'M5 nut')):      # they travel 45 mm
            pts += [p - [0, d, 0] for d in range(3, 46, 3)]
    p = np.vstack(pts)
    # thin out to one point per 0.25 mm cell
    _, keep = np.unique(np.round(p / 0.25).astype(np.int64), axis=0, return_index=True)
    return p[keep]


def densify(line, h=0.25):
    out = [np.array(line[0], float)]
    for a, b in zip(line[:-1], line[1:]):
        a, b = np.array(a, float), np.array(b, float)
        n = max(1, int(np.linalg.norm(b - a) / h))
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    return np.array(out)


axes = [LO[i] + STEP * np.arange(N[i]) for i in range(3)]
G = np.stack(np.meshgrid(*axes, indexing='ij'), -1).reshape(-1, 3)
RAD = np.hypot(G[:, 0], G[:, 2])
STRIDE = (N[1] * N[2], N[2], 1)
MOVES = [(dx * STRIDE[0] + dy * STRIDE[1] + dz, (dx, dy, dz), math.sqrt(dx * dx + dy * dy + dz * dz))
         for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) if dx or dy or dz]


def cell(p):
    return np.clip(np.round((np.array(p) - LO) / STEP).astype(int), 0, N - 1)


def flat(c):
    return int(c[0] * STRIDE[0] + c[1] * STRIDE[1] + c[2])


def mark(mask, pts, radius):
    """Block every grid cell closer than radius to any of the points."""
    lo, hi = cell(pts.min(0) - radius - STEP), cell(pts.max(0) + radius + STEP)
    ix = np.ix_(*[np.arange(lo[i], hi[i] + 1) for i in range(3)])
    sub = np.stack(np.meshgrid(*[axes[i][lo[i]:hi[i] + 1] for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
    d, _ = cKDTree(pts).query(sub, distance_upper_bound=radius)
    view = mask.reshape(tuple(N))
    view[ix] |= np.isfinite(d).reshape(tuple(hi - lo + 1))


def astar(blocked, start, goal):
    s, g = flat(cell(start)), flat(cell(goal))
    gc = cell(goal)
    best = {s: 0.0}
    came = {}
    heap = [(0.0, 0.0, s, tuple(cell(start)))]
    while heap:
        _, cost, node, c = heapq.heappop(heap)
        if node == g:
            path = [node]
            while node in came:
                node = came[node]
                path.append(node)
            return G[path[::-1]]
        if cost > best[node]:
            continue
        for off, (dx, dy, dz), w in MOVES:
            x, y, z = c[0] + dx, c[1] + dy, c[2] + dz
            if not (0 <= x < N[0] and 0 <= y < N[1] and 0 <= z < N[2]):
                continue
            nb = node + off
            if blocked[nb]:
                continue
            nc = cost + w
            if nc < best.get(nb, 1e18):
                best[nb] = nc
                came[nb] = node
                h = math.sqrt((x - gc[0]) ** 2 + (y - gc[1]) ** 2 + (z - gc[2]) ** 2)
                heapq.heappush(heap, (nc + 1.15 * h, nc, nb, (x, y, z)))
    return None


def clear(blocked, line):
    p = densify(line, 0.2)
    c = np.clip(np.round((p - LO) / STEP).astype(int), 0, N - 1)
    return not blocked[c[:, 0] * STRIDE[0] + c[:, 1] * STRIDE[1] + c[:, 2]].any()


def simplify(blocked, path):
    out, i = [path[0]], 0
    while i < len(path) - 1:
        j = min(len(path) - 1, i + 60)
        while j > i + 1 and not clear(blocked, [path[i], path[j]]):
            j -= 1
        out.append(path[j])
        i = j
    for _ in range(2):                       # round the corners where there is room
        sm = [out[0]]
        for a, b, c in zip(out[:-2], out[1:-1], out[2:]):
            la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b)
            p = b + (a - b) * min(0.3, 4 / max(la, 1e-9))
            q = b + (c - b) * min(0.3, 4 / max(lc, 1e-9))
            sm += [p, q] if clear(blocked, [p, q]) else [b]
        sm.append(out[-1])
        out = sm
    return out


def route_all(parts_tree_d, order):
    routes = {}
    for name in order:
        _, net, _, d, a, b = WIRES[name]
        r = d / 2
        blocked = (parts_tree_d < r + GAP_PART) | (RAD > BORE - r - 0.15)
        for end in (a[-1], b[-1]):           # the stub tips sit close to their own board or terminal
            near = np.zeros(len(G), bool)
            mark(near, np.array([end], float), 1.6)
            blocked &= ~near
        for other, onet, _, od, oa, ob in S['WIRES']:
            if onet == net:
                continue
            lines = [oa, ob] if other not in routes else [routes[other]]
            for ln in lines:
                mark(blocked, densify(ln), r + od / 2 + GAP_WIRE)
        t = time.time()
        for end in (a[-1], b[-1]):
            blocked[flat(cell(end))] = False
        path = astar(blocked, a[-1], b[-1])
        if path is None:
            print('  no path:', name, flush=True)
            return routes, name
        mid = simplify(blocked, np.vstack([a[-1], path, b[-1]]))
        routes[name] = [list(map(float, p)) for p in a] + [list(map(float, p)) for p in mid[1:-1]] + [list(map(float, p)) for p in b[::-1]]
        print('  routed %-26s %5.1f s' % (name, time.time() - t), flush=True)
    return routes, None


def seg_clearance(routes):
    """Smallest surface-to-surface distance between cables of different connections."""
    d = {n: densify(routes[n], 0.15) for n in routes}
    trees = {n: cKDTree(d[n]) for n in d}
    worst = []
    names = list(routes)
    for i, p in enumerate(names):
        for q in names[i + 1:]:
            if WIRES[p][1] == WIRES[q][1]:
                continue
            dist, _ = trees[q].query(d[p])
            worst.append((float(dist.min()) - (WIRES[p][3] + WIRES[q][3]) / 2, p, q))
    return sorted(worst)


def main():
    # stubs of different connections must not touch to begin with
    for i, w in enumerate(S['WIRES']):
        for v in S['WIRES'][i + 1:]:
            if w[1] == v[1]:
                continue
            for s1 in (w[4], w[5]):
                for s2 in (v[4], v[5]):
                    gap = cKDTree(densify(s2)).query(densify(s1))[0].min() - (w[3] + v[3]) / 2
                    if gap < 0.05:
                        print('ends too close:', w[0], '|', v[0], round(float(gap), 2))
    p = part_points(sys.argv[1])
    print(len(p), 'part points;', len(G), 'grid cells', flush=True)
    dist, _ = cKDTree(p).query(G, distance_upper_bound=3.0, workers=-1)
    order = [w[0] for w in S['WIRES']]
    for attempt in range(8):
        print('attempt', attempt + 1, flush=True)
        routes, failed = route_all(dist, order)
        if failed is None:
            break
        order.remove(failed)
        order.insert(max(0, attempt // 3), failed)
    else:
        sys.exit('could not route everything')
    json.dump(routes, open(os.path.join(HERE, 'cable_routes.json'), 'w'))
    print('smallest gaps between cables (mm):')
    for gap, a, b in seg_clearance(routes)[:5]:
        print('  %.2f  %s | %s' % (gap, a, b))


main()
