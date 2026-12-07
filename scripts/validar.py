"""Valida o repositório do método: referências § e itens da pauta, caminhos, roteamento, agentes e segredos.

Uso: python scripts/validar.py   (código de saída 0 = tudo certo; 1 = falhas listadas)
Só biblioteca padrão. Roda igual local e na CI.
"""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MODELOS = {"sonnet", "opus", "haiku", "inherit"}
FERRAMENTAS = {"Read", "Glob", "Grep", "Bash", "Edit", "Write", "WebSearch", "WebFetch", "NotebookEdit"}
PADROES_SEGREDO = [
    r"sk-[A-Za-z0-9_-]{20,}", r"ghp_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}",
    r"AKIA[A-Z0-9]{16}", r"AIza[A-Za-z0-9_-]{30,}", r"xox[bp]-[A-Za-z0-9-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}",
]
IGNORAR = {"docs", ".git", "node_modules"}

falhas = []
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def arquivos(sufixos):
    for p in sorted(RAIZ.rglob("*")):
        if p.is_file() and p.suffix in sufixos and not IGNORAR.intersection(p.relative_to(RAIZ).parts):
            yield p


def ler(p):
    return p.read_text(encoding="utf-8")


def secoes_definidas():
    """Seções que existem, tiradas dos próprios títulos."""
    definidas = set()
    for p in arquivos({".md"}):
        for linha in ler(p).splitlines():
            m = re.match(r"#{1,3} §(\d+(?:\.\d+)*)\b", linha)
            if m:
                definidas.add(m.group(1))
            m = re.match(r"## (\d+(?:\.\d+)*)\.?\s", linha)
            if m:
                definidas.add(m.group(1))
            if p.name.startswith("03-"):
                m = re.match(r"### ([A-D])\. ", linha)
                if m:
                    definidas.add("3" + m.group(1))
    # "§16" e "§17" sem subitem apontam para o conjunto de módulos/especialidades
    for grupo in ("16", "17"):
        if any(s.startswith(grupo + ".") for s in definidas):
            definidas.add(grupo)
    return definidas


def itens_da_pauta():
    texto = ler(RAIZ / "references" / "14-6-pauta-seguranca.md")
    return {int(n) for n in re.findall(r"^(\d+)\. \*\*", texto, flags=re.M)}


def checar_referencias():
    definidas = secoes_definidas()
    itens = itens_da_pauta()
    for p in arquivos({".md"}):
        for n, linha in enumerate(ler(p).splitlines(), 1):
            for ref in re.findall(r"§(\d+(?:\.\d+)*[A-Z]?)", linha):
                if ref not in definidas:
                    falhas.append(f"{p.relative_to(RAIZ)}:{n}: §{ref} não existe")
            for grupo in re.findall(r"§14\.6[:*,\s]+(?:itens|item)\s+((?:\d+(?:,\s*|\s+e\s+)?)+)", linha):
                for num in re.findall(r"\d+", grupo):
                    if int(num) not in itens:
                        falhas.append(f"{p.relative_to(RAIZ)}:{n}: item {num} da pauta §14.6 não existe")


def checar_caminhos():
    for p in arquivos({".md"}):
        for n, linha in enumerate(ler(p).splitlines(), 1):
            for cam in re.findall(r"`((?:references|agents|templates|scripts|exemplos|evals|tests)/[^`*<>\s]+\.(?:md|py|ya?ml))`", linha):
                if not (RAIZ / cam).exists():
                    falhas.append(f"{p.relative_to(RAIZ)}:{n}: caminho citado não existe: {cam}")
            for cam in re.findall(r"\]\(([^)#:]+)\)", linha):
                if not (p.parent / cam).exists():
                    falhas.append(f"{p.relative_to(RAIZ)}:{n}: link quebrado: {cam}")


def cabecalho(p):
    texto = ler(p)
    if not texto.startswith("---\n"):
        return None
    fim = texto.find("\n---", 4)
    if fim == -1:
        return None
    campos = {}
    for linha in texto[4:fim].splitlines():
        if ":" in linha:
            chave, valor = linha.split(":", 1)
            campos[chave.strip()] = valor.strip().strip('"').strip("'")
    return campos


def checar_yaml_cabecalho(p):
    """Confere em stdlib que o frontmatter YAML não tem continuação solta nem ': ' sem aspas."""
    texto = ler(p)
    rel = p.relative_to(RAIZ)
    if not texto.startswith("---\n"):
        return
    fim = texto.find("\n---", 4)
    if fim == -1:
        falhas.append(f"{rel}: cabeçalho YAML sem fechamento '---'")
        return
    for n, linha in enumerate(texto[4:fim].splitlines(), 2):
        if not linha.strip():
            continue
        if ":" not in linha:
            falhas.append(f"{rel}:{n}: linha solta no cabeçalho YAML sem chave: {linha.strip()[:60]}")
            continue
        chave, valor = linha.split(":", 1)
        val = valor.strip()
        citado = (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'"))
        if ": " in val and not citado:
            falhas.append(f"{rel}:{n}: valor YAML de '{chave.strip()}' contém ': ' sem aspas")


def checar_agentes():
    for p in sorted((RAIZ / "agents").glob("*.md")):
        if p.name == "README.md":
            continue
        checar_yaml_cabecalho(p)
        c = cabecalho(p)
        rel = p.relative_to(RAIZ)
        if c is None:
            falhas.append(f"{rel}: sem cabeçalho ---")
            continue
        if c.get("name") != p.stem:
            falhas.append(f"{rel}: name '{c.get('name')}' diferente do arquivo")
        if len(c.get("description", "")) < 40:
            falhas.append(f"{rel}: description ausente ou curta demais")
        desconhecidas = {t.strip() for t in c.get("tools", "").split(",")} - FERRAMENTAS
        if desconhecidas:
            falhas.append(f"{rel}: ferramentas desconhecidas: {sorted(desconhecidas)}")
        modelo = c.get("model", "")
        if modelo not in MODELOS and not modelo.startswith("claude-"):
            falhas.append(f"{rel}: model ausente ou desconhecido: '{modelo}'")
        if f"`{p.stem}`" not in ler(RAIZ / "agents" / "README.md"):
            falhas.append(f"{rel}: agente não listado em agents/README.md")
    checar_yaml_cabecalho(RAIZ / "SKILL.md")
    c = cabecalho(RAIZ / "SKILL.md") or {}
    if c.get("name") != "metodo-engenharia-software":
        falhas.append("SKILL.md: name ausente ou errado")
    if not 0 < len(c.get("description", "")) <= TETO_DESCRICAO:
        falhas.append(f"SKILL.md: description vazia ou acima de {TETO_DESCRICAO} caracteres "
                      "(entra em toda sessão, §18)")


def checar_comandos():
    for p in sorted((RAIZ / "commands").glob("*.md")):
        checar_yaml_cabecalho(p)
        c = cabecalho(p)
        if c is None or len(c.get("description", "")) < 20:
            falhas.append(f"{p.relative_to(RAIZ)}: comando sem cabeçalho com description")
        elif "$ARGUMENTS" not in ler(p):
            falhas.append(f"{p.relative_to(RAIZ)}: comando não usa $ARGUMENTS")


def checar_roteamento():
    """Todo arquivo de references/ está na tabela "Como carregar" do SKILL.md, e vice-versa."""
    texto = ler(RAIZ / "SKILL.md")
    inicio = texto.index("## Como carregar")
    tabela = texto[inicio:]
    roteados = set(re.findall(r"\| `([^`]+\.md)` \|$", tabela, flags=re.M))
    existentes = {p.relative_to(RAIZ / "references").as_posix() for p in (RAIZ / "references").rglob("*.md")}
    for f in sorted(roteados - existentes):
        falhas.append(f"SKILL.md: tabela aponta para references/{f}, que não existe")
    for f in sorted(existentes - roteados):
        falhas.append(f"references/{f}: não está na tabela 'Como carregar' do SKILL.md")


LIMITES = {"SKILL.md": 7000, "templates/AGENTS.modelo.md": 3000}
TETO_DESCRICAO = 700


def relatorio_curto(texto):
    """O bloco do relatório curto (nível trivial), ou None."""
    m = re.search(r"```text\nNível        trivial — .*?```", texto, flags=re.S)
    return m.group(0) if m else None


def checar_tamanho():
    """Função de aptidão: o que entra sempre no contexto tem teto (§18)."""
    for rel, teto in LIMITES.items():
        n = len(ler(RAIZ / rel))
        if n > teto:
            falhas.append(f"{rel}: {n} caracteres, acima do teto de {teto} (§18)")
    nucleo = ler(RAIZ / "SKILL.md")
    if "`PERFIL.md`" not in nucleo:
        falhas.append("SKILL.md: não manda ler o PERFIL.md")
    # A mudança trivial se faz só com o núcleo; a cópia do relatório curto é travada igual à do §14.0.
    copia, fonte = relatorio_curto(nucleo), relatorio_curto(ler(RAIZ / "references" / "14-portao.md"))
    if copia is None:
        falhas.append("SKILL.md: sem o relatório curto do nível trivial (o trivial não carrega o §14)")
    elif copia != fonte:
        falhas.append("SKILL.md: relatório curto do SKILL.md diferente do §14.0 (references/14-portao.md)")


GUARDAS_PERFIL = ['[ -f "$S/PERFIL.md" ] || cp', 'if (-not (Test-Path "$skill\\PERFIL.md"))']


def checar_instalacao():
    """A instalação do README cria o PERFIL.md só se faltar (atualizar não apaga o perfil
    preenchido) e instala os scripts que a skill usa, nos dois blocos (bash e PowerShell)."""
    texto = ler(RAIZ / "README.md")
    inicio = texto.find("## Instalar")
    secao = texto[inicio:texto.find("\n## ", inicio + 1)] if inicio != -1 else ""
    for linha in secao.splitlines():
        if re.search(r"PERFIL\.md\"?\s*($|[;#}])", linha) and not any(g in linha for g in GUARDAS_PERFIL):
            falhas.append(f"README.md: instalação sobrescreve o PERFIL.md do dono: {linha.strip()[:80]}")
    for guarda in GUARDAS_PERFIL:
        if guarda not in secao:
            falhas.append(f"README.md: instalação sobrescreve o PERFIL.md (falta a guarda `{guarda}`)")
    copias = "\n".join(l for l in secao.splitlines() if l.startswith(("cp ", "Copy-Item ")))
    for script in ("iniciar_projeto.py", "medir_contexto.py", "detectar_linguagem.py", "orquestrar_fatias.py"):
        if f"/scripts/{script}" not in copias or f"\\scripts\\{script}" not in copias:
            falhas.append(f"README.md: a instalação não instala scripts/{script} nos dois blocos")


# Definições que moram só no §14.0. Reescrevê-las em outro arquivo já gerou contradição duas vezes.
REDEFINICOES = [
    (r"Mudança que grava, remove", "redefine 'alto risco' fora do §14.0 — aponte para o §14.0"),
    (r"Item omitido conta como\s+falhado", "regra antiga da pauta 'item a item' — a pauta é por gatilho (§14.0)"),
    (r"(?i)pauta[^\n]{0,30}item a item", "pauta 'item a item' — a pauta é por gatilho (§14.0)"),
]


def checar_redefinicoes():
    for p in arquivos({".md"}):
        if p.name in ("CHANGELOG.md",):
            continue
        texto = ler(p)
        for padrao, motivo in REDEFINICOES:
            for m in re.finditer(padrao, texto):
                n = texto.count("\n", 0, m.start()) + 1
                falhas.append(f"{p.relative_to(RAIZ)}:{n}: {motivo}")


def checar_controle():
    """Caractere de controle num texto quebra comando copiado (ex.: \r, \a, \t vindos de escape errado)."""
    regex = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
    for p in arquivos({".md", ".py", ".yml", ".yaml", ".json"}):
        for n, linha in enumerate(ler(p).splitlines(), 1):
            if regex.search(linha):
                falhas.append(f"{p.relative_to(RAIZ)}:{n}: caractere de controle no texto")


def checar_segredos():
    regex = re.compile("|".join(PADROES_SEGREDO))
    for p in arquivos({".md", ".py", ".yml", ".yaml", ".json", ".txt"}):
        if p.name == "validar.py":
            continue
        for n, linha in enumerate(ler(p).splitlines(), 1):
            if regex.search(linha):
                falhas.append(f"{p.relative_to(RAIZ)}:{n}: padrão de segredo (valor não impresso)")


def checar_padroes_obrigatorios():
    """Garante regras estruturais que a skill e o kit devem sempre preservar (§14.3, §17.5, §17.9, §18)."""
    norm = lambda p: " ".join(ler(p).lower().split())
    ferr = norm(RAIZ / "references" / "14-3-4-ferramenta-agentes.md")
    if "documentação oficial" not in ferr or "versão instalada" not in ferr:
        falhas.append("references/14-3-4-ferramenta-agentes.md: §14.3 deve exigir a documentação oficial da versão instalada")
    for termo, rotulo in [("background", "execução em background"),
                          ("orquestrar_fatias.py", "scripts/orquestrar_fatias.py"),
                          ("testes sequentes", "entrega compilada pronta para testes sequentes")]:
        if termo not in ferr:
            falhas.append(f"references/14-3-4-ferramenta-agentes.md: §14.4 deve prever {rotulo}")
    ag_readme = norm(RAIZ / "agents" / "README.md")
    if "background" not in ag_readme or "testes sequentes" not in ag_readme:
        falhas.append("agents/README.md: deve prever múltiplos agentes em background compilando para testes sequentes")
    readme = norm(RAIZ / "README.md")
    for termo, rotulo in [(".gemini/config/skills", "instalação no Antigravity"),
                          ("ollama", "uso com LLMs open-source/locais (Ollama)"),
                          ("system prompt", "uso em qualquer LLM via system prompt")]:
        if termo not in readme:
            falhas.append(f"README.md: deve documentar {rotulo}")
    ling = norm(RAIZ / "references" / "17-especialidades" / "ferramentas-por-linguagem.md")
    for termo, rotulo in [("husky", "Husky"), ("lint-staged", "lint-staged"),
                          ("eslint", "ESLint"), ("prettier", "Prettier"),
                          ("pre-commit", "pre-commit"), ("ruff", "Ruff"),
                          ("spotless", "Spotless"), ("ktlint", "ktlint"),
                          ("golangci-lint", "golangci-lint"), ("husky.net", "Husky.Net"),
                          ("dotnet format", "dotnet format"), ("cargo clippy", "cargo clippy"),
                          ("lefthook", "Lefthook"), ("php-cs-fixer", "PHP-CS-Fixer"),
                          ("rubocop", "RuboCop"), ("dart analyze", "dart analyze"),
                          ("detectar_linguagem.py", "detecção automática de linguagem"),
                          (".github/workflows/lint.yml", ".github/workflows/lint.yml"),
                          ("pull_request", "pull_request"),
                          ("documentação oficial", "documentação oficial")]:
        if termo not in ling:
            falhas.append(f"references/17-especialidades/ferramentas-por-linguagem.md: falta {rotulo} no §17.9")
    devops = norm(RAIZ / "references" / "17-especialidades" / "devops-sre.md")
    if "versões mais recentes" not in devops:
        falhas.append("references/17-especialidades/devops-sre.md: §17.5 deve exigir versões mais recentes das actions")
    if "merge" not in devops or "sujo" not in devops:
        falhas.append("references/17-especialidades/devops-sre.md: §17.5 deve proibir merge com pull request sujo ou com erro")
    for termo, rotulo in [("push direto", "proibição de push direto na main"),
                          ("proteção de branch", "proteção de branch ativa no GitHub"),
                          ("antes do commit", "validação local 100% verde antes do commit"),
                          ("após todo push", "CI do GitHub 100% verde após todo push"),
                          ("aprovacao-merge", "portão de aprovação obrigatória do DEV (aprovacao-merge)")]:
        if termo not in devops:
            falhas.append(f"references/17-especialidades/devops-sre.md: §17.5 deve exigir {rotulo}")
    validar_wf = norm(RAIZ / ".github" / "workflows" / "validar.yml")
    if "autorizacao-dev" not in validar_wf or "aprovacao-merge" not in validar_wf:
        falhas.append(".github/workflows/validar.yml: deve incluir o job autorizacao-dev com environment aprovacao-merge")
    ctx = norm(RAIZ / "references" / "18-contexto-cache.md")
    for termo, rotulo in [("agents.md", "AGENTS.md"), ("claude.md", "CLAUDE.md"), ("antigravity", "Antigravity")]:
        if termo not in ctx:
            falhas.append(f"references/18-contexto-cache.md: falta {rotulo} no §18")
    modelo = norm(RAIZ / "templates" / "AGENTS.modelo.md")
    for termo, rotulo in [("claude.md", "CLAUDE.md"), ("antigravity", "Antigravity"),
                          ("sujo", "regra de pull request sujo"),
                          ("push direto", "proibição de push direto na main"),
                          ("após todo push", "CI do GitHub 100% verde após todo push")]:
        if termo not in modelo:
            falhas.append(f"templates/AGENTS.modelo.md: falta {rotulo} no modelo")
    agents_raiz = RAIZ / "AGENTS.md"
    agents_txt = norm(agents_raiz) if agents_raiz.exists() else ""
    if not agents_raiz.exists() or "sujo" not in agents_txt or "merge" not in agents_txt:
        falhas.append("AGENTS.md: deve existir e proibir merge com pull request sujo ou com erro")
    if "push direto" not in agents_txt or "após todo push" not in agents_txt:
        falhas.append("AGENTS.md: deve exigir Pull Request sem push direto na main e CI 100% verde após todo push")
    entrega = norm(RAIZ / "commands" / "entrega.md")
    if "push direto" not in entrega or "após todo push" not in entrega:
        falhas.append("commands/entrega.md: deve exigir Pull Request sem push direto na main e CI 100% verde após todo push")


checar_referencias()
checar_caminhos()
checar_agentes()
checar_comandos()
checar_roteamento()
checar_tamanho()
checar_instalacao()
checar_redefinicoes()
checar_controle()
checar_segredos()
checar_padroes_obrigatorios()

if falhas:
    print("\n".join(falhas))
    print(f"\n{len(falhas)} falha(s).")
    sys.exit(1)
print("ok: referências, caminhos, roteamento, agentes e varredura de segredo")
