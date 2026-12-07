"""Benchmark determinístico auditável (Grupos A–E) — contexto (caracteres) e latência real (ms).

Execução sem custo de LLM e sem rede:
  python -I evolucao/benchmark_contexto.py [--repeticoes 10] [--saida evolucao/resultados-benchmark.json]

Nota metodológica (regra de ouro 8 / Fase 6):
  - Mede caracteres (não tokens exatos) e tempo de parede local (ms), reportando N, mediana,
    p95, min, max e desvio-padrão.
  - Compara Grupo B (estático), Grupo C (CLI sem MCP) e Grupo D (MES-MCP STDIO em cold-spawn
    e em sessão persistente quente, simulando um cliente MCP real).
  - Grupos A (agente sem MES) e E (com MCPs externos + LLM) exigem execução paga de LLM e
    orçamento aprovado pelo operador; são marcados explicitamente como 'nao_executado'.
"""
import argparse
import json
import math
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ENTRY_MCP = RAIZ / "extensions" / "mes-mcp" / "mes_mcp" / "__main__.py"
DETECTAR = RAIZ / "scripts" / "detectar_linguagem.py"


def _p95(valores):
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    idx = max(0, math.ceil(0.95 * len(ordenados)) - 1)
    return ordenados[idx]


def _estatisticas(tempos):
    return {
        "n": len(tempos),
        "mediana_ms": round(statistics.median(tempos), 2),
        "p95_ms": round(_p95(tempos), 2),
        "min_ms": min(tempos),
        "max_ms": max(tempos),
        "desvio_ms": round(statistics.stdev(tempos), 2) if len(tempos) > 1 else 0.0,
        "amostras_ms": tempos,
    }


def _medir_ms(fn, n):
    tempos = []
    ultimo = None
    for _ in range(n):
        t0 = time.perf_counter()
        ultimo = fn()
        tempos.append(round((time.perf_counter() - t0) * 1000, 2))
    return _estatisticas(tempos), ultimo


def _commit_atual():
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ,
                           capture_output=True, text=True, timeout=5, check=False)
        return r.stdout.strip() if r.returncode == 0 else "desconhecido"
    except OSError:
        return "desconhecido"


def executar_benchmark(repeticoes=10):
    todas_refs = list((RAIZ / "references").rglob("*.md"))
    chars_refs_inteiras = sum(len(p.read_text(encoding="utf-8")) for p in todas_refs)
    chars_skill = len((RAIZ / "SKILL.md").read_text(encoding="utf-8"))
    chars_portao = len((RAIZ / "references" / "14-portao.md").read_text(encoding="utf-8"))
    chars_agents = len((RAIZ / "AGENTS.md").read_text(encoding="utf-8"))

    with tempfile.TemporaryDirectory() as td:
        state = Path(td) / "state"

        # Grupo C — CLI nativa (detectar_linguagem.py --json)
        def run_cli_detect():
            r = subprocess.run(
                [sys.executable, "-I", str(DETECTAR), str(RAIZ), "--json"],
                capture_output=True, text=True, encoding="utf-8", check=True,
            )
            return r.stdout

        stats_cli, out_cli = _medir_ms(run_cli_detect, repeticoes)

        # Grupo D (cold-spawn) — novo processo STDIO por chamada
        def run_mcp_cold():
            msgs = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                 "params": {"name": "mes_detect_stack", "arguments": {"escopo": "."}}},
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                 "params": {"name": "mes_get_rules", "arguments": {"topico": "14", "max_chars": 2500}}},
            ]
            payload = "\n".join(json.dumps(m) for m in msgs) + "\n"
            r = subprocess.run(
                [sys.executable, "-I", str(ENTRY_MCP), "--workspace", str(RAIZ),
                 "--state-dir", str(state), "--serve"],
                input=payload, capture_output=True, text=True, encoding="utf-8", check=True,
            )
            return [json.loads(l) for l in r.stdout.splitlines() if l.strip()]

        t0 = time.perf_counter()
        resps_frio = run_mcp_cold()
        frio_ms = round((time.perf_counter() - t0) * 1000, 2)
        stats_mcp_cold, resps_quente = _medir_ms(run_mcp_cold, repeticoes)

        # Grupo D (sessão STDIO persistente — 1 startup, N chamadas reais sobre o mesmo pipe)
        proc = subprocess.Popen(
            [sys.executable, "-I", str(ENTRY_MCP), "--workspace", str(RAIZ),
             "--state-dir", str(state), "--serve"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8",
        )
        try:
            def enviar(msg):
                proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
                proc.stdin.flush()
                if msg.get("id") is None:
                    return None
                return json.loads(proc.stdout.readline())

            t_boot = time.perf_counter()
            init_resp = enviar({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
            enviar({"jsonrpc": "2.0", "method": "notifications/initialized"})
            startup_ms = round((time.perf_counter() - t_boot) * 1000, 2)

            tempos_rules = []
            tempos_stack_quente = []
            for i in range(repeticoes):
                t_r = time.perf_counter()
                resp_r = enviar({"jsonrpc": "2.0", "id": 100 + i, "method": "tools/call",
                                 "params": {"name": "mes_get_rules", "arguments": {"topico": "14", "max_chars": 2500}}})
                tempos_rules.append(round((time.perf_counter() - t_r) * 1000, 2))
                assert resp_r["result"]["structuredContent"]["status"] == "pass"

                t_s = time.perf_counter()
                resp_s = enviar({"jsonrpc": "2.0", "id": 200 + i, "method": "tools/call",
                                 "params": {"name": "mes_detect_stack", "arguments": {"escopo": "."}}})
                tempos_stack_quente.append(round((time.perf_counter() - t_s) * 1000, 2))
                assert resp_s["result"]["structuredContent"]["data"]["cache_hit"] is True
        finally:
            try:
                proc.stdin.close()
            except OSError:
                pass
            proc.wait(timeout=10)

        chars_schemas_mcp = len(json.dumps(resps_frio[1]["result"]["tools"], ensure_ascii=False))
        chars_resp_rules = len(json.dumps(resps_frio[3]["result"]["structuredContent"], ensure_ascii=False))
        economia_pct = round((1 - (chars_resp_rules / chars_refs_inteiras)) * 100, 1)

    return {
        "schema_version": "1",
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
        "ambiente": {
            "commit": _commit_atual(),
            "python": platform.python_version(),
            "plataforma": platform.platform(),
            "rede_usada": False,
            "custo_llm_usd": 0.0,
        },
        "unidade_contexto": "caracteres (não tokens exatos)",
        "repeticoes": repeticoes,
        "orcamento_regressao_tarefa_simples": {
            "criterio": "CLI (Grupo C) permanece padrão em chamadas pontuais; MCP STDIO opt-in para sessões persistentes",
            "cli_mediana_ms": stats_cli["mediana_ms"],
            "mcp_sessao_persistente_get_rules_mediana_ms": _estatisticas(tempos_rules)["mediana_ms"],
            "mcp_startup_inicial_ms": startup_ms,
        },
        "grupos": {
            "A_sem_mes": {
                "status": "nao_executado",
                "motivo": "requer execução paga de LLM com orçamento aprovado pelo operador",
            },
            "B_mes_baseline": {
                "status": "medido_estatico",
                "skill_chars": chars_skill,
                "agents_md_chars": chars_agents,
                "portao_chars": chars_portao,
                "references_inteiras_chars": chars_refs_inteiras,
                "total_arquivos_references": len(todas_refs),
            },
            "C_mes_revisado_cli_sem_mcp": {
                "status": "executado",
                "detectar_linguagem_json": stats_cli,
                "saida_chars": len(out_cli),
                "schemas_mcp_chars": 0,
            },
            "D_mes_mcp_stdio_local": {
                "status": "executado",
                "tools_hash": init_resp["result"]["serverInfo"]["toolsHash"],
                "startup_handshake_ms": startup_ms,
                "cold_spawn_cache_frio_ms": frio_ms,
                "cold_spawn_cache_quente": stats_mcp_cold,
                "sessao_persistente_get_rules": _estatisticas(tempos_rules),
                "sessao_persistente_detect_stack_quente": _estatisticas(tempos_stack_quente),
                "cache_hit_frio": resps_frio[2]["result"]["structuredContent"]["data"]["cache_hit"],
                "cache_hit_quente": resps_quente[2]["result"]["structuredContent"]["data"]["cache_hit"],
                "schemas_tools_list_chars": chars_schemas_mcp,
                "mes_get_rules_resposta_chars": chars_resp_rules,
                "reducao_chars_vs_references_inteiras_pct": economia_pct,
            },
            "E_mes_mcp_mais_externos": {
                "status": "nao_executado",
                "motivo": "nenhum MCP externo obrigatório instalado; requer avaliação com orçamento aprovado",
            },
        },
    }


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repeticoes", type=int, default=10, help="número de repetições por medição")
    ap.add_argument("--saida", default="", help="caminho opcional para salvar o JSON do benchmark")
    a = ap.parse_args(argv)
    rel = executar_benchmark(repeticoes=max(1, a.repeticoes))
    txt = json.dumps(rel, ensure_ascii=False, indent=2) + "\n"
    if a.saida:
        p = Path(a.saida)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt, encoding="utf-8", newline="\n")
        print(f"benchmark ok · n={a.repeticoes} · arquivo={p}")
    else:
        print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
