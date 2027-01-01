import unittest

from bremse.abruf import preis, preise_aus
from bremse.gemeinsam import Fehler
from tests.beispiel import preisseite


class Abruf(unittest.TestCase):
    def test_preise_werden_gelesen(self):
        zeilen = preise_aus(preisseite())
        self.assertEqual(len(zeilen), 10)
        self.assertEqual(zeilen[0], {"marke": "Alpha", "stationen": 500, "e10": 2100, "diesel": 2300})

    def test_schreibweisen(self):
        for text in ("1,931", "1,93¹", "1,931 €"):
            self.assertEqual(preis(text), 1931)

    def test_unsinn_wird_abgelehnt(self):
        for text in ("1,93", "9,107", "abc"):
            self.assertRaises(Fehler, preis, text)

    def test_umgebaute_seite_faellt_auf(self):
        self.assertRaises(Fehler, preise_aus, b"<p>Wartung</p>")
        self.assertRaises(Fehler, preise_aus, preisseite().replace(b"Marke<", b"Firma<"))
