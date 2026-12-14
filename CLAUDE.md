# RAG - CS - LOCAL TEST

Teste local de um RAG (busca + resposta por IA) sobre a base de conhecimento do Customer Services, consultado por um
"bubble" de desktop. **Objetivo final:** este teste vira o modelo do projeto de produção para Engineering
(`C:\Claude\Projects\RAG - Engineering`). Tudo o que for específico do CS fica isolado (fonte, perguntas de teste) para
o resto ser reaproveitado.

## Como trabalhamos (pedido da Maynara, 09/12/2026)
1. Construir o app **passo a passo**, sem pular etapas.
2. **Explicar cada passo e o porquê** (a Maynara é leiga em infraestrutura: Postgres, compilação, Docker etc.).
3. Na dúvida, **perguntar** antes de decidir.

## Decisões tomadas (09/12/2026)
- **Resposta (o "G"):** Claude via API da Anthropic. **Vetores (embeddings):** modelo local multilíngue (candidato:
  bge-m3), de graça e sem sair da máquina.
- **Bubble:** app de desktop (ícone na bandeja do Windows, janela animada, atalho de teclado).
- **Produção:** servidor central (uma máquina da JEM com bastante memória). Ninguém do time instala Postgres; o bubble é
  só uma casca leve que chama a API do servidor.
- **Idioma:** responder no idioma da pergunta (PT → PT, EN → EN). A base está em inglês.
- **Imagens:** dentro da resposta (os prints do KB aparecem no bubble).
- **Banco:** **Postgres 18** + **pgvector oficial compilado** com as C++ Build Tools (caminho A, confirmado em
  09/12/2026). Não usar o Postgres 19: ainda não há pgvector confirmado para ele no Windows. Postgres **18.7**
  instalado (serviço `postgresql-x64-18`, porta 5432); Build Tools 2026 instaladas. pgvector **v0.8.7** (a v1.0.0 saiu
  em 08/12/2026, um dia antes: esperar amadurecer). Banco do projeto: `rag_cs`.
- **Instalação: a Maynara instala tudo à mão.** Nunca instalar nada (programa, pacote pip/npm, extensão, modelo) sem
  ela pedir. Passar as instruções e esperar o resultado.

## Fonte: KB do CS (`data/kb/<versão>/`)
- `HTML.html` (v4.39, 7 MB, 6,7 MB são 106 imagens base64) + `MD` (manifesto do portal AI Dashboard Central).
- O conteúdo está no `<script>` como dados JS: `GLOSSARY` (28 termos), `SECTIONS` (59 tópicos, **293 pares
  pergunta/resposta**, cada um com `code`, `group`, `title`, `desc`), `CATEGORIES` (12 categorias → tópicos),
  `GROUP_LABELS`, `STATES_*` (placeholders `__STATES_JEM__` etc. trocados por listas de estados) e `KB_PDFS` (2 PDFs).
- O **Quick Decision Guide** (7 fluxos) está no HTML estático, não nos dados JS.
- **18 respostas têm `[Insert …]`** (`<span class='fill'>`): conteúdo faltando. Não tratar como resposta.
- **47 respostas têm imagem.**
- Nova versão do KB = nova pasta `data/kb/vX.YY/`, nunca sobrescrever.

## Andamento
- Passos 1–3 prontos (09/12/2026): Postgres 18.7, pgvector 0.8.7, banco `rag_cs` em UTF8, 5 tabelas de
  `db/001_init.sql` (`source`, `chunk`, `asset`, `chunk_asset`, `query_log`). Arquivos `.sql` levam
  `SET client_encoding = 'UTF8'` (o SQL Shell do Windows usa WIN1252).
- Passo 4a pronto: `python -m ingest.preview data/kb/v4.39/HTML.html` → `data/kb/v4.39/extract/` (chunks.jsonl,
  assets/, preview.html). 328 fichas (293 qa + 28 glossary + 7 flow), 103 imagens distintas, 21 fichas com lacuna.
  Uma ficha = um par pergunta/resposta (mediana 572 caracteres, máx. 2.731): não precisa de corte extra.
  Lacunas `<span class='fill'>[…]</span>` viram `[MISSING IN KB: …]` no texto para a IA.
  `ingest/cs_kb.py` = leitor específico do CS; `ingest/model.py` = formato genérico (reaproveitar em Engineering).
- Passo 4b pronto (09/12/2026, rodado pela Maynara): `ingest/load.py` (`--dry-run`, `--activate`). v4.39 ativa,
  328 fichas, 103 imagens.
- Passo 5 (vetores): `rag/embedding.py` (bge-m3, CPU, normalizado, fórmula única do texto) + `ingest/embed.py`.
  Pronto em 09/12/2026: 328/328 fichas com vetor.
- Passo 6: `rag/search.py` = busca híbrida (vetor top 20 + texto top 20, fusão RRF k=60), só versão ativa.
  Teste visual: vetor sozinho já acerta bem PT→EN. Texto com "todas as palavras" (AND) nunca casa pergunta em PT;
  com "qualquer palavra" (OR, atual) ajuda códigos (TFAS, wrong item) mas às vezes derruba a ficha certa do 1º para
  o 4º lugar.
- Passo 7 (régua, 09/12/2026): agent `kb-auditor` (`.claude/agents/`) escreveu `eval/questions_v4.39.jsonl`
  (50 perguntas: 25 pt/25 en; 38 yes, 7 gap, 5 out_of_scope; hashes conferidos) e `eval/kb_gaps_v4.39.md`
  (lacunas, 14 contradições, duplicações: retorno para o time de CS). Skill `rag-eval` criada.
  **Medição 09/12/2026** (`eval/results/20261209_1909_retrieval.md`): só vetor = híbrida AND = acerto@5 97% (37/38),
  acerto@1 84%, MRR 0,89, gap@5 71%; híbrida OR pior (95%, MRR 0,81). **Decisão: só vetor como padrão**
  (empate → o mais simples; `text_weight=0.0`). Similaridade da 1ª ficha: yes 0,56–0,80, out_of_scope 0,41–0,61
  → sobrepõe, sem corte limpo de "não sei": quem decide é o Claude lendo as fichas. Erro real: q07 (paráfrase de
  Blind Shipping). Com 38 perguntas, 1 pergunta ≈ 3 pontos: diferença de 1 é ruído.
- A Maynara prefere **rodar ela mesma** os comandos que gravam no banco: entregar script + explicação + comando.

## Estrutura
Raiz: código, `CLAUDE.md`, entregáveis · `data/` fontes · `docs/` · `images/` · `_archive/`.

## ▶ Mudança de rumo (11/12/2026, chefe da Maynara depois de ver o mockup) — vale sobre o que vem abaixo
- **Produção não é bubble:** é um **plug-in/bot dentro do app que o time de Engenharia já usa** (feito pelo Ernandes).
  O que entregamos é o **serviço de busca + resposta (API)**; o bubble vira só demonstração.
- **Conteúdo armazenado "no IBM"** (como já combinado entre eles; a Maynara ainda vai detalhar o que é: servidor, nuvem…).
- **Replicar para todas as áreas:** o desenho tem de aceitar várias bases (uma por área), não só CS/Engenharia.
- **LLM do teste: local, sem API.** Chefe pediu testar com **Llama** (ou modelo do Hugging Face de fonte confiável).
  **Caminho final (11/12/2026): Ollama** (ollama.com) + `llama3.1:8b` da biblioteca oficial. A Maynara chegou a escolher
  o Hugging Face "pelo mais difícil" (transformers, depois llama.cpp compilado), mas desistiu no mesmo dia por ser demorado.
  O Ollama roda um servidor local (porta 11434) que o Passo 8 chama.
  Máquina: 32 GB RAM, RTX 3050 6 GB (driver 610.60), i7-13650HX, 136 GB livres. `.venv` tem torch 2.15 **CPU**,
  transformers 5.27, huggingface_hub 2.6. Sem CUDA Toolkit, sem cmake no PATH; git 2.54 instalado.
  O gerador fica trocável (Llama local ou Claude) para comparar com a régua. A Maynara instala.
- Mockup atual é estático (texto escrito à mão, base CS v4.39); o chefe quer ver respondendo de verdade.

- **Passo 8 com Llama funcionando (11/12/2026):** Ollama 0.40.22 + `llama3.1:8b` (Q4_K_M, 4,9 GB) instalados pela
  Maynara. `rag/llm.py` (gerador trocável, Ollama via HTTP, sem pacote novo) + `rag/answer.py` (busca 5 fichas →
  resposta citando [n]). Uso: `.\.venv\Scripts\python -m rag.answer "pergunta"`. Primeiro teste: WF-01 em PT boa e
  citada; carrier claim em EN ok; **falha:** "email do AR" recebeu as 3 fichas RC-04 com `[MISSING IN KB: AR Team
  email]` e respondeu "não encontrei" em vez de dizer que o campo está vazio. Traduz nomes de sistema ("Nota de
  Venda"). Tempos: 1ª pergunta ~83 s (carrega o bge-m3, ~52 s, só uma vez), depois 5–16 s.
  Próximo: medir as 50 perguntas com o agent `rag-judge` e ajustar o prompt.
- **1ª régua de respostas (11/12/2026, llama3.1:8b, prompt v2 = lacuna destacada na ficha + não traduzir nomes):**
  `rag.eval_answers` (~9 min) + agent `rag-judge` (`.claude/agents/rag-judge.md`) →
  `eval/results/20261211_1556_answers_llama3.1-8b_judge.md`. **Nota média 1,46/2, 50% nota 2** (yes 1,45 · gap 1,43
  · fora 1,60 · pt 1,52 · en 1,40). Inventou 14%; nome traduzido 14%; **idioma errado 26%: 13 das 25 perguntas EN
  respondidas em PT** (conferido; o prompt é em inglês, a suspeita é a regra 1 citar o português). Lacuna ainda vira
  "não encontrei" (q06, q14, q42, q45). Causas das notas < 2: modelo 20, busca 4, régua 1 (q08: LG-03 contradiz PT-03;
  q27: expected incompleto). Ideias da próxima rodada: idioma decidido no código e dito ao modelo; resposta juntando
  todas as fichas relevantes.
- **2ª rodada (11/12/2026, prompt v3 = `detect_lang` no código (50/50 certo) + nota de lacuna no fim com frase pronta +
  "ler todas as fichas"):** `20261211_1613_answers_llama3.1-8b_judge.md`. Média **1,46 (igual)**, nota 2 **50% → 58%**,
  notas 0/1/2 2/23/25 → 6/15/29. **Idioma errado 26% → 0%.** Lacuna: a frase saiu em 5 das 7 gap (antes 0), mas
  **vazou para 5 perguntas PT que não eram de lacuna** (q13, q19, q25, q32, q50; conferido): pt caiu 1,52 → 1,40,
  en subiu 1,40 → 1,52. Inventou 14% → 14%; nome traduzido 14% → 12% (todos em PT). Causas: modelo 20→16, busca 4→5.
  Próximo: só mandar a nota de lacuna quando a ficha com lacuna for a mais próxima da pergunta (decisão no código).
- **3ª rodada (11/12/2026, prompt v4 = nota de lacuna só se a lacuna está na 1ª ficha) — PROMPT ATUAL:**
  `20261211_1630_answers_llama3.1-8b_judge.md`. **Média 1,56, nota 2 62%** (0/1/2 = 3/16/31); yes 1,53 · gap 1,71
  · fora 1,60 · pt 1,64 · en 1,48. Vazamento da lacuna zerado (frase só nas 5 gap; conferido). Inventou 10%, idioma
  errado 0%, sem citação 6%, nome traduzido 10% (todos PT). Causas: modelo 12, busca 6, régua 1 (q08).
  Fraquezas que sobram: em 12 perguntas a ficha certa veio e faltou um fato; sem a ficha certa o 8B adapta outro
  procedimento em vez de dizer "não sei" (q07, q50). Régua a revisar: q08, q02, q23 (contradição Arthur × Vitor).
- **Qwen 2.5 7B, mesmo prompt v4 (11/12/2026):** `20261211_2007_answers_qwen2.5-7b_judge.md` (rodar com
  `$env:OLLAMA_MODEL='qwen2.5:7b'`). **Média 1,50, nota 2 64%** (0/1/2 = 7/11/32); yes 1,55 (68%) · **gap 1,14** ·
  fora 1,60 · pt 1,44 · en 1,56. Inventou 12%, idioma 0%, sem citação 7%, nome traduzido 12%. Mesma velocidade
  (mediana ~10 s). Erro grave conferido: q15 "Sim, pode abrir o RMA" para Honeywell US$ 1.200 (regra exige caso do
  fabricante; o Llama acertou). **Empate técnico:** Qwen completa mais as respostas "yes", mas erra mais feio
  (7 zeros × 3) e inventa nas lacunas. Recomendação: manter o Llama 3.1 8B (mais seguro; é o que o chefe pediu).
- **Relatório para o chefe (11/12/2026):** `relatorio_teste_rag.html` publicado como artifact privado
  "Teste do RAG do CS" (slug `bdd3eb22-a944-421d-99b0-8134f3286ccb`): resumo, como funciona, 3 rodadas, Llama × Qwen,
  5 exemplos reais, prós/contras, panorama, próximos passos. A Maynara decidiu seguir com o RAG; a entrega final
  (dentro do app do Ernandes) espera a definição da integração e da IBM.

- **14/12/2026, chefe pediu testar com o Claude Sonnet.** `rag/llm.py` ganhou o gerador Claude (SDK oficial,
  `claude-sonnet-5-5`, effort low, fallback de recusa ligado), escolhido com `$env:LLM_PROVIDER='claude'` (padrão
  continua Ollama). Falta a Maynara instalar `anthropic` no .venv e criar a credencial; aí rodar a régua e o `rag-judge`.
  Chefe também perguntou se já usamos banco vetorial: sim (Postgres 18 + pgvector, 328 vetores bge-m3 de 1024 dimensões).

- **Guia educativo (14/12/2026):** `guia_educativo.html` (agent global `guia-educativo`), publicado como artifact
  privado "Guia — RAG - CS - LOCAL TEST", slug `ea93b9d6-4c14-491b-8c4b-527c36ac9b98`. Atualizar = rodar o agent de
  novo e republicar nesse slug.

## ▶ Onde paramos (11/12/2026) — ler primeiro ao retomar
Passos 1–8 prontos. Passo 8 = **Llama 3.1 8B local via Ollama** (não Claude/API: decisão do chefe, ver "Mudança de
rumo"). Prompt atual = v4 em `rag/answer.py` (nota 1,56/2, 62% nota 2). Relatório para o chefe publicado (artifact
"Teste do RAG do CS"). A Maynara vai mostrar o teste ao chefe; **seguimos com o RAG**, mas a entrega final (plug-in no
app do Ernandes, conteúdo na IBM) espera ela trazer:
1. Como o app do Ernandes chama serviços de fora (HTTP? formato de plug-in?) e se tem login.
2. O que é "o IBM" (servidor próprio, IBM Cloud, watsonx) e a máquina de produção (GPU/memória → tamanho do modelo).
3. Reação do chefe ao relatório.
Próximo trabalho possível sem depender deles: (b) servidor FastAPI (`/ask` com streaming, `/asset/{id}`,
`/feedback`, `/health`), já com parâmetro de base/área (multi-área); melhorar a busca nas 3–6 perguntas que ela erra
(q07 Blind Shipping etc.); corrigir a régua (q02, q08, q16, q23).
**Rodar no PowerShell:** sempre `cd "C:\Claude\Projects\RAG - CS - LOCAL TEST"` antes (o PowerShell da Maynara abre
em `C:\WINDOWS\System32` e o `.\.venv\...` falha). Pergunta avulsa: `.\.venv\Scripts\python -m rag.answer "..."`.
Régua completa: `.\.venv\Scripts\python -m rag.eval_answers eval\questions_v4.39.jsonl` (~10 min) + agent
`rag-judge`. Outro modelo: `$env:OLLAMA_MODEL='qwen2.5:7b'` antes (Ollama tem `llama3.1:8b` e `qwen2.5:7b`).

## Pendências
- Extração: blocos grudados em algumas fichas (WF-01: "…replacement order).Case 2"). Corrigir em `html_to_text`
  e recarregar (as fichas mudam de hash: rodar load + embed + rag-eval).
- Bubble: desenho em `bubble_mockup.html` (10/12/2026). Virou só demonstração (produção = app do Ernandes);
  decisões em aberto sem pressa.
- Revisar 10–15 perguntas de `eval/questions_v4.39.jsonl` (soam reais?) e decidir se `eval/kb_gaps_v4.39.md`
  (14 contradições + as que o juiz achou: Arthur × Vitor no ETA, LG-03 × PT-03 no ticket de parcel) vai ao time de CS.
- Chave da API da Anthropic: não é mais necessária para o teste (só se quiserem comparar Claude × Llama).
- Criar a skill `kb-ingest` (as skills/agents `rag-eval`, `kb-auditor` e `rag-judge` já existem em `.claude/`).
  Atualizar a skill `rag-eval` com o passo das respostas (`rag.eval_answers` + `rag-judge`).
