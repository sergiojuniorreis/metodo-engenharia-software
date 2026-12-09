# Agentes de desenvolvimento

Oito agentes que aplicam o método `metodo-engenharia-software` ao trabalho de desenvolvimento,
cada um com uma frente própria. Servem a qualquer projeto: o domínio vem do repositório e do
`AGENTS.md`, nunca do agente.

**O padrão é zero agente (§14.4).** Mudança trivial (§14.0) não aciona nenhum. Agente entra quando a
frente dele existe na mudança e não cabe no contexto principal, ou quando é preciso um olho
independente.

## Dev sozinho — o modo padrão

Trabalhando sozinho, use **no máximo dois** agentes, e só nestes momentos:

| Momento | Agente | Para quê |
|---|---|---|
| Decisão de uma via (esquema, contrato, runtime, separar serviço) | `arquiteto-software` | Segundo olho no desenho antes de travar |
| Mudança de alto risco pronta para subir | `especialista-seguranca` ou `auditor-entrega` | Olho independente que não escreveu o código |

O resto — estudo, implementação, testes, nível padrão — a sessão principal faz direto, guiada pelos
comandos `/estudo`, `/mudanca` e `/entrega`. Os outros agentes existem para equipe ou para frentes
paralelas grandes.

## Instalar

**Claude Code:** copie os arquivos `.md` desta pasta (menos este README) para:

- `.claude/agents/` do projeto — valem só nele (recomendado); ou
- `~/.claude/agents/` — valem em todos os projetos.

**Google Antigravity:** copie os espelhos nativos de `.agents/agents/` para:

- `.agents/agents/` do projeto — valem só nele (recomendado); ou
- `~/.gemini/config/agents/` — valem em todos os projetos.

Confira o suporte comprovado por cliente em `evolucao/matriz-compatibilidade.md`.

A descrição de cada agente instalado entra no contexto de toda sessão; instale só onde vai usar.
Agente do projeto com o mesmo nome de um global prevalece. Regras do projeto ficam no
`AGENTS.md` do repositório e vencem as do agente.

## Perfis de ferramentas e extensão opcional MES-MCP

Cada agente opera com o **perfil mínimo** da sua frente, sempre com **CLI nativa antes de MCP**
(Grupo C) e `MES-MCP` como camada opcional somente leitura (Grupo D, com fallback via `--call` ou
`scripts/*.py`). O orçamento de contexto permanece em **0 MCP no trivial** e **2–4 sob demanda**
(conferido via `scripts/medir_contexto.py --agents-md AGENTS.md --mcp-schemas`).

| Agente | Perfil mínimo | Ferramentas `MES-MCP` read-only sob demanda |
|---|---|---|
| `consultor-dominio` | `core` | `mes_get_rules` |
| `arquiteto-software` | `core` | `mes_detect_stack`, `mes_select_tools`, `mes_context_budget` |
| `cientista-dados` | `core` | `mes_detect_stack` |
| `engenheiro-ia-aplicada` | `core` | `mes_get_rules`, `mes_context_budget`, `mes_status` |
| `engenheiro-full-stack` | `backend` / `frontend` / `design` | `mes_detect_stack`, `mes_select_tools` |
| `engenheiro-devops-sre` | `devops` | `mes_select_tools`, `mes_status` |
| `especialista-seguranca` | `security` | `mes_status` |
| `auditor-entrega` | `qa` | `mes_delivery_gate`, `mes_context_budget`, `mes_status` |

`mes_run_checks` é **exclusivamente opt-in** (exige `--permitir-execucao` explícito pelo operador;
nunca habilitar em configuração padrão).

**Execução de CLI via PowerShell na ADE do Antigravity:** ferramentas exclusivas de linha de comando
(`scripts/*.py`, `extensions/mes-mcp/mes_mcp/__main__.py --call`, `gh`, `gitleaks`, `semgrep`,
`ast-grep`, `trivy`, `actionlint`, `Playwright`, `Vitest`, `axe-core`, `UI/UX Pro Max`,
`Impeccable`, linters/formatadores) devem ser executadas via PowerShell (`run_command` /
`powershell -NoProfile -Command ...` no Windows), **nunca deixando de executá-las por limitação da
ADE do Antigravity** (se bloqueado por sandbox, caminho ou rede, escalar via PowerShell fora do
sandbox quando aplicável e registrar comando + código de saída).

## Quem faz o quê

| Agente | Frente | Escreve? | Modelo | Por que esse modelo |
|---|---|---|---|---|
| `consultor-dominio` | Problema, requisitos em número, casos reais, questionário ao dono | Só o questionário | sonnet | Levantamento e organização |
| `arquiteto-software` | Onde cada regra mora, menor desenho, contratos, mapa de impacto | Só o plano e o ADR | opus | Decisão de uma via |
| `cientista-dados` | Métrica, dado, base simples, avaliação sem vazamento | Só medição | opus | Julgamento estatístico |
| `engenheiro-ia-aplicada` | Escada de IA, desenho híbrido, RAG, agentes, custo | Só medição | opus | Julgamento de desenho |
| `engenheiro-full-stack` | Implementação com o menor diff, teste vermelho → verde | Sim | sonnet | Execução guiada por plano |
| `engenheiro-devops-sre` | Pipeline, infraestrutura, deploy, observabilidade, rollback | Pipeline e infra | sonnet | Execução guiada por plano |
| `especialista-seguranca` | Ameaça, pauta §14.6, varreduras | Não | opus | Olho adversarial |
| `auditor-entrega` | Portão final, CI em cópia limpa, mutação, governança da entrega | Não | opus | Olho independente |

O modelo é um ponto de partida (§14.4: busca e execução no mais barato que dá conta, julgamento no
mais forte). Troque no cabeçalho do agente quando a medição mostrar outro equilíbrio.

Quem audita não conserta: devolve ao responsável com a evidência. A restrição de escrita vem da
lista de ferramentas e da instrução; para impô-la de fato (o Bash também grava), use regras de
permissão do projeto ou um hook que recuse escrita para esses agentes.

## Quando cada um entra

| Ordem | Agente | Entra quando | Entrega ao próximo |
|---|---|---|---|
| 1 | `consultor-dominio` | Projeto novo, domínio novo, regra de negócio nova | Requisitos, questionário respondido, casos reais |
| 2 | `arquiteto-software` | Mudança de estrutura, contrato, persistência ou componente | Plano: onde mora, fronteiras, mapa de impacto, invariantes, ADR |
| 3a | `cientista-dados` | Métrica, previsão, classificação, pipeline de dados | Desenho, base simples medida, critério de aceite |
| 3b | `engenheiro-ia-aplicada` | Modelo de linguagem, RAG, agente, embedding | Desenho híbrido, schema, plano de avaliação e custo |
| 4 | `engenheiro-full-stack` | Implementação que não cabe no contexto principal ou corre em paralelo | Diff mínimo, teste vermelho → verde, pré-auditoria |
| 5 | `engenheiro-devops-sre` | Pipeline, ambiente, deploy, observabilidade | Mudança de infra testada, runbook, rollback |
| 6 | `especialista-seguranca` | Início de projeto; nível padrão com item da pauta aplicável; todo alto risco; release | Parecer da pauta com as varreduras |
| 7 | `auditor-entrega` | Push de alto risco; release; instalação. No nível padrão, a sessão principal faz a auditoria do §14.1 sem agente | Veredito, relatório §14.5, pacote de evidência |

3a e 3b podem correr em paralelo quando a mudança toca as duas frentes.

### Devoluções do auditor

| Falha | Volta para |
|---|---|
| Lógica, teste, desempenho da implementação; licença de dependência | `engenheiro-full-stack` |
| Estrutura, fronteira, contrato, caminho; ADR que falta | `arquiteto-software` |
| Regra de negócio, caso real, requisito | `consultor-dominio` |
| Métrica, dado, vazamento, modelo estatístico | `cientista-dados` |
| Prompt, RAG, agente, custo ou avaliação de IA | `engenheiro-ia-aplicada` |
| Pipeline, ambiente, deploy, alerta | `engenheiro-devops-sre` |
| Segredo, dado pessoal, fronteira, dependência | `especialista-seguranca` |
| Dívida ou inventário de dados e de IA não atualizado | Quem fez a mudança |

O ciclo volta ao passo do responsável e segue até o verde.

## Formato da saída

Todo agente devolve **conclusão em até 20 linhas, depois a evidência** (arquivo:linha, comando →
código de saída, trecho curto). Sem despejo de arquivo nem de log inteiro. A conclusão é afirmação:
quem recebe confere a evidência antes de agir (§14.4).

## Vários agentes da mesma especialidade (background e compilação)

Quando o serviço é maior do que cabe num único especialista sem inflar a sessão principal, aloque
**mais de um agente do mesmo especialista conforme o porte**, rode as fatias em **background**
(via `scripts/orquestrar_fatias.py` ou script Python temporário na pasta da tarefa, §14.4) e
**compile tudo** antes de devolver à sessão principal para os **testes sequentes**.

> **Regra de concorrência (ADR-002):** trabalhando sozinho na sessão interativa, permanece o teto
> de **0 por padrão e no máximo 2 subagentes LLM** (tabela "Dev sozinho" acima). A escala por porte
> abaixo aplica-se a **workers isolados/determinísticos** no `scripts/orquestrar_fatias.py`
> (concorrência padrão conservadora `--max-paralelo 2`; tetos maiores somente com plano explícito
> aprovado pelo dev, nunca disparando sessões pagas de LLM automaticamente).

| Porte do serviço | Agentes por especialista | Execução |
|---|---|---|
| **Pequeno** (1 arquivo / escopo curto) | 0 ou 1 | Direto na sessão principal |
| **Médio** (2–4 fatias independentes) | Até 2 do mesmo especialista | Paralelo / background com fatias disjuntas |
| **Grande** (5+ módulos ou lote grande) | 2 a 4 (ou teto declarado no plano) | Background via `scripts/orquestrar_fatias.py` + compilação final |

Regras obrigatórias de coordenação:

- **Uma âncora só para todos**, entregue com o mesmo texto; nenhum agente a reescreve para si.
- **Fatias expressas, DAG e sem sobreposição**: o contexto de cada agente lista exatamente quais
  arquivos/módulos ele possui e o que é fora da fatia (`scripts/orquestrar_fatias.py` reprova
  sobreposição com código `2` e suporta dependências em DAG via `depende_de` com recusa de ciclo,
  `--timeout` por fatia e redação de segredos em logs). Escrita fora da fatia declarada reprova a
  compilação (`pronto_para_testes: false`). Quem precisa mexer na fatia alheia para e avisa.
- **Background com economia de contexto**: logs completos ficam em disco na pasta temporária da
  tarefa (`estado.json`, `manifesto.json`, `logs/`); volta para a sessão principal apenas o
  `resultado-compilado.json` e o resumo curto (≤ 20 linhas), sem despejo de log.
- **Agentes que escrevem trabalham em arquivos disjuntos ou cópias isoladas** (ex.: `git worktree`)
  e a junção/compilação gera um único estado pronto (`pronto_para_testes: true`).
- **Entrada dos testes sequentes**: após tudo compilado e conferido cruzadamente (mesma regra,
  mesmos nomes, zero conflito), a sessão principal / método entra com os **testes sequentes**
  (lint/formatação e suíte inteira da linguagem, auditoria §14.1 e relatório §14.5).
- **Quadro comum e mensagem pela sessão principal**: descobertas que afetam outros agentes são
  registradas no quadro da tarefa e repassadas com o texto igual.

## Ao acionar um agente

O pedido leva, por escrito: a âncora (com o nível, §14.0), a entrega do agente anterior, a linha de
base da suíte, as regras do projeto que a tarefa toca e os **caminhos e trechos já localizados**
(arquivo:linha), para o agente não refazer a busca. Cada agente começa pelo `AGENTS.md` do projeto
— o cache quente (§18) — antes de explorar. Subagente pode não ter a ferramenta de skill; por isso
o agente lê os arquivos da skill direto pelo caminho.

Antes de lançar, a sessão diz ao dev quantos agentes, a frente de cada um, o modelo e a estimativa
(§14.4). Depois, presta contas: tokens, tempo e se o resultado mudou a decisão.
