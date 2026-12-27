---
name: lista-de-cenas-reel
description: Converte um roteiro aprovado em lista de cenas, segundo a segundo, para o Reel em camadas da Reis Esteves (janela escura dentro de um monitor, texto palavra por palavra, recortes e figurinhas), com a lista de materiais e o JSON para o gerador ferramentas/make_reel.py. Use depois de roteiro-caso-real ou quando houver uma narração gravada para montar.
---

# Lista de cenas do Reel em camadas

## A gramática visual (referência que o Dr. Murilo aprovou)
- **Camadas:** ambiente real (mesa/monitor do escritório) → monitor → janela vertical escura → conteúdo. A câmera "entra" no monitor depois do gancho.
- **Texto pequeno** no terço superior da janela, muito espaço vazio, palavras entrando **uma a uma no ritmo da voz**; uma palavra por frase em itálico serifado dourado.
- **Um recorte por frase**, que entra e sai em menos de 1 s: figurinha do Dr. Murilo sem fundo, cartões inclinados, comprovantes, balões de WhatsApp, chip, martelo, carimbo, relógio, contador.
- **Quebra de moldura:** de vez em quando um objeto sai dos limites da janela.
- **Prova:** mural de miniaturas, contador ou documento real (decisão) em destaque.
- **Final:** tela escura, CTA com a palavra sublinhada, repetida fixa embaixo, fora da janela.

## Passos
1. **Tempo:** se houver narração gravada, marque o início de cada fala (em segundos). Sem narração, estime 2,6 palavras por segundo.
2. **Cena por fala:** para cada linha do roteiro, defina: início-fim, palavras que aparecem (e a em itálico), o recorte, como ele entra (desliza, cai, gira, carimba) e se sai da janela.
3. **Ritmo:** nenhuma cena parada por mais de 1,5 s sem movimento; um corte seco de silêncio (0,4 s) antes de cada novo gancho.
4. **Áudio:** narração do Dr. Murilo em primeiro plano; música só no app (áudio em alta), por isso o arquivo pode sair sem trilha.
5. **Zonas seguras do Reels:** nada importante nos 250 px de baixo nem na faixa direita dos ícones (cerca de 140 px).

## Materiais (liste o que falta)
- Gancho de 3 a 5 s (celular na vertical).
- Narração gravada (lugar silencioso, pausas curtas).
- 3 a 5 fotos do Dr. Murilo (meio corpo, gestos: apontando, braços cruzados, olhando o celular) para recortar.
- Foto ou vídeo curto da mesa/monitor do escritório (ambiente).
- Prints ou documentos públicos citados (decisão, notícia).

## Formato da resposta
1. Tabela: **Tempo · Fala · Palavras na tela · Recorte · Movimento · Sai da janela?**
2. Lista de materiais, marcando o que já existe em `img/fontes/`.
3. JSON para `python3 ferramentas/make_reel.py conteudo/redes/reels/AAAA-MM-DD-slug.json` (campos: `foto`, `cenas` com `dur`, `tam`, `linhas` com *itálico*, `itens`, `foto` true/false, `cta`). Gere prévias de quadros (`make_reel.py cfg.json 1.5 10 20`) e confira antes do render final.
4. Antes de publicar: skill `checagem-oab` e aprovação do Dr. Murilo.
