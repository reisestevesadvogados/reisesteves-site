# Vídeos da Reis Esteves — situação dos episódios

Atualizado em 29/12/2026.

## Em produção

### Invasão · EP 1 — "A senha de R$ 15 mil" (ataque hacker à C&M Software)
- Fatos conferidos: CNN Brasil, Gazeta do Povo, InfoMoney (2025). Suspeito sem nome, sempre "suspeito".
- Roteiro com ritmo: `conteudo/redes/reels/2026-12-28-invasao-ep1-teste-ritmo.json` (o texto dos beats é o texto narrado).
- Teste de ritmo v2 aprovado para referência: `img/redes/reels/2026-12-28-invasao-ep1-teste-ritmo.mp4` (trilha sintética, sem custo).
- Imagens recebidas (IA, 28/12): `img/fontes/invasao-ep1/` — saida-do-bar, aliciamento, data-center, viatura-luzes (cenas); envelope, chips, cracha, post-it, cofre, algemas (recortes .png).
- **Versão em colagem (29/12, pedido do Dr. Murilo: mais fundos, formato certo, recortes estilo Vox): aguardando aprovação.** Configuração: `conteudo/redes/reels/2026-12-29-invasao-ep1-colagem.json`; motor novo: `ferramentas/make_reel3.py`; sons: `ferramentas/sons_colagem.py` (tudo local, sem custo). O MP4 não foi para o repositório porque ainda não foi aprovado; para gerar de novo, rode `python3 ferramentas/make_reel3.py` com a configuração.
- Correções de fato (29/12): o ataque foi na madrugada de 30 de JUNHO de 2025, não em julho (Tribuna do Norte, LACNIC, Baguete). Os R$ 15 mil não foram só pela senha: R$ 5 mil pelo acesso e R$ 10 mil para ajudar no sistema; por isso "Por quinze mil". O JSON do teste de ritmo v2 ainda tem o texto antigo: não narrar por ele.
- Fotos dos sócios recebidas em 29/12 (geradas no Gemini) e recortadas em `img/fontes/socios/`: azul-apontando, azul-bracos, azul-celular, marinho-bracos, dupla-celular. Usadas em "Repara", "sua empresa" e na tela final. A sexta (terno marinho apontando) veio em 244x452, pequena demais: pedir o original. Confirmar com o Dr. Murilo quem é quem antes de pôr nome na tela.
- **Narração recebida e montada em 29/12 (54 s).** Voz tratada, trilha própria e sons sintetizados, sem custo: `audio/invasao-ep1-narrado.m4a`. Na gravação saiu "Dois dias depois"; o "Dois" foi cortado (ataque em 30/6, prisão em 3/7/2025). Roteiro na tela ajustado ao que foi falado.
- Áudio refeito em 29/12 (pedido: sem ruído nem eco): UVR DeEcho-DeReverb + DeepFilterNet na gravação original, compressão leve, trilha macia sem chiado, sons de papel quase imperceptíveis. Receita para os próximos episódios: `audio/invasao-ep1-montagem-voz.py`. "Repara" com foto séria e pausa natural; foto apontando foi para "Comenta INCIDENTE".
- **PUBLICADO em 29/12/2026 no Instagram (@reisestevesadvogados)**, aprovado pelo Dr. Murilo. Media id 18183660478448930; capa `2026-12-29-invasao-ep1-capa.jpg`; is_ai_generated true. A legenda apresenta a série "Casos reais, explicados.".
- Guia para quem comentar INCIDENTE: doc "Incidente digital: o roteiro das primeiras 72 horas" (https://claude.ai/artifact/6GYSBwahhWwz4qiFH9hJFq), versão ilustrada em PDF (7 páginas) publicada em 29/12 com autorização do Dr. Murilo: https://reisesteves.com.br/guias/roteiro-72-horas.pdf. Automação de direct ATIVA desde 29/12 no Meta Business Suite ("INCIDENTE - Roteiro 72 horas", só Instagram, vale para comentários em qualquer post).
- **Falta:** TikTok (à mão, pelo Dr. Murilo); testar a automação com outra conta; responder comentários.
- Palavra-chave: INCIDENTE · produto ligado: Kit LGPD e Resposta a Incidente.

## Fila (roteiros já discutidos)
1. Briga de Gigantes · Total 90 (Nike x Total90 LLC) — ROTEIRO em aprovação (29/12). NÃO usar "ganhou mesmo assim": a Nike barrou a liminar (5/6/2026, decisão escrita em 22/6), mas o caso acabou em ACORDO com termos não divulgados e pedido conjunto de extinção (28/8/2026), sem decisão final sobre a marca. Fontes: Bloomberg Law, The Fashion Law, Sportico, Nova Sports Law.
2. Arquivo Digital · "Os golpistas sabiam tudo do seu processo" (operação PCPR, 2/12/2026).
3. Perfil em Risco · "A advogada que virou golpista sem saber" (TJ-RN).
4. Perfil em Risco · "Perdeu na primeira instância. Ganhou no STJ." (REsp 2.294.561/MG).
5. Perfil em Risco · "As reclamações que não eram dela" (TJDFT, Reclame Aqui).
6. Demais episódios: ver o doc "Plano de audiência e produtos jurídicos da Reis Esteves".

## Regras
- Crédito de qualquer ferramenta só com confirmação do Dr. Murilo (custo e finalidade informados antes).
- Nada é publicado sem aprovação.

## Regra de estilo (decisão do Dr. Murilo, 29/12)
**Todos os episódios da série "Casos reais, explicados" mantêm o estilo de colagem do Invasão EP 1** (`make_reel3.py`): mesma linguagem, letras, cores, etiquetas e assinatura final. Outras séries podem ter outro estilo da biblioteca (um estilo fixo por série), e alguns Stories podem ser animados com eles.

## Biblioteca de estilos (29/12, pedido do Dr. Murilo)
- `ferramentas/estilos.py`: 10 estilos de animação com desenho próprio, sem custo (anime, colagem, multidao, vintage, brinquedo, quadrinhos, rabisco, corrida, caderno, floresta) e um personagem articulado, o empresário com maleta (`andar`).
- Demonstração: `python3 ferramentas/estilos.py saida.mp4`. Não usar na série "Casos reais, explicados" (ver regra acima).
