"""Testes do orquestrador de fatias em background e múltiplos agentes por especialista (§14.4)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SCRIPT = RAIZ / "scripts" / "orquestrar_fatias.py"


def rodar(*args):
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


class OrquestradorFatias(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_planejar_dimensiona_multiplos_agentes_por_porte_e_fatias_disjuntas(self):
        plano_peq = self.base / "plano-peq.json"
        plano_grd = self.base / "plano-grd.json"
        fatias = "src/a.py,src/b.py,src/c.py,src/d.py,src/e.py,src/f.py"
        r1 = rodar("--planejar", "--especialista", "engenheiro-full-stack",
                   "--porte", "pequeno", "--fatias", fatias, "--saida", str(plano_peq))
        self.assertEqual(r1.returncode, 0, r1.stderr)
        d1 = json.loads(plano_peq.read_text(encoding="utf-8"))
        self.assertEqual(len(d1["workers"]), 1)

        r2 = rodar("--planejar", "--especialista", "engenheiro-full-stack",
                   "--porte", "grande", "--fatias", fatias, "--saida", str(plano_grd))
        self.assertEqual(r2.returncode, 0, r2.stderr)
        d2 = json.loads(plano_grd.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(d2["workers"]), 3)
        todos_arquivos = []
        for w in d2["workers"]:
            self.assertEqual(w["especialista"], "engenheiro-full-stack")
            self.assertTrue(w["arquivos"])
            todos_arquivos.extend(w["arquivos"])
        # Nenhuma sobreposição e todos os 6 arquivos cobertos.
        self.assertEqual(sorted(todos_arquivos), sorted(fatias.split(",")))

    def test_reprova_fatias_sobrepostas_entre_agentes(self):
        plano = self.base / "sobreposto.json"
        plano.write_text(json.dumps({
            "objetivo": "teste de sobreposição",
            "workers": [
                {"id": "fs-1", "especialista": "engenheiro-full-stack", "arquivos": ["src/a.py"],
                 "comando": [sys.executable, "-c", "print('ok')"]},
                {"id": "fs-2", "especialista": "engenheiro-full-stack", "arquivos": ["src/a.py", "src/b.py"],
                 "comando": [sys.executable, "-c", "print('ok')"]},
            ],
        }), encoding="utf-8")
        r = rodar("--plano", str(plano), "--tmp", str(self.base / "tarefa"))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("sobrepos", (r.stdout + r.stderr).lower())

    def test_executa_em_paralelo_em_background_compila_e_economiza_saida(self):
        pasta_tarefa = self.base / "tarefa-ok"
        pasta_tarefa.mkdir()
        fora_do_manifesto = pasta_tarefa / "nota-manual.txt"
        fora_do_manifesto.write_text("não apagar", encoding="utf-8")

        plano = self.base / "plano-ok.json"
        workers = []
        for i in range(1, 4):
            # Cada worker despeja 60 linhas no log; nada disso pode poluir o stdout principal.
            codigo = f"for n in range(60): print('log-worker-{i}-linha', n)"
            workers.append({
                "id": f"engenheiro-full-stack-{i}",
                "especialista": "engenheiro-full-stack",
                "arquivos": [f"src/modulo_{i}.py"],
                "comando": [sys.executable, "-c", codigo],
            })
        plano.write_text(json.dumps({"objetivo": "fatiar 3 módulos", "workers": workers}), encoding="utf-8")

        r = rodar("--plano", str(plano), "--tmp", str(pasta_tarefa), "--max-paralelo", "3", "--limpar-sucesso")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas_stdout = [l for l in r.stdout.strip().splitlines() if l.strip()]
        self.assertLessEqual(len(linhas_stdout), 2, f"stdout verboso demais: {r.stdout}")
        self.assertNotIn("log-worker-1-linha", r.stdout)

        compilado_path = pasta_tarefa / "resultado-compilado.json"
        self.assertTrue(compilado_path.exists())
        compilado = json.loads(compilado_path.read_text(encoding="utf-8"))
        self.assertTrue(compilado["pronto_para_testes"])
        self.assertEqual(compilado["total_workers"], 3)
        self.assertEqual(compilado["falhas"], [])
        self.assertEqual(sorted(compilado["arquivos_compilados"]),
                         ["src/modulo_1.py", "src/modulo_2.py", "src/modulo_3.py"])
        self.assertTrue((pasta_tarefa / "estado.json").exists())
        self.assertTrue((pasta_tarefa / "manifesto.json").exists())
        # Arquivo fora do manifesto permanece intacto; logs descartáveis foram limpos.
        self.assertTrue(fora_do_manifesto.exists())
        self.assertEqual(list((pasta_tarefa / "logs").glob("*.log")), [])

    def test_falha_em_uma_fatia_marca_nao_pronto_e_preserva_logs(self):
        pasta_tarefa = self.base / "tarefa-falha"
        plano = self.base / "plano-falha.json"
        plano.write_text(json.dumps({
            "objetivo": "testar falha parcial",
            "workers": [
                {"id": "fs-1", "especialista": "engenheiro-full-stack", "arquivos": ["src/a.py"],
                 "comando": [sys.executable, "-c", "print('ok')"]},
                {"id": "fs-2", "especialista": "engenheiro-full-stack", "arquivos": ["src/b.py"],
                 "comando": [sys.executable, "-c", "import sys; print('erro detalhado'); sys.exit(1)"]},
            ],
        }), encoding="utf-8")

        r = rodar("--plano", str(plano), "--tmp", str(pasta_tarefa), "--limpar-sucesso")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        compilado = json.loads((pasta_tarefa / "resultado-compilado.json").read_text(encoding="utf-8"))
        self.assertFalse(compilado["pronto_para_testes"])
        self.assertEqual(len(compilado["falhas"]), 1)
        self.assertEqual(compilado["falhas"][0]["id"], "fs-2")
        # Interrompido/falhado não apaga logs (§14.4).
        self.assertTrue(Path(compilado["falhas"][0]["log"]).exists())

    def test_limpeza_e_idempotente_e_recusa_caminho_fora_da_pasta(self):
        pasta_tarefa = self.base / "tarefa-limpar"
        pasta_tarefa.mkdir()
        externo = self.base / "segredo-externo.txt"
        externo.write_text("intocavel", encoding="utf-8")
        descartavel = pasta_tarefa / "temp.log"
        descartavel.write_text("lixo", encoding="utf-8")
        evidencia = pasta_tarefa / "resultado-compilado.json"
        evidencia.write_text('{"pronto_para_testes": true}', encoding="utf-8")
        (pasta_tarefa / "manifesto.json").write_text(json.dumps({
            "itens": [
                {"caminho": "temp.log", "classe": "descartavel", "criador": "teste"},
                {"caminho": "../segredo-externo.txt", "classe": "descartavel", "criador": "malicioso"},
                {"caminho": "resultado-compilado.json", "classe": "evidencia", "criador": "teste"},
            ],
        }), encoding="utf-8")

        r1 = rodar("--limpar", str(pasta_tarefa))
        self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
        self.assertFalse(descartavel.exists())
        self.assertTrue(evidencia.exists())
        self.assertTrue(externo.exists())

        # Rodar pela segunda vez é idempotente.
        r2 = rodar("--limpar", str(pasta_tarefa))
        self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
        self.assertTrue(evidencia.exists())
        self.assertTrue(externo.exists())


if __name__ == "__main__":
    unittest.main()
