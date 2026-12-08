---
name: entrega
description: Confere a entrega antes do commit — diff contra a âncora, suíte inteira, varreduras e o relatório do nível
disable-model-invocation: true
---

# Comando `/entrega`

Carregue a skill `metodo-engenharia-software` (ou leia `references/14-portao.md` na raiz do método
/ em `~/.gemini/config/skills/metodo-engenharia-software/references/14-portao.md`).

Use o objetivo da entrega informado pelo usuário na mensagem, se houver, ou recupere-o da âncora
da sessão.

1. `git status` e `git diff --stat`: os arquivos batem com o escopo da âncora? Arquivo a mais é
   investigado.
2. Leia o diff inteiro, hunk a hunk: cada um serve à âncora? O que não serve sai.
3. Identifique a linguagem do projeto (`scripts/detectar_linguagem.py`) e rode a suíte inteira,
   lint/formatação e a sintaxe de cada arquivo tocado com a ferramenta correta da linguagem
   **localmente antes do commit**; compare com a linha de base (100% verdes, sem pular hook de
   pré-commit).
4. Varra o diff: segredo, dado pessoal, depuração esquecida, `catch` mudo, número interno em texto
   que sai.
5. Nível alto risco: confira mutação das guardas novas, revisão adversarial e rollback ensaiado;
   se a mudança for grande, use o agente `auditor-entrega`.
6. Entregue o relatório do nível (`templates/relatorio-entrega.md`) e uma proposta de mensagem de
   commit. **Peça obrigatoriamente a autorização do DEV antes de finalizar o commit, o push e o
   merge**, sempre em branch própria via **Pull Request** (proibido push direto na `main`, §17.5),
   aguardando todos os checks da CI no GitHub 100% verdes **após todo push** e a aprovação humana
   no portão `autorizacao-dev` (`aprovacao-merge`) antes de qualquer merge na `main`.
