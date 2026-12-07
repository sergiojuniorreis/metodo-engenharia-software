# ADR-001 — Diretório versionado `evolucao/` para diagnóstico e ADRs do método

- **Data:** 2026-12-06
- **Status:** Aprovado pelo DEV

## Contexto

O planejamento de evolução do MES precisa versionar diagnóstico, baseline, ADRs e matriz de
compatibilidade. A sugestão inicial era `docs/evolution/`, porém `.gitignore` ignora `docs/`
inteiro (`# Material de estudo e anotações locais — nunca publicar`), `scripts/validar.py` ignora
`docs` (`IGNORAR = {"docs", ".git", "node_modules"}`) e a pasta `docs/` local contém arquivos
privados fora do controle de versão.

## Decisão

Versionar os artefatos de evolução em `evolucao/` (com `evolucao/adr/`), mantendo `docs/` 100%
ignorado no `.gitignore` e intocado. Como `evolucao/` não está em `IGNORAR`, seus arquivos `.md`
passam automaticamente pelas checagens de referências, caminhos, segredos e caracteres de controle
de `scripts/validar.py`.

## Alternativas descartadas

- **Exceção `!docs/evolution/` no `.gitignore`:** aumenta risco operacional de versionar arquivos
  privados locais em `docs/` e exige exceção especial em `scripts/validar.py`.

## Gatilho de revisão

Se no futuro os arquivos privados locais forem movidos definitivamente para fora de `docs/`.
