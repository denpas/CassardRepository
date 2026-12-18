"""Schéma électrique Carte_Propulsion - dessin IEC sur format A4 paysage (matplotlib)"""
import os, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon as MPoly, Circle, FancyArrowPatch

# Documentation de la carte : docs/Carte_Tourelle100mm à la racine du dépôt
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs", "Carte_Propulsion", "img")
os.makedirs(OUT, exist_ok=True)
LW = 1.1
FS = 7.5

fig = plt.figure(figsize=(11.69, 8.27))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 297); ax.set_ylim(0, 210); ax.axis("off")

def W(*pts, lw=LW, c="k"):
    xs, ys = zip(*pts); ax.plot(xs, ys, color=c, lw=lw, solid_capstyle="round")

def dot(x, y): ax.add_patch(Circle((x, y), 0.9, color="k"))

def txt(x, y, s, fs=FS, ha="center", va="center", **k): ax.text(x, y, s, fontsize=fs, ha=ha, va=va, **k)

def res_v(x, y1, y2, ref, val, side="r"):
    """résistance verticale IEC entre y1 (haut) et y2 (bas)"""
    m = (y1 + y2) / 2
    W((x, y1), (x, m + 4)); W((x, m - 4), (x, y2))
    ax.add_patch(Rectangle((x - 1.6, m - 4), 3.2, 8, fill=False, lw=LW))
    if side == "r": txt(x + 3, m, f"{ref}\n{val}", ha="left")
    else: txt(x - 3, m, f"{ref}\n{val}", ha="right")

def res_h(x1, x2, y, ref, val):
    m = (x1 + x2) / 2
    W((x1, y), (m - 4, y)); W((m + 4, y), (x2, y))
    ax.add_patch(Rectangle((m - 4, y - 1.6), 8, 3.2, fill=False, lw=LW))
    txt(m, y + 3.6, f"{ref} {val}")

def cap_v(x, y1, y2, ref, val, polar=False):
    m = (y1 + y2) / 2
    W((x, y1), (x, m + 1)); W((x, m - 1), (x, y2))
    W((x - 3, m + 1), (x + 3, m + 1)); W((x - 3, m - 1), (x + 3, m - 1), lw=2.2 if polar else LW)
    if polar: txt(x - 4.2, m + 3, "+", fs=8)
    txt(x + 4, m, f"{ref}\n{val}", ha="left")

def diode_shape(x, y, d, led=False):
    """diode orientée selon d ('down' ou 'right'), anode en amont"""
    if d == "down":
        ax.add_patch(MPoly([(x - 2.5, y + 2), (x + 2.5, y + 2), (x, y - 2)], closed=True, fill=False, lw=LW))
        W((x - 2.5, y - 2), (x + 2.5, y - 2))
        if led:
            for o in (0, 2.2):
                ax.add_patch(FancyArrowPatch((x + 3, y + 1 - o), (x + 6, y + 3 - o), arrowstyle="-|>", mutation_scale=6, lw=0.8))
    else:
        ax.add_patch(MPoly([(x - 2, y + 2.5), (x - 2, y - 2.5), (x + 2, y)], closed=True, fill=False, lw=LW))
        W((x + 2, y - 2.5), (x + 2, y + 2.5))

def gnd(x, y):
    W((x, y), (x, y - 2))
    for i, w in enumerate((3, 2, 1)):
        W((x - w, y - 2 - i * 1.1), (x + w, y - 2 - i * 1.1))

def tag(x, y, s, d="r"):
    """étiquette de net ; d = côté vers lequel pointe l'étiquette"""
    w = 3.0 + 1.75 * len(s)
    if d == "r":
        pts = [(x, y), (x + 2, y + 2), (x + w, y + 2), (x + w, y - 2), (x + 2, y - 2)]
        tx = x + 2 + (w - 2) / 2
    else:
        pts = [(x, y), (x - 2, y + 2), (x - w, y + 2), (x - w, y - 2), (x - 2, y - 2)]
        tx = x - 2 - (w - 2) / 2
    ax.add_patch(MPoly(pts, closed=True, fill=False, lw=0.9, ec="#1f4e9e"))
    txt(tx, y, s, fs=6.5, color="#1f4e9e")

def jumper_v(x, y1, y2, ref, note):
    m = (y1 + y2) / 2
    W((x, y1), (x, m + 1.8)); W((x, m - 1.8), (x, y2))
    ax.add_patch(matplotlib.patches.Wedge((x, m + 1.8), 2.2, 180, 360, fill=False, lw=LW))
    ax.add_patch(matplotlib.patches.Wedge((x, m - 1.8), 2.2, 0, 180, fill=False, lw=LW))
    txt(x + 4, m, f"{ref}\n{note}", ha="left")

def jumper_h(x1, x2, y, ref, note):
    m = (x1 + x2) / 2
    W((x1, y), (m - 1.8, y)); W((m + 1.8, y), (x2, y))
    ax.add_patch(matplotlib.patches.Wedge((m - 1.8, y), 2.2, 270, 90, fill=False, lw=LW))
    ax.add_patch(matplotlib.patches.Wedge((m + 1.8, y), 2.2, 90, 270, fill=False, lw=LW))
    txt(m, y + 4.5, f"{ref} {note}")

def connector(x, y_top, pins, ref, desc, side="r", pitch=6):
    """boîte connecteur ; pins = [(num, nom)] ; renvoie positions des broches"""
    h = pitch * len(pins) + 2
    ax.add_patch(Rectangle((x, y_top - h), 16, h, fill=False, lw=LW))
    txt(x + 8, y_top + 5.5, f"{ref}", fs=8.5, weight="bold")
    txt(x + 8, y_top + 2.3, desc, fs=6)
    pos = {}
    for i, (n, name) in enumerate(pins):
        py = y_top - 4 - i * pitch
        if side == "r":
            W((x + 16, py), (x + 20, py)); txt(x + 15, py, name, ha="right", fs=6.5); txt(x + 17.5, py + 1.6, n, fs=5.5)
            pos[n] = (x + 20, py)
        else:
            W((x - 4, py), (x, py)); txt(x + 1, py, name, ha="left", fs=6.5); txt(x - 1.8, py + 1.6, n, fs=5.5)
            pos[n] = (x - 4, py)
    return pos

def block(x, y, w, h, title):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, lw=0.7, ls=(0, (4, 3)), ec="#777"))
    txt(x + 2, y + h - 3.5, title, ha="left", fs=8.5, weight="bold", color="#333")


def ic(x, y, w, pins_l, pins_r, ref, val, pitch=5.0, sub=""):
    """boîte de circuit intégré ; pins_* = [(num, nom)] ; renvoie {num: (x, y)} aux extrémités"""
    n = max(len(pins_l), len(pins_r))
    h = pitch * n + 4
    ax.add_patch(Rectangle((x, y - h), w, h, fill=False, lw=1.3))
    txt(x + w / 2, y + 5.5, ref, fs=8.5, weight="bold"); txt(x + w / 2, y + 2.3, val, fs=6.2)
    if sub: txt(x + w / 2, y - h - 3, sub, fs=5.5, color="#555")
    pos = {}
    for i, (num, name) in enumerate(pins_l):
        py = y - 4 - i * pitch
        W((x - 5, py), (x, py)); txt(x + 1.2, py, name, ha="left", fs=6); txt(x - 2.5, py + 1.5, num, fs=5)
        pos[num] = (x - 5, py)
    for i, (num, name) in enumerate(pins_r):
        py = y - 4 - i * pitch
        W((x + w, py), (x + w + 5, py)); txt(x + w - 1.2, py, name, ha="right", fs=6); txt(x + w + 2.5, py + 1.5, num, fs=5)
        pos[num] = (x + w + 5, py)
    return pos

def res_lbl(x1, x2, y, ref, val):
    res_h(x1, x2, y, ref, val)

ax.add_patch(Rectangle((5, 5), 287, 200, fill=False, lw=1.4))
ax.text(150, 203.5, "Carte_Propulsion - Schéma électrique - Rév. 1.0 - 31/10/2026 - Feuille 1/1",
        fontsize=9, ha="center", va="center", weight="bold")

# =============== 1. ENTRÉE 12 V =============== #
block(9, 108, 92, 91, "1 - ENTRÉE BATTERIE 12 V ET PROTECTION")
j1 = connector(13, 176, [("1", "+12 V"), ("2", "GND")], "J1", "bornier 5,08 mm")
W(j1["2"], (38, j1["2"][1])); gnd(38, j1["2"][1])
yb = j1["1"][1]
W(j1["1"], (44, yb)); txt(39, yb + 2.4, "VBAT_IN", fs=5.5)
W((44, yb), (48, yb), (48, yb - 4)); W((64, yb - 4), (64, yb), (70, yb))
for a_, b_ in ((48, 52.5), (54, 58), (59.5, 64)): W((a_, yb - 4), (b_, yb - 4), lw=2)
W((56, yb - 4), (56, yb - 1.5), (64, yb - 1.5))
ax.add_patch(FancyArrowPatch((56, yb - 4.2), (56, yb - 1.3), arrowstyle="-|>", mutation_scale=7, lw=0.8))
W((48, yb - 6.5), (64, yb - 6.5)); W((56, yb - 6.5), (56, yb - 11))
txt(56, yb + 4.5, "Q1 AOD4185 (P-MOSFET)", fs=6.2)
txt(47, yb - 2, "D", fs=5.5); txt(66, yb - 2, "S", fs=5.5); txt(58, yb - 9, "G", fs=5.5)
res_v(56, yb - 11, yb - 25, "R1", "10k"); gnd(56, yb - 25)
txt(40, 120, "Protection contre l'inversion\nde polarité de la batterie", fs=5.8, style="italic", color="#555")
W((70, yb), (96, yb)); dot(70, yb); tag(96, yb, "VBAT", d="l") if False else None
dot(76, yb); cap_v(76, yb, yb - 22, "C1", "470µF\n25V", polar=True); gnd(76, yb - 22)
txt(80, 120, "C2 470 µF en parallèle\n100 nF : C3-C6, C13-C15", fs=5.5, color="#555")
txt(97, yb + 2.4, "VBAT", ha="right", fs=6.5, color="#1f4e9e", weight="bold")

# =============== 2. PONTS EN H =============== #
block(105, 108, 183, 91, "2 - DEUX PONTS EN H (4 demi-ponts BTN8982TA)")
BR = [("U2", "OUT_LA", "IN_LA", "IS_L", 128, 186), ("U3", "OUT_LB", "IN_LB", "IS_L", 128, 152),
      ("U4", "OUT_RA", "IN_RA", "IS_R", 218, 186), ("U5", "OUT_RB", "IN_RB", "IS_R", 218, 152)]
for ref, out, inn, isn, x, y in BR:
    p = ic(x, y, 24, [("2", "IN"), ("3", "INH"), ("5", "SR"), ("6", "IS")], [("7", "VS"), ("4", "OUT"), ("1", "GND")],
           ref, "BTN8982TA", pitch=5.0)
    tag(p["2"][0], p["2"][1], inn, d="l"); tag(p["3"][0], p["3"][1], "+5V", d="l")
    tag(p["5"][0], p["5"][1], "GND", d="l")
    tag(p["6"][0], p["6"][1], isn, d="l")
    tag(p["7"][0], p["7"][1], "VBAT", d="r"); tag(p["4"][0], p["4"][1], out, d="r")
    W(p["1"], (p["1"][0] + 2, p["1"][1]), (p["1"][0] + 2, p["1"][1] - 1)); gnd(p["1"][0] + 2, p["1"][1] - 1)
for ref, a_, b_, x, y, side in (("J2", "OUT_LA", "OUT_LB", 187, 176, "moteur gauche"), ("J3", "OUT_RA", "OUT_RB", 268, 176, "moteur droit")):
    pj = connector(x - 16, y, [("1", "M+"), ("2", "M-")], ref, side, side="r") if False else connector(x, y, [("1", "M+"), ("2", "M-")], ref, side, side="l")
    tag(pj["1"][0], pj["1"][1], a_, d="l"); tag(pj["2"][0], pj["2"][1], b_, d="l")
txt(196, 115, "INH = +5V : ponts actifs dès que le Nano est alimenté par le bus I2C.  SR à la masse (commutation rapide).\n"
    "IN côté A = DIR, IN côté B = DIR xor PWM (74HC86) : PWM à 0 = frein (les deux sorties au même potentiel).\n"
    "IS : courant du côté haut actif / 19 500 ; les IS des deux demi-ponts d'un même moteur sont réunis.", fs=5.5, color="#333")

# =============== 3. MICROCONTRÔLEUR, LOGIQUE, I2C =============== #
block(9, 9, 150, 95, "3 - MICROCONTRÔLEUR, LOGIQUE ET BUS I2C")
u1 = ic(66, 90, 26, [("D3", "D3 ~"), ("D9", "D9"), ("D5", "D5 ~"), ("D12", "D12"), ("A0", "A0"), ("A1", "A1"), ("A2", "A2")],
        [("A4", "A4 SDA"), ("A5", "A5 SCL"), ("A7", "A7"), ("A6", "A6"), ("5V", "+5V"), ("GND", "GND"), ("VIN", "VIN")],
        "U1", "Arduino Nano v3", pitch=6.0)
txt(79, 42.4, "I2C esclave, adresse 2 - firmware ModulePropulsion inchangé", fs=5.5, color="#555")
for k, net in (("D3", "PWM_L"), ("D9", "DIR_L"), ("D5", "PWM_R"), ("D12", "DIR_R")):
    x, y = u1[k]; tag(x, y, net, d="l")
x, y = u1["A0"]; res_h(x - 16, x, y, "R19", "220R"); tag(x - 16, y, "SERVO_SIG", d="l")
for k, ref, rr, col in (("A1", "D4", "R13", "rouge ERR"), ("A2", "D3", "R14", "verte OK")):
    x, y = u1[k]; res_h(x - 16, x, y, rr, "1k"); W((x - 16, y), (x - 19, y))
    ax.add_patch(MPoly([(x - 19, y + 2.5), (x - 19, y - 2.5), (x - 23, y)], closed=True, fill=False, lw=LW))
    W((x - 23, y - 2.5), (x - 23, y + 2.5))           # LED : anode côté résistance, cathode côté masse
    for o in (0, 2.2):
        ax.add_patch(FancyArrowPatch((x - 21 + o, y + 2.2), (x - 19 + o, y + 4.4), arrowstyle="-|>", mutation_scale=6, lw=0.8))
    W((x - 23, y), (x - 27, y)); gnd(x - 27, y)
    txt(x - 29, y + 2.6, ref + " " + col.split()[1], fs=5.2, ha="right")
x, y = u1["5V"]; tag(x, y, "+5V"); W(u1["GND"], (u1["GND"][0] + 3, u1["GND"][1])); gnd(u1["GND"][0] + 3, u1["GND"][1])
txt(u1["VIN"][0] + 1.5, u1["VIN"][1], "nc", ha="left", fs=5.5, style="italic")
for k in ("A4", "A5"):
    x, y = u1[k]; tag(x, y, "SDA" if k == "A4" else "SCL")
for k, isn, ra in (("A7", "IS_L", "R7"), ("A6", "IS_R", "R9")):
    x, y = u1[k]; res_h(x, x + 16, y, ra, "10k"); tag(x + 16, y, isn)
txt(14, 12.2, "Rappels à la masse 10 k : R15 (D3), R16 (D5), R17 (D9), R18 (D12) - moteurs freinés pendant le reset.\n"
    "Mesure : IS_L -> R6 1k + C11 1nF vers GND ;  IS_R -> R8 1k + C12 1nF vers GND (lecture A7 / A6 facultative).",
    fs=5.5, color="#333", ha="left")
pj5 = connector(138, 92, [("1", "GND"), ("2", "+5V"), ("3", "SDA"), ("4", "SCL")], "J5", "JST XH 4 pts", side="l")
for k, net in (("1", "GND"), ("2", "+5V"), ("3", "SDA"), ("4", "SCL")):
    tag(pj5[k][0], pj5[k][1], net, d="l")
txt(140, 60, "R10 / R11 4k7 de SDA / SCL\nvers +5V par le pont JP2\n(ouvert à la livraison)\nC10 10 µF sur +5V", fs=5.5, color="#333")
u6 = ic(28, 40, 20, [("12", "4A"), ("13", "4B"), ("9", "3A"), ("10", "3B")], [("11", "4Y"), ("8", "3Y"), ("14", "VCC"), ("7", "GND")],
        "U6", "74HC86D", pitch=5.0)
for k, net in (("12", "DIR_L"), ("13", "PWM_L"), ("9", "DIR_R"), ("10", "PWM_R")):
    tag(u6[k][0], u6[k][1], net, d="l")
tag(u6["14"][0], u6["14"][1], "+5V"); W(u6["7"], (u6["7"][0] + 2, u6["7"][1])); gnd(u6["7"][0] + 2, u6["7"][1])
txt(90, 24.5, "U6 : portes 1 et 2 entrées à la masse ; C9 100 nF", fs=5.2, color="#555")
for (x, y), net, rr, dst in ((u6["11"], "XOR_L", "R3", "IN_LB"), (u6["8"], "XOR_R", "R5", "IN_RB")):
    res_h(x, x + 14, y, rr, "10k"); tag(x + 14, y, dst)
for y, src, rr, dst in ((36, "DIR_L", "R2", "IN_LA"), (30, "DIR_R", "R4", "IN_RA")):
    tag(112, y, src, d="l"); res_h(112, 126, y, rr, "10k"); tag(126, y, dst)

# =============== 4. RÉGULATEUR 5 V SERVO =============== #
block(163, 9, 125, 95, "4 - ALIMENTATION 5 V DU SERVO DE GOUVERNAIL")
u7 = ic(200, 82, 24, [("1", "VIN"), ("5", "ON/OFF")], [("2", "OUT"), ("4", "FB"), ("3", "GND")], "U7", "LM2596S-5.0", pitch=7.0)
xi, yi = u7["1"]
W((176, yi), (xi, yi)); txt(171, yi, "VBAT", ha="right", fs=6.5, color="#1f4e9e", weight="bold")
dot(184, yi); cap_v(184, yi, yi - 20, "C7", "220µF\n25V", polar=True); gnd(184, yi - 20)
tag(u7["5"][0], u7["5"][1], "GND", d="l")
xo, yo = u7["2"]
W((xo, yo), (252, yo)); dot(244, yo)
W((244, yo), (244, yo - 18)); diode_shape(244, yo - 21, "down"); W((244, yo - 23), (244, yo - 26)); gnd(244, yo - 26)
txt(247, yo - 21, "D2 SS54", ha="left", fs=6)
for i in range(4):
    ax.add_patch(matplotlib.patches.Arc((254 + 4 * i, yo), 4, 4, theta1=0, theta2=180, lw=LW))
W((268, yo), (276, yo)); txt(260, yo + 4.5, "L1 33 µH", fs=6)
dot(272, yo); cap_v(272, yo, yo - 20, "C8", "220µF", polar=True); gnd(272, yo - 20)
txt(283, yo + 2.6, "VSERVO", ha="right", fs=6.5, color="#1f4e9e", weight="bold"); W((276, yo), (283, yo))
xf, yf = u7["4"]; W((xf, yf), (232, yf)); txt(233, yf, "VSERVO", ha="left", fs=6, color="#1f4e9e")
W(u7["3"], (u7["3"][0] + 2, u7["3"][1]), (u7["3"][0] + 2, u7["3"][1] - 1)); gnd(u7["3"][0] + 2, u7["3"][1] - 1)
pj4 = connector(262, 40, [("1", "S"), ("2", "+"), ("3", "-")], "J4", "servo gouvernail", side="l")
tag(pj4["1"][0], pj4["1"][1], "SERVO_SIG", d="l"); tag(pj4["2"][0], pj4["2"][1], "VSERVO", d="l")
W(pj4["3"], (pj4["3"][0] - 3, pj4["3"][1]), (pj4["3"][0] - 3, pj4["3"][1] - 1)); gnd(pj4["3"][0] - 3, pj4["3"][1] - 1)
txt(200, 22, "R12 1k + D5 verte « PWR » sur VSERVO\nServo : 2,5 A maximum (inductance 3 A)", fs=5.5, color="#333")

fig.savefig(os.path.join(OUT, "schematic.png"), dpi=220)
fig.savefig(os.path.join(OUT, "schematic.pdf"))
fig.savefig(os.path.join(OUT, "schematic.svg"))
print("ok")
