"""Testes do kit de início de projeto."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "iniciar_projeto.py"
ESPERADOS = ["AGENTS.md", "CLAUDE.md", "docs/estudo-de-abordagem.md",
             "docs/adr/0001-registro-de-decisoes.md", ".github/workflows/ci.yml",
             ".github/dependabot.yml", ".gitignore"]


def rodar(pasta, *args):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), str(pasta), *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


class Kit(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.pasta = Path(self._tmp.name) / "novo"

    def tearDown(self):
        self._tmp.cleanup()

    def test_cria_a_estrutura(self):
        r = rodar(self.pasta, "--nome", "Agenda", "--linguagem", "python")
        self.assertEqual(r.returncode, 0, r.stderr)
        for rel in ESPERADOS:
            self.assertTrue((self.pasta / rel).exists(), rel)
        self.assertTrue((self.pasta / ".git").exists())
        agents = (self.pasta / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("# Agenda", agents)
        self.assertNotIn("<!--", agents)
        self.assertIn("python -m pytest", agents)
        self.assertEqual((self.pasta / "CLAUDE.md").read_text(encoding="utf-8"), "@AGENTS.md\n")

    def test_ci_por_linguagem(self):
        for ling, cmd in [("go", "go test ./..."), ("typescript", "npm test"), ("rust", "cargo test")]:
            with self.subTest(ling=ling):
                pasta = Path(self._tmp.name) / ling
                self.assertEqual(rodar(pasta, "--nome", "X", "--linguagem", ling).returncode, 0)
                ci = (pasta / ".github/workflows/ci.yml").read_text(encoding="utf-8")
                self.assertIn(cmd, ci)
                self.assertIn("gitleaks", ci)
                self.assertIn("fetch-depth: 0", ci)

    def test_python_nasce_com_teste_de_fumaca(self):
        self.assertEqual(rodar(self.pasta, "--nome", "A", "--linguagem", "python").returncode, 0)
        self.assertTrue((self.pasta / "tests" / "test_fumaca.py").exists())
        self.assertIn("pytest==", (self.pasta / ".github/workflows/ci.yml").read_text(encoding="utf-8"))

    def test_outra_linguagem_avisa_sem_arquivo_do_projeto(self):
        pasta = Path(self._tmp.name) / "go"
        self.assertEqual(rodar(pasta, "--nome", "B", "--linguagem", "go").returncode, 0)
        ci = (pasta / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.assertIn("if ls go.mod", ci)
        self.assertIn("::notice::", ci)

    def test_python_nasce_com_lint_antes_do_teste(self):
        self.assertEqual(rodar(self.pasta, "--nome", "A", "--linguagem", "python").returncode, 0)
        ruff = (self.pasta / "ruff.toml").read_text(encoding="utf-8")
        self.assertIn("[lint]", ruff)
        ci = (self.pasta / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.assertIn("ruff==", ci)
        self.assertLess(ci.index("ruff check ."), ci.index("python -m pytest"))
        self.assertLess(ci.index("ruff format --check ."), ci.index("python -m pytest"))
        guia = (self.pasta / "docs/lint-e-formatacao.md").read_text(encoding="utf-8")
        self.assertIn("ruff==", guia)
        self.assertIn("Desfazer", guia)

    def test_typescript_nasce_com_eslint_e_prettier(self):
        self.assertEqual(rodar(self.pasta, "--nome", "T", "--linguagem", "typescript").returncode, 0)
        for rel in [
            "eslint.config.mjs",
            ".prettierrc.json",
            ".prettierignore",
            ".husky/pre-commit",
            ".lintstagedrc.json",
            ".github/workflows/lint.yml",
            ".github/dependabot.yml",
            "docs/lint-e-formatacao.md",
        ]:
            self.assertTrue((self.pasta / rel).exists(), rel)
        prettierrc = json.loads((self.pasta / ".prettierrc.json").read_text(encoding="utf-8"))
        self.assertEqual(prettierrc["endOfLine"], "auto")  # não reescreve o fim de linha do arquivo
        hook = (self.pasta / ".husky/pre-commit").read_text(encoding="utf-8")
        self.assertIn("npx lint-staged", hook)
        self.assertNotIn("husky.sh", hook)  # formato v9 oficial não usa husky.sh (depreciado)
        lint_staged = json.loads((self.pasta / ".lintstagedrc.json").read_text(encoding="utf-8"))
        comandos_ts = next(v for k, v in lint_staged.items() if "ts" in k)
        self.assertTrue(any("eslint" in c for c in comandos_ts), comandos_ts)
        self.assertTrue(any("prettier" in c for c in comandos_ts), comandos_ts)
        lint_wf = (self.pasta / ".github/workflows/lint.yml").read_text(encoding="utf-8")
        self.assertIn("pull_request:", lint_wf)
        self.assertIn("actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1", lint_wf)
        self.assertIn("actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce # v7.2.0", lint_wf)
        self.assertIn("npx eslint .", lint_wf)
        self.assertIn("npx prettier --check .", lint_wf)
        ci = (self.pasta / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.assertIn("actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce # v7.2.0", ci)
        self.assertLess(ci.index("npm run lint"), ci.index("npm test"))
        dependabot = (self.pasta / ".github/dependabot.yml").read_text(encoding="utf-8")
        self.assertIn("github-actions", dependabot)
        guia = (self.pasta / "docs/lint-e-formatacao.md").read_text(encoding="utf-8")
        self.assertIn("prettier@", guia)
        self.assertIn("eslint@", guia)
        self.assertIn("husky@", guia)
        self.assertIn("lint-staged@", guia)
        self.assertIn('"prepare": "husky"', guia)
        self.assertIn(".github/workflows/lint.yml", guia)
        self.assertIn("documentação oficial", guia.lower())

    def test_sempre_gera_agents_e_claude_md_em_todas_as_linguagens(self):
        for ling in ["python", "typescript", "java", "go", "csharp", "rust", "outra"]:
            with self.subTest(ling=ling):
                pasta = Path(self._tmp.name) / f"ctx-{ling}"
                self.assertEqual(rodar(pasta, "--nome", "Ctx", "--linguagem", ling).returncode, 0)
                self.assertTrue((pasta / "AGENTS.md").exists(), f"AGENTS.md ausente em {ling}")
                self.assertTrue((pasta / "CLAUDE.md").exists(), f"CLAUDE.md ausente em {ling}")
                self.assertEqual((pasta / "CLAUDE.md").read_text(encoding="utf-8"), "@AGENTS.md\n")

    def test_ci_e_yaml_valido_em_todas_as_linguagens(self):
        # Escalar simples com ": " no meio é mapeamento aninhado: o YAML não abre e a CI não roda.
        for ling in ["python", "typescript", "java", "go", "csharp", "rust", "php", "ruby", "dart", "outra"]:
            with self.subTest(ling=ling):
                pasta = Path(self._tmp.name) / f"yaml-{ling}"
                self.assertEqual(rodar(pasta, "--nome", "Y", "--linguagem", ling).returncode, 0)
                for wf in (pasta / ".github/workflows").glob("*.yml"):
                    conteudo = wf.read_text(encoding="utf-8")
                    for linha in conteudo.splitlines():
                        if linha.strip().startswith("- run: ") and linha.strip() != "- run: |":
                            valor = linha.strip()[len("- run: "):]
                            self.assertNotIn(": ", valor, f"{wf.name}: {linha}")
                            self.assertNotIn(" #", valor, f"{wf.name}: {linha}")

    def test_lint_so_onde_ha_config(self):
        pasta = Path(self._tmp.name) / "outra"
        self.assertEqual(rodar(pasta, "--nome", "O", "--linguagem", "outra").returncode, 0)
        self.assertFalse((pasta / "ruff.toml").exists())
        self.assertFalse((pasta / ".prettierrc.json").exists())
        self.assertFalse((pasta / ".husky/pre-commit").exists())
        self.assertFalse((pasta / ".lintstagedrc.json").exists())
        self.assertFalse((pasta / "lefthook.yml").exists())
        self.assertFalse((pasta / ".pre-commit-config.yaml").exists())
        self.assertFalse((pasta / ".github/workflows/lint.yml").exists())
        self.assertFalse((pasta / "docs/lint-e-formatacao.md").exists())

    def test_todas_as_9_linguagens_geram_lint_pre_commit_pr_e_aprovacao_dev(self):
        esperados = {
            "python": (".pre-commit-config.yaml", "ruff"),
            "typescript": (".husky/pre-commit", "eslint"),
            "java": ("lefthook.yml", "spotless"),
            "go": ("lefthook.yml", "golangci-lint"),
            "csharp": (".husky/pre-commit", "dotnet format"),
            "rust": ("lefthook.yml", "cargo clippy"),
            "php": ("lefthook.yml", "php-cs-fixer"),
            "ruby": ("lefthook.yml", "rubocop"),
            "dart": ("lefthook.yml", "dart analyze"),
        }
        for ling, (hook_rel, termo_lint) in esperados.items():
            with self.subTest(ling=ling):
                pasta = Path(self._tmp.name) / f"full-{ling}"
                r = rodar(pasta, "--nome", "App", "--linguagem", ling)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertTrue((pasta / hook_rel).exists(), f"{ling}: falta {hook_rel}")
                self.assertTrue((pasta / ".github/workflows/lint.yml").exists(), f"{ling}: falta lint.yml")
                self.assertTrue((pasta / "docs/lint-e-formatacao.md").exists(), f"{ling}: falta guia")
                lint_wf = (pasta / ".github/workflows/lint.yml").read_text(encoding="utf-8").lower()
                self.assertIn("pull_request:", lint_wf)
                self.assertIn(termo_lint, lint_wf)
                ci_wf = (pasta / ".github/workflows/ci.yml").read_text(encoding="utf-8").lower()
                self.assertIn("autorizacao-dev:", ci_wf)
                self.assertIn("aprovacao-merge", ci_wf)
                self.assertIn("needs: [testes]", ci_wf)
                guia = (pasta / "docs/lint-e-formatacao.md").read_text(encoding="utf-8").lower()
                self.assertIn("aprovacao-merge", guia)
                self.assertIn("documentação oficial", guia)

    def test_deteccao_automatica_de_linguagem_no_kit(self):
        pasta = Path(self._tmp.name) / "auto-go"
        pasta.mkdir()
        (pasta / "go.mod").write_text("module example.com/api\n\ngo 1.24\n", encoding="utf-8")
        r = rodar(pasta, "--nome", "API")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((pasta / "lefthook.yml").exists())
        self.assertTrue((pasta / ".golangci.yml").exists())
        lint_wf = (pasta / ".github/workflows/lint.yml").read_text(encoding="utf-8")
        self.assertIn("golangci-lint", lint_wf)

    def test_nao_sobrescreve(self):
        self.pasta.mkdir(parents=True)
        (self.pasta / "AGENTS.md").write_text("meu conteúdo", encoding="utf-8")
        r = rodar(self.pasta, "--nome", "Agenda", "--linguagem", "python")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.pasta / "AGENTS.md").read_text(encoding="utf-8"), "meu conteúdo")
        self.assertIn("Já existiam", r.stdout)

    def test_linguagem_invalida(self):
        r = rodar(self.pasta, "--nome", "X", "--linguagem", "cobol")
        self.assertNotEqual(r.returncode, 0)

    def test_kit_exige_pr_obrigatorio_e_protecao_main(self):
        for ling in ["typescript", "python"]:
            with self.subTest(ling=ling):
                pasta = Path(self._tmp.name) / f"pr-{ling}"
                self.assertEqual(rodar(pasta, "--nome", "P", "--linguagem", ling).returncode, 0)
                agents = (pasta / "AGENTS.md").read_text(encoding="utf-8").lower()
                self.assertIn("push direto", agents)
                self.assertIn("após todo push", agents)
                guia = (pasta / "docs/lint-e-formatacao.md").read_text(encoding="utf-8").lower()
                self.assertIn("proteção de branch", guia)
                self.assertIn("push direto", guia)
                self.assertIn("após todo push", guia)
                self.assertIn("antes do commit", guia)


if __name__ == "__main__":
    unittest.main()
