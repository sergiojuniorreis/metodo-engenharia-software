"""Envelope padronizado v1, redação de segredos e confinamento de caminhos no workspace (§14.6)."""
import os
import re
import uuid
from pathlib import Path

from mes_mcp import SCHEMA_VERSION

STATUS_VALIDOS = frozenset({"pass", "fail", "blocked", "partial", "not_run"})

PADROES_SEGREDO = re.compile("|".join([
    r"sk-[A-Za-z0-9_-]{20,}",
    r"ghp_[A-Za-z0-9]{20,}",
    r"github_pat_[A-Za-z0-9_]{20,}",
    r"AKIA[A-Z0-9]{16}",
    r"AIza[A-Za-z0-9_-]{30,}",
    r"xox[bp]-[A-Za-z0-9-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}",
]))


def redigir_segredos(texto):
    if not isinstance(texto, str):
        return texto
    return PADROES_SEGREDO.sub("[SEGREDO_REDIGIDO]", texto)


def redigir_objeto(obj):
    if isinstance(obj, str):
        return redigir_segredos(obj)
    if isinstance(obj, list):
        return [redigir_objeto(x) for x in obj]
    if isinstance(obj, dict):
        return {k: redigir_objeto(v) for k, v in obj.items()}
    return obj


def criar_envelope(status, summary, data=None, evidence_ids=None, warnings=None,
                   next_actions=None, run_id=None):
    if status not in STATUS_VALIDOS:
        raise ValueError(f"status inválido: {status}")
    return redigir_objeto({
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id or uuid.uuid4().hex[:12],
        "status": status,
        "summary": summary,
        "evidence_ids": list(evidence_ids or []),
        "warnings": list(warnings or []),
        "next_actions": list(next_actions or []),
        "data": data if data is not None else {},
    })


def dentro_de(alvo, raiz):
    alvo_res = Path(alvo).resolve(strict=False)
    raiz_res = Path(raiz).resolve(strict=False)
    try:
        return alvo_res.is_relative_to(raiz_res)
    except AttributeError:
        a = os.path.normcase(str(alvo_res))
        r = os.path.normcase(str(raiz_res))
        return a == r or a.startswith(r + os.sep)


def resolver_escopo_relativo(workspace_raiz, escopo="."):
    """Resolve um escopo relativo garantindo contenção estrita ao workspace autorizado."""
    raiz = Path(workspace_raiz).resolve()
    if escopo is None or str(escopo).strip() in ("", "."):
        return raiz
    bruto = str(escopo).strip()
    if bruto.startswith(("\\\\", "//")):
        raise ValueError(f"escopo UNC não permitido fora do workspace: '{bruto}'")
    p = Path(bruto)
    if p.is_absolute():
        raise ValueError(f"escopo absoluto não permitido; use caminho relativo ao workspace: '{bruto}'")
    candidato = raiz / p
    # Verifica também symlinks intermediários e destino final.
    if candidato.is_symlink():
        destino = candidato.resolve(strict=False)
        if not dentro_de(destino, raiz):
            raise ValueError(f"symlink escapa do workspace autorizado: '{bruto}'")
    resolvido = candidato.resolve(strict=False)
    if not dentro_de(resolvido, raiz):
        raise ValueError(f"escopo escapa do workspace autorizado: '{bruto}'")
    if not resolvido.exists():
        raise ValueError(f"escopo não encontrado dentro do workspace: '{bruto}'")
    return resolvido
