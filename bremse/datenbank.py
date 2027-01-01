"""Speichert und liest alles in einer SQLite-Datei. Gelöscht wird nichts."""
import gzip
import sqlite3
import zlib
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

from .auswertung import folgequartal, quartal, quartalsbeginn, quartalsende
from .gemeinsam import STUNDEN, Fehler

SCHEMA = """
CREATE TABLE IF NOT EXISTS abrufe (
    id        INTEGER PRIMARY KEY,
    zeitpunkt TEXT NOT NULL UNIQUE,     -- Ortszeit, z. B. 2027-01-01T11:17:02+01:00
    status    TEXT NOT NULL             -- ok, unveraendert, nachts oder unlesbar
);
CREATE TABLE IF NOT EXISTS originalseiten (
    abruf_id  INTEGER PRIMARY KEY REFERENCES abrufe(id),
    html_gz   BLOB NOT NULL             -- Seite wie empfangen, mit gzip komprimiert
);
CREATE TABLE IF NOT EXISTS preise (
    abruf_id  INTEGER NOT NULL REFERENCES abrufe(id),
    marke     TEXT NOT NULL,
    stationen INTEGER NOT NULL,
    e10       INTEGER NOT NULL,         -- Zehntelcent: 2107 = 2,107 Euro
    diesel    INTEGER NOT NULL,
    PRIMARY KEY (abruf_id, marke)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS quartalsergebnisse (   -- nach Quartalsende festgeschrieben
    jahr       INTEGER NOT NULL,
    quartal    INTEGER NOT NULL,
    platz      INTEGER NOT NULL,
    marke      TEXT NOT NULL,
    mittelwert REAL NOT NULL,           -- Zehntelcent
    abfragen   INTEGER NOT NULL,
    PRIMARY KEY (jahr, quartal, platz)
) WITHOUT ROWID;
CREATE VIEW IF NOT EXISTS preisliste AS
    SELECT a.zeitpunkt, p.marke, p.stationen, p.e10 / 1000.0 AS e10,
           p.diesel / 1000.0 AS diesel, (p.e10 + p.diesel) / 2000.0 AS mittelwert
    FROM preise p JOIN abrufe a ON a.id = p.abruf_id WHERE a.status = 'ok';
"""


def oeffnen(datei):
    datei.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(datei, timeout=30)
    db.executescript(SCHEMA)
    return db


# ---------------------------------------------------------------- Abrufe

def speichern(db, roh, zeilen, jetzt):
    """Legt Originalseite und Preise in einem Schritt ab, ganz oder gar nicht.

    zeilen ist None, wenn sich die Seite nicht auslesen ließ; sie bleibt dann trotzdem
    erhalten. Gleicht ein Abruf dem vorigen bis auf die letzte Stelle, zählt er nicht in
    den Schnitt. Liefert den Status: ok, unveraendert, nachts oder unlesbar.
    """
    with db:
        letzter = db.execute("SELECT max(id) "
                             "FROM abrufe WHERE status IN ('ok', 'unveraendert')").fetchone()[0]
        status = ("unlesbar" if zeilen is None else
                  bewerten(als_stand(zeilen), preise_lesen(db, letzter), jetzt))
        nr = db.execute("INSERT INTO abrufe (zeitpunkt, status) VALUES (?, ?)",
                        (jetzt.isoformat(timespec="seconds"), status)).lastrowid
        db.execute("INSERT INTO originalseiten VALUES (?, ?)", (nr, gzip.compress(roh, 9)))
        preise_schreiben(db, nr, zeilen or [])
    return status


def bewerten(stand, voriger, zeitpunkt):
    if zeitpunkt.hour not in STUNDEN:
        return "nachts"
    return "unveraendert" if nur_preise(stand) == nur_preise(voriger) else "ok"


def preise_lesen(db, abruf_id):
    return {m: (n, e, d) for m, n, e, d in db.execute(
        "SELECT marke, stationen, e10, diesel FROM preise WHERE abruf_id = ?", (abruf_id,))}


def preise_schreiben(db, abruf_id, zeilen):
    db.executemany("INSERT INTO preise VALUES (?, ?, ?, ?, ?)",
                   [(abruf_id, z["marke"], z["stationen"], z["e10"], z["diesel"])
                    for z in zeilen])


def nur_preise(stand):
    return {marke: werte[1:] for marke, werte in stand.items()}


def als_stand(zeilen):
    return {z["marke"]: (z["stationen"], z["e10"], z["diesel"]) for z in zeilen}


def preise_von_bis(db, ab, vor):
    """Gewertete Preise vom Tag ab bis vor den Tag vor."""
    return [{"zeitpunkt": datetime.fromisoformat(t), "marke": m,
             "stationen": n, "e10": e, "diesel": d}
            for t, m, n, e, d in db.execute(
                "SELECT zeitpunkt, marke, stationen, e10, diesel FROM abrufe "
                "JOIN preise ON abruf_id = id WHERE status = 'ok' AND zeitpunkt >= ? "
                "AND zeitpunkt < ? ORDER BY id, marke", (ab.isoformat(), vor.isoformat()))]


def laden(db, jetzt):
    """Preise ab Beginn des laufenden Quartals oder der Woche, je nachdem, was früher ist."""
    heute = jetzt.date()
    ab = min(quartalsbeginn(quartal(heute)), heute - timedelta(days=heute.weekday()))
    daten = preise_von_bis(db, ab, heute + timedelta(days=1))
    if not daten:      # nach einer langen Pause wenigstens den letzten Stand zeigen
        letzter = db.execute("SELECT max(zeitpunkt) FROM abrufe WHERE status = 'ok'").fetchone()[0]
        if letzter:
            tag_ = date.fromisoformat(letzter[:10])
            daten = preise_von_bis(db, tag_, tag_ + timedelta(days=1))
    return daten


# ---------------------------------------------------------------- Quartalsergebnisse

def offene_quartale(db, jetzt):
    """Beendete Quartale mit Messwerten, die noch nicht festgeschrieben sind."""
    erster = db.execute("SELECT min(zeitpunkt) FROM abrufe WHERE status = 'ok'").fetchone()[0]
    if not erster:
        return []
    fest = set(db.execute("SELECT DISTINCT jahr, quartal FROM quartalsergebnisse"))
    q, offen = quartal(date.fromisoformat(erster[:10])), []
    while q < quartal(jetzt):
        if q not in fest:
            offen.append(q)
        q = folgequartal(q)
    return offen


def preise_im_quartal(db, q):
    return preise_von_bis(db, quartalsbeginn(q), quartalsende(q) + timedelta(days=1))


def ergebnis_festschreiben(db, q, liste, abfragen):
    """Einmalig. Was feststeht, wird nie mehr geändert."""
    with db:
        db.executemany("INSERT INTO quartalsergebnisse VALUES (?, ?, ?, ?, ?, ?)",
                       [(*q, platz, marke, wert, abfragen)
                        for platz, (marke, wert) in enumerate(liste, 1)])


def ergebnisse_laden(db):
    """{(jahr, quartal): ([(marke, mittelwert), ...], abfragen)}, neuestes zuerst."""
    ergebnisse = {}
    for jahr, nr, marke, wert, n in db.execute(
            "SELECT jahr, quartal, marke, mittelwert, abfragen FROM quartalsergebnisse "
            "ORDER BY jahr DESC, quartal DESC, platz"):
        ergebnisse.setdefault((jahr, nr), ([], n))[0].append((marke, wert))
    return ergebnisse


# ---------------------------------------------------------------- Wartung

def neuberechnen(db, lesen):
    """Liest alle Originalseiten mit der Funktion lesen neu aus und korrigiert Abweichungen."""
    anzahl = anders = unlesbar = 0
    letzter = {}
    with db:
        nummern = db.execute("SELECT id, zeitpunkt, status FROM abrufe ORDER BY id").fetchall()
        for nr, zeit, alter_status in nummern:
            anzahl += 1
            alt = preise_lesen(db, nr)
            seite = db.execute("SELECT html_gz FROM originalseiten WHERE abruf_id = ?", (nr,))
            try:
                zeilen = lesen(gzip.decompress(seite.fetchone()[0]))
            except (Fehler, OSError, EOFError, zlib.error) as e:
                unlesbar += 1
                if alt:      # einmal gelesene Preise nie verwerfen
                    print(f"{zeit}: jetzt unlesbar, alte Preise bleiben ({e})")
                    if alter_status != "nachts":
                        letzter = alt
                continue
            neu = als_stand(zeilen)
            status = bewerten(neu, letzter, datetime.fromisoformat(zeit))
            if status != "nachts":
                letzter = neu
            if (neu, status) != (alt, alter_status):
                anders += 1
                print(f"{zeit}: weicht ab, aktualisiert")
                db.execute("DELETE FROM preise WHERE abruf_id = ?", (nr,))
                preise_schreiben(db, nr, zeilen)
                db.execute("UPDATE abrufe SET status = ? WHERE id = ?", (status, nr))
    print(f"{anzahl} Abrufe geprüft, {anders} abweichend, {unlesbar} unlesbar.")
    print("Bereits festgeschriebene Preisträger bleiben unverändert.")


def sichern(db, ziel):
    """Kopiert die Datenbank. Die vorige Sicherung wird erst am Ende ersetzt."""
    ziel = Path(ziel).expanduser()
    teil = ziel.with_name(ziel.name + ".teil")
    try:
        teil.unlink(missing_ok=True)
        with closing(sqlite3.connect(teil)) as kopie:
            db.backup(kopie)
            if kopie.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise Fehler("Die Kopie ist beschädigt, die alte Sicherung bleibt.")
        teil.replace(ziel)
    except (OSError, sqlite3.Error) as e:
        raise Fehler(f"Sicherung nach {ziel} fehlgeschlagen: {e}")
    print(f"Gesichert: {ziel} ({ziel.stat().st_size / 1e6:.1f} MB)")
