# ADR-002 — Resolução da tensão de concorrência de agentes (§14.4 × `agents/README.md`)

- **Data:** 2026-12-06
- **Status:** Aprovado pelo DEV

## Contexto

`agents/README.md` define dois limites distintos:
1. No modo **dev sozinho** (padrão): no máximo **2 agentes** (`arquiteto-software` em decisão de
   uma via; `especialista-seguranca` ou `auditor-entrega` em alto risco).
2. No dimensionamento por porte de `scripts/orquestrar_fatias.py`: `pequeno=1`, `medio=2`,
   `grande=4` (ou `--teto`).

Sem distinção explícita, um agente pode interpretar o teto do orquestrador como autorização para
lançar múltiplos subagentes LLM pagos automaticamente numa sessão solo.

## Decisão

Separar explicitamente os dois escopos em `agents/README.md` e em `references/14-3-4-ferramenta-agentes.md`:

1. **Sessão interativa de dev sozinho (padrão):** **0 subagentes** por padrão; teto de **no máximo
   2 subagentes LLM**, acionados apenas nos momentos justificados do §14.4.
2. **Orquestrador em background (`scripts/orquestrar_fatias.py`):** destina-se a **workers
   determinísticos ou isolados** com fatias disjuntas comprovadas. Concorrência padrão conservadora
   (`--max-paralelo 2`), podendo escalar até o teto do porte (`grande=4` ou `--teto`) **somente
   quando previsto em plano aprovado pelo DEV**. O orquestrador nunca lança sessões pagas de LLM
   por conta própria.

## Alternativas descartadas

- **Reduzir `PORTE_TETO["grande"]` para 2:** quebraria testes e casos legítimos de lote grande com
  workers locais determinísticos.
- **Remover o limite de 2 no modo solo:** multiplicaria consumo de tokens e contexto em tarefas
  rotineiras (§14.4).

## Gatilho de revisão

Quando houver telemetria real de benchmarks (Fase 6) mostrando ganho ou perda consistente em
diferentes limites de paralelismo local.
