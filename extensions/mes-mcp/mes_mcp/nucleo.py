"""Adaptador estreito do MES-MCP sobre o núcleo determinístico do MES (zero duplicação de regras)."""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from mes_mcp import PROTOCOLO_MCP_SUPORTADO, __version__
from mes_mcp.cache import CacheLocal, chave_honesta
from mes_mcp.envelope import criar_envelope, redigir_segredos, resolver_escopo_relativo
from mes_mcp.evidencias import RepositorioEvidencias, hash_estrutura_escopo

RAIZ_METODO = Path(__file__).resolve().parents[3]


def resolver_raiz_metodo(metodo_dir=None):
    """Localiza a raiz do MES (flag explícita e MES_ROOT falham fechado se inválidos)."""
    if metodo_dir:
        cand = Path(metodo_dir).expanduser().resolve()
        if (cand / "SKILL.md").is_file() and (cand / "scripts" / "detectar_linguagem.py").is_file():
            return cand
        raise ValueError(f"--metodo-dir inválido (esperado SKILL.md e scripts/detectar_linguagem.py): {cand}")

    env_root = os.environ.get("MES_ROOT", "").strip()
    if env_root:
        cand = Path(env_root).expanduser().resolve()
        if (cand / "SKILL.md").is_file() and (cand / "scripts" / "detectar_linguagem.py").is_file():
            return cand
        raise ValueError(f"MES_ROOT inválido (esperado SKILL.md e scripts/detectar_linguagem.py): {cand}")

    for cand in (
        RAIZ_METODO,
        Path.home() / ".gemini" / "config" / "skills" / "metodo-engenharia-software",
        Path.home() / ".claude" / "skills" / "metodo-engenharia-software",
    ):
        if (cand / "SKILL.md").is_file() and (cand / "scripts" / "detectar_linguagem.py").is_file():
            return cand.resolve()
    raise ValueError(
        "raiz do método não encontrada (SKILL.md + scripts/detectar_linguagem.py); "
        "informe --metodo-dir ou MES_ROOT"
    )
ENV_ALLOWLIST = frozenset({
    "PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "COMSPEC", "WINDIR",
    "TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "HOMEDRIVE", "HOMEPATH",
    "LANG", "LC_ALL", "TERM", "PYTHONUTF8", "PYTHONIOENCODING",
})


def _carregar_modulo(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, Path(caminho))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ambiente_minimo():
    env = {k: v for k, v in os.environ.items() if k.upper() in ENV_ALLOWLIST}
    env.setdefault("PYTHONUTF8", "1")
    return env


def _ler_tabela_roteamento(raiz_metodo=RAIZ_METODO):
    """Extrai a tabela canônica 'Como carregar' diretamente do SKILL.md (fonte única de verdade)."""
    skill_path = Path(raiz_metodo) / "SKILL.md"
    texto = skill_path.read_text(encoding="utf-8")
    inicio = texto.index("## Como carregar")
    fim = texto.find("\n## ", inicio + 1)
    bloco = texto[inicio:fim] if fim != -1 else texto[inicio:]
    rotas = []
    for linha in bloco.splitlines():
        if not linha.startswith("|") or linha.startswith("|---") or "Arquivo em `references/`" in linha:
            continue
        partes = [p.strip() for p in linha.strip().strip("|").split("|")]
        if len(partes) >= 3:
            m = re.search(r"`([^`]+\.md)`", partes[2])
            if m:
                rotas.append({
                    "situacao": partes[0],
                    "secao": partes[1],
                    "arquivo": f"references/{m.group(1)}",
                })
    return rotas


class NucleoMES:
    """Fachada determinística compartilhada por CLI, CI e servidor STDIO MES-MCP."""

    def __init__(self, workspace, raiz_metodo=None, state_dir=None, permitir_execucao=False):
        self.workspace = Path(workspace).resolve()
        if not self.workspace.is_dir():
            raise ValueError(f"workspace inválido ou inexistente: {self.workspace}")
        self.raiz_metodo = resolver_raiz_metodo(raiz_metodo)
        self.permitir_execucao = bool(permitir_execucao)
        self.state_dir = (
            Path(state_dir).resolve()
            if state_dir is not None
            else (Path(tempfile.gettempdir()) / "mes-mcp-state" / chave_honesta(ws=str(self.workspace)))
        )
        self.cache = CacheLocal(self.state_dir / "cache")
        self.evidencias = RepositorioEvidencias(self.state_dir / "evidencias")
        self._detector = _carregar_modulo("mes_detectar_linguagem", self.raiz_metodo / "scripts" / "detectar_linguagem.py")
        self._medidor = _carregar_modulo("mes_medir_contexto", self.raiz_metodo / "scripts" / "medir_contexto.py")

    def mes_status(self):
        rotas = _ler_tabela_roteamento(self.raiz_metodo)
        skill_len = len((self.raiz_metodo / "SKILL.md").read_text(encoding="utf-8"))
        return criar_envelope(
            status="pass",
            summary=f"MES-MCP v{__version__} pronto ({'read-only + checks opt-in' if self.permitir_execucao else 'somente leitura'})",
            data={
                "versao_extensao": __version__,
                "protocolo_mcp": PROTOCOLO_MCP_SUPORTADO,
                "modo_execucao_checks": self.permitir_execucao,
                "orquestrador_exposto_mcp": False,
                "workspace": str(self.workspace),
                "raiz_metodo": str(self.raiz_metodo),
                "skill_caracteres": skill_len,
                "referencias_roteadas": len(rotas),
                "limitacoes": [
                    "STDIO executa com permissões do usuário local (não é sandbox de SO)",
                    "Autorização humana do DEV no PR/merge não pode ser substituída por gate técnico",
                    "Caracteres medidos não equivalem a tokens exatos",
                ],
            },
        )

    def mes_detect_stack(self, escopo="."):
        try:
            alvo = resolver_escopo_relativo(self.workspace, escopo)
        except ValueError as exc:
            return criar_envelope("blocked", str(exc), warnings=[str(exc)])

        h_escopo = hash_estrutura_escopo(alvo, ignorar_pasta=self.state_dir)
        chave = chave_honesta(op="detect_stack", alvo=str(alvo), hash=h_escopo, v=__version__)
        em_cache = self.cache.obter(chave)
        if em_cache is not None:
            dados = dict(em_cache)
            dados["cache_hit"] = True
            return criar_envelope(
                status="pass" if dados["detectadas"] else "partial",
                summary=f"Stack detectada (cache): principal={dados['principal']}, total={len(dados['detectadas'])}",
                data=dados,
            )

        principal, detectadas, componentes = self._detector.detectar_componentes(alvo)
        ferramentas = {
            ling: {
                k: v for k, v in self._detector.FERRAMENTAS[ling].items()
                if k not in ("manifestos", "extensoes", "binarios")
            }
            for ling in detectadas
        }
        incertezas = []
        if not detectadas:
            incertezas.append("nenhuma linguagem reconhecida encontrada no escopo informado")
        elif all(c["origem"] == "extensao" for c in componentes):
            incertezas.append("detecção baseada apenas em extensões de arquivo (sem manifesto explícito)")

        dados = {
            "escopo": "." if alvo == self.workspace else alvo.relative_to(self.workspace).as_posix(),
            "principal": principal,
            "detectadas": detectadas,
            "componentes": componentes,
            "ferramentas": ferramentas,
            "incertezas": incertezas,
            "cache_hit": False,
        }
        self.cache.gravar(chave, dados)
        return criar_envelope(
            status="pass" if detectadas else "partial",
            summary=f"Stack detectada: principal={principal}, detectadas={', '.join(detectadas) or 'nenhuma'}",
            warnings=incertezas,
            data=dados,
        )

    def mes_get_rules(self, topico="", nivel="", max_chars=2500, offset=0):
        rotas = _ler_tabela_roteamento(self.raiz_metodo)
        termo = (topico or "").strip().lower()
        nivel_norm = (nivel or "").strip().lower()
        max_chars = max(200, min(int(max_chars), 8000))
        offset = max(0, int(offset))

        selecionadas = []
        if nivel_norm == "trivial" and not termo:
            # Trivial usa só o núcleo SKILL.md (§14.0)
            skill_txt = (self.raiz_metodo / "SKILL.md").read_text(encoding="utf-8")
            trecho = skill_txt[offset:offset + max_chars]
            return criar_envelope(
                status="pass",
                summary="Nível trivial: basta o núcleo SKILL.md (não carrega references/14-portao.md)",
                data={
                    "nivel": "trivial",
                    "referencias": ["SKILL.md"],
                    "total_caracteres": len(skill_txt),
                    "offset": offset,
                    "truncado": (offset + max_chars) < len(skill_txt),
                    "trecho": trecho,
                },
            )

        if nivel_norm in ("padrao", "padrão", "alto risco", "alto_risco") and not termo:
            termo = "14"

        for r in rotas:
            alvo_busca = f"{r['situacao']} {r['secao']} {r['arquivo']}".lower()
            if not termo or termo in alvo_busca:
                selecionadas.append(r)

        if not selecionadas:
            return criar_envelope(
                status="not_run",
                summary=f"Nenhuma referência encontrada para tópico='{topico}'",
                warnings=["use um termo como '14', '3', 'mcp', 'front-end', 'devops' ou deixe vazio para listar o índice"],
                data={"rotas_disponiveis": [r["arquivo"] for r in rotas]},
            )

        if not termo:
            return criar_envelope(
                status="pass",
                summary=f"Índice progressivo com {len(selecionadas)} referências canônicas (progressive disclosure)",
                data={"rotas": selecionadas},
            )

        primeira = selecionadas[0]
        arq = self.raiz_metodo / primeira["arquivo"]
        conteudo = arq.read_text(encoding="utf-8")
        trecho = conteudo[offset:offset + max_chars]
        return criar_envelope(
            status="pass",
            summary=f"Regra carregada sob demanda: {primeira['arquivo']} ({len(trecho)}/{len(conteudo)} chars)",
            data={
                "selecionada": primeira,
                "outras_correspondencias": [r["arquivo"] for r in selecionadas[1:6]],
                "total_caracteres": len(conteudo),
                "offset": offset,
                "truncado": (offset + max_chars) < len(conteudo),
                "trecho": trecho,
            },
        )

    def mes_select_tools(self, escopo="."):
        try:
            alvo = resolver_escopo_relativo(self.workspace, escopo)
        except ValueError as exc:
            return criar_envelope("blocked", str(exc), warnings=[str(exc)])

        principal, detectadas, componentes = self._detector.detectar_componentes(alvo)
        if not detectadas:
            return criar_envelope(
                status="not_run",
                summary="Nenhuma linguagem reconhecida no escopo para selecionar ferramentas",
                data={"principal": principal, "componentes": []},
            )

        itens = []
        ausentes = 0
        reais = [c for c in componentes if not c.get("eh_fixture")]
        usados = reais if reais else componentes
        for c in usados:
            cwd_comp = (alvo / c["raiz"]).resolve()
            comandos = self._detector._comandos_execucao(cwd_comp, c["linguagem"])
            checks = []
            for cmd in comandos:
                resolvido = self._detector._resolver_executavel(cmd[0], cwd_comp)
                disponivel = resolvido is not None
                if not disponivel:
                    ausentes += 1
                checks.append({
                    "comando": cmd,
                    "status": "disponivel" if disponivel else "ausente",
                    "motivo": "encontrado localmente" if disponivel else f"executável '{cmd[0]}' não encontrado no PATH ou componente",
                })
            itens.append({
                "linguagem": c["linguagem"],
                "raiz": c["raiz"],
                "origem": c["origem"],
                "checks": checks,
            })

        return criar_envelope(
            status="pass" if ausentes == 0 else "partial",
            summary=f"Ferramentas mapeadas para {len(itens)} componente(s); ausentes={ausentes}",
            warnings=["ferramentas ausentes não são instaladas automaticamente (§14.3)"] if ausentes else [],
            data={"principal": principal, "componentes": itens},
        )

    def mes_context_budget(self, schemas_mcp=None):
        inicio = {"SKILL.md (description)": len(self._medidor.descricao(self.raiz_metodo / "SKILL.md"))}
        for c in sorted((self.raiz_metodo / "commands").glob("*.md")):
            inicio[f"commands/{c.name} (description)"] = len(self._medidor.descricao(c))
        agents_ws = self.workspace / "AGENTS.md"
        if agents_ws.is_file():
            inicio["workspace/AGENTS.md"] = len(agents_ws.read_text(encoding="utf-8"))
        trivial = dict(inicio, **{"SKILL.md": len((self.raiz_metodo / "SKILL.md").read_text(encoding="utf-8"))})
        portao = "references/14-portao.md"
        padrao = dict(trivial, **{portao: len((self.raiz_metodo / portao).read_text(encoding="utf-8"))})
        cenarios = [
            {"cenario": nome, "caracteres": sum(arqs.values()), "arquivos": arqs}
            for nome, arqs in (("inicio", inicio), ("trivial", trivial), ("padrao", padrao))
        ]
        mcp_chars = len(json.dumps(schemas_mcp, ensure_ascii=False)) if schemas_mcp is not None else 0
        return criar_envelope(
            status="pass",
            summary=f"Orçamento (caracteres): inicio={cenarios[0]['caracteres']}, trivial={cenarios[1]['caracteres']}, padrao={cenarios[2]['caracteres']}, mcp_schemas={mcp_chars}",
            warnings=["caracteres não equivalem a tokens exatos; consulte o medidor real do cliente quando disponível"],
            data={
                "unidade": "caracteres (não tokens)",
                "cenarios": cenarios,
                "mcp_schemas_caracteres": mcp_chars,
                "limites": {"SKILL.md": 7000, "SKILL.md (description)": 700, "templates/AGENTS.modelo.md": 3000},
            },
        )

    def mes_run_checks(self, escopo=".", timeout_s=120.0):
        if not self.permitir_execucao:
            return criar_envelope(
                status="blocked",
                summary="Execução bloqueada (modo read-only; requer --permitir-execucao autorizado pelo operador)",
                warnings=["política deny-by-default ativa: execução de checks exige opt-in explícito do operador"],
                next_actions=["inicie o servidor com --permitir-execucao ou execute diretamente via CLI"],
            )
        try:
            alvo = resolver_escopo_relativo(self.workspace, escopo)
        except ValueError as exc:
            return criar_envelope("blocked", str(exc), warnings=[str(exc)])

        timeout_s = max(1.0, min(float(timeout_s), 600.0))
        run_id = f"chk_{uuid.uuid4().hex[:10]}"
        principal, detectadas, componentes = self._detector.detectar_componentes(alvo)
        if not detectadas:
            return criar_envelope(
                status="not_run",
                run_id=run_id,
                summary="Nenhuma linguagem reconhecida encontrada no escopo",
                warnings=["ausência de checks executados nunca equivale a aprovação"],
            )

        reais = [c for c in componentes if not c.get("eh_fixture")]
        usados = reais if reais else componentes
        resultados = []
        houve_falha = False
        houve_ambiente = False

        for c in usados:
            cwd_comp = (alvo / c["raiz"]).resolve()
            comandos = self._detector._comandos_execucao(cwd_comp, c["linguagem"])
            for cmd in comandos:
                exe = self._detector._resolver_executavel(cmd[0], cwd_comp)
                if exe is None:
                    houve_ambiente = True
                    resultados.append({
                        "linguagem": c["linguagem"],
                        "raiz": c["raiz"],
                        "comando": cmd,
                        "status": "not_run",
                        "codigo_saida": 2,
                        "resumo": f"ferramenta ausente: {cmd[0]}",
                    })
                    continue
                eh_gofmt = Path(cmd[0]).stem.lower() == "gofmt" and "-l" in cmd
                try:
                    r = subprocess.run(
                        [exe, *cmd[1:]],
                        cwd=cwd_comp,
                        shell=False,
                        env=_ambiente_minimo(),
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=timeout_s,
                    )
                    saida = redigir_segredos((r.stdout or "") + ("\n" + r.stderr if r.stderr else ""))
                    linhas = [l for l in saida.splitlines() if l.strip()][-6:]
                    if r.returncode != 0 or (eh_gofmt and (r.stdout or "").strip()):
                        houve_falha = True
                        st = "fail"
                        rc = r.returncode if r.returncode != 0 else 1
                    else:
                        st = "pass"
                        rc = 0
                    resultados.append({
                        "linguagem": c["linguagem"],
                        "raiz": c["raiz"],
                        "comando": cmd,
                        "status": st,
                        "codigo_saida": rc,
                        "resumo": "\n".join(linhas)[:600],
                    })
                except subprocess.TimeoutExpired:
                    houve_falha = True
                    resultados.append({
                        "linguagem": c["linguagem"],
                        "raiz": c["raiz"],
                        "comando": cmd,
                        "status": "fail",
                        "codigo_saida": 124,
                        "resumo": f"timeout após {timeout_s}s",
                    })
                except OSError as exc:
                    houve_ambiente = True
                    resultados.append({
                        "linguagem": c["linguagem"],
                        "raiz": c["raiz"],
                        "comando": cmd,
                        "status": "not_run",
                        "codigo_saida": 2,
                        "resumo": redigir_segredos(f"erro de ambiente: {exc}"),
                    })

        if houve_falha:
            status_final = "fail"
        elif houve_ambiente:
            status_final = "partial"
        else:
            status_final = "pass"

        reg = self.evidencias.gravar(
            run_id=run_id,
            escopo_path=alvo,
            status=status_final,
            resultados=resultados,
            configuracao={"principal": principal, "timeout_s": timeout_s},
        )
        return criar_envelope(
            status=status_final,
            run_id=run_id,
            summary=f"Checks concluídos ({status_final}): {len(resultados)} comando(s), evidence={run_id}",
            evidence_ids=[run_id],
            warnings=["alguns checks não rodaram por ferramenta ausente"] if houve_ambiente else [],
            next_actions=[f"valide o gate técnico com mes_delivery_gate(run_id='{run_id}')"],
            data={
                "principal": principal,
                "escopo_sha256": reg["escopo_sha256"],
                "resultados": resultados,
            },
        )

    def mes_delivery_gate(self, run_id):
        try:
            reg, problemas = self.evidencias.carregar_e_validar(run_id)
        except ValueError as exc:
            return criar_envelope("blocked", str(exc), warnings=[str(exc)])

        if reg is None:
            return criar_envelope(
                status="blocked",
                summary=f"Gate técnico bloqueado: {'; '.join(problemas)}",
                warnings=problemas,
                next_actions=["execute os checks obrigatórios para produzir evidência verificável"],
            )

        bloqueios = list(problemas)
        if reg.get("status") != "pass":
            bloqueios.append(f"execução '{run_id}' não está 100% aprovada (status={reg.get('status')})")
        if not reg.get("resultados"):
            bloqueios.append("nenhum check registrado na evidência (ausência de evidência nunca aprova)")

        if bloqueios:
            return criar_envelope(
                status="blocked",
                run_id=run_id,
                summary=f"Gate técnico BLOQUEADO ({len(bloqueios)} pendência(s))",
                evidence_ids=[run_id],
                warnings=bloqueios,
                next_actions=["corrija as pendências e re-execute os checks no estado atual do código"],
                data={
                    "aprovado_tecnico": False,
                    "autorizacao_dev_obrigatoria": True,
                    "bloqueios": bloqueios,
                    "escopo_sha256": reg.get("escopo_sha256"),
                },
            )

        return criar_envelope(
            status="pass",
            run_id=run_id,
            summary="Gate técnico APROVADO com evidência íntegra e atual — aguardando autorização expressa do DEV",
            evidence_ids=[run_id],
            next_actions=["obter autorização expressa do DEV para commit, push e merge (§17.5)"],
            data={
                "aprovado_tecnico": True,
                "autorizacao_dev_obrigatoria": True,
                "bloqueios": [],
                "escopo_sha256": reg.get("escopo_sha256"),
                "checks_verdes": len(reg.get("resultados", [])),
            },
        )
