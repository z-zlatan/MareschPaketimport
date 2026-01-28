# Paketimport Maresch

Tool zur Verarbeitung von PDF-Lieferscheinen des Lieferanten Maresch. Extrahiert Paketdaten aus PDFs und erstellt Import-TXT-Dateien.

## Funktionen

- Verarbeitet alle `*_kons.pdf` Dateien im Ordner
- Fragt pro Lieferschein den "Gelattet"-Status ab (0 oder 1)
- Erstellt TXT-Import-Dateien im definierten Format
- Archiviert verarbeitete PDFs automatisch

## Installation

### Option 1: Standalone EXE (empfohlen)

1. Python und Abhängigkeiten installieren:
   ```bash
   pip install -r requirements.txt
   ```

2. EXE erstellen:
   ```bash
   pyinstaller --onefile --console --name PaketImport paketimport.py
   ```

3. `dist/PaketImport.exe` in den gewünschten Ordner kopieren

### Option 2: Python-Script direkt ausführen

```bash
pip install -r requirements.txt
python paketimport.py
```

## Verwendung

1. PDF-Dateien (mit Endung `_kons.pdf`) in den Ordner legen
2. `PaketImport.exe` per Doppelklick starten
3. Für jeden Lieferschein eingeben:
   - `0` = nicht gelattet
   - `1` = gelattet
4. TXT-Dateien werden erstellt, PDFs werden in `Archiv/` verschoben

## Ordnerstruktur

```
/Paketimport/
├── PaketImport.exe      # Anwendung
├── Archiv/              # Verarbeitete PDFs
├── *.pdf                # Zu verarbeitende PDFs
└── *.txt                # Erstellte Import-Dateien
```

## TXT-Ausgabeformat

```
Lieferant|Datum|Menge||Lieferschein|Paketnr|Holzdetails||||Anzahl|Gelattet
```

Beispiel:
```
95800|2025.01.26|1,234||2025-011370|123456|FI_A_25_120_4.0||||50|1
```

## Anforderungen

- Windows 10/11
- Für EXE-Erstellung: Python 3.10+

## Abhängigkeiten

- pdfplumber (PDF-Parsing)
- pandas (Datenverarbeitung)
- pyinstaller (EXE-Erstellung)
