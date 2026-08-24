# Book Cover Tools

Tools buat ambil cover buku dari Excel dan bikin folder + zip cover.

## File penting

- `download_covers.py` — ambil cover dari Gramedia API utama.
- `find_missing_covers.py` — cari cover missing dari variasi Gramedia + Google Books + Open Library + ISBNsearch.
- `find_remaining_covers.py` — aggressive retry dari sumber lama.
- `find_last_covers.py` — cari cover dari sumber alternatif: DuckDuckGo Images, Bing Images, Periplus, WorldCat.
- `find_8_remaining.py` — manual deep search buat sisa seri susah.
- `highlight_excel.py` — highlight hijau baris Excel yang cover-nya ketemu.

## Path default

Input:

```bash
/home/kiel/Downloads/DATA CARI COVER.xlsx
```

Output:

```bash
/home/kiel/Downloads/cover_foto/
/home/kiel/Downloads/cover foto.zip
/home/kiel/Downloads/DATA CARI COVER - COVER READY.xlsx
```

## Urutan jalan

```bash
cd /home/kiel/project/book-cover-tools
python3 download_covers.py
python3 find_missing_covers.py
python3 find_remaining_covers.py
python3 find_last_covers.py
python3 find_8_remaining.py
python3 highlight_excel.py
```

Update zip setelah selesai:

```bash
cd /home/kiel/Downloads
python3 -c "import zipfile, os; z='cover foto.zip'; d='cover_foto'; f=zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED); [f.write(os.path.join(d,x),x) for x in os.listdir(d) if os.path.isfile(os.path.join(d,x))]; f.close(); print(len(os.listdir(d)))"
```

## Catatan

Jumlah file bisa beda 1 dari jumlah baris hijau kalau 2 judul punya nama file sama dan overwrite.
