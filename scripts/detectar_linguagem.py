"""Detecta a(s) linguagem(ns) de um projeto e identifica ou executa as ferramentas corretas (§17.9).

Uso:
  python -I scripts/detectar_linguagem.py <pasta>          resumo da linguagem e ferramentas
  python -I scripts/detectar_linguagem.py <pasta> --json   saída estruturada em JSON
  python -I scripts/detectar_linguagem.py <pasta> --rodar  executa lint, formatação e testes locais

Códigos de saída (§14.4):
  0 = detecção/verificação aprovada
  1 = falha de lint, formatação ou teste
  2 = ambiente/ferramenta ausente ou linguagem não identificada
"""
import argparse
import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

IGNORAR = {
    ".git", "node_modules", "dist", "build", "target", "vendor",
    "__pycache__", ".venv", "venv", "bin", "obj", "coverage", ".dart_tool",
}

# Ferramentas equivalentes por linguagem (conferidas nas docs oficiais em 2026-12-06, §17.9).
FERRAMENTAS = {
    "python": {
        "manifestos": ("pyproject.toml", "requirements.txt", "setup.py", "Pipfile"),
        "extensoes": (".py",),
        "lint": ["ruff check .", "ruff format --check ."],
        "format": "ruff format .",
        "pre_commit": "pre-commit (4.7.0) + astral-sh/ruff-pre-commit (v0.17.6) em .pre-commit-config.yaml",
        "teste": ["python -m pytest"],
        "workflow_lint": ".github/workflows/lint.yml",
        "binarios": ("ruff",),
    },
    "typescript": {
        "manifestos": ("tsconfig.json", "package.json"),
        "extensoes": (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs"),
        "lint": ["npx eslint .", "npx prettier --check ."],
        "format": "npx prettier --write",
        "pre_commit": "Husky (9.1.7) + lint-staged (17.6.3) em .husky/pre-commit e .lintstagedrc.json",
        "teste": ["npm test"],
        "workflow_lint": ".github/workflows/lint.yml",
        "binarios": ("npm", "npx"),
    },
    "java": {
        "manifestos": ("pom.xml", "build.gradle", "build.gradle.kts"),
        "extensoes": (".java", ".kt", ".kts"),
        "lint": ["mvn -B spotless:check (ou ./gradlew spotlessCheck ktlintCheck)"],
        "format": "mvn -B spotless:apply (ou ./gradlew spotlessApply)",
        "pre_commit": "Lefthook (2.3.1) em lefthook.yml com Spotless (8.12.0/3.12.0) e ktlint (1.8.0)",
        "teste": ["./mvnw -B verify (ou ./gradlew test)"],
        "workflow_lint": ".github/workflows/lint.yml",
        "binarios": ("mvn",),
    },
    "go": {
        "manifestos": ("go.mod",),
        "extensoes": (".go",),
        "lint": ["golangci-lint run", "gofmt -l ."],
        "format": "gofmt -w .",
        "pre_commit": "Lefthook (2.3.1) em lefthook.yml com gofmt e golangci-lint (2.15.0)",
        "teste": ["go vet ./...", "go test ./..."],
        "workflow_lint": ".github/workflows/lint.yml",
        "binarios": ("go", "golangci-lint"),
    },
    "csharp": {
        "manifestos": ("*.sln", "*.csproj"),
        "extensoes": (".cs",),
        "lint": ["dotnet format --verify-no-changes"],
        "format": "dotnet format",
        "pre_commit": "Husky.Net (0.9.1) em .husky/pre-commit e .husky/task-runner.json com dotnet format",
        "teste": ["dotnet test"],
        "workflow_lint": ".github/workflows/lint.yml",
        "binarios": ("dotnet",),
    },
    "rust": {
        "manifestos": ("Cargo.toml",),
        "extensoes": (".rs",),
        "lint": ["cargo fmt --all -- --check", "cargo clippy --all-targets --all-features -- -D warnings"],
        "format": "cargo fmt --all",
        "pre_commit": "Lefthook (2.3.1) em lefthook.yml com cargo fmt e cargo clippy",
        "teste": ["cargo test"],
        "workflow_lint": ".github/workflows/lint.yml",
        "binarios": ("cargo",),
    },
    "php": {
        "manifestos": ("composer.json",),
        "extensoes": (".php",),
        "lint": ["vendor/bin/php-cs-fixer fix --dry-run --diff", "vendor/bin/phpstan analyse"],
        "format": "vendor/bin/php-cs-fixer fix",
        "pre_commit": "Lefthook (2.3.1) em lefthook.yml com PHP-CS-Fixer (3.95.33) e PHPStan",
        "teste": ["vendor/bin/phpunit"],
        "workflow_lint": ".github/workflows/lint.yml",
        "binarios": ("php",),
    },
    "ruby": {
        "manifestos": ("Gemfile",),
        "extensoes": (".rb",),
        "lint": ["bundle exec rubocop"],
        "format": "bundle exec rubocop -a",
        "pre_commit": "Lefthook (2.3.1) em lefthook.yml com RuboCop (1.93.0)",
        "teste": ["bundle exec rspec"],
        "workflow_lint": ".github/workflows/lint.yml",
        "binarios": ("bundle",),
    },
    "dart": {
        "manifestos": ("pubspec.yaml",),
        "extensoes": (".dart",),
        "lint": ["dart format --output=none --set-exit-if-changed .", "dart analyze --fatal-infos"],
        "format": "dart format .",
        "pre_commit": "Lefthook (2.3.1) em lefthook.yml com dart format e dart analyze",
        "teste": ["dart test"],
        "workflow_lint": ".github/workflows/lint.yml",
        "binarios": ("dart",),
    },
}


def _iterar_arquivos(raiz, profundidade_max=3):
    raiz = Path(raiz).resolve()
    if not raiz.exists():
        return
    for p in raiz.rglob("*"):
        try:
            rel = p.relative_to(raiz)
        except ValueError:
            continue
        if len(rel.parts) > profundidade_max + 1:
            continue
        if IGNORAR.intersection(rel.parts):
            continue
        if p.is_file():
            yield p, rel


def _bate_manifesto(rel, padrao):
    if padrao.startswith("*."):
        return rel.name.endswith(padrao[1:])
    return rel.name == padrao


def detectar_linguagens(pasta):
    """Retorna (principal, lista_detectadas) ordenada por prioridade de manifesto e contagem."""
    raiz = Path(pasta).resolve()
    if not raiz.exists():
        return "outra", []
    por_manifesto = []
    contagem_ext = Counter()
    arquivos = list(_iterar_arquivos(raiz, profundidade_max=3))
    for ling, cfg in FERRAMENTAS.items():
        if any(_bate_manifesto(rel, m) for _, rel in arquivos for m in cfg["manifestos"]):
            por_manifesto.append(ling)
    for _, rel in arquivos:
        suf = rel.suffix.lower()
        for ling, cfg in FERRAMENTAS.items():
            if suf in cfg["extensoes"]:
                contagem_ext[ling] += 1
    if por_manifesto:
        detectadas = por_manifesto
    else:
        detectadas = [ling for ling, _ in contagem_ext.most_common()]
    principal = detectadas[0] if detectadas else "outra"
    return principal, detectadas


def _comandos_execucao(pasta, ling):
    raiz = Path(pasta).resolve()
    if ling == "python":
        if (raiz / "scripts" / "validar.py").exists() and (raiz / "tests").exists():
            return [[sys.executable, "-I", "scripts/validar.py"],
                    [sys.executable, "-I", "-m", "unittest", "discover", "-s", "tests"]]
        return [["ruff", "check", "."], ["ruff", "format", "--check", "."],
                [sys.executable, "-m", "pytest"]]
    if ling == "typescript":
        return [["npx", "eslint", "."], ["npx", "prettier", "--check", "."], ["npm", "test"]]
    if ling == "go":
        return [["golangci-lint", "run"], ["go", "vet", "./..."], ["go", "test", "./..."]]
    if ling == "csharp":
        return [["dotnet", "format", "--verify-no-changes"], ["dotnet", "test"]]
    if ling == "rust":
        return [["cargo", "fmt", "--all", "--", "--check"],
                ["cargo", "clippy", "--all-targets", "--all-features", "--", "-D", "warnings"],
                ["cargo", "test"]]
    if ling == "java":
        if (raiz / "gradlew").exists():
            return [["./gradlew", "spotlessCheck", "test"]]
        if (raiz / "mvnw").exists():
            return [["./mvnw", "-B", "spotless:check", "verify"]]
        return [["mvn", "-B", "spotless:check", "verify"]]
    if ling == "php":
        return [["vendor/bin/php-cs-fixer", "fix", "--dry-run", "--diff"], ["vendor/bin/phpunit"]]
    if ling == "ruby":
        return [["bundle", "exec", "rubocop"], ["bundle", "exec", "rspec"]]
    if ling == "dart":
        return [["dart", "format", "--output=none", "--set-exit-if-changed", "."],
                ["dart", "analyze", "--fatal-infos"], ["dart", "test"]]
    return []


def executar_checks(pasta, detectadas):
    if not detectadas:
        print("ambiente: nenhuma linguagem reconhecida encontrada nesta pasta.", file=sys.stderr)
        return 2
    raiz = Path(pasta).resolve()
    for ling in detectadas:
        comandos = _comandos_execucao(raiz, ling)
        for cmd in comandos:
            executavel = cmd[0]
            if not Path(executavel).exists() and shutil.which(executavel) is None:
                print(f"ambiente ({ling}): ferramenta ausente no PATH: {executavel}", file=sys.stderr)
                return 2
            r = subprocess.run(cmd, cwd=raiz)
            if r.returncode != 0:
                print(f"falha ({ling}): {' '.join(cmd)} saiu com código {r.returncode}", file=sys.stderr)
                return 1
    print(f"ok: verificações locais 100% verdes para {', '.join(detectadas)}")
    return 0


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", nargs="?", default=".")
    ap.add_argument("--json", action="store_true", help="imprime resultado estruturado em JSON")
    ap.add_argument("--rodar", action="store_true", help="executa lint, formatação e testes da linguagem detectada")
    a = ap.parse_args(argv)
    raiz = Path(a.pasta).resolve()
    principal, detectadas = detectar_linguagens(raiz)
    if a.rodar:
        return executar_checks(raiz, detectadas)
    saida = {
        "pasta": str(raiz),
        "principal": principal,
        "detectadas": detectadas,
        "ferramentas": {
            ling: {k: v for k, v in FERRAMENTAS[ling].items() if k not in ("manifestos", "extensoes", "binarios")}
            for ling in detectadas
        },
    }
    if a.json:
        print(json.dumps(saida, ensure_ascii=False, indent=2))
        return 0
    print(f"Linguagem principal: {principal}")
    if detectadas:
        print(f"Detectadas: {', '.join(detectadas)}")
        for ling in detectadas:
            f = FERRAMENTAS[ling]
            print(f"- {ling}: lint={'; '.join(f['lint'])} | pre-commit={f['pre_commit']} | teste={'; '.join(f['teste'])}")
    else:
        print("Nenhuma linguagem reconhecida detectada (use --linguagem no kit ou adicione o manifesto do projeto).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
