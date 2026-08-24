import openpyxl
import requests
import os
import re
import zipfile
import time
import json
from urllib.parse import quote

# ── Config ──
EXCEL_PATH = '/home/kiel/Downloads/DATA CARI COVER.xlsx'
OUTPUT_DIR = '/home/kiel/Downloads/cover_foto'
ZIP_PATH = '/home/kiel/Downloads/cover foto.zip'
DELAY = 0.5  # seconds between API calls

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36',
    'Accept': 'application/json',
    'Referer': 'https://www.gramedia.com/',
}


def clean_filename(name):
    """Make a string safe for use as a filename."""
    name = re.sub(r'[<>:"/\\|?*]', '', name)
    name = re.sub(r'\s+', ' ', name).strip()
    name = name.strip('.')
    return name[:200]  # limit length


def search_book(title, isbn):
    """Search Gramedia API for a book, try to match by ISBN."""
    url = f'https://api-service.gramedia.com/api/v2/public/search-result-product?keyword={quote(title)}'
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200:
            return None
        data = r.json()
        products = data.get('data', [])
        if not products:
            return None

        # Try to match by ISBN first
        isbn_str = str(isbn).strip()
        for p in products:
            if p.get('isbn') == isbn_str:
                return p.get('image')

        # Check if ISBN is embedded in image URL
        for p in products:
            img = p.get('image', '')
            if isbn_str in img:
                return img

        # Fallback: return first result's image
        return products[0].get('image')
    except Exception as e:
        print(f'  API error: {e}')
        return None


def download_cover(url, filepath):
    """Download an image from URL to filepath."""
    try:
        r = requests.get(url, headers=HEADERS, timeout=15, stream=True)
        if r.status_code == 200 and len(r.content) > 500:
            with open(filepath, 'wb') as f:
                f.write(r.content)
            return True
    except Exception as e:
        print(f'  Download error: {e}')
    return False


def main():
    # ── Read Excel ──
    print('Reading Excel...')
    wb = openpyxl.load_workbook(EXCEL_PATH, data_only=True)
    ws = wb.active

    books = []
    for row in ws.iter_rows(min_row=6, values_only=True):
        no = row[0]
        isbn = row[1]
        title = row[2]
        judul_cover = row[3]
        if not title:
            continue
        books.append({
            'no': no,
            'isbn': str(isbn) if isbn else '',
            'title': str(title).strip(),
            'judul_cover': str(judul_cover).strip() if judul_cover else '',
        })

    print(f'Found {len(books)} books')

    # ── Create output dir ──
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # ── Download covers ──
    success = 0
    failed = 0
    no_image = 0

    for i, book in enumerate(books):
        title = book['title']
        judul_cover = book['judul_cover'] or title
        isbn = book['isbn']

        # Use judul_cover for filename (cleaner), fallback to title
        filename = clean_filename(judul_cover)
        if not filename:
            filename = clean_filename(title)

        print(f'[{i+1}/{len(books)}] {title[:60]}...', end=' ')

        # Search by judul_cover first, then title
        image_url = search_book(judul_cover, isbn)
        if not image_url and judul_cover != title:
            image_url = search_book(title, isbn)

        if not image_url:
            print('NO IMAGE')
            no_image += 1
            continue

        # Determine extension
        ext = '.jpg'
        if '.png' in image_url:
            ext = '.png'
        elif '.webp' in image_url:
            ext = '.webp'

        filepath = os.path.join(OUTPUT_DIR, filename + ext)
        if download_cover(image_url, filepath):
            print('OK')
            success += 1
        else:
            print('DOWNLOAD FAILED')
            failed += 1

        time.sleep(DELAY)

    print(f'\nDone! Success: {success}, No image: {no_image}, Failed: {failed}')

    # ── Zip ──
    print(f'Creating zip: {ZIP_PATH}')
    with zipfile.ZipFile(ZIP_PATH, 'w', zipfile.ZIP_DEFLATED) as zf:
        for fname in os.listdir(OUTPUT_DIR):
            fpath = os.path.join(OUTPUT_DIR, fname)
            if os.path.isfile(fpath):
                zf.write(fpath, fname)

    print(f'Zip created with {success} files')


if __name__ == '__main__':
    main()
