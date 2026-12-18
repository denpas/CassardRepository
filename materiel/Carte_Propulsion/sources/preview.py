"""Aperçu de travail : cuivre dessus (rouge) / dessous (bleu), repères et nets"""
import sys, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import board as B
import engine as E

def draw(ax, geom, **kw):
    gs = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    for g in gs:
        if g.is_empty or g.geom_type != "Polygon":
            continue
        x, y = g.exterior.xy; ax.fill(x, y, **kw)
        for i in g.interiors:
            x, y = i.xy; ax.fill(x, y, color="white")

zoom = [float(v) for v in sys.argv[2].split(",")] if len(sys.argv) > 2 else None
fig, axs = plt.subplots(1, 2, figsize=(22, 11) if not zoom else (24, 24 * (zoom[3] - zoom[2]) / (2 * (zoom[1] - zoom[0]))))
for ax, L, col in ((axs[0], "F", "#c83737"), (axs[1], "B", "#3770c8")):
    feats, pour = E.copper(L)
    draw(ax, pour, color=col, alpha=0.25, lw=0)
    for n, p in feats:
        draw(ax, p, color=col if n != "GND" else "#555", alpha=0.85, lw=0)
    for p in B.pads:
        if not p["smd"]:
            draw(ax, E.drill_poly(p["drill"], p["x"], p["y"]), color="k")
    for v in B.vias:
        draw(ax, E.drill_poly(v["drill"], v["x"], v["y"]), color="k")
    for x, y, d in B.holes:
        draw(ax, E.drill_poly(d, x, y), color="k")
    if L == "F":
        for pt in B.parts:
            ax.text(pt["x"], pt["y"], pt["ref"], fontsize=7 if not zoom else 11, ha="center", color="navy", weight="bold")
    for t in B.traces:
        if t["layer"] == L and t["w"] <= 0.5:
            x, y = t["pts"][len(t["pts"]) // 2]
            ax.text(x, y, t["net"], fontsize=4 if not zoom else 7, color="k")
    ax.plot([0, B.W, B.W, 0, 0], [0, 0, B.H, B.H, 0], "k-")
    ax.set_aspect("equal"); ax.set_title(L); ax.grid(True, lw=0.3)
    step = 5 if not zoom else 1
    ax.set_xticks(range(0, int(B.W) + 1, step)); ax.set_yticks(range(0, int(B.H) + 1, step))
    if zoom:
        ax.set_xlim(zoom[0], zoom[1]); ax.set_ylim(zoom[2], zoom[3]); ax.tick_params(labelsize=6)
plt.savefig(sys.argv[1], dpi=100, bbox_inches="tight")
