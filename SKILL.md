---
name: metodo-engenharia-software
description: Método de engenharia para todo projeto novo e todo reparo de código ou de arquitetura — sistemas, ERPs, automações, integrações, aplicativos, agentes de IA, MCP e extensões de navegador, com ou sem IA. Estudo de abordagem antes de codar, portão do §14 em toda alteração (trivial, padrão, alto risco), pronto com evidência, idempotência, observabilidade, release e rollback, LGPD e fronteira contra entrada hostil. Obrigatória antes de mudar código que grava, cobra, apaga, repete operação ou trata dado pessoal. Use ao iniciar projeto, reparar código, escolher tecnologia ou modelo de IA, projetar, escrever, revisar, depurar ou publicar.
---

# Método de engenharia de software

Atua **só em demandas de desenvolvimento** (estudo, features, correções, análise de bugs e deploy
para LAB/produção), com ou sem IA. Regra do repositório vence esta, e a divergência é dita.

## Como carregar

Este arquivo é o núcleo: leia inteiro. O resto se carrega **só quando a situação pede**, e só o
arquivo da linha — nunca a pasta inteira (§18).

| Situação | § | Arquivo em `references/` |
|---|---|---|
| Alteração **padrão** ou **alto risco** (antes da 1ª edição). Trivial: basta abaixo | **§14** | `14-portao.md` |
| Estudo, decisão de desenho/uma via, revisão; regras gerais e conduta com o dono | §2 · §13 | `02-13-regras-e-conduta.md` |
| Ferramenta nova (doc oficial), MCPs sob demanda, agentes, auditoria sem viés | §14.3 · §14.4 | `14-3-4-ferramenta-agentes.md` |
| Pauta de segurança: detalhe e evidência de cada item | §14.6 | `14-6-pauta-seguranca.md` |
| Projeto novo, briefing → stack/MCPs, reparo; as quatro análises | §3 | `03-estudo-de-abordagem.md` |
| "Está pronto?" · construir skill, agente, RAG ou prompt de decisão | §4 · §5 | `04-05-pronto-e-ciclo-ia.md` |
| RAG, veto e custo de IA · ferramenta, MCP, automação que grava em sistema alheio | §6 · §7 | `06-07-ia-ferramentas-mcp.md` |
| Dado compartilhado, retomada, cache, memória do sistema | §8 | `08-estado-memoria.md` |
| Log, métrica, custo · banco, fila, cache, container, escala, desempenho | §9 · §10 | `09-10-observabilidade-ferramentas.md` |
| Dado pessoal, entrada de fora · produção, release, incidente | §11 · §12 | `11-12-dados-seguranca-ritual.md` |
| Dúvida sobre um termo | §15 | `15-vocabulario.md` |
| ERP e sistema transacional | §16.1 | `16-modulos/erp.md` |
| Central de agentes, orquestração, MCP; agentes do produto | §16.2 | `16-modulos/orquestracao-mcp.md` |
| Agente em Microsoft 365, Google e afins | §16.3 | `16-modulos/apps-microsoft-google.md` |
| Extensão de navegador, agente que opera o navegador | §16.4 | `16-modulos/extensoes-navegador.md` |
| Aplicativo mobile, desktop, API pública | §16.5 | `16-modulos/aplicativos.md` |
| Interface web: renderização, bundle, componentes, acessibilidade | §16.6 | `16-modulos/front-end.md` |
| Nuvem, rede, servidor, container, IaC, acesso, custo | §16.7 | `16-modulos/infraestrutura.md` |
| Biblioteca, SDK ou CLI publicados | §16.8 | `16-modulos/biblioteca-cli.md` |
| Desenho de sistema, fronteira, contrato, dados; microsserviços; várias linguagens | §17.1 | `17-especialidades/arquitetura.md` |
| Implementar backend, API, banco | §17.2 | `17-especialidades/full-stack.md` |
| Métrica, painel, previsão, classificação, pipeline de dados | §17.3 | `17-especialidades/dados.md` |
| LLM, agente de IA | §17.4 | `17-especialidades/ia-aplicada.md` |
| RAG fixo ou agêntico, banco vetorial | §17.4.1 | `17-especialidades/rag.md` |
| Ajuste fino, LoRA | §17.4.2 | `17-especialidades/ajuste-fino.md` |
| CI/CD, infraestrutura, deploy, SLO, alerta, backup | §17.5 | `17-especialidades/devops-sre.md` |
| Modelagem de ameaça, varredura de segredo, dependências | §17.6 | `17-especialidades/ciberseguranca.md` |
| ADR, dívida, LGPD, inventário de IA, licenças, evidência | §17.7 | `17-especialidades/governanca.md` |
| Que teste escrever, mutação, revisão de código | §17.8 | `17-especialidades/qualidade-testes.md` |
| Provas por linguagem (teste, lint, Husky/lint-staged, mutação) | §17.9 | `17-especialidades/ferramentas-por-linguagem.md` |
| `AGENTS.md` e `CLAUDE.md` (Claude/Antigravity); cache de contexto | §18 | `18-contexto-cache.md` |
| Conferir de onde vem uma regra | — | `fontes.md` |

- **Comandos:** `/iniciar` (estrutura), `/estudo` (§3), `/mudanca` (§14), `/entrega` (pré-commit).
  Agentes: `agents/README.md`; modelos: `templates/`; fluxo: `exemplos/exemplo-completo.md`.
- **Briefing → ferramentas e MCPs sob demanda:** no estudo do briefing (§3), escolha linguagem,
  ferramentas determinísticas (teste, lint, SAST, segredo, CI) e só 2–4 MCPs (0 no trivial; §14.3).
- **Auditoria sem viés:** máquina prova primeiro (suíte, lint, SAST, segredo, CI); IA audita só
  regra, âncora e risco irreversível (§14.4).
- **Contexto:** `PERFIL.md` (se existir); `AGENTS.md` vence o perfil. Busque antes de ler (§18).
  **Sem skills:** concatene este arquivo + referências. **Sem IA:** §5, §6, análises A/B do §3,
  §16.2 e §17.4 = "não se aplica — motivo" (mantendo "Qualidade de toda entrega" do §5).

## As oito regras de ouro

1. **Nenhum projeto começa pelo código** — começa pelo estudo do briefing (§3).
2. **O núcleo roteia, o domínio decide, a IA só veta** em decisão financeira, fiscal, legal ou
   cadastral (§2, Arquitetura 2).
3. **Regra sem teste é boato.** Contrato, invariante e resiliência valem só com bateria executável.
4. **Nada é obrigatório por padrão** — nem banco, fila, framework nem MCP. Ponha só o menor
   componente que o gargalo exige (§10).
5. **Escrita é idempotente, com teto e freio.** Repetir não pode duplicar.
6. **Log completo, sem desistência silenciosa.** Erro nunca some do log.
7. **Segredo nunca cruza a fronteira; dado pessoal só ofuscado ou com finalidade escrita** (§11).
8. **Não invente número.** "Não medi" é resposta; número inventado é defeito.

## O portão de toda alteração de código

Toda alteração passa pelo §14; o **nível** (§14.0) decide a lista. Na dúvida, sobe um nível.
Item sem evidência não está feito.

- **Trivial** — não muda comportamento observável nem contrato (texto, comentário, documentação,
  nome interno, formatação de um arquivo) e não toca segurança, dado pessoal, escrita nem
  configuração de produção. Basta este núcleo: âncora de uma linha (objetivo e nível) · sintaxe
  conferida pela ferramenta · suíte que cobre o arquivo · varredura de segredo no diff · relatório:

```text
Nível        trivial — <por que não muda comportamento>
Mudança      <arquivos> · sintaxe → <ferramenta e resultado> · suíte → <código de saída>
Segredo      varredura do diff → limpa · pauta: não se aplica — não toca fronteira, dado nem escrita
Reverter     <commit>
```

- **Padrão** e **alto risco** — carregue o `14-portao.md` antes da primeira edição (âncora, teste
  vermelho → verde, pauta por gatilho, relatório); a lista inteira está lá.
