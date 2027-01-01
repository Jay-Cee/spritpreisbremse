# Spritpreisbremse

Ermittelt, welche Tankstellenmarke in Deutschland im Quartalsschnitt am teuersten
ist, und baut daraus eine kleine Webseite. Bei dieser Marke tanke ich im folgenden
Quartal nicht.

So sieht das aus: https://das-ist.net/spritpreisbremse/

## So wird gerechnet

- Je Marke zählt der Mittelwert aus E10 und Diesel.
- Gewertet werden Marken mit mindestens 100 Tankstellen, freie Tankstellen
  zählen nicht mit.
- Eine Marke zählt nur, wenn sie in mindestens 80 Prozent der Abfragen vorkommt.
- Woche, Monat und Quartal sind Durchschnitte aller Abfragen von 7 bis 22 Uhr.
- Hat sich seit der vorigen Abfrage kein einziger Preis geändert, zählt die neue
  nicht mit.

Die Preise beruhen auf Daten der MTS-K, die im Internet verfügbar sind.

## Benutzen

Nötig ist Python ab Version 3.9.

    pip install -r requirements.txt
    python spritpreisbremse.py

Jeder Aufruf fragt die Preise einmal ab und baut die Seiten im Ordner `web`.
Laden Sie diese auf Ihren Webserver oder in Ihren Webspace hoch. Für sinnvolle
Durchschnitte sollte das Skript regelmäßig laufen, aber höchstens einmal pro Stunde.

Eigene Einstellungen: `config.beispiel.ini` als `config.ini` speichern und anpassen.

Mit einer Option läuft nur ein Teil:

    --test             Preise abrufen und anzeigen, nichts speichern
    --seite            Seiten aus den vorhandenen Daten bauen, ohne Abfrage
    --upload           fertige Seiten hochladen, falls in config.ini eingerichtet
    --neuberechnen     Preise aus den gespeicherten Originalseiten neu auslesen,
                       Abweichungen melden und korrigieren
    --sichern DATEI    Datenbank in eine andere Datei kopieren

## Aufbau des Programms

    spritpreisbremse.py    Start und Ablauf
    config.beispiel.ini    Vorlage für die eigene config.ini
    bremse/abruf.py        Preisseite holen, Tabelle auslesen
    bremse/datenbank.py    SQLite: speichern, lesen, sichern
    bremse/auswertung.py   Mittelwerte, Ranglisten, Quartale
    bremse/seiten.py       Webseiten aus den Vorlagen bauen
    bremse/upload.py       fertige Seiten hochladen
    bremse/gemeinsam.py    Abrufzeiten, Zeitzone, Fehlerklasse
    vorlagen/              Texte (HTML) und Aussehen (stil.css)
    tests/                 automatische Prüfungen
    daten/                 Datenbank, entsteht von selbst
    web/                   fertige Seiten, entstehen von selbst

## Hinweis

Privates Projekt, kein Angebot einer Behörde. Alle Angaben und der Code ohne
Gewähr, Benutzung auf eigene Verantwortung.

## Lizenz

PolyForm Noncommercial 1.0.0, siehe LICENSE.md. Nichtkommerzielle Nutzung ist erlaubt.

Required Notice: Copyright 2027 JenseMann (https://github.com/Jay-Cee/spritpreisbremse)
