import unittest
from datetime import date, datetime

from bremse.auswertung import (folgequartal, quartal, quartalsbeginn, quartalsende, rangliste,
                               vorquartal)
from tests.beispiel import konfiguration


def messung(stunde, marke, e10, diesel, stationen=500):
    return {"zeitpunkt": datetime(2027, 1, 1, stunde), "marke": marke,
            "stationen": stationen, "e10": e10, "diesel": diesel}


class Auswertung(unittest.TestCase):
    def test_quartale(self):
        self.assertEqual(quartal(date(2027, 12, 31)), (2027, 4))
        self.assertEqual(quartalsbeginn((2027, 2)), date(2027, 4, 1))
        self.assertEqual(quartalsende((2027, 4)), date(2027, 12, 31))
        self.assertEqual(folgequartal((2027, 4)), (2028, 1))
        self.assertEqual(vorquartal((2028, 1)), (2027, 4))

    def test_mittelwert_aus_e10_und_diesel(self):
        liste, n = rangliste([messung(8, "A", 2000, 2200), messung(9, "A", 2100, 2300),
                              messung(8, "B", 2200, 2210), messung(9, "B", 2200, 2210)],
                             konfiguration())
        self.assertEqual((liste, n), ([("B", 2205), ("A", 2150)], 2))

    def test_was_nicht_gewertet_wird(self):
        liste, _ = rangliste(
            [messung(h, "A", 2000, 2200) for h in (8, 9)]
            + [messung(h, "SB", 3000, 3000) for h in (8, 9)]           # ausgelassen
            + [messung(h, "Klein", 3000, 3000, 20) for h in (8, 9)]    # unter 100 Tankstellen
            + [messung(8, "Selten", 3000, 3000)], konfiguration())     # nur jeder zweite Abruf
        self.assertEqual([marke for marke, _ in liste], ["A"])
