# Plano de entrega acadêmica

1. Copiar pacote para raiz local; preservar configurações existentes; acrescentar include de resources ao databricks.yml.
2. Validar Git, sintaxe e bundle dev. Commit incremental dos notebooks/configuração após inspeção.
3. Deploy do bundle dev; executar `ibge_mvp`; capturar contagens Landing/Bronze/Silver/Gold, DQ, segundo MERGE e Job verde.
4. Executar `cat_piloto`; registrar evidências, cobertura e limitações. A integração candidata usa IBGE nacional.
5. Atualizar README com resultados reais, fazer push develop e PR para main; conferir repo público sem segredos e sem microdados. Preencher formulário do curso.
6. Se cota bloquear CAT, registrar a falha e apresentar a trilha IBGE como entrega técnica parcial, não como projeto SST integrado completo.

A fase acadêmica não exige 1,94 milhão de linhas. O escopo-alvo 2024–2026 permanece. A validação operacional real e critérios do professor dependem do ambiente e da correção acadêmica.
