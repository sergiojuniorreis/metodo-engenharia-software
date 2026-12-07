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

    def test_reprova_worker_id_com_path_traversal(self):
        ws = self.base / "ws-trav"
        ws.mkdir()
        tmp_dir = self.base / "tmp-trav"
        plano = self.base / "plano-trav.json"
        plano.write_text(json.dumps({
            "objetivo": "traversal em id",
            "cwd": str(ws),
            "workers": [{
                "id": "../../escaped_log",
                "especialista": "engenheiro-full-stack",
                "arquivos": ["src/a.py"],
                "comando": [sys.executable, "-c", "print('nao-deve-rodar')"],
            }],
        }), encoding="utf-8")
        r = rodar("--plano", str(plano), "--tmp", str(tmp_dir), "--workspace", str(ws))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("id", r.stderr.lower())
        self.assertNotIn("unrecognized arguments", r.stderr.lower())
        self.assertFalse((self.base / "escaped_log.log").exists())

    def test_reprova_sobreposicao_por_caminho_equivalente_e_case(self):
        ws = self.base / "ws-equiv"
        ws.mkdir()
        plano = self.base / "plano-equiv.json"
        plano.write_text(json.dumps({
            "objetivo": "sobreposicao equivalente",
            "cwd": str(ws),
            "workers": [
                {"id": "fs-1", "especialista": "engenheiro-full-stack", "arquivos": ["src/a.py"],
                 "comando": [sys.executable, "-c", "print('ok')"]},
                {"id": "fs-2", "especialista": "engenheiro-full-stack", "arquivos": ["src/sub/../a.py"],
                 "comando": [sys.executable, "-c", "print('ok')"]},
            ],
        }), encoding="utf-8")
        r = rodar("--plano", str(plano), "--tmp", str(self.base / "tmp-equiv"), "--workspace", str(ws))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("sobrepos", r.stderr.lower())

        if sys.platform.startswith("win"):
            plano_case = self.base / "plano-case.json"
            plano_case.write_text(json.dumps({
                "objetivo": "sobreposicao case windows",
                "cwd": str(ws),
                "workers": [
                    {"id": "fs-1", "especialista": "engenheiro-full-stack", "arquivos": ["src/a.py"],
                     "comando": [sys.executable, "-c", "print('ok')"]},
                    {"id": "fs-2", "especialista": "engenheiro-full-stack", "arquivos": ["src/A.py"],
                     "comando": [sys.executable, "-c", "print('ok')"]},
                ],
            }), encoding="utf-8")
            r_case = rodar("--plano", str(plano_case), "--tmp", str(self.base / "tmp-case"), "--workspace", str(ws))
            self.assertEqual(r_case.returncode, 2, r_case.stdout + r_case.stderr)
            self.assertIn("sobrepos", r_case.stderr.lower())

    def test_reprova_cwd_externo_e_caminho_fora_do_workspace(self):
        ws = self.base / "ws-conf"
        ws.mkdir()
        externo = self.base / "fora"
        externo.mkdir()

        plano_cwd = self.base / "plano-cwd.json"
        plano_cwd.write_text(json.dumps({
            "objetivo": "cwd externo",
            "cwd": str(externo),
            "workers": [{
                "id": "fs-1", "especialista": "engenheiro-full-stack", "arquivos": ["a.py"],
                "comando": [sys.executable, "-c", "print('ok')"],
            }],
        }), encoding="utf-8")
        r1 = rodar("--plano", str(plano_cwd), "--tmp", str(self.base / "tmp-cwd"), "--workspace", str(ws))
        self.assertEqual(r1.returncode, 2, r1.stdout + r1.stderr)
        self.assertIn("workspace", r1.stderr.lower())
        self.assertNotIn("unrecognized arguments", r1.stderr.lower())

        plano_arq = self.base / "plano-arq-fora.json"
        plano_arq.write_text(json.dumps({
            "objetivo": "arquivo fora do workspace",
            "cwd": str(ws),
            "workers": [{
                "id": "fs-1", "especialista": "engenheiro-full-stack", "arquivos": ["../fora/x.py"],
                "comando": [sys.executable, "-c", "print('ok')"],
            }],
        }), encoding="utf-8")
        r2 = rodar("--plano", str(plano_arq), "--tmp", str(self.base / "tmp-arq"), "--workspace", str(ws))
        self.assertEqual(r2.returncode, 2, r2.stdout + r2.stderr)
        self.assertIn("workspace", r2.stderr.lower())
        self.assertNotIn("unrecognized arguments", r2.stderr.lower())

    def test_escrita_dentro_da_fatia_declarada_aprova_e_registra_diff_real(self):
        ws = self.base / "ws-ok-write"
        ws.mkdir()
        tmp_dir = self.base / "tmp-ok-write"
        plano = self.base / "plano-ok-write.json"
        plano.write_text(json.dumps({
            "objetivo": "escrita permitida dentro da fatia",
            "cwd": str(ws),
            "workers": [{
                "id": "fs-ok", "especialista": "engenheiro-full-stack", "arquivos": ["permitido.py"],
                "comando": [sys.executable, "-c", "open('permitido.py', 'w', encoding='utf-8').write('ok = True\\n')"],
            }],
        }), encoding="utf-8")
        r = rodar("--plano", str(plano), "--tmp", str(tmp_dir), "--workspace", str(ws))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        comp = json.loads((tmp_dir / "resultado-compilado.json").read_text(encoding="utf-8"))
        self.assertTrue(comp["pronto_para_testes"])
        self.assertEqual(comp["violacoes_escopo"], [])
        self.assertIn("permitido.py", comp["arquivos_alterados_reais"])

    def test_reprova_comando_fora_da_allowlist_e_shells(self):
        ws = self.base / "ws-cmd"
        ws.mkdir()
        plano = self.base / "plano-shell.json"
        plano.write_text(json.dumps({
            "objetivo": "bloqueia shell",
            "cwd": str(ws),
            "workers": [{
                "id": "fs-1", "especialista": "engenheiro-full-stack", "arquivos": ["a.py"],
                "comando": ["bash", "-c", "echo oi"],
            }],
        }), encoding="utf-8")
        r = rodar("--plano", str(plano), "--tmp", str(self.base / "tmp-shell"), "--workspace", str(ws))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("permitid", r.stderr.lower())

    def test_timeout_encerra_worker_e_marca_nao_pronto(self):
        ws = self.base / "ws-timeout"
        ws.mkdir()
        tmp_dir = self.base / "tmp-timeout"
        plano = self.base / "plano-timeout.json"
        plano.write_text(json.dumps({
            "objetivo": "timeout de worker",
            "cwd": str(ws),
            "workers": [{
                "id": "fs-lento", "especialista": "engenheiro-full-stack", "arquivos": ["a.py"],
                "comando": [sys.executable, "-c", "import time; time.sleep(15)"],
            }],
        }), encoding="utf-8")
        r = rodar("--plano", str(plano), "--tmp", str(tmp_dir), "--workspace", str(ws), "--timeout", "1")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        estado = json.loads((tmp_dir / "estado.json").read_text(encoding="utf-8"))
        self.assertEqual(estado["status"], "falhou")
        compilado = json.loads((tmp_dir / "resultado-compilado.json").read_text(encoding="utf-8"))
        self.assertFalse(compilado["pronto_para_testes"])
        self.assertEqual(compilado["falhas"][0]["codigo_saida"], 124)

    def test_nao_herda_segredos_do_ambiente_e_redige_segredo_no_log(self):
        import os
        ws = self.base / "ws-sec"
        ws.mkdir()
        tmp_dir = self.base / "tmp-sec"
        plano = self.base / "plano-sec.json"
        codigo = (
            "import os; "
            "print('ENV=' + os.environ.get('MES_SEGREDO_TESTE', 'AUSENTE')); "
            "print('TOK=' + 'ghp_' + 'A' * 24)"
        )
        plano.write_text(json.dumps({
            "objetivo": "isolamento de ambiente e redacao",
            "cwd": str(ws),
            "workers": [{
                "id": "fs-sec", "especialista": "engenheiro-full-stack", "arquivos": ["a.py"],
                "comando": [sys.executable, "-c", codigo],
            }],
        }), encoding="utf-8")
        env = os.environ.copy()
        env["MES_SEGREDO_TESTE"] = "NAO_DEVE_VAZAR_123"
        r = subprocess.run(
            [sys.executable, "-I", str(SCRIPT), "--plano", str(plano), "--tmp", str(tmp_dir), "--workspace", str(ws)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        log_txt = (tmp_dir / "logs" / "fs-sec.log").read_text(encoding="utf-8")
        self.assertIn("ENV=AUSENTE", log_txt)
        self.assertNotIn("NAO_DEVE_VAZAR_123", log_txt)
        self.assertNotIn("ghp_" + "A" * 24, log_txt)
        self.assertIn("[SEGREDO_REDIGIDO]", log_txt)

    def test_erro_de_spawn_garante_estado_terminal_e_compilado(self):
        ws = self.base / "ws-spawn"
        ws.mkdir()
        tmp_dir = self.base / "tmp-spawn"
        plano = self.base / "plano-spawn.json"
        plano.write_text(json.dumps({
            "objetivo": "erro de spawn",
            "cwd": str(ws),
            "workers": [{
                "id": "fs-spawn", "especialista": "engenheiro-full-stack", "arquivos": ["a.py"],
                "comando": ["binario_inexistente_mes_999"],
            }],
        }), encoding="utf-8")
        r = rodar(
            "--plano", str(plano), "--tmp", str(tmp_dir), "--workspace", str(ws),
            "--comandos-permitidos", "binario_inexistente_mes_999",
        )
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        estado = json.loads((tmp_dir / "estado.json").read_text(encoding="utf-8"))
        self.assertEqual(estado["status"], "falhou")
        compilado = json.loads((tmp_dir / "resultado-compilado.json").read_text(encoding="utf-8"))
        self.assertFalse(compilado["pronto_para_testes"])

    def test_detecta_escrita_fora_da_fatia_declarada(self):
        ws = self.base / "ws-drift"
        ws.mkdir()
        tmp_dir = self.base / "tmp-drift"
        plano = self.base / "plano-drift.json"
        plano.write_text(json.dumps({
            "objetivo": "detectar drift de escrita",
            "cwd": str(ws),
            "workers": [{
                "id": "fs-drift", "especialista": "engenheiro-full-stack", "arquivos": ["declarado.py"],
                "comando": [sys.executable, "-c", "open('fora_do_escopo.py', 'w', encoding='utf-8').write('x=1\\n')"],
            }],
        }), encoding="utf-8")
        r = rodar("--plano", str(plano), "--tmp", str(tmp_dir), "--workspace", str(ws), "--limpar-sucesso")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        compilado = json.loads((tmp_dir / "resultado-compilado.json").read_text(encoding="utf-8"))
        self.assertFalse(compilado["pronto_para_testes"])
        self.assertIn("fora_do_escopo.py", compilado["violacoes_escopo"])
        self.assertTrue((tmp_dir / "logs" / "fs-drift.log").exists())

    def test_limita_tamanho_do_log_em_streaming(self):
        ws = self.base / "ws-log"
        ws.mkdir()
        tmp_dir = self.base / "tmp-log"
        plano = self.base / "plano-log.json"
        plano.write_text(json.dumps({
            "objetivo": "limite de bytes de log",
            "cwd": str(ws),
            "workers": [{
                "id": "fs-log", "especialista": "engenheiro-full-stack", "arquivos": ["a.py"],
                "comando": [sys.executable, "-c", "for i in range(400): print('X' * 40, i)"],
            }],
        }), encoding="utf-8")
        r = rodar(
            "--plano", str(plano), "--tmp", str(tmp_dir), "--workspace", str(ws),
            "--max-log-bytes", "512",
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        log_path = tmp_dir / "logs" / "fs-log.log"
        self.assertLessEqual(log_path.stat().st_size, 700)
        self.assertIn("LOG TRUNCADO", log_path.read_text(encoding="utf-8"))

    def test_dag_reprova_ciclo_e_dependencia_inexistente(self):
        ws = self.base / "ws-dag-err"
        ws.mkdir()
        plano_ciclo = self.base / "plano-ciclo.json"
        plano_ciclo.write_text(json.dumps({
            "objetivo": "ciclo",
            "cwd": str(ws),
            "workers": [
                {"id": "w1", "especialista": "fs", "arquivos": ["a.py"], "depende_de": ["w2"],
                 "comando": [sys.executable, "-c", "print('1')"]},
                {"id": "w2", "especialista": "fs", "arquivos": ["b.py"], "depende_de": ["w1"],
                 "comando": [sys.executable, "-c", "print('2')"]},
            ],
        }), encoding="utf-8")
        r1 = rodar("--plano", str(plano_ciclo), "--tmp", str(self.base / "tmp-ciclo"), "--workspace", str(ws))
        self.assertEqual(r1.returncode, 2, r1.stdout + r1.stderr)
        self.assertIn("ciclo", r1.stderr.lower())

        plano_inex = self.base / "plano-inex.json"
        plano_inex.write_text(json.dumps({
            "objetivo": "dep inexistente",
            "cwd": str(ws),
            "workers": [
                {"id": "w1", "especialista": "fs", "arquivos": ["a.py"], "depende_de": ["fantasma"],
                 "comando": [sys.executable, "-c", "print('1')"]},
            ],
        }), encoding="utf-8")
        r2 = rodar("--plano", str(plano_inex), "--tmp", str(self.base / "tmp-inex"), "--workspace", str(ws))
        self.assertEqual(r2.returncode, 2, r2.stdout + r2.stderr)
        self.assertIn("depend", r2.stderr.lower())

    def test_dag_executa_em_ordem_e_cancela_dependentes_na_falha(self):
        ws = self.base / "ws-dag-ok"
        ws.mkdir()
        tmp_ok = self.base / "tmp-dag-ok"
        plano_ok = self.base / "plano-dag-ok.json"
        plano_ok.write_text(json.dumps({
            "objetivo": "dag em ordem",
            "cwd": str(ws),
            "workers": [
                {"id": "impl", "especialista": "fs", "arquivos": ["impl.py"], "depende_de": ["contrato"],
                 "comando": [sys.executable, "-c",
                             "assert open('contrato.py').read().strip()=='OK'; open('impl.py','w').write('DONE\\n')"]},
                {"id": "contrato", "especialista": "arquiteto", "arquivos": ["contrato.py"],
                 "comando": [sys.executable, "-c", "open('contrato.py','w').write('OK\\n')"]},
            ],
        }), encoding="utf-8")
        r_ok = rodar("--plano", str(plano_ok), "--tmp", str(tmp_ok), "--workspace", str(ws))
        self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
        self.assertEqual((ws / "impl.py").read_text(encoding="utf-8").strip(), "DONE")

        # Quando a dependência falha, o dependente não executa.
        ws_fail = self.base / "ws-dag-fail"
        ws_fail.mkdir()
        tmp_fail = self.base / "tmp-dag-fail"
        plano_fail = self.base / "plano-dag-fail.json"
        plano_fail.write_text(json.dumps({
            "objetivo": "dag falha cascata",
            "cwd": str(ws_fail),
            "workers": [
                {"id": "base", "especialista": "arquiteto", "arquivos": ["a.py"],
                 "comando": [sys.executable, "-c", "import sys; sys.exit(1)"]},
                {"id": "filho", "especialista": "fs", "arquivos": ["b.py"], "depende_de": ["base"],
                 "comando": [sys.executable, "-c", "open('b.py','w').write('NAO_DEVIA\\n')"]},
            ],
        }), encoding="utf-8")
        r_fail = rodar("--plano", str(plano_fail), "--tmp", str(tmp_fail), "--workspace", str(ws_fail))
        self.assertEqual(r_fail.returncode, 1, r_fail.stdout + r_fail.stderr)
        self.assertFalse((ws_fail / "b.py").exists())
        comp = json.loads((tmp_fail / "resultado-compilado.json").read_text(encoding="utf-8"))
        st_filho = next(w["status"] for w in comp["workers"] if w["id"] == "filho")
        self.assertEqual(st_filho, "cancelado_por_dependencia")


if __name__ == "__main__":
    unittest.main()
