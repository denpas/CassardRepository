#!/bin/sh
# Ouvre l'aperçu 3D interactif de la Carte_Tourelle100mm dans le navigateur par défaut.
# Le fichier est autonome (aucune connexion ni bibliothèque requise).
ICI=$(cd "$(dirname "$0")" && pwd)
PAGE="$ICI/../docs/Carte_Tourelle100mm/apercu_3d.html"
if command -v open >/dev/null 2>&1; then open "$PAGE"; else xdg-open "$PAGE"; fi
