import requests, json, os, re, time
from urllib.parse import quote

COVER_DIR = '/home/kiel/Downloads/cover_foto'
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36',
    'Accept': 'application/json',
    'Referer': 'https://www.gramedia.com/',
}

def clean_filename(name):
    name = re.sub(r'[<>:"/\\|?*]', '', name)
    name = re.sub(r'\s+', ' ', name).strip()
    name = name.strip('.')
    return name[:200]

def download_image(url, filepath):
    try:
        r = requests.get(url, timeout=12, headers={'User-Agent': 'Mozilla/5.0'})
        if r.status_code == 200 and len(r.content) > 2000:
            with open(filepath, 'wb') as f:
                f.write(r.content)
            return True
    except:
        pass
    return False

def try_gramedia_aggressive(title, judul_cover, author):
    """Try Gramedia API with many variations."""
    queries = set()
    if judul_cover:
        queries.add(judul_cover)
        # Remove common words for shorter search
        short = ' '.join([w for w in judul_cover.split() if w.lower() not in ('dan', 'di', 'yang', 'ini', 'itu', 'untuk', 'dari', 'ke', 'dengan', 'pada')][:5])
        if short != judul_cover:
            queries.add(short)
    queries.add(title)
    # First N words
    words = title.split()
    for n in [2, 3, 4]:
        if len(words) > n:
            queries.add(' '.join(words[:n]))
    # Author searches
    if author:
        queries.add(author)
        # First 2 words of author
        aw = author.split()
        if len(aw) >= 2:
            queries.add(' '.join(aw[:2]))

    for q in queries:
        if not q or len(q) < 3:
            continue
        try:
            r = requests.get(
                f'https://api-service.gramedia.com/api/v2/public/search-result-product?keyword={quote(q)}',
                headers=HEADERS, timeout=8
            )
            data = r.json()
            products = data.get('data', [])
            if products:
                title_words = set(title.lower().split())
                for p in products:
                    img = p.get('image', '')
                    p_title = p.get('title', '').lower()
                    p_words = set(p_title.split())
                    overlap = len(title_words & p_words) / max(len(title_words), 1)
                    if overlap > 0.25 and img:
                        return img
        except:
            pass
    return None

def try_google_books_aggressive(title, author, isbn):
    """Try Google Books with various queries."""
    queries = [
        f'{title}',
        f'{title} {author}',
        f'{author}',
        f'{isbn}' if isbn else None,
    ]
    for q in [x for x in queries if x]:
        try:
            r = requests.get(f'https://www.googleapis.com/books/v1/volumes?q={quote(q)}&maxResults=5', timeout=8)
            data = r.json()
            if data.get('totalItems', 0) > 0:
                for item in data['items']:
                    vi = item['volumeInfo']
                    thumb = vi.get('imageLinks', {}).get('thumbnail', '')
                    if thumb:
                        return thumb
        except:
            pass
    return None

def try_open_library_aggressive(title, author):
    """Try Open Library with title and author search."""
    queries = [
        f'title={quote(title)}',
        f'author={quote(author)}' if author else None,
        f'title={quote(title)}&author={quote(author)}' if author else None,
    ]
    for q in [x for x in queries if x]:
        try:
            r = requests.get(f'https://openlibrary.org/search.json?{q}&limit=5', timeout=8)
            data = r.json()
            if data.get('docs'):
                for doc in data['docs']:
                    cover_ids = doc.get('cover_i', [])
                    if cover_ids:
                        return f'https://covers.openlibrary.org/b/id/{cover_ids[0]}-L.jpg'
        except:
            pass
    return None

def try_isbnsearch(isbn):
    if not isbn:
        return None
    try:
        r = requests.get(f'https://www.isbnsearch.org/isbn/{isbn}', timeout=8)
        if r.status_code == 200:
            covers = re.findall(r'(https://images\.isbndb\.com/covers/[^"]+\.jpg)', r.text)
            if covers:
                return covers[0]
    except:
        pass
    return None

def main():
    with open('/tmp/all_missing.json') as f:
        all_missing = json.load(f)

    # Filter out books already covered
    existing = {os.path.splitext(f)[0] for f in os.listdir(COVER_DIR)}
    missing = []
    for b in all_missing:
        fname = clean_filename(b['judul_cover'] or b['title'])
        if fname not in existing:
            missing.append(b)

    print(f'Still missing: {len(missing)}')
    found = 0
    not_found = 0
    sources = {}

    for i, book in enumerate(missing):
        title = book['title']
        judul_cover = book['judul_cover'] or title
        isbn = book['isbn']
        author = book.get('author', '')

        print(f'[{i+1}/{len(missing)}] {title[:50]}...', end=' ', flush=True)

        image_url = None
        source = ''

        # 1. Gramedia aggressive
        image_url = try_gramedia_aggressive(title, judul_cover, author)
        if image_url:
            source = 'GRAMEDIA'

        # 2. Google Books
        if not image_url:
            image_url = try_google_books_aggressive(title, author, isbn)
            if image_url:
                source = 'GOOGLE'

        # 3. Open Library
        if not image_url:
            image_url = try_open_library_aggressive(title, author)
            if image_url:
                source = 'OPENLIB'

        # 4. ISBNsearch
        if not image_url:
            image_url = try_isbnsearch(isbn)
            if image_url:
                source = 'ISBNSEARCH'

        if image_url:
            filename = clean_filename(judul_cover) if judul_cover else clean_filename(title)
            ext = '.jpg'
            if '.png' in image_url:
                ext = '.png'
            filepath = os.path.join(COVER_DIR, filename + ext)
            if download_image(image_url, filepath):
                print(f'{source} OK')
                found += 1
                sources[source] = sources.get(source, 0) + 1
            else:
                print(f'{source} DL FAIL')
                not_found += 1
        else:
            print('NOT FOUND')
            not_found += 1

        time.sleep(0.3)

    print(f'\nDone! Found: {found}, Not found: {not_found}')
    print(f'By source: {sources}')

if __name__ == '__main__':
    main()
