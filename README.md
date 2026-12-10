# Safety Lakehouse Brasil

Projeto de Engenharia de Dados end-to-end em Databricks Free Edition para inteligência de Saúde e Segurança do Trabalho. Escopo-alvo: Brasil, 2024–2026. Status: implementação piloto, evidências de execução pendentes.

## Perguntas
- IBGE: como municípios se distribuem por UF e região, para estruturar referência territorial de SST?
- CAT: quais tipos de ocorrência, meses e classes econômicas concentram registros publicados?

## Fontes e arquitetura
IBGE REST JSON: https://servicodados.ibge.gov.br/api/v1/localidades/municipios (fatia UF: /api/v1/localidades/estados/35/municipios). INSS CKAN: https://dadosabertos.inss.gov.br/api/3/action/package_show?id=e6219d53-5478-4143-bcb9-a922ee622eca (metadados, ZIP/CSV). API -> Landing -> Bronze Auto Loader -> Silver PySpark/MERGE -> Gold SQL. Ver docs/architecture.md, data_discovery.md, data_dictionary.md, data_quality.md, business_requirements.md. O catálogo sst isola o projeto.

## Requisitos e execução
VS Code, Git, Databricks CLI autenticada, Databricks Free Edition, Unity Catalog, Serverless, Python com requests e PyYAML no ambiente do notebook. `databricks.yml` deve incluir `resources/*.yml` em `include` e variável `catalog` com default `sst`. Com perfil local SAFETY_LAKEHOUSE:

```powershell
databricks bundle validate --target dev --profile SAFETY_LAKEHOUSE
databricks bundle deploy --target dev --profile SAFETY_LAKEHOUSE
databricks bundle run --target dev --profile SAFETY_LAKEHOUSE ibge_mvp
databricks bundle run --target dev --profile SAFETY_LAKEHOUSE cat_piloto
```

Parâmetros: `slice_id=br` ou código UF no IBGE; `slice_id=2024-01` no CAT; `snapshot=2026-12-10` nos dois. Alterar snapshot para uma nova captura, nunca para sobrescrever uma captura anterior. Usar o mesmo snapshot para provar idempotência. As datas são versões lógicas, não datas de atualização das fontes. Não apagar volumes/checkpoints indiscriminadamente. Os dois Jobs são independentes e devem ser executados sequencialmente.

## Decisões de dados
Grão IBGE: município, ID oficial de sete dígitos. Grão CAT: linha publicada, chave técnica por recurso + hash do ZIP + posição. A Silver atualiza por versão estritamente crescente; a Gold filtra a versão solicitada. Não há identificação comprovada de acidentes únicos. Competência do arquivo não é mês de ocorrência. Os indicadores do piloto representam apenas o escopo efetivamente processado. A integração territorial é candidata e exige validação de prefixo e UF. Sem denominadores de exposição, não há taxas de risco; sem custos internos, não há estimativa financeira defensável.

## Evidências (preencher após executar)
| Verificação | Resultado |
|---|---|
| Landing × API/CSV | Pendente |
| Bronze × Landing | Pendente |
| Silver × Bronze | Pendente |
| DQ e segundo MERGE | Pendente |
| Gold × Silver | Pendente |
| Run completo do Job | Pendente |

Não publicar dados pessoais, identificadores, arquivos originais, segredos ou saídas individuais. O projeto acadêmico não equivale a uma implantação corporativa em produção.
