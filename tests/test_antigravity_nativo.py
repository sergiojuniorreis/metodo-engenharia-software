"""Valida a adaptação nativa do método para o Google Antigravity (.agents/) e a compatibilidade com o Claude Code."""
import json
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FERRAMENTAS_ANTIGRAVITY = {
    "read_file",
    "edit_file",
    "write_file",
    "run_command",
    "manage_task",
    "search_web",
}
FERRAMENTAS_CLAUDE = {
    "Read",
    "Glob",
    "Grep",
    "Edit",
    "Write",
    "Bash",
    "WebSearch",
    "WebFetch",
    "NotebookEdit",
}
COMANDOS_ESPERADOS = ("iniciar", "estudo", "mudanca", "entrega")


def ler_frontmatter(caminho: Path) -> tuple[dict[str, str], str]:
    texto = caminho.read_text(encoding="utf-8")
    if not texto.startswith("---\n"):
        raise AssertionError(f"{caminho}: sem cabeçalho YAML '---'")
    fim = texto.find("\n---", 4)
    if fim == -1:
        raise AssertionError(f"{caminho}: cabeçalho YAML sem fechamento '---'")
    campos: dict[str, str] = {}
    for linha in texto[4:fim].splitlines():
        if not linha.strip():
            continue
        if ":" not in linha:
            raise AssertionError(f"{caminho}: linha solta no frontmatter: {linha}")
        chave, valor = linha.split(":", 1)
        campos[chave.strip()] = valor.strip().strip('"').strip("'")
    corpo = texto[fim + 4 :]
    return campos, corpo


def extrair_lista_tools(valor: str) -> set[str]:
    limpo = valor.strip()
    if limpo.startswith("[") and limpo.endswith("]"):
        limpo = limpo[1:-1]
    return {item.strip().strip('"').strip("'") for item in limpo.split(",") if item.strip()}


class AntigravityNativo(unittest.TestCase):
    def test_skills_nativas_existem_e_tem_frontmatter_valido(self):
        skills_dir = RAIZ / ".agents" / "skills"
        esperadas = ("metodo-engenharia-software",) + COMANDOS_ESPERADOS
        for nome in esperadas:
            arq = skills_dir / nome / "SKILL.md"
            self.assertTrue(arq.is_file(), f"Skill ausente: {arq}")
            campos, corpo = ler_frontmatter(arq)
            self.assertEqual(campos.get("name"), nome, f"{arq}: name deve coincidir com a pasta")
            self.assertGreaterEqual(len(campos.get("description", "")), 20, f"{arq}: description curta/ausente")
            if nome in COMANDOS_ESPERADOS:
                self.assertEqual(
                    campos.get("disable-model-invocation"),
                    "true",
                    f"{arq}: comandos manuais devem declarar disable-model-invocation: true",
                )
                self.assertNotIn("$ARGUMENTS", corpo, f"{arq}: não pode conter placeholder $ARGUMENTS")
                self.assertNotRegex(corpo, r"(?<!\w)\$1(?!\w)", f"{arq}: não pode conter placeholder $1")

    def test_skill_principal_em_paridade_com_raiz(self):
        raiz_campos, _ = ler_frontmatter(RAIZ / "SKILL.md")
        agy_arq = RAIZ / ".agents" / "skills" / "metodo-engenharia-software" / "SKILL.md"
        self.assertTrue(agy_arq.is_file(), f"Skill principal ausente: {agy_arq}")
        agy_campos, agy_corpo = ler_frontmatter(agy_arq)
        self.assertEqual(agy_campos.get("name"), raiz_campos.get("name"))
        self.assertEqual(agy_campos.get("description"), raiz_campos.get("description"))
        self.assertIn("references/14-portao.md", agy_corpo)
        self.assertIn("`PERFIL.md`", agy_corpo)

    def test_subagentes_nativos_cobrem_todos_os_especialistas(self):
        originais = sorted(p.stem for p in (RAIZ / "agents").glob("*.md") if p.name != "README.md")
        self.assertEqual(len(originais), 8)
        agy_dir = RAIZ / ".agents" / "agents"
        for nome in originais:
            arq = agy_dir / f"{nome}.md"
            self.assertTrue(arq.is_file(), f"Subagente nativo ausente: {arq}")
            campos, _ = ler_frontmatter(arq)
            self.assertEqual(campos.get("name"), nome)
            self.assertGreaterEqual(len(campos.get("description", "")), 40)
            self.assertEqual(campos.get("subagent"), "true")
            self.assertEqual(campos.get("mainAgent"), "false")
            self.assertNotIn("model", campos, f"{arq}: remover campo model específico do Claude Code")
            tools = extrair_lista_tools(campos.get("tools", ""))
            self.assertTrue(tools, f"{arq}: tools não pode ser vazio")
            self.assertEqual(tools - FERRAMENTAS_ANTIGRAVITY, set(), f"{arq}: ferramentas inválidas: {tools}")
            self.assertEqual(tools & FERRAMENTAS_CLAUDE, set(), f"{arq}: vazou ferramenta do Claude Code")
            if nome in ("auditor-entrega", "especialista-seguranca"):
                self.assertNotIn("edit_file", tools, f"{arq}: auditor não pode editar")
                self.assertNotIn("write_file", tools, f"{arq}: auditor não pode gravar")

    def test_mcp_config_json_valido_e_read_only(self):
        arq = RAIZ / ".agents" / "mcp_config.json"
        self.assertTrue(arq.is_file(), f"Configuração MCP ausente: {arq}")
        dados = json.loads(arq.read_text(encoding="utf-8"))
        self.assertIn("mcpServers", dados)
        self.assertIn("mes", dados["mcpServers"])
        srv = dados["mcpServers"]["mes"]
        self.assertIn(srv.get("command"), ("python", "python3"))
        args = srv.get("args", [])
        self.assertIn("-I", args)
        self.assertIn("--serve", args)
        self.assertIn("--workspace", args)
        self.assertTrue(any("extensions/mes-mcp/mes_mcp/__main__.py" in a for a in args))
        self.assertNotIn("--permitir-execucao", args)

    def test_readme_documenta_instalacao_antigravity_e_preserva_claude_code(self):
        readme = (RAIZ / "README.md").read_text(encoding="utf-8")
        for trecho in (
            ".agents/skills/",
            ".agents/agents/",
            ".agents/mcp_config.json",
            "agy plugin import claude",
            "~/.claude/skills/metodo-engenharia-software",
            "~/.claude/commands",
        ):
            self.assertIn(trecho, readme, f"README.md deve documentar {trecho}")

    def test_compatibilidade_claude_code_preservada(self):
        self.assertTrue((RAIZ / "CLAUDE.md").is_file())
        for cmd in COMANDOS_ESPERADOS:
            arq = RAIZ / "commands" / f"{cmd}.md"
            self.assertTrue(arq.is_file())
            self.assertIn("$ARGUMENTS", arq.read_text(encoding="utf-8"))
        originais = [p for p in (RAIZ / "agents").glob("*.md") if p.name != "README.md"]
        self.assertEqual(len(originais), 8)


if __name__ == "__main__":
    unittest.main()
