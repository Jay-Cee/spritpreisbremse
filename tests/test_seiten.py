import unittest
from datetime import datetime, timedelta

from bremse import seiten
from bremse.abruf import preise_aus
from bremse.gemeinsam import ZEITZONE
from tests.beispiel import konfiguration, preisseite

JETZT = datetime(2027, 5, 18, 13, 17, tzinfo=ZEITZONE)
ERGEBNIS = {(2027, 1): ([("Beta & Co", 2210.0), ("Alpha", 2200.0)], 1300)}


def daten(wann=JETZT):
    return [{**z, "zeitpunkt": wann} for z in preise_aus(preisseite())]


class Seiten(unittest.TestCase):
    def setUp(self):
        self.cfg = konfiguration()

    def bauen(self, zeilen, ergebnisse):
        return seiten.alle_seiten(zeilen, JETZT, self.cfg, ergebnisse)

    def test_startseite_nennt_beide_marken(self):
        html = self.bauen(daten(), ERGEBNIS)["index.html"]
        self.assertIn("nicht bei: Beta &amp; Co<", html)
        self.assertIn("ab 1.7. für ein Quartal nicht bei Alpha tanken", html)
        self.assertIn("2,20<sup>0</sup>", html)

    def test_ohne_daten(self):
        fertig = self.bauen([], {})
        self.assertIn("in Kürze", fertig["index.html"])
        self.assertIn("Der erste steht am 1.7.2027 fest", fertig["preistraeger.html"])

    def test_veraltete_daten_werden_gemeldet(self):
        html = self.bauen(daten(JETZT - timedelta(days=2)), {})["index.html"]
        self.assertIn("kamen keine neuen", html)

    def test_preistraeger(self):
        html = self.bauen(daten(), ERGEBNIS)["preistraeger.html"]
        self.assertIn("gewonnen hat:", html)
        self.assertIn("von mir ignoriert im 2. Quartal 2027", html)

    def test_impressum_nur_mit_angaben(self):
        self.assertNotIn("impressum.html", self.bauen(daten(), {}))
        self.cfg["impressum"].update(name="Erika Muster", strasse="Beispielweg 1", ort="12345 Ort")
        fertig = self.bauen(daten(), {})
        self.assertIn("Erika Muster<br>Beispielweg 1", fertig["impressum.html"])
        self.assertIn('href="impressum.html"', fertig["index.html"])
        self.assertEqual(list(fertig)[-1], "index.html")

    def test_keine_platzhalter_bleiben_uebrig(self):
        for html in self.bauen(daten(), ERGEBNIS).values():
            self.assertNotIn("$", html)
