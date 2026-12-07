# Fase 6 — Telemetria Local, Benchmark Auditável (A–E) e Empacotamento (Gate 6)

Relatório consolidado das evidências reais da Fase 6, executado em **2026-12-06** (Windows 11,
Python `3.14.3`, commit base `df839cd`, **0 rede**, **US$ 0,00** em chamadas pagas de LLM).

## 1. Telemetria local e privacidade (§9, §11)

- Opt-in via `--telemetria <arquivo.jsonl>` e `--telemetria-max-linhas <N>` (padrão `1000`).
- Registra apenas: `ts_utc`, `tool`, `status`, `duracao_ms`, `cache_hit`, `response_chars`.
- **Nunca grava** código-fonte, prompts completos, segredos ou dados pessoais.
- **Retenção e limpeza:** rotação atômica mantendo no máximo as `N` entradas mais recentes e limpeza
  idempotente via `--limpar-telemetria <arquivo.jsonl>` (recusa arquivos fora de `.jsonl`).
- OpenTelemetry e Langfuse permanecem fora do MVP (§10).

## 2. Benchmark determinístico comparativo (Grupos A–E, `n = 10`)

Artefato bruto auditável: [`evolucao/resultados-benchmark.json`](resultados-benchmark.json)
(reproduzível com `python -I evolucao/benchmark_contexto.py --repeticoes 10`). Unidade de contexto:
**caracteres** (não equivalem a tokens exatos).

| Grupo | Status | Mediana | p95 | Contexto / Observação |
|---|---|---:|---:|---|
| **A** — Agente sem MES (LLM) | `nao_executado` | — | — | Exige execução paga de LLM com orçamento aprovado |
| **B** — MES baseline estático | `medido_estatico` | — | — | `SKILL.md` = 6.987 · `AGENTS.md` = 4.133 · `14-portao.md` = 13.798 · `references/` (32 arqs) = 200.792 chars |
| **C** — MES revisado via CLI (sem MCP) | `executado` (`n=10`) | **95,22 ms** | **99,96 ms** | `detectar_linguagem.py --json`: saída 730 chars, **0 chars** de schemas MCP |
| **D1** — MES-MCP STDIO startup + handshake | `executado` | **99,61 ms** | — | Processo local STDIO sem rede; `tools/list` = **2.545 chars** |
| **D2** — MES-MCP STDIO sessão persistente (`mes_get_rules`) | `executado` (`n=10`) | **2,17 ms** | **2,37 ms** | Resposta = **3.121 chars** (**−98,4%** vs `references/` inteira) |
| **D3** — MES-MCP STDIO sessão persistente (`mes_detect_stack`, cache quente) | `executado` (`n=10`) | **174,06 ms** | **211,05 ms** | Otimização medida (chave estrutural sem ler bytes): caiu de **320,27 ms → 174,06 ms** (**−45,6%**); `cold_spawn` caiu de **441,05 ms → 293,64 ms** (**−33,4%**) |
| **E** — MES-MCP + MCPs externos (LLM) | `nao_executado` | — | — | Nenhum MCP externo obrigatório instalado; exige avaliação com orçamento |

**Conclusão orientada pelos dados:** em chamadas pontuais simples, a CLI (Grupo C, `95,22 ms`,
`0` chars de schemas) continua mais leve; o MES-MCP (Grupo D) entrega latência de **~2,2 ms** em
consultas progressivas de regras numa sessão STDIO persistente com apenas `2.545` chars de schemas.
Por isso o **MES Classic permanece padrão** e o **MES-MCP permanece opt-in**.

## 3. Empacotamento e teste real em ambiente limpo (Gate 6)

Pacote PEP 621 em `extensions/mes-mcp/pyproject.toml` (`dependencies = []`, licença `MIT`,
entry point `mes-mcp = "mes_mcp.__main__:main"`, empacotando apenas `mes_mcp*`).

Prova executada offline em `venv` temporário limpo (`--no-deps --no-build-isolation --no-index`):

| Passo | Comando / Prova | Código de saída |
|---|---|---:|
| Build + instalação local | `pip install --no-deps --no-build-isolation --no-index ./extensions/mes-mcp` (`mes_mcp-0.1.0-py3-none-any.whl`, 19.799 bytes) | `0` |
| Execução CLI instalada | `mes-mcp --metodo-dir . --workspace . --call mes_status` | `0` |
| Handshake STDIO instalado | `initialize` via stdin → `mes-mcp --metodo-dir . --workspace . --serve` | `0` |
| Desinstalação limpa (rollback) | `pip uninstall -y mes-mcp` | `0` |
| Fallback sem MCP | `python -I scripts/validar.py` + `scripts/detectar_linguagem.py` + `tests/` (96/96 OK) | `0` |

## 4. Custos, limites e distribuição futura

- **Custo operacional do núcleo e da extensão:** **US$ 0** (Python 3 stdlib, sem API paga, sem
  serviço externo, sem porta TCP, sem rede no boot).
- **Publicação externa (PyPI / MCP Registry) e release major:** **não executadas** (fora da
  autorização atual; requerem decisão explícita do dono em momento posterior).
