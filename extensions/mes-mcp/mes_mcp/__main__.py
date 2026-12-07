"""Entrada CLI e STDIO da extensão opcional MES-MCP (compatível com python -I)."""
import argparse
import json
import sys
from pathlib import Path

# Compatibilidade com invocação direta `python -I extensions/mes-mcp/mes_mcp/__main__.py`
_PACOTE_RAIZ = str(Path(__file__).resolve().parent.parent)
if _PACOTE_RAIZ not in sys.path:
    sys.path.insert(0, _PACOTE_RAIZ)

from mes_mcp.nucleo import NucleoMES  # noqa: E402
from mes_mcp.servidor import ServidorMESMCP, limpar_telemetria  # noqa: E402


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser(
        prog="mes-mcp",
        description="Servidor MCP local STDIO e CLI determinística do Método de Engenharia de Software.",
    )
    ap.add_argument("--workspace", default=".", help="Raiz confiável do workspace autorizada pelo operador")
    ap.add_argument("--metodo-dir", default="", help="Raiz da instalação do método (ou env MES_ROOT)")
    ap.add_argument("--state-dir", default="", help="Pasta local opcional para cache e evidências")
    ap.add_argument("--permitir-execucao", action="store_true", help="Habilita mes_run_checks (opt-in explícito)")
    ap.add_argument("--telemetria", default="", help="Arquivo JSONL opcional para métricas locais (sem código/segredos)")
    ap.add_argument("--telemetria-max-linhas", type=int, default=1000, help="Teto de retenção de eventos na telemetria")
    ap.add_argument("--limpar-telemetria", default="", help="Remove arquivo .jsonl de telemetria local (idempotente)")
    ap.add_argument("--serve", action="store_true", help="Inicia servidor MCP sobre STDIO (JSON-RPC 2.0)")
    ap.add_argument("--list-tools", action="store_true", help="Lista schemas das ferramentas habilitadas em JSON")
    ap.add_argument("--call", default="", help="Invoca uma ferramenta diretamente pela CLI (fallback sem MCP)")
    ap.add_argument("--args", default="{}", help="Argumentos JSON para --call")
    a = ap.parse_args(argv)

    if a.limpar_telemetria:
        try:
            removido = limpar_telemetria(a.limpar_telemetria)
        except ValueError as exc:
            print(f"ambiente: {exc}", file=sys.stderr)
            return 2
        print(f"telemetria limpa · removido={'sim' if removido else 'nao'} · arquivo={a.limpar_telemetria}")
        return 0

    try:
        nucleo = NucleoMES(
            workspace=a.workspace,
            raiz_metodo=a.metodo_dir or None,
            state_dir=a.state_dir or None,
            permitir_execucao=a.permitir_execucao,
        )
    except ValueError as exc:
        print(f"ambiente: {exc}", file=sys.stderr)
        return 2

    servidor = ServidorMESMCP(
        nucleo,
        telemetria_path=a.telemetria or None,
        telemetria_max_linhas=a.telemetria_max_linhas,
    )

    if a.list_tools:
        print(json.dumps({"tools_hash": servidor.tools_hash(), "tools": servidor.listar_ferramentas()},
                         ensure_ascii=False, indent=2))
        return 0

    if a.call:
        try:
            argumentos = json.loads(a.args)
        except json.JSONDecodeError as exc:
            print(f"argumentos JSON inválidos: {exc}", file=sys.stderr)
            return 2
        env, eh_erro = servidor.chamar_ferramenta(a.call, argumentos)
        print(json.dumps(env, ensure_ascii=False, indent=2))
        return 1 if eh_erro else 0

    if a.serve:
        servidor.servir_stdio()
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
