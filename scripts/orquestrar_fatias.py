"""Orquestrador em background para múltiplos agentes por especialista com economia de contexto (§14.4).

Executa fatias disjuntas fora da sessão principal (em processos isolados), grava logs completos
na pasta temporária da tarefa, mantém estado.json (atômico) e manifesto.json, compila tudo em
resultado-compilado.json e devolve apenas uma linha de resumo pronta para os testes sequentes.

Uso:
  python -I scripts/orquestrar_fatias.py --planejar --especialista engenheiro-full-stack --porte grande --fatias a.py,b.py,c.py --saida plano.json
  python -I scripts/orquestrar_fatias.py --plano plano.json --tmp <pasta-tarefa> [--max-paralelo 4] [--limpar-sucesso]
  python -I scripts/orquestrar_fatias.py --limpar <pasta-tarefa>

Códigos de saída (§14.4):
  0 = todas as fatias concluídas e compiladas (pronto_para_testes = true)
  1 = uma ou mais fatias falharam (pronto_para_testes = false; logs preservados)
  2 = plano inválido, sobreposição de fatias ou erro de ambiente
"""
import argparse
import concurrent.futures
import json
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

PORTE_TETO = {"pequeno": 1, "medio": 2, "grande": 4}


def escrever_atomico(caminho, dados):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_suffix(caminho.suffix + ".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, caminho)


def dimensionar_workers(especialista, porte, fatias, teto=None):
    unicas = []
    vistas = set()
    for f in fatias:
        item = f.strip()
        if not item:
            continue
        if item in vistas:
            raise ValueError(f"fatia duplicada no pedido: {item}")
        vistas.add(item)
        unicas.append(item)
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


def validar_plano(dados):
    workers = dados.get("workers")
    if not isinstance(workers, list) or not workers:
        raise ValueError("plano inválido: 'workers' deve ser uma lista não vazia")
    donos = {}
    ids = set()
    for w in workers:
        wid = str(w.get("id", "")).strip()
        if not wid or wid in ids:
            raise ValueError(f"worker com id ausente ou duplicado: '{wid}'")
        ids.add(wid)
        if not w.get("especialista"):
            raise ValueError(f"worker '{wid}' sem especialista")
        arqs = w.get("arquivos")
        if not isinstance(arqs, list) or not arqs:
            raise ValueError(f"worker '{wid}' sem lista expressa de arquivos")
        for a in arqs:
            chave = Path(a).as_posix()
            if chave in donos:
                raise ValueError(f"sobreposição de fatia detectada em '{chave}': {donos[chave]} e {wid}")
            donos[chave] = wid
        cmd = w.get("comando")
        if not isinstance(cmd, list) or not cmd or not all(isinstance(c, str) and c for c in cmd):
            raise ValueError(f"worker '{wid}' precisa de 'comando' como lista argv não vazia (shell=False)")


def _executar_worker(worker, pasta_logs, cwd_padrao):
    wid = worker["id"]
    log_path = pasta_logs / f"{wid}.log"
    cwd = Path(worker.get("cwd", cwd_padrao)).resolve()
    inicio = time.monotonic()
    r = subprocess.run(
        worker["comando"],
        cwd=cwd,
        shell=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    duracao = round(time.monotonic() - inicio, 3)
    conteudo_log = r.stdout + (("\n--- STDERR ---\n" + r.stderr) if r.stderr else "")
    log_path.write_text(conteudo_log, encoding="utf-8", newline="\n")
    ultimas = [l for l in conteudo_log.splitlines() if l.strip()][-5:]
    return {
        "id": wid,
        "especialista": worker["especialista"],
        "arquivos": worker["arquivos"],
        "codigo_saida": r.returncode,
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
        alvo = (raiz / rel).resolve()
        try:
            dentro = alvo.is_relative_to(raiz)
        except AttributeError:
            dentro = str(alvo).startswith(str(raiz) + os.sep)
        if not dentro or alvo == raiz:
            recusados += 1
            continue
        if alvo.exists() and alvo.is_file():
            alvo.unlink()
            removidos += 1
    print(f"limpeza ok · removidos={removidos} · recusados_fora_da_pasta={recusados} · pasta={raiz}")
    return 0


def executar_plano(plano_path, tmp_dir, max_paralelo, limpar_sucesso):
    try:
        dados = json.loads(Path(plano_path).read_text(encoding="utf-8"))
        validar_plano(dados)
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
    cwd_padrao = Path(dados.get("cwd", ".")).resolve()

    estado = {
        "objetivo": dados.get("objetivo", ""),
        "status": "em_execucao",
        "total_workers": len(workers),
        "concluidos": [],
    }
    escrever_atomico(estado_path, estado)

    resultados = []
    limite = max(1, min(max_paralelo, len(workers)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=limite) as pool:
        futuros = [pool.submit(_executar_worker, w, pasta_logs, cwd_padrao) for w in workers]
        for fut in concurrent.futures.as_completed(futuros):
            res = fut.result()
            resultados.append(res)
            estado["concluidos"].append({"id": res["id"], "codigo_saida": res["codigo_saida"]})
            escrever_atomico(estado_path, estado)

    resultados.sort(key=lambda r: r["id"])
    falhas = [
        {
            "id": r["id"],
            "especialista": r["especialista"],
            "codigo_saida": r["codigo_saida"],
            "log": r["log"],
            "trecho": r["trecho"],
        }
        for r in resultados if r["codigo_saida"] != 0
    ]
    pronto = len(falhas) == 0
    arquivos_compilados = sorted({a for r in resultados for a in r["arquivos"]})
    por_especialista = dict(Counter(r["especialista"] for r in resultados))

    compilado = {
        "objetivo": dados.get("objetivo", ""),
        "pronto_para_testes": pronto,
        "total_workers": len(workers),
        "ok": len(workers) - len(falhas),
        "por_especialista": por_especialista,
        "arquivos_compilados": arquivos_compilados,
        "falhas": falhas,
        "workers": [
            {
                "id": r["id"],
                "especialista": r["especialista"],
                "arquivos": r["arquivos"],
                "codigo_saida": r["codigo_saida"],
                "duracao_s": r["duracao_s"],
            }
            for r in resultados
        ],
    }
    escrever_atomico(compilado_path, compilado)

    itens_manifesto = [
        {"caminho": "estado.json", "classe": "estado", "criador": "orquestrar_fatias.py"},
        {"caminho": "resultado-compilado.json", "classe": "evidencia", "criador": "orquestrar_fatias.py"},
    ]
    for r in resultados:
        classe = "descartavel" if r["codigo_saida"] == 0 else "evidencia"
        itens_manifesto.append({"caminho": r["log_rel"], "classe": classe, "criador": r["id"]})
    escrever_atomico(manifesto_path, {"itens": itens_manifesto})

    estado["status"] = "pronto_para_testes" if pronto else "falhou"
    escrever_atomico(estado_path, estado)

    if pronto and limpar_sucesso:
        # Limpeza silenciosa dos descartáveis (mantém stdout em 1 linha enxuta).
        for item in itens_manifesto:
            if item["classe"] == "descartavel":
                alvo = (raiz_tmp / item["caminho"]).resolve()
                if alvo.is_relative_to(raiz_tmp) and alvo.exists() and alvo.is_file():
                    alvo.unlink()

    flag = "sim" if pronto else "nao"
    print(f"pronto_para_testes={flag} · workers={compilado['ok']}/{len(workers)} · "
          f"falhas={len(falhas)} · compilado={compilado_path}")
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
    ap.add_argument("--max-paralelo", type=int, default=4)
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
        return executar_plano(a.plano, a.tmp, a.max_paralelo, a.limpar_sucesso)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
