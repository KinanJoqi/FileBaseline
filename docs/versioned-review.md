# Versionsvergleich über drei Inventare

Bei einem Release treffen zwei Änderungsverläufe aufeinander. Die geplante Version enthält Änderungen aus der Entwicklung, während sich das beobachtete System seit der letzten Referenz ebenfalls verändert haben kann. Das mitgelieferte Beispiel bildet beide Entwicklungen als Inventare ab.

```bash
python3 -m history --db versions.sqlite remember base examples/review/base.json
python3 -m history --db versions.sqlite remember release examples/review/release.json
python3 -m history --db versions.sqlite remember live examples/review/live.json
python3 -m history --db versions.sqlite review base release live
python3 -m history --db versions.sqlite verify
```

Der Review ordnet jeden Pfad einer Kategorie zu. **planned** ist ausschließlich in der geplanten Version verändert, **local** ausschließlich im beobachteten Baum. **converged** bedeutet, dass beide Versionen denselben neuen Stand erreicht haben. **conflict** enthält drei unterschiedliche Zustände. Ein fehlender Pfad ist ein eigener Zustand. Die Auswertung erkennt daher auch Bearbeitung gegen Löschung. Zwei unabhängig ergänzte Pfade können zusätzlich kollidieren, wenn einer im kombinierten Bestand gleichzeitig Datei und Verzeichnis sein müsste.

Die Rückgabecodes für `review` sind 0 für konfliktfreie Kombination, 1 für fachlichen Prüfbedarf und 2 für Eingabe- oder Archivfehler. Bei `diff` steht 1 für einen veränderten Bestand.

`verify` berechnet die Kennung gespeicherter Inventare neu. Eine Kennung umfasst sortierte Pfad-Fingerabdruck-Paare und die Formatversion. Mehrere Labels können dasselbe Inventar adressieren. Ein vergebenes Label bleibt unveränderlich. Erneutes Importieren identischer Inhalte ist möglich. Der Store enthält Fingerabdrücke und Linkziele, keine wiederherstellbaren Dateiinhalte. Seine interne Konsistenzprüfung setzt ein vertrauenswürdig verwahrtes Archiv voraus.
