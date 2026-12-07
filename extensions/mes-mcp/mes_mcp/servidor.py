"""Servidor MCP local sobre STDIO (JSON-RPC 2.0) em Python 3 stdlib (§16.2, ADR-003 Opção A)."""
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from mes_mcp import PROTOCOLO_MCP_SUPORTADO, __version__
from mes_mcp.envelope import criar_envelope

SCHEMAS_READ_ONLY = [
    {
        "name": "mes_status",
        "description": "Retorna versão, modo (read-only ou checks opt-in), capacidades, limitações e workspace autorizado do MES.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "mes_detect_stack",
        "description": "Detecta linguagens, componentes/subprojetos e ferramentas oficiais em um escopo relativo dentro do workspace autorizado.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
        "inputSchema": {
            "type": "object",
            "properties": {
                "escopo": {"type": "string", "description": "Caminho relativo dentro do workspace (padrão '.')."},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "mes_get_rules",
        "description": "Retorna regras e referências canônicas do MES sob demanda (progressive disclosure) com limite de caracteres e paginação.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
        "inputSchema": {
            "type": "object",
            "properties": {
                "topico": {"type": "string", "description": "Tópico, seção ou módulo (ex.: '14', '3', 'mcp', 'front-end', 'devops')."},
                "nivel": {"type": "string", "enum": ["", "trivial", "padrao", "alto risco"], "description": "Nível §14.0 opcional."},
                "max_chars": {"type": "integer", "minimum": 200, "maximum": 8000},
                "offset": {"type": "integer", "minimum": 0},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "mes_select_tools",
        "description": "Mapeia os comandos oficiais por componente do escopo e verifica disponibilidade local sem instalar pacotes.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
        "inputSchema": {
            "type": "object",
            "properties": {
                "escopo": {"type": "string", "description": "Caminho relativo dentro do workspace (padrão '.')."},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "mes_context_budget",
        "description": "Mede o orçamento de contexto em caracteres (inicio, trivial, padrao e schemas MCP), explicitando que caracteres não equivalem a tokens exatos.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "mes_delivery_gate",
        "description": "Avalia o gate técnico a partir de um run_id de evidência local, checando integridade SHA-256 e obsolescência do escopo.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
        "inputSchema": {
            "type": "object",
            "properties": {
                "run_id": {"type": "string", "description": "Identificador da execução registrada."},
            },
            "required": ["run_id"],
            "additionalProperties": False,
        },
    },
]

SCHEMA_RUN_CHECKS = {
    "name": "mes_run_checks",
    "description": "Executa checks catalogados da linguagem no escopo relativo (somente quando --permitir-execucao foi habilitado pelo operador) e gera evidência verificável.",
    "annotations": {"readOnlyHint": False, "destructiveHint": False},
    "inputSchema": {
        "type": "object",
        "properties": {
            "escopo": {"type": "string", "description": "Caminho relativo dentro do workspace (padrão '.')."},
            "timeout_s": {"type": "number", "minimum": 1, "maximum": 600},
        },
        "additionalProperties": False,
    },
}


def validar_argumentos(schema, args):
    if args is None:
        args = {}
    if not isinstance(args, dict):
        raise ValueError("argumentos devem ser um objeto JSON")
    props = schema.get("properties", {})
    if schema.get("additionalProperties") is False:
        extras = sorted(set(args.keys()) - set(props.keys()))
        if extras:
            raise ValueError(f"parâmetro(s) não permitido(s): {', '.join(extras)}")
    for req in schema.get("required", []):
        if req not in args or args[req] is None or args[req] == "":
            raise ValueError(f"parâmetro obrigatório ausente: '{req}'")
    for k, v in args.items():
        spec = props[k]
        tipo = spec.get("type")
        if tipo == "string" and not isinstance(v, str):
            raise ValueError(f"parâmetro '{k}' deve ser string")
        if tipo == "integer" and (not isinstance(v, int) or isinstance(v, bool)):
            raise ValueError(f"parâmetro '{k}' deve ser inteiro")
        if tipo == "number" and (not isinstance(v, (int, float)) or isinstance(v, bool)):
            raise ValueError(f"parâmetro '{k}' deve ser numérico")
        if "enum" in spec and v not in spec["enum"]:
            raise ValueError(f"parâmetro '{k}' fora dos valores permitidos: {spec['enum']}")
        if "minimum" in spec and v < spec["minimum"]:
            raise ValueError(f"parâmetro '{k}' abaixo do mínimo ({spec['minimum']})")
        if "maximum" in spec and v > spec["maximum"]:
            raise ValueError(f"parâmetro '{k}' acima do máximo ({spec['maximum']})")
    return args


def limpar_telemetria(caminho):
    """Remove arquivo JSONL de telemetria local de forma idempotente."""
    p = Path(caminho).resolve()
    if p.suffix.lower() != ".jsonl":
        raise ValueError("limpeza de telemetria aceita apenas arquivos .jsonl")
    if p.exists() and p.is_file():
        p.unlink()
        return True
    return False


class ServidorMESMCP:
    def __init__(self, nucleo, telemetria_path=None, telemetria_max_linhas=1000):
        self.nucleo = nucleo
        self.telemetria_path = Path(telemetria_path).resolve() if telemetria_path else None
        self.telemetria_max_linhas = max(1, int(telemetria_max_linhas))
        self.inicializado = False

    def listar_ferramentas(self):
        tools = list(SCHEMAS_READ_ONLY)
        if self.nucleo.permitir_execucao:
            tools.append(SCHEMA_RUN_CHECKS)
        return tools

    def tools_hash(self):
        bruto = json.dumps(self.listar_ferramentas(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(bruto.encode("utf-8")).hexdigest()

    def _registrar_telemetria(self, tool, status, duracao_ms, response_chars, cache_hit=False):
        if self.telemetria_path is None:
            return
        self.telemetria_path.parent.mkdir(parents=True, exist_ok=True)
        evento = {
            "ts_utc": datetime.now(timezone.utc).isoformat(),
            "tool": tool,
            "status": status,
            "duracao_ms": round(duracao_ms, 2),
            "cache_hit": bool(cache_hit),
            "response_chars": int(response_chars),
        }
        linhas = []
        if self.telemetria_path.is_file():
            linhas = [l for l in self.telemetria_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        linhas.append(json.dumps(evento, ensure_ascii=False))
        if len(linhas) > self.telemetria_max_linhas:
            linhas = linhas[-self.telemetria_max_linhas:]
        tmp = self.telemetria_path.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text("\n".join(linhas) + "\n", encoding="utf-8", newline="\n")
        os.replace(tmp, self.telemetria_path)

    def chamar_ferramenta(self, nome, argumentos=None):
        inicio = time.perf_counter()
        mapa_schemas = {t["name"]: t["inputSchema"] for t in self.listar_ferramentas()}
        if nome not in mapa_schemas:
            env = criar_envelope(
                status="blocked",
                summary=f"Ferramenta desconhecida ou não habilitada: '{nome}'",
                warnings=["política deny-by-default: apenas ferramentas declaradas são aceitas"],
            )
            dur = (time.perf_counter() - inicio) * 1000
            self._registrar_telemetria(nome, env["status"], dur, len(json.dumps(env, ensure_ascii=False)))
            return env, True

        try:
            args = validar_argumentos(mapa_schemas[nome], argumentos)
        except ValueError as exc:
            env = criar_envelope(status="blocked", summary=f"Argumentos inválidos: {exc}", warnings=[str(exc)])
            dur = (time.perf_counter() - inicio) * 1000
            self._registrar_telemetria(nome, env["status"], dur, len(json.dumps(env, ensure_ascii=False)))
            return env, True

        if nome == "mes_status":
            env = self.nucleo.mes_status()
            env["data"]["tools_hash"] = self.tools_hash()
        elif nome == "mes_detect_stack":
            env = self.nucleo.mes_detect_stack(**args)
        elif nome == "mes_get_rules":
            env = self.nucleo.mes_get_rules(**args)
        elif nome == "mes_select_tools":
            env = self.nucleo.mes_select_tools(**args)
        elif nome == "mes_context_budget":
            env = self.nucleo.mes_context_budget(schemas_mcp=self.listar_ferramentas())
        elif nome == "mes_run_checks":
            env = self.nucleo.mes_run_checks(**args)
        elif nome == "mes_delivery_gate":
            env = self.nucleo.mes_delivery_gate(**args)
        else:
            env = criar_envelope("blocked", f"Ferramenta não suportada: {nome}")

        dur = (time.perf_counter() - inicio) * 1000
        payload_txt = json.dumps(env, ensure_ascii=False)
        self._registrar_telemetria(
            nome, env["status"], dur, len(payload_txt),
            cache_hit=bool(env.get("data", {}).get("cache_hit", False)),
        )
        eh_erro = env["status"] in ("blocked", "fail")
        return env, eh_erro

    def processar_mensagem(self, msg):
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
            return {
                "jsonrpc": "2.0",
                "id": msg.get("id") if isinstance(msg, dict) else None,
                "error": {"code": -32600, "message": "Invalid Request: esperado JSON-RPC 2.0"},
            }

        req_id = msg.get("id")
        metodo = msg.get("method", "")
        params = msg.get("params") or {}

        # Notificações (sem id) não geram resposta.
        if req_id is None:
            if metodo == "notifications/initialized":
                self.inicializado = True
            return None

        if metodo == "initialize":
            self.inicializado = True
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": PROTOCOLO_MCP_SUPORTADO,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {
                        "name": "mes-mcp",
                        "version": __version__,
                        "toolsHash": self.tools_hash(),
                    },
                },
            }

        if metodo == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if metodo == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"tools": self.listar_ferramentas()},
            }

        if metodo == "tools/call":
            if not isinstance(params, dict) or not isinstance(params.get("name"), str):
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": "Invalid params: 'name' é obrigatório"},
                }
            env, eh_erro = self.chamar_ferramenta(params["name"], params.get("arguments"))
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(env, ensure_ascii=False)}],
                    "structuredContent": env,
                    "isError": eh_erro,
                },
            }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {metodo}"},
        }

    def servir_stdio(self, entrada=None, saida=None):
        inp = entrada if entrada is not None else sys.stdin
        out = saida if saida is not None else sys.stdout
        for linha in inp:
            texto = linha.strip()
            if not texto:
                continue
            try:
                msg = json.loads(texto)
            except json.JSONDecodeError as exc:
                resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {exc}"},
                }
            else:
                resp = self.processar_mensagem(msg)
            if resp is not None:
                out.write(json.dumps(resp, ensure_ascii=False) + "\n")
                out.flush()
