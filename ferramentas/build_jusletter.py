#!/usr/bin/env python3
"""Gera o JUSLETTER a partir de conteudo/jusletter/*.md.

status: publicado  -> /jusletter/<slug>/ (no índice, feed e sitemap)
status: rascunho   -> /jusletter/previa/<slug>/ (noindex, fora do índice) para aprovação
"""
import glob, html, json, os, re, sys
from datetime import datetime
from email.utils import format_datetime
from zoneinfo import ZoneInfo
import markdown

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://reisesteves.com.br'
TZ = ZoneInfo('America/Sao_Paulo')
WA = 'https://wa.me/5514988135804?text='
MESES = ['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro']

def parse(path):
    raw = open(path, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n(.*)', raw, re.S)
    meta = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(':')
        meta[k.strip()] = v.strip()
    meta['body_md'] = m.group(2).strip()
    meta['sources_list'] = [tuple(s.strip().split('|', 1)) for s in meta.get('sources', '').split(';') if '|' in s]
    meta['dt'] = datetime.fromisoformat(f"{meta['date']}T{meta.get('time','08:00')}").replace(tzinfo=TZ)
    words = len(re.findall(r'\w+', meta['body_md']))
    meta['minutes'] = max(1, round(words / 200))
    return meta

def img_for(slug):
    rel = f'/img/jusletter/{slug}.jpg'
    return rel if os.path.exists(os.path.join(ROOT, rel.strip('/'))) else None

def thumb_for(slug):
    """Miniatura 720x405 em WebP para cards (gerada a partir da capa, se faltar)."""
    src = img_for(slug)
    if not src:
        return None
    rel = f'/img/jusletter/thumb/{slug}.webp'
    full = os.path.join(ROOT, rel.strip('/'))
    if not os.path.exists(full) or os.path.getmtime(full) < os.path.getmtime(os.path.join(ROOT, src.strip('/'))):
        from PIL import Image
        os.makedirs(os.path.dirname(full), exist_ok=True)
        Image.open(os.path.join(ROOT, src.strip('/'))).convert('RGB').resize((720, 405), Image.LANCZOS).save(full, quality=78, method=6)
    return rel

def data_br(dt):
    return f"{dt.day} de {MESES[dt.month-1]} de {dt.year}"

def chrome():
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    header = idx[idx.index('<header class="top">'):idx.index('</header>') + 9]
    header = header.replace('href="#', 'href="/#').replace('href="https://blog.reisesteves.com.br"', 'href="/jusletter/"')
    footer = idx[idx.index('<footer class="foot">'):idx.index('</footer>') + 9]
    return header, footer

def head(title, desc, url, extra='', robots='index, follow', og_type='website', image=None):
    return f'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta name="robots" content="{robots}">
<meta name="theme-color" content="#0A1426">
<link rel="canonical" href="{url}">
<link rel="alternate" type="application/rss+xml" title="JUSLETTER" href="{SITE}/jusletter/feed.xml">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Reis Esteves Advogados">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="pt_BR">
{(f'<meta property="og:image" content="{SITE}{image}">\n<meta property="og:image:width" content="1600">\n<meta property="og:image:height" content="900">\n<meta name="twitter:card" content="summary_large_image">') if image else ''}
<link rel="preload" href="/fonts/bricolage.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/styles.css">
{extra}
</head>
<body>
<a class="skip" href="#conteudo">Pular para o conteúdo</a>
'''

AUTHOR = ('Reis Esteves Advogados · <a class="link" href="/socios/murilo-carvalho-esteves/">Dr. Murilo Carvalho Esteves</a> (OAB/SP 379.705) e '
          '<a class="link" href="/socios/guilherme-weckwerth-dos-reis-moraes/">Dr. Guilherme Weckwerth dos Reis Moraes</a> (OAB/SP 353.092)')

AREAS = {
    'Recuperação de contas': ('/recuperacao-de-contas/', 'Recuperação de contas'),
    'Criadores de conteúdo': ('/criadores-de-conteudo/', 'Criadores de conteúdo'),
    'Crianças e adolescentes online': ('/criadores-de-conteudo/', 'Criadores de conteúdo'),
    'E-commerce e marketplaces': ('/ecommerce-e-marketplaces/', 'E-commerce e marketplaces'),
    'Golpes digitais': ('/direito-digital/', 'Direito digital e golpes'),
    'Golpes digitais e Pix': ('/direito-digital/', 'Direito digital e golpes'),
    'Proteção de dados': ('/direito-digital/', 'Direito digital e golpes'),
    'Big techs e regulação': ('/direito-digital/', 'Direito digital e golpes'),
    'Empresas e patrimônio': ('/empresas-e-patrimonio/', 'Empresas e patrimônio'),
    'Direito trabalhista': ('/empresas-e-patrimonio/', 'Empresas e patrimônio'),
    'Médicos e clínicas': ('/clinicas-medicas/', 'Setor 360° para clínicas médicas'),
    'Direito do consumidor': ('/outras-areas/', 'Família, criminal, bancário, consumidor e previdenciário'),
    'Direito previdenciário': ('/outras-areas/', 'Família, criminal, bancário, consumidor e previdenciário'),
    'Responsabilidade civil': ('/outras-areas/', 'Família, criminal, bancário, consumidor e previdenciário'),
    'Família e sucessões': ('/outras-areas/', 'Família, criminal, bancário, consumidor e previdenciário'),
}

def area_link(cat):
    a = AREAS.get(cat)
    return f'<p class="post__area">Saiba como o escritório atua em <a class="link" href="{a[0]}">{html.escape(a[1])}</a>.</p>' if a else ''

def update_llms(posts):
    path = os.path.join(ROOT, 'llms.txt')
    t = open(path, encoding='utf-8').read()
    lst = ''.join(f'- [{p["title"]}]({SITE}/jusletter/{p["slug"]}/): {p["summary"]}\n' for p in posts[:40])
    block = '<!--JL-LLMS-->\n## Artigos recentes do JUSLETTER\n' + lst + '<!--/JL-LLMS-->'
    if '<!--JL-LLMS-->' in t:
        t = re.sub(r'<!--JL-LLMS-->.*?<!--/JL-LLMS-->', lambda m: block, t, flags=re.S)
    else:
        t = t.rstrip('\n') + '\n\n' + block + '\n'
    open(path, 'w', encoding='utf-8').write(t)

def render_post(p, header, footer, others, preview=False):
    path = f"/jusletter/previa/{p['slug']}/" if preview else f"/jusletter/{p['slug']}/"
    img = img_for(p['slug'])
    url = SITE + path
    body = markdown.markdown(p['body_md'], extensions=['extra', 'sane_lists'])
    body = body.replace('<blockquote>', '<aside class="comment">').replace('</blockquote>', '</aside>')
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": p['title'],
          "description": p['summary'], "datePublished": p['dt'].isoformat(), "dateModified": p['dt'].isoformat(),
          "inLanguage": "pt-BR", "mainEntityOfPage": url, **({"image": SITE + img} if img else {}), "articleSection": p['category'],
          "author": [{"@type": "Person", "@id": SITE + "/#murilo-esteves", "name": "Murilo Carvalho Esteves", "jobTitle": "Advogado", "identifier": "OAB/SP 379.705", "url": SITE + "/socios/murilo-carvalho-esteves/"},
                     {"@type": "Person", "@id": SITE + "/#guilherme-moraes", "name": "Guilherme Weckwerth dos Reis Moraes", "jobTitle": "Advogado", "identifier": "OAB/SP 353.092", "url": SITE + "/socios/guilherme-weckwerth-dos-reis-moraes/"}],
          "publisher": {"@type": "LegalService", "@id": SITE + "/#escritorio", "name": "Reis Esteves Advogados", "url": SITE + '/'}}
    srcs = ''.join(f'<li><a href="{html.escape(u)}" target="_blank" rel="noopener nofollow">{html.escape(n)}</a></li>' for n, u in p['sources_list'])
    rel = ''.join(f'<li><a href="/jusletter/{o["slug"]}/"><span>{html.escape(o["category"])}</span>{html.escape(o["title"])}</a></li>' for o in others[:3])
    banner = '<div class="draft-banner">Prévia para aprovação. Esta página não aparece no Google nem no JUSLETTER até ser aprovada.</div>' if preview else ''
    share = f'https://wa.me/?text={html.escape(p["title"])}%20{url}'
    wa = WA + 'Ol%C3%A1%2C%20li%20um%20artigo%20do%20JUSLETTER%20e%20gostaria%20de%20falar%20com%20um%20advogado.'
    return head(f"{p['title']} | JUSLETTER", p['summary'], url,
                f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>',
                robots='noindex, nofollow' if preview else 'index, follow, max-image-preview:large', og_type='article', image=img) + f'''{banner}{header}
<main id="conteudo">
  <article class="post">
    <header class="post__head">
      <div class="wrap post__wrap">
        <p class="post__meta"><a href="/jusletter/">JUSLETTER</a><span>{html.escape(p['category'])}</span><span>{html.escape(p['type'])}</span></p>
        <h1>{html.escape(p['title'])}</h1>
        <p class="post__summary">{html.escape(p['summary'])}</p>
        <p class="post__byline"><time datetime="{p['dt'].isoformat()}">{data_br(p['dt'])}</time> · {p['minutes']} min de leitura</p>
      </div>
    </header>
    {f'<figure class="post__cover wrap post__wrap"><img src="{img}" width="1600" height="900" alt="{html.escape(p["title"])}"></figure>' if img else ''}
    <div class="wrap post__wrap post__body">
      {body}
      <section class="post__sources"><h2>Fontes</h2><ul>{srcs}</ul></section>
      <p class="post__author">Por {AUTHOR}.</p>
      {area_link(p['category'])}
      <div class="post__cta">
        <p><strong>Esse assunto afeta você ou a sua empresa?</strong> Conte o que aconteceu e a equipe indica os próximos passos.</p>
        <a class="btn btn--bronze" href="{wa}" target="_blank" rel="noopener">Fale com um advogado</a>
        <a class="link" href="{share}" target="_blank" rel="noopener">Compartilhar no WhatsApp</a>
      </div>
      <p class="art__note">Conteúdo informativo, conforme o Provimento 205/2021 do CFOAB. Não substitui a análise de um advogado sobre o seu caso.</p>
    </div>
  </article>
  {'<section class="more"><div class="wrap"><h2>Leia também</h2><ul class="more__list">' + rel + '</ul></div></section>' if rel and not preview else ''}
</main>
{footer}
</body>
</html>
'''

def render_index(posts, header, footer):
    lead, rest = posts[0], posts[1:]
    cards = ''.join(f'''<li class="card"><a href="/jusletter/{p['slug']}/">{('<img class="card__img" src="' + thumb_for(p['slug']) + '" width="720" height="405" loading="lazy" decoding="async" alt="">') if img_for(p['slug']) else ''}<p class="card__meta"><span>{html.escape(p['category'])}</span><span>{html.escape(p['type'])}</span></p><h3>{html.escape(p['title'])}</h3><p>{html.escape(p['summary'])}</p><p class="card__date"><time datetime="{p['dt'].isoformat()}">{data_br(p['dt'])}</time> · {p['minutes']} min</p></a></li>''' for p in rest)
    cats = sorted({p['category'] for p in posts})
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": "JUSLETTER", "url": SITE + '/jusletter/',
          "publisher": {"@type": "LegalService", "name": "Reis Esteves Advogados"}}
    return head('JUSLETTER | Notícias de direito e tecnologia comentadas pela Reis Esteves',
                'Notícias de tecnologia, redes sociais e direito, comentadas todos os dias pela Reis Esteves Advogados: o que aconteceu, o que a lei diz e o que ainda está em debate.',
                SITE + '/jusletter/', f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>') + f'''{header}
<main id="conteudo">
  <section class="jl-hero">
    <div class="wrap">
      <h1>JUSLETTER</h1>
      <p>Notícias de tecnologia, redes sociais e direito, comentadas pela Reis Esteves Advogados. O que aconteceu, o que a lei diz e o que ainda está em debate.</p>
      <p class="jl-cats">{''.join(f'<span>{html.escape(c)}</span>' for c in cats)}</p>
    </div>
  </section>
  <section class="jl-lead">
    <div class="wrap">
      <a href="/jusletter/{lead['slug']}/" class="jl-lead__link{' jl-lead__link--img' if img_for(lead['slug']) else ''}">{('<img class="jl-lead__img" src="' + img_for(lead['slug']) + '" width="1600" height="900" fetchpriority="high" alt="">') if img_for(lead['slug']) else ''}<div>
        <p class="card__meta"><span>{html.escape(lead['category'])}</span><span>{html.escape(lead['type'])}</span></p>
        <h2>{html.escape(lead['title'])}</h2>
        <p>{html.escape(lead['summary'])}</p>
        <p class="card__date"><time datetime="{lead['dt'].isoformat()}">{data_br(lead['dt'])}</time> · {lead['minutes']} min</p>
      </div></a>
    </div>
  </section>
  {'<section class="jl-list"><div class="wrap"><h2>Últimas</h2><ul class="cards">' + cards + '</ul></div></section>' if cards else ''}
  <section class="jl-follow">
    <div class="wrap"><p>Receba os comentários do JUSLETTER também no Instagram e no Jusbrasil.</p>
    <p><a class="link" href="https://www.instagram.com/reisestevesadvogados/">Instagram</a> &nbsp; <a class="link" href="https://estevesadvogados-bauru1581.jusbrasil.com.br/publicacoes">Jusbrasil</a> &nbsp; <a class="link" href="/jusletter/feed.xml">RSS</a></p></div>
  </section>
</main>
{footer}
</body>
</html>
'''

def render_feed(posts):
    items = ''.join(f'''<item><title>{html.escape(p['title'])}</title><link>{SITE}/jusletter/{p['slug']}/</link><guid>{SITE}/jusletter/{p['slug']}/</guid><pubDate>{format_datetime(p['dt'])}</pubDate><category>{html.escape(p['category'])}</category><description>{html.escape(p['summary'])}</description></item>''' for p in posts[:30])
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>JUSLETTER | Reis Esteves Advogados</title><link>{SITE}/jusletter/</link><description>Notícias de direito e tecnologia comentadas.</description><language>pt-br</language>{items}</channel></rss>\n'

def update_sitemap(posts):
    path = os.path.join(ROOT, 'sitemap.xml')
    sm = open(path, encoding='utf-8').read()
    sm = re.sub(r'  <url><loc>https://reisesteves.com.br/jusletter/[^<]*</loc>(<lastmod>[^<]*</lastmod>)?</url>\n', '', sm)
    add = '' if not posts else f'  <url><loc>{SITE}/jusletter/</loc></url>\n' + ''.join(
        f'  <url><loc>{SITE}/jusletter/{p["slug"]}/</loc><lastmod>{p["date"]}</lastmod></url>\n' for p in posts)
    sm = sm.replace('</urlset>', add + '</urlset>')
    open(path, 'w', encoding='utf-8').write(sm)

def write(rel, text):
    full = os.path.join(ROOT, rel.strip('/'), 'index.html') if not rel.endswith('.xml') else os.path.join(ROOT, rel.strip('/'))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w', encoding='utf-8').write(text)

def main():
    header, footer = chrome()
    allp = sorted((parse(f) for f in glob.glob(os.path.join(ROOT, 'conteudo/jusletter/*.md'))), key=lambda p: p['dt'], reverse=True)
    pub = [p for p in allp if p.get('status') == 'publicado']
    drafts = [p for p in allp if p.get('status') != 'publicado']
    import shutil
    shutil.rmtree(os.path.join(ROOT, 'jusletter'), ignore_errors=True)
    for p in pub:
        write(f"/jusletter/{p['slug']}/", render_post(p, header, footer, [o for o in pub if o is not p]))
    for p in drafts:
        write(f"/jusletter/previa/{p['slug']}/", render_post(p, header, footer, [], preview=True))
    if pub:
        write('/jusletter/', render_index(pub, header, footer))
        write('/jusletter/feed.xml', render_feed(pub))
    update_sitemap(pub)
    update_llms(pub)
    autor = ''.join(f'<li><a class="link" href="/jusletter/{p["slug"]}/">{html.escape(p["title"])}</a></li>' for p in pub[:6])
    for sp in glob.glob(os.path.join(ROOT, 'socios/*/index.html')):
        t = open(sp, encoding='utf-8').read()
        t = re.sub(r'<!--JL-AUTOR-->.*?<!--/JL-AUTOR-->', lambda m: '<!--JL-AUTOR-->' + autor + '<!--/JL-AUTOR-->', t, flags=re.S)
        open(sp, 'w', encoding='utf-8').write(t)
    hp = os.path.join(ROOT, 'index.html'); h = open(hp, encoding='utf-8').read()
    latest = ''.join(f'<li class="hl"><a href="/jusletter/{p["slug"]}/">' + (f'<img src="{thumb_for(p["slug"])}" width="720" height="405" loading="lazy" decoding="async" alt="">' if img_for(p['slug']) else '') + f'<span class="hl__meta">{html.escape(p["category"])} · {data_br(p["dt"])}</span><strong>{html.escape(p["title"])}</strong></a></li>' for p in pub[:3])
    h = re.sub(r'<!--JL-LATEST-->.*?<!--/JL-LATEST-->', '<!--JL-LATEST-->' + latest + '<!--/JL-LATEST-->', h, flags=re.S)
    open(hp, 'w', encoding='utf-8').write(h)
    print(f'publicados: {len(pub)}  rascunhos: {len(drafts)}')
    for p in drafts:
        print(f'  prévia: {SITE}/jusletter/previa/{p["slug"]}/')

if __name__ == '__main__':
    main()
