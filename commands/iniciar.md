---
description: Cria no repositório a estrutura que o método pressupõe (detecta a linguagem automaticamente, gera AGENTS.md e CLAUDE.md, CI com testes/segredo/portão autorizacao-dev, lint/pré-commit e workflow de PR da linguagem, ADR e estudo)
argument-hint: "<pasta> <nome do projeto> [linguagem: auto|python|typescript|java|go|csharp|rust|php|ruby|dart|outra]"
---

Prepare o projeto com o kit do método `metodo-engenharia-software`. Argumentos: $ARGUMENTS

1. Identifique a pasta, o nome e (opcionalmente) a linguagem nos argumentos; se a linguagem não for
   informada, use `auto` para detecção automática (`scripts/detectar_linguagem.py`). Faltou pasta ou
   nome: pergunte e pare.
2. Rode o kit (ele não sobrescreve arquivo existente):
   - Bash: `python -I "$HOME/.claude/skills/metodo-engenharia-software/scripts/iniciar_projeto.py" <pasta> --nome "<nome>" --linguagem <linguagem>`
   - PowerShell: `python -I "$env:USERPROFILE\.claude\skills\metodo-engenharia-software\scripts\iniciar_projeto.py" <pasta> --nome "<nome>" --linguagem <linguagem>`
   (o `~` não é expandido pelo PowerShell 5.1)
   (se a skill estiver no projeto, use `.claude/skills/metodo-engenharia-software/scripts/…`).
3. Mostre a linguagem detectada/usada, o que foi criado e o que já existia. Confirme `AGENTS.md` e
   `CLAUDE.md` (`@AGENTS.md`, Claude Code e Antigravity), o hook de pré-commit equivalente da
   linguagem (`.husky/pre-commit`, `.pre-commit-config.yaml` ou `lefthook.yml`), o workflow
   `.github/workflows/lint.yml` nos pull requests, o portão `autorizacao-dev` (`aprovacao-merge`) no
   `.github/workflows/ci.yml` com as versões mais recentes das GitHub Actions fixadas por SHA e a
   regra de seguir sempre a documentação oficial da versão instalada (§14.3, §17.5, §17.9).
4. Ajude a preencher o `AGENTS.md` com o que já se sabe (comandos, mapa, invariantes); o que não se
   sabe fica como `<a definir>` — não invente.
5. Termine dizendo o próximo passo: `/estudo <descrição do projeto>`.

Não faça commit sem autorização obrigatória do DEV.
