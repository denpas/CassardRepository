# Carte_Propulsion – Historique de conception (31/10/2026)

## Demande
Carte à base d'Arduino Nano répondant au protocole Cassard reçu en I2C par le firmware du module propulsion
(adresse 2, commandes 12 à 18), pour piloter les deux moteurs à courant continu et le servo de gouvernail.

## Choix (validés par Pascal)
- Batterie **12 V**, moteurs de **2 à 5 A** chacun ; servo alimenté par un **régulateur sur la carte**.
- Ponts en H : **4 demi-ponts Infineon BTN8982TA** (TO-263-7, ~5 mΩ par transistor, limitation de courant,
  protection thermique, sortie de mesure IS). Les DRV88xx chaufferaient trop à 5 A.
- **Firmware ModulePropulsion inchangé** : il commande chaque moteur par PWM + sens. Une porte XOR 74HC86 forme
  la commande : demi-pont A = sens, demi-pont B = sens XOR PWM ; PWM 0 = freinage.
- Protection contre l'inversion de la batterie : P-MOSFET AOD4185. Réservoirs 2 x 470 µF + 100 nF au plus près.
- Servo : LM2596S-5.0, bobine 33 µH 12 x 12 mm, Schottky SS54, 2 x 220 µF (fiche TI : 12 V -> 5 V / 3 A).
- Logique (Nano, XOR, INH des ponts) alimentée par le +5V du bus I2C : ponts désactivés sans module central.
- Connecteur I2C JST XH identique à celui de la carte tourelle.

## Conception
- Carte 82 x 80 mm, 2 couches, générée par scripts (même chaîne que la carte tourelle) ; empreintes de la
  bibliothèque KiCad officielle ; DRC scripté OK ; Gerber relus par un lecteur indépendant.
- Bus 12 V en cuivre dessus sous les ponts ; liaisons logiques en face dessous ; 100 nF entre le VS d'un
  demi-pont et la masse du suivant (boucle de commutation la plus courte) ; cuivre 2 oz conseillé.
- Codes LCSC vérifiés en ligne le 31/10/2026 (BTN8982TA C74175, LM2596S-5.0 C116713, 74HC86D C5955,
  AOD4185 C400894, SS54 SMC C19272197, bobine C9400, borniers C474952, JST C144395...).
