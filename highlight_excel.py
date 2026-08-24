import openpyxl
from openpyxl.styles import PatternFill
import os

EXCEL_PATH = '/home/kiel/Downloads/DATA CARI COVER.xlsx'
COVER_DIR = '/home/kiel/Downloads/cover_foto'
OUTPUT_PATH = '/home/kiel/Downloads/DATA CARI COVER - COVER READY.xlsx'

GREEN_FILL = PatternFill(start_color='92D050', end_color='92D050', fill_type='solid')

def clean_filename(name):
    import re
    name = re.sub(r'[<>:"/\\|?*]', '', name)
    name = re.sub(r'\s+', ' ', name).strip()
    name = name.strip('.')
    return name[:200]

def main():
    # Get list of downloaded cover files
    downloaded = set()
    for f in os.listdir(COVER_DIR):
        name = os.path.splitext(f)[0]
        downloaded.add(name)

    print(f'Downloaded covers: {len(downloaded)}')

    # Load Excel
    wb = openpyxl.load_workbook(EXCEL_PATH)
    ws = wb.active

    highlighted = 0
    total_rows = 0

    for row_idx, row in enumerate(ws.iter_rows(min_row=6, max_row=ws.max_row), start=6):
        judul_cover = row[3].value  # Column D (JUDUL COVER) = index 3
        title = row[2].value  # Column C (JUDUL) = index 2

        if not title:
            continue
        total_rows += 1

        # Check if cover was downloaded (match by judul_cover filename)
        fname = clean_filename(str(judul_cover)) if judul_cover else clean_filename(str(title)) if title else ''
        if fname in downloaded:
            # Highlight entire row green
            for cell in row:
                cell.fill = GREEN_FILL
            highlighted += 1

    print(f'Total data rows: {total_rows}')
    print(f'Highlighted (cover found): {highlighted}')

    wb.save(OUTPUT_PATH)
    print(f'Saved to: {OUTPUT_PATH}')

if __name__ == '__main__':
    main()
