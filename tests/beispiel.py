"""Gemeinsame Testdaten: eine erfundene Preisseite mit zehn Marken."""
import configparser
from pathlib import Path

ORDNER = Path(__file__).resolve().parent.parent
MARKEN = {"Alpha": 2100, "Beta": 2080, "Gamma": 2060, "Delta": 2040, "Epsilon": 2020,
          "Zeta": 2000, "Eta": 1990, "Theta": 1980, "SB": 2500, "Winzig": 2600}


def preisseite(aufschlag=0, **abweichend):
    """HTML als Bytes. Diesel kostet immer 200 Zehntelcent mehr als E10."""
    zeilen = ""
    for marke, e10 in {**MARKEN, **abweichend}.items():
        e10 += aufschlag
        a, b = (f"{w / 1000:.3f}".replace(".", ",") for w in (e10, e10 + 200))
        stationen = 20 if marke == "Winzig" else 500
        zeilen += (f'<tr><td><a href="/marke/x">{marke}</a></td><td>{stationen}</td>'
                   f"<td>{a[:-1]}<sup>{a[-1]}</sup></td><td>{b}</td></tr>")
    return ("<table><tr><th>Bundesland</th><th>E5</th></tr></table><table><tr><th>Marke</th>"
            f"<th>Stationen</th><th>E10</th><th>Diesel</th></tr>{zeilen}</table>").encode()


def konfiguration():
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(ORDNER / "config.beispiel.ini", encoding="utf-8")
    return cfg
