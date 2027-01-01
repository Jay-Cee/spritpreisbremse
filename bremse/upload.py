"""Bringt fertige Dateien per SFTP auf den Webspace. Weiß nichts von Preisen."""
import os
import subprocess

from .gemeinsam import Fehler


def hochladen(s, dateien):
    """Lädt dateien der Reihe nach hoch. s ist der Abschnitt [strato] der Konfiguration."""
    if not s["server"]:
        print("Kein Strato-Server eingetragen, Upload übersprungen.")
        return
    if not dateien:
        raise Fehler("Es gibt noch keine fertige Seite zum Hochladen.")
    umgebung = dict(os.environ)
    befehl = ["sftp", "-oPort=22", "-oConnectTimeout=30",
              "-oStrictHostKeyChecking=accept-new"]
    if s["passwort"]:
        umgebung["SSHPASS"] = s["passwort"]
        # BatchMode=no muss vor -b stehen, sonst fragt sftp nie nach dem Passwort
        befehl = ["sshpass", "-e"] + befehl + [
            "-oBatchMode=no", "-oPubkeyAuthentication=no", "-oNumberOfPasswordPrompts=1"]
    else:
        befehl += ["-i", os.path.expanduser(s["schluessel"]), "-oIdentitiesOnly=yes"]
    befehl += ["-b", "-", f"{s['benutzer']}@{s['server']}"]
    # Erst unter anderem Namen hochladen, dann umbenennen: So sieht niemand
    # eine halb übertragene Seite.
    ziel = s["ordner"].rstrip("/") or "/"
    auftrag = f'cd "{ziel}"\n'
    for d in dateien:
        auftrag += f'put "{d}" {d.name}.neu\nrename {d.name}.neu {d.name}\n'
    try:
        r = subprocess.run(befehl, input=auftrag, text=True, env=umgebung,
                           capture_output=True, timeout=120)
    except FileNotFoundError as e:
        raise Fehler(f"Programm fehlt: {e.filename}")
    except subprocess.TimeoutExpired:
        raise Fehler("Upload nach zwei Minuten abgebrochen.")
    if r.returncode:
        raise Fehler(f"Upload fehlgeschlagen: {r.stderr.strip() or 'Anmeldung abgelehnt?'}")
    print(f"Hochgeladen: {', '.join(d.name for d in dateien)}")
