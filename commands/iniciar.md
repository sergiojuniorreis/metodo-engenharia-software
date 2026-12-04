---
description: Cria no repositório a estrutura que o método pressupõe (sempre AGENTS.md e CLAUDE.md para Claude Code/Antigravity, CI com teste e segredo, lint e pré-commit, ADR, estudo de abordagem)
argument-hint: <pasta> <nome do projeto> <linguagem: python|typescript|java|go|csharp|rust|outra>
---

Prepare o projeto com o kit do método `metodo-engenharia-software`. Argumentos: $ARGUMENTS

1. Identifique a pasta, o nome e a linguagem nos argumentos. Faltou algum: pergunte e pare.
2. Rode o kit (ele não sobrescreve arquivo existente):
   - Bash: `python -I "$HOME/.claude/skills/metodo-engenharia-software/scripts/iniciar_projeto.py" <pasta> --nome "<nome>" --linguagem <linguagem>`
   - PowerShell: `python -I "$env:USERPROFILE\.claude\skills\metodo-engenharia-software\scripts\iniciar_projeto.py" <pasta> --nome "<nome>" --linguagem <linguagem>`
   (o `~` não é expandido pelo PowerShell 5.1)
   (se a skill estiver no projeto, use `.claude/skills/metodo-engenharia-software/scripts/…`).
3. Mostre o que foi criado e o que já existia. Confirme que tanto `AGENTS.md` quanto `CLAUDE.md`
   (`@AGENTS.md`, usável pelo Claude Code e pelo Antigravity) existem na raiz. Em projetos
   TypeScript/JavaScript, confirme o pré-commit com Husky + `lint-staged` (ESLint e Prettier), o
   workflow `.github/workflows/lint.yml` nos pull requests com as versões mais recentes das GitHub
   Actions fixadas por SHA e lembre de seguir sempre a documentação oficial da versão instalada
   (§14.3, §17.5, §17.9).
4. Ajude a preencher o `AGENTS.md` com o que já se sabe (comandos, mapa, invariantes); o que não se
   sabe fica como `<a definir>` — não invente.
5. Termine dizendo o próximo passo: `/estudo <descrição do projeto>`.

Não faça commit.
