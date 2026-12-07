"""Contratos do método enxuto com seleção por briefing, MCPs sob demanda e auditoria sem viés."""
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


class ContratosBriefingMcpEnxuto(unittest.TestCase):
    def test_skill_tem_selecao_por_briefing_e_auditoria_sem_vies_no_teto(self):
        txt = (RAIZ / "SKILL.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(txt), 7000)
        low = txt.lower()
        self.assertIn("briefing", low)
        self.assertIn("sob demanda", low)
        self.assertIn("auditoria", low)
        self.assertIn("demandas de desenvolvimento", low)

    def test_agents_modelo_tem_ferramentas_e_mcps_ativos_no_teto(self):
        txt = (RAIZ / "templates" / "AGENTS.modelo.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(txt), 3000)
        low = txt.lower()
        self.assertIn("mcp", low)
        self.assertIn("ferramentas", low)
        self.assertIn("demandas de desenvolvimento", low)

    def test_estudo_tem_matriz_briefing_para_mcps_open_source(self):
        txt = (RAIZ / "references" / "03-estudo-de-abordagem.md").read_text(encoding="utf-8").lower()
        for termo in ("briefing", "context7", "serena", "semgrep", "playwright", "terraform", "progressive disclosure"):
            with self.subTest(termo=termo):
                self.assertIn(termo, txt)

    def test_ferramentas_tem_auditoria_sem_vies_e_orcamento_mcp(self):
        txt = (RAIZ / "references" / "14-3-4-ferramenta-agentes.md").read_text(encoding="utf-8").lower()
        self.assertIn("auditoria sem viés", txt)
        self.assertIn("progressive disclosure", txt)
        self.assertIn("gitleaks", txt)


if __name__ == "__main__":
    unittest.main()
