"""Armazenamento e validação de evidências com hash de snapshot e detecção de obsolescência (§4, §14.6)."""
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from mes_mcp.envelope import redigir_objeto

IGNORAR_HASH = frozenset({
    ".git", "node_modules", "__pycache__", ".venv", "venv",
    "dist", "build", "target", ".dart_tool", ".mes-cache",
})
RUN_ID_VALIDO = re.compile(r"^[A-Za-z0-9_-]{4,64}$")


def hash_escopo(raiz_escopo, ignorar_pasta=None):
    """Calcula hash SHA-256 determinístico da árvore relevante do escopo (caminhos + conteúdo)."""
    raiz = Path(raiz_escopo).resolve()
    ignorar_res = Path(ignorar_pasta).resolve() if ignorar_pasta is not None else None
    h = hashlib.sha256()
    if not raiz.exists():
        return h.hexdigest()
    for dirpath, dirnames, filenames in os.walk(raiz, topdown=True, followlinks=False):
        atual = Path(dirpath).resolve()
        filtrados = []
        for d in sorted(dirnames):
            if d in IGNORAR_HASH:
                continue
            cand = (atual / d).resolve(strict=False)
            if ignorar_res is not None and (cand == ignorar_res or str(cand).startswith(str(ignorar_res) + os.sep)):
                continue
            filtrados.append(d)
        dirnames[:] = filtrados
        for fn in sorted(filenames):
            p = atual / fn
            if p.is_symlink():
                continue
            rel = p.relative_to(raiz).as_posix()
            h.update(rel.encode("utf-8"))
            h.update(b"\x00")
            try:
                st = p.stat()
                if st.st_size <= 2 * 1024 * 1024:
                    h.update(p.read_bytes())
                else:
                    h.update(f"size:{st.st_size}:mtime:{st.st_mtime_ns}".encode("utf-8"))
            except OSError:
                h.update(b"<unreadable>")
            h.update(b"\n")
    return h.hexdigest()


def hash_estrutura_escopo(raiz_escopo, ignorar_pasta=None):
    """Hash leve (caminhos + mtime_ns + tamanho) para invalidar cache de detecção sem ler todos os bytes."""
    raiz = Path(raiz_escopo).resolve()
    ignorar_res = Path(ignorar_pasta).resolve() if ignorar_pasta is not None else None
    h = hashlib.sha256()
    if not raiz.exists():
        return h.hexdigest()
    for dirpath, dirnames, filenames in os.walk(raiz, topdown=True, followlinks=False):
        atual = Path(dirpath).resolve()
        filtrados = []
        for d in sorted(dirnames):
            if d in IGNORAR_HASH:
                continue
            cand = (atual / d).resolve(strict=False)
            if ignorar_res is not None and (cand == ignorar_res or str(cand).startswith(str(ignorar_res) + os.sep)):
                continue
            filtrados.append(d)
        dirnames[:] = filtrados
        for fn in sorted(filenames):
            p = atual / fn
            if p.is_symlink():
                continue
            rel = p.relative_to(raiz).as_posix()
            try:
                st = p.lstat()
                meta = f"{rel}:{st.st_mtime_ns}:{st.st_size}\n"
            except OSError:
                meta = f"{rel}:unreadable\n"
            h.update(meta.encode("utf-8"))
    return h.hexdigest()


def _hash_registro(registro):
    copia = {k: v for k, v in registro.items() if k != "integridade_sha256"}
    bruto = json.dumps(copia, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(bruto.encode("utf-8")).hexdigest()


class RepositorioEvidencias:
    def __init__(self, pasta):
        self.pasta = Path(pasta).resolve()

    def _caminho(self, run_id):
        if not isinstance(run_id, str) or not RUN_ID_VALIDO.match(run_id):
            raise ValueError(f"run_id inválido: '{run_id}'")
        return self.pasta / f"{run_id}.json"

    def gravar(self, run_id, escopo_path, status, resultados, configuracao=None):
        self.pasta.mkdir(parents=True, exist_ok=True)
        arq = self._caminho(run_id)
        escopo_res = str(Path(escopo_path).resolve())
        registro = redigir_objeto({
            "run_id": run_id,
            "criado_em_utc": datetime.now(timezone.utc).isoformat(),
            "escopo": escopo_res,
            "escopo_sha256": hash_escopo(escopo_res, ignorar_pasta=self.pasta),
            "status": status,
            "configuracao": configuracao or {},
            "resultados": resultados,
        })
        registro["integridade_sha256"] = _hash_registro(registro)
        tmp = arq.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(registro, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, arq)
        return registro

    def carregar_e_validar(self, run_id):
        arq = self._caminho(run_id)
        if not arq.is_file():
            return None, ["evidência não encontrada"]
        try:
            reg = json.loads(arq.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None, ["arquivo de evidência corrompido"]

        problemas = []
        esperado = _hash_registro(reg)
        if reg.get("integridade_sha256") != esperado:
            problemas.append("adulteração detectada: integridade_sha256 divergente")

        escopo = reg.get("escopo")
        if escopo and Path(escopo).exists():
            atual = hash_escopo(escopo, ignorar_pasta=self.pasta)
            if atual != reg.get("escopo_sha256"):
                problemas.append("evidência obsoleta: arquivos do escopo mudaram após a execução")
        else:
            problemas.append("escopo original não encontrado para validação")

        return reg, problemas
