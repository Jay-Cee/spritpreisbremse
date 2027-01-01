"""Baut die vier Webseiten aus den Vorlagen im Ordner vorlagen/.

Texte und Aussehen stehen in den Vorlagen. Hier wird nur ausgerechnet, was an die
Stellen mit einem $-Zeichen kommt.
"""
import re
from datetime import timedelta
from html import escape
from pathlib import Path
from string import Template

from .auswertung import MIN_ANTEIL, folgequartal, quartal, rangliste, vorquartal
from .gemeinsam import ABRUFMINUTE, STUNDEN, Fehler

VORLAGEN = Path(__file__).resolve().parent.parent / "vorlagen"
LINK_IMPRESSUM = ' · <a href="impressum.html">Impressum und Datenschutz</a>'


def alle_seiten(daten, jetzt, cfg, ergebnisse):
    """{Dateiname: HTML}. Die Startseite kommt zuletzt, siehe dateinamen()."""
    bauen = {
        "impressum.html": lambda: impressum(cfg),
        "info.html": lambda: info(cfg),
        "preistraeger.html": lambda: preistraeger(jetzt, cfg, ergebnisse),
        "index.html": lambda: startseite(daten, jetzt, cfg, ergebnisse),
    }
    return {name: bauen[name]() for name in dateinamen(cfg)}


def dateinamen(cfg):
    """In der Reihenfolge für den Upload: Startseite zuletzt, damit kein Link ins Leere zeigt."""
    namen = ["info.html", "preistraeger.html", "index.html"]
    return ["impressum.html"] + namen if hat_impressum(cfg) else namen


# ---------------------------------------------------------------- Seiten

def startseite(daten, jetzt, cfg, ergebnisse):
    letzter = daten[-1]["zeitpunkt"] if daten else None
    zeilen = zeitraum_zeilen(daten, jetzt, letzter, cfg) if daten else []
    satz, ausblick = satz_marke(daten, jetzt, cfg, ergebnisse)
    warnung = ""
    if letzter and jetzt - letzter > timedelta(hours=24):
        warnung = (f"<p><strong>Seit dem {datum(letzter)}, {letzter.hour}:{letzter:%M} Uhr kamen keine neuen "
                   "Preise an.</strong></p>")
    inhalt = vorlage(
        "index.html",
        satz=satz,
        ausblick=ausblick,
        warnung=warnung,
        tafel=tafel(zeilen) if zeilen else "<p>Die ersten Werte erscheinen in Kürze.</p>",
        fakten=fakten(daten, letzter, jetzt, cfg) if letzter else "",
        impressum=link_impressum(cfg) or ".")
    return geruest("Spritpreisbremse", inhalt, kopf=(
        '<meta name="description" content="Die drei teuersten Tankstellenmarken in Deutschland '
        'nach meiner Berechnung: aktuell, in der Woche, im Monat und im Quartal.">'))


def info(cfg):
    namen = [escape(m.strip()) for m in cfg["auswertung"]["ausgelassen"].split(",") if m.strip()]
    ohne = ""
    if namen:
        liste = " und ".join(filter(None, [", ".join(namen[:-1]), namen[-1]]))
        ohne = f", ohne {liste}, weil das keine einzelnen Marken sind"
    inhalt = vorlage("info.html", von=STUNDEN[0], bis=STUNDEN[-1], ohne=ohne,
                     mindestens=cfg["auswertung"]["mindestens"], anteil=round(MIN_ANTEIL * 100),
                     impressum=link_impressum(cfg))
    return geruest("Warum und wie ich rechne – Spritpreisbremse", inhalt, klasse="seite text")


def preistraeger(jetzt, cfg, ergebnisse):
    if ergebnisse:
        zeilen = ""
        for q, (liste, _) in ergebnisse.items():
            zeilen += vorlage("preistraeger_zeile.html", **satz_werte(q, liste))
        mehrere = len({liste[0][0] for liste, _ in ergebnisse.values()}) > 1
        text = vorlage("preistraeger_liste.html", zeilen=zeilen,
                       haben="haben" if mehrere else "hat")
    else:
        text = vorlage("preistraeger_leer.html", quartal=kurz(quartal(jetzt)))
    inhalt = vorlage("preistraeger.html", liste=text, impressum=link_impressum(cfg))
    return geruest("Preisträger der Vergangenheit – Spritpreisbremse", inhalt)


def impressum(cfg):
    name, strasse, ort = (escape(x) for x in impressum_angaben(cfg))
    return geruest("Impressum und Datenschutz – Spritpreisbremse",
                   vorlage("impressum.html", name=name, strasse=strasse, ort=ort),
                   kopf='<meta name="robots" content="noindex">', klasse="seite text")


# ---------------------------------------------------------------- Teile der Startseite

def zeitraum_zeilen(daten, jetzt, letzter, cfg):
    """Die Tabellenzeilen Quartalsschnitt, Monat, Woche und Tag.

    Der Quartalsschnitt steht oben, damit er am Handy ohne Scrollen zu sehen ist.
    """
    heute = jetzt.date()
    montag = heute - timedelta(days=heute.weekday())
    am_tag = len({z["zeitpunkt"] for z in daten if z["zeitpunkt"].date() == letzter.date()})
    zeilen = []
    for name, gilt in (
        ("Quartalsschnitt", lambda t: quartal(t) == quartal(heute)),
        ("Monat", lambda t: (t.year, t.month) == (heute.year, heute.month)),
        ("Woche", lambda t: t.date() >= montag),
        ("Tag", lambda t: t == letzter),
    ):
        auswahl = [z for z in daten if gilt(z["zeitpunkt"])]
        liste, n = rangliste(auswahl, cfg)
        if not liste:
            continue
        if name == "Tag":
            klein = (f"Abfrage von {letzter.hour}:{letzter:%M} Uhr", f"{am_tag}. Abfrage des Tages")
        else:
            seit = "seit" if name == "Quartalsschnitt" else "Schnitt seit"
            klein = (f"{seit} {tag(auswahl[0]['zeitpunkt'])}",
                     f"aus {n} Abfrage{'n' if n != 1 else ''}")
        zeilen.append(zeile(name, klein, liste))
    return zeilen


def zeile(name, klein, liste):
    felder = "".join(
        f'<td><span class="platz">Platz {i}</span><span class="marke">{trennbar(m)}</span>'
        f'<span class="preis">{euro(w)}</span></td>'
        for i, (m, w) in enumerate(liste[:3], 1))
    zusatz = "".join(f"<span>{k}</span>" for k in klein)
    klasse = ' class="quartal"' if name == "Quartalsschnitt" else ""
    return f'<tr{klasse}><th scope="row"><b>{name}</b>{zusatz}</th>{felder}</tr>'


def tafel(zeilen):
    return ('<div class="tafel"><table><thead><tr><td></td><th scope="col">Platz 1</th>'
            '<th scope="col">Platz 2</th><th scope="col">Platz 3</th></tr></thead>'
            f'<tbody>{"".join(zeilen)}</tbody></table></div>')


def satz_marke(daten, jetzt, cfg, ergebnisse):
    """(Satz unter der Überschrift, kleine Zeile unter der Tabelle).

    Mit abgeschlossenem Vorquartal steht dessen Ergebnis oben und der Ausblick unter der
    Tabelle. Ohne Vorquartal ist der vorläufige Stand selbst der Hauptsatz, der Ausblick
    bleibt dann leer.
    """
    q = quartal(jetzt)
    vorher = vorquartal(q)
    satz = ausblick = ""
    if vorher in ergebnisse:
        satz = vorlage("satz_aktuell.html", **satz_werte(vorher, ergebnisse[vorher][0]))
    liste, _ = rangliste([z for z in daten if quartal(z["zeitpunkt"]) == q], cfg)
    if liste:
        werte = satz_werte(q, liste)
        if satz:
            ausblick = vorlage("satz_ausblick.html", **werte)
        else:
            satz = vorlage("satz_vorlaeufig.html", **werte)
    return satz, ausblick


def satz_werte(q, liste):
    """Die teuerste Marke aus Quartal q, dazu q und das Quartal danach."""
    return {"marke": escape(liste[0][0]), "quartal": kurz(q), "folgequartal": kurz(folgequartal(q))}


def fakten(daten, letzter, jetzt, cfg):
    liste, _ = rangliste([z for z in daten if z["zeitpunkt"] == letzter], cfg)
    paare = [("Letzte Abfrage", f"{datum(letzter)}, {letzter.hour}:{letzter:%M} Uhr"),
             ("Nächste Abfrage", naechster_abruf(jetzt))]
    if len(liste) > 1:
        (_, teuer), (marke, billig) = liste[0], liste[-1]
        paare.append(("Derzeit am günstigsten*",
                      f"{escape(marke)}, {cent(teuer - billig)} Cent billiger"))
    return '<dl class="fakten">' + "".join(
        f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in paare) + "</dl>"


def naechster_abruf(jetzt):
    for h in STUNDEN:
        if (h, ABRUFMINUTE) > (jetzt.hour, jetzt.minute):
            return f"heute, {h}:{ABRUFMINUTE:02d} Uhr"
    return f"morgen, {STUNDEN[0]}:{ABRUFMINUTE:02d} Uhr"


# ---------------------------------------------------------------- Werkzeug

def vorlage(datei, **werte):
    """Liest eine Vorlage und setzt die Werte an den $-Stellen ein."""
    try:
        text = (VORLAGEN / datei).read_text(encoding="utf-8").rstrip("\n")
        return Template(text).substitute(werte)
    except OSError as e:
        raise Fehler(f"Vorlage {datei} nicht lesbar: {e}")
    except KeyError as e:
        raise Fehler(f"Vorlage {datei}: Den Platzhalter ${e.args[0]} gibt es nicht.")
    except ValueError:
        raise Fehler(f"Vorlage {datei}: Ein einzelnes $-Zeichen muss als $$ geschrieben werden.")


def geruest(titel, inhalt, kopf="", klasse="seite"):
    return vorlage("geruest.html", titel=titel, inhalt=inhalt, kopf=kopf, klasse=klasse,
                   stil=vorlage("stil.css")) + "\n"


def impressum_angaben(cfg):
    return [cfg.get("impressum", k, fallback="").strip() for k in ("name", "strasse", "ort")]


def hat_impressum(cfg):
    return all(impressum_angaben(cfg))


def link_impressum(cfg):
    return LINK_IMPRESSUM if hat_impressum(cfg) else ""


def euro(w):
    """Zehntelcent -> '1,93<sup>1</sup>' wie auf dem Preismast."""
    w = int(w + 0.5)
    return f"{w // 1000},{w % 1000 // 10:02d}<sup>{w % 10}</sup>"


def cent(w):
    return f"{w / 10:.1f}".replace(".", ",")


def tag(d):
    return f"{d.day}.{d.month}."


def datum(d):
    return f"{tag(d)}{d.year}"


def kurz(q):
    """(2027, 1) -> 'Q1/2027'"""
    return f"Q{q[1]}/{q[0]}"


def trennbar(marke):
    """Erlaubt in schmalen Spalten den Umbruch 'Total|Energies' statt mitten im Wort."""
    return re.sub(r"(?<=[a-zäöüß])(?=[A-ZÄÖÜ])", "<wbr>", escape(marke))
