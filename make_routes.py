#!/usr/bin/env python3
"""Give every address a real file, so opening or reloading it works on any static host.
Run after every publish (after build_pages.py):  python3 make_routes.py"""
import json, os, re, html, datetime

SITE = 'https://kritzaar.online'
read = lambda f: open(f, encoding='utf-8').read()
def write(f, s):
    os.makedirs(os.path.dirname(f) or '.', exist_ok=True)
    open(f, 'w', encoding='utf-8').write(s)
def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', str(s or '').lower().strip()).strip('-')[:80]

app = read('index.html')
meta = json.loads(read('pages.json'))
urls = [SITE + '/', SITE + '/about']

def page(path, title, desc, extra='', index=True):
    url = SITE + path
    t, d = html.escape(title), html.escape(desc)
    s = app
    s = re.sub(r'<title>.*?</title>', lambda m: f'<title>{t}</title>', s, count=1, flags=re.S)
    s = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m[1] + url, s, count=1)
    for key, val in (('description', d), ('twitter:title', t), ('twitter:description', d),
                     ('og:title', t), ('og:description', d), ('og:url', url)):
        s = re.sub(rf'(<meta (?:name|property)="{key}" content=")[^"]*', lambda m: m[1] + val, s, count=1)
    if not index:
        s = s.replace('content="index,follow,', 'content="noindex,follow,', 1)
    if extra:
        s = s.replace('</body>', f'<noscript data-route>{extra}</noscript>\n</body>', 1)
    write(path.lstrip('/') + '.html', s)
    if index:
        urls.append(url)

def cards(node, parts=()):
    yield parts, node
    for key, child in (node.get('subsections') or {}).items():
        yield from cards(child, parts + (key,))

for sid, info in meta['pages'].items():
    name = {'fun': 'games', 'coolstuff': 'apps'}.get(sid, sid)
    old = info['file']
    new = name + '.html'
    src = read(new if os.path.exists(new) and 'data-route' in read(new) else old)
    title = html.unescape(re.search(r'<title>(.*?)</title>', src, re.S)[1])
    desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)', src)[1])
    # Keep the readable text of the earlier simple page for crawlers without JavaScript.
    kept = re.search(r'<noscript data-route>(.*?)</noscript>', src, re.S) or re.search(r'<main>(.*?)</main>', src, re.S)
    text = kept[1] if kept else ''
    text = re.sub(r'<p><a class="btn".*?</p>', '', text)
    text = re.sub(r'href="/?([a-z-]+)\.html"', lambda m: 'href="/%s"' % {'cool-stuff': 'apps', 'index': ''}.get(m[1], m[1]), text)
    page('/' + name, title, desc, text)
    if old != name + '.html':   # e.g. cool-stuff.html now points to /apps
        write(old, f'<!DOCTYPE html><meta charset="UTF-8"><title>{html.escape(title)}</title>'
                   f'<link rel="canonical" href="{SITE}/{name}"><meta http-equiv="refresh" content="0; url=/{name}">'
                   f'<noscript data-route>{text}</noscript><a href="/{name}">{info["label"]}</a>\n')
    # earlier address /section/<id> -> short address
    write(f'section/{sid}.html', f'<!DOCTYPE html><meta charset="UTF-8"><meta name="robots" content="noindex">'
          f'<meta http-equiv="refresh" content="0; url=/{name}"><a href="/{name}">{info["label"]}</a>\n')
    data_file = sid + '.json'
    if not os.path.exists(data_file):
        continue
    for parts, node in cards(json.loads(read(data_file))):
        if parts:
            page('/' + '/'.join((name,) + parts), f'{node.get("label", parts[-1])} – {info["label"]} | KRITZAAR', desc, index=False)
        for i, c in enumerate(node.get('cards') or []):
            slug = slugify(c.get('slug') or c.get('title')) or f'article-{i}'
            label = (c.get('title') or slug).strip()
            soon = label.lower().replace('_', ' ') in ('coming soon', 'will be soon')
            for kind in ('article', 'game'):
                if kind == 'game' and not c.get('url'):
                    continue
                main = 'game' if c.get('url') else 'article'
                page(f'/{kind}/{sid}/{slug}', f'{label} | KRITZAAR', f'{label} – {info["label"]} on KRITZAAR.',
                     index=(kind == main and not soon))

page('/saved', 'Saved | KRITZAAR', 'Your saved items on KRITZAAR.', index=False)

today = datetime.date.today().isoformat()
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + ''.join(f'  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n' for u in dict.fromkeys(urls)) + '</urlset>\n')
print(len(set(urls)), 'indexable addresses written')
