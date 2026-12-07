"""Cache local com chave honesta, TTL explícito e limite de disco (§8, §14.4)."""
import hashlib
import json
import os
import time
from pathlib import Path

TTL_PADRAO_S = 300.0
MAX_DISCO_PADRAO_BYTES = 10 * 1024 * 1024  # 10 MiB


def chave_honesta(**componentes):
    bruto = json.dumps(componentes, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(bruto.encode("utf-8")).hexdigest()[:32]


class CacheLocal:
    def __init__(self, pasta, ttl_s=TTL_PADRAO_S, max_bytes=MAX_DISCO_PADRAO_BYTES):
        self.pasta = Path(pasta).resolve()
        self.ttl_s = float(ttl_s)
        self.max_bytes = int(max_bytes)

    def _caminho(self, chave):
        return self.pasta / f"{chave}.json"

    def obter(self, chave):
        arq = self._caminho(chave)
        if not arq.is_file():
            return None
        try:
            reg = json.loads(arq.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        expira_em = float(reg.get("expira_em", 0))
        if time.time() > expira_em:
            try:
                arq.unlink()
            except OSError:
                pass
            return None
        return reg.get("valor")

    def gravar(self, chave, valor):
        self.pasta.mkdir(parents=True, exist_ok=True)
        payload = {
            "chave": chave,
            "criado_em": time.time(),
            "expira_em": time.time() + self.ttl_s,
            "valor": valor,
        }
        arq = self._caminho(chave)
        tmp = arq.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, arq)
        self._aplicar_teto_disco()

    def _aplicar_teto_disco(self):
        if not self.pasta.exists():
            return
        itens = []
        total = 0
        for p in self.pasta.glob("*.json"):
            try:
                st = p.stat()
            except OSError:
                continue
            total += st.st_size
            itens.append((st.st_mtime, st.st_size, p))
        if total <= self.max_bytes:
            return
        itens.sort(key=lambda x: x[0])  # mais antigos saem primeiro
        for _, tam, p in itens:
            if total <= self.max_bytes:
                break
            try:
                p.unlink()
                total -= tam
            except OSError:
                pass
