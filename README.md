# FileBaseline

Welche Konfigurationsdateien haben sich seit einer kontrollierten Änderung bewegt oder verändert? FileBaseline erstellt ein lokales JSON-Inventar, hasht reguläre Dateien blockweise mit SHA-256 und vergleicht zwei Zustände nach relativen Pfaden.

## Versionsarchiv und Drei-Wege-Vergleich

Was gehörte zum geplanten Release, was wurde lokal verändert und wo widersprechen sich beide Änderungen? Das Archiv vergleicht **Basis, geplantes Release und beobachteten Stand**. Es findet auch strukturelle Konflikte, wenn durch zwei unabhängige Änderungen ein Pfad zugleich Datei und Verzeichnis sein müsste.

```bash
python3 -m history --db versions.sqlite remember base examples/review/base.json
python3 -m history --db versions.sqlite remember release examples/review/release.json
python3 -m history --db versions.sqlite remember live examples/review/live.json
python3 -m history --db versions.sqlite review base release live
```

Das Beispiel enthält bewusst einen Konflikt in `service.cfg`. Jedes Inventar erhält eine inhaltsabhängige Kennung. Zusätzliche unveränderliche Labels können auf denselben Inhalt zeigen. [Versionsvergleich, Integritätsprüfung und Rückgabecodes](docs/versioned-review.md)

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
