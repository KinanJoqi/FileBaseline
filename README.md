# FileBaseline

Welche Konfigurationsdateien haben sich seit einer kontrollierten Änderung bewegt oder verändert? FileBaseline erstellt ein lokales JSON-Inventar, hasht reguläre Dateien blockweise mit SHA-256 und vergleicht zwei Zustände nach relativen Pfaden.

## Ausprobieren

Python 3.10+ auf Linux oder macOS. Aus dem Projektordner:

```bash
demo=$(mktemp -d)
cp -R examples/settings "$demo/settings"
python3 baseline.py capture "$demo/settings" "$demo/baseline.json"
mv "$demo/settings/app.ini" "$demo/settings/service.ini"
python3 baseline.py compare "$demo/settings" "$demo/baseline.json"
python3 -m unittest discover -s tests
```

Der Vergleich nennt `app.ini → service.ini` unter `possible_moves`. Exitcode 0 steht für Übereinstimmung, 1 für Unterschiede und 2 für einen Lese-, Eingabe- oder Schreibfehler.

## Vergleichsmodell

| Fall | Ausgabe |
| --- | --- |
| Ein bekannter Pfad hat einen anderen Hash oder ein anderes Linkziel | `changed` |
| Genau ein entfernter und ein neuer Pfad teilen einen Fingerabdruck | `possible_moves` |
| Mehrere Kandidaten haben denselben Fingerabdruck | getrennte Einträge in `added` und `removed` |
| Symbolischer Link, auch mit fehlendem Ziel | Vergleich des gespeicherten Zieltexts |

Eine mögliche Verschiebung kann ebenso durch Kopieren und Löschen entstanden sein. Leere Verzeichnisse, Zugriffsrechte, Eigentümer und Dateizeitstempel gehören nicht zum Inventar. Pfade und Linkziele stehen im Klartext im Bericht.

## Vertrauensgrenze

Erstelle die Referenz aus einem bekannten, ruhenden Dateibaum und bewahre sie getrennt auf. Die Erfassung liest lokale Dateien und ersetzt die Manifestdatei erst nach vollständiger Verarbeitung. Einzelne Dateiänderungen während des Lesens werden auf Metadatenebene geprüft. Es gibt keinen atomaren Snapshot des gesamten Dateisystems und keine Signatur der Referenz.
