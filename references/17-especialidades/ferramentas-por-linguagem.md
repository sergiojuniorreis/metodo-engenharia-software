# §17.9 — Ferramentas de prova por linguagem

Carregue quando uma exigência do método pede evidência de ferramenta — teste, mutação, análise
estática, lint, formatação, pré-commit, auditoria de dependências, varredura de segredo — e é
preciso saber **qual comando roda**. O método identifica automaticamente a linguagem do projeto
com `scripts/detectar_linguagem.py` (por manifesto ou extensão) e aplica as ferramentas corretas
da linguagem tanto **localmente** quanto na **CI de Pull Request no GitHub** (`.github/workflows/lint.yml`
e `.github/workflows/ci.yml`). A tabela abaixo é o padrão oficial; o que já existe configurado no
repositório vence a sugestão daqui, e toda ferramenta entra pelo §14.3 seguindo sempre a
**documentação oficial da versão instalada**.

| Prova | Python | TypeScript / JavaScript | Java / Kotlin | Go | C# / .NET | Rust | PHP | Ruby | Dart / Flutter |
|---|---|---|---|---|---|---|---|---|---|
| Teste | `python -m pytest` | `npm test` (Vitest ou Jest) | `./mvnw -B verify` ou `./gradlew test` | `go test ./...` | `dotnet test` | `cargo test` | `vendor/bin/phpunit` | `bundle exec rspec` | `dart test` |
| Cobertura | `pytest --cov` | `vitest --coverage` | JaCoCo | `go test -cover ./...` | coverlet | cargo-llvm-cov | PHPUnit `--coverage` | SimpleCov | `dart test --coverage` |
| Mutação (§17.8) | mutmut | StrykerJS | PIT | go-mutesting | Stryker.NET | cargo-mutants | Infection | Mutant | — |
| Lint e formatação | `ruff check` · `ruff format` | ESLint · Prettier | Spotless · Checkstyle / ktlint | `golangci-lint` · `go vet` · `gofmt` | `dotnet format` | `cargo clippy` · `cargo fmt` | PHP-CS-Fixer · PHPStan | RuboCop | `dart analyze` · `dart format` |
| Hook de pré-commit | **`pre-commit`** (`ruff-pre-commit`) | **Husky + lint-staged** (ESLint · Prettier) | **Lefthook** (Spotless / ktlint) | **Lefthook** (`gofmt` · `golangci-lint`) | **Husky.Net** (`dotnet format`) | **Lefthook** (`cargo fmt` · `cargo clippy`) | **Lefthook** (PHP-CS-Fixer · PHPStan) | **Lefthook** (RuboCop) | **Lefthook** (`dart format` · `dart analyze`) |
| Análise estática de segurança | bandit ou Semgrep | Semgrep | SpotBugs + FindSecBugs ou Semgrep | gosec | analisadores Roslyn ou Semgrep | `cargo clippy` + revisão de `unsafe` | Psalm / Semgrep | Brakeman | `dart analyze` |
| Auditoria de dependências (§14.6 item 15) | `pip-audit` | `npm audit` | OWASP Dependency-Check | `govulncheck ./...` | `dotnet list package --vulnerable` | `cargo audit` | `composer audit` | `bundle audit` | `dart pub outdated` |
| Tipos | mypy ou pyright | `tsc --noEmit` | compilador | compilador | compilador | compilador | PHPStan / Psalm | Sorbet / Steep | compilador |
| Segredo no histórico (§14.6 item 9) | gitleaks | gitleaks | gitleaks | gitleaks | gitleaks | gitleaks | gitleaks | gitleaks | gitleaks |

## Como usar

- **Detecção automática da linguagem**: rode `python -I scripts/detectar_linguagem.py <pasta>`
  (ou `--json` / `--rodar`) para identificar a(s) linguagem(ns) pelos arquivos de manifesto
  (`pyproject.toml`, `package.json`, `pom.xml`/`build.gradle*`, `go.mod`, `*.csproj`/`*.sln`,
  `Cargo.toml`, `composer.json`, `Gemfile`, `pubspec.yaml`) ou extensões, e executar as ferramentas
  corretas de lint, formatação e testes.
- **Comando único** (§5): o projeto junta as provas que adotou num só comando (ex.: `make check`,
  `npm run check`, script na raiz), o mesmo local e na CI.
- **Nível trivial**: teste e lint. **Padrão**: mais tipos e auditoria de dependências na CI.
  **Alto risco**: mais mutação nas guardas novas e análise estática de segurança (§14.0).
- **Mutação é cara**: rode só sobre os arquivos da mudança, não sobre o projeto inteiro.
- **Ferramenta que não existe no projeto** entra com o passo a passo do §14.3; até lá, a linha do
  relatório diz "não se aplica — ferramenta não adotada" e a dívida fica registrada.
- **Kit de início** (`scripts/iniciar_projeto.py`) detecta automaticamente a linguagem
  (`--linguagem auto`, padrão) ou aceita escolha explícita, gera sempre `AGENTS.md` e `CLAUDE.md`
  (Claude Code e Antigravity), e cria para **todas as 9 linguagens**:
  - `.github/workflows/ci.yml` (lint + testes da linguagem + `gitleaks` + job `autorizacao-dev` com
    `environment: aprovacao-merge` exigindo aprovação manual do DEV no PR antes do merge, §17.5);
  - `.github/workflows/lint.yml` (disparado em `pull_request` com o linter e o formatador corretos
    da linguagem e as versões mais recentes das GitHub Actions fixadas por SHA completo);
  - `.github/dependabot.yml` (mantém todas as GitHub Actions atualizadas);
  - Hook de pré-commit equivalente ao Husky + `lint-staged` e passo a passo §14.3 em
    `docs/lint-e-formatacao.md` (versões conferidas nos releases oficiais em 2026-12-06):
    - **Python**: `ruff.toml` (Ruff 0.17.6) + `.pre-commit-config.yaml` (`pre-commit` 4.7.0 + `astral-sh/ruff-pre-commit` v0.17.6).
    - **TypeScript / JavaScript**: `eslint.config.mjs`, `.prettierrc.json`, `.prettierignore`,
      `.husky/pre-commit` (v9+: apenas `npx lint-staged`, sem `husky.sh`), `.lintstagedrc.json`
      (ESLint 10.15.0, typescript-eslint 8.74.0, TypeScript 6.0.3, Prettier 3.10.1, Husky 9.1.7,
      lint-staged 17.6.3).
    - **Java / Kotlin**: `lefthook.yml` (Lefthook 2.3.1 + Spotless 8.12.0 Gradle / 3.12.0 Maven + ktlint 1.8.0).
    - **Go**: `.golangci.yml` + `lefthook.yml` (Lefthook 2.3.1 + `golangci-lint` 2.15.0 + `gofmt`; na CI `golangci/golangci-lint-action` v9.3.0).
    - **C# / .NET**: `.husky/pre-commit` + `.husky/task-runner.json` (Husky.Net 0.9.1 + `dotnet format`).
    - **Rust**: `lefthook.yml` (Lefthook 2.3.1 + `cargo fmt` + `cargo clippy`).
    - **PHP**: `lefthook.yml` (Lefthook 2.3.1 + PHP-CS-Fixer 3.95.33 + PHPStan).
    - **Ruby**: `lefthook.yml` (Lefthook 2.3.1 + RuboCop 1.93.0).
    - **Dart / Flutter**: `lefthook.yml` (Lefthook 2.3.1 + `dart format` + `dart analyze`).
  - GitHub Actions fixadas por SHA completo (conferidas em 2026-12-06): `actions/checkout` v7.0.1,
    `actions/setup-python` v7.1.0, `actions/setup-node` v7.2.0, `actions/setup-java` v6.3.0,
    `actions/setup-go` v7.1.0, `actions/setup-dotnet` v6.1.0, `dtolnay/rust-toolchain` stable,
    `golangci/golangci-lint-action` v9.3.0, `shivammathur/setup-php` 2.40.0, `ruby/setup-ruby` v1.348.0,
    `dart-lang/setup-dart` v1.8.2 e `gitleaks/gitleaks-action` v3.0.0.
- **Lint e pré-commit no trabalho dos agentes**: o `engenheiro-full-stack` identifica a linguagem do
  projeto, roda o lint na linha de base e a cada passo, formata só os arquivos que tocou, mantém o
  hook de pré-commit ativo (seguindo sempre a **documentação oficial da versão instalada**) e nunca
  usa `--no-verify`. O `arquiteto-software` escreve como regra de lint toda fronteira que dá para
  travar assim. O `auditor-entrega` trata lint, formatação e pré-commit como passos da régua.
- **Prettier mantém o fim de linha** (`"endOfLine": "auto"`). O Markdown dos modelos do método fica
  no `.prettierignore`, para a primeira CI não nascer vermelha. Formatar esse Markdown é um commit
  próprio, de nível trivial.
