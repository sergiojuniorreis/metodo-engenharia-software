# MES-MCP — Extensão MCP Local (STDIO, Python 3 stdlib)

Extensão **opcional**, **local-first** e **independente de fornecedor** do Método de Engenharia de
Software ([ADR-003](../../evolucao/adr/0003-arquitetura-mes-mcp.md)). Roda sobre **STDIO
(JSON-RPC 2.0)** com **0 dependências externas**, chamando o mesmo núcleo determinístico da CLI e
da CI (`scripts/detectar_linguagem.py`, `scripts/medir_contexto.py`, `SKILL.md` e `references/`).

> O MES Classic continua funcionando integralmente sem MCP. Nenhum segredo fica em arquivo de
> configuração e o orquestrador (`scripts/orquestrar_fatias.py`) permanece fora da exposição MCP.

## Ferramentas expostas

| Ferramenta | Efeito | Quando aparece |
|---|---|---|
| `mes_status` | Leitura | Sempre (versão, `tools_hash`, capacidades, limitações) |
| `mes_detect_stack` | Leitura | Sempre (componentes, linguagens, cache local com chave honesta) |
| `mes_get_rules` | Leitura | Sempre (*progressive disclosure* pela tabela do `SKILL.md`) |
| `mes_select_tools` | Leitura | Sempre (verifica binários locais sem instalar nada) |
| `mes_context_budget` | Leitura | Sempre (caracteres dos cenários + schemas MCP) |
| `mes_delivery_gate` | Leitura | Sempre (valida integridade SHA-256 e obsolescência de evidência) |
| `mes_run_checks` | Execução controlada | **Somente** com flag explícita `--permitir-execucao` (opt-in) |

## Passo a passo (§14.3) — MES-MCP 0.1.0

- **Para que serve aqui:** expor o núcleo determinístico do MES via MCP STDIO local (sem porta TCP, sem rede no boot) ou via CLI equivalente.
- **Por que não a alternativa:** o MES Classic via CLI + Skill continua como fallback completo; a extensão MCP é opt-in para clientes com suporte STDIO e evita dependências externas (ADR-003, Opção A).
- **Onde roda / Quem opera / Custo e licença:** máquina local do dev (Windows/Linux/macOS), Python 3.12+ stdlib, custo US$ 0, código MIT (`LICENSE-CODE`).

### Pré-requisitos
- Python 3.12+ (`python --version`) e checkout local de `metodo-engenharia-software`.

### Executar sem instalar nada (CLI e STDIO direto com `python -I`)

```bash
# Listar ferramentas e conferir o hash das definições (§14.6 item 13)
python -I extensions/mes-mcp/mes_mcp/__main__.py --workspace . --list-tools

# Fallback CLI sem servidor MCP
python -I extensions/mes-mcp/mes_mcp/__main__.py --workspace . --call mes_status
python -I extensions/mes-mcp/mes_mcp/__main__.py --workspace . --call mes_detect_stack --args '{"escopo":"."}'

# Iniciar servidor STDIO (somente leitura por padrão)
python -I extensions/mes-mcp/mes_mcp/__main__.py --workspace /caminho/do/projeto --serve
```

### Registro por cliente (por workspace — sem sobrescrever configs globais)

- **Claude Code** (conferir a sintaxe da versão instalada; no Windows coloque caminhos com espaços entre aspas):
  ```bash
  claude mcp add --transport stdio --scope local mes -- python -I "/caminho/para/metodo-engenharia-software/extensions/mes-mcp/mes_mcp/__main__.py" --workspace "." --serve
  ```
- **Google Antigravity** (exemplo de entrada STDIO em configuração MCP local do workspace; não sobrescreva outros servidores):
  ```json
  {
    "mcpServers": {
      "mes": {
        "command": "python",
        "args": [
          "-I",
          "/caminho/para/metodo-engenharia-software/extensions/mes-mcp/mes_mcp/__main__.py",
          "--workspace",
          ".",
          "--serve"
        ]
      }
    }
  }
  ```
- **VS Code / outros clientes sem MCP ativo:** use o modo `--call` via terminal ou os scripts da raiz (`scripts/detectar_linguagem.py`, `scripts/validar.py`, `scripts/medir_contexto.py`).

### Instalar localmente como pacote Python (opcional, sem rede e sem dependências)

```bash
pip install --no-deps --no-build-isolation --no-index ./extensions/mes-mcp
mes-mcp --metodo-dir /caminho/para/metodo-engenharia-software --workspace . --call mes_status
# Para desfazer:
pip uninstall -y mes-mcp
```

### Conferir e testar

```bash
python -I -m unittest discover -s extensions/mes-mcp/tests -v
```

### Quando falhar
- `ambiente: workspace inválido` → confira se `--workspace` aponta para um diretório existente.
- `Execução bloqueada (modo read-only)` → esperado sem `--permitir-execucao` (política deny-by-default).
- `evidência obsoleta` em `mes_delivery_gate` → arquivos mudaram após os checks; rode os checks novamente.

### Desfazer (rollback)
- Remova a entrada `mes` da configuração MCP do workspace (`claude mcp remove mes --scope local` no Claude Code). Nenhuma alteração global é feita pela extensão.
