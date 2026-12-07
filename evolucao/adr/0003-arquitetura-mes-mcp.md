# ADR-003 — Arquitetura da extensão opcional MES-MCP (STDIO JSON-RPC 2.0 em Python stdlib)

- **Data:** 2026-12-06
- **Status:** Aprovado pelo DEV (Opção A)

## Contexto

O MES Classic deve permanecer 100% Python 3 biblioteca padrão (`python -I`), sem `package.json`
nem dependências obrigatórias, com suíte `unittest` nativa e funcionamento integral sem MCP.
Ao mesmo tempo, desejamos oferecer uma interface MCP local (STDIO) opcional e independente de
fornecedor de LLM, reutilizando o mesmo núcleo determinístico da CLI e da CI.

## Decisão

1. Manter o MES Classic como distribuição padrão na raiz do monorepo e criar a extensão opcional
   em `extensions/mes-mcp/` (pacote Python sem conflito de nome com `mcp`, ex.: `mes_mcp`).
2. **Opção A (aprovada para o MVP Fase 1):** implementar o servidor MCP local sobre **STDIO
   (JSON-RPC 2.0 delimitado por linha)** usando **Python 3 biblioteca padrão** (0 dependências
   externas), expondo inicialmente apenas ferramentas **read-only** sobre funções reais do núcleo:
   `mes_status`, `mes_detect_stack` e `mes_get_rules`.
3. Toda resposta usa envelope JSON estruturado (`schema_version`, `run_id`, `status`, `summary`,
   `evidence_ids`, `warnings`, `next_actions`), com `stdout` exclusivo para o protocolo e logs
   apenas em `stderr`/arquivo.
4. Nenhuma ferramenta de execução (`mes_run_checks`) ou orquestração é exposta antes do Gate 2
   (testes negativos de A01/A02/A06 verdes e autorização expressa do DEV).

## Alternativas descartadas no MVP

- **Opção B — SDK oficial `mcp` (`modelcontextprotocol/python-sdk`, MIT) em `.venv` isolado:**
  adiciona árvore de dependências externas (`pydantic`, `anyio`, `httpx`, `starlette`), exige
  instalação de rede e manutenção de lockfile antes de comprovar ganho mensurável sobre a CLI.
- **Opção C — `fastmcp` standalone (`PrefectHQ/fastmcp`, Apache-2.0):** custo de dependência ainda
  maior para um MVP read-only de 3 ferramentas.

## Gatilho de migração

Migrar apenas o adaptador de transporte em `extensions/mes-mcp/` para o SDK oficial `mcp` (MIT)
em ambiente isolado quando houver necessidade comprovada de recursos avançados da especificação
(ex.: Streamable HTTP, OAuth 2.1, `resources`/`prompts` complexos ou conformidade exigida por
registro público), sem alterar o núcleo MES.
