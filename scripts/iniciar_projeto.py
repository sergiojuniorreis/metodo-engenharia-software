"""Kit de início de projeto: cria no repositório a estrutura que o método pressupõe.

Detecta automaticamente a linguagem do projeto (--linguagem auto, padrão) ou aceita escolha explícita:
  python, typescript, java, go, csharp, rust, php, ruby, dart, outra.

Cria (sem sobrescrever o que já existe):
  AGENTS.md, CLAUDE.md                      camada quente (§18; CLAUDE.md serve Claude Code e Antigravity)
  docs/estudo-de-abordagem.md               §3, para preencher
  docs/adr/0001-registro-de-decisoes.md      primeiro ADR
  .github/workflows/ci.yml                  lint + testes da linguagem + gitleaks + portão autorizacao-dev (aprovacao-merge)
  .github/workflows/lint.yml                linter e formatador oficiais da linguagem nos pull requests
  .github/dependabot.yml                    mantém GitHub Actions nas versões mais recentes
  .gitignore                                segredos e lixo comum
  configs de lint, formatação e pré-commit  equivalentes por linguagem (§17.9)
  docs/lint-e-formatacao.md                 passo a passo §14.3 seguindo a documentação oficial da versão instalada
e roda `git init` se a pasta ainda não é repositório.

Uso:
  python -I iniciar_projeto.py <pasta> --nome "Meu projeto" [--linguagem auto|python|typescript|...]
"""
import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path

RAIZ_METODO = Path(__file__).resolve().parent.parent


def _carregar_detector():
    caminho = Path(__file__).resolve().parent / "detectar_linguagem.py"
    spec = importlib.util.spec_from_file_location("detectar_linguagem", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.detectar_linguagens


detectar_linguagens = _carregar_detector()

# GitHub Actions nas versões mais recentes via SHA completo (§17.5, §17.6); conferidas em 2026-12-06.
CHECKOUT = "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1"
SETUP_PYTHON = "actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0"
SETUP_NODE = "actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce # v7.2.0"
SETUP_JAVA = "actions/setup-java@d1374f8ac74474200d16ef8ecee22c7ae7a51880 # v6.3.0"
SETUP_GO = "actions/setup-go@d8cbb8045d7f43706b9177cceb36c1f91a6644d5 # v7.1.0"
SETUP_DOTNET = "actions/setup-dotnet@0f4a354dd5547a28c70b7853dbd95d5b67886e73 # v6.1.0"
SETUP_RUST = "dtolnay/rust-toolchain@39008827e6b4319a349e9a42dfc90579dd25f1ca # stable"
SETUP_PHP = "shivammathur/setup-php@eb7c497e18156a6bbabfef1d3a82760b9eda3962 # 2.40.0"
SETUP_RUBY = "ruby/setup-ruby@7eaac3fe3108dfb746bef3a3c1a21344d57923c7 # v1.348.0"
SETUP_DART = "dart-lang/setup-dart@2286a0c042b44434fe26d292bbce8d34f7ec662b # v1.8.2"
GOLANGCI_LINT_ACTION = "golangci/golangci-lint-action@ba0d7d2ec06a0ea1cb5fa41b2e4a3ab91d21278a # v9.3.0"
GITLEAKS = "gitleaks/gitleaks-action@e0c47f4f8be36e29cdc102c57e68cb5cbf0e8d1e # v3.0.0"

TESTE = {
    "python": ["if [ -f requirements.txt ]; then python -m pip install -r requirements.txt; fi",
               "python -m pip install pytest==8.3.4", "python -m pytest"],
    "typescript": ["npm ci", "npm test"],
    "java": ["if [ -f mvnw ]; then ./mvnw -B verify; elif [ -f gradlew ]; then ./gradlew test; else mvn -B verify; fi"],
    "go": ["go vet ./...", "go test ./..."],
    "csharp": ["dotnet test"],
    "rust": ["cargo test"],
    "php": ["composer install --no-interaction", "vendor/bin/phpunit"],
    "ruby": ["bundle install", "bundle exec rspec"],
    "dart": ["dart pub get", "dart test"],
    "outra": ["echo 'Defina o comando de teste do projeto neste passo (§5, comando único)' && exit 1"],
}

# Ferramentas de lint, formatação e pré-commit (§17.9), conferidas nos releases oficiais em 2026-12-06.
RUFF = "ruff==0.17.6"
NPM_LINT = ("eslint@10.15.0 @eslint/js@10.0.1 typescript-eslint@8.74.0 "
            "typescript@6.0.3 prettier@3.10.1 husky@9.1.7 lint-staged@17.6.3")

LINT = {
    "python": [f"python -m pip install {RUFF}", "ruff check .", "ruff format --check ."],
    "typescript": ["npm run lint"],
    "java": ["if [ -f mvnw ]; then ./mvnw -B spotless:check; elif [ -f gradlew ]; then ./gradlew spotlessCheck; else mvn -B spotless:check; fi"],
    "go": ["test -z \"$(gofmt -l .)\""],
    "csharp": ["dotnet format --verify-no-changes"],
    "rust": ["cargo fmt --all -- --check", "cargo clippy --all-targets --all-features -- -D warnings"],
    "php": ["vendor/bin/php-cs-fixer fix --dry-run --diff"],
    "ruby": ["bundle exec rubocop"],
    "dart": ["dart format --output=none --set-exit-if-changed .", "dart analyze --fatal-infos"],
}

SETUP_RUNTIME = {
    "python": f"""      - uses: {SETUP_PYTHON}
        with:
          python-version: "3.12"
""",
    "typescript": f"""      - uses: {SETUP_NODE}
        with:
          node-version: "24"
""",
    "java": f"""      - uses: {SETUP_JAVA}
        with:
          distribution: temurin
          java-version: "21"
""",
    "go": f"""      - uses: {SETUP_GO}
        with:
          go-version: "1.24"
""",
    "csharp": f"""      - uses: {SETUP_DOTNET}
        with:
          dotnet-version: "9.0.x"
""",
    "rust": f"""      - uses: {SETUP_RUST}
        with:
          components: rustfmt, clippy
""",
    "php": f"""      - uses: {SETUP_PHP}
        with:
          php-version: "8.4"
""",
    "ruby": f"""      - uses: {SETUP_RUBY}
        with:
          ruby-version: "3.4"
          bundler-cache: true
""",
    "dart": f"""      - uses: {SETUP_DART}
        with:
          sdk: stable
""",
}

RUFF_TOML = """# Lint e formatação do projeto (§17.9). Passo a passo: docs/lint-e-formatacao.md.
line-length = 100

[lint]
# E/W estilo, F erros prováveis, I ordem dos imports, B armadilhas comuns, UP sintaxe antiga.
select = ["E", "F", "W", "I", "B", "UP"]
"""

PRE_COMMIT_PY = """# Hook de pré-commit oficial do Ruff (pre-commit 4.7.0 + ruff-pre-commit v0.17.6, §17.9).
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.17.6
    hooks:
      - id: ruff-check
        args: [--fix]
      - id: ruff-format
"""

ESLINT_CONFIG = """// Lint do projeto (§17.9). Passo a passo: docs/lint-e-formatacao.md.
// Formatação é do Prettier; o ESLint cuida de erro provável e de fronteira (no-restricted-imports).
import js from "@eslint/js";
import { defineConfig, globalIgnores } from "eslint/config";
import tseslint from "typescript-eslint";

export default defineConfig([
  globalIgnores(["dist/", "coverage/", "node_modules/"]),
  js.configs.recommended,
  tseslint.configs.recommended,
]);
"""

PRETTIERRC = """{
  "printWidth": 100,
  "endOfLine": "auto"
}
"""

PRETTIERIGNORE = """dist/
coverage/
package-lock.json
# Markdown dos modelos do método: formatá-lo é commit próprio, de nível trivial. Para formatar,
# tire esta linha e rode `npm run format -- "**/*.md"` num commit só de formatação.
*.md
"""

HUSKY_PRE_COMMIT_TS = "npx lint-staged\n"

LINTSTAGEDRC = """{
  "*.{js,jsx,mjs,cjs,ts,tsx,mts,cts}": [
    "eslint --fix",
    "prettier --write"
  ],
  "*.{json,css,scss,html,yml,yaml,md}": [
    "prettier --write"
  ]
}
"""

GOLANGCI_YML = """# Configuração oficial golangci-lint v2 (2.15.0, §17.9).
version: "2"
linters:
  default: standard
formatters:
  enable:
    - gofmt
"""

LEFTHOOK_GO = """# Hook de pré-commit (Lefthook 2.3.1 + golangci-lint 2.15.0 + gofmt, §17.9).
pre-commit:
  parallel: true
  commands:
    gofmt:
      glob: "*.go"
      run: gofmt -w {staged_files}
      stage_fixed: true
    golangci-lint:
      glob: "*.go"
      run: golangci-lint run --new
"""

HUSKY_PRE_COMMIT_CS = "dotnet husky run --task format-staged\n"

HUSKY_TASK_RUNNER_CS = """{
  "tasks": [
    {
      "name": "format-staged",
      "command": "dotnet",
      "args": ["format", "--include", "${staged}"]
    }
  ]
}
"""

LEFTHOOK_RUST = """# Hook de pré-commit (Lefthook 2.3.1 + cargo fmt + cargo clippy, §17.9).
pre-commit:
  parallel: false
  commands:
    rust-fmt:
      glob: "*.rs"
      run: cargo fmt --all -- --check
    rust-clippy:
      glob: "*.rs"
      run: cargo clippy --all-targets --all-features -- -D warnings
"""

LEFTHOOK_JAVA = """# Hook de pré-commit (Lefthook 2.3.1 + Spotless 8.12.0/3.12.0 + ktlint 1.8.0, §17.9).
pre-commit:
  commands:
    spotless-check:
      glob: "*.{java,kt,kts}"
      run: if [ -f mvnw ]; then ./mvnw -B spotless:check; elif [ -f gradlew ]; then ./gradlew spotlessCheck; else mvn -B spotless:check; fi
"""

LEFTHOOK_PHP = """# Hook de pré-commit (Lefthook 2.3.1 + PHP-CS-Fixer 3.95.33 + PHPStan, §17.9).
pre-commit:
  commands:
    php-cs-fixer:
      glob: "*.php"
      run: vendor/bin/php-cs-fixer fix {staged_files}
      stage_fixed: true
    phpstan:
      glob: "*.php"
      run: if [ -f vendor/bin/phpstan ]; then vendor/bin/phpstan analyse --no-progress; fi
"""

LEFTHOOK_RUBY = """# Hook de pré-commit (Lefthook 2.3.1 + RuboCop 1.93.0, §17.9).
pre-commit:
  commands:
    rubocop:
      glob: "*.rb"
      run: bundle exec rubocop --force-exclusion --parallel -- {staged_files}
"""

LEFTHOOK_DART = """# Hook de pré-commit (Lefthook 2.3.1 + dart format + dart analyze, §17.9).
pre-commit:
  parallel: false
  commands:
    dart-format:
      glob: "*.dart"
      run: dart format {staged_files}
      stage_fixed: true
    dart-analyze:
      glob: "*.dart"
      run: dart analyze --fatal-infos
"""

DEPENDABOT_YML = """# Mantém atualizadas as GitHub Actions fixadas por SHA na CI (§17.5, §17.6).
version: 2
updates:
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: weekly
"""

BLOCO_PROTECAO_APROVACAO = """- **Proteção de branch no GitHub (`main`):** ative Branch Protection / Ruleset na `main` proibindo
  **push direto**, exigindo Pull Request e exigindo todos os checks da CI (`testes`, `lint` e
  `autorizacao-dev`) 100% verdes **após todo push** antes de qualquer merge (§17.5).
- **Autorização obrigatória do DEV (`aprovacao-merge`):** em *Settings → Environments*, crie o
  ambiente `aprovacao-merge` com **Required reviewers** apontando para o DEV responsável. Em todo
  PR, após os testes e o lint ficarem 100% verdes, o job `autorizacao-dev` pausa o workflow até o
  DEV aprovar manualmente antes de finalizar o merge. O commit local também só ocorre após testes
  e hook de pré-commit 100% verdes **antes do commit** e autorização explícita do DEV.
"""

GUIA_LINT_PY = f"""# ruff 0.17.6 + pre-commit 4.7.0 — configuração

Para que serve aqui: lint (erro provável, import, armadilha), formatação e hook de `pre-commit` do
Python.
Por que não a alternativa: flake8 + isort + black são três ferramentas e três configurações.
Onde roda: no `pre-commit` local (`.pre-commit-config.yaml` com `astral-sh/ruff-pre-commit`
v0.17.6), em todo PR (`.github/workflows/lint.yml`) e na CI (`.github/workflows/ci.yml`), antes do
teste.
Quem opera: quem altera código (`engenheiro-full-stack`); o auditor confere o código de saída.
Custo e licença: gratuito, MIT.

> **Regra obrigatória (§14.3):** siga sempre a **documentação oficial da versão instalada**
> (`docs.astral.sh/ruff`, `pre-commit.com`).

## Pré-requisitos

- Python 3 instalado: `python --version` (no Windows sem `python`, `py -3 --version`).

## Instalar

1. `python -m pip install {RUFF} pre-commit==4.7.0` → termina com `Successfully installed`.
2. `pre-commit install` → ativa `.pre-commit-config.yaml` no Git local.

## Configurar

- `ruff.toml`, `.pre-commit-config.yaml` e `.github/workflows/lint.yml` já criados pelo kit.
- Regra desligada numa linha só com motivo: `# noqa: E501 — <motivo>`. Sem motivo, não passa revisão.

## Conferir

- `ruff check .` → `All checks passed!`, código de saída 0 (rodar localmente **antes do commit**).
- `ruff format --check .` → `N files already formatted`, código de saída 0.
- `pre-commit run --all-files` → todos os hooks passam com saída 0.
{BLOCO_PROTECAO_APROVACAO}
## Outra máquina

- Repete-se o passo Instalar (`pip install` + `pre-commit install`). Configs e CI vêm pelo git.

## Quando falhar

- `ruff: command not found` → use `python -m ruff check .`.
- `ruff format --check` acusa arquivo → rode `ruff format <arquivo>` só nos arquivos que você tocou;
  reformatação em massa é commit separado.

## Desfazer

1. `pre-commit uninstall` e `python -m pip uninstall -y ruff pre-commit`.
2. Apague `ruff.toml`, `.pre-commit-config.yaml`, `.github/workflows/lint.yml` e este arquivo.
3. Confira: `python -m ruff --version` falha com `No module named ruff`.
"""

GUIA_LINT_TS = f"""# ESLint 10.15.0 + Prettier 3.10.1 + Husky 9.1.7 + lint-staged 17.6.3 — configuração

Para que serve aqui: o ESLint acha erro provável e fronteira quebrada (import proibido); o Prettier
formata; o Husky + lint-staged rodam os dois no hook de `pre-commit` apenas nos arquivos em stage,
antes de o commit nascer. Cada peça faz uma coisa, sem regra de estilo brigando entre elas.
Por que não a alternativa: Biome junta lint e formatação numa ferramenta; fica ESLint + Prettier +
Husky + lint-staged porque é o padrão do §16.6/§17.9 do método. Projeto que preferir Biome troca
pelo §14.3.
Onde roda: no `pre-commit` local (`npx lint-staged`, via `.husky/pre-commit`), em todo pull request
pelo GitHub Actions (`.github/workflows/lint.yml`, usando sempre as versões mais recentes das actions
fixadas por SHA), sob demanda na máquina do dev e na CI (`.github/workflows/ci.yml`, antes do `npm test`).
Quem opera: quem altera código (`engenheiro-full-stack`); o auditor confere o código de saída, que o
hook não foi pulado (`--no-verify` é proibido) e que **nunca se faz merge com pull request sujo ou
com qualquer erro** (§17.5).
Custo e licença: gratuitos, MIT (ESLint, typescript-eslint, Prettier, Husky, lint-staged) e
Apache-2.0 (TypeScript).

> **Regra obrigatória (§14.3):** ao ajustar ou atualizar qualquer uma destas ferramentas, confira a
> versão instalada (`package.json`/`package-lock.json`) e **sempre siga a documentação oficial da
> versão instalada** (`eslint.org/docs`, `prettier.io/docs`, `typicode.github.io/husky`,
> `github.com/lint-staged/lint-staged`) — nunca copie sintaxe de versão antiga (ex.: `.eslintrc` no
> ESLint v9+/v10 ou `husky.sh` no Husky v9+).

## Pré-requisitos

- Node.js `>=22.22.1` (requisito do `lint-staged@17.6.3`) e npm: `node --version` e `npm --version`.
- Repositório Git inicializado (`git rev-parse --is-inside-work-tree`) e `package.json` na raiz
  (`npm init -y`, se ainda não existe).

## Instalar

1. `npm install --save-dev --save-exact {NPM_LINT}`
   → `added N packages`, com as versões exatas em `devDependencies` e no `package-lock.json`.

## Configurar

- Já criados pelo kit (seguindo a documentação oficial de cada versão):
  - `eslint.config.mjs` (ESLint v10 flat config com `defineConfig` e `globalIgnores`).
  - `.prettierrc.json` (`endOfLine: "auto"` mantém o fim de linha de cada arquivo) e `.prettierignore`.
  - `.husky/pre-commit` (Husky v9+: apenas `npx lint-staged`, sem `husky.sh`).
  - `.lintstagedrc.json` (lint-staged v17: `eslint --fix` e `prettier --write` nos arquivos em stage).
  - `.github/workflows/lint.yml` (workflow do GitHub Actions disparado em `pull_request` rodando
    `npx eslint .` e `npx prettier --check .` com as versões mais recentes das actions fixadas por SHA)
    e `.github/dependabot.yml` (mantém as actions atualizadas).
- Em `package.json`, dentro de `"scripts"`:
  - `"prepare": "husky"`
  - `"lint": "eslint . && prettier --check ."`
  - `"format": "prettier --write"`
- Ative o hook no Git local: `npm run prepare` (equivale a `npx husky`).
- Regra desligada numa linha só com motivo:
  `// eslint-disable-next-line <regra> -- <motivo>`. Sem motivo, não passa revisão.

## Conferir

- `npm run lint` → o ESLint não imprime nada e o Prettier diz
  `All matched files use Prettier code style!`; código de saída 0 (rodar junto com os testes
  localmente **antes do commit**).
- `git config core.hooksPath` → `.husky/_`.
- Teste real do hook: edite um arquivo `.ts`/`.js`, rode `git add <arquivo>` e faça um commit —
  o Husky dispara `npx lint-staged`, que roda ESLint e Prettier só nos arquivos em stage. Um erro de
  lint não corrigível aborta o commit com saída diferente de 0.
{BLOCO_PROTECAO_APROVACAO}
## Outra máquina

- `npm ci` instala as versões exatas pelo `package-lock.json` e dispara `"prepare": "husky"`,
  ativando o hook `.husky/pre-commit` automaticamente. As configs e a CI vêm pelo repositório.

## Quando falhar

- `Cannot find package '@eslint/js'` → dependências não instaladas → `npm ci`.
- Erro de versão do Node ao rodar `lint-staged` → Node abaixo de `22.22.1` → atualize o Node ou
  ajuste a versão travada seguindo a documentação oficial e o §14.3.
- O hook de `pre-commit` não roda no commit → `core.hooksPath` não configurado → rode `npm run prepare`.
- Aviso de `husky.sh` depreciado → mantenha apenas `npx lint-staged` conforme a doc oficial v9+.
- O Prettier acusa arquivo → `npm run format -- <arquivos que você tocou>`; reformatação do projeto
  inteiro é commit separado.
- O hook bloqueia o commit → corrija a causa do erro de lint; nunca pule com `git commit --no-verify`.

## Desfazer

1. `npm uninstall eslint @eslint/js typescript-eslint typescript prettier husky lint-staged`.
2. `git config --unset core.hooksPath`.
3. Apague `eslint.config.mjs`, `.prettierrc.json`, `.prettierignore`, `.husky/pre-commit`,
   `.lintstagedrc.json`, `.github/workflows/lint.yml` e este arquivo; tire os scripts de `package.json`.
4. Confira: `npx --no-install eslint --version` e `npx --no-install husky --version` falham.
"""


def _guia_padrao(titulo, para_que, onde_docs, prerequisito, instalar, conferir, desfazer):
    return f"""# {titulo} — configuração

Para que serve aqui: {para_que}
Onde roda: no hook de `pre-commit` local, em todo PR (`.github/workflows/lint.yml`) e na CI
(`.github/workflows/ci.yml`), antes dos testes.
Quem opera: quem altera código (`engenheiro-full-stack`); o auditor confere o código de saída e que
o hook nunca foi pulado (`--no-verify` é proibido).

> **Regra obrigatória (§14.3):** siga sempre a **documentação oficial da versão instalada**
> ({onde_docs}).

## Pré-requisitos

- {prerequisito}

## Instalar

{instalar}

## Conferir

{conferir}
{BLOCO_PROTECAO_APROVACAO}
## Outra máquina

- Repete-se a ativação do hook local; configs, `lefthook.yml`/`.husky/` e workflows vêm pelo git.

## Quando falhar

- Corrija a causa do erro de lint/formatação antes de commitar; nunca pule com `--no-verify`.
- Reformatação em massa do repositório é sempre um commit separado de nível trivial.

## Desfazer

{desfazer}
"""


GUIAS_EXTRAS = {
    "java": _guia_padrao(
        "Spotless (8.12.0 Gradle / 3.12.0 Maven) + ktlint 1.8.0 + Lefthook 2.3.1",
        "formatação e checagem de estilo Java/Kotlin (Spotless + ktlint) com hook de pré-commit via Lefthook.",
        "github.com/diffplug/spotless, pinterest.github.io/ktlint, lefthook.dev",
        "JDK 21+ (`java -version`), Maven/Gradle e Lefthook 2.3.1 (`lefthook version`).",
        "1. Adicione o plugin Spotless (`com.diffplug.spotless` 8.12.0 no Gradle ou `spotless-maven-plugin` 3.12.0 no Maven; em Kotlin, `ktlint` 1.8.0).\n2. Instale o Lefthook 2.3.1 e rode `lefthook install`.",
        "- `./mvnw -B spotless:check` ou `./gradlew spotlessCheck` → saída 0 (**antes do commit**).\n- `lefthook run pre-commit` → saída 0.",
        "1. `lefthook uninstall` e remova `lefthook.yml`, `.github/workflows/lint.yml` e o plugin do build.",
    ),
    "go": _guia_padrao(
        "golangci-lint 2.15.0 + gofmt + Lefthook 2.3.1",
        "lint abrangente (golangci-lint v2), formatação padrão (`gofmt`) e hook de pré-commit via Lefthook.",
        "golangci-lint.run, go.dev/doc, lefthook.dev",
        "Go 1.24+ (`go version`), `golangci-lint` v2.15.0 e Lefthook 2.3.1.",
        "1. Instale `golangci-lint` v2.15.0 conforme a documentação oficial.\n2. Instale Lefthook (`go install github.com/evilmartians/lefthook@v2.3.1`) e rode `lefthook install`.",
        "- `golangci-lint run` e `gofmt -l .` → saída limpa, código 0 (**antes do commit**).\n- `lefthook run pre-commit` → saída 0.",
        "1. `lefthook uninstall` e apague `.golangci.yml`, `lefthook.yml`, `.github/workflows/lint.yml` e este arquivo.",
    ),
    "csharp": _guia_padrao(
        "dotnet format + Husky.Net 0.9.1",
        "análise de estilo/analyzers e formatação nativas do .NET SDK com pré-commit via Husky.Net nos arquivos em stage.",
        "learn.microsoft.com/dotnet/core/tools/dotnet-format, alirezanet.github.io/Husky.Net",
        ".NET SDK 9+ (`dotnet --version`) e repositório Git inicializado.",
        "1. `dotnet new tool-manifest` (se ainda não existe).\n2. `dotnet tool install Husky --version 0.9.1` e `dotnet husky install`.",
        "- `dotnet format --verify-no-changes` → saída 0 (**antes do commit**).\n- `dotnet husky run --task format-staged` → saída 0.",
        "1. `dotnet tool uninstall Husky`, `git config --unset core.hooksPath` e remova `.husky/` e `.github/workflows/lint.yml`.",
    ),
    "rust": _guia_padrao(
        "cargo clippy + cargo fmt + Lefthook 2.3.1",
        "lint rigoroso (`clippy -D warnings`), formatação oficial (`rustfmt`) e pré-commit via Lefthook.",
        "doc.rust-lang.org/clippy, rust-lang.github.io/rustfmt, lefthook.dev",
        "Rust toolchain com `rustfmt` e `clippy` (`rustup component add rustfmt clippy`) e Lefthook 2.3.1.",
        "1. `rustup component add rustfmt clippy`.\n2. Instale Lefthook 2.3.1 e rode `lefthook install`.",
        "- `cargo fmt --all -- --check` e `cargo clippy --all-targets --all-features -- -D warnings` → saída 0 (**antes do commit**).\n- `lefthook run pre-commit` → saída 0.",
        "1. `lefthook uninstall` e remova `lefthook.yml`, `.github/workflows/lint.yml` e este arquivo.",
    ),
    "php": _guia_padrao(
        "PHP-CS-Fixer 3.95.33 + PHPStan + Lefthook 2.3.1",
        "formatação PSR-12/PER (PHP-CS-Fixer), análise estática (PHPStan) e pré-commit via Lefthook.",
        "cs.symfony.com, phpstan.org, lefthook.dev",
        "PHP 8.4+ (`php -v`), Composer e Lefthook 2.3.1.",
        "1. `composer require --dev friendsofphp/php-cs-fixer:3.95.33 phpstan/phpstan`.\n2. Instale Lefthook 2.3.1 e rode `lefthook install`.",
        "- `vendor/bin/php-cs-fixer fix --dry-run --diff` e `vendor/bin/phpstan analyse` → saída 0 (**antes do commit**).\n- `lefthook run pre-commit` → saída 0.",
        "1. `lefthook uninstall`, `composer remove --dev friendsofphp/php-cs-fixer phpstan/phpstan` e apague `lefthook.yml` e `.github/workflows/lint.yml`.",
    ),
    "ruby": _guia_padrao(
        "RuboCop 1.93.0 + Lefthook 2.3.1",
        "lint e formatação Ruby (RuboCop) com hook de pré-commit nos arquivos em stage via Lefthook.",
        "docs.rubocop.org, lefthook.dev",
        "Ruby 3.4+ (`ruby -v`), Bundler e Lefthook 2.3.1.",
        "1. Adicione `gem 'rubocop', '1.93.0'` no `Gemfile` e rode `bundle install`.\n2. Instale Lefthook 2.3.1 e rode `lefthook install`.",
        "- `bundle exec rubocop` → saída 0 (**antes do commit**).\n- `lefthook run pre-commit` → saída 0.",
        "1. `lefthook uninstall`, remova `rubocop` do `Gemfile` e apague `lefthook.yml` e `.github/workflows/lint.yml`.",
    ),
    "dart": _guia_padrao(
        "dart format + dart analyze + Lefthook 2.3.1",
        "formatação oficial (`dart format`), análise estática (`dart analyze`) e pré-commit via Lefthook.",
        "dart.dev/tools/dart-format, dart.dev/tools/dart-analyze, lefthook.dev",
        "Dart SDK stable (`dart --version`) e Lefthook 2.3.1.",
        "1. Instale Lefthook 2.3.1 e rode `lefthook install`.",
        "- `dart format --output=none --set-exit-if-changed .` e `dart analyze --fatal-infos` → saída 0 (**antes do commit**).\n- `lefthook run pre-commit` → saída 0.",
        "1. `lefthook uninstall` e apague `lefthook.yml`, `.github/workflows/lint.yml` e este arquivo.",
    ),
}

LINT_PR_PASSOS = {
    "python": f"""      - name: Instalar Ruff
        run: |
          python -m pip install {RUFF}
      - name: Ruff lint e formatação
        run: |
          ruff check .
          ruff format --check .
""",
    "typescript": """      - name: Instalar dependências
        run: |
          if [ -f package.json ]; then npm ci; else echo '::notice::ainda sem package.json: crie o projeto e instale ESLint e Prettier'; fi
      - name: ESLint
        run: |
          if [ -f package.json ]; then npx eslint .; fi
      - name: Prettier
        run: |
          if [ -f package.json ]; then npx prettier --check .; fi
""",
    "java": """      - name: Spotless e ktlint
        run: |
          if [ -f mvnw ]; then ./mvnw -B spotless:check; elif [ -f gradlew ]; then ./gradlew spotlessCheck; elif [ -f pom.xml ]; then mvn -B spotless:check; else echo '::notice::ainda sem pom.xml ou build.gradle'; fi
""",
    "go": f"""      - name: Verificar gofmt
        run: |
          if [ -f go.mod ]; then test -z "$(gofmt -l .)"; else echo '::notice::ainda sem go.mod'; fi
      - name: golangci-lint
        uses: {GOLANGCI_LINT_ACTION}
        with:
          version: v2.15
          only-new-issues: true
""",
    "csharp": """      - name: dotnet format
        run: |
          if ls *.csproj *.sln >/dev/null 2>&1; then dotnet format --verify-no-changes; else echo '::notice::ainda sem .csproj ou .sln'; fi
""",
    "rust": """      - name: cargo fmt e cargo clippy
        run: |
          if [ -f Cargo.toml ]; then cargo fmt --all -- --check && cargo clippy --all-targets --all-features -- -D warnings; else echo '::notice::ainda sem Cargo.toml'; fi
""",
    "php": """      - name: PHP-CS-Fixer e PHPStan
        run: |
          if [ -f composer.json ]; then composer install --no-interaction && vendor/bin/php-cs-fixer fix --dry-run --diff; else echo '::notice::ainda sem composer.json'; fi
""",
    "ruby": """      - name: RuboCop
        run: |
          if [ -f Gemfile ]; then bundle exec rubocop; else echo '::notice::ainda sem Gemfile'; fi
""",
    "dart": """      - name: dart format e dart analyze
        run: |
          if [ -f pubspec.yaml ]; then dart pub get && dart format --output=none --set-exit-if-changed . && dart analyze --fatal-infos; else echo '::notice::ainda sem pubspec.yaml'; fi
""",
}


def lint_pr_yml(linguagem):
    setup = SETUP_RUNTIME.get(linguagem, "")
    passos = LINT_PR_PASSOS[linguagem]
    return f"""name: lint

on:
  pull_request:

permissions:
  contents: read

jobs:
  lint-e-formatacao:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      # Actions sempre nas versões mais recentes, fixadas por SHA completo (§17.5, §17.6).
      - uses: {CHECKOUT}
{setup}{passos}"""


ARQUIVOS_LINT = {
    "python": {
        "ruff.toml": RUFF_TOML,
        ".pre-commit-config.yaml": PRE_COMMIT_PY,
        ".github/workflows/lint.yml": lint_pr_yml("python"),
        "docs/lint-e-formatacao.md": GUIA_LINT_PY,
    },
    "typescript": {
        "eslint.config.mjs": ESLINT_CONFIG,
        ".prettierrc.json": PRETTIERRC,
        ".prettierignore": PRETTIERIGNORE,
        ".husky/pre-commit": HUSKY_PRE_COMMIT_TS,
        ".lintstagedrc.json": LINTSTAGEDRC,
        ".github/workflows/lint.yml": lint_pr_yml("typescript"),
        "docs/lint-e-formatacao.md": GUIA_LINT_TS,
    },
    "java": {
        "lefthook.yml": LEFTHOOK_JAVA,
        ".github/workflows/lint.yml": lint_pr_yml("java"),
        "docs/lint-e-formatacao.md": GUIAS_EXTRAS["java"],
    },
    "go": {
        ".golangci.yml": GOLANGCI_YML,
        "lefthook.yml": LEFTHOOK_GO,
        ".github/workflows/lint.yml": lint_pr_yml("go"),
        "docs/lint-e-formatacao.md": GUIAS_EXTRAS["go"],
    },
    "csharp": {
        ".husky/pre-commit": HUSKY_PRE_COMMIT_CS,
        ".husky/task-runner.json": HUSKY_TASK_RUNNER_CS,
        ".github/workflows/lint.yml": lint_pr_yml("csharp"),
        "docs/lint-e-formatacao.md": GUIAS_EXTRAS["csharp"],
    },
    "rust": {
        "lefthook.yml": LEFTHOOK_RUST,
        ".github/workflows/lint.yml": lint_pr_yml("rust"),
        "docs/lint-e-formatacao.md": GUIAS_EXTRAS["rust"],
    },
    "php": {
        "lefthook.yml": LEFTHOOK_PHP,
        ".github/workflows/lint.yml": lint_pr_yml("php"),
        "docs/lint-e-formatacao.md": GUIAS_EXTRAS["php"],
    },
    "ruby": {
        "lefthook.yml": LEFTHOOK_RUBY,
        ".github/workflows/lint.yml": lint_pr_yml("ruby"),
        "docs/lint-e-formatacao.md": GUIAS_EXTRAS["ruby"],
    },
    "dart": {
        "lefthook.yml": LEFTHOOK_DART,
        ".github/workflows/lint.yml": lint_pr_yml("dart"),
        "docs/lint-e-formatacao.md": GUIAS_EXTRAS["dart"],
    },
}

GITIGNORE = """# Segredos e ambiente (§14.6 item 7)
.env
.env.*
*.pem
*.key
*.p12
# Contexto local
PERFIL.md
# Lixo comum
__pycache__/
node_modules/
vendor/
target/
bin/
obj/
dist/
.dart_tool/
.DS_Store
Thumbs.db
"""

ADR = """# ADR-0001 — Registrar decisões de arquitetura

- **Data:** <AAAA-MM-DD>
- **Estado:** aceita
- **Porta:** duas vias

## Contexto

Decisões de uma via (esquema de dado, contrato público, runtime, distribuição) precisam ficar
escritas com o motivo, as alternativas descartadas e o gatilho que faria mudar de ideia (§2, §17.7).

## Decisão

Cada decisão de uma via vira um arquivo `docs/adr/NNNN-titulo.md` no mesmo commit da mudança,
no formato de `templates/adr.md` do método.

## Gatilho de revisão

Nenhum: é a regra do registro.
"""

FUMACA_PY = '''"""Teste de fumaça do kit: prova que a suíte roda. Troque pelo primeiro teste real (§14)."""


def test_a_suite_roda():
    assert True
'''

ARQUIVO_DO_PROJETO = {
    "typescript": "package.json",
    "go": "go.mod",
    "rust": "Cargo.toml",
    "java": "pom.xml build.gradle build.gradle.kts",
    "csharp": "*.csproj *.sln",
    "php": "composer.json",
    "ruby": "Gemfile",
    "dart": "pubspec.yaml",
}


def ci_yml(linguagem):
    comandos = TESTE[linguagem][:-1] + LINT.get(linguagem, []) + TESTE[linguagem][-1:]
    if linguagem in ARQUIVO_DO_PROJETO:
        teste = " && ".join(comandos)
        arquivos = ARQUIVO_DO_PROJETO[linguagem]
        comandos = [f"if ls {arquivos} >/dev/null 2>&1; then {teste}; "
                    f"else echo '::notice::ainda sem {arquivos.split()[0]}: crie o projeto e o primeiro teste'; fi"]
    passos = "\n".join(f"      - run: |\n          {cmd}" for cmd in comandos)
    setup_runtime = SETUP_RUNTIME.get(linguagem, "")
    return f"""name: ci

on:
  push:
  pull_request:

permissions:
  contents: read

jobs:
  testes:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: {CHECKOUT}
        with:
          fetch-depth: 0
{setup_runtime}{passos}
      - name: Segredo no histórico inteiro
        uses: {GITLEAKS}
        env:
          GITHUB_TOKEN: ${{{{ secrets.GITHUB_TOKEN }}}}
          GITLEAKS_ENABLE_COMMENTS: false

  autorizacao-dev:
    if: github.event_name == 'pull_request'
    needs: [testes]
    runs-on: ubuntu-latest
    timeout-minutes: 5
    environment:
      name: aprovacao-merge
    steps:
      - name: Autorização obrigatória do DEV confirmada
        run: |
          echo 'Testes e lint 100% verdes; aprovação manual do DEV confirmada para liberar o merge.'
"""


def agents_md(nome, linguagem):
    modelo = (RAIZ_METODO / "templates" / "AGENTS.modelo.md").read_text(encoding="utf-8")
    fim_comentario = modelo.find("-->")
    if modelo.startswith("<!--") and fim_comentario != -1:
        modelo = modelo[fim_comentario + 3:].lstrip("\n")
    comando = " && ".join(TESTE[linguagem][-1:])
    return (modelo.replace("<Projeto>", nome)
            .replace("| Validar tudo (vale o código de saída) | `<comando>` |",
                     f"| Validar tudo (vale o código de saída) | `{comando}` |"))


def escrever(destino, rel, conteudo, criados, mantidos):
    p = destino / rel
    if p.exists():
        mantidos.append(rel)
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(conteudo, encoding="utf-8", newline="\n")
    criados.append(rel)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta")
    ap.add_argument("--nome", required=True)
    ap.add_argument("--linguagem", choices=["auto", *sorted(TESTE)], default="auto")
    a = ap.parse_args(argv)
    destino = Path(a.pasta).resolve()
    destino.mkdir(parents=True, exist_ok=True)
    linguagem = a.linguagem
    if linguagem == "auto":
        linguagem, detectadas = detectar_linguagens(destino)
        print(f"Linguagem detectada automaticamente: {linguagem}"
              + (f" (todas: {', '.join(detectadas)})" if len(detectadas) > 1 else ""))
    criados, mantidos = [], []
    estudo = (RAIZ_METODO / "templates" / "estudo-de-abordagem.md").read_text(encoding="utf-8")
    arquivos = {
        "AGENTS.md": agents_md(a.nome, linguagem),
        "CLAUDE.md": "@AGENTS.md\n",
        "docs/estudo-de-abordagem.md": estudo.replace("<projeto>", a.nome),
        "docs/adr/0001-registro-de-decisoes.md": ADR,
        ".github/workflows/ci.yml": ci_yml(linguagem),
        ".github/dependabot.yml": DEPENDABOT_YML,
        ".gitignore": GITIGNORE,
    }
    if linguagem == "python":
        arquivos["tests/test_fumaca.py"] = FUMACA_PY
    arquivos.update(ARQUIVOS_LINT.get(linguagem, {}))
    for rel, conteudo in arquivos.items():
        escrever(destino, rel, conteudo, criados, mantidos)
    if not (destino / ".git").exists():
        subprocess.run(["git", "init", "-q"], cwd=destino, check=True)
        criados.append(".git (git init)")
    print("Criados:", *(f"  {c}" for c in criados) or ["  nenhum"], sep="\n")
    if mantidos:
        print("Já existiam (não mexi):", *(f"  {m}" for m in mantidos), sep="\n")
    print("\nPróximo passo: preencha o AGENTS.md e rode o estudo de abordagem (/estudo).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
