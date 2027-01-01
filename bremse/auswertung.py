"""Rechnet: Quartale, Mittelwerte und Ranglisten. Kennt weder Internet noch Datenbank."""
from collections import defaultdict
from datetime import date, timedelta

MIN_ANTEIL = 0.8             # Marke muss in 80 % der Abrufe vorkommen


def quartal(tag):
    return tag.year, (tag.month - 1) // 3 + 1


def quartalsbeginn(q):
    return date(q[0], q[1] * 3 - 2, 1)


def quartalsende(q):
    jahr, nr = q
    naechstes = date(jahr + (nr == 4), nr % 4 * 3 + 1, 1)
    return naechstes - timedelta(days=1)


def folgequartal(q):
    return quartal(quartalsende(q) + timedelta(days=1))


def vorquartal(q):
    return quartal(quartalsbeginn(q) - timedelta(days=1))


def rangliste(zeilen, cfg):
    """Mittelwert je Marke über alle Abrufe in zeilen, teuerste zuerst.

    Nicht nach Tankstellenzahl gewichtet: Die Preise der Quelle sind schon
    Durchschnitte über alle Tankstellen einer Marke.
    """
    ausgelassen = {m.strip().lower() for m in cfg["auswertung"]["ausgelassen"].split(",")}
    mindestens = cfg.getint("auswertung", "mindestens")
    abrufe = len({z["zeitpunkt"] for z in zeilen})
    gruppen = defaultdict(list)
    for z in zeilen:
        if z["marke"].lower() not in ausgelassen:
            gruppen[z["marke"]].append(z)
    liste = []
    for marke, eigene in gruppen.items():
        n = len(eigene)
        if n < MIN_ANTEIL * abrufe or eigene[-1]["stationen"] < mindestens:
            continue
        liste.append((marke, sum(z["e10"] + z["diesel"] for z in eigene) / n / 2))
    liste.sort(key=lambda z: (-z[1], z[0]))
    return liste, abrufe
