# Fase 4 — Avaliação de Design Engineering sobre §16.6 (Escada de Componentes §10)

## Diagnóstico do que o método já cobre

Antes de criar novos agentes, auditamos a cobertura existente em `references/16-modulos/front-end.md`
(§16.6) e `agents/README.md`:

- **Já coberto em §16.6:** decisão de renderização no §3 (§16.6.1), eliminação de cascatas (§16.6.2),
  orçamento de bundle e Core Web Vitals (§16.6.3), composição de componentes (§16.6.4), acessibilidade
  WCAG 2.2 AA com HTML semântico, teclado, foco, contraste, `prefers-reduced-motion` e **roteiro
  manual obrigatório** além de `axe-core` (§16.6.5), segurança no cliente (§16.6.6) e pirâmide de
  testes com Vitest/Testing Library/Playwright/regressão visual (§16.6.7).
- **Decisão pela escada §10:** **não criar os 3 agentes candidatos** (`especialista-ui-ux`,
  `engenheiro-frontend`, `auditor-design`) no núcleo `agents/` neste momento. Este repositório do
  método é CLI/Markdown puro sem interface web; adicionar 3 agentes sem lacuna medida aumentaria
  contexto fixo (descrições carregadas em toda sessão) e manutenção sem benefício comprovado.
  Gatilho de criação: primeiro projeto real com UI complexa em que `engenheiro-full-stack` +
  §16.6 demonstre lacuna recorrente de fluxo/auditoria visual.

## Fluxo proporcional por complexidade (quando houver projeto com UI)

| Complexidade | Fluxo obrigatório | Ferramentas opcionais (sob demanda) |
|---|---|---|
| **Alteração visual pequena** | Reutilizar design system/tokens existentes → validar estados afetados (loading, vazio, erro, sucesso, foco, teclado, responsivo) → testes existentes | Sem prototipagem nem múltiplos agentes |
| **Interface nova / reformulação** | Requisitos e usuários (§3) → fluxo → protótipo → aprovação do dono → tokens semânticos/componentes → implementação → testes funcional/acessibilidade/visual → auditoria humana | Storybook (estados), Style Dictionary (tokens multiplataforma), Playwright + baseline visual aprovado, axe-core, Lighthouse CI, Penpot/Figma MCP (só se já adotado) |

## Invariantes de qualidade visual e acessibilidade

1. Preservar identidade visual, marca, tipografia, hierarquia e assets aprovados; nunca alterar sem
   justificativa documentada e aprovação do dono.
2. Tratar sempre os estados: carregamento, vazio, erro, sucesso, permissões, foco visível,
   responsividade e navegação completa por teclado.
3. **Testes visuais exigem baseline aprovado:** nunca atualizar snapshots automaticamente para
   silenciar regressão; controlar viewport, fontes, animações e dados determinísticos.
4. **Acessibilidade WCAG 2.2 AA não se declara só com scanner automático:** `axe-core` cobre parte
   das violações; teste manual de teclado e leitor de tela continua obrigatório (§16.6.5).
5. Projetos sem UI (CLIs, bibliotecas, APIs puras, este repositório) **não** instalam Penpot,
   Figma, Storybook nem Playwright.
