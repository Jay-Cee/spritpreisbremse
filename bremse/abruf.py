"""Holt die Preisseite aus dem Internet und liest die Markentabelle aus.

Baut kraftstoffbilliger.de seine Seite um, muss nur diese Datei angepasst werden.
"""
import re
import unicodedata
import urllib.request
from html.parser import HTMLParser

from .gemeinsam import Fehler

QUELLE = "https://kraftstoffbilliger.de/spritpreise"
MIN_MARKEN = 8               # weniger Zeilen: Seite wurde vermutlich umgebaut
PREIS_MIN, PREIS_MAX = 800, 4000   # plausibler Bereich in Zehntelcent


def abrufen(adresse):
    """Liefert die Preisseite unverändert als Bytes. adresse steht in der Kennung, falls gesetzt."""
    kennung = "Spritpreisbremse/1.0" + (f" (+{adresse})" if adresse else "")
    anfrage = urllib.request.Request(QUELLE, headers={"User-Agent": kennung})
    try:
        with urllib.request.urlopen(anfrage, timeout=30) as antwort:
            return antwort.read()
    except OSError as e:
        raise Fehler(f"Abruf fehlgeschlagen: {e}")


def preise_aus(roh):
    """Bytes der Seite -> [{"marke", "stationen", "e10", "diesel"}, ...]"""
    return auslesen(roh.decode("utf-8", "replace"))


def auslesen(html):
    parser = Tabellen()
    parser.feed(html)
    for tabelle in parser.tabellen:
        kopf = [z.lower() for z in tabelle[0]] if tabelle else []
        if not {"marke", "stationen", "e10", "diesel"} <= set(kopf):
            continue
        zeilen = []
        for zellen in tabelle[1:]:
            if len(zellen) != len(kopf):
                continue
            z = dict(zip(kopf, zellen))
            if not re.search(r"\d", z["e10"]) or not re.search(r"\d", z["diesel"]):
                continue     # Marke gerade ohne Preis
            zeilen.append({
                "marke": z["marke"],
                "stationen": int(re.sub(r"\D", "", z["stationen"]) or 0),
                "e10": preis(z["e10"]),
                "diesel": preis(z["diesel"]),
            })
        if len(zeilen) < MIN_MARKEN:
            raise Fehler(f"Nur {len(zeilen)} Marken gefunden, Seite umgebaut?")
        return zeilen
    raise Fehler("Tabelle 'Spritpreise nach Marke' nicht gefunden, Seite umgebaut?")


def preis(text):
    """'1,93¹', '1,931' oder '1,931 €' -> 1931 (Zehntelcent)."""
    t = re.sub(r"\s", "", unicodedata.normalize("NFKC", text)).rstrip("€")
    m = re.fullmatch(r"(\d)[,.](\d{3})", t)
    if not m:
        raise Fehler(f"Preis nicht lesbar: {text!r}")
    wert = int(m[1] + m[2])
    if not PREIS_MIN <= wert <= PREIS_MAX:
        raise Fehler(f"Preis unplausibel: {text!r}")
    return wert


class Tabellen(HTMLParser):
    """Sammelt alle Tabellen der Seite als Listen von Textzellen."""

    def __init__(self):
        super().__init__()
        self.tabellen, self.zelle = [], None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tabellen.append([])
        elif tag == "tr" and self.tabellen:
            self.tabellen[-1].append([])
        elif tag in ("td", "th") and self.tabellen and self.tabellen[-1]:
            self.zelle = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.zelle is not None:
            self.tabellen[-1][-1].append(" ".join("".join(self.zelle).split()))
            self.zelle = None

    def handle_data(self, data):
        if self.zelle is not None:
            self.zelle.append(data)
