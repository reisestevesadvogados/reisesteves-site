"""Gera as páginas dos sócios em /socios/<slug>/ a partir de conteudo/socios.json.

Usa o cabeçalho e o rodapé de outras-areas/index.html. A lista de artigos do JUSLETTER
de cada página fica entre <!--JL-AUTOR--> e é atualizada por build_jusletter.py.
"""
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://reisesteves.com.br'
E = html.escape

def chrome():
    t = open(os.path.join(ROOT, 'outras-areas/index.html'), encoding='utf-8').read()
    header = t[t.index('<header class="top">'):t.index('</header>') + len('</header>')]
    footer = t[t.index('<footer class="foot">'):t.index('</footer>') + len('</footer>')]
    return header, footer

def page(s, outro, header, footer):
    url = f"{SITE}/socios/{s['slug']}/"
    img = f"/img/socios/{s['slug']}.jpg"
    title = f"{s['nome_curto']} | Advogado em Bauru/SP | Reis Esteves Advogados"
    desc = s['descricao']
    person = {"@type": "Person", "@id": f"{SITE}/#{s['id']}", "name": s['nome'], "jobTitle": "Advogado e sócio",
              "identifier": s['oab'], "url": url, "image": SITE + img, "description": desc,
              "alumniOf": {"@type": "CollegeOrUniversity", "name": "Instituição Toledo de Ensino (ITE)", "address": "Bauru/SP"},
              "knowsAbout": s['areas'], "worksFor": {"@id": SITE + "/#escritorio"}}
    if s.get('sameAs'): person['sameAs'] = s['sameAs']
    ld = [{"@context": "https://schema.org", "@type": "ProfilePage", "url": url, "mainEntity": person},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Início", "item": SITE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Sócios", "item": SITE + "/#socios"},
              {"@type": "ListItem", "position": 3, "name": s['nome_curto'], "item": url}]}]
    wa = 'https://wa.me/5514988135804?text=' + 'Ol%C3%A1%2C%20vim%20pelo%20site%20e%20gostaria%20de%20falar%20com%20um%20advogado.'
    trajetoria = ''.join(f'<p>{E(p)}</p>' for p in s['trajetoria'])
    formacao = ''.join(f'<li>{E(x)}</li>' for x in s['formacao'])
    areas = ''.join(f'<li>{E(x)}</li>' for x in s['areas_texto'])
    return f'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="theme-color" content="#0A1426">
<link rel="canonical" href="{url}">
<meta property="og:type" content="profile">
<meta property="og:site_name" content="Reis Esteves Advogados">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}{img}">
<meta property="og:locale" content="pt_BR">
<link rel="preload" href="/fonts/bricolage.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/styles.css">
''' + ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in ld) + f'''</head>
<body>
<a class="skip" href="#conteudo">Pular para o conteúdo</a>
{header}
<main id="conteudo">
  <section class="phero">
    <div class="wrap">
      <nav class="crumbs" aria-label="Você está em"><a href="/">Início</a><span aria-hidden="true">/</span><a href="/#socios">Sócios</a><span aria-hidden="true">/</span><span>{E(s['nome_curto'])}</span></nav>
      <h1>{E(s['nome'])}</h1>
      <p class="phero__answer">{E(s['lead'])}</p>
      <p class="socio__oab">{E(s['oab'])}</p>
    </div>
  </section>
  <article class="art">
    <div class="wrap art__grid">
      <div class="art__body">
        <img class="socio__photo" src="/img/socios/{s['slug']}.webp" width="960" height="1200" alt="{E(s['nome'])}, advogado e sócio da Reis Esteves Advogados">
        <section class="art__sec"><h2>Trajetória</h2>{trajetoria}</section>
        <section class="art__sec"><h2>Formação</h2><ul>{formacao}</ul></section>
        <section class="art__sec"><h2>Áreas de atuação</h2><ul>{areas}</ul></section>
        <section class="art__sec"><h2>O escritório</h2><p>Os sócios Dr. Murilo Carvalho Esteves e Dr. Guilherme Weckwerth dos Reis Moraes estruturaram a Reis Esteves Advogados como um hub jurídico 360°, com equipe para as diversas áreas do direito, atendimento em todo o território nacional e forte atuação no ambiente digital. A proposta é unir a experiência de cada um na advocacia tradicional às novas demandas do direito digital e do direito de influência.</p><p>Conheça também o sócio <a class="link" href="/socios/{outro['slug']}/">{E(outro['nome'])}</a>.</p></section>
        <section class="art__sec"><h2>Artigos no JUSLETTER</h2><ul><!--JL-AUTOR--><!--/JL-AUTOR--></ul><p><a class="link" href="/jusletter/">Ver todos os artigos</a></p></section>
        <p class="art__note">Conteúdo informativo, conforme o Provimento 205/2021 do CFOAB. Cada caso depende dos fatos e documentos apresentados e não há promessa de resultado.</p>
      </div>
      <aside class="art__side">
        <div class="side__box">
          <p class="side__title">Fale com o escritório</p>
          <p>Conte o que aconteceu pelo WhatsApp. A equipe indica os próximos passos e quais documentos são necessários.</p>
          <a class="btn btn--bronze" href="{wa}" target="_blank" rel="noopener">Falar pelo WhatsApp</a>
          {''.join(f'<p class="side__small"><a href="{E(u)}" target="_blank" rel="noopener me">Perfil no LinkedIn</a></p>' for u in s.get('sameAs', []))}
          <p class="side__small">Já é cliente? <a href="https://wa.me/5514991643403" target="_blank" rel="noopener">(14) 99164-3403</a></p>
        </div>
      </aside>
    </div>
  </article>
</main>
{footer}
</body>
</html>
'''

def main():
    socios = json.load(open(os.path.join(ROOT, 'conteudo/socios.json'), encoding='utf-8'))
    header, footer = chrome()
    for i, s in enumerate(socios):
        out = os.path.join(ROOT, 'socios', s['slug'], 'index.html')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        old = open(out, encoding='utf-8').read() if os.path.exists(out) else ''
        new = page(s, socios[1 - i], header, footer)
        m = re.search(r'<!--JL-AUTOR-->.*?<!--/JL-AUTOR-->', old, re.S)
        if m: new = new.replace('<!--JL-AUTOR--><!--/JL-AUTOR-->', m.group(0))
        open(out, 'w', encoding='utf-8').write(new)
    print('sócios:', len(socios))

if __name__ == '__main__':
    main()
