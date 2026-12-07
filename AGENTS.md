# Método de Engenharia de Software — regras para os agentes

Skill e guia de engenharia para todo projeto novo e todo reparo, com ou sem IA. Método: própria skill
`metodo-engenharia-software` (portão §14 em toda alteração; `CLAUDE.md` importa este arquivo para
Claude Code e Antigravity).

## Não pode quebrar

- `SKILL.md` ≤ 7.000 caracteres, `description` ≤ 700, relatório curto idêntico ao §14.0 e todo arquivo
  de `references/` roteado na tabela "Como carregar" — protegido por `scripts/validar.py`.
- `templates/AGENTS.modelo.md` ≤ 3.000 caracteres e `scripts/iniciar_projeto.py` gera sempre
  `AGENTS.md` e `CLAUDE.md` sem sobrescrever arquivos existentes — protegido por `tests/test_iniciar_projeto.py`.
- Regras estruturais (§14.3 documentação oficial da versão instalada, §17.5 versões mais recentes
  das GitHub Actions, proteção de branch na `main`, Pull Request obrigatório sem push direto na
  `main`, testes locais antes do commit, CI do GitHub 100% verde após todo push e nunca fazer merge
  com pull request sujo ou com erro, §17.9 Husky + `lint-staged` e `.github/workflows/lint.yml` com
  ESLint e Prettier em pull requests, §18 `AGENTS.md` + `CLAUDE.md` para Claude Code e Antigravity)
  — protegidas por `scripts/validar.py` e `tests/test_validar.py`.
- Repositório do método exige apenas Python 3 (biblioteca padrão) — sem `package.json`/`node_modules` na raiz.

## Comandos

| Para | Comando |
|---|---|
| Validar estrutura e segredos | `python -I scripts/validar.py` |
| Rodar toda a suíte | `python -I -m unittest discover -s tests -v` |
| Medir contexto em caracteres | `python -I scripts/medir_contexto.py` |
| Detectar linguagem e ferramentas | `python -I scripts/detectar_linguagem.py . --json` |
| Orquestrar fatias em background | `python -I scripts/orquestrar_fatias.py --help` |

## Mapa

| Caminho | O que é |
|---|---|
| `SKILL.md` | Núcleo e tabela de roteamento |
| `references/` | Regras §2–§18, módulos (§16), especialidades (§17) e fontes |
| `agents/` | 8 agentes especialistas + `agents/README.md` |
| `commands/` | Comandos `/iniciar`, `/estudo`, `/mudanca` e `/entrega` |
| `templates/` | Modelos (`AGENTS.modelo.md`, estudo, ADR, relatório, manifesto) |
| `scripts/` | Validador (`validar.py`), kit (`iniciar_projeto.py`), detector (`detectar_linguagem.py`), orquestrador (`orquestrar_fatias.py`) e medidor (`medir_contexto.py`) |
| `tests/` | Baterias unitárias do validador, kit, detector, orquestrador e medidor |

## Armadilhas conhecidas

- A instalação em `README.md` nunca pode sobrescrever `PERFIL.md` existente e deve instalar os
  scripts nos blocos bash e PowerShell (`scripts/validar.py` reprova).
- Não redefinir "alto risco" nem o formato por gatilho da pauta fora do §14.0 (`scripts/validar.py` reprova).

## Segredos e dados

Nunca gravar segredo ou dado pessoal real em arquivo versionado (`scripts/validar.py` e gitleaks na CI
varrem árvore e histórico). `PERFIL.md` local fica fora do git (`.gitignore`).

## Leia quando precisar (camada morna)

| Assunto | Arquivo |
|---|---|
| Regras de contribuição | `CONTRIBUTING.md` |
| Histórico de versões | `CHANGELOG.md` |
| Evals e medições | `evals/README.md` |
| Evolução MES-MCP, ADRs e compatibilidade | `evolucao/README.md` |

## Regras do dono

- Português do Brasil; não inventar número, versão ou evidência ("não medi" é resposta).
- Exibir nível (§14.0), âncora (§14.2) e pauta por gatilho (§14.6) antes da primeira edição.
- **IMPORTANTE — Pull Request obrigatório, autorização do DEV e NUNCA fazer merge com PR sujo ou com erro**:
  proibido commit ou push direto na `main`; rodar `validar.py` e `unittest` 100% verdes localmente
  antes do commit, pedir autorização obrigatória do DEV para finalizar commit/push/merge, abrir PR
  em branch própria, aguardar todos os checks da CI no GitHub (`validar` e `autorizacao-dev` /
  `aprovacao-merge`) 100% verdes após todo push e sem conflitos, com proteção de branch ativa na
  `main` (§17.5).
- GitHub Actions sempre nas versões mais recentes publicadas, fixadas por SHA completo (`.github/dependabot.yml` mantém atualizadas).
- Commit e push só com a ordem do dono.
