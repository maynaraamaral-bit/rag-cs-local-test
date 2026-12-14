---
name: rag-eval
description: Medir a qualidade do RAG do CS com a régua (eval/questions_<versão>.jsonl). Usar SEMPRE antes de trocar qualquer coisa na busca (variante, pesos, modelo de vetor, corte das fichas), ao carregar uma versão nova do KB, e antes de mudar a versão ativa.
---

# Avaliar o RAG

## Regra de ouro
Nenhuma mudança na busca ou no prompt é aceita "no olho". Rodar a régua antes e depois e comparar.
Melhorou o acerto@5 sem piorar gap@5 → aceita. Empate → fica o mais simples.

## Passos
1. Régua da versão: eval/questions_<versão>.jsonl. Se não existir (versão nova do KB),
   rodar o agent kb-auditor primeiro e pedir à Maynara para revisar uma amostra.
2. Busca: `.\.venv\Scripts\python -m rag.eval_retrieval eval\questions_<versão>.jsonl`
   → relatório em eval/results/<data>_retrieval.md.
3. Respostas (prompt ou modelo novo): `.\.venv\Scripts\python -m rag.eval_answers eval\questions_<versão>.jsonl`
   (~10 min com o Llama local; outro modelo: `$env:OLLAMA_MODEL='qwen2.5:7b'` antes) → eval/results/<data>_answers_<modelo>.jsonl.
   Depois pedir ao agent rag-judge a nota (pedir que julgue o arquivo sozinho, sem ler os outros relatórios)
   → <mesmo nome>_judge.md. Conferir no próprio jsonl o achado mais grave antes de repassar.
   Referência 11/12/2026 (llama3.1:8b, prompt v4): média 1,56/2, 62% nota 2, inventou 10%.
4. Registrar no CLAUDE.md do projeto: data, variante, acerto@5, gap@5 e a decisão tomada.

## Como ler
- acerto@5 é a métrica principal (o Claude lê as 5 primeiras fichas).
- Olhar a quebra por idioma: PT não pode ficar muito abaixo de EN.
- Ler a lista de erros: separar "erro da busca" de "régua errada" (pergunta ambígua ou
  ficha esperada incompleta). Régua errada → corrigir a régua, anotando o motivo.

## Não fazer
- Não ajustar a busca olhando as perguntas da régua uma a uma até acertar todas
  (isso "decora" a régua e mente sobre a qualidade real).
- Não comparar números de régua de versões diferentes do KB como se fossem a mesma prova.
