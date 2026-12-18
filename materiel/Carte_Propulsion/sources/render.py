"""Rendus réalistes et plan d'assemblage à partir de la géométrie de board.py"""
import os, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch
from shapely.geometry import Point
from shapely.ops import unary_union
import board as B
import engine as E
import gerbers as G

# Documentation de la carte : docs/Carte_Propulsion à la racine du dépôt
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs", "Carte_Propulsion", "img")
os.makedirs(OUT, exist_ok=True)

def fill(ax, geom, **kw):
    gs = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    for g in gs:
        if g.is_empty or g.geom_type != "Polygon":
            continue
        verts, codes = [], []
        for ring in [g.exterior] + list(g.interiors):
            c = list(ring.coords)
            verts += c; codes += [Path.MOVETO] + [Path.LINETO] * (len(c) - 2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(verts, codes), **kw))

def setup(ax, mirror=False):
    ax.set_xlim((B.W + 1, -1) if mirror else (-1, B.W + 1)); ax.set_ylim(-3.6, B.H + 1)
    ax.set_aspect("equal"); ax.axis("off")

def realistic(side):
    L = "F" if side == "top" else "B"
    fig, ax = plt.subplots(figsize=(8, 8))
    setup(ax, mirror=(side == "bottom"))
    fill(ax, E.outline, fc="#0b5d2a", ec="none")
    cu = G.copper_geom(L)
    fill(ax, cu, fc="#2f8a4a", ec="none")
    mask = G.mask_openings(L)
    fill(ax, cu.intersection(mask), fc="#d4af37", ec="none")
    silk = G.silk_top() if side == "top" else G.silk_bottom()
    clip = E.outline.buffer(-0.2).difference(mask.buffer(0.12))
    fill(ax, silk.intersection(clip), fc="white", ec="none")
    holes = [E.drill_poly(p["drill"], p["x"], p["y"]) for p in B.pads if not p["smd"]]
    holes += [E.drill_poly(v["drill"], v["x"], v["y"]) for v in B.vias]
    holes += [Point(x, y).buffer(d / 2, 24) for x, y, d in B.holes]
    fill(ax, unary_union(holes), fc="#1a1a1a", ec="none")
    ax.set_title(f"Carte_Propulsion - face {'dessus' if side == 'top' else 'dessous'} "
                 f"(vue {'de dessus' if side == 'top' else 'de dessous'})", fontsize=9)
    ax.annotate("", xy=(0, -2.6), xytext=(B.W, -2.6), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(B.W / 2, -3.5, f"{B.W:.0f} x {B.H:.0f} mm", ha="center", fontsize=8)
    fig.savefig(os.path.join(OUT, f"pcb_{side}.png"), dpi=220, bbox_inches="tight")
    plt.close(fig)

def assembly():
    fig, ax = plt.subplots(figsize=(10, 10))
    setup(ax)
    fill(ax, E.outline, fc="#f4f4f4", ec="black", lw=1)
    for p in B.pads:
        fill(ax, E.pad_poly(p), fc="#c9a227" if p["smd"] else "#b0b0b0", ec="none")
    for x, y, d in B.holes:
        fill(ax, Point(x, y).buffer(d / 2, 32), fc="white", ec="black", lw=0.8)
    for pt in B.parts:
        o = G.body_outline(pt)
        if o is not None:
            fill(ax, o, fc="#9e1f1f", ec="none")
    ax.add_patch(matplotlib.patches.Rectangle((0.73, 0.0), 17.78, 43.18, fc="none", ec="#1f4e9e", lw=1.2, ls="--"))
    ax.text(9.6, 22, "U1  Arduino Nano\n(sur barrettes femelles)", rotation=90, ha="center", va="center",
            color="#1f4e9e", fontsize=8)
    for pt in B.parts:
        if pt["ref"] == "U1":
            continue
        big = pt["fp"].startswith(("TO-", "Terminal", "CP_", "L_", "D_SMC", "JST", "PinHeader", "SOIC"))
        dx, dy = {"U2": (-7, 2), "U3": (-7, 2), "U4": (-7, 2), "U5": (-7, 2), "Q1": (0, 5.6), "U7": (0, 7.6),
                  "J1": (-3.6, 3), "J2": (2.5, -3.5), "J3": (2.5, -3.5), "J4": (-2.4, 0), "J5": (-3.2, -2.6)}.get(pt["ref"], (0, 0))
        small = not big
        ax.text(pt["x"] + dx + (1.3 if small and pt["rot"] % 180 == 90 else 0),
                pt["y"] + dy + (1.0 if small and pt["rot"] % 180 == 0 else 0),
                pt["ref"], fontsize=8 if big else 5.5, ha="center", va="center", weight="bold")
    ax.set_title("Carte_Propulsion - plan d'assemblage, face composants", fontsize=10)
    fig.savefig(os.path.join(OUT, "assembly_top.png"), dpi=220, bbox_inches="tight")
    plt.close(fig)

if __name__ == "__main__":
    realistic("top"); realistic("bottom"); assembly()
    print(sorted(os.listdir(OUT)))
