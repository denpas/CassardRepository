"""Géométrie du cuivre, plans de masse et DRC à partir des listes de board.py"""
from shapely.geometry import Point, LineString, box, MultiPolygon
from shapely.ops import unary_union
import board as B

RES = B.RES

def pad_poly(p, expand=0.0):
    w, h = p["w"] + 2 * expand, p["h"] + 2 * expand
    if p["shape"] == "circle":
        return Point(p["x"], p["y"]).buffer(w / 2, RES)
    if p["shape"] == "oval":
        r = min(w, h) / 2
        if w >= h:
            ls = LineString([(p["x"] - w / 2 + r, p["y"]), (p["x"] + w / 2 - r, p["y"])])
        else:
            ls = LineString([(p["x"], p["y"] - h / 2 + r), (p["x"], p["y"] + h / 2 - r)])
        return ls.buffer(r, RES)
    b = box(p["x"] - w / 2, p["y"] - h / 2, p["x"] + w / 2, p["y"] + h / 2)
    if p["shape"] == "rrect":
        r = min(min(w, h) * 0.25, 1.0)
        return b.buffer(-r, RES).buffer(r, RES)
    return b

def trace_poly(t):
    return LineString(t["pts"]).buffer(t["w"] / 2, RES)

def via_poly(v, expand=0.0):
    return Point(v["x"], v["y"]).buffer(v["dia"] / 2 + expand, RES)

def drill_poly(d, x, y):
    if isinstance(d, tuple):
        dx, dy = d
        r = min(dx, dy) / 2
        if dx >= dy:
            return LineString([(x - dx / 2 + r, y), (x + dx / 2 - r, y)]).buffer(r, RES)
        return LineString([(x, y - dy / 2 + r), (x, y + dy / 2 - r)]).buffer(r, RES)
    return Point(x, y).buffer(d / 2, RES)

outline = box(0, 0, B.W, B.H)

def features(layer):
    out = []
    for p in B.pads:
        if p["smd"] and layer == "B":
            continue
        out.append((p["net"], pad_poly(p)))
    for t in B.traces:
        if t["layer"] == layer:
            out.append((t["net"], trace_poly(t)))
    for z in B.zones:
        if z["layer"] == layer:
            out.append((z["net"], z["poly"]))
    for v in B.vias:
        out.append((v["net"], via_poly(v)))
    return out

def make_pour(layer, net="GND"):
    feats = features(layer)
    area = outline.buffer(-B.EDGE_CLEAR)
    keep = [poly.buffer(B.CLEAR, RES) for n, poly in feats if n != net]
    for (x, y, d) in B.holes:
        keep.append(Point(x, y).buffer(B.HOLE_KEEPOUT, RES))
    for k in B.keepouts.get(layer, []):
        keep.append(k)
    therm = []
    for p in B.pads:
        if p["net"] == net and not p["smd"]:
            pp = pad_poly(p)
            if not isinstance(p["drill"], tuple) and p["drill"] >= 1.2:
                continue                       # bornier : liaison pleine au plan (fort courant)
            ring = pp.buffer(B.CLEAR, RES)
            keep.append(ring)
            sw = 0.5 if max(p["w"], p["h"]) < 2.2 else 1.0
            L = max(p["w"], p["h"]) / 2 + B.CLEAR + 0.3
            spokes = unary_union([box(p["x"] - sw / 2, p["y"] - L, p["x"] + sw / 2, p["y"] + L),
                                  box(p["x"] - L, p["y"] - sw / 2, p["x"] + L, p["y"] + sw / 2)])
            therm.append(spokes.intersection(ring.buffer(0.05)))
    pour = area.difference(unary_union(keep))
    pour = unary_union([pour] + therm)
    others = unary_union([poly.buffer(B.CLEAR, RES) for n, poly in feats if n != net])
    pour = pour.difference(others)
    gnd_cu = unary_union([poly for n, poly in feats if n == net])
    polys = list(pour.geoms) if isinstance(pour, MultiPolygon) else [pour]
    kept = [g for g in polys if g.area > 0.5 and g.intersects(gnd_cu)]
    return unary_union(kept)

_cache = {}
def copper(layer):
    if layer not in _cache:
        _cache[layer] = (features(layer), make_pour(layer))
    return _cache[layer]

def drc(verbose=True):
    import networkx_lite as nx
    errors = []
    layer_items = {}
    for L in ("F", "B"):
        feats, pour = copper(L)
        items = feats + [("GND", pour)]
        layer_items[L] = items
        bynet = {}
        for n, p in items:
            bynet.setdefault(n, []).append(p)
        un = {n: unary_union(v) for n, v in bynet.items()}
        nets = list(un)
        for i in range(len(nets)):
            for j in range(i + 1, len(nets)):
                if un[nets[i]].distance(un[nets[j]]) < B.MIN_CLEAR - 1e-6:
                    d = un[nets[i]].distance(un[nets[j]])
                    errors.append(f"[{L}] isolement {nets[i]} / {nets[j]} = {d:.3f} mm")
        allcu = unary_union([p for _, p in items])
        if not outline.buffer(-B.EDGE_CLEAR + 0.05).contains(allcu):
            errors.append(f"[{L}] cuivre trop près du bord")
        for (x, y, d) in B.holes:
            if allcu.distance(Point(x, y)) < d / 2 + 0.4:
                errors.append(f"[{L}] cuivre trop près du trou ({x},{y})")
    g = nx.Graph()
    nodes = []
    for L, items in layer_items.items():
        for k, (n, p) in enumerate(items):
            polys = list(p.geoms) if isinstance(p, MultiPolygon) else [p]
            for m, pp in enumerate(polys):
                nid = (L, k, m)
                nodes.append((nid, n, pp))
                g.add(nid)
    from shapely.strtree import STRtree
    for L in ("F", "B"):
        sub = [(i, n, pp) for i, n, pp in nodes if i[0] == L]
        tree = STRtree([pp for _, _, pp in sub])
        for a, (ia, na, pa) in enumerate(sub):
            for b in tree.query(pa):
                ib, nb, pb = sub[b]
                if b > a and na == nb and pa.intersects(pb):
                    g.link(ia, ib)
    drills = [(p["net"], Point(p["x"], p["y"])) for p in B.pads if not p["smd"]] + \
             [(v["net"], Point(v["x"], v["y"])) for v in B.vias]
    for n, pt in drills:
        ids = [i for i, nn, pp in nodes if nn == n and pp.contains(pt)]
        for x in ids[1:]:
            g.link(ids[0], x)
    for net in sorted(set(n for _, n, _ in nodes)):
        if net.startswith("NC_"):
            continue
        ids = [i for i, n, _ in nodes if n == net]
        comps = g.components(ids)
        if len(comps) > 1:
            errors.append(f"net {net} non connecté : {len(comps)} groupes")
    if verbose:
        print("DRC :", "OK" if not errors else f"{len(errors)} erreur(s)")
        for e in errors:
            print("  -", e)
    return errors
