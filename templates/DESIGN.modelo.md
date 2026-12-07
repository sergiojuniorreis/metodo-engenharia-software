<!--
Modelo de DESIGN.md — fonte canônica de decisões visuais (§16.6.9).
Crie apenas em projetos com interface que ainda não possuem design system documentado.
Referencie tokens/componentes existentes em vez de duplicar valores em vários arquivos.
-->

# <Projeto> — Identidade Visual e UI (`DESIGN.md`)

## Direção e contexto

- **Domínio e densidade:** <ex.: ERP operacional denso / landing comercial / app mobile>
- **Usuários e tarefas prioritárias:** <principais fluxos>
- **Restrições de marca e dispositivo:** <marca existente, viewports alvo, tema claro/escuro>

## Tipografia

| Papel | Família | Escala / Peso | Uso |
|---|---|---|---|
| Display / Títulos | `<fonte>` | `<tamanhos/pesos>` | Hierarquia principal |
| Corpo / UI | `<fonte>` | `<tamanhos/pesos>` | Leitura e formulários |
| Monoespaçada | `<fonte>` | `tabular-nums` | Códigos, valores, tabelas |

## Cores e contraste

- **Superfícies:** fundo `<hex/token>`, superfície `<hex/token>`, borda `<hex/token>`
- **Texto:** primário `<hex/token>`, secundário `<hex/token>` (contraste mínimo WCAG 2.2 AA)
- **Acento e semântica:** primário `<hex>`, sucesso `<hex>`, aviso `<hex>`, erro `<hex>`, info `<hex>`
- **Fonte dos tokens no código:** `<caminho do arquivo CSS/Tailwind/tokens>`

## Espaçamento e layout

- **Escala:** `<ex.: 4px, 8px, 16px, 24px, 32px, 48px>`
- **Grid / breakpoints:** `<mobile / tablet / desktop>`

## Componentes e padrões

- **Biblioteca / primitivos:** `<ex.: componentes internos em src/ui/ ou Radix/Tailwind>`
- **Regras de uso:** reutilizar componentes existentes antes de criar variantes novas (§16.6.4, §17.2).

## Estados críticos obrigatórios

Toda tela/fluxo relevante cobre: **normal**, **vazio**, **carregando**, **erro com recuperação**,
**sucesso**, **sem permissão**, **foco visível** e **navegação completa por teclado** (§16.6.5).

## Exceções por página (somente quando justificadas)

- `<página ou fluxo>`: `<exceção e motivo aprovado>`
