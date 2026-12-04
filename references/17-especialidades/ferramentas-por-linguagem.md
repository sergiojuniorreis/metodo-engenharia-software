# §17.9 — Ferramentas de prova por linguagem

Carregue quando uma exigência do método pede evidência de ferramenta — teste, mutação, análise
estática, auditoria de dependências, varredura de segredo — e é preciso saber **qual comando
roda**. A tabela é um menu, não uma obrigação: ferramenta entra pelo §14.3, com versão fixada no
projeto, e o que já existe no repositório vence a sugestão daqui.

| Prova | Python | TypeScript / JavaScript | Java / Kotlin | Go | C# / .NET | Rust |
|---|---|---|---|---|---|---|
| Teste | `python -m pytest` | `npm test` (Vitest ou Jest) | `mvn -B verify` ou `./gradlew test` (JUnit 5) | `go test ./...` | `dotnet test` | `cargo test` |
| Cobertura | `pytest --cov` (coverage.py) | `vitest --coverage` | JaCoCo | `go test -cover ./...` | coverlet | cargo-llvm-cov |
| Mutação (§17.8) | mutmut | StrykerJS | PIT | go-mutesting | Stryker.NET | cargo-mutants |
| Lint e formatação | `ruff check` · `ruff format` | ESLint · Prettier | Spotless · ktlint | `go vet` · `gofmt` · staticcheck | `dotnet format` | `cargo clippy` · `cargo fmt` |
| Hook de pré-commit | `pre-commit` (ruff) | **Husky + lint-staged** (ESLint · Prettier) | Spotless / `pre-commit` | `pre-commit` (`go vet` · `gofmt`) | Husky.Net / `dotnet format` | `pre-commit` (`cargo clippy` · `cargo fmt`) |
| Análise estática de segurança | bandit ou Semgrep | Semgrep | SpotBugs + FindSecBugs ou Semgrep | gosec | analisadores Roslyn ou Semgrep | `cargo clippy` + revisão de `unsafe` |
| Auditoria de dependências (§14.6 item 15) | `pip-audit` | `npm audit` | OWASP Dependency-Check | `govulncheck ./...` | `dotnet list package --vulnerable` | `cargo audit` |
| Tipos | mypy ou pyright | `tsc --noEmit` | compilador | compilador | compilador | compilador |
| Segredo no histórico (§14.6 item 9) | gitleaks | gitleaks | gitleaks | gitleaks | gitleaks | gitleaks |

## Como usar

- **Comando único** (§5): o projeto junta as provas que adotou num só comando (ex.: `make check`,
  `npm run check`, script na raiz), o mesmo local e na CI.
- **Nível trivial**: teste e lint. **Padrão**: mais tipos e auditoria de dependências na CI.
  **Alto risco**: mais mutação nas guardas novas e análise estática de segurança (§14.0).
- **Mutação é cara**: rode só sobre os arquivos da mudança, não sobre o projeto inteiro.
- **Ferramenta que não existe no projeto** entra com o passo a passo do §14.3; até lá, a linha do
  relatório diz "não se aplica — ferramenta não adotada" e a dívida fica registrada.
- **Kit de início** (`scripts/iniciar_projeto.py`) já cria a CI com teste e gitleaks para a
  linguagem escolhida, além de gerar sempre `AGENTS.md` e `CLAUDE.md` (Claude Code e Antigravity).
  Em Python e TypeScript, cria também o lint, a formatação e o pré-commit, com o passo a passo do
  §14.3 em `docs/lint-e-formatacao.md`:
  - Python: `ruff.toml`, com ruff 0.17.6.
  - TypeScript / JavaScript: `eslint.config.mjs`, `.prettierrc.json`, `.prettierignore`,
    `.husky/pre-commit`, `.lintstagedrc.json` e o workflow do GitHub Actions
    `.github/workflows/lint.yml` (disparado em `pull_request` rodando `npx eslint .` e
    `npx prettier --check .`), além de `.github/dependabot.yml`, com ESLint 10.15.0,
    typescript-eslint 8.74.0, TypeScript 6.0.3, Prettier 3.10.1 (conferidas em 2026-11-24),
    Husky 9.1.7, lint-staged 17.6.3 e as versões mais recentes das GitHub Actions fixadas por SHA
    (`actions/checkout` v7.0.1, `actions/setup-node` v7.2.0, `gitleaks/gitleaks-action` v3.0.0 —
    conferidas em 2026-12-03). O hook de pré-commit roda ESLint (`eslint --fix`) e Prettier
    (`prettier --write`) apenas nos arquivos em stage, seguindo sempre a **documentação oficial da
    versão instalada** (§14.3 — ex.: `.husky/pre-commit` apenas com `npx lint-staged`, sem
    `husky.sh` depreciado na v9+).
  - As outras linguagens usam o lint e o pré-commit da tabela acima, adotados pelo §14.3.
- **Lint e pré-commit no trabalho dos agentes**: o `engenheiro-full-stack` roda o lint na linha de
  base e a cada passo, roda o Prettier só nos arquivos que tocou, mantém o hook de pré-commit
  ativo (em JS/TS, Husky + lint-staged com ESLint e Prettier, seguindo a documentação oficial da
  versão instalada) e nunca usa `--no-verify`. O `arquiteto-software` escreve como regra de
  lint toda fronteira que dá para travar assim, como o import proibido do núcleo para o domínio. O
  `auditor-entrega` trata o lint e o pré-commit como passos da régua.
- **Prettier mantém o fim de linha** (`"endOfLine": "auto"`). O Markdown dos modelos do método fica
  no `.prettierignore`, para a primeira CI não nascer vermelha. Formatar esse Markdown é um commit
  próprio, de nível trivial.
