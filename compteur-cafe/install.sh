#!/bin/sh
# Installe le compteur de café pour l'utilisateur courant (sans sudo).
# © 2027 - Tous droits réservés - Armand Gratier de Saint Louis.
set -e
SRC=$(cd "$(dirname "$0")" && pwd)
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
APP="$DATA/compteur-cafe"

if ! python3 -c "import PyQt6.QtWidgets, PyQt6.QtNetwork" 2>/dev/null; then
    echo "Il manque PyQt6. Installe-le puis relance ce script :"
    echo "  Kubuntu / Debian / Neon : sudo apt install python3-pyqt6"
    echo "  Fedora                  : sudo dnf install python3-pyqt6"
    echo "  Arch / Manjaro          : sudo pacman -S python-pyqt6"
    echo "  openSUSE                : sudo zypper install python3-PyQt6"
    exit 1
fi

mkdir -p "$APP" "$DATA/applications" "$DATA/icons/hicolor/scalable/apps"
cp "$SRC/compteur_cafe.py" "$APP/"

cat > "$DATA/applications/compteur-cafe.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Compteur de café
Comment=Compter ses cafés et ses décas
Exec=python3 "$APP/compteur_cafe.py"
Icon=/home/armand/TETO-OS/apps/compteur-cafe/teto_cafee.png
Terminal=false
Categories=Utility;
EOF

command -v kbuildsycoca6 >/dev/null && kbuildsycoca6 >/dev/null 2>&1 || true
echo "Installé ! Cherche « Compteur de café » dans le menu des applications."
