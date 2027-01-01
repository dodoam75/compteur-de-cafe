.............. Avant Instalation ..............


Verifie que tu as bien python3 et PyQt6 installer sinon il ne risque de ne pas fonctionner les icon risque aussi de ne pas fonctionner regarde le chapitre modifaction pour savoir comment les affiche corectement

Pour verifier si il sont la tu as ces commande : 

Kubuntu, Ubuntu, Debian, KDE Neon, Mint : " dpkg -s python3 python3-pyqt6 | grep -E '^(Package|Status|Version)' "

Fedora : " rpm -q python3 python3-pyqt6 "

Arch, Manjaro, EndeavourOS " pacman -Q python python-pyqt6 "

openSUSE " rpm -q python3 python3-PyQt6 "


Pour les installer tu as ces commande :

Kubuntu, Ubuntu, Debian, KDE Neon, Mint : " sudo apt update && sudo apt install python3 python3-pyqt6 "

Fedora : " sudo dnf install python3 python3-pyqt6 "

Arch, Manjaro, EndeavourOS : " sudo pacman -Syu python python-pyqt6 "

openSUSE : " sudo zypper install python3 python3-PyQt6 "



.............. Instalation ..............


Telecharger le fichier dans "Téléchargement" depuis github si il ne vienne pas de la je ne peux garantire sont fonctionnement (https://github.com/dodoam75/compteur-de-cafe)

Accède au fichier avec :
    " cd ~/Téléchargements "

decompresse le fichier avec :
    " tar xzf compteur-cafe.tar.gz "

Lance l'installation avec :
    " cd compteur-cafe "

Puis :
    " sh install.sh "

Pour l'ouvrire cherche « Compteur de café » dans le menu des applications



.............. Modification ..............

Pour chnager les couleurs on modifira les ligne 26 à 30 du fichier "compteur_cafe.py"

Pour changer les formes on modifira les ligne 33 à 61 du fichier "compteur_cafe.py"

Pour changer l'icon on modifira la ligne 488 du fichier "compteur_cafe.py" et la ligne 26 du fichier "install.sh" avec le chemin vers l'image (en png)


© 2027 - Tous droits réservés - Armand Gratier de Saint Louis.


!!Attention!! Apres chaque modification il faudra refaire le prossécuse d'installation avec cd et sh
