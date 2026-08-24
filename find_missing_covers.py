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
        r = requests.get(url, timeout=12, headers={'User-Agent': 'Mozilla/5.0'}, stream=True)
        if r.status_code == 200 and len(r.content) > 2000:
            with open(filepath, 'wb') as f:
                f.write(r.content)
            return True
    except:
        pass
    return False

def try_gramedia_variations(title, judul_cover, author):
    """Try Gramedia API with various search term variations."""
    queries = []
    if judul_cover:
        queries.append(judul_cover)
    queries.append(title)
    # First 4 words
    words = title.split()
    if len(words) > 4:
        queries.append(' '.join(words[:4]))
    if len(words) > 3:
        queries.append(' '.join(words[:3]))
    # Try author name if short
    if author and len(author.split()) <= 3:
        queries.append(author)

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
                for p in products:
                    img = p.get('image', '')
                    p_title = p.get('title', '').lower()
                    title_words = set(title.lower().split())
                    p_words = set(p_title.split())
                    overlap = len(title_words & p_words) / max(len(title_words), 1)
                    if overlap > 0.3 and img:
                        return img
        except:
            pass
    return None

def try_google_books(title, author=''):
    """Try Google Books API with various queries."""
    queries = [
        f'{title} {author}',
        title,
    ]
    for q in queries:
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

def try_open_library(title):
    """Try Open Library search."""
    try:
        r = requests.get(f'https://openlibrary.org/search.json?title={quote(title)}&limit=3', timeout=8)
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
    """Try ISBNsearch.org for cover."""
    if not isbn:
        return None
    try:
        r = requests.get(f'https://www.isbnsearch.org/isbn/{isbn}', timeout=8)
        if r.status_code == 200:
            covers = re.findall(r'(https://images\.isbndb\.com/covers/[^"]+\.jpg)', r.text)
            if covers:
                img_url = covers[0]
                # Check if it's a real cover (not placeholder)
                img_r = requests.head(img_url, timeout=5)
                if img_r.status_code == 200:
                    return img_url
    except:
        pass
    return None

def main():
    with open('/tmp/all_missing.json') as f:
        missing = json.load(f)

    print(f'Trying to find covers for {len(missing)} books...')
    found = 0
    not_found = 0
    results = {'gramedia': 0, 'google': 0, 'openlib': 0, 'isbnsearch': 0}

    for i, book in enumerate(missing):
        title = book['title']
        judul_cover = book['judul_cover'] or title
        isbn = book['isbn']
        author = book.get('author', '')

        print(f'[{i+1}/{len(missing)}] {title[:50]}...', end=' ', flush=True)

        image_url = None
        source = ''

        # 1. Gramedia variations
        image_url = try_gramedia_variations(title, judul_cover, author)
        if image_url:
            source = 'GRAMEDIA'

        # 2. Google Books
        if not image_url:
            image_url = try_google_books(title, author)
            if image_url:
                source = 'GOOGLE'

        # 3. Open Library
        if not image_url:
            image_url = try_open_library(title)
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
                results[source] = results.get(source, 0) + 1
            else:
                print(f'{source} DOWNLOAD FAIL')
                not_found += 1
        else:
            print('NOT FOUND')
            not_found += 1

        time.sleep(0.3)

    print(f'\nDone!')
    print(f'Found: {found}')
    print(f'Not found: {not_found}')
    print(f'By source: {results}')

if __name__ == '__main__':
    main()
