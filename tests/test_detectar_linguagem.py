"""Testes do detector de linguagem e executor de ferramentas corretas por linguagem."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SCRIPT = RAIZ / "scripts" / "detectar_linguagem.py"

CASOS_MANIFESTO = [
    ("python", "pyproject.toml", "[project]\nname='x'\n", "ruff", "pre-commit"),
    ("typescript", "package.json", '{"name": "x"}\n', "eslint", "husky"),
    ("java", "pom.xml", "<project/>\n", "spotless", "lefthook"),
    ("go", "go.mod", "module example.com/x\n", "golangci-lint", "lefthook"),
    ("csharp", "App.csproj", "<Project/>\n", "dotnet format", "husky"),
    ("rust", "Cargo.toml", "[package]\nname='x'\n", "cargo clippy", "lefthook"),
    ("php", "composer.json", '{"name": "x/y"}\n', "php-cs-fixer", "lefthook"),
    ("ruby", "Gemfile", 'source "https://rubygems.org"\n', "rubocop", "lefthook"),
    ("dart", "pubspec.yaml", "name: app\n", "dart analyze", "lefthook"),
]


def rodar(*args):
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


class DetectorLinguagem(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_detecta_todas_as_9_linguagens_por_manifesto(self):
        for ling, arquivo, conteudo, lint_esperado, hook_esperado in CASOS_MANIFESTO:
            with self.subTest(ling=ling):
                pasta = self.base / ling
                pasta.mkdir()
                (pasta / arquivo).write_text(conteudo, encoding="utf-8")
                r = rodar(str(pasta), "--json")
                self.assertEqual(r.returncode, 0, r.stderr)
                dados = json.loads(r.stdout)
                self.assertEqual(dados["principal"], ling)
                self.assertIn(ling, dados["detectadas"])
                ferr = dados["ferramentas"][ling]
                self.assertIn(lint_esperado, " ".join(ferr["lint"]).lower())
                self.assertIn(hook_esperado, ferr["pre_commit"].lower())
                self.assertTrue(ferr["teste"])
                self.assertEqual(ferr["workflow_lint"], ".github/workflows/lint.yml")

    def test_detecta_por_extensao_quando_sem_manifesto(self):
        pasta = self.base / "so-extensao"
        pasta.mkdir()
        (pasta / "main.rs").write_text("fn main() {}\n", encoding="utf-8")
        r = rodar(str(pasta), "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        dados = json.loads(r.stdout)
        self.assertEqual(dados["principal"], "rust")

    def test_detecta_projeto_poliglota(self):
        pasta = self.base / "poli"
        pasta.mkdir()
        (pasta / "package.json").write_text('{"name":"web"}\n', encoding="utf-8")
        (pasta / "pyproject.toml").write_text("[project]\nname='api'\n", encoding="utf-8")
        r = rodar(str(pasta), "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        dados = json.loads(r.stdout)
        self.assertIn("typescript", dados["detectadas"])
        self.assertIn("python", dados["detectadas"])

    def test_pasta_vazia_retorna_outra(self):
        pasta = self.base / "vazia"
        pasta.mkdir()
        r = rodar(str(pasta), "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        dados = json.loads(r.stdout)
        self.assertEqual(dados["principal"], "outra")
        self.assertEqual(dados["detectadas"], [])

    def test_rodar_em_pasta_sem_linguagem_retorna_codigo_2(self):
        pasta = self.base / "sem-ling"
        pasta.mkdir()
        r = rodar(str(pasta), "--rodar")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("nenhuma linguagem", r.stderr.lower())

    def test_detecta_repositorio_do_metodo_como_python(self):
        r = rodar(str(RAIZ), "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        dados = json.loads(r.stdout)
        self.assertEqual(dados["principal"], "python")


if __name__ == "__main__":
    unittest.main()
