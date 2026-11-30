# Evidenz-Browser neu erzeugen

`build.py` erzeugt zwei Dateien im Ordner `evidenz/`: den Evidenz-Browser (`index.html`, eine einzelne Datei mit eingebetteten Daten) und den Auszug für die Belegansicht des Leitfadens (`belege.js`).

```bash
node tools/evidenz/leitfaden.js index.html > leitfaden.json
```

```bash
python3 -I tools/evidenz/build.py --db <Evidenzdatenbank.json> --vorlage tools/evidenz/template.html --aus evidenz/index.html --zulieferung <Ordner mit den CSV 1 bis 5> --leitfaden leitfaden.json --ueberleitung tools/evidenz/ueberleitung_lf15.json --validierung <Validierungsevidenz.json> --belege evidenz/belege.js
```

Die Evidenzdatenbank, die Validierungsevidenz und die CSV der Zulieferung liegen beim Autorenteam und gehören nicht in dieses Repository. `leitfaden.json` ist ein Zwischenergebnis und gehört ebenfalls nicht hinein.

## Woher die Zuordnung kommt

Die Zulieferung des Autorenteams ordnet Belegstellen den Aussagen und Massnahmen von Fassung 14 zu (zwölf Prinzipien, fünf Zusammenhänge). `ueberleitung_lf15.json` leitet diese Zuordnung nach dem Inhalt der Massnahmen auf die Schlussfassung über. Wortlaut, Prinzipien, Zusammenhänge und Massnahmen liest `leitfaden.js` direkt aus `index.html`. Die Überleitung ist eine Setzung und vom Autorenteam zu prüfen. Liegt eine eigene Zuordnung zur Schlussfassung vor, ersetzt sie diese Datei.

Ohne `--leitfaden` und `--ueberleitung` zeigt der Browser die Zuordnung zu Fassung 14 unverändert.

## Validierung

Aus der Validierungsevidenz gehen nur die kodierten Befunde in den Browser. Wörtliche Aussagen, das Datum der Gespräche und die Gesprächskennungen bleiben draussen, weil sie für eine Veröffentlichung nicht freigegeben sind.

## Belegansicht des Leitfadens

Der Leitfaden zeigt die Belegzeichen nur, wenn die Adresse `?belege` enthält. Ohne diesen Zusatz lädt er `belege.js` nicht.
