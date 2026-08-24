import os, re, requests, json, time
from urllib.parse import quote_plus, unquote

COVER_DIR = '/home/kiel/Downloads/cover_foto'
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
HEADERS={'User-Agent':UA,'Accept-Language':'id,en-US;q=0.9,en;q=0.8'}

BOOKS = [
('9786233492386','SERI PENASARAN BAGAIMANA MATA KITA BISA MELIHAT ANEKA WARNA?','RIFAN BINAR NUSANTARA'),
('9786233492362','SERI PENASARAN BAGAIMANA PENGUIN BISA HIDUP DI ES?','RIFAN BINAR NUSANTARA'),
('9786233492324','SERI PENASARAN DARIMANA ASAL ALIRAN LISTRIK?','MOH DAFFA'),
('9786233492300','SERI PENASARAN DARIMANA DATANGNYA MIMPI SAAT KITA TIDUR?','MOH DAFFA'),
('9786233492287','SERI PENASARAN KENAPA BAHASA SETIAP NEGARA BERBEDA?','MOH DAFFA'),
('9786233492294','SERI PENASARAN KENAPA DAUN BERWARNA HIJAU?','MOH DAFFA'),
('9786233492348','SERI PENASARAN MENGAPA BUMI MENGELILINGI MATAHARI?','MOH DAFFA'),
('9786233492270','SERI PENASARAN MENGAPA KELELAWAR TIDUR DI SIANG HARI?','MOH DAFFA'),
]

def clean_filename(name):
    name = re.sub(r'[<>:"/\\|?*]', '', name)
    name = re.sub(r'\s+', ' ', name).strip().strip('.')
    return name[:200]

def urls_from_bing_images(q):
    html=requests.get('https://www.bing.com/images/search',params={'q':q,'form':'HDRSC2'},headers=HEADERS,timeout=15).text
    urls=[]
    for pat in [r'murl&quot;:&quot;(.*?)&quot;', r'"murl":"(.*?)"']:
        for m in re.finditer(pat,html):
            u=m.group(1).encode().decode('unicode_escape')
            u=unquote(u).replace('\\/','/')
            if u.startswith('http') and re.search(r'\.(jpg|jpeg|png|webp)(\?|$)',u,re.I):
                urls.append(u)
    return list(dict.fromkeys(urls))

def urls_from_ddg(q):
    s=requests.Session(); s.headers.update(HEADERS)
    html=s.get('https://duckduckgo.com/',params={'q':q},timeout=15).text
    m=re.search(r'vqd=([\d-]+)&',html) or re.search(r"vqd='([\d-]+)'",html) or re.search(r'vqd="([\d-]+)"',html)
    if not m: return []
    try:
        data=s.get('https://duckduckgo.com/i.js',params={'l':'wt-wt','o':'json','q':q,'vqd':m.group(1),'f':',,,','p':'1'},timeout=15).json()
        return [x.get('image') for x in data.get('results',[]) if x.get('image')]
    except Exception:
        return []

def download(url,path):
    try:
        r=requests.get(url,headers={'User-Agent':UA,'Referer':'https://www.bing.com/'},timeout=20)
        if r.status_code==200 and len(r.content)>3000 and 'image' in r.headers.get('content-type','').lower():
            with open(path,'wb') as f: f.write(r.content)
            return len(r.content)
    except Exception:
        return 0
    return 0

found=0
for isbn,title,author in BOOKS:
    path=os.path.join(COVER_DIR,clean_filename(title)+'.jpg')
    if os.path.exists(path):
        continue
    queries=[
        isbn,
        f'{isbn} cover',
        f'"{title}"',
        f'"{title}" cover buku',
        f'"SERI PENASARAN" "{author}"',
        f'"SERI PENASARAN" "{title.split()[-2]} {title.split()[-1].rstrip("?")}"',
    ]
    print(title[:70], end=' ... ', flush=True)
    ok=False
    for q in queries:
        urls=urls_from_bing_images(q)[:20] + urls_from_ddg(q)[:20]
        for u in urls:
            # skip obvious wrong generic logos, old excluded APIs not important here
            size=download(u,path)
            if size:
                print(f'OK {size} bytes via {q}')
                ok=True; found+=1
                break
        if ok: break
        time.sleep(0.2)
    if not ok:
        print('NOT FOUND')
print('FOUND',found)
