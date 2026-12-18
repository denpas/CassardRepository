# Documentation

## Pilotage

| Document | Contenu |
| --- | --- |
| [Architecture](./pilotage/architecture.md) | Composants, flux d'une commande, responsabilités de chaque carte |
| [Protocole](./pilotage/protocole.md) | Trames WebSocket et I2C, authentification, plages de valeurs |
| [Sécurité](./pilotage/securite.md) | Mot de passe, trames signées, Wi-Fi, arrêt sur perte de liaison, mise en service |
| [Interface de pilotage](./pilotage/interface-pilotage.md) | Écrans de l'application web |
| [Montage et déploiement](./pilotage/montage-et-deploiement.md) | Brochage, câblage du R4 WiFi, compilation, téléversement, dépannage |

## Carte_Tourelle100mm

| Document | Contenu |
| --- | --- |
| [Dossier technique (PDF)](./Carte_Tourelle100mm/Carte_Tourelle100mm_Documentation.pdf) | Schéma, carte, fabrication, firmware, câblage du maître R4 WiFi |
| [Présentation](./Carte_Tourelle100mm/README.txt) | Brochages, commande du PCB, vérifications effectuées |
| [Historique de conception](./Carte_Tourelle100mm/RECAP_CONVERSATION.md) | Choix, révisions, prestataires et coûts |
| [Images](./Carte_Tourelle100mm/img/) | Schéma (PDF, SVG, PNG), rendus de la carte, plan d'assemblage, câblage |
| [Aperçu 3D interactif](./Carte_Tourelle100mm/apercu_3d.html) | Carte à l'échelle avec Nano, jack, connecteurs (se tourne à la souris) ; relancer avec `outils/ouvrir-apercu-3d.sh` |
| [Interconnexion R4 WiFi / Carte_Tourelle100mm (PowerPoint)](./Carte_Tourelle100mm/Interconnexion_R4_Tourelle100mm.pptx) | Alimentations, bus I2C, câblage J4, points de firmware à adapter, mise en service |

Les fichiers de fabrication et les scripts qui génèrent carte, Gerber et dossier
sont dans [materiel/Carte_Tourelle100mm](../materiel/Carte_Tourelle100mm/).

## Carte_Propulsion

| Document | Contenu |
| --- | --- |
| [Dossier technique (PDF)](./Carte_Propulsion/Carte_Propulsion_Documentation.pdf) | Deux moteurs (4 demi-ponts BTN8982TA) et servo de gouvernail, protocole Cassard (I2C 2) |
| [Présentation](./Carte_Propulsion/README.txt) | Brochages, commande du PCB, vérifications effectuées |
| [Historique de conception](./Carte_Propulsion/RECAP_CONVERSATION.md) | Choix techniques et composants |
| [Images](./Carte_Propulsion/img/) | Schéma (PDF, SVG, PNG), rendus de la carte, plan d'assemblage |

Fabrication et scripts : [materiel/Carte_Propulsion](../materiel/Carte_Propulsion/).

## Navire

- [Fiche technique de la frégate D614](./navire/D614%20Fiche%20technique.docx)
- Site de la maquette : http://freg.vsl-vaunage.fr/

## Propulsion

[propulsion/](./propulsion/) : calcul hélice / moteur brushless, simulation du
mode proportionnel (`SimulationModuleProportionnel.xlsx`), catalogues
d'hélices (Raboesch), notes et schémas sur le pas et le glissement d'une hélice.

## Matériel

- [Brochage de l'Arduino Nano (DuinoEDU)](./materiel/Brochage_Arduino_Nano_DuinoEDU.png)

## Historique

[historique/](./historique/) : tableurs de la première conception du protocole
(commandes SETUP et EXECUTION, identifiants, broches). Ils décrivent un
protocole plus riche que celui implémenté ; la référence actuelle est
[pilotage/protocole.md](./pilotage/protocole.md).
