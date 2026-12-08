#!/usr/bin/env python3
"""Rasheed History · visual finder: one query → every archive at once → a ranked, de-duplicated list of real pictures and films.

    python -I tools/find.py "John Dillinger" --kind person --year 1934            # pictures of a named person
    python -I tools/find.py "Crown Point jail" --kind place --year 1934 --video    # films first (newsreels), then pictures
    python -I tools/find.py "Lindbergh kidnapping" --kind event --year 1932 --news # + newspaper pages of the day
    python -I tools/find.py "..." --sheet          # also fetch the small preview thumbnails and tile them into a numbered contact sheet
    python -I tools/find.py "..." --only commons,archive --n 40

Writes sourcing/<slug>.json (every candidate: source, title, date, size, page, file, thumb, licence, flags, score) and sourcing/<slug>.md,
and prints the ranking with the exact `tools/footage.py fetch …` line for each candidate. Nothing full-size is downloaded here:
the producer approves a file, then footage.py fetches it and records its source (SOURCES.jsonl → credits in the description).

Sources (all queried in parallel; one that fails or is rate-limited is skipped and reported):
  wikidata     the person/place's own item: its image (P18), video (P10), Commons category (P373) → identity-confirmed pictures
  wikipedia    the article's lead image (en)
  commons      Wikimedia Commons files (images or video), with date, author, licence from the file page
  archive      Internet Archive (newsreels: Universal Newsreels, Prelinger, news & public affairs; images; texts)
  loc          Library of Congress photos and films (JSON API; may be blocked by its CDN — then skipped)
  news         Chronicling America (LoC): US newspaper pages 1770–1963, the day's front pages and headlines
  europeana    Europeana (European archives and film collections)
  smithsonian  Smithsonian Open Access (api.data.gov DEMO_KEY unless SI_KEY is set)
  nasa         NASA images and video
  openverse    Openverse (openly licensed images across the web)
  nara         US National Archives catalog (only when NARA_KEY is set)
  web          a general web image search (DuckDuckGo) — the producer's rule: search the whole internet; authenticity still checked
  youtube      archive channels on YouTube (British Pathé, AP Archive, Reuters, Periscope Film, Critical Past…) — needs yt-dlp
Flags never hide a result, they warn: colourised / "restored" / AI-enhanced / remastered / re-enactment / illustration / modern.
Rules that do not change: never present a generated or altered image as real; credit every picture; no red ring on a person.
"""
import argparse, concurrent.futures as cf, html, json, math, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request

UA = 'RasheedHistoryFinder/1.0 (personal documentary research)'
HERE = os.getcwd()
FLAGS = [(r'coloui?ri[sz]ed|in colou?r(?!ado)', 'COLOURISED'), (r'\brestored\b|restoration|remaster', 'RESTORED'), (r'\bai\b|upscal|enhanced|4k|60 ?fps', 'AI/ENHANCED'),
         (r're-?enact|recreation|dramati[sz]', 'RE-ENACTMENT'), (r'trailer|starring|hollywood|feature film|movie|tv series|episode', 'DRAMA/FILM?'), (r'illustrat|drawing|painting|engraving|cartoon|sketch', 'ILLUSTRATION'),
         (r'\b20(0|1|2)\d\b|today|modern|present[- ]day', 'MODERN?')]


def get(url, timeout=25, headers=None, raw=False):
    h = {'User-Agent': UA, 'Accept': 'application/json,text/html;q=0.8,*/*;q=0.5'}; h.update(headers or {})
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r: b = r.read()
    return b if raw else json.loads(b.decode('utf-8', 'replace'))


q_ = urllib.parse.quote_plus
yr = lambda s: [int(y) for y in re.findall(r'\b(1[6-9]\d\d|20[0-2]\d)\b', str(s or ''))]
strip = lambda s: re.sub(r'<[^>]+>', '', html.unescape(str(s or ''))).strip()


def C(src, title, page, file=None, thumb=None, kind='image', date=None, w=None, h=None, lic=None, author=None, fetch=None, note=None, w0=0):
    return {'source': src, 'title': strip(title)[:160], 'page': page, 'file': file, 'thumb': thumb, 'kind': kind, 'date': strip(date)[:40] if date else None,
            'w': w, 'h': h, 'licence': strip(lic)[:60] if lic else None, 'author': strip(author)[:80] if author else None, 'fetch': fetch, 'note': note, 'w0': w0}


# ── sources ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def commons_files(gen, video, n):
    """imageinfo for Commons files from a generator query string (search or category)."""
    u = ('https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo&iiprop=url|size|extmetadata|mime'
         f'&iiurlwidth=360&{gen}')
    out = []
    for p in (get(u).get('query', {}).get('pages', {}) or {}).values():
        ii = (p.get('imageinfo') or [{}])[0]; mime = ii.get('mime', ''); isv = mime.startswith('video') or mime in ('application/ogg',)
        if video is True and not isv: continue
        if video is False and isv: continue
        md = ii.get('extmetadata', {}); g = lambda k: (md.get(k) or {}).get('value')
        out.append(C('commons', p['title'].replace('File:', ''), ii.get('descriptionurl'), ii.get('url'), ii.get('thumburl'), 'video' if isv else 'image',
                     g('DateTimeOriginal') or g('DateTime'), ii.get('width'), ii.get('height'), g('LicenseShortName'), g('Artist'),
                     f'commons:"{p["title"]}"', strip(g('ImageDescription'))[:140] if g('ImageDescription') else None, .9))
    return out[:n]


def s_commons(a, Q):
    out = []
    for q in Q[:3]:
        ft = ' filetype:video' if a.video else ' filetype:bitmap'
        out += commons_files(f'generator=search&gsrnamespace=6&gsrlimit={a.n}&gsrsearch={q_(q + ft)}', True if a.video else False, a.n)
    return out


def s_wikidata(a, Q):
    r = get(f'https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&language=en&limit=3&search={q_(a.q)}')
    out = []
    for e in r.get('search', [])[:2]:
        ent = get(f'https://www.wikidata.org/wiki/Special:EntityData/{e["id"]}.json')['entities'][e['id']]; cl = ent.get('claims', {})
        val = lambda P: [c['mainsnak'].get('datavalue', {}).get('value') for c in cl.get(P, []) if c['mainsnak'].get('datavalue')]
        desc = (ent.get('descriptions', {}).get('en') or {}).get('value', '')
        files = [('image', f) for f in val('P18')] + [('video', f) for f in val('P10')] + [('image', f) for f in val('P1442')]
        if files:
            titles = '|'.join('File:' + f for _, f in files)
            for c in commons_files(f'titles={q_(titles)}', None, 20): c.update(source='wikidata', w0=1.15, note=f'{e["id"]} · {e.get("label")} — {desc}'); out.append(c)
        for cat in val('P373')[:1]:
            for c in commons_files(f'generator=categorymembers&gcmtype=file&gcmlimit={a.n}&gcmtitle={q_("Category:" + cat)}', True if a.video else None, a.n):
                c.update(source='wikidata', w0=1.0, note=f'Commons category of {e["id"]} ({cat})'); out.append(c)
    return out


def s_wikipedia(a, Q):
    r = get(f'https://en.wikipedia.org/w/api.php?action=query&format=json&prop=pageimages|info&inprop=url&piprop=original|name&generator=search&gsrlimit=3&gsrsearch={q_(a.q)}')
    out = []
    for p in (r.get('query', {}).get('pages') or {}).values():
        o = p.get('original'); nm = p.get('pageimage')
        if o and nm: out.append(C('wikipedia', f'{p["title"]} — lead image ({nm})', p.get('fullurl'), o['source'], o['source'], 'image', None, o.get('width'), o.get('height'),
                                   None, None, f'commons:"File:{nm}"', None, .95))
    return out


ARCH_NEWS = 'collection:(universalnewsreels OR prelinger OR newsandpublicaffairs OR moviesandfilms OR ephemera OR fedflix)'


def s_archive(a, Q):
    out = []
    mt = '(mediatype:movies)' if a.video else '(mediatype:image OR mediatype:texts)'
    for q in Q[:2]:
        qq = f'({q}) AND {mt}' + (f' AND {ARCH_NEWS}' if a.video and a.news_only else '')
        r = get('https://archive.org/advancedsearch.php?' + urllib.parse.urlencode({'q': qq, 'fl[]': ['identifier', 'title', 'date', 'mediatype', 'collection', 'downloads', 'licenseurl'],
                                                                                    'rows': a.n, 'output': 'json', 'sort[]': 'downloads desc'}, doseq=True))
        for d in r.get('response', {}).get('docs', []):
            col = d.get('collection'); col = col if isinstance(col, list) else [col]; newsreel = any(c in ('universalnewsreels', 'prelinger', 'newsandpublicaffairs') for c in col if c)
            out.append(C('archive', d.get('title'), f'https://archive.org/details/{d["identifier"]}', None, f'https://archive.org/services/img/{d["identifier"]}',
                         'video' if d.get('mediatype') == 'movies' else d.get('mediatype'), d.get('date'), None, None, d.get('licenseurl'), None,
                         f'archive:{d["identifier"]}', ('newsreel · ' if newsreel else '') + ', '.join(c for c in col if c)[:80], .95 if newsreel else .8))
    return out


def s_loc(a, Q):
    out = []
    for path in (['film-and-videos'] if a.video else ['photos']):
        r = get(f'https://www.loc.gov/{path}/?q={q_(a.q + (" " + str(a.year) if a.year else ""))}&fo=json&c={a.n}', headers={'Accept': 'application/json'})
        for it in r.get('results', []):
            im = (it.get('image_url') or [None])[-1]
            out.append(C('loc', it.get('title'), it.get('url') or it.get('id'), None, im, 'video' if a.video else 'image', it.get('date'), None, None,
                         ', '.join(it.get('rights', [])[:1]) if isinstance(it.get('rights'), list) else it.get('rights'), ', '.join((it.get('contributor') or [])[:2]),
                         None, None, .9))
    return out


def s_news(a, Q):
    p = {'andtext': a.q, 'format': 'json', 'rows': a.n}
    if a.year: p.update(date1=a.year - 1 if a.kind != 'event' else a.year, date2=a.year + 1, dateFilterType='yearRange')
    try: r = get('https://chroniclingamerica.loc.gov/search/pages/results/?' + urllib.parse.urlencode(p))
    except Exception:          # the site moved into loc.gov in 2025: same pages, new address
        r = get('https://www.loc.gov/collections/chronicling-america/?' + urllib.parse.urlencode({'q': a.q, 'fo': 'json', 'c': a.n} | ({'dates': f'{a.year - 1}/{a.year + 1}'} if a.year else {})))
        return [C('news', it.get('title'), it.get('url') or it.get('id'), None, (it.get('image_url') or [None])[-1], 'newspaper', it.get('date'), None, None,
                  'public domain (US newspaper page)', None, None, None, .85) for it in r.get('results', [])]
    out = []
    for it in r.get('items', []):
        u = 'https://chroniclingamerica.loc.gov' + it['id']
        out.append(C('news', f'{it.get("title")} — {it.get("date")} p.{it.get("sequence")}', u, u.rstrip('/') + '.jp2', u.rstrip('/') + '/thumbnail.jpg', 'newspaper', it.get('date'), None, None, 'public domain (US newspaper page, Chronicling America)', it.get('title'),
                     f'{u.rstrip("/")}.jp2 --page {u}', None, .85))
    return out


def s_europeana(a, Q):
    r = get('https://api.europeana.eu/record/v2/search.json?' + urllib.parse.urlencode({'wskey': os.environ.get('EUROPEANA_KEY', 'api2demo'), 'query': a.q, 'rows': a.n, 'media': 'true',
                                                                                       'qf': 'TYPE:VIDEO' if a.video else 'TYPE:IMAGE'}))
    return [C('europeana', (it.get('title') or ['?'])[0], it.get('guid'), (it.get('edmIsShownBy') or [None])[0], (it.get('edmPreview') or [None])[0], 'video' if a.video else 'image',
              (it.get('year') or [None])[0], None, None, (it.get('rights') or [None])[0], (it.get('dcCreator') or [None])[0], None, (it.get('dataProvider') or [None])[0], .85)
            for it in r.get('items', [])]


def s_smithsonian(a, Q):
    r = get('https://api.si.edu/openaccess/api/v1.0/search?' + urllib.parse.urlencode({'q': a.q + ' AND online_media_type:Images', 'rows': a.n, 'api_key': os.environ.get('SI_KEY', 'DEMO_KEY')}))
    out = []
    for it in r.get('response', {}).get('rows', []):
        c = it.get('content', {}); m = ((c.get('descriptiveNonRepeating') or {}).get('online_media') or {}).get('media') or []
        if not m: continue
        out.append(C('smithsonian', it.get('title'), (c.get('descriptiveNonRepeating') or {}).get('record_link'), m[0].get('content'), m[0].get('thumbnail'), 'image',
                     ((c.get('indexedStructured') or {}).get('date') or [None])[0], None, None, (m[0].get('usage') or {}).get('access'), None, None, None, .85))
    return out


def s_nasa(a, Q):
    r = get(f'https://images-api.nasa.gov/search?q={q_(a.q)}&media_type={"video" if a.video else "image"}')
    out = []
    for it in r.get('collection', {}).get('items', [])[:a.n]:
        d = (it.get('data') or [{}])[0]; th = next((l['href'] for l in it.get('links', []) if l.get('rel') == 'preview'), None)
        out.append(C('nasa', d.get('title'), f'https://images.nasa.gov/details/{d.get("nasa_id")}', None, th, d.get('media_type'), d.get('date_created'), None, None, 'NASA (PD)',
                     d.get('photographer') or d.get('center'), f'nasa:{d.get("nasa_id")}', None, .8))
    return out


def s_openverse(a, Q):
    r = get(f'https://api.openverse.org/v1/images/?q={q_(a.q)}&page_size={min(a.n, 20)}')
    return [C('openverse', it.get('title'), it.get('foreign_landing_url'), it.get('url'), it.get('thumbnail'), 'image', None, it.get('width'), it.get('height'),
              f'{it.get("license")} {it.get("license_version") or ""}', it.get('creator'), None, it.get('source'), .65) for it in r.get('results', [])]


def s_nara(a, Q):
    key = os.environ.get('NARA_KEY')
    if not key: raise RuntimeError('set NARA_KEY (free key from the National Archives catalog API) to search it')
    r = get(f'https://catalog.archives.gov/api/v2/records/search?q={q_(a.q)}&limit={a.n}' + ('&typeOfMaterials=Moving%20Images' if a.video else ''), headers={'x-api-key': key})
    out = []
    for h in r.get('body', {}).get('hits', {}).get('hits', []):
        rec = h.get('_source', {}).get('record', {}); na = rec.get('naId')
        out.append(C('nara', rec.get('title'), f'https://catalog.archives.gov/id/{na}', None, None, 'video' if a.video else 'image', (rec.get('productionDates') or [{}])[0].get('year'),
                     None, None, 'US National Archives', None, None, None, .95))
    return out


def s_web(a, Q):
    out = []
    for q in Q[:2]:
        page = get(f'https://duckduckgo.com/?q={q_(q)}&iax=images&ia=images', raw=True, headers={'Accept': 'text/html'}).decode('utf-8', 'replace')
        m = re.search(r'vqd=["\']?([\d-]+)', page)
        if not m: raise RuntimeError('web search token not found (the search page changed)')
        r = get('https://duckduckgo.com/i.js?' + urllib.parse.urlencode({'l': 'us-en', 'o': 'json', 'q': q, 'vqd': m[1], 'f': ',,,', 'p': '1'}), headers={'Referer': 'https://duckduckgo.com/'})
        for it in r.get('results', [])[:a.n]:
            out.append(C('web', it.get('title'), it.get('url'), it.get('image'), it.get('thumbnail'), 'image', None, it.get('width'), it.get('height'), None, it.get('source'),
                         f'{it.get("image")} --page {it.get("url")}', urllib.parse.urlparse(it.get('url') or '').netloc, .6))
    return out


YT_CH = ['British Pathé', 'AP Archive', 'Reuters archive', 'Periscope Film', 'CriticalPast', 'Universal Newsreel']


def s_youtube(a, Q):
    exe = shutil.which('yt-dlp')
    cmd = [exe] if exe else [sys.executable, '-m', 'yt_dlp']
    out = []
    for ch in YT_CH[:4]:
        q = f'{a.q} {a.year or ""} {ch}'.strip()
        p = subprocess.run(cmd + [f'ytsearch6:{q}', '--flat-playlist', '-J', '--no-warnings'], capture_output=True, text=True, timeout=90)
        if p.returncode: raise RuntimeError('yt-dlp not available (pip install yt-dlp) or failed: ' + p.stderr.strip()[:120])
        for e in json.loads(p.stdout).get('entries', []):
            out.append(C('youtube', e.get('title'), e.get('url') or f'https://www.youtube.com/watch?v={e.get("id")}', None, (e.get('thumbnails') or [{}])[-1].get('url'), 'video',
                         None, None, None, None, e.get('channel') or e.get('uploader'), f'ytdlp:{e.get("id")}', f'{(e.get("duration") or 0) // 60:.0f} min · {e.get("channel") or ""}',
                         .8 if any(k.lower() in (e.get('channel') or '').lower() for k in ('pathé', 'pathe', 'ap archive', 'reuters', 'periscope', 'criticalpast', 'universal')) else .55))
    return out


SRC = {'wikidata': s_wikidata, 'wikipedia': s_wikipedia, 'commons': s_commons, 'archive': s_archive, 'loc': s_loc, 'news': s_news, 'europeana': s_europeana,
       'smithsonian': s_smithsonian, 'nasa': s_nasa, 'openverse': s_openverse, 'nara': s_nara, 'web': s_web, 'youtube': s_youtube}


# ── ranking ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def queries(a):
    q, y = a.q, (str(a.year) if a.year else '')
    K = {'person': [q, f'{q} photograph', f'{q} {y}'.strip(), f'{q} portrait'], 'place': [q, f'{q} {y}'.strip(), f'{q} historic photograph', f'{q} aerial'],
         'event': [q, f'{q} newsreel', f'{q} {y}'.strip(), f'{q} photograph'], 'document': [q, f'{q} newspaper', f'{q} {y}'.strip()],
         'thing': [q, f'{q} {y}'.strip(), f'{q} photograph']}[a.kind]
    if a.video: K = [q, f'{q} newsreel', f'{q} {y} film'.strip()] + K
    seen, out = set(), []
    for k in K:
        if k.lower() not in seen: seen.add(k.lower()); out.append(k)
    return out


def score(c, a):
    t = (c['title'] + ' ' + (c['note'] or '')).lower(); words = [w for w in re.findall(r"[a-z0-9']+", a.q.lower()) if len(w) > 2]
    m = sum(w in t for w in words) / max(1, len(words))
    s = c['w0'] * (.35 + .65 * m)
    if a.year:
        ys = yr(c['date']) + yr(c['title'])
        if ys: d = min(abs(y - a.year) for y in ys); s *= 1.25 if d <= 1 else 1.1 if d <= 5 else .9 if d <= 15 else .7
    if c['w'] and c['h']: s *= .85 + .15 * min(1, math.log10(max(1, c['w'] * c['h'])) / 6.5)
    if a.video: s *= 1.25 if c['kind'] == 'video' else .7
    c['flags'] = sorted({f for rx, f in FLAGS if re.search(rx, t)})
    if a.year and a.year < 1990 and 'MODERN?' in c['flags']: s *= .8
    for f in ('COLOURISED', 'AI/ENHANCED', 'RE-ENACTMENT', 'DRAMA/FILM?'):
        if f in c['flags']: s *= .55
    c['score'] = round(s, 3); return c


def key(c):
    u = (c.get('file') or c.get('page') or '').split('?')[0].lower()
    return re.sub(r'^https?://(www\.)?', '', u) or c['title'].lower()


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(); ap.add_argument('q'); ap.add_argument('--kind', default='person', choices=['person', 'place', 'event', 'document', 'thing'])
    ap.add_argument('--year', type=int); ap.add_argument('--video', action='store_true', help='films first (newsreels, archive footage)')
    ap.add_argument('--news', action='store_true', help='add newspaper pages of the period (Chronicling America)'); ap.add_argument('--news-only', dest='news_only', action='store_true', help=argparse.SUPPRESS)
    ap.add_argument('--only'); ap.add_argument('--skip', default=''); ap.add_argument('--n', type=int, default=25); ap.add_argument('--top', type=int, default=40)
    ap.add_argument('--sheet', action='store_true', help='fetch the preview thumbnails and tile a numbered contact sheet'); ap.add_argument('--out', default='sourcing')
    a = ap.parse_args()
    names = a.only.split(',') if a.only else [s for s in SRC if s != 'news' or a.news or a.kind in ('event', 'document')]
    if not a.video: names = [s for s in names if s != 'youtube' or a.only]
    names = [s for s in names if s not in a.skip.split(',')]
    Q = queries(a); t0 = time.time(); allc, report = [], {}
    with cf.ThreadPoolExecutor(8) as ex:
        fut = {ex.submit(SRC[s], a, Q): s for s in names}
        for f in cf.as_completed(fut):
            s = fut[f]
            try: r = f.result(); allc += r; report[s] = len(r)
            except Exception as e: report[s] = f'skipped ({type(e).__name__}: {str(e)[:90]})'
    best = {}
    for c in allc:
        score(c, a); k = key(c)
        if k not in best or c['score'] > best[k]['score']: best[k] = c
    R = sorted(best.values(), key=lambda c: -c['score'])[:a.top]
    slug = re.sub(r'[^a-z0-9]+', '-', f'{a.q} {a.year or ""} {"video" if a.video else ""}'.lower()).strip('-')
    os.makedirs(a.out, exist_ok=True)
    json.dump({'query': a.q, 'kind': a.kind, 'year': a.year, 'video': a.video, 'queries': Q, 'sources': report, 'results': R}, open(os.path.join(a.out, slug + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    L = [f'# {a.q}' + (f' ({a.year})' if a.year else '') + f' — {len(R)} candidates', '', 'Sources: ' + ' · '.join(f'{k} {v}' for k, v in sorted(report.items(), key=lambda x: str(x[0]))), '',
         '| # | score | source | kind | title | date | size | flags | page |', '|---|---|---|---|---|---|---|---|---|']
    for i, c in enumerate(R, 1):
        L.append(f'| {i} | {c["score"]} | {c["source"]} | {c["kind"]} | {c["title"][:70].replace("|", "/")} | {c["date"] or ""} | {f"{c["w"]}×{c["h"]}" if c["w"] else ""} | {" ".join(c["flags"])} | {c["page"] or ""} |')
    open(os.path.join(a.out, slug + '.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print(f'{a.q!r} · {a.kind}{" · " + str(a.year) if a.year else ""}{" · video" if a.video else ""} — {len(allc)} found, {len(R)} kept in {time.time() - t0:.1f} s')
    for k, v in sorted(report.items()): print(f'  {k:12} {v}')
    for i, c in enumerate(R, 1):
        print(f'{i:3}. [{c["score"]:.2f}] {c["source"]:10} {c["kind"]:9} {c["title"][:78]}' + (f'  ({c["date"]})' if c['date'] else '') + (f'  {c["w"]}×{c["h"]}' if c['w'] else '') + (f'  ⚠ {" ".join(c["flags"])}' if c['flags'] else ''))
        print(f'      {c["page"]}' + (f'\n      fetch: python -I tools/footage.py fetch {c["fetch"]} --name <name>' if c.get('fetch') else ''))
    if a.sheet: sheet(R, os.path.join(a.out, slug))
    print(f'→ {os.path.join(a.out, slug)}.md / .json' + (f' / _sheet.jpg' if a.sheet else ''))


def sheet(R, base):
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(base + '_thumbs', exist_ok=True); tiles = []
    def one(i_c):
        i, c = i_c
        if not c.get('thumb'): return None
        try:
            b = get(c['thumb'], 20, raw=True); p = os.path.join(base + '_thumbs', f'{i:03d}.jpg'); open(p, 'wb').write(b)
            im = Image.open(p).convert('RGB'); im.thumbnail((300, 220)); return i, c, im
        except Exception: return None
    with cf.ThreadPoolExecutor(8) as ex: tiles = [t for t in ex.map(one, enumerate(R, 1)) if t]
    if not tiles: print('  (no thumbnails)'); return
    cols = 6; rows = math.ceil(len(tiles) / cols); S = Image.new('RGB', (cols * 310, rows * 262), (18, 19, 22)); d = ImageDraw.Draw(S)
    try: F = ImageFont.truetype('arial.ttf', 13)
    except Exception: F = ImageFont.load_default()
    for k, (i, c, im) in enumerate(tiles):
        x, y = (k % cols) * 310 + 5, (k // cols) * 262 + 5; S.paste(im, (x + (300 - im.width) // 2, y + (220 - im.height) // 2))
        d.rectangle([x, y + 222, x + 300, y + 256], fill=(10, 10, 12)); d.text((x + 4, y + 224), f'#{i} {c["source"]} {c["kind"]} {c["date"] or ""}'[:46], fill=(232, 223, 202), font=F)
        d.text((x + 4, y + 240), (c['title'] or '')[:44], fill=(167, 161, 148), font=F)
        if c['flags']: d.text((x + 4, y + 4), ' '.join(c['flags']), fill=(228, 117, 122), font=F)
    S.save(base + '_sheet.jpg', quality=88)


if __name__ == '__main__':
    main()
