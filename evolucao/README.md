# Evolução MES Híbrido Local-First — Diagnóstico Fase 0 e Plano

Registro versionado de diagnóstico, baseline, decisões de arquitetura (ADRs) e matriz de
compatibilidade da evolução do Método de Engenharia de Software (MES Classic + extensão opcional
MES-MCP local-first). Veja [ADR-001](adr/0001-diretorio-evolucao.md) sobre a escolha deste
diretório (mantendo `docs/` fora do git).

## Baseline inicial (2026-12-06)

- **Commit baseline:** `df839cd80eb59f1e04d015378b0c8546fcbfd99f` (`main`, pós-PR `#6`, tag `v1.7.0` + `[Não lançado]`)
- **Python local:** `3.14.3` (Windows) · **CI GitHub:** `3.12` (`ubuntu-latest`)
- `python -I scripts/validar.py` → exit `0`
- `python -I -m unittest discover -s tests -v` → **76/76 OK** (`26.643s`)
- `python -I scripts/medir_contexto.py` → `inicio 1252 · trivial 8239 · padrao 22037` (caracteres)
- `SKILL.md`: `6.987 / 7.000` chars · `templates/AGENTS.modelo.md`: `2.613 / 3.000` chars

## Achados reproduzidos na Fase 0 (A01–A11)

| ID | Veredito na Fase 0 | Evidência medida | Fase alvo |
|---|---|---|---|
| **A01** | Confirmado | `worker.id = "../../escaped_log"` gravou log fora de `tmp_dir`; `src/sub/../a.py` e `src/A.py` passaram como disjuntos; `cwd` e `argv` arbitrários aceitos | Fase 2A |
| **A02** | Confirmado | Sem `timeout` nos executores; `os.environ` completo herdado pelo worker e gravado em log; sem redação de segredos nem validação de workspace confiável | Fase 2A / 2B |
| **A03** | Confirmado | Manifesto descarta detecção por extensão; `principal` depende da ordem fixa do dicionário `FERRAMENTAS` | Fase 2B |
| **A04** | Confirmado | `rglob("*")` visitou 1.042 entradas (6,76 ms) em `node_modules` simulado vs 1 entrada (0,07 ms) com `os.walk` podado; subprojetos rodavam na raiz | Fase 2B |
| **A05** | Confirmado (+ bug extra) | `gofmt` e `phpstan` fora do executor; `gradlew.bat`/Flutter/`npx --no-install` ausentes; `Path(executavel).exists()` usava CWD do chamador em vez da raiz | Fase 2B |
| **A06** | Confirmado | `FileNotFoundError` em `fut.result()` travou `estado.json` em `em_execucao` sem gerar compilado; escrita fora da fatia saiu `pronto_para_testes: true`; logs em RAM | Fase 2A |
| **A07** | Refutado em `SKILL.md` / Confirmado em `commands/iniciar.md` | `yaml.safe_load` validou `SKILL.md` e os 8 agentes, mas falhou (`ScannerError`) em `argument-hint` de `commands/iniciar.md` (`: ` sem aspas) | Fase 2B |
| **A08** | Parcial | Branch protection na `main` e environment `aprovacao-merge` confirmados ativos via `gh api`; limitações: `prevent_self_review: false` (repo solo) e CI sem `windows-latest` | Fase 2B |
| **A09** | Confirmado (+ bug crítico) | `README.md` clonava `--branch v1.7.0` mas copiava `detectar_linguagem.py` e `orquestrar_fatias.py` (inexistentes em `v1.7.0`); Ollama era placeholder | Fase 2B |
| **A10** | Confirmado | `scripts/medir_contexto.py` mede apenas caracteres de 3 cenários fixos, sem `AGENTS.md` nem orçamento MCP | Fase 2B |
| **A11** | Confirmado (local) | `.gitignore` e `scripts/validar.py` ignoram `docs/`, onde há arquivos locais privados | ADR-001 |

## Escada de componentes (§10)

| Componente | Decisão | Motivo |
|---|---|---|
| Scripts atuais (`scripts/validar.py`, `scripts/detectar_linguagem.py`, `scripts/orquestrar_fatias.py`, `scripts/iniciar_projeto.py`, `scripts/medir_contexto.py`) | **Reutilizar e adaptar** | Python 3 stdlib (`python -I`), 76 testes verdes; corrigir A01–A10 preservando contratos |
| Núcleo declarativo (`SKILL.md`, `references/`, `agents/`, `commands/`, `templates/`) | **Reutilizar** | Protegido por funções de aptidão; só ajustes cirúrgicos |
| `evolucao/` (ADRs, diagnóstico, matriz) | **Criar** | Evita conflito com `docs/` ignorado pelo `.gitignore` (ADR-001) |
| `extensions/mes-mcp/` (STDIO JSON-RPC 2.0 stdlib, read-only) | **Criar (Fase 1)** | Extensão opt-in sem contaminar o MES Classic (ADR-003, Opção A) |
| Exposição de execução/orquestração via MCP | **Adiar (pós-Gate 2)** | Só após provas negativas completas e autorização expressa do DEV |
| MCPs externos (Serena, Context7, ast-grep, Penpot, Figma, GitHub) e Design Engineering | **Adiar (Fases 3–4)** | Avaliar 1 por vez com teste de necessidade §10 e medição contra CLI |
| SQLite, Pytest no núcleo, `uv` obrigatório, HTTP/Docker/VPS, OPA, NetworkX, LangGraph, proxy genérico | **Rejeitar no MVP** | Sem gargalo medido que justifique aluguel operacional (§10) |

## Benchmark determinístico medido (2026-12-06, `n=5`, Windows / Python 3.14.3)

Executado via `python -I evolucao/benchmark_contexto.py` (sem custo de LLM, sem rede; unidade:
caracteres — não equivalem a tokens exatos):

| Grupo | Status | Medição real |
|---|---|---|
| **A** (sem MES, LLM) | Não executado | Requer execução paga de LLM com orçamento aprovado |
| **B** (MES estático) | Medido | `SKILL.md` = 6.987 chars · `14-portao.md` = 13.798 chars · `references/` inteira (32 arqs) = 200.792 chars |
| **C** (CLI revisada, sem MCP) | Executado (`n=5`) | `detectar_linguagem.py --json`: mediana **95,78 ms** (95,02–96,88 ms), saída 730 chars, 0 chars de schemas |
| **D** (MES-MCP STDIO local) | Executado (`n=5`) | Handshake + `tools/list` + `mes_detect_stack` + `mes_get_rules`: frio **509,14 ms**, quente mediana **465,81 ms** (`cache_hit=true`); schemas `tools/list` = 2.545 chars; `mes_get_rules` = 3.121 chars (−98,4% vs `references/` inteira) |
| **E** (MES-MCP + MCPs externos) | Não executado | Nenhum MCP externo obrigatório instalado; requer avaliação com orçamento |

**Decisão orientada pelos números (§10):** em tarefas simples pontuais, a CLI (Grupo C) é mais
leve; o MES-MCP (Grupo D) permanece **opcional (opt-in)** e o MES Classic continua como padrão.

## Índice de ADRs e artefatos

- [ADR-001 — Diretório versionado `evolucao/`](adr/0001-diretorio-evolucao.md)
- [ADR-002 — Concorrência de agentes no modo solo × orquestrador em background](adr/0002-concorrencia-agentes.md)
- [ADR-003 — Arquitetura da extensão opcional MES-MCP (STDIO stdlib)](adr/0003-arquitetura-mes-mcp.md)
- [Matriz de compatibilidade por cliente e recurso](matriz-compatibilidade.md)
- [Fase 3 — Perfis de ferramentas e avaliação de MCPs opcionais](avaliacao-mcps-e-perfis.md)
- [Fase 4 — Avaliação de Design Engineering sobre §16.6](design-engineering.md)
- [Fase 6 — Relatório de telemetria, benchmark A–E e empacotamento (Gate 6)](relatorio-fase6-benchmark-e-empacotamento.md)
- [Extensão opcional MES-MCP (`extensions/mes-mcp/README.md`)](../extensions/mes-mcp/README.md)
