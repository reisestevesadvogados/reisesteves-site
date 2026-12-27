---
name: estilo-reis-esteves
description: Trava o padrão visual da Reis Esteves Advogados em qualquer peça (Reel, story, carrossel, capa do JUSLETTER, post do Google): paleta, fontes, composição, fotos, rodapé com OABs e aviso informativo. Use sempre que for criar ou revisar uma arte ou vídeo do escritório.
---

# Estilo Reis Esteves (style lock)

## Paleta (não inventar cores)
- Azul-noite `#0E1626` (fundos, cartões; pode ter 90% de opacidade sobre foto)
- Dourado `#C9A268` (destaques, palavra em itálico, selos, sublinhados)
- Branco `#FFFFFF` (texto principal)
- Neutros: branco a 70–85% de opacidade para textos secundários.

## Tipografia
- **Inter Display** (SemiBold para títulos e falas; Regular/Medium para textos de apoio).
- **Instrument Serif Itálico** só para a palavra de destaque de cada frase, em dourado, cerca de 18% maior que o texto ao lado.
- No máximo uma palavra em itálico por frase. Nunca caixa alta em frases inteiras; selos curtos em caixa alta com espaçamento (ex.: "JUSLETTER · DIREITO DO CONSUMIDOR").

## Composição
- Feed 1080x1350 (4:5) · Stories/Reels/TikTok 1080x1920 · capa do site e do Google 1600x900 (nunca usar a capa horizontal no Instagram).
- Margens de 84 px; nas peças verticais, texto importante entre 300 e 1500 px de altura.
- Cartão azul-noite com cantos de 28 a 44 px; selo "Leia a legenda" ou CTA em pílula dourada.
- Muito respiro: se houver dúvida, menos texto.

## Fotos
- Relação direta com o tema; de preferência inédita no JUSLETTER (`ferramentas/imagens.json`).
- Ordem: `img/fontes/` (fotos reais ou de IA aprovadas pelo Dr. Murilo) → banco gratuito com crédito em `img/fontes/creditos.txt` → pedir ao Dr. Murilo.
- Imagem de IA: registrar em `img/fontes/ia.txt` e publicar com `is_ai_generated: true`.
- Nunca logotipo ou marca real de empresa associada a algo negativo; nunca foto de figura pública baixada da internet.
- O título não pode cobrir o ponto principal da foto (rostos, objeto central); ajustar `ig_focus`.

## Rodapé obrigatório
- Logo branco centralizado.
- "Dr. Murilo Carvalho Esteves, OAB/SP 379.705 | Dr. Guilherme Weckwerth dos Reis Moraes, OAB/SP 353.092"
- "Conteúdo informativo. Cada caso exige análise individual." (nos vídeos, na tela final; nos casos reais, junto de "Caso público. Fonte: …").

## Verificação
Abra a peça renderizada (folha lado a lado reduzida) e confira: legibilidade, foco da foto, zonas seguras, rodapé, cores e fontes exatamente como acima. Ferramentas do repositório: `make_covers.py`, `make_instagram.py`, `make_carrossel.py`, `make_reel.py`.
