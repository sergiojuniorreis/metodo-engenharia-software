"""Testes negativos de Gate 2 da extensão MES-MCP: fronteira, deny-by-default, evidência e segredos."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ_EXT = Path(__file__).resolve().parent.parent
ENTRY = RAIZ_EXT / "mes_mcp" / "__main__.py"
RAIZ_METODO = RAIZ_EXT.parent.parent


def rodar_cli(*args):
    return subprocess.run(
        [sys.executable, "-I", str(ENTRY), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


class Gate2SegurancaMESMCP(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.ws = self.base / "ws"
        self.ws.mkdir()
        (self.ws / "scripts").mkdir()
        (self.ws / "tests").mkdir()
        (self.ws / "scripts" / "validar.py").write_text("print('ok')\n", encoding="utf-8")
        (self.ws / "tests" / "test_ok.py").write_text(
            "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n",
            encoding="utf-8",
        )
        self.state_dir = self.base / "state"

    def tearDown(self):
        self._tmp.cleanup()

    def test_bloqueia_traversal_caminho_absoluto_e_unc(self):
        for escopo in ("../fora", str(self.base), r"\\servidor\compartilhamento"):
            with self.subTest(escopo=escopo):
                r = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state_dir),
                              "--call", "mes_detect_stack", "--args", json.dumps({"escopo": escopo}))
                self.assertEqual(r.returncode, 1)
                d = json.loads(r.stdout)
                self.assertEqual(d["status"], "blocked")

    def test_bloqueia_argumentos_extras_e_tentativa_de_trocar_workspace(self):
        r = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state_dir),
                      "--call", "mes_detect_stack",
                      "--args", json.dumps({"escopo": ".", "workspace": str(self.base)}))
        self.assertEqual(r.returncode, 1)
        d = json.loads(r.stdout)
        self.assertEqual(d["status"], "blocked")
        self.assertIn("não permitido", d["summary"].lower())

    def test_deny_by_default_recusa_comando_desconhecido_e_checks_sem_opt_in(self):
        for tool in ("run_shell", "mes_run_checks"):
            with self.subTest(tool=tool):
                r = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state_dir),
                              "--call", tool)
                self.assertEqual(r.returncode, 1)
                d = json.loads(r.stdout)
                self.assertEqual(d["status"], "blocked")

    def test_run_checks_opt_in_evidencia_obsolescencia_e_adulteracao(self):
        # 1) Execução autorizada com --permitir-execucao gera evidência válida.
        r_run = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state_dir),
                          "--permitir-execucao", "--call", "mes_run_checks", "--args", '{"escopo":"."}')
        self.assertEqual(r_run.returncode, 0, r_run.stdout + r_run.stderr)
        d_run = json.loads(r_run.stdout)
        self.assertEqual(d_run["status"], "pass")
        run_id = d_run["run_id"]
        self.assertIn(run_id, d_run["evidence_ids"])

        # 2) Gate aprova tecnicamente com evidência intacta e atual, mantendo autorização DEV obrigatória.
        r_gate1 = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state_dir),
                            "--call", "mes_delivery_gate", "--args", json.dumps({"run_id": run_id}))
        self.assertEqual(r_gate1.returncode, 0, r_gate1.stdout + r_gate1.stderr)
        d_g1 = json.loads(r_gate1.stdout)
        self.assertEqual(d_g1["status"], "pass")
        self.assertTrue(d_g1["data"]["aprovado_tecnico"])
        self.assertTrue(d_g1["data"]["autorizacao_dev_obrigatoria"])

        # 3) Modificar o código invalida a evidência automaticamente (obsolescência).
        (self.ws / "scripts" / "validar.py").write_text("print('mudou')\n", encoding="utf-8")
        r_gate2 = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state_dir),
                            "--call", "mes_delivery_gate", "--args", json.dumps({"run_id": run_id}))
        self.assertEqual(r_gate2.returncode, 1)
        d_g2 = json.loads(r_gate2.stdout)
        self.assertEqual(d_g2["status"], "blocked")
        self.assertIn("obsoleta", " ".join(d_g2["warnings"]).lower())

        # 4) Adulterar o arquivo JSON de evidência é detectado por SHA-256.
        ev_file = self.state_dir / "evidencias" / f"{run_id}.json"
        reg = json.loads(ev_file.read_text(encoding="utf-8"))
        reg["status"] = "pass"
        reg["resultados"] = [{"comando": ["fake"], "status": "pass"}]
        ev_file.write_text(json.dumps(reg), encoding="utf-8")
        r_gate3 = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state_dir),
                            "--call", "mes_delivery_gate", "--args", json.dumps({"run_id": run_id}))
        self.assertEqual(r_gate3.returncode, 1)
        d_g3 = json.loads(r_gate3.stdout)
        self.assertEqual(d_g3["status"], "blocked")
        self.assertIn("adulteração", " ".join(d_g3["warnings"]).lower())

    def test_redige_segredo_impresso_durante_check(self):
        (self.ws / "scripts" / "validar.py").write_text(
            "print('TOK=' + 'ghp_' + 'Z' * 24)\n", encoding="utf-8",
        )
        r = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state_dir),
                      "--permitir-execucao", "--call", "mes_run_checks", "--args", '{"escopo":"."}')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("ghp_" + "Z" * 24, r.stdout)
        self.assertIn("[SEGREDO_REDIGIDO]", r.stdout)

    def test_gate_recusa_run_id_inexistente_ou_com_traversal(self):
        for rid in ("inexistente_1234", "../../etc/passwd"):
            with self.subTest(rid=rid):
                r = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state_dir),
                              "--call", "mes_delivery_gate", "--args", json.dumps({"run_id": rid}))
                self.assertEqual(r.returncode, 1)
                d = json.loads(r.stdout)
                self.assertEqual(d["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
