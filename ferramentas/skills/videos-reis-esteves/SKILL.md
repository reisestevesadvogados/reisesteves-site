---
name: videos-reis-esteves
description: Produz os Reels e TikToks da Reis Esteves Advogados do começo ao fim - escolha do episódio das séries (Arquivo Digital, Invasão, Briga de Gigantes, Bateu o Ponto, Laços de Família, Perfil em Risco), checagem dos fatos, roteiro com ritmo, lista de imagens com prompts, recortes, montagem em camadas sincronizada com a narração do Dr. Murilo, exportação e publicação após aprovação. Use em qualquer pedido sobre vídeos, Reels, episódios, roteiros para gravar ou imagens para vídeo do escritório.
---

# Vídeos da Reis Esteves (Reels e TikTok)

## Regras que nunca mudam
1. **Crédito só com confirmação.** Antes de usar qualquer ferramenta que gaste crédito ou dinheiro (ElevenLabs, Canva, geração de imagem ou vídeo, impulsionamento), diga em uma frase **o que** vai usar, **quanto** custa e **para quê**, e espere o "sim" do Dr. Murilo. Sem resposta, não use.
2. **Nada é publicado sem aprovação** do Dr. Murilo, nesta conversa.
3. **Só casos públicos**, com fonte conferida e dita na tela. Nunca casos de clientes. Suspeito é "suspeito", investigado é "investigado".
4. Calibragem OAB pela skill `checagem-oab` (perto da linha, quem decide é o Dr. Murilo).
5. Português do Brasil; 360° com o símbolo de grau.

## Onde está tudo
- Repositório: `reisestevesadvogados/reisesteves-site` (adicione com add_repo, acesso push, e clone). Branch main.
- Plano das séries e episódios: doc "Plano de audiência e produtos jurídicos da Reis Esteves" (https://claude.ai/artifact/93e8YRiB8wSqrgB5vJdeTu).
- Situação de cada episódio: `conteudo/redes/reels/STATUS.md` (leia primeiro e atualize ao fim de cada etapa).
- Gerador: `ferramentas/make_reel2.py` (camadas, palavra por palavra, recortes, cenas, contadores, carimbos, checklist). Sincronia: `ferramentas/sincroniza_narracao.py`.
- Imagens: `img/fontes/<episodio>/` (cenas em .jpg; recortes em .png sem fundo). Toda imagem de IA vai em `img/fontes/ia.txt`.
- Saída: `img/redes/reels/<nome>.mp4`. Configuração do vídeo: `conteudo/redes/reels/<nome>.json`.
- Dependências: `pip install --break-system-packages rembg onnxruntime` (recorte de fundo; o modelo baixa sozinho).

## A estética (aprovada pelo Dr. Murilo)
Referência: vídeos em camadas do @duducrespo_. Ambiente real (corredor de servidores, mesa) → monitor → janela escura → conteúdo. Texto pequeno no terço de cima, palavras entrando uma a uma no ritmo da voz, uma palavra por frase em itálico serifado dourado. Um recorte ou cena por frase. Paleta azul-noite `#0E1626`, dourado `#C9A268`, branco; fontes Inter Display e Instrument Serif Itálico (skill `estilo-reis-esteves`). Fecha com "comenta PALAVRA", fontes do caso, OABs e "Casos reais, explicados. @reisestevesadvogados".

## O ritmo (o que faz o vídeo prender)
- Gancho de 2 a 3 s com paradoxo ou cena tensa; legenda fixa curta.
- **Uma mudança na tela a cada 1 a 2 s.** Frases de 2 a 9 palavras, no presente ("sai de um bar", "se aproxima").
- Três velocidades: começo lento e misterioso; meio acelerando (números subindo, riser); **meio segundo de silêncio** antes do ponto alto; depois a lição em lista de três.
- Novo gancho a cada 7 a 8 s ("Mas o detalhe é outro.", "Repara.").
- Final que retoma a primeira cena (estimula assistir de novo). Duração de 40 a 50 s.

## Etapas
1. **Episódio:** leia `STATUS.md` e o doc do plano. Sem pedido específico, proponha o próximo episódio da fila.
2. **Checagem:** abra as fontes (WebFetch) e liste fatos, datas e valores; corrija o que a fonte não sustenta. Mostre ao Dr. Murilo os pontos delicados.
3. **Roteiro com ritmo:** tabela com nº, tempo previsto, texto exato (com *itálico*), visual e como dizer. O texto da tela é o texto narrado.
4. **Imagens:** tabela com nº, tipo (R = recorte, fundo branco puro, 1:1; C = cena vertical 9:16), fala em que entra e prompt completo (luz, tons azul-petróleo/grafite com acento âmbar, sem texto, sem logotipo, sem rosto reconhecível de pessoa real). Fotos reais do Dr. Murilo: meio corpo, parede lisa clara, mesma roupa e luz do gancho.
5. **Teste de ritmo:** monte o JSON com os tempos previstos e renderize um teste sem custo (imagens provisórias, se faltarem), para o Dr. Murilo narrar em cima, como karaokê. A trilha de batidas de teste pode ser sintetizada localmente com numpy (sem custo).
6. **Recortes:** salve as imagens recebidas em `img/fontes/<episodio>/`; para os recortes use rembg (`remove`) e corte pela caixa útil; confira numa folha contra fundo azul-noite. Brancos internos indesejados (ex.: argolas) se removem por limiar de cor só naquela imagem.
7. **Sincronia:** com a narração recebida, rode `sincroniza_narracao.py`, case cada trecho com uma fala do roteiro e use os inícios como `t` dos beats (somando a duração do gancho). Ponha `"audio"` no JSON com o arquivo da narração.
8. **Prévia e render:** `python3 ferramentas/make_reel2.py cfg.json 1.5 10 20 …` gera quadros de prévia; olhe-os numa folha antes do render completo. Depois renderize uma vez.
9. **Aprovação:** envie o MP4 (SendUserFile), a legenda do Instagram e a do TikTok, e pergunte o que ajustar. Música em alta é colocada no app na hora de postar.
10. **Publicação (só após aprovação):** Instagram pelo Windsor.ai (connector `instagram`, conta 17841453471833033, ação de vídeo/Reel com o MP4 publicado no site, `is_ai_generated` true se houver imagem de IA); TikTok é postado à mão pelo Dr. Murilo. Registre em `STATUS.md` e faça commit e push (autor "Reis Esteves Advogados" <contato@reisesteves.com.br>).
