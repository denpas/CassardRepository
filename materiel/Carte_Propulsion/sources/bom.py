"""BOM (nomenclature) et fichier de placement (CPL) au format JLCPCB"""
import csv, os
import board as B

OUT = os.path.join(os.path.dirname(__file__), "..", "fabrication")
os.makedirs(os.path.join(OUT, "assembly"), exist_ok=True)

# lignes complémentaires (non placées sur la carte)
extra = [dict(ref="U1-SOCK", value="Barrette femelle 1x15 2,54 mm (x2)", fp="PinSocket_1x15_P2.54mm_Vertical",
              smd=False, lcsc="C2932676", desc="Support du Nano (hauteur 8,5 mm)", mfr="Kinghelm KH-2.54FH-1X15P-H8.5")]

# CMS assemblés par JLCPCB (les traversants et le Nano sont soudés à la main)
def assembled(p):
    return p["smd"] and not p["fp"].startswith("SolderJumper")

def groups():
    g = {}
    for p in B.parts + extra:
        g.setdefault((p["value"], p["fp"]), []).append(p)
    return g

def refkey(r):
    import re
    m = re.match(r"([A-Z]+)(\d*)", r)
    return (m.group(1), int(m.group(2) or 0))

def write():
    rows = []
    with open(os.path.join(OUT, "assembly", "BOM_complete.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Repères", "Qté", "Valeur", "Empreinte", "Montage", "Référence fabricant", "LCSC", "Description"])
        for (val, fp), ps in sorted(groups().items(), key=lambda kv: refkey(min(p["ref"] for p in kv[1]))):
            refs = ",".join(sorted((p["ref"] for p in ps), key=refkey))
            qty = 2 if refs == "U1-SOCK" else len(ps)
            mont = "Aucun (pont à souder)" if fp.startswith("SolderJumper") else ("CMS" if ps[0]["smd"] else "Traversant")
            row = [refs, qty, val, fp, mont, ps[0]["mfr"], ps[0]["lcsc"], ps[0]["desc"]]
            w.writerow(row); rows.append(row)
    with open(os.path.join(OUT, "assembly", "BOM_JLCPCB.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp), ps in groups().items():
            if assembled(ps[0]):
                code = ps[0]["lcsc"].split()[0] if ps[0]["lcsc"].startswith("C") else ""
                w.writerow([val, ",".join(sorted((p["ref"] for p in ps), key=refkey)), fp, code])
    with open(os.path.join(OUT, "assembly", "CPL_JLCPCB.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for p in sorted(B.parts, key=lambda p: refkey(p["ref"])):
            if assembled(p):
                w.writerow([p["ref"], f"{p['x']:.3f}mm", f"{p['y']:.3f}mm", "Top", p["rot"] % 360])
    return rows

if __name__ == "__main__":
    for r in write():
        print(r[:3], r[6])
