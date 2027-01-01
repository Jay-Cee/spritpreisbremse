# Spritpreisbremse

Ermittelt, welche Tankstellenmarke in Deutschland im Quartalsschnitt am teuersten
ist, und baut daraus eine kleine Webseite. Bei dieser Marke tanke ich im folgenden
Quartal nicht.

So sieht das aus: https://das-ist.net/spritpreisbremse/

## So wird gerechnet

- Je Marke zählt der Mittelwert aus E10 und Diesel.
- Gewertet werden Marken mit mindestens 100 Tankstellen, freie Tankstellen
  zählen nicht mit.
- Woche, Monat und Quartal sind Durchschnitte aller Abfragen von 7 bis 22 Uhr.

Die Preise beruhen auf Daten der MTS-K, die im Internet verfügbar sind.

## Benutzen

Nötig ist Python ab Version 3.9.

    pip install -r requirements.txt
    python spritpreisbremse.py

Jeder Aufruf fragt die Preise einmal ab und baut die Seiten im Ordner `web`.
Laden Sie diese auf Ihren Webserver oder in Ihren Webspace hoch. Für sinnvolle
Durchschnitte sollte das Skript regelmäßig laufen, aber höchstens einmal pro Stunde.

Eigene Einstellungen: `config.beispiel.ini` als `config.ini` speichern und anpassen.

## Hinweis

Privates Projekt, kein Angebot einer Behörde. Alle Angaben und der Code ohne
Gewähr, Benutzung auf eigene Verantwortung.

## Lizenz

PolyForm Noncommercial 1.0.0, siehe LICENSE.md. Nichtkommerzielle Nutzung ist erlaubt.

Required Notice: Copyright 2027 JenseMann (https://github.com/Jay-Cee/spritpreisbremse)
