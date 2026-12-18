Carte_Tourelle100mm - Dossier rév. 1.5 - 31/10/2026 (carte rév. 1.2, anciennement SERVO-I2C NANO)
=========================================

Carte esclave I2C pilotant 2 servomoteurs, à base d'Arduino Nano.
Carte 37,5 x 49 mm, 2 couches, alimentation des servos séparée (jack DC 5,5x2,1).

CONTENU (chemins depuis la racine du dépôt CassardRepository)
  docs/Carte_Tourelle100mm/Carte_Tourelle100mm_Documentation.pdf   Dossier technique complet (à lire en premier)
  docs/Carte_Tourelle100mm/img/schematic.pdf|svg|png          Schéma électrique
  docs/Carte_Tourelle100mm/img/pcb_top.png, pcb_bottom.png    Rendus de la carte
  docs/Carte_Tourelle100mm/img/assembly_top.png               Plan d'assemblage
  docs/Carte_Tourelle100mm/apercu_3d.html                     Aperçu 3D interactif (ouvrir dans un navigateur, ou
                                          outils/ouvrir-apercu-3d.sh) ; img/apercu_3d.png = capture
  docs/Carte_Tourelle100mm/Interconnexion_R4_Tourelle100mm.pptx   Présentation : interconnexion avec le UNO R4 WiFi

  materiel/Carte_Tourelle100mm/fabrication/Carte_Tourelle100mm_gerber.zip   >>> FICHIER À ENVOYER AU FABRICANT <<<
  materiel/Carte_Tourelle100mm/fabrication/gerber/                     Gerber RS-274X X2 + perçages Excellon (détail)
  materiel/Carte_Tourelle100mm/fabrication/assembly/BOM_JLCPCB.csv     Nomenclature CMS (format JLCPCB)
  materiel/Carte_Tourelle100mm/fabrication/assembly/CPL_JLCPCB.csv     Placement CMS (format JLCPCB)
  materiel/Carte_Tourelle100mm/fabrication/assembly/BOM_complete.csv   Nomenclature complète (séparateur ;)

  firmware/Carte_Tourelle100mm/servo_i2c_nano/                Sketch Arduino (esclave I2C, 2 servos)
                                          -> votre protocole se code dans protocole.cpp
  firmware/Carte_Tourelle100mm/test_maitre/                   Sketch de test côté maître (Arduino 5 V quelconque)
  firmware/Carte_Tourelle100mm/maitre_uno_r4_wifi/            Maître Arduino UNO R4 WiFi (remplace UNO + PHPOC) :
                                          page web http://<ip>/ + WebSocket ws://<ip>:81/ -> I2C
                                          -> renseigner arduino_secrets.h ; protocole dans carte_servo.cpp
  docs/Carte_Tourelle100mm/img/cablage_uno_r4_wifi.png|pdf    Câblage du R4 WiFi vers J4

  materiel/Carte_Tourelle100mm/sources/                                Scripts Python ayant généré carte, Gerber, doc
                                          (python3 board.py = DRC ; gerbers.py ; render.py ;
                                           schematic.py ; bom.py ; docs.py)

COMMANDE PCB (rappel)
  2 couches - FR-4 1,6 mm - cuivre 1 oz - HASL sans plomb - 37,5 x 49 mm
  3 trous oblongs métallisés (jack : 1 x 3,5 mm centre, 1 x 3 mm manchon et contact) dans le fichier PTH (G85)

BROCHAGES
  J1 jack   : centre = + servos (4,8-8,4 V), manchon = GND ; PJ-002AH (5 A), ≈ 3 A en continu (Q1)
  J2/J3     : S + -   (servo 1 = A0, servo 2 = A1)
  J4 JST XH : 1 GND, 2 +5V (alimente le Nano), 3 SDA (A4), 4 SCL (A5)
  JP2       : fermer pour activer les pull-ups 4k7
  D3 (ACT)  : LED jaune sur A3, flashe à chaque commande transmise à un servo
  JP1       : fermer pour alimenter le Nano par J1 (J1 <= 5,5 V, sans +5V sur J4)

MAÎTRE UNO R4 WIFI
  R4 GND -> J4-1   R4 5V -> J4-2   R4 SDA -> J4-3   R4 SCL -> J4-4   (pas le Qwiic, 3,3 V)
  Fermer JP2 (pull-ups), laisser JP1 ouvert.
  Bibliothèques : paquet « Arduino UNO R4 Boards » + « WebSockets » (Links2004) >= 2.5.1
  Commandes WebSocket : S1=90  S2=45  U1=1500  R1  R2  ?

VÉRIFICATIONS EFFECTUÉES
  - DRC scripté : isolements >= 0,20 mm, cuivre/bord >= 0,40 mm, connectivité de tous les nets
  - Gerber et perçages relus avec un lecteur indépendant (gerbonara)
  - Firmwares compilés avec arduino-cli (29/10/2026) : servo_i2c_nano et test_maitre (Nano, bibliothèque
    Servo 1.3.0), maitre_uno_r4_wifi (UNO R4 WiFi, WebSockets 2.7.2)
  - Vérification complète avant fabrication (31/10/2026, carte rév. 1.2) :
      * Gerber et perçages relus par un lecteur indépendant : isolement min. 0,30 mm, cuivre/bord 0,40 mm,
        couronnes >= 0,30 mm, 16 nets continus, aucun court-circuit, vernis ouvert sur toutes les pastilles
      * empreinte du jack comparée à la fiche PJ-002AH rév. 1.09 ; brochage du Nano comparé au plan
      * corrigé : oblong du contact central du jack 1 x 3 -> 1 x 3,5 mm ; crème à braser retirée de JP1/JP2
        (risque de pont) ; sérigraphie épaissie (traits >= 0,15 mm) ; codes LCSC (J4 = C144395, C1 = C432359,
        barrettes C2935909 / C2932676, fabricants des LED)
  - Codes LCSC contrôlés le 31/10/2026 : confirmer stock et prix au moment de la commande
