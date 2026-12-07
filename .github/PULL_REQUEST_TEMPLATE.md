## O que muda

<!-- Uma frase. Issue relacionada: # -->

**Nível (§14.0):** trivial / padrão / alto risco — motivo:

## Evidência

- [ ] `python scripts/validar.py` → código 0 (local, antes do commit)
- [ ] `python -m unittest discover -s tests` → código 0 (local, antes do commit)
- [ ] Todos os checks da CI no GitHub 100% verdes após o último push (sem conflitos; proibido push direto na `main`)
- [ ] Autorização obrigatória do DEV confirmada para commit e no portão `autorizacao-dev` (`aprovacao-merge`) antes do merge
- [ ] Evals afetados rodados (quando muda comportamento do agente): GANHOU × PERDEU
- [ ] `CHANGELOG.md` atualizado em "Não lançado"
- [ ] Nenhum texto duplicado: a regra mora num lugar só

## Fora

<!-- O que você viu e não mexeu. -->
