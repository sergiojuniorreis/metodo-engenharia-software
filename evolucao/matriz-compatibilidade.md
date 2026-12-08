# Matriz de compatibilidade — Clientes e Recursos do MES

Distinção explícita entre o que foi **suportado e testado**, **documentado mas não testado** neste
ambiente e **indisponível**, conforme evidências reais da Fase 0 (2026-12-06).

| Cliente / Runtime | Skills (`SKILL.md`) | `AGENTS.md` / `CLAUDE.md` | Comandos `/iniciar`..`/entrega` | Scripts CLI (`python -I`) | Subagentes (`agents/*.md`) | MES-MCP STDIO (`extensions/mes-mcp/`) |
|---|---|---|---|---|---|---|
| **CLI / CI sem LLM** (Windows + Linux) | Não se aplica | Leitura manual | Não se aplica | **Suportado e testado** | Não se aplica | **Suportado e testado** (`--serve` STDIO e `--call` CLI) |
| **Claude Code** | **Suportado e testado** (`evals/README.md`) | **Suportado e testado** (`CLAUDE.md` → `@AGENTS.md`) | **Suportado e testado** | **Suportado e testado** | Documentado, não testado em CI | Documentado (comando STDIO), não registrado na config global |
| **Google Antigravity** (`agy`) | **Suportado e testado** (`.agents/skills/` e `~/.gemini/config/skills/`) | **Suportado e testado** (`AGENTS.md` na raiz) | **Suportado e testado** (`.agents/skills/{iniciar,estudo,mudanca,entrega}/SKILL.md` com `disable-model-invocation: true`) | **Suportado e testado** | **Suportado e testado** (`.agents/agents/*.md`, 8 subagentes nativos com `subagent: true`, preservando `agents/*.md`) | **Suportado e testado** (`.agents/mcp_config.json` STDIO read-only no workspace; não altera config global) |
| **VS Code / Neon** | Depende da extensão/cliente host | Depende da extensão/cliente host | Depende da extensão/cliente host | **Suportado e testado** via terminal | Depende do cliente host | Fallback CLI testado; host MCP da extensão não verificado |
| **Codex / Cursor / Windsurf / Copilot / Gemini CLI / Cline / Aider** | Documentado, não testado | Documentado, não testado | Indisponível (específico Claude Code) | **Suportado** via terminal local | Indisponível no formato `.claude/agents/` | Depende de suporte STDIO do cliente |
| **LLMs locais/API (Ollama, LM Studio, vLLM, OpenRouter, Chat web)** | Documentado via *System Prompt* (sem carregamento automático) | Documentado via anexo no prompt | Indisponível (instrução manual) | **Suportado** via terminal local (fora do modelo) | Indisponível nativamente | Indisponível no chat puro (usar `--call` CLI) |

## Limitações conhecidas de governança (A08)

- **Descoberta de `DESIGN.md` e perfil visual (§16.6.9):** o ponteiro vive na camada morna do
  `AGENTS.md` (carregado em projetos com UI). Clientes sem carregamento automático de skills
  dependem da leitura do `AGENTS.md` e do fallback CLI (`mes_get_rules`). Ferramentas visuais
  opcionais (UI/UX Pro Max, Impeccable, Playwright) não são instaladas automaticamente e têm
  fallback honesto quando ausentes.

- Em repositórios com **um único mantenedor**, o GitHub Environment `aprovacao-merge` opera com
  `prevent_self_review: false` e `can_admins_bypass: true`; a trava exige ação humana explícita no
  PR, mas não impede autoaprovação por ausência de segunda conta revisora.
- Em repositórios gerados por `scripts/iniciar_projeto.py`, o YAML `.github/workflows/ci.yml`
  declara `environment: aprovacao-merge`, mas o GitHub só bloqueia o job após a criação manual do
  Environment com revisores obrigatórios e da proteção de branch na `main`.
