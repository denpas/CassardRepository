"""Écriture des Gerber RS-274X (X2) + Excellon à partir de board.py"""
import os, datetime
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import board as B
import engine as E

NAME = "Carte_Propulsion"
REV = "1.0"
OUT = os.path.join(os.path.dirname(__file__), "..", "fabrication", "gerber")
FONT = FontProperties(family="DejaVu Sans", weight="bold")

# ------------------------------------------------------------- texte
def text_poly(s, x, y, size=1.1, rot=0, anchor="c", mirror=False):
    tp = TextPath((0, 0), s, size=size, prop=FONT)
    rings = [Polygon(r) for r in tp.to_polygons() if len(r) >= 3]
    g = Polygon()
    for r in rings:
        if r.is_valid and r.area > 0:
            g = g.symmetric_difference(r)
    g = g.buffer(0.035, 4)                 # traits >= 0,15 mm (minimum des fabricants)
    minx, miny, maxx, maxy = g.bounds
    cx = {"c": (minx + maxx) / 2, "l": minx, "r": maxx}[anchor]
    g = affinity.translate(g, -cx, -(miny + maxy) / 2)
    if mirror:
        g = affinity.scale(g, -1, 1, origin=(0, 0))
    g = affinity.rotate(g, rot, origin=(0, 0))
    return affinity.translate(g, x, y)

def line(*pts, w=0.16):
    return LineString(pts).buffer(w / 2, 8)

def rect_outline(x0, y0, x1, y1, w=0.16):
    return line((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0), w=w)

# ------------------------------------------------------------- sérigraphie
# corps des composants (contours de fabrication KiCad, en repère composant)
BODY = {"TO-263-7_TabPin4": (-4.625, -5.0, 5.625, 5.0), "TO-263-5_TabPin3": (-4.625, -5.0, 5.625, 5.0),
        "TO-252-2": (-3.11, -3.25, 4.11, 3.25), "SOIC-14_3.9x8.7mm_P1.27mm": (-1.95, -4.325, 1.95, 4.325),
        "D_SMC": (-3.55, -3.1, 3.55, 3.1), "L_Bourns_SRR1260": (-6.25, -6.25, 6.25, 6.25),
        "TerminalBlock_P5.08_1x02": (-2.54, -5.2, 7.62, 4.6),
        "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical": (-2.45, -2.35, 9.95, 3.4),
        "PinHeader_1x03_P2.54mm_Vertical": (-1.27, -1.27, 1.27, 6.35)}
CIRC = {"CP_Radial_D10.0mm_P5.00mm": (2.5, 5.0), "CP_Radial_D8.0mm_P3.50mm": (1.75, 4.0)}

def body_outline(pt):
    fp = pt["fp"]
    # origine de l'empreinte = position du pad 1 (connecteurs, condensateurs) ou centre (CMS)
    p1 = [p for p in B.pads if p["ref"] == pt["ref"] and p["num"] == "1"]
    ox, oy = (p1[0]["x"], p1[0]["y"]) if fp in CIRC or fp.startswith(("Terminal", "JST", "PinHeader")) else (pt["x"], pt["y"])
    if fp in CIRC:
        cx, r = CIRC[fp]
        x, y = B.xform(cx, 0, ox, oy, pt["rot"])
        return Point(x, y).buffer(r + 0.25, 48).exterior.buffer(0.08, 8)
    if fp not in BODY:
        return None
    x0, y0, x1, y1 = BODY[fp]
    pts = [B.xform(x, y, ox, oy, pt["rot"]) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))]
    return line(*pts)

def silk_top():
    s = []
    T = lambda *a, **k: s.append(text_poly(*a, **k))
    s.append(rect_outline(0.73, 0.4, 18.51, 43.18))                     # Arduino Nano
    T("ARDUINO NANO", 9.62, 30.5, 1.4, rot=90)
    T("USB", 9.62, 1.6, 1.1)
    T("1", 3.7, 40.2, 0.9)
    T("U1", 9.62, 41.6, 1.0)
    for pt in B.parts:
        o = body_outline(pt)
        if o is not None:
            s.append(o)
    T("Carte_Propulsion", 40.0, 32.0, 1.5)
    T(f"Rev {REV}  2026-10", 40.0, 29.8, 1.0)
    T("I2C 0x02", 40.0, 27.8, 1.0)
    # légendes des connecteurs
    T("+", 72.6, 40.0, 1.4); T("12V", 72.9, 37.45, 0.8); T("-", 72.6, 34.9, 1.4)
    T("MOTEUR GAUCHE", 38.5, 79.0, 0.9); T("MOTEUR DROIT", 66.5, 79.0, 0.9)
    T("SERVO", 69.0, 9.6, 0.9); T("S + -", 69.0, 3.9, 0.9)
    for x, lab in ((5.0, "GND"), (7.5, "5V"), (10.0, "SDA"), (12.5, "SCL")):
        T(lab, x, 63.4, 0.6)
    T("JP2", 15.0, 70.2, 0.8)
    for txt, x, y in (("U2", 25.0, 64.0), ("U3", 39.0, 64.0), ("U4", 53.0, 64.0), ("U5", 67.0, 64.0),
                      ("Q1", 63.0, 43.6), ("U7", 34.5, 21.4), ("J2", 38.5, 71.6), ("J3", 66.5, 71.6),
                      ("J4", 64.2, 6.5), ("J5", 2.0, 57.3), ("J1", 72.9, 43.0)):
        T(txt, x, y, 1.0)
    T("ERR", 4.4, 48.8, 0.8); T("OK", 10.4, 49.8, 0.8); T("PWR", 75.0, 9.0, 0.8)
    for pt in B.parts:
        if pt["ref"] in ("U1",):
            continue
        dx = None if pt["fp"] in ("TO-263-7_TabPin4", "TO-263-5_TabPin3", "TO-252-2", "TerminalBlock_P5.08_1x02",
                                  "PinHeader_1x03_P2.54mm_Vertical", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical") else (0, 0)
        if pt["fp"] in ("R_0603_1608Metric", "C_0603_1608Metric", "C_0805_2012Metric", "LED_0603_1608Metric",
                        "SolderJumper-2_P1.3mm_Open"):
            continue                                   # petits CMS : repères sur le plan d'assemblage
        if dx is None:
            continue
        T(pt["ref"], pt["x"], pt["y"], 1.0)
    return unary_union(s)

def silk_bottom():
    s = []
    T = lambda txt, x, y, size=1.0: s.append(text_poly(txt, x, y, size, mirror=True, anchor="c"))
    lines = [("Carte_Propulsion", 1.2), (f"Rev {REV} - 2026", 0.85), ("", 0),
             ("I2C esclave 0x02 (protocole Cassard)", 0.8), ("J1 : batterie 12 V, + en haut", 0.8),
             ("J2 / J3 : moteurs gauche / droit", 0.8), ("J4 : servo gouvernail S + -", 0.8),
             ("J5 : GND 5V SDA SCL", 0.8), ("JP2 : tirages I2C 4k7", 0.8),
             ("D3 OK = A2   D4 ERR = A1", 0.8), ("Mesure courant : G=A7 D=A6", 0.8)]
    y = 24.0
    for txt, sz in lines:
        if txt:
            T(txt, 50.0, y, sz)
        y -= 1.9
    return unary_union(s)

def mask_openings(layer):
    g = []
    for p in B.pads:
        if p["smd"] and layer == "B":
            continue
        g.append(E.pad_poly(p, 0.05))
    for x, y, d in B.holes:
        g.append(Point(x, y).buffer(d / 2 + 0.1, B.RES))
    return unary_union(g)

def paste():
    # pas de crème sur les ponts à souder : ils doivent rester ouverts après l'assemblage
    return unary_union([E.pad_poly(p) for p in B.pads if p["smd"] and not p["ref"].startswith("JP")])

def copper_geom(layer):
    feats, pour = E.copper(layer)
    return unary_union([p for _, p in feats] + [pour])

# ------------------------------------------------------------- writer
def fmt(v):
    return f"{int(round(v * 1e6))}"

def polys_of(g):
    if g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    return [p for p in getattr(g, "geoms", []) if isinstance(p, Polygon)]

def region(ring):
    c = list(ring.coords)
    out = ["G36*", f"X{fmt(c[0][0])}Y{fmt(c[0][1])}D02*"]
    for x, y in c[1:]:
        out.append(f"X{fmt(x)}Y{fmt(y)}D01*")
    out.append("G37*")
    return out

def write_gerber(fname, function, geom, polarity="Positive", outline=False):
    now = datetime.datetime(2026, 10, 31, 18, 0).isoformat()
    L = [f"%TF.GenerationSoftware,Claude,propulsion_gen,{REV}*%",
         f"%TF.CreationDate,{now}*%",
         f"%TF.ProjectId,{NAME},0001,rev{REV}*%",
         f"%TF.SameCoordinates,Original*%",
         f"%TF.FileFunction,{function}*%",
         f"%TF.FilePolarity,{polarity}*%",
         "%FSLAX46Y46*%", "%MOMM*%", "G04 Generated for Carte_Propulsion*",
         "%ADD10C,0.100000*%", "%LPD*%", "G01*", "D10*"]
    if outline:
        c = [(0, 0), (B.W, 0), (B.W, B.H), (0, B.H), (0, 0)]
        L.append(f"X{fmt(c[0][0])}Y{fmt(c[0][1])}D02*")
        for x, y in c[1:]:
            L.append(f"X{fmt(x)}Y{fmt(y)}D01*")
    else:
        ps = sorted(polys_of(geom), key=lambda p: -Polygon(p.exterior).area)
        for p in ps:
            p = p.simplify(0.002)
            L.append("%LPD*%")
            L += region(p.exterior)
            if p.interiors:
                L.append("%LPC*%")
                for r in p.interiors:
                    L += region(r)
        L.append("%LPD*%")
    L.append("M02*")
    with open(os.path.join(OUT, fname), "w") as f:
        f.write("\n".join(L) + "\n")

def write_drill(fname, items, plated):
    tools = {}
    for d, x, y, slot in items:
        tools.setdefault(d, []).append((x, y, slot))
    L = ["M48", f"; {NAME} rev {REV} - {'PTH' if plated else 'NPTH'}",
         "; FORMAT={-:-/ absolute / metric / decimal}",
         f"; #@! TF.FileFunction,{'Plated' if plated else 'NonPlated'},1,2,{'PTH' if plated else 'NPTH'}",
         "FMAT,2", "METRIC"]
    keys = sorted(tools)
    for i, d in enumerate(keys, 1):
        L.append(f"T{i}C{d:.3f}")
    L += ["%", "G90", "G05"]
    for i, d in enumerate(keys, 1):
        L.append(f"T{i}")
        for x, y, slot in tools[d]:
            if slot:
                (x1, y1), (x2, y2) = slot
                L.append(f"X{x1:.3f}Y{y1:.3f}G85X{x2:.3f}Y{y2:.3f}")
            else:
                L.append(f"X{x:.3f}Y{y:.3f}")
    L += ["T0", "M30"]
    with open(os.path.join(OUT, fname), "w") as f:
        f.write("\n".join(L) + "\n")

def drill_items():
    pth, npth = [], []
    for p in B.pads:
        if p["smd"]:
            continue
        d = p["drill"]
        if isinstance(d, tuple):
            dx, dy = d
            w = min(dx, dy); l = max(dx, dy) - w
            if dx >= dy:
                slot = ((p["x"] - l / 2, p["y"]), (p["x"] + l / 2, p["y"]))
            else:
                slot = ((p["x"], p["y"] - l / 2), (p["x"], p["y"] + l / 2))
            pth.append((w, p["x"], p["y"], slot))
        else:
            pth.append((d, p["x"], p["y"], None))
    for v in B.vias:
        pth.append((v["drill"], v["x"], v["y"], None))
    for x, y, d in B.holes:
        npth.append((d, x, y, None))
    return pth, npth

def build():
    os.makedirs(OUT, exist_ok=True)
    clip_top = E.outline.buffer(-0.2).difference(mask_openings("F").buffer(0.12))
    clip_bot = E.outline.buffer(-0.2).difference(mask_openings("B").buffer(0.12))
    st = silk_top().intersection(clip_top)
    sb = silk_bottom().intersection(clip_bot)
    write_gerber(f"{NAME}-F_Cu.gtl", "Copper,L1,Top", copper_geom("F"))
    write_gerber(f"{NAME}-B_Cu.gbl", "Copper,L2,Bot", copper_geom("B"))
    write_gerber(f"{NAME}-F_Mask.gts", "Soldermask,Top", mask_openings("F"), "Negative")
    write_gerber(f"{NAME}-B_Mask.gbs", "Soldermask,Bot", mask_openings("B"), "Negative")
    write_gerber(f"{NAME}-F_Paste.gtp", "Paste,Top", paste())
    write_gerber(f"{NAME}-F_Silkscreen.gto", "Legend,Top", st)
    write_gerber(f"{NAME}-B_Silkscreen.gbo", "Legend,Bot", sb)
    write_gerber(f"{NAME}-Edge_Cuts.gm1", "Profile,NP", None, outline=True)
    pth, npth = drill_items()
    write_drill(f"{NAME}-PTH.drl", pth, True)
    write_drill(f"{NAME}-NPTH.drl", npth, False)
    return st, sb

if __name__ == "__main__":
    build()
    print("\n".join(sorted(os.listdir(OUT))))
