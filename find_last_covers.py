import json
import os
import re
import time
import requests
from urllib.parse import quote_plus, unquote

COVER_DIR = '/home/kiel/Downloads/cover_foto'
INPUT = '/tmp/remaining_covers.json'

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'
HEADERS = {'User-Agent': UA, 'Accept-Language': 'id,en-US;q=0.9,en;q=0.8'}
BLOCKED_HOSTS = ('gramedia.com', 'googleapis.com', 'openlibrary.org', 'isbndb.com', 'isbnsearch.org')


def clean_filename(name):
    name = re.sub(r'[<>:"/\\|?*]', '', name)
    name = re.sub(r'\s+', ' ', name).strip().strip('.')
    return name[:200]


def good_url(url):
    if not url or not url.startswith('http'):
        return False
    low = url.lower()
    return not any(h in low for h in BLOCKED_HOSTS) and any(x in low for x in ('.jpg', '.jpeg', '.png', '.webp'))


def download(url, path):
    try:
        r = requests.get(url, headers={'User-Agent': UA, 'Referer': 'https://duckduckgo.com/'}, timeout=15)
        ctype = r.headers.get('content-type', '').lower()
        if r.status_code == 200 and len(r.content) > 5000 and ('image' in ctype or url.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))):
            with open(path, 'wb') as f:
                f.write(r.content)
            return True
    except Exception:
        pass
    return False


def duckduckgo_images(query):
    try:
        # DDG image endpoint needs vqd token from html page
        s = requests.Session()
        s.headers.update(HEADERS)
        html = s.get('https://duckduckgo.com/', params={'q': query}, timeout=12).text
        m = re.search(r'vqd=([\d-]+)&', html) or re.search(r"vqd='([\d-]+)'", html) or re.search(r'vqd="([\d-]+)"', html)
        if not m:
            return []
        params = {'l': 'wt-wt', 'o': 'json', 'q': query, 'vqd': m.group(1), 'f': ',,,', 'p': '1'}
        data = s.get('https://duckduckgo.com/i.js', params=params, timeout=12).json()
        return [x.get('image') for x in data.get('results', []) if good_url(x.get('image'))]
    except Exception:
        return []


def bing_images(query):
    try:
        html = requests.get('https://www.bing.com/images/search', params={'q': query, 'form': 'HDRSC2'}, headers=HEADERS, timeout=12).text
        urls = []
        for m in re.finditer(r'murl&quot;:&quot;(.*?)&quot;', html):
            url = m.group(1).encode('utf-8').decode('unicode_escape')
            if good_url(url):
                urls.append(url)
        for m in re.finditer(r'"murl":"(.*?)"', html):
            url = m.group(1).encode('utf-8').decode('unicode_escape')
            if good_url(url):
                urls.append(url)
        return urls
    except Exception:
        return []


def periplus(query):
    try:
        html = requests.get('https://www.periplus.com/search', params={'filter_name': query}, headers=HEADERS, timeout=12).text
        urls = re.findall(r'https?://[^"\']+?\.(?:jpg|jpeg|png|webp)', html, re.I)
        return [u for u in urls if good_url(u)]
    except Exception:
        return []


def worldcat(query):
    try:
        html = requests.get('https://search.worldcat.org/search', params={'q': query}, headers=HEADERS, timeout=12).text
        urls = re.findall(r'https?://[^"\']+?\.(?:jpg|jpeg|png|webp)', html, re.I)
        return [u for u in urls if good_url(u)]
    except Exception:
        return []


def candidates(book):
    title = book['title']
    cover = book['judul_cover'] or title
    author = book.get('author', '')
    isbn = book.get('isbn', '')
    queries = [
        f'{isbn} cover buku' if isbn else '',
        f'"{title}" cover buku',
        f'"{cover}" cover buku',
        f'{title} {author} cover buku' if author else '',
        f'{cover} {author} buku' if author else '',
    ]
    urls = []
    for q in [x for x in queries if x]:
        urls += duckduckgo_images(q)[:5]
        urls += bing_images(q)[:5]
        urls += periplus(q)[:3]
        urls += worldcat(q)[:3]
        if urls:
            break
    seen = set()
    out = []
    for u in urls:
        u = unquote(u).replace('\\/', '/')
        if u not in seen and good_url(u):
            seen.add(u)
            out.append(u)
    return out


def main():
    with open(INPUT) as f:
        books = json.load(f)

    found = 0
    missing = 0
    for i, b in enumerate(books, 1):
        fname = clean_filename(b['judul_cover'] or b['title']) + '.jpg'
        path = os.path.join(COVER_DIR, fname)
        if os.path.exists(path):
            continue
        print(f'[{i}/{len(books)}] {b["title"][:55]}...', end=' ', flush=True)
        ok = False
        for url in candidates(b)[:10]:
            if download(url, path):
                ok = True
                break
        if ok:
            found += 1
            print('OK')
        else:
            missing += 1
            print('NOT FOUND')
        time.sleep(0.4)

    print(f'\nDone! Found: {found}, Not found: {missing}')

if __name__ == '__main__':
    main()
