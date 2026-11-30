# Changelog

## 1.1.1 – 2026-11-30

- **Review Auswahl/Bulk neu:** Der Dialog hat die Abschnitte PDFs, „Ablage und Inhalt“, Zusätzlich und Zielordner. In einer Tabelle wird je Ablage (**Projekt komplett**, **je WPO**, **je Ersteller**) angehakt, ob Redline-PDF und/oder Multi-Tag-PDF entstehen; mehrere Ablagen in einem Lauf sind möglich. Eine Vorschau zeigt Ordner und Dateien.
- **Saubere Ordner:** `Review_<Zeit>\Projekt\Redline`, `…\MultiTag`, `…\Excel` bzw. `WPO\<Name>\…` und `Ersteller\<Name>\…`. Leere Ordner entstehen nicht; jede PDF wird einmal erzeugt und kopiert. Die Gesamt-Excel liegt oben.
- **Autofill ist ein eigener Haken** (Standard aus): Sortieren nach WPO oder Ersteller ändert die Reviews nicht mehr.
- Der Abschlussdialog nennt je Ablage Ordner- und Dateizahl.
- Fehler behoben: Gleichnamige PDFs aus verschiedenen Ordnern haben sich im Bulk-Lauf überschrieben; sie bekommen jetzt `_2`, `_3`.
- Die Web-Version ist noch unverändert.

## 1.1.0 – 2026-11-30

- **Multi-Tags sind nicht mehr „OK“** (Projektmodus mit 2TAG): „Projekt-Prüfung“ = „mehrfach vorhanden“. Ein leeres, „OK“- oder „Nicht relevant“-Review erscheint als „Korrektur erforderlich“ (Tag-Tabelle, Export, Review-Excel, Reviewtabelle der PDF, Web); der gespeicherte Eintrag bleibt. „Autofill OK“ füllt diese Tags nicht aus, im Viewer und in der PDF sind sie rot. Gilt ebenso für AUDIT-Doppelwerte mit leerem Review. Nur „Nicht relevant“ nimmt den Befund weg.
- **Neuer Befund „Ventil und Instrument nicht verbunden“:** Trifft ein PDF-Tag auf derselben Zeichnung eine Importzeile mit Ventilklasse („… Valve“) und eine ohne, steht in „Kommentar“ (auch Review-Excel, PDF) „Ventil und Instrument nicht verbunden – im CAD prüfen und anpassen“. Im Projektmodus „Projekt-Prüfung“ = „nicht verbunden“, kein „OK“, rot. Braucht die Spalte „Class Name“ in der Importliste.
- **„Nicht relevant“ blendet die Markierung aus:** kein Rot, kein Hellgelb (Tabelle, Viewer, Redline- und Multi-Tag-PDF, Web) und kein roter Multi-Tag-Eintrag; zählt nicht unter „Nur Abweichungen“. Die Texte in „Kommentar“ und „Projekt-Prüfung“ bleiben als Nachweis.
- **Review „NOK“:** Statt „Korrektur erforderlich“ steht in der Tag-Tabelle, in der Reviewtabelle der PDF und in der Web-Version **NOK** in Rot und fett. Auswahlliste, gespeicherte Werte und Review-Excel bleiben unverändert.
- **„Nicht relevant“ steht nicht in Exportlisten:** Tag-Export (Excel/CSV), Review-Excel, „Excel“ und „Vorschau“ der Tag-Tabelle, Tabellen-Vorschau, Blatt „Alle Tags“, Reviewtabelle der PDF und „Excel“ im Web. Die Pos.-Nr. der übrigen bleiben wie im Redline.
- **„Export Excel“ / „Export CSV“ wie angezeigt:** Spalten der Tag-Tabelle in Ihrer Reihenfolge, ausgeblendete fehlen; Excel mit Breiten, Farben und NOK rot/fett. Blatt „Dateien“ mit den sichtbaren Spalten der Dateiliste.
- Fehler behoben: Selbst ausgeblendete Prüf- und Schriftfeld-Spalten kamen beim Neufüllen der Tabelle wieder.
- Nach jedem Tabellen-Export wählen: **Datei öffnen**, **Ordner öffnen** oder Schließen.
- **PDF-Namensfilter im GUI-Design:** je Namensteil eine Tabelle mit Akzentkopf (Wert, Anzahl), Gitter und wechselnden Zeilen; Leertaste schaltet alle markierten Zeilen um; Buttons „Abbrechen · OK“.
- **Hinweis nur einmal:** Was in „Kommentar“ steht (Multi-Tag, nicht in Importliste, „?“ im Listenwert), wird in „Projekt-Hinweis“ nicht wiederholt.
- Blatt „Alle Tags“ prüft jetzt wie die Tag-Tabelle auch gegen die Importliste.

## 1.0.97 – 2026-11-30

- **Infozeile zeigt die Anzahl der Multi-Tags** (hinter TAGS): gezählt wie in der Multi-Tag-PDF (in der Importliste auch mit „?“ oder mehrfach in der PDF), über die ausgewählten PDFs und Prüftypen. Nur mit Importliste und Datenlink 2.
- **Infozeile nennt die Quelle der Importliste** (IMPORTQUELLE: Dateiname und Blatt, am Zeilenende).
- **Öffnen direkt aus der Infozeile:** Ordner-Symbol bei QUELLE öffnet den PDF-Quellordner, Excel-Symbol bei IMPORTQUELLE die Importliste.
- **Kachel-Editor:** Pfad der Importliste in dunkler Textfarbe, daneben ein grüner Excel-Knopf zum Öffnen der Datei.

## 1.0.96 – 2026-11-29

- **Neue Hilfe zweisprachig:** oben rechts **EN / DE** umschalten, Standard **Englisch** (die Wahl merkt sich der Browser). Englische Fassung mit Bildern der englischen Oberfläche (`img\en`, `workflow_en.js`); Inhalt auf aktuellem Stand (AUDIT, EMSR-TAG untereinander, rote Tag-Schrift, Schalter „Autofill OK“). Der Assistent bleibt deutsch.

## 1.0.95 – 2026-11-29

- **„Autofill OK“ ist jetzt ein Schalter und standardmäßig an** (gemerkt). Beim Laden einer PDF werden noch leere Reviews mit Projekt-Prüfung „OK“ automatisch ausgefüllt; vorhandene Reviews behalten Datum und User. Gespeichert wird erst mit „Speichern“; ohne eigene Eingaben kommt beim Wechseln keine Rückfrage (die Automatik füllt beim nächsten Laden neu). Aus- und wieder einschalten füllt wie bisher alle OK-Werte neu aus.

## 1.0.94 – 2026-11-29

- Fehler behoben: In PDF-Programmen wie PDF-XChange waren fehlerhafte Tags in Redline- und Multi-Tag-PDF **komplett rot verdeckt**. Die Tag-Schrift wird jetzt selbst rot nachgeschrieben, ohne Fläche.

## 1.0.93 – 2026-11-29

- **AUDIT-Doppelwert („?“) bleibt rot**, auch wenn das Review „OK“ oder „Nicht relevant“ ist (Viewer, Redline- und Multi-Tag-PDF, Web). Das Review gilt dann auch nicht als „OK“: Tag-Tabelle, Export, Review-Excel und Reviewtabelle zeigen „Korrektur erforderlich“ (der gespeicherte Eintrag bleibt). Andere Abweichungen kann das Review weiterhin annehmen.

## 1.0.92 – 2026-11-29

- **AUDIT:** Ein Wert mit „?“ am Ende (z. B. `LIT-110?`) ist in der P3D-Datenbank doppelt und gilt jetzt als Audit-Abweichung.

## 1.0.91 – 2026-11-29

- **AUDIT (Projektmodus):** Rechtsklick auf eine Importspalte der Tag-Tabelle › „prüfen (AUDIT)“; markierte Spalten zeigen „AUDIT“. Abweichung (Tag rot, Status „Audit-Abweichung“, Grund im Projekt-Hinweis), wenn der Wert fehlt oder „?“ enthält, in einer Tag-Spalte nicht zum PDF-Tag passt, je Importzeile verschieden ist oder nicht zur Projektdefinition passt (Codeliste mit dem Spaltennamen bzw. PDF-Prüfregel mit dem Spaltennamen als pdf_type). Die Auswahl wird mit dem Projekt gespeichert und ist im Admin sperrbar.

## 1.0.90 – 2026-11-29

- Fehler behoben: **Rechtsklick in die Tabelle** (Kopieren, Einfügen, Filtern, Spalten …, nach Excel) öffnete kein Menü mehr.

## 1.0.89 – 2026-11-29

- **EMSR-TAG im PDF:** Die ausgewählten Angaben (z. B. Ersteller, Tag, Typ) stehen jetzt untereinander statt in einer Zeile; mehrere Importzeilen je Tag sind durch eine Leerzeile getrennt. Gilt im Viewer, in Redline- und Multi-Tag-PDF und in der Web-Version.

## 1.0.88 – 2026-11-28

- **Handbuch** auf aktuellem Stand (Sprache, Assistent, Aktiv/Namensfilter, Kommentar, EMSR-TAG, Stempel, Bulk, Admin & Web-Server); Bilder neu in doppelter Auflösung.
- **Assistent:** Bilder scharf (Bildschirmauflösung), Fenster größer und maximierbar, Bild in Originalgröße; „Ganzes Bild einpassen“.
- Fehler behoben (seit 1.0.86): Knopf „Sprache“ stand in der Gruppe „Admin“; auf Deutsch blieben Texte aus Admin-Dialog und Tabellenleisten englisch.

## 1.0.87 – 2026-11-28

- **Admin › Web-Server wie im Menüband:** Gruppe „Web“ mit Kopfleiste und großen Symbolknöpfen; Symbol grün, solange der Server läuft.

## 1.0.86 – 2026-11-28

- **Oberfläche vollständig in Deutsch, English, Français; Standard ist Englisch.** Eine früher gewählte Sprache bleibt erhalten. Neuer Katalog `assets/i18n/catalog_gui.json`; auch Standardknöpfe von Qt folgen der Sprache. Feste Zellenwerte (Review, Projekt-Prüfung, Hinweise) werden nur angezeigt übersetzt; Daten, Filter und Ausgaben bleiben deutsch. Web-Version, Handbuch und PDF-/Excel-Inhalte sind nicht übersetzt.
- **Admin-Dialog** (Menüband „Admin“, passwortgeschützt), übernommen aus P3D Tag Compliance: Lizenz (Positionen je Ausgabelauf, Zeitlimit), Zugriff (Netzwerke, Rechnerbindung), Bereiche / Funktionen sperren (ausgegraut und inaktiv). Ohne Admin-Eintrag gilt die Vollversion. Einstellungen in `configdmin.db`.
- **Web-Server, HTTPS, Browser und Offline-Bericht** liegen jetzt im Admin-Dialog; die Menüband-Gruppe „Web“ entfällt. Sperre, abgelaufene Lizenz und Zugriffsregeln gelten auch für den Start über Launcher oder `.bat`.

## 1.0.85 – 2026-11-28

- **Multi-Ansicht zoomt wieder auf den gewählten Tag.** Seit dem weiteren Zoom im Einzel-Viewer (1.0.76) zeigten die Felder fast die ganze Zeichnung.

## 1.0.84 – 2026-11-28

- **Fehler behoben: Nach dem Einlesen wurde die erste PDF nicht geladen** (seit 1.0.71). Die automatische Auswahl stand auf der Spalte „Aktiv“, und eine Auswahl dort hat nichts geladen; das galt auch für die Pfeiltasten. Klicks auf den Haken wechseln die PDF weiterhin nicht.

## 1.0.83 – 2026-11-28

- **Tag-Schrift rot bei jedem Fehler:** Review „Korrektur erforderlich“, Projekt-Befund, „?“ im Listenwert, nicht in der Importliste, doppelt oder Multi-Tag. In PDF und Viewer. Die Einfärbung steht jetzt im Seiteninhalt der PDF-Kopie (nicht mehr als Kommentar), damit auch PDF-Programme sie zeigen, die Kommentare selbst neu zeichnen. Das Original bleibt unverändert.

## 1.0.82 – 2026-11-28

- **Bulk-Review:** oben drei Knöpfe **All · WPO · Ersteller** statt der Auswahlliste „sortieren“.

## 1.0.81 – 2026-11-28

- **Review-Stempel im Viewer verschiebbar:** mit der Maus ziehen, Rechtsklick = Position zurücksetzen. Die Lage wird je PDF gemerkt und gilt für Redline-, Multi-Tag- und Kommentar-PDF.

## 1.0.80 – 2026-11-28

- **Spalte „Kommentar“** in der Tag-Tabelle (Desktop und Web): doppelter Tag, Multi-Tag, nicht in Importliste, „?“ im Listenwert. Auch im Excel-/CSV-Export und in der angehängten Reviewtabelle der PDF.
- **Review-Stempel im Viewer** sichtbar, solange „Kommentare bearbeiten“ an ist (verschiebbar ist er in der PDF).
- **Bulk-Review sortiert in Ordner** nach WPO oder Ersteller. Dabei wird nach Rückfrage „Autofill OK“ angewendet und gespeichert. WPO = häufigstes WPO der PDF, sonst „Checked“; die Gesamt-Excel bleibt im Hauptordner.

## 1.0.79 – 2026-11-28

- **„?“ im Listenwert wird im Projektmodus als Fehler erkannt** (z. B. `301-30-?-XV-100`): Spalte „Projekt-Prüfung“ = „Code unvollständig“, roter Rahmen, roter Eintrag. Ursache: die Projektprüfung hat nur das aus der PDF gelesene Tag (`XV-100`) geprüft, nie den Wert aus der Importliste. Das „?“ am Ende eines Tags mit Nummer (Doppel-Kennzeichen) zählt nicht.
- **Tag ohne Listeneintrag:** Bemerkung „nicht in Importliste“ in PDF und Viewer (roter Eintrag), in „Projekt-Hinweis“ (Projektmodus), in der Review-Excel (Review-Kommentar) und in der Reviewtabelle der PDF.
- **Multi-Tag-PDF** enthält jetzt auch die EMSR-TAG-Einträge (bisher fehlten sie dort).

## 1.0.78 – 2026-11-28

- **Tag-Schrift doppelter Tags rot:** in Redline- und Multi-Tag-PDF und im Viewer erscheint die Beschriftung des Tags selbst rot (Kommentar im Modus „Aufhellen“, die Zeichnung bleibt unverändert). Gilt auch für Multi-Tags mit Eintrag.

## 1.0.77 – 2026-11-28

- **Doppelte und Multi-Tags in roter Schrift:** in der Tag-Tabelle (Spalte „Tag“, Desktop und Web) und beim EMSR-TAG-Eintrag (Text und Linie rot statt blau), im Viewer und in der PDF. Die Rahmenfarben bleiben (grün = Prüfung bestanden).

## 1.0.76 – 2026-11-28

- **Menüband passt sich der Breite an:** Knöpfe nur so breit wie ihr Text; reicht der Platz nicht, zeigen einzelne Gruppen nur Symbole (Text im Tooltip). Web und Hilfe sind standardmäßig eingeklappt.
- **Assistent** (Menüband „Projekt“): führt Schritt für Schritt durch den Arbeitsablauf, mit Stand, Bild aus dem Handbuch, „Im Programm zeigen“ und „Ja, ausführen“.
- **Tag-Tabelle und Viewer:** Die Knopfleisten brechen um, das Fenster wird nicht mehr breiter als der Bildschirm. Standardteilung 50 %; die mit der Maus gezogene Größe wird gemerkt (auch nach „2. Monitor“).
- **Kommentare im Viewer sind standardmäßig an** (Desktop und Web). Der Zoom auf ein Tag zeigt mehr Umfeld.
- **Grün = Prüfung bestanden:** Der Rahmen eines korrekten Tags bleibt grün; blau sind nur Linie und Textfeld des EMSR-TAG.
- **Kommentare überdecken sich nicht mehr:** Ist in der Nähe kein Platz, rückt der Eintrag weiter weg (mit Linie). Textfelder haben weißen Hintergrund.
- **Review-Stempel verschiebbar** (PDF-Stempelkommentar) und auf freier Fläche, wenn möglich oben rechts; Legende um den blauen Eintrag ergänzt.

## 1.0.75 – 2026-11-28

- **EMSR-TAG ins PDF:** Jedes Tag mit Treffer in der Importliste bekommt ein blaues Callout (Kasten ums Tag, Linie, Textfeld) mit den Angaben der Liste, auf der PDF-Ebene „EMSR-TAG“. Standard ist die Listenspalte von Datenlink 2 (Gesamt-Tag).
- **Spalten wählen:** Rechtsklick auf einen Spaltenkopf der Tag-Tabelle › „… ins PDF schreiben (EMSR-TAG)“. Markierte Spalten zeigen das Symbol „PDF“; mehrere stehen nebeneinander im Callout, ohne Markierung gibt es keine Callouts. Die Auswahl gehört zu den Projekteinstellungen.
- In der Redline-PDF und im Viewer unter „Kommentare bearbeiten“ (verschiebbar, auch in „PDF erstellen“), ebenso im Web-Server. Blau ersetzt den grünen Rahmen; fehlerhafte Tags bleiben rot gerahmt. Die Multi-Tag-PDF aus dem Menüband bleibt wie bisher.

## 1.0.74 – 2026-11-28

- **Quellordner aktiv/inaktiv:** Unter „Pfade“ hat jeder PDF-Quellordner einen Haken. Nur angehakte Ordner werden gescannt (Desktop und Web-Server); inaktive bleiben in der Liste. Wirksam nach „Speichern“. Ein nicht gefundener Ordner ist mit „✗“ markiert. Gespeichert in `paths.json` (Feld `inactive`), auch in den Projekteinstellungen.

## 1.0.73 – 2026-11-27

- **Launcher: Projekt in die portable Kopie mitnehmen.** Neuer Haken „Include current project“: die Datenbank des geöffneten Projekts (Definitionen, Einstellungen) wird nach `data\projects` der Kopie kopiert. Eine neue Kopie startet gleich mit diesem Projekt. Ein vorhandenes Projekt auf dem Ziel wird nur nach Rückfrage ersetzt (vorher Sicherung `.bak-…`); eigene Einstellungen des Ziels bleiben unverändert.
- Liegt das gemerkte Projekt nicht mehr am alten Pfad (z. B. anderer Laufwerksbuchstabe des USB-Sticks), wird die gleichnamige Datei im Ordner `data\projects` geöffnet.

## 1.0.72 – 2026-11-27

- **Web-Server wahlweise über HTTPS**, HTTP bleibt Standard. In der App: Menüband „Web“, Knopf „HTTPS“; im Launcher: Haken „HTTPS“; Kommandozeile: `--https` oder `--cert x.crt --key x.key`.
- Zertifikat: eigenes `server.crt` + `server.key` (PEM, ohne Passwort) in `config\https` im Datenordner, sonst wird einmalig ein selbstsigniertes erzeugt (neues Paket `cryptography`). Der Inhalt und der SHA-256-Fingerabdruck stehen beim Start in der Ausgabe.

## 1.0.71 – 2026-11-27

- **PDF laden nur noch per Doppelklick** (oder Pfeiltasten). Ein Klick und Mehrfachauswahl mit Strg/Umschalt markieren nur, ohne jedes Mal zu laden. Die geladene PDF steht in der Dateiliste fett.
- **PDFs für den Review auswählen:** neue Spalte **„Aktiv“** in der Dateiliste (Haken je PDF), Knöpfe „Aktiv: alle / keine“ (wirken nur auf die angezeigten Zeilen).
- **PDF-Namensfilter:** Filtersymbol im Kopf der Spalte „PDF“; je Namensteil (getrennt an „-“ und „_“) mit mehreren Werten eine Liste. Klick öffnet, Doppelklick löscht den Filter; bei aktivem Filter ist das Symbol hervorgehoben.
- Geprüft wird, was **angehakt ist und der Namensfilter anzeigt** – in Alle Tags, Review Importliste, Tabellen-Vorschau, Export, Review/Bulk, Multi-Tag-PDF und Offline-Bericht; die Kopfzeile nennt „AUSWAHL x von y PDFs“. Anzeigen lässt sich weiter jede PDF. Die Web-Version kennt die Auswahl noch nicht.

## 1.0.70 – 2026-11-27

- **Fehler behoben: möglicher Programmabsturz nach „PDF erstellen – wie angezeigt“** (Hauptviewer und Multi-Ansicht). Beim Auslesen der Ansicht wurde Speicher beschädigt; der Absturz konnte erst später auftreten.

## 1.0.69 – 2026-11-27

- **Fehler behoben: Multi-Tags waren im Redline-PDF grün.** Mit Importliste (Datenlink 2) gelten Tags, die in der Datenbank mehrfach stehen („?“), jetzt als fehlerhaft: roter Rahmen, hellgelb, „Multi Tag Eintrag in Projekt“ mit den Datenbankzeilen im Kommentar und als sichtbarer Eintrag mit Linie wie in der Multi-Tag-PDF. Hat der Review das Tag angenommen („OK“, „Nicht relevant“), bleibt es grün. Gilt für die gewählte PDF und den Bulk.
- **Review-Excel:** Der Review-Kommentar nennt den Multi-Tag-Eintrag; ohne eigenen Review-Wert steht „Offen“. Die Reviewtabelle im Redline-PDF zeigt die Datenbankzeilen.
- Die Web-Version ist hier noch nicht angepasst.

## 1.0.68 – 2026-11-27

- **Review / Audit: „Alle Ausgaben nur für PDFs mit Multi-Tags“** (Desktop und Web, unter „PDFs“, Standard aus). Redline-PDF, Multi-Tag-PDF, Review-Excel je PDF und gesamt entstehen dann nur für Zeichnungen mit mindestens einem Multi-Tag. Braucht Datenlink 2.

## 1.0.67 – 2026-11-27

- **Web-Server auf dem Stand der Desktop-App.** Projekt, Projektmodus, Importliste, Datenlink-Felder, „Zeichen ersetzen“, Review-Layer und Stempel übernimmt er so, wie sie am Server-PC eingestellt sind (**nur lesend**); gespeichert wird aus dem Browser nur der Review.
- Prüfen im Browser: **Prüftypen**, **Projektspalten** mit „Nur Abweichungen“, **Importspalten** mit Abgleich, **2TAG**, Blatt **Review Importliste**, Zeilen aus dem Review nehmen/wiederherstellen/zeigen, **Autofill OK**, PDF-Scan-Spalten, Kopieren/Einfügen/Leeren, Spalten ein-/ausblenden und ordnen. Prüftypen, 2TAG, Abgleich, Spalten und Eintragspositionen gelten je Browser.
- Viewer: **Multi-Ansicht** (Doppelklick auf ein Multi-Tag; höchstens 6 Vergleichsfelder, der Rest eingeklappt), **Kommentare bearbeiten**, **PDF erstellen** (wie angezeigt oder ganze PDFs mit Kommentaren).
- Ausgaben: **Multi-Tag-PDF** (auch im Bulk), **Reviewtabelle**, monochrom wie im Viewer, **Excel wie angezeigt**; Redline, Review-Excel und Export mit Projektprüfung. **Handbuch** im Browser.
- Offline-Bericht: Prüftypen, Projektspalten, Importspalten und aus dem Review genommene Tags wie in der Web-Version.
- Nicht im Web: Projekt, Projektdefinitionen, Importliste/Kachel-Editor, Pfade, Tag-Muster und Einstellungen ändern; 2. Monitor, Tabellenprofile, Sprachwahl.
- Intern: Tabellenzeilen und Abgleich nach `core\tables.py` (Desktop und Web nutzen dasselbe); Prüftypen je Anfrage (`type_filter.using`); Projekt-Datenbank im Web nur lesend geöffnet.

## 1.0.66 – 2026-11-27

- **Rote Einträge als Callout:** Text und Linie sind in der PDF ein einziger Kommentar. Verschiebt man das Textfeld in Acrobat, PDF-XChange oder Bluebeam, bleibt die Linie am Tag und wird nachgeführt. Jeder Eintrag hat jetzt eine Linie und einen dünnen Rahmen. Im PDF-Programm geänderte Positionen merkt sich das Tool nicht.

## 1.0.65 – 2026-11-27

- Review-Stempel ergänzt: **Zeichnungsnummer und Rev**, **Name und Stand der Importliste** (Änderungsdatum der Excel-Datei, sonst Importzeitpunkt) und das Feld **„Geprüft von / Datum / Unterschrift“** zum Ausfüllen; Stempel quer in drei Spalten, auf kleinen Blättern kleiner.
- **Doppelte Tags hellgelb hinterlegt** (durchscheinend) in Multi-Tag-PDF, Viewer, Multi-Ansicht und „wie angezeigt“; Legende ergänzt.
- PDF „wie angezeigt“: die **PID-Reiter farbig** wie im Viewer (Review-PDF grün, die anderen blau).

## 1.0.64 – 2026-11-27

- **Ein Viewer statt zwei Fenster:** Die Multi-Ansicht erscheint jetzt im PDF-Viewer selbst (auch auf dem 2. Monitor). Einfacher Klick auf ein Tag = Einzelansicht, Doppelklick auf ein Multi-Tag = Multi-Ansicht; Knopf „Einzelansicht“ führt zurück. Ohne 2. Monitor bekommt der Viewer dabei die volle Breite. „Kommentare bearbeiten“ und „PDF erstellen“ gibt es nur noch einmal, in der Viewer-Leiste.
- **Review-Stempel** in Redline-, Multi-Tag- und Kommentar-PDF: oben rechts auf freier Fläche „AUTOMATISCHER REVIEW“ mit Bereich (Prüftypen), Windows-Benutzer, Datum und Legende; **„NUR ZUM REVIEW“** unter 30° über dem Plankopf. Das Blatt „wie angezeigt“ bekommt eine Stempelzeile. Abschaltbar unter Einstellungen.
- **Multi-Tag-PDF mit allen Tags:** korrekte Tags werden wie im Viewer **grün** umrahmt (fehlerhafte rot), zusätzlich zu den roten Multi-Tag-Einträgen.
- **Abfrage bei mehreren PDFs:** „Nur PDFs mit Multi-Tags“ oder „Alle PDFs“ (im Bulk der Haken darunter, Standard: nur mit Multi-Tags). Eine einzeln gewählte PDF wird immer ausgegeben.

## 1.0.63 – 2026-11-27

- **Fehler behoben:** Bei offenem Multi-Review-Fenster folgt es jetzt der Tag-Auswahl: wieder ein Multi-Tag → das Fenster zeigt ihn; ein anderes Tag oder eine andere PDF → das Fenster schließt, der normale Viewer zeigt die Einzelansicht.
- Multi-Review-Viewer: Auch die **Review-PDF links ist auf das Tag gezoomt**; das gezeigte Tag ist in allen Feldern **rot** umrahmt.
- Multi-Review-Viewer: Der Reiter der **Review-PDF ist grün**. Neuer Knopf **⛶ Vollbild** je Feld: nur dieses Feld, die anderen klappen ein; nochmal ⛶ stellt die vorherige Anordnung her.
- **PDF aus dem Viewer erstellen** (Hauptviewer: Leiste „Multi Tag“; Multi-Review-Fenster: oben):
  - *wie angezeigt:* die gezeigten Ausschnitte mit Rahmen und roten Einträgen, im Multi-Review in der eingestellten Anordnung auf einem Blatt (Vektorgrafik, Monochrom wird übernommen);
  - *ganze PDF(s) mit Kommentaren:* vollständige Zeichnungen mit den Einträgen an den eingestellten Positionen, bei mehreren Feldern in einer Datei.

## 1.0.62 – 2026-11-27

- **Automatische Platzierung der roten Einträge meidet jetzt die Zeichnung:** gesucht wird die nächste möglichst leere Fläche (ohne Linien, Texte, andere Einträge), bis ca. 160 PDF-Punkte vom Tag. Steht ein Eintrag nicht direkt am Tag, verbindet ihn eine rote Linie. Bereits von Hand verschobene Einträge bleiben, wo sie sind.

## 1.0.61 – 2026-11-27

- Multi-Review-Viewer: je Feld **▁ Einklappen** (die PDF bleibt als Reiter mit ihrem Namen in der Leiste „Eingeklappt“ und kommt per Klick zurück) und **✕ Schließen**. Die sichtbaren Felder teilen sich den Platz neu; Zoom und Lage bleiben.
- Multi-Review-Viewer: Knopf **„Kommentare bearbeiten“** zeigt in allen Feldern die roten Review-Einträge; sie lassen sich mit der Maus auf freie Flächen ziehen (Rechtsklick: zurücksetzen). Die Positionen sind je PDF dieselben wie im Hauptviewer und gelten für die Multi-Tag-PDF.

## 1.0.60 – 2026-11-27

- **Multi-Tag-Zellen mit roter Schrift** (zusätzlich zu hellgelb, mit 2TAG).
- **Neu: Multi-Review-Viewer.** Doppelklick auf eine solche Tag-Zelle öffnet ein Fenster: links die aktuelle PDF als ganze Seite, rechts im Raster (3 × 2) die anderen Zeichnungen, auf denen das Tag laut Importliste steht, je mit PID-Nummer als Reiter und auf die Fundstelle gezoomt. Ab der 7. Zeichnung weitere Reiter. Mit zweitem Bildschirm öffnet das Fenster dort. Nicht gescannte Zeichnungen werden benannt.

## 1.0.59 – 2026-11-27

- **Handbuch erweitert:** eigene Kapitel „Prüftypen“, „2TAG“ und „Multi-Tag-PDF & Kommentare“ mit nummeriertem Ablauf; zu den Themen stehen jetzt die Ansichten der Oberfläche mit Nummern und Erklärungen (dieselben wie im Kapitel „Workflow Schritt für Schritt“). Alle Bildschirmfotos neu erzeugt, neue Ansichten für Pfade, Listenabgleich, Prüftypen, 2TAG, Multi-Tag, Excel-Vorschau und Tabellenbedienung. Texte auf den Stand 1.0.58 gebracht.

## 1.0.58 – 2026-11-27

- **Neu: Prüftypen** (Menüband „3 Prüfen“, erster Knopf): Optionstabelle mit Haken je Tag-Typ, Anzahl Tags und PDFs; Doppelklick auf eine Zeile = nur dieser Typ. Der Vorfilter gilt für die gesamte Prüfung: Tag-Tabelle, Alle Tags, Review Importliste, Viewer-Rahmen, Redline, Multi-Tag-PDF, Review-Excel, Bulk, Export und Offline-Bericht. Er wird gemerkt und steht vorn in der Kopfzeile. Importzeilen abgewählter Typen gelten nicht als „fehlt im PDF“. Die Dateiliste zeigt weiter alle gefundenen Tags; der Web-Server prüft immer alles.

## 1.0.57 – 2026-11-27

- **Fehler behoben: Tags blieben trotz Eintrag in der Importliste „n.a.“**, wenn die Liste ohne Bindestrich schreibt (`FV501`, `XV509`) und die PDF `FV-501`, `XV-509` liefert. Beim Datenlink 2 zählt der Bindestrich zwischen Buchstaben und Nummer nicht mehr.
- **Vorschau vor dem Excel-Export:** neuer Knopf „Vorschau“ neben „Excel“ in der Leiste der Tag-Tabelle; bei allen Tabellen per Rechtsklick auf das Excel-Symbol in der Ecke. Zeigt Spalten, Reihenfolge, Breiten und Farben wie in der Datei (höchstens 500 Zeilen) und führt direkt zum Speichern.

## 1.0.56 – 2026-11-27

- Mehr Platz für die Tabellen: Die Reiterzeile „P&ID-PDF-Reader“ entfällt.
- Der Blattkopf ist einzeilig: Untertitel und Projektzeile (Projekt, Quelle, PDFs, Tags, Fehler) stehen hinter dem Titel.
- Der Filter der Dateiliste steht hinter dem Excel-Knopf und reicht höchstens bis zum Ende der Spalte „Rev“.
- Titel und Filter der Tag-Tabelle stehen hinter „Reset Layout“ der Dateiliste (auch bei eingeklappter Dateiliste sichtbar).

## 1.0.55 – 2026-11-27

- **Neuer Knopf „2TAG“** in der Leiste der Tag-Tabelle (wird gemerkt, Standard aus; braucht Datenlink 2). Plant 3D hängt bei doppelt angelegten Tags in der Datenbank ein „?“ an (PDF `PI-100`, Liste `PI-100?`). Eingeschaltet zählt das „?“ am Ende beim Abgleich nicht, beide Listenzeilen werden verknüpft.
- Betroffene Tags: **Tag-Zelle hellgelb**, Hinweis **„Multi Tag Eintrag in Projekt“** als Tooltip und im Projektmodus in „Projekt-Hinweis“; sie zählen unter „Nur Abweichungen“. Gilt für alle Fundstellen im Projekt, auch wenn die Kopie auf einer anderen PID liegt (diese wird genannt). „Review Importliste“ bekommt die Spalte „2TAG-Hinweis“.
- Nur Tags mit Nummer: `…-CKV?` oder `…-PT-?` (fehlende Nummer) bleiben unverändert.
- **Neuer Knopf „Multi-Tag-PDF“:** Kopie der PDF (gewählte oder alle, wird gefragt) mit rotem Rahmen und rotem Eintrag oberhalb jedes doppelten Tags: je Datenbankzeile das komplette Tag und die PID Number, auch von anderen PIDs. Erfasst Tags mit „?“-Eintrag (unabhängig vom Knopf 2TAG) und Tags, die mehrfach in der PDF vorkommen. Sichtbar höchstens 6 Zeilen, alle im PDF-Kommentar; ohne Fundstelle keine Datei. Einträge benachbarter Tags weichen einander aus (dann mit roter Linie zum Tag); Zeichnungsverweise zählen nicht. Das Original bleibt unverändert.
- **Neuer Knopf „Kommentare bearbeiten“ im PDF-Viewer:** zeigt die roten Multi-Tag-Einträge über der PDF, sie lassen sich mit der Maus frei verschieben (Rechtsklick: Position zurücksetzen). Die Positionen werden je PDF gemerkt und in die Multi-Tag-PDF übernommen; verschobene Einträge bekommen eine rote Linie zum Tag.
- **Neuer Knopf „Reviewtabelle“:** eingeschaltet bekommen Multi-Tag-PDF und Redline-PDF am Ende zusätzliche Seiten (A3 quer) mit allen Reviewpunkten (Tags mit Review-Eintrag; in der Multi-Tag-PDF auch alle doppelten Tags). Die Spalten entsprechen der Tag-Tabelle, wie sie eingestellt ist (Auswahl, Reihenfolge, Breiten, Importspalten), davor die Pos.-Nr., in der Multi-Tag-PDF dahinter die Datenbankzeilen; bei vielen Spalten wird das Blatt größer (auf A3 gedruckt kleinere Schrift).
- **Review / Audit (Bulk):** neuer Haken „Multi-Tag-PDF je PDF“ (braucht Datenlink 2).
- **Monochrome Ausgabe:** steht der Viewer auf „Monochrom“, wird auch die Zeichnung in Redline- und Multi-Tag-PDF schwarz-weiß (weiterhin Vektorgrafik); Review-Elemente behalten ihre Farben. Rasterbilder und Farbverläufe bleiben farbig.
- „2TAG“, „Multi-Tag-PDF“ und „Reviewtabelle“ stehen in einer zweiten Leiste „Multi Tag“ über der Tag-Tabelle, „Kommentare bearbeiten“ entsprechend über dem Viewer.

## 1.0.54 – 2026-11-26

- **Fehler behoben: Rechtsklick in den Tabellen öffnete kein Menü** (Dateiliste, Tag-Tabelle, Alle Tags, Prüfblätter, Raster der Projektdefinitionen). Das Menü war vorhanden, hing aber an der falschen Stelle.
- **Mehrere Zellen markieren** wie in Excel (Maus ziehen, Strg/Umschalt); ganze Zeilen über die Zeilennummer. Bisher markierte ein Klick immer die ganze Zeile.
- Menü und Tasten: **Kopieren** (Strg+C, alle markierten Zellen), **Einfügen** (Strg+V), **Zellen leeren** (Entf), **Alles markieren** (Strg+A). Einfügen und Leeren wirken nur auf die Review-Spalten der Tag-Tabelle: ein Wert geht in alle markierten Zellen, ein Block ab der linken oberen; bei markierten ganzen Zeilen nur in die Spalte der aktuellen Zelle.

## 1.0.53 – 2026-11-26

- **Projektdaten in der Projekt-Datenbank:** Mit gewähltem Projekt liegen die **Review-Einträge** (mit Verlauf, inklusive aus dem Review genommener Tags) in dessen Datenbank, je Projekt getrennt. Vorhandene JSON-Reviews werden beim ersten Laden übernommen; die Dateien bleiben unverändert. Ohne Projekt bleibt es bei `data\reviews`.
- **Gelesene PDF-Daten** (Tags, Schriftfeld, Fundstellen) werden im Projekt gespeichert. Beim nächsten Scan werden nur neue oder geänderte PDFs neu gelesen; nach einem Tool-Update oder geänderten Tag-Mustern alle. Die PDF-Dateien selbst werden nicht gespeichert.
- **Einstellungen werden automatisch gespeichert** (Importliste mit Kachel-Editor-Anpassung und Datenlinks, Tabellenansichten, Pfade, Tag-Muster, Optionen, neu auch „Zeichen ersetzen“): alle 30 Sekunden bei Änderungen, beim Projektwechsel und beim Beenden. Der überschriebene Stand bleibt je Tag einmal erhalten (letzte 5 Tage, Tabelle `settings_backups`).
- **Projektwechsel** lädt die Einstellungen des neuen Projekts ohne Rückfrage (Rückfrage nur, wenn vorher kein Projekt gewählt war). Ein neues Projekt startet mit den aktuellen Einstellungen. Der Menüpunkt „Einstellungen des Projekts laden“ entfällt.

## 1.0.52 – 2026-11-26

- **Neuer Review-Wert „No Tag“** für Einträge, die kein Tag sind (z. B. Fehlerkennung „MARCH-2025“ als Instrument): sie werden weder im Viewer noch im Redline-PDF gekennzeichnet (auch nicht gelb als doppelt), in der Desktop- und der Web-Version. Zeile und Review-Wert bleiben in Tag-Tabelle, Review-Excel und Export; die Pos.-Nr. der übrigen Tags ändern sich nicht (im Redline-PDF bleibt die Nummer frei).

## 1.0.51 – 2026-11-25

- **Excel-Export wie angezeigt** (Excel-Symbol in der Tabellenecke): sichtbare und hinzugefügte Spalten in deiner Reihenfolge, ausgeblendete nicht, Filter und Sortierung wie gehabt; neu mit Kopffarbe, Zellfarben (doppelte Tags, Regelverstöße), Ausrichtung und den Spaltenbreiten der Ansicht. CSV enthält wie bisher nur die Werte.
- Das Excel-Symbol gibt es jetzt auch im Raster der **Projektdefinitionen**.
- Fehler behoben: gleich benannte Spalten (z. B. hinzugefügte Importspalte „Tag“) ergaben eine ungültige Excel-Tabelle; die zweite heißt jetzt „Tag (2)“.

## 1.0.50 – 2026-11-25

- **Projektregel Instrument wieder mit Bindestrich** (ersetzt 1.0.46): `PDF_INSTRUMENT` ist wieder Kürzel + `-` + Nummer (`TIT-130`, „Function-Number“); die Schreibweise ohne Trennzeichen ist ein Regelfehler. Projekt-Datenbanken mit dem Standard aus 1.0.46 bis 1.0.49 werden beim Öffnen zurückgestellt; selbst geänderte Strukturen bleiben unberührt. Die Segment-Quelle `alnum` bleibt verfügbar.

## 1.0.49 – 2026-11-24
- **Performance bei großen Datenmengen** (Messung mit 663 PDFs, 28 509 Tags, 30 000 Importzeilen, Benchmark offscreen; Zeiten inkl. Last durch parallelen Testlauf): Tabellen neu füllen (`_refresh`) 6,0 s → 1,4 s, Blatt „Alle Tags“ 5,6 s → 0,9 s, Tabellen-Vorschau 1,6 s → 0,9 s.
  - **Sortierung** (`gui/fast_proxy.py`, `FastSortProxy` statt Kit-Proxy; Kit unverändert): Sortierschlüssel je Spalte einmal berechnen statt bei jedem der ~200 000 Vergleiche; ist die Quelle schon aufsteigend sortiert (Standard: Spalte 0), entfällt die Sortierung ganz; wiederholte `sort()`-Aufrufe ohne geänderte Daten tun nichts mehr (der Kit ruft sie nach dem Füllen mehrfach auf). Reihenfolge und Ergebnis bleiben gleich.
  - **Review-Speicher** (`ReviewStore`): `resolve()`/Hash je Instanz nur einmal, neuester Stand je PDF-Ordner über den Ordner-Zeitstempel statt `glob`, Review-Dateien werden bei unverändertem Zeitstempel/Größe nicht erneut gelesen und geparst.
  - **Pfade** (`paths.home_dir`/`_ensure`): aufgelöster Datenordner gemerkt, `mkdir` nur wenn der Ordner fehlt (wurde je PDF und Tabelle mehrfach aufgerufen).
  - **Datenlink** (`DataLink.tag_rows`): Importzeilen einer Zeichnung je Zeichnung einmal bilden statt je Tag.

## 1.0.48 – 2026-11-24
- **Tag-Tabelle: Regelverstoß sichtbar.** Der Tag-Wert einer Zeile mit Befund in „Projekt-Prüfung“ (Regelfehler, Code fehlt/unvollständig, mehrfach vorhanden) ist hellgelb hinterlegt (Farbe wie doppelte Tags, `appearance.DEFAULT_DIRTY`).
- **Zeichen im Tag ersetzen** (Rechtsklick auf den Spaltenkopf „Tag“ › „Zeichen ersetzen …“ / „Ersetzung zurücknehmen“): der Nutzer ersetzt ein Zeichen durch ein Zeichen seiner Wahl, auch durch nichts (`-` → leer: XV-130 → XV130). Der Spaltenkopf zeigt dann den Hinweis „edit“. Die Regel wird gemerkt (`config/state.json`, Schlüssel `tag_edit`), das Original in PDF und Review-Speicher bleibt unverändert. Sie wirkt auf Anzeige und Export (Tag-Tabelle, Alle Tags, Excel/CSV, Review-Excel), die Projekt-Prüfung (`Checker.check`) und den Abgleich mit der Importliste. Das Ersatzzeichen darf das gesuchte Zeichen nicht enthalten. Kern: `core/tag_edit.py`, Oberfläche: `gui/tag_edit_ui.py`.

## 1.0.47 – 2026-11-24
- **Kachel-Editor: Kachel anfassen oder ziehen löst nichts aus.** Bisher wirkte schon das Drücken der Maustaste (Kachel auswählen, Inspektor „Aktive Kachel“ füllen, Spaltenwahl für den Excel-Export). Jetzt wirkt ein einfacher Klick erst beim Loslassen ohne Ziehen; wird die Kachel in „Nicht exportiert“ oder „Ausgeblendet“ gezogen, beginnt die Aktion erst beim Ablegen. Umgesetzt als Verhaltens-Ersetzung in `tools\translate_column_editor.py` (Abschnitt `PY`, `qml/ColumnCard.qml`), damit sie nach einem neuen Kopieren aus Tag Compliance erhalten bleibt; `qml_resources.py` neu gebaut.

## 1.0.46 – 2026-11-24
- **Projektregel Instrument: Tag ohne Bindestrich.** `PDF_INSTRUMENT` ist jetzt Kürzel + Nummer ohne Trennzeichen (`VX130` korrekt, `VX-130` = Regelfehler Projektdefinition). Dafür gibt es die neue Segment-Quelle `alnum` (nur Buchstaben/Ziffern, sonst hätte „freier Text“ `VX-` als Kürzel akzeptiert). Projekt-Datenbanken mit der alten Standard-Struktur (Kürzel + `-` + Nummer) werden beim Öffnen automatisch umgestellt; selbst geänderte Strukturen bleiben unberührt.

## 1.0.45 – 2026-11-24
- **Tag-Tabelle (untere Tabelle): Spaltenbreite Autofit als Standard.** Die Breiten werden nicht mehr in der automatisch gemerkten Ansicht gespeichert (`table_views.NO_WIDTH_TABLES`), sonst galten nach dem ersten Speichern alle Spalten als „vom Nutzer gesetzt“ und wurden nie mehr angepasst. Reihenfolge, Ausblendung und Sortierung bleiben gemerkt; benannte Ansichten („Save Layout“) behalten ihre Breiten.

## 1.0.44 – 2026-11-24
- **Dateiliste (obere Tabelle) ohne Importspalten:** Treffer und Listenspalten des Datenlinks stehen nur noch in der Tag-Tabelle. Datenlink 1 (Zeichnung) bleibt aktiv und wirkt weiter im Abgleich.
- **Kopf der Importspalten hellblau statt grün** (Standard-Akzentblau, aufgehellt; Schrift und Hinweis „Import“ in Akzentblau). Das Datenlink-Feld selbst bleibt dunkelgrün.

## 1.0.43 – 2026-11-23
- **Tag-Tabelle (Review-Tabelle), Leiste „Tags“ – Importliste:**
  - **Importspalten** (Schalter ⇄): Spalten der verlinkten Importliste ein- oder ausblenden, gemerkt. Beide Ansichten haben ein **eigenes gemerktes Layout** (`auto|tags` ohne, `auto|tags_link` mit Importspalten) – Ausblenden, Link aufheben oder neu Einlesen ändert das Layout der Review-Spalten nicht.
  - **Importliste** (Menü ⇧): Link aufheben (Datenlink-Feld der Tag-Tabelle entfernen), Liste neu einlesen …, Importtabelle bearbeiten (Kachel-Editor) …, Importtabelle entfernen …, Datenlinks anzeigen.
  - „Abgleich“ hat jetzt ein eigenes Symbol (⇅); Importspalten/Abgleich sind ohne aktiven Datenlink 2 ausgegraut.
- **Dateiliste ein-/ausklappen** (Knopf rechts in der Leiste „Dateien“, ⏶/⏷): eingeklappt bleiben Blattfilter, Zeilenzahl und Leiste sichtbar, die Tag-Tabelle bekommt den Platz; Zustand gemerkt (`files_collapsed`).
- **Review-Tabelle, Rechtsklick auf Zellen** (zusätzlich zu Kopieren, Filtern, Spalten …):
  - **Einfügen (Strg+V):** ein Wert geht in alle markierten Zeilen, ein Block aus Excel wird ab der aktuellen Zelle eingefügt (Tab = Spalte, Zeilenumbruch = Zeile). Nur Review-Spalten werden beschrieben, Datum und User automatisch; auch ohne Bearbeiten-Modus.
  - **„Wert“ in markierte Zeilen übernehmen**, **Zellen leeren**.
  - **Zeile(n) aus Review nehmen** (Nutzerwunsch „Zeilen löschen“): der Tag wird im Review-Speicher der PDF vermerkt und fehlt dann in Tag-Tabelle, Viewer-Rahmen, Redline, Review-Excel, Export, Alle Tags, Tabellen-Vorschau und Review Importliste. **Aus dem Review genommene zeigen** blendet sie grau ein, **Zeile(n) wiederherstellen** holt sie zurück. Wirksam nach „Speichern“; die PDF bleibt unverändert. Kern: `ReviewStore.set_removed`, `is_removed`, `visible`, `review_store.visible_tags`; die Review-Datei hat dafür den Eintrag `removed`.
- **Autofill OK** bleibt blau hervorgehoben, solange die Autofill-Werte noch nicht gespeichert sind (wie „Bearbeiten“); nach Speichern, Verwerfen oder PDF-Wechsel wieder normal.
- Web-Version: Redline und Review-Excel lassen aus dem Review genommene Tags ebenfalls weg (gemeinsamer Kern); die Tag-Liste im Browser zeigt sie noch.

## 1.0.42 – 2026-11-23
- **Export Excel/CSV ohne X/Y:** Das Blatt „Tags“ (Export Excel), die Tag-CSV und der CSV-Export der Web-Version enthalten keine X/Y-Koordinaten mehr – wie Review-Excel und Tabellen-Vorschau (`core.export.TAG_HEADERS`).
- **Launcher, Karte „Folders“:** „Open data“ öffnet jetzt den Datenordner der App (`%P3D_PDFREADER_HOME%`, sonst `<Tool>\data`) statt `<Tool>\config`, den die App nicht nutzt; „Open logs“ entsprechend `<Datenordner>\logs`. Der INSTALL-Text der portablen Kopie beschreibt den Datenordner richtig (Hinweise auf Lizenz/„security.sqlite“ aus der XCHANGE-Vorlage entfernt).
- **Handbuch auf Stand 1.0.42:** Menüband mit den Knöpfen Einstellungen, Tabellenprofil und Review Importliste (Symbole neu erzeugt), neuer Abschnitt „Andere PDF wählen“ (Rückfrage zu ungespeicherten Reviews, Filter-Reset, Start ohne Filter), was Tabellen sich merken, Kachel-Editor-Tabelle mit Standardfunktionen, Datenlink: Zeichnung mit „.pdf“, Fehlersuche bei 0 Treffern, Abgleich-Richtung und „n.a.“, Review Importliste, Tabellen-Vorschau, Review-Excel- und Export-Spalten, Erkennung von Zeichnungsnummer und Plankopf-Namen, Datenordner.

## 1.0.41 – 2026-11-23
- **Dokumentation für die Übergabe an einen neuen Entwickler** (kein Programmcode geändert):
  - `HANDOFF.md` neu geschrieben: Stand 1.0.40, Verzeichnisse inkl. Datenlink, Kachel-Editor und Projekteinstellungen, wichtige Abläufe im Code (Scan, PDF-Wechsel, Tag-Tabelle, Review-Einträge, Datenlink, Tabellenstandard), Stolperfallen aus der Praxis, offene Punkte.
  - `README.md` nachgezogen: Datenlink mit Kachel-Editor, Abgleich und Review Importliste, Review-Einträge in der Tag-Tabelle, Tabellen-Vorschau, Projekt mit allen Einstellungen, Menüband und Leisten, Filterverhalten, Erkennung von Zeichnungsnummer und Plankopf-Namen, Pfade, Aufbau, Tests (PowerShell). Veraltete Angabe korrigiert: Review-Excel hat seit 1.0.24 keine X/Y-Spalten.

## 1.0.40 – 2026-11-23
- **Fehler behoben: Datenlink fand Tags nicht, obwohl sie in der Importliste stehen** (Beispiel PIT-107 in SGOPS-P-HS1-PID-00-UTLY-002, Importzeile 4). Ursache: Das Datenlink-Feld der Dateiliste war „PDF“ (Dateiname mit „.pdf“), die Importliste hat „P&ID No.“ ohne Endung. Dadurch fand keine Zeichnung ihre Zeilen, und weil mit Datenlink 1 nur Tags derselben Zeichnung zählen, blieb jeder Tag ohne Treffer. Der Zeichnungsabgleich ignoriert jetzt die Endung „.pdf“ und einen Kopie-Zusatz wie „ (2)“ (`core.data_link.file_variants`). Testdaten: vorher 0 von 663 PDFs mit Zeichnungstreffer, jetzt 108 (alle Zeichnungen der Importliste).
- **Tabellen-Vorschau neu** (Menüband „2 Ansicht“ › Tabellen-Vorschau): als eigenes Blatt wie „Review Importliste“ statt Dialog. Zeigt die Tags aller PDFs mit den Spalten der Tag-Tabelle in der Reihenfolge und Sichtbarkeit, die du dort eingestellt hast (Review-, Projekt-, PDF-Scan- und Datenlink-Spalten, Abgleich wie gewählt), davor PDF und Zeichnungsnr. X/Y entfallen. Ungespeicherte Review-Einträge der gewählten PDF sind enthalten. Standard-Tabelle mit Filtern und Excel über das Symbol in der Tabellenecke.
- **Kachel-Editor: Datentabelle mit den Standard-Tabellenfunktionen** wie Dateiliste und Tag-Tabelle: Filterfeld je Spalte (Tippen = Textfilter, Doppelklick = Wertauswahl), Blattfilter mit Zeilenzahl, Rechtsklick-Menü (Kopieren, nach Wert filtern, Filter zurücksetzen, Spalten …, Nach Excel …), Excel-Symbol in der Ecke, Zoom, Sortieren per Klick auf den Kopf. Rechtsklick auf den Spaltenkopf setzt weiter Datenlink 1/2. Reihenfolge und Ausblenden der Spalten bestimmen weiter die Kacheln; Zellen bleiben bearbeitbar.

## 1.0.39 – 2026-11-23
- **Programmstart ohne Filter:** Dateiliste und Tag-Tabelle starten ohne aktive Filter. Bisher kamen gemerkte Spaltenfilter (z. B. Wertauswahl in „Checked“) aus der letzten Sitzung zurück und wurden nach jedem Einlesen und PDF-Wechsel erneut angewendet. Die automatisch gemerkte Ansicht dieser beiden Tabellen speichert jetzt keine Filter mehr; Spaltenreihenfolge, Breiten, Ausblendung, Sortierung und Zoom bleiben gemerkt (`gui/table_views.py`, `LayoutStore`). Auch ein benanntes Layout setzt beim Start keine Filter.

## 1.0.38 – 2026-11-23
- **Fehler behoben: Dialog „Review-Einträge“ (ungespeicherte Änderungen)** – bei englischer Oberfläche wirkte „Discard“ wie „Cancel“; das Fenster ließ sich mit ungespeicherten Review-Einträgen nicht mehr schließen (die Rückfrage brach jedes Mal ab). Ursache: Beim Übersetzen des Dialogs wurde der gemerkte Button in Python ungültig, der Vergleich `clickedButton() is …` schlug fehl. Jetzt wertet `gui/msgbox.py` den geklickten Button über das Qt-Objekt aus.
  - Gleiche Korrektur für „Projektdefinitionen: Änderungen speichern?“, „Welche Tags ausgeben?“ (Filter aktiv) und „Projektmodus: Projekt wählen“.
- **Fehler behoben: Zeichnungsnr. erkannt, aber leer** (z. B. SGOPS-P-DS1-PID-00-CONG-007): Im Schriftfeld mit Kunden- und Exyte-Nummer beginnt die Nummer links von der bisher durchsuchten Spalte (ab 85 % der Breite). Sie blieb dann als „Zeichnungsverweis“ in der Tag-Liste. Neu: Ausweichsuche im unteren Zehntel ab 60 % der Breite, nur in deutlich größerer Schrift als der übliche Text. Als Schriftgröße zählt jetzt die kürzere Seite des Wortrahmens, damit senkrecht geschriebene Verweise nicht mehr als Zeichnungsnummer gelten (bisher z. B. UAIR-003 → „UAIR-008“). Testordner: 647 von 663 PDFs mit richtiger Nummer, keine falsche (vorher 531 richtige, 3 falsche); bei den übrigen 16 steht kein lesbarer Text im Schriftfeld.
- **Plankopf: Name in der zweiten Zeile** – steht rechts neben „CHECKED:“, „DRAWN:“, „DESIGNED:“ oder „DATE:“ gar nichts (Platz zu knapp), übernimmt der Scan den Text direkt darunter in derselben Spalte (z. B. „CHECKED:“ / „I.MURALT“). „DESIGNED: -“ bleibt leer.
- **Abgleich Tag-Tabelle ↔ Importliste** (Werkzeugleiste der Tag-Tabelle › Abgleich; wirkt mit Datenlink 2, mit Datenlink 1 je Zeichnung):
  - **PDF-Tags → Importliste** (Standard, bisheriges Verhalten): alle Tags der PDF mit den passenden Listenwerten,
  - **Importliste → PDF-Tags**: alle Zeilen der Importliste zu dieser Zeichnung; getroffene mit ihrem PDF-Tag,
  - **Tags beider Listen**: alle PDF-Tags und dahinter die Importzeilen ohne PDF-Tag.
  Fehlende Werte stehen als **„n.a.“** da (auch in der Dateiliste ohne Treffer). Zeilen ohne PDF-Tag lassen sich nicht bearbeiten (kein Review-Eintrag). Die Wahl bleibt gespeichert (`config\state.json`, `data_link_join`). Kern: `DataLink.tag_join`, `values_or_na`.
- **PDF-Wechsel setzt die Filter der Tag-Tabelle zurück** (Blattfilter, Spaltenfilter, „Nur doppelte“, „Nur Abweichungen“), wie „Filter zurücksetzen“.

## 1.0.37 – 2026-11-22
- **Projekt mit allen Einstellungen** (Menüband Projekt › Projekt wählen): Die Projekt-Datenbank speichert jetzt auch die Einstellungen des Tools – Quell-/Exportordner, Tag-Muster, Importtabelle mit Kachel-Editor-Anpassung, Datenlink-Felder, Tabellenansichten, Rohrleitungen, PDF-Scan-Spalten, Review-Layer und Review-Optionen. Eine Projektdatei enthält damit alles.
  - **Neues Projekt …** fragt, ob die aktuellen Einstellungen übernommen werden.
  - **Projekt speichern (mit allen Einstellungen)** und **Projekt speichern unter …** (Kopie unter neuem Namen, danach wird mit der Kopie weitergearbeitet).
  - **Projekt öffnen / wählen** fragt bei gespeicherten Einstellungen, ob sie geladen werden; danach werden Importtabelle, Datenlinks, Umschalter und Tabellenansichten sofort übernommen, bei anderen Quellordnern wird das Einlesen angeboten. **Einstellungen des Projekts laden** stellt den gespeicherten Stand jederzeit wieder her.
  - Beim Programmstart wird das zuletzt gewählte Projekt wie bisher ohne Rückfrage geöffnet.
  - Kern: `core/project_settings.py` (Meta-Eintrag `tool_settings`, ohne Qt).

## 1.0.36 – 2026-11-22
- **Review-Tabelle „Review Importliste“** (Menüband „3 Prüfen“ › Review Importliste, oder Liste importieren › Review-Tabelle): gleicht alle PDF-Tags mit der Importtabelle ab (Datenlink 2, mit Datenlink 1 nur innerhalb derselben Zeichnung) und zeigt ein Prüfergebnis je Zeile:
  - **OK** – Tag im PDF und in der Importliste,
  - **Nicht in Liste** – Tag im PDF, keine passende Zeile der Importliste,
  - **Fehlt im PDF** – Zeile der Importliste zu einer gescannten Zeichnung, Tag nicht im PDF,
  - **Zeichnung nicht gescannt** – Zeile der Importliste, deren Zeichnung (Datenlink 1) kein PDF hat.
  Rechts die im Kachel-Editor exportierten Spalten der Importliste, Spalte „Importzeilen“ mit den Zeilennummern. Zählung je Ergebnis im Blattkopf, Excel über das Symbol in der Tabellenecke, Fortschrittsanzeige beim Erzeugen. Eine offene Review-Tabelle wird nach neuem Import/Datenlink erneuert. Kern: `core.data_link.review_rows`, `review_summary`.

## 1.0.35 – 2026-11-22
- **Dateiliste (Tabelle 1) zeigt die Importtabelle über Datenlink 1:** wie die Tag-Tabelle über Datenlink 2 jetzt „Datenlink-Treffer“ und alle im Kachel-Editor exportierten Spalten der angepassten Importliste (gleiche Reihenfolge, umbenannte Spalten mit neuem Namen; Namensgleichheit mit einer Tool-Spalte → „ (Liste)“; mehrere passende Importzeilen → verschiedene Werte mit „ | “). Kopf hellgrün mit „Import“.

## 1.0.34 – 2026-11-22
- **Importspalten im Tool erkennbar:** Spalten, die über den Datenlink aus der Importtabelle in die Dateiliste bzw. Tag-Tabelle kommen (Datenlink-Treffer und übergebene Listenspalten), haben einen hellgrünen Kopf mit dunkelgrüner Schrift und rechts den Hinweis „Import“. Das Datenlink-Feld selbst bleibt dunkelgrün. Farbe aus dem Datenlink-Grün (`appearance`) abgeleitet, keine eigene Farbe (`gui\data_link_ui.py`, `LinkHeaderPainter`).
- **Tabellenprofil als Datei** (Menüband „2 Ansicht“ › Tabellenprofil): Ansicht *aller* Tabellen des Tools (Spaltenreihenfolge, Breiten, ausgeblendete Spalten, Sortierung, Zoom, Filter) in einer JSON-Datei speichern und wieder laden. Offene Tabellen übernehmen das Profil sofort, die übrigen beim nächsten Öffnen. Benannte Ansichten je Tabelle bleiben unberührt. Neu: `gui/table_profiles.py`.
- **Fortschrittsanzeige beim Verknüpfen:** Nach dem Import aus dem Kachel-Editor bzw. nach dem Setzen eines Datenlink-Felds erscheint „Tabelle mit Importliste wird erzeugt“ (Prüfen → Dateiliste → Tag-Tabelle).
- **Fehlermeldung ohne gemeinsamen Datenlink-Wert:** Wenn Tabelle 1 (Dateien) bzw. Tabelle 2 (Tags, Feld „Tag“ oder „Typ“) keinen einzigen Wert mit der Datenlink-Spalte der Importtabelle gemeinsam hat, meldet das Tool das mit je einem Beispielwert aus Tool und Importtabelle (`DataLink.match_count`, `DataLink.samples`).

## 1.0.33 – 2026-11-22
- **Kachel-Editor komplett deutsch:** Kacheln, Bereichs-Überschriften, Kachelmenü, Seitenleiste (Aktive Kachel, Schritte), alle Dialoge (Teilen, Ersetzen, Typ ändern, Wenn-dann, Liste prüfen, Aus Liste, Gruppieren, Index-, Ja/Nein-Spalte, Leere füllen, Spalten hinzufügen), Typnamen (Ganzzahl, Dezimalzahl, Datum …), Meldungen und Verlaufstexte.
- Neu: `tools	ranslate_column_editor.py` – übersetzt die Kopie `column_editor` per Wörterbuch (nur Anzeigetexte; interne Schlüssel bleiben) und baut `qml_resources.py` neu. Wiederholbar; nach einer neuen Kopie aus Tag Compliance erneut ausführen, das Werkzeug meldet nicht mehr gefundene Texte. `QUELLE.md` beschreibt den Ablauf.
- Neue Prüfspalten schreiben „NICHT IN LISTE“ (bisher „NOT IN LIST“); gespeicherte Anpassungen behalten ihren Text.
- Handbuch-Hinweis auf englische Texte entfernt; Hilfebilder neu erzeugt.

## 1.0.32 – 2026-11-22
- **Kachel-Editor aus P3D Tag Compliance übernommen – als Vollfenster** (Datenlink › Excel-Liste importieren / Importtabelle bearbeiten). Die importierte Excel-Liste wird hier zu einer für den P3D PDF Reader kompatiblen Importliste angepasst. Die drei Bereiche wie in Tag Compliance:
  1. **Kachel-Editor** mit Menüband Start / Umwandeln / Spalte hinzufügen (Rückgängig, Export ja/nein, Gruppen, Ersetzen, Teilen, Extrahieren, Füllen, Wenn-dann-, Ja/Nein-, Index-Spalte, Spalten aus einer anderen Liste …) und den Kachel-Bereichen „Nicht exportiert“, „Ausgeblendet“, „Umbenannt“.
  2. **Seitenleiste** rechts als Dock über die volle Höhe: aktive Kachel, Gruppe, Verlauf; einklappbar, lösbar (Zustand in `config\state.json`, `tile_deck`).
  3. **Datentabelle** unten in Kachel-Reihenfolge; Rechtsklick auf den Kopf = Datenlink 1/2 (dunkelgrün), Klick wählt die Kachel, Zellen der Originalspalten bearbeitbar.
- **Ladebildschirm** wie in Tag Compliance („Kachel-Editor wird geladen …“, Zahnrad, Schritt, Prozent) beim Öffnen und bei „Andere Excel-Liste …“; Farben aus `design`/`appearance`.
- **Anpassung bleibt erhalten:** `config\data_link.json` speichert jetzt Originalliste (`raw_headers`/`raw_rows`), Anpassung (`tile_config`) und Ergebnis; beim erneuten Öffnen werden alle Schritte wieder angewendet. Ältere Dateien werden weiter gelesen (ausgeblendete Spalten = „Nicht exportiert“).
- Neu: **Anpassung speichern / laden …** (JSON, für die nächste Version der Liste), **Als Excel speichern …** (angepasste Liste, nur exportierte Spalten – wieder mit „Liste importieren“ lesbar; `core.data_link.write_excel`).
- Eigenständiges Modul: `src\p3d_pdfreader\column_editor\` = unveränderte Kopie aus Tag Compliance 0.9.416 (Modul 0.1.0, siehe `QUELLE.md`, nicht ändern); PDF-Reader-Teil in `gui	ile_editor\` (Fenster, Ladebildschirm, Seitenleiste, Datenquelle, deutsches Menüband). Der bisherige Import-Dialog entfällt.
- Bekannt: Texte in den QML-Kacheln und der Seitenleiste sind englisch (Kopie unverändert); das Menüband ist deutsch.
- EXE-Build: QtQuick/QtQml werden nicht mehr ausgeschlossen (für den Kachel-Editor nötig), QtQuickWidgets/QtQuickControls2 und die QML-Ressourcen als Hidden Imports.
- Handbuch (Kapitel Datenlink), Hilfebild-Werkzeug `tools\make_help_workflow.py` (Schritt 3 zeigt das Vollfenster; wegen der QML-Schrift mit `QT_QPA_PLATFORM=windows` ausführen) und Tests angepasst; Hilfebilder neu erzeugt.

## 1.0.31 – 2026-11-22
- **Handbuch: neues Kapitel „Workflow Schritt für Schritt“** – der ganze Ablauf mit echten Bildern der Oberfläche: Überblick, 1 Projekt einrichten, 2 PDFs einlesen, 3 Excel-Liste importieren (Datenlink), 4 Datenlink-Feld setzen, 5 Ansehen und prüfen, 6 Review/Redline, 7 Exportieren. Jedes Bedienelement trägt im Bild eine Nummer (1, 2, 3 …) mit Erklärung darunter; Klick auf Nummer oder Erklärung rahmt das Element ein, Klick ins Bild vergrößert. 12 Bilder, 78 Markierungen.
  - Erzeugt von `tools\make_help_workflow.py` aus der laufenden App mit Beispiel-PDFs (Lage der Nummern aus den Widgets berechnet; nach GUI-Änderungen neu ausführen). Ausgabe: `assets\help\img\wf_*.png` und `assets\help\workflow.js`.
  - Schnellstart verweist auf das neue Kapitel; Farben nur aus den vorhandenen Handbuch-Variablen.
- **Fehler behoben:** Bei einigen Knöpfen stand der Erklärungstext auf dem Knopf statt im Tooltip – `action_button` des Kits nimmt als dritten Parameter ein Symbol. Betroffen: Kachel-Editor (Projektdefinitionen und Datenlink: „+ Spalte“, „Alle einblenden“, „Kachel-Editor“), Datenlink-Dialog („Andere Excel-Liste …“, „Übernehmen und verlinken“). Neu: `controls.tip_button`.
- Datenlink-Kennzeichnung „» Datenlink 1/2“ statt eines Zeichens, das in der Standardschrift fehlte.
- `.claude\launch.json`: Vorschau „help-static“ (Handbuch über http://localhost:8791).

## 1.0.30 – 2026-11-22
- **Neu: Datenlink – Excel-Liste importieren** (Menüband „1 Einlesen“ › **Liste importieren**): z. B. die Instrumenten-Gesamtliste aus P3D InstrumentationList (Blatt „Gesamtliste“ wird vorgeschlagen). Die Excel-Datei wird nur gelesen.
  - **Vorschau mit Kachel-Editor** (`gui\data_link_ui.py`, nutzt `ColumnTiles`): Spalten verschieben, ein-/ausblenden (= übergeben oder nicht), umbenennen, einfügen, löschen, sortieren; Zellen bearbeiten. Schnelles Tabellenmodell – auch die Gesamtliste mit ~1450 Zeilen × 346 Spalten öffnet in unter einer Sekunde.
  - **Datenlink 1** (zu Tabelle 1 – Dateien) und **Datenlink 2** (zu Tabelle 2 – Tags) per Rechtsklick auf Spaltenkopf/Kachel oder Auswahlfeld; Vorschlag „P&ID No.“/„DWG Number“ und „Tag“. „Übernehmen und verlinken“ speichert nach `config\data_link.json`.
  - **Datenlink-Feld je Tool-Tabelle** per Rechtsklick auf den Spaltenkopf („… als Datenlink-Feld setzen“ / „entfernen“); der Kopf wird **dunkelgrün** (`appearance.ACCENT_CHOICES[1]`, passend zum dunkelblauen Kopf). Gemerkt in `config\state.json` (`data_link_fields`).
  - Sobald beide Seiten gesetzt sind: Dateien bekommt „Datenlink-Treffer“, die Tag-Tabelle „Datenlink-Treffer“ plus alle übergebenen Listenspalten (auch im Tabellen-Excel).
  - Abgleich (`core\data_link.py`, ohne Qt): ohne Groß-/Kleinschreibung; ohne exakten Treffer zählt die Endung ab einem Bindestrich („301-30-149-TI-300“ ↔ „TI-300“); mit beiden Datenlinks nur Listenzeilen derselben Zeichnung.
- Handbuch: neues Kapitel „Datenlink (Excel-Liste)“, Menüband-Eintrag und Rechtsklick-Übersicht ergänzt; Hilfebilder neu erzeugt.
- Tests: `tests\test_data_link.py` (Einlesen, Abgleich, Speichern, Import-Dialog, Datenlink-Felder im Hauptfenster).

## 1.0.29 – 2026-11-22
- **Menüband, Standardansicht:** ohne gemerkten Zustand ist nur die Gruppe **Projekt** aufgeklappt, alle anderen sind eingeklappt.
- **Beim Start** stehen die eingeklappten Überschriften **in einer Reihe** nebeneinander; nach dem ersten Ein- oder Aufklappen wird wieder gestapelt (4 je Spalte).

## 1.0.28 – 2026-11-22
- **Menüband-Stapel:** jetzt **4** eingeklappte Gruppen-Überschriften je Spalte (vorher 3), danach neue Spalte. Text der gestapelten Überschriften **linksbündig**; Höhe so bemessen, dass das Menüband nicht höher wird.

## 1.0.27 – 2026-11-22
- **Menüband-Gruppen einklappbar:** Klick auf die dunkelblaue Überschrift einer Gruppe klappt sie ein. Ihre Überschrift steht dann rechts hinter den sichtbaren Gruppen im Stapel – 3 untereinander, danach beginnt eine neue Spalte. Klick auf die gestapelte Überschrift klappt die Gruppe an ihrer ursprünglichen Stelle wieder auf (neu: `gui\ribbon_fold.py`, `ribbon.py` unverändert).
- Der Zustand wird in `config\state.json` (`ribbon_collapsed`) gemerkt und beim nächsten Start wiederhergestellt.
- Handbuch (Kapitel Menüband) ergänzt; Tests für Stapel, Aufklappen und Wiederherstellen.

## 1.0.26 – 2026-11-22
- **Viewer auf dem 2. Monitor:** die Tag-Tabelle nutzt jetzt die ganze Breite (kein leerer Platzhalter mehr rechts). Hinweis und Knopf **„Viewer zurückholen“** stehen oberhalb der Tag-Tabelle rechts in der Kopfzeile.
- **Viewer zurückholen** teilt den Bereich wieder im Standardverhältnis (Tag-Tabelle : Viewer = 5 : 8).
- Test: Zwei-Monitor-Umschalter und neue Knöpfe der Tag-Leiste.

## 1.0.25 – 2026-11-22
- **Fortschrittsfenster beim Laden** (Fenster wie in P3D XCHANGE, `gui\progress.py`): nach dem Scan „Tabellen werden geladen“ (Dateiliste/Alle Tags, Tag-Tabelle, PDF in drei Schritten); bei Wahl einer anderen PDF „PDF wird geladen“ (Tag-Tabelle lesen, PDF öffnen und anzeigen).
- **Tabellenanpassungen werden als Standard gemerkt:** neben Breite, Reihenfolge, Sortierung, Filter und Zoom jetzt auch Ein-/Ausblenden über den Spalten-Dialog (Rechtsklick › Spalten …) – gespeichert in `config\table_views.json` und beim nächsten Start bzw. jeder neuen PDF wieder angewendet.

## 1.0.24 – 2026-11-22
- **Tag-Tabelle, neue Knöpfe vor „Bearbeiten“:**
  - **Aus PDF-Scan übernehmen** (Umschalter, gemerkt in `config\state.json`): Ersteller, Checked, Rev, Rev-Datum und Rev-Text aus dem Schriftfeld der PDF als Spalten hinten an die Tag-Tabelle (auch im Tabellen-Excel).
  - **Autofill OK:** bei allen Tags mit Review „OK“ oder leerem Review und Projekt-Prüfung „OK“: Review = OK, User und Datum (heute, ohne Uhrzeit); leeres WPO bekommt den Checked-Wert aus dem Schriftfeld. Danach Speichern (`ReviewStore.autofill_ok`, ohne Qt).
- **Review-Excel:** Spalten X und Y entfernt; Spaltenbreite (autofit) rechnet fetten Kopf und Filterknopf mit ein, damit Überschriften nicht abgeschnitten werden.
- Tag-Tabelle: Änderungen nach „Nur doppelte“/Filterwechsel aktivieren „Speichern“ wieder zuverlässig.

## 1.0.23 – 2026-11-22
- **EXE-Build repariert:** `build_exe.bat` übernahm die Variable `PY` aus `START_LAUNCHER.bat` und baute deshalb mit dem zentralen Python statt in `.venv_build`; PyInstaller brach wegen PyQt5 neben PySide6 ab. Ein anderes Build-Python wird jetzt nur noch über `BUILD_PY` erzwungen.
- Zusätzlich werden PyQt5, PyQt6 und PySide2 beim Build immer ausgeschlossen.

## 1.0.22 – 2026-11-22
- **Menüband, Gruppe Projekt:** „Projektmodus“ und „Rohrleitungen“ stehen jetzt direkt hinter „Projekt wählen“ (1. Projektmodus, 2. Rohrleitungen). „Rohrleitungen“ ist ein Umschalter wie der Projektmodus: „Rohrleitungen: an/aus“, Symbol grün solange an; das Untermenü „Rohrleitungsnummern mit einlesen“ entfällt. Gemerkt wie bisher, Umschalten liest geladene PDFs neu ein.
- Handbuch, README und Übersetzungen angepasst; Test auf den Umschalter umgestellt.

## 1.0.21 – 2026-11-22
- **Handbuch: neues Kapitel „Ablauf & Bausteine“** mit einem klickbaren Ablaufdiagramm (Eingaben → Kern mit den Schritten 1–5 und Review-Speicher → Oberflächen Desktop-App, Web-Server, Offline-Bericht → Ergebnisse). Klick auf einen Baustein erklärt ihn; die Handbuchsuche findet auch die Erklärungen. Farben nur aus den vorhandenen Handbuch-Variablen.

## 1.0.20 – 2026-11-22
- **Review-Layer im Redline-PDF:** Rahmen, Pos.-Nr. und Kommentare liegen auf einer eigenen PDF-Ebene `Review_TT.MM.JJJJ` (Erstellungsdatum), in Acrobat, PDF-XChange und Bluebeam unter „Ebenen“ ein- und ausblendbar. Die Ebenen des Plots bleiben erhalten.
  - Neu im Menüband, Gruppe Projekt: **Einstellungen › Layer für Review im PDF** (Häkchen, Standard an, gemerkt in `config\state.json`).
  - Gilt für Redline der gewählten PDF, Review Auswahl/Bulk, Web-Server und Offline-Bericht (`redline.review_layer_enabled()`, ohne Qt).
  - Übersichtskommentar nennt die Ebene.
- Tests: Review-Layer an/aus, Menüpunkt im Menüband.

## 1.0.19 – 2026-11-22
- **Redline-PDF mit den Farben und Rahmen des Viewers:** korrekte Tags grün, fehlerhafte rot (Review „Korrektur erforderlich“, im Projektmodus Abweichung ohne angenommenen Review), doppelte Tags zusätzlich gelb hinterlegt (Multiplizieren, Plotlinien bleiben sichtbar). Rahmenabstand 3 pt, Linienbreite 1,5 wie im Viewer; Pos.-Nr. in Rahmenfarbe.
  - Farben aus `main_gui_kit.theme` (ok/err) und `DEFAULT_DIRTY`; Regel „fehlerhaft“ zentral in `review_store.is_faulty` (Viewer und Redline gleich).
  - Desktop: Redline der gewählten PDF nutzt auch noch nicht gespeicherte Review-Einträge; Bulk und Web nutzen den gespeicherten Stand.
  - Kommentar zeigt „Status: fehlerhaft“, Übersichtskommentar zählt fehlerhafte Tags. Bisher: rot/orange.
- Test: Redline-Farben wie im Viewer.

## 1.0.18 – 2026-11-21
- Neu: `HANDOFF.md` als Einstieg für neue Entwickler (Struktur, Start, Tests, Regeln, offene Punkte).

## 1.0.17 – 2026-11-21
- Launcher: Karten „Build“ und „Folders“ sind wie „Quality gate“ einklappbar und starten eingeklappt.

## 1.0.16 – 2026-11-21
- **Variante 1 „nur HTML“ als Offline-HTML-Bericht** (`web\report.py`): eine einzelne HTML-Datei ohne Server und ohne Internet.
  - Inhalt: Oberfläche der Web-Version, Scan-Daten und ein JPEG je Seite (3000 px). Tabellen, Filter, Fundstellen-Navigation und Viewer funktionieren darin.
  - Eingebettet zum Herunterladen: **Redline-PDF und Review-Excel je PDF**, Export Excel, Review-Excel gesamt. Alle werden mit `core` erzeugt und enthalten alle Tags.
  - Erstellen: App (Gruppe „Web“ › Offline-Bericht …), Web-Version (Gruppe „4 Export“), Launcher (Karte „Variant 1 · Offline HTML report“, ganzer Ordner) oder `python -m p3d_pdfreader --report --source <Ordner>`.
- **Audit-Spalten in Web-Version und Bericht:** Review, Änderung, Neuer Wert, Bemerkung, WPO sowie automatisch Datum und User.
  - Bearbeiten per Doppelklick, Auswahllisten aus `review_store`, Speichern mit „Review speichern“ oder Strg+S. „Korrektur erforderlich“ erscheint rot in Tabelle und Viewer.
  - Web: Gespeichert wird auf dem Server im selben Format wie die Desktop-App (neuer Stand in `data\reviews`, nur geänderte Felder, Einträge anderer Nutzer bleiben). Als User gilt der im Browser angegebene Name. Beim Wechsel der PDF wird automatisch gespeichert.
  - Bericht: Die Einträge bleiben im Browser. „Review speichern“ lädt eine CSV mit allen Tags herunter. Schon gespeicherte Reviews stehen beim Erstellen im Bericht.
- Tests: Audit speichern (Feldprüfung, unbekannte Tags, User, Review-Excel), Bericht vollständig inline, Kommandozeile. Der Web-Test-Server nutzt einen eigenen Datenordner.
- Hinweis SharePoint: HTML-Dateien öffnet SharePoint Online nicht als Webseite. Den Bericht herunterladen oder synchronisieren und lokal öffnen.

## 1.0.15 – 2026-11-21
- **Web-Version in der App:** neue Menüband-Gruppe **„Web“** (vor „Hilfe“) mit den Knöpfen „Web-Server“ (an/aus; an = grünes Symbol, Meldung mit den Adressen für die Kollegen) und „Im Browser öffnen“. Der Server läuft als eigener Prozess (`python -m p3d_pdfreader --web`, aus der EXE `<EXE> --web`), weil PyMuPDF nicht threadsicher ist. Ein schon laufender Server auf Port 8765 (Launcher, `start_web_server.bat`) wird genutzt statt ein zweiter gestartet. Beim Schließen der App wird nur ein selbst gestarteter Server beendet. Neues Modul `gui\web_control.py`.
- **Launcher:**
  - **Quality gate** einklappbar, beim Start eingeklappt (Pfeil im Kartentitel).
  - Neue Karte **„Variant 3 · Remote GUI“** (eingeklappt): Server-PC eintragen, Remotedesktop verbinden (`mstsc /v:`) oder `.rdp`-Datei für Kollegen speichern. Der Server-PC wird gemerkt.
  - Die Web-Karte heißt jetzt „Variant 2 · Web server“.
- Tests: Start/Stopp des Web-Servers über die App (`test_web.py`), Gruppenreihenfolge mit „Web“ (`test_ribbon_menus.py`).
- Variante 1 („nur HTML“, ohne Server) ist nicht umgesetzt.

## 1.0.14 – 2026-11-21
- **Menüband neu geordnet:** Projekt (jetzt mit den Einstellungen Pfade und Tag-Muster) → 1 Einlesen → **2 Ansicht** → 3 Prüfen → 4 Review / Redline → 5 Export → Hilfe. Die eigene Gruppe „Einstellungen“ entfällt; „Ansicht“ steht vor „Prüfen“, die Gruppen sind neu nummeriert (Übersetzungen EN/FR ergänzt).
- **Projektmodus an = grünes Symbol** (Kit-Farbe `ok`); aus = Standardsymbol.
- Handbuch (Menüband-Nachbau, Schnellstart, Hilfebilder neu erzeugt) und README angepasst.
- Tests: Gruppenreihenfolge, Knöpfe der Gruppe Projekt, Symbolfarbe beim Umschalten.

## 1.0.13 – 2026-11-21
- **Projektdefinitionen wie in P3D Tag Compliance** (Vorlage: Fenster „Project definitions“, `pidtag_gui.py` + `linetag_defs_tiles.py`; neues Modul `gui\project_tiles.py`):
  - **Rechtsklick in eine Zelle:** Zeile hinzufügen, Zeile(n) duplizieren/löschen, Nach Code A–Z sortieren, Kopieren, Einfügen, Inhalt löschen, Nur Zeilen mit „Wert“ zeigen, Filter zurücksetzen, Kachel-Editor ein/aus, Ansicht nach Excel …, Rückgängig/Wiederholen.
  - **Rechtsklick auf Zeilennummern (wie Excel):** Zeile(n) oberhalb/unterhalb einfügen, duplizieren, kopieren, ausschneiden, aus der Zwischenablage oberhalb/unterhalb einfügen, löschen, Inhalt löschen.
  - **Rechtsklick auf Spaltenkopf:** umbenennen, links/rechts einfügen, duplizieren, kopieren, ausschneiden, einfügen, löschen, Inhalt löschen, Zeilen auf-/absteigend sortieren, ausblenden, alle einblenden. Spaltenänderungen nur bei Listen; feste Tabellen behalten ihre Spalten.
  - **Kachel-Editor** (Knopf über der Tabelle, Zustand gemerkt): Spalten als Kacheln – ziehen = verschieben, Haken = sichtbar, Doppelklick = umbenennen, Rechtsklick = Spaltenmenü, „+ Spalte“, „Alle einblenden“. Bei Listen schreibt „Speichern“ neue Spaltenfolge und -namen zusammen mit den Zeilen (eine Transaktion, `ProjectDB.save(..., columns=)`).
  - **Kacheln links** per Drag & Drop umsortieren und umbenennen (Doppelklick, F2, Rechtsklick); Reihenfolge und Namen liegen in der Projekt-Datenbank.
  - **Ansicht nach Excel …**: sichtbare Spalten in angezeigter Reihenfolge, nur gefilterte Zeilen (gilt jetzt allgemein für `visible_table`).
  - Tastatur: Strg+Z/Strg+Y, Strg+C/Strg+V (tabulatorgetrennt wie Excel), Entf leert die markierten Zellen. Spaltenköpfe lassen sich ziehen.
  - Nicht übernommen: der QML-Kachel-Editor von Tag Compliance mit berechneten Spalten und Profilen.
- Tests: Speichern mit neuen Listenspalten, Menüs, Undo/Redo, Kachel-Editor, Kachelreihenfolge, Ansicht-Export.

## 1.0.12 – 2026-11-21
- **Tests:** pytest legt seine Temp-Dateien jetzt im Projektordner `.pytest_tmp\` an (`pytest.ini`, `--basetemp`; in `.gitignore`). Vorher brachen alle Tests mit `tmp_path` mit „Zugriff verweigert“ ab, wenn der Standardordner `%TEMP%\pytest-of-<Benutzer>` gesperrt war.

## 1.0.11 – 2026-11-21
- **Menüband:** Jede Gruppe hat oben eine **dunkelblaue Überschrift** (Farbe des Tabellenkopfs, folgt der Akzentfarbe). `ribbon.py` (Kopie aus XCHANGE) bleibt unverändert; neues Modul `gui\ribbon_heads.py`.
- **Gruppe „Einstellungen“** (Pfade, Tag-Muster) steht jetzt direkt nach „1 Einlesen“, vor „2 Prüfen“.
- **Rechtsklick in Tabellen wie P3D XCHANGE** (`gui\table_menu.py`), in allen Tabellen (Dateien, Tags, Alle Tags):
  - **Zelle:** Kopieren (markierte Zellen, Tabulator-getrennt), Zeile kopieren, Zeile mit Überschriften kopieren, Nur „Wert“ in „Spalte“ zeigen, Filter der Spalte zurücksetzen, Alle Filter zurücksetzen, Spalten …, Nach Excel ….
  - **Excel-Symbol (Tabellenecke), Rechtsklick:** Dialog **„Spalten …“** wie XCHANGE (Nach oben/unten, Anzeigen Ja/Nein, „Standard“ = wie eingelesen).
  - Spaltenkopf-Menü (Kit) unverändert.
- **Handbuch als interaktive HTML-Datei** (`assets\help\handbuch.html`, öffnet über Hilfe › Handbuch im Browser): klickbarer Nachbau des Menübands mit den App-Symbolen und Erklärung je Knopf, Schnellstart, Rechtsklick-Demo, Suche mit Hervorhebung, Inhaltsverzeichnis. Die Symbole erzeugt `tools\make_help_images.py` direkt aus der App (neue PNG-Symbole in `assets\icons` kommen beim erneuten Ausführen automatisch mit). Ohne HTML-Datei öffnet weiterhin die README.
- Übersetzungen EN/FR für die neuen Menütexte (`tools\make_i18n_catalog.py`, Katalog neu erzeugt).
- Tests: `test_ribbon_menus.py` (Gruppenköpfe oben, Reihenfolge, Zellenmenü, Wertfilter, Spalten-Dialog).

## 1.0.10 – 2026-11-21
- **Projekt-Prüfung mit benannten Befunden** (Spalte „Projekt-Prüfung“; mehrere Befunde werden mit „ + “ verbunden, es wird immer alles gegengeprüft):
  - **Regelfehler Projektdefinition:** Trennzeichen-Regel verletzt (z. B. alle Volltags `203-17-111-TZIT-011`: „-“ statt „_“) oder Aufbau passt nicht zur Tag-Struktur.
  - **Code fehlt in Projektdefinition:** Code nicht in der Liste, z. B. `…LTCHW_CS01…` (Fluid code fehlt in der Media list), `151HPP01` (Function code HPP).
  - **Code unvollständig:** Platzhalter statt Code. Zählt bei: `?` irgendwo, `X` an Stelle von Ziffern (`AV_TL02_XXX_2"`, `VHXXX`), Code nur aus X oder mit `XX` (`SSXX`), einzelnes X für eine Ziffer eines bekannten Codes (`ST1X` → ST10). Ein X in einem Buchstaben-Code (HEX, XV, CHX) zählt nicht, ein solcher unbekannter Code „fehlt“.
  - **mehrfach vorhanden:** kommt zu jedem Befund dazu, wenn der Tag auf einer Seite mehrfach steht, z. B. „Code unvollständig + mehrfach vorhanden“.
  - Je Tag höchstens ein unbekannter Code (Platzhalter an allen Stellen), sonst gilt er als Regelfehler. Verhindert irreführende Hinweise, z. B. bei `203_17_152_PFC_…` (überzähliges „_“).
- **Platzhalter-Tags werden im Projektmodus mit eingelesen** (X/? statt Ziffern, für alle Tag-Typen und Rohrleitungen). Beim Ein- und Ausschalten des Projektmodus werden geladene PDFs neu eingelesen. Im Standardmodus bleibt alles wie bisher.
- „Nur Abweichungen“, rote Rahmen im Viewer, Kopfband und Exporte erfassen jeden Befund. Review-Excel, Blatt Info: „Projekt-Befunde (Fundstellen)“.
- Beispielordner (25 PDFs, SGOPS): 23 zusätzliche Platzhalter-Tags. Alle drei Befundarten kommen vor, teils kombiniert, z. B. `LTCWR_ST04_XXX_1"`: Fluid code fehlt + Line number Platzhalter).
- Tests: `test_project_defs.py` um Befund-Kombinationen und das Einlesen von Platzhaltern erweitert (jetzt 10 Tests).

## 1.0.9 – 2026-11-21
- **Projektmodus mit Projektdefinitionen (Modul aus P3D Tag Compliance):** neue Menüband-Gruppe „Projekt“ (vorne). „Projektmodus: an/aus“ schaltet das Modul ein und aus; **aus = Standardmodus wie bisher** (keine Prüfspalten, keine Projektregeln). Modus und Projekt werden gemerkt (`config\state.json`).
- **Projekt wählen:** aus Tag Compliance übernehmen (`pidtag_project.db` wählen, wird nur gelesen), Projekt öffnen, neues Projekt; Liste der Projekte in `<Datenordner>\projects\*.db`.
- **Projekt-Datenbank im Schema von Tag Compliance:** alle Definitionstabellen (General/Building/System/Fitting/Function/Pipeclass codes, Nummernkreise, Tag structures, Tag segments, Notes, Quelle), alle Listen (z. B. Media list, Pipeclass Project) und die Trennzeichen-Regel (`-` → `_`). Lizenz-, DCF- und Projektdatei-Tabellen werden nicht übernommen. Erneute Übernahme ersetzt die Definitionen; eigene Prüfregeln und PDF-Strukturen bleiben.
- **Verwaltungsdialog „Projektdefinitionen …“** (Aufbau wie in Tag Compliance): Tabellen/Listen mit Zeilenzahl, bearbeitbares Raster mit Filter, + Zeile / Zeile löschen / Speichern / Verwerfen (Rückfrage bei ungespeicherten Änderungen), Neue Liste, Liste aus Excel, Spalten, Liste löschen, Excel-Export/-Import (Blattnamen wie Tag Compliance), Übernahme aus Tag Compliance (optional vorher Excel-Sicherung), Projektname, Standard-Prüfregeln, „Tag testen“.
- **Prüfregeln** (Tabelle „PDF-Prüfregeln“): PDF-Tag-Typ → Tag-Struktur(en) aus Segmenten (Segment-Quellen wie im Segment Tag Designer: Codeliste, Liste|Spalte, const:, seq:n, free). Mitgeliefert: PDF_EQUIPMENT (Unit + Function code + Nr.), PDF_VALVE (Fitting type + Nr.), PDF_PIPE_LINE und PDF_HOSE, PDF_FULL_TAG (Building_System_Unit_Tag), PDF_INSTRUMENT. Zeichnungsverweise werden nicht geprüft.
- **Im Projektmodus:** Spalten „Projekt-Prüfung“ (OK/Fehler) und „Projekt-Hinweis“ (passende Struktur bzw. erstes nicht passendes Segment oder Trennzeichen-Regel) in „Tags der gewählten PDF“ und „Alle Tags“; Filter „Nur Abweichungen“ (Leiste und Menüband); Viewer: Abweichungen rot umrandet, außer der Review ist „OK“ oder „Nicht relevant“; Kopfband mit Projekt und Anzahl Abweichungen; Export Excel/CSV und Review-Excel mit den Prüfspalten (Info-Blatt mit Projekt und Abweichungen).
- Beispielordner (25 PDFs, SGOPS-Definitionen): u. a. alle Volltags `203-17-…` → Trennzeichen „-“ statt „_“, `151HPP01`/`215CHX01` → Function code nicht in der Liste, `…LTCHW_CS01…` → Fluid code nicht in der Media list.
- Neu: `core\project_defs.py` (ohne Qt), `gui\project_dialog.py`; Spalten der Tag-Tabelle: Prüfspalten nach „Seiten“. Web-Version unverändert (noch ohne Projektmodus).
- Tests: `tests\test_project_defs.py` (8 Tests: Anlage, Übernahme nur lesend, Prüfung und Hinweise, Tabellen/Listen, erneute Übernahme, Excel, Viewer-Status, GUI-Umschaltung mit Dialog); `test_gui.py` an die neuen Spaltenpositionen angepasst.

## 1.0.8 – 2026-11-21
- **Monochrom-Ansicht im PDF-Viewer:** Button „Monochrom“ in der Viewer-Leiste (Desktop und Web). Die Seite wird wie ein Schwarz-Weiß-Plot gezeigt: Weiß bleibt weiß, jede kräftige Farbe (auch Gelb, Cyan) wird schwarz, Pastelltöne grau, Kantenglättung bleibt. Zoom, Drehung und Markierungen bleiben beim Umschalten erhalten; die Wahl wird gemerkt (Desktop `config\state.json`, Web im Browser). Nur Ansicht – die PDF wird nicht verändert.
- Neues Kernmodul `core
ender.py` (ohne Qt, ohne numpy), genutzt von Desktop-Vorschau und Web-Server (`/render?...&mono=1`). Monochrom kostet beim Grundbild ca. 0,7 s zusätzlich je Seite.
- **Alle gefundenen Tags im Viewer umrandet:** grün = korrekt, rot = fehlerhaft (Review „Korrektur erforderlich“). Tags ohne Review oder mit anderem Review-Wert sind grün. Die Farben ändern sich sofort beim Bearbeiten der Review-Spalte. Farben aus dem Kit-Theme (`LIGHT.ok` / `LIGHT.err`). Doppelte Tags bleiben zusätzlich gelb hinterlegt, die Auswahl-Markierung liegt darüber.
- Web: alle gefundenen Tags grün umrandet (Review-Status gibt es im Web noch nicht, daher dort kein Rot).
- Tests: `tests	est_viewer_display.py` (Monochrom-Bild, Statuszuordnung, Viewer-Umschaltung und Rahmenfarben).

## 1.0.7 – 2026-11-20
- **Web-Version (Prototyp) für Browser-Zugriff im Firmennetz:** `python -m p3d_pdfreader.web` startet einen Web-Server, der nur die Python-Standardbibliothek braucht. Die Kollegen öffnen `http://<PC>:8765/` im Browser. Erkennung, Redline, Review-Excel und Export kommen unverändert aus `core\`. Die Ergebnisse sind identisch mit der Desktop-App: Für EQPM-001 werden Tags, Anzahl, Schriftfeld und Revision per Test verglichen.
- Oberfläche im Aufbau der Desktop-App: Menüband, Blätter „PID-Tags“ und „Alle Tags“, Tabellen mit Spaltenfiltern, Sortierung und Mehrfachauswahl. Die Farben stammen nur aus `design.py`, `appearance.py` und dem Kit-Theme.
- PDF-Viewer im Browser: Seite und scharfer Zoom-Ausschnitt werden auf dem Server gerendert (PyMuPDF), eine Internetverbindung oder CDN ist nicht nötig. Fundstellen-Navigation (Klick, F3 / Umschalt+F3), nummerierte Rahmen, doppelte Tags gelb, Drehen, Seitenwechsel, gedrehte Plots.
- Einlesen aus den Quellordnern des Server-PCs (`config\paths.json`, `--source`, auch UNC) oder per Upload/Drag & Drop. Die Rohrleitungsnummern lassen sich zuschalten.
- Redline-PDF und Review-Excel der gewählten PDF (es gilt der Tabellenfilter), Review Auswahl/Bulk als ZIP, Export Excel/CSV. Alles kommt als Download, die Original-PDFs werden nur gelesen.
- Jeder Browser hat eine eigene Sitzung. Der Browser kann keine Serverpfade angeben. PyMuPDF-Zugriffe sind serialisiert.
- **Launcher:** neue Karte „Web server“ (Port, im Netzwerk erreichbar, Start / Stop / Open in browser, Adressen im Log). Neue Datei `start_web_server.bat`; sie wird bei der portablen Kopie mitgenommen.
- Tests: `tests\test_web.py` mit 7 Tests: API, Sitzungstrennung, Pfadschutz, Upload-Prüfung, gedrehter Plot, Downloads, Abgleich mit `read_pdf`.
- Noch nicht im Web: Review-Spalten bearbeiten, gespeicherte Tabellenansichten, 2. Monitor, Einstellungen und Sprachwahl im Browser.

## 1.0.6 – 2026-11-20
- **Rohrleitungsnummern optional in der Tag-Liste:** Menüband „1 Einlesen“ → „Rohrleitungen“ → „Rohrleitungsnummern mit einlesen“. Die Wahl wird je Benutzer gemerkt (`config\state.json`); beim Umschalten werden die geladenen PDFs neu eingelesen. Standard: aus.
- Neuer Typ **„Rohrleitung“**, z. B. `TFHR_SS01_001_1"`, `PFC_ST10_015_1/2"`, `203_17_112PFC_ST10_013_1"`, `151_HOS_206_1"`. Erkannt werden **waagerechte und senkrechte** Beschriftungen (auch in gedrehten Plots). Zerfällt ein Label in mehrere Wörter, wird es wieder zusammengesetzt: `TFHR_SS01_004_1` + `1/2"` → `TFHR_SS01_004_1 1/2"`, `201_07_092PS_ST03` + `_205_1` → `201_07_092PS_ST03_205_1`.
- Platzhalter ohne Nummer (`AV_TL02_XXX_2"`) werden nicht übernommen. Muster `pipe_line` in `tag_patterns.json` anpassbar.
- Rohrleitungen laufen wie alle Tags durch Tabelle, Filter, Fundstellen-Navigation, Redline, Review-Excel und Export. Eine Leitung, die auf einer Seite mehrfach beschriftet ist, zählt wie bisher als doppelt (gelb).
- Beispielordner (201 PDFs): 5740 Rohrleitungs-Einträge, EQPM-001: 81.

## 1.0.5 – 2026-11-20
- **Sprachen Deutsch / English / Français:** Globus-Button „Sprache“ im Menüband (Gruppe Hilfe) mit Auswahlmenü. Der Wechsel wirkt sofort auf alle offenen Fenster: Menüband, Leisten, Tabellenköpfe, Filter-Tooltips, Zähler, Blattkopf, Seitenanzeige und Dialoge. Die Wahl wird je Benutzer gemerkt (`config\state.json`).
- Übersetzungsmodul aus P3D XCHANGE 0.5.0 übernommen (`i18n.py`, unverändert). Katalog `src\p3d_pdfreader\assets\i18n\catalog.json` mit 160 Einträgen, erzeugt mit `tools\make_i18n_catalog.py`; fehlende Texte bleiben deutsch.
- Nicht übersetzt: Tabellendaten (z. B. Typ „Armatur“, Review-Auswahlwerte), Meldungsfenster mit wechselndem Inhalt, Hinweis-Text in der PDF-Vorschau sowie die englischen Texte des GUI-Kits (Save/Load/Reset Layout).

## 1.0.4 – 2026-11-20
- **Launcher wie P3D InstrumentationList** (nur Namen und Pfade angepasst): zwei Python-Zeilen, **Development** (Tools_Central) und **Company PC** (Standard `C:\Program Files\Python314\python.exe`). Der Firmen-PC-Pfad wird in `Launcher\python_company.txt` gespeichert. Ist das Entwicklungs-Python auf dem PC nicht vorhanden, nehmen Launcher und Jobs den Firmen-PC-Pfad.
- **Portable Kopie („Copy project here …“)** schreibt den eingetragenen Firmen-PC-Pfad immer nach `Launcher\python_company.txt` im Ziel. Mitkopiert werden nur Programmdateien (src, main_gui_kit, Launcher, start_pdf_reader.bat, requirements.txt, README.md, VERSION) und INSTALL.txt; Daten, Reviews und Tests nicht.
- **`start_pdf_reader.bat` und `Launcher\START_LAUNCHER.bat`:** Reihenfolge `P3D_PDFREADER_PYTHON` → Tools_Central → `python_company.txt` → Python 3.14. Damit startet die Kopie auf dem Firmen-PC ohne Anpassung.
- Umgebungsprüfung im Launcher prüft jetzt auch PyMuPDF.

## 1.0.3 – 2026-11-20
- **Original-PDFs schreibgeschützt:** Das Tool liest PDFs nur. Eingelesene PDFs sind als Ausgabeziel gesperrt; der Speicherdialog weist das mit einer Meldung ab.
- **Ausgaben immer mit Zeitstempel** (Redline-PDF, Excel, CSV, Tabellen-Export, Review-Excel): Fehlt der Zeitstempel im gewählten Namen, wird er ergänzt. Vorhandene Dateien werden nie überschrieben (dann Zähler `_2`, `_3`). Zeitstempel jetzt sekundengenau (`JJJJ-MM-TT_hh-mm-ss`).
- **Review speichern legt jedes Mal einen neuen Stand an:** `data\reviews\<PDF>_<Hash>\<PDF>_Review_<Zeitstempel>.json`. Der Verlauf bleibt erhalten, geladen wird der neueste Stand. Ältere Einzeldateien werden weiter gelesen.
- Rückfrage bei ungespeicherten Review-Einträgen auf Deutsch (Speichern / Verwerfen / Abbrechen), mit dem Hinweis, dass die PDF nicht verändert wird. Qt-Standarddialoge (Ja/Nein, Dateidialog) jetzt auf Deutsch.

## 1.0.2 – 2026-11-20
- **Fehler behoben, mehrseitige PDFs:** Die Anzahl wurde über alle Seiten summiert. 28 der 201 Plots haben mehrere Seiten, oft dieselbe Zeichnung noch einmal mit Markup-Kommentaren (z. B. EQPM-003). Deshalb galten fast alle Tags als doppelt (EQPM-003: 162 von 171). Jetzt wird je Seite gezählt: Doppelt ist ein Tag nur, wenn er auf **einer** Seite mehrfach steht (EQPM-003: 18, z. B. Equipment, das zusätzlich in der Equipment-Tabelle am Blattfuß steht).
- Deckungsgleicher Text (im Plot doppelt übereinander gezeichnet) zählt nur einmal.
- Neue Spalte **Seiten** in der Tag-Tabelle und im Export, z. B. „1, 2 (2×)“.
- **PDF-Viewer mit Seitenumschaltung** (◀ Seite n / m ▶). Die Fundstellen-Navigation (Klick, F3) springt über alle Seiten, der Hinweis nennt die Seite. Gelbe Markierung je Seite.
- **Redline** kommentiert Fundstellen auf allen Seiten. **Review-Excel** mit Spalten „Seite“ und „Anzahl auf Seite“.
- **Absturz behoben** beim Einschalten von „Bearbeiten“ (Modell-Signal an den Filter, trat sporadisch auf).

## 1.0.1 – 2026-11-20
- Hauptfenster im Aufbau von P3D XCHANGE: Kopfband, Menüband (ribbon), Blätter als Reiter, Blattkopf mit Band, dunkelblauer Tabellenkopf, Fortschrittsdialog mit Abbrechen. ribbon, sheet, progress und icons sind aus XCHANGE 0.5.0 übernommen.
- Vorschau: Der sichtbare Ausschnitt wird bei jedem Zoom scharf aus dem Vektor-PDF neu gerendert. Ein gewählter Tag (Klick oder Pfeiltasten) wird automatisch markiert und gezoomt.
- Doppelte Tags (Anzahl > 1): Die Tabellenzeile ist gelb hinterlegt, in der PDF sind alle Fundstellen gelb hinterlegt.
- Export-Symbol in der Tabellenecke ist jetzt das Excel-Symbol. Der Dateiname wird vorbelegt mit PDF-Name bzw. Tabellenname plus Zeitstempel.
- **Gedrehte Plots (/Rotate 270, 29 von 201 Beispielen):** Wortpositionen werden in die sichtbare Lage umgerechnet. Damit passen Blasen-Paarung, Schriftfeld, Markierungen und Redline. Vorher fehlten dort zum Teil Schriftfeld und Instrumente.
- **Mehrfach-Tags:** Die erste Auswahl zeigt die ganze Seite mit nummerierten Fundstellen. Jeder weitere Klick auf denselben Tag (oder F3, Umschalt+F3) springt zur nächsten bzw. vorherigen, danach kommt wieder die Übersicht. Oben in der Vorschau steht ein Hinweis „Fundstelle n / m“.
- **Redline-PDF:** Kopie der PDF mit Kommentaren. Jede Fundstelle hat einen Rahmen mit Pos.-Nr. (rot, doppelte Tags orange), dazu ein Übersichtskommentar. Der Tabellenfilter gilt.
- **Review-Excel:** eine Zeile je Fundstelle mit Pos.-Nr. (wie im Redline), Review-Kommentar, Prüfstatus (Auswahlliste), Bemerkung, Geprüft von/am. Doppelte Tags sind gelb.
- **Review / Audit einzeln oder im Bulk:** markierte oder alle PDFs; Redline je PDF, Review-Excel je PDF und gesamt in einen Unterordner „Review_<Zeitstempel>“.
- **Menüband nach Arbeitsschritten** (1 Einlesen, 2 Prüfen, 3 Review/Redline, 4 Export, Ansicht, Einstellungen, Hilfe), jede Funktion mit Icon. Über Dateien, Tags und PDF-Viewer gibt es Leisten mit Tab-Buttons für die direkten Funktionen.
- **PDF-Viewer:** wahlweise in eigenem Fenster auf dem 2. Monitor (wird gemerkt), Ansicht drehen, Zoom-Buttons, „Öffnen“ im Standardprogramm.
- **Bearbeiten-Modus der Tag-Tabelle:** Spalten Review (Auswahlliste), Änderung (Auswahlliste, frei ergänzbar), Neuer Wert, Bemerkung, WPO. Bei jeder Änderung werden **Datum** und **User** automatisch in die letzten zwei Spalten eingetragen. Speichern je PDF (Strg+S) nach `data\reviews\`; beim PDF-Wechsel, neuen Scan oder Schließen wird bei offenen Änderungen nachgefragt.
- **Excel-Ausgaben als Excel-Datentabelle** (Formatvorlage, Filterknöpfe, gebänderte Zeilen) mit automatischer Spaltenbreite: Tabellen-Export, Export Excel und Review-Excel. Review-Excel und Export enthalten die gespeicherten Review-Spalten.
- **Redline / Review-Excel bei aktivem Tabellenfilter:** Das Tool fragt nach, ob nur die gefilterten oder alle Tags ausgegeben werden sollen (Standard: alle). Bisher wurde stillschweigend nur der Filter verwendet, z. B. „Nur doppelte“, und einfache Tags fehlten im Redline. Die Review-Excel speichert offene Review-Einträge vorher.
- **Subtabs:** Rechtsklick auf die Subtab-Leiste → „Subtabs aus (zurück zur Gesamttabelle)“.
- **Senkrechte Tags** (z. B. VH203, SGL010) werden erkannt und im Redline richtig umrahmt (Test ergänzt).
- **Instrumente:** Kürzel brauchen mindestens 2 Buchstaben. Das entfernt 21 Fehlgriffe aus Revisionsdreiecken und Stutzen (z. B. „B-011“). Ein alter Standardwert in `tag_patterns.json` wird automatisch ersetzt, eigene Ausschlüsse ergänzen die Standardliste.
- Launcher 1:1 aus XCHANGE übernommen (Start, Prüfen, Build, Ordner, Portable-Kopie, Hotspot), dazu build_exe.bat, run_p3d_pdfreader.py, `--version` und test_architecture.

## 0.1.0 – 2026-11-20
- Erste Fassung: Scan von Plant-3D-PDF-Plots (PyMuPDF). Erkennt Instrumente, Equipment, Armaturen, Volltags und Zeichnungsverweise.
- Schriftfeld: Drawn, Checked, Datum, Zeichnungsnr. und letzte Revision, dazu der Plot-Benutzer.
- GUI (PySide6, main_gui_kit): Dateien, Tags je PDF, alle Tags, Seitenvorschau mit Markierung der Fundstelle, Tabellen-Vorschau.
- Tabellen: Filter, Sortierung, Zoom, gemerkte und benannte Ansichten, Export-Symbol in der Tabellenecke.
- Pfadverwaltung (Quellordner, Exportordner, Speicherorte) und Launcher.
- Export als Excel (Blätter Dateien und Tags) und CSV.
