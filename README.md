# Reaktionsfähig mit agentischer KI

Interaktiver Leitfaden für Geschäftsleitungen etablierter Unternehmen. Ergebnis der Masterarbeit «Organisationale Reaktionsfähigkeit im Zeitalter agentischer KI», EMBA Business Engineering, Universität St.Gallen.

## Veröffentlichen mit GitHub Pages

1. `index.html` und die leere Datei `.nojekyll` in ein Repository legen, im Hauptverzeichnis oder im Ordner `docs/`.
2. Im Repository unter Settings, Pages die Quelle «Deploy from a branch» wählen, Branch `main`, Ordner `/` oder `/docs`.
3. Nach rund einer Minute ist die Seite unter `https://<konto>.github.io/<repository>/` erreichbar.

Die Seite ist eine einzelne Datei ohne externe Abhängigkeiten. Antworten der Standortbestimmung und abgehakte Massnahmen bleiben im Browser der jeweiligen Person (localStorage), es wird nichts übertragen. Der Ergebniscode (`RF2-GL-…`) hat seit Fassung 15 elf Stellen, weil die Standortbestimmung elf Fragen führt. Codes früherer Fassungen (`RF1-…`) werden nicht mehr gelesen. Kleinbuchstaben stehen für Antworten ohne Beleg, ein Fragezeichen für «Weiss ich nicht». Codes mit Fragezeichen liest die frühere Webanwendung nicht.

## Inhalt ändern

Alle Inhalte stehen am Anfang des Skripts in `index.html`: `HF` (Handlungsfelder), `P` (Prinzipien), `FAELLE` und `Q` (Fragen). Web- und Lesefassung (Anhang E der Arbeit) führen denselben Inhalt, Stand Schlussfassung LF15. Jede Änderung steht im Änderungsprotokoll der Arbeit. Der Evidenz-Browser unter `evidenz/` führt dieselbe Schlussfassung und den Stand L003 der Evidenzdatenbank. Er wird mit `tools/evidenz/build.py` erzeugt.
