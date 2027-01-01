import contextlib
import io
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from bremse import datenbank
from bremse.abruf import preise_aus
from bremse.gemeinsam import ZEITZONE
from tests.beispiel import preisseite


def zeit(monat, tag, stunde):
    return datetime(2027, monat, tag, stunde, 17, tzinfo=ZEITZONE)


class Datenbank(unittest.TestCase):
    def setUp(self):
        ordner = tempfile.TemporaryDirectory()
        self.addCleanup(ordner.cleanup)
        self.ordner = Path(ordner.name)
        self.db = datenbank.oeffnen(self.ordner / "test.sqlite")
        self.addCleanup(self.db.close)

    def ablegen(self, wann, roh):
        return datenbank.speichern(self.db, roh, preise_aus(roh), wann)

    def test_nachts_und_unveraendert_zaehlen_nicht(self):
        status = [self.ablegen(zeit(1, 2, h), preisseite(p))
                  for h, p in ((6, 0), (7, 0), (8, 0), (9, 5), (22, 9))]
        self.assertEqual(status, ["nachts", "ok", "unveraendert", "ok", "nachts"])
        gewertet = {z["zeitpunkt"].hour for z in datenbank.laden(self.db, zeit(1, 2, 23))}
        self.assertEqual(gewertet, {7, 9})

    def test_unlesbare_seite_bleibt_erhalten(self):
        self.assertEqual(datenbank.speichern(self.db, b"kaputt", None, zeit(1, 2, 8)), "unlesbar")
        self.assertEqual(self.db.execute("SELECT count(*) FROM originalseiten").fetchone()[0], 1)

    def test_neuberechnen_findet_verfaelschten_preis(self):
        self.ablegen(zeit(1, 2, 8), preisseite())
        self.ablegen(zeit(1, 2, 9), preisseite(5))
        vorher = self.db.execute("SELECT * FROM preise").fetchall()
        self.db.execute("UPDATE preise SET e10 = 1 WHERE marke = 'Alpha' AND abruf_id = 1")
        self.db.commit()
        for erwartet in ("2 Abrufe geprüft, 1 abweichend", "2 Abrufe geprüft, 0 abweichend"):
            ausgabe = io.StringIO()
            with contextlib.redirect_stdout(ausgabe):
                datenbank.neuberechnen(self.db, preise_aus)
            self.assertIn(erwartet, ausgabe.getvalue())
        self.assertEqual(self.db.execute("SELECT * FROM preise").fetchall(), vorher)

    def test_quartal_wird_einmal_festgeschrieben(self):
        self.ablegen(zeit(3, 31, 21), preisseite())
        self.assertEqual(datenbank.offene_quartale(self.db, zeit(3, 31, 21)), [])
        spaeter = zeit(4, 1, 7)
        self.assertEqual(datenbank.offene_quartale(self.db, spaeter), [(2027, 1)])
        datenbank.ergebnis_festschreiben(self.db, (2027, 1), [("Alpha", 2200.0)], 1)
        self.assertEqual(datenbank.offene_quartale(self.db, spaeter), [])
        self.assertEqual(datenbank.ergebnisse_laden(self.db), {(2027, 1): ([("Alpha", 2200.0)], 1)})

    def test_sicherung_ist_vollstaendig(self):
        self.ablegen(zeit(1, 2, 8), preisseite())
        ziel = self.ordner / "kopie.sqlite"
        with contextlib.redirect_stdout(io.StringIO()):
            datenbank.sichern(self.db, ziel)
        kopie = datenbank.oeffnen(ziel)
        self.addCleanup(kopie.close)
        self.assertEqual(len(datenbank.laden(kopie, zeit(1, 2, 9))), 10)
        self.assertEqual(datenbank.laden(kopie, zeit(1, 2, 9) + timedelta(hours=1)),
                         datenbank.laden(self.db, zeit(1, 2, 9) + timedelta(hours=1)))
