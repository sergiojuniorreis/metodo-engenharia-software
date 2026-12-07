"""Orquestrador em background para múltiplos agentes por especialista com economia de contexto (§14.4).

Executa fatias disjuntas fora da sessão principal (em processos isolados), grava logs em streaming
com teto na pasta temporária da tarefa, mantém estado.json (atômico) e manifesto.json, verifica
o diff real do workspace contra as fatias declaradas, compila tudo em resultado-compilado.json e
devolve apenas uma linha de resumo pronta para os testes sequentes.

Uso:
  python -I scripts/orquestrar_fatias.py --planejar --especialista engenheiro-full-stack --porte grande --fatias a.py,b.py,c.py --saida plano.json
  python -I scripts/orquestrar_fatias.py --plano plano.json --tmp <pasta-tarefa> [--workspace <raiz>] [--max-paralelo 2] [--timeout 300] [--limpar-sucesso]
  python -I scripts/orquestrar_fatias.py --limpar <pasta-tarefa>

Códigos de saída (§14.4):
  0 = todas as fatias concluídas e compiladas sem violação de escopo (pronto_para_testes = true)
  1 = falha de worker, timeout, erro de spawn ou escrita fora da fatia (pronto_para_testes = false; logs preservados)
  2 = plano inválido, sobreposição/fuga de workspace, comando proibido ou erro de ambiente
"""
import argparse
import concurrent.futures
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from collections import Counter, deque
from pathlib import Path

PORTE_TETO = {"pequeno": 1, "medio": 2, "grande": 4}
ID_VALIDO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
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
EXECUTAVEIS_PERMITIDOS_PADRAO = frozenset({
    "python", "python3", "py", "pytest", "ruff",
    "node", "npm", "npx", "eslint", "prettier",
    "go", "golangci-lint", "gofmt",
    "cargo", "rustc", "dotnet",
    "mvn", "mvnw", "gradle", "gradlew",
    "php", "phpunit", "php-cs-fixer", "phpstan",
    "bundle", "rubocop", "rspec",
    "dart", "flutter", "git",
})
SHELLS_BLOQUEADOS = frozenset({
    "sh", "bash", "zsh", "dash", "fish", "ksh",
    "cmd", "powershell", "pwsh", "wscript", "cscript", "mshta",
})
ENV_ALLOWLIST = frozenset({
    "PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "COMSPEC", "WINDIR",
    "TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "HOMEDRIVE", "HOMEPATH",
    "LANG", "LC_ALL", "TERM", "PYTHONUTF8", "PYTHONIOENCODING",
})
IGNORAR_SNAPSHOT = frozenset({
    ".git", "node_modules", "__pycache__", ".venv", "venv",
    "dist", "build", "target", ".dart_tool",
})
TIMEOUT_PADRAO_S = 300.0
MAX_LOG_BYTES_PADRAO = 2 * 1024 * 1024  # 2 MiB por worker


def redigir_segredos(texto):
    return PADROES_SEGREDO.sub("[SEGREDO_REDIGIDO]", texto)


def _ambiente_minimo():
    env = {k: v for k, v in os.environ.items() if k.upper() in ENV_ALLOWLIST}
    env.setdefault("PYTHONUTF8", "1")
    return env


def _dentro_de(alvo, raiz):
    alvo_res = Path(alvo).resolve(strict=False)
    raiz_res = Path(raiz).resolve(strict=False)
    try:
        return alvo_res.is_relative_to(raiz_res)
    except AttributeError:
        a = os.path.normcase(str(alvo_res))
        r = os.path.normcase(str(raiz_res))
        return a == r or a.startswith(r + os.sep)


def _normalizar_nome_binario(cmd0):
    nome = Path(cmd0).name.lower()
    for ext in (".exe", ".cmd", ".bat", ".com", ".ps1"):
        if nome.endswith(ext):
            nome = nome[:-len(ext)]
            break
    return nome


def _validar_comando(cmd, raiz_workspace, comandos_permitidos=None):
    if not isinstance(cmd, list) or not cmd or not all(isinstance(c, str) and c for c in cmd):
        raise ValueError("precisa de 'comando' como lista argv não vazia (shell=False)")
    cmd0 = cmd[0]
    nome = _normalizar_nome_binario(cmd0)
    if nome in SHELLS_BLOQUEADOS:
        raise ValueError(f"comando não permitido (shell bloqueado): '{cmd0}'")
    permitidos = comandos_permitidos if comandos_permitidos is not None else EXECUTAVEIS_PERMITIDOS_PADRAO
    exe_atual = _normalizar_nome_binario(sys.executable)
    permitidos_norm = {_normalizar_nome_binario(p) for p in permitidos}
    if comandos_permitidos is None:
        permitidos_norm.add(exe_atual)
    if nome not in permitidos_norm:
        raise ValueError(f"comando não permitido pela allowlist: '{cmd0}'")
    # Caminho relativo com separador precisa permanecer dentro do workspace.
    if ("/" in cmd0 or "\\" in cmd0) and not Path(cmd0).is_absolute():
        alvo = (raiz_workspace / cmd0).resolve(strict=False)
        if not _dentro_de(alvo, raiz_workspace):
            raise ValueError(f"executável relativo escapa do workspace: '{cmd0}'")


def _normalizar_arquivo_fatia(caminho, raiz_workspace):
    if not isinstance(caminho, str) or not caminho.strip():
        raise ValueError("caminho de arquivo inválido na fatia")
    bruto = caminho.strip()
    if bruto.startswith(("\\\\", "//")):
        raise ValueError(f"caminho UNC fora do workspace: '{bruto}'")
    p = Path(bruto)
    if p.is_absolute():
        raise ValueError(f"caminho absoluto não permitido fora do workspace: '{bruto}'")
    alvo = (raiz_workspace / p).resolve(strict=False)
    if not _dentro_de(alvo, raiz_workspace):
        raise ValueError(f"arquivo escapa do workspace autorizado: '{bruto}'")
    rel = alvo.relative_to(raiz_workspace.resolve(strict=False)).as_posix()
    if not rel or rel == ".":
        raise ValueError(f"arquivo aponta para a raiz do workspace: '{bruto}'")
    chave = os.path.normcase(rel)
    return rel, chave


def escrever_atomico(caminho, dados, lock=None):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conteudo = json.dumps(dados, ensure_ascii=False, indent=2) + "\n"
    if lock is not None:
        with lock:
            tmp = caminho.with_suffix(f"{caminho.suffix}.{os.getpid()}.tmp")
            tmp.write_text(conteudo, encoding="utf-8", newline="\n")
            os.replace(tmp, caminho)
    else:
        tmp = caminho.with_suffix(f"{caminho.suffix}.{os.getpid()}.tmp")
        tmp.write_text(conteudo, encoding="utf-8", newline="\n")
        os.replace(tmp, caminho)


def dimensionar_workers(especialista, porte, fatias, teto=None):
    unicas = []
    vistas = set()
    raiz_virtual = Path(".").resolve()
    for f in fatias:
        item = f.strip()
        if not item:
            continue
        rel, chave = _normalizar_arquivo_fatia(item, raiz_virtual)
        if chave in vistas:
            raise ValueError(f"fatia duplicada no pedido: {item}")
        vistas.add(chave)
        unicas.append(rel)
    if not unicas:
        raise ValueError("informe ao menos uma fatia expressa para distribuir")
    limite = teto if teto is not None else PORTE_TETO[porte]
    if limite < 1:
        raise ValueError("teto de agentes por especialista deve ser >= 1")
    qtd = min(len(unicas), limite)
    grupos = [[] for _ in range(qtd)]
    for idx, arq in enumerate(unicas):
        grupos[idx % qtd].append(arq)
    workers = []
    for i, arqs in enumerate(grupos, 1):
        workers.append({
            "id": f"{especialista}-{i}",
            "especialista": especialista,
            "arquivos": arqs,
            "comando": [],
        })
    return workers


def validar_plano(dados, workspace=None, comandos_permitidos=None):
    if not isinstance(dados, dict):
        raise ValueError("plano inválido: raiz deve ser objeto JSON")
    workers = dados.get("workers")
    if not isinstance(workers, list) or not workers:
        raise ValueError("plano inválido: 'workers' deve ser uma lista não vazia")

    if workspace is not None:
        raiz_ws = Path(workspace).resolve()
    else:
        raiz_ws = Path(dados.get("cwd", ".")).resolve()

    cwd_plano = Path(dados.get("cwd", str(raiz_ws))).resolve()
    if not _dentro_de(cwd_plano, raiz_ws):
        raise ValueError(f"cwd do plano fora do workspace autorizado: '{cwd_plano}'")

    donos = {}
    ids = set()
    for w in workers:
        if not isinstance(w, dict):
            raise ValueError("worker inválido no plano")
        wid = str(w.get("id", "")).strip()
        if not wid or not ID_VALIDO.match(wid) or wid in ids:
            raise ValueError(f"worker com id inválido ou duplicado: '{wid}'")
        ids.add(wid)
        if not w.get("especialista"):
            raise ValueError(f"worker '{wid}' sem especialista")
        if "cwd" in w and w["cwd"]:
            cwd_w = Path(w["cwd"]).resolve()
            if not _dentro_de(cwd_w, raiz_ws):
                raise ValueError(f"worker '{wid}' com cwd fora do workspace autorizado: '{cwd_w}'")
        arqs = w.get("arquivos")
        if not isinstance(arqs, list) or not arqs:
            raise ValueError(f"worker '{wid}' sem lista expressa de arquivos")
        for a in arqs:
            rel, chave = _normalizar_arquivo_fatia(a, raiz_ws)
            if chave in donos:
                raise ValueError(f"sobreposição de fatia detectada em '{rel}': {donos[chave]} e {wid}")
            donos[chave] = wid
        try:
            _validar_comando(w.get("comando"), raiz_ws, comandos_permitidos=comandos_permitidos)
        except ValueError as exc:
            raise ValueError(f"worker '{wid}': {exc}") from exc

    # Validação de dependências como DAG (sem ciclos e sem referências inexistentes).
    grafo_deps = {}
    for w in workers:
        wid = str(w["id"]).strip()
        deps = w.get("depende_de", [])
        if not isinstance(deps, list) or not all(isinstance(d, str) and d.strip() for d in deps):
            raise ValueError(f"worker '{wid}': 'depende_de' deve ser lista de IDs válidos")
        deps_limpos = [d.strip() for d in deps]
        for dep in deps_limpos:
            if dep == wid:
                raise ValueError(f"ciclo de dependências: worker '{wid}' depende de si mesmo")
            if dep not in ids:
                raise ValueError(f"worker '{wid}': dependência inexistente '{dep}'")
        grafo_deps[wid] = set(deps_limpos)

    grau_entrada = {wid: len(deps) for wid, deps in grafo_deps.items()}
    dependentes = {wid: [] for wid in ids}
    for wid, deps in grafo_deps.items():
        for dep in deps:
            dependentes[dep].append(wid)
    fila = deque(sorted(wid for wid, g in grau_entrada.items() if g == 0))
    visitados = 0
    while fila:
        atual = fila.popleft()
        visitados += 1
        for dep_w in dependentes[atual]:
            grau_entrada[dep_w] -= 1
            if grau_entrada[dep_w] == 0:
                fila.append(dep_w)
    if visitados != len(ids):
        restantes = sorted(wid for wid, g in grau_entrada.items() if g > 0)
        raise ValueError(f"ciclo de dependências detectado envolvendo: {', '.join(restantes)}")


def _encerrar_arvore(proc):
    if proc.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True, timeout=5, check=False,
            )
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except Exception:
        pass
    try:
        proc.kill()
    except Exception:
        pass


def _snapshot_workspace(raiz_workspace, ignorar_pasta=None):
    raiz = Path(raiz_workspace).resolve()
    ignorar_res = Path(ignorar_pasta).resolve() if ignorar_pasta is not None else None
    snap = {}
    if not raiz.exists():
        return snap
    for dirpath, dirnames, filenames in os.walk(raiz, topdown=True, followlinks=False):
        atual = Path(dirpath).resolve()
        filtrados = []
        for d in dirnames:
            if d in IGNORAR_SNAPSHOT:
                continue
            cand = (atual / d).resolve(strict=False)
            if ignorar_res is not None and (cand == ignorar_res or _dentro_de(cand, ignorar_res)):
                continue
            filtrados.append(d)
        dirnames[:] = filtrados
        for fn in filenames:
            p = atual / fn
            try:
                st = p.lstat()
            except OSError:
                continue
            rel = p.relative_to(raiz).as_posix()
            snap[rel] = (st.st_mtime_ns, st.st_size)
    return snap


def _executar_worker(worker, pasta_logs, cwd_padrao, timeout_s=TIMEOUT_PADRAO_S,
                     max_log_bytes=MAX_LOG_BYTES_PADRAO):
    wid = worker["id"]
    pasta_logs_res = Path(pasta_logs).resolve()
    log_path = (pasta_logs_res / f"{wid}.log").resolve(strict=False)
    if not _dentro_de(log_path, pasta_logs_res):
        return {
            "id": wid,
            "especialista": worker["especialista"],
            "arquivos": worker["arquivos"],
            "codigo_saida": 2,
            "status": "erro_seguranca",
            "duracao_s": 0.0,
            "log": "",
            "log_rel": "",
            "trecho": "caminho de log inválido",
        }

    cwd = Path(worker.get("cwd", cwd_padrao)).resolve()
    timeout_worker = float(worker.get("timeout", timeout_s))
    if timeout_worker <= 0 or timeout_worker > timeout_s:
        timeout_worker = float(timeout_s)

    inicio = time.monotonic()
    ultimas = deque(maxlen=5)
    popen_kwargs = {
        "cwd": cwd,
        "shell": False,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "env": _ambiente_minimo(),
    }
    if os.name == "nt":
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        popen_kwargs["start_new_session"] = True

    try:
        proc = subprocess.Popen(worker["comando"], **popen_kwargs)
    except OSError as exc:
        duracao = round(time.monotonic() - inicio, 3)
        msg = redigir_segredos(f"erro de spawn: {exc}\n")
        log_path.write_text(msg, encoding="utf-8", newline="\n")
        return {
            "id": wid,
            "especialista": worker["especialista"],
            "arquivos": worker["arquivos"],
            "codigo_saida": 127,
            "status": "erro_spawn",
            "duracao_s": duracao,
            "log": str(log_path),
            "log_rel": f"logs/{wid}.log",
            "trecho": msg.strip(),
        }

    truncado = False
    escritos = 0
    aviso_trunc = f"\n[LOG TRUNCADO: limite de {max_log_bytes} bytes atingido]\n".encode("utf-8")

    def _drenar():
        nonlocal truncado, escritos
        with open(log_path, "wb") as f_log:
            if proc.stdout is None:
                return
            for raw in iter(proc.stdout.readline, b""):
                texto = redigir_segredos(raw.decode("utf-8", errors="replace"))
                linha_limpa = texto.strip()
                if linha_limpa:
                    ultimas.append(linha_limpa)
                dados_b = texto.encode("utf-8")
                if not truncado:
                    if escritos + len(dados_b) <= max_log_bytes:
                        f_log.write(dados_b)
                        escritos += len(dados_b)
                    else:
                        restante = max(0, max_log_bytes - escritos)
                        if restante:
                            f_log.write(dados_b[:restante])
                            escritos += restante
                        f_log.write(aviso_trunc)
                        truncado = True
                f_log.flush()

    leitor = threading.Thread(target=_drenar, daemon=True)
    leitor.start()
    status = "ok"
    try:
        rc = proc.wait(timeout=timeout_worker)
        if rc != 0:
            status = "falha"
    except subprocess.TimeoutExpired:
        _encerrar_arvore(proc)
        rc = 124
        status = "timeout"
    finally:
        leitor.join(timeout=5)
        if proc.stdout is not None:
            try:
                proc.stdout.close()
            except OSError:
                pass

    if status == "timeout":
        with open(log_path, "a", encoding="utf-8", newline="\n") as f_log:
            f_log.write(f"\n[TIMEOUT: worker encerrado após {timeout_worker}s]\n")
        ultimas.append(f"[TIMEOUT: worker encerrado após {timeout_worker}s]")

    duracao = round(time.monotonic() - inicio, 3)
    return {
        "id": wid,
        "especialista": worker["especialista"],
        "arquivos": worker["arquivos"],
        "codigo_saida": rc,
        "status": status,
        "duracao_s": duracao,
        "log": str(log_path),
        "log_rel": f"logs/{wid}.log",
        "trecho": "\n".join(ultimas),
    }


def limpar_pasta(pasta):
    raiz = Path(pasta).resolve()
    manifesto_path = raiz / "manifesto.json"
    if not manifesto_path.exists():
        print(f"ambiente: manifesto.json ausente em {raiz}", file=sys.stderr)
        return 2
    manifesto = json.loads(manifesto_path.read_text(encoding="utf-8"))
    removidos = 0
    recusados = 0
    for item in manifesto.get("itens", []):
        if item.get("classe") != "descartavel":
            continue
        rel = item.get("caminho", "")
        candidato = raiz / rel
        alvo = candidato.resolve(strict=False)
        if candidato.is_symlink() or not _dentro_de(alvo, raiz) or alvo == raiz:
            recusados += 1
            continue
        if alvo.exists() and alvo.is_file():
            alvo.unlink()
            removidos += 1
    print(f"limpeza ok · removidos={removidos} · recusados_fora_da_pasta={recusados} · pasta={raiz}")
    return 0


def executar_plano(plano_path, tmp_dir, max_paralelo, limpar_sucesso,
                   workspace=None, timeout_s=TIMEOUT_PADRAO_S,
                   max_log_bytes=MAX_LOG_BYTES_PADRAO, comandos_permitidos=None):
    try:
        if timeout_s <= 0:
            raise ValueError("timeout deve ser > 0")
        if max_log_bytes < 128:
            raise ValueError("max-log-bytes deve ser >= 128")
        dados = json.loads(Path(plano_path).read_text(encoding="utf-8"))
        validar_plano(dados, workspace=workspace, comandos_permitidos=comandos_permitidos)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"ambiente: {exc}", file=sys.stderr)
        return 2

    raiz_tmp = Path(tmp_dir).resolve()
    pasta_logs = raiz_tmp / "logs"
    pasta_logs.mkdir(parents=True, exist_ok=True)
    estado_path = raiz_tmp / "estado.json"
    manifesto_path = raiz_tmp / "manifesto.json"
    compilado_path = raiz_tmp / "resultado-compilado.json"
    workers = dados["workers"]
    raiz_ws = Path(workspace).resolve() if workspace is not None else Path(dados.get("cwd", ".")).resolve()
    cwd_padrao = Path(dados.get("cwd", str(raiz_ws))).resolve()
    lock_estado = threading.Lock()

    declarados_norm = set()
    for w in workers:
        for a in w["arquivos"]:
            _, chave = _normalizar_arquivo_fatia(a, raiz_ws)
            declarados_norm.add(chave)

    snap_antes = _snapshot_workspace(raiz_ws, ignorar_pasta=raiz_tmp)

    estado = {
        "objetivo": dados.get("objetivo", ""),
        "status": "em_execucao",
        "total_workers": len(workers),
        "concluidos": [],
    }
    escrever_atomico(estado_path, estado, lock=lock_estado)

    resultados = []
    por_id = {w["id"]: w for w in workers}
    pendentes = {w["id"] for w in workers}
    concluidos_ok = set()
    concluidos_falha = set()
    limite = max(1, min(max_paralelo, len(workers)))

    with concurrent.futures.ThreadPoolExecutor(max_workers=limite) as pool:
        while pendentes:
            # 1) Cancela imediatamente workers cujas dependências falharam.
            cancelados_rodada = []
            for wid in sorted(pendentes):
                deps = set(por_id[wid].get("depende_de", []))
                falhas_dep = sorted(deps.intersection(concluidos_falha))
                if falhas_dep:
                    cancelados_rodada.append((wid, falhas_dep))
            for wid, falhas_dep in cancelados_rodada:
                pendentes.remove(wid)
                concluidos_falha.add(wid)
                w = por_id[wid]
                log_p = pasta_logs / f"{wid}.log"
                msg = f"cancelado: dependência(s) falharam: {', '.join(falhas_dep)}\n"
                log_p.write_text(msg, encoding="utf-8", newline="\n")
                res = {
                    "id": wid,
                    "especialista": w["especialista"],
                    "arquivos": w["arquivos"],
                    "codigo_saida": 1,
                    "status": "cancelado_por_dependencia",
                    "duracao_s": 0.0,
                    "log": str(log_p),
                    "log_rel": f"logs/{wid}.log",
                    "trecho": msg.strip(),
                }
                resultados.append(res)
                estado["concluidos"].append({
                    "id": wid, "codigo_saida": 1, "status": "cancelado_por_dependencia",
                })
                escrever_atomico(estado_path, estado, lock=lock_estado)

            if not pendentes:
                break

            # 2) Seleciona a onda de workers prontos (todas as dependências concluídas com sucesso).
            prontos = [
                por_id[wid] for wid in sorted(pendentes)
                if set(por_id[wid].get("depende_de", [])).issubset(concluidos_ok)
            ]
            if not prontos:
                # Salvaguarda defensiva (não deveria ocorrer após validação de DAG).
                break

            mapa = {
                pool.submit(_executar_worker, w, pasta_logs, cwd_padrao, timeout_s, max_log_bytes): w
                for w in prontos
            }
            for fut in concurrent.futures.as_completed(mapa):
                w = mapa[fut]
                wid = w["id"]
                pendentes.discard(wid)
                try:
                    res = fut.result()
                except Exception as exc:
                    log_p = pasta_logs / f"{wid}.log"
                    msg = redigir_segredos(f"erro interno do executor: {exc}\n")
                    log_p.write_text(msg, encoding="utf-8", newline="\n")
                    res = {
                        "id": wid,
                        "especialista": w["especialista"],
                        "arquivos": w["arquivos"],
                        "codigo_saida": 1,
                        "status": "erro_interno",
                        "duracao_s": 0.0,
                        "log": str(log_p),
                        "log_rel": f"logs/{wid}.log",
                        "trecho": msg.strip(),
                    }
                if res["codigo_saida"] == 0:
                    concluidos_ok.add(wid)
                else:
                    concluidos_falha.add(wid)
                resultados.append(res)
                estado["concluidos"].append({
                    "id": res["id"],
                    "codigo_saida": res["codigo_saida"],
                    "status": res["status"],
                })
                escrever_atomico(estado_path, estado, lock=lock_estado)

    snap_depois = _snapshot_workspace(raiz_ws, ignorar_pasta=raiz_tmp)
    alterados_reais = sorted(
        {k for k, v in snap_depois.items() if snap_antes.get(k) != v}
        | {k for k in snap_antes if k not in snap_depois}
    )
    violacoes_escopo = [
        arq for arq in alterados_reais if os.path.normcase(arq) not in declarados_norm
    ]

    resultados.sort(key=lambda r: r["id"])
    falhas = [
        {
            "id": r["id"],
            "especialista": r["especialista"],
            "codigo_saida": r["codigo_saida"],
            "status": r["status"],
            "log": r["log"],
            "trecho": r["trecho"],
        }
        for r in resultados if r["codigo_saida"] != 0
    ]
    pronto = len(falhas) == 0 and len(violacoes_escopo) == 0
    arquivos_compilados = sorted({a for r in resultados for a in r["arquivos"]})
    por_especialista = dict(Counter(r["especialista"] for r in resultados))

    compilado = {
        "objetivo": dados.get("objetivo", ""),
        "pronto_para_testes": pronto,
        "total_workers": len(workers),
        "ok": len(workers) - len(falhas),
        "por_especialista": por_especialista,
        "arquivos_compilados": arquivos_compilados,
        "arquivos_alterados_reais": alterados_reais,
        "violacoes_escopo": violacoes_escopo,
        "falhas": falhas,
        "workers": [
            {
                "id": r["id"],
                "especialista": r["especialista"],
                "arquivos": r["arquivos"],
                "codigo_saida": r["codigo_saida"],
                "status": r["status"],
                "duracao_s": r["duracao_s"],
            }
            for r in resultados
        ],
    }
    escrever_atomico(compilado_path, compilado, lock=lock_estado)

    itens_manifesto = [
        {"caminho": "estado.json", "classe": "estado", "criador": "orquestrar_fatias.py"},
        {"caminho": "resultado-compilado.json", "classe": "evidencia", "criador": "orquestrar_fatias.py"},
    ]
    for r in resultados:
        classe = "descartavel" if (r["codigo_saida"] == 0 and pronto) else "evidencia"
        itens_manifesto.append({"caminho": r["log_rel"], "classe": classe, "criador": r["id"]})
    escrever_atomico(manifesto_path, {"itens": itens_manifesto}, lock=lock_estado)

    estado["status"] = "pronto_para_testes" if pronto else "falhou"
    escrever_atomico(estado_path, estado, lock=lock_estado)

    if pronto and limpar_sucesso:
        for item in itens_manifesto:
            if item["classe"] == "descartavel":
                candidato = raiz_tmp / item["caminho"]
                alvo = candidato.resolve(strict=False)
                if not candidato.is_symlink() and _dentro_de(alvo, raiz_tmp) and alvo.exists() and alvo.is_file():
                    alvo.unlink()

    flag = "sim" if pronto else "nao"
    print(f"pronto_para_testes={flag} · workers={compilado['ok']}/{len(workers)} · "
          f"falhas={len(falhas)} · violacoes_escopo={len(violacoes_escopo)} · compilado={compilado_path}")
    return 0 if pronto else 1


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--planejar", action="store_true", help="gera plano JSON com múltiplos agentes por porte")
    ap.add_argument("--especialista", default="engenheiro-full-stack")
    ap.add_argument("--porte", choices=sorted(PORTE_TETO), default="medio")
    ap.add_argument("--fatias", default="", help="lista de arquivos/fatias separada por vírgula")
    ap.add_argument("--teto", type=int, default=None, help="teto explícito de agentes desse especialista")
    ap.add_argument("--objetivo", default="execução fatiada em background")
    ap.add_argument("--saida", default="", help="caminho do plano JSON gerado em --planejar")
    ap.add_argument("--plano", default="", help="caminho do plano JSON para executar em background")
    ap.add_argument("--tmp", default="", help="pasta temporária da tarefa (estado, manifesto, logs, compilado)")
    ap.add_argument("--workspace", default="", help="raiz confiável do workspace (confinamento de cwd e arquivos)")
    ap.add_argument("--max-paralelo", type=int, default=2, help="concorrência máxima (padrão conservador: 2)")
    ap.add_argument("--timeout", type=float, default=TIMEOUT_PADRAO_S, help="timeout máximo em segundos por worker")
    ap.add_argument("--max-log-bytes", type=int, default=MAX_LOG_BYTES_PADRAO, help="limite de bytes por log")
    ap.add_argument("--comandos-permitidos", default="", help="allowlist explícita de executáveis separados por vírgula")
    ap.add_argument("--limpar-sucesso", action="store_true", help="remove logs descartáveis se tudo passar")
    ap.add_argument("--limpar", default="", help="limpa itens descartáveis listados no manifesto de uma pasta")
    a = ap.parse_args(argv)

    if a.limpar:
        return limpar_pasta(a.limpar)
    if a.planejar:
        try:
            workers = dimensionar_workers(a.especialista, a.porte, a.fatias.split(","), teto=a.teto)
        except ValueError as exc:
            print(f"ambiente: {exc}", file=sys.stderr)
            return 2
        plano = {"objetivo": a.objetivo, "porte": a.porte, "workers": workers}
        if a.saida:
            escrever_atomico(a.saida, plano)
            print(f"plano criado · especialista={a.especialista} · agentes={len(workers)} · arquivo={a.saida}")
        else:
            print(json.dumps(plano, ensure_ascii=False, indent=2))
        return 0
    if a.plano and a.tmp:
        permitidos = (
            [c.strip() for c in a.comandos_permitidos.split(",") if c.strip()]
            if a.comandos_permitidos else None
        )
        ws = a.workspace or None
        return executar_plano(
            a.plano, a.tmp, a.max_paralelo, a.limpar_sucesso,
            workspace=ws, timeout_s=a.timeout, max_log_bytes=a.max_log_bytes,
            comandos_permitidos=permitidos,
        )
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
