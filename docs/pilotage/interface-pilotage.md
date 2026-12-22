# Interface de pilotage

Cette documentation décrit les écrans web du module central (Arduino UNO R4
WiFi). Les pages, en HTML statique, sont écrites dans `web/` (racine du dépôt),
compressées dans le firmware par `outils/generer-pages-web.py` et servies par la
carte sur le port 80 ; elles utilisent la feuille de style
commune `app.css`, ainsi que deux scripts partagés :

- `_cassard-link.js` : liaison WebSocket authentifiée et signature des trames
  (voir [securite.md](./securite.md)); fournit aussi le renvoi vers la page de
  connexion quand aucune clé de pilotage n'est présente.
- `_cassard-trim.js` : composant « trim » de radiocommande (levier strié,
  rainure graduée, boutons de pas) utilisé par les écrans Propulsion et Tourelle.

## Identité visuelle et navigation

Les écrans de commande **Propulsion & direction** et **Tourelle 100 mm**
reproduisent la face d'une radiocommande de modélisme : coque gris métal vissée,
poignées caoutchouc, sérigraphies, accents orange et trims. Ils sont conçus pour l'iPhone 16e en portrait (390 × 844 points,
zones de sécurité comprises) et restent centrés sur un écran plus large. Le
voyant orange du pupitre s'allume une fois connecté.

Les autres écrans (connexion, tableau de bord, console) gardent la présentation en cartes claires.

Tous les écrans partagent le même bandeau bleu marine, sur une ligne et aux
mêmes positions : logo CASSARD (retour au tableau de bord), titre de l'écran,
puis à droite le témoin de connexion (ou « Déconnecter » sur le tableau de
bord).

## Connexion au bateau

Saisir le mot de passe, c'est se connecter au bateau. La page de connexion
ouvre la coquille `web/pilotage.html`, qui établit aussitôt **une seule
liaison** avec le module central et la garde pendant toute la session :

- les écrans (menu, propulsion, tourelle, console) s'affichent dans des cadres qui restent chargés : passer d'un
  écran à l'autre ne coupe pas la liaison et conserve les réglages (le moteur
  garde sa consigne pendant qu'on règle la tourelle) ; le bouton retour du
  navigateur ramène à l'écran précédent ;
- si la liaison tombe, la coquille se reconnecte toute seule toutes les 2 s
  (témoin « Reconnexion… ») ; le central ayant mis le navire en sécurité, les
  pupitres reviennent au neutre ;
- plusieurs postes (téléphones, tablettes) peuvent être connectés en même
  temps, chacun avec sa propre session : en ouvrir un nouveau ne coupe pas les
  autres. Leurs commandes sont toutes exécutées, la dernière reçue l'emporte ;
- un mot de passe refusé par le bateau ramène à la page de connexion ;
- « Déconnecter » (tableau de bord) coupe la liaison et efface la clé.

Un écran ouvert seul (par son adresse) passe par la coquille.

## Écrans

### 1. Connexion — `web/index.html`

Page d'accueil avec le champ « Mot de passe de pilotage ». Le mot de passe
n'est pas envoyé : le navigateur en dérive la clé de signature des commandes et
la garde pour l'onglet en cours, puis ouvre la coquille, qui se connecte au
bateau. Un mot de passe erroné ramène ici avec « Mot de passe refusé par le
bateau ». Voir [securite.md](./securite.md).

### 2. Tableau de bord — `web/_CassardMenu.html`

Présente sous forme de cartes les accès à Propulsion & direction, Tourelle
100 mm et à la Console. Le lien
« Déconnecter » coupe la liaison et efface la clé de pilotage de l'onglet. Les pages de commande
renvoient vers la connexion si aucune clé n'est présente. Les réglages Wi-Fi se
font dans le firmware (`CassardWifi.h`), plus depuis une page.

### 3. Propulsion & direction — `web/_CassardPropulsion.html`

L'écran reproduit la face d'une radiocommande de modélisme (type Spektrum DX6i)
et est mis en page pour l'iPhone 16e (390 × 844 points, zones de sécurité
comprises); sur un écran plus large, la radiocommande reste centrée.

- **Manche vu de dessus** : dessiné sur canvas (platine vissée, cadre carré en
  aluminium brossé à quatre repères, graduations tous les 10 % de course,
  soufflet caoutchouc, pommeau moleté). Il se pilote au toucher, à la souris ou avec les flèches du clavier.
  L'axe avant / arrière règle la puissance de -100 à +100 %, l'axe bâbord /
  tribord commande la direction de -90 à +90°. La grille est carrée, comme sur une
  radiocommande : dans un coin, on obtient à la fois 100 % de puissance et 90°
  de barre. Au relâchement, il revient au
  neutre et envoie l'arrêt moteur (commande 14) et le recentrage du gouvernail
  (commande 17).
- **Trim moteur vertical, à droite du manche** : levier strié dans une rainure
  graduée, boutons AV / AR (pas de 5 %); synchronisé avec le manche. Une valeur
  positive envoie la commande 12, une valeur négative la commande 13 et zéro
  l'arrêt (commande 14).
- **Trim direction horizontal, sous le manche** : boutons BÂB / TRI (pas de 5°);
  les valeurs négatives envoient le braquage à gauche (16), les valeurs positives
  celui à droite (15) et le centre le recentrage (17).
- **Liaison** : le voyant et les barres orange s'allument une fois connecté ; à
  chaque connexion, le pupitre repart du neutre et envoie la réactivité
  affichée.
- **Écran LCD** : affiche puissance, direction et réactivité.
- **Trim de réactivité** vertical, à droite de l'écran : réactivité moteur de 0
  à 5 (un cran par niveau, boutons RÉA+ / RÉA−), commande 18 du module 2. Elle
  règle le mélange différentiel des moteurs (voir [protocole.md](./protocole.md)).

Les commandes sont transmises au WebSocket du module central (port 81). Les
modifications combinées sont regroupées avant l'envoi pour limiter la cadence
des trames. Le relâchement du joystick envoie immédiatement les deux commandes
de sécurité. Une perte de connexion ne produit pas de commandes différées.

### 4. Tourelle 100 mm — `web/_CassardTourelle.html`

Même coque et mêmes trims que le pupitre propulsion, au format iPhone 16e
vertical (390 × 844), sans défilement : les deux vues se partagent la hauteur.

- **Vue de dessus** (en haut), redessinée en SVG d'après le plan de la
  tourelle vue de dessus; le contour de la coque a été rendu symétrique par
  rapport à l'axe du canon (le plan d'origine ne l'était pas), les détails
  intérieurs (trappons, aérations) sont conservés. L'avant du navire est en haut. On saisit la
  tourelle au doigt ou à la souris et on la fait pivoter autour de son axe,
  de 60° à bâbord à 60° à tribord. Un cadran gradué (tous les 5°, repères à 0,
  30 et 60°) et un index orange indiquent l'azimut.
- **Trim d'azimut** sous la vue de dessus : boutons BÂB / TRI (pas de 5°),
  levier à glisser, synchronisé avec la vue.
- **Vue de profil** (en bas), redessinée d'après le plan de profil (côté
  gauche), le canon étant une pièce séparée : on saisit le
  canon et on l'incline autour de ses tourillons, de l'horizontale (0°) à 80°.
  Cadran gradué de 0 à 80° avec index orange.
- **Trim d'élévation** vertical à droite de la vue de profil : boutons HAUT /
  BAS (pas de 5°).
- **Liaison** : le voyant orange s'allume une fois connecté ; la position
  courante est envoyée à chaque connexion.

À chaque changement, la page envoie les deux coordonnées dans une trame
unique de commande 4 au module 1 (regroupées toutes les 80 ms). L'azimut
servo vaut `90 + rotation` (30 à 150, 90 = axe du navire, au-delà de 90 =
tribord) ; l'élévation servo vaut l'angle du canon (0 à 80). **Le sens de
rotation réel du servo d'azimut et la course mécanique jusqu'à 80° doivent être
vérifiés sur la maquette** avant usage.


### Manette de jeu — `web/_CassardManette.html`, `web/_cassard-gamepad.js`

Option : une manette PS4 ou PS5, couplée en Bluetooth à l'iPhone (en USB sur un
ordinateur), peut piloter le bateau. L'application la lit par l'API Gamepad du
navigateur et envoie les mêmes trames signées que le toucher ; le firmware ne
change pas. Rien n'est piloté tant que la case « Autoriser le pilotage à la
manette » de l'écran Manette n'est pas cochée.

- **Écran Manette** (carte « Manette de jeu » du tableau de bord) : activation, état
  de la manette, affichage en direct des axes et des touches, affectation de
  chaque commande (bouton « Assigner », puis bouger le stick ou appuyer sur la
  touche), inversion d'un axe, zone morte des sticks, retour aux valeurs d'origine.
  Les réglages sont gardés dans le `localStorage` de l'appareil.
- **Propulsion** : stick gauche vertical = puissance, horizontal = direction (valeurs
  du manche tactile), croix haut / bas = réactivité, croix = arrêt immédiat. Des
  gâchettes peuvent s'ajouter à la puissance. Le stick revenu au neutre rend la
  main : arrêt moteur et barre au centre. Le toucher du manche reste prioritaire.
- **Tourelle** : stick droit = vitesse d'azimut et d'élévation (la tourelle reste en
  place quand le stick est lâché), rond = recentrer.
- **Tableau de bord** : Options démarre ou coupe la puissance.
- **Tous les écrans** : une fois l'option validée, la manette pilote propulsion, tourelle
  et alimentation quel que soit l'écran affiché (la coquille garde les trois écrans de
  commande chargés en arrière-plan).
- **Sécurité** : débrancher la manette ou désactiver l'option ramène la propulsion à l'arrêt.
  Un badge « MANETTE » s'affiche dans l'en-tête quand elle pilote.

Affectation d'origine (DualShock 4, mappage standard) : axes 0 et 1 = stick
gauche, 2 et 3 = stick droit ; touches 0 croix, 1 rond, 9 Options, 12 / 13 haut / bas.

### 5. Console — `web/_CassardDebug.html`

Permet de saisir une trame brute (par exemple `2,14,255`), de l'envoyer sur la
connexion active — la page la signe automatiquement — et d'effacer l'historique
des trames envoyées. L'écran signale si la connexion
n'est pas établie avant l'envoi.

## Connexion et limites fonctionnelles

La connexion unique est ouverte par la coquille (voir « Connexion au bateau »).
Le point WebSocket utilisé est `ws://<hôte>:81/`, avec le sous-protocole `cassard`, via
`_cassard-link.js` qui authentifie la liaison et signe chaque
trame. Le témoin ne passe à « Connecté » qu'après acceptation du mot de passe
par le navire; il ne confirme pas
l'exécution d'une commande par un actionneur. Les messages et plages de
commandes sont détaillés dans [protocole.md](./protocole.md).

## Simulation

Le [simulateur](../../outils/simulateur/README.md) fait tourner ces écrans face
à une carte maître et deux cartes Nano simulées, avec un tableau de bord de
leurs réactions, sans matériel : `python3 outils/simulateur/simulateur.py`.
