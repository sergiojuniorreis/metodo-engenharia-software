"""Testes estruturais e comportamentais determinísticos da evolução seletiva (Ponytail + GStack/Design Engineering)."""
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "extensions" / "mes-mcp"))

from mes_mcp.nucleo import NucleoMES  # noqa: E402


class EvolucaoSeletivaTest(unittest.TestCase):
    def test_fase1_ponytail_em_full_stack_e_nunca_cortar(self):
        txt = (RAIZ / "references" / "17-especialidades" / "full-stack.md").read_text(encoding="utf-8")
        self.assertIn("Escada de simplicidade no código", txt)
        self.assertIn("nativo", txt.lower())
        self.assertIn("shortcut:", txt)
        # S02 negativo: nunca cortar validação, segurança, acessibilidade ou contrato por LOC
        self.assertIn("Nunca cortar", txt)
        self.assertIn("acessibilidade", txt.lower())
        self.assertIn("validação", txt.lower())

        agente = (RAIZ / "agents" / "engenheiro-full-stack.md").read_text(encoding="utf-8")
        self.assertIn("escada de simplicidade", agente.lower())

    def test_fase2_3_design_engineering_seletivo_e_templates(self):
        fe = (RAIZ / "references" / "16-modulos" / "front-end.md").read_text(encoding="utf-8")
        self.assertIn("## §16.6.9", fe)
        self.assertIn("DESIGN.md", fe)
        self.assertIn("UI/UX Pro Max", fe)
        self.assertIn("Impeccable", fe)
        self.assertIn("fallback", fe.lower())
        # Separação objetivo vs estético
        fe_norm = " ".join(fe.lower().split())
        self.assertIn("achados objetivos", fe_norm)
        self.assertIn("juízos estéticos", fe_norm)

        modelo_design = RAIZ / "templates" / "DESIGN.modelo.md"
        self.assertTrue(modelo_design.is_file(), "templates/DESIGN.modelo.md deve existir")
        txt_design = modelo_design.read_text(encoding="utf-8")
        self.assertLessEqual(len(txt_design), 2500)
        for termo in ("Tipografia", "Cores", "Espaçamento", "Estados críticos"):
            self.assertIn(termo, txt_design)

        agents_modelo = (RAIZ / "templates" / "AGENTS.modelo.md").read_text(encoding="utf-8")
        self.assertIn("DESIGN.md", agents_modelo)
        self.assertLessEqual(len(agents_modelo), 3000)

    def test_zero_agente_novo_e_perfis_opcionais_documentados(self):
        agentes = sorted(p.name for p in (RAIZ / "agents").glob("*.md") if p.name != "README.md")
        self.assertEqual(len(agentes), 8, f"Núcleo deve manter 8 agentes (encontrados: {agentes})")

        perfis = (RAIZ / "evolucao" / "avaliacao-mcps-e-perfis.md").read_text(encoding="utf-8")
        self.assertIn("UI/UX Pro Max", perfis)
        self.assertIn("Impeccable", perfis)
        self.assertIn("Apache-2.0", perfis)

        de = (RAIZ / "evolucao" / "design-engineering.md").read_text(encoding="utf-8")
        self.assertIn("DESIGN.md", de)
        self.assertIn("§16.6.9", de)

    def test_limites_documentais_skill_e_compatibilidade(self):
        skill = (RAIZ / "SKILL.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(skill), 7000)
        compat = (RAIZ / "evolucao" / "matriz-compatibilidade.md").read_text(encoding="utf-8")
        self.assertIn("DESIGN.md", compat)

    def test_s03_backend_sem_ui_nao_aciona_ferramentas_visuais(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            (ws / "pyproject.toml").write_text("[project]\nname = 'api-cli'\n", encoding="utf-8")
            (ws / "app.py").write_text("def soma(a, b):\n    return a + b\n", encoding="utf-8")
            nucleo = NucleoMES(ws, raiz_metodo=RAIZ, state_dir=ws / ".state", permitir_execucao=False)
            det = nucleo.mes_detect_stack(".")
            sel = nucleo.mes_select_tools(".")
            self.assertEqual(det["data"]["principal"], "python")
            self.assertNotIn("typescript", det["data"]["detectadas"])
            saida_sel = str(sel).lower()
            for visual in ("playwright", "storybook", "impeccable", "ui-ux-pro-max"):
                self.assertNotIn(visual, saida_sel)

    def test_s08_e_s09_bloqueio_executavel_e_evidencia_adulterada(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            (ws / "pyproject.toml").write_text("[project]\nname = 'demo'\n", encoding="utf-8")
            alvo = ws / "mod.py"
            alvo.write_text("X = 1\n", encoding="utf-8")
            nucleo_ro = NucleoMES(ws, raiz_metodo=RAIZ, state_dir=ws / ".state", permitir_execucao=False)
            # S08: traversal e execução sem opt-in bloqueados
            self.assertEqual(nucleo_ro.mes_detect_stack("../fora")["status"], "blocked")
            self.assertEqual(nucleo_ro.mes_run_checks(".")["status"], "blocked")

            # S09: evidência obsoleta/adulterada após alteração do arquivo é bloqueada no gate
            nucleo_rw = NucleoMES(ws, raiz_metodo=RAIZ, state_dir=ws / ".state2", permitir_execucao=True)
            reg = nucleo_rw.evidencias.gravar(
                run_id="chk_s09teste",
                escopo_path=ws,
                status="pass",
                resultados=[{"comando": ["echo"], "status": "pass", "codigo_saida": 0}],
            )
            self.assertEqual(nucleo_rw.mes_delivery_gate(reg["run_id"])["status"], "pass")
            # Altera arquivo no workspace sem re-executar check
            alvo.write_text("X = 2\n", encoding="utf-8")
            gate_apos = nucleo_rw.mes_delivery_gate(reg["run_id"])
            self.assertEqual(gate_apos["status"], "blocked")

    def test_s11_equivalencia_skill_e_mes_mcp(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            nucleo = NucleoMES(ws, raiz_metodo=RAIZ, state_dir=ws / ".state", permitir_execucao=False)
            r_fe = nucleo.mes_get_rules(topico="front-end")
            r_fs = nucleo.mes_get_rules(topico="full-stack")
            self.assertEqual(r_fe["status"], "pass")
            self.assertEqual(r_fe["data"]["selecionada"]["arquivo"], "references/16-modulos/front-end.md")
            self.assertEqual(r_fs["status"], "pass")
            self.assertEqual(r_fs["data"]["selecionada"]["arquivo"], "references/17-especialidades/full-stack.md")


if __name__ == "__main__":
    unittest.main()
