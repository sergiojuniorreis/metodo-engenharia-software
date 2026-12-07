"""Testes de Gate 1 da extensão MES-MCP: handshake STDIO real, tools read-only, CLI, cache e telemetria."""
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


def dialogar_stdio(mensagens, *extra_args):
    payload = "\n".join(json.dumps(m, ensure_ascii=False) for m in mensagens) + "\n"
    r = subprocess.run(
        [sys.executable, "-I", str(ENTRY), *extra_args, "--serve"],
        input=payload,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=20,
    )
    linhas = [l for l in r.stdout.splitlines() if l.strip()]
    respostas = [json.loads(l) for l in linhas]
    return r, respostas


class Gate1MESMCP(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.ws = self.base / "projeto"
        self.ws.mkdir()
        (self.ws / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
        (self.ws / "app.py").write_text("def ok():\n    return True\n", encoding="utf-8")
        self.state_dir = self.base / "state"

    def tearDown(self):
        self._tmp.cleanup()

    def test_handshake_stdio_real_e_ferramentas_read_only(self):
        msgs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"clientInfo": {"name": "teste", "version": "1"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "ping"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "mes_status", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "mes_detect_stack", "arguments": {"escopo": "."}}},
            {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "mes_get_rules", "arguments": {"topico": "14", "max_chars": 600}}},
            {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "mes_select_tools", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "mes_context_budget", "arguments": {}}},
        ]
        r, resps = dialogar_stdio(msgs, "--workspace", str(self.ws), "--state-dir", str(self.state_dir))
        self.assertEqual(r.returncode, 0, r.stderr)
        # 8 requisições com id (a notificação não gera resposta).
        self.assertEqual(len(resps), 8)
        self.assertEqual(resps[0]["result"]["serverInfo"]["name"], "mes-mcp")
        self.assertTrue(resps[0]["result"]["serverInfo"]["toolsHash"])
        nomes = [t["name"] for t in resps[2]["result"]["tools"]]
        self.assertIn("mes_status", nomes)
        self.assertIn("mes_detect_stack", nomes)
        self.assertIn("mes_get_rules", nomes)
        self.assertNotIn("mes_run_checks", nomes)  # read-only por padrão

        status_env = resps[3]["result"]["structuredContent"]
        self.assertEqual(status_env["schema_version"], "1")
        self.assertEqual(status_env["status"], "pass")
        self.assertFalse(status_env["data"]["orquestrador_exposto_mcp"])

        stack_env = resps[4]["result"]["structuredContent"]
        self.assertEqual(stack_env["data"]["principal"], "python")

        rules_env = resps[5]["result"]["structuredContent"]
        self.assertEqual(rules_env["status"], "pass")
        self.assertLessEqual(len(rules_env["data"]["trecho"]), 600)

        budget_env = resps[7]["result"]["structuredContent"]
        self.assertGreater(budget_env["data"]["mcp_schemas_caracteres"], 0)

    def test_equivalencia_cli_e_cache_com_invalidacao(self):
        r1 = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state_dir),
                       "--call", "mes_detect_stack", "--args", '{"escopo":"."}')
        self.assertEqual(r1.returncode, 0, r1.stderr)
        d1 = json.loads(r1.stdout)
        self.assertEqual(d1["data"]["principal"], "python")
        self.assertFalse(d1["data"]["cache_hit"])

        r2 = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state_dir),
                       "--call", "mes_detect_stack", "--args", '{"escopo":"."}')
        self.assertEqual(r2.returncode, 0, r2.stderr)
        d2 = json.loads(r2.stdout)
        self.assertTrue(d2["data"]["cache_hit"])

        # Alterar escopo invalida o cache automaticamente (chave honesta).
        (self.ws / "package.json").write_text('{"name":"web"}\n', encoding="utf-8")
        r3 = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state_dir),
                       "--call", "mes_detect_stack", "--args", '{"escopo":"."}')
        self.assertEqual(r3.returncode, 0, r3.stderr)
        d3 = json.loads(r3.stdout)
        self.assertFalse(d3["data"]["cache_hit"])
        self.assertIn("typescript", d3["data"]["detectadas"])

    def test_telemetria_local_opt_in_sem_codigo_nem_segredos(self):
        tel = self.base / "telemetria.jsonl"
        r = rodar_cli("--workspace", str(self.ws), "--state-dir", str(self.state_dir),
                      "--telemetria", str(tel), "--call", "mes_status")
        self.assertEqual(r.returncode, 0, r.stderr)
        linhas = [json.loads(l) for l in tel.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(linhas), 1)
        self.assertEqual(linhas[0]["tool"], "mes_status")
        self.assertEqual(linhas[0]["status"], "pass")
        self.assertIn("duracao_ms", linhas[0])
        self.assertNotIn("def ok", tel.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
