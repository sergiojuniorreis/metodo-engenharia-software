"""Detecta a(s) linguagem(ns) de um projeto e identifica ou executa as ferramentas corretas (§17.9).

Uso:
  python -I scripts/detectar_linguagem.py <pasta>                     resumo da linguagem e ferramentas
  python -I scripts/detectar_linguagem.py <pasta> --json              saída estruturada em JSON
  python -I scripts/detectar_linguagem.py <pasta> --rodar [--timeout] executa lint, formatação e testes locais

Códigos de saída (§14.4):
  0 = detecção/verificação aprovada
  1 = falha de lint, formatação, teste ou timeout
  2 = ambiente/ferramenta ausente ou linguagem não identificada
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

IGNORAR = {
    ".git", "node_modules", "dist", "build", "target", "vendor",
    "__pycache__", ".venv", "venv", "bin", "obj", "coverage", ".dart_tool",
}
PASTAS_FIXTURE = {"fixtures", "testdata", "examples", "exemplos", "samples", "evals"}
TIMEOUT_PADRAO_S = 300.0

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
        "lint": ["npx --no-install eslint .", "npx --no-install prettier --check ."],
        "format": "npx --no-install prettier --write",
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
        "lint": ["gofmt -l .", "golangci-lint run"],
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
        "teste": ["dart test (ou flutter test)"],
        "workflow_lint": ".github/workflows/lint.yml",
        "binarios": ("dart",),
    },
}


def _iterar_arquivos(raiz, profundidade_max=3):
    """Itera arquivos podando diretórios ignorados e respeitando profundidade máxima."""
    raiz = Path(raiz).resolve()
    if not raiz.exists():
        return
    for dirpath, dirnames, filenames in os.walk(raiz, topdown=True, followlinks=False):
        atual = Path(dirpath)
        try:
            rel_dir = atual.relative_to(raiz)
        except ValueError:
            dirnames[:] = []
            continue
        profundidade = 0 if str(rel_dir) == "." else len(rel_dir.parts)
        if profundidade >= profundidade_max:
            dirnames[:] = []
        else:
            dirnames[:] = [d for d in sorted(dirnames) if d not in IGNORAR]
        for fn in sorted(filenames):
            p = atual / fn
            rel = Path(fn) if profundidade == 0 else rel_dir / fn
            yield p, rel


def _bate_manifesto(rel, padrao):
    if padrao.startswith("*."):
        return rel.name.endswith(padrao[1:])
    return rel.name == padrao


def _eh_fixture(rel):
    partes = {p.lower() for p in rel.parts[:-1]}
    return bool(partes.intersection(PASTAS_FIXTURE))


def detectar_componentes(pasta, profundidade_max=3):
    """Detecta linguagens e componentes (subprojetos com raiz própria) de forma determinística."""
    raiz = Path(pasta).resolve()
    if not raiz.exists():
        return "outra", [], []

    componentes = []
    vistos_comp = set()
    ext_reais = Counter()
    ext_totais = Counter()
    manifesto_raiz_real = set()
    manifesto_real = set()
    manifesto_fixture = set()

    for _, rel in _iterar_arquivos(raiz, profundidade_max=profundidade_max):
        fix = _eh_fixture(rel)
        rel_dir = "." if len(rel.parts) == 1 else rel.parent.as_posix()
        prof = len(rel.parts) - 1

        for ling, cfg in FERRAMENTAS.items():
            if any(_bate_manifesto(rel, m) for m in cfg["manifestos"]):
                chave = (ling, rel_dir)
                if chave not in vistos_comp:
                    vistos_comp.add(chave)
                    componentes.append({
                        "linguagem": ling,
                        "raiz": rel_dir,
                        "origem": "manifesto",
                        "manifesto": rel.as_posix(),
                        "eh_fixture": fix,
                    })
                if not fix:
                    manifesto_real.add(ling)
                    if prof == 0:
                        manifesto_raiz_real.add(ling)
                else:
                    manifesto_fixture.add(ling)

        suf = rel.suffix.lower()
        for ling, cfg in FERRAMENTAS.items():
            if suf in cfg["extensoes"]:
                ext_totais[ling] += 1
                if not fix:
                    ext_reais[ling] += 1

    todas = manifesto_real | manifesto_fixture | set(ext_reais.keys()) | set(ext_totais.keys())
    # Se há sinais fora de fixtures, não promover linguagem presente apenas em fixtures sem sinal real.
    tem_sinal_real = bool(manifesto_real or ext_reais)
    linguagens_ativas = set()
    for ling in todas:
        if ling in manifesto_real or ext_reais[ling] > 0:
            linguagens_ativas.add(ling)
        elif not tem_sinal_real:
            linguagens_ativas.add(ling)

    for ling in sorted(linguagens_ativas):
        if ling not in manifesto_real and ling not in manifesto_fixture:
            componentes.append({
                "linguagem": ling,
                "raiz": ".",
                "origem": "extensao",
                "manifesto": None,
                "eh_fixture": not bool(ext_reais[ling]),
            })

    def _chave_ordem(ling):
        return (
            1 if ling in manifesto_raiz_real else 0,
            1 if ling in manifesto_real else 0,
            ext_reais[ling],
            1 if ling in manifesto_fixture else 0,
            ext_totais[ling],
        )

    detectadas = sorted(linguagens_ativas, key=lambda l: (_chave_ordem(l), ""), reverse=True)
    # Desempate alfabético ascendente quando pontuações são idênticas.
    detectadas = sorted(detectadas, key=lambda l: tuple(-x for x in _chave_ordem(l)) + (l,))
    principal = detectadas[0] if detectadas else "outra"
    componentes.sort(key=lambda c: (c["eh_fixture"], c["raiz"], c["linguagem"]))
    return principal, detectadas, componentes


def detectar_linguagens(pasta):
    """Retorna (principal, lista_detectadas) ordenada por manifesto real, raiz e contagem."""
    principal, detectadas, _ = detectar_componentes(pasta)
    return principal, detectadas


def _eh_flutter(raiz):
    pubspec = Path(raiz) / "pubspec.yaml"
    if not pubspec.is_file():
        return False
    try:
        txt = pubspec.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return bool(re.search(r"^\s*sdk:\s*flutter\b", txt, flags=re.M) or re.search(r"^\s*flutter:\s*$", txt, flags=re.M))


def _tem_kotlin(raiz):
    for _, rel in _iterar_arquivos(raiz, profundidade_max=3):
        if rel.suffix.lower() in (".kt", ".kts"):
            return True
    return False


def _comandos_execucao(pasta, ling):
    raiz = Path(pasta).resolve()
    if ling == "python":
        if (raiz / "scripts" / "validar.py").exists() and (raiz / "tests").exists():
            return [[sys.executable, "-I", "scripts/validar.py"],
                    [sys.executable, "-I", "-m", "unittest", "discover", "-s", "tests"]]
        return [["ruff", "check", "."], ["ruff", "format", "--check", "."],
                [sys.executable, "-m", "pytest"]]
    if ling == "typescript":
        return [["npx", "--no-install", "eslint", "."],
                ["npx", "--no-install", "prettier", "--check", "."],
                ["npm", "test"]]
    if ling == "go":
        return [["gofmt", "-l", "."], ["golangci-lint", "run"], ["go", "vet", "./..."], ["go", "test", "./..."]]
    if ling == "csharp":
        return [["dotnet", "format", "--verify-no-changes"], ["dotnet", "test"]]
    if ling == "rust":
        return [["cargo", "fmt", "--all", "--", "--check"],
                ["cargo", "clippy", "--all-targets", "--all-features", "--", "-D", "warnings"],
                ["cargo", "test"]]
    if ling == "java":
        kotlin = _tem_kotlin(raiz)
        gradle_tasks = ["spotlessCheck", "ktlintCheck", "test"] if kotlin else ["spotlessCheck", "test"]
        if os.name == "nt" and (raiz / "gradlew.bat").exists():
            return [[str(raiz / "gradlew.bat"), *gradle_tasks]]
        if (raiz / "gradlew").exists():
            return [["./gradlew", *gradle_tasks]]
        if os.name == "nt" and (raiz / "mvnw.cmd").exists():
            return [[str(raiz / "mvnw.cmd"), "-B", "spotless:check", "verify"]]
        if (raiz / "mvnw").exists():
            return [["./mvnw", "-B", "spotless:check", "verify"]]
        return [["mvn", "-B", "spotless:check", "verify"]]
    if ling == "php":
        comandos = [["vendor/bin/php-cs-fixer", "fix", "--dry-run", "--diff"]]
        if ((raiz / "phpstan.neon").exists() or (raiz / "phpstan.neon.dist").exists()
                or (raiz / "vendor" / "bin" / "phpstan").exists()
                or (raiz / "vendor" / "bin" / "phpstan.bat").exists()):
            comandos.append(["vendor/bin/phpstan", "analyse"])
        comandos.append(["vendor/bin/phpunit"])
        return comandos
    if ling == "ruby":
        return [["bundle", "exec", "rubocop"], ["bundle", "exec", "rspec"]]
    if ling == "dart":
        if _eh_flutter(raiz):
            return [["dart", "format", "--output=none", "--set-exit-if-changed", "."],
                    ["flutter", "analyze"], ["flutter", "test"]]
        return [["dart", "format", "--output=none", "--set-exit-if-changed", "."],
                ["dart", "analyze", "--fatal-infos"], ["dart", "test"]]
    return []


def _resolver_executavel(executavel, cwd_componente):
    """Resolve executável relativo contra a raiz do componente ou via PATH do sistema."""
    cwd_path = Path(cwd_componente).resolve()
    p = Path(executavel)
    if p.is_absolute():
        return str(p) if p.is_file() else None
    if "/" in executavel or "\\" in executavel or executavel.startswith("."):
        cand = (cwd_path / p).resolve(strict=False)
        if os.name == "nt":
            for ext in (".bat", ".cmd", ".exe"):
                cand_ext = cand.with_suffix(cand.suffix + ext) if cand.suffix else Path(str(cand) + ext)
                if cand_ext.is_file():
                    return str(cand_ext)
        if cand.is_file():
            return str(cand)
        return None
    return shutil.which(executavel)


def executar_checks(pasta, detectadas, componentes=None, timeout_s=TIMEOUT_PADRAO_S):
    if not detectadas:
        print("ambiente: nenhuma linguagem reconhecida encontrada nesta pasta.", file=sys.stderr)
        return 2
    raiz = Path(pasta).resolve()
    alvos = []
    if componentes:
        reais = [c for c in componentes if not c.get("eh_fixture")]
        usados = reais if reais else componentes
        for c in usados:
            alvos.append((c["linguagem"], (raiz / c["raiz"]).resolve()))
    else:
        alvos = [(ling, raiz) for ling in detectadas]

    for ling, cwd_comp in alvos:
        comandos = _comandos_execucao(cwd_comp, ling)
        for cmd in comandos:
            exe_resolvido = _resolver_executavel(cmd[0], cwd_comp)
            if exe_resolvido is None:
                print(f"ambiente ({ling}): ferramenta ausente no PATH ou componente: {cmd[0]}", file=sys.stderr)
                return 2
            cmd_exec = [exe_resolvido, *cmd[1:]]
            eh_gofmt = Path(cmd[0]).stem.lower() == "gofmt" and "-l" in cmd
            try:
                if eh_gofmt:
                    r = subprocess.run(
                        cmd_exec, cwd=cwd_comp, timeout=timeout_s,
                        capture_output=True, text=True, encoding="utf-8", errors="replace",
                    )
                else:
                    r = subprocess.run(cmd_exec, cwd=cwd_comp, timeout=timeout_s)
            except subprocess.TimeoutExpired:
                print(f"falha ({ling}): timeout após {timeout_s}s em {' '.join(cmd)}", file=sys.stderr)
                return 1
            except OSError as exc:
                print(f"ambiente ({ling}): não foi possível executar {' '.join(cmd)}: {exc}", file=sys.stderr)
                return 2
            if r.returncode != 0:
                print(f"falha ({ling}): {' '.join(cmd)} saiu com código {r.returncode}", file=sys.stderr)
                return 1
            if eh_gofmt and r.stdout.strip():
                print(f"falha ({ling}): arquivos fora do padrão gofmt:\n{r.stdout.strip()}", file=sys.stderr)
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
    ap.add_argument("--timeout", type=float, default=TIMEOUT_PADRAO_S, help="timeout em segundos por comando")
    a = ap.parse_args(argv)
    raiz = Path(a.pasta).resolve()
    principal, detectadas, componentes = detectar_componentes(raiz)
    if a.rodar:
        return executar_checks(raiz, detectadas, componentes=componentes, timeout_s=a.timeout)
    saida = {
        "pasta": str(raiz),
        "principal": principal,
        "detectadas": detectadas,
        "componentes": componentes,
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
