import unittest
from datetime import datetime, timedelta
from unittest import mock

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

    def bauen(self, zeilen, ergebnisse, jetzt=JETZT):
        """Baut die Seiten. Geschützte Leerzeichen werden normale, damit die Tests lesbar bleiben."""
        fertig = seiten.alle_seiten(zeilen, jetzt, self.cfg, ergebnisse)
        return {name: html.replace("&nbsp;", " ") for name, html in fertig.items()}

    def test_mit_vorquartal_steht_das_ergebnis_oben(self):
        html = self.bauen(daten(), ERGEBNIS)["index.html"]
        fest = html.index('<p class="satz"><span>Beta &amp; Co war im Q1/2027 am teuersten*.</span> '
                          "<span>Bei Beta &amp; Co tanke ich deswegen im Q2/2027 nicht.</span></p>")
        ausblick = html.index('<p class="leise ausblick">Im Q2/2027 bisher am teuersten: '
                              "Alpha.</p>")
        motto = html.index('<p class="motto">Der Markt muss regeln, was die Politik nicht schafft.</p>')
        self.assertTrue(html.index("</h1>") < fest < motto < html.index("Mittelwert aus")
                        < html.index("</table>") < ausblick < html.index("Bisherige Preisträger"))
        self.assertEqual(html.count('class="satz"'), 1)
        self.assertIn("2,20<sup>0</sup>", html)

    def test_ohne_vorquartal_ist_der_satz_vorlaeufig(self):
        wann = datetime(2027, 2, 3, 13, 17, tzinfo=ZEITZONE)
        html = self.bauen(daten(wann), {}, wann)["index.html"]
        self.assertIn("<span>Alpha ist im Q1/2027 bisher am teuersten*.</span> <span>Bei Alpha "
                      "werde ich deswegen im Q2/2027 nicht tanken.</span>", html)
        self.assertIn('</table></div>\n<p class="mehr">', html)   # kein Ausblick, kein leerer Absatz

    def test_jahreswechsel_vorlaeufig(self):
        wann = datetime(2027, 11, 3, 13, 17, tzinfo=ZEITZONE)
        html = self.bauen(daten(wann), {}, wann)["index.html"]
        self.assertIn("Alpha ist im Q4/2027 bisher am teuersten*.", html)
        self.assertIn("deswegen im Q1/2028 nicht tanken.", html)

    def test_jahreswechsel_mit_ergebnis(self):
        wann = datetime(2028, 1, 1, 7, 17, tzinfo=ZEITZONE)
        html = self.bauen(daten(wann), {(2027, 4): ERGEBNIS[2027, 1]}, wann)["index.html"]
        self.assertIn("Beta &amp; Co war im Q4/2027 am teuersten*.", html)
        self.assertIn("deswegen im Q1/2028 nicht.", html)
        self.assertIn("Im Q1/2028 bisher am teuersten: Alpha.</p>", html)

    def test_nur_der_quartalsschnitt_ist_hervorgehoben(self):
        html = self.bauen(daten(), {})["index.html"]
        for name in ("Tag", "Woche", "Monat"):
            self.assertIn(f'<tr><th scope="row"><b>{name}</b>', html)
        self.assertIn('<tr class="quartal"><th scope="row"><b>Quartalsschnitt</b>', html)

    def test_quartalsschnitt_steht_oben(self):
        html = self.bauen(daten(), {})["index.html"]
        stellen = [html.index(f'<th scope="row"><b>{name}</b>')
                   for name in ("Quartalsschnitt", "Monat", "Woche", "Tag")]
        self.assertEqual(stellen, sorted(stellen))

    def test_sternchen_verlinkt_die_berechnung(self):
        html = self.bauen(daten(), {})["index.html"]
        self.assertIn("Tankstellenmarken*</h1>", html)
        self.assertIn("<dt>Derzeit am günstigsten*</dt>", html)
        self.assertIn('* <a href="info.html">nach meiner Berechnung</a><br>\nAlle Angaben', html)

    def test_lange_marken_brechen_an_der_wortgrenze(self):
        self.assertEqual(seiten.trennbar("TotalEnergies"), "Total<wbr>Energies")
        self.assertEqual(seiten.trennbar("AGIP ENI & Co"), "AGIP ENI &amp; Co")

    def test_ohne_daten(self):
        fertig = self.bauen([], {})
        self.assertIn("in Kürze", fertig["index.html"])
        self.assertIn("Der erste steht nach dem Q2/2027 fest.", fertig["preistraeger.html"])

    def test_infoseite_nennt_den_mindestanteil_aus_der_auswertung(self):
        self.assertIn("80 Prozent der Abfragen", self.bauen([], {})["info.html"])
        with mock.patch("bremse.seiten.MIN_ANTEIL", 0.55):
            self.assertIn("55 Prozent der Abfragen", self.bauen([], {})["info.html"])

    def test_veraltete_daten_werden_gemeldet(self):
        html = self.bauen(daten(JETZT - timedelta(days=2)), {})["index.html"]
        self.assertIn("Seit dem 16.5.2027, 13:17 Uhr kamen keine neuen", html)

    def test_preistraeger(self):
        html = self.bauen(daten(), ERGEBNIS)["preistraeger.html"]
        self.assertIn("gewonnen hat:", html)
        self.assertIn("von mir ignoriert im Q2/2027", html)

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
