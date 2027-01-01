# Spritpreisbremse einrichten

Der Raspberry Pi ruft die Preise ab, rechnet und baut die fertige Seite. Auf dem
Strato-Webspace liegen nur vier fertige Dateien ohne PHP und Datenbank: Startseite,
Infoseite, Preisträger und Impressum.

## 1. Auf dem Raspberry Pi auspacken und testen

`spritpreisbremse.zip` in dein Home-Verzeichnis auf dem Pi kopieren, dann:

    mkdir -p ~/Spritpreisbremse
    cd ~/Spritpreisbremse
    unzip ~/spritpreisbremse.zip
    timedatectl | grep "Time zone"
    python3 spritpreisbremse.py --test

Die Zeitzone muss Europe/Berlin sein. Falls nicht:
`sudo timedatectl set-timezone Europe/Berlin`

Der Test speichert nichts und muss die Markentabelle mit Preisen anzeigen. Kommt
stattdessen ein FEHLER, hier aufhören und mir die Meldung schicken.

## 2. Bei Strato vorbereiten

1. **Ordner anlegen**, zum Beispiel `spritpreisbremse`, im Webspace.
2. **Subdomain darauf zeigen lassen:** Domains > Domainverwaltung, bei
   spritpreisbremse.das-ist.net auf das Zahnrad, dann "Webserver" und den Ordner wählen.
   Groß- und Kleinschreibung muss stimmen.
3. **Eigenen Zugang für den Pi anlegen:** Ihr Paket > Datenbanken und Webspace >
   SFTP & SSH > Neu anlegen. Als Startverzeichnis den Ordner aus Schritt 1 wählen, als
   Typ nur SFTP. So kommt der Pi nur an diesen einen Ordner, nicht an den Rest.
   Server und Benutzername werden dort danach angezeigt.

## 3. Zugangsdaten eintragen

    sudo apt install sshpass
    cp config.beispiel.ini config.ini
    chmod 600 config.ini
    nano config.ini

Unter `[impressum]` Name und Anschrift eintragen. Unter `[strato]` `server`, `benutzer` und `passwort` ausfüllen, `ordner` bleibt beim
Punkt. Das Passwort steht nur in dieser Datei auf dem Pi. Schick es mir bitte nicht.

Dann einmal komplett laufen lassen:

    python3 spritpreisbremse.py

Am Ende muss "Hochgeladen: impressum.html, info.html, preistraeger.html, index.html" stehen. Danach https://das-ist.net/spritpreisbremse/
im Browser öffnen.

## 4. Automatisch jede Stunde

`crontab -e` öffnen und diese Zeile anhängen:

    17 7-21 * * * cd $HOME/Spritpreisbremse && python3 spritpreisbremse.py >> protokoll.txt 2>&1

Das sind 15 Abrufe täglich, von 7:17 bis 21:17 Uhr. Nachts wird bewusst nicht abgerufen, weil
dann viele Tankstellen geschlossen sind und das die Durchschnitte verfälscht. Startest du das
Skript nachts von Hand, wird der Abruf gespeichert, aber nicht gewertet. Was passiert ist, zeigt
`tail protokoll.txt`.

## Gut zu wissen

- **Daten:** Alles liegt in einer SQLite-Datei, `daten/spritpreise.sqlite`. Sie enthält zu
  jedem Abruf die Preise und die komplette Originalseite (komprimiert). Gelöscht wird nie
  etwas. SQLite ist in Python eingebaut, du musst dafür nichts installieren.
- **Selbst nachsehen:** Mit `sudo apt install sqlite3` kannst du die Daten abfragen oder als
  CSV ausgeben:

      sqlite3 -header -csv daten/spritpreise.sqlite "SELECT * FROM preisliste" > preise.csv

- **Nachrechnen:** `python3 spritpreisbremse.py --neuberechnen` liest alle Preise noch einmal
  aus den Originalseiten, meldet Abweichungen und korrigiert sie.
- **Sichern:** SD-Karten gehen irgendwann kaputt. Deshalb die Datenbank jede Nacht auf einen
  USB-Stick oder ein Netzlaufwerk kopieren, als zweite Zeile in `crontab -e` (Pfad anpassen):

      40 22 * * * cd $HOME/Spritpreisbremse && python3 spritpreisbremse.py --sichern /media/usb/spritpreise.sqlite >> protokoll.txt 2>&1

- **Seite umgebaut oder nicht erreichbar:** Das Skript speichert dann nichts Falsches,
  sondern schreibt FEHLER ins Protokoll. Nach 24 Stunden ohne neue Preise steht das auch
  auf der Seite.
- **Kein Schloss im Browser:** Das einfache Strato-Zertifikat gilt laut Strato nur für die
  Domain und www, nicht für andere Subdomains. Dann im Login unter "SSL verwalten"
  nachsehen, ob dein Paket ein Wildcard-Zertifikat enthält.
- **Impressum:** Name und Anschrift stehen in `config.ini` unter `[impressum]`. Sind alle drei
  Zeilen ausgefüllt, baut das Skript die Seite und verlinkt sie unten.
- **Anmeldung mit SSH-Schlüssel statt Passwort** geht auch: `passwort` leer lassen und bei
  `schluessel` den Pfad eintragen. Dafür braucht der Zugang bei Strato den Typ "SFTP + SSH".

## Aufbau des Programms

    spritpreisbremse.py    Start und Ablauf
    config.ini             deine Einstellungen
    bremse/abruf.py        Webseite holen, Tabelle auslesen
    bremse/datenbank.py    SQLite: speichern, lesen, sichern
    bremse/auswertung.py   Mittelwerte, Ranglisten, Quartale
    bremse/seiten.py       Webseiten aus den Vorlagen bauen
    bremse/upload.py       SFTP zu Strato
    bremse/gemeinsam.py    Abrufzeiten, Zeitzone, Fehlerklasse
    vorlagen/              Texte (HTML) und Aussehen (stil.css)
    tests/                 automatische Prüfungen
    daten/                 Datenbank, entsteht von selbst
    web/                   fertige Seiten, entstehen von selbst

**Texte ändern:** Datei in `vorlagen/` bearbeiten, dann
`python3 spritpreisbremse.py --seite` und das Ergebnis in `web/` ansehen. Wörter mit
Dollarzeichen wie `$marke` sind Platzhalter und müssen stehen bleiben. Ein echtes
Dollarzeichen schreibst du als `$$`.

**Prüfen nach einer Änderung:** `python3 -m unittest`. Am Ende muss OK stehen. Die Tests
brauchen kein Internet und fassen deine Datenbank nicht an.
