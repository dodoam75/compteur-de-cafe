#!/usr/bin/env python3
# © 2027 - Tous droits réservés - Armand Gratier de Saint Louis.
"""Compteur de café pour KDE Plasma (PyQt6 + SQLite) — thème TETO : noir / rose / rouge / orange."""
import csv
import os
import sqlite3
import sys
from calendar import monthrange
from datetime import date, datetime, time, timedelta
from pathlib import Path

from PyQt6.QtCore import QDateTime, QRectF, Qt, QTimer
from PyQt6.QtGui import (QAction, QColor, QIcon, QImageReader, QKeySequence,
                         QPainter, QPixmap, QShortcut)
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QDateTimeEdit, QDialog, QDialogButtonBox,
    QFileDialog, QFormLayout, QComboBox, QGridLayout, QHBoxLayout, QHeaderView,
    QLabel, QMainWindow, QMenu, QMessageBox, QPushButton, QSpinBox, QSystemTrayIcon,
    QTableWidget, QTableWidgetItem, QTabWidget, QToolTip, QVBoxLayout, QWidget,
)

APP_ID = "compteur-cafe"
NORMAL, DECA = "normal", "deca"
NOMS = {NORMAL: "Café", DECA: "Déca"}
# Palette TETO
FOND, PANNEAU, PANNEAU2 = "#000000", "#10070a", "#2a0a12"
ROSE, ROUGE, ORANGE = "#ff6f91", "#d9304f", "#ff9f43"
TEXTE, MUET, LIGNE = "#f2e6e9", "#6b5459", "#40101d"
COULEURS = {NORMAL: QColor(ROUGE), DECA: QColor(ROSE)}
TEXTE_BOUTON = {NORMAL: "#ffffff", DECA: "#000000"}  # lisible sur chaque fond

STYLE = f"""
QWidget {{ background: {FOND}; color: {TEXTE};
          font-family: 'JetBrains Mono', 'Noto Sans Mono', monospace; font-size: 13px; }}
QLabel {{ background: transparent; }}
QPushButton {{ background: {PANNEAU2}; color: {TEXTE}; border: 1px solid #642035;
              border-radius: 7px; padding: 8px 12px; }}
QPushButton:hover {{ border: 1px solid {ROSE}; color: {ROSE}; }}
QPushButton:pressed {{ background: #35101b; }}
QTabWidget::pane {{ border: 1px solid {LIGNE}; border-radius: 6px; top: -1px; }}
QTabBar::tab {{ background: {PANNEAU}; color: {MUET}; border: 1px solid {LIGNE};
               padding: 7px 14px; margin-right: 2px;
               border-top-left-radius: 6px; border-top-right-radius: 6px; }}
QTabBar::tab:hover {{ color: {ROSE}; }}
QTabBar::tab:selected {{ background: #35101b; color: {ROSE}; border-bottom-color: #35101b; }}
QTableWidget {{ background: #090407; alternate-background-color: {PANNEAU};
               gridline-color: {LIGNE}; border: 1px solid {LIGNE}; }}
QTableWidget::item:selected {{ background: #35101b; color: {ROSE}; }}
QHeaderView::section {{ background: {PANNEAU2}; color: {ROSE}; border: 0;
                       border-right: 1px solid {LIGNE}; padding: 6px; font-weight: bold; }}
QComboBox, QDateTimeEdit, QSpinBox {{ background: #090407; border: 1px solid #542033;
                           border-radius: 6px; padding: 5px; }}
QComboBox QAbstractItemView, QCalendarWidget QAbstractItemView {{
    background: #090407; selection-background-color: #35101b; selection-color: {ROSE}; }}
QCalendarWidget QWidget {{ background: #090407; }}
QMenu {{ background: #090407; border: 1px solid #542033; }}
QMenu::item:selected {{ background: #35101b; color: {ROSE}; }}
QToolTip {{ background: #090407; color: {TEXTE}; border: 1px solid {ROSE}; padding: 4px; }}
QScrollBar:vertical {{ background: {FOND}; width: 10px; }}
QScrollBar::handle:vertical {{ background: #542033; border-radius: 5px; min-height: 24px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
"""
# mg de caféine par tasse (repères : espresso 60 ml, et déca)
CAFEINE_DEFAUT = {NORMAL: 80, DECA: 4}
LIMITE_CAFEINE = 400  # mg par jour, repère EFSA pour un adulte (200 pendant la grossesse)
JOURS = ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]
MOIS = ["janv", "févr", "mars", "avr", "mai", "juin",
        "juil", "août", "sept", "oct", "nov", "déc"]
# (titre, unité, nombre) : périodes glissantes qui se terminent aujourd'hui
PERIODES = [("Jour", "j", 1), ("Semaine", "j", 7), ("Mois", "m", 1),
            ("3 mois", "m", 3), ("6 mois", "m", 6), ("Année", "m", 12)]


def moins_mois(d, n):
    y, m = divmod(d.year * 12 + d.month - 1 - n, 12)
    return date(y, m + 1, min(d.day, monthrange(y, m + 1)[1]))


def debut_periode(unite, n, aujourdhui):
    if unite == "j":
        return aujourdhui - timedelta(days=n - 1)
    return moins_mois(aujourdhui, n) + timedelta(days=1)


class Base:
    def __init__(self):
        racine = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
        dossier = racine / APP_ID
        dossier.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(dossier / "cafe.db")
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS cafe("
                            "id INTEGER PRIMARY KEY, quand TEXT NOT NULL, type TEXT NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS reglage("
                            "cle TEXT PRIMARY KEY, valeur INTEGER NOT NULL)")

    def cafeine(self):
        """mg de caféine par tasse, pour chaque type."""
        lus = dict(self.db.execute("SELECT cle, valeur FROM reglage"))
        return {t: lus.get(t, defaut) for t, defaut in CAFEINE_DEFAUT.items()}

    def regler_cafeine(self, valeurs):
        with self.db:
            self.db.executemany("INSERT OR REPLACE INTO reglage(cle, valeur) VALUES(?, ?)",
                                valeurs.items())

    def premier_jour(self):
        quand = self.db.execute("SELECT MIN(quand) FROM cafe").fetchone()[0]
        return datetime.fromisoformat(quand).date() if quand else date.today()

    def ajouter(self, type_, quand=None):
        quand = quand or datetime.now()
        with self.db:
            self.db.execute("INSERT INTO cafe(quand, type) VALUES(?, ?)",
                            (quand.isoformat(timespec="seconds"), type_))

    def supprimer(self, ids):
        with self.db:
            self.db.executemany("DELETE FROM cafe WHERE id=?", [(i,) for i in ids])

    def annuler_dernier(self):
        with self.db:
            self.db.execute("DELETE FROM cafe WHERE id=(SELECT MAX(id) FROM cafe)")

    def entre(self, debut, fin):
        """Cafés du jour `debut` au jour `fin` inclus."""
        lignes = self.db.execute(
            "SELECT id, quand, type FROM cafe WHERE quand >= ? AND quand < ? ORDER BY quand",
            (datetime.combine(debut, time()).isoformat(),
             datetime.combine(fin + timedelta(days=1), time()).isoformat()))
        return [(i, datetime.fromisoformat(q), t) for i, q, t in lignes]

    def tout(self):
        lignes = self.db.execute("SELECT id, quand, type FROM cafe ORDER BY quand DESC, id DESC")
        return [(i, datetime.fromisoformat(q), t) for i, q, t in lignes]


def decouper(titre, debut, fin, cafes):
    """Retourne les barres du graphique : [étiquette, détail, normal, déca]."""
    barres, index = [], {}

    def barre(cle, etiquette, detail):
        if cle not in index:
            index[cle] = len(barres)
            barres.append([etiquette, detail, 0, 0])

    if titre == "Jour":
        for h in range(24):
            barre(h, f"{h}h", f"{h}h à {h + 1}h")
        cle_de = lambda q: q.hour
    else:
        if titre in ("Semaine", "Mois"):
            cle_de = lambda q: q.date()
        elif titre in ("3 mois", "6 mois"):
            cle_de = lambda q: q.date() - timedelta(days=q.weekday())
        else:
            cle_de = lambda q: (q.year, q.month)
        d = debut
        while d <= fin:
            cle = cle_de(datetime.combine(d, time()))
            if titre == "Semaine":
                barre(cle, f"{JOURS[d.weekday()]} {d.day}", d.strftime("%d/%m/%Y"))
            elif titre == "Mois":
                barre(cle, str(d.day), d.strftime("%d/%m/%Y"))
            elif titre in ("3 mois", "6 mois"):
                barre(cle, cle.strftime("%d/%m"), f"Semaine du {cle:%d/%m/%Y}")
            else:
                barre(cle, MOIS[d.month - 1], f"{MOIS[d.month - 1]} {d.year}")
            d += timedelta(days=1)

    for _, quand, type_ in cafes:
        barres[index[cle_de(quand)]][2 if type_ == NORMAL else 3] += 1
    return barres


class Graphique(QWidget):
    """Histogramme empilé café / déca."""

    def __init__(self):
        super().__init__()
        self.barres, self.zones = [], []
        self.mg = dict(CAFEINE_DEFAUT)
        self.setMinimumHeight(200)
        self.setMouseTracking(True)

    def definir(self, barres, mg):
        self.barres, self.mg = barres, mg
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        texte = QColor(MUET).lighter(170)
        grille = QColor(MUET)
        grille.setAlpha(120)
        gauche, haut, bas = 36, 10, 24
        largeur, hauteur = self.width() - gauche - 4, self.height() - haut - bas
        maxi = max([b[2] + b[3] for b in self.barres] + [1])
        pas = max(1, -(-maxi // 4))
        sommet = pas * -(-maxi // pas)
        for v in range(0, sommet + 1, pas):
            y = haut + hauteur - hauteur * v / sommet
            p.setPen(grille)
            p.drawLine(gauche, int(y), gauche + largeur, int(y))
            p.setPen(texte)
            p.drawText(QRectF(0, y - 9, gauche - 6, 18),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, str(v))

        self.zones = []
        if not self.barres:
            return
        case = largeur / len(self.barres)
        saut = max(1, int(42 // case) + 1)
        for i, (etiquette, detail, normal, deca) in enumerate(self.barres):
            x = gauche + i * case
            y = haut + hauteur
            for valeur, type_ in ((normal, NORMAL), (deca, DECA)):
                h = hauteur * valeur / sommet
                y -= h
                p.fillRect(QRectF(x + case * 0.15, y, case * 0.7, h), COULEURS[type_])
            if i % saut == 0:
                p.setPen(texte)
                p.drawText(QRectF(x + case / 2 - 25, haut + hauteur + 4, 50, 18),
                           Qt.AlignmentFlag.AlignCenter, etiquette)
            self.zones.append((x, x + case, f"{detail}\nCafé : {normal}\nDéca : {deca}\n"
                               f"Caféine : {normal * self.mg[NORMAL] + deca * self.mg[DECA]} mg"))

    def mouseMoveEvent(self, e):
        for x1, x2, info in self.zones:
            if x1 <= e.position().x() < x2:
                QToolTip.showText(e.globalPosition().toPoint(), info, self)
                return
        QToolTip.hideText()


class PageStats(QWidget):
    def __init__(self, titre, unite, n):
        super().__init__()
        self.titre, self.unite, self.n = titre, unite, n
        v = QVBoxLayout(self)
        self.periode = QLabel()
        self.periode.setStyleSheet(f"color: {ORANGE}; font-weight: bold;")
        v.addWidget(self.periode)
        grille = QGridLayout()
        self.valeurs = {}
        for i, nom in enumerate(["Total", "Cafés", "Décas", "Moyenne / jour",
                                 "Record sur 1 jour", "Part de déca",
                                 "Caféine totale", "Caféine / jour", "Max caféine sur 1 jour"]):
            grille.addWidget(QLabel(nom), i // 3 * 2, i % 3, Qt.AlignmentFlag.AlignCenter)
            val = QLabel("0")
            val.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {ROSE};")
            grille.addWidget(val, i // 3 * 2 + 1, i % 3, Qt.AlignmentFlag.AlignCenter)
            self.valeurs[nom] = val
        v.addLayout(grille)
        self.graphique = Graphique()
        v.addWidget(self.graphique, 1)
        legende = QLabel(" &nbsp; ".join(
            f"<span style='color:{COULEURS[t].name()}'>■</span> {NOMS[t]}" for t in (NORMAL, DECA)))
        legende.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(legende)

    def actualiser(self, base):
        fin = date.today()
        debut = debut_periode(self.unite, self.n, fin)
        cafes = base.entre(debut, fin)
        total = len(cafes)
        deca = sum(t == DECA for _, _, t in cafes)
        mg = base.cafeine()
        par_jour, mg_jour = {}, {}
        for _, q, t in cafes:
            par_jour[q.date()] = par_jour.get(q.date(), 0) + 1
            mg_jour[q.date()] = mg_jour.get(q.date(), 0) + mg[t]
        jours = (fin - debut).days + 1
        # Les moyennes ne comptent pas les jours d'avant le tout premier café noté
        jours_suivis = (fin - max(debut, min(base.premier_jour(), fin))).days + 1
        total_mg = sum(mg_jour.values())
        moyenne_mg = round(total_mg / jours_suivis)
        max_mg = max(mg_jour.values(), default=0)
        for nom, valeur in {
            "Total": total, "Cafés": total - deca, "Décas": deca,
            "Moyenne / jour": f"{total / jours_suivis:.1f}".replace(".", ","),
            "Record sur 1 jour": max(par_jour.values(), default=0),
            "Part de déca": f"{round(100 * deca / total) if total else 0} %",
            "Caféine totale": f"{total_mg} mg",
            "Caféine / jour": f"{moyenne_mg} mg",
            "Max caféine sur 1 jour": f"{max_mg} mg",
        }.items():
            self.valeurs[nom].setText(str(valeur))
        # Orange au-dessus du repère quotidien
        for nom, valeur in (("Caféine / jour", moyenne_mg), ("Max caféine sur 1 jour", max_mg)):
            couleur = ORANGE if valeur > LIMITE_CAFEINE else ROSE
            self.valeurs[nom].setStyleSheet(
                f"font-size: 22px; font-weight: bold; color: {couleur};")
            self.valeurs[nom].setToolTip(f"Repère : {LIMITE_CAFEINE} mg par jour pour un adulte")
        self.periode.setText(f"Aujourd'hui, {fin:%d/%m/%Y}" if jours == 1
                             else f"Du {debut:%d/%m/%Y} au {fin:%d/%m/%Y}")
        self.graphique.definir(decouper(self.titre, debut, fin, cafes), mg)


class Fenetre(QMainWindow):
    def __init__(self, icone):
        super().__init__()
        self.base = Base()
        self.setWindowTitle("Compteur de café")
        self.setWindowIcon(icone)
        self.resize(760, 700)

        centre = QWidget()
        self.setCentralWidget(centre)
        v = QVBoxLayout(centre)

        boutons = QHBoxLayout()
        for type_, raccourci in ((NORMAL, "C"), (DECA, "D")):
            b = QPushButton(f"+ {NOMS[type_]}  ({raccourci})")
            b.setMinimumHeight(56)
            b.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {TEXTE_BOUTON[type_]};"
                            f"background: {COULEURS[type_].name()}; border-radius: 8px; border: 0;")
            b.clicked.connect(lambda _, t=type_: self.ajouter(t))
            QShortcut(QKeySequence(raccourci), self, lambda t=type_: self.ajouter(t))
            boutons.addWidget(b)
        v.addLayout(boutons)

        actions = QHBoxLayout()
        for texte, fonction in (("Annuler le dernier ajout", self.annuler),
                                ("Ajouter à une autre date…", self.ajouter_date),
                                ("Exporter en CSV…", self.exporter),
                                ("Caféine…", self.regler_cafeine)):
            b = QPushButton(texte)
            b.clicked.connect(fonction)
            actions.addWidget(b)
        v.addLayout(actions)

        self.onglets = QTabWidget()
        self.pages = [PageStats(*p) for p in PERIODES]
        for page in self.pages:
            self.onglets.addTab(page, page.titre)

        historique = QWidget()
        h = QVBoxLayout(historique)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Date", "Heure", "Type"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        h.addWidget(self.table)
        sup = QPushButton("Supprimer la sélection")
        sup.clicked.connect(self.supprimer)
        h.addWidget(sup)
        self.onglets.addTab(historique, "Historique")
        v.addWidget(self.onglets, 1)

        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(icone, self)
            menu = QMenu(self)
            for texte, fonction in (("+ Café", lambda: self.ajouter(NORMAL)),
                                    ("+ Déca", lambda: self.ajouter(DECA)),
                                    ("Ouvrir", self.montrer),
                                    ("Quitter", QApplication.quit)):
                a = QAction(texte, self)
                a.triggered.connect(lambda _, f=fonction: f())
                menu.addAction(a)
            self.tray.setContextMenu(menu)
            self.tray.activated.connect(self.clic_tray)
            self.tray.show()

        # Pour que « aujourd'hui » reste juste après minuit
        self.minuteur = QTimer(self)
        self.minuteur.timeout.connect(self.actualiser)
        self.minuteur.start(60_000)
        self.actualiser()

    def montrer(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def clic_tray(self, raison):
        if raison == QSystemTrayIcon.ActivationReason.Trigger:
            self.hide() if self.isVisible() else self.montrer()

    def closeEvent(self, e):
        if self.tray:  # reste dans la boîte à miniatures
            self.hide()
            e.ignore()
        else:
            e.accept()
            QApplication.quit()

    def ajouter(self, type_, quand=None):
        self.base.ajouter(type_, quand)
        self.actualiser()

    def annuler(self):
        self.base.annuler_dernier()
        self.actualiser()

    def ajouter_date(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Ajouter à une autre date")
        f = QFormLayout(dlg)
        quand = QDateTimeEdit(QDateTime.currentDateTime())
        quand.setDisplayFormat("dd/MM/yyyy HH:mm")
        quand.setCalendarPopup(True)
        quand.setMaximumDateTime(QDateTime.currentDateTime())
        type_ = QComboBox()
        for t in (NORMAL, DECA):
            type_.addItem(NOMS[t], t)
        f.addRow("Date et heure", quand)
        f.addRow("Type", type_)
        ok = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                              QDialogButtonBox.StandardButton.Cancel)
        ok.accepted.connect(dlg.accept)
        ok.rejected.connect(dlg.reject)
        f.addRow(ok)
        if dlg.exec():
            self.ajouter(type_.currentData(), quand.dateTime().toPyDateTime())

    def regler_cafeine(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Caféine par tasse")
        f = QFormLayout(dlg)
        champs = {}
        for t, mg in self.base.cafeine().items():
            champs[t] = QSpinBox()
            champs[t].setRange(0, 500)
            champs[t].setSuffix(" mg")
            champs[t].setValue(mg)
            f.addRow(NOMS[t], champs[t])
        f.addRow(QLabel("Repères : espresso 80 mg, filtre 200 ml 90 mg, déca 4 mg.\n"
                        "Le changement s'applique aussi à l'historique."))
        ok = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                              QDialogButtonBox.StandardButton.Cancel)
        ok.accepted.connect(dlg.accept)
        ok.rejected.connect(dlg.reject)
        f.addRow(ok)
        if dlg.exec():
            self.base.regler_cafeine({t: c.value() for t, c in champs.items()})
            self.actualiser()

    def supprimer(self):
        lignes = {i.row() for i in self.table.selectedIndexes()}
        if not lignes:
            return
        if QMessageBox.question(self, "Supprimer", f"Supprimer {len(lignes)} entrée(s) ?") \
                == QMessageBox.StandardButton.Yes:
            self.base.supprimer(
                [self.table.item(r, 0).data(Qt.ItemDataRole.UserRole) for r in lignes])
            self.actualiser()

    def exporter(self):
        chemin, _ = QFileDialog.getSaveFileName(self, "Exporter", "cafes.csv", "CSV (*.csv)")
        if not chemin:
            return
        try:
            with open(chemin, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["date", "heure", "type", "cafeine_mg"])
                mg = self.base.cafeine()
                for _, q, t in reversed(self.base.tout()):
                    w.writerow([f"{q:%d/%m/%Y}", f"{q:%H:%M}", NOMS[t], mg[t]])
        except OSError as erreur:
            QMessageBox.warning(self, "Export impossible", str(erreur))

    def actualiser(self):
        for page in self.pages:
            page.actualiser(self.base)
        cafes = self.base.tout()
        # Évite de perdre la sélection à chaque minute
        signature = [c[0] for c in cafes]
        if signature != getattr(self, "signature", None):
            self.signature = signature
            self.table.setRowCount(len(cafes))
            for r, (i, q, t) in enumerate(cafes):
                for c, texte in enumerate((f"{q:%d/%m/%Y}", f"{q:%H:%M}", NOMS[t])):
                    item = QTableWidgetItem(texte)
                    item.setData(Qt.ItemDataRole.UserRole, i)
                    self.table.setItem(r, c, item)
        if self.tray:
            jour = self.base.entre(date.today(), date.today())
            deca = sum(t == DECA for _, _, t in jour)
            mg = self.base.cafeine()
            self.tray.setToolTip(f"Aujourd'hui : {len(jour) - deca} café(s), {deca} déca(s), "
                                 f"{sum(mg[t] for _, _, t in jour)} mg de caféine")


IMAGE_ICONE = "/home/armand/TETO-OS/apps/compteur-cafe/teto_cafee.png"


def charger_icone():
    lecteur = QImageReader(IMAGE_ICONE)
    lecteur.setDecideFormatFromContent(True)  # même si l'extension ne correspond pas
    image = lecteur.read()
    if image.isNull():
        print("Image illisible :", lecteur.errorString())
        return QIcon.fromTheme("coffee")
    image = image.scaled(128, 128, Qt.AspectRatioMode.KeepAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
    return QIcon(QPixmap.fromImage(image))


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    app.setApplicationName(APP_ID)
    app.setDesktopFileName(APP_ID)

    # Une seule instance : relancer l'appli réaffiche la fenêtre
    nom = f"{APP_ID}-{os.getuid()}"
    prise = QLocalSocket()
    prise.connectToServer(nom)
    if prise.waitForConnected(200):
        return 0
    QLocalServer.removeServer(nom)
    serveur = QLocalServer()
    serveur.listen(nom)

    icone = charger_icone()
    fenetre = Fenetre(icone)
    app.setQuitOnLastWindowClosed(False)
    serveur.newConnection.connect(
        lambda: (serveur.nextPendingConnection().close(), fenetre.montrer()))
    fenetre.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
