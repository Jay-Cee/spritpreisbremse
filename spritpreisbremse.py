#!/usr/bin/env python3
"""Spritpreisbremse: Markenpreise abrufen, auswerten, Seite bauen, hochladen.

  spritpreisbremse.py            alles nacheinander (so ruft Cron es auf)
  spritpreisbremse.py --test     nur abrufen und anzeigen, nichts speichern
  spritpreisbremse.py --seite    nur die Seite aus den vorhandenen Daten bauen
  spritpreisbremse.py --upload   nur die fertige Seite hochladen
  spritpreisbremse.py --neuberechnen
                                 alle Preise aus den gespeicherten Originalseiten
                                 neu auslesen und Abweichungen melden
  spritpreisbremse.py --sichern DATEI
                                 Datenbank im laufenden Betrieb kopieren

Braucht nur Python ab 3.9 und für den Upload das Programm "sftp".
Hier steht nur der Ablauf, die Arbeit machen die Bausteine im Ordner bremse/.
"""
import argparse
import configparser
import gzip
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

from bremse import abruf, auswertung, datenbank, seiten, upload
from bremse.gemeinsam import STUNDEN, ZEITZONE, Fehler

ORDNER = Path(__file__).resolve().parent
DATENBANK = ORDNER / "daten" / "spritpreise.sqlite"
WEB = ORDNER / "web"


def testen(cfg):
    roh = abruf.abrufen(cfg["seite"]["adresse"])
    for z in abruf.preise_aus(roh):
        print(f"{z['marke']:<20}{z['stationen']:>6}  E10 {z['e10'] / 1000:.3f}"
              f"  Diesel {z['diesel'] / 1000:.3f}")
    gepackt = len(gzip.compress(roh, 9))
    print(f"Seite: {len(roh) / 1000:.0f} KB, komprimiert {gepackt / 1000:.0f} KB, "
          f"bei {len(STUNDEN)} Abrufen am Tag rund "
          f"{gepackt * len(STUNDEN) * 365 / 1e6:.0f} MB im Jahr.")


def sammeln(db, jetzt, cfg):
    roh = abruf.abrufen(cfg["seite"]["adresse"])
    try:
        zeilen = abruf.preise_aus(roh)
    except Fehler as e:
        datenbank.speichern(db, roh, None, jetzt)
        raise Fehler(f"{e} Die Originalseite ist gespeichert.")
    status = datenbank.speichern(db, roh, zeilen, jetzt)
    print({"ok": f"{len(zeilen)} Marken gespeichert.",
           "nachts": "Gespeichert, zählt aber nicht in die Durchschnitte: "
                     "Nachts sind viele Tankstellen geschlossen.",
           "unveraendert": "Preise unverändert seit dem letzten Abruf, "
                           "nicht doppelt gezählt."}[status])


def quartale_abschliessen(db, jetzt, cfg):
    for q in datenbank.offene_quartale(db, jetzt):
        liste, n = auswertung.rangliste(datenbank.preise_im_quartal(db, q), cfg)
        datenbank.ergebnis_festschreiben(db, q, liste, n)
        if liste:
            print(f"{q[1]}. Quartal {q[0]} abgeschlossen, am teuersten: {liste[0][0]}.")


def seiten_bauen(db, jetzt, cfg):
    quartale_abschliessen(db, jetzt, cfg)
    fertig = seiten.alle_seiten(datenbank.laden(db, jetzt), jetzt, cfg,
                                datenbank.ergebnisse_laden(db))
    WEB.mkdir(parents=True, exist_ok=True)
    for name, html in fertig.items():
        (WEB / name).write_text(html, encoding="utf-8")
    if not seiten.hat_impressum(cfg):
        print("Hinweis: In config.ini fehlen die Angaben zum Impressum.")
    print(f"Seite gebaut: {WEB / 'index.html'}")


def hochladen(cfg):
    dateien = [WEB / name for name in seiten.dateinamen(cfg)]
    upload.hochladen(cfg["strato"], [d for d in dateien if d.exists()])


def alles(db, jetzt, cfg):
    """Erst sammeln, dann der Rest: Ein Fehler bei Seite oder Upload kostet keine Daten."""
    try:
        sammeln(db, jetzt, cfg)
        ok = True
    except Fehler as e:      # Seite trotzdem bauen, damit der Hinweis erscheint
        print(f"FEHLER: {e}", file=sys.stderr)
        ok = False
    seiten_bauen(db, jetzt, cfg)
    return ok


def argumente():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group()
    for name in ("test", "seite", "upload", "neuberechnen"):
        g.add_argument(f"--{name}", action="store_true")
    g.add_argument("--sichern", metavar="DATEI")
    return p.parse_args()


def konfiguration():
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(ORDNER / "config.beispiel.ini", encoding="utf-8")
    cfg.read(ORDNER / "config.ini", encoding="utf-8")
    return cfg


def main():
    a, cfg = argumente(), konfiguration()
    jetzt = datetime.now(ZEITZONE)
    print(f"--- {jetzt:%d.%m.%Y %H:%M}")
    ok = True
    try:
        if a.test:
            testen(cfg)
        elif a.upload:
            hochladen(cfg)
        else:
            with closing(datenbank.oeffnen(DATENBANK)) as db:
                if a.neuberechnen:
                    datenbank.neuberechnen(db, abruf.preise_aus)
                elif a.sichern:
                    datenbank.sichern(db, a.sichern)
                elif a.seite:
                    seiten_bauen(db, jetzt, cfg)
                else:
                    ok = alles(db, jetzt, cfg)
                    hochladen(cfg)
    except Fehler as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        ok = False
    except sqlite3.Error as e:
        print(f"FEHLER in der Datenbank: {e}", file=sys.stderr)
        ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
