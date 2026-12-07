---
name: metodo-engenharia-software
description: Método de engenharia para todo projeto novo e todo reparo de código ou de arquitetura — sistemas, ERPs, automações, integrações, aplicativos, agentes de IA, MCP e extensões de navegador, com ou sem IA. Estudo de abordagem antes de codar, portão do §14 em toda alteração (trivial, padrão, alto risco), pronto com evidência, idempotência, observabilidade, release e rollback, LGPD e fronteira contra entrada hostil. Obrigatória antes de mudar código que grava, cobra, apaga, repete operação ou trata dado pessoal. Use ao iniciar projeto, reparar código, escolher tecnologia ou modelo de IA, projetar, escrever, revisar, depurar ou publicar.
---

# Método de engenharia de software (Google Antigravity)

Atua **só em demandas de desenvolvimento** (estudo, features, correções, análise de bugs e deploy
para LAB/produção), com ou sem IA. Regra do `AGENTS.md` do repositório vence esta, e a divergência
é dita.

## Fonte única e carregamento sob demanda (§18)

Este arquivo habilita a descoberta nativa do método no Google Antigravity via `.agents/skills/` sem
duplicar os documentos de `references/`, `scripts/` e `templates/`.

1. Leia o núcleo completo em [SKILL.md](../../../SKILL.md) (na raiz deste repositório, ou em
   `~/.gemini/config/skills/metodo-engenharia-software/SKILL.md` quando instalado globalmente).
2. Leia o `PERFIL.md` da pasta da skill instalada, se existir; o `AGENTS.md` do projeto **vence** o
   perfil.
3. Carregue **apenas** o arquivo de `references/` indicado na tabela *"Como carregar"* do núcleo
   para a situação atual (ex.: `references/14-portao.md` antes da primeira edição em mudanças de
   nível padrão ou alto risco; `references/03-estudo-de-abordagem.md` em projeto novo). Nunca
   carregue `references/` inteira.

## Comandos, agentes e scripts

- **Comandos `/` no Antigravity:** `/iniciar`, `/estudo`, `/mudanca` e `/entrega` (skills irmãs em
  `.agents/skills/`).
- **Subagentes nativos:** `.agents/agents/*.md` (espelho adaptado dos 8 especialistas de
  `agents/README.md`). O padrão é zero agente (§14.4).
- **Scripts determinísticos (Python 3 stdlib):** `scripts/iniciar_projeto.py`,
  `scripts/detectar_linguagem.py`, `scripts/medir_contexto.py`, `scripts/orquestrar_fatias.py` e
  `scripts/validar.py`.
- **MCP local opcional:** `.agents/mcp_config.json` (servidor `mes` em modo somente leitura por
  padrão).
