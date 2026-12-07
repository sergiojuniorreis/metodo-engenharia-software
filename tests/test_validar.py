"""Testes do validador: cada defeito plantado numa cópia do repositório tem de reprovar.

Uso: python -m unittest discover -s tests -v
"""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
IGNORAR = shutil.ignore_patterns(".git", "docs", "__pycache__")


def rodar(raiz):
    r = subprocess.run(
        [sys.executable, "-I", str(raiz / "scripts" / "validar.py")],
        capture_output=True, text=True, encoding="utf-8",
    )
    return r.returncode, r.stdout


class Validador(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name) / "repo"
        shutil.copytree(RAIZ, self.raiz, ignore=IGNORAR)

    def tearDown(self):
        self._tmp.cleanup()

    def acrescentar(self, rel, texto):
        p = self.raiz / rel
        p.write_text(p.read_text(encoding="utf-8") + texto, encoding="utf-8")

    def trocar(self, rel, antigo, novo):
        p = self.raiz / rel
        t = p.read_text(encoding="utf-8")
        self.assertIn(antigo, t, f"pré-condição: '{antigo}' em {rel}")
        p.write_text(t.replace(antigo, novo, 1), encoding="utf-8")

    def reprova(self, trecho):
        codigo, saida = rodar(self.raiz)
        self.assertEqual(codigo, 1, saida)
        self.assertIn(trecho, saida)

    def test_repositorio_limpo_passa(self):
        codigo, saida = rodar(self.raiz)
        self.assertEqual(codigo, 0, saida)

    def test_secao_inexistente(self):
        self.acrescentar("references/15-vocabulario.md", "\nVer §99.\n")
        self.reprova("§99 não existe")

    def test_subsecao_inexistente(self):
        self.acrescentar("references/15-vocabulario.md", "\nVer §16.6.42.\n")
        self.reprova("§16.6.42 não existe")

    def test_item_da_pauta_inexistente(self):
        self.acrescentar("references/15-vocabulario.md", "\nPauta §14.6 item 99.\n")
        self.reprova("item 99 da pauta")

    def test_caminho_citado_inexistente(self):
        self.acrescentar("README.md", "\nLeia `references/nao-existe.md`.\n")
        self.reprova("caminho citado não existe")

    def test_link_quebrado(self):
        self.acrescentar("README.md", "\n[x](nao-existe.md)\n")
        self.reprova("link quebrado")

    def test_arquivo_de_referencia_sem_rota(self):
        (self.raiz / "references" / "orfao.md").write_text("# §99 — órfão\n", encoding="utf-8")
        self.reprova("não está na tabela 'Como carregar'")

    def test_rota_para_arquivo_inexistente(self):
        self.trocar("SKILL.md", "`14-portao.md` |", "`14-portao-x.md` |")
        self.reprova("14-portao-x.md, que não existe")

    def test_agente_sem_modelo(self):
        p = self.raiz / "agents" / "auditor-entrega.md"
        p.write_text(re.sub(r"^model: .*\n", "", p.read_text(encoding="utf-8"), flags=re.M), encoding="utf-8")
        self.reprova("model ausente ou desconhecido")

    def test_agente_com_nome_errado(self):
        self.trocar("agents/auditor-entrega.md", "name: auditor-entrega", "name: outro")
        self.reprova("diferente do arquivo")

    def test_agente_com_ferramenta_desconhecida(self):
        self.trocar("agents/especialista-seguranca.md", "tools: Read, Glob, Grep, Bash", "tools: Read, Hack")
        self.reprova("ferramentas desconhecidas")

    def test_padrao_de_segredo(self):
        self.acrescentar("agents/README.md", "\nchave ghp_" + "a" * 30 + "\n")
        self.reprova("padrão de segredo")

    def test_comando_sem_descricao(self):
        self.trocar("commands/estudo.md", "description: ", "descricao: ")
        self.reprova("comando sem cabeçalho")

    def test_redefinicao_de_alto_risco_fora_do_portao(self):
        self.acrescentar("agents/README.md", "\nMudança que grava, remove ou mexe em lote é alto risco.\n")
        self.reprova("redefine 'alto risco'")

    def test_pauta_item_a_item(self):
        self.acrescentar("agents/README.md", "\nResponda a pauta do §14.6 item a item.\n")
        self.reprova("a pauta é por gatilho")

    def test_caractere_de_controle(self):
        self.acrescentar("README.md", "\nCopy-Item \"$tmp\x07gents\"\n")
        self.reprova("caractere de controle")

    def test_nucleo_acima_do_teto(self):
        self.acrescentar("SKILL.md", "\n" + "x" * 13000 + "\n")
        self.reprova("acima do teto")

    def test_modelo_de_agents_acima_do_teto(self):
        self.acrescentar("templates/AGENTS.modelo.md", "\n" + "x" * 4000 + "\n")
        self.reprova("acima do teto")

    def test_descricao_da_skill_longa_demais(self):
        # A descrição entra em toda sessão, mesmo sem a skill disparar: teto de contexto, não só o do formato.
        self.trocar("SKILL.md", "description: ", "description: " + "x" * 701)
        self.reprova("acima de 700")

    def test_nucleo_acima_do_teto_enxuto(self):
        self.acrescentar("SKILL.md", "\n" + "x" * 7001 + "\n")
        self.reprova("acima do teto de 7000")

    def test_relatorio_curto_divergente_do_portao(self):
        self.trocar("SKILL.md", "Segredo      varredura do diff → limpa", "Segredo      varredura → limpa")
        self.reprova("relatório curto do SKILL.md diferente do §14.0")

    def test_instalacao_sobrescreve_o_perfil(self):
        self.trocar("README.md", 'if (-not (Test-Path "$skill\\PERFIL.md")) { Copy-Item',
                    'Copy-Item "$skill\\PERFIL.modelo.md" "$skill\\PERFIL.md" # { Copy-Item')
        self.reprova("sobrescreve o PERFIL.md")

    def test_instalacao_bash_sem_guarda_do_perfil(self):
        self.trocar("README.md", '[ -f "$S/PERFIL.md" ] || cp', 'cp')
        self.reprova("sobrescreve o PERFIL.md")

    def test_instalacao_sem_o_medidor(self):
        self.trocar("README.md", ', "$tmp\\scripts\\medir_contexto.py"', '')
        self.reprova("não instala scripts/medir_contexto.py")

    def test_nucleo_sem_relatorio_curto(self):
        p = self.raiz / "SKILL.md"
        t = p.read_text(encoding="utf-8")
        p.write_text(t.replace("Nível        trivial — ", "Nivel trivial "), encoding="utf-8")
        self.reprova("relatório curto")

    def test_ferramenta_sem_regra_de_documentacao_oficial(self):
        p = self.raiz / "references" / "14-3-4-ferramenta-agentes.md"
        t = p.read_text(encoding="utf-8")
        p.write_text(re.sub(r"(?i)documentação oficial", "guia informal", t), encoding="utf-8")
        self.reprova("documentação oficial")

    def test_ferramentas_por_linguagem_sem_husky_lint_staged(self):
        p = self.raiz / "references" / "17-especialidades" / "ferramentas-por-linguagem.md"
        t = p.read_text(encoding="utf-8")
        p.write_text(re.sub(r"(?i)husky|lint-staged", "outro-hook", t), encoding="utf-8")
        self.reprova("Husky")

    def test_contexto_sem_antigravity_no_claude_md(self):
        p = self.raiz / "references" / "18-contexto-cache.md"
        t = p.read_text(encoding="utf-8")
        p.write_text(re.sub(r"(?i)antigravity", "outro-editor", t), encoding="utf-8")
        self.reprova("Antigravity")

    def test_modelo_agents_sem_claude_md_e_antigravity(self):
        p = self.raiz / "templates" / "AGENTS.modelo.md"
        t = p.read_text(encoding="utf-8")
        p.write_text(re.sub(r"(?i)antigravity", "outro-editor", t), encoding="utf-8")
        self.reprova("Antigravity")

    def test_devops_sem_regra_de_merge_com_pr_sujo(self):
        p = self.raiz / "references" / "17-especialidades" / "devops-sre.md"
        t = p.read_text(encoding="utf-8")
        p.write_text(re.sub(r"(?i)sujo", "incompleto", t), encoding="utf-8")
        self.reprova("pull request sujo")

    def test_devops_sem_versoes_mais_recentes_actions(self):
        p = self.raiz / "references" / "17-especialidades" / "devops-sre.md"
        t = p.read_text(encoding="utf-8")
        p.write_text(re.sub(r"(?i)versões mais recentes", "versões antigas", t), encoding="utf-8")
        self.reprova("versões mais recentes")

    def test_ferramentas_sem_workflow_pr_eslint_prettier(self):
        p = self.raiz / "references" / "17-especialidades" / "ferramentas-por-linguagem.md"
        t = p.read_text(encoding="utf-8")
        p.write_text(t.replace(".github/workflows/lint.yml", "outro-arquivo.yml"), encoding="utf-8")
        self.reprova("lint.yml")

    def test_agents_projeto_sem_regra_de_merge_sujo(self):
        p = self.raiz / "AGENTS.md"
        t = p.read_text(encoding="utf-8")
        p.write_text(re.sub(r"(?i)sujo", "incompleto", t), encoding="utf-8")
        self.reprova("pull request sujo")

    def test_devops_sem_proibicao_de_push_direto_na_main(self):
        p = self.raiz / "references" / "17-especialidades" / "devops-sre.md"
        t = p.read_text(encoding="utf-8")
        p.write_text(re.sub(r"(?i)push direto", "envio comum", t), encoding="utf-8")
        self.reprova("push direto")

    def test_devops_sem_regra_de_protecao_de_branch_e_ci_pos_push(self):
        p = self.raiz / "references" / "17-especialidades" / "devops-sre.md"
        t = p.read_text(encoding="utf-8")
        t = re.sub(r"(?i)proteção de branch", "regra informal", t)
        t = re.sub(r"(?i)após todo push", "eventualmente", t)
        p.write_text(t, encoding="utf-8")
        self.reprova("proteção de branch")

    def test_modelo_agents_sem_pr_obrigatorio_e_ci_pos_push(self):
        p = self.raiz / "templates" / "AGENTS.modelo.md"
        t = p.read_text(encoding="utf-8")
        t = re.sub(r"(?i)push direto", "envio comum", t)
        t = re.sub(r"(?i)após todo push", "eventualmente", t)
        p.write_text(t, encoding="utf-8")
        self.reprova("push direto")

    def test_agents_projeto_sem_pr_obrigatorio_e_ci_pos_push(self):
        p = self.raiz / "AGENTS.md"
        t = p.read_text(encoding="utf-8")
        t = re.sub(r"(?i)push direto", "envio comum", t)
        t = re.sub(r"(?i)após todo push", "eventualmente", t)
        p.write_text(t, encoding="utf-8")
        self.reprova("push direto")

    def test_entrega_sem_pr_obrigatorio_e_ci_pos_push(self):
        p = self.raiz / "commands" / "entrega.md"
        t = p.read_text(encoding="utf-8")
        t = re.sub(r"(?i)push direto", "envio comum", t)
        t = re.sub(r"(?i)após todo push", "eventualmente", t)
        p.write_text(t, encoding="utf-8")
        self.reprova("commands/entrega.md")

    def test_instalacao_sem_o_detector_de_linguagem(self):
        self.trocar("README.md", ', "$tmp\\scripts\\detectar_linguagem.py"', '')
        self.reprova("não instala scripts/detectar_linguagem.py")

    def test_ferramentas_sem_equivalentes_todas_linguagens(self):
        p = self.raiz / "references" / "17-especialidades" / "ferramentas-por-linguagem.md"
        t = p.read_text(encoding="utf-8")
        t = re.sub(r"(?i)golangci-lint|lefthook|php-cs-fixer|rubocop|dart analyze", "outra", t)
        p.write_text(t, encoding="utf-8")
        self.reprova("golangci-lint")

    def test_devops_sem_portao_aprovacao_dev(self):
        p = self.raiz / "references" / "17-especialidades" / "devops-sre.md"
        t = p.read_text(encoding="utf-8")
        t = re.sub(r"(?i)aprovacao-merge", "sem-portao", t)
        p.write_text(t, encoding="utf-8")
        self.reprova("aprovacao-merge")

    def test_validar_yml_sem_portao_aprovacao_dev(self):
        p = self.raiz / ".github" / "workflows" / "validar.yml"
        t = p.read_text(encoding="utf-8")
        t = re.sub(r"(?i)aprovacao-merge", "sem-portao", t)
        p.write_text(t, encoding="utf-8")
        self.reprova("validar.yml")

    def test_instalacao_sem_o_orquestrador(self):
        self.trocar("README.md", ', "$tmp\\scripts\\orquestrar_fatias.py"', '')
        self.reprova("não instala scripts/orquestrar_fatias.py")

    def test_agentes_sem_orquestracao_background_e_multi_especialista(self):
        p = self.raiz / "references" / "14-3-4-ferramenta-agentes.md"
        t = p.read_text(encoding="utf-8")
        t = re.sub(r"(?i)orquestrar_fatias\.py|background|testes sequentes", "outro", t)
        p.write_text(t, encoding="utf-8")
        self.reprova("background")

    def test_agents_readme_sem_dimensionamento_por_porte(self):
        p = self.raiz / "agents" / "README.md"
        t = p.read_text(encoding="utf-8")
        t = re.sub(r"(?i)testes sequentes|background", "outro", t)
        p.write_text(t, encoding="utf-8")
        self.reprova("agents/README.md")

    def test_readme_sem_instrucoes_antigravity_e_outras_llms(self):
        p = self.raiz / "README.md"
        t = p.read_text(encoding="utf-8")
        t = re.sub(r"(?i)\.gemini/config/skills|ollama|system prompt", "outro", t)
        p.write_text(t, encoding="utf-8")
        self.reprova("README.md")

    def test_frontmatter_com_dois_pontos_sem_aspas_falha(self):
        self.trocar(
            "commands/estudo.md",
            "argument-hint: <descrição do projeto ou da mudança de rumo>",
            "argument-hint: [modo: invalido]",
        )
        self.reprova("YAML")


if __name__ == "__main__":
    unittest.main()
