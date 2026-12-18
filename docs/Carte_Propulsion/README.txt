Carte_Propulsion - Dossier rév. 1.0 - 31/10/2026 (carte rév. 1.0)
=================================================================

Carte esclave I2C (adresse 2, protocole Cassard) du module propulsion, à base d'Arduino Nano :
deux moteurs à courant continu (4 demi-ponts Infineon BTN8982TA) et servo de gouvernail.
Carte 82 x 80 mm, 2 couches, cuivre 2 oz conseillé. Firmware : firmware/ModulePropulsion, inchangé.

CONTENU (chemins depuis la racine du dépôt CassardRepository)
  docs/Carte_Propulsion/Carte_Propulsion_Documentation.pdf   Dossier technique (à lire en premier)
  docs/Carte_Propulsion/img/                                  Schéma (PDF, SVG, PNG), rendus, plan d'assemblage
  materiel/Carte_Propulsion/fabrication/Carte_Propulsion_gerber.zip   >>> FICHIER À ENVOYER AU FABRICANT <<<
  materiel/Carte_Propulsion/fabrication/gerber/               Gerber RS-274X X2 + perçages Excellon
  materiel/Carte_Propulsion/fabrication/assembly/             BOM_JLCPCB.csv, CPL_JLCPCB.csv, BOM_complete.csv
  materiel/Carte_Propulsion/sources/                          Scripts Python (board.py = carte et DRC,
                                                              gerbers.py, render.py, schematic.py, bom.py, docs.py)

COMMANDE PCB
  2 couches - FR-4 1,6 mm - cuivre 2 oz - HASL sans plomb - 82 x 80 mm - 4 trous M3

BROCHAGES
  J1 batterie 12 V (8-18 V) : + en haut, - en bas ; fusible 15 A conseillé sur le fil +
  J2 moteur gauche (U2 / U3), J3 moteur droit (U4 / U5) : borniers à vis 5,08 mm
  J4 servo gouvernail : S (A0 via 220 ohms) / + (5 V, LM2596) / -
  J5 JST XH : 1 GND, 2 +5V (alimente Nano et logique), 3 SDA (A4), 4 SCL (A5)
  JP2 : fermer pour activer les tirages I2C 4k7 (laisser ouvert avec le module central)
  Nano : D3 PWM / D9 sens moteur gauche, D5 PWM / D12 sens moteur droit, A2 LED OK, A1 LED ERR,
         A7 / A6 mesure de courant moteur gauche / droit (facultative)

PRINCIPE
  Demi-pont A = sens, demi-pont B = sens XOR PWM (74HC86) : PWM 0 = moteur freiné.
  Entrées XOR rappelées à la masse : moteurs freinés pendant le reset du Nano.
  INH des ponts sur le +5V du bus I2C : sans module central, les ponts sont désactivés.

VÉRIFICATIONS EFFECTUÉES (31/10/2026)
  - DRC scripté : isolements >= 0,20 mm, cuivre/bord >= 0,40 mm, connectivité de tous les nets
  - Gerber et perçages relus par un lecteur indépendant : 35 nets continus, aucun court-circuit,
    vernis ouvert sur toutes les pastilles, pas de crème sur JP2, sérigraphie >= 0,15 mm hors pastilles
  - Empreintes reprises de la bibliothèque KiCad officielle ; brochage BTN8982TA vérifié sur la fiche
    Infineon (rév. 1.0) ; LM2596 (bobine 33 µH, Schottky 5 A) selon la fiche TI
  - Codes LCSC relevés le 31/10/2026 ; vérifier stock, prix et orientations dans l'aperçu JLCPCB
