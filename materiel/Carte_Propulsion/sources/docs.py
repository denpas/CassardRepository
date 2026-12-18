"""Documentation PDF Carte_Propulsion"""
import os, csv
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image,
                                Table, TableStyle, PageBreak, KeepTogether)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import board as B

ROOT = os.path.join(os.path.dirname(__file__), "..")
# Documentation de la carte : docs/Carte_Propulsion à la racine du dépôt
DOCS = os.path.join(ROOT, "..", "..", "docs", "Carte_Propulsion")
IMG = os.path.join(DOCS, "img")
def police(nom):
    """Police DejaVu : celle du système (Linux) ou, à défaut, celle fournie par matplotlib (macOS, Windows)."""
    systeme = os.path.join("/usr/share/fonts/truetype/dejavu", nom)
    if os.path.exists(systeme):
        return systeme
    import matplotlib
    return os.path.join(matplotlib.get_data_path(), "fonts", "ttf", nom)


pdfmetrics.registerFont(TTFont("DV", police("DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DVB", police("DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DVM", police("DejaVuSansMono.ttf")))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")

ACC = colors.HexColor("#0b5d2a")
st = dict(
    h1=ParagraphStyle("h1", fontName="DVB", fontSize=15, textColor=ACC, spaceBefore=8, spaceAfter=6),
    h2=ParagraphStyle("h2", fontName="DVB", fontSize=11.5, textColor=colors.HexColor("#222"), spaceBefore=8, spaceAfter=4),
    p=ParagraphStyle("p", fontName="DV", fontSize=9.3, leading=13.2, spaceAfter=4),
    small=ParagraphStyle("s", fontName="DV", fontSize=8, leading=10.5, textColor=colors.HexColor("#444")),
    cell=ParagraphStyle("c", fontName="DV", fontSize=8, leading=10),
    cellb=ParagraphStyle("cb", fontName="DVB", fontSize=8, leading=10, textColor=colors.white),
    code=ParagraphStyle("code", fontName="DVM", fontSize=7.8, leading=10, backColor=colors.HexColor("#f2f2f2"),
                        borderPadding=4, spaceAfter=6, leftIndent=4),
    warn=ParagraphStyle("w", fontName="DV", fontSize=9, leading=12.5, backColor=colors.HexColor("#fff4e5"),
                        borderColor=colors.HexColor("#e8a33d"), borderWidth=0.6, borderPadding=6, spaceBefore=4, spaceAfter=8),
    title=ParagraphStyle("t", fontName="DVB", fontSize=26, textColor=ACC, leading=32),
    sub=ParagraphStyle("st", fontName="DV", fontSize=13, textColor=colors.HexColor("#333"), leading=18),
)
P = lambda t, s="p": Paragraph(t, st[s])

def table(rows, widths, header=True):
    data = [[Paragraph(str(c), st["cellb"] if (header and i == 0) else st["cell"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if header else 0)
    sty = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bbb")),
           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        sty += [("BACKGROUND", (0, 0), (-1, 0), ACC)]
        sty += [("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f4f8f5")) for i in range(2, len(rows), 2)]
    t.setStyle(TableStyle(sty))
    return t

def img(name, width_mm):
    from reportlab.lib.utils import ImageReader
    path = os.path.join(IMG, name)
    w, h = ImageReader(path).getSize()
    return Image(path, width=width_mm * mm, height=width_mm * mm * h / w)

def footer(c, doc):
    c.saveState()
    c.setFont("DV", 7.5); c.setFillColor(colors.HexColor("#666"))
    c.drawString(18 * mm, 10 * mm, "Carte_Propulsion - Dossier technique - Rév. 1.0 - 31/10/2026")
    c.drawRightString(192 * mm, 10 * mm, f"Page {doc.page}")
    c.setStrokeColor(ACC); c.setLineWidth(0.6); c.line(18 * mm, 13 * mm, 192 * mm, 13 * mm)
    c.restoreState()

def build():
    from PIL import Image
    Image.open(os.path.join(IMG, "schematic.png")).rotate(90, expand=True).save(os.path.join(IMG, "schematic_rot.png"))
    out = os.path.join(DOCS, "Carte_Propulsion_Documentation.pdf")
    doc = BaseDocTemplate(out, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                          bottomMargin=18 * mm, title="Carte_Propulsion - Dossier technique",
                          author="Pascal Denicou", subject="Carte de propulsion du Cassard : 2 moteurs et servo de gouvernail par I2C")
    doc.addPageTemplates([PageTemplate("p", [Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height)], onPage=footer)])
    s = []
    s += [Spacer(1, 18 * mm), P("Carte_Propulsion", "title"),
          P("Carte esclave I2C du module propulsion du Cassard :<br/>deux moteurs à courant continu et servo de gouvernail", "sub"),
          Spacer(1, 6 * mm),
          P("Dossier technique - Révision 1.0 - 31 octobre 2026<br/>Carte rév. 1.0 - Arduino Nano - protocole Cassard (adresse I2C 2)", "p"),
          Spacer(1, 6 * mm), img("pcb_top.png", 100), Spacer(1, 6 * mm),
          table([["Contenu du dossier", ""],
                 ["1. Présentation et caractéristiques", "6. Nomenclature (BOM)"],
                 ["2. Architecture et choix techniques", "7. Faire fabriquer la carte"],
                 ["3. Schéma électrique", "8. Assemblage et mise en service"],
                 ["4. Connecteurs et brochage", "9. Firmware"],
                 ["5. Circuit imprimé", "10. Points de vigilance"]], [87, 87]),
          PageBreak()]

    s += [P("1. Présentation et caractéristiques", "h1"),
          P("La Carte_Propulsion remplace le câblage du module propulsion : un <b>Arduino Nano</b> enfiché reçoit "
            "les trames du module central (Arduino UNO R4 WiFi) sur le bus I2C, à l'adresse 2, et pilote les "
            "<b>deux moteurs à courant continu</b> du navire et le <b>servo du gouvernail</b>. Elle répond au "
            "protocole Cassard (commandes 12 à 18 : marche avant / arrière, arrêt, barre, recentrage, réactivité) "
            "avec le firmware <i>ModulePropulsion</i> existant, <b>sans modification</b>."),
          table([["Paramètre", "Valeur"],
                 ["Dimensions", f"{B.W:.0f} x {B.H:.0f} mm, 2 couches, 1,6 mm, cuivre 2 oz conseillé ; 4 trous M3"],
                 ["Alimentation", "Batterie 12 V (8 à 18 V), bornier à vis J1, protection contre l'inversion (Q1)"],
                 ["Moteurs", "2 ponts en H de 2 demi-ponts Infineon BTN8982TA : 5 A par moteur en continu prévus, "
                             "~10 mΩ par branche, limitation de courant et protection thermique intégrées"],
                 ["Commande moteur", "Firmware actuel : une PWM (D3 / D5) et un sens (D9 / D12) par moteur ; "
                                     "une porte XOR 74HC86 forme la commande du pont en H"],
                 ["Servo gouvernail", "J4 (S / + / -), signal A0 via 220 Ω, alimenté en 5 V par un régulateur LM2596 (2,5 A)"],
                 ["Bus I2C", "J5 JST XH 4 points GND / +5V / SDA / SCL (même brochage que la carte tourelle) ; "
                             "le +5V du bus alimente le Nano et la logique"],
                 ["Mesure de courant", "Sorties IS des ponts : moteur gauche sur A7, moteur droit sur A6 (lecture facultative)"],
                 ["Témoins", "D3 verte OK (A2), D4 rouge ERR (A1) pilotées par le firmware ; D5 verte PWR (5 V servo)"]],
                [38, 136]),
          P("2. Architecture et choix techniques", "h1"),
          P("<b>Demi-ponts BTN8982TA.</b> Pour 2 à 5 A par moteur sous 12 V, les circuits intégrés de pont en H "
            "courants (DRV88xx) chauffent trop. Les NovalithIC d'Infineon associent un MOSFET P côté haut et un "
            "MOSFET N côté bas (~5 mΩ chacun) : à 5 A, chaque branche dissipe environ 0,25 W, dans un boîtier "
            "TO-263 soudé sur une grande surface de cuivre. Deux demi-ponts forment un pont en H par moteur. "
            "Chaque circuit intègre la limitation de courant, la protection thermique et une sortie de mesure IS."),
          P("<b>Compatibilité avec le firmware.</b> Le firmware ModulePropulsion commande chaque moteur par une "
            "broche de vitesse (PWM) et une broche de sens. La carte applique le sens au demi-pont A et "
            "« sens XOR PWM » au demi-pont B : en avant, A est à la masse et B hache la tension ; en arrière, A "
            "est au 12 V et B hache en sens inverse. Une PWM nulle met les deux sorties au même potentiel : le "
            "moteur est freiné. Les entrées de la porte sont rappelées à la masse (R15 à R18) : pendant le reset "
            "du Nano, les moteurs restent freinés."),
          P("<b>Alimentations.</b> Q1 (P-MOSFET AOD4185) protège la carte d'une batterie branchée à l'envers. Le "
            "bus 12 V passe sous les ponts, découplé par 2 x 470 µF et 7 x 100 nF au plus près des broches VS. Le "
            "servo est alimenté en 5 V par un régulateur à découpage LM2596 (150 kHz, inductance 33 µH, diode "
            "SS54). Le Nano, la porte XOR et les entrées INH des ponts sont alimentés par le +5V du bus I2C, "
            "fourni par le module central : sans module central, les ponts sont désactivés."),
          PageBreak(),
          P("3. Schéma électrique", "h1"),
          P("Le schéma est aussi fourni en pleine résolution dans <i>docs/Carte_Propulsion/img/</i> (PDF, SVG, PNG)."),
          img("schematic_rot.png", 150), PageBreak()]

    s += [P("4. Connecteurs et brochage", "h1"),
          table([["Repère", "Rôle", "Brochage"],
                 ["J1", "Batterie 12 V (bornier à vis 5,08 mm)", "+ en haut (repère « + »), - en bas"],
                 ["J2", "Moteur gauche (bornier à vis)", "M+ = sortie U2, M- = sortie U3"],
                 ["J3", "Moteur droit (bornier à vis)", "M+ = sortie U4, M- = sortie U5"],
                 ["J4", "Servo de gouvernail (barrette 1x3)", "S (signal, A0) / + (5 V) / - (GND)"],
                 ["J5", "Bus I2C (JST XH 4 points)", "1 GND, 2 +5V, 3 SDA (A4), 4 SCL (A5)"],
                 ["JP2", "Pont à souder (ouvert)", "Fermer pour activer les tirages 4k7 de SDA / SCL"]], [16, 64, 94]),
          P("Si un moteur tourne à l'envers, inverser ses deux fils sur le bornier. Le module central impose déjà "
            "des tirages sur le bus : laisser JP2 ouvert, sauf bus sans tirages.", "small"),
          P("Broches du Nano", "h2"),
          table([["Broche", "Fonction", "Broche", "Fonction"],
                 ["D3 (PWM)", "Vitesse moteur gauche", "A0", "Signal servo gouvernail"],
                 ["D9", "Sens moteur gauche", "A1", "LED rouge ERR"],
                 ["D5 (PWM)", "Vitesse moteur droit", "A2", "LED verte OK"],
                 ["D12", "Sens moteur droit", "A4 / A5", "SDA / SCL (I2C esclave, adresse 2)"],
                 ["+5V", "Logique, depuis J5", "A7 / A6", "Mesure IS moteur gauche / droit"]], [24, 63, 24, 63]),
          P("Ce brochage est celui du firmware ModulePropulsion (docs/pilotage/montage-et-deploiement.md).", "small"),
          P("5. Circuit imprimé", "h1"),
          Table([[img("pcb_top.png", 84), img("pcb_bottom.png", 84)]], colWidths=[87 * mm, 87 * mm]),
          PageBreak(),
          table([["Paramètre", "Valeur"],
                 ["Couches", "2, plans de masse sur les deux faces"],
                 ["Matériau / épaisseur", "FR-4, 1,6 mm"],
                 ["Cuivre", "<b>2 oz (70 µm) conseillé</b> (bus 12 V et sorties moteurs jusqu'à 10 A) ; 1 oz possible "
                            "jusqu'à environ 3 A par moteur"],
                 ["Piste / isolement min.", "0,30 mm / 0,30 mm (plans), 0,20 mm (DRC)"],
                 ["Perçages", "vias 0,4 et 0,5 mm ; borniers 1,3 mm ; 4 trous M3 non métallisés (NPTH)"],
                 ["Finition", "HASL sans plomb (ENIG possible)"]], [50, 124]),
          P("Plan d'assemblage", "h2"), img("assembly_top.png", 150), PageBreak()]

    rows = [["Repères", "Qté", "Valeur", "Référence", "LCSC"]]
    with open(os.path.join(ROOT, "fabrication", "assembly", "BOM_complete.csv"), encoding="utf-8") as f:
        r = csv.reader(f, delimiter=";"); next(r)
        for row in r:
            rows.append([row[0].replace(",", ", "), row[1], row[2], row[5], row[6]])
    s += [P("6. Nomenclature (BOM)", "h1"), table(rows, [38, 9, 37, 60, 30]),
          P("Codes LCSC relevés le 31/10/2026 ; vérifier stock et prix au moment de la commande. Les composants "
            "traversants (borniers, condensateurs électrolytiques, barrettes, Nano) se soudent à la main.", "small"),
          PageBreak()]

    s += [P("7. Faire fabriquer la carte", "h1"),
          table([["Étape", "Action"],
                 ["1", "Envoyer <b>Carte_Propulsion_gerber.zip</b> (materiel/Carte_Propulsion/fabrication/). "
                       f"Dimensions {B.W:.0f} x {B.H:.0f} mm, 2 couches, détectées automatiquement."],
                 ["2", "Paramètres : FR-4 1,6 mm, <b>cuivre extérieur 2 oz</b>, HASL sans plomb."],
                 ["3", "Assemblage : face Top, BOM_JLCPCB.csv et CPL_JLCPCB.csv. Contrôler dans l'aperçu "
                       "l'orientation de U2-U5 et U7 (semelle vers le haut / la gauche comme sur le plan), Q1, U6 "
                       "(repère de la broche 1), D2 (barre = cathode, côté inductance) et des LED."],
                 ["4", "Composants à souder à la main : J1-J5, C1, C2, C7, C8, barrettes du Nano."]], [14, 160]),
          P("8. Assemblage et mise en service", "h1"),
          table([["#", "Test", "Attendu"],
                 ["1", "Résistance entre + et - de J1 (Nano retiré)", "Pas de court-circuit (charge des condensateurs)"],
                 ["2", "J1 alimenté en 12 V par une alimentation limitée à 300 mA, sans moteurs", "LED PWR allumée, 5 V sur J4 +"],
                 ["3", "Batterie inversée (test facultatif, courant limité)", "Aucun courant : Q1 bloque"],
                 ["4", "Nano programmé, J5 relié au module central", "Le central voit l'adresse 2 ; LED OK allumée"],
                 ["5", "Interface : marche avant 30 %, moteurs en l'air", "Les deux moteurs tournent ; arrêt = freinage"],
                 ["6", "Interface : barre à droite puis recentrage", "Le servo suit ; les moteurs se différencient selon la réactivité"]],
                [8, 90, 76]),
          P("9. Firmware", "h1"),
          P("La carte est pilotée par le sketch existant <b>firmware/ModulePropulsion</b> (bibliothèque "
            "CassardControl) : adresse I2C 2, broches D3 / D9 (moteur gauche), D5 / D12 (moteur droit), A0 (servo), "
            "A2 / A1 (LED OK / ERR). Rien n'est à modifier. Compilation : <i>arduino-cli compile --fqbn "
            "arduino:avr:nano --libraries firmware/libraries firmware/ModulePropulsion</i>. Les fréquences de PWM "
            "par défaut (490 Hz sur D3, 980 Hz sur D5) conviennent aux BTN8982TA."),
          P("10. Points de vigilance", "h1"),
          P("• <b>Courant</b> : 5 A par moteur en continu avec cuivre 2 oz ; les BTN8982TA limitent "
            "d'eux-mêmes le courant de calage (plusieurs dizaines d'ampères), donc <b>protéger la batterie par un "
            "fusible</b> (15 A) sur le fil +. "
            "• <b>Tension</b> : 8 à 18 V (condensateurs 25 V, Vgs de Q1 ±20 V). "
            "• <b>Servo</b> : 5 V, 2,5 A au plus (inductance 3 A). "
            "• <b>Sans module central</b> (pas de +5V sur J5), les ponts sont désactivés : c'est voulu. "
            "• <b>Empreintes</b> : reprises de la bibliothèque KiCad officielle ; vérifier qu'une référence de "
            "remplacement a le même boîtier. "
            "• <b>Validation</b> : DRC scripté et relecture des Gerber par un lecteur indépendant ; commander "
            "d'abord une petite série et faire les essais du §8 avant de brancher la batterie de navigation."),
          P("Historique", "h2"),
          table([["Rév.", "Date", "Modification"], ["1.0", "31/10/2026", "Version initiale"]], [15, 25, 134])]
    doc.build(s)
    return out

if __name__ == "__main__":
    print(build())
