<div align="center">

# Método de Engenharia de Software

**Uma skill para agentes de IA e um guia para equipes: como se trabalha, como se decide e o que se considera entregue — em qualquer tipo de projeto.**

[![validar](https://github.com/sergiojuniorreis/metodo-engenharia-software/actions/workflows/validar.yml/badge.svg)](https://github.com/sergiojuniorreis/metodo-engenharia-software/actions/workflows/validar.yml)
[![Texto: CC BY 4.0](https://img.shields.io/badge/texto-CC%20BY%204.0-lightgrey.svg)](LICENSE)
[![Código: MIT](https://img.shields.io/badge/c%C3%B3digo-MIT-blue.svg)](LICENSE-CODE)

*Regra sem teste é boato.*

</div>

---

## O que é

Um método **exclusivo para demandas de desenvolvimento** — estudo, features, correções, análise de
bugs e deploy para LAB ou produção —, com ou sem IA: backend, frontend, mobile, desktop,
infraestrutura, dados, IA aplicada (RAG, agentes, MCP), ERP, integrações, extensões de navegador,
bibliotecas e CLIs.

Está escrito no formato **skill** (`SKILL.md` + `references/` + scripts em Python 3 puro), sem
dependência de provedor: funciona no **Claude Code**, no **Google Antigravity**, em IDEs/agentes
(Codex, Cursor, Windsurf, GitHub Copilot, Gemini CLI, Cline, OpenCode) e em **qualquer LLM
open-source/local ou proprietária** (Ollama, LM Studio, vLLM, OpenRouter, ChatGPT, Gemini,
DeepSeek, Qwen, Llama, Mistral, etc.). Também serve como guia de equipe: as regras são as mesmas
para quem escreve o código, seja gente ou modelo.

- **Estudo do briefing → ferramentas determinísticas e MCPs open-source sob demanda (§3, §14.3)**:
  lê o primeiro briefing do projeto, aplica as quatro análises do escopo e escolhe a linguagem, a
  base determinística universal (testes, lint, `gitleaks`, SAST, Branch Protection/PR) e só **2 a 4
  MCPs open-source** por projeto (0 MCP extra no trivial; *progressive disclosure* com `context7`,
  `serena`, `semgrep`, `github`, `playwright`, `terraform`, `inspector`/`contractguard`).
- **Auditoria sem viés (§14.4)**: máquina prova primeiro (suíte, lint, SAST, segredo, CI); a IA
  audita apenas regra de negócio, aderência à âncora e risco irreversível.
- **Portão proporcional**: toda alteração passa por ele, em três níveis — trivial, padrão e alto
  risco —, com a pauta de segurança de 15 itens.
- **Detecção automática de linguagem e qualidade em 9 linguagens** (`scripts/detectar_linguagem.py`
  e `/iniciar`): Python, TypeScript/JS, Java/Kotlin, Go, C#/.NET, Rust, PHP, Ruby e Dart/Flutter —
  cada uma com linter, formatador, hook de pré-commit equivalente a Husky + `lint-staged` e
  workflow `.github/workflows/lint.yml` em pull requests, seguindo a documentação oficial da versão
  instalada (§14.3, §17.9).
- **Pull Request obrigatório, branch `main` protegida e autorização do DEV**: proibido push direto
  na `main`, testes e lint locais 100% verdes antes do commit, CI do GitHub 100% verde após todo
  push e portão `autorizacao-dev` (`environment: aprovacao-merge`) exigindo aprovação expressa do
  DEV antes de finalizar commit e merge (§17.5).
- **Orquestração em background com economia de contexto** (`scripts/orquestrar_fatias.py`, §14.4):
  dimensiona múltiplos agentes do mesmo especialista conforme o porte, suporta dependências em DAG
  com detecção de ciclos, executa fatias disjuntas em background gravando logs em disco e devolve
  apenas o `resultado-compilado.json` enxuto para o método entrar com os testes sequentes.
- **Extensão opcional MES-MCP local-first** ([`extensions/mes-mcp/`](extensions/mes-mcp/README.md),
  [ADR-003](evolucao/adr/0003-arquitetura-mes-mcp.md)): servidor MCP STDIO (JSON-RPC 2.0) em
  Python 3 puro (0 dependências externas), somente leitura por padrão (`mes_status`,
  `mes_detect_stack`, `mes_get_rules`, `mes_select_tools`, `mes_context_budget`,
  `mes_delivery_gate`) com `mes_run_checks` opt-in, cache local e fallback integral para CLI/Skill.
- **Suporte nativo ao Google Antigravity (`.agents/`)**: além do Claude Code (`CLAUDE.md`,
  `commands/`, `agents/`), o repositório entrega a estrutura nativa pronta em `.agents/` — skill
  principal e comandos `/iniciar`, `/estudo`, `/mudanca` e `/entrega` em `.agents/skills/`, os 8
  subagentes adaptados em `.agents/agents/` e `.agents/mcp_config.json` (STDIO somente leitura).
  Veja [instalação e uso no Antigravity](#1-google-antigravity-agy-cli--ide).
- **Evolução, ADRs e provas medidas (`evolucao/`)**: diagnóstico das fases 0–6, decisões de
  arquitetura ([ADR-001](evolucao/adr/0001-diretorio-evolucao.md),
  [ADR-002](evolucao/adr/0002-concorrencia-agentes.md),
  [ADR-003](evolucao/adr/0003-arquitetura-mes-mcp.md)),
  [matriz de compatibilidade](evolucao/matriz-compatibilidade.md),
  [avaliação de perfis e MCPs](evolucao/avaliacao-mcps-e-perfis.md),
  [Design Engineering proporcional (§16.6.9)](evolucao/design-engineering.md) e
  [benchmark determinístico + empacotamento](evolucao/relatorio-fase6-benchmark-e-empacotamento.md)
  — tudo indexado em [`evolucao/README.md`](evolucao/README.md).
- **Escada de componentes**: comece simples, ache o gargalo, ponha o menor componente que o resolve.
- **Definição de pronto com evidência**, idempotência, memória com TTL, observabilidade, release e
  rollback.
- **Dados pessoais por classe e fronteira de confiança**: entrada de fora é hostil até prova em
  contrário.
- **Contexto sem desperdício**: todo projeto gera sempre `AGENTS.md` (cache curto) e `CLAUDE.md`
  (`@AGENTS.md`, compatível com Claude Code, Antigravity e outras ferramentas); o detalhe se lê só
  quando a tarefa pede (§18).
- **Nove especialidades e oito agentes de desenvolvimento**: arquitetura, full stack, dados, IA
  aplicada, DevOps/SRE, cibersegurança, governança, qualidade e testes.

> De um projeto para outro muda o domínio, não o método.

### As oito regras de ouro

1. **Nenhum projeto começa pelo código**: começa pelo estudo de abordagem (§3).
2. **O núcleo roteia, o domínio decide, a IA só veta** em decisão com efeito financeiro, fiscal,
   legal ou cadastral.
3. **Regra sem teste é boato.**
4. **Nada é obrigatório por padrão**: comece simples, ache o gargalo, ponha o menor componente que
   o resolve e repita (§10).
5. **Operação que escreve é idempotente, com teto e freio.**
6. **Log completo, sem desistência silenciosa.**
7. **Segredo nunca cruza a fronteira; dado pessoal só ofuscado ou com finalidade e contrato
   escritos** (§11).
8. **Não invente número.** "Não medi" é resposta; número inventado é defeito.

---

## Instalar

Requer o [Claude Code](https://docs.anthropic.com/en/docs/claude-code) e Python 3 (para o kit de
início). Vai para `~/.claude/`: a skill, o kit e os quatro comandos. Os agentes são opcionais.

**Linux, macOS, Codespaces:**

```bash
git clone --depth 1 https://github.com/sergiojuniorreis/metodo-engenharia-software.git /tmp/mes
S=~/.claude/skills/metodo-engenharia-software
mkdir -p "$S/scripts" ~/.claude/commands
cp -r /tmp/mes/SKILL.md /tmp/mes/PERFIL.modelo.md /tmp/mes/references /tmp/mes/agents       /tmp/mes/templates /tmp/mes/exemplos "$S/"
cp /tmp/mes/scripts/iniciar_projeto.py /tmp/mes/scripts/medir_contexto.py /tmp/mes/scripts/detectar_linguagem.py /tmp/mes/scripts/orquestrar_fatias.py "$S/scripts/"
cp /tmp/mes/commands/*.md ~/.claude/commands/
[ -f "$S/PERFIL.md" ] || cp "$S/PERFIL.modelo.md" "$S/PERFIL.md"   # só na 1ª vez: atualizar não apaga o perfil
rm -rf /tmp/mes
```

**Windows (PowerShell):**

```powershell
$tmp = Join-Path $env:TEMP 'mes'
git clone --depth 1 https://github.com/sergiojuniorreis/metodo-engenharia-software.git $tmp
$skill = Join-Path $HOME '.claude\skills\metodo-engenharia-software'
$cmds = Join-Path $HOME '.claude\commands'
New-Item -ItemType Directory -Force "$skill\scripts", $cmds | Out-Null
Copy-Item -Recurse -Force "$tmp\SKILL.md", "$tmp\PERFIL.modelo.md", "$tmp\references", "$tmp\agents", "$tmp\templates", "$tmp\exemplos" $skill
Copy-Item -Force "$tmp\scripts\iniciar_projeto.py", "$tmp\scripts\medir_contexto.py", "$tmp\scripts\detectar_linguagem.py", "$tmp\scripts\orquestrar_fatias.py" "$skill\scripts"
Copy-Item -Force "$tmp\commands\*.md" $cmds
if (-not (Test-Path "$skill\PERFIL.md")) { Copy-Item "$skill\PERFIL.modelo.md" "$skill\PERFIL.md" }  # só na 1ª vez
Remove-Item -Recurse -Force $tmp
```

**Perfil:** a primeira instalação cria o `PERFIL.md` a partir do `PERFIL.modelo.md`, já com o nome
que a skill procura. Preencha-o (idioma, shell, moeda, lei de dados, cofre, pasta temporária):
campo vazio, o Claude pergunta antes de supor. Atualizar o método **não** sobrescreve o
`PERFIL.md`; ele fica só na sua máquina (está no `.gitignore`).

**Conferir:** numa sessão nova do Claude Code, a skill `metodo-engenharia-software` aparece na lista
de skills e `/iniciar`, `/estudo`, `/mudanca` e `/entrega` aparecem ao digitar `/`. E
`python -I ~/.claude/skills/metodo-engenharia-software/scripts/medir_contexto.py` (no Windows,
`py -3 -I "$HOME\.claude\skills\metodo-engenharia-software\scripts\medir_contexto.py"`) imprime uma
linha `contexto (caracteres): inicio … · trivial … · padrao …`.

**Canais de instalação:** os blocos acima instalam da branch `main` (que já inclui
`detectar_linguagem.py` e `orquestrar_fatias.py`). Para fixar uma versão marcada em
[Releases](https://github.com/sergiojuniorreis/metodo-engenharia-software/releases), passe
`--branch <tag>` no `git clone` (nota: a tag `v1.7.0` anterior inclui apenas `iniciar_projeto.py`
e `medir_contexto.py`). Confira o suporte comprovado por cliente em
[`evolucao/matriz-compatibilidade.md`](evolucao/matriz-compatibilidade.md).

**Agentes (opcionais):** copie os `.md` de `agents/` (menos o README) para `.claude/agents/` do
projeto que vai usá-los. Cada agente instalado põe a descrição no contexto de toda sessão; sozinho,
você precisa de no máximo dois (veja [`agents/README.md`](agents/README.md)).

## Usar no Antigravity e em qualquer LLM (open ou proprietária)

O método é **Markdown puro + scripts em Python 3 (biblioteca padrão)**: funciona sem adaptação de
código em qualquer modelo — aberto/local ou proprietário.

### 1. Google Antigravity (`agy` CLI / IDE)

O Antigravity descobre skills nativamente com carregamento progressivo (*progressive disclosure*)
em `~/.gemini/config/skills/` (global) ou `.agents/skills/` (no projeto), lê automaticamente o
`AGENTS.md` da raiz de cada repositório e carrega comandos `/` como skills individuais.

Este repositório já inclui a estrutura nativa pronta em `.agents/` (coexistindo 100% com
`CLAUDE.md`, `commands/` e `agents/` do Claude Code):

- **Skills e comandos `/`:** `.agents/skills/metodo-engenharia-software/SKILL.md` e os comandos
  manuais (`disable-model-invocation: true`) em `.agents/skills/{iniciar,estudo,mudanca,entrega}/SKILL.md`.
- **Subagentes nativos:** `.agents/agents/*.md` (os 8 especialistas com `subagent: true`,
  `mainAgent: false` e ferramentas nativas `read_file`, `edit_file`, `write_file`, `run_command`,
  `manage_task`, `search_web`).
- **Servidor MCP STDIO (opcional, somente leitura por padrão):** `.agents/mcp_config.json`
  registrando `extensions/mes-mcp/mes_mcp/__main__.py` via `python -I`.

**Instalação global no Antigravity — Linux / macOS:**

```bash
git clone --depth 1 https://github.com/sergiojuniorreis/metodo-engenharia-software.git /tmp/mes
AGY_SKILLS=~/.gemini/config/skills
AGY_SKILL="$AGY_SKILLS/metodo-engenharia-software"
mkdir -p "$AGY_SKILL/scripts" "$AGY_SKILL/extensions" ~/.gemini/config/agents
cp -r /tmp/mes/SKILL.md /tmp/mes/PERFIL.modelo.md /tmp/mes/references /tmp/mes/agents /tmp/mes/templates /tmp/mes/exemplos "$AGY_SKILL/"
cp -r /tmp/mes/extensions/mes-mcp "$AGY_SKILL/extensions/mes-mcp"
cp /tmp/mes/scripts/iniciar_projeto.py /tmp/mes/scripts/medir_contexto.py /tmp/mes/scripts/detectar_linguagem.py /tmp/mes/scripts/orquestrar_fatias.py "$AGY_SKILL/scripts/"
cp -r /tmp/mes/.agents/skills/iniciar /tmp/mes/.agents/skills/estudo /tmp/mes/.agents/skills/mudanca /tmp/mes/.agents/skills/entrega "$AGY_SKILLS/"
cp /tmp/mes/.agents/agents/*.md ~/.gemini/config/agents/   # opcional: subagentes nativos
[ -f "$AGY_SKILL/PERFIL.md" ] || cp "$AGY_SKILL/PERFIL.modelo.md" "$AGY_SKILL/PERFIL.md"
rm -rf /tmp/mes
```

**Instalação global no Antigravity — Windows (PowerShell):**

```powershell
$tmp = Join-Path $env:TEMP 'mes'
git clone --depth 1 https://github.com/sergiojuniorreis/metodo-engenharia-software.git $tmp
$agySkills = Join-Path $HOME '.gemini\config\skills'
$agySkill = Join-Path $agySkills 'metodo-engenharia-software'
$agyAgents = Join-Path $HOME '.gemini\config\agents'
New-Item -ItemType Directory -Force "$agySkill\scripts", "$agySkill\extensions", $agyAgents | Out-Null
Copy-Item -Recurse -Force "$tmp\SKILL.md", "$tmp\PERFIL.modelo.md", "$tmp\references", "$tmp\agents", "$tmp\templates", "$tmp\exemplos" $agySkill
Copy-Item -Recurse -Force "$tmp\extensions\mes-mcp" "$agySkill\extensions\mes-mcp"
Copy-Item -Force "$tmp\scripts\iniciar_projeto.py", "$tmp\scripts\medir_contexto.py", "$tmp\scripts\detectar_linguagem.py", "$tmp\scripts\orquestrar_fatias.py" "$agySkill\scripts"
Copy-Item -Recurse -Force "$tmp\.agents\skills\iniciar", "$tmp\.agents\skills\estudo", "$tmp\.agents\skills\mudanca", "$tmp\.agents\skills\entrega" $agySkills
Copy-Item -Force "$tmp\.agents\agents\*.md" $agyAgents   # opcional: subagentes nativos
if (-not (Test-Path "$agySkill\PERFIL.md")) { Copy-Item "$agySkill\PERFIL.modelo.md" "$agySkill\PERFIL.md" }
Remove-Item -Recurse -Force $tmp
```

**Servidor MCP opcional (`mes`, STDIO somente leitura) na configuração global do Antigravity:**
mescle a entrada abaixo no seu `mcp_config.json` sem sobrescrever outros servidores MCP já
registrados (ajuste o caminho absoluto para o seu `$HOME`, mantenha `python -I` e **nunca**
adicione `--permitir-execucao` na configuração padrão):

```json
{
  "mcpServers": {
    "mes": {
      "command": "python",
      "args": [
        "-I",
        "~/.gemini/config/skills/metodo-engenharia-software/extensions/mes-mcp/mes_mcp/__main__.py",
        "--metodo-dir",
        "~/.gemini/config/skills/metodo-engenharia-software",
        "--workspace",
        ".",
        "--serve"
      ]
    }
  }
}
```

**Por projeto (versionado com a equipe):** copie `.agents/skills/`, `.agents/agents/` (opcional) e
`.agents/mcp_config.json` (opcional, ajustando o caminho de `extensions/mes-mcp/mes_mcp/__main__.py`
para o checkout local do método) para a pasta `.agents/` do projeto. O kit (`iniciar_projeto.py`)
já cria `AGENTS.md` e `CLAUDE.md` (`@AGENTS.md`) na raiz para funcionar igual no Antigravity e no
Claude Code.

**Migração rápida de quem já usa Claude Code:** execute `agy plugin import claude` (ou use a skill
`migrate-agent-settings` no Antigravity) para importar skills e servidores MCP existentes.

**Conferir na ADE do Antigravity:**
1. Abra o repositório no Antigravity e acesse `...` → **Customizations** → **Skills & Rules**.
2. Confirme `metodo-engenharia-software`, `iniciar`, `estudo`, `mudanca` e `entrega` sem erros de parsing.
3. Digite `/` no chat e confirme o autocomplete dos quatro comandos.
4. Opcionalmente, confira o servidor `mes` em `...` → **MCP Servers** (somente leitura por padrão).

### 2. Outras IDEs e agentes de código

| Ferramenta | Como conectar o método (sem duplicar regras, §18) |
|---|---|
| **OpenAI Codex CLI / Codex** | Lê `AGENTS.md` na raiz automaticamente; mantenha a pasta da skill local e aponte para `SKILL.md` no `AGENTS.md` |
| **Gemini CLI** | Aponte `GEMINI.md` para `@AGENTS.md` e carregue `SKILL.md` + a referência pedida pela tabela *"Como carregar"* |
| **Cursor / Windsurf** | Crie uma regra curta em `.cursor/rules/` ou `.windsurfrules` mandando ler `AGENTS.md` e `SKILL.md` antes de editar |
| **GitHub Copilot** | Em `.github/copilot-instructions.md`, instrua seguir `AGENTS.md` e carregar `SKILL.md` + a seção aplicável de `references/` |
| **Cline / Roo Code / OpenCode / Aider** | Passe `AGENTS.md` e `SKILL.md` como arquivos de contexto/regras do workspace (`--read` no Aider) |

### 3. Qualquer LLM open-source/local ou proprietária (Chat, API, Ollama, LM Studio, vLLM, OpenRouter)

Serve para **GPT, Claude, Gemini, DeepSeek, Qwen, Llama, Mistral, GLM** ou qualquer outro modelo
(local ou nuvem), respeitando a janela de contexto mesmo em modelos menores:

1. **System prompt (≤ 7.000 chars):** coloque o conteúdo de `SKILL.md` como *System Prompt* (ou
   *Custom Instructions*).
2. **Cache do projeto (≤ 3.000 chars):** adicione o `AGENTS.md` do projeto quando existir (nunca cole
   as regras do método dentro do `AGENTS.md`).
3. **Carregamento sob demanda (§18):** anexe **apenas** o arquivo de `references/` indicado na
   tabela *"Como carregar"* do `SKILL.md` para a tarefa atual (ex.: `references/14-portao.md` em
   mudança padrão/alto risco; `references/03-estudo-de-abordagem.md` em projeto novo). **Nunca**
   cole a pasta `references/` inteira no prompt.
4. **Scripts locais (independem da LLM):** rode com Python 3 em qualquer terminal:
   - `python -I scripts/iniciar_projeto.py <pasta> --nome "<Projeto>"` (detecta a linguagem e cria CI, lint, pré-commit e `AGENTS.md`)
   - `python -I scripts/detectar_linguagem.py . --json` (identifica a linguagem e as ferramentas corretas; `--rodar` executa os checks)
   - `python -I scripts/orquestrar_fatias.py --help` (executa fatias disjuntas em background e compila o resumo enxuto para os testes sequentes)

**Exemplo — Ollama (modelo local open-source, gerando `Modelfile` reproduzível com o `SKILL.md` real):**

```bash
python -I -c 'from pathlib import Path; s = Path("SKILL.md").read_text(encoding="utf-8"); Path("Modelfile").write_text("FROM qwen2.5-coder:14b\nSYSTEM \"\"\"\n" + s + "\n\"\"\"\n", encoding="utf-8")'
ollama create dev-metodo -f Modelfile
ollama run dev-metodo
```

> Em chats web, Ollama e APIs puras, o método atua como *System Prompt* + scripts CLI locais (não
> há disparo automático de hooks, comandos `/` nem subagentes nativos do cliente — veja a
> [matriz de compatibilidade](evolucao/matriz-compatibilidade.md)).

**Exemplo — Qualquer API OpenAI-compatible (OpenAI, OpenRouter, LM Studio, vLLM, DeepSeek, Groq):**

```python
from pathlib import Path

system_prompt = (
    Path("SKILL.md").read_text(encoding="utf-8")
    + "\n\n---\n\n"
    + Path("references/14-portao.md").read_text(encoding="utf-8")  # só a referência da situação (§18)
)
# Envie `system_prompt` na role "system" da sua API (OpenAI, OpenRouter, LM Studio, vLLM, Anthropic, Gemini)
```

**No chat web (ChatGPT, Claude.ai, Gemini, DeepSeek, etc.):** anexe `SKILL.md` + o `AGENTS.md` do
seu projeto + apenas a referência da tarefa atual e peça: *"Siga o `SKILL.md`: declare nível,
âncora e pauta por gatilho antes de propor qualquer edição."*

## Usar: quatro comandos

| Comando | O que faz | Quando |
|---|---|---|
| `/iniciar <pasta> <nome> [linguagem]` | Detecta a linguagem automaticamente (`auto` ou explícita entre 9 linguagens), cria `AGENTS.md` e `CLAUDE.md` (Claude Code e Antigravity), CI com testes, segredo e portão `autorizacao-dev` (`aprovacao-merge`), ações nas versões mais recentes (+ Dependabot), lint + pré-commit e workflow de PR (`.github/workflows/lint.yml`) com as ferramentas corretas da linguagem (§17.9), ADR e estudo de abordagem | Repositório novo |
| `/estudo <descrição>` | Estudo de abordagem do §3 no porte certo; para nas decisões do dono; não escreve código | Antes da primeira linha de um projeto ou de uma mudança de rumo |
| `/mudanca <o que mudar>` | Classifica o nível (trivial, padrão, alto risco), escreve a âncora, responde a pauta por gatilho, teste vermelho → verde, relatório do nível | Toda alteração de código |
| `/entrega` | Confere diff, suíte e varreduras e monta o relatório antes do commit | Antes de cada commit |

**Um projeto do zero:**

```text
/iniciar ./agenda "Agenda de clínicas"
/estudo plataforma de agendamento para clínicas com lembrete e cobrança por Pix
/mudanca primeira fatia: clínica cria horário e paciente agenda
/entrega
```

Exemplos: o estudo de um projeto grande em
[`exemplos/exemplo-projeto-grande.md`](exemplos/exemplo-projeto-grande.md) e uma mudança do pedido
ao relatório em [`exemplos/exemplo-completo.md`](exemplos/exemplo-completo.md).

---

## Como funciona

O `SKILL.md` é o **núcleo**, com teto de 7.000 caracteres: regras de ouro, o portão resumido (a
mudança trivial se faz só com ele) e a tabela que diz qual arquivo carregar em cada situação. As
regras que valem sempre e a conduta com o dono (§2, §13), o portão completo e o resto entram **só
quando a tarefa pede**. `python -I scripts/medir_contexto.py` mede quanto cada cenário carrega.

```mermaid
flowchart LR
    N["SKILL.md<br/>núcleo + roteamento"] --> P["§14 Portão<br/>3 níveis + pauta"]
    N --> E["§3 Estudo · §4–§12 regras<br/>§18 Contexto"]
    N --> M["§16 Módulos<br/>por tipo de projeto"]
    N --> S["§17 Especialidades<br/>por disciplina"]
    S --> A["agents/<br/>8 agentes"]
    T["templates/ · exemplos/"] -.-> N
```

### Módulos por tipo de projeto (§16)

| § | Arquivo | Quando |
|---|---|---|
| §16.1 | [`erp.md`](references/16-modulos/erp.md) | ERP e sistema transacional: documento fiscal, reprocessamento, cadastro mestre |
| §16.2 | [`orquestracao-mcp.md`](references/16-modulos/orquestracao-mcp.md) | Central de agentes, MCP, um manifesto por agente |
| §16.3 | [`apps-microsoft-google.md`](references/16-modulos/apps-microsoft-google.md) | Agente em e-mail, calendário, documentos |
| §16.4 | [`extensoes-navegador.md`](references/16-modulos/extensoes-navegador.md) | Extensão ou agente que opera o navegador |
| §16.5 | [`aplicativos.md`](references/16-modulos/aplicativos.md) | Mobile, desktop, API pública |
| §16.6 | [`front-end.md`](references/16-modulos/front-end.md) | Interface web: renderização, bundle, acessibilidade |
| §16.7 | [`infraestrutura.md`](references/16-modulos/infraestrutura.md) | Nuvem, rede, IaC, containers, acesso, custo |
| §16.8 | [`biblioteca-cli.md`](references/16-modulos/biblioteca-cli.md) | Biblioteca, SDK ou CLI publicados |

### Especialidades (§17)

| § | Arquivo | Quando |
|---|---|---|
| §17.1 | [`arquitetura.md`](references/17-especialidades/arquitetura.md) | Desenho, contratos, dados, microsserviços, várias linguagens |
| §17.2 | [`full-stack.md`](references/17-especialidades/full-stack.md) | Backend, API, banco |
| §17.3 | [`dados.md`](references/17-especialidades/dados.md) | Métrica, previsão, pipeline de dados |
| §17.4 | [`ia-aplicada.md`](references/17-especialidades/ia-aplicada.md) | LLM, escada de IA, chamada de modelo, agentes, avaliação |
| §17.4.1 | [`rag.md`](references/17-especialidades/rag.md) | RAG fixo e agêntico, busca semântica, banco vetorial |
| §17.4.2 | [`ajuste-fino.md`](references/17-especialidades/ajuste-fino.md) | Ajuste fino, LoRA, destilação |
| §17.5 | [`devops-sre.md`](references/17-especialidades/devops-sre.md) | CI/CD, deploy, SLO, incidente |
| §17.6 | [`ciberseguranca.md`](references/17-especialidades/ciberseguranca.md) | Ameaça, varredura, dependências |
| §17.7 | [`governanca.md`](references/17-especialidades/governanca.md) | ADR, dívida, LGPD, IA, evidência |
| §17.8 | [`qualidade-testes.md`](references/17-especialidades/qualidade-testes.md) | Que teste prova o quê, mutação, revisão |
| §17.9 | [`ferramentas-por-linguagem.md`](references/17-especialidades/ferramentas-por-linguagem.md) | Qual comando roda cada prova, por linguagem |

### Agentes (`agents/` e `.agents/agents/`)

Oito especialistas para o Claude Code (`agents/`) e seus equivalentes nativos para o Google
Antigravity (`.agents/agents/`), cada um com frente e formato de saída próprios. O padrão é zero
agente: mudança trivial não aciona nenhum. Fluxo e devoluções em
[`agents/README.md`](agents/README.md).

<details>
<summary>Estrutura de arquivos</summary>

```
metodo-engenharia-software/
├── SKILL.md                     núcleo e roteamento
├── PERFIL.modelo.md             contexto opcional da equipe
├── AGENTS.md · CLAUDE.md        regras do repositório (Antigravity e Claude Code)
├── .agents/                     estrutura nativa do Google Antigravity (skills/, agents/, mcp_config.json)
├── references/                  §2–§18, carregados sob demanda
│   ├── 02-13-regras-e-conduta.md  regras que valem sempre e conduta com o dono
│   ├── 14-portao.md             portão em 3 níveis + resumo da pauta
│   ├── 14-6-pauta-seguranca.md  detalhe da pauta, por item
│   ├── 16-modulos/              por tipo de projeto
│   ├── 17-especialidades/       por disciplina
│   ├── 18-contexto-cache.md     cache de conhecimento do projeto
│   └── fontes.md                fontes externas
├── agents/                      8 agentes do Claude Code + fluxo
├── commands/                    /iniciar, /estudo, /mudanca, /entrega (Claude Code)
├── templates/                   AGENTS.md, DESIGN.md, estudo, ADR, relatório, questionário, manifesto
├── evolucao/                    ADRs, matriz de compatibilidade, perfis MCP, Design Engineering e benchmarks
├── extensions/mes-mcp/          extensão opcional MES-MCP STDIO (Python 3 stdlib, read-only por padrão)
├── exemplos/                    o fluxo inteiro num caso fictício
├── evals/                       cenários que provam o efeito da skill
├── scripts/                     validar.py · iniciar_projeto.py · detectar_linguagem.py · orquestrar_fatias.py · medir_contexto.py
├── tests/                       testes do validador, kit, detector, orquestrador e Antigravity
└── CHANGELOG.md · CONTRIBUTING.md · SECURITY.md · LICENSE · LICENSE-CODE
```

</details>

---

## Prova

- **Validação estrutural**, a cada push: toda referência § e item da pauta existe, todo caminho
  citado existe, todo arquivo de `references/` está roteado, os agentes têm cabeçalho e modelo, e
  nenhum segredo entrou — na árvore e no histórico.

  ```bash
  python -I scripts/validar.py
  python -I -m unittest discover -s tests -v   # o validador, kit, detector e orquestrador
  python -I scripts/detectar_linguagem.py . --json
  ```

  Requer só Python 3 (biblioteca padrão). No GitHub, a branch `main` é protegida exigindo Pull
  Request, `validar` 100% verde após todo push e aprovação expressa do DEV no portão
  `autorizacao-dev` (`aprovacao-merge`) antes do merge.

- **Evals**: 8 defeitos reais escritos por um agente que não leu o método, julgados por testes
  ocultos (48 execuções, com e sem a skill), e cenários de processo. Resultado honesto: na correção
  pontual de defeitos o modelo já acerta sozinho (24/24 sem a skill, 23/24 com); o ganho medido
  está no processo — em projeto novo, sem a skill o agente construiu às cegas, com ela fez o
  estudo de abordagem. Detalhe, custo e limitações em [`evals/README.md`](evals/README.md).

---

## Uso sem IA

| Momento | Leia | Produza |
|---|---|---|
| Início de projeto | §3 e §17.1 | Estudo de abordagem de meia página e os ADRs ([modelo](templates/adr.md)) |
| Antes de cada alteração | §14 | Nível, âncora e pauta respondida |
| Revisão de PR | §14.5 e §17.8 | Relatório da entrega ([modelo](templates/relatorio-entrega.md)) |
| "Posso entregar?" | §4 | Tabela de pronto com a evidência de cada linha |
| Release e incidente | §12 e §17.5 | Rollback registrado, incidente fechado com teste novo |

Comece pelo §14 (portão) e pelo §4 (pronto): são os que mais pegam defeito com menos esforço.

---

## Contribuir e relatar

- Contribuições: [`CONTRIBUTING.md`](CONTRIBUTING.md) — elas seguem o próprio método.
- Falha de segurança: [`SECURITY.md`](SECURITY.md) — relato privado, nunca issue pública.
- Conduta: [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
- Mudanças por versão: [`CHANGELOG.md`](CHANGELOG.md).

## Autor e licença

Criado por **Sergio Volney dos Reis Junior** — [github.com/sergiojuniorreis](https://github.com/sergiojuniorreis).

- **Texto do método** (`SKILL.md`, `references/`, `agents/`, `templates/`, `exemplos/`, documentação):
  [CC BY 4.0](LICENSE) — use, adapte e redistribua, inclusive comercialmente, citando o autor e
  indicando se alterou.
- **Código** (`scripts/`, `tests/`, `evals/`, `.github/`): [MIT](LICENSE-CODE).

Sugestão de atribuição: *Método de Engenharia de Software*, de Sergio Volney dos Reis Junior
(github.com/sergiojuniorreis/metodo-engenharia-software), CC BY 4.0.
