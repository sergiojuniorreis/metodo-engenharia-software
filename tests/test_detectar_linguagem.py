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

    def test_monorepo_mantem_extensao_mesmo_com_manifesto_de_outra_linguagem(self):
        pasta = self.base / "mono-ext"
        (pasta / "web").mkdir(parents=True)
        (pasta / "pyproject.toml").write_text("[project]\nname='api'\n", encoding="utf-8")
        (pasta / "web" / "app.ts").write_text("export const x = 1;\n", encoding="utf-8")
        r = rodar(str(pasta), "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        dados = json.loads(r.stdout)
        self.assertEqual(dados["principal"], "python")
        self.assertIn("typescript", dados["detectadas"])

    def test_manifesto_na_raiz_vence_fixture_em_subpasta(self):
        pasta = self.base / "raiz-vs-fixture"
        (pasta / "fixtures").mkdir(parents=True)
        (pasta / "package.json").write_text('{"name":"frontend"}\n', encoding="utf-8")
        for i in range(5):
            (pasta / f"m{i}.ts").write_text("export const v = 1;\n", encoding="utf-8")
        (pasta / "fixtures" / "pyproject.toml").write_text("[project]\nname='fix'\n", encoding="utf-8")
        r = rodar(str(pasta), "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        dados = json.loads(r.stdout)
        self.assertEqual(dados["principal"], "typescript")

    def test_subprojetos_em_subpastas_geram_componentes_com_raiz_propria(self):
        pasta = self.base / "subprojetos"
        (pasta / "backend").mkdir(parents=True)
        (pasta / "frontend").mkdir(parents=True)
        (pasta / "backend" / "pyproject.toml").write_text("[project]\nname='api'\n", encoding="utf-8")
        (pasta / "frontend" / "package.json").write_text('{"name":"web"}\n', encoding="utf-8")
        r = rodar(str(pasta), "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        dados = json.loads(r.stdout)
        raizes = {(c["linguagem"], c["raiz"]) for c in dados["componentes"]}
        self.assertIn(("python", "backend"), raizes)
        self.assertIn(("typescript", "frontend"), raizes)

    def test_poda_diretorios_ignorados_sem_visitar_node_modules(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("detectar_linguagem", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        pasta = self.base / "poda"
        (pasta / "node_modules" / "pkg").mkdir(parents=True)
        (pasta / "node_modules" / "pkg" / "index.js").write_text("module.exports={}\n", encoding="utf-8")
        (pasta / "package.json").write_text('{"name":"app"}\n', encoding="utf-8")

        arqs = [rel.as_posix() for _, rel in mod._iterar_arquivos(pasta)]
        self.assertEqual(arqs, ["package.json"])

    def test_comandos_go_php_java_flutter_e_npx_no_install(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("detectar_linguagem", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        p_go = self.base / "c_go"
        p_go.mkdir()
        cmds_go = mod._comandos_execucao(p_go, "go")
        self.assertTrue(any(c[0] == "gofmt" for c in cmds_go), f"gofmt ausente: {cmds_go}")

        p_ts = self.base / "c_ts"
        p_ts.mkdir()
        cmds_ts = mod._comandos_execucao(p_ts, "typescript")
        for c in cmds_ts:
            if c[0] == "npx":
                self.assertIn("--no-install", c)

        p_php = self.base / "c_php"
        (p_php / "vendor" / "bin").mkdir(parents=True)
        (p_php / "phpstan.neon").write_text("parameters:\n  level: 5\n", encoding="utf-8")
        cmds_php = mod._comandos_execucao(p_php, "php")
        self.assertTrue(any("phpstan" in c[0] for c in cmds_php), f"phpstan ausente: {cmds_php}")

        p_flut = self.base / "c_flutter"
        p_flut.mkdir()
        (p_flut / "pubspec.yaml").write_text("name: app\ndependencies:\n  flutter:\n    sdk: flutter\n", encoding="utf-8")
        cmds_flut = mod._comandos_execucao(p_flut, "dart")
        self.assertTrue(any(c[0] == "flutter" and "test" in c for c in cmds_flut), f"flutter test ausente: {cmds_flut}")

        p_java = self.base / "c_java"
        p_java.mkdir()
        (p_java / "gradlew.bat").write_text("@echo off\n", encoding="utf-8")
        (p_java / "App.kt").write_text("fun main() {}\n", encoding="utf-8")
        cmds_java = mod._comandos_execucao(p_java, "java")
        if sys.platform.startswith("win"):
            self.assertTrue(any("gradlew.bat" in c[0] for c in cmds_java), f"gradlew.bat ausente: {cmds_java}")
            self.assertTrue(any("ktlintCheck" in c for c in cmds_java), f"ktlintCheck ausente: {cmds_java}")

    def test_resolve_executavel_relativo_contra_raiz_do_componente(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("detectar_linguagem", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        pasta = self.base / "rel_exe"
        (pasta / "vendor" / "bin").mkdir(parents=True)
        fake_bin = pasta / "vendor" / "bin" / "tool_local"
        fake_bin.write_text("", encoding="utf-8")
        self.assertIsNotNone(mod._resolver_executavel("vendor/bin/tool_local", pasta))

        # Executável inválido não gera traceback sem tratamento em --rodar (retorna código 2).
        (pasta / "composer.json").write_text('{"name":"a/b"}\n', encoding="utf-8")
        (pasta / "vendor" / "bin" / "php-cs-fixer").write_text("nao-executavel", encoding="utf-8")
        r = rodar(str(pasta), "--rodar")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
