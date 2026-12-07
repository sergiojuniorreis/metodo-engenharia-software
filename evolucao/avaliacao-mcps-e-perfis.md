# Fase 3 — Perfis de Ferramentas e Avaliação de MCPs Opcionais

Avaliação conforme a escada de componentes (§10) e as exigências de cadeia de suprimentos (§14.3,
§14.6 item 15). **Nenhuma integração externa abaixo é obrigatória**; o núcleo MES Classic e a
extensão local `extensions/mes-mcp/` funcionam 100% offline.

## Perfis de ferramentas (carregamento mínimo por contexto)

| Perfil | Ferramentas locais / CLI prioritárias | MCPs opcionais candidatos (só com necessidade medida) |
|---|---|---|
| `core` | `scripts/validar.py`, `scripts/detectar_linguagem.py`, `scripts/medir_contexto.py`, Git | `mes-mcp` (STDIO local read-only) |
| `backend` | CLI de busca/lint/teste da linguagem (§17.9), `ast-grep` CLI | Serena (local) · Context7 (remoto opt-in) |
| `frontend` | ESLint, Prettier, Vitest, Playwright CLI, axe-core | Chrome DevTools MCP (perfil isolado) · Context7 |
| `design` | `DESIGN.md`, design tokens versionados, Playwright visual, `axe-core`; opcionais sob demanda: UI/UX Pro Max (CLI/script), Impeccable (CLI detector) | Penpot MCP (self-hosted) ou Figma MCP (só se já usado) |
| `qa` | Runners determinísticos na CI (unittest/pytest/vitest/playwright) | Playwright MCP (apenas exploração interativa) |
| `devops` | `gh` CLI, `gitleaks`, `actionlint`, `trivy` | GitHub MCP (somente leitura por padrão, token mínimo) |
| `security` | `scripts/validar.py`, `gitleaks`, `semgrep`/`ast-grep`/`trivy` CLI | Sem servidor remoto obrigatório |

> **Regra §10:** prefira CLI nativa quando entregar o mesmo resultado sem overhead de schemas MCP.
> Não implemente proxy genérico de MCPs no MVP nem carregue todos os perfis em todas as sessões.

## Avaliação de integrações candidatas (sem instalação automática)

| Ferramenta | Uso pretendido | Rede / Custo | Cautela de licença e segurança | Alternativa local gratuita | Decisão atual |
|---|---|---|---|---|---|
| **Serena** | Navegação semântica por símbolo e referências | Local (sem API paga) | Verificar licença do componente principal (MIT/GPL conforme revisão) e custo de indexação | `rg`/Grep + leitura dirigida (§18) | **Adiar** até medir gargalo em monorepo grande |
| **ast-grep** | Busca e regras estruturais AST | Local, gratuita | Conferir versão exata no §14.3; preferir **CLI determinística** | `ast-grep` CLI direta | **Preferir CLI** antes de MCP |
| **Context7** | Docs de bibliotecas versionadas | **Remoto** (cotas/rede) | Conector aberto não equivale a backend aberto; sujeito a cota e privacidade | Docs oficiais da versão instalada (§14.3) | **Opt-in explícito**, nunca obrigatório |
| **Chrome DevTools MCP** | Diagnóstico de performance/layout web | Local | Usar **perfil isolado de navegador**, nunca sessão pessoal/cookies sensíveis | DevTools manual / Lighthouse CLI | **Sob demanda** (projetos web) |
| **Playwright MCP** | Exploração visual e interação no navegador | Local | Não substitui suíte Playwright versionada e determinística na CI (§16.6.7) | `npx playwright test` na CI | **Complementar** (exploração) |
| **Penpot MCP** | Design open-source | Self-hosted ou nuvem | Avaliar custo operacional (Docker/RAM) antes de subir servidor | Tokens CSS/JSON versionados no repo | **Sob demanda** (projetos com UI) |
| **Figma MCP** | Leitura de design existente no Figma | **Proprietário / remoto** | Limites de plano e token de acesso; nunca obrigatório | Penpot ou tokens locais | **Só se o projeto já usar Figma** |
| **GitHub MCP** | Issues, PRs, CI | Remoto (API GitHub) | Token de menor privilégio; leitura por padrão; mutações exigem OK do DEV | `gh` CLI já instalada e auditável | **Preferir `gh` CLI** no modo atual |
| **Google Developer Knowledge MCP** | Documentação Google/Cloud | Remoto (cotas/auth) | Serviço externo; só quando projeto usa stack Google/Cloud | Documentação oficial direta | **Sob demanda** |
| **UI/UX Pro Max** | Consulta de padrões UI/UX, estilos, paletas e tipografia por domínio | Local (CLI npm / scripts Python) | Licença **MIT** (`nextlevelbuilder/ui-ux-pro-max-skill`); instalar só no ambiente autorizado (§14.3); nunca obrigatório | §16.6 + `DESIGN.md` do projeto | **Opcional sob demanda (perfil `design`)** |
| **Impeccable** | Detector anti-slop determinístico (sem LLM) e refinamento visual | Local (CLI Node/Rust) | Licença **Apache-2.0** (`pbakaus/impeccable`, preservar `NOTICE.md`); diagnóstico apenas — nunca único juiz estético nem substituto de `axe-core`/teclado | Revisão renderizada + `axe-core` + teclado | **Opcional sob demanda (perfil `design`)** |

## Evidência do experimento controlado (Gate 3)

Os números reais de comparação **leitura integral × progressive disclosure (`mes_get_rules`) ×
CLI vs MES-MCP STDIO (cache frio e quente)** são reproduzidos por
`python -I evolucao/benchmark_contexto.py`.
