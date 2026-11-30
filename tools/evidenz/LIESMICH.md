# Evidenz-Browser neu erzeugen

`build.py` erzeugt zwei Dateien im Ordner `evidenz/`: den Evidenz-Browser (`index.html`, eine einzelne Datei mit eingebetteten Daten) und den Auszug für die Belegansicht des Leitfadens (`belege.js`).

```bash
node tools/evidenz/leitfaden.js index.html > leitfaden.json
```

```bash
python3 -I tools/evidenz/build.py --db <Evidenzdatenbank.json> --vorlage tools/evidenz/template.html --aus evidenz/index.html --kodierbuch <Kodierbuch.csv> --leitfaden leitfaden.json --rueckfuehrung tools/evidenz/rueckfuehrung_lf15.json --validierung <Validierungsevidenz.json> --belege evidenz/belege.js
```

Die Evidenzdatenbank (Stand L003), die Validierungsevidenz und das Kodierbuch liegen beim Autorenteam und gehören nicht in dieses Repository. `leitfaden.json` ist ein Zwischenergebnis und gehört ebenfalls nicht hinein.

## Woher die Zuordnung kommt

`rueckfuehrung_lf15.json` enthält die Rückführungstabelle aus Anhang E der Arbeit: je Massnahme das Prinzip, die Fragen und die Kennungen der Evidenzeinheiten. Wortlaut, Prinzipien, Zusammenhänge und Massnahmen liest `leitfaden.js` direkt aus `index.html`. Das Bauskript bricht ab, wenn eine Kennung in der Datenbank fehlt oder eine Massnahme nicht zum Leitfaden passt.

Je Prinzip zeigt der Browser die Belege seiner Massnahmen. Die Zahl der Gespräche je Zusammenhang und Prinzip stammt aus der Auszählung der Evidenzstärke und steht in `index.html` (`ZUS`, `EV`). Die Listen der Einheiten zu dieser Auszählung sind nicht hinterlegt. Kernbefund, Zusammenhänge und Voraussetzung führen deshalb keine einzelnen Belege.

## Validierung

Aus der Validierungsevidenz gehen nur die kodierten Befunde in den Browser. Wörtliche Aussagen, das Datum der Gespräche und die Gesprächskennungen bleiben draussen, weil sie für eine Veröffentlichung nicht freigegeben sind.

## Belegansicht des Leitfadens

Der Leitfaden zeigt die Belegzeichen nur, wenn die Adresse `?belege` enthält. Ohne diesen Zusatz lädt er `belege.js` nicht.
