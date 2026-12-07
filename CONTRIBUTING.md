# Contribuindo

Contribuições são bem-vindas, com uma condição: **elas seguem o próprio método.**

1. **Abra uma issue antes do PR** descrevendo o problema: o que a regra atual deixa passar, ou onde
   ela atrapalha, com um caso (mascarado, sem dado pessoal nem de cliente).
2. **Uma mudança por PR**, dentro de um único arquivo ou seção sempre que possível (setores
   nomeados, §2). Declare o nível da mudança (§14.0).
3. **Regra nova vem com motivo e evidência**: o caso que ela teria pego, a fonte que a sustenta
   (em `references/fontes.md`) ou o teste que a comprova. *Regra sem teste é boato.*
4. **Não quebre a estrutura**: o `SKILL.md` é o núcleo e roteia; o detalhe vai para `references/`,
   e a tabela "Como carregar" muda no mesmo commit.
5. **Zero palavra de domínio no núcleo.** Regra de um tipo de projeto vai para um módulo do §16,
   uma especialidade do §17 ou o `PERFIL.modelo.md`.
6. **Nada de texto duplicado**: a regra mora num lugar e os outros apontam para ele. O README
   pode resumir, sempre apontando a fonte.
7. **Antes do PR**, rode:

   ```bash
   python scripts/validar.py
   python -m unittest discover -s tests
   ```

   Os dois têm de sair com código 0 **localmente antes do commit**. Mudança que altera comportamento
   do agente roda também os evals afetados (`evals/README.md`) e relata GANHOU × PERDEU.
   Toda entrega entra na `main` exclusivamente via branch própria e **Pull Request** (proibido push
   direto na `main`, protegido por proteção de branch no GitHub). **Nunca faça merge quando o pull
   request estiver sujo ou com algum erro**: aguarde todos os checks da CI no GitHub ficarem 100%
   verdes **após todo push** e sem conflitos (§17.5), mantendo as GitHub Actions sempre nas versões
   mais recentes fixadas por SHA.
8. **Atualize o `CHANGELOG.md`** na seção "Não lançado".
9. **Português do Brasil**, tom direto, sem jargão desnecessário.

## Licença das contribuições

Ao contribuir, você concorda que o texto do método é publicado sob CC BY 4.0 (`LICENSE`) e o código
(`scripts/`, `tests/`, `evals/`, `.github/`) sob MIT (`LICENSE-CODE`).
