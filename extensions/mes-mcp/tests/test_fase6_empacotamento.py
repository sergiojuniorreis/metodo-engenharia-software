"""Testes de Gate 6: retenção/limpeza de telemetria, pyproject.toml, --metodo-dir e benchmark A–E."""
import json
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

RAIZ_EXT = Path(__file__).resolve().parent.parent
ENTRY = RAIZ_EXT / "mes_mcp" / "__main__.py"
RAIZ_METODO = RAIZ_EXT.parent.parent
BENCH = RAIZ_METODO / "evolucao" / "benchmark_contexto.py"


def rodar_cli(*args, env=None):
    return subprocess.run(
        [sys.executable, "-I", str(ENTRY), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
    )


class Gate6TelemetriaBenchmarkEmpacotamento(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.ws = self.base / "ws"
        self.ws.mkdir()
        (self.ws / "app.py").write_text("x = 1\n", encoding="utf-8")
        self.state = self.base / "state"

    def tearDown(self):
        self._tmp.cleanup()

    def test_telemetria_respeita_retencao_max_linhas_e_limpeza_idempotente(self):
        tel = self.base / "metricas.jsonl"
        for _ in range(5):
            r = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state),
                          "--telemetria", str(tel), "--telemetria-max-linhas", "3",
                          "--call", "mes_status")
            self.assertEqual(r.returncode, 0, r.stderr)
        linhas = [l for l in tel.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(linhas), 3)

        # Limpeza recusa arquivo que não é .jsonl.
        outro = self.base / "importante.txt"
        outro.write_text("manter", encoding="utf-8")
        r_rec = rodar_cli("--limpar-telemetria", str(outro))
        self.assertEqual(r_rec.returncode, 2)
        self.assertTrue(outro.exists())

        # Limpeza de .jsonl é idempotente.
        r1 = rodar_cli("--limpar-telemetria", str(tel))
        self.assertEqual(r1.returncode, 0, r1.stderr)
        self.assertFalse(tel.exists())
        r2 = rodar_cli("--limpar-telemetria", str(tel))
        self.assertEqual(r2.returncode, 0, r2.stderr)

    def test_pyproject_valido_sem_dependencias_externas_e_entry_point(self):
        dados = tomllib.loads((RAIZ_EXT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(dados["project"]["name"], "mes-mcp")
        self.assertEqual(dados["project"]["dependencies"], [])
        self.assertEqual(dados["project"]["license"]["text"], "MIT")
        self.assertEqual(dados["project"]["scripts"]["mes-mcp"], "mes_mcp.__main__:main")
        self.assertEqual(dados["tool"]["setuptools"]["packages"]["find"]["include"], ["mes_mcp*"])

    def test_metodo_dir_e_mes_root_funcionam_e_recusam_caminho_invalido(self):
        r_ok = rodar_cli("--metodo-dir", str(RAIZ_METODO), "--workspace", str(self.ws),
                         "--state-dir", str(self.state), "--call", "mes_status")
        self.assertEqual(r_ok.returncode, 0, r_ok.stderr)

        env = os.environ.copy()
        env["MES_ROOT"] = str(RAIZ_METODO)
        r_env = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state),
                          "--call", "mes_status", env=env)
        self.assertEqual(r_env.returncode, 0, r_env.stderr)

        vazio = self.base / "nao-eh-metodo"
        vazio.mkdir()
        r_bad = rodar_cli("--metodo-dir", str(vazio), "--workspace", str(self.ws), "--call", "mes_status")
        self.assertEqual(r_bad.returncode, 2)

    def test_harness_benchmark_gera_relatorio_auditavel_grupos_a_e(self):
        saida = self.base / "bench.json"
        r = subprocess.run(
            [sys.executable, "-I", str(BENCH), "--repeticoes", "2", "--saida", str(saida)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        dados = json.loads(saida.read_text(encoding="utf-8"))
        self.assertFalse(dados["ambiente"]["rede_usada"])
        self.assertEqual(dados["ambiente"]["custo_llm_usd"], 0.0)
        grupos = dados["grupos"]
        for chave in ("A_sem_mes", "B_mes_baseline", "C_mes_revisado_cli_sem_mcp",
                      "D_mes_mcp_stdio_local", "E_mes_mcp_mais_externos"):
            self.assertIn(chave, grupos)
        self.assertEqual(grupos["A_sem_mes"]["status"], "nao_executado")
        self.assertEqual(grupos["E_mes_mcp_mais_externos"]["status"], "nao_executado")
        self.assertIn("p95_ms", grupos["C_mes_revisado_cli_sem_mcp"]["detectar_linguagem_json"])
        self.assertIn("p95_ms", grupos["D_mes_mcp_stdio_local"]["sessao_persistente_get_rules"])


if __name__ == "__main__":
    unittest.main()
