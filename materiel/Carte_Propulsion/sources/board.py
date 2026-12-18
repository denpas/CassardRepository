"""
Générateur de la carte Carte_Propulsion rév. 1.0
Arduino Nano esclave I2C (adresse 2, protocole Cassard) : deux moteurs à courant continu
(4 demi-ponts Infineon BTN8982TA) et le servo de gouvernail (régulateur LM2596 5 V).
Coordonnées en mm, origine en bas à gauche, vue de dessus (Y vers le haut).
Empreintes reprises de la bibliothèque KiCad officielle (voir FOOTPRINTS).
"""
import math
from shapely.geometry import Point, LineString, Polygon, box, MultiPolygon
from shapely.ops import unary_union

W, H = 82.0, 80.0          # dimensions carte
CLEAR = 0.30               # isolement plan de masse
MIN_CLEAR = 0.20           # DRC piste/pad
EDGE_CLEAR = 0.40          # cuivre / bord
RES = 16

pads = []      # dict: ref, num, net, x, y, shape, w, h, drill, smd, paste
parts = []     # dict: ref, value, fp, x, y, rot, smd, lcsc, desc, mfr
zones = []     # dict: net, layer, poly  (surfaces de cuivre dessinées)
holes = [(3.5, 76.5, 3.2), (78.5, 76.5, 3.2), (78.5, 12.0, 3.2), (22.0, 3.4, 3.2)]   # fixations M3
HOLE_KEEPOUT = 3.3
keepouts = {"F": [], "B": []}
traces = []    # dict: net, layer, w, pts
vias = []      # dict: net, x, y, drill, dia

# ------------------------------------------------------------- empreintes KiCad
# pads : (numéro, x, y, w, h, forme, perçage)  -- repère KiCad (Y vers le bas)
def _lead(n, x, y, w, h, shape="rrect"):
    return (str(n), x, y, w, h, shape, None)

FOOTPRINTS = {
    # Package_TO_SOT_SMD/TO-263-7_TabPin4 (BTN8982TA : 1 GND, 2 IN, 3 INH, 4+tab OUT, 5 SR, 6 IS, 7 VS)
    "TO-263-7_TabPin4": [_lead(n, -7.65, -3.81 + 1.27 * (n - 1), 4.6, 0.8) for n in range(1, 8)]
                        + [("4", 1.5, 0.0, 9.4, 10.8, "rrect", None)],
    # Package_TO_SOT_SMD/TO-263-5_TabPin3 (LM2596 : 1 VIN, 2 OUT, 3+tab GND, 4 FB, 5 ON/OFF)
    "TO-263-5_TabPin3": [_lead(n, -7.65, -3.4 + 1.7 * (n - 1), 4.6, 1.1) for n in range(1, 6)]
                        + [("3", 1.5, 0.0, 9.4, 10.8, "rrect", None)],
    # Package_TO_SOT_SMD/TO-252-2 (AOD4185 : 1 G, 2+tab D, 3 S)
    "TO-252-2": [_lead(1, -5.04, -2.28, 2.2, 1.2), ("2", 1.26, 0.0, 6.4, 5.8, "rrect", None),
                 _lead(3, -5.04, 2.28, 2.2, 1.2)],
    # Package_SO/SOIC-14_3.9x8.7mm_P1.27mm
    "SOIC-14_3.9x8.7mm_P1.27mm": [_lead(n, -2.475, -3.81 + 1.27 * (n - 1), 1.95, 0.6) for n in range(1, 8)]
                                 + [_lead(n, 2.475, 3.81 - 1.27 * (n - 8), 1.95, 0.6) for n in range(8, 15)],
    # Diode_SMD/D_SMC (pad 1 = cathode)
    "D_SMC": [_lead(1, -3.4, 0.0, 2.5, 3.3), _lead(2, 3.4, 0.0, 2.5, 3.3)],
    # Inductor_SMD/L_Bourns_SRR1260 (12 x 12 mm)
    "L_Bourns_SRR1260": [_lead(1, -4.85, 0.0, 2.9, 5.4, "rect"), _lead(2, 4.85, 0.0, 2.9, 5.4, "rect")],
    # TerminalBlock_Phoenix/MKDS-1,5-2-5.08 horizontal (entrée des fils côté Y négatif KiCad)
    "TerminalBlock_P5.08_1x02": [("1", 0.0, 0.0, 2.6, 2.6, "rrect", 1.3), ("2", 5.08, 0.0, 2.6, 2.6, "circle", 1.3)],
    # Capacitor_THT/CP_Radial_D10.0mm_P5.00mm et D8.0mm_P3.50mm (pad 1 = +)
    "CP_Radial_D10.0mm_P5.00mm": [("1", 0.0, 0.0, 2.0, 2.0, "rect", 1.0), ("2", 5.0, 0.0, 2.0, 2.0, "circle", 1.0)],
    "CP_Radial_D8.0mm_P3.50mm": [("1", 0.0, 0.0, 1.6, 1.6, "rect", 0.8), ("2", 3.5, 0.0, 1.6, 1.6, "circle", 0.8)],
    # passifs CMS
    "R_0603_1608Metric": [_lead(1, -0.825, 0, 0.8, 0.95), _lead(2, 0.825, 0, 0.8, 0.95)],
    "C_0603_1608Metric": [_lead(1, -0.775, 0, 0.9, 0.95), _lead(2, 0.775, 0, 0.9, 0.95)],
    "C_0805_2012Metric": [_lead(1, -0.95, 0, 1.0, 1.45), _lead(2, 0.95, 0, 1.0, 1.45)],
    "LED_0603_1608Metric": [_lead(1, -0.7875, 0, 0.875, 0.95), _lead(2, 0.7875, 0, 0.875, 0.95)],
    "SolderJumper-2_P1.3mm_Open": [_lead(1, -0.65, 0, 1.0, 1.5), _lead(2, 0.65, 0, 1.0, 1.5)],
    # connecteurs traversants
    "PinHeader_1x03_P2.54mm_Vertical": [("1", 0, 0, 1.7, 1.7, "rect", 1.0), ("2", 0, 2.54, 1.7, 1.7, "circle", 1.0),
                                        ("3", 0, 5.08, 1.7, 1.7, "circle", 1.0)],
    "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical": [("1", 0, 0, 1.95, 1.7, "rrect", 0.95)]
                                             + [(str(n), 2.5 * (n - 1), 0, 1.95, 1.7, "oval", 0.95) for n in (2, 3, 4)],
}
# fenêtres de crème à braser des grandes semelles (KiCad : 4 fenêtres de 4,55 x 5,25 mm)
PASTE_WINDOWS = {
    "TO-263-7_TabPin4": [(-0.925, -2.775, 4.55, 5.25), (-0.925, 2.775, 4.55, 5.25),
                         (3.925, -2.775, 4.55, 5.25), (3.925, 2.775, 4.55, 5.25)],
    "TO-263-5_TabPin3": [(-0.925, -2.775, 4.55, 5.25), (-0.925, 2.775, 4.55, 5.25),
                         (3.925, -2.775, 4.55, 5.25), (3.925, 2.775, 4.55, 5.25)],
    "TO-252-2": [(-0.415, -1.525, 3.05, 2.75), (-0.415, 1.525, 3.05, 2.75),
                 (2.935, -1.525, 3.05, 2.75), (2.935, 1.525, 3.05, 2.75)],
}
BIG_PAD = {"TO-263-7_TabPin4": "4", "TO-263-5_TabPin3": "3", "TO-252-2": "2"}

def xform(kx, ky, X, Y, rot):
    """repère KiCad (Y bas) -> carte (Y haut), rotation KiCad (sens trigo) puis translation"""
    x, y = kx, -ky
    a = math.radians(rot)
    return (X + x * math.cos(a) - y * math.sin(a), Y + x * math.sin(a) + y * math.cos(a))

def place(ref, fp, X, Y, rot, nets, value="", lcsc="", desc="", mfr="", smd=None, cx=None, cy=None):
    """pose l'empreinte fp ; nets = {numéro: net} (les numéros absents sont NC)"""
    defs = FOOTPRINTS[fp]
    is_smd = all(d[6] is None for d in defs) if smd is None else smd
    for num, kx, ky, w, h, shape, drill in defs:
        x, y = xform(kx, ky, X, Y, rot)
        if rot % 180 == 90:
            w, h = h, w
            if isinstance(drill, tuple):
                drill = (drill[1], drill[0])
        p = dict(ref=ref, num=num, net=nets.get(num, f"NC_{ref}_{num}"), x=x, y=y, shape=shape,
                 w=w, h=h, drill=drill, smd=drill is None, paste=None)
        if fp in PASTE_WINDOWS and num == BIG_PAD[fp] and w > 5:
            p["paste"] = []
            for wx, wy, ww, wh in PASTE_WINDOWS[fp]:
                px, py = xform(wx, wy, X, Y, rot)
                if rot % 180 == 90:
                    ww, wh = wh, ww
                p["paste"].append(box(px - ww / 2, py - wh / 2, px + ww / 2, py + wh / 2))
        pads.append(p)
    parts.append(dict(ref=ref, value=value, fp=fp, x=X if cx is None else cx, y=Y if cy is None else cy,
                      rot=rot, smd=is_smd, lcsc=lcsc, desc=desc, mfr=mfr))

def P(ref, num):
    for p in pads:
        if p["ref"] == ref and p["num"] == str(num) and p["w"] < 5:
            return (p["x"], p["y"])
    raise KeyError((ref, num))

def tr(net, w, *pts, layer="F"):
    traces.append(dict(net=net, layer=layer, w=w, pts=list(pts)))

def via(net, x, y, drill=0.4, dia=0.8):
    vias.append(dict(net=net, x=x, y=y, drill=drill, dia=dia))

def zone(net, x0, y0, x1, y1, layer="F"):
    zones.append(dict(net=net, layer=layer, poly=box(x0, y0, x1, y1)))

R0603 = "R_0603_1608Metric"
UR = "UNI-ROYAL 0603WAF"

# ===================================================================== U1 Nano
X0, Y0 = 2.0, 39.37
nano_left = ["D1/TX", "D0/RX", "RST", "GND", "D2", "D3", "D4", "D5", "D6",
             "D7", "D8", "D9", "D10", "D11", "D12"]
nano_right = ["D13", "3V3", "AREF", "A0", "A1", "A2", "A3", "A4", "A5",
              "A6", "A7", "+5V", "RST", "GND", "VIN"]
nano_net = {"GND": "GND", "+5V": "+5V", "A0": "SERVO_MCU", "A1": "LED_ERR", "A2": "LED_OK",
            "A4": "SDA", "A5": "SCL", "A6": "ADC_R", "A7": "ADC_L",
            "D3": "PWM_L", "D5": "PWM_R", "D9": "DIR_L", "D12": "DIR_R"}
NANO_PIN = {}
for i, name in enumerate(nano_left):
    num, x, y = i + 1, X0, Y0 - 2.54 * i
    pads.append(dict(ref="U1", num=str(num), net=nano_net.get(name, f"NC_U1_{num}"), x=x, y=y,
                     shape="rect" if num == 1 else "circle", w=1.6, h=1.6, drill=1.0, smd=False, paste=None))
    NANO_PIN.setdefault(name, (x, y))
for i, name in enumerate(nano_right):
    num, x, y = 16 + i, X0 + 15.24, Y0 - 35.56 + 2.54 * i
    pads.append(dict(ref="U1", num=str(num), net=nano_net.get(name, f"NC_U1_{num}"), x=x, y=y,
                     shape="circle", w=1.6, h=1.6, drill=1.0, smd=False, paste=None))
    NANO_PIN.setdefault(name if name not in NANO_PIN else name + "_2", (x, y))
parts.append(dict(ref="U1", value="Arduino Nano v3 (ATmega328P)", fp="2x PinSocket_1x15_P2.54mm",
                  x=X0 + 7.62, y=Y0 - 17.78, rot=0, smd=False, lcsc="",
                  desc="Module Arduino Nano, monté sur 2 barrettes femelles 1x15",
                  mfr="Arduino A000005 (ou compatible)"))

# ============================================================ demi-ponts BTN8982TA
YB = 62.0                                  # origine des 4 composants (pattes en bas, semelle en haut)
BRIDGES = [("U2", 32.0, "OUT_LA", "IN_LA", "IS_U2"), ("U3", 46.0, "OUT_LB", "IN_LB", "IS_U3"),
           ("U4", 60.0, "OUT_RA", "IN_RA", "IS_U4"), ("U5", 74.0, "OUT_RB", "IN_RB", "IS_U5")]
YLEAD = YB - 7.65                          # centre des pattes
YPAD0 = YLEAD - 2.3                        # extrémité basse des pattes
YVIA = YPAD0 - 0.85                        # rangée de vias logiques
BUS = (22.0, 46.9, 80.8, 49.9)             # bus 12 V (cuivre dessus)
for ref, X, out, inn, isn in BRIDGES:
    place(ref, "TO-263-7_TabPin4", X, YB, 90,
          {"1": "GND", "2": inn, "3": "+5V", "4": out, "5": "GND", "6": isn, "7": "VBAT"},
          "BTN8982TA", "C74175", "Demi-pont 40 V / 50 A, ~10 mOhm (NovalithIC)", "Infineon BTN8982TA")
    px = lambda n: X + 1.27 * (n - 1) - 3.81
    tr(out, 0.8, (X, YLEAD + 2.3), (X, YB - 3.2))                 # patte 4 -> semelle
    zone("VBAT", px(7) - 0.4, BUS[1], X + 6.8, YLEAD + 3.45)      # patte 7 -> bus 12 V
    zone("GND", X - 6.1, YPAD0, px(1) + 0.4, YLEAD + 3.45)        # patte 1 -> vias de masse
    for vx in (X - 5.6, X - 4.4):
        for vy in (YPAD0 + 1.75, YPAD0 + 3.05):
            via("GND", vx, vy, 0.5, 1.0)
    for n in (2, 3, 5, 6):                                         # logique -> face dessous
        net = {2: inn, 3: "+5V", 5: "GND", 6: isn}[n]
        tr(net, 0.4, (px(n), YPAD0), (px(n), YVIA))
        via(net, px(n), YVIA)
zone("VBAT", *BUS)

# borniers moteurs (bord haut, entrée des fils vers le haut)
YT = H - 5.7
for ref, x1, outa, outb, side in (("J2", 36.0, "OUT_LA", "OUT_LB", "gauche"), ("J3", 64.0, "OUT_RA", "OUT_RB", "droit")):
    place(ref, "TerminalBlock_P5.08_1x02", x1, YT, 0, {"1": outa, "2": outb}, "Moteur " + side,
          "C474952", "Bornier à vis 2 points, pas 5,08 mm", "Cixi Kefa KF128-5.08-2P-AA")
    tr(outa, 2.5, (x1, YT), (x1, YB + 6.2))
    tr(outb, 2.5, (x1 + 5.08, YT), (x1 + 5.08, YB + 6.2))

# découplage 100 nF au plus près de chaque VS
for ref, X, *_ in BRIDGES:
    cref = {"U2": "C3", "U3": "C4", "U4": "C5", "U5": "C6"}[ref]
    cx, cy = X + 5.1, BUS[1] - 2.3
    place(cref, "C_0603_1608Metric", cx, cy, 90, {"1": "GND", "2": "VBAT"}, "100nF 50V X7R", "C14663",
          "Découplage VS", "MLCC 0603 X7R (référence JLCPCB basic)")
    tr("VBAT", 0.6, (cx, cy + 0.775), (cx, BUS[1]))
    tr("GND", 0.6, (cx, cy - 0.775), (cx, cy - 1.9)); via("GND", cx, cy - 1.9)

# 100 nF entre le VS d'un demi-pont et la masse du suivant (boucle de commutation la plus courte)
for k, cref in enumerate(("C13", "C14", "C15")):
    X = BRIDGES[k][1]
    cx, cy = X + 7.35, YLEAD + 2.75
    place(cref, "C_0603_1608Metric", cx, cy, 0, {"1": "VBAT", "2": "GND"}, "100nF 50V X7R", "C14663",
          "Découplage VS / masse du demi-pont voisin", "MLCC 0603 X7R (référence JLCPCB basic)")

# réservoirs 470 uF (pad 1 = + en haut)
for ref, x in (("C1", 28.0), ("C2", 44.0)):
    place(ref, "CP_Radial_D10.0mm_P5.00mm", x, 41.5, 270, {"1": "VBAT", "2": "GND"}, "470uF 25V",
          "C49256798", "Réservoir 12 V, électrolytique 10x13 mm", "JIERR ERA25V470M10X13", cx=x, cy=39.0)
    tr("VBAT", 2.0, (x, 41.5), (x, BUS[1]))

# ============================================================ entrée batterie
place("J1", "TerminalBlock_P5.08_1x02", 76.3, 40.0, 270, {"1": "VBAT_IN", "2": "GND"}, "Batterie 12 V",
      "C474952", "Bornier à vis 2 points, pas 5,08 mm (+ en haut)", "Cixi Kefa KF128-5.08-2P-AA")
place("Q1", "TO-252-2", 63.0, 38.0, 0, {"1": "Q1_G", "2": "VBAT_IN", "3": "VBAT"}, "AOD4185", "C400894",
      "P-MOSFET -40 V -40 A, protection contre l'inversion de polarité", "Alpha & Omega AOD4185")
tr("VBAT_IN", 2.5, (67.0, 39.5), (76.3, 39.5), (76.3, 40.0))
S = P("Q1", 3); G = P("Q1", 1)
tr("VBAT", 2.5, (S[0] + 1.1, S[1]), (55.0, S[1]), (55.0, BUS[1]))
place("R1", R0603, G[0], G[1] + 2.4, 90, {"1": "Q1_G", "2": "GND"}, "10k", "C25804", "Rappel grille Q1", UR)
tr("Q1_G", 0.4, G, (G[0], G[1] + 1.575))

# ============================================================ régulateur 5 V du servo
place("U7", "TO-263-5_TabPin3", 36.0, 14.0, 180,
      {"1": "VBAT", "2": "SW", "3": "GND", "4": "VSERVO", "5": "GND"}, "LM2596S-5.0", "C116713",
      "Régulateur à découpage 5 V / 3 A (150 kHz)", "Texas Instruments LM2596S-5.0/NOPB")
VIN, SWP, GNDP, FB, ON = (P("U7", n) for n in range(1, 6))
for p in (GNDP, ON):                                       # GND et ON/OFF -> semelle (masse)
    tr("GND", 0.8, (p[0] - 2.3, p[1]), (39.2, p[1]))
tr("VSERVO", 0.5, (FB[0] - 2.3, FB[1]), (40.3, FB[1])); via("VSERVO", 40.3, FB[1])
place("C7", "CP_Radial_D8.0mm_P3.50mm", 45.0, 4.8, 0, {"1": "VBAT", "2": "GND"}, "220uF 25V", "C346947",
      "Entrée du régulateur, électrolytique 8x11,5 mm", "SamYoung NXB25V220M8*11.5", cx=46.75, cy=4.8)
tr("VBAT", 1.5, (VIN[0] + 1.2, VIN[1]), (45.0, VIN[1]), (45.0, 4.8))
place("D2", "D_SMC", 48.5, 24.0, 90, {"1": "SW", "2": "GND"}, "SS54", "C19272197",
      "Diode de roue libre Schottky 40 V / 5 A", "Zhengxin SS54")
tr("SW", 1.5, (SWP[0] + 1.2, SWP[1]), (47.2, SWP[1]), (47.2, 19.6))
place("L1", "L_Bourns_SRR1260", 58.0, 22.0, 0, {"1": "SW", "2": "VSERVO"}, "33uH 3A", "C9400",
      "Inductance de puissance blindée 12 x 12 mm", "SXN SMDRI127-330MT")
tr("SW", 1.5, (50.0, 20.6), (52.5, 20.6))
place("C8", "CP_Radial_D8.0mm_P3.50mm", 68.25, 22.0, 0, {"1": "VSERVO", "2": "GND"}, "220uF 25V", "C346947",
      "Sortie 5 V servo, électrolytique 8x11,5 mm", "SamYoung NXB25V220M8*11.5", cx=70.0, cy=22.0)
tr("VSERVO", 1.5, (62.85, 22.0), (68.25, 22.0))
# alimentation du régulateur par la face dessous depuis le réservoir C2
tr("VBAT", 1.2, (44.0, 41.5), (50.5, 35.0), (50.5, 8.6), (45.0, 8.6), (45.0, 4.8), layer="B")
# retour de régulation (FB = sortie 5 V) par la face dessous
tr("VSERVO", 0.6, (40.3, FB[1]), (40.3, 2.2), (63.5, 2.2), (63.5, 18.5), (68.25, 22.0), layer="B")

# servo de gouvernail
place("J4", "PinHeader_1x03_P2.54mm_Vertical", 66.5, 6.5, 90, {"1": "SERVO_SIG", "2": "VSERVO", "3": "GND"},
      "Servo gouvernail", "C2935909", "Barrette mâle 1x3, ordre S / + / -", "DEALON DZ254R-11-03-63 (ou générique)")
tr("VSERVO", 1.0, (68.25, 22.0), (69.04, 17.0), (69.04, 6.5))
place("R12", R0603, 72.5, 12.0, 90, {"1": "LED_PWR_A", "2": "VSERVO"}, "1k", "C21190", "Limitation LED alimentation", UR)
place("D5", "LED_0603_1608Metric", 72.5, 9.0, 90, {"1": "GND", "2": "LED_PWR_A"}, "LED verte", "C72043",
      "Témoin 5 V servo (PWR)", "Everlight 19-217/GHC-YR1S2/3T")
tr("VSERVO", 0.5, (69.04, 14.0), (72.5, 14.0), (72.5, 12.825))
tr("LED_PWR_A", 0.3, (72.5, 11.175), (72.5, 9.7875))
tr("GND", 0.4, (72.5, 8.2125), (72.5, 6.6)); via("GND", 72.5, 6.6)

# ============================================================ logique des ponts (face dessous)
# 8 liaisons en escalier : la plus à droite prend la voie la plus basse, puis descend la plus à droite
ORDER = []
for ref, X, out, inn, isn in BRIDGES:
    ORDER += [(inn, X - 2.54), (isn, X + 2.54)]
LANE = {}
for k, (net, x) in enumerate(ORDER):
    y = 50.3 - 0.9 * k
    xd = 19.8 + 0.9 * k
    LANE[net] = (xd, y)
    tr(net, 0.3, (x, YVIA), (x, y), (xd, y), layer="B")

# descente du faisceau : les IN se terminent par un via en y = 31,6, les IS en y = 33,0
YV_IN, YV_IS = 31.6, 33.0
for net, (xd, y) in LANE.items():
    yv = YV_IS if net.startswith("IS") else YV_IN
    tr(net, 0.3, (xd, y), (xd, yv), layer="B"); via(net, xd, yv)
XL = {net: xd for net, (xd, _) in LANE.items()}

# ---- mesure de courant : IS des deux demi-ponts d'un moteur réunis (un seul côté haut conduit)
tr("IS_L", 0.3, (XL["IS_U2"], YV_IS), (XL["IS_U3"], YV_IS)); tr("IS_R", 0.3, (XL["IS_U4"], YV_IS), (XL["IS_U5"], YV_IS))
for p in pads: pass
def rename(old, new):
    for coll in (pads, traces, vias, zones):
        for it in coll:
            if it["net"] == old:
                it["net"] = new
for a, b in (("IS_U2", "IS_L"), ("IS_U3", "IS_L"), ("IS_U4", "IS_R"), ("IS_U5", "IS_R")):
    rename(a, b)
# moteur gauche -> A7, moteur droit -> A6 (évite un croisement)
xa, xb = XL["IS_U2"], XL["IS_U3"]
place("R6", R0603, xa, 35.3, 90, {"1": "IS_L", "2": "GND"}, "1k", "C21190", "Charge de mesure IS moteur gauche", UR)
place("C11", "C_0603_1608Metric", xb, 35.3, 90, {"1": "IS_L", "2": "GND"}, "1nF 50V X7R", "C100040",
      "Filtre de mesure IS moteur gauche", "YAGEO CC0603KRX7R9BB102")
place("R7", R0603, 19.3, 34.8, 90, {"1": "IS_L", "2": "ADC_L"}, "10k", "C25804", "Protection entrée A7", UR)
tr("IS_L", 0.3, (xa, YV_IS), (xa, 34.475)); tr("IS_L", 0.3, (xb, YV_IS), (xb, 34.525))
tr("IS_L", 0.3, (xa, YV_IS), (19.3, 33.975))
tr("GND", 0.4, (xa, 36.125), (xa, 37.0), (xb, 37.0), (xb, 36.075))
tr("ADC_L", 0.3, (19.3, 35.625), (18.85, 36.3), (18.85, 37.3)); via("ADC_L", 18.85, 37.3)
tr("ADC_L", 0.3, (18.85, 37.3), (18.85, 30.2), NANO_PIN["A7"], layer="B")

xc, xd_ = XL["IS_U4"], XL["IS_U5"]
place("R8", R0603, 27.6, 31.6, 90, {"1": "IS_R", "2": "GND"}, "1k", "C21190", "Charge de mesure IS moteur droit", UR)
place("C12", "C_0603_1608Metric", 29.1, 31.6, 90, {"1": "IS_R", "2": "GND"}, "1nF 50V X7R", "C100040",
      "Filtre de mesure IS moteur droit", "YAGEO CC0603KRX7R9BB102")
place("R9", R0603, 27.6, 28.2, 90, {"1": "ADC_R", "2": "IS_R"}, "10k", "C25804", "Protection entrée A6", UR)
tr("IS_R", 0.3, (xd_, YV_IS), (26.6, 32.5), (26.6, 30.775), (27.6, 30.775))
tr("IS_R", 0.3, (27.6, 30.775), (29.1, 30.775)); tr("IS_R", 0.3, (26.6, 30.775), (26.6, 29.6), (27.6, 29.025))
tr("GND", 0.4, (27.6, 32.425), (29.1, 32.425)); tr("GND", 0.4, (28.35, 32.425), (28.35, 33.4)); via("GND", 28.35, 33.4)
via("ADC_R", 27.6, 26.3); tr("ADC_R", 0.3, (27.6, 27.375), (27.6, 26.3))
tr("ADC_R", 0.3, (27.6, 26.3), (NANO_PIN["A6"][0] + 1.5, NANO_PIN["A6"][1]), NANO_PIN["A6"], layer="B")

# ---- porte XOR 74HC86 : IN côté B = DIR xor PWM (le firmware ModulePropulsion reste inchangé)
place("U6", "SOIC-14_3.9x8.7mm_P1.27mm", 25.0, 12.5, 90,
      {"1": "GND", "2": "GND", "4": "GND", "5": "GND", "7": "GND", "8": "XOR_R", "9": "DIR_R", "10": "PWM_R",
       "11": "XOR_L", "12": "DIR_L", "13": "PWM_L", "14": "+5V"},
      "74HC86D", "C5955", "4 portes OU exclusif (2 utilisées)", "Nexperia 74HC86D,653")
YVX = 17.0
for n, net in ((13, "PWM_L"), (12, "DIR_L"), (10, "PWM_R"), (9, "DIR_R")):
    x, y = P("U6", n)
    tr(net, 0.3, (x, y + 0.975), (x, YVX)); via(net, x, YVX)
x1, y1 = P("U6", 1); x7, _ = P("U6", 7)
tr("GND", 0.4, (x1, y1 - 0.975), (x1, 8.4), (x7, 8.4), (x7, y1 - 0.975))
for n in (2, 4, 5):
    x, _ = P("U6", n); tr("GND", 0.4, (x, y1 - 0.975), (x, 8.4))
via("GND", x7 + 0.9, 8.4)
place("C9", "C_0603_1608Metric", 19.9, 14.2, 90, {"1": "GND", "2": "+5V"}, "100nF 50V X7R", "C14663",
      "Découplage 74HC86", "MLCC 0603 X7R (référence JLCPCB basic)")
x14, y14 = P("U6", 14)
tr("+5V", 0.4, (19.9, 14.975), (x14, y14 + 0.6), (x14, y14 + 0.975))
tr("GND", 0.4, (19.9, 13.425), (19.9, 10.0), (P("U6", 1)[0], 10.0))
# +5V du 74HC86 depuis la broche +5V du Nano (cuivre dessus)
tr("+5V", 0.4, NANO_PIN["+5V"], (18.9, NANO_PIN["+5V"][1] - 0.8), (18.9, 17.6), (19.9, 16.4), (19.9, 14.975))

# résistances série 10 k vers les entrées IN des demi-ponts (au pied du faisceau)
YR = 29.4
RIN = [("R2", "IN_LA", "DIR_L"), ("R3", "IN_LB", "XOR_L"), ("R4", "IN_RA", "DIR_R"), ("R5", "IN_RB", "XOR_R")]
for ref, inn, src in RIN:
    x = XL[inn]
    place(ref, R0603, x, YR, 90, {"1": src, "2": inn}, "10k", "C25804", "Série entrée IN (protection)", UR)
    tr(inn, 0.3, (x, YV_IN), (x, YR + 0.825))
dl, xl, dr, xr = (XL[n] for n in ("IN_LA", "IN_LB", "IN_RA", "IN_RB"))
x12 = P("U6", 12)[0]; x11, y11 = P("U6", 11); x9 = P("U6", 9)[0]; x8, y8 = P("U6", 8)
tr("DIR_L", 0.3, (x12, YVX), (x12, 17.8), (dl, 21.7), (dl, YR - 0.825))
tr("XOR_L", 0.3, (x11, y11 + 0.975), (x11, 19.0), (xl, 22.4), (xl, YR - 0.825))
tr("DIR_R", 0.3, (x9, YVX), (x9, 17.6), (dr, 21.7), (dr, YR - 0.825))
tr("XOR_R", 0.3, (x8, y8 + 0.975), (x8, 18.9), (xr, 22.5), (xr, YR - 0.825))

# liaisons Nano -> 74HC86 par la face dessous (passage entre les broches de la rangée droite)
tr("PWM_L", 0.3, NANO_PIN["D3"], (8.0, NANO_PIN["D3"][1]), (8.0, 17.78), (P("U6", 13)[0], 17.78),
   (P("U6", 13)[0], YVX), layer="B")
tr("PWM_R", 0.3, NANO_PIN["D5"], (4.0, 19.6), (4.0, 12.7), (P("U6", 10)[0], 12.7), (P("U6", 10)[0], YVX), layer="B")
tr("DIR_R", 0.3, NANO_PIN["D12"], (5.0, 6.8), (5.0, 10.16), (P("U6", 9)[0], 10.16), (P("U6", 9)[0], YVX), layer="B")
# DIR_L croise PWM_R par la face dessus sous le Nano
tr("DIR_L", 0.3, NANO_PIN["D9"], (3.575, NANO_PIN["D9"][1]), (3.575, 13.0), (6.5, 15.24)); via("DIR_L", 6.5, 15.24)
tr("DIR_L", 0.3, (6.5, 15.24), (P("U6", 12)[0], 15.24), (P("U6", 12)[0], YVX), layer="B")

# rappels à la masse des entrées de la porte (Nano en reset : moteurs freinés)
for ref, pin in (("R15", "D3"), ("R16", "D5"), ("R17", "D9"), ("R18", "D12")):
    x, y = NANO_PIN[pin]
    net = nano_net[pin]
    yy = y + (0.0 if pin != "D9" else -1.6)
    place(ref, R0603, 4.4, yy, 0, {"1": net, "2": "GND"}, "10k", "C25804", "Rappel à la masse " + net, UR)
    tr(net, 0.3, (x, y), (3.575, yy))

# ---- +5V : entrées INH des demi-ponts (face dessous) et broche +5V du Nano
YP5 = YVIA + 1.5
inh = [X - 1.27 for _, X, *_ in BRIDGES]
for x in inh:
    tr("+5V", 0.4, (x, YVIA), (x, YP5), layer="B")
tr("+5V", 0.5, (inh[-1], YP5), (15.0, YP5), (15.0, NANO_PIN["+5V"][1]), NANO_PIN["+5V"], layer="B")

# ---- servo : A0 -> 220 ohms -> J4 (passage par la face dessous le long du bord bas)
A0 = NANO_PIN["A0"]
place("R19", R0603, 14.4, A0[1], 0, {"1": "SERVO_SIG", "2": "SERVO_MCU"}, "220R", "C22962",
      "Protection sortie servo", UR)
tr("SERVO_MCU", 0.3, A0, (15.225, A0[1]))
tr("SERVO_SIG", 0.3, (13.575, A0[1]), (13.0, A0[1] - 0.6), (13.0, 2.2)); via("SERVO_SIG", 13.0, 2.2)
JS = P("J4", 1)
tr("SERVO_SIG", 0.3, (13.0, 2.2), (14.2, 1.0), (JS[0], 1.0), JS, layer="B")

# ---- LED d'état (OK verte sur A2, ERREUR rouge sur A1) et bus I2C, en haut à gauche
for pin, xv in (("A1", 10.5), ("A2", 11.5), ("A4", 12.5), ("A5", 13.5)):
    x, y = NANO_PIN[pin]
    tr(nano_net[pin], 0.3, (x, y), (xv + 0.6, y), (xv, y + 0.6), (xv, 44.5 if pin in ("A1", "A2") else 55.0))
tr("LED_ERR", 0.3, (10.5, 44.5), (6.5, 44.5), (6.5, 45.375))
tr("LED_OK", 0.3, (11.5, 44.5), (11.5, 45.5), (8.5, 45.5), (8.5, 46.375))
for rref, dref, net, x, col, code, mfr in (("R13", "D4", "LED_ERR", 6.5, "LED rouge", "C2286", "Hubei KENTO KT-0603R"),
                                          ("R14", "D3", "LED_OK", 8.5, "LED verte", "C72043", "Everlight 19-217/GHC-YR1S2/3T")):
    y0 = 46.2 if x == 6.5 else 47.2
    place(rref, R0603, x, y0, 90, {"1": net, "2": net + "_A"}, "1k", "C21190", "Limitation " + col, UR)
    place(dref, "LED_0603_1608Metric", x, y0 + 2.6, 270, {"1": "GND", "2": net + "_A"}, col, code,
          "Témoin " + ("erreur (ERR)" if "ERR" in net else "commande acceptée (OK)"), mfr)
    tr(net + "_A", 0.3, (x, y0 + 0.825), (x, y0 + 2.6 - 0.7875))
    tr("GND", 0.4, (x, y0 + 2.6 + 0.7875), (x, y0 + 4.4)); via("GND", x, y0 + 4.4)
tr("LED_ERR", 0.3, (6.5, 45.375), (6.5, 45.375))

YJ = 60.0
place("J5", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", 5.0, YJ, 0, {"1": "GND", "2": "+5V", "3": "SDA", "4": "SCL"},
      "I2C (GND/+5V/SDA/SCL)", "C144395", "Connecteur JST XH 4 points (même brochage que la carte tourelle)",
      "JST B4B-XH-A(LF)(SN)", cx=8.75, cy=YJ)
tr("SDA", 0.3, (12.5, 55.0), (12.5, 57.6), (10.0, 58.4), (10.0, YJ))
tr("SCL", 0.3, (13.5, 55.0), (13.5, 59.0), (12.5, 59.6), (12.5, YJ))
for ref, x, net in (("R10", 10.0, "SDA"), ("R11", 12.5, "SCL")):
    place(ref, R0603, x, 66.6, 90, {"1": net, "2": "PU"}, "4k7", "C23162", "Tirage " + net + " (via JP2)", UR)
    tr(net, 0.3, (x, YJ), (x, 65.775))
tr("PU", 0.3, (10.0, 67.425), (10.0, 68.4), (14.35, 68.4))
tr("PU", 0.3, (12.5, 67.425), (12.5, 68.4))
place("JP2", "SolderJumper-2_P1.3mm_Open", 15.0, 68.4, 0, {"1": "PU", "2": "+5V"}, "SJ ouvert", "",
      "Pont à souder : active les tirages I2C 4k7", "")
via("+5V", 16.9, 68.4); tr("+5V", 0.4, (15.65, 68.4), (16.9, 68.4))
tr("+5V", 0.5, (15.0, YP5), (16.9, 54.5), (16.9, 68.4), layer="B")
tr("+5V", 0.5, (15.0, YP5), (7.5, 56.0), (7.5, YJ), layer="B")
place("C10", "C_0805_2012Metric", 7.5, 55.8, 90, {"1": "GND", "2": "+5V"}, "10uF 25V X5R", "C15850",
      "Découplage +5V", "Samsung CL21A106KAYNNNE")
tr("+5V", 0.5, (7.5, YJ), (7.5, 56.75))
tr("GND", 0.5, (7.5, 54.85), (7.5, 53.6)); via("GND", 7.5, 53.6)
