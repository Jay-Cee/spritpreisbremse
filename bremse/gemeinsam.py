"""Was mehrere Bausteine brauchen: Abrufzeiten, Zeitzone, Fehlerklasse."""
from zoneinfo import ZoneInfo

ZEITZONE = ZoneInfo("Europe/Berlin")

# Nur Abrufe von 7:00 bis 21:59 Uhr zählen. Nachts sind viele Tankstellen zu, und die
# Quelle mittelt nur die geöffneten, das würde die Durchschnitte verfälschen.
STUNDEN = range(7, 22)
ABRUFMINUTE = 17             # wie im Cron-Eintrag "17 7-21 * * *", nur zur Anzeige


class Fehler(Exception):
    """Erwartbarer Fehler mit einer Meldung, die man ohne Python-Kenntnisse versteht."""
