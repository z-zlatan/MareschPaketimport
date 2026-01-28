"""
Paketimport Maresch 
Verarbeitet PDF-Lieferscheine und erstellt Import-TXT-Dateien.
"""

import os
import sys
import glob
import shutil
import pdfplumber
import re
import pandas as pd
from datetime import datetime


# Konstanten
LIEFERANT = '95800'


def find_pdf_files(folder):
    """Findet alle *_kons.pdf Dateien im angegebenen Ordner."""
    pattern = os.path.join(folder, '*_kons.pdf')
    return glob.glob(pattern)


def ask_gelattet(lieferschein_nr):
    """Fragt Benutzer nach Gelattet-Status (0 oder 1)."""
    while True:
        print(f"\n{'='*45}")
        print(f"Lieferschein: {lieferschein_nr}")
        print('-'*45)
        eingabe = input("Gelattet? (0=Nein, 1=Ja): ").strip()
        if eingabe in ('0', '1'):
            return eingabe
        print("Ungueltige Eingabe! Bitte 0 oder 1 eingeben.")


def archive_file(filepath, archiv_folder):
    """Verschiebt Datei ins Archiv."""
    os.makedirs(archiv_folder, exist_ok=True)
    filename = os.path.basename(filepath)
    dest = os.path.join(archiv_folder, filename)

    # Bei Namenskonflikt: Zeitstempel anhaengen
    if os.path.exists(dest):
        base, ext = os.path.splitext(filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        dest = os.path.join(archiv_folder, f"{base}_{timestamp}{ext}")

    shutil.move(filepath, dest)
    return dest


def extract_info(text):
    """Extrahiert Lieferschein-Nr und Datum aus dem PDF-Text."""
    lieferschein_pattern = r"Konsignation zu Lieferschein Nr\.\s*(\d{4}-\d+)"
    datum_pattern = r"Datum:\s*([\d\.]+)"

    lieferschein_match = re.search(lieferschein_pattern, text)
    datum_match = re.search(datum_pattern, text)

    lieferschein_nr = lieferschein_match.group(1) if lieferschein_match else "Nicht gefunden"

    if datum_match:
        datum = datum_match.group(1)
        datum_parts = datum.split('.')
        datum = f"{datum_parts[2]}.{datum_parts[1]}.{datum_parts[0]}"  # yyyy.mm.dd
    else:
        datum = "Nicht gefunden"

    return lieferschein_nr, datum


def extract_paket_lines(text):
    """Extrahiert Paketdaten aus dem PDF-Text."""
    paket_pattern = r"(\d{6})\s+(\S+)\s+(\S+)\s+(\d+)\s+(\d+mm)\s+([\d,]+ m)\s+(\d+Stk\.)\s+([\d,]+ m3)"
    lines = text.split('\n')
    paket_data = []
    for line in lines:
        match = re.match(paket_pattern, line)
        if match:
            paket_data.append(match.groups())
    return paket_data


def format_and_export(df_paketdetails, lieferschein_nr, datum, txt_output, gelattet):
    """Formatiert die Daten und exportiert sie in eine TXT-Datei."""
    with open(txt_output, 'w', encoding='utf-8') as f:
        for index, row in df_paketdetails.iterrows():
            menge = row['Menge'].replace(',', '.')
            holz_details = f"{row['Holzart']}_{row['Klasse']}_{row['Staerke']}_{row['Breite']}_{row['Laenge']}"
            formatted_line = f"{LIEFERANT}|{datum}|{menge}||{lieferschein_nr}|{row['Paketnr']}|{holz_details}||||{row['Anzahl']}|{gelattet}"
            f.write(formatted_line + '\n')


def process_pdf(pdf_path, gelattet):
    """Verarbeitet eine PDF-Datei und erstellt die TXT-Ausgabe."""
    txt_output = pdf_path.replace('.pdf', '.txt')

    with pdfplumber.open(pdf_path) as pdf:
        first_page = pdf.pages[0]
        text = first_page.extract_text()

        if text:
            lieferschein_nr, datum = extract_info(text)
            paket_data = extract_paket_lines(text)

            if not paket_data:
                raise ValueError("Keine Paketdaten in der PDF gefunden")

            df = pd.DataFrame(paket_data,
                              columns=["Paketnr", "Holzart", "Klasse", "Staerke", "Breite", "Laenge", "Anzahl", "Menge"])

            # Daten bereinigen
            df['Breite'] = df['Breite'].str.replace('mm', '', regex=False)
            df['Laenge'] = df['Laenge'].str.replace(' m', '', regex=False)
            df['Anzahl'] = df['Anzahl'].str.replace('Stk.', '', regex=False)
            df['Menge'] = df['Menge'].str.replace(' m3', '', regex=False)

            format_and_export(df, lieferschein_nr, datum, txt_output, gelattet)
            return lieferschein_nr, len(paket_data)
        else:
            raise ValueError("PDF konnte nicht gelesen werden")


def get_lieferschein_preview(pdf_path):
    """Liest nur die Lieferschein-Nr aus der PDF fuer die Anzeige."""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            first_page = pdf.pages[0]
            text = first_page.extract_text()
            if text:
                lieferschein_nr, _ = extract_info(text)
                return lieferschein_nr
    except Exception:
        pass
    return "Unbekannt"


def main():
    """Hauptprogramm."""
    # Ordner = Verzeichnis der EXE/Script
    if getattr(sys, 'frozen', False):
        # PyInstaller EXE
        script_dir = os.path.dirname(sys.executable)
    else:
        # Normales Python-Script
        script_dir = os.path.dirname(os.path.abspath(__file__))

    archiv_dir = os.path.join(script_dir, 'Archiv')

    # Banner
    print("=" * 50)
    print("         PAKETIMPORT MARESCH")
    print("=" * 50)

    # PDFs finden
    pdf_files = find_pdf_files(script_dir)

    if not pdf_files:
        print("\nKeine *_kons.pdf Dateien gefunden.")
        print(f"Bitte PDF-Dateien in diesen Ordner legen:")
        print(f"  {script_dir}")
        input("\nDruecken Sie Enter zum Beenden...")
        return

    print(f"\nGefunden: {len(pdf_files)} Datei(en)\n")

    erfolg_count = 0
    fehler_count = 0

    # Jede PDF verarbeiten
    for i, pdf_path in enumerate(pdf_files, 1):
        filename = os.path.basename(pdf_path)
        print(f"[{i}/{len(pdf_files)}] {filename}")

        try:
            # Lieferschein-Nr aus PDF extrahieren (fuer Anzeige)
            lieferschein_nr = get_lieferschein_preview(pdf_path)

            # Gelattet abfragen
            gelattet = ask_gelattet(lieferschein_nr)

            # Verarbeiten
            lieferschein_nr, paket_count = process_pdf(pdf_path, gelattet)
            print(f"      -> TXT erstellt ({paket_count} Pakete)")

            # Archivieren
            archive_file(pdf_path, archiv_dir)
            print(f"      -> Archiviert")

            erfolg_count += 1

        except Exception as e:
            print(f"      -> FEHLER: {e}")
            fehler_count += 1

    # Zusammenfassung
    print("\n" + "=" * 50)
    print(f"Fertig! {erfolg_count} Datei(en) verarbeitet.")
    if fehler_count > 0:
        print(f"        {fehler_count} Datei(en) mit Fehlern.")
    print("=" * 50)
    input("\nDruecken Sie Enter zum Beenden...")


if __name__ == "__main__":
    main()
